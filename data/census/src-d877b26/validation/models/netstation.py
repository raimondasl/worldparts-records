"""Vectorised steady solve of the pump-station network, generic in its components.

The formulation is opsim's (sealed appendix A1): with one pump running, a monotone root in that pump's
impeller flow; with two or more running (or a lead pump that cannot open its check valve, or none
running with the valve open), a monotone root in the header head with a nested monotone root per
running pump. Every root is bracketed and solved by the safeguarded Newton-bisection ``opsim.roots.
rtsafe``. The difference from ``opsim.station.simulate_station`` is that every element (a sample of a
parameter set) carries its own component parameters, so a whole batch of parameter sets (a Jacobian)
is one solve.

Components are duck-typed:

* a *unit adapter* ``U`` with ``U.eval(q_imp, c)`` (opsim ``PumpUnit.eval`` semantics),
  ``U.standby_flow(H, c)``, ``U.q_high(c)`` and ``U.electrical(P, on)``; ``c`` is a ``Ctx`` holding the
  per-element parameters, sliced with ``c.take(idx)``;
* a *main adapter* ``M`` with ``M.residual(H, Q1, c)`` (opsim ``main_residual`` semantics) and
  ``M.outputs(H, Q1, c)``.
"""

from __future__ import annotations

import numpy as np

from opsim.roots import ConvergenceError, expand_upper, rtsafe


def zero_delivery(U, c):
    """Impeller flow and branch-outlet head at zero delivered flow (the check valve's opening point)."""
    if hasattr(U, "zero_delivery"):
        return U.zero_delivery(c)
    n = c.H_src.size
    q0 = np.zeros(n)
    wm = np.flatnonzero(c.cw > 0)
    if wm.size:
        cw_ = c.take(wm)
        st0 = U.eval(np.zeros(wm.size), cw_)
        hi = cw_.cw * np.sqrt(np.maximum(st0["H_imp"], 0.0)) * 1.001 + 1e-12

        def fun(x, idx):
            cc = cw_.sub(idx)
            st = U.eval(x, cc)
            if idx is not None:
                cw_.n_guess[idx] = cc.n_guess
            return x - cc.cw * np.sqrt(np.maximum(st["H_imp"], 0.0)), st["dq"]

        hi, fhi = expand_upper(lambda x, j: fun(x, j)[0], np.zeros(wm.size), hi, target_sign=1,
                               name="zero-delivery bracket")
        q0[wm] = rtsafe(fun, np.zeros(wm.size), hi, f_hi=fhi, xtol=1e-15, rtol=1e-13, name="zero-delivery")
        c.n_guess[wm] = cw_.n_guess
    st = U.eval(q0, c)
    return q0, st["H_out"]


def _eval_sub(U, x, c, idx):
    cs = c.sub(idx)
    st = U.eval(x, cs)
    if idx is not None:
        c.n_guess[idx] = cs.n_guess
    return st


def _lead_residual(U, M, x, ci, cm, others, idx):
    s = _eval_sub(U, x, ci, idx)
    H = s["H_out"]
    Q1 = s["q"].copy()
    dQ1 = s["dq"].copy()
    for Uj, cj in others:
        qs, dqs = Uj.standby_flow(H, cj.sub(idx))
        Q1 = Q1 + qs
        dQ1 = dQ1 + dqs * s["dHout"]
    res, rH, rQ = M.residual(H, Q1, cm.sub(idx))
    return res, rH * s["dHout"] + rQ * dQ1


