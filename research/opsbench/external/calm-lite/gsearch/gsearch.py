"""A general witness search for small binary causal models (CaLM over-flag check, PREREG amendment 1).

A *model* of a stated DAG is a full set of conditional probability tables: for each node v and each configuration
of its parents, theta = P(v = 1 | parents). A model *prints* an item's numbers when every printed probability
P(target | condition) computed from it equals the printed value (exact reading) or lies within its rounding
(rounding reading). The *effect* of an item is computed from the model by its definition (see the estimand
functions), never by a benchmark's identification formula.

C1: two models that print the item's numbers exactly, with effects of opposite sign, each at least MARGIN from 0.
C3: the same with the rounding reading, when there is no C1.
"no model": no model of the graph prints the numbers exactly (the printed numbers contradict the graph).

The search minimises and maximises the effect over the printing models (SLSQP, several starts after a feasibility
fit). Not finding a witness is not a proof that none exists.
"""
from __future__ import annotations

import itertools
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional, Sequence, Tuple

import numpy as np
from scipy.optimize import least_squares, minimize

MARGIN = 1e-4  # an effect counts as signed only beyond this (numerical safety)
EPS = 1e-12  # parameters stay inside [EPS, 1 - EPS] (a printed 0 or 1 must be reachable)
FEAS_TOL = 1e-8  # a model prints a number exactly when it reproduces it to this
N_FEAS = 8  # feasibility starts
N_OPT = 6  # starts for each of min and max


@dataclass
class Graph:
    nodes: List[str]
    edges: List[Tuple[str, str]]
    order: List[str] = field(init=False)
    parents: Dict[str, Tuple[str, ...]] = field(init=False)

    parent_order: Optional[Dict[str, Tuple[str, ...]]] = None  # a given CPT axis order (e.g. CLadder's)

    def __post_init__(self):
        if self.parent_order is not None:
            self.parents = {v: tuple(self.parent_order[v]) for v in self.nodes}
        else:
            self.parents = {v: tuple(a for a in self.nodes if (a, v) in set(self.edges)) for v in self.nodes}
        order, left = [], list(self.nodes)
        while left:
            ready = [v for v in left if all(p in order for p in self.parents[v])]
            if not ready:
                raise ValueError("the graph has a cycle")
            order.append(ready[0])
            left.remove(ready[0])
        self.order = order
        n = len(order)
        self.ax = {v: i for i, v in enumerate(order)}
        self.S = np.array(list(itertools.product((0, 1), repeat=n)), dtype=np.int8)  # states x nodes (order)
        self.offset, k = {}, 0
        for v in order:
            self.offset[v] = k
            k += 2 ** len(self.parents[v])
        self.K = k

    def children(self, v):
        return [w for w in self.nodes if v in self.parents[w]]

    def descendants(self, v):
        out, todo = set(), [v]
        while todo:
            for c in self.children(todo.pop()):
                if c not in out:
                    out.add(c)
                    todo.append(c)
        return out

    def ancestors(self, v):
        return {a for a in self.nodes if v in self.descendants(a)}

    def mediators(self, x, y):
        """Every node on a directed path from x to y (x and y excluded)."""
        return sorted(self.descendants(x) & self.ancestors(y), key=self.order.index)

    def idx(self, v, override=None):
        """theta index of v's CPT entry for every state; override: {parent: value} replaces that parent's value."""
        pa = self.parents[v]
        code = np.zeros(len(self.S), dtype=np.int64)
        for j, p in enumerate(pa):
            bit = self.S[:, self.ax[p]].astype(np.int64)
            if override and p in override:
                bit = np.full(len(self.S), int(override[p]), dtype=np.int64)
            code = code * 2 + bit
        return self.offset[v] + code

    def joint(self, theta, fixed=None, override=None):
        """P over all states. fixed: {node: value} (do: the node's factor becomes the indicator of that value).
        override: {node: {parent: value}} replaces a parent's value inside that node's CPT lookup (edge g-formula)."""
        p = np.ones(len(self.S))
        for v in self.order:
            s = self.S[:, self.ax[v]]
            if fixed and v in fixed:
                p = p * (s == int(fixed[v]))
                continue
            t = theta[self.idx(v, (override or {}).get(v))]
            p = p * np.where(s == 1, t, 1.0 - t)
        return p

    def mask(self, assign):
        m = np.ones(len(self.S), dtype=bool)
        for v, val in assign.items():
            m &= self.S[:, self.ax[v]] == int(val)
        return m

    def prob(self, theta, target, cond=None, fixed=None, override=None, p=None):
        p = self.joint(theta, fixed, override) if p is None else p
        mc = self.mask(cond or {})
        den = p[mc].sum()
        return float(p[mc & self.mask(target)].sum() / den) if den > 0 else float("nan")


