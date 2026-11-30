"""Archetype (a): pump station.

Layout: a sump (or suction main) at water level z_src; 1 to 3 pump sets, each with suction line,
strainer, pump, motor (some on a VFD), check valve and discharge line, joined at a common header;
a rising main (main1 to the leak point, main2 onwards) to a throttling valve and an outlet into a
reservoir at water level z_res. A leak Q_L = C_L p^beta can sit at the leak point.

Quasi-steady solve per time step, vectorised over steps grouped by configuration:

* one pump running: a single monotone root in the running pump's impeller flow; the header head, the
  standby check-valve leakage and the main (with the leak node) are explicit along the way;
* two or more running (or a lead pump that cannot open its check valve): a monotone root in the header
  head, with a nested monotone root per running pump (its flow against the header head);
* no pump running, valve open: a monotone root in the header head (standby leakage only);
* no pump running, valve closed: the header and main form an isolated pocket whose head is a slow state
  (compliance C_h): C_h dH/dt = -(check-valve leakage + leak), integrated by implicit Euler between
  steps (a pump-off pressure-hold test).
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from .core import Ctx, SimResult, bcast
from .hydraulics import Pipe, Valve, leak_flow, positioner_play
from .pumpunit import UnitCondition
from .roots import ConvergenceError, rtsafe
from .water import atmospheric_pressure, water_state

CLOSED_SCALE = 1000.0  # m per m3/s: residual scale when the valve is shut (flow must vanish)


@dataclass(frozen=True)
class PumpStation:
    units: tuple
    main1: Pipe
    main2: Pipe
    valve: Valve
    outlet: Pipe
    z_leak: float = 0.0  # elevation of the leak point on the main (m)
    z_header: float = 0.0  # header elevation (m), for pressure taps
    compliance: float = 5e-3  # m2: dV/dH of the header + main pocket (pipe elasticity, entrained air)
    site_elevation: float = 0.0
    z_min_op: float = 0.0  # minimum operating sump level (m); low_suction_level is measured from it
    duty: tuple = (0,)  # units running at the reference operating point
    name: str = "station"


@dataclass(frozen=True)
class StationDrivers:
    t: np.ndarray  # s
    t_c: np.ndarray  # water temperature, C
    z_src: np.ndarray  # sump water level, m above datum
    z_res: np.ndarray  # reservoir water level, m above datum
    on: np.ndarray  # (n_units, N) bool
    f: np.ndarray  # (n_units, N) commanded frequency, Hz (DOL units: nominal)
    u_valve: np.ndarray  # (N,) valve command, fraction of travel


@dataclass(frozen=True)
class StationCondition:
    units: tuple = ()  # UnitCondition per unit (missing: healthy)
    valve_k: object = 1.0  # Kv factor (throttled_valve)
    scaling: object = 0.0  # pipe_scaling: main1/main2 roughness as a multiple of stated (0: none)
    c_leak: object = 0.0  # leak coefficient C_L, m3/s per m^beta
    beta_leak: float = 0.75
    dz_src: object = 0.0  # suction level shift, m (low_suction_level)
    extra: dict = field(default_factory=dict)


def _main_ctx(st: PumpStation, n, cond: StationCondition, ws, H_res, y):
    kv = st.valve.kv(y) * bcast(cond.valve_k, n)
    return Ctx(nu=bcast(ws.nu, n), H_res=bcast(H_res, n), y=bcast(y, n), vk=bcast(cond.valve_k, n),
               scaling=bcast(cond.scaling, n), c_leak=bcast(cond.c_leak, n), closed=kv <= 1e-9)


def main_residual(st: PumpStation, H, Q1, c, beta):
    """Residual of the main given header head H and inflow Q1; with partial derivatives.

    Open valve: H_L - h2(Q2) - h_v(Q2) - h_out(Q2) - H_res, with H_L = H - h1(Q1),
    Q2 = Q1 - C_L (H_L - z_L)^beta. Closed valve: -S Q2. Increasing in H, decreasing in Q1."""
    h1, dh1 = st.main1.loss(Q1, c.nu, c.scaling)
    HL = H - h1
    QL, dQL = leak_flow(HL - st.z_leak, c.c_leak, beta)
    Q2 = Q1 - QL
    op = ~c.closed
    y = np.where(op, c.y, 1.0)
    vk = np.where(op, c.vk, 1.0)
    h2, dh2 = st.main2.loss(Q2, c.nu, c.scaling)
    hv, dhv = st.valve.loss(Q2, y, vk)
    ho, dho = st.outlet.loss(Q2, c.nu)
    dsum = dh2 + dhv + dho
    res = np.where(op, HL - h2 - hv - ho - c.H_res, -CLOSED_SCALE * Q2)
    rH = np.where(op, 1.0 + dsum * dQL, CLOSED_SCALE * dQL)
    rQ = np.where(op, -dh1 - dsum * (1.0 + dQL * dh1), -CLOSED_SCALE * (1.0 + dQL * dh1))
    return res, rH, rQ


def _lead_residual(st, u, x, ci, cm, others, beta, idx):
    """Main residual as a function of the single running pump's impeller flow (elements ``idx``)."""
    s = u.eval_sub(x, ci, idx)
    H = s["H_out"]
    Q1 = s["q"].copy()
    dQ1 = s["dq"].copy()
    for uj, cj in others:
        qs, dqs = uj.standby_flow(H, cj.sub(idx))
        Q1 += qs
        dQ1 += dqs * s["dHout"]
    res, rH, rQ = main_residual(st, H, Q1, cm.sub(idx), beta)
    return res, rH * s["dHout"] + rQ * dQ1


