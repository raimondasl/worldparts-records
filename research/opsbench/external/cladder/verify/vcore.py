"""Independent re-implementation for adversarial verification of the CLadder checker.

This module does NOT import any of the builder's modules (engine, data, shown, bp,
support, witness, c1, c3, structural). Everything is re-derived from the CLadder
generator source at commit 3d2d1169 (D:/worldparts-data/external/cladder-repo).

Terms:
- model: binary variables, each with a table P(var=1 | parents) (a CPT).
- exact: add up the probabilities of all 2^n joint states.
- bp: loopy belief propagation (sum-product, flooding schedule, uniform start),
  our stand-in for pomegranate 0.14.8 `predict_proba` (bayes.py:320-324).
- backend: 'exact' or 'bp'; every generator procedure below takes one.
"""
from __future__ import annotations

import itertools
import json
import re
from typing import Dict, List, Optional, Tuple

import numpy as np

REPO = 'D:/worldparts-data/external/cladder-repo'
CSV = 'D:/worldparts-data/external/cladder/full_v1.5_default.csv'
META = REPO + '/data/cladder-v1-meta-models.json'
CUT = 0.005

# ---------------------------------------------------------------------------
# Model
# ---------------------------------------------------------------------------

_KEY = re.compile(r'^p\((\w+)(?:\s*\|\s*([\w,\s]+))?\)$')


class M:
    """order: list of variable names (topological, as in the meta-model params);
    pa[v]: tuple of parents (axis order of the CPT); t[v]: ndarray of P(v=1|parents)."""

    def __init__(self, order, pa, t):
        self.order, self.pa, self.t = list(order), dict(pa), {k: np.array(v, dtype=float) for k, v in t.items()}

    @staticmethod
    def from_params(params):
        order, pa, t = [], {}, {}
        for k, v in params.items():
            g = _KEY.match(k.strip())
            var = g.group(1)
            parents = tuple(s.strip() for s in g.group(2).split(',')) if g.group(2) else ()
            order.append(var)
            pa[var] = parents
            arr = np.asarray(v, dtype=float)
            t[var] = arr.reshape((2,) * len(parents)) if parents else arr.reshape(())
        return M(order, pa, t)

    def copy(self):
        return M(self.order, self.pa, self.t)

    def p1(self, v, assign):
        return float(self.t[v][tuple(assign[p] for p in self.pa[v])]) if self.pa[v] else float(self.t[v])

    def intervene(self, **iv):
        """bayes.py:458-463: each intervened variable becomes an independent Bernoulli."""
        m = self.copy()
        for v, p in iv.items():
            m.pa[v] = ()
            m.t[v] = np.asarray(float(p)).reshape(())
        return m

    def sources(self):
        return [v for v in self.order if not self.pa[v]]

    def params_vector(self):
        return np.concatenate([np.atleast_1d(self.t[v]).ravel() for v in self.order])


# ---------------------------------------------------------------------------
# Exact inference (plain loops over all joint states)
# ---------------------------------------------------------------------------

def joint_prob(m: M, event: Dict[str, int]) -> float:
    tot = 0.0
    for bits in itertools.product((0, 1), repeat=len(m.order)):
        a = dict(zip(m.order, bits))
        if any(a[k] != v for k, v in event.items()):
            continue
        p = 1.0
        for v in m.order:
            q = m.p1(v, a)
            p *= q if a[v] == 1 else 1.0 - q
        tot += p
    return tot


def marg_exact(m: M, ev: Dict[str, int]) -> Dict[str, float]:
    z = joint_prob(m, ev)
    out = {}
    for v in m.order:
        out[v] = float(ev[v]) if v in ev else joint_prob(m, {**ev, v: 1}) / z
    return out


# ---------------------------------------------------------------------------
# Loopy belief propagation (own implementation)
# ---------------------------------------------------------------------------

