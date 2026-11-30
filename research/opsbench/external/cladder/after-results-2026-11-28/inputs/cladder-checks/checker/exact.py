"""Standalone exact engine for CLadder's yes/no causal models (standard library + numpy).

What it does:
- builds a world (one hidden model) from a `params` dict as stored in
  `cladder-v1-meta-models.json` or in a witness file;
- computes every probability exactly, by adding up all 2^n joint states of the world
  (n is at most 4 in CLadder, so at most 16 states);
- re-implements your estimand recipes step by step (`causalbenchmark/graphs/bayes.py`,
  lines 326-418, repository commit 3d2d1169), the textbook natural effects (for
  comparison on the arrowhead graph), your yes/no answer rules, the list of quantities
  each prompt prints, the '.0%' number format, and the parameter ranges your builders
  can produce (the "support").

Every recipe takes `computation`:
- 'exact': every marginal inside the recipe is computed exactly;
- 'gen'  : every marginal inside the recipe is computed with loopy belief propagation
           (our replica of pomegranate's `predict_proba`, see loopy_bp.py), i.e. what
           your code computes.

Citations are to the CLadder repository at commit 3d2d1169.
"""
from __future__ import annotations

import itertools
import re
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional, Tuple

import numpy as np

CUT = 0.005  # the near-zero cut of the answer rules: an effect smaller than this in size is "no"

NUMERIC_TYPES = ('ate', 'ett', 'nde', 'nie', 'marginal', 'correlation', 'exp_away')


# ---------------------------------------------------------------------------
# World (hidden model)
# ---------------------------------------------------------------------------

_PARAM_KEY = re.compile(r'^p\((\w+)(?:\s*\|\s*(.*))?\)$')


@dataclass
class Model:
    """A world: yes/no variables, each with a table P(var = 1 | parents).
    `order` is a topological order (the key order of `params`)."""
    order: List[str]
    parents: Dict[str, Tuple[str, ...]]
    cpt: Dict[str, np.ndarray]  # shape (2,)*len(parents)
    _joint: Optional[np.ndarray] = field(default=None, repr=False, compare=False)

    @classmethod
    def from_params(cls, params: Dict[str, object]) -> 'Model':
        """From a `params` dict such as {'p(X)': [0.52], 'p(V2 | X)': [..], 'p(Y | X, V2)': [[..], [..]]}.
        The key order is the generator's topological order (generator.py:336), and the parent
        order inside each key is the table's axis order (bayes.py:90-91, 249-253)."""
        order, parents, cpt = [], {}, {}
        for key, val in params.items():
            m = _PARAM_KEY.match(key.strip())
            if not m:
                raise ValueError(f'cannot parse parameter key {key!r}')
            var = m.group(1)
            pa = tuple(p.strip() for p in m.group(2).split(',')) if m.group(2) else ()
            arr = np.asarray(val, dtype=float)
            arr = arr.reshape((2,) * len(pa)) if pa else arr.reshape(())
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

    def flat(self) -> np.ndarray:
        """All table entries in one vector, in `order` (the layout the support uses)."""
        return np.concatenate([np.atleast_1d(self.cpt[v]).ravel() for v in self.order])

    def flat_index(self, var: str, bits: Tuple[int, ...] = ()) -> int:
        i = 0
        for v in self.order:
            if v == var:
                return i + (int(''.join(map(str, bits)), 2) if bits else 0)
            i += 2 ** len(self.parents[v])
        raise KeyError(var)

    def sources(self) -> List[str]:
        """Variables without parents, in order (bayes.py:99-103 `source_variables`)."""
        return [v for v in self.order if not self.parents[v]]

    def edges(self) -> List[Tuple[str, str]]:
        return [(p, v) for v in self.order for p in self.parents[v]]

    # --- exact enumeration ---------------------------------------------------
    def joint(self) -> np.ndarray:
        """P of every joint state, as an array of shape (2,)*n with axes in `order`."""
        if self._joint is not None:
            return self._joint
        n = len(self.order)
        ax = {v: i for i, v in enumerate(self.order)}
        J = np.ones((2,) * n)
        for v in self.order:
            pa = self.parents[v]
            p1 = self.cpt[v]
            fac = np.stack([1.0 - p1, p1], axis=0)  # axes: (v, *parents)
            src_axes = [ax[v]] + [ax[p] for p in pa]
            fac = np.transpose(fac, np.argsort(src_axes))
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
        """Exact counterpart of bayes.py:320-324 `marginals` (pomegranate `predict_proba`).
        Evidence variables return their evidence value, as in the original."""
        return {v: (float(evidence[v]) if v in evidence else self.cond(v, **evidence)) for v in self.order}

    def do(self, **interventions: float) -> 'Model':
        """Each intervened variable loses its parents and becomes an independent yes/no
        variable with the given P(=1): 0 or 1 for a hard intervention, any value in between
        for the soft interventions of the NDE/NIE recipes (bayes.py:458-463)."""
        m = self.copy()
        for v, p in interventions.items():
            m.parents[v] = ()
            m.cpt[v] = np.asarray(float(p)).reshape(())
        return m

    def descendants(self, var: str) -> List[str]:
        out, frontier = set(), {var}
        while frontier:
            nxt = {c for c in self.order for f in frontier if f in self.parents[c]} - out
            out |= nxt
            frontier = nxt
        return [v for v in self.order if v in out]


