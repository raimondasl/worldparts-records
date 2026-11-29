"""C1: the graded answer needs a quantity the prompt never shows (threshold-free class).

Which (query type, graph) pairs are identified from the shown quantities depends on the
computation reading (comp.py). For every identified pair, `c3.formula` gives a function
of the shown quantities that equals the generator's estimand for *every* model of that
graph under that reading (tests/test_identification.py).

Not identified under the EXACT reading (prompt numbers = true probabilities):
- ETT, confounding. The estimand needs P(V1=1 | X=1), i.e. P(X | V1) (ett.py:42); the
  prompt shows P(Y | V1, X) and P(V1) only (ett.py:79).
- NDE and NIE, arrowhead. The generator's NDE/NIE (bayes.py:388-418) need the full table
  P(Y | X, V2, V3); the prompt shows P(Y | X, V3), P(V3 | X, V2), P(V2)
  (mediators.py:177, 263).
- ATE, IV. The ATE needs P(V1) and P(Y | V1, X); the prompt shows P(Y | V2) and
  P(X | V2) (interventional.py:28). With binary variables their ratio (the Wald
  ratio, CLadder's printed formula) is not the ATE in general.

Not identified under the GENERATOR-FAITHFUL reading (CLadder's own computation, BP):
- ETT confounding, NDE and NIE arrowhead, as above (BP does not change these prompts).
- The marginal question ('is Y more likely than not overall?') on all seven graphs with
  loops: the generator's P(Y=1) is a BP value that is not a function of the shown P(X)
  and P(Y | X).
- ATE on IV becomes identified: BP prints P(Y | V2=v) = P(Y | do(X=0)) + ATE * P(X=1 | V2=v),
  so the Wald ratio of the printed numbers is exactly the ATE (c3.py handles it).

A C1 item has two verified witnesses under one reading, one for each label (the
released model can be one of them when it renders the prompt under that reading). For
the analytic types the witnesses keep every shown quantity at the released model's
value and change only never-shown parameters ('released' mode).
"""
from __future__ import annotations

import itertools
from typing import Dict, List, Optional, Tuple

import numpy as np
from scipy.optimize import linprog

import comp
import engine
import shown
from witness import ItemContext, verify, witness_record, search_witness, random_starts, MARGIN

LOOPY = tuple(st for g, st in shown.GRAPH_STRUCTURE.items() if g not in shown.LOOP_FREE)
NON_IDENTIFIED = {
    'exact': {('ett', shown.CONFOUNDING), ('nde', shown.ARROWHEAD), ('nie', shown.ARROWHEAD),
              ('ate', shown.IV)},
    'gen': {('ett', shown.CONFOUNDING), ('nde', shown.ARROWHEAD), ('nie', shown.ARROWHEAD)}
    | {('marginal', st) for st in LOOPY},
}

INTERIOR_MIX = 0.01  # move a boundary solution 1% toward the base point to sit strictly inside


def non_identified(qt: str, structure: str, comp_: str) -> bool:
    return (qt, structure) in NON_IDENTIFIED[comp_]


def worked_formula(qt: str, structure: str, s: Dict[str, float]) -> Optional[float]:
    """The formula CLadder's own worked solution evaluates for the four exact-reading C1
    types, applied to shown values `s` (keyed by shown.Quantity.label):
    - ETT, confounding: the calculation template weights by P(V1), not P(V1 | X=1)
      (ett.py:56-60; the estimand string at ett.py:42 names P(V1=v|X=1));
    - NDE / NIE, arrowhead: the estimand strings at mediators.py:130-131 / 219-220;
    - ATE, IV: the Wald ratio (interventional.py:50)."""
    if (qt, structure) == ('ett', shown.CONFOUNDING):
        b = s['P(V1=1)']
        return (1 - b) * (s['P(Y=1|V1=0,X=1)'] - s['P(Y=1|V1=0,X=0)']) + b * (s['P(Y=1|V1=1,X=1)'] - s['P(Y=1|V1=1,X=0)'])
    if (qt, structure) == ('ate', shown.IV):
        return (s['P(Y=1|V2=1)'] - s['P(Y=1|V2=0)']) / (s['P(X=1|V2=1)'] - s['P(X=1|V2=0)'])
    if structure == shown.ARROWHEAD and qt in ('nde', 'nie'):
        pk = {1: s['P(V2=1)'], 0: 1 - s['P(V2=1)']}

        def pv(v, x, k):
            q = s[f'P(V3=1|X={x},V2={k})']
            return q if v else 1 - q
        if qt == 'nde':
            return sum((s[f'P(Y=1|X=1,V3={v})'] - s[f'P(Y=1|X=0,V3={v})']) * pv(v, 0, k) * pk[k]
                       for v in (0, 1) for k in (0, 1))
        return sum(s[f'P(Y=1|X=0,V3={v})'] * (pv(v, 1, k) - pv(v, 0, k)) * pk[k] for v in (0, 1) for k in (0, 1))
    return None