def marg_bp(m: M, ev: Dict[str, int], max_iter: int = 2000, tol: float = 1e-15) -> Dict[str, float]:
    # factors: one per variable, over (v, *parents), table F[x_v, x_p...]
    facs = []
    for v in m.order:
        scope = (v,) + m.pa[v]
        p1 = m.t[v]
        F = np.stack([1.0 - p1, p1], axis=0) if m.pa[v] else np.array([1.0 - float(p1), float(p1)])
        facs.append((scope, F))
    for v, x in ev.items():  # evidence as unary indicator factors
        facs.append(((v,), np.array([1.0 - x, float(x)])))
    var_f = {v: [i for i, (s, _) in enumerate(facs) if v in s] for v in m.order}
    # messages
    mfv = {(i, v): np.ones(2) / 2 for i, (s, _) in enumerate(facs) for v in s}
    mvf = {(v, i): np.ones(2) / 2 for i, (s, _) in enumerate(facs) for v in s}
    for it in range(max_iter):
        new_fv = {}
        for i, (s, F) in enumerate(facs):
            for j, v in enumerate(s):
                T = F
                # multiply incoming var->factor messages for all other scope vars, sum them out
                for k, u in enumerate(s):
                    if u == v:
                        continue
                    shape = [1] * len(s)
                    shape[k] = 2
                    T = T * mvf[(u, i)].reshape(shape)
                axes = tuple(k for k in range(len(s)) if k != j)
                msg = T.sum(axis=axes) if axes else T
                z = msg.sum()
                new_fv[(i, v)] = msg / z if z > 0 else np.ones(2) / 2
        new_vf = {}
        for v in m.order:
            for i in var_f[v]:
                msg = np.ones(2)
                for i2 in var_f[v]:
                    if i2 != i:
                        msg = msg * new_fv[(i2, v)]
                z = msg.sum()
                new_vf[(v, i)] = msg / z if z > 0 else np.ones(2) / 2
        delta = max(max(np.abs(new_fv[k] - mfv[k]).max() for k in mfv), max(np.abs(new_vf[k] - mvf[k]).max() for k in mvf))
        mfv, mvf = new_fv, new_vf
        if delta < tol:
            break
    out = {}
    for v in m.order:
        if v in ev:
            out[v] = float(ev[v])
            continue
        b = np.ones(2)
        for i in var_f[v]:
            b = b * mfv[(i, v)]
        out[v] = float(b[1] / b.sum())
    return out


def marg(m: M, ev: Dict[str, int], backend: str) -> Dict[str, float]:
    return marg_exact(m, ev) if backend == 'exact' else marg_bp(m, ev)


# ---------------------------------------------------------------------------
# Generator procedures (bayes.py:326-418), backend-parametrised
# ---------------------------------------------------------------------------

def interventional(m, iv, ev, backend):
    return marg(m.intervene(**iv), ev or {}, backend)


def g_ate(m, backend, treated=True):
    return interventional(m, {'X': int(treated)}, {}, backend)['Y'] - interventional(m, {'X': int(not treated)}, {}, backend)['Y']


def g_ett(m, backend, treated=True):
    obs = marg(m, {'X': int(treated)}, backend)
    abd = obs  # bayes.py:346 abduction = marginals(**factual)
    srcs = {s: abd[s] for s in m.sources() if s != 'X'}
    cf = interventional(m, {'X': int(not treated), **srcs}, {}, backend)
    return obs['Y'] - cf['Y']


def find_mediators(m, start, end, _nd=False):
    """bayes.py:366-379, transcribed."""
    for cand in m.pa[end]:
        if cand == start:
            if _nd:
                yield end
        else:
            path = find_mediators(m, start, cand, True)
            for med in path:
                yield med
                yield from path
                if med != cand:
                    yield cand


def g_nde(m, backend):
    meds = list(find_mediators(m, 'X', 'Y'))
    if not meds:
        return g_ate(m, backend)
    d0 = interventional(m, {'X': 0}, {}, backend)
    d10 = interventional(m, {'X': 1, **{k: d0[k] for k in meds}}, {}, backend)
    return d10['Y'] - d0['Y']


def g_nie(m, backend):
    meds = list(find_mediators(m, 'X', 'Y'))
    d1 = interventional(m, {'X': 1}, {}, backend)
    d01 = interventional(m, {'X': 0, **{k: d1[k] for k in meds}}, {}, backend)
    d0 = interventional(m, {'X': 0}, {}, backend)
    return d01['Y'] - d0['Y']


def g_marginal(m, backend):
    return marg(m, {}, backend)['Y']


def g_correlation(m, backend):
    px = marg(m, {}, backend)['X']
    j0 = joint_prob(m, {'X': 0, 'Y': 1})  # bayes.py:295-305 `probability` is exact in the original too
    j1 = joint_prob(m, {'X': 1, 'Y': 1})
    return j1 / px - j0 / (1 - px)


def g_exp_away(m, backend):
    return marg(m, {'X': 1, 'V3': 1}, backend)['Y'] - marg(m, {'V3': 1}, backend)['Y']


