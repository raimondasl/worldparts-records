"""Many cases of one pump station in one call: ``simulate_station_batch``, a separate entry point to opsim's station
solve (speed-up A, AVMIN.md section 17f).

It is built from opsim's own functions and changes nothing in opsim: ``simulate_station`` and every function a task
generator calls behave exactly as before. It lives in agentview/, not opsim/, so that opsim/, generators/ and
validation/ stay byte-identical to the generator's code: the benchmark's content hash (validation.seqval) and the
labeller's source pins cover every .py file there, and a new file under opsim/ would change both. AV-min's lint lets
this file alone take the opsim internals it needs (tests/test_avmin.py, OPSIM_ALLOW_FILE).

It exists for callers that solve the same station at many nearby parameter sets, such as the columns of a
finite-difference Jacobian. A station solve on a two-day record is mostly fixed per-call cost (about 17 root solves,
each a loop of small numpy operations), so solving the cases together costs little more than one case.

**How.** The cases' time steps are stacked on one element axis. Every element carries its own copy of the parameters
that may differ between cases (below), so the vectorised solve of ``opsim.station`` runs over all cases at once: the
lead-pump root, the header-head root with its nested root per running pump, the pump-curve evaluations, the
motor-slip iteration and Colebrook friction.

**Same bits as the single call.** Each element follows exactly the arithmetic of ``simulate_station``: the root
solves are elementwise (a converged element is frozen), the bracket searches are elementwise, and the motor-slip
Newton loop, whose stop the single call decides over all its elements, stops per case, at the iteration where that
case's own call would stop. Large subsets that the single call warm-starts from a coarse pre-solve
(``opsim.station.COARSE_MIN``) are sampled and interpolated per case. The final signals of every case are assembled by
``opsim.station``'s own code on that case's own objects. So every case's result is bit-identical to
``simulate_station`` on that case (tests/test_stationbatch.py checks every signal's bytes).

**Per-element parameters** (anything else must be the same in every case, or the batch falls back):
- every pipe's realised roughness and minor-loss multiplier (pump suction and discharge, main 1, main 2, outlet);
- each pump set's strainer and check-valve loss multipliers;
- each pump's as-built deviation (``AsBuilt``) and with it the runout coefficient;
- each motor's full-load speed ``n_fl`` and with it its full-load slip (the documented setting's slip leaf, H3b; review
  of the H3b build, 2026-10-17: a Jacobian column of a slip factor fell back to single calls);
- all drivers (levels, temperature, frequencies, valve command, which pumps run) and the record length;
- every field of ``StationCondition`` and of its ``UnitCondition`` entries (the leak exponent included).

**Fallback.** Cases that cannot be stacked are solved one at a time with ``simulate_station``: stations that differ in
anything else, steps of the isolated pocket (no pump running and the valve shut: a time-stepped state), and any batch
in which a solve fails (each case is then solved alone, so the failure stays with its own case). ``stats``, if given,
records whether the batch was stacked and why not.
"""

from __future__ import annotations

from dataclasses import fields, replace

import numpy as np

from opsim.core import Ctx, bcast
from opsim.hydraulics import friction_factor, leak_flow, minor_loss, positioner_play
from opsim.pump import AIR_K_H, AIR_K_P, CAV_DROP, CAV_ONSET, KAPPA_E, REV_C_H, REV_C_P, REV_C_Q, AsBuilt
from opsim.pumpunit import PumpUnit, UnitCondition
from opsim.roots import ConvergenceError, rtsafe
from opsim.station import CLOSED_SCALE, COARSE_MIN, StationCondition, _assemble, _main_ctx, simulate_station
from opsim.water import G, atmospheric_pressure, water_state

_NAN = float("nan")
_AB = ("f_q", "f_h", "s_h", "f_l", "s_l")


class _NotStackable(Exception):
    """The cases cannot share one stacked solve (handled by solving them one at a time)."""


# ------------------------------------------------------------------------------------------- per-element pieces


