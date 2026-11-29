"""Stored keys and prompt numbers against values saved from the pinned library.

CLadder computes every probability with pomegranate 0.14.8 (bayes.py:320-324). That
library was run in a separate environment (mechanism/scripts/10_keys_lib.py and
09_prompt_numbers_lib.py), and lib_prompt_check.py saved a few of its outputs to
mechanism/library-fixture.json. This test imports no library. It checks that:

1. the stored answer values in the released meta-models equal the library's values bit
   for bit, on graphs with and without loops;
2. our BP replica (bp.py) reproduces the library's values, and our exact enumeration
   reproduces the separate exact enumerator of the mechanism job;
3. on graphs with loops the stored value departs from exact computation, and for the
   minimal reproduction the library value is the "independent parents" forward pass;
4. the percentages CLadder's own code printed equal the item's printed numbers and our
   generator-faithful rendering, while exact rendering prints something else.
"""
import json
from pathlib import Path

import pytest

import bp
import comp
import data
import engine
import shown

FIXTURE = json.loads((Path(__file__).resolve().parents[1] / 'mechanism' / 'library-fixture.json')
                     .read_text(encoding='utf-8'))


def _replica_and_exact(m):
    mediators = list(engine.find_mediators(m, 'X', 'Y'))
    gen = bp.bp_groundtruth(m, mediators)
    ex = {'ATE(Y | X)': engine.gen_ate(m), 'ETT(Y | X)': engine.gen_ett(m), 'NDE(Y | X)': engine.gen_nde(m),
          'NIE(Y | X)': engine.gen_nie(m), 'P(Y=1 | X=1)': m.cond('Y', X=1), 'P(Y=1 | X=0)': m.cond('Y', X=0)}
    for v in m.order:
        ex[f'P({v}=1)'] = m.cond(v)
    return gen, ex


def test_fixture_covers_every_graph_type_with_loops_and_a_control():
    graphs = {fx['graph_id'] for fx in FIXTURE['models']}
    assert {'confounding', 'mediation', 'IV', 'arrowhead', 'frontdoor', 'diamond', 'diamondcut'} <= graphs
    assert graphs & shown.LOOP_FREE
    assert {fx['graph_id'] for fx in FIXTURE['items']} == {'IV', 'arrowhead'}


@pytest.mark.parametrize('fx', FIXTURE['models'], ids=lambda fx: f"{fx['model_id']}:{fx['field']}")
def test_stored_key_equals_library_value(idx, fx):
    assert idx.meta[fx['model_id']]['groundtruth'][fx['field']] == fx['library_value']  # bit for bit


@pytest.mark.parametrize('fx', FIXTURE['models'], ids=lambda fx: f"{fx['model_id']}:{fx['field']}")
def test_replica_and_exact_against_the_saved_values(idx, fx):
    gen, ex = _replica_and_exact(idx.model(fx['model_id']))
    assert abs(gen[fx['field']] - fx['library_value']) < 1e-12
    assert abs(ex[fx['field']] - fx['exact_value_mechanism']) < 1e-12
    gap = abs(fx['library_value'] - fx['exact_value_mechanism'])
    if fx['graph_id'] in shown.LOOP_FREE:
        assert gap < 1e-12
    else:
        assert gap > 0.09


def test_minimal_reproduction_is_the_independent_parents_forward_pass(idx):
    fx = next(f for f in FIXTURE['models'] if f['why'].startswith('minimal reproduction'))
    m = idx.model(fx['model_id'])
    assert fx['graph_id'] == 'mediation' and fx['field'] == 'P(Y=1)'
    # BP without evidence = average Y's table over the product of its parents' marginals
    assert abs(bp.forward_independent_parents(m)['Y'] - fx['library_value']) < 1e-12
    assert abs(m.cond('Y') - fx['exact_value_mechanism']) < 1e-12
    assert engine.answer_marginal(fx['library_value'], True) != engine.answer_marginal(m.cond('Y'), True)


@pytest.mark.parametrize('fx', FIXTURE['items'], ids=lambda fx: str(fx['item_id']))
def test_library_prompt_numbers_equal_replica_rendering(items, idx, fx):
    row = items[items.id == fx['item_id']].iloc[0]
    mp, parsed = data.map_item(row, idx)
    assert mp.model_id == fx['model_id']
    assert parsed.numbers == fx['csv_numbers'] == fx['library_printed_percent']
    m = idx.model(fx['model_id'])
    qs = shown.quantities(fx['query_type'], idx.meta[fx['model_id']]['structure'])
    assert [q.label for q in qs] == fx['quantities']
    gen = comp.render(m, qs, 'gen')
    assert [engine.pct_int(v) for v in gen] == fx['library_printed_percent']
    assert max(abs(a - b) for a, b in zip(gen, fx["library_values"])) < 1e-12
    exact = [engine.pct_int(v) for v in comp.render(m, qs, 'exact')]
    assert exact == fx['exact_printed_percent'] != fx['csv_numbers']