# ---------------------------------------------------------------------------
# Your recipes (bayes.py). `marg(model, evidence)` returns {var: P(var=1 | evidence)}.
# ---------------------------------------------------------------------------

def _exact_marg(m: Model, evidence: Dict[str, int]) -> Dict[str, float]:
    return m.marginals(**evidence)


def marg_fn(computation: str) -> Callable:
    if computation == 'exact':
        return _exact_marg
    if computation == 'gen':
        from loopy_bp import bp_marg  # noqa: WPS433 (local import: loopy_bp imports Model)
        return bp_marg
    raise ValueError(f'unknown computation {computation!r}')


def interventional(m: Model, interventions: Dict[str, float], conditions=None, marg=_exact_marg):
    """bayes.py:326-330."""
    return marg(m.do(**interventions), dict(conditions or {}))


def gen_ate(m: Model, marg=_exact_marg, treatment='X', outcome='Y', treated=True) -> float:
    """bayes.py:351-355."""
    d1 = interventional(m, {treatment: int(treated)}, marg=marg)
    d0 = interventional(m, {treatment: int(not treated)}, marg=marg)
    return d1[outcome] - d0[outcome]


def gen_counterfactual(m: Model, factual: Dict[str, int], action: Dict[str, float], marg=_exact_marg):
    """bayes.py:333-348: each source variable's marginal given the factual evidence, then
    intervene with the action plus those marginals."""
    abduction = marg(m, dict(factual))
    sources = {s: abduction[s] for s in m.sources() if s not in action}
    return interventional(m, {**action, **sources}, marg=marg)


def gen_ett(m: Model, marg=_exact_marg, treatment='X', outcome='Y', treated=True) -> float:
    """bayes.py:358-363."""
    obs = marg(m, {treatment: int(treated)})
    cf = gen_counterfactual(m, {treatment: int(treated)}, {treatment: int(not treated)}, marg=marg)
    return obs[outcome] - cf[outcome]


def find_mediators(m: Model, start: str, end: str, _not_direct=False):
    """Line-by-line copy of bayes.py:366-379."""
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


def gen_nde(m: Model, marg=_exact_marg, treatment='X', outcome='Y', treated=True) -> float:
    """bayes.py:388-402: q = P(mediators | do(X=0)); NDE = P(Y=1 | do(X=1, mediators := q)) - P(Y=1 | do(X=0))."""
    mediators = list(find_mediators(m, treatment, outcome))
    if not mediators:
        return gen_ate(m, marg, treatment, outcome, treated)
    do_x0 = interventional(m, {treatment: int(not treated)}, marg=marg)
    mx0 = {med: do_x0[med] for med in mediators}
    do_x1mx0 = interventional(m, {treatment: int(treated), **mx0}, marg=marg)
    return do_x1mx0[outcome] - do_x0[outcome]