def _pipe_loss(pipe, q, nu, rough, umin, scaling=0.0):
    """``Pipe.loss`` with the realised roughness and minor-loss multiplier given per element (same arithmetic)."""
    q = np.asarray(q, dtype=float)
    a = pipe.area
    d = pipe.diameter
    aq = np.abs(q)
    re = aq * d / (a * nu)
    stated = rough if pipe.roughness_stated is None else pipe.roughness_stated
    rr = np.maximum(rough, np.asarray(scaling, dtype=float) * stated) / d
    f, dlnf = friction_factor(re, np.broadcast_to(rr, re.shape))
    coef = (f * pipe.length / d + pipe.k_minor * umin) / (2.0 * G * a * a)
    h = coef * q * aq
    fric = f * pipe.length / d / (2.0 * G * a * a)
    dh = 2.0 * coef * aq + fric * dlnf * aq
    small = re <= 1e-9
    if np.any(small):
        dh = np.where(small, 32.0 * np.broadcast_to(nu, q.shape) * pipe.length / (G * d * d * a), dh)
    return h, dh


def _curves(pump, q_imp, r_h, rho, w, alpha, reverse, f_q, f_h, s_h, f_l, s_l):
    """``PumpModel.curves`` with the as-built deviation given per element (same arithmetic)."""
    q_imp = np.asarray(q_imp, float)
    r_h = np.asarray(r_h, float)
    rev = np.asarray(reverse, bool)
    if np.any(rev):
        c_h = np.where(rev, REV_C_H, 1.0)
        c_q = np.where(rev, REV_C_Q, 1.0)
        c_p = np.where(rev, REV_C_P, 1.0)
    else:
        c_h = c_q = c_p = 1.0
    alpha = np.asarray(alpha, float)
    a_h = 1.0 - AIR_K_H * alpha
    a_p = 1.0 - AIR_K_P * alpha
    er = 1.0 - KAPPA_E * np.asarray(w, float)
    qs, hs = pump.q_s, pump.h_s
    x = q_imp / (c_q * r_h * qs)
    xa = x / f_q
    h, dh, ell, dell = pump.shape.all(xa)
    g = f_h * h + s_h * (x - 1.0)
    dg = f_h * dh / f_q + s_h
    m = 1.0 + s_l * (x - 1.0)
    pos = m > 0
    m = np.where(pos, m, 0.0)
    cl = f_q * f_h * f_l
    lsc = cl * m * ell
    dlsc = cl * (np.where(pos, s_l, 0.0) * ell + m * dell / f_q)
    ch = c_h * a_h * er
    H = ch * r_h**2 * hs * g
    dHdQ = ch * r_h * hs * dg / (c_q * qs)
    dHdr = ch * hs * r_h * (2.0 * g - x * dg)
    k = rho * G * qs * hs
    pi = x * er * g + lsc
    dpi = er * (g + x * dg) + dlsc
    cp = c_p * a_p * k
    P = cp * r_h**3 * pi
    dPdQ = cp * r_h**2 * dpi / (c_q * qs)
    dPdr = cp * r_h**2 * (3.0 * pi - x * dpi)
    return H, dHdQ, dHdr, P, dPdQ, dPdr


def _ab(c):
    return c.ab_f_q, c.ab_f_h, c.ab_s_h, c.ab_f_l, c.ab_s_l


