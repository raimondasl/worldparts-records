"""Structural (number-free) query types."""
import pytest

import structural
from engine import Model


def test_fork_both_adjustment_sets_valid():
    # X -> Y <- V2: adjusting for V2 is valid too, but the generator lists only [] (interventional.py:197)
    m = Model.from_params({'p(V2)': 0.3, 'p(X)': 0.6, 'p(Y | X, V2)': [[0.1, 0.7], [0.4, 0.95]]})
    assert structural.valid_adjustment([m], ())
    assert structural.valid_adjustment([m], ('V2',))


def test_confounding_needs_v1():
    m = Model.from_params({'p(V1)': 0.4, 'p(X | V1)': [0.2, 0.7], 'p(Y | V1, X)': [[0.1, 0.5], [0.3, 0.9]]})
    assert structural.valid_adjustment([m], ('V1',))
    assert not structural.valid_adjustment([m], ())


def test_det_diamondcut_template_and_tables_disagree():
    spec = {'negation': True, 'conjunction': False}
    # tables (deterministic.py:220-222): X = V1, V3 = not V1, Y = X or V3
    m = Model.from_params({'p(V1)': 0.5, 'p(V3 | V1)': [1, 0], 'p(X | V1)': [0, 1], 'p(Y | X, V3)': [[0, 1], [1, 1]]})
    ev, act = {'V1': 1}, {'X': 0}
    y_tables = structural.solve_model(m, ev, act)  # V3 = not 1 = 0 -> Y = 0 or 0 = 0
    y_prompt = structural.solve_formulas(structural.described_mechanisms('diamondcut', spec), m.order, ev, act)
    assert (y_tables, y_prompt) == (0, 1)  # the sentence says V1 causes V3, so Y = 0 or 1 = 1
    # for every other graph the sentence and the tables agree
    for g in ['fork', 'mediation', 'confounding', 'chain', 'IV', 'arrowhead', 'frontdoor']:
        assert structural.described_mechanisms(g, spec) == structural.det_formulas(g, spec)


def test_formula_solver_order_independent():
    f = ['V2 = X', 'V3 = not V2', 'Y = V2 or V3']
    assert structural.solve_formulas(f, ['X', 'V3', 'V2', 'Y'], {}, {'X': 1}) == 1
    assert structural.solve_formulas(['Y = V2 and V3', 'V3 = not V2', 'V2 = X'], ['X', 'V3', 'V2', 'Y'], {}, {'X': 0}) == 0
