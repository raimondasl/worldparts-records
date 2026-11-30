"""The G-epa oracle of the pump station: EPANET 2.2's forms with the generator's priors (PREREGISTRATION
6.2; sealed appendix A5.1 and A6.10).

The G-epa truth is EPANET 2.2 run on the truth .inp one period at a time (``generators.gepa``). The oracle
knows the forms (``generators.epaforms``: EPANET's Darcy-Weisbach friction with its Swamee-Jain, transition
and laminar branches and g = 32.2 ft/s2, its minor-loss constant, the piecewise-linear HEAD curve with
the speed setting, the EFFICIENCY curve with the Sarbu-Borza speed adjustment, emitters) and the G-epa
encodings (the HEAD and EFFICIENCY curves tabulated from the G-ind pump and wear models at 61 delivered
flows; the strainer, check-valve, leak, valve and scaling encodings; the nameplate slip at EPANET's shaft
power). It solves the same steady network with its own vectorised solver (``netstation.solve_station``)
and reproduces the DLL's solution to about 1e-10 relative (``tests/test_gepa.py``).

Its plant parameters and priors are those of the G-ind oracle (``OracleStation``), because the G-epa plant
is the same engineered design with the same hidden values: the as-built deviation on the A2 box with the
grade-2B penalty, per pump a suction-side and a discharge-side loss parameter along the diagonal of the
roughness and minor-loss priors, the main's roughness factor and a diagonal minor-loss parameter, the fault
magnitudes in their vocabulary bounds, and beta under ``leak``. F1 wear grows in daily steps (the G-epa
generator's form): day k of the record carries d0 + (d1 - d0) k / (days - 1).
"""

from __future__ import annotations

import numpy as np

from generators.epaforms import (
    C_ML,
    G_E,
    Curves,
    emitter_flow,
    minor_loss,
    pipe_loss,
    pump_state,
    tabulate,
    tcv_setting_for_kv,
)
from opsim.core import Ctx
from opsim.pump import AsBuilt
from opsim.water import G

from .station import OracleStation


class _Tables:
    """Curve tables shared by the elements of a context (not sliced by ``Ctx.take``)."""

    def __init__(self, curves: Curves, q_run):
        self.curves = curves
        self.q_run = q_run


