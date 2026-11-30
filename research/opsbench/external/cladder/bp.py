"""A library-free replica of loopy belief propagation (BP), used only to test the
hypothesis that the released answer key was computed with approximate inference.

Belief propagation passes messages between variables and the conditional tables
that mention them. On graphs without undirected cycles it is exact; on graphs with
cycles ('loopy' graphs) it is an approximation. CLadder computes every marginal and
conditional with pomegranate 0.14.8 `BayesianNetwork.predict_proba`
(bayes.py:320-324; requirements.txt pins pomegranate==0.14.8). We do not have that
library; this module implements plain sum-product BP with a flooding schedule and
uniform initial messages, run to convergence. If the keys match this replica on
loopy graphs (and match exact enumeration on loop-free graphs), the hypothesis is
supported; it is not proven, because we cannot run the original library.
"""
from __future__ import annotations

import itertools
from typing import Dict

import numpy as np

from engine import Model


def _factor_tables(m: Model):
    """One factor per variable: table over (var, *parents) with axes in that order."""
    facs = []
    for v in m.order:
        pa = m.parents[v]
        p1 = np.asarray(m.cpt[v], dtype=float)
        tab = np.stack([1.0 - p1, p1], axis=0)
        facs.append(((v,) + tuple(pa), tab))
    return facs


def bp_marginals(m: Model, evidence: Dict[str, int] | None = None, max_iter: int = 10000,
                 tol: float = 1e-15) -> Dict[str, float]:
    """P_BP(var = 1 | evidence) for every variable (evidence variables return their value)."""
    evidence = evidence or {}
    facs = _factor_tables(m)
    unary = {v: np.ones(2) for v in m.order}
    for v, val in evidence.items():
        unary[v] = np.array([1.0 - val, float(val)])
    # messages: f->v and v->f, keyed by (factor index, var)
    f2v = {(i, v): np.full(2, 0.5) for i, (sc, _) in enumerate(facs) for v in sc}
    v2f = {(i, v): np.full(2, 0.5) for i, (sc, _) in enumerate(facs) for v in sc}
    nbrs = {v: [i for i, (sc, _) in enumerate(facs) if v in sc] for v in m.order}
    for _ in range(max_iter):
        new_v2f = {}
        for (i, v) in v2f:
            msg = unary[v].copy()
            for j in nbrs[v]:
                if j != i:
                    msg = msg * f2v[(j, v)]
            s = msg.sum()
            new_v2f[(i, v)] = msg / s if s > 0 else np.full(2, 0.5)
        new_f2v = {}
        for i, (sc, tab) in enumerate(facs):
            for k, v in enumerate(sc):
                t = tab
                # multiply incoming messages of the other variables, then sum them out
                for kk, u in enumerate(sc):
                    if kk == k:
                        continue
                    shape = [1] * len(sc)
                    shape[kk] = 2
                    t = t * new_v2f[(i, u)].reshape(shape)
                axes = tuple(kk for kk in range(len(sc)) if kk != k)
                msg = t.sum(axis=axes) if axes else t
                s = msg.sum()
                new_f2v[(i, v)] = msg / s if s > 0 else np.full(2, 0.5)
        delta = max(np.max(np.abs(new_f2v[key] - f2v[key])) for key in f2v)
        f2v, v2f = new_f2v, new_v2f
        if delta < tol:
            break
    out = {}
    for v in m.order:
        if v in evidence:
            out[v] = float(evidence[v])
            continue
        b = unary[v].copy()
        for j in nbrs[v]:
            b = b * f2v[(j, v)]
        out[v] = float(b[1] / b.sum())
    return out


def bp_cond(m: Model, var: str, evidence: Dict[str, int]) -> float:
    return bp_marginals(m, evidence)[var]


_BP_EXACT_CACHE: Dict[tuple, bool] = {}


def bp_equals_exact(m: Model, var: str, evidence: Dict[str, int], trials: int = 25) -> bool:
    """Whether BP gives the exact answer for this query on this graph *for every
    parameter value*, judged on `trials` random parameter draws (deterministic seed).
    Only used to skip BP where it provably cannot matter (speed); the decision is
    cached per (graph structure, query)."""
    key = (tuple((v, m.parents[v]) for v in m.order), var, tuple(sorted(evidence.items())))
    if key not in _BP_EXACT_CACHE:
        rng = np.random.default_rng(12345)
        ok = True
        for _ in range(trials):
            th = rng.uniform(0.05, 0.95, size=m.flat().size)
            mm = m.with_flat(th)
            if abs(bp_cond(mm, var, evidence) - mm.cond(var, **evidence)) > 1e-12:
                ok = False
                break
        _BP_EXACT_CACHE[key] = ok
    return _BP_EXACT_CACHE[key]


