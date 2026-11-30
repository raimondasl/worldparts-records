"""Class-specific checks (C1, C2, C3, literal) with our own code only.

Readings used throughout:
- 'gen' (generator-faithful): a model's prompt numbers and its answer are computed the
  way CLadder's code computes them (pomegranate predict_proba = loopy BP, our replica).
- 'exact' (semantic): a model's prompt numbers are its true conditionals and its answer
  is the generator's estimand procedure with exact inference (the builder's choice).
- 'textbook' (arrowhead NDE/NIE only): Pearl's natural effects, exact.
"""
from __future__ import annotations

import itertools
from typing import Dict, List

import numpy as np
from scipy.optimize import linprog

import vcore as V

CH = 'X->V2,V2->Y'
FK = 'X->Y,V2->Y'
CO = 'V1->X,V1->Y,X->Y'
ME = 'X->V2,X->Y,V2->Y'
FD = 'V1->X,X->V3,V1->Y,V3->Y'
IV = 'V1->X,V2->X,V1->Y,X->Y'
AH = 'X->V3,V2->V3,X->Y,V2->Y,V3->Y'
DI = 'X->V3,X->V2,V2->Y,V3->Y'
DC = 'V1->V3,V1->X,X->Y,V3->Y'


# ---------------------------------------------------------------------------
# Formulas in the shown quantities (print order), our own derivation
# ---------------------------------------------------------------------------

def formula(qt, st, s):
    s = list(s)
    if qt in ('ate', 'ett', 'nie') and st in (CH, FK, ME, AH, DI) and len(s) == 2:
        return s[1] - s[0]
    if qt == 'ate' and st in (CO, DC):
        b = s[4]
        return (1 - b) * (s[1] - s[0]) + b * (s[3] - s[2])
    if (qt == 'ate' or qt == 'nie') and st == FD:
        px = s[6]
        inner1 = s[3] * (1 - px) + s[5] * px  # sum_x P(Y|x,V3=1)P(x)
        inner0 = s[2] * (1 - px) + s[4] * px
        return (s[1] - s[0]) * (inner1 - inner0)
    if qt == 'ate' and st == IV:  # Wald ratio, CLadder's own estimand string
        return (s[1] - s[0]) / (s[3] - s[2])
    if qt == 'ett' and st == FD:
        return (s[5] - s[4]) * (s[3] - s[2])
    if qt == 'ett' and st == DC:
        return s[5] * (s[3] - s[1]) + (1 - s[5]) * (s[2] - s[0])
    if qt == 'nde' and st == ME:
        return s[4] * (s[3] - s[1]) + (1 - s[4]) * (s[2] - s[0])
    if qt == 'nie' and st == ME:
        return (s[5] - s[4]) * (s[1] - s[0])
    if qt == 'marginal':
        return s[0] * s[2] + (1 - s[0]) * s[1]
    if qt == 'correlation':
        return s[2] / s[0] - s[1] / (1 - s[0])
    if qt == 'exp_away':  # sign only: value = P(X=0|V3=1) * (P(Y|1,1) - P(Y|0,1)); P(X|V3) not shown
        return s[4] - s[2]
    return None


def interval(k):
    return max(0.0, (k - 0.5) / 100), min(1.0, (k + 0.5) / 100)


def box_range(qt, st, nums, n_grid=0):
    """Range of formula over the rounding box (vertices; correlation also on a
    feasibility-respecting grid). Returns (lo, hi) or None if undefined."""
    ivs = [interval(k) for k in nums]
    vals = []
    for corner in itertools.product(*ivs):
        if qt == 'correlation':
            px, j0, j1 = corner
            if not (0 < px < 1) or j1 > px or j0 > 1 - px:
                continue
        try:
            v = formula(qt, st, corner)
        except ZeroDivisionError:
            continue
        if v is not None and np.isfinite(v):
            vals.append(v)
    if qt == 'correlation':
        # feasible boundary points: clamp j1 to px and j0 to 1-px on a grid of px
        lo_px, hi_px = ivs[0]
        for px in np.linspace(max(lo_px, 1e-6), min(hi_px, 1 - 1e-6), 401):
            for j0 in (ivs[1][0], min(ivs[1][1], 1 - px)):
                for j1 in (ivs[2][0], min(ivs[2][1], px)):
                    if j0 < ivs[1][0] - 1e-15 or j1 < ivs[2][0] - 1e-15:
                        continue
                    vals.append(formula(qt, st, (px, j0, j1)))
    if not vals:
        return None
    return min(vals), max(vals)