def gen_nie(m: Model, marg=_exact_marg, treatment='X', outcome='Y', treated=True) -> float:
    """bayes.py:405-418."""
    mediators = list(find_mediators(m, treatment, outcome))
    do_x1 = interventional(m, {treatment: int(treated)}, marg=marg)
    mx1 = {med: do_x1[med] for med in mediators}
    do_x0mx1 = interventional(m, {treatment: int(not treated), **mx1}, marg=marg)
    do_x0 = interventional(m, {treatment: int(not treated)}, marg=marg)
    return do_x0mx1[outcome] - do_x0[outcome]


def gen_marginal(m: Model, marg=_exact_marg, outcome='Y') -> float:
    """associative.py:109: P(Y=1) from `marginals()`."""
    return marg(m, {})[outcome]


def gen_correlation(m: Model, marg=_exact_marg, treatment='X', outcome='Y') -> float:
    """associative.py:244-258: P(X=1) from `marginals()`; the joints from `probability`
    (bayes.py:295-305), which is exact in your code too."""
    px = marg(m, {})[treatment]
    return m.prob(**{treatment: 1, outcome: 1}) / px - m.prob(**{treatment: 0, outcome: 1}) / (1 - px)


def gen_exp_away(m: Model, marg=_exact_marg, treatment='X', outcome='Y', collider='V3') -> float:
    """associative.py:439-441."""
    return marg(m, {treatment: 1, collider: 1})[outcome] - marg(m, {collider: 1})[outcome]


RECIPES = {'ate': gen_ate, 'ett': gen_ett, 'nde': gen_nde, 'nie': gen_nie,
           'marginal': gen_marginal, 'correlation': gen_correlation, 'exp_away': gen_exp_away}


# ---------------------------------------------------------------------------
# Textbook natural effects (exact; compared with your recipes on the arrowhead graph)
# ---------------------------------------------------------------------------

def _non_descendants(m: Model, treatment: str) -> List[str]:
    desc = set(m.descendants(treatment))
    return [v for v in m.order if v != treatment and v not in desc]


def textbook_ett(m: Model, treatment='X', outcome='Y') -> float:
    """E[Y_1 - Y_0 | X=1], with E[Y_0 | X=1] = sum_c P(c | X=1) E[Y | do(X=0), c],
    c = all non-descendants of X."""
    c = _non_descendants(m, treatment)
    obs = m.cond(outcome, **{treatment: 1})
    mx = m.do(**{treatment: 0})
    tot = 0.0
    for bits in itertools.product((0, 1), repeat=len(c)):
        ev = dict(zip(c, bits))
        w = m.prob(**ev, **{treatment: 1}) / m.prob(**{treatment: 1})
        if w:
            tot += w * mx.cond(outcome, **ev)
    return obs - tot


def textbook_nde(m: Model, treatment='X', outcome='Y') -> float:
    """Pearl's natural direct effect:
    sum_c P(c) sum_mv P(M=mv | do(X=0), c) [E(Y | do(X=1, M=mv), c) - E(Y | do(X=0, M=mv), c)]."""
    mediators = list(dict.fromkeys(find_mediators(m, treatment, outcome)))
    c = _non_descendants(m, treatment)
    d0 = m.do(**{treatment: 0})
    tot = 0.0
    for cb in itertools.product((0, 1), repeat=len(c)):
        cev = dict(zip(c, cb))
        pc = m.prob(**cev)
        if pc == 0:
            continue
        for mb in itertools.product((0, 1), repeat=len(mediators)):
            mev = dict(zip(mediators, mb))
            pm = d0.prob(**mev, **cev) / d0.prob(**cev)
            y1 = m.do(**{treatment: 1}, **mev).cond(outcome, **cev)
            y0 = m.do(**{treatment: 0}, **mev).cond(outcome, **cev)
            tot += pc * pm * (y1 - y0)
    return tot