def _polygon_vertices(lo, hi, A, b):
    """Vertices of {x in [lo,hi]^2 : A x >= b} (2-D), by clipping the box."""
    poly = [np.array([lo[0], lo[1]]), np.array([hi[0], lo[1]]), np.array([hi[0], hi[1]]), np.array([lo[0], hi[1]])]
    for a, c in zip(A, b):
        new = []
        for i in range(len(poly)):
            p, q = poly[i], poly[(i + 1) % len(poly)]
            fp, fq = a @ p - c, a @ q - c
            if fp >= 0:
                new.append(p)
            if fp * fq < 0:
                t = fp / (fp - fq)
                new.append(p + t * (q - p))
        poly = new
        if not poly:
            break
    return poly


def ett_confounding(ctx: ItemContext) -> Dict:
    """Analytic range of the generator's ETT when only P(X | V1) (never shown) varies.

    With d_v = P(Y=1|V1=v,X=1) - P(Y=1|V1=v,X=0) and b = P(V1=1), the generator's ETT is
    (1-w) d_0 + w d_1 with w = P(V1=1|X=1) = b q1 / (b q1 + (1-b) q0), q_v = P(X=1|V1=v).
    This is monotone in each q along the support polygon's edges, so the extremes sit at
    its vertices. Every shown quantity is held at the released model's value. Both
    readings give the same values on this graph (comp.affected)."""
    m0 = ctx.model
    i0, i1 = m0.flat_index('X', (0,)), m0.flat_index('X', (1,))
    sup = ctx.support
    lo = np.array([sup.lo[i0], sup.lo[i1]]) + 1e-6
    hi = np.array([sup.hi[i0], sup.hi[i1]]) - 1e-6
    rows, rhs = [], []
    for a, c in zip(sup.A, sup.b):
        nz = np.nonzero(a)[0]
        if set(nz) <= {i0, i1}:
            rows.append(np.array([a[i0], a[i1]]))
            rhs.append(c + 1e-6)
    verts = _polygon_vertices(lo, hi, rows, rhs)
    th0 = m0.flat()
    vals = []
    for q in verts:
        th = th0.copy()
        th[i0], th[i1] = q
        vals.append((comp.estimand('ett', m0.with_flat(th), ctx.comp, ctx.definition, fast=True), th))
    vmin = min(vals, key=lambda t: t[0])
    vmax = max(vals, key=lambda t: t[0])
    return {'range': (vmin[0], vmax[0]), 'argmin': vmin[1], 'argmax': vmax[1],
            'free': ['P(X=1|V1=0)', 'P(X=1|V1=1)'], 'method': 'analytic (vertices of the support polygon)'}


# ---------------------------------------------------------------------------
# Linear programme over the outcome's table
# ---------------------------------------------------------------------------

def _block(m, var):
    i0 = m.flat_index(var, (0,) * len(m.parents[var])) if m.parents[var] else m.flat_index(var)
    return list(range(i0, i0 + 2 ** len(m.parents[var])))


