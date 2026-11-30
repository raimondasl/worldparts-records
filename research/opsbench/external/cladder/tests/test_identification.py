"""Identified pairs: the formula in the shown quantities equals the generator's estimand on
released and random models, under each computation reading (the prompt numbers and the
answer computed the same way). Non-identified pairs: two models agree on every shown
quantity yet differ in the estimand."""
import numpy as np
import pytest

import c1
import c3
import comp
import data
import engine
import shown
from engine import Model


def _models_by_structure(idx, k=40):
    out = {}
    for mid, mm in idx.meta.items():
        if mm['equation_type'] != 'bernoulli':
            continue
        out.setdefault(mm['structure'], [])
        if len(out[mm['structure']]) < k:
            out[mm['structure']].append(idx.model(mid))
    return out


@pytest.mark.parametrize('cm', comp.COMPS)
def test_identified_formulas(idx, cm):
    rng = np.random.default_rng(1)
    for st, ms in _models_by_structure(idx).items():
        pool = ms + [ms[0].with_flat(rng.uniform(0.02, 0.98, ms[0].flat().size)) for _ in range(40)]
        for qt in data.NUMERIC_TYPES:
            f = c3.formula(qt, st, cm)
            qs = shown.quantities(qt, st)
            if f is None or qs is None:
                continue
            for m in pool:
                s = c3.as_dict(qs, comp.render(m, qs, cm, fast=True))
                e = comp.estimand(qt, m, cm, fast=True)
                if (qt, st) in c3.SIGN_ONLY:
                    assert e == pytest.approx((1 - m.cond('X', V3=1)) * f(s), abs=1e-12)
                else:
                    assert e == pytest.approx(f(s), abs=1e-12), (cm, qt, st)


def test_iv_wald_identity_under_generator_reading(idx):
    """BP prints P(Y | V2=v) = P(Y | do(X=0)) + ATE * P(X=1 | V2=v): the Wald ratio of the
    generator-faithful prompt numbers is exactly the stored ATE key, for every released IV
    model; with exact prompt numbers it is not."""
    worst_gen, worst_exact = 0.0, 0.0
    qs = shown.quantities('ate', shown.IV)
    n = 0
    for mid, mm in idx.meta.items():
        if mm['equation_type'] != 'bernoulli' or mm['structure'] != shown.IV:
            continue
        m = idx.model(mid)
        key = mm['groundtruth']['ATE(Y | X)']
        wg = c3._f_iv_wald(c3.as_dict(qs, comp.render(m, qs, 'gen')))
        we = c3._f_iv_wald(c3.as_dict(qs, comp.render(m, qs, 'exact')))
        worst_gen = max(worst_gen, abs(wg - key))
        worst_exact = max(worst_exact, abs(we - key))
        n += 1
    assert n == 800
    assert worst_gen < 1e-12
    assert worst_exact > 0.1


@pytest.mark.parametrize('cm', comp.COMPS)
def test_every_generated_pair_is_classified(items, idx, cm):
    """Each (query type, graph) present in the data is either identified or listed as not
    identified, under each reading."""
    for (qt, g), _ in items[items.query_type.isin(data.NUMERIC_TYPES)].groupby(['query_type', 'graph_id']):
        st = shown.GRAPH_STRUCTURE[g]
        assert (c3.formula(qt, st, cm) is not None) != c1.non_identified(qt, st, cm), (cm, qt, g)


def _null_space_move(m, qs, free, qt, cm, rng):
    th = m.flat()
    k = 2 ** len(m.parents[free])
    i0 = m.flat_index(free, (0,) * len(m.parents[free]))
    base = np.array(comp.render(m, qs, cm, fast=True))
    J = np.zeros((len(qs), k))
    for j in range(k):
        t2 = th.copy()
        t2[i0 + j] += 1e-3
        J[:, j] = (np.array(comp.render(m.with_flat(t2), qs, cm, fast=True)) - base) / 1e-3
    _, sv, vt = np.linalg.svd(J)
    null = vt[int(np.sum(sv > 1e-9)):]
    assert len(null) > 0
    d = null.T @ rng.normal(size=len(null))
    d /= np.abs(d).max()
    blk = th[i0:i0 + k]
    with np.errstate(divide='ignore'):
        up = np.where(d > 0, (1 - blk) / np.where(d > 0, d, 1), np.inf)
        dn = np.where(d < 0, blk / np.where(d < 0, -d, 1), np.inf)
    lim = min(up.min(), dn.min())
    t2 = th.copy()
    t2[i0:i0 + k] = blk + 0.5 * lim * d
    m2 = m.with_flat(t2)
    assert np.allclose(comp.render(m2, qs, cm, fast=True), base, atol=1e-12)
    return abs(comp.estimand(qt, m2, cm, fast=True) - comp.estimand(qt, m, cm, fast=True)) > 1e-4


@pytest.mark.parametrize('cm,qt,st', sorted((cm, qt, st) for cm in comp.COMPS for qt, st in c1.NON_IDENTIFIED[cm]))
def test_non_identified_pairs_vary(idx, cm, qt, st):
    """Two models with identical shown values (to 1e-12) and different estimands. The free
    block is X's table for ETT/confounding (never shown) and Y's table otherwise, where the
    shown values are affine in Y's table: we move along the null space of that map."""
    rng = np.random.default_rng(3)
    qs = shown.quantities(qt, st)
    free = 'X' if qt == 'ett' else 'Y'
    moved = sum(_null_space_move(m, qs, free, qt, cm, rng) for m in _models_by_structure(idx, 10)[st])
    assert moved >= 5