class _BatchUnit(PumpUnit):
    """A pump set whose per-case parameters are read from the context, element by element: pipe roughness and
    minor-loss multipliers, the strainer and check-valve multipliers, the as-built curve and its runout coefficient,
    the motor's full-load speed and slip.
    Its own copies of those fields are NaN, so any use of them shows up. The speed iteration stops per case (``c.mid``,
    the case of each element). Every other method is PumpUnit's."""

    def suction_loss(self, q, c):
        h1, d1 = _pipe_loss(self.suction, q, c.nu, c.r_suc, c.um_suc)
        k = self.k_strainer * c.u_str + c.k_block
        h2, d2 = minor_loss(q, k, self.suction.area)
        return h1 + h2, d1 + d2

    def discharge_loss(self, q, c):
        h1, d1 = _pipe_loss(self.discharge, q, c.nu, c.r_dis, c.um_dis)
        if self.has_check:
            h2, d2 = minor_loss(q, self.k_check * c.u_chk, self.discharge.area)
            return h1 + h2, d1 + d2
        return h1, d1

    def _speed(self, q_imp, c):
        m = self.motor
        pr = m.p_rated
        n_ref = self.pump.n_ref
        n = np.where(c.slip, c.n_guess, c.n_fixed)
        if not np.any(c.slip):
            return c.n_fixed.copy()
        q_imp = np.broadcast_to(np.asarray(q_imp, float), n.shape)
        # the arrays one Newton step reads, cut down to the cases still iterating; the motor's n_fl and full-load slip
        # per element (the same float64 values the single call takes from its own motor)
        v = (q_imp, c.trim, c.rho, c.w, c.alpha, c.reverse, c.k_slow, c.n_sync, c.slip, c.mid, c.m_nfl,
             c.m_srpm) + _ab(c)
        act = None
        for _ in range(60):
            qa, trim, rho, w, alpha, rev, k_slow, n_sync, slip, mid, nfl, srpm, fq, fh, sh, fl, sl = v
            na = n if act is None else n[act]
            r_h = trim * na / n_ref
            _, _, _, P, _, dPdr = _curves(self.pump, qa, r_h, rho, w, alpha, rev, fq, fh, sh, fl, sl)
            pos = P > 0
            Pp = np.where(pos, P, 0.0)
            dPdn = np.where(pos, dPdr * trim / n_ref, 0.0)
            psi = na - k_slow * (n_sync - srpm * (Pp / pr) * (nfl / na))
            dpsi = 1.0 + k_slow * srpm * nfl / pr * (dPdn / na - Pp / na**2)
            step = np.where(slip, psi / dpsi, 0.0)
            na = na - step
            if act is None:
                n = na
            else:
                n[act] = na
            bad = ~(np.abs(step) <= 1e-11 * np.maximum(n_sync, 1.0))
            if not np.any(bad):
                break
            # a case stops where its own call would: when none of its elements moved by more than the tolerance
            going = np.zeros(int(mid.max()) + 1, bool)
            going[mid[bad]] = True
            keep = going[mid]
            if not np.all(keep):
                sel = np.flatnonzero(keep)
                act = sel if act is None else act[sel]
                v = tuple(a[sel] for a in v)
        else:
            raise ConvergenceError(f"{self.name}: slip iteration did not converge")
        n = np.where(c.slip, n, c.n_fixed)
        c.n_guess = n.copy()
        return n

    def eval(self, q_imp, c) -> dict:
        q_imp = np.asarray(q_imp, float)
        pump = self.pump
        n = self._speed(q_imp, c)
        r_h = c.trim * n / pump.n_ref
        H, dHdQ, dHdr, P, dPdQ, dPdr = _curves(pump, q_imp, r_h, c.rho, c.w, c.alpha, c.reverse, *_ab(c))
        Hp = np.maximum(H, 0.0)
        delta = np.zeros_like(H)
        npsha = np.full_like(H, np.nan)
        npsh3 = np.full_like(H, np.nan)
        worn = bool(np.any(c.cw > 0))
        q_pre = q_imp - c.cw * np.sqrt(Hp) if worn else q_imp
        hs_pre, dhs_pre = self.suction_loss(q_pre, c)
        v = q_pre / self.suction.area
        npsha = (c.H_src - hs_pre - self.z_eye + (c.p_atm - c.pv) / (c.rho * G) + v * v / (2.0 * G))
        ddelta_dq = np.zeros_like(H)
        if pump.npsh_s > 0:
            qp = np.maximum(q_imp, 0.0)
            npsh3 = pump.npsh3(qp, r_h)
            ratio = npsha / npsh3
            act = ratio < CAV_ONSET
            u = (CAV_ONSET - ratio) / (CAV_ONSET - 1.0)
            delta = np.where(act, CAV_DROP * u * u, 0.0)
            capped = delta > 0.3
            delta = np.minimum(delta, 0.3)
            if np.any(act):
                dqpre = 1.0 - c.cw / (2.0 * np.sqrt(np.maximum(Hp, 1e-12))) * dHdQ
                dnpa = (-dhs_pre + v / (G * self.suction.area)) * dqpre
                x = qp / (r_h * pump.q_s)
                dnp3 = r_h**2 * pump.npsh_s * (1.0 - pump.npsh_a) * 2.0 * x / (r_h * pump.q_s)
                dratio = (dnpa * npsh3 - npsha * dnp3) / npsh3**2
                ddelta_dq = np.where(act & ~capped, -2.0 * CAV_DROP * u / (CAV_ONSET - 1.0) * dratio, 0.0)
        H_imp = H * (1.0 - delta)
        sq = np.sqrt(np.maximum(H_imp, 0.0))
        q = q_imp - c.cw * sq if worn else q_imp
        hs, dhs = self.suction_loss(q, c) if (worn or np.any(delta > 0)) else (hs_pre, dhs_pre)
        hd, dhd = self.discharge_loss(q, c)
        H_suc = c.H_src - hs
        H_dis = H_suc + H_imp
        H_out = H_dis - hd
        m = self.motor
        pos = P > 0
        dPdn = np.where(pos, dPdr * c.trim / pump.n_ref, 0.0)
        Pp = np.where(pos, P, 0.0)
        dpsi_dn = 1.0 + c.k_slow * c.m_srpm * c.m_nfl / m.p_rated * (dPdn / n - Pp / n**2)
        dpsi_dq = c.k_slow * c.m_srpm * c.m_nfl / (m.p_rated * n) * np.where(pos, dPdQ, 0.0)
        dndq = np.where(c.slip, -dpsi_dq / dpsi_dn, 0.0)
        dHimp = (dHdQ + dHdr * c.trim / pump.n_ref * dndq) * (1.0 - delta) - H * ddelta_dq
        with np.errstate(divide="ignore", invalid="ignore"):
            dq = np.where(H_imp > 1e-12, 1.0 - c.cw / (2.0 * np.maximum(sq, 1e-9)) * dHimp, 1.0)
        dHout = -dhs * dq + dHimp - dhd * dq
        return dict(q_imp=q_imp, q=q, H_out=H_out, dHout=dHout, dq=dq, n=n, r_h=r_h, H_imp=H_imp,
                    P=P, H_suc=H_suc, H_dis=H_dis, npsha=npsha, npsh3=npsh3, delta=delta)

    def q_imp_high(self, c):
        r_h = c.trim * c.n_sync / self.pump.n_ref * c.k_slow
        rev_q = np.where(c.reverse, 0.65, 1.0)
        return 1.3 * c.x_ro * r_h * self.pump.q_s * rev_q + c.cw * np.sqrt(
            1.5 * r_h**2 * self.pump.h_s) + 1e-6


