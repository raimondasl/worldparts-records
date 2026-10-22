"""Tests of the general witness search (run: python -m pytest test_gsearch.py -q, from this folder)."""
import itertools
import os
import sys

import numpy as np
import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import calm_check as C  # noqa: E402
import gsearch as G  # noqa: E402


def P(t, c, v):
    return G.Printed(t, c, v)


def test_identified_ate_has_no_c1_and_collapses_to_the_formula():
    """X -> Y, nothing else: the ATE is P(Y|X=1) - P(Y|X=0), fixed by the printed numbers."""
    g = G.Graph(["X", "Y"], [("X", "Y")])
    pr = [P({"Y": 1}, {"X": 1}, 0.62), P({"Y": 1}, {"X": 0}, 0.40)]
    out = G.analyse(g, G.ate(g, "Y", 1, "X", 1, 0), pr, seed=1)
    assert out["status"] == "none"
    assert out["exact_range"] == pytest.approx([0.22, 0.22], abs=1e-9)


def test_the_positive_control_cladder_item_20875_is_c1():
    """CLadder development item 20875 (ETT on confounding; the private notice's example 2a): P(V1) and P(Y | V1, X)
    are printed, P(X | V1) is not. Keeping every printed number, the ETT ranges from about -0.618 to +0.616 (the
    notice's own figures): C1. Our ETT here is E[Y_{x=1} - Y_{x=0} | X=1]; the notice's sign is the reverse."""
    g = G.Graph(["V1", "X", "Y"], [("V1", "X"), ("V1", "Y"), ("X", "Y")])
    pr = [P({"Y": 1}, {"V1": 0, "X": 0}, 0.70), P({"Y": 1}, {"V1": 0, "X": 1}, 0.08),
          P({"Y": 1}, {"V1": 1, "X": 0}, 0.38), P({"Y": 1}, {"V1": 1, "X": 1}, 1.00), P({"V1": 1}, {}, 0.27)]
    f = G.ett(g, "Y", 1, "X", 1, 0, 1)
    out = G.analyse(g, f, pr, seed=2)
    assert out["status"] == "C1"
    lo, hi = out["exact_range"]
    assert lo == pytest.approx(-0.62, abs=0.01) and hi == pytest.approx(0.62, abs=0.01)


def test_numbers_that_contradict_the_graph_print_no_model():
    """C's parents are B only, so P(C | B, A) cannot depend on A: no model prints both numbers."""
    g = G.Graph(["A", "B", "C"], [("A", "B"), ("B", "C")])
    pr = [P({"C": 0}, {"B": 0, "A": 0}, 0.30), P({"C": 0}, {"B": 0, "A": 1}, 0.40)]
    out = G.analyse(g, G.ate(g, "C", 0, "B", 0, 1), pr, seed=3)
    assert out["status"] == "no model prints the numbers" and out["feas_residual"] > 1e-3


def test_rounding_only_differences_are_c3():
    """An identified effect exactly at 0 at its printed values flips sign within 4-decimal rounding: C3, not C1."""
    g = G.Graph(["X", "Y"], [("X", "Y")])
    pr = [P({"Y": 1}, {"X": 1}, 0.5000), P({"Y": 1}, {"X": 0}, 0.5000)]
    out = G.analyse(g, G.ate(g, "Y", 1, "X", 1, 0), pr, seed=4)
    assert out["status"] == "C3"


def test_the_mediation_effects_match_the_textbook_formula():
    """X -> M -> Y, X -> Y: NDE = sum_m [P(y|x1,m) - P(y|x0,m)] P(m|x0); NIE = sum_m P(y|x1,m) [P(m|x1) - P(m|x0)]."""
    g = G.Graph(["X", "M", "Y"], [("X", "M"), ("X", "Y"), ("M", "Y")])
    rng = np.random.default_rng(5)
    th = rng.uniform(0.05, 0.95, g.K)

    def p(t, c):
        return g.prob(th, t, c)
    nde = sum((p({"Y": 1}, {"X": 1, "M": m}) - p({"Y": 1}, {"X": 0, "M": m})) * p({"M": m}, {"X": 0}) for m in (0, 1))
    nie = sum(p({"Y": 1}, {"X": 1, "M": m}) * (p({"M": m}, {"X": 0}) - p({"M": m}, {"X": 1})) for m in (0, 1))
    assert G.nde(g, "Y", 1, "X", 1, 0, 0)(th) == pytest.approx(nde, abs=1e-12)
    assert G.nie(g, "Y", 1, "X", 1, 0, 1)(th) == pytest.approx(nie, abs=1e-12)