class EpaUnit:
    """A pump branch in EPANET's forms: suction pipe (with strainer), pump (tabulated curve, speed setting
    from the nameplate slip at the shaft power), discharge pipe with its check valve, and for a passing
    standby valve the A5.1 extra CV pipe from the header to the sump."""

    def __init__(self, base):
        self.base = base
        self.pump = base.pump
        m = base.motor
        self.n_ref = float(base.pump.n_ref)
        self.slip_fl = float(m.slip_rpm_fl)
        self.n_fl = float(m.n_fl)
        self.p_rated = float(m.p_rated)

    # ----------------------------------------------------------------------------- losses
    def _suction(self, q, c):
        s = self.base.suction
        k = s.k_minor * c.us + self.base.k_strainer * c.ustr + c.k_block
        return pipe_loss(q, s.length, s.diameter, c.rs, k, c.nu)

    def _discharge(self, q, c):
        b = self.base
        d = b.discharge
        k = d.k_minor * c.ud + (b.k_check * c.uchk if b.has_check else 0.0)
        return pipe_loss(q, d.length, d.diameter, c.rd, k, c.nu)

    def suction_loss(self, q, c):
        # a stopped pump's suction line carries no flow in EPANET (the backflow of a passing check valve
        # returns through its own CV pipe)
        z = np.zeros_like(np.asarray(q, float))
        return z, z

    # ------------------------------------------------------------------------------ pump
    def _speed(self, q, c):
        tb = c.tables
        rows = c.row
        n = np.where(c.slip, c.n_guess, c.n_fixed).astype(float)
        if not np.any(c.slip):
            return n.copy()
        for _ in range(60):
            s = n / self.n_ref
            _, _, _, P, _, dPds = pump_state(tb.curves, rows, q, s, c.rho)
            P = np.where(q > 0, P, 0.0)
            dPdn = np.where(q > 0, dPds / self.n_ref, 0.0)
            psi = n - c.k_slow * (c.n_sync - self.slip_fl * (P / self.p_rated) * (self.n_fl / n))
            dpsi = 1.0 + c.k_slow * self.slip_fl * self.n_fl / self.p_rated * (dPdn / n - P / n**2)
            step = np.where(c.slip, psi / dpsi, 0.0)
            n = n - step
            if np.all(np.abs(step) <= 1e-12 * np.maximum(c.n_sync, 1.0)):
                break
        else:  # pragma: no cover
            from opsim.roots import ConvergenceError

            raise ConvergenceError("G-epa oracle: slip iteration did not converge")
        c.n_guess = n.copy()
        return n

    def eval(self, q_imp, c) -> dict:
        q = np.asarray(q_imp, float)
        n = self._speed(q, c)
        s = n / self.n_ref
        H, dHdq, dHds, P, dPdq, dPds = pump_state(c.tables.curves, c.row, q, s, c.rho)
        pos = q > 0
        P = np.where(pos, P, 0.0)
        # ds/dq through the slip relation (for the Newton steps of the network solve)
        dpsi_dn = 1.0 + c.k_slow * self.slip_fl * self.n_fl / self.p_rated * (
            np.where(pos, dPds, 0.0) / self.n_ref / n - P / n**2)
        dpsi_dq = c.k_slow * self.slip_fl * self.n_fl / (self.p_rated * n) * np.where(pos, dPdq, 0.0)
        dsdq = np.where(c.slip, -dpsi_dq / dpsi_dn, 0.0) / self.n_ref
        hs, dhs = self._suction(q, c)
        hd, dhd = self._discharge(q, c)
        H_suc = c.H_src - hs
        H_dis = H_suc + H
        H_out = H_dis - hd
        dH = dHdq + dHds * dsdq
        nan = np.full(q.shape, np.nan)
        return dict(q_imp=q, q=q, H_out=H_out, dHout=-dhs + dH - dhd, dq=np.ones_like(q), n=n, r_h=s, H_imp=H,
                    P=P, H_suc=H_suc, H_dis=H_dis, npsha=nan, npsh3=nan, delta=np.zeros_like(q))

    def zero_delivery(self, c):
        q0 = np.zeros(c.H_src.size)
        return q0, self.eval(q0, c)["H_out"]

    def q_high(self, c):
        s_max = c.k_slow * c.n_sync / self.n_ref
        return 1.3 * c.tables.q_run[c.row] * s_max + 1e-6

    def standby_flow(self, H, c):
        """Reverse flow of a stopped pump through a passing check valve: the extra CV pipe (length 1 mm,
        roughness 1e-3 mm, minor loss D^4/(C_ML C_cv^2)) from the header to the sump; zero with a tight
        valve (the stopped pump and its own check valve are closed)."""
        H = np.asarray(H, float)
        d = H - c.H_src
        dia = self.base.discharge.diameter
        cc = np.asarray(c.c_cv, float)
        act = (cc > 0) & (d > 0)
        q = np.zeros_like(H)
        dq = np.zeros_like(H)
        if np.any(act):
            k = dia**4 / (C_ML * np.maximum(cc[act], 1e-30) ** 2)
            dd = d[act]
            nu = c.nu[act] if np.ndim(c.nu) else c.nu
            qa = np.sqrt(dd / (C_ML * k / dia**4))
            for _ in range(6):
                h, _ = pipe_loss(qa, 0.001, dia, 1e-6, k, nu)
                qa = qa * np.sqrt(dd / np.maximum(h, 1e-300))
            h, dh = pipe_loss(qa, 0.001, dia, 1e-6, k, nu)
            q[act] = -qa
            dq[act] = -1.0 / np.maximum(dh, 1e-300)
        return q, dq

    def electrical(self, P, on, c=None):
        return self.base.electrical(P, on)