def textbook_nie(m: Model, treatment='X', outcome='Y') -> float:
    """sum_c P(c) sum_mv [P(mv | do(X=1), c) - P(mv | do(X=0), c)] E(Y | do(X=0, M=mv), c)."""
    mediators = list(dict.fromkeys(find_mediators(m, treatment, outcome)))
    c = _non_descendants(m, treatment)
    d1, d0 = m.do(**{treatment: 1}), m.do(**{treatment: 0})
    tot = 0.0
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


TEXTBOOK = {'ett': textbook_ett, 'nde': textbook_nde, 'nie': textbook_nie}


def estimand(qt: str, m: Model, computation: str = 'exact', definition: str = 'generator') -> float:
    """The value behind the answer of a question of type `qt`.
    definition 'generator' = your recipe; 'textbook' = the textbook effect (exact only;
    for ate, marginal, correlation and exp_away the two are the same)."""
    if definition == 'textbook':
        if computation != 'exact':
            raise ValueError('the textbook definition is only used with exact computation')
        if qt in TEXTBOOK:
            return float(TEXTBOOK[qt](m))
    elif definition != 'generator':
        raise ValueError(f'unknown definition {definition!r}')
    return float(RECIPES[qt](m, marg_fn(computation)))


# ---------------------------------------------------------------------------
# Your yes/no answer rules. `polarity` is the boolean the question template was filled
# with (True for "increase", "more likely", "positively", "larger").
# ---------------------------------------------------------------------------

_ANS = {-1: 'no', 0: 'unknown', 1: 'yes'}


def _sign(v: float) -> Optional[int]:
    return None if v * v <= 0 else (1 if v > 0 else -1)


def answer(qt: str, v: float, polarity: bool, cut: float = CUT) -> str:
    """ate: interventional.py:125-136; ett: ett.py:104-115; nde/nie: mediators.py:65-73;
    marginal: associative.py:109-120 (the cut is applied to P(Y=1) itself, so in practice
    the rule is P(Y=1) > 0.5); correlation: associative.py:256-268; exp_away:
    associative.py:439-449 (no cut, only the sign)."""
    if qt == 'ate':
        s = _sign(v)
        a = 0 if s is None else (-1 if abs(v) < cut else s * (-1) ** (1 - int(polarity)))
    elif qt == 'ett':
        s = _sign(v)
        a = 0 if s is None else (-1 if abs(v) < cut else s * (-1) ** (1 + 1 - int(polarity)))
    elif qt in ('nde', 'nie'):
        s = _sign(v)
        a = -1 if (s is None or abs(v) < cut) else s * (-1) ** (1 - int(polarity))
    elif qt == 'marginal':
        s = _sign(2 * v - 1)
        a = -1 if (s is None or abs(v) < cut) else s * (-1) ** (1 - int(polarity))
    elif qt == 'correlation':
        s = None if v == 0 else (1 if v > 0 else -1)
        a = -1 if (s is None or abs(v) < cut) else s * (-1) ** (1 - int(polarity))
    elif qt == 'exp_away':
        base = 0 if v == 0 else (1 if v > 0 else -1)
        a = base * (-1) ** (polarity ^ True)
    else:
        raise KeyError(qt)
    return _ANS[a]


def threshold(qt: str) -> float:
    """Where the yes/no line sits on the value's scale."""
    return 0.5 if qt == 'marginal' else 0.0


def rule_has_cut(qt: str) -> bool:
    return qt not in ('marginal', 'exp_away')


# ---------------------------------------------------------------------------
# What each prompt prints, in print order (repository commit 3d2d1169):
#   ate: interventional.py:15-35; ett: ett.py:72-92; nde: mediators.py:163-182;
#   nie: mediators.py:249-268 ('P(V|A,B)' is printed as P(V=1 | A=a, B=b) for (a, b)
#   in itertools.product order, base.py:553-581); marginal: associative.py:69-73, 90-106;
#   correlation: associative.py:224-228, 244-251; exp_away: associative.py:350-361, 427-433.
# ---------------------------------------------------------------------------

