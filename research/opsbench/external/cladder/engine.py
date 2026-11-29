"""Exact enumeration engine for CLadder's binary causal models.

Terms used below:
- model: a set of binary variables, each with a conditional probability
  table (CPT) giving P(var = 1 | parents).
- exact enumeration: list all 2^n joint assignments (n <= 5 here) and add up
  their probabilities. No approximation.
- generator procedure: the steps CLadder's own code uses to compute an answer
  (for example its effect-of-treatment-on-the-treated recipe). We re-implement
  each procedure step by step, but every probability inside it is computed by
  exact enumeration instead of the pomegranate library.

Citations are to the CLadder repo at commit 3d2d1169
(D:/worldparts-data/external/cladder-repo).
"""
from __future__ import annotations

import itertools
import re
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Tuple

import numpy as np

CUT = 0.005  # the near-zero cut used by every numeric answer rule (see answer_* below)


# ---------------------------------------------------------------------------
# Model
# ---------------------------------------------------------------------------

_PARAM_KEY = re.compile(r'^p\((\w+)(?:\s*\|\s*(.*))?\)$')


@dataclass
class Model:
    """A binary causal model. `order` is a topological order of the variables."""
    order: List[str]
    parents: Dict[str, Tuple[str, ...]]
    cpt: Dict[str, np.ndarray]  # shape (2,)*len(parents): P(var=1 | parents)
    _joint: Optional[np.ndarray] = field(default=None, repr=False, compare=False)

    @classmethod
    def from_params(cls, params: Dict[str, object]) -> 'Model':
        """Build from a meta-model `params` dict, e.g. {'p(X)': 0.7, 'p(Y | X)': [..]}.

        The key order of `params` is the generator's topological order
        (generator.py:336 writes `{str(v): v.param.tolist() for v in model.variables()}`),
        and the parent order inside each key is the CPT axis order
        (bayes.py:90-91 `__str__`, bayes.py:249-253 table layout).
        """
        order, parents, cpt = [], {}, {}
        for key, val in params.items():
            m = _PARAM_KEY.match(key.strip())
            if not m:
                raise ValueError(f'cannot parse parameter key {key!r}')
            var = m.group(1)
            pa = tuple(p.strip() for p in m.group(2).split(',')) if m.group(2) else ()
            arr = np.asarray(val, dtype=float).reshape((2,) * len(pa)) if pa else \
                np.asarray(val, dtype=float).reshape(())
            order.append(var)
            parents[var] = pa
            cpt[var] = arr
        return cls(order, parents, cpt)

    def copy(self) -> 'Model':
        return Model(list(self.order), dict(self.parents), {k: np.array(v, dtype=float) for k, v in self.cpt.items()})

    def to_params(self) -> Dict[str, object]:
        out = {}
        for v in self.order:
            pa = self.parents[v]
            key = f'p({v} | {", ".join(pa)})' if pa else f'p({v})'
            out[key] = self.cpt[v].tolist() if pa else float(self.cpt[v])
        return out

    # --- parameter vector view (used by the witness searches) -------------
    def flat(self) -> np.ndarray:
        return np.concatenate([np.atleast_1d(self.cpt[v]).ravel() for v in self.order])

    def with_flat(self, theta: Sequence[float]) -> 'Model':
        m = self.copy()
        i = 0
        for v in self.order:
            k = 2 ** len(self.parents[v])
            chunk = np.asarray(theta[i:i + k], dtype=float)
            m.cpt[v] = chunk.reshape((2,) * len(self.parents[v])) if self.parents[v] else chunk.reshape(())
            i += k
        return m

    def flat_index(self, var: str, bits: Tuple[int, ...] = ()) -> int:
        i = 0
        for v in self.order:
            if v == var:
                if not bits:
                    return i
                return i + int(''.join(map(str, bits)), 2)
            i += 2 ** len(self.parents[v])
        raise KeyError(var)

    def sources(self) -> List[str]:
        """Variables without parents, in topological order (bayes.py:99-103 source_variables)."""
        return [v for v in self.order if not self.parents[v]]

    # --- joint distribution ------------------------------------------------
    def joint(self) -> np.ndarray:
        """Joint P over all variables as an array of shape (2,)*n, axes in `order`."""
        if self._joint is not None:
            return self._joint
        n = len(self.order)
        ax = {v: i for i, v in enumerate(self.order)}
        J = np.ones((2,) * n)
        for v in self.order:
            pa = self.parents[v]
            p1 = self.cpt[v]
            fac = np.stack([1.0 - p1, p1], axis=0)  # axes: (v, *pa)
            src_axes = [ax[v]] + [ax[p] for p in pa]
            # reorder fac axes into increasing global-axis order, then broadcast
            perm = np.argsort(src_axes)
            fac = np.transpose(fac, perm)
            shape = [1] * n
            for a in sorted(src_axes):
                shape[a] = 2
            J = J * fac.reshape(shape)
        self._joint = J
        return J

    def prob(self, **event: int) -> float:
        J = self.joint()
        idx = tuple(event[v] if v in event else slice(None) for v in self.order)
        return float(np.sum(J[idx]))

    def cond(self, target: str, **evidence: int) -> float:
        """P(target = 1 | evidence), exact."""
        den = self.prob(**evidence)
        if den <= 0:
            raise ZeroDivisionError(f'P({evidence}) = 0')
        return self.prob(**{target: 1}, **evidence) / den

    def marginals(self, **evidence: int) -> Dict[str, float]:
        """Exact replacement for bayes.py:320-324 `marginals` (pomegranate predict_proba).
        Evidence variables return their evidence value, as in the original."""
        return {v: (float(evidence[v]) if v in evidence else self.cond(v, **evidence)) for v in self.order}

    def do(self, **interventions: float) -> 'Model':
        """Soft or hard intervention: each intervened variable loses its parents and
        becomes an independent Bernoulli with the given P(=1).
        Mirrors bayes.py:458-463 (`intervene` includes IndependentBernoullis)."""
        m = self.copy()
        for v, p in interventions.items():
            m.parents[v] = ()
            m.cpt[v] = np.asarray(float(p)).reshape(())
        return m

    def descendants(self, var: str) -> List[str]:
        out, frontier = set(), {var}
        while frontier:
            nxt = {c for c in self.order for f in frontier if f in self.parents[c]}
            nxt -= out
            out |= nxt
            frontier = nxt
        return [v for v in self.order if v in out]