class EpaMain:
    """Header to reservoir in EPANET's forms: main 1, the leak junction (emitter), main 2, the valve (TCV
    at the Kv of its position times the throttling factor), the outlet pipe."""

    def __init__(self, st):
        self.st = st

    def _losses(self, Q1, Q2, c):
        st = self.st
        m1, m2, o = st.main1, st.main2, st.outlet
        r1 = np.maximum(c.rm, c.scaling * (m1.roughness_stated or m1.roughness))
        r2 = np.maximum(c.rm, c.scaling * (m2.roughness_stated or m2.roughness))
        h1, dh1 = pipe_loss(Q1, m1.length, m1.diameter, r1, m1.k_minor * c.um1, c.nu)
        h2, dh2 = pipe_loss(Q2, m2.length, m2.diameter, r2, m2.k_minor * c.um2, c.nu)
        op = ~c.closed
        kv = np.where(op, st.valve.kv(c.y) * c.vk, 1.0)
        kt = tcv_setting_for_kv(kv, m1.diameter)
        hv, dhv = minor_loss(Q2, kt, m1.diameter)
        ho, dho = pipe_loss(Q2, o.length, o.diameter, c.ro, o.k_minor * c.uo, c.nu)
        return h1, dh1, h2, dh2, hv, dhv, ho, dho

    def residual(self, H, Q1, c):
        st = self.st
        m1 = st.main1
        r1 = np.maximum(c.rm, c.scaling * (m1.roughness_stated or m1.roughness))
        h1, dh1 = pipe_loss(Q1, m1.length, m1.diameter, r1, m1.k_minor * c.um1, c.nu)
        HL = H - h1
        QL, dQL = emitter_flow(HL - st.z_leak, c.c_leak, c.beta)
        Q2 = Q1 - QL
        _, _, h2, dh2, hv, dhv, ho, dho = self._losses(Q1, Q2, c)
        dsum = dh2 + dhv + dho
        op = ~c.closed
        res = np.where(op, HL - h2 - hv - ho - c.H_res, -1000.0 * Q2)
        rH = np.where(op, 1.0 + dsum * dQL, 1000.0 * dQL)
        rQ = np.where(op, -dh1 - dsum * (1.0 + dQL * dh1), -1000.0 * (1.0 + dQL * dh1))
        return res, rH, rQ

    def outputs(self, H, Q1, c):
        st = self.st
        m1 = st.main1
        r1 = np.maximum(c.rm, c.scaling * (m1.roughness_stated or m1.roughness))
        h1, _ = pipe_loss(Q1, m1.length, m1.diameter, r1, m1.k_minor * c.um1, c.nu)
        HL = H - h1
        QL, _ = emitter_flow(HL - st.z_leak, c.c_leak, c.beta)
        Q2 = np.where(c.closed, 0.0, Q1 - QL)
        _, _, h2, _, _, _, ho, _ = self._losses(Q1, Q2, c)
        return dict(H_leak=HL, Q_leak=QL, Q2=Q2, H_vin=HL - h2, H_vout=c.H_res + ho)


def strainer_k_epa(unit, k_ind):
    """G-epa strainer coefficient from the G-ind one (same extra loss m at the catalogue BEP flow):
    m = K_ind Q_bep^2/(2 g A^2) and C_ML K_E Q_bep^2/D^4 = m."""
    a = unit.suction.area
    return np.asarray(k_ind, float) * unit.suction.diameter**4 / (2.0 * G * a * a * C_ML)


def unique_rows(key):
    """``np.unique(key, axis=0, return_inverse=True)`` (sorted unique rows and the inverse, raveled), exactly, at
    a fraction of its cost: the keys are parameter rows repeated over the evaluation samples, so rows come in
    runs of identical rows, and only the run heads are sorted (``np.unique`` over axis 0 sorted all 25,000 rows of
    a Jacobian, about 3 ms per call and a seventh of an F1 G-epa oracle refit)."""
    key = np.asarray(key)
    if key.shape[0] < 2 or not np.all(np.isfinite(key)):
        uk, inv = np.unique(key, axis=0, return_inverse=True)
        return uk, inv.ravel()
    new = np.empty(key.shape[0], bool)
    new[0] = True
    np.any(key[1:] != key[:-1], axis=1, out=new[1:])
    heads = key[new]
    uk, inv_h = np.unique(heads, axis=0, return_inverse=True)
    return uk, inv_h.ravel()[np.cumsum(new) - 1]