def outcome_lp(ctx: ItemContext, base_theta: np.ndarray, free_var: str = 'Y',
               targets: Optional[np.ndarray] = None) -> Optional[Dict]:
    """Exact range of the estimand over the table of `free_var` (here always the outcome
    Y), with every other table fixed at `base_theta` and every shown quantity held at
    `targets` (default: the base point's own values).

    Every shown quantity used here and every estimand definition (generator recipe with
    exact inference or with BP, textbook) is linear in the outcome's table once the other
    tables are fixed, because Y is a sink. The coefficients are therefore read off the
    engine itself: value(table) = value(0) + sum_j table_j * (value(e_j) - value(0)).
    Linearity is re-checked at a random table before the programme is solved."""
    m_base = ctx.model.with_flat(base_theta)
    blk = _block(m_base, free_var)
    k = len(blk)

    def evaluate(tab):
        th = np.array(base_theta, dtype=float)
        th[blk] = tab
        mm = ctx.model.with_flat(th)
        return np.array(comp.render(mm, ctx.qs, ctx.comp, fast=True)), \
            comp.estimand(ctx.qt, mm, ctx.comp, ctx.definition, fast=True)

    try:
        r0, e0 = evaluate(np.zeros(k))
        R, E = [], []
        for j in range(k):
            e_j = np.zeros(k)
            e_j[j] = 1.0
            r, e = evaluate(e_j)
            R.append(r - r0)
            E.append(e - e0)
        R, E = np.array(R).T, np.array(E)  # R: (n_shown, k)
        t = np.random.default_rng(0).uniform(0.1, 0.9, k)
        rt, et = evaluate(t)
    except ZeroDivisionError:
        return None
    if np.max(np.abs(r0 + R @ t - rt)) > 1e-9 or abs(e0 + E @ t - et) > 1e-9:
        raise AssertionError('outcome table does not enter linearly')
    if targets is None:
        targets, _ = evaluate(np.asarray(base_theta)[blk])
    dep = np.any(np.abs(R) > 1e-15, axis=1)
    # shown quantities that do not depend on the free table must already match
    if np.max(np.abs((r0 - targets)[~dep]), initial=0.0) > 1e-12:
        return None
    Aeq, beq = R[dep], (targets - r0)[dep]
    sup = ctx.support
    pos = {g: j for j, g in enumerate(blk)}
    Aub, bub = [], []
    for a, bb in zip(sup.A, sup.b):
        nz = set(np.nonzero(a)[0])
        if nz and nz <= set(blk):
            row = np.zeros(k)
            for g in nz:
                row[pos[g]] = a[g]
            Aub.append(-row)
            bub.append(-(bb + 1e-6))
    bounds = [(sup.lo[g] + 1e-6, sup.hi[g] - 1e-6) for g in blk]
    out = {}
    for name, sgn in (('min', 1.0), ('max', -1.0)):
        res = linprog(sgn * E, A_ub=np.array(Aub) if Aub else None, b_ub=np.array(bub) if bub else None,
                      A_eq=Aeq if len(Aeq) else None, b_eq=beq if len(beq) else None, bounds=bounds,
                      method='highs')
        if res.status != 0:
            return None
        th = np.array(base_theta, dtype=float)
        th[blk] = res.x
        out[name] = (float(e0 + E @ res.x), th)
    return {'range': (out['min'][0], out['max'][0]), 'argmin': out['min'][1], 'argmax': out['max'][1],
            'free': f'P({free_var}=1 | its parents) ({k} entries)'}


def _restart_bases(ctx: ItemContext, n: int, seed: int) -> List[np.ndarray]:
    """Other starting points for the marginal question: random tables inside the support,
    with X's table shifted so that the shown P(X=1) equals the released value exactly
    (a common shift keeps every gap constraint). Y's table is replaced by the LP."""
    m0 = ctx.model
    xb = _block(m0, 'X')
    target_px = float(m0.cond('X'))
    out = []
    for th in random_starts(ctx, 4 * n, seed):
        mm = m0.with_flat(th)
        delta = target_px - float(mm.cond('X'))
        th2 = np.array(th, dtype=float)
        th2[xb] = th2[xb] + delta
        if np.any(th2[xb] <= ctx.support.lo[xb] + 1e-6) or np.any(th2[xb] >= ctx.support.hi[xb] - 1e-6):
            continue
        out.append(th2)
        if len(out) >= n:
            break
    return out


