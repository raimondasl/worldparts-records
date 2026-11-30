"""Loop-free control: on chain, fork and collision graphs the released key equals exact
enumeration of the released parameters (to 1e-12) and no label flips."""
import numpy as np
import pytest

import data
import engine
import shown

FIELDS = ['ATE(Y | X)', 'ETT(Y | X)', 'NDE(Y | X)', 'NIE(Y | X)', 'P(Y=1 | X=1)', 'P(Y=1 | X=0)']


def test_model_level_loop_free_match(idx):
    n = 0
    for mid, mm in idx.meta.items():
        if mm['equation_type'] != 'bernoulli' or mm['graph_id'] not in shown.LOOP_FREE:
            continue
        m = idx.model(mid)
        ex = {'ATE(Y | X)': engine.gen_ate(m), 'ETT(Y | X)': engine.gen_ett(m), 'NDE(Y | X)': engine.gen_nde(m),
              'NIE(Y | X)': engine.gen_nie(m), 'P(Y=1 | X=1)': m.cond('Y', X=1), 'P(Y=1 | X=0)': m.cond('Y', X=0)}
        for v in m.order:
            ex[f'P({v}=1)'] = m.cond(v)
        for k, gt in mm['groundtruth'].items():
            assert abs(gt - ex[k]) < 1e-12, (mid, k)
        n += 1
    assert n == 680 + 680 + 560  # collision, fork, chain models


def test_item_level_loop_free_no_flips(items, idx):
    sub = items[items.graph_id.isin(sorted(shown.LOOP_FREE)) & items.query_type.isin(data.NUMERIC_TYPES)]
    n = 0
    for _, row in sub.iterrows():
        mp, parsed = data.map_item(row, idx)
        mids = [mp.model_id] if mp.model_id is not None else mp.candidates
        for mid in mids:
            kv = data.key_value(idx, mid, row['query_type'])
            ve = engine.estimand(row['query_type'], idx.model(mid))
            assert abs(kv - ve) < 1e-12
            assert engine.answer(row['query_type'], ve, parsed.polarity) == row['label']
        n += 1
    assert n > 1500


def test_loopy_marginal_key_differs(idx):
    """The opposite control: on loopy graphs the stored P(Y=1) departs from exact enumeration."""
    diffs = [abs(mm['groundtruth']['P(Y=1)'] - idx.model(mid).cond('Y'))
             for mid, mm in idx.meta.items() if mm['equation_type'] == 'bernoulli' and mm['graph_id'] == 'mediation']
    assert min(diffs) > 1e-9 and max(diffs) > 0.1
