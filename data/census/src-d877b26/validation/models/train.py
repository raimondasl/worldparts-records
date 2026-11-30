"""Treatment-train forward models (archetype c; sealed appendix A6): the oracle, R-a, R-b and naive.

The train: the source tank, one pump set, pipe1, the pressure filter, pipe2, the UV reactor, pipe3 to the
leak point, pipe4, the control valve and pipe5 into the clearwell. The operating log gives the actuator
states in every control mode (A6.1: the valve command, or the positioner output of the flow controller,
and the drive frequency), so given the inputs the train is a series network: one monotone root per
element in the pump's impeller flow (opsim's formulation, solved by ``netstation.solve_station`` with the
chain from the pump branch outlet to the clearwell as its main). The filter deposit is a slow state
coupled to the flow: it is integrated over the whole record on the fine sequence of
``realise.fine_sequence`` in load units X = M / kappa, as in ``models.filtration``, and the flow and the
deposit are iterated to a fixed point (the coupling is weak: a relative flow error shrinks many-fold per
pass). The hydraulics are solved exactly at every evaluation sample and at a stride of the other running
elements; the deposit integration interpolates the flow in time between them.

Forms and parameters:

* oracle: opsim's pump set (``station.OracleUnit``: the as-built box with the grade-2B penalty, the
  suction- and discharge-side loss diagonals), opsim's pipes with one roughness factor for pipes 1-5
  (log-uniform [0.5, 2]) and one minor-loss diagonal t moving every hidden U(0.9, 1.1) multiplier of the
  chain (pipes, filter branch fittings, UV inlet) together, the filter law of A2 in the filtration
  oracle's parametrisation (underdrain share, A1, B2, f_irr, fouling F0 and deposit X0 at the record
  start, the turbidity analyser's fouling drift, the half-step lag of opsim's explicit Euler), opsim's
  valve characteristic and leak law (beta ~ U(0.5, 1));
* R-a / R-b: their pump units (``refstation.RefUnit``), Swamee-Jain / Colebrook pipes with a roughness
  factor in [1/3, 3] and a minor-loss multiplier in [0.7, 1.3] on every stated K of the chain, the filter
  as a power law (R-a) or linear plus quadratic (R-b) with fouling linear in the cumulative load, the
  valve's Kv table log-linear (R-a) or linear (R-b), their own water correlations;
* naive: R-b forms at face value.

UV intensity (every estimator): sensor = I0 k lamp(hours) sleeve (T10 / T10_ref)^d_s, with the lamp output
falling linearly to the end-of-life factor at rated life over the running hours of the operating log and
the sleeve transmission 1 - rate x days since the last wipe (R-b: exp(-rate x days)); the fouling rate is
a nuisance. ``uv_lamp_degraded`` sets k so that the output at the record end is 1 - m/100.

The leak (A5.1) is calibrated at the reference point (the pump at its nominal flow setpoint, clean filter,
15 C) under the train's control mode: in ``valve_flow`` the metered flow is at the setpoint whatever the
valve, in ``vfd_flow`` whatever the pump.
"""

from __future__ import annotations

from dataclasses import replace

import numpy as np

from opsim.core import Ctx
from opsim.pump import ASBUILT_PRIOR, AsBuilt
from opsim.pumpunit import UnitCondition
from opsim.roots import rtsafe
from opsim.water import G, atmospheric_pressure, density, viscosity, water_state

from ..bins import input_gap, inputs_at, integrated_input
from ..doc import document_train
from ..engine import Param, ParamSpace
from .base import ForwardModel, tag_reading
from .filtration import _recur, oracle_f0_max, oracle_x0_max
from .netstation import assemble, solve_station, zero_delivery
from .refstation import RefPipe, RefUnit, RefValve, _ab_bounds, ref_density, ref_viscosity, wear_shift
from .station import R_HI, R_LO, OracleUnit, _WearTable, asbuilt_violation, diag_rough, diag_u

DAY = 86400.0
CLOSED_SCALE = 1000.0
MAX_PASSES = 15
PASS_TOL = 1e-10
UNIT_FAULTS = ("worn_pump", "pump_running_slow", "wrong_impeller_or_trim", "reverse_rotation",
               "blocked_suction_strainer", "air_entrainment")


def _leak(p, c_leak, beta):
    """Q = C p^beta for pressure head p >= 0, with dQ/dp (floored)."""
    p_raw = np.asarray(p, float)
    pp = np.maximum(p_raw, 0.0)
    q = c_leak * pp**beta
    dq = np.where((c_leak > 0) & (p_raw > 0), c_leak * beta * np.maximum(pp, 1e-6) ** (beta - 1.0), 0.0)
    return q, dq