@pytest.mark.parametrize("seed", range(5))
def test_the_independent_check_agrees_on_random_graphs(seed):
    """The frozen CLadder Model class (C.independent_effect) and gsearch give the same effect for every kind, on a
    random DAG over 6 nodes with random tables; and the same printed probabilities."""
    rng = np.random.default_rng(100 + seed)
    nodes = list("ABCDEF")
    edges = [(a, b) for i, a in enumerate(nodes) for b in nodes[i + 1:] if rng.random() < 0.45]
    edges = edges or [("A", "B")]
    g = G.Graph(nodes, edges)
    th = rng.uniform(0.05, 0.95, g.K)
    pairs = [(x, y) for x, y in itertools.permutations(nodes, 2) if y in g.descendants(x)]
    x, y = pairs[int(rng.integers(len(pairs)))]
    others = [v for v in nodes if v not in (x, y)]
    qs = [("ATE", dict(x=x, y=y, yv=1, a=1, b=0)), ("ETT", dict(x=x, y=y, yv=0, a=1, b=0, c=1)),
          ("NDE", dict(x=x, y=y, yv=1, a=0, b=1, m=1)), ("NIE", dict(x=x, y=y, yv=0, h=1, a=0, b=1)),
          ("CDE", dict(x=x, y=y, yv=1, do_a={x: 1, **{m: 0 for m in g.mediators(x, y)}},
                       do_b={x: 0, **{m: 0 for m in g.mediators(x, y)}}))]
    for kind, q in qs:
        assert C.independent_effect(g, th, kind, q) == pytest.approx(C.estimand(g, kind, q)(th), abs=1e-10), kind
    pr = [G.Printed({others[0]: 1}, {x: 0}, 0.0)]
    m = C._model(g, th)
    assert C._p(m, pr[0].target, pr[0].cond) == pytest.approx(g.prob(th, pr[0].target, pr[0].cond), abs=1e-12)


def test_the_calm_parser_reads_the_development_formats():
    """Step 4 forms seen in the development (-P) items."""
    def item(t, s4, s1="Check whether treatment (B) is a cause of outcome (D)."):
        return dict(Type=t, Reason={"Step 1": s1, "Step 4": s4})
    k, q, _ = C.parse_query(item("ATE", "ATE=P(C=0|do(A=0))-P(C=0|do(A=1))=P(C=0|A=0)-P(C=0|A=1)"))
    assert q == dict(x="A", y="C", yv=0, a=0, b=1)
    k, q, _ = C.parse_query(item("CDE", "CDE=P(D=0|do(B=0,C=0))-P(D=0|do(B=1,C=0))=sum_{A} [P(D=0|B=0,C=0,A)"))
    assert q["do_a"] == {"B": 0, "C": 0} and q["do_b"] == {"B": 1, "C": 0} and q["yv"] == 0
    k, q, _ = C.parse_query(item("ETT", "ETT=E[D_{C=1}-D_{C=0}|C=1]=P(D=0|C=1)-sum_{B} P(D=0|C=0,B)*P(B|C=1)"))
    assert q == dict(x="C", y="D", yv=0, a=1, b=0, c=1)
    k, q, _ = C.parse_query(item(
        "NDE", "NDE=sum_{C}sum_{A} [P(D=0|B=0,C,A)-P(D=0|B=1,C,A)]*P(C|B=1,A)*P(A)=[P(D=0|B=0,C=0,A=0) - P(D=0|B=1,"))
    assert q == dict(x="B", y="D", yv=0, a=0, b=1, m=1)
    k, q, _ = C.parse_query(item("NDE", "NDE=P(C=1|A=1)-P(C=1|A=0)",
                                 s1="Check whether there is an edge from treatment (A) to outcome (C)."))
    assert q == dict(x="A", y="C", yv=1, a=1, b=0, m=0)
    k, q, _ = C.parse_query(item(
        "NIE", "NIE=sum_{C}sum_{A} P(D=0|B=1,C,A)*[P(C|B=0,A)-P(C|B=1,A)]*P(A)=P(D=0|B=1,C=0,A=0)*[P(C=0|B=0,A"))
    assert q == dict(x="B", y="D", yv=0, h=1, a=0, b=1)
    k, q, _ = C.parse_query(item("CDE", "", s1="Check whether there is an edge from treatment (A) to outcome (C)."))
    assert q == dict(x="A", y="C", structural_zero=True)