def labels_reachable(qt, pol, lo, hi):
    """Labels reachable by a value anywhere in [lo, hi] (continuous)."""
    pts = [lo, hi]
    for b in (0.0, 0.005, -0.005, 0.5):
        for e in (-1e-12, 0.0, 1e-12):
            x = b + e
            if lo <= x <= hi:
                pts.append(x)
    # midpoints between breakpoints
    srt = sorted(set(pts))
    pts += [(a + b) / 2 for a, b in zip(srt[:-1], srt[1:])]
    return sorted({V.answer(qt, x, pol) for x in pts if x != 0.0 or qt not in ('exp_away',)} - {'unknown'})


# ---------------------------------------------------------------------------
# Full verification of a candidate witness model (no shortcuts)
# ---------------------------------------------------------------------------

def check_model(params: Dict, meta_mid: dict, qt: str, nums: List[int], pol: bool, reading: str) -> Dict:
    m = V.M.from_params(params)
    sup = V.support_of(meta_mid, reading)
    viol = sup.violations(m.params_vector(), margin=1e-12)
    spec = V.shown_spec(qt, meta_mid['structure'])
    out = {'in_support': not viol, 'n_violations': len(viol), 'violations': viol[:3]}
    for be in ('bp', 'exact'):
        vals = V.render(m, spec, be)
        ints = [V.pct(x) for x in vals]
        val = V.estimand(qt, m, be)
        out[f'renders_{be}'] = ints == nums
        out[f'ints_{be}'] = ints
        out[f'value_{be}'] = val
        out[f'label_{be}'] = V.answer(qt, val, pol)
    if qt in ('nde', 'nie') and meta_mid['structure'] == AH:
        tv = V.tb_arrowhead(m, qt)
        out['value_textbook'] = tv
        out['label_textbook'] = V.answer(qt, tv, pol)
    return out


def params_with(meta_mid: dict, var: str, new) -> Dict:
    p = {k: (list(v) if isinstance(v, list) else v) for k, v in meta_mid['params'].items()}
    for k in p:
        if V._KEY.match(k).group(1) == var:
            p[k] = new
    return p


# ---------------------------------------------------------------------------
# C1: ETT on confounding (only P(X|V1) varies; analytic)
# ---------------------------------------------------------------------------

def _clip_polygon(poly, a, c):
    """keep {x : a.x >= c}"""
    out = []
    for i in range(len(poly)):
        p, q = poly[i], poly[(i + 1) % len(poly)]
        fp, fq = a @ p - c, a @ q - c
        if fp >= 0:
            out.append(p)
        if fp * fq < 0:
            t = fp / (fp - fq)
            out.append(p + t * (q - p))
    return out