# ---------------------------------------------------------------------------
# Generator procedures (bayes.py). Every procedure takes an optional `marg`:
# a function (model, evidence) -> {var: P(var=1 | evidence)}. The default is exact
# enumeration (`Model.marginals`). Passing the loopy-BP replica (bp.bp_marginals)
# gives the generator-faithful value, i.e. what CLadder's own code computes.
# ---------------------------------------------------------------------------

def _exact_marg(m: Model, evidence: Dict[str, int]) -> Dict[str, float]:
    return m.marginals(**evidence)


def interventional(m: Model, interventions: Dict[str, float], conditions: Optional[Dict[str, int]] = None,
                   marg=None):
    """bayes.py:326-330."""
    return (marg or _exact_marg)(m.do(**interventions), dict(conditions or {}))


def gen_ate(m: Model, treatment='X', outcome='Y', treated=True, marg=None) -> float:
    """bayes.py:351-355."""
    d1 = interventional(m, {treatment: int(treated)}, marg=marg)
    d0 = interventional(m, {treatment: int(not treated)}, marg=marg)
    return d1[outcome] - d0[outcome]


def gen_counterfactual(m: Model, factual: Dict[str, int], action: Dict[str, float], evidence=None, marg=None):
    """bayes.py:333-348: abduct each *source* variable's marginal posterior given the
    factual evidence, then intervene with the action plus those posteriors."""
    evidence = evidence or {}
    abduction = (marg or _exact_marg)(m, {**factual, **evidence})
    sources = {s: abduction[s] for s in m.sources() if s not in action}
    return interventional(m, {**action, **sources}, evidence, marg=marg)


def gen_ett(m: Model, treatment='X', outcome='Y', treated=True, marg=None) -> float:
    """bayes.py:358-363."""
    obs = (marg or _exact_marg)(m, {treatment: int(treated)})
    cf = gen_counterfactual(m, factual={treatment: int(treated)}, action={treatment: int(not treated)}, marg=marg)
    return obs[outcome] - cf[outcome]