ESTIMAND = {'ate': g_ate, 'ett': g_ett, 'nde': g_nde, 'nie': g_nie, 'marginal': g_marginal,
            'correlation': g_correlation, 'exp_away': g_exp_away}


def estimand(qt, m, backend):
    return ESTIMAND[qt](m, backend)


# textbook (Pearl) natural effects on arrowhead, for comparison only
def tb_arrowhead(m, qt):
    pv2 = float(m.t['V2'])
    P2 = {0: 1 - pv2, 1: pv2}

    def p3(v, x, k):
        q = m.t['V3'][x, k]
        return q if v else 1 - q
    tot = 0.0
    for k, v in itertools.product((0, 1), repeat=2):
        if qt == 'nde':
            tot += P2[k] * p3(v, 0, k) * (m.t['Y'][1, k, v] - m.t['Y'][0, k, v])
        else:
            tot += P2[k] * (p3(v, 1, k) - p3(v, 0, k)) * m.t['Y'][0, k, v]
    return tot


# ---------------------------------------------------------------------------
# Answer rules (transcribed from the query files)
# ---------------------------------------------------------------------------

def _lab(a):
    return {-1: 'no', 0: 'unknown', 1: 'yes'}[int(a)]


def answer(qt, v, pol):
    """pol: the boolean `polarity` the question template was filled with.
    treated = result = True throughout (config/queries/reg.yml: ask-treatments/outcomes no)."""
    if qt == 'ate':  # interventional.py:127-136
        s = None if v * v <= 0 else (1 if v > 0 else -1)
        if s is None:
            return 'unknown'
        if abs(v) < CUT:
            return 'no'
        return _lab(s * (-1) ** (1 - int(pol)))
    if qt == 'ett':  # ett.py:106-115
        s = None if v * v <= 0 else (1 if v > 0 else -1)
        if s is None:
            return 'unknown'
        if abs(v) < CUT:
            return 'no'
        return _lab(s * (-1) ** (1 + 1 - int(pol)))
    if qt in ('nde', 'nie'):  # mediators.py:67-73
        s = None if v * v <= 0 else (1 if v > 0 else -1)
        if s is None or abs(v) < CUT:
            return 'no'
        return _lab(s * (-1) ** (1 - int(pol)))
    if qt == 'marginal':  # associative.py:109-120
        sl = 2 * v - 1
        s = None if sl * sl <= 0 else (1 if sl > 0 else -1)
        if s is None or abs(v) < CUT:
            return 'no'
        return _lab(s * (-1) ** (1 - int(pol)))
    if qt == 'correlation':  # associative.py:258-268
        s = None if v == 0 else (1 if v > 0 else -1)
        if s is None or abs(v) < CUT:
            return 'no'
        return _lab(s * (-1) ** (1 - int(pol)))
    if qt == 'exp_away':  # associative.py:441-449
        base = 0 if v == 0 else (1 if v > 0 else -1)
        return _lab(base * (-1) ** (int(pol) ^ 1))
    raise KeyError(qt)


def boundary(qt):
    return 0.5 if qt == 'marginal' else 0.0


# ---------------------------------------------------------------------------
# Shown quantities (what the prompt prints), from the query source files
# ---------------------------------------------------------------------------

ATE_TERMS = {  # interventional.py:15-35
    'X->V2,V2->Y': ['P(Y|X)'], 'X->Y,V2->Y': ['P(Y|X)'], 'V1->X,V1->Y,X->Y': ['P(Y|V1,X)', 'P(V1)'],
    'X->V2,X->Y,V2->Y': ['P(Y|X)'], 'V1->X,X->V3,V1->Y,V3->Y': ['P(V3|X)', 'P(Y|X,V3)', 'P(X)'],
    'V1->X,V2->X,V1->Y,X->Y': ['P(Y|V2)', 'P(X|V2)'], 'X->V3,V2->V3,X->Y,V2->Y,V3->Y': ['P(Y|X)'],
    'X->V3,X->V2,V2->Y,V3->Y': ['P(Y|X)'], 'V1->V3,V1->X,X->Y,V3->Y': ['P(Y|V1,X)', 'P(V1)']}