class _Chain:
    """From the pump branch outlet (head H, flow Q1) to the clearwell, in the netstation main-adapter
    semantics (``residual`` increasing in H, decreasing in Q1; ``outputs``). Per-element parameters in the
    context: nu, rho, lnr and um (pipes), scaling, the filter branch (f_lin Pa per m3/s, f_quad Pa per
    (m3/s)^2, f_pc Pa and f_n for a power law, kb m per (m3/s)^2), the UV loss cu, the leak (c_leak, beta),
    the valve (y, vk, closed) and H_cw."""

    def __init__(self, make_pipes, valve, z_leak, q_r):
        self.make_pipes = make_pipes
        self.valve = valve
        self.z_leak = z_leak
        self.q_r = q_r

    def filt(self, q, c):
        """Filter vessel drop (Pa) and its derivative."""
        q = np.asarray(q, float)
        aq = np.abs(q)
        dp = c.f_lin * q + c.f_quad * q * aq
        ddp = c.f_lin + 2.0 * c.f_quad * aq
        if np.any(c.f_pc > 0):
            x = aq / self.q_r
            dp = dp + c.f_pc * np.sign(q) * x**c.f_n
            ddp = ddp + c.f_pc * c.f_n / self.q_r * np.maximum(x, 1e-12) ** (c.f_n - 1.0)
        return dp, ddp

    def up(self, Q1, c, pipes=None):
        """Losses from the pump branch outlet to the leak point (pipes 1-3, filter branch, UV) at Q1."""
        p = self.make_pipes(c) if pipes is None else pipes
        h = 0.0
        dh = 0.0
        for k in range(3):
            a, b = p[k].loss(Q1, c.nu, c.scaling)
            h, dh = h + a, dh + b
        dp, ddp = self.filt(Q1, c)
        aq = np.abs(Q1)
        h = h + dp / (c.rho * G) + (c.kb + c.cu) * Q1 * aq
        dh = dh + ddp / (c.rho * G) + 2.0 * (c.kb + c.cu) * aq
        return h, dh

    def down(self, Q2, c, pipes=None):
        """Losses from the leak point to the clearwell (pipe4, valve, pipe5) at Q2."""
        p = self.make_pipes(c) if pipes is None else pipes
        h4, d4 = p[3].loss(Q2, c.nu, c.scaling)
        hv, dv = self.valve.loss(Q2, np.where(c.closed, 1.0, c.y), np.where(c.closed, 1.0, c.vk))
        h5, d5 = p[4].loss(Q2, c.nu)
        return h4, hv, h5, d4 + dv + d5

    def residual(self, H, Q1, c):
        p = self.make_pipes(c)
        hu, du = self.up(Q1, c, p)
        HL = H - hu
        QL, dQL = _leak(HL - self.z_leak, c.c_leak, c.beta)
        Q2 = Q1 - QL
        h4, hv, h5, ds = self.down(Q2, c, p)
        res = np.where(c.closed, -CLOSED_SCALE * Q2, HL - h4 - hv - h5 - c.H_cw)
        rH = np.where(c.closed, CLOSED_SCALE * dQL, 1.0 + ds * dQL)
        rQ = np.where(c.closed, -CLOSED_SCALE * (1.0 + dQL * du), -du - ds * (1.0 + dQL * du))
        return res, rH, rQ

    def outputs(self, H, Q1, c):
        p = self.make_pipes(c)
        hu, _ = self.up(Q1, c, p)
        HL = H - hu
        QL, _ = _leak(HL - self.z_leak, c.c_leak, c.beta)
        Q2 = np.where(c.closed, 0.0, Q1 - QL)
        h4, _, h5, _ = self.down(Q2, c, p)
        dp, _ = self.filt(Q1, c)
        return dict(H_leak=HL, Q_leak=QL, Q2=Q2, H_vin=HL - h4, H_vout=c.H_cw + h5, dp=dp)


def _since(t, events, t0):
    """Seconds since the last event at or before t (since t0 before the first)."""
    events = np.sort(np.asarray(events, float))
    if events.size == 0:
        return t - t0
    k = np.searchsorted(events, t, side="right") - 1
    return t - np.where(k >= 0, events[np.maximum(k, 0)], t0)


def _near_fill(values, ok):
    """values where ok, else the value of the nearest ok position."""
    idx = np.flatnonzero(ok)
    if idx.size == 0:
        return values.copy()
    pos = np.arange(values.size)
    j = np.clip(np.searchsorted(idx, pos), 0, idx.size - 1)
    jl = np.clip(j - 1, 0, idx.size - 1)
    near = np.where(np.abs(idx[jl] - pos) <= np.abs(idx[j] - pos), idx[jl], idx[j])
    return np.where(ok, values, values[near])