def _solve_at_head(U, H, c):
    """Delivered flow of a running pump set against header head H (c prepared with q0, Hout0, q_hi,
    Hout_hi, x0). Returns (q_imp, q, dq/dH)."""
    n = H.size
    is_open = c.Hout0 > H
    q_imp = c.q0.copy()
    q = np.zeros(n)
    dqdH = np.zeros(n)
    oi = np.flatnonzero(is_open)
    if oi.size:
        need = oi[c.Hout_hi[oi] >= H[oi]]
        if need.size:
            ck = c.take(need)
            Hk = H[need] - 1.0

            def fv(x, idx):
                return _eval_sub(U, x, ck, idx)["H_out"] - (Hk if idx is None else Hk[idx])

            hk, _ = expand_upper(fv, ck.q0, ck.q_hi, target_sign=-1, name="runout")
            c.q_hi[need] = hk
            c.Hout_hi[need] = U.eval(hk, ck)["H_out"]
            c.n_guess[need] = ck.n_guess
        co = c.take(oi)
        Ho = H[oi]

        def fun(x, idx):
            st = _eval_sub(U, x, co, idx)
            return st["H_out"] - (Ho if idx is None else Ho[idx]), st["dHout"]

        xs = rtsafe(fun, co.q0, co.q_hi, x0=co.x0, f_lo=co.Hout0 - Ho, f_hi=co.Hout_hi - Ho, xtol=1e-14,
                    rtol=1e-13, name="pump at head")
        st = U.eval(xs, co)
        q_imp[oi] = xs
        q[oi] = st["q"]
        dqdH[oi] = st["dq"] / st["dHout"]
        c.n_guess[oi] = co.n_guess
        c.x0[oi] = xs
    cl = np.flatnonzero(~is_open)
    if cl.size:
        d = H[cl] - c.Hout0[cl]
        q[cl] = -c.c_cv[cl] * np.sqrt(np.maximum(d, 0.0))
        dqdH[cl] = -c.c_cv[cl] / (2.0 * np.sqrt(np.maximum(d, 1e-8)))
    return q_imp, q, dqdH


def _header(units, ucs, M, mc, on, idx, H_src, H_res, z_leak, H_out, qimp, warm_H=None, warm_q=None):
    cm = mc.take(idx)
    n = idx.size
    ons = on[:, idx]
    parts = []
    for j, U in enumerate(units):
        cj = ucs[j].take(idx)
        cr = None
        pos = None
        if np.any(ons[j]):
            sel = np.flatnonzero(ons[j])
            cr = cj.take(sel)
            cr.q0, cr.Hout0 = zero_delivery(U, cr)
            cr.q_hi = U.q_high(cr)
            cr.Hout_hi = U.eval(cr.q_hi, cr)["H_out"]
            cr.x0 = cr.q0.copy() if warm_q is None else np.clip(warm_q[j][idx][sel], cr.q0, cr.q_hi)
            pos = np.full(n, -1)
            pos[sel] = np.arange(sel.size)
        parts.append(dict(U=U, cj=cj, run=ons[j], cr=cr, pos=pos, qi=None if cr is None else cr.q0.copy()))

    def R(H, sel):
        m = H.size
        Q1 = np.zeros(m)
        dQ1 = np.zeros(m)
        rows = np.arange(n) if sel is None else sel
        for p in parts:
            U = p["U"]
            run = p["run"][rows]
            ri = np.flatnonzero(run)
            si = np.flatnonzero(~run)
            if ri.size:
                gpos = p["pos"][rows[ri]]
                crs = p["cr"].take(gpos)
                qi, q, dq = _solve_at_head(U, H[ri], crs)
                for key in ("n_guess", "q_hi", "Hout_hi", "x0"):
                    getattr(p["cr"], key)[gpos] = getattr(crs, key)
                p["qi"][gpos] = qi
                Q1[ri] += q
                dQ1[ri] += dq
            if si.size:
                cs = p["cj"].take(rows[si])
                q, dq = U.standby_flow(H[si], cs)
                Q1[si] += q
                dQ1[si] += dq
        res, rH, rQ = M.residual(H, Q1, cm.sub(sel))
        return res, rH + rQ * dQ1

    hs = H_src[idx]
    hr = H_res[idx]
    top = np.maximum(hs, hr)
    for p in parts:
        if p["cr"] is not None:
            top[p["run"]] = np.maximum(top[p["run"]], p["cr"].Hout0)
    top = np.maximum(top, z_leak) + 2.0
    bot = np.minimum(hs, hr) - 2.0
    f_hi, _ = R(top, None)
    for _ in range(40):
        bad = np.flatnonzero(f_hi <= 0)
        if bad.size == 0:
            break
        top[bad] = top[bad] + 2.0 * (top[bad] - bot[bad])
        f_hi[bad] = R(top[bad], bad)[0]
    f_lo, _ = R(bot, None)
    for _ in range(40):
        bad = np.flatnonzero(f_lo >= 0)
        if bad.size == 0:
            break
        bot[bad] = bot[bad] - 2.0 * (top[bad] - bot[bad])
        f_lo[bad] = R(bot[bad], bad)[0]
    x0 = None if warm_H is None else warm_H[idx]
    H = rtsafe(R, bot, top, x0=x0, f_lo=f_lo, f_hi=f_hi, xtol=1e-11, rtol=1e-14, name="header")
    R(H, None)
    H_out[idx] = H
    for j, p in enumerate(parts):
        if p["cr"] is not None:
            gi = idx[p["run"]]
            qimp[j, gi] = p["qi"]
            ucs[j].n_guess[gi] = p["cr"].n_guess