def find_mediators(m: Model, start: str, end: str, _not_direct=False):
    """Line-by-line replica of bayes.py:366-379 (including its generator quirks)."""
    for candidate in m.parents[end]:
        if candidate == start:
            if _not_direct:
                yield end
        else:
            path = find_mediators(m, start, candidate, _not_direct=True)
            for mediator in path:
                yield mediator
                yield from path
                if mediator != candidate:
                    yield candidate


def gen_nde(m: Model, treatment='X', outcome='Y', mediators=None, treated=True, marg=None) -> float:
    """bayes.py:388-402."""
    if mediators is None:
        mediators = list(find_mediators(m, treatment, outcome))
    if not mediators:
        return gen_ate(m, treatment, outcome, treated, marg=marg)
    do_x0 = interventional(m, {treatment: int(not treated)}, marg=marg)
    mx0 = {med: do_x0[med] for med in mediators}
    do_x1mx0 = interventional(m, {treatment: int(treated), **mx0}, marg=marg)
    return do_x1mx0[outcome] - do_x0[outcome]


def gen_nie(m: Model, treatment='X', outcome='Y', mediators=None, treated=True, marg=None) -> float:
    """bayes.py:405-418."""
    if mediators is None:
        mediators = list(find_mediators(m, treatment, outcome))
    do_x1 = interventional(m, {treatment: int(treated)}, marg=marg)
    mx1 = {med: do_x1[med] for med in mediators}
    do_x0mx1 = interventional(m, {treatment: int(not treated), **mx1}, marg=marg)
    do_x0 = interventional(m, {treatment: int(not treated)}, marg=marg)
    return do_x0mx1[outcome] - do_x0[outcome]


def gen_marginal(m: Model, outcome='Y', marg=None) -> float:
    """associative.py:109 marginal_bounds(outcome) -> P(Y=1) via `marginals()`."""
    return (marg or _exact_marg)(m, {})[outcome]


def gen_correlation(m: Model, treatment='X', outcome='Y', marg=None) -> float:
    """associative.py:244-258: P(X=1) from marginals, joints from `probability`
    (bayes.py:295-305, exact enumeration even in the original)."""
    marginal = (marg or _exact_marg)(m, {})[treatment]
    joint0 = m.prob(**{treatment: 0, outcome: 1})
    joint1 = m.prob(**{treatment: 1, outcome: 1})
    return joint1 / marginal - joint0 / (1 - marginal)


def gen_exp_away(m: Model, treatment='X', outcome='Y', collider='V3', treated=True, baseline=True,
                 marg=None) -> float:
    """associative.py:439-441."""
    mg = marg or _exact_marg
    now = mg(m, {treatment: int(treated), collider: int(baseline)})[outcome]
    prev = mg(m, {collider: int(baseline)})[outcome]
    return now - prev


def pearson_correlation(m: Model, var1='X', var2='Y', **conditions) -> float:
    """bayes.py:279-292 (shown, not graded, in collider-bias items)."""
    mg = m.marginals(**conditions)
    v1, v2 = mg[var1] * (1 - mg[var1]), mg[var2] * (1 - mg[var2])
    cov = (m.marginals(**{var2: 1}, **conditions)[var1] - m.marginals(**{var2: 0}, **conditions)[var1]) * v2
    return cov / np.sqrt(v1 * v2)


# ---------------------------------------------------------------------------
# Textbook definitions (for comparison only; the answer key uses the generator's)
# ---------------------------------------------------------------------------

def textbook_ett(m: Model, treatment='X', outcome='Y') -> float:
    """E[Y_1 - Y_0 | X=1] with independent exogenous noise per variable:
    E[Y_0 | X=1] = sum_nd P(nd | X=1) E[Y | do(X=0), nd], nd = all non-descendants of X."""
    desc = set(m.descendants(treatment))
    nd = [v for v in m.order if v != treatment and v not in desc]
    obs = m.cond(outcome, **{treatment: 1})
    mx = m.do(**{treatment: 0})
    tot = 0.0
    for bits in itertools.product((0, 1), repeat=len(nd)):
        ev = dict(zip(nd, bits))
        w = m.prob(**ev, **{treatment: 1}) / m.prob(**{treatment: 1})
        if w == 0:
            continue
        tot += w * mx.cond(outcome, **ev)
    return obs - tot


def _pre_treatment(m: Model, treatment: str) -> List[str]:
    desc = set(m.descendants(treatment))
    return [v for v in m.order if v != treatment and v not in desc]