class GepaOracleStation(OracleStation):
    """The G-epa oracle (see the module docstring)."""

    name = "oracle"
    sensor_mode = "oracle"

    def __init__(self, task):
        super().__init__(task)
        st = self.st
        self.units = [EpaUnit(u) for u in st.units]
        self.main = EpaMain(st)
        self.catalogue = {u.name: u.pump.with_asbuilt(AsBuilt()) for u in st.units}

    # --------------------------------------------------------------------------- F1 wear
    def _unit_arrays(self, rows, hyp, S, reps, t_samples):
        per = super()._unit_arrays(rows, hyp, S, reps, t_samples) if self.f1 is None else None
        if per is not None:
            return per
        # F1: wear constant within each day of the record (the G-epa generator's daily steps)
        f1 = self.f1
        self.f1 = None
        try:
            per = super()._unit_arrays(rows, hyp, S, reps, t_samples)
        finally:
            self.f1 = f1
        nm = f1["target"]
        i = self.names.index(nm)
        t0, t_end = self.inputs["t0"], self.inputs["t_end"]
        days = max(int(round((t_end - t0) / 86400.0)), 1)
        day = np.clip(np.floor((np.asarray(t_samples, float) - t0) / 86400.0), 0, days - 1)
        frac = day / max(days - 1, 1)
        d0, d1 = rows[f"{nm}.d0"], rows[f"{nm}.d1"]
        dd = d0[:, None] + (d1 - d0)[:, None] * frac[None, :]  # (S, reps)
        ab_rows = {k: rows[f"{nm}.{k}"] for k in ("f_q", "f_h", "s_h", "f_l", "s_l")}
        # invert only the distinct day values of each set
        lvl = d0[:, None] + (d1 - d0)[:, None] * (np.arange(days) / max(days - 1, 1))[None, :]
        wl = self.wear[nm].w_for(ab_rows, lvl)
        w = np.take_along_axis(wl, day.astype(int)[None, :].repeat(S, axis=0), axis=1)
        del dd
        per[i][0]["w"] = w.ravel()
        return per

    # ------------------------------------------------------------------------- contexts
    def _tables(self, name, uk):
        """Tabulated curves of the unique rows ``uk`` (as-built, w, trim, alpha, reverse), memoised per row
        (exact: the same row always gives the same table; the reference-point calibration and the Jacobians
        ask for the same rows many times)."""
        memo = self.__dict__.setdefault("_table_memo", {})
        cols = [None] * len(uk)
        todo = []
        for j, row in enumerate(uk):
            hit = memo.get((name, row.tobytes()))
            if hit is None:
                todo.append(j)
            else:
                cols[j] = hit
        if todo:
            rk = uk[todo]
            ab = dict(f_q=rk[:, 0], f_h=rk[:, 1], s_h=rk[:, 2], f_l=rk[:, 3], s_l=rk[:, 4])
            Q, Hh, Ee = tabulate(self.catalogue[name], ab, rk[:, 5], rk[:, 6], rk[:, 7], rk[:, 8] > 0.5)
            if len(memo) > 4096:
                memo.clear()
            for c, j in enumerate(todo):
                cols[j] = (Q[:, c].copy(), Hh[:, c].copy(), Ee[:, c].copy())
                memo[(name, uk[j].tobytes())] = cols[j]
        return tuple(np.stack([c[k] for c in cols], axis=1) for k in range(3))

    def _contexts(self, per, H_src, f, ws, on_all, slip=True):
        ucs = []
        E = H_src.size
        for i, u in enumerate(self.st.units):
            d, nui = per[i]
            key = np.stack([nui["fq"], nui["fh"], nui["sh"], nui["fl"], nui["sl"], d["w"], d["trim"], d["alpha"],
                            d["reverse"].astype(float)], axis=1)
            uk, inv = unique_rows(key)
            Q, Hh, Ee = self._tables(u.name, uk)
            tb = _Tables(Curves(Q, Hh, Ee), Q[-1])
            m = u.motor
            n_sync = m.n_sync(f[i])
            c = Ctx(H_src=np.asarray(H_src, float), f=np.asarray(f[i], float), rho=ws.rho, nu=ws.nu,
                    k_slow=np.asarray(d["k_slow"], float), trim=np.asarray(d["trim"], float),
                    k_block=strainer_k_epa(u, d["k_block"]), c_cv=np.asarray(d["c_cv"], float),
                    alpha=np.asarray(d["alpha"], float), reverse=np.asarray(d["reverse"], bool), cw=np.zeros(E),
                    n_sync=np.asarray(n_sync, float), slip=np.full(E, bool(slip)),
                    n_fixed=np.asarray(d["k_slow"], float) * (n_sync - m.slip_rpm_fl), row=inv, tables=tb,
                    **{k: np.asarray(v, float) for k, v in nui.items()})
            c.n_guess = c.n_fixed.copy()
            ucs.append(c)
        return ucs

    # ------------------------------------------------------------------------------ F1 key
    def head_deficit_end(self, Theta, space, tgt):
        """F1 key in G-epa's form: the tabulated end-of-record curve (as built, wear d1) at the catalogue BEP
        flow and speed, against the catalogue head there (plant.md's point at Q_bep)."""
        rows = self._rows(np.atleast_2d(Theta), space)
        u = self.st.units[self.names.index(tgt)]
        ab = {k: rows[f"{tgt}.{k}"] for k in ("f_q", "f_h", "s_h", "f_l", "s_l")}
        d1 = rows[f"{tgt}.d1"]
        w = self.wear[tgt].w_for(ab, d1[:, None])[:, 0]
        Q, H, E = tabulate(self.catalogue[tgt], ab, w, np.ones(w.size))
        cv = Curves(Q, H, E)
        h, _ = cv.head(np.full(w.size, u.pump.q_s), np.arange(w.size))
        return 100.0 * (u.pump.h_s - h) / u.pump.h_s


__all__ = ["GepaOracleStation", "EpaUnit", "EpaMain", "strainer_k_epa", "G_E"]
