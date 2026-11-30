"""Every emitted witness re-verifies from its file alone, under the reading it declares.

The check rebuilds the witness model from the stored parameters, re-parses the prompt
from the CSV, checks the generator support from the meta-model spec, re-renders the
shown numbers with '.0%' and recomputes the estimand, both under the witness's declared
computation reading ('exact': exact enumeration; 'gen': the loopy-BP replica, never the
fast closed form) and definition, then applies the answer rule. It shares only the
engine, the BP replica, the shown-quantity table and the support reader with the run
that produced the files."""
import json
from pathlib import Path

import numpy as np
import pytest

import comp
import data
import engine
import shown
import support

WDIR = Path('D:/worldparts-data/external/cladder-work/dev/witnesses')
FILES = sorted(WDIR.rglob('*.json')) if WDIR.exists() else []


@pytest.mark.skipif(not FILES, reason='no witness files (run run_dev.py first)')
def test_every_witness_reverifies(items, idx):
    by_id = {int(r['id']): r for _, r in items.iterrows()}
    n_ok = 0
    seen = set()
    for fn in FILES:
        w = json.loads(fn.read_text(encoding='utf-8'))
        cm, df = w.get('computation', 'exact'), w.get('definition', 'generator')
        seen.add((cm, df))
        # the folder says which reading the file belongs to
        assert fn.parent.name == {('exact', 'generator'): 'witnesses', ('gen', 'generator'): 'gen',
                                  ('exact', 'textbook'): 'textbook'}[(cm, df)], fn
        row = by_id[w['item_id']]
        mm = idx.meta[w['released_model_id']]
        parsed = data.parse_prompt(row['prompt'], row['query_type'], mm['background'])
        assert parsed.numbers == w['prompt_numbers']
        assert parsed.polarity == w['polarity']
        m = engine.Model.from_params(w['witness_params'])
        assert m.order == idx.model(w['released_model_id']).order
        qs = shown.quantities(row['query_type'], mm['structure'])
        ints = [engine.pct_int(x) for x in comp.render(m, qs, cm, fast=False)]
        assert ints == parsed.numbers, fn.name
        sup = support.build_support(mm, m, w['support_reading'])
        assert sup.contains(m.flat(), 1e-9), (fn.name, sup.violations(m.flat(), 1e-9))
        val = comp.estimand(row['query_type'], m, cm, df, fast=False)
        lab = engine.answer(row['query_type'], val, parsed.polarity)
        assert lab == w['witness_label'] == w['witness_for_label'], fn.name
        assert val == pytest.approx(w['witness_value'], abs=1e-12)
        n_ok += 1
    assert n_ok == len(FILES)
    assert seen == {('exact', 'generator'), ('gen', 'generator'), ('exact', 'textbook')}


@pytest.mark.skipif(not FILES, reason='no witness files (run run_dev.py first)')
def test_other_label_witnesses_differ_from_key(items):
    by_id = {int(r['id']): r for _, r in items.iterrows()}
    n = 0
    for fn in FILES:
        w = json.loads(fn.read_text(encoding='utf-8'))
        if w['witness_for_label'] != by_id[w['item_id']]['label']:
            assert w['witness_label'] != by_id[w['item_id']]['label']
            n += 1
    assert n > 0
