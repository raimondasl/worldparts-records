"""The oracle's wear table memo. A batch that overflows the memo must not lose its own values (clearing inside the
batch raised a KeyError that stopped two F1 development slots on 2026-09-26), and every result must equal the one
computed with an unbounded memo, so the memo size never changes a number."""

import numpy as np

from opsim.pump import AsBuilt
from validation.models.station import _WearTable


def _asbuilt_rows(S, seed):
    rng = np.random.default_rng(seed)
    return {"f_q": 1.0 + 0.03 * rng.standard_normal(S), "f_h": 1.0 + 0.02 * rng.standard_normal(S),
            "s_h": 0.01 * rng.standard_normal(S), "f_l": 1.0 + 0.02 * rng.standard_normal(S),
            "s_l": 0.01 * rng.standard_normal(S)}


def test_memo_clear_inside_a_batch_keeps_the_batch(pump_model):
    model = pump_model.with_asbuilt(AsBuilt())
    small, big = _WearTable(model), _WearTable(model)
    small.MEMO_MAX = 3
    for seed in range(4):
        ab = _asbuilt_rows(7, seed)
        m = np.linspace(3.0, 15.0, 7)[:, None] + np.array([0.0, 0.5])[None, :]
        w_small = small.w_for(ab, m)
        w_big = big.w_for(ab, m)
        assert np.array_equal(w_small, w_big)
        assert np.array_equal(small.table(ab, 7), big.table(ab, 7))
        assert len(small._rows) <= max(small.MEMO_MAX, 7)


def test_memo_hits_equal_fresh_values(pump_model):
    model = pump_model.with_asbuilt(AsBuilt())
    tab = _WearTable(model)
    ab = _asbuilt_rows(5, 11)
    m = np.full((5, 1), 8.0)
    first = tab.w_for(ab, m)
    again = tab.w_for(ab, m)
    fresh = _WearTable(model).w_for(ab, m)
    assert np.array_equal(first, again)
    assert np.array_equal(first, fresh)


def test_memo_helper_duplicate_keys_and_overflow():
    tab = _WearTable.__new__(_WearTable)
    tab.MEMO_MAX = 2
    calls = []

    def compute(miss):
        calls.append(list(miss))
        return [f"v{s}" for s in miss]

    d = {"a": "old"}
    out = tab._memo(d, ["a", "b", "c", "b"], compute)
    assert out == ["old", "v1", "v2", "v3"]
    assert calls == [[1, 2, 3]]
    assert "a" not in d and d == {"b": "v3", "c": "v2"}
