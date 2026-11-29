"""Archetype (c): treatment train.

Layout: a source tank at level z_src; one pump set (optionally on a VFD); pipe1; a pressure media
filter; pipe2; a UV reactor; pipe3 to the leak point; pipe4; a control valve; pipe5 (with the exit
loss) into a clearwell at level z_cw. A flowmeter sits upstream ('up') or downstream ('down') of the
leak point; it is the controlled variable in the flow-control modes.

Control modes:
* 'fixed'     : valve command and drive frequency are given;
* 'valve_flow': the valve positioner holds the metered flow at the (true) setpoint: the required
                valve position is computed exactly, then passed through the positioner deadband;
* 'vfd_flow'  : the drive frequency holds the metered flow at the setpoint (within [f_min, f_max]);
                the VFD tag is the commanded frequency.

Quasi-steady solve: a single monotone root per step in the pump's impeller flow (the leak node is
explicit along the chain). The filter deposit is a slow state coupled to the flow (waveform
relaxation, as in the filtration archetype). The UV lamp age is the running-hours integral, the
sleeve factor drifts between wipes; dose = fluence rate x V / Q.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from .core import Ctx, SimResult, bcast, bcast_bool
from .hydraulics import C_KV, Pipe, Valve, leak_flow, positioner_play
from .pumpunit import PumpUnit, UnitCondition, duty_speed
from .relax import anderson_fixed_point, integrate_euler
from .roots import ConvergenceError, rtsafe
from .station import CLOSED_SCALE
from .treatment import MediaFilter, UVReactor, sleeve_factor
from .water import atmospheric_pressure, water_state


@dataclass(frozen=True)
class TreatmentTrain:
    unit: PumpUnit
    pipe1: Pipe
    filt: MediaFilter
    pipe2: Pipe
    uv: UVReactor
    pipe3: Pipe
    pipe4: Pipe
    valve: Valve
    pipe5: Pipe
    z_leak: float = 0.0
    meter: str = "up"  # flowmeter upstream ('up') or downstream ('down') of the leak point
    control: str = "fixed"  # 'fixed', 'valve_flow' or 'vfd_flow'
    f_min: float = 25.0
    f_max: float = 50.0
    c_tss: float = 1.5e-3
    site_elevation: float = 0.0
    z_min_op: float = 0.0
    name: str = "train"


@dataclass(frozen=True)
class TrainDrivers:
    t: np.ndarray
    t_c: np.ndarray
    z_src: np.ndarray
    z_cw: np.ndarray
    turb: np.ndarray
    uvt: np.ndarray  # UV transmittance, %/cm
    on: np.ndarray  # pump running (False also during the filter backwash)
    f: np.ndarray | None = None  # drive frequency (fixed and valve_flow modes), Hz
    u_valve: np.ndarray | None = None  # valve command (fixed and vfd_flow modes)
    q_sp: np.ndarray | None = None  # true metered-flow setpoint (flow modes), m3/s
    in_service: np.ndarray | None = None  # filter in service; its falling edges are backwashes
    lamp_hours0: float = 0.0
    sleeve_cleans: tuple = ()  # times of sleeve wipes, s


@dataclass(frozen=True)
class TrainCondition:
    unit: UnitCondition = field(default_factory=UnitCondition)
    clog: object = 1.0
    scaling: object = 0.0  # pipe_scaling: roughness of pipes 1-4 as a multiple of stated (0: none)
    c_leak: object = 0.0
    beta_leak: float = 0.75
    valve_k: object = 1.0
    lamp_k: object = 1.0  # lamp output factor (uv_lamp_degraded)
    dz_src: object = 0.0
    M0: float = 0.0
    M_irr0: float = 0.0
    sleeve_rate: float = 0.01  # sleeve transmission loss per day between wipes
    sleeve0: float = 0.0  # initial fouling (fraction) before the first wipe


class _TrainSolver:
    def __init__(self, tr: TreatmentTrain, drv: TrainDrivers, cond: TrainCondition, slip, tfx):
        self.tr = tr
        N = len(drv.t)
        self.N = N
        self.ws = water_state(drv.t_c, tfx)
        self.p_atm = float(atmospheric_pressure(tr.site_elevation))
        self.H_src = bcast(drv.z_src, N) + bcast(cond.dz_src, N)
        self.H_cw = bcast(drv.z_cw, N)
        svc = bcast_bool(True if drv.in_service is None else drv.in_service, N)
        self.svc = svc
        self.on = bcast_bool(drv.on, N) & svc
        self.beta = float(cond.beta_leak)
        f = bcast(tr.unit.motor.f_nom if drv.f is None else drv.f, N)
        if tr.control != "vfd_flow" and np.any(self.on & ~(f > 0)):
            raise ValueError(f"{tr.name}: the running pump has a non-positive supply frequency")
        self.f_cmd = f.copy()
        self.u = bcast(1.0 if drv.u_valve is None else drv.u_valve, N)
        self.q_sp = None if drv.q_sp is None else bcast(drv.q_sp, N)
        self.cond = cond
        self.slip = slip
        self.mc = Ctx(nu=bcast(self.ws.nu, N), rho=bcast(self.ws.rho, N), mu=bcast(self.ws.mu, N),
                      scaling=bcast(cond.scaling, N), c_leak=bcast(cond.c_leak, N), vk=bcast(cond.valve_k, N),
                      clog=bcast(cond.clog, N), H_cw=self.H_cw)
        self.uc = tr.unit.context(N, cond.unit, self.H_src, f, self.ws, self.p_atm, slip)

    # chain pieces ------------------------------------------------------------------------------
    def _up(self, Q1, c, M, Mi):
        """Losses from the pump branch outlet to the leak point at flow Q1: (h, dh)."""
        tr = self.tr
        h1, d1 = tr.pipe1.loss(Q1, c.nu, c.scaling)
        al, be = tr.filt.coeffs(c.rho, c.mu, M, Mi, c.clog)
        hf = al * Q1 + be * Q1 * np.abs(Q1)
        df = al + 2.0 * be * np.abs(Q1)
        h2, d2 = tr.pipe2.loss(Q1, c.nu, c.scaling)
        hu, du = tr.uv.loss(Q1)
        h3, d3 = tr.pipe3.loss(Q1, c.nu, c.scaling)
        return h1 + hf + h2 + hu + h3, d1 + df + d2 + du + d3

    def _down(self, H_L, Q1, c, y, closed):
        """From the leak node: leak, downstream flow and the valve residual."""
        tr = self.tr
        QL, dQL = leak_flow(H_L - tr.z_leak, c.c_leak, self.beta)
        Q2 = Q1 - QL
        h4, d4 = tr.pipe4.loss(Q2, c.nu, c.scaling)
        h5, d5 = tr.pipe5.loss(Q2, c.nu)
        yy = np.where(closed, 1.0, y)
        hv, dv = tr.valve.loss(Q2, yy, np.where(closed, 1.0, c.vk))
        res = np.where(closed, -CLOSED_SCALE * Q2, H_L - h4 - hv - h5 - c.H_cw)
        return res, QL, dQL, Q2, (d4 + dv + d5), h4, h5

    def _fixed(self, idx, y, M, Mi, x0=None):
        """Solve the train at valve position y (elements idx) for the impeller flow."""
        tr = self.tr
        u = tr.unit
        c = self.mc.take(idx)
        cu = self.uc.take(idx)
        yy = y[idx]
        Mw, Miw = M[idx], Mi[idx]
        closed = tr.valve.kv(yy) * c.vk <= 1e-9

        def R(x, j):
            cc = c.sub(j)
            s = u.eval_sub(x, cu, j)
            Q1 = s["q"]
            hu, du = self._up(Q1, cc, Mw if j is None else Mw[j], Miw if j is None else Miw[j])
            HL = s["H_out"] - hu
            dHL = s["dHout"] - du * s["dq"]
            cl = closed if j is None else closed[j]
            res, QL, dQL, Q2, dd, _, _ = self._down(HL, Q1, cc, yy if j is None else yy[j], cl)
            dQ2 = s["dq"] - dQL * dHL
            dres = np.where(cl, -CLOSED_SCALE * dQ2, dHL - dd * dQ2)
            return res, dres

        q0, _ = u.zero_delivery(cu)
        f_lo, _ = R(q0, None)
        ok = f_lo > 0
        x = q0.copy()
        sel = np.flatnonzero(ok)
        if sel.size:
            def R2(x, j):
                return R(x, sel if j is None else sel[j])

            hi = u.q_imp_high(cu.take(sel))
            fhi, _ = R2(hi, None)
            for _ in range(60):
                bad = np.flatnonzero(fhi >= 0)
                if bad.size == 0:
                    break
                hi[bad] = hi[bad] * 2.0 + 1e-3
                fhi[bad] = R2(hi[bad], bad)[0]
            xg = None if x0 is None else x0[sel]
            x[sel] = rtsafe(R2, q0[sel], hi, x0=xg, f_lo=f_lo[sel], f_hi=fhi, xtol=1e-14, rtol=1e-13,
                            name=f"{tr.name} loop")
        self.uc.n_guess[idx] = cu.n_guess
        return x

    def _valve_command(self, idx, M, Mi):
        """Exact valve position that holds the metered flow at the setpoint (elements idx)."""
        tr = self.tr
        u = tr.unit
        c = self.mc.take(idx)
        cu = self.uc.take(idx)
        sp = self.q_sp[idx]
        Mw, Miw = M[idx], Mi[idx]

        def R(x, j):
            cc = c.sub(j)
            s = u.eval_sub(x, cu, j)
            if tr.meter == "up":
                return s["q"] - (sp if j is None else sp[j]), s["dq"]
            hu, du = self._up(s["q"], cc, Mw if j is None else Mw[j], Miw if j is None else Miw[j])
            HL = s["H_out"] - hu
            dHL = s["dHout"] - du * s["dq"]
            QL, dQL = leak_flow(HL - tr.z_leak, cc.c_leak, self.beta)
            return s["q"] - QL - (sp if j is None else sp[j]), s["dq"] - dQL * dHL

        q0, _ = u.zero_delivery(cu)
        hi = u.q_imp_high(cu)
        f_lo, _ = R(q0, None)
        f_hi, _ = R(hi, None)
        x_cmd = np.zeros(idx.size)
        ok = (f_lo < 0) & (f_hi > 0)
        sel = np.flatnonzero(ok)
        if sel.size:
            def R2(x, j):
                return R(x, sel if j is None else sel[j])

            xs = rtsafe(R2, q0[sel], hi[sel], f_lo=f_lo[sel], f_hi=f_hi[sel], xtol=1e-14, rtol=1e-13,
                        name=f"{tr.name} setpoint")
            cs = c.take(sel)
            s = u.eval(xs, cu.take(sel))
            Q1 = s["q"]
            hu, _ = self._up(Q1, cs, Mw[sel], Miw[sel])
            HL = s["H_out"] - hu
            QL, _ = leak_flow(HL - tr.z_leak, cs.c_leak, self.beta)
            Q2 = Q1 - QL
            h4, _ = tr.pipe4.loss(Q2, cs.nu, cs.scaling)
            h5, _ = tr.pipe5.loss(Q2, cs.nu)
            hv = HL - h4 - h5 - cs.H_cw
            with np.errstate(divide="ignore", invalid="ignore"):
                kv = 3600.0 * Q2 / np.sqrt(np.maximum(hv, 0.0) / C_KV) / cs.vk
                xc = np.where(hv > 0, tr.valve.position_for_kv(kv), 1.0)
            x_cmd[sel] = np.clip(np.where(np.isfinite(xc), xc, 1.0), 0.0, 1.0)
        # setpoint beyond the pump's reach: fully open; setpoint at or below the leak flow: closed
        x_cmd[(f_hi <= 0)] = 1.0
        return x_cmd

    def _vfd_frequency(self, idx, y, M, Mi):
        """Drive frequency that holds the metered flow at the setpoint at valve position y."""
        tr = self.tr
        u = tr.unit
        c = self.mc.take(idx)
        cu = self.uc.take(idx)
        sp = self.q_sp[idx]
        yy = y[idx]
        Mw, Miw = M[idx], Mi[idx]
        closed = tr.valve.kv(yy) * c.vk <= 1e-9
        if tr.meter == "down":
            Q2 = sp
            h4, _ = tr.pipe4.loss(Q2, c.nu, c.scaling)
            h5, _ = tr.pipe5.loss(Q2, c.nu)
            hv, _ = tr.valve.loss(Q2, np.where(closed, 1.0, yy), c.vk)
            HL = c.H_cw + h5 + hv + h4
            QL, _ = leak_flow(HL - tr.z_leak, c.c_leak, self.beta)
            Q1 = Q2 + QL
            hu, _ = self._up(Q1, c, Mw, Miw)
            H_po = HL + hu
        else:
            Q1 = sp

            def R(Hp, j):
                cc = c.sub(j)
                q1 = Q1 if j is None else Q1[j]
                hu, _ = self._up(q1, cc, Mw if j is None else Mw[j], Miw if j is None else Miw[j])
                HL = Hp - hu
                cl = closed if j is None else closed[j]
                res, QL, dQL, Q2, dd, _, _ = self._down(HL, q1, cc, yy if j is None else yy[j], cl)
                return res, 1.0 + dd * dQL

            lo = c.H_cw - 50.0
            hi = c.H_cw + 500.0
            H_po = rtsafe(R, lo, hi, xtol=1e-11, rtol=1e-14, name=f"{tr.name} vfd head")
        f, n, qi = duty_speed(u, Q1, H_po, cu)
        return f

    def solve(self, M, Mi):
        N = self.N
        tr = self.tr
        y = positioner_play(self.u, tr.valve.deadband)
        f = self.f_cmd.copy()
        on = np.flatnonzero(self.on)
        if on.size and tr.control == "valve_flow":
            xc = np.zeros(N)
            xc[on] = self._valve_command(on, M, Mi)
            xc[~self.on] = 0.0
            y = positioner_play(xc, tr.valve.deadband)
            self.x_cmd = xc
        else:
            self.x_cmd = self.u.copy()
        if on.size and tr.control == "vfd_flow":
            fr = self._vfd_frequency(on, y, M, Mi)
            f[on] = np.clip(fr, tr.f_min, tr.f_max)
        self.uc.f = f
        self.uc.n_sync = tr.unit.motor.n_sync(f)
        self.uc.n_fixed = self.uc.k_slow * (self.uc.n_sync - tr.unit.motor.slip_rpm_fl)
        x = np.zeros(N)
        if on.size:
            x[on] = self._fixed(on, y, M, Mi, x0=None if getattr(self, "last_x", None) is None else self.last_x[on])
        self.last_x = x
        return self._assemble(x, y, f, M, Mi)

    def _assemble(self, x, y, f, M, Mi):
        tr = self.tr
        c = self.mc
        on = self.on
        s = tr.unit.eval(x, self.uc)
        Q1 = np.where(on, s["q"], 0.0)
        H_po = np.where(on, s["H_out"], self.H_src)
        hu, _ = self._up(Q1, c, M, Mi)
        HL = H_po - hu
        closed = tr.valve.kv(y) * c.vk <= 1e-9
        res, QL, _, Q2, _, h4, h5 = self._down(HL, Q1, c, y, closed)
        return dict(x=x, y=y, f=f, s=s, Q1=Q1, H_po=H_po, HL=HL, QL=QL, Q2=Q2, H_vin=HL - h4,
                    H_vout=c.H_cw + h5, res=res)


def simulate_train(tr: TreatmentTrain, drv: TrainDrivers, cond: TrainCondition | None = None, *,
                   slip: bool = True, temperature_effects: bool = True, tol: float = 1e-11,
                   window: int = 2880) -> SimResult:
    cond = cond or TrainCondition()
    sol = _TrainSolver(tr, drv, cond, slip, temperature_effects)
    N = sol.N
    t = np.asarray(drv.t, float)
    dt = np.diff(t, append=t[-1] + (t[-1] - t[-2] if N > 1 else 60.0))
    turb = bcast(drv.turb, N)
    svc = sol.svc
    fl = tr.filt
    start_bw = np.zeros(N, bool)
    start_bw[1:] = svc[:-1] & ~svc[1:]
    M = np.zeros(N)
    Mi = np.zeros(N)
    s_M, s_Mi = float(cond.M0), float(cond.M_irr0)
    iters = []
    outs = []
    k0 = 0
    while k0 < N:
        k1 = min(N, k0 + window)
        sl = slice(k0, k1)
        n = k1 - k0
        sub = _TrainSolver.__new__(_TrainSolver)
        sub.__dict__.update(sol.__dict__)
        sub.N = n
        sub.H_src = sol.H_src[sl]
        sub.H_cw = sol.H_cw[sl]
        sub.svc = svc[sl]
        sub.on = sol.on[sl]
        sub.f_cmd = sol.f_cmd[sl]
        sub.u = sol.u[sl]
        sub.q_sp = None if sol.q_sp is None else sol.q_sp[sl]
        sub.mc = sol.mc.take(np.arange(k0, k1))
        sub.uc = sol.uc.take(np.arange(k0, k1))
        sub.last_x = None

        def integ(out, s0, si0, sl=sl):
            rate = tr.c_tss * turb[sl] * np.maximum(out["Q1"], 0.0) * fl.capture / fl.area
            rate = np.where(svc[sl], rate, 0.0)
            Mn = integrate_euler(s0, dt[sl], rate, reset=~svc[sl], reset_value=0.0)
            inc = np.where(start_bw[sl], fl.f_irr * Mn, 0.0)
            Min = si0 + np.concatenate([[0.0], np.cumsum(inc)[:-1]])
            return Mn, Min

        def phi(flat, sub=sub, s0=s_M, si0=s_Mi, n=n):
            out = sub.solve(flat[:n], flat[n:])
            Mn, Min = integ(out, s0, si0)
            return np.concatenate([Mn, Min])

        scale = np.full(2 * n, max(1.0, s_M + 1.0))
        flat, it = anderson_fixed_point(phi, np.concatenate([np.full(n, s_M), np.full(n, s_Mi)]), scale,
                                        tol=tol, name=f"{tr.name} deposit")
        iters.append(it)
        out = sub.solve(flat[:n], flat[n:])
        out["x_cmd"] = sub.x_cmd
        M[sl], Mi[sl] = flat[:n], flat[n:]
        outs.append(out)
        Mn, Min = integ(out, s_M, s_Mi)
        last = n - 1
        s_M_next = 0.0 if not svc[k1 - 1] else Mn[last] + dt[k1 - 1] * tr.c_tss * turb[k1 - 1] * max(
            out["Q1"][last], 0.0) * fl.capture / fl.area
        s_Mi = Min[last] + (fl.f_irr * Mn[last] if start_bw[k1 - 1] else 0.0)
        s_M = s_M_next
        k0 = k1

    def cat(key):
        return np.concatenate([o[key] for o in outs])

    def cats(key):
        return np.concatenate([o["s"][key] for o in outs])

    on = sol.on
    Q1 = cat("Q1")
    P = np.where(on, cats("P"), 0.0)
    u = tr.unit
    load, em, ed, P_el = u.electrical(P, on)
    hours = drv.lamp_hours0 + np.concatenate([[0.0], np.cumsum(np.where(Q1[:-1] > 0, dt[:-1], 0.0))]) / 3600.0
    lamp = tr.uv.lamp_output(hours, bcast(cond.lamp_k, N))
    sf = sleeve_factor(t, drv.sleeve_cleans, cond.sleeve_rate)
    if cond.sleeve0:
        first = min(drv.sleeve_cleans) if drv.sleeve_cleans else np.inf
        sf = np.where(t < first, np.maximum(sf - cond.sleeve0, 0.5), sf)
    uvt = bcast(drv.uvt, N)
    mu = sol.ws.mu
    dp, _ = tr.filt.dp(Q1, mu, M, Mi, bcast(cond.clog, N))
    pre = f"{u.name}."
    sig = dict(T=sol.ws.t_c, rho=sol.ws.rho, H_src=sol.H_src, H_cw=sol.H_cw, turb_in=turb, uvt=uvt,
               Q1=Q1, Q_leak=cat("QL"), Q2=cat("Q2"), H_po=cat("H_po"), H_leak=cat("HL"),
               H_vin=cat("H_vin"), H_vout=cat("H_vout"), x_valve=cat("y"), x_cmd=cat("x_cmd"),
               **{
                   pre + "on": on.astype(float), pre + "f": np.where(on, cat("f"), 0.0),
                   pre + "n": np.where(on, cats("n"), 0.0), pre + "q": Q1, pre + "q_imp": np.where(on, cat("x"), 0.0),
                   pre + "H": np.where(on, cats("H_imp"), 0.0), pre + "H_suc": np.where(on, cats("H_suc"), sol.H_src),
                   pre + "H_dis": np.where(on, cats("H_dis"), sol.H_src), pre + "P_shaft": P, pre + "P_el": P_el,
                   pre + "load": load, pre + "eta_m": em, pre + "eta_d": ed,
                   pre + "npsha": np.where(on, cats("npsha"), np.nan), pre + "cav": np.where(on, cats("delta"), 0.0),
               })
    fpre = f"{tr.filt.name}."
    sig.update({fpre + "q": Q1, fpre + "dp": dp, fpre + "M": M, fpre + "M_irr": Mi,
                fpre + "in_service": svc.astype(float),
                fpre + "turb_out": np.where(Q1 > 0, turb * (1.0 - tr.filt.capture), np.nan)})
    upre = f"{tr.uv.name}."
    sig.update({upre + "lamp": lamp, upre + "hours": hours, upre + "sleeve": sf,
                upre + "E": tr.uv.fluence_rate(lamp, sf, uvt), upre + "sensor": tr.uv.sensor(lamp, sf, uvt),
                upre + "dose": tr.uv.dose(Q1, lamp, sf, uvt)})
    if np.any(~np.isfinite(Q1)):
        raise ConvergenceError(f"{tr.name}: non-finite flows")
    return SimResult(t=t, signals=sig, info=dict(archetype="train", relax_iterations=iters, slip=slip,
                                                  temperature_effects=temperature_effects))