def _leak(p, c_leak, c, betas):
    """``leak_flow`` with the exponent per element: each distinct exponent is applied as the scalar the single call
    passes (``float(cond.beta_leak)``), so the power is computed exactly as there."""
    if len(betas) == 1:
        return leak_flow(p, c_leak, betas[0])
    q = np.empty(np.shape(p))
    dq = np.empty(np.shape(p))
    for i, b in enumerate(betas):
        m = c.beta_k == i
        if np.any(m):
            q[m], dq[m] = leak_flow(p[m], c_leak[m], b)
    return q, dq


def _main_residual(st, H, Q1, c, betas):
    """``station.main_residual`` with per-element pipes and leak exponent (same arithmetic)."""
    h1, dh1 = _pipe_loss(st.main1, Q1, c.nu, c.r_m1, c.um_m1, c.scaling)
    HL = H - h1
    QL, dQL = _leak(HL - st.z_leak, c.c_leak, c, betas)
    Q2 = Q1 - QL
    op = ~c.closed
    y = np.where(op, c.y, 1.0)
    vk = np.where(op, c.vk, 1.0)
    h2, dh2 = _pipe_loss(st.main2, Q2, c.nu, c.r_m2, c.um_m2, c.scaling)
    hv, dhv = st.valve.loss(Q2, y, vk)
    ho, dho = _pipe_loss(st.outlet, Q2, c.nu, c.r_out, c.um_out)
    dsum = dh2 + dhv + dho
    res = np.where(op, HL - h2 - hv - ho - c.H_res, -CLOSED_SCALE * Q2)
    rH = np.where(op, 1.0 + dsum * dQL, CLOSED_SCALE * dQL)
    rQ = np.where(op, -dh1 - dsum * (1.0 + dQL * dh1), -CLOSED_SCALE * (1.0 + dQL * dh1))
    return res, rH, rQ


def _lead_residual(st, u, x, ci, cm, others, betas, idx):
    s = u.eval_sub(x, ci, idx)
    H = s["H_out"]
    Q1 = s["q"].copy()
    dQ1 = s["dq"].copy()
    for uj, cj in others:
        qs, dqs = uj.standby_flow(H, cj.sub(idx))
        Q1 += qs
        dQ1 += dqs * s["dHout"]
    res, rH, rQ = _main_residual(st, H, Q1, cm.sub(idx), betas)
    return res, rH * s["dHout"] + rQ * dQ1