def simulate_station(st: PumpStation, drv: StationDrivers, cond: StationCondition | None = None, *,
                     slip: bool = True, temperature_effects: bool = True) -> SimResult:
    cond = cond or StationCondition()
    units = st.units
    nu_ = len(units)
    N = len(drv.t)
    ucond = list(cond.units) + [UnitCondition()] * (nu_ - len(cond.units))
    ws = water_state(drv.t_c, temperature_effects)
    p_atm = float(atmospheric_pressure(st.site_elevation))
    H_src = bcast(drv.z_src, N) + bcast(cond.dz_src, N)
    H_res = bcast(drv.z_res, N)
    on = np.asarray(drv.on, bool).reshape(nu_, N)
    fr = np.asarray(drv.f, float).reshape(nu_, N)
    if np.any(on & ~(fr > 0)):
        raise ValueError(f"{st.name}: a running pump has a non-positive supply frequency")
    y = positioner_play(bcast(drv.u_valve, N), st.valve.deadband)
    beta = float(cond.beta_leak)
    uc = [u.context(N, ucond[i], H_src, fr[i], ws, p_atm, slip) for i, u in enumerate(units)]
    mc = _main_ctx(st, N, cond, ws, H_res, y)

    H_hdr = np.full(N, np.nan)
    qimp = np.zeros((nu_, N))
    kcount = on.sum(axis=0)
    header_idx = [np.flatnonzero(kcount >= 2), np.flatnonzero((kcount == 0) & ~mc.closed)]

    # ---------------------------------------------------------------- one running pump: lead root
    for i, u in enumerate(units):
        idx = np.flatnonzero(on[i] & (kcount == 1))
        if idx.size == 0:
            continue
        ci = uc[i].take(idx)
        cm = mc.take(idx)
        others = [(units[j], uc[j].take(idx)) for j in range(nu_) if j != i]
        q0, _ = u.zero_delivery(ci)
        f_lo, _ = _lead_residual(st, u, q0, ci, cm, others, beta, None)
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
            return _lead_residual(st, u, x, ci, cm, others, beta, j)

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
        x0 = None
        if sel.size > COARSE_MIN:
            k = sel.size // 500
            cs_ = np.arange(0, sel.size, k)
            xc = rtsafe(lambda x, j, cs_=cs_, R2=R2: R2(x, cs_ if j is None else cs_[j]), q0[sel][cs_], hi[cs_],
                        f_lo=f_lo[sel][cs_], f_hi=fhi[cs_], xtol=1e-14, rtol=1e-13,
                        name=f"{st.name}:{u.name} lead (coarse)")
            x0 = np.interp(np.arange(sel.size), cs_, xc)
        x = rtsafe(R2, q0[sel], hi, x0=x0, f_lo=f_lo[sel], f_hi=fhi, xtol=1e-14, rtol=1e-13,
                   name=f"{st.name}:{u.name} lead")
        s_ = u.eval(x, ci2)
        idx2 = idx[sel]
        qimp[i, idx2] = x
        H_hdr[idx2] = s_["H_out"]
        uc[i].n_guess[idx2] = ci2.n_guess

    # ---------------------------------------------------------------- header-head roots
    hidx = np.unique(np.concatenate(header_idx)) if header_idx else np.array([], int)
    if hidx.size:
        _header_solve(st, units, uc, mc, on, hidx, H_src, H_res, beta, H_hdr, qimp)

    # ---------------------------------------------------------------- isolated pocket
    iso = (kcount == 0) & mc.closed
    Q_store = np.zeros(N)
    if np.any(iso):
        _pocket(st, units, uc, mc, np.asarray(drv.t, float), iso, H_src, beta, H_hdr, Q_store)

    return _assemble(st, drv, ws, units, uc, mc, on, fr, y, H_src, H_res, H_hdr, qimp, Q_store, beta,
                     slip, temperature_effects, iso)