class TrainModel(ForwardModel):
    def __init__(self, task, variant="oracle"):
        super().__init__(task)
        self.variant = variant
        self.name = variant
        self.oracle = variant == "oracle"
        self.naive = variant == "naive"
        self.form = "R-b" if self.naive else variant
        self.power = self.form == "R-a"
        self.sensor_mode = "oracle" if self.oracle else "reference"
        d = self.doc = document_train(task)
        self.uname, self.fname, self.uvname = d["unit"]["name"], d["filt"]["name"], d["uv"]["name"]
        self.names = [self.uname]
        tr = task.plant
        if self.oracle:
            self.U = OracleUnit(tr.unit)
            self.mu, self.rho = viscosity, density
            self.p_atm = float(atmospheric_pressure(tr.site_elevation))
            self.wear = _WearTable(tr.unit.pump.with_asbuilt(AsBuilt()))
            from opsim.design import p2_max

            self.p2 = p2_max(tr.unit.pump)
            pipes = (tr.pipe1, tr.pipe2, tr.pipe3, tr.pipe4, tr.pipe5)

            def make_pipes(c):
                return [replace(p, roughness=p.roughness_stated * np.exp(c.lnr), u_minor=c.um) for p in pipes]

            valve = tr.valve
        else:
            self.U = RefUnit(d["unit"], self.form)
            self.mu, self.rho = ref_viscosity, ref_density
            self.p_atm = 101325.0
            pf = "swamee" if self.form == "R-a" else "colebrook"
            docs = d["pipes"]

            def make_pipes(c):
                out = []
                for pd in docs:
                    p = RefPipe(pd, pf, rough=pd["roughness"] * np.exp(c.lnr))
                    p.k = pd["k_minor"] * c.um
                    out.append(p)
                return out

            valve = RefValve(d["valve"], self.form)
        self.chain = _Chain(make_pipes, valve, d["z_leak"], d["filt"]["q_rated"])
        # the oracle's as-built pump when plant.md gives a certificate (task.certificate: unit -> AsBuilt); the
        # documented certificate points are in d["certificate"]
        self.cert = task.certificate.get(self.uname)

        def tag(sig):
            return next((s for s in task.sensors if s.signal == sig), None)

        self.temp_tag, self.level_tag, self.cw_tag = tag("T"), tag("H_src"), tag("H_cw")
        self.turb_tag, self.uvt_tag = tag("turb_in"), tag("uvt")
        self.uv_tag = tag(f"{self.uvname}.sensor")
        self.input_signals = {"T", "H_src", "H_cw", "turb_in", "uvt"}
        self.integrated_signals = {"turb_in"}  # inputs the deposit integrates (gaps filled)
        self.inputs = None
        self._warm = None
        self.stride = None

    def supports(self, signal):
        if "." in signal:
            comp, base = signal.split(".", 1)
            if comp == self.uname:
                return base in ("q", "H_suc", "H_dis", "P_el", "n")
            if comp == self.fname:
                return base in ("q", "dp")
            if comp == self.uvname:
                return base == "sensor"
            return False
        return signal in ("Q1", "Q2", "H_po", "H_leak", "H_vin", "H_vout", "x_valve")

    # ------------------------------------------------------------------------------------ inputs
    def set_inputs(self, samples, log, eval_idx, t_int):
        self.inputs, self.eval_valid = self.make_inputs(samples, log, eval_idx, t_int)
        self._warm = None

    def make_inputs(self, samples, log, eval_idx, t_int):
        from ..realise import fine_sequence, interval_mean

        task = self.task
        d = self.doc
        st = d["stated"]
        n = t_int.size
        allidx = np.arange(n)
        valid = np.ones(n, bool)
        mg = input_gap(log.avg, self.sensor_mode == "oracle")  # the oracle interpolates across 2 min at most

        def meas(tg, key, default, check=True):
            if tg is None:
                return np.full(n, float(st.get(key, default)))
            v = inputs_at(samples, tg.tag, allidx, valid=valid if check else None, max_gap=mg)
            return v + tg.z_mount if tg.kind == "level" else v

        T = meas(self.temp_tag, "T", 15.0)
        H_src = meas(self.level_tag, "H_src", np.nan)
        H_cw = meas(self.cw_tag, "H_cw", np.nan)
        # an integrated input: gaps do not invalidate a sample; long gaps get a local cubic fill
        turb = (integrated_input(samples, self.turb_tag.tag, allidx, t_int) if self.turb_tag is not None
                else np.full(n, float(st.get("turb", 2.0))))
        uvt = meas(self.uvt_tag, "uvt", 95.0)
        level_mean = np.nan
        if self.level_tag is not None:
            lv = samples.val.get(self.level_tag.tag)
            if lv is not None and lv.size:
                level_mean = float(np.mean(lv)) + self.level_tag.z_mount
        fine = getattr(task, "_fine", None)
        if fine is None:
            fine = fine_sequence(task, t_int, log.avg, log.steady)
            task._fine = fine
        parent, dur, svc_f, start_f = fine
        on = log.on[0]
        run_ok = on & log.steady
        f_fill = _near_fill(log.f[0], run_ok)
        x_fill = _near_fill(log.x_valve, run_ok)
        run_f = svc_f[0] & np.where(log.steady[parent], on[parent], True)
        m = parent.size
        first = np.r_[True, parent[1:] != parent[:-1]]
        start_pos = np.maximum.accumulate(np.where(first, np.arange(m), 0))
        t_mid = t_int[parent] + (np.arange(m) - start_pos) * dur + 0.5 * dur
        first_el = np.full(n, -1)
        first_el[parent[::-1]] = np.arange(m)[::-1]
        # turbidity analyser fouling drift (oracle nuisance; A3: reset at its cleanings)
        clean = np.sort(np.asarray(self.turb_tag.clean_times if self.turb_tag else (), float))
        since_turb = _since(t_int, clean, t_int[0]) / (30.0 * DAY)
        drv = task.drivers
        sim_t = np.asarray(drv.t, float)
        dt_sim = float(sim_t[1] - sim_t[0])
        lag_turb = 1.0 - 0.5 * dt_sim * np.gradient(np.log(np.maximum(turb, 1e-9)), t_int)
        # UV: lamp running hours (events log) and days since the last sleeve wipe
        svc_sim = np.ones(sim_t.size, bool) if drv.in_service is None else np.asarray(drv.in_service, bool).ravel()
        on_sim = (np.asarray(drv.on, bool) * np.ones(sim_t.size, bool)) & svc_sim
        hours_sim = d["lamp_hours0"] + np.concatenate([[0.0], np.cumsum(on_sim[:-1] * dt_sim)]) / 3600.0
        wipes = np.sort(np.asarray(d["sleeve_cleans"], float))
        since_sim = _since(sim_t, wipes, sim_t[0]) / DAY
        if self.oracle:
            # the historian's export average of the 1-min signals (the reading is affine in both)
            hours = interval_mean(sim_t, hours_sim, t_int, log.avg)
            since = interval_mean(sim_t, since_sim, t_int, log.avg)
        else:
            tm = t_int + 0.5 * (log.avg - 1)
            hours = np.interp(tm, sim_t, hours_sim)
            since = _since(tm, wipes, t_int[0]) / DAY
        ev = np.asarray(eval_idx)
        inp = dict(T=T, H_src=H_src, H_cw=H_cw, turb=turb, uvt=uvt, on=on, f=f_fill, x=x_fill, t=t_int,
                   fine=fine, run_f=run_f, t_mid=t_mid, first_el=first_el, since_turb=since_turb,
                   lag_turb=lag_turb, dt_sim=dt_sim, hours=hours, hours_end=float(hours_sim[-1]), since=since,
                   eval_idx=ev, n=ev.size, level_mean=level_mean, t0=float(t_int[0]), t_end=float(task.t_end),
                   avg=log.avg)
        inp["solve_idx"], inp["interp"] = self._solve_plan(inp)
        return inp, valid[ev]

    def _solve_plan(self, inp):
        """Running elements where the hydraulics are solved (every evaluation element, the ends of every
        running stretch, every element where an actuator state changes, per-minute elements, and every
        ``stride``-th element otherwise), and the interpolation of the flow at the others."""
        parent, dur, svc_f, start_f = inp["fine"]
        run = inp["run_f"]
        m = parent.size
        stride = self.stride or (4 if inp["avg"] <= 60 else 1)
        re = np.flatnonzero(run)
        must = np.zeros(m, bool)
        ev_el = inp["first_el"][inp["eval_idx"]]
        must[ev_el[ev_el >= 0]] = True
        if re.size:
            brk = np.r_[True, np.diff(re) > 1]
            must[re[brk]] = True
            must[re[np.r_[brk[1:], True]]] = True
            fx = inp["f"][parent] * 1e3 + inp["x"][parent]
            chg = np.r_[True, fx[1:] != fx[:-1]]
            must[chg & run] = True
            must[np.r_[chg[1:], True] & run] = True
            must[(dur < inp["avg"]) & run] = True
            k = np.arange(re.size)
            must[re[k % stride == 0]] = True
        sol = np.flatnonzero(must & run)
        other = np.setdiff1d(re, sol)
        if other.size == 0:
            return sol, None
        tm = inp["t_mid"]
        j = np.searchsorted(sol, other)
        lj, rj = sol[j - 1], sol[np.minimum(j, sol.size - 1)]
        w = (tm[other] - tm[lj]) / np.maximum(tm[rj] - tm[lj], 1e-9)
        pos = np.full(m, -1)
        pos[sol] = np.arange(sol.size)
        return sol, (other, pos[lj], pos[rj], w)

    # ------------------------------------------------------------------------------ parameters
    def param_space(self, hyp):
        ps = []
        u, f = self.uname, self.fname
        if not self.naive:
            if self.oracle:
                if self.cert is None:
                    for k in ("f_q", "f_h", "s_h", "f_l", "s_l"):
                        lo, hi = ASBUILT_PRIOR[k]
                        ps.append(Param(f"{u}.{k}", lo, hi, 0.5 * (lo + hi), (hi - lo) / 4.0))
                ps += [Param(f"{u}.ts", 0.0, 1.0, 0.5, 0.25), Param(f"{u}.td", 0.0, 1.0, 0.5, 0.25)]
                a, b = np.log(R_LO), np.log(R_HI)
                ps += [Param("pipes.lnr", a, b, 0.0, (b - a) / 4.0), Param("pipes.t", 0.0, 1.0, 0.5, 0.25),
                       Param(f"{f}.s", 0.1, 0.3, 0.2, 0.05),
                       Param(f"{f}.A1", 0.2 * 1e-3 * 0.85, 0.8 * 2e-3 * 0.97, 5e-4, 3e-4),
                       Param(f"{f}.B2", 0.0, 0.15 * (2e-3 * 0.97) ** 2, 1e-7, 1.5e-7),
                       Param(f"{f}.firr", 0.0, 0.05, 0.01, 0.0125), Param("turb.drift", 0.0, 0.03, 0.01, 0.0075)]
            else:
                for k, (lo, hi) in _ab_bounds(self.doc["unit"]).items():
                    ps.append(Param(f"{u}.{k}", lo, hi, 0.0 if k.startswith("t") else 1.0, (hi - lo) / 4.0))
                ps += [Param(f"{u}.ms", 0.7, 1.3, 1.0, 0.15), Param(f"{u}.md", 0.7, 1.3, 1.0, 0.15)]
                a, b = np.log(1.0 / 3.0), np.log(3.0)
                ps += [Param("pipes.lnr", a, b, 0.0, (b - a) / 4.0), Param("pipes.um", 0.7, 1.3, 1.0, 0.15),
                       Param(f"{f}.n", 1.0, 2.0, 1.2, 0.25) if self.power else Param(f"{f}.s", 0.0, 0.5, 0.2, 0.125),
                       Param(f"{f}.A1", 0.0, 3e-3, 5e-4, 7.5e-4), Param(f"{f}.B2", 0.0, 2e-6, 1e-7, 5e-7),
                       Param(f"{f}.g", 0.0, 2e-5, 2e-6, 5e-6)]
            f0_hi = oracle_f0_max(self.task) if self.oracle else 0.3
            ps.append(Param(f"{f}.r", 0.995, 1.005, 1.0, 0.0025))
            if f0_hi > 0:
                ps.append(Param(f"{f}.F0", 0.0, f0_hi, min(0.02, f0_hi / 2), f0_hi / 4))
            x0_hi = oracle_x0_max(self.task) if self.oracle else 300.0
            if x0_hi > 0:
                ps.append(Param(f"{f}.X0", 0.0, x0_hi, min(10.0, x0_hi / 2), x0_hi / 4))
            if self.temp_tag is not None:
                b = 0.15 if self.oracle else 0.2
                ps.append(Param("T.off", -b, b, 0.0, b / 2))
            if self.uv_tag is not None:
                hi = 0.02 if self.oracle else 0.03
                ps.append(Param("uv.rate", 0.0, hi, 0.01, hi / 4))
        for name, tgt in hyp.faults:
            if name in ("pressure_sensor_fault", "flow_sensor_fault", "reverse_rotation"):
                continue
            key = f"{name}@{tgt}" if tgt else name
            lo, hi = self.magnitude_bounds(name)
            ps.append(Param(key, lo, hi, np.sqrt(lo * hi) if lo > 0 else 0.5 * (lo + hi), (hi - lo) / 4.0, "fault"))
            if name == "leak" and self.oracle:
                ps.append(Param("leak.beta", 0.5, 1.0, 0.75, 0.125))
            elif name == "leak" and self.form == "R-b" and not self.naive:
                ps.append(Param("leak.beta", 0.5, 1.5, 1.0, 0.25))
        return ParamSpace(ps)

    def _rows(self, Theta, space):
        cols = {nm: Theta[:, j] for j, nm in enumerate(space.names)}
        S = Theta.shape[0]
        u, f = self.uname, self.fname
        dflt = {f"{u}.f_q": 1.0, f"{u}.f_h": 1.0, f"{u}.s_h": 0.0, f"{u}.f_l": 1.0, f"{u}.s_l": 0.0,
                f"{u}.ts": 0.5, f"{u}.td": 0.5, f"{u}.fQ": 1.0, f"{u}.fH": 1.0, f"{u}.fP": 1.0, f"{u}.tH": 0.0,
                f"{u}.tP": 0.0, f"{u}.ms": 1.0, f"{u}.md": 1.0, "pipes.lnr": 0.0, "pipes.t": 0.5, "pipes.um": 1.0,
                f"{f}.s": 0.2, f"{f}.n": 1.0,
                f"{f}.A1": 5e-4, f"{f}.B2": 0.0, f"{f}.firr": 0.0, f"{f}.g": 0.0, f"{f}.r": 1.0, f"{f}.F0": 0.0,
                f"{f}.X0": 0.0, "turb.drift": 0.0, "T.off": 0.0, "uv.rate": 0.01,
                "leak.beta": 0.75 if self.oracle else (0.5 if self.power else 1.0)}
        if self.cert is not None:
            for k in ("f_q", "f_h", "s_h", "f_l", "s_l"):
                cols[f"{u}.{k}"] = np.full(S, getattr(self.cert, k))
        for k, v in dflt.items():
            cols.setdefault(k, np.full(S, v))
        return cols

    # --------------------------------------------------------------------------------- elements
    def _elements(self, rows, hyp, si, T, H_src, H_cw, f, x, X, F, clog, c_leak=None, beta=None):
        """Unit and chain contexts of E elements (``si`` the parameter set of each; the other arguments
        per element; clog, c_leak, beta per set)."""
        E = si.size
        u, fn = self.uname, self.fname

        def el(key):
            return np.asarray(rows[key], float)[si]

        mu = self.mu(T)
        rho = self.rho(T)
        nu = mu / rho
        d = dict(w=np.zeros(E), k_slow=np.ones(E), trim=np.ones(E), k_block=np.zeros(E), c_cv=np.zeros(E),
                 alpha=np.zeros(E), reverse=np.zeros(E, bool))
        wear_key = None
        ud = self.doc["unit"]
        for name, tgt in hyp.faults:
            if tgt != u or name not in UNIT_FAULTS:
                continue
            key = f"{name}@{tgt}"
            if name == "worn_pump":
                wear_key = key
            elif name == "pump_running_slow":
                d["k_slow"] = 1.0 - el(key) / 100.0
            elif name == "wrong_impeller_or_trim":
                d["trim"] = 1.0 - el(key) / 100.0
            elif name == "blocked_suction_strainer":
                a = 0.25 * np.pi * ud["suction"]["diameter"] ** 2
                q_s = self.task.plant.unit.pump.q_s if self.oracle else self.U.curve.q_bep
                d["k_block"] = el(key) * 2.0 * G * a * a / q_s**2
            elif name == "air_entrainment":
                d["alpha"] = el(key) / 100.0
            elif name == "reverse_rotation":
                d["reverse"] = np.ones(E, bool)
        if self.oracle:
            if wear_key is not None:
                ab = {k: rows[f"{u}.{k}"] for k in ("f_q", "f_h", "s_h", "f_l", "s_l")}
                d["w"] = self.wear.w_for(ab, np.asarray(rows[wear_key], float)[:, None])[:, 0][si]
            ws = water_state(T)
            base = self.task.plant.unit
            uc = base.context(E, UnitCondition(**d), H_src, f, ws, self.p_atm, True)
            ts, td = el(f"{u}.ts"), el(f"{u}.td")
            for k, v in dict(fq=el(f"{u}.f_q"), fh=el(f"{u}.f_h"), sh=el(f"{u}.s_h"), fl=el(f"{u}.f_l"),
                             sl=el(f"{u}.s_l"), rs=base.suction.roughness_stated * diag_rough(ts), us=diag_u(ts),
                             ustr=diag_u(ts), rd=base.discharge.roughness_stated * diag_rough(td), ud=diag_u(td),
                             uchk=diag_u(td)).items():
                setattr(uc, k, v)
            um = diag_u(el("pipes.t"))
        else:
            U = self.U
            uc = Ctx(H_src=H_src, nu=nu, rho=rho, fQ=el(f"{u}.fQ"), fH=el(f"{u}.fH"), fP=el(f"{u}.fP"),
                     tH=el(f"{u}.tH"), tP=el(f"{u}.tP"), ms=el(f"{u}.ms"),
                     md=el(f"{u}.md"), k_slow=d["k_slow"], trim=d["trim"], k_block=d["k_block"], c_cv=np.zeros(E),
                     alpha=d["alpha"], reverse=d["reverse"], wear_dh=np.zeros(E), wear_dq=np.zeros(E),
                     cw=np.zeros(E))
            if wear_key is not None:
                m = np.asarray(rows[wear_key], float)
                if self.power:
                    uc.wear_dh = (m / 100.0 * U.curve.h_bep)[si]
                else:
                    uc.wear_dq = wear_shift(U.curve, rows[f"{u}.fQ"], rows[f"{u}.fH"], m, rows[f"{u}.tH"])[si]
            uc.n_sync = 120.0 * f / U.poles
            uc.n_guess = uc.k_slow * (uc.n_sync - U.slip_rpm)
            um = el("pipes.um")
        fd = self.doc["filt"]
        dp_r = fd["dp_rated"] * el(f"{fn}.r")
        q_r = fd["q_rated"]
        mu_r = float(self.mu(fd["t_rated"]))
        dep = (1.0 + el(f"{fn}.A1") * X + el(f"{fn}.B2") * X * X) * np.asarray(clog, float)[si] * (1.0 + F)
        if self.power:
            f_pc, f_n = dp_r * (mu / mu_r) * dep, el(f"{fn}.n")
            f_lin = f_quad = np.zeros(E)
        else:
            s = el(f"{fn}.s")
            f_lin = dp_r * (1.0 - s) * (mu / mu_r) / q_r * dep
            f_quad = dp_r * s / q_r**2
            f_pc, f_n = np.zeros(E), np.ones(E)
        ab = 0.25 * np.pi * fd["d_branch"] ** 2
        uvd = self.doc["uv"]
        au = 0.25 * np.pi * uvd["d_inlet"] ** 2
        vk = np.ones(E)
        scaling = np.zeros(E)
        if hyp.has("throttled_valve"):
            vk = 1.0 - el("throttled_valve") / 100.0
        if hyp.has("pipe_scaling"):
            scaling = el("pipe_scaling")
        closed = self.chain.valve.kv(x) * vk <= 1e-9
        mc = Ctx(nu=nu, rho=rho, H_cw=H_cw, lnr=el("pipes.lnr"), um=um, scaling=scaling,
                 c_leak=np.zeros(E) if c_leak is None else np.asarray(c_leak, float)[si],
                 beta=np.full(E, 0.75) if beta is None else np.asarray(beta, float)[si], y=x, vk=vk, closed=closed,
                 f_lin=f_lin, f_quad=f_quad, f_pc=f_pc, f_n=f_n, kb=fd["k_branch"] * um / (2.0 * G * ab * ab),
                 cu=uvd["k_loss"] * um / (2.0 * G * au * au))
        return uc, mc

    def _solve(self, uc, mc, H_src, H_cw, warm=None):
        E = H_src.size
        on = np.ones((1, E), bool)
        wH = wq = None
        if warm is not None and warm[0].size == E:
            wH, wq = warm
        H, qimp = solve_station([self.U], [uc], self.chain, mc, on, H_src, H_cw, self.doc["z_leak"], wH, wq)
        sig = assemble([self.U], [uc], self.chain, mc, on, H, qimp, H_src, [self.uname])
        return sig, H, qimp

    # --------------------------------------------------------------------------------- reference point
    def _leak_ratio(self, rows, hyp, S, c_leak, beta, clog):
        """Leak flow as % of the pump flow at the reference point under the control mode (A5.1)."""
        rd = self.task.ref_drivers

        def one(v, default):
            return float(np.asarray(v).ravel()[0]) if v is not None else default

        si = np.arange(S)
        T = np.full(S, one(rd.t_c, 15.0))
        H_src = np.full(S, one(rd.z_src, 0.0))
        H_cw = np.full(S, one(rd.z_cw, 0.0))
        f = np.full(S, one(rd.f, self.doc["unit"]["motor"]["f_nom"]))
        x = np.full(S, one(rd.u_valve, 1.0))
        uc, mc = self._elements(rows, hyp, si, T, H_src, H_cw, f, x, np.zeros(S), np.zeros(S), clog, c_leak, beta)
        ctl = self.doc["control"]
        z = self.doc["z_leak"]
        ch = self.chain
        if ctl == "fixed" or rd.q_sp is None:
            sig, _, _ = self._solve(uc, mc, H_src, H_cw)
            return 100.0 * sig["Q_leak"] / sig["Q1"]
        sp = np.full(S, one(rd.q_sp, 0.0))
        if ctl == "valve_flow":
            U = self.U
            up = self.doc["meter"] == "up"

            def R(qi, j):
                cc = uc.sub(j)
                s = U.eval(qi, cc)
                if j is not None:
                    uc.n_guess[j] = cc.n_guess
                spj = sp if j is None else sp[j]
                if up:
                    return s["q"] - spj, s["dq"]
                cm = mc.sub(j)
                hu, du = ch.up(s["q"], cm)
                QL, dQL = _leak(s["H_out"] - hu - z, cm.c_leak, cm.beta)
                return s["q"] - QL - spj, s["dq"] - dQL * (s["dHout"] - du * s["dq"])

            q0, _ = zero_delivery(U, uc)
            hi = U.q_high(uc)
            fhi, _ = R(hi, None)
            for _ in range(40):
                bad = np.flatnonzero(fhi <= 0)
                if bad.size == 0:
                    break
                hi[bad] = 2.0 * hi[bad] + 1e-3
                fhi[bad] = R(hi[bad], bad)[0]
            qi = rtsafe(R, q0, hi, f_hi=fhi, xtol=1e-14, rtol=1e-13, name="train reference (valve)")
            s = U.eval(qi, uc)
            Q1 = s["q"]
            hu, _ = ch.up(Q1, mc)
            QL, _ = _leak(s["H_out"] - hu - z, mc.c_leak, mc.beta)
            return 100.0 * QL / Q1
        # vfd_flow: the drive holds the metered flow; the pump does not matter
        if self.doc["meter"] == "down":
            h4, hv, h5, _ = ch.down(sp, mc)
            QL, _ = _leak(mc.H_cw + h4 + hv + h5 - z, mc.c_leak, mc.beta)
            return 100.0 * QL / (sp + QL)

        def Rh(HL, j):
            cm = mc.sub(j)
            spj = sp if j is None else sp[j]
            QL, dQL = _leak(HL - z, cm.c_leak, cm.beta)
            h4, hv, h5, ds = ch.down(spj - QL, cm)
            return HL - h4 - hv - h5 - cm.H_cw, 1.0 + ds * dQL

        HL = rtsafe(Rh, mc.H_cw - 50.0, mc.H_cw + 500.0, xtol=1e-11, rtol=1e-14, name="train reference (vfd)")
        QL, _ = _leak(HL - z, mc.c_leak, mc.beta)
        return 100.0 * QL / sp

    def _leak_calibrate(self, rows, hyp, S, clog):
        beta = rows["leak.beta"]
        target = rows["leak"]
        c = 1e-3 * 0.25 * np.pi * self.doc["pipes"][2]["diameter"] ** 2 * np.ones(S)
        for _ in range(40):
            meas = self._leak_ratio(rows, hyp, S, c, beta, clog)
            cn = c * target / np.maximum(meas, 1e-12)
            done = np.all(np.abs(cn - c) <= 1e-10 * c)
            c = cn
            if done:
                break
        return c, beta

    # --------------------------------------------------------------------------------- dynamics
    def simulate(self, Theta, hyp, space=None, inputs=None, keep_warm=True):
        """Signals at the evaluation samples for parameter rows Theta: {signal: (S, n_eval)}."""
        space = space or self.param_space(hyp)
        inp = inputs or self.inputs
        Theta = np.atleast_2d(Theta)
        S = Theta.shape[0]
        rows = self._rows(Theta, space)
        f = self.fname
        parent, dur, svc_f, start_f = inp["fine"]
        m = parent.size
        run = inp["run_f"]
        sol = inp["solve_idx"]
        ns = sol.size
        interp = inp["interp"]
        area = self.doc["filt"]["area"]
        # per-solved-element inputs, tiled over the parameter sets
        ps_ = parent[sol]
        si = np.repeat(np.arange(S), ns)
        T = np.tile(inp["T"][ps_], S) - rows["T.off"][si]
        H_src = np.tile(inp["H_src"][ps_], S)
        if hyp.has("low_suction_level") and self.level_tag is None:
            H_src = (self.doc["z_min_op"] - rows["low_suction_level"])[si]
        H_cw = np.tile(inp["H_cw"][ps_], S)
        fr = np.tile(inp["f"][ps_], S)
        xv = np.tile(inp["x"][ps_], S)
        turb = inp["turb"][parent][None, :] * np.ones((S, 1))
        if self.oracle:
            turb = turb / (1.0 + rows["turb.drift"][:, None] * inp["since_turb"][parent][None, :])
            turb = turb * inp["lag_turb"][parent][None, :]
        X0, F0 = rows[f"{f}.X0"], rows[f"{f}.F0"]
        keep = np.broadcast_to(run.astype(float)[None, :], (S, m))
        clog = np.ones(S)
        clog_key = next((f"clogged_filter@{t}" for nm, t in hyp.faults if nm == "clogged_filter"), None)
        c_leak = beta = None
        # the flow iterate over all elements; warm start from the previous call
        Q1 = np.zeros((S, m))
        warm = None
        if self._warm is not None and self._warm["Q1"].size == m:
            Q1[:] = self._warm["Q1"][None, :]
            warm = (np.tile(self._warm["H"], S), np.tile(self._warm["q"], (1, S)))
        else:
            Q1[:, run] = self.doc["filt"]["q_rated"]
        # the value an export average sees: the historian averages a 1-s scan of the linearly interpolated
        # 1-min signal, so a linear ramp over an element is seen (dur - 1)/2 s after its start (oracle); the
        # references take the mid-point
        half = 0.5 * (dur - 1.0) if self.oracle else 0.5 * dur
        tm = inp["t_mid"]
        dts = inp["dt_sim"]
        ok = run[1:] & run[:-1]
        cnt = np.zeros(m)
        cnt[1:] += ok
        cnt[:-1] += ok
        dtm = np.maximum(tm[1:] - tm[:-1], 1e-9)
        sig = H = qimp = None
        for _ in range(MAX_PASSES):
            rate = np.where(run[None, :], turb * np.maximum(Q1, 0.0) / area, 0.0)
            if self.oracle:
                # opsim's explicit Euler takes each step's start values: the rate carries the half-step lag of
                # the flow as well (the turbidity's is in ``lag_turb``)
                lq = np.log(np.maximum(Q1, 1e-12))
                dl = np.where(ok[None, :], (lq[:, 1:] - lq[:, :-1]) / dtm[None, :], 0.0)
                g = np.zeros_like(Q1)
                g[:, 1:] += dl
                g[:, :-1] += dl
                rate = rate * (1.0 - 0.5 * dts * g / np.maximum(cnt, 1.0)[None, :])
            xs = _recur(X0, keep, rate * dur[None, :])
            Xmid = np.where(run[None, :], xs[:, :-1] + rate * half[None, :], 0.0)
            if self.oracle:
                dF = rows[f"{f}.firr"][:, None] * rows[f"{f}.A1"][:, None] * xs[:, :-1] * start_f[0][None, :]
            else:
                dF = rows[f"{f}.g"][:, None] * rate * dur[None, :]
            Fcum = np.concatenate([np.zeros((S, 1)), np.cumsum(dF, axis=1)], axis=1)
            F = F0[:, None] + Fcum[:, :-1]
            if clog_key is not None:
                Fe = F0 + Fcum[:, -1]
                mm = rows[clog_key]
                s_ = np.zeros(S) if self.power else rows[f"{f}.s"]
                clog = np.maximum((mm - s_) / ((1.0 - s_) * (1.0 + Fe)), 1.0)
            if hyp.has("leak") and (c_leak is None or clog_key is not None):
                c_leak, beta = self._leak_calibrate(rows, hyp, S, clog)
            uc, mc = self._elements(rows, hyp, si, T, H_src, H_cw, fr, xv, Xmid[:, sol].ravel(),
                                    F[:, sol].ravel(), clog, c_leak, beta)
            sig, H, qimp = self._solve(uc, mc, H_src, H_cw, warm)
            warm = (H, qimp)
            Qs = sig["Q1"].reshape(S, ns)
            Qn = np.zeros((S, m))
            Qn[:, sol] = Qs
            if interp is not None:
                oth, lj, rj, w = interp
                Qn[:, oth] = (1.0 - w)[None, :] * Qs[:, lj] + w[None, :] * Qs[:, rj]
            err = float(np.max(np.abs(Qn[:, sol] - Q1[:, sol]))) / max(float(np.max(np.abs(Qs))), 1e-12)
            Q1 = Qn
            if err <= PASS_TOL:
                break
        if keep_warm and np.all(np.isfinite(H[:ns])):
            self._warm = dict(Q1=Q1[0].copy(), H=H[:ns].copy(), q=qimp[:, :ns].copy())
        self.last_state = dict(Xmid=Xmid, F=F, clog=clog, Q1=Q1, passes=_ + 1, err=err)
        # evaluation samples: the solved element of each evaluation interval
        ev = inp["eval_idx"]
        pos = np.full(m, -1)
        pos[sol] = np.arange(ns)
        pe = pos[inp["first_el"][ev]]
        if np.any(pe < 0):
            raise ValueError("an evaluation interval has no running element")
        out = {}
        u = self.uname
        rho = self.rho(T).reshape(S, ns)
        mapping = {"Q1": "Q1", "Q2": "Q2", "H_hdr": "H_po", "H_leak": "H_leak", "H_vin": "H_vin",
                   "H_vout": "H_vout", "dp": f"{f}.dp", f"{u}.n": f"{u}.n", f"{u}.P_el": f"{u}.P_el",
                   f"{u}.H_suc": f"{u}.H_suc", f"{u}.H_dis": f"{u}.H_dis"}
        for k, key in mapping.items():
            out[key] = np.asarray(sig[k]).reshape(S, ns)[:, pe]
        out[f"{u}.q"] = out["Q1"]
        out[f"{f}.q"] = out["Q1"]
        out["rho"] = rho[:, pe]
        out["x_valve"] = np.broadcast_to(inp["x"][ev][None, :], (S, ev.size))
        out[f"{self.uvname}.sensor"] = self._uv(rows, hyp, inp, S)
        return out

    def _uv(self, rows, hyp, inp, S):
        d = self.doc["uv"]
        ev = inp["eval_idx"]
        age = 1.0 - (1.0 - d["eoll"]) * inp["hours"][ev] / d["life"]
        k = np.ones(S)
        if hyp.has("uv_lamp_degraded"):
            end = 1.0 - (1.0 - d["eoll"]) * inp["hours_end"] / d["life"]
            k = (1.0 - rows["uv_lamp_degraded"] / 100.0) / end
        since = inp["since"][ev][None, :]
        rate = rows["uv.rate"][:, None]
        sleeve = np.exp(-rate * since) if self.form == "R-b" else np.maximum(1.0 - rate * since, 0.5)
        tt = (inp["uvt"][ev] / d["uvt_ref"]) ** d["sensor_cm"]
        return d["i0"] * k[:, None] * (age * tt)[None, :] * sleeve

    def predict(self, Theta, hyp):
        sig = self.simulate(Theta, hyp)
        return {tag: tag_reading(self.specs[tag], sig[self.specs[tag].signal], sig["rho"]) for tag in self.observable()}

    def penalty(self, Theta, hyp):
        Theta = np.atleast_2d(Theta)
        rows = self._rows(Theta, self.param_space(hyp))
        parts = []
        u = self.uname
        if self.oracle and self.cert is None:
            v = asbuilt_violation(self.task.plant.unit.pump, rows[f"{u}.f_q"], rows[f"{u}.f_h"], rows[f"{u}.s_h"],
                                  rows[f"{u}.f_l"], rows[f"{u}.s_l"], self.p2)
            parts.append(1e4 * v)
        if self.level_tag is not None and self.inputs is not None and not self.naive:
            b = 0.004 if self.oracle else 0.005
            s = 0.002 * np.sqrt(60.0 / self.task.hist.avg_s) if self.oracle else max(b / 2.0, 1e-3)
            z_min = self.doc["z_min_op"]
            if hyp.has("low_suction_level"):
                d = np.abs(self.inputs["level_mean"] - (z_min - rows["low_suction_level"]))
                parts.append(np.maximum(d - b, 0.0) / s)
            else:
                lv = self.inputs["H_src"][self.inputs["on"]]
                viol = max(z_min - b - 4.0 * s - (float(np.min(lv)) if lv.size else z_min), 0.0) / s
                parts.append(np.full(Theta.shape[0], viol))
        if not parts:
            return None
        return np.stack(parts, axis=1)


class OracleTrain(TrainModel):
    def __init__(self, task):
        super().__init__(task, "oracle")


class RefTrain(TrainModel):
    def __init__(self, task, variant="R-a"):
        super().__init__(task, variant)