def ett_conf(meta_mid, item, reading, eps=1e-6):
    m = V.M.from_params(meta_mid['params'])
    b = float(m.t['V1'])
    T = m.t['Y']  # axes (V1, X)
    d0, d1 = T[0, 1] - T[0, 0], T[1, 1] - T[1, 0]
    sup = V.support_of(meta_mid, reading)
    # params_vector order: V1 (1), X (2), Y (4)
    ix = (1, 2)
    poly = [np.array(p, float) for p in ((eps, eps), (1 - eps, eps), (1 - eps, 1 - eps), (eps, 1 - eps))]
    for a_, b_, g in sup.gaps:
        if a_ in ix and b_ in ix:
            a = np.zeros(2)
            a[ix.index(a_)] += 1
            a[ix.index(b_)] -= 1
            poly = _clip_polygon(poly, a, g + eps)
    lo_x = np.array([sup.lo[1], sup.lo[2]])
    hi_x = np.array([sup.hi[1], sup.hi[2]])
    for j in range(2):
        a = np.zeros(2); a[j] = 1
        poly = _clip_polygon(poly, a, lo_x[j] + eps)
        poly = _clip_polygon(poly, -a, -(hi_x[j] - eps))

    def ett(q):
        w = b * q[1] / (b * q[1] + (1 - b) * q[0])
        return (1 - w) * d0 + w * d1
    vals = [(ett(q), q) for q in poly]
    lo = min(vals, key=lambda t: t[0])
    hi = max(vals, key=lambda t: t[0])
    pol = item['polarity']
    reach = labels_reachable('ett', pol, lo[0], hi[0])
    res = {'range': [lo[0], hi[0]], 'reachable': reach, 'released_q': m.t['X'].tolist()}
    ref = (1 - b * m.t['X'][1] / (b * m.t['X'][1] + (1 - b) * m.t['X'][0])) * d0 +         b * m.t['X'][1] / (b * m.t['X'][1] + (1 - b) * m.t['X'][0]) * d1
    o_ = 'no' if item['label'] == 'yes' else 'yes'
    res['other_label_sign_level'] = bool((ref > 0 and lo[0] <= -V.CUT and V.answer('ett', lo[0], pol) == o_) or
                                         (ref < 0 and hi[0] >= V.CUT and V.answer('ett', hi[0], pol) == o_))
    other = 'no' if item['label'] == 'yes' else 'yes'
    if other in reach:
        # pick the extreme that gives the other label, mix 1% toward the released q
        q_rel = m.t['X']
        for cand in (lo, hi):
            if V.answer('ett', cand[0], pol) == other:
                for lam in (0.01, 1e-3, 1e-4, 0.0):  # stay strictly inside if possible
                    q = (1 - lam) * cand[1] + lam * q_rel
                    p = params_with(meta_mid, 'X', q.tolist())
                    w = check_model(p, meta_mid, 'ett', item['numbers'], pol, reading)
                    if w['label_bp'] == other:
                        break
                res['witness'] = {'q': q.tolist(), 'mix': lam, **w}
                break
    return res


# ---------------------------------------------------------------------------
# C1: arrowhead NDE / NIE (only P(Y|X,V2,V3) varies; linear programme)
# ---------------------------------------------------------------------------