def _segments(mid):
    """(case, start, stop) of each run of one case in a sorted element subset."""
    if mid.size == 0:
        return []
    cut = np.flatnonzero(np.diff(mid)) + 1
    starts = np.concatenate([[0], cut])
    stops = np.concatenate([cut, [mid.size]])
    return [(int(mid[a]), int(a), int(z)) for a, z in zip(starts, stops, strict=True)]


# ------------------------------------------------------------------------------------------------------ the solve


def _lead_roots(st, units, uc, mc, on, kcount, betas, H_hdr, qimp, header_idx):
    """One running pump: the lead root in its impeller flow (station.simulate_station, same steps)."""
    nu_ = len(units)
    for i, u in enumerate(units):
        idx = np.flatnonzero(on[i] & (kcount == 1))
        if idx.size == 0:
            continue
        ci = uc[i].take(idx)
        cm = mc.take(idx)
        others = [(units[j], uc[j].take(idx)) for j in range(nu_) if j != i]
        q0, _ = u.zero_delivery(ci)
        f_lo, _ = _lead_residual(st, u, q0, ci, cm, others, betas, None)
        ok = f_lo >= 0
        if np.any(~ok):
            header_idx.append(idx[~ok])
        if not np.any(ok):
            uc[i].n_guess[idx] = ci.n_guess
            continue
        sel = np.flatnonzero(ok)
        ci2 = ci.take(sel)
        cm2 = cm.take(sel)
        oth2 = [(uj, cj.take(sel)) for uj, cj in others]

        def R2(x, j, u=u, ci=ci2, cm=cm2, others=oth2):
            return _lead_residual(st, u, x, ci, cm, others, betas, j)

        hi = u.q_imp_high(ci2)
        fhi, _ = R2(hi, None)
        for _ in range(60):
            bad = np.flatnonzero(fhi >= 0)
            if bad.size == 0:
                break
            hi[bad] = hi[bad] * 2.0 + 1e-3
            fhi[bad] = R2(hi[bad], bad)[0]
        else:
            raise ConvergenceError(f"{u.name}: lead bracket")
        # the coarse warm start of large subsets, decided and sampled per case
        x0 = None
        coarse = [(b, a, z) for b, a, z in _segments(ci2.mid) if z - a > COARSE_MIN]
        if coarse:
            cs_all = []
            for _b, a, z in coarse:
                k = (z - a) // 500
                cs_all.append(a + np.arange(0, z - a, k))
            cs_ = np.concatenate(cs_all)
            q0s = q0[sel]
            fls = f_lo[sel]
            xc = rtsafe(lambda x, j, cs_=cs_, R2=R2: R2(x, cs_ if j is None else cs_[j]), q0s[cs_], hi[cs_],
                        f_lo=fls[cs_], f_hi=fhi[cs_], xtol=1e-14, rtol=1e-13,
                        name=f"{st.name}:{u.name} lead (coarse)")
            x0 = np.full(sel.size, np.nan)
            o = 0
            for (_b, a, z), cs_b in zip(coarse, cs_all, strict=True):
                x0[a:z] = np.interp(np.arange(z - a), cs_b - a, xc[o:o + cs_b.size])
                o += cs_b.size
        x = rtsafe(R2, q0[sel], hi, x0=x0, f_lo=f_lo[sel], f_hi=fhi, xtol=1e-14, rtol=1e-13,
                   name=f"{st.name}:{u.name} lead")
        s_ = u.eval(x, ci2)
        idx2 = idx[sel]
        qimp[i, idx2] = x
        H_hdr[idx2] = s_["H_out"]
        uc[i].n_guess[idx2] = ci2.n_guess


