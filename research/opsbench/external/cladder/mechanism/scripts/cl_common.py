"""Shared helpers for the CLadder mechanism test (pomegranate 0.14.8, Python 3.9 env).

Run every script with cwd = D:/worldparts-data/external/cladder-repo so that the
`causalbenchmark` package (commit 3d2d1169) imports.

Three ways to get a number for a (model, quantity):
  1. KEY      - the value stored by CLadder (meta-model `groundtruth` block, or the
                per-question `meta.groundtruth` in cladder-v1-questions.json).
  2. POM      - CLadder's own classes (create_graph -> Phenomenon/BayesNet) and its own
                methods (ate/ett/nde/nie/marginals, causalbenchmark/graphs/bayes.py), which
                call pomegranate 0.14.8 BayesianNetwork.predict_proba.
  3. EXACT    - an independent enumerator written here (exact rational arithmetic with
                fractions.Fraction over all 2^n joint states). It implements the SAME
                definitions as bayes.py (soft interventions = replace the mechanism by an
                independent Bernoulli; ETT via per-source posterior marginals; NDE/NIE via
                mediator marginals under do(X)), only the inference is exact.
"""
import json
import os
import re
import sys
from fractions import Fraction
from itertools import product

import numpy as np

REPO = 'D:/worldparts-data/external/cladder-repo'
OUT = 'D:/worldparts-data/external/cladder-work/mechanism'
META_PATH = f'{REPO}/data/cladder-v1-meta-models.json'
QUESTIONS_PATH = f'{REPO}/data/cladder-v1-questions.json'
CSV_PATH = 'D:/worldparts-data/external/cladder/full_v1.5_default.csv'

LOOP_FREE = ('chain', 'fork', 'collision')
LOOPY = ('confounding', 'mediation', 'IV', 'arrowhead', 'frontdoor', 'diamond', 'diamondcut')

if os.path.abspath(os.getcwd()).replace('\\', '/').lower() != REPO.lower():
    raise SystemExit(f'run with cwd = {REPO}')
if REPO not in sys.path:
    sys.path.insert(0, REPO)


def load_meta():
    with open(META_PATH, encoding='utf-8') as f:
        return json.load(f)


def load_questions():
    with open(QUESTIONS_PATH, encoding='utf-8') as f:
        return json.load(f)


_KEY = re.compile(r'^p\((\w+)(?: \| ([\w, ]+))?\)$')


def parse_params(params):
    """'p(Y | X, V2)' -> ('Y', ('X','V2'), ndarray). Order as stored (= str(v), bayes.py:90-91)."""
    out = []
    for k, v in params.items():
        m = _KEY.match(k)
        if not m:
            raise ValueError(k)
        name = m.group(1)
        parents = tuple(p.strip() for p in m.group(2).split(',')) if m.group(2) else ()
        out.append((name, parents, np.asarray(v, dtype=float)))
    return out


# ---------------------------------------------------------------------------
# POM: CLadder's own classes and methods
# ---------------------------------------------------------------------------

def build_cladder_model(mm):
    """Rebuild a released meta-model through CLadder's own graph class.

    generator.py:321 builds models with builder.generate_scm; for the 'difficulty' and
    'random' builders that is ParameterBuilder.generate_scm_example (builders.py:110-117):
    graph_type(params=...). BayesNet.__init__ (bayes.py:555-559) assigns params by name.
    We pass the released params instead of freshly sampled ones."""
    from causalbenchmark.graphs import create_graph
    parsed = parse_params(mm['params'])
    params = {name: arr for name, _, arr in parsed}
    model = create_graph(mm['graph_id'], params=params)
    # check the class's variables / parent order equal the released ones
    got = {v.name: tuple(v.parents) for v in model.variables()}
    want = {name: parents for name, parents, _ in parsed}
    assert got == want, (got, want)
    for v in model.variables():
        assert np.array_equal(np.asarray(v.param, dtype=float).ravel(), params[v.name].ravel())
    assert model.symbolic_graph_structure() == mm['structure'], (model.symbolic_graph_structure(), mm['structure'])
    return model