def _joint_newton(units, ucs, M, mc, on, idx, H0, q0, maxiter=25):
    """Joint Newton on (H, q_imp of each running pump) for elements ``idx`` (at least one pump running,
    valve open), from a warm start. The Newton system is an arrowhead (each pump equation couples only
    its own flow and H), eliminated in closed form; steps are damped so no pump leaves (0, 3 q_start].
    Returns (H, q (n_units, n), converged mask). Elements that fail (for example a pump that cannot open
    its check valve) are left to the bracketed solver."""
    n = idx.size
    nu = len(units)
    H = H0.copy()
    q = q0.copy()
    run = on[:, idx]
    cs = [ucs[j].take(idx) for j in range(nu)]
    cm = mc.take(idx)
    ok = np.ones(n, bool)
    done = np.zeros(n, bool)
    qscale = np.maximum(np.abs(q), 1e-6)
    for _ in range(maxiter):
        act = np.flatnonzero(~done & ok)
        if act.size == 0:
            break
        Hs = H[act]
        Q1 = np.zeros(act.size)
        a_extra = np.zeros(act.size)
        F, dF, bq = {}, {}, {}
        for j, U in enumerate(units):
            rj = run[j, act]
            ri = np.flatnonzero(rj)
            si = np.flatnonzero(~rj)
            if ri.size:
                c = cs[j].take(act[ri])
                st = U.eval(q[j, act[ri]], c)
                cs[j].n_guess[act[ri]] = c.n_guess
                F[j] = (ri, st["H_out"] - Hs[ri])
                dF[j] = st["dHout"]
                bq[j] = st["dq"]
                Q1[ri] += st["q"]
                bad = (st["q"] <= 0) | ~np.isfinite(st["H_out"]) | (st["dHout"] >= 0)
                if np.any(bad):
                    ok[act[ri[bad]]] = False
            if si.size:
                c = cs[j].take(act[si])
                qs, dqs = U.standby_flow(Hs[si], c)
                Q1[si] += qs
                a_extra[si] += dqs
        res, rH, rQ = M.residual(Hs, Q1, cm.take(act))
        num = res.copy()
        den = rH + rQ * a_extra
        for j in F:
            ri, Fj = F[j]
            b = rQ[ri] * bq[j]
            num[ri] -= b * Fj / dF[j]
            den[ri] += b / dF[j]
        dH = -num / den
        conv = np.abs(dH) <= 1e-11 * np.maximum(1.0, np.abs(Hs))
        for j in F:
            ri, Fj = F[j]
            dq = (dH[ri] - Fj) / dF[j]
            lim = 0.5 * qscale[j, act[ri]]
            dqc = np.clip(dq, -lim, lim)
            conv[ri] &= np.abs(dq) <= 1e-14 + 1e-12 * np.abs(q[j, act[ri]])
            q[j, act[ri]] = np.maximum(q[j, act[ri]] + dqc, 1e-9)
        H[act] = Hs + dH
        done[act[conv]] = True
        bad = ~np.isfinite(H[act])
        ok[act[bad]] = False
    ok &= done
    return H, q, ok