def _header_solve(st, units, uc, mc, on, idx, H_src, H_res, betas, H_hdr, qimp, starts, warm=True):
    """station._header_solve on stacked cases (the coarse warm start decided and sampled per case)."""
    x0_H = None
    x0_q = None
    if warm:
        segs = [(b, a, z) for b, a, z in _segments(mc.mid[idx]) if z - a > COARSE_MIN]
        if segs:
            subs = []
            for _b, a, z in segs:
                k = (z - a) // 500
                subs.append(idx[a:z][::k])
            _header_solve(st, units, uc, mc, on, np.concatenate(subs), H_src, H_res, betas, H_hdr, qimp, starts,
                          warm=False)
            x0_H = np.full(idx.size, np.nan)
            x0_q = [np.full(idx.size, np.nan) for _ in units]
            coarse_el = np.zeros(idx.size, bool)
            for (b, a, z), sub in zip(segs, subs, strict=True):
                loc, sloc = idx[a:z] - starts[b], sub - starts[b]
                x0_H[a:z] = np.interp(loc, sloc, H_hdr[sub])
                for j in range(len(units)):
                    x0_q[j][a:z] = np.interp(loc, sloc, qimp[j, sub])
                coarse_el[a:z] = True
    cm = mc.take(idx)
    n = idx.size
    ons = on[:, idx]
    parts = []
    for j, u in enumerate(units):
        cj = uc[j].take(idx)
        cr = None
        if np.any(ons[j]):
            cr = u.prepare(cj.take(np.flatnonzero(ons[j])))
            if x0_q is not None:
                cr.x0 = np.where(coarse_el[ons[j]], np.clip(x0_q[j][ons[j]], cr.q0, cr.q_hi), cr.x0)
            pos = np.full(n, -1)
            pos[ons[j]] = np.arange(int(ons[j].sum()))
        else:
            pos = None
        parts.append(dict(u=u, cj=cj, run=ons[j], cr=cr, pos=pos,
                          qi=None if cr is None else cr.q0.copy()))

    def R(H, sel):
        m = H.size
        Q1 = np.zeros(m)
        dQ1 = np.zeros(m)
        for p in parts:
            u = p["u"]
            run = p["run"] if sel is None else p["run"][sel]
            ri = np.flatnonzero(run)
            si = np.flatnonzero(~run)
            if ri.size:
                gpos = p["pos"][(np.arange(n) if sel is None else sel)[ri]]
                crs = p["cr"].take(gpos)
                qi, q, dq, _ = u.solve_at_head(H[ri], crs)
                p["cr"].put(gpos, crs, u.CACHE)
                p["qi"][gpos] = qi
                Q1[ri] += q
                dQ1[ri] += dq
            if si.size:
                cs = p["cj"].take((np.arange(n) if sel is None else sel)[si])
                q, dq = u.standby_flow(H[si], cs)
                Q1[si] += q
                dQ1[si] += dq
        res, rH, rQ = _main_residual(st, H, Q1, cm.sub(sel), betas)
        return res, rH + rQ * dQ1

    hs = H_src[idx]
    hr = H_res[idx]
    top = np.maximum(hs, hr)
    for p in parts:
        if p["cr"] is not None:
            top[p["run"]] = np.maximum(top[p["run"]], p["cr"].Hout0)
    top = np.maximum(top, st.z_leak) + 2.0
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
    H = rtsafe(R, bot, top, x0=x0_H, f_lo=f_lo, f_hi=f_hi, xtol=1e-11, rtol=1e-14,
               name=f"{st.name} header")
    R(H, None)  # leaves the converged inner flows in the caches
    H_hdr[idx] = H
    for j, p in enumerate(parts):
        if p["cr"] is not None:
            gi = idx[p["run"]]
            qimp[j, gi] = p["qi"]
            uc[j].n_guess[gi] = p["cr"].n_guess


# --------------------------------------------------------------------------------------------------- set-up


def _skeleton_pipe(p):
    return replace(p, roughness=_NAN, u_minor=_NAN)


def _skeleton_unit(u):
    return replace(u, pump=replace(u.pump, asbuilt=AsBuilt(*([_NAN] * 5))), motor=replace(u.motor, n_fl=_NAN),
                   suction=_skeleton_pipe(u.suction), discharge=_skeleton_pipe(u.discharge), u_strainer=_NAN,
                   u_check=_NAN)


def _skeleton(st):
    """The station with every per-element field set to NaN (compared between cases, and used by the solve)."""
    return replace(st, units=tuple(_skeleton_unit(u) for u in st.units), main1=_skeleton_pipe(st.main1),
                   main2=_skeleton_pipe(st.main2), outlet=_skeleton_pipe(st.outlet))