# ------------------------------------------------------------------------------------------------- estimands
def ate(g: Graph, y: str, yv: int, x: str, a: int, b: int):
    return lambda th: g.prob(th, {y: yv}, fixed={x: a}) - g.prob(th, {y: yv}, fixed={x: b})


def cde(g: Graph, y: str, yv: int, do_a: Dict[str, int], do_b: Dict[str, int]):
    return lambda th: g.prob(th, {y: yv}, fixed=do_a) - g.prob(th, {y: yv}, fixed=do_b)


def _p_cf_given(g: Graph, th, y, yv, x, a, c):
    """P(Y_{x=a} = yv | X = c) in a Markovian model: sum over the parents z of X of P(yv | do(x=a), z) P(z | X=c)."""
    pa = g.parents[x]
    if not pa:
        return g.prob(th, {y: yv}, fixed={x: a})
    pobs = g.joint(th)
    pdo = g.joint(th, fixed={x: a})
    tot = 0.0
    for z in itertools.product((0, 1), repeat=len(pa)):
        zd = dict(zip(pa, z))
        pz = g.prob(th, zd, {x: c}, p=pobs)
        if pz > 0:
            tot += g.prob(th, {y: yv}, zd, p=pdo) * pz
    return tot


def ett(g: Graph, y: str, yv: int, x: str, a: int, b: int, c: int):
    """E[1(Y_{x=a} = yv) - 1(Y_{x=b} = yv) | X = c]."""
    return lambda th: _p_cf_given(g, th, y, yv, x, a, c) - _p_cf_given(g, th, y, yv, x, b, c)


def nested(g: Graph, th, y, yv, x, xa, xb):
    """P(Y_{x=xa, M_{x=xb}} = yv), M every mediator from x to y: the edge g-formula (Markovian). Mediators see
    x = xb in their CPTs; every other node sees x = xa."""
    med = set(g.mediators(x, y))
    override = {w: {x: (xb if w in med else xa)} for w in g.children(x)}
    return g.prob(th, {y: yv}, fixed={x: xa}, override=override)


def nde(g: Graph, y: str, yv: int, x: str, a: int, b: int, m: int):
    """NDE = P(Y_{a, M_m}) - P(Y_{b, M_m}) (CaLM's mediated form: [P(y|x=a,..)-P(y|x=b,..)] P(M|x=m,..))."""
    return lambda th: nested(g, th, y, yv, x, a, m) - nested(g, th, y, yv, x, b, m)


def nie(g: Graph, y: str, yv: int, x: str, h: int, a: int, b: int):
    """NIE = P(Y_{h, M_a}) - P(Y_{h, M_b}) (CaLM's form: P(y|x=h,..) [P(M|x=a,..) - P(M|x=b,..)])."""
    return lambda th: nested(g, th, y, yv, x, h, a) - nested(g, th, y, yv, x, h, b)


# ------------------------------------------------------------------------------------------------- the search
@dataclass
class Printed:
    target: Dict[str, int]
    cond: Dict[str, int]
    value: float
    text: str = ""


def residuals(g: Graph, th, printed: Sequence[Printed]):
    p = g.joint(th)
    return np.array([g.prob(th, q.target, q.cond, p=p) - q.value for q in printed])


def _random_theta(g, rng):
    return rng.uniform(0.05, 0.95, g.K)