def arrowhead(meta_mid, item, reading, eps=1e-6):
    qt = item['qt']
    m = V.M.from_params(meta_mid['params'])
    assert m.pa['Y'] == ('X', 'V2', 'V3') and m.pa['V3'] == ('X', 'V2')
    pk = {1: float(m.t['V2']), 0: 1 - float(m.t['V2'])}

    def pv(v, x, k):
        q = m.t['V3'][x, k]
        return q if v else 1 - q
    Qx = {x: {v: sum(pk[k] * pv(v, x, k) for k in (0, 1)) for v in (0, 1)} for x in (0, 1)}
    cells = list(itertools.product((0, 1), repeat=3))  # (x, k, v) in CPT flat order
    col = {c: j for j, c in enumerate(cells)}
    # shown P(Y=1|X=x,V3=v), exact (= BP here: X and V3 observed leave a tree)
    Aeq, beq = [], []
    for x, v in itertools.product((0, 1), repeat=2):
        row = np.zeros(8)
        den = sum(pk[k] * pv(v, x, k) for k in (0, 1))
        for k in (0, 1):
            row[col[(x, k, v)]] = pk[k] * pv(v, x, k) / den
        Aeq.append(row)
        beq.append(float(row @ m.t['Y'].ravel()))
    obj = {}
    for sem in ('gen', 'exact', 'textbook'):
        c = np.zeros(8)
        for k, v in itertools.product((0, 1), repeat=2):
            if qt == 'nde':
                if sem == 'gen':  # BP: do(X=0) leaves V2,V3 independent in Y's marginal
                    c[col[(1, k, v)]] += pk[k] * Qx[0][v]
                    c[col[(0, k, v)]] -= pk[k] * Qx[0][v]
                elif sem == 'exact':
                    c[col[(1, k, v)]] += pk[k] * Qx[0][v]
                    c[col[(0, k, v)]] -= pk[k] * pv(v, 0, k)
                else:
                    c[col[(1, k, v)]] += pk[k] * pv(v, 0, k)
                    c[col[(0, k, v)]] -= pk[k] * pv(v, 0, k)
            else:
                if sem == 'gen':
                    c[col[(0, k, v)]] += pk[k] * (Qx[1][v] - Qx[0][v])
                elif sem == 'exact':
                    c[col[(0, k, v)]] += pk[k] * Qx[1][v] - pk[k] * pv(v, 0, k)
                else:
                    c[col[(0, k, v)]] += pk[k] * (pv(v, 1, k) - pv(v, 0, k))
        obj[sem] = c
    sup = V.support_of(meta_mid, reading)
    off = 1 + 1 + 4  # V2, X, V3 entries precede Y in params_vector
    Aub, bub = [], []
    for a_, b_, g in sup.gaps:
        if a_ >= off and b_ >= off:
            row = np.zeros(8)
            row[a_ - off] -= 1
            row[b_ - off] += 1
            Aub.append(row)
            bub.append(-(g + eps))
    bounds = [(sup.lo[off + j] + eps, sup.hi[off + j] - eps) for j in range(8)]
    r0 = m.t['Y'].ravel()
    pol = item['polarity']
    res = {}
    for sem, c in obj.items():
        val0 = float(c @ r0)
        out = {'released_value': val0, 'released_label': V.answer(qt, val0, pol)}
        ext = {}
        for name, sg in (('min', 1), ('max', -1)):
            lp = linprog(sg * c, A_ub=np.array(Aub) if Aub else None, b_ub=np.array(bub) if bub else None,
                         A_eq=np.array(Aeq), b_eq=np.array(beq), bounds=bounds, method='highs')
            if lp.status == 0:
                ext[name] = lp.x
        if len(ext) < 2:
            out['status'] = 'lp-failed'
            res[sem] = out
            continue
        lo, hi = float(c @ ext['min']), float(c @ ext['max'])
        out['range'] = [lo, hi]
        out['reachable'] = labels_reachable(qt, pol, lo, hi)
        other = 'no' if item['label'] == 'yes' else 'yes'
        lab_key = {'gen': 'label_bp', 'exact': 'label_exact', 'textbook': 'label_textbook'}[sem]
        for name in ('min', 'max'):
            if V.answer(qt, float(c @ ext[name]), pol) == other:
                for lam in (0.01, 1e-3, 1e-4, 0.0):
                    r = (1 - lam) * ext[name] + lam * r0
                    p = params_with(meta_mid, 'Y', r.reshape(2, 2, 2).tolist())
                    w = check_model(p, meta_mid, qt, item['numbers'], pol, reading)
                    if w[lab_key] == other:
                        break
                out['witness_other_vs_key'] = {'mix': lam, **w}
                break
        # sign-level: the other label is reachable by a value on the other side of zero
        # from the released (key-path) value, at least 0.005 away from zero
        ref = val0
        out['other_label_sign_level'] = bool(
            (ref > 0 and lo <= -V.CUT and V.answer(qt, lo, pol) == other) or
            (ref < 0 and hi >= V.CUT and V.answer(qt, hi, pol) == other))
        res[sem] = out
    return res


# ---------------------------------------------------------------------------
# IV ATE
# ---------------------------------------------------------------------------

def iv_gen_reading(meta_mid, item, n=21):
    """Under the generator-faithful reading the prompt shows
    P_bp(Y|V2=v) = P(Y|do X=0) + ATE * P(X=1|V2=v) exactly (loopy BP treats V1 and X as
    independent). So the Wald ratio of the shown numbers is the ATE. Here: which labels
    are reachable when the four shown numbers move within their rounding intervals
    (box support), and an explicit, fully verified witness for each reachable label."""
    nums = item['numbers']  # [y0, y1, x0, x1]
    iv = [interval(k) for k in nums]
    sh = 1e-6  # stay strictly inside each rounding interval
    grids = [np.linspace(a + sh, b - sh, n) for a, b in iv]
    pol = item['polarity']
    found = {}
    for y0, y1, x0, x1 in itertools.product(*grids):
        if abs(x1 - x0) < 1e-12 or not (0 < x0 < 1 and 0 < x1 < 1):
            continue
        bb = (y1 - y0) / (x1 - x0)
        a = y0 - bb * x0
        if not (0 < a < 1 and 0 < a + bb < 1):
            continue
        lab = V.answer('ate', bb, pol)
        # keep the point farthest from every decision boundary (0, +-0.005)
        score = min(abs(bb), abs(abs(bb) - 0.005))
        if lab not in found or score > found[lab][0]:
            found[lab] = (score, (y0, y1, x0, x1, a, bb))
    out = {'reachable_box': sorted(found)}
    for lab, (_, (y0, y1, x0, x1, a, bb)) in found.items():
        # explicit model: V1 fair coin, V2 as released, X depends on V2 only, Y on X only
        pv2 = meta_mid['params']['p(V2)']
        # shrink toward the box centre a little so rounding is not on an edge
        params = {'p(V2)': pv2, 'p(V1)': 0.5, 'p(X | V1, V2)': [[x0, x1], [x0, x1]],
                  'p(Y | V1, X)': [[a, a + bb], [a, a + bb]]}
        out[f'witness_{lab}'] = check_model(params, meta_mid, 'ate', nums, pol, 'box')
    return out


