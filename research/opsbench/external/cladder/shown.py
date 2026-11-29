"""Which quantities each CLadder prompt displays, in the order the prompt shows them.

A 'shown quantity' is one number the agent sees, rendered with format '.0%'.
The lists are transcribed from the generator (repo commit 3d2d1169):

- ate:  interventional.py:15-35 `_known_estimand_terms`
- ett:  ett.py:72-92 `_known_estimand_terms`
- nde:  mediators.py:163-182 `_known_estimand_terms`
- nie:  mediators.py:249-268 `_known_estimand_terms`
  Each term 'P(V|A,B)' becomes `scm.distribution(V, A, B)` (causal.py:44-49,
  bayes.py:307-316): P(V=1 | A=a, B=b) for (a, b) in itertools.product order,
  printed by the mechanism templates (base.py:553-581) in the same order.
- marginal: associative.py:69-73, 90-106: P(X=1), P(Y=1|X=0), P(Y=1|X=1).
- correlation: associative.py:224-228, 244-251: P(X=1), P(X=0,Y=1), P(X=1,Y=1).
- exp_away: associative.py:350-361, 427-433: X's own parameter (mechanism0
  template, base.py:553), then P(Y=1|X=i,V3=j) for (i, j) in product order.
- collider_bias: interventional.py:352-354, 422-429: a Pearson correlation printed
  with '.2f' (not graded; the answer ignores it).
- backadj and det-counterfactual show no probabilities.
"""
from __future__ import annotations

import itertools
from dataclasses import dataclass
from typing import Callable, Dict, List, Optional, Tuple

from engine import Model

# structure strings as in the meta-models (`structure` field)
CHAIN = 'X->V2,V2->Y'
FORK = 'X->Y,V2->Y'
COLLISION = 'X->V3,Y->V3'
CONFOUNDING = 'V1->X,V1->Y,X->Y'
MEDIATION = 'X->V2,X->Y,V2->Y'
FRONTDOOR = 'V1->X,X->V3,V1->Y,V3->Y'
IV = 'V1->X,V2->X,V1->Y,X->Y'
ARROWHEAD = 'X->V3,V2->V3,X->Y,V2->Y,V3->Y'
DIAMOND = 'X->V3,X->V2,V2->Y,V3->Y'
DIAMONDCUT = 'V1->V3,V1->X,X->Y,V3->Y'

GRAPH_STRUCTURE = {
    'chain': CHAIN, 'fork': FORK, 'collision': COLLISION, 'confounding': CONFOUNDING,
    'mediation': MEDIATION, 'frontdoor': FRONTDOOR, 'IV': IV, 'arrowhead': ARROWHEAD,
    'diamond': DIAMOND, 'diamondcut': DIAMONDCUT,
}
LOOP_FREE = {'chain', 'fork', 'collision'}  # no undirected cycle

TERMS: Dict[str, Dict[str, Optional[List[str]]]] = {
    'ate': {  # interventional.py:15-35
        CHAIN: ['P(Y|X)'], FORK: ['P(Y|X)'], COLLISION: None,
        CONFOUNDING: ['P(Y|V1,X)', 'P(V1)'], MEDIATION: ['P(Y|X)'],
        FRONTDOOR: ['P(V3|X)', 'P(Y|X,V3)', 'P(X)'], IV: ['P(Y|V2)', 'P(X|V2)'],
        ARROWHEAD: ['P(Y|X)'], DIAMOND: ['P(Y|X)'], DIAMONDCUT: ['P(Y|V1,X)', 'P(V1)'],
    },
    'ett': {  # ett.py:72-92
        CHAIN: ['P(Y|X)'], FORK: ['P(Y|X)'], COLLISION: None,
        CONFOUNDING: ['P(Y|V1,X)', 'P(V1)'], MEDIATION: ['P(Y|X)'],
        FRONTDOOR: ['P(Y|X,V3)', 'P(V3|X)'], IV: None,
        ARROWHEAD: ['P(Y|X)'], DIAMOND: ['P(Y|X)'], DIAMONDCUT: ['P(Y|X,V3)', 'P(V3|X)'],
    },
    'nde': {  # mediators.py:163-182 (only graphs with mediators and a known estimand run)
        MEDIATION: ['P(Y|X,V2)', 'P(V2|X)'],
        ARROWHEAD: ['P(Y|X,V3)', 'P(V3|X,V2)', 'P(V2)'],
    },
    'nie': {  # mediators.py:249-268
        CHAIN: ['P(Y|X)'], MEDIATION: ['P(Y|X,V2)', 'P(V2|X)'],
        FRONTDOOR: ['P(V3|X)', 'P(Y|X,V3)', 'P(X)'],
        ARROWHEAD: ['P(Y|X,V3)', 'P(V3|X,V2)', 'P(V2)'], DIAMOND: ['P(Y|X)'],
    },
}


@dataclass(frozen=True)
class Quantity:
    kind: str  # 'cond' (P(var=1|given)), 'param' (the CPT entry itself), 'joint' (P(given) with var=1)
    var: str
    given: Tuple[Tuple[str, int], ...]

    @property
    def label(self) -> str:
        g = ','.join(f'{k}={v}' for k, v in self.given)
        if self.kind == 'joint':
            return f'P({self.var}=1,{g})'
        return f'P({self.var}=1|{g})' if g else f'P({self.var}=1)'


def _parse_term(term: str) -> Tuple[str, Tuple[str, ...]]:
    body = term.strip()[2:-1]
    if '|' in body:
        v, pa = body.split('|')
        return v.strip(), tuple(p.strip() for p in pa.split(','))
    return body.strip(), ()


def quantities(qt: str, structure: str) -> Optional[List[Quantity]]:
    if qt in TERMS:
        terms = TERMS[qt].get(structure)
        if terms is None:
            return None
        out = []
        for t in terms:
            var, pa = _parse_term(t)
            for bits in itertools.product((0, 1), repeat=len(pa)):
                out.append(Quantity('cond', var, tuple(zip(pa, bits))))
        return out
    if qt == 'marginal':
        return [Quantity('cond', 'X', ()), Quantity('cond', 'Y', (('X', 0),)), Quantity('cond', 'Y', (('X', 1),))]
    if qt == 'correlation':
        return [Quantity('cond', 'X', ()), Quantity('joint', 'Y', (('X', 0),)), Quantity('joint', 'Y', (('X', 1),))]
    if qt == 'exp_away':
        return [Quantity('param', 'X', ())] + [Quantity('cond', 'Y', (('X', i), ('V3', j)))
                                                for i, j in itertools.product((0, 1), repeat=2)]
    return None


def value(m: Model, q: Quantity, cond_fn: Optional[Callable] = None) -> float:
    """Evaluate one shown quantity. `cond_fn(model, var, evidence)` replaces exact
    conditioning (used to emulate the original library); joints and parameters are
    always exact, as in the original (bayes.py:295-305; base.py:553)."""
    if q.kind == 'param':
        return float(m.cpt[q.var])
    if q.kind == 'joint':
        return m.prob(**{q.var: 1}, **dict(q.given))
    if cond_fn is None:
        return m.cond(q.var, **dict(q.given))
    return cond_fn(m, q.var, dict(q.given))


def render(m: Model, qs: List[Quantity], cond_fn=None) -> List[float]:
    return [value(m, q, cond_fn) for q in qs]
