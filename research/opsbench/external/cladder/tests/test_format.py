"""The prompt's number format ('.0%') and the rounding intervals used in C3."""
import numpy as np
import pytest

import data
import engine
import shown


def test_fmt_is_python_percent_format():
    for x in [0.0, 0.004, 0.0051, 0.123, 0.6745, 0.995, 1.0]:
        assert engine.fmt_pct(x) == format(x, '.0%')
    assert engine.fmt_pct(0.6745) == '67%'
    assert engine.fmt_pct(0.6651) == '67%'
    assert engine.fmt_pct(0.0051) == '1%'
    assert engine.fmt_pct(1.0) == '100%'


def test_half_way_values_follow_the_float_value():
    # '.0%' multiplies by 100 in floating point and rounds half to even, so a value that
    # prints as k.5 can go either way; the interval [k-0.5, k+0.5] is a closed over-approximation.
    for x in [0.005, 0.015, 0.025, 0.125, 0.135]:
        k = engine.pct_int(x)
        lo, hi = engine.pct_interval(k)
        assert lo <= x <= hi


def test_intervals_contain_their_preimages():
    rng = np.random.default_rng(0)
    xs = rng.uniform(0, 1, 20000)
    for x in xs:
        k = engine.pct_int(x)
        lo, hi = engine.pct_interval(k)
        assert lo <= x <= hi


def test_interior_of_interval_formats_to_k():
    for k in range(0, 101):
        lo, hi = engine.pct_interval(k)
        for x in np.linspace(lo + 1e-7, hi - 1e-7, 7):
            assert engine.pct_int(x) == k


def test_two_decimal_format_of_item_1121_reasoning():
    # the worked solution prints the difference of the exact values, formatted '.2f' (interventional.py:63-64)
    assert engine.fmt2(0.00577301911257877) == '0.01'


def test_released_rendering_reproduces_prompts_on_loop_free_graphs(items, idx):
    """Exact enumeration + '.0%' reproduces every displayed number on chain/fork/collision items."""
    sub = items[items.graph_id.isin(sorted(shown.LOOP_FREE)) & items.query_type.isin(data.NUMERIC_TYPES)]
    assert len(sub) > 1000
    bad = 0
    for _, row in sub.iterrows():
        mp, parsed = data.map_item(row, idx)
        assert mp.model_id is not None or mp.status == 'ambiguous'
        mids = [mp.model_id] if mp.model_id is not None else mp.candidates
        for mid in mids:
            vals = idx.rendering(mid, row['query_type'], 'exact')
            bad += [engine.pct_int(v) for v in vals] != parsed.numbers
    assert bad == 0