ETT_TERMS = {  # ett.py:72-92
    'X->V2,V2->Y': ['P(Y|X)'], 'X->Y,V2->Y': ['P(Y|X)'], 'V1->X,V1->Y,X->Y': ['P(Y|V1,X)', 'P(V1)'], 'X->V2,X->Y,V2->Y': ['P(Y|X)'],
    'V1->X,X->V3,V1->Y,V3->Y': ['P(Y|X,V3)', 'P(V3|X)'], 'X->V3,V2->V3,X->Y,V2->Y,V3->Y': ['P(Y|X)'],
    'X->V3,X->V2,V2->Y,V3->Y': ['P(Y|X)'], 'V1->V3,V1->X,X->Y,V3->Y': ['P(Y|X,V3)', 'P(V3|X)']}
NDE_TERMS = {  # mediators.py:163-182
    'X->V2,V2->Y': ['P(Y|X)'], 'V1->X,V1->Y,X->Y': ['P(Y|V1,X)', 'P(V1)'], 'X->V2,X->Y,V2->Y': ['P(Y|X,V2)', 'P(V2|X)'],
    'V1->X,V2->X,V1->Y,X->Y': ['P(Y|V2)', 'P(X|V2)'], 'X->V3,V2->V3,X->Y,V2->Y,V3->Y': ['P(Y|X,V3)', 'P(V3|X,V2)', 'P(V2)'],
    'V1->V3,V1->X,X->Y,V3->Y': ['P(Y|V1,X)', 'P(V1)']}
NIE_TERMS = {  # mediators.py:249-268
    'X->V2,V2->Y': ['P(Y|X)'], 'X->V2,X->Y,V2->Y': ['P(Y|X,V2)', 'P(V2|X)'],
    'V1->X,X->V3,V1->Y,V3->Y': ['P(V3|X)', 'P(Y|X,V3)', 'P(X)'],
    'X->V3,V2->V3,X->Y,V2->Y,V3->Y': ['P(Y|X,V3)', 'P(V3|X,V2)', 'P(V2)'], 'X->V3,X->V2,V2->Y,V3->Y': ['P(Y|X)']}
TERMS = {'ate': ATE_TERMS, 'ett': ETT_TERMS, 'nde': NDE_TERMS, 'nie': NIE_TERMS}


def parse_term(s):
    s = s.replace('P(', '').replace(')', '')
    if '|' in s:
        a, b = s.split('|')
        return a.strip(), [p.strip() for p in b.split(',')]
    return s.strip(), []


def shown_spec(qt, structure):
    """List of (description, kind, args) in print order."""
    if qt in TERMS:
        out = []
        for term in TERMS[qt][structure]:
            var, parents = parse_term(term)
            for bits in itertools.product((0, 1), repeat=len(parents)):  # util.generate_all_bit_strings
                ev = dict(zip(parents, bits))
                out.append((f'P({var}=1|' + ','.join(f'{k}={x}' for k, x in ev.items()) + ')', 'cond', (var, ev)))
        return out
    if qt == 'marginal':  # associative.py:21-23, 69-73
        return [('P(X=1)', 'cond', ('X', {})), ('P(Y=1|X=0)', 'cond', ('Y', {'X': 0})), ('P(Y=1|X=1)', 'cond', ('Y', {'X': 1}))]
    if qt == 'correlation':  # associative.py:176-178, 244-251
        return [('P(X=1)', 'cond', ('X', {})), ('P(X=0,Y=1)', 'joint', {'X': 0, 'Y': 1}), ('P(X=1,Y=1)', 'joint', {'X': 1, 'Y': 1})]
    if qt == 'exp_away':  # associative.py:339-361, 427-431; X's own table first
        out = [('P(X=1) [own table]', 'param', 'X')]
        for i, j in itertools.product((0, 1), repeat=2):
            out.append((f'P(Y=1|X={i},V3={j})', 'cond', ('Y', {'X': i, 'V3': j})))
        return out
    raise KeyError(qt)


def render(m: M, spec, backend: str) -> List[float]:
    cache = {}
    out = []
    for desc, kind, args in spec:
        if kind == 'cond':
            var, ev = args
            key = tuple(sorted(ev.items()))
            if key not in cache:
                cache[key] = marg(m, ev, backend)
            out.append(cache[key][var])
        elif kind == 'joint':
            out.append(joint_prob(m, args))
        else:
            out.append(float(m.t[args]))
    return out


def pct(x: float) -> int:
    s = format(x, '.0%')  # base.py:553-581, associative.py templates
    return int(s[:-1])


# ---------------------------------------------------------------------------
# Prompt parsing
# ---------------------------------------------------------------------------

