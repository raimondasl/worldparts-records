"""Identification formulas, interval arithmetic over the shown numbers (C3), and the
literal reading.

- identified formula: for an identified (query type, graph) pair, a function of the
  shown quantities that equals the generator's estimand for every model of the graph
  (checked in tests/test_identification.py). For exp_away the label depends only on the
  sign, and sign(estimand) = sign(P(Y=1|X=1,V3=1) - P(Y=1|X=0,V3=1)) because
  estimand = (1 - P(X=1|V3=1)) * that difference.
- readings: under the exact reading (comp.py) the formulas below hold as written. Under
  the generator-faithful reading two things change: the marginal question on graphs
  with loops is no longer identified (it moves to C1), and ATE on IV becomes identified
  by the Wald ratio of the printed numbers, because BP prints
  P(Y=1 | V2=v) = P(Y=1 | do(X=0)) + ATE * P(X=1 | V2=v). Every other pair has the same
  prompt numbers and answer under both readings (comp.affected).
- interval arithmetic: each shown value may be anywhere in its rounding interval
  [k - 0.5, k + 0.5] percent (clipped to [0, 1]); probability constraints between
  shown values are respected (only correlation items have any: P(X=1, Y=1) <= P(X=1)
  and P(X=0, Y=1) <= 1 - P(X=1)).
- C3 (rounding tie): both labels are reachable inside the intervals; certified only
  when full models in the support that render the identical prompt are found for both.
- literal reading: the formula evaluated at the displayed numbers taken as exact.
"""
from __future__ import annotations

import itertools
from typing import Callable, Dict, List, Optional, Tuple

import numpy as np

import comp
import engine
import shown
from witness import ItemContext, search_witness, witness_record


def _f_simple(s):
    return s['P(Y=1|X=1)'] - s['P(Y=1|X=0)']


def _f_backdoor_v1(s):
    b = s['P(V1=1)']
    return (1 - b) * (s['P(Y=1|V1=0,X=1)'] - s['P(Y=1|V1=0,X=0)']) + b * (s['P(Y=1|V1=1,X=1)'] - s['P(Y=1|V1=1,X=0)'])


def _pv(s, var, given, v):
    p = s[f'P({var}=1|{given})']
    return p if v else 1 - p


def _f_frontdoor_ate(s):
    px = s['P(X=1)']
    tot = 0.0
    for v in (0, 1):
        dv = _pv(s, 'V3', 'X=1', v) - _pv(s, 'V3', 'X=0', v)
        tot += dv * (s[f'P(Y=1|X=1,V3={v})'] * px + s[f'P(Y=1|X=0,V3={v})'] * (1 - px))
    return tot


def _f_ett_frontdoor(s):
    return sum(s[f'P(Y=1|X=1,V3={v})'] * (_pv(s, 'V3', 'X=1', v) - _pv(s, 'V3', 'X=0', v)) for v in (0, 1))


def _f_ett_diamondcut(s):
    return sum(_pv(s, 'V3', 'X=1', v) * (s[f'P(Y=1|X=1,V3={v})'] - s[f'P(Y=1|X=0,V3={v})']) for v in (0, 1))


def _f_nde_mediation(s):
    return sum(_pv(s, 'V2', 'X=0', v) * (s[f'P(Y=1|X=1,V2={v})'] - s[f'P(Y=1|X=0,V2={v})']) for v in (0, 1))


def _f_nie_mediation(s):
    return sum(s[f'P(Y=1|X=0,V2={v})'] * (_pv(s, 'V2', 'X=1', v) - _pv(s, 'V2', 'X=0', v)) for v in (0, 1))


def _f_marginal(s):
    px = s['P(X=1)']
    return px * s['P(Y=1|X=1)'] + (1 - px) * s['P(Y=1|X=0)']


def _f_correlation(s):
    px = s['P(X=1)']
    return s['P(Y=1,X=1)'] / px - s['P(Y=1,X=0)'] / (1 - px)