def set_max_iterations(k):
    """Replace BayesLike.marginals (bayes.py:320-324) by an identical copy that passes
    max_iterations=k to pomegranate's BayesianNetwork.predict_proba. k=None restores the
    original method (which uses pomegranate's default, 100)."""
    from causalbenchmark.graphs import bayes as B
    if not hasattr(B.BayesLike, '_orig_marginals'):
        B.BayesLike._orig_marginals = B.BayesLike.marginals
    if k is None:
        B.BayesLike.marginals = B.BayesLike._orig_marginals
        return

    def marginals(self, **conditions):
        net = self.as_pom()
        raw = net.predict_proba(conditions, max_iterations=k)
        return {state.name: term if state.name in conditions else float(term.parameters[0][1])
                for state, term in zip(net.states, raw)}

    B.BayesLike.marginals = marginals


def pom_values(model):
    """All stored quantities, computed by CLadder's own methods (pomegranate)."""
    m_all = model.marginals()
    out = {
        # generator.py:340-348 (meta-model groundtruth block)
        'ATE(Y | X)': model.ate('X')['Y'],
        'ETT(Y | X)': model.ett('X')['Y'],
        'NDE(Y | X)': model.nde('X', 'Y')['Y'],
        'NIE(Y | X)': model.nie('X', 'Y')['Y'],
        'P(Y=1 | X=1)': model.marginals(X=1)['Y'],
        'P(Y=1 | X=0)': model.marginals(X=0)['Y'],
        **{f'P({k}=1)': v for k, v in m_all.items()},
        # per-question values for treated=False (interventional.py:125, ett.py:104)
        'ATE_untreated': model.ate('X', treated=False)['Y'],
        'ETT_untreated': model.ett('X', treated=False)['Y'],
    }
    # correlation query (associative.py:244-258): joints via BayesLike.probability
    # (bayes.py:295-304, pomegranate net.probability of full rows) and P(X=1) via marginals
    marginal = model.marginals()['X']
    joint0 = model.probability(X=0, Y=1)
    joint1 = model.probability(X=1, Y=1)
    out['corr'] = joint1 / marginal - joint0 / (1 - marginal)
    out['_mediators'] = list(model.find_mediators('X', 'Y'))
    return out


# ---------------------------------------------------------------------------
# EXACT: independent enumerator
# ---------------------------------------------------------------------------

class ExactModel:
    def __init__(self, params):
        self.mechs = []  # (name, parents, dict assignment-tuple -> Fraction P(v=1|parents))
        for name, parents, arr in parse_params(params):
            table = {}
            for idx in product([0, 1], repeat=len(parents)):
                table[idx] = Fraction(float(arr[idx] if len(parents) else arr))
            self.mechs.append((name, parents, table))
        self.names = [m[0] for m in self.mechs]
        self.sources = [name for name, parents, _ in self.mechs if not parents]

    def _joint(self, do):
        """List of (assignment dict, probability) with mechanisms of `do` replaced by
        independent Bernoulli(p) (hard p in {0,1} or soft)."""
        rows = []
        for vals in product([0, 1], repeat=len(self.names)):
            a = dict(zip(self.names, vals))
            p = Fraction(1)
            for name, parents, table in self.mechs:
                if name in do:
                    q = Fraction(do[name])
                else:
                    q = table[tuple(a[x] for x in parents)]
                p *= q if a[name] == 1 else (1 - q)
            rows.append((a, p))
        return rows

    def marginals(self, evidence=None, do=None):
        """P(V=1 | evidence) for every V, in the model mutilated by `do`."""
        evidence = evidence or {}
        do = {k: Fraction(v) for k, v in (do or {}).items()}
        rows = [(a, p) for a, p in self._joint(do) if all(a[k] == v for k, v in evidence.items())]
        z = sum(p for _, p in rows)
        return {n: sum(p for a, p in rows if a[n] == 1) / z for n in self.names}

    def prob(self, **assign):
        return sum(p for a, p in self._joint({}) if all(a[k] == v for k, v in assign.items()))

    # CLadder's definitions (bayes.py), exact inference
    def ate(self, treated=True):  # bayes.py:351-355
        t = int(treated)
        return self.marginals(do={'X': t})['Y'] - self.marginals(do={'X': 1 - t})['Y']

    def ett(self, treated=True):  # bayes.py:358-363 with counterfactual bayes.py:333-348
        t = int(treated)
        obs = self.marginals(evidence={'X': t})
        abduction = self.marginals(evidence={'X': t})
        sources = {s: abduction[s] for s in self.sources if s != 'X'}
        cf = self.marginals(do={'X': 1 - t, **sources})
        return obs['Y'] - cf['Y']

    def nde(self, mediators):  # bayes.py:388-402
        if not mediators:
            return self.ate()
        do_x0 = self.marginals(do={'X': 0})
        mx0 = {m: do_x0[m] for m in mediators}
        do_x1mx0 = self.marginals(do={'X': 1, **mx0})
        return do_x1mx0['Y'] - do_x0['Y']

    def nie(self, mediators):  # bayes.py:405-418
        do_x1 = self.marginals(do={'X': 1})
        mx1 = {m: do_x1[m] for m in mediators}
        do_x0mx1 = self.marginals(do={'X': 0, **mx1})
        do_x0 = self.marginals(do={'X': 0})
        return do_x0mx1['Y'] - do_x0['Y']