COARSE_MIN = 3000  # subsets larger than this are warm-started from a coarse pre-solve


def _header_solve(st, units, uc, mc, on, idx, H_src, H_res, beta, H_hdr, qimp, warm=True):
    x0_H = None
    x0_q = None
    if warm and idx.size > COARSE_MIN:
        k = idx.size // 500
        sub = idx[::k]
        _header_solve(st, units, uc, mc, on, sub, H_src, H_res, beta, H_hdr, qimp, warm=False)
        x0_H = np.interp(idx, sub, H_hdr[sub])
        x0_q = [np.interp(idx, sub, qimp[j, sub]) for j in range(len(units))]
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
                cr.x0 = np.clip(x0_q[j][ons[j]], cr.q0, cr.q_hi)
            # full-length (header-element) views of the running caches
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
        res, rH, rQ = main_residual(st, H, Q1, cm.sub(sel), beta)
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


def _pocket(st, units, uc, mc, t, iso, H_src, beta, H_hdr, Q_store):
    """Implicit-Euler head of the isolated header pocket, vectorised across pocket periods."""
    idx = np.flatnonzero(iso)
    brk = np.flatnonzero(np.diff(idx) > 1)
    starts = np.concatenate([[idx[0]], idx[brk + 1]])
    ends = np.concatenate([idx[brk], [idx[-1]]])
    lens = ends - starts + 1
    Hprev = np.where(starts > 0, H_hdr[np.maximum(starts - 1, 0)], H_src[starts])
    Hprev = np.where(np.isfinite(Hprev), Hprev, H_src[starts])
    for k in range(int(lens.max())):
        act = lens > k
        steps = starts[act] + k
        hp = Hprev[act]
        dt = np.where(steps > 0, t[steps] - t[np.maximum(steps - 1, 0)], 60.0)
        cs = [(u, uc[j].take(steps)) for j, u in enumerate(units)]
        cl = mc.take(steps)

        hsrc = H_src[steps]

        def phi(z, j, cs=cs, cl=cl, hp=hp, dt=dt, hsrc=hsrc):
            # H = H_src + z|z| removes the square-root singularity of the leakage at H = H_src
            if j is not None:
                cs = [(u, cj.take(j)) for u, cj in cs]
                cl, hp, dt, hsrc = cl.take(j), hp[j], dt[j], hsrc[j]
            H = hsrc + z * np.abs(z)
            dH = 2.0 * np.abs(z)
            out = np.zeros_like(H)
            dout = np.zeros_like(H)
            for u, cj in cs:
                q, dq = u.standby_flow_z(z, cj)
                out -= q
                dout -= dq
            QL, dQL = leak_flow(H - st.z_leak, cl.c_leak, beta)
            f = st.compliance * (H - hp) / dt + out + QL
            return f, st.compliance / dt * dH + dout + dQL * dH

        d0 = hp - hsrc
        zl = -np.sqrt(np.abs(np.minimum(d0, 0.0))) - 1.0
        zh = np.sqrt(np.maximum(d0, 0.0)) + 1.0
        z = rtsafe(phi, zl, zh, xtol=1e-13, rtol=1e-13, name=f"{st.name} pocket")
        Hn = hsrc + z * np.abs(z)
        H_hdr[steps] = Hn
        # storage flow from the flows themselves, so that the pocket conserves mass exactly
        qin = np.zeros_like(Hn)
        for u, cj in cs:
            qin += u.standby_flow(Hn, cj)[0]
        Q_store[steps] = qin - leak_flow(Hn - st.z_leak, cl.c_leak, beta)[0]
        Hprev[act] = Hn


