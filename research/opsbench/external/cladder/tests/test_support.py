"""Every released Bernoulli model lies inside the support derived from the builder code,
and a model that breaks a gap or a source range is rejected."""
import numpy as np

import support


def test_all_released_models_inside_support(idx):
    n = {'difficulty': 0, 'random': 0}
    for mid, mm in idx.meta.items():
        if mm['equation_type'] != 'bernoulli':
            continue
        m = idx.model(mid)
        s = support.build_support(mm, m)
        assert s.contains(m.flat()), (mid, s.violations(m.flat()))
        n[mm['builder']] += 1
    assert n == {'difficulty': 4440, 'random': 2000}


def test_support_rejects_gap_and_range_violations(idx):
    # model 0: spec X in [0.6, 0.8]; V2 | X gap -0.2; Y gaps X 0.3, V2 0.4
    mm = idx.meta[0]
    m = idx.model(0)
    s = support.build_support(mm, m)
    th = m.flat()
    assert s.contains(th)
    bad = th.copy()
    bad[m.flat_index('X')] = 0.9  # outside the source range
    assert not s.contains(bad)
    bad = th.copy()
    bad[m.flat_index('V2', (1,))] = bad[m.flat_index('V2', (0,))] - 0.1  # gap of -0.2 required
    assert not s.contains(bad)