def _same_structure(a, b, na=None):
    """Equal apart from the per-element fields (compared on neutral copies, ``na`` that of ``a`` if given)."""
    if a is b:
        return True
    if type(a) is not type(b) or len(a.units) != len(b.units):
        return False
    for ua, ub in zip(a.units, b.units, strict=True):
        if type(ua.pump) is not type(ub.pump):
            return False
    return (_neutral(a) if na is None else na) == _neutral(b)


def _neutral(st):
    """The skeleton with the NaN fields replaced by a fixed number, so that dataclass equality can compare it."""
    def pipe(p):
        return replace(p, roughness=0.0, u_minor=0.0)

    units = tuple(replace(u, pump=replace(u.pump, asbuilt=AsBuilt()), motor=replace(u.motor, n_fl=0.0),
                          suction=pipe(u.suction), discharge=pipe(u.discharge), u_strainer=0.0, u_check=0.0)
                  for u in st.units)
    return replace(st, units=units, main1=pipe(st.main1), main2=pipe(st.main2), outlet=pipe(st.outlet))


def _cat(ctxs):
    keys = list(ctxs[0].keys())
    return Ctx(**{k: np.concatenate([c._d[k] for c in ctxs]) for k in keys})


def _prepare(cases, slip, tfx):
    st0 = cases[0][0]
    nu_ = len(st0.units)
    per = []
    betas = []
    for b, (st, drv, cond) in enumerate(cases):
        cond = cond or StationCondition()
        units = st.units
        N = len(drv.t)
        ucond = list(cond.units) + [UnitCondition()] * (nu_ - len(cond.units))
        ws = water_state(drv.t_c, tfx)
        p_atm = float(atmospheric_pressure(st.site_elevation))
        H_src = bcast(drv.z_src, N) + bcast(cond.dz_src, N)
        H_res = bcast(drv.z_res, N)
        on = np.asarray(drv.on, bool).reshape(nu_, N)
        fr = np.asarray(drv.f, float).reshape(nu_, N)
        if np.any(on & ~(fr > 0)):
            raise _NotStackable("a running pump has a non-positive supply frequency")
        y = positioner_play(bcast(drv.u_valve, N), st.valve.deadband)
        beta = float(cond.beta_leak)
        bkey = np.float64(beta).tobytes()
        keys = [np.float64(v).tobytes() for v in betas]
        if bkey not in keys:
            betas.append(beta)
            keys.append(bkey)
        bk = keys.index(bkey)
        uc = [u.context(N, ucond[i], H_src, fr[i], ws, p_atm, slip) for i, u in enumerate(units)]
        mc = _main_ctx(st, N, cond, ws, H_res, y)
        kcount = on.sum(axis=0)
        if np.any((kcount == 0) & mc.closed):
            raise _NotStackable("steps of the isolated pocket (no pump running, valve shut)")
        mid = np.full(N, b)
        for i, u in enumerate(units):
            c = uc[i]
            c.mid = mid
            ab = u.pump.asbuilt
            for k in _AB:
                setattr(c, f"ab_{k}", np.full(N, getattr(ab, k), dtype=float))
            c.x_ro = np.full(N, u.pump.x_runout() if on[i].any() else _NAN, dtype=float)
            c.r_suc = np.full(N, u.suction.roughness, dtype=float)
            c.um_suc = np.full(N, u.suction.u_minor, dtype=float)
            c.u_str = np.full(N, u.u_strainer, dtype=float)
            c.r_dis = np.full(N, u.discharge.roughness, dtype=float)
            c.um_dis = np.full(N, u.discharge.u_minor, dtype=float)
            c.u_chk = np.full(N, u.u_check, dtype=float)
            c.m_nfl = np.full(N, u.motor.n_fl, dtype=float)
            c.m_srpm = np.full(N, u.motor.slip_rpm_fl, dtype=float)
        mc.mid = mid
        mc.beta_k = np.full(N, bk)
        for nm, p in (("m1", st.main1), ("m2", st.main2), ("out", st.outlet)):
            setattr(mc, f"r_{nm}", np.full(N, p.roughness, dtype=float))
            setattr(mc, f"um_{nm}", np.full(N, p.u_minor, dtype=float))
        per.append(dict(st=st, drv=drv, cond=cond, ws=ws, H_src=H_src, H_res=H_res, on=on, fr=fr, y=y, beta=beta,
                        uc=uc, mc=mc, N=N))
    return per, betas