def _mix(th_extreme, th0, lam=INTERIOR_MIX):
    return (1 - lam) * np.asarray(th_extreme) + lam * np.asarray(th0)


def classify_range(qt: str, lo: float, hi: float, released: Optional[float] = None) -> Dict:
    """Which labels the range [lo, hi] of the estimand allows.
    - both_beyond_cut: the range reaches beyond +cut and beyond -cut around the label
      boundary (the builder's earlier 'clearly across zero' metric);
    - opposite_side_of_released: some value at least `cut` beyond the boundary on the
      opposite side from the released model's own value (stricter)."""
    thr = engine.threshold(qt)
    c = max(engine.cut(qt), 1e-12)
    pos = hi - thr >= c
    neg = lo - thr <= -c
    out = {'reaches_positive': bool(pos), 'reaches_negative': bool(neg), 'both_beyond_cut': bool(pos and neg)}
    if released is not None:
        out['opposite_side_of_released'] = bool((released > thr and neg) or (released < thr and pos))
    return out


def _witnesses_from_extremes(ctx, an, th0, reading, mode='released', cls='C1'):
    """Turn the extremes of an analytic range into verified witnesses, one per label."""
    summ, recs = {}, []
    ld = engine.label_direction(ctx.qt, ctx.polarity)
    for want in ('yes', 'no'):
        wd = 1 if want == 'yes' else -1
        ext = an['argmax'] if wd * ld > 0 else an['argmin']
        v = None
        for lam in (INTERIOR_MIX, 1e-3, 1e-4, 0.0):  # stay strictly inside if possible
            th = _mix(ext, an.get('base', th0), lam)
            v = verify(ctx, th, want)
            if v.ok:
                break
        summ[f'witness_{want}'] = bool(v.ok)
        summ[f'witness_{want}_value'] = v.value
        if v.ok:
            recs.append(witness_record(ctx, th, v, cls, mode, reading,
                                       {'range_of_estimand': list(an['range']), 'free_quantities': an['free'],
                                        'witness_for_label': want, 'interior_mix': lam}))
    return summ, recs