def faithful_cond(m: Model, var: str, evidence: Dict[str, int]) -> float:
    """P(var=1 | evidence) as the generator computed it: BP where BP differs from exact
    on this graph and query, exact enumeration otherwise."""
    if bp_equals_exact(m, var, evidence):
        return m.cond(var, **evidence)
    return bp_cond(m, var, evidence)


# ---- the generator's procedures with BP in place of exact inference -----------

def _interventional(m: Model, interventions, conditions=None):
    return bp_marginals(m.do(**interventions), conditions or {})


def bp_ate(m: Model):
    return _interventional(m, {'X': 1})['Y'] - _interventional(m, {'X': 0})['Y']


def bp_ett(m: Model):
    obs = bp_marginals(m, {'X': 1})
    sources = {s: obs[s] for s in m.sources() if s != 'X'}
    cf = _interventional(m, {'X': 0, **sources})
    return obs['Y'] - cf['Y']


def bp_nde(m: Model, mediators):
    do_x0 = _interventional(m, {'X': 0})
    mx0 = {k: do_x0[k] for k in mediators}
    return _interventional(m, {'X': 1, **mx0})['Y'] - do_x0['Y']


def bp_nie(m: Model, mediators):
    do_x1 = _interventional(m, {'X': 1})
    mx1 = {k: do_x1[k] for k in mediators}
    do_x0 = _interventional(m, {'X': 0})
    return _interventional(m, {'X': 0, **mx1})['Y'] - do_x0['Y']


def bp_groundtruth(m: Model, mediators) -> Dict[str, float]:
    """The meta-model `groundtruth` block (generator.py:340-348), recomputed with BP."""
    mg = bp_marginals(m)
    out = {
        'ATE(Y | X)': bp_ate(m),
        'ETT(Y | X)': bp_ett(m),
        'NDE(Y | X)': bp_nde(m, mediators) if mediators else bp_ate(m),
        'NIE(Y | X)': bp_nie(m, mediators),
        'P(Y=1 | X=1)': bp_marginals(m, {'X': 1})['Y'],
        'P(Y=1 | X=0)': bp_marginals(m, {'X': 0})['Y'],
    }
    for k, v in mg.items():
        out[f'P({k}=1)'] = v
    return out


def forward_marginals(m: Model, clamp: Dict[str, int] | None = None) -> Dict[str, float]:
    """One forward pass in topological order. Each variable's P(=1) is its table averaged
    over the product of its parents' values from the same pass, i.e. the parents are
    treated as independent. Variables in `clamp` are fixed to their value.

    Why this equals BP when every evidence variable is a source (or there is no
    evidence): with no evidence at or below a variable, every message that a table
    sends up to a parent is constant, so BP reduces to this forward pass."""
    clamp = clamp or {}
    p: Dict[str, float] = {}
    for v in m.order:
        if v in clamp:
            p[v] = float(clamp[v])
            continue
        pa = m.parents[v]
        if not pa:
            p[v] = float(m.cpt[v])
            continue
        tot = 0.0
        for bits in itertools.product((0, 1), repeat=len(pa)):
            w = 1.0
            for u, b in zip(pa, bits):
                w *= p[u] if b else 1.0 - p[u]
            tot += w * float(m.cpt[v][bits])
        p[v] = tot
    return p


def fast_gen_marginals(m: Model, evidence: Dict[str, int] | None = None) -> Dict[str, float]:
    """Fast stand-in for `bp_marginals`, used only inside witness searches.

    Rule: if every evidence variable is a source (a variable without parents), BP is the
    forward pass above; otherwise the evidence in every CLadder query cuts all loops and
    BP is exact. tests/test_readings.py checks that this equals `bp_marginals` on every
    rendering and every generator procedure that CLadder uses, on released and random
    models. Every witness is still judged with `bp_marginals` (witness.verify)."""
    evidence = evidence or {}
    if all(not m.parents[v] for v in evidence):
        return forward_marginals(m, evidence)
    return m.marginals(**evidence)


def fast_gen_cond(m: Model, var: str, evidence: Dict[str, int]) -> float:
    return fast_gen_marginals(m, evidence)[var]


def bp_marg(m: Model, evidence: Dict[str, int] | None = None) -> Dict[str, float]:
    """`bp_marginals` with the (model, evidence) signature used by engine procedures."""
    return bp_marginals(m, evidence or {})


def forward_independent_parents(m: Model) -> Dict[str, float]:
    """Closed form of BP's fixed point without evidence: each variable's marginal is
    its CPT averaged over the product of its parents' marginals (parents treated as
    independent). Used as a cross-check of `bp_marginals` with no evidence."""
    p = {}
    for v in m.order:
        pa = m.parents[v]
        tot = 0.0
        for bits in itertools.product((0, 1), repeat=len(pa)):
            w = 1.0
            for u, b in zip(pa, bits):
                w *= p[u] if b else 1 - p[u]
            tot += w * float(m.cpt[v][bits] if pa else m.cpt[v])
        p[v] = tot
    return p