def _solve(cases, slip, tfx):
    per, betas = _prepare(cases, slip, tfx)
    sk = _skeleton(cases[0][0])
    units = tuple(_BatchUnit(**{f.name: getattr(u, f.name) for f in fields(PumpUnit)}) for u in sk.units)
    nu_ = len(units)
    Ns = [d["N"] for d in per]
    starts = np.concatenate([[0], np.cumsum(Ns)[:-1]]).astype(int)
    n = int(sum(Ns))
    uc = [_cat([d["uc"][j] for d in per]) for j in range(nu_)]
    mc = _cat([d["mc"] for d in per])
    on = np.concatenate([d["on"] for d in per], axis=1)
    H_src = np.concatenate([d["H_src"] for d in per])
    H_res = np.concatenate([d["H_res"] for d in per])

    H_hdr = np.full(n, np.nan)
    qimp = np.zeros((nu_, n))
    kcount = on.sum(axis=0)
    header_idx = [np.flatnonzero(kcount >= 2), np.flatnonzero((kcount == 0) & ~mc.closed)]
    _lead_roots(sk, units, uc, mc, on, kcount, betas, H_hdr, qimp, header_idx)
    hidx = np.unique(np.concatenate(header_idx)) if header_idx else np.array([], int)
    if hidx.size:
        _header_solve(sk, units, uc, mc, on, hidx, H_src, H_res, betas, H_hdr, qimp, starts)
    return per, uc, mc, H_hdr, qimp, starts


def simulate_station_batch(cases, *, slip: bool = True, temperature_effects: bool = True, errors: str = "raise",
                           stats: dict | None = None):
    """Solve every (PumpStation, StationDrivers, StationCondition | None) case of one station in one stacked call.

    Returns one SimResult per case, each bit-identical to
    ``simulate_station(*case, slip=..., temperature_effects=...)``. errors='raise' raises the first failing case's
    exception, as a loop of single calls would; errors='return' puts the exception in that case's slot instead.
    ``stats`` (a dict), if given, gets 'batched' (bool) and 'why' (str)."""
    if errors not in ("raise", "return"):
        raise ValueError(f"errors must be 'raise' or 'return', not {errors!r}")
    cases = [(st, drv, cond) for st, drv, cond in cases]
    stats = {} if stats is None else stats
    stats.update(batched=False, why="")
    if not cases:
        return []
    why = ""
    if len(cases) == 1:
        why = "one case"
    else:
        try:
            n0 = _neutral(cases[0][0])
            same = all(_same_structure(cases[0][0], c[0], n0) for c in cases[1:])
        except Exception:  # noqa: BLE001 - a field that does not compare: not stackable
            same = False
        if not same:
            why = "cases differ in structure (more than the per-element parameters)"
    if not why:
        try:
            per, uc, mc, H_hdr, qimp, starts = _solve(cases, slip, temperature_effects)
        except _NotStackable as e:
            why = str(e)
        except Exception as e:  # noqa: BLE001 - any failure: each case alone, so it stays that case's own
            why = f"stacked solve failed ({type(e).__name__}: {e})"
    if why:
        stats["why"] = why
        return _one_by_one(cases, slip, temperature_effects, errors)
    stats["batched"] = True
    out = []
    for b, d in enumerate(per):
        sl = np.arange(starts[b], starts[b] + d["N"])
        st = d["st"]
        try:
            res = _assemble(st, d["drv"], d["ws"], st.units, [c.take(sl) for c in uc], mc.take(sl), d["on"],
                            d["fr"], d["y"], d["H_src"], d["H_res"], H_hdr[sl], qimp[:, sl], np.zeros(d["N"]),
                            d["beta"], slip, temperature_effects, np.zeros(d["N"], bool))
        except Exception as e:  # noqa: BLE001 - that case's own call would raise the same
            if errors == "raise":
                raise
            res = e
        out.append(res)
    return out


def _one_by_one(cases, slip, tfx, errors):
    out = []
    for st, drv, cond in cases:
        try:
            out.append(simulate_station(st, drv, cond, slip=slip, temperature_effects=tfx))
        except Exception as e:  # noqa: BLE001
            if errors == "raise":
                raise
            out.append(e)
    return out


__all__ = ["simulate_station_batch"]