def _assemble(st, drv, ws, units, uc, mc, on, fr, y, H_src, H_res, H_hdr, qimp, Q_store, beta, slip,
              temperature_effects, iso):
    N = H_hdr.size
    if np.any(~np.isfinite(H_hdr)):
        raise ConvergenceError(f"{st.name}: unsolved steps")
    sig = dict(T=ws.t_c, rho=ws.rho, H_src=H_src, H_res=H_res, H_hdr=H_hdr, x_valve=y,
               x_cmd=bcast(drv.u_valve, N))
    Q1 = np.zeros(N)
    for j, u in enumerate(units):
        c = uc[j]
        r = on[j]
        pre = f"{u.name}."
        q = np.zeros(N)
        n = np.zeros(N)
        Hp = np.zeros(N)
        P = np.zeros(N)
        H_suc = np.zeros(N)
        H_dis = np.zeros(N)
        npa = np.full(N, np.nan)
        np3 = np.full(N, np.nan)
        cav = np.zeros(N)
        qi = np.zeros(N)
        ri = np.flatnonzero(r)
        if ri.size:
            cr = c.take(ri)
            s = u.eval(qimp[j, ri], cr)
            # a running pump against a closed check valve: flow is the reverse leakage
            closed_cv = s["H_out"] < H_hdr[ri] - 1e-7
            qv = s["q"]
            if np.any(closed_cv):
                d = H_hdr[ri] - s["H_out"]
                qv = np.where(closed_cv, -cr.c_cv * np.sqrt(np.maximum(d, 0.0)), qv)
            q[ri] = qv
            qi[ri] = s["q_imp"]
            n[ri] = s["n"]
            Hp[ri] = s["H_imp"]
            P[ri] = s["P"]
            H_suc[ri] = np.where(closed_cv, c.H_src[ri], s["H_suc"])
            H_dis[ri] = np.where(closed_cv, c.H_src[ri] + s["H_imp"], s["H_dis"])
            npa[ri] = s["npsha"]
            np3[ri] = s["npsh3"]
            cav[ri] = s["delta"]
        si = np.flatnonzero(~r)
        if si.size:
            cs = c.take(si)
            qs, _ = u.standby_flow(H_hdr[si], cs)
            q[si] = qs
            hs, _ = u.suction_loss(qs, cs)
            H_suc[si] = cs.H_src - hs
            H_dis[si] = H_suc[si]
        load, em, ed, P_el = u.electrical(P, r)
        Q1 += q
        sig.update({pre + "on": r.astype(float), pre + "f": np.where(r, fr[j], 0.0), pre + "n": n,
                    pre + "q": q, pre + "q_imp": qi, pre + "H": Hp, pre + "H_suc": H_suc,
                    pre + "H_dis": H_dis, pre + "P_shaft": P, pre + "P_el": P_el, pre + "load": load,
                    pre + "eta_m": em, pre + "eta_d": ed, pre + "npsha": npa, pre + "npsh3": np3,
                    pre + "cav": cav})
    # main
    Q1m = Q1 - Q_store
    h1, _ = st.main1.loss(Q1m, mc.nu, mc.scaling)
    h1 = np.where(iso, 0.0, h1)  # the isolated pocket is at uniform head
    HL = H_hdr - h1
    QL, _ = leak_flow(HL - st.z_leak, mc.c_leak, beta)
    Q2 = np.where(mc.closed, 0.0, Q1m - QL)
    h2, _ = st.main2.loss(Q2, mc.nu, mc.scaling)
    ho, _ = st.outlet.loss(Q2, mc.nu)
    sig.update(Q1=Q1, Q_store=Q_store, H_leak=HL, Q_leak=QL, Q2=Q2, H_vin=HL - h2, H_vout=H_res + ho)
    return SimResult(t=np.asarray(drv.t, float), signals=sig,
                     info=dict(archetype="station", slip=slip, temperature_effects=temperature_effects))