GRAPH_STRUCTURE = {
    'chain': 'X->V2,V2->Y', 'fork': 'X->Y,V2->Y', 'collision': 'X->V3,Y->V3',
    'confounding': 'V1->X,V1->Y,X->Y', 'mediation': 'X->V2,X->Y,V2->Y',
    'frontdoor': 'V1->X,X->V3,V1->Y,V3->Y', 'IV': 'V1->X,V2->X,V1->Y,X->Y',
    'arrowhead': 'X->V3,V2->V3,X->Y,V2->Y,V3->Y', 'diamond': 'X->V3,X->V2,V2->Y,V3->Y',
    'diamondcut': 'V1->V3,V1->X,X->Y,V3->Y',
}
LOOP_FREE = ('chain', 'fork', 'collision')

TERMS: Dict[str, Dict[str, Optional[List[str]]]] = {
    'ate': {'chain': ['P(Y|X)'], 'fork': ['P(Y|X)'], 'collision': None,
            'confounding': ['P(Y|V1,X)', 'P(V1)'], 'mediation': ['P(Y|X)'],
            'frontdoor': ['P(V3|X)', 'P(Y|X,V3)', 'P(X)'], 'IV': ['P(Y|V2)', 'P(X|V2)'],
            'arrowhead': ['P(Y|X)'], 'diamond': ['P(Y|X)'], 'diamondcut': ['P(Y|V1,X)', 'P(V1)']},
    'ett': {'chain': ['P(Y|X)'], 'fork': ['P(Y|X)'], 'collision': None,
            'confounding': ['P(Y|V1,X)', 'P(V1)'], 'mediation': ['P(Y|X)'],
            'frontdoor': ['P(Y|X,V3)', 'P(V3|X)'], 'IV': None,
            'arrowhead': ['P(Y|X)'], 'diamond': ['P(Y|X)'], 'diamondcut': ['P(Y|X,V3)', 'P(V3|X)']},
    'nde': {'mediation': ['P(Y|X,V2)', 'P(V2|X)'], 'arrowhead': ['P(Y|X,V3)', 'P(V3|X,V2)', 'P(V2)']},
    'nie': {'chain': ['P(Y|X)'], 'mediation': ['P(Y|X,V2)', 'P(V2|X)'],
            'frontdoor': ['P(V3|X)', 'P(Y|X,V3)', 'P(X)'],
            'arrowhead': ['P(Y|X,V3)', 'P(V3|X,V2)', 'P(V2)'], 'diamond': ['P(Y|X)']},
}


@dataclass(frozen=True)
class Quantity:
    kind: str  # 'cond': P(var=1 | given); 'joint': P(var=1, given); 'param': the table entry itself
    var: str
    given: Tuple[Tuple[str, int], ...]

    @property
    def label(self) -> str:
        g = ','.join(f'{k}={v}' for k, v in self.given)
        if self.kind == 'joint':
            return f'P({self.var}=1,{g})'
        return f'P({self.var}=1|{g})' if g else f'P({self.var}=1)'


def _parse_term(term: str) -> Tuple[str, Tuple[str, ...]]:
    body = term.strip()[2:-1]
    if '|' in body:
        v, pa = body.split('|')
        return v.strip(), tuple(p.strip() for p in pa.split(','))
    return body.strip(), ()


def quantities(qt: str, graph: str) -> Optional[List[Quantity]]:
    """The quantities a prompt of type `qt` on `graph` prints, in print order."""
    if qt in TERMS:
        terms = TERMS[qt].get(graph)
        if terms is None:
            return None
        out = []
        for t in terms:
            var, pa = _parse_term(t)
            for bits in itertools.product((0, 1), repeat=len(pa)):
                out.append(Quantity('cond', var, tuple(zip(pa, bits))))
        return out
    if qt == 'marginal':
        return [Quantity('cond', 'X', ()), Quantity('cond', 'Y', (('X', 0),)), Quantity('cond', 'Y', (('X', 1),))]
    if qt == 'correlation':
        return [Quantity('cond', 'X', ()), Quantity('joint', 'Y', (('X', 0),)), Quantity('joint', 'Y', (('X', 1),))]
    if qt == 'exp_away':
        return [Quantity('param', 'X', ())] + [Quantity('cond', 'Y', (('X', i), ('V3', j)))
                                                for i, j in itertools.product((0, 1), repeat=2)]
    return None