def _f_exp_away_sign(s):
    return s['P(Y=1|X=1,V3=1)'] - s['P(Y=1|X=0,V3=1)']


def _f_iv_wald(s):
    """CLadder's printed IV formula (interventional.py:50 estimand string)."""
    return (s['P(Y=1|V2=1)'] - s['P(Y=1|V2=0)']) / (s['P(X=1|V2=1)'] - s['P(X=1|V2=0)'])


S = shown
FORMULAS: Dict[Tuple[str, str], Callable] = {
    ('ate', S.CHAIN): _f_simple, ('ate', S.FORK): _f_simple, ('ate', S.MEDIATION): _f_simple,
    ('ate', S.ARROWHEAD): _f_simple, ('ate', S.DIAMOND): _f_simple,
    ('ate', S.CONFOUNDING): _f_backdoor_v1, ('ate', S.DIAMONDCUT): _f_backdoor_v1,
    ('ate', S.FRONTDOOR): _f_frontdoor_ate,
    ('ett', S.CHAIN): _f_simple, ('ett', S.FORK): _f_simple, ('ett', S.MEDIATION): _f_simple,
    ('ett', S.ARROWHEAD): _f_simple, ('ett', S.DIAMOND): _f_simple,
    ('ett', S.FRONTDOOR): _f_ett_frontdoor, ('ett', S.DIAMONDCUT): _f_ett_diamondcut,
    ('nde', S.MEDIATION): _f_nde_mediation,
    ('nie', S.CHAIN): _f_simple, ('nie', S.DIAMOND): _f_simple, ('nie', S.MEDIATION): _f_nie_mediation,
    ('nie', S.FRONTDOOR): _f_frontdoor_ate,
}
for _st in S.GRAPH_STRUCTURE.values():
    FORMULAS[('marginal', _st)] = _f_marginal
    FORMULAS[('correlation', _st)] = _f_correlation
FORMULAS[('exp_away', S.COLLISION)] = _f_exp_away_sign
SIGN_ONLY = {('exp_away', S.COLLISION)}  # formula gives the sign of the estimand, not its value


def formula(qt: str, structure: str, comp_: str = 'exact') -> Optional[Callable]:
    """The identifying formula under a computation reading, or None if not identified."""
    if comp_ == 'gen':
        if qt == 'marginal' and structure not in (S.CHAIN, S.FORK, S.COLLISION):
            return None
        if (qt, structure) == ('ate', S.IV):
            return _f_iv_wald
    return FORMULAS.get((qt, structure))


def as_dict(qs: List[shown.Quantity], vals) -> Dict[str, float]:
    return {q.label: float(v) for q, v in zip(qs, vals)}


def box(numbers: List[int]) -> List[Tuple[float, float]]:
    return [engine.pct_interval(k) for k in numbers]


def iv_wald_box(numbers: List[int], n: int = 21) -> Tuple[float, float]:
    """Range of the Wald ratio over the rounding box, generator-faithful reading.
    Feasibility: the printed numbers must come from some model, i.e.
    a = y0 - ATE * x0 = P(Y=1 | do(X=0)) and a + ATE = P(Y=1 | do(X=1)) lie in [0, 1].
    Evaluated on an n^4 grid of each interval (plus its ends), so the range is an inner
    approximation; certification is by explicit witnesses."""
    ivs = box(numbers)  # order: P(Y|V2=0), P(Y|V2=1), P(X|V2=0), P(X|V2=1)
    g = [np.linspace(a + 1e-7, b - 1e-7, n) for a, b in ivs]
    y0, y1, x0, x1 = np.meshgrid(*g, indexing='ij')
    den = x1 - x0
    ok = np.abs(den) > 1e-12
    ate = np.where(ok, (y1 - y0) / np.where(ok, den, 1.0), np.nan)
    a = y0 - ate * x0
    ok &= (a >= 0) & (a <= 1) & (a + ate >= 0) & (a + ate <= 1)
    if not ok.any():
        return float('nan'), float('nan')
    return float(np.nanmin(ate[ok])), float(np.nanmax(ate[ok]))


