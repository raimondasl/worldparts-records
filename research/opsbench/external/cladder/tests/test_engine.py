"""Exact enumeration against hand-computed toy models, and the answer rules."""
import math

import pytest

import bp
import engine
from engine import Model


def chain():
    # X -> V2 -> Y ; P(X=1)=0.3, P(V2=1|X)=[0.2, 0.9], P(Y=1|V2)=[0.1, 0.6]
    return Model.from_params({'p(X)': 0.3, 'p(V2 | X)': [0.2, 0.9], 'p(Y | V2)': [0.1, 0.6]})


def confounding():
    # V1 -> X, V1 -> Y, X -> Y
    return Model.from_params({'p(V1)': 0.4, 'p(X | V1)': [0.2, 0.7], 'p(Y | V1, X)': [[0.1, 0.5], [0.3, 0.9]]})


def mediation():
    # X -> V2, X -> Y, V2 -> Y
    return Model.from_params({'p(X)': 0.5, 'p(V2 | X)': [0.3, 0.8], 'p(Y | X, V2)': [[0.1, 0.4], [0.5, 0.9]]})


def test_chain_by_hand():
    m = chain()
    # P(V2=1) = 0.7*0.2 + 0.3*0.9 = 0.41 ; P(Y=1) = 0.59*0.1 + 0.41*0.6 = 0.305
    assert m.cond('V2') == pytest.approx(0.41, abs=1e-15)
    assert m.cond('Y') == pytest.approx(0.305, abs=1e-15)
    # P(Y=1|X=1) = 0.1*0.1 + 0.9*0.6 = 0.55 ; P(Y=1|X=0) = 0.8*0.1 + 0.2*0.6 = 0.20
    assert m.cond('Y', X=1) == pytest.approx(0.55, abs=1e-15)
    assert m.cond('Y', X=0) == pytest.approx(0.20, abs=1e-15)
    assert engine.gen_ate(m) == pytest.approx(0.35, abs=1e-15)
    # Bayes: P(X=1|Y=1) = 0.3*0.55/0.305
    assert m.cond('X', Y=1) == pytest.approx(0.3 * 0.55 / 0.305, abs=1e-15)
    assert sum(m.joint().ravel()) == pytest.approx(1.0, abs=1e-15)


def test_confounding_by_hand():
    m = confounding()
    # P(X=1) = 0.6*0.2 + 0.4*0.7 = 0.40 ; P(V1=1|X=1) = 0.28/0.40 = 0.7
    assert m.cond('X') == pytest.approx(0.40, abs=1e-15)
    assert m.cond('V1', X=1) == pytest.approx(0.7, abs=1e-15)
    # ATE = 0.6*(0.5-0.1) + 0.4*(0.9-0.3) = 0.48 ; ETT = 0.3*0.4 + 0.7*0.6 = 0.54
    assert engine.gen_ate(m) == pytest.approx(0.48, abs=1e-15)
    assert engine.gen_ett(m) == pytest.approx(0.54, abs=1e-15)
    assert engine.textbook_ett(m) == pytest.approx(0.54, abs=1e-15)
    # P(Y=1) = 0.6*(0.8*0.1 + 0.2*0.5) + 0.4*(0.3*0.3 + 0.7*0.9) = 0.108 + 0.288
    assert m.cond('Y') == pytest.approx(0.396, abs=1e-15)


def test_mediation_by_hand():
    m = mediation()
    # NDE = 0.7*(0.5-0.1) + 0.3*(0.9-0.4) = 0.43 ; NIE = 0.1*(0.2-0.7) + 0.4*(0.8-0.3) = 0.15
    assert engine.gen_nde(m) == pytest.approx(0.43, abs=1e-15)
    assert engine.gen_nie(m) == pytest.approx(0.15, abs=1e-15)
    assert engine.textbook_nde(m) == pytest.approx(0.43, abs=1e-15)
    assert engine.textbook_nie(m) == pytest.approx(0.15, abs=1e-15)
    # ATE = (0.2*0.5 + 0.8*0.9) - (0.7*0.1 + 0.3*0.4) = 0.82 - 0.19
    assert engine.gen_ate(m) == pytest.approx(0.63, abs=1e-15)
    assert list(engine.find_mediators(m, 'X', 'Y')) == ['V2']


def test_bp_replica_on_toys():
    # exact on a loop-free graph
    m = chain()
    assert bp.bp_marginals(m)['Y'] == pytest.approx(m.cond('Y'), abs=1e-14)
    assert bp.bp_cond(m, 'X', {'Y': 1}) == pytest.approx(m.cond('X', Y=1), abs=1e-14)
    # on the loopy mediation graph without evidence, BP treats X and V2 as independent parents of Y:
    # P_BP(Y=1) = sum_{x,v} P(Y|x,v) P(x) P(v), with P(V2=1) = 0.55 -> 0.4925 (exact is 0.505)
    m = mediation()
    assert m.cond('Y') == pytest.approx(0.505, abs=1e-15)
    assert bp.bp_marginals(m)['Y'] == pytest.approx(0.4925, abs=1e-12)
    assert bp.forward_independent_parents(m)['Y'] == pytest.approx(0.4925, abs=1e-15)


def test_do_is_hard_intervention():
    m = confounding()
    d = m.do(X=1)
    assert d.parents['X'] == ()
    assert d.cond('X') == 1.0
    # E[Y | do(X=1)] = 0.6*0.5 + 0.4*0.9
    assert d.cond('Y') == pytest.approx(0.66, abs=1e-15)


@pytest.mark.parametrize('v,pol,exp', [(0.0049, True, 'no'), (0.005, True, 'yes'), (-0.006, False, 'yes'),
                                       (0.3, False, 'no'), (0.0, True, 'unknown')])
def test_answer_ate(v, pol, exp):
    assert engine.answer_ate(v, pol) == exp


def test_answer_rules_other_types():
    # ETT: 'would it be more likely to see Y if not treated' is yes iff ETT <= -0.005
    assert engine.answer_ett(-0.33, True) == 'yes'
    assert engine.answer_ett(0.33, True) == 'no'
    assert engine.answer_ett(0.33, False) == 'yes'
    # NDE/NIE: exactly zero or near zero is 'no'
    assert engine.answer_mediation(0.004, True) == 'no'
    assert engine.answer_mediation(-0.2, False) == 'yes'
    # marginal: the cut applies to P(Y) itself, so the decision is P(Y) > 0.5
    assert engine.answer_marginal(0.501, True) == 'yes'
    assert engine.answer_marginal(0.5, True) == 'no'
    assert engine.answer_marginal(0.499, False) == 'yes'
    # explaining away: sign only, no near-zero cut
    assert engine.answer_exp_away(1e-4, True) == 'yes'
    assert engine.answer_exp_away(-1e-4, True) == 'no'
    # correlation
    assert engine.answer_correlation(0.0049, True) == 'no'
    assert engine.answer_correlation(-0.01, False) == 'yes'
    # collider bias ignores numbers: 'affects' -> no
    assert engine.answer_collider_bias(True) == 'no'
    assert engine.answer_collider_bias(False) == 'yes'