_P = re.compile(r'(?<![\w.])(\d{1,3})%')

POL = {  # (regex on the final question, group meaning polarity True)
    'ate': (r' (increase|decrease) the chance of ', 'increase'),
    'ett': (r'would it be (more|less) likely to see ', 'more'),
    'nde': (r' would .* (positively|negatively) affect ', 'positively'),
    'nie': (r'^Does .* (positively|negatively) affect .* through ', 'positively'),
    'marginal': (r' (more|less) likely than .* overall\?$', 'more'),
    'correlation': (r' (larger|smaller) when observing ', 'larger'),
    'exp_away': (r' (increase|decrease) when ', 'increase'),
    'collider_bias': (r'does it mean that .* (affects|does not affect) ', 'affects'),
}


def question_of(prompt: str) -> str:
    # last sentence (the question). Given info sentences end with '%.'; the question ends with '?'
    i = prompt.rfind('. ')
    return prompt[i + 2:] if i >= 0 else prompt


def polarity(qt, prompt):
    q = question_of(prompt)
    rx, true_word = POL[qt]
    g = re.search(rx, q)
    if not g:
        return None
    return g.group(1) == true_word


def numbers_after(prompt: str, background: str) -> List[int]:
    assert prompt.startswith(background)
    return [int(x) for x in _P.findall(prompt[len(background):])]


def printed_value(reasoning: str) -> Optional[float]:
    last = reasoning.strip().split('\n')[-1].strip()
    g = re.match(r'^(-?\d+\.\d+)\s*[<>=]\s*0$', last)
    return float(g.group(1)) if g else None


# ---------------------------------------------------------------------------
# Support (builders.py), own derivation
# ---------------------------------------------------------------------------

BINS = [(0.01, 0.2), (0.4, 0.6), (0.8, 0.99)]  # builders.py:269


class Support:
    """lo/hi per entry of params_vector() (closed bounds used with a margin), and
    gap rows: theta[a] - theta[b] >= g."""

    def __init__(self, lo, hi, gaps):
        self.lo, self.hi, self.gaps = np.asarray(lo, float), np.asarray(hi, float), list(gaps)

    def violations(self, th, margin=1e-12):
        th = np.asarray(th, float)
        v = []
        for i, (a, b, x) in enumerate(zip(self.lo, self.hi, th)):
            if not (a + margin <= x <= b - margin):
                v.append(f'bound[{i}]: {x} not in [{a},{b}]')
        for a, b, g in self.gaps:
            if not th[a] - th[b] >= g + margin:
                v.append(f'gap: th[{a}]-th[{b}]={th[a]-th[b]:.6g} < {g:.6g}')
        return v


def support_of(meta: dict, reading: str) -> Support:
    m = M.from_params(meta['params'])
    lo, hi, gaps = [], [], []
    off = 0
    for v in m.order:
        k = len(m.pa[v])
        n = 2 ** k
        lo_v, hi_v = [0.0] * n, [1.0] * n
        if reading == 'own' and meta['builder'] == 'difficulty' and v in meta['spec']:
            s = meta['spec'][v]
            if k == 0:
                if isinstance(s, int):
                    a, b = BINS[s]
                elif isinstance(s[0], (list, tuple)):
                    a, b = min(x[0] for x in s), max(x[1] for x in s)  # union hull (not used in v1 data)
                else:
                    a, b = s
                lo_v, hi_v = [a], [b]
            else:
                cons = [s.get(p, 0.0) for p in m.pa[v]]
                cons = [0.2 * c if abs(c) == 1 else c for c in cons]  # builders.py:374
                L = {}
                for bits in itertools.product((0, 1), repeat=k):
                    L[bits] = sum(c * b for c, b in zip(cons, bits))
                mn = min(L.values())
                L = {b: x - mn for b, x in L.items()}
                idx = {bits: off + j for j, bits in enumerate(itertools.product((0, 1), repeat=k))}
                for a_, b_ in itertools.permutations(L, 2):
                    if L[a_] - L[b_] > 1e-9:
                        gaps.append((idx[a_], idx[b_], L[a_] - L[b_]))
        lo += lo_v
        hi += hi_v
        off += n
    return Support(lo, hi, gaps)


# ---------------------------------------------------------------------------
# Data loading
# ---------------------------------------------------------------------------

def load():
    import pandas as pd
    df = pd.read_csv(CSV)
    with open(META, encoding='utf-8') as f:
        meta = json.load(f)
    return df, meta