def solve_station(units, ucs, M, mc, on, H_src, H_res, z_leak, warm_H=None, warm_q=None):
    """Header head H (E,) and impeller flows (n_units, E) of every element. ``on``: (n_units, E) bool.
    Elements with no pump running and the valve shut are not solved (NaN).

    With a warm start, elements with a pump running and the valve open are first solved by the joint
    Newton method; the rest (and any element it does not converge on) by the bracketed solves."""
    nu = len(units)
    E = H_src.size
    H = np.full(E, np.nan)
    qimp = np.zeros((nu, E))
    kcount = on.sum(axis=0)
    todo = np.ones(E, bool)
    if warm_H is not None and warm_q is not None:
        cand = np.flatnonzero((kcount >= 1) & ~mc.closed & np.isfinite(warm_H)
                              & np.all((warm_q > 0) | ~on, axis=0))
        if cand.size:
            Hj, qj, okj = _joint_newton(units, ucs, M, mc, on, cand, warm_H[cand], warm_q[:, cand].copy())
            good = cand[okj]
            H[good] = Hj[okj]
            qimp[:, good] = np.where(on[:, good], qj[:, okj], 0.0)
            todo[good] = False
    header_idx = [np.flatnonzero((kcount >= 2) & todo), np.flatnonzero((kcount == 0) & ~mc.closed & todo)]
    for i, U in enumerate(units):
        idx = np.flatnonzero(on[i] & (kcount == 1) & todo)
        if idx.size == 0:
            continue
        ci = ucs[i].take(idx)
        cm = mc.take(idx)
        others = [(units[j], ucs[j].take(idx)) for j in range(nu) if j != i]
        q0, _ = zero_delivery(U, ci)
        f_lo, _ = _lead_residual(U, M, q0, ci, cm, others, None)
        ok = f_lo >= 0
        if np.any(~ok):
            header_idx.append(idx[~ok])
        if not np.any(ok):
            ucs[i].n_guess[idx] = ci.n_guess
            continue
        sel = np.flatnonzero(ok)
        ci2 = ci.take(sel)
        cm2 = cm.take(sel)
        oth2 = [(Uj, cj.take(sel)) for Uj, cj in others]

        def R2(x, j, U=U, ci=ci2, cm=cm2, others=oth2):
            return _lead_residual(U, M, x, ci, cm, others, j)

        hi = U.q_high(ci2)
        fhi, _ = R2(hi, None)
        for _ in range(60):
            bad = np.flatnonzero(fhi >= 0)
            if bad.size == 0:
                break
            hi[bad] = hi[bad] * 2.0 + 1e-3
            fhi[bad] = R2(hi[bad], bad)[0]
        else:
            raise ConvergenceError("lead bracket")
        x0 = None
        if warm_q is not None:
            x0 = np.clip(warm_q[i][idx][sel], q0[sel], hi)
        x = rtsafe(R2, q0[sel], hi, x0=x0, f_lo=f_lo[sel], f_hi=fhi, xtol=1e-14, rtol=1e-13, name="lead")
        s_ = U.eval(x, ci2)
        idx2 = idx[sel]
        qimp[i, idx2] = x
        H[idx2] = s_["H_out"]
        ucs[i].n_guess[idx2] = ci2.n_guess
    hidx = np.unique(np.concatenate(header_idx)) if header_idx else np.array([], int)
    if hidx.size:
        _header(units, ucs, M, mc, on, hidx, H_src, H_res, z_leak, H, qimp, warm_H, warm_q)
    return H, qimp


def assemble(units, ucs, M, mc, on, H, qimp, H_src, names):
    """Signals of every element after the solve (opsim ``_assemble`` semantics)."""
    E = H.size
    sig = {"H_hdr": H}
    Q1 = np.zeros(E)
    for j, U in enumerate(units):
        c = ucs[j]
        r = on[j]
        pre = names[j] + "."
        q = np.zeros(E)
        n = np.zeros(E)
        Hp = np.zeros(E)
        P = np.zeros(E)
        H_suc = np.zeros(E)
        H_dis = np.zeros(E)
        ri = np.flatnonzero(r & np.isfinite(H))
        if ri.size:
            cr = c.take(ri)
            s = U.eval(qimp[j, ri], cr)
            closed_cv = s["H_out"] < H[ri] - 1e-7
            qv = s["q"]
            if np.any(closed_cv):
                d = H[ri] - s["H_out"]
                qv = np.where(closed_cv, -cr.c_cv * np.sqrt(np.maximum(d, 0.0)), qv)
            q[ri] = qv
            n[ri] = s["n"]
            Hp[ri] = s["H_imp"]
            P[ri] = s["P"]
            H_suc[ri] = np.where(closed_cv, c.H_src[ri], s["H_suc"])
            H_dis[ri] = np.where(closed_cv, c.H_src[ri] + s["H_imp"], s["H_dis"])
        si = np.flatnonzero(~r & np.isfinite(H))
        if si.size:
            cs = c.take(si)
            qs, _ = U.standby_flow(H[si], cs)
            q[si] = qs
            hs, _ = U.suction_loss(qs, cs)
            H_suc[si] = cs.H_src - hs
            H_dis[si] = H_suc[si]
        _, _, _, P_el = U.electrical(P, r & np.isfinite(H), c)
        Q1 += q
        sig.update({pre + "q": q, pre + "n": n, pre + "H": Hp, pre + "P_shaft": P, pre + "P_el": P_el,
                    pre + "H_suc": H_suc, pre + "H_dis": H_dis, pre + "q_imp": qimp[j]})
    out = M.outputs(np.where(np.isfinite(H), H, 0.0), Q1, mc)
    sig.update(out)
    sig["Q1"] = Q1
    return sig