def analyse_c1(ctx: ItemContext, reading: str, n_restarts: int = 16) -> Tuple[Dict, List[dict]]:
    """Returns (summary, witness records) under ctx.comp / ctx.definition.
    `reading` names the support reading ('own-spec' or 'box'); ctx.support must match it."""
    key = (ctx.qt, ctx.structure)
    summ = {'item_id': ctx.item_id, 'query_type': ctx.qt, 'graph_id': ctx.graph, 'reading': reading,
            'computation': ctx.comp, 'definition': ctx.definition,
            'released_renders_prompt': ctx.released_renders_prompt()}
    recs: List[dict] = []
    th0 = ctx.model.flat()
    if not non_identified(ctx.qt, ctx.structure, ctx.comp):
        summ['status'] = 'identified'
        return summ, recs
    released_value = ctx.released_value()
    summ['released_value'] = released_value
    summ['released_label'] = engine.answer(ctx.qt, released_value, ctx.polarity)
    if key == ('ett', shown.CONFOUNDING) or ctx.qt in ('nde', 'nie') or ctx.qt == 'marginal':
        if not ctx.released_renders_prompt():
            summ['status'] = 'released-model-does-not-render-prompt'
            return summ, recs
        if ctx.qt == 'ett':
            an = ett_confounding(ctx)
        elif ctx.qt in ('nde', 'nie'):
            an = outcome_lp(ctx, th0)
            if an is not None:
                an['method'] = 'linear programme over P(Y | X, V2, V3)'
        else:
            # marginal question, generator-faithful reading: LP over Y's table at the released
            # point, then at random restarts of the other tables (P(X) held fixed)
            an = outcome_lp(ctx, th0)
            if an is not None:
                an['method'] = 'linear programme over the outcome table, with restarts of the other tables'
                an['base'] = th0
                other = 'no' if summ['released_label'] == 'yes' else 'yes'
                ld = engine.label_direction(ctx.qt, ctx.polarity)
                od = 1 if other == 'yes' else -1

                def reaches_other(a):
                    v = a['range'][1] if od * ld > 0 else a['range'][0]
                    return engine.answer(ctx.qt, v, ctx.polarity) == other
                n_tried = 0
                if not reaches_other(an):
                    for thb in _restart_bases(ctx, n_restarts, ctx.item_id):
                        n_tried += 1
                        a2 = outcome_lp(ctx, thb, targets=np.array(ctx.released_render()))
                        if a2 is None:
                            continue
                        # keep the widest range seen; witnesses come from the extremes
                        if a2['range'][0] < an['range'][0]:
                            an['range'] = (a2['range'][0], an['range'][1])
                            an['argmin'] = a2['argmin']
                            an['base_min'] = thb
                        if a2['range'][1] > an['range'][1]:
                            an['range'] = (an['range'][0], a2['range'][1])
                            an['argmax'] = a2['argmax']
                            an['base_max'] = thb
                        if reaches_other(an):
                            break
                summ['restarts_tried'] = n_tried
        if an is None:
            summ['status'] = 'lp-failed'
            return summ, recs
        lo, hi = an['range']
        summ.update({'method': an['method'], 'mode': 'released', 'range': [lo, hi], 'free_quantities': an['free']})
        summ.update(classify_range(ctx.qt, lo, hi, released_value))
        if ctx.qt == 'marginal':
            # mix each extreme toward its own base (a convex mix of two LP-feasible tables
            # on the same other tables stays feasible)
            ld = engine.label_direction(ctx.qt, ctx.polarity)
            for want in ('yes', 'no'):
                wd = 1 if want == 'yes' else -1
                use_max = wd * ld > 0
                ext = an['argmax'] if use_max else an['argmin']
                base = an.get('base_max' if use_max else 'base_min', th0)
                base_lp = outcome_lp(ctx, base, targets=np.array(ctx.released_render())) if base is not th0 else None
                centre = base if base_lp is None else 0.5 * (base_lp['argmin'] + base_lp['argmax'])
                v = None
                for lam in (INTERIOR_MIX, 1e-3, 1e-4, 0.0):
                    th = _mix(ext, centre, lam)
                    v = verify(ctx, th, want)
                    if v.ok:
                        break
                if not v.ok and summ['released_label'] == want:
                    th, v = th0, verify(ctx, th0, want)
                summ[f'witness_{want}'] = bool(v.ok)
                summ[f'witness_{want}_value'] = v.value
                if v.ok:
                    recs.append(witness_record(ctx, th, v, 'C1', 'released', reading,
                                               {'range_of_estimand': [lo, hi], 'free_quantities': an['free'],
                                                'witness_for_label': want, 'interior_mix': lam}))
        else:
            s2, r2 = _witnesses_from_extremes(ctx, an, th0, reading)
            summ.update(s2)
            recs.extend(r2)
        summ['status'] = 'done'
        return summ, recs
    if key == ('ate', shown.IV):  # exact reading only
        summ.update({'method': 'constrained search (SLSQP), inner bound', 'free_quantities': 'all except shown'})
        found = {}
        for want in ('yes', 'no'):
            th, v, mode, info = search_witness(ctx, want, ['released', 'face', 'interval'], n_random=3,
                                               seed=ctx.item_id)
            summ[f'witness_{want}'] = th is not None
            summ[f'search_{want}'] = info
            if th is not None:
                found[want] = (th, v, mode)
                summ[f'witness_{want}_value'] = v.value
                summ[f'witness_{want}_mode'] = mode
                recs.append(witness_record(ctx, th, v, 'C1', mode, reading, {'witness_for_label': want}))
        vals = [found[w][1].value for w in found]
        if vals:
            summ['range_found'] = [min(vals), max(vals)]
            summ.update(classify_range(ctx.qt, min(vals), max(vals), released_value))
        summ['status'] = 'done'
        return summ, recs
    summ['status'] = 'not-handled'
    return summ, recs