# ---------------------------------------------------------------------------
# Marginal P(Y) under the generator-faithful reading (confounding, mediation)
# ---------------------------------------------------------------------------

def _t_range(y, w):
    """r1 in [lo, hi] such that (1-w) r0 + w r1 = y with r0, r1 in [0, 1]."""
    lo = np.maximum(0.0, (y - (1 - w)) / w)
    hi = np.minimum(1.0, y / w)
    return lo, hi


def marginal_gen_range(meta_mid, n=99):
    """Range of the generator's (BP) P(Y=1) over every box-support model whose
    BP-rendered prompt numbers P(X), P(Y|X=0), P(Y|X=1) equal the released model's
    exactly. Confounding: free P(V1), P(X|V1), P(Y|V1,X). Mediation: free P(V2|X), P(Y|X,V2).
    In both graphs BP equals exact for the shown numbers, and BP P(Y) treats Y's
    two parents as independent."""
    m = V.M.from_params(meta_mid['params'])
    st = meta_mid['structure']
    g = np.linspace(0.005, 0.995, n)
    A, Bg = np.meshgrid(g, g, indexing='ij')
    if st == CO:
        px = (1 - m.t['V1']) * m.t['X'][0] + m.t['V1'] * m.t['X'][1]
        ys = [V.marg_exact(m, {'X': x})['Y'] for x in (0, 1)]
        b, q0 = A, Bg
        q1 = (px - (1 - b) * q0) / b
        ok = (q1 > 0.001) & (q1 < 0.999)
        w = {1: b * q1 / px, 0: b * (1 - q1) / (1 - px)}  # P(V1=1 | X=x)
        lo_tot = np.zeros_like(A)
        hi_tot = np.zeros_like(A)
        for x, pxx in ((0, 1 - px), (1, px)):
            wx = np.clip(w[x], 1e-9, 1 - 1e-9)
            tlo, thi = _t_range(ys[x], wx)
            ok &= tlo <= thi
            c0 = (1 - b) * ys[x] / (1 - wx)
            c1 = b - (1 - b) * wx / (1 - wx)
            v1, v2 = c0 + c1 * tlo, c0 + c1 * thi
            lo_tot += pxx * np.minimum(v1, v2)
            hi_tot += pxx * np.maximum(v1, v2)
    elif st == ME:
        px = float(m.t['X'])
        ys = [V.marg_exact(m, {'X': x})['Y'] for x in (0, 1)]
        a0, a1 = A, Bg  # P(V2=1|X=0), P(V2=1|X=1)
        Q1 = (1 - px) * a0 + px * a1
        ok = np.ones_like(A, dtype=bool)
        lo_tot = np.zeros_like(A)
        hi_tot = np.zeros_like(A)
        for x, pxx, ax in ((0, 1 - px, a0), (1, px, a1)):
            tlo, thi = _t_range(ys[x], ax)
            ok &= tlo <= thi
            c0 = (1 - Q1) * ys[x] / (1 - ax)
            c1 = Q1 - (1 - Q1) * ax / (1 - ax)
            v1, v2 = c0 + c1 * tlo, c0 + c1 * thi
            lo_tot += pxx * np.minimum(v1, v2)
            hi_tot += pxx * np.maximum(v1, v2)
    else:
        return None
    if not ok.any():
        return None
    return float(lo_tot[ok].min()), float(hi_tot[ok].max())
