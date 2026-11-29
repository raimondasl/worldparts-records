"""Archetype (b): filtration stage.

Layout: a feed (a feed pump from a source tank, a constant-head feed, or an imposed flow), a feed line
(feed1 to the leak point, feed2 onwards) to a common inlet header, 2 to 4 parallel pressure filters
(each a branch h = alpha Q + beta Q|Q|: the laminar Kozeny-Carman bed with deposit, the turbulent
nozzle loss and the branch fittings), a common outlet header and an outlet line to a clearwell or a
downstream head. Filters out of service (backwash) carry no flow.

Quasi-steady solve per step: a single monotone root (in the feed pump's impeller flow, or in the
header head difference for the other feed modes); the filter flows are explicit given the header head
difference. The filter deposits M_j (kg/m2) are slow states integrated explicitly between steps,
dM_j/dt = c_TSS turb Q_j capture / A_j, reset at backwash (a fraction f_irr stays as M_irr), and
coupled to the flow split, so the trajectory is found by waveform relaxation (opsim.relax).
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from .core import Ctx, SimResult, bcast, bcast_bool
from .hydraulics import Pipe, leak_flow
from .pumpunit import PumpUnit, UnitCondition
from .relax import anderson_fixed_point, integrate_euler
from .roots import ConvergenceError, rtsafe
from .treatment import branch_flow
from .water import atmospheric_pressure, water_state


@dataclass(frozen=True)
class FiltrationPlant:
    filters: tuple
    feed1: Pipe
    feed2: Pipe
    outlet: Pipe
    feed_mode: str = "pump"  # "pump", "head" or "flow"
    feed_unit: PumpUnit | None = None
    z_leak: float = 0.0
    c_tss: float = 1.5e-3  # kg/m3 of suspended solids per NTU
    site_elevation: float = 0.0
    z_min_op: float = 0.0
    name: str = "filtration"


@dataclass(frozen=True)
class FiltrationDrivers:
    t: np.ndarray
    t_c: np.ndarray
    z_src: np.ndarray  # source level (pump mode) or feed head (head mode), m
    z_out: np.ndarray  # downstream head (clearwell level), m
    turb: np.ndarray  # raw-water turbidity, NTU
    in_service: np.ndarray  # (n_filters, N) bool; False during backwash
    on: np.ndarray | None = None  # (N,) feed pump running (pump mode)
    f: np.ndarray | None = None  # (N,) feed pump frequency, Hz
    q_set: np.ndarray | None = None  # (N,) imposed feed flow, m3/s (flow mode)


@dataclass(frozen=True)
class FiltrationCondition:
    unit: UnitCondition = field(default_factory=UnitCondition)
    clog: tuple = ()  # per-filter clean-bed factor (clogged_filter)
    scaling: object = 0.0  # pipe_scaling: feed-line roughness as a multiple of stated (0: none)
    c_leak: object = 0.0
    beta_leak: float = 0.75
    dz_src: object = 0.0
    M0: tuple = ()  # initial deposit per filter, kg/m2
    M_irr0: tuple = ()  # initial irreversible deposit per filter, kg/m2


class _Solver:
    """Quasi-steady filtration solve for given deposit trajectories."""

    def __init__(self, pl: FiltrationPlant, drv: FiltrationDrivers, cond: FiltrationCondition, slip, tfx):
        self.pl = pl
        N = len(drv.t)
        self.N = N
        nf = len(pl.filters)
        self.ws = water_state(drv.t_c, tfx)
        self.p_atm = float(atmospheric_pressure(pl.site_elevation))
        self.H_src = bcast(drv.z_src, N) + bcast(cond.dz_src, N)
        self.H_down = bcast(drv.z_out, N)
        self.svc = np.asarray(drv.in_service, bool).reshape(nf, N)
        self.clog = np.array([bcast(cond.clog[j] if j < len(cond.clog) else 1.0, N) for j in range(nf)])
        self.beta = float(cond.beta_leak)
        self.mc = Ctx(nu=bcast(self.ws.nu, N), scaling=bcast(cond.scaling, N), c_leak=bcast(cond.c_leak, N),
                      H_down=self.H_down, rho=bcast(self.ws.rho, N), mu=bcast(self.ws.mu, N),
                      H_src=self.H_src)
        mode = pl.feed_mode
        if mode == "pump":
            u = pl.feed_unit
            self.on = bcast_bool(True if drv.on is None else drv.on, N) & np.any(self.svc, axis=0)
            f = bcast(u.motor.f_nom if drv.f is None else drv.f, N)
            if np.any(self.on & ~(f > 0)):
                raise ValueError(f"{pl.name}: the running feed pump has a non-positive supply frequency")
            self.f = f
            self.uc = u.context(N, cond.unit, self.H_src, f, self.ws, self.p_atm, slip)
        elif mode == "flow":
            self.q_set = bcast(drv.q_set, N)
            self.on = (self.q_set > 0) & np.any(self.svc, axis=0)
        else:
            self.on = (self.H_src > self.H_down) & np.any(self.svc, axis=0)
        self.last_x = None
        self.last_delta = None
        self.br = None

    def _filters(self, delta, c, alpha, beta, svc):
        S = np.zeros_like(delta)
        dS = np.zeros_like(delta)
        qs = []
        for j in range(alpha.shape[0]):
            q, dq = branch_flow(delta, alpha[j], beta[j])
            q = np.where(svc[j], q, 0.0)
            dq = np.where(svc[j], dq, 0.0)
            qs.append(q)
            S += q
            dS += dq
        return S, dS, qs

    def _chain_from_delta(self, delta, c, alpha, beta, svc):
        """Given the header head difference: filter flows, outlet and inlet heads, leak node, feed flow."""
        pl = self.pl
        Qf, dQf, qs = self._filters(delta, c, alpha, beta, svc)
        ho, dho = pl.outlet.loss(Qf, c.nu)
        H_out = c.H_down + ho
        H_in = H_out + delta
        h2, dh2 = pl.feed2.loss(Qf, c.nu, c.scaling)
        HL = H_in + h2
        QL, dQL = leak_flow(HL - pl.z_leak, c.c_leak, self.beta)
        dHL = dho * dQf + 1.0 + dh2 * dQf
        return dict(Qf=Qf, dQf=dQf, qs=qs, H_out=H_out, H_in=H_in, HL=HL, QL=QL,
                    Qfeed=Qf + QL, dQfeed=dQf + dQL * dHL, dHL=dHL)

    def solve(self, M, M_irr):
        """Solve every step for deposit trajectories M, M_irr of shape (n_filters, N)."""
        pl = self.pl
        N = self.N
        nf = len(pl.filters)
        mu = self.mc.mu
        rho = self.mc.rho
        alpha = np.empty((nf, N))
        beta = np.empty((nf, N))
        for j, fl in enumerate(pl.filters):
            alpha[j], beta[j] = fl.coeffs(rho, mu, M[j], M_irr[j], self.clog[j])
        out = dict(delta=np.zeros(N), q_imp=np.zeros(N))
        act = np.flatnonzero(self.on)
        if act.size:
            c = self.mc.take(act)
            al = alpha[:, act]
            be = beta[:, act]
            sv = self.svc[:, act]
            if pl.feed_mode == "pump":
                u = pl.feed_unit
                cu = self.uc.take(act)
                q0, _ = u.zero_delivery(cu)

                def R(x, j):
                    cc = c.sub(j)
                    s = u.eval_sub(x, cu, j)
                    Qfeed = s["q"]
                    h1, dh1 = pl.feed1.loss(Qfeed, cc.nu, cc.scaling)
                    HL = s["H_out"] - h1
                    dHL = s["dHout"] - dh1 * s["dq"]
                    QL, dQL = leak_flow(HL - pl.z_leak, cc.c_leak, self.beta)
                    Qf = Qfeed - QL
                    dQf = s["dq"] - dQL * dHL
                    h2, dh2 = pl.feed2.loss(Qf, cc.nu, cc.scaling)
                    ho, dho = pl.outlet.loss(Qf, cc.nu)
                    delta = HL - h2 - cc.H_down - ho
                    ddelta = dHL - (dh2 + dho) * dQf
                    a_ = al if j is None else al[:, j]
                    b_ = be if j is None else be[:, j]
                    s_ = sv if j is None else sv[:, j]
                    S, dS, _ = self._filters(delta, cc, a_, b_, s_)
                    return S - Qf, dS * ddelta - dQf

                if self.br is None:
                    # brackets and their signs do not depend on the deposits: computed once per window
                    f_lo, _ = R(q0, None)
                    ok = f_lo > 0
                    sel = np.flatnonzero(ok)
                    hi = u.q_imp_high(cu.take(sel))
                    fhi = R(hi, sel)[0] if sel.size else np.zeros(0)
                    for _ in range(60):
                        bad = np.flatnonzero(fhi >= 0)
                        if bad.size == 0:
                            break
                        hi[bad] = hi[bad] * 2.0 + 1e-3
                        fhi[bad] = R(hi[bad], sel[bad])[0]
                    self.br = dict(q0=q0, ok=ok, sel=sel, hi=hi)
                ok = self.br["ok"]
                sel = self.br["sel"]
                x = self.br["q0"].copy()
                if sel.size:
                    def R2(x, j):
                        return R(x, sel if j is None else sel[j])

                    x0 = None if self.last_x is None else self.last_x[act][sel]
                    x[sel] = rtsafe(R2, self.br["q0"][sel], self.br["hi"], x0=x0, f_lo=np.ones(sel.size),
                                    f_hi=-np.ones(sel.size), xtol=1e-14, rtol=1e-13, name=f"{pl.name} feed")
                s = u.eval(x, cu)
                Qfeed = np.where(ok, s["q"], 0.0)
                h1, _ = pl.feed1.loss(Qfeed, c.nu, c.scaling)
                HL = np.where(ok, s["H_out"] - h1, np.nan)
                QL, _ = leak_flow(HL - pl.z_leak, c.c_leak, self.beta)
                QL = np.where(ok, QL, 0.0)
                Qf = Qfeed - QL
                h2, _ = pl.feed2.loss(Qf, c.nu, c.scaling)
                ho, _ = pl.outlet.loss(Qf, c.nu)
                delta = np.where(ok, HL - h2 - c.H_down - ho, 0.0)
                out["q_imp"][act] = x
                qx = np.zeros(self.N)
                qx[act] = x
                self.last_x = qx
            else:
                if pl.feed_mode == "flow":
                    target = self.q_set[act]

                    def R(d, j):
                        cc = c.sub(j)
                        a_ = al if j is None else al[:, j]
                        b_ = be if j is None else be[:, j]
                        s_ = sv if j is None else sv[:, j]
                        ch = self._chain_from_delta(d, cc, a_, b_, s_)
                        tg = target if j is None else target[j]
                        return ch["Qfeed"] - tg, ch["dQfeed"]

                    sign_hi = 1
                else:
                    def R(d, j):
                        cc = c.sub(j)
                        a_ = al if j is None else al[:, j]
                        b_ = be if j is None else be[:, j]
                        s_ = sv if j is None else sv[:, j]
                        ch = self._chain_from_delta(d, cc, a_, b_, s_)
                        h1, dh1 = pl.feed1.loss(ch["Qfeed"], cc.nu, cc.scaling)
                        return cc.H_src - h1 - ch["HL"], -dh1 * ch["dQfeed"] - ch["dHL"]

                    sign_hi = -1
                lo = np.zeros(act.size)
                if self.br is None:
                    hi = np.maximum(np.abs(self.H_src[act] - self.H_down[act]), 1.0) + 1.0
                    fhi, _ = R(hi, None)
                    for _ in range(60):
                        bad = np.flatnonzero(np.sign(fhi) != sign_hi)
                        if bad.size == 0:
                            break
                        hi[bad] *= 2.0
                        fhi[bad] = R(hi[bad], bad)[0]
                    flo, _ = R(lo, None)
                    if np.any(np.sign(flo) == sign_hi):
                        raise ConvergenceError(f"{pl.name}: split not bracketed at zero flow")
                    # deposits only raise resistances: a bracket 4x wider keeps its signs in later sweeps
                    self.br = dict(hi=4.0 * hi)
                hi = self.br["hi"]
                x0 = None if self.last_delta is None else self.last_delta[act]
                delta = rtsafe(R, lo, hi, x0=x0, f_lo=-sign_hi * np.ones(act.size), f_hi=sign_hi * np.ones(act.size),
                               xtol=1e-12, rtol=1e-14, name=f"{pl.name} split")
                ld = np.zeros(self.N)
                ld[act] = delta
                self.last_delta = ld
            out["delta"][act] = delta
        # assemble
        c = self.mc
        ch = self._chain_from_delta(out["delta"], c, alpha, beta, self.svc)
        qs = np.array(ch["qs"])
        out.update(ch)
        out["qs"] = qs
        out["alpha"] = alpha
        out["beta"] = beta
        return out


def simulate_filtration(pl: FiltrationPlant, drv: FiltrationDrivers, cond: FiltrationCondition | None = None,
                        *, slip: bool = True, temperature_effects: bool = True, tol: float = 1e-11,
                        window: int = 2880) -> SimResult:
    cond = cond or FiltrationCondition()
    sol = _Solver(pl, drv, cond, slip, temperature_effects)
    N = sol.N
    nf = len(pl.filters)
    t = np.asarray(drv.t, float)
    dt = np.diff(t, append=t[-1] + (t[-1] - t[-2] if N > 1 else 60.0))
    turb = bcast(drv.turb, N)
    svc = sol.svc
    # backwash start: in service at k-1, out at k. Deposit reset from step k+1 on.
    start_bw = np.zeros((nf, N), bool)
    start_bw[:, 1:] = svc[:, :-1] & ~svc[:, 1:]
    M = np.zeros((nf, N))
    Mi = np.zeros((nf, N))
    M0 = np.array([cond.M0[j] if j < len(cond.M0) else 0.0 for j in range(nf)], float)
    Mi0 = np.array([cond.M_irr0[j] if j < len(cond.M_irr0) else 0.0 for j in range(nf)], float)

    def integrate(out, s0, si0, sl):
        """Deposit trajectories from the flows (explicit Euler with backwash resets)."""
        Mn = np.empty((nf, sl.stop - sl.start))
        Min = np.empty_like(Mn)
        for j, fl in enumerate(pl.filters):
            q = out["qs"][j]
            rate = pl.c_tss * turb[sl] * np.maximum(q, 0.0) * fl.capture / fl.area
            rate = np.where(svc[j, sl], rate, 0.0)
            outs = ~svc[j, sl]
            Mn[j] = integrate_euler(s0[j], dt[sl], rate, reset=outs, reset_value=0.0)
            # irreversible part: at each backwash start add f_irr * M
            sb = start_bw[j, sl]
            inc = np.where(sb, fl.f_irr * Mn[j], 0.0)
            Min[j] = si0[j] + np.concatenate([[0.0], np.cumsum(inc)[:-1]])
        return Mn, Min

    k0 = 0
    s_M = M0.copy()
    s_Mi = Mi0.copy()
    iters = []
    outs = []
    while k0 < N:
        k1 = min(N, k0 + window)
        sl = slice(k0, k1)
        sub = _Solver.__new__(_Solver)
        sub.__dict__.update(sol.__dict__)
        sub.N = k1 - k0
        sub.H_src = sol.H_src[sl]
        sub.H_down = sol.H_down[sl]
        sub.svc = sol.svc[:, sl]
        sub.clog = sol.clog[:, sl]
        sub.mc = sol.mc.take(np.arange(k0, k1))
        sub.on = sol.on[sl]
        sub.last_x = None
        sub.last_delta = None
        sub.br = None
        if pl.feed_mode == "pump":
            sub.uc = sol.uc.take(np.arange(k0, k1))
        if pl.feed_mode == "flow":
            sub.q_set = sol.q_set[sl]
        n = k1 - k0
        guess_M = np.repeat(s_M[:, None], n, axis=1)
        guess_Mi = np.repeat(s_Mi[:, None], n, axis=1)

        s0_w, si0_w = s_M.copy(), s_Mi.copy()

        def phi(flat, sub=sub, sl=sl, s0=s0_w, si0=si0_w, n=n):
            Mw = flat[: nf * n].reshape(nf, n)
            Miw = flat[nf * n:].reshape(nf, n)
            out = sub.solve(Mw, Miw)
            Mn, Min = integrate(out, s0, si0, sl)
            return np.concatenate([Mn.ravel(), Min.ravel()])

        scale = np.concatenate([np.full(nf * n, max(1.0, float(np.max(M0)) + 1.0)),
                                np.full(nf * n, max(1.0, float(np.max(Mi0)) + 1.0))])
        flat, it = anderson_fixed_point(phi, np.concatenate([guess_M.ravel(), guess_Mi.ravel()]), scale,
                                        tol=tol, name=f"{pl.name} deposits")
        iters.append(it)
        Mw = flat[: nf * n].reshape(nf, n)
        Miw = flat[nf * n:].reshape(nf, n)
        out = sub.solve(Mw, Miw)
        M[:, sl] = Mw
        Mi[:, sl] = Miw
        outs.append(out)
        # state at the start of the next window: one more explicit step
        Mn, Min = integrate(out, s_M, s_Mi, sl)
        last = k1 - k0 - 1
        for j, fl in enumerate(pl.filters):
            q = out["qs"][j][last]
            if svc[j, k1 - 1]:
                s_M[j] = Mn[j, last] + dt[k1 - 1] * pl.c_tss * turb[k1 - 1] * max(q, 0.0) * fl.capture / fl.area
            else:
                s_M[j] = 0.0
            s_Mi[j] = Min[j, last] + (fl.f_irr * Mn[j, last] if start_bw[j, k1 - 1] else 0.0)
        k0 = k1

    def cat(key):
        return np.concatenate([o[key] for o in outs], axis=-1)

    qs = np.concatenate([o["qs"] for o in outs], axis=1)
    sig = dict(T=sol.ws.t_c, rho=sol.ws.rho, H_src=sol.H_src, H_down=sol.H_down, turb_in=turb,
               Q_feed=cat("Qfeed"), Q_leak=cat("QL"), Q_f=cat("Qf"), H_in=cat("H_in"), H_out=cat("H_out"),
               H_leak=cat("HL"))
    mu = sol.ws.mu
    for j, fl in enumerate(pl.filters):
        pre = f"{fl.name}."
        dp, _ = fl.dp(qs[j], mu, M[j], Mi[j], sol.clog[j])
        sig.update({pre + "q": qs[j], pre + "dp": dp, pre + "M": M[j], pre + "M_irr": Mi[j],
                    pre + "in_service": svc[j].astype(float),
                    pre + "turb_out": np.where(qs[j] > 0, turb * (1.0 - fl.capture), np.nan)})
    if pl.feed_mode == "pump":
        u = pl.feed_unit
        on = sol.on & (sig["Q_feed"] > 0)
        qimp = cat("q_imp")
        s = u.eval(qimp, sol.uc)
        P = np.where(on, s["P"], 0.0)
        load, em, ed, P_el = u.electrical(P, on)
        pre = f"{u.name}."
        sig.update({pre + "on": on.astype(float), pre + "f": np.where(on, sol.f, 0.0),
                    pre + "n": np.where(on, s["n"], 0.0), pre + "q": np.where(on, s["q"], 0.0),
                    pre + "q_imp": np.where(on, qimp, 0.0), pre + "H": np.where(on, s["H_imp"], 0.0),
                    pre + "H_suc": np.where(on, s["H_suc"], sol.H_src),
                    pre + "H_dis": np.where(on, s["H_dis"], sol.H_src), pre + "P_shaft": P, pre + "P_el": P_el,
                    pre + "load": load, pre + "eta_m": em, pre + "eta_d": ed,
                    pre + "npsha": np.where(on, s["npsha"], np.nan), pre + "cav": np.where(on, s["delta"], 0.0)})
    if np.any(~np.isfinite(sig["Q_f"])):
        raise ConvergenceError(f"{pl.name}: non-finite flows")
    return SimResult(t=t, signals=sig, info=dict(archetype="filtration", relax_iterations=iters, slip=slip,
                                                  temperature_effects=temperature_effects))