def iv_wald_point(numbers: List[int], want_label: str, polarity: bool, n: int = 21):
    """A feasible point of the rounding box whose Wald ratio has `want_label`, as far from
    every label boundary as possible: (y0, y1, x0, x1, a, ate) or None."""
    ivs = box(numbers)
    g = [np.linspace(a + 1e-6, b - 1e-6, n) for a, b in ivs]
    y0, y1, x0, x1 = (v.ravel() for v in np.meshgrid(*g, indexing='ij'))
    den = x1 - x0
    ok = np.abs(den) > 1e-12
    ate = np.where(ok, (y1 - y0) / np.where(ok, den, 1.0), 0.0)
    a = y0 - ate * x0
    ok &= (a > 1e-6) & (a < 1 - 1e-6) & (a + ate > 1e-6) & (a + ate < 1 - 1e-6)
    best, score = None, -1.0
    for i in np.nonzero(ok)[0]:
        if engine.answer('ate', ate[i], polarity) != want_label:
            continue
        sc = min(abs(ate[i]), abs(abs(ate[i]) - engine.CUT))
        if sc > score:
            best, score = (y0[i], y1[i], x0[i], x1[i], a[i], ate[i]), sc
    return best


def box_range(qt: str, structure: str, qs: List[shown.Quantity], numbers: List[int],
              comp_: str = 'exact') -> Tuple[float, float]:
    """Range of the identified formula when each shown value lies in its rounding interval."""
    if comp_ == 'gen' and (qt, structure) == ('ate', S.IV):
        return iv_wald_box(numbers)
    f = formula(qt, structure, comp_)
    ivs = box(numbers)
    if qt == 'correlation':
        lab = [q.label for q in qs]
        ipx, i0, i1 = ivs[lab.index('P(X=1)')], ivs[lab.index('P(Y=1,X=0)')], ivs[lab.index('P(Y=1,X=1)')]
        lo, hi = np.inf, -np.inf
        for px in np.unique(np.concatenate([np.linspace(*ipx, 401), list(ipx)])):
            if not 0 < px < 1:
                continue
            j1max, j1min = min(i1[1], px), i1[0]
            j0max, j0min = min(i0[1], 1 - px), i0[0]
            if j1min > j1max or j0min > j0max:
                continue
            hi = max(hi, j1max / px - j0min / (1 - px))
            lo = min(lo, j1min / px - j0max / (1 - px))
        return float(lo), float(hi)
    vals = []
    for corner in itertools.product(*ivs):
        try:
            vals.append(f(as_dict(qs, corner)))
        except ZeroDivisionError:
            continue
    return float(min(vals)), float(max(vals))


def labels_in_range(qt: str, lo: float, hi: float, polarity: bool) -> set:
    """Labels the generator's rule gives to some value in [lo, hi]."""
    d = engine.label_direction(qt, polarity)
    thr, c = engine.threshold(qt), engine.cut(qt)
    out = set()
    a, b = d * (lo - thr), d * (hi - thr)
    lo2, hi2 = min(a, b), max(a, b)
    # 'yes' needs d*(v - thr) >= c (strictly > 0 when c == 0)
    if (hi2 >= c and c > 0) or (hi2 > 0 and c == 0):
        out.add('yes')
    if (lo2 < c and c > 0) or (lo2 <= 0 and c == 0):
        out.add('no')
    return out


def literal(qt: str, structure: str, qs, numbers, polarity, comp_: str = 'exact'
            ) -> Tuple[Optional[float], Optional[str]]:
    f = formula(qt, structure, comp_)
    s = as_dict(qs, [k / 100 for k in numbers])
    try:
        v = f(s)
    except ZeroDivisionError:
        return None, None
    lab = engine.answer(qt, v, polarity)
    return float(v), lab