def exact_values(params, mediators):
    em = ExactModel(params)
    m_all = em.marginals()
    out = {
        'ATE(Y | X)': em.ate(True),
        'ETT(Y | X)': em.ett(True),
        'NDE(Y | X)': em.nde(mediators),
        'NIE(Y | X)': em.nie(mediators),
        'P(Y=1 | X=1)': em.marginals(evidence={'X': 1})['Y'],
        'P(Y=1 | X=0)': em.marginals(evidence={'X': 0})['Y'],
        **{f'P({k}=1)': v for k, v in m_all.items()},
        'ATE_untreated': em.ate(False),
        'ETT_untreated': em.ett(False),
    }
    px = m_all['X']
    out['corr'] = em.prob(X=1, Y=1) / px - em.prob(X=0, Y=1) / (1 - px)
    return {k: float(v) for k, v in out.items()}


# ---------------------------------------------------------------------------
# The generator's labelling rules (answer 'yes' / 'no' / 'unknown')
# ---------------------------------------------------------------------------

def label(qt, v, polarity, treated=True, result=True):
    """Re-implementation of the per-query labelling rule, with the cited lines:
      ate          interventional.py:127-136
      ett          ett.py:106-115
      nde, nie     mediators.py:67-73
      marginal     associative.py:111-120  (note: the 0.005 cut is applied to P(Y=1) itself)
      correlation  associative.py:260-268
    answer_template base.py:98 maps -1/0/1 to no/unknown/yes."""
    if qt in ('ate', 'ett'):
        sign = None if v * v <= 0 else (1 if v > 0 else -1)
        if sign is None:
            ans = 0
        elif abs(v) < 0.005:
            ans = -1
        elif qt == 'ate':
            ans = sign * (-1) ** (1 - int(result) + 1 - int(polarity))
        else:
            ans = sign * (-1) ** (1 + 1 - int(result) + 1 - int(polarity))
    elif qt in ('nde', 'nie'):
        sign = None if v * v <= 0 else (1 if v > 0 else -1)
        ans = -1 if (sign is None or abs(v) < 0.005) else sign * (-1) ** (1 - int(polarity))
    elif qt == 'marginal':
        s = 2 * v - 1
        sign = None if s * s <= 0 else (1 if s > 0 else -1)
        ans = -1 if (sign is None or abs(v) < 0.005) else sign * (-1) ** (1 - int(polarity) + 1 - int(treated))
    elif qt == 'correlation':
        sign = None if v == 0 else (1 if v > 0 else -1)
        ans = -1 if (sign is None or abs(v) < 0.005) else \
            sign * (-1) ** (1 - int(polarity) + 1 - int(treated) + 1 - int(result))
    else:
        raise KeyError(qt)
    return {-1: 'no', 0: 'unknown', 1: 'yes'}[ans]


def item_value_key(q):
    """Which entry of the per-model value table a v1 question's stored groundtruth is."""
    qt = q['meta']['query_type']
    treated = q['meta'].get('treated', True)
    if qt == 'ate':
        return 'ATE(Y | X)' if treated else 'ATE_untreated'
    if qt == 'ett':
        return 'ETT(Y | X)' if treated else 'ETT_untreated'
    if qt == 'nde':
        return 'NDE(Y | X)'
    if qt == 'nie':
        return 'NIE(Y | X)'
    if qt == 'marginal':
        return 'P(Y=1)'
    if qt == 'correlation':
        return 'corr'
    return None