def render(m: Model, qs: List[Quantity], computation: str = 'exact') -> List[float]:
    """The raw values behind the printed percentages. Under 'gen', conditionals come from
    loopy belief propagation; joints and table entries are exact, as in your code
    (bayes.py:295-305; base.py:553)."""
    bp = None
    if computation == 'gen':
        from loopy_bp import bp_marginals  # noqa: WPS433
        bp = bp_marginals
    elif computation != 'exact':
        raise ValueError(computation)
    out = []
    for q in qs:
        if q.kind == 'param':
            out.append(float(m.cpt[q.var]))
        elif q.kind == 'joint':
            out.append(m.prob(**{q.var: 1}, **dict(q.given)))
        elif bp is None:
            out.append(m.cond(q.var, **dict(q.given)))
        else:
            out.append(bp(m, dict(q.given))[q.var])
    return out


def graph_of(m: Model) -> str:
    """The graph name whose arrows are those of the world."""
    edges = {f'{a}->{b}' for a, b in m.edges()}
    for name, s in GRAPH_STRUCTURE.items():
        if set(s.split(',')) == edges:
            return name
    raise KeyError(sorted(edges))


# ---------------------------------------------------------------------------
# Number format
# ---------------------------------------------------------------------------

def fmt_pct(x: float) -> str:
    """The prompt's number format: Python format spec '.0%' (base.py:553-581;
    associative.py:21-23, 176-178, 339-346)."""
    return format(float(x), '.0%')


def pct_int(x: float) -> int:
    return int(fmt_pct(x)[:-1])


def pct_interval(k: int) -> Tuple[float, float]:
    """The values that print as k% (closed over-approximation): [k - 0.5, k + 0.5] %."""
    return max(0.0, (k - 0.5) / 100.0), min(1.0, (k + 0.5) / 100.0)


# ---------------------------------------------------------------------------
# Support: the parameter values your builders can produce for a question's spec
# (builders.py, commit 3d2d1169)
#   - 'random' builder (the nonsense stories): every entry Uniform[0, 1) (builders.py:137);
#   - 'difficulty' builder (builders.py:258-428): a source variable with a spec range
#     (mn, mx), or one of the bins [(0.01, 0.2), (0.4, 0.6), (0.8, 0.99)] when the spec
#     is a bin index (builders.py:265-274, 389); a variable with parents gets "gapped"
#     probabilities (builders.py:277-375): with constraint c_i per parent (+-1 means
#     +-0.2), L(bits) = sum_i c_i bits_i - min, and the reachable tables are those with
#     p(a) - p(b) >= L(a) - L(b) whenever L(a) > L(b); a variable not in the spec keeps
#     Uniform[0, 1) (bayes.py:555-559).
#   - 'box' reading: any value in (0, 1), whatever the spec.
# ---------------------------------------------------------------------------

SOURCE_BINS = [(0.01, 0.2), (0.4, 0.6), (0.8, 0.99)]
DEFAULT_GAP = 0.2
SUPPORT_MARGIN = 1e-9  # the support is an open set: stay this far inside


def _mech_gaps(parents: Tuple[str, ...], spec_node: dict) -> np.ndarray:
    cons = [spec_node.get(p, 0.0) for p in parents]
    cons = [DEFAULT_GAP * c if abs(c) == 1 else c for c in cons]
    L = np.zeros((2,) * len(parents))
    for bits in itertools.product((0, 1), repeat=len(parents)):
        L[bits] = sum(c * b for c, b in zip(cons, bits))
    return L - L.min()


