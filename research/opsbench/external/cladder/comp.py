"""The two computation readings, applied to both the prompt and the answer.

An item's prompt shows rounded probabilities and asks a yes/no question about a causal
quantity of a hidden model. Two readings say how a candidate model's prompt numbers and
answer are computed. Every class is counted under one reading at a time, with the
prompt and the answer computed the same way.

- 'exact': the prompt numbers are the model's true conditional probabilities, and the
  answer is CLadder's own estimand procedure (bayes.py:326-418) evaluated with exact
  enumeration. This reads the prompt as true statements about the world.
- 'gen' (generator-faithful): the prompt numbers and the answer are what CLadder's own
  code computes. That code obtains every conditional probability from pomegranate's
  `predict_proba` (bayes.py:320-324), which is loopy belief propagation (BP), an
  approximation on graphs with loops. We use our own BP replica (bp.py), which
  reproduces every stored answer value of the released models to 1.7e-15.

Answers can also use the textbook definition of an effect (`definition='textbook'`),
only under the exact reading; it differs from CLadder's own definition only for NDE
and NIE on the arrowhead graph.

`fast=True` selects bp.fast_gen_marginals (a closed form that equals the BP replica on
every query CLadder uses; tests/test_readings.py) for use inside searches. Witnesses are
always judged with fast=False.
"""
from __future__ import annotations

from typing import Callable, Dict, List, Optional, Tuple

import numpy as np

import bp
import engine
import shown
from engine import Model

COMPS = ('exact', 'gen')
DEFINITIONS = ('generator', 'textbook')


def marg_fn(comp: str, fast: bool = False) -> Optional[Callable]:
    if comp == 'exact':
        return None
    if comp == 'gen':
        return bp.fast_gen_marginals if fast else bp.bp_marg
    raise ValueError(comp)


def cond_fn(comp: str, fast: bool = False) -> Optional[Callable]:
    if comp == 'exact':
        return None
    if comp == 'gen':
        return bp.fast_gen_cond if fast else bp.faithful_cond
    raise ValueError(comp)


def render(m: Model, qs: List[shown.Quantity], comp: str, fast: bool = False) -> List[float]:
    return shown.render(m, qs, cond_fn(comp, fast))


def estimand(qt: str, m: Model, comp: str, definition: str = 'generator', fast: bool = False) -> float:
    if definition == 'textbook':
        if comp != 'exact':
            raise ValueError('the textbook definition is only used with exact computation')
        return engine.estimand(qt, m, textbook=True)
    return engine.estimand(qt, m, marg=marg_fn(comp, fast))


# ---------------------------------------------------------------------------
# Which (query type, graph) pairs does the reading change at all?
# ---------------------------------------------------------------------------

_AFFECTED: Dict[Tuple[str, str], Dict[str, bool]] = {}


def affected(qt: str, m: Model, trials: int = 30) -> Dict[str, bool]:
    """Whether the generator-faithful reading changes the prompt numbers ('render') or
    the answer value ('estimand') of query type `qt` on this graph, judged on `trials`
    random parameter draws (deterministic seed) with the BP replica. Cached per graph.
    Where neither changes, both readings give identical results for every model."""
    key = (qt, tuple((v, m.parents[v]) for v in m.order))
    if key not in _AFFECTED:
        rng = np.random.default_rng(20261008)
        qs = shown.quantities(qt, shown_structure(m))
        out = {'render': False, 'estimand': False}
        for _ in range(trials):
            mm = m.with_flat(rng.uniform(0.05, 0.95, size=m.flat().size))
            if qs is not None:
                a = np.array(render(mm, qs, 'exact'))
                b = np.array(shown.render(mm, qs, lambda mo, v, ev: bp.bp_cond(mo, v, ev)))
                out['render'] |= bool(np.max(np.abs(a - b)) > 1e-12)
            out['estimand'] |= bool(abs(estimand(qt, mm, 'exact') - estimand(qt, mm, 'gen')) > 1e-12)
        _AFFECTED[key] = out
    return _AFFECTED[key]


def shown_structure(m: Model) -> str:
    """The meta-model `structure` string of a model (edges parent->child, grouped by child
    in the meta-model's order)."""
    edges = []
    for v in m.order:
        for p in m.parents[v]:
            edges.append((p, v))
    s = ','.join(f'{a}->{b}' for a, b in edges)
    for name, st in shown.GRAPH_STRUCTURE.items():
        if set(st.split(',')) == set(s.split(',')):
            return st
    raise KeyError(s)
