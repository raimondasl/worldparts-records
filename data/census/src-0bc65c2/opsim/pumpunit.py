"""A pump set as installed: suction line and strainer, pump, motor, drive, check valve, discharge line.

The branch is parametrised by the impeller flow Q_imp. For a given Q_imp every quantity is explicit
except the shaft speed, which solves the slip relation (Newton, converged to 1e-11 of synchronous
speed at every call):

    n = k_slow (n_sync(f) - dn_fl (P_shaft / P_rated) (n_fl / n))       (slip linear in torque)

Then the pre-cavitation head H(Q_imp, r_h) with r_h = trim * n / n_ref, wear leakage
Q_rec = C_w sqrt(H), the cavitation head drop from NPSHa/NPSH3, and the delivered flow
Q = Q_imp - C_w sqrt(H_imp). The head at the branch outlet (header side) is

    H_out = H_src - h_suction(Q) + H_imp - h_check(Q) - h_discharge(Q),

which is strictly decreasing in Q_imp (the residual of every pump-branch root).

Cavitation (a documented opsim choice): NPSH3 = r_h^2 NPSH3_s (a + (1 - a) x^2) and the head drop is
delta = 0.03 ((1.5 - nu) / 0.5)^2 for nu = NPSHa / NPSH3 < 1.5 (0.03 at nu = 1, the definition of
NPSH3), zero above, capped at 0.3. Shaft power is unchanged by the drop (dissipated).
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .core import Ctx, bcast, bcast_bool
from .hydraulics import Pipe, minor_loss
from .pump import CAV_DROP, CAV_ONSET, Drive, Motor, PumpModel
from .roots import ConvergenceError, expand_upper, rtsafe
from .water import G


@dataclass(frozen=True)
class UnitCondition:
    """Health state of one pump set (scalars or per-step arrays)."""

    w: object = 0.0  # wear-ring leakage fraction at BEP head (worn_pump)
    k_slow: object = 1.0  # actual/expected speed (pump_running_slow)
    trim: object = 1.0  # actual/stated impeller diameter (wrong_impeller_or_trim)
    k_block: object = 0.0  # extra strainer loss coefficient, suction velocity (blocked_suction_strainer)
    c_cv: object = 0.0  # check-valve reverse leakage conductance, m3/s per sqrt(m) (check_valve_passing)
    alpha: object = 0.0  # gas volume fraction at the pump inlet (air_entrainment, distractor)
    reverse: object = False  # reverse rotation (distractor)


@dataclass(frozen=True)
class PumpUnit:
    name: str
    pump: PumpModel
    motor: Motor
    suction: Pipe
    discharge: Pipe
    drive: Drive | None = None  # None: direct on line at the nominal frequency
    k_strainer: float = 1.0  # stated strainer loss coefficient (suction velocity)
    u_strainer: float = 1.0  # hidden multiplier
    k_check: float = 1.5  # stated check-valve open loss coefficient (discharge velocity)
    u_check: float = 1.0
    has_check: bool = True
    z_eye: float = 0.0  # impeller eye elevation, m above datum (NPSH reference)
    k_stopped: float = 30.0  # loss coefficient of a stopped pump for forward flow (discharge velocity)
    # lowest source level (m) at which the suction intake keeps the ANSI/HI 9.8 minimum submergence; a
    # design limit (opsim has no vortex model below it) used to cap low_suction_level truths
    z_intake_min: float = -np.inf

    # ------------------------------------------------------------------------------ context
    def context(self, n: int, cond: UnitCondition, H_src, f, ws, p_atm, slip: bool = True) -> Ctx:
        c = Ctx(
            H_src=bcast(H_src, n), f=bcast(f, n), rho=bcast(ws.rho, n), nu=bcast(ws.nu, n),
            pv=bcast(ws.p_vap, n), p_atm=bcast(p_atm, n),
            w=bcast(cond.w, n), k_slow=bcast(cond.k_slow, n), trim=bcast(cond.trim, n),
            k_block=bcast(cond.k_block, n), c_cv=bcast(cond.c_cv, n), alpha=bcast(cond.alpha, n),
            reverse=bcast_bool(cond.reverse, n),
        )
        c.cw = self.pump.c_w(c.w)
        c.n_sync = self.motor.n_sync(c.f)
        c.slip = np.full(n, bool(slip))
        # with slip switched off the speed is fixed at the nameplate full-load slip
        c.n_fixed = c.k_slow * (c.n_sync - self.motor.slip_rpm_fl)
        c.n_guess = c.n_fixed.copy()
        return c

    # ------------------------------------------------------------------------------ losses
    def suction_loss(self, q, c):
        h1, d1 = self.suction.loss(q, c.nu)
        k = self.k_strainer * self.u_strainer + c.k_block
        h2, d2 = minor_loss(q, k, self.suction.area)
        return h1 + h2, d1 + d2

    def discharge_loss(self, q, c):
        h1, d1 = self.discharge.loss(q, c.nu)
        if self.has_check:
            h2, d2 = minor_loss(q, self.k_check * self.u_check, self.discharge.area)
            return h1 + h2, d1 + d2
        return h1, d1

    # ------------------------------------------------------------------------------ speed
    def _speed(self, q_imp, c):
        m = self.motor
        pr = m.p_rated
        nfl = m.n_fl
        srpm = m.slip_rpm_fl
        n_ref = self.pump.n_ref
        n = np.where(c.slip, c.n_guess, c.n_fixed)
        if not np.any(c.slip):
            return c.n_fixed.copy()
        for _ in range(60):
            r_h = c.trim * n / n_ref
            _, _, _, P, _, dPdr = self.pump.curves(q_imp, r_h, c.rho, c.w, c.alpha, c.reverse)
            pos = P > 0
            Pp = np.where(pos, P, 0.0)
            dPdn = np.where(pos, dPdr * c.trim / n_ref, 0.0)
            psi = n - c.k_slow * (c.n_sync - srpm * (Pp / pr) * (nfl / n))
            dpsi = 1.0 + c.k_slow * srpm * nfl / pr * (dPdn / n - Pp / n**2)
            step = np.where(c.slip, psi / dpsi, 0.0)
            n = n - step
            if np.all(np.abs(step) <= 1e-11 * np.maximum(c.n_sync, 1.0)):
                break
        else:
            raise ConvergenceError(f"{self.name}: slip iteration did not converge")
        n = np.where(c.slip, n, c.n_fixed)
        c.n_guess = n.copy()
        return n

    # ------------------------------------------------------------------------------ evaluation
    def eval(self, q_imp, c) -> dict:
        """Full state of a running pump set at impeller flow ``q_imp`` (per-step arrays)."""
        q_imp = np.asarray(q_imp, float)
        pump = self.pump
        n = self._speed(q_imp, c)
        r_h = c.trim * n / pump.n_ref
        H, dHdQ, dHdr, P, dPdQ, dPdr = pump.curves(q_imp, r_h, c.rho, c.w, c.alpha, c.reverse)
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
                # d ratio/dq: NPSHa falls with the suction loss, NPSH3 rises with x^2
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
        # derivatives (cavitation slope neglected; used only to steer the safeguarded Newton)
        m = self.motor
        pos = P > 0
        dPdn = np.where(pos, dPdr * c.trim / pump.n_ref, 0.0)
        Pp = np.where(pos, P, 0.0)
        dpsi_dn = 1.0 + c.k_slow * m.slip_rpm_fl * m.n_fl / m.p_rated * (dPdn / n - Pp / n**2)
        dpsi_dq = c.k_slow * m.slip_rpm_fl * m.n_fl / (m.p_rated * n) * np.where(pos, dPdQ, 0.0)
        dndq = np.where(c.slip, -dpsi_dq / dpsi_dn, 0.0)
        dHimp = (dHdQ + dHdr * c.trim / pump.n_ref * dndq) * (1.0 - delta) - H * ddelta_dq
        with np.errstate(divide="ignore", invalid="ignore"):
            dq = np.where(H_imp > 1e-12, 1.0 - c.cw / (2.0 * np.maximum(sq, 1e-9)) * dHimp, 1.0)
        dHout = -dhs * dq + dHimp - dhd * dq
        return dict(q_imp=q_imp, q=q, H_out=H_out, dHout=dHout, dq=dq, n=n, r_h=r_h, H_imp=H_imp,
                    P=P, H_suc=H_suc, H_dis=H_dis, npsha=npsha, npsh3=npsh3, delta=delta)

    def q_imp_high(self, c):
        """Impeller flow beyond runout at the current (no-load) speed: a bracket upper end."""
        r_h = c.trim * c.n_sync / self.pump.n_ref * c.k_slow
        rev_q = np.where(c.reverse, 0.65, 1.0)
        return 1.3 * self.pump.x_runout() * r_h * self.pump.q_s * rev_q + c.cw * np.sqrt(
            1.5 * r_h**2 * self.pump.h_s) + 1e-6

    def eval_sub(self, q_imp, c, idx) -> dict:
        """``eval`` on the elements ``idx`` of context ``c`` (all when None), keeping the speed cache."""
        cs = c.sub(idx)
        st = self.eval(q_imp, cs)
        if idx is not None:
            c.n_guess[idx] = cs.n_guess
        return st

    def zero_delivery(self, c):
        """Impeller flow and branch-outlet head at zero delivered flow (check valve at the point of
        opening). Without wear both are the shut-off values."""
        n = c.H_src.size
        q0 = np.zeros(n)
        wm = np.flatnonzero(c.cw > 0)
        if wm.size:
            cw_ = c.take(wm)
            st0 = self.eval(np.zeros(wm.size), cw_)
            hi = cw_.cw * np.sqrt(np.maximum(st0["H_imp"], 0.0)) * 1.001 + 1e-12

            def fun(x, idx):
                cc = cw_.sub(idx)
                st = self.eval_sub(x, cw_, idx)
                return x - cc.cw * np.sqrt(np.maximum(st["H_imp"], 0.0)), st["dq"]

            hi, fhi = expand_upper(lambda x, j: fun(x, j)[0], np.zeros(wm.size), hi, target_sign=1,
                                   name=f"{self.name} zero-delivery bracket")
            q0[wm] = rtsafe(fun, np.zeros(wm.size), hi, f_hi=fhi, xtol=1e-15, rtol=1e-13,
                            name=f"{self.name} zero-delivery")
            c.n_guess[wm] = cw_.n_guess
        st = self.eval(q0, c)
        return q0, st["H_out"]

    def prepare(self, c):
        """Cache zero-delivery values, an upper bracket and a warm start in a running context."""
        c.q0, c.Hout0 = self.zero_delivery(c)
        c.q_hi = self.q_imp_high(c)
        c.Hout_hi = self.eval(c.q_hi, c)["H_out"]
        c.x0 = c.q0.copy()
        return c

    CACHE = ("n_guess", "q_hi", "Hout_hi", "x0")

    def solve_at_head(self, H, c):
        """Delivered flow of a running pump set against a header head ``H`` (``c`` prepared).

        Returns (q_imp, q, dq/dH, open). Where the pump cannot open its check valve, q is the
        reverse leakage through the valve (zero for a tight valve) and q_imp the zero-delivery flow.
        Updates the caches in ``c`` (speed, bracket, warm start).
        """
        H = np.asarray(H, float)
        n = H.size
        q0, Hout0 = c.q0, c.Hout0
        is_open = Hout0 > H
        q_imp = q0.copy()
        q = np.zeros(n)
        dqdH = np.zeros(n)
        oi = np.flatnonzero(is_open)
        if oi.size:
            need = oi[c.Hout_hi[oi] >= H[oi]]
            if need.size:
                ck = c.take(need)
                Hk = H[need] - 1.0

                def fv(x, idx):
                    return self.eval_sub(x, ck, idx)["H_out"] - (Hk if idx is None else Hk[idx])

                hk, _ = expand_upper(fv, ck.q0, ck.q_hi, target_sign=-1, name=f"{self.name} runout")
                c.q_hi[need] = hk
                c.Hout_hi[need] = self.eval(hk, ck)["H_out"]
                c.n_guess[need] = ck.n_guess
            co = c.take(oi)
            Ho = H[oi]

            def fun(x, idx):
                st = self.eval_sub(x, co, idx)
                return st["H_out"] - (Ho if idx is None else Ho[idx]), st["dHout"]

            xs = rtsafe(fun, co.q0, co.q_hi, x0=co.x0, f_lo=co.Hout0 - Ho, f_hi=co.Hout_hi - Ho,
                        xtol=1e-14, rtol=1e-13, name=f"{self.name} at head")
            st = self.eval(xs, co)
            q_imp[oi] = xs
            q[oi] = st["q"]
            dqdH[oi] = st["dq"] / st["dHout"]
            c.n_guess[oi] = co.n_guess
            c.x0[oi] = xs
        cl = np.flatnonzero(~is_open)
        if cl.size:
            d = H[cl] - Hout0[cl]
            q[cl] = -c.c_cv[cl] * np.sqrt(np.maximum(d, 0.0))
            dqdH[cl] = -c.c_cv[cl] / (2.0 * np.sqrt(np.maximum(d, 1e-8)))
        return q_imp, q, dqdH, is_open

    def standby_flow(self, H, c):
        """Flow through a stopped pump set from the header at head ``H`` (m3/s, positive towards the
        header). Reverse: leakage C_cv sqrt(H - H_src) through a passing check valve (whole branch
        backflow if there is no check valve). Forward (header below the suction level): flow through
        the stopped pump with loss coefficient ``k_stopped``."""
        H = np.asarray(H, float)
        d = H - c.H_src
        a = self.discharge.area
        r_stop = self.k_stopped / (2.0 * G * a * a)
        fwd = np.sqrt(np.maximum(-d, 0.0) / r_stop)
        dfwd = -1.0 / (2.0 * np.sqrt(r_stop * np.maximum(-d, 1e-8)))
        if self.has_check:
            rev = -c.c_cv * np.sqrt(np.maximum(d, 0.0))
            drev = -c.c_cv / (2.0 * np.sqrt(np.maximum(d, 1e-8)))
        else:
            rev = -np.sqrt(np.maximum(d, 0.0) / r_stop)
            drev = -1.0 / (2.0 * np.sqrt(r_stop * np.maximum(d, 1e-8)))
        q = np.where(d < 0, fwd, rev)
        dq = np.where(d < 0, dfwd, drev)
        return q, dq

    def standby_flow_z(self, z, c):
        """``standby_flow`` at H = H_src + z|z| with the exact derivative dq/dz (smooth in z)."""
        z = np.asarray(z, float)
        a = self.discharge.area
        s_fwd = 1.0 / np.sqrt(self.k_stopped / (2.0 * G * a * a))
        s_rev = c.c_cv if self.has_check else s_fwd
        q = np.where(z < 0, -z * s_fwd, -z * s_rev)
        dq = np.where(z < 0, -s_fwd, -s_rev) * np.ones_like(z)
        return q, dq

    # ------------------------------------------------------------------------------ energy
    def electrical(self, P_shaft, running):
        """Motor load, efficiencies and electrical input power (W)."""
        P = np.where(running, np.maximum(P_shaft, 0.0), 0.0)
        load = P / self.motor.p_rated
        em = self.motor.efficiency(load)
        ed = self.drive.efficiency(load) if self.drive is not None else np.ones_like(load)
        P_el = np.where(running, P / (em * ed), 0.0)
        return load, em, ed, P_el


def duty_speed(unit: PumpUnit, q, H_out, c):
    """Speed, frequency and impeller flow at which a running pump set delivers flow ``q`` against a
    branch-outlet head ``H_out`` (the VFD flow controller's steady state). Solves the pump head for the
    hydraulic speed ratio (monotone), then the slip relation for the supply frequency (explicit).
    Returns (f_Hz, n_rpm, q_imp)."""
    q = np.asarray(q, float)
    hs, _ = unit.suction_loss(q, c)
    hd, _ = unit.discharge_loss(q, c)
    H_req = H_out - c.H_src + hs + hd
    q_imp = q + c.cw * np.sqrt(np.maximum(H_req, 0.0))
    pump = unit.pump
    v = q / unit.suction.area
    npsha = c.H_src - hs - unit.z_eye + (c.p_atm - c.pv) / (c.rho * G) + v * v / (2.0 * G)

    def himp(r, cc, qi, na):
        H, dHdQ, dHdr, P, dPdQ, dPdr = pump.curves(qi, r, cc.rho, cc.w, cc.alpha, cc.reverse)
        delta = np.zeros_like(H)
        if pump.npsh_s > 0:
            ratio = na / pump.npsh3(np.maximum(qi, 0.0), r)
            delta = np.where(ratio < CAV_ONSET, CAV_DROP * ((CAV_ONSET - ratio) / (CAV_ONSET - 1.0)) ** 2, 0.0)
            delta = np.minimum(delta, 0.3)
        return H * (1.0 - delta), dHdr * (1.0 - delta), P

    def fun(r, j):
        cc = c.sub(j)
        qi = q_imp if j is None else q_imp[j]
        na = npsha if j is None else npsha[j]
        hr = H_req if j is None else H_req[j]
        H, dH, _ = himp(r, cc, qi, na)
        return H - hr, dH

    n = q.size
    r = rtsafe(fun, np.full(n, 0.05), np.full(n, 3.0), xtol=1e-14, rtol=1e-14, name=f"{unit.name} duty speed")
    _, _, P = himp(r, c, q_imp, npsha)
    nn = r * pump.n_ref / c.trim
    m = unit.motor
    n_sync = np.where(c.slip, nn / c.k_slow + m.slip_rpm_fl * (np.maximum(P, 0.0) / m.p_rated) * (m.n_fl / nn),
                      nn / c.k_slow + m.slip_rpm_fl)
    return n_sync * m.poles / 120.0, nn, q_imp