def textbook_nde(m: Model, treatment='X', outcome='Y', mediators=None) -> float:
    """Pearl's natural direct effect E[Y_{1, M_0}] - E[Y_0], all variables explicit:
    sum_c P(c) sum_mv P(M=mv | do(x0), c) [E(Y | do(x1, mv), c) - E(Y | do(x0, mv), c)],
    c = non-descendants of X."""
    if mediators is None:
        mediators = list(dict.fromkeys(find_mediators(m, treatment, outcome)))
    c = _pre_treatment(m, treatment)
    tot = 0.0
    for cb in itertools.product((0, 1), repeat=len(c)):
        cev = dict(zip(c, cb))
        pc = m.prob(**cev)
        if pc == 0:
            continue
        d0 = m.do(**{treatment: 0})
        for mb in itertools.product((0, 1), repeat=len(mediators)):
            mev = dict(zip(mediators, mb))
            pm = d0.prob(**mev, **cev) / d0.prob(**cev)
            y1 = m.do(**{treatment: 1}, **mev).cond(outcome, **cev)
            y0 = m.do(**{treatment: 0}, **mev).cond(outcome, **cev)
            tot += pc * pm * (y1 - y0)
    return tot


def textbook_nie(m: Model, treatment='X', outcome='Y', mediators=None) -> float:
    """E[Y_{0, M_1}] - E[Y_0] = sum_c P(c) sum_mv [P(mv | do x1, c) - P(mv | do x0, c)] E(Y | do(x0, mv), c)."""
    if mediators is None:
        mediators = list(dict.fromkeys(find_mediators(m, treatment, outcome)))
    c = _pre_treatment(m, treatment)
    tot = 0.0
    d1, d0 = m.do(**{treatment: 1}), m.do(**{treatment: 0})
    for cb in itertools.product((0, 1), repeat=len(c)):
        cev = dict(zip(c, cb))
        pc = m.prob(**cev)
        if pc == 0:
            continue
        for mb in itertools.product((0, 1), repeat=len(mediators)):
            mev = dict(zip(mediators, mb))
            p1 = d1.prob(**mev, **cev) / d1.prob(**cev)
            p0 = d0.prob(**mev, **cev) / d0.prob(**cev)
            y0 = m.do(**{treatment: 0}, **mev).cond(outcome, **cev)
            tot += pc * (p1 - p0) * y0
    return tot


# ---------------------------------------------------------------------------
# Answer rules, transcribed from the generator. Each returns 'yes', 'no' or 'unknown'.
# `polarity` is the boolean the question template was filled with.
# ---------------------------------------------------------------------------

_ANS = {-1: 'no', 0: 'unknown', 1: 'yes'}


def _sign(lb: float, ub: float) -> Optional[int]:
    return None if lb * ub <= 0 else (1 if ub > 0 else -1)


def answer_ate(v: float, polarity: bool, result: bool = True, cut: float = CUT) -> str:
    """interventional.py:125-136 (lb = ub = v because bounds are points, bayes.py:423-425)."""
    sign = _sign(v, v)
    if sign is None:
        a = 0
    elif abs(v) < cut:
        a = -1
    else:
        a = sign * (-1) ** (1 - int(result) + 1 - int(polarity))
    return _ANS[a]


def answer_ett(v: float, polarity: bool, result: bool = True, cut: float = CUT) -> str:
    """ett.py:104-115. Note the extra (-1): 'more likely ... if not treated' is yes iff ETT < 0."""
    sign = _sign(v, v)
    if sign is None:
        a = 0
    elif abs(v) < cut:
        a = -1
    else:
        a = sign * (-1) ** (1 + 1 - int(result) + 1 - int(polarity))
    return _ANS[a]


def answer_mediation(v: float, polarity: bool, cut: float = CUT) -> str:
    """mediators.py:65-73 (NDE and NIE)."""
    sign = _sign(v, v)
    if sign is None or abs(v) < cut:
        a = -1
    else:
        a = sign * (-1) ** (1 - int(polarity))
    return _ANS[a]


def answer_marginal(p: float, polarity: bool, treated: bool = True, cut: float = CUT) -> str:
    """associative.py:109-120. The cut is applied to P(Y=1) itself (abs(lb) < 0.005),
    not to 2P(Y=1)-1, so in practice the decision is P(Y=1) > 0.5."""
    slb = 2 * p - 1
    sign = _sign(slb, slb)
    if sign is None or abs(p) < cut:
        a = -1
    else:
        a = sign * (-1) ** (1 - int(polarity) + 1 - int(treated))
    return _ANS[a]