def constructed_starts(ctx: ItemContext, want: str) -> List[np.ndarray]:
    """Simple models that render the prompt identically under BOTH readings, used as
    starting points for generator-faithful searches (they are verified like any other
    candidate). IV: V1 has no effect, X depends on V2 only and Y on X only, placed at a
    feasible point of the rounding box with the wanted label. Arrowhead ATE/ETT: Y
    depends on X only. Such models may violate the item's own spec; then the search
    continues from them."""
    out = []
    m0 = ctx.model
    if (ctx.qt, ctx.structure) == ('ate', S.IV):
        pt = iv_wald_point(ctx.numbers, want, ctx.polarity)
        if pt is not None:
            y0, y1, x0, x1, a, ate = pt
            mm = m0.copy()
            mm.cpt['X'] = np.array([[x0, x1], [x0, x1]])   # axes (V1, V2)
            mm.cpt['Y'] = np.array([[a, a + ate], [a, a + ate]])  # axes (V1, X)
            out.append(mm.flat())
    if (ctx.qt, ctx.structure) in (('ate', S.ARROWHEAD), ('ett', S.ARROWHEAD)):
        ivs = box(ctx.numbers)  # P(Y|X=0), P(Y|X=1)
        g0 = np.linspace(ivs[0][0] + 1e-6, ivs[0][1] - 1e-6, 41)
        g1 = np.linspace(ivs[1][0] + 1e-6, ivs[1][1] - 1e-6, 41)
        best, score = None, -1.0
        for y0, y1 in itertools.product(g0, g1):
            v = y1 - y0
            if engine.answer(ctx.qt, v, ctx.polarity) != want:
                continue
            sc = min(abs(v), abs(abs(v) - engine.CUT))
            if sc > score:
                best, score = (y0, y1), sc
        if best is not None:
            mm = m0.copy()
            y0, y1 = best
            mm.cpt['Y'] = np.array([[[y0, y0], [y0, y0]], [[y1, y1], [y1, y1]]])  # axes (X, V2, V3)
            out.append(mm.flat())
    return out


def analyse_c3(ctx: ItemContext, search: bool = True) -> Tuple[Dict, List[dict]]:
    lo, hi = box_range(ctx.qt, ctx.structure, ctx.qs, ctx.numbers, ctx.comp)
    if not np.isfinite(lo):
        labs = set()
    else:
        labs = labels_in_range(ctx.qt, lo, hi, ctx.polarity)
    thr, c = engine.threshold(ctx.qt), engine.cut(ctx.qt)
    lv, ll = literal(ctx.qt, ctx.structure, ctx.qs, ctx.numbers, ctx.polarity, ctx.comp)
    ll_eff = 'no' if ll == 'unknown' else ll
    summ = {'item_id': ctx.item_id, 'query_type': ctx.qt, 'graph_id': ctx.graph, 'computation': ctx.comp,
            'box_range': [lo, hi], 'labels_in_box': sorted(labs),
            'key_label_in_box': ctx.key_label in labs,
            'both_labels_in_box': labs == {'yes', 'no'},
            'sign_level': bool(lo - thr <= -max(c, 1e-15) and hi - thr >= max(c, 1e-15)) if c > 0
            else bool(lo - thr < 0 < hi - thr),
            'literal_value': lv, 'literal_label': ll,
            'literal_contradiction': ll is not None and ll_eff != ctx.key_label}
    recs = []
    if search and summ['both_labels_in_box']:
        for want in ('yes', 'no'):
            starts = constructed_starts(ctx, want) if ctx.comp == 'gen' else None
            th, v, mode, info = search_witness(ctx, want, ['interval'], n_random=3, seed=ctx.item_id,
                                               extra_starts=starts)
            summ[f'witness_{want}'] = th is not None
            if th is not None:
                summ[f'witness_{want}_value'] = v.value
                recs.append(witness_record(ctx, th, v, 'C3', mode, ctx.support.reading,
                                           {'witness_for_label': want, 'box_range': [lo, hi]}))
        summ['certified'] = bool(summ.get('witness_yes') and summ.get('witness_no'))
    return summ, recs
