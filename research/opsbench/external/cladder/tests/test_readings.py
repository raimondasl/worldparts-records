"""The two computation readings (comp.py).

1. The fast generator-faithful engine (bp.fast_gen_marginals, used only inside searches)
   equals the BP replica on every prompt rendering and every generator procedure that
   CLadder uses, on released models and on random parameters, for all ten graphs.
2. The BP replica with the generator's procedures reproduces the stored answer values
   of all released Bernoulli models (the generator-faithful reading of the key).
3. The set of (query type, graph) pairs whose prompt numbers or answer value change
   between the readings is exactly the expected one.
"""
import numpy as np
import pytest

import bp
import comp
import data
import engine
import shown

QTS = ('ate', 'ett', 'nde', 'nie', 'marginal', 'correlation', 'exp_away')
APPLICABLE = {  # query types CLadder asks on each graph (from the development file)
    'chain': ('ate', 'ett', 'nie', 'marginal', 'correlation'),
    'fork': ('ate', 'ett', 'marginal', 'correlation'),
    'collision': ('marginal', 'correlation', 'exp_away'),
    'confounding': ('ate', 'ett', 'marginal', 'correlation'),
    'mediation': ('ate', 'ett', 'nde', 'nie', 'marginal', 'correlation'),
    'frontdoor': ('ate', 'ett', 'nie', 'marginal', 'correlation'),
    'IV': ('ate', 'marginal', 'correlation'),
    'arrowhead': ('ate', 'ett', 'nde', 'nie', 'marginal', 'correlation'),
    'diamond': ('ate', 'ett', 'nie', 'marginal', 'correlation'),
    'diamondcut': ('ate', 'ett', 'marginal', 'correlation'),
}


def _pool(idx, k=12, n_random=12):
    rng = np.random.default_rng(7)
    out = {}
    for mid, mm in idx.meta.items():
        if mm['equation_type'] != 'bernoulli':
            continue
        lst = out.setdefault(mm['graph_id'], [])
        if len(lst) < k:
            lst.append(idx.model(mid))
    for g, ms in out.items():
        ms += [ms[0].with_flat(rng.uniform(0.01, 0.99, ms[0].flat().size)) for _ in range(n_random)]
    return out


def test_applicable_types_match_the_data(items):
    num = items[items.query_type.isin(QTS)]
    for g, sub in num.groupby('graph_id'):
        assert set(sub.query_type) <= set(APPLICABLE[g]), g


def test_fast_engine_equals_bp_replica(idx):
    for g, ms in _pool(idx).items():
        st = shown.GRAPH_STRUCTURE[g]
        for qt in APPLICABLE[g]:
            qs = shown.quantities(qt, st)
            for m in ms:
                if qs is not None:
                    a = shown.render(m, qs, bp.fast_gen_cond)
                    b = shown.render(m, qs, lambda mo, v, ev: bp.bp_cond(mo, v, ev))
                    assert np.allclose(a, b, atol=1e-12, rtol=0), (g, qt)
                fa = comp.estimand(qt, m, 'gen', fast=True)
                sl = comp.estimand(qt, m, 'gen', fast=False)
                assert fa == pytest.approx(sl, abs=1e-12), (g, qt)


def test_gen_reading_reproduces_every_stored_key(idx):
    """The generator-faithful reading of the key: the generator's own procedures with BP
    reproduce the stored groundtruth block of every released Bernoulli model."""
    worst = 0.0
    n = 0
    for mid, mm in idx.meta.items():
        if mm['equation_type'] != 'bernoulli':
            continue
        m = idx.model(mid)
        gt = mm['groundtruth']
        mg = bp.fast_gen_marginals(m, {})
        vals = {'ATE(Y | X)': comp.estimand('ate', m, 'gen', fast=True),
                'ETT(Y | X)': comp.estimand('ett', m, 'gen', fast=True),
                'NDE(Y | X)': comp.estimand('nde', m, 'gen', fast=True),
                'NIE(Y | X)': comp.estimand('nie', m, 'gen', fast=True),
                'P(Y=1 | X=1)': bp.fast_gen_cond(m, 'Y', {'X': 1}),
                'P(Y=1 | X=0)': bp.fast_gen_cond(m, 'Y', {'X': 0})}
        for v in m.order:
            vals[f'P({v}=1)'] = mg[v]
        for k, v in gt.items():
            worst = max(worst, abs(v - vals[k]))
        n += 1
    assert n == 6440
    assert worst < 1e-12


def test_affected_pairs(idx):
    """Pairs whose prompt numbers or answer differ between the two readings."""
    got = {}
    ex = {}
    for mid, mm in idx.meta.items():
        if mm['equation_type'] == 'bernoulli' and mm['graph_id'] not in ex:
            ex[mm['graph_id']] = idx.model(mid)
    for g, m in ex.items():
        for qt in APPLICABLE[g]:
            a = comp.affected(qt, m)
            if a['render'] or a['estimand']:
                got[(qt, g)] = a
    loopy = ('confounding', 'mediation', 'frontdoor', 'IV', 'arrowhead', 'diamond', 'diamondcut')
    expected = {('marginal', g) for g in loopy} | {('ate', 'IV'), ('ate', 'arrowhead'), ('ett', 'arrowhead'),
                                                  ('nde', 'arrowhead'), ('nie', 'arrowhead')}
    assert set(got) == expected
    assert got[('ate', 'IV')] == {'render': True, 'estimand': False}
    assert got[('nde', 'arrowhead')] == {'render': False, 'estimand': True}
    assert got[('nie', 'arrowhead')] == {'render': False, 'estimand': True}
    assert got[('ate', 'arrowhead')] == {'render': True, 'estimand': True}
    for g in loopy:
        assert got[('marginal', g)]['estimand']