def feasible_points(g: Graph, printed, rng, n=N_FEAS, tol=FEAS_TOL):
    """Models that print the numbers exactly (least squares from random starts). Returns (points, best max|r|)."""
    pts, best = [], np.inf
    bounds = (np.full(g.K, EPS), np.full(g.K, 1 - EPS))
    for _ in range(n):
        th0 = _random_theta(g, rng)
        if not printed:
            pts.append(th0)
            best = 0.0
            continue
        sol = least_squares(lambda th: residuals(g, th, printed), th0, bounds=bounds, xtol=1e-15, ftol=1e-15,
                            gtol=1e-15, max_nfev=2000)
        r = float(np.max(np.abs(residuals(g, sol.x, printed))))
        best = min(best, r)
        if r <= tol:
            pts.append(sol.x)
    return pts, best


def _optimize(g, f, printed, th0, sign, slack):
    """Minimise sign * f over models printing the numbers (slack 0: equalities; > 0: |r| <= slack)."""
    if slack == 0:
        cons = [{"type": "eq", "fun": lambda th: residuals(g, th, printed)}] if printed else []
    else:
        cons = [{"type": "ineq", "fun": lambda th: slack - np.abs(residuals(g, th, printed))}] if printed else []
    sol = minimize(lambda th: sign * f(th), th0, method="SLSQP", bounds=[(EPS, 1 - EPS)] * g.K, constraints=cons,
                   options=dict(maxiter=400, ftol=1e-12))
    return sol.x


def effect_range(g: Graph, f: Callable, printed, starts, slack=0.0, tol=FEAS_TOL):
    """(min witness, max witness): the models found with the lowest and highest effect that print the numbers
    (within tol of the equalities, or within slack + tol). Each is (effect, theta) or None."""
    lo = hi = None
    for th0 in starts:
        for sign in (1.0, -1.0):
            th = _optimize(g, f, printed, th0, sign, slack)
            r = np.max(np.abs(residuals(g, th, printed))) if printed else 0.0
            if r > slack + tol:
                continue
            e = f(th)
            if not np.isfinite(e):
                continue
            if sign > 0 and (lo is None or e < lo[0]):
                lo = (float(e), th)
            if sign < 0 and (hi is None or e > hi[0]):
                hi = (float(e), th)
    return lo, hi


def analyse(g: Graph, f: Callable, printed: Sequence[Printed], seed: int = 0, rounding: float = 5e-5,
            verify: Optional[Callable] = None):
    """C1, C3 or neither, with witnesses. verify(theta, slack) -> (max printed residual, effect) re-computes a
    witness by an independent code path (the frozen CLadder Model class); a witness counts only if it passes."""
    rng = np.random.default_rng(seed)
    pts, best = feasible_points(g, printed, rng)
    out = dict(feasible=bool(pts), feas_residual=float(best), status=None)
    if not pts:
        out["status"] = "no model prints the numbers"
        return out
    starts = pts[:N_OPT]
    lo, hi = effect_range(g, f, printed, starts, slack=0.0)
    out.update(exact_range=[None if lo is None else lo[0], None if hi is None else hi[0]])

    def checked(w, slack):
        if w is None:
            return None
        if verify is None:
            return w[0]
        r, e = verify(w[1], slack)
        return e if r <= slack + FEAS_TOL and np.sign(e) == np.sign(w[0]) else None

    if lo and hi and lo[0] <= -MARGIN and hi[0] >= MARGIN:
        el, eh = checked(lo, 0.0), checked(hi, 0.0)
        if el is not None and eh is not None:
            out.update(status="C1", witnesses=[lo[1].tolist(), hi[1].tolist()], witness_effects=[el, eh])
            return out
        out["unverified_c1"] = True
    lo3, hi3 = effect_range(g, f, printed, starts, slack=rounding)
    out.update(rounding_range=[None if lo3 is None else lo3[0], None if hi3 is None else hi3[0]])
    if lo3 and hi3 and lo3[0] < -1e-12 and hi3[0] > 1e-12:
        el, eh = checked(lo3, rounding), checked(hi3, rounding)
        if el is not None and eh is not None:
            out.update(status="C3", witnesses=[lo3[1].tolist(), hi3[1].tolist()], witness_effects=[el, eh])
            return out
    out["status"] = "none"
    return out