def answer_correlation(v: float, polarity: bool, treated: bool = True, result: bool = True,
                       cut: float = CUT) -> str:
    """associative.py:260-268."""
    sign = None if v == 0 else (1 if v > 0 else -1)
    if sign is None or abs(v) < cut:
        a = -1
    else:
        a = sign * (-1) ** (1 - int(polarity) + 1 - int(treated) + 1 - int(result))
    return _ANS[a]


def answer_exp_away(v: float, polarity: bool, result: bool = True, cut: float = CUT) -> str:
    """associative.py:443-449. No near-zero cut: only the sign matters (`cut` is ignored)."""
    base = 0 if v == 0 else (1 if v > 0 else -1)
    a = base * (-1) ** (polarity ^ result)
    return _ANS[a]


def answer_collider_bias(polarity: bool) -> str:
    """interventional.py:429-431: answer = (-1)**polarity, independent of any number."""
    return _ANS[(-1) ** int(polarity)]


# query type -> (estimand function, answer function)
ESTIMANDS = {
    'ate': gen_ate,
    'ett': gen_ett,
    'nde': gen_nde,
    'nie': gen_nie,
    'marginal': gen_marginal,
    'correlation': gen_correlation,
    'exp_away': gen_exp_away,
}
TEXTBOOK = {
    'ate': gen_ate,  # the generator's ATE is the textbook interventional contrast
    'ett': textbook_ett,
    'nde': textbook_nde,
    'nie': textbook_nie,
    'marginal': gen_marginal,
    'correlation': gen_correlation,
    'exp_away': gen_exp_away,
}
ANSWERS = {
    'ate': answer_ate,
    'ett': answer_ett,
    'nde': answer_mediation,
    'nie': answer_mediation,
    'marginal': answer_marginal,
    'correlation': answer_correlation,
    'exp_away': answer_exp_away,
}


def estimand(qt: str, m: Model, textbook: bool = False, marg=None) -> float:
    """The generator's estimand (or the textbook one). `marg` selects the inference used
    inside the generator's procedure (default exact); textbook values are always exact."""
    if textbook:
        return TEXTBOOK[qt](m)
    return ESTIMANDS[qt](m, marg=marg)


def answer(qt: str, value: float, polarity: bool, cut: float = CUT) -> str:
    """The generator's yes/no rule. `cut` moves the near-zero cut (sensitivity analysis only)."""
    if qt == 'marginal':
        return answer_marginal(value, polarity, cut=cut)
    if qt in ('nde', 'nie'):
        return answer_mediation(value, polarity, cut=cut)
    return ANSWERS[qt](value, polarity, cut=cut)


def label_direction(qt: str, polarity: bool) -> int:
    """+1 if 'yes' needs a large positive value, -1 if it needs a large negative value."""
    d = 1 if polarity else -1
    return -d if qt == 'ett' else d


def threshold(qt: str) -> float:
    """Where the label boundary sits on the estimand's scale (for range checks)."""
    if qt == 'marginal':
        return 0.5
    return 0.0


def cut(qt: str) -> float:
    """Width of the 'no' zone around the boundary used by each rule."""
    if qt in ('exp_away', 'marginal'):
        return 0.0
    return CUT


# ---------------------------------------------------------------------------
# Number formatting used in prompts
# ---------------------------------------------------------------------------

def fmt_pct(x: float) -> str:
    """The prompt's number format: Python format spec '.0%'
    (base.py:553-581 mechanism templates; associative.py:21-23, 176-178, 339-346)."""
    return format(float(x), '.0%')


def pct_int(x: float) -> int:
    return int(fmt_pct(x)[:-1])


def pct_interval(k: int) -> Tuple[float, float]:
    """Closed over-approximation of {x in [0,1] : fmt_pct(x) == f'{k}%'}."""
    return max(0.0, (k - 0.5) / 100.0), min(1.0, (k + 0.5) / 100.0)


def fmt2(x: float) -> str:
    """Two-decimal format used in reasoning lines (causal.py:100-105, util.py:60)."""
    return f'{x:.2f}'