def support_violations(m: Model, reading: str, builder: Optional[str], spec: Optional[dict],
                       margin: float = SUPPORT_MARGIN) -> List[str]:
    """Empty list if the world lies inside the support; otherwise what is violated.
    reading: 'own-spec' (this question's own builder and spec) or 'box'."""
    theta = m.flat()
    n = theta.size
    lo, hi = np.zeros(n), np.ones(n)
    rows = []
    if reading == 'own-spec' and builder == 'difficulty':
        spec = spec or {}
        for v in m.order:
            pa = m.parents[v]
            if v not in spec:
                continue
            if not pa:
                s = spec[v]
                if isinstance(s, int):
                    mn, mx = SOURCE_BINS[s]
                elif isinstance(s, (list, tuple)) and not isinstance(s[0], (list, tuple)):
                    mn, mx = s
                else:  # a list of ranges: one is picked at random; keep the hull
                    mn, mx = min(r[0] for r in s), max(r[1] for r in s)
                i = m.flat_index(v)
                lo[i], hi[i] = mn, mx
            else:
                L = _mech_gaps(pa, spec[v])
                cells = list(itertools.product((0, 1), repeat=len(pa)))
                for a in cells:
                    for b in cells:
                        d = L[a] - L[b]
                        if d > 1e-12:
                            rows.append((m.flat_index(v, a), m.flat_index(v, b), d, f'{v}{a} - {v}{b} >= {d:g}'))
    elif reading == 'own-spec' and builder != 'random':
        raise ValueError(f'no numeric support for builder {builder!r}')
    elif reading not in ('own-spec', 'box'):
        raise ValueError(f'unknown support reading {reading!r}')
    out = []
    for i, (x, a, b) in enumerate(zip(theta, lo, hi)):
        if not (a + margin <= x <= b - margin) and not (a == b == x):
            out.append(f'entry {i} = {x:.6g} outside ({a:.6g}, {b:.6g})')
    for ia, ib, d, txt in rows:
        if theta[ia] - theta[ib] - d < margin:
            out.append(f'gap {txt} violated ({theta[ia] - theta[ib]:.6g})')
    return out


# ---------------------------------------------------------------------------
# Prompt parsing: printed percentages and the question's polarity
# ---------------------------------------------------------------------------

PCT = re.compile(r'(?<![\w.])(\d{1,3})%')

POLARITY = {  # interventional.py:96-97, ett.py:16-18, mediators.py:113-116 and 198-200,
    # associative.py:16-17, 170-172, 322-325
    'ate': (re.compile(r'^Will .+ (increase|decrease) the chance of .+\?$'), {'increase': True, 'decrease': False}),
    'ett': (re.compile(r'would it be (more|less) likely to see .+\?$'), {'more': True, 'less': False}),
    'nde': (re.compile(r'^If we disregard the mediation effect through .+, would .+ (positively|negatively) affect .+\?$'),
            {'positively': True, 'negatively': False}),
    'nie': (re.compile(r'^Does .+ (positively|negatively) affect .+ through .+\?$'),
            {'positively': True, 'negatively': False}),
    'marginal': (re.compile(r'^Is .+ (more|less) likely than .+ overall\?$'), {'more': True, 'less': False}),
    'correlation': (re.compile(r'^Is the chance of .+ (larger|smaller) when observing .+\?$'),
                    {'larger': True, 'smaller': False}),
    'exp_away': (re.compile(r'does the chance of .+ (increase|decrease) when .+\?$'), {'increase': True, 'decrease': False}),
}


def split_question(prompt: str) -> Tuple[str, str]:
    """('given information', 'question'), split at the last '. '."""
    text = prompt.strip()
    i = text.rfind('. ')
    return (text[:i + 1], text[i + 2:]) if i >= 0 else ('', text)


def printed_numbers(prompt: str) -> List[int]:
    """The whole percentages printed before the question, in order."""
    given, _ = split_question(prompt)
    return [int(x) for x in PCT.findall(given)]


def polarity(qt: str, prompt: str) -> Optional[bool]:
    pat, words = POLARITY[qt]
    ms = list(pat.finditer(split_question(prompt)[1]))
    return words[ms[0].group(1)] if len(ms) == 1 else None
