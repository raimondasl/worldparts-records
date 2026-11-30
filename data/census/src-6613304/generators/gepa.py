"""G-epa: the pump station simulated by EPANET 2.2 through the toolkit library bundled with WNTR.

PREREGISTRATION 6.1: "G-epa runs EPANET 2.2 through WNTR on the plant's .inp, perturbed to the truth state.
Wear curves are tabulated from G-ind's wear model at 15 or more points, never as a uniform head fraction.
Each period is a separate run." Here:

* the plant is the same engineered design as G-ind (``opsim.design``), with its realised hidden values
  (pipe roughness, minor-loss multipliers, the as-built pump); the truth .inp carries them, the fault
  encodings of sealed appendix A5.1 and the pump curves of ``generators.epaforms.tabulate``;
* every simulation step (1 min) is one steady EPANET solve at that step's reservoir heads, viscosity
  (from the water temperature), pumps running, speed settings and valve setting. EPANET does not model the
  motor: the speed setting solves the nameplate slip relation at EPANET's shaft power by a fixed point per
  step (secant-accelerated), so the hydraulics and the slip are consistent to 1e-11;
* wear that grows over an F1 record is a daily step: each day of the record runs with its own worn curve,
  d_k = d0 + (d1 - d0) k / (days - 1) on day k, so the first day carries d0 and the last day d1.

Signals follow ``opsim.station.simulate_station`` so that the sensors, the historian and the keys are the
same code for both generators. A stopped pump's discharge node is isolated by its closed pump and check
valve; its head is reported as the suction head (the casing equalises), as in G-ind.
"""

from __future__ import annotations

import ctypes
import os
import shutil
import tempfile
from dataclasses import dataclass, field, replace

import numpy as np

from opsim.core import SimResult
from opsim.epanet import Inp
from opsim.faults import level_shift, profile, sensor_faults, w_for_deficit
from opsim.hydraulics import positioner_play
from opsim.pump import AsBuilt
from opsim.water import G, density, kinematic_viscosity

from .epaforms import NU_REF, slip_speed, speed_efficiency, tabulate, tcv_setting_for_kv

# EPANET 2.2 toolkit enumerations (epanet2_enums.h)
EN_ELEVATION, EN_EMITTER, EN_HEAD, EN_DEMAND = 0, 3, 10, 9
EN_ROUGHNESS, EN_MINORLOSS, EN_INITSTATUS, EN_INITSETTING, EN_FLOW = 2, 3, 4, 5, 8
EN_SP_VISCOS = 13
EN_EMITEXPON = 3
EN_PUMP_EFFIC = 17
LPS = 1000.0


class GepaEdge(RuntimeError):
    """A running pump cycles between delivering and not at the edge of opening its check valve (EPANET closes a
    pump whose shut-off head is below the header's), so the period has no consistent speed: the draw is redrawn
    (rule ``plant``)."""


class Toolkit:
    """A minimal EPANET 2.2 project on WNTR's toolkit library (project API, one hydraulic period per solve)."""

    def __init__(self, inp_text: str):
        from wntr.epanet import toolkit

        self.lib = toolkit.ENepanet().ENlib
        self.ph = ctypes.c_uint64()
        self.dir = tempfile.mkdtemp(prefix="gepa_")
        path = os.path.join(self.dir, "truth.inp")
        with open(path, "w", encoding="ascii") as fh:
            fh.write(inp_text)
        self.lib.EN_createproject(ctypes.byref(self.ph))
        err = self.lib.EN_open(self.ph, path.encode(), os.path.join(self.dir, "r.rpt").encode(), b"")
        if err >= 100:
            raise RuntimeError(f"EPANET open error {err}: {self._report()}")
        err = self.lib.EN_openH(self.ph)
        if err >= 100:
            raise RuntimeError(f"EPANET openH error {err}")
        self._t = ctypes.c_long()
        self._v = ctypes.c_double()

    def _report(self):
        p = os.path.join(self.dir, "r.rpt")
        return open(p, encoding="latin-1").read()[-2000:] if os.path.exists(p) else ""

    def _index(self, fn, name):
        i = ctypes.c_int()
        if fn(self.ph, name.encode(), ctypes.byref(i)):
            raise KeyError(name)
        return i.value

    def node(self, name):
        return self._index(self.lib.EN_getnodeindex, name)

    def link(self, name):
        return self._index(self.lib.EN_getlinkindex, name)

    def curve(self, name):
        return self._index(self.lib.EN_getcurveindex, name)

    def set_link(self, i, code, v):
        err = self.lib.EN_setlinkvalue(self.ph, i, code, ctypes.c_double(float(v)))
        if err >= 100:
            raise RuntimeError(f"EPANET setlinkvalue error {err}")

    def set_node(self, i, code, v):
        err = self.lib.EN_setnodevalue(self.ph, i, code, ctypes.c_double(float(v)))
        if err >= 100:
            raise RuntimeError(f"EPANET setnodevalue error {err}")

    def set_option(self, code, v):
        err = self.lib.EN_setoption(self.ph, code, ctypes.c_double(float(v)))
        if err >= 100:
            raise RuntimeError(f"EPANET setoption error {err}")

    def set_curve(self, i, xs, ys):
        n = len(xs)
        X = (ctypes.c_double * n)(*map(float, xs))
        Y = (ctypes.c_double * n)(*map(float, ys))
        err = self.lib.EN_setcurve(self.ph, i, X, Y, n)
        if err >= 100:
            raise RuntimeError(f"EPANET setcurve error {err}")

    def solve(self):
        e1 = self.lib.EN_initH(self.ph, 0)
        e2 = self.lib.EN_runH(self.ph, ctypes.byref(self._t))
        err = max(e1, e2)
        if err >= 100:
            raise RuntimeError(f"EPANET hydraulic error {err}")
        return err

    def node_value(self, i, code):
        self.lib.EN_getnodevalue(self.ph, i, code, ctypes.byref(self._v))
        return self._v.value

    def link_value(self, i, code):
        self.lib.EN_getlinkvalue(self.ph, i, code, ctypes.byref(self._v))
        return self._v.value

    def close(self):
        try:
            self.lib.EN_closeH(self.ph)
            self.lib.EN_close(self.ph)
            self.lib.EN_deleteproject(self.ph)
        finally:
            shutil.rmtree(self.dir, ignore_errors=True)


# --------------------------------------------------------------------------------------- condition


@dataclass
class GepaCondition:
    """The G-epa truth state of a station (sealed appendix A5.1, G-epa encodings)."""

    units: list  # per unit: dict(w_days (per-day array) | w, k_slow, trim, k_block, k_cvl)
    valve_k: float = 1.0
    scaling: float = 0.0
    c_leak: float = 0.0  # emitter coefficient, m3/s per m^beta
    beta: float = 0.75
    dz_src: object = 0.0  # per-step array or scalar
    wear_days: dict = field(default_factory=dict)  # unit name -> per-day wear-ring leakage fraction (F1)


def unit_blocks(unit, m):
    """EPANET minor-loss coefficient of a blocked strainer whose extra loss at the catalogue BEP flow is m
    (m head): C_ML K Q_bep^2 / D^4 = m."""
    from .epaforms import C_ML

    return m * unit.suction.diameter ** 4 / (C_ML * unit.pump.q_s ** 2)


def gepa_condition(st, faults, drv, ref_drv, f1=None, tables=None):
    """Truth condition from a fault list (station), with the flow faults (leak, check_valve_passing)
    calibrated at the reference operating point by G-epa itself. ``f1``: {"target", "d0", "d1"} wear growing
    over the record in daily steps."""
    t = np.asarray(drv.t, float)
    units = [dict(w=0.0, k_slow=1.0, trim=1.0, k_block=0.0, k_cvl=0.0) for _ in st.units]
    names = [u.name for u in st.units]
    cond = GepaCondition(units=units, dz_src=np.zeros(t.size))
    pending = []
    for f in faults:
        if f.name in ("none", "pressure_sensor_fault", "flow_sensor_fault"):
            continue
        if f.t_start is not None or f.ramp_s:
            raise ValueError("G-epa F3 plant faults are present all record")
        if f.name in ("worn_pump", "pump_running_slow", "wrong_impeller_or_trim", "blocked_suction_strainer"):
            i = names.index(f.target)
            u = st.units[i]
            if f.name == "worn_pump":
                units[i]["w"] = float(w_for_deficit(u.pump, f.magnitude))
            elif f.name == "pump_running_slow":
                if u.drive is None:
                    raise ValueError("pump_running_slow needs a VFD unit")
                units[i]["k_slow"] = 1.0 - f.magnitude / 100.0
            elif f.name == "wrong_impeller_or_trim":
                units[i]["trim"] = 1.0 - f.magnitude / 100.0
            else:
                units[i]["k_block"] = unit_blocks(u, f.magnitude)
        elif f.name == "low_suction_level":
            cond.dz_src = cond.dz_src + level_shift(f, t, drv.z_src, st.z_min_op)
        elif f.name == "throttled_valve":
            cond.valve_k *= 1.0 - f.magnitude / 100.0
        elif f.name == "pipe_scaling":
            cond.scaling = max(cond.scaling, float(f.magnitude))
        elif f.name in ("leak", "check_valve_passing"):
            pending.append(f)
        else:
            raise KeyError(f"{f.name} is not hosted by the G-epa station")
    if f1 is not None:
        i = names.index(f1["target"])
        days = int(round((t[-1] + (t[1] - t[0]) - t[0]) / 86400.0))
        d = f1["d0"] + (f1["d1"] - f1["d0"]) * np.arange(days) / max(days - 1, 1)
        cond.wear_days[f1["target"]] = np.asarray(w_for_deficit(st.units[i].pump, d), float).reshape(-1)
    for f in pending:
        cond = _calibrate(st, cond, f, ref_drv)
    return cond, sensor_faults(faults, float(t[-1]))


def _calibrate(st, cond, f, ref_drv, tol=1e-9):
    """Ratio iteration c <- c m / m(c) at the reference point (A5.1), with G-epa's own solve, to a relative
    1e-9 in the magnitude (EPANET's own solution carries about 1e-10 relative in small flows)."""
    names = [u.name for u in st.units]
    ref_on = np.asarray(ref_drv.on, bool).reshape(len(st.units), -1)[:, 0]
    duty = [j for j in range(len(st.units)) if ref_on[j]]
    if f.name == "leak":
        beta = 0.75 if f.beta is None else float(f.beta)
        c = 1e-3 * st.main1.area

        def meas(c):
            s = simulate_gepa(st, ref_drv, replace(cond, c_leak=c, beta=beta, dz_src=0.0))
            return 100.0 * float(s["Q_leak"][0]) / float(s["Q1"][0])
    else:
        i = names.index(f.target)
        if i in duty:
            raise ValueError("check_valve_passing: the passing unit must be on standby at the reference point")
        from .epaforms import C_ML

        d = st.units[i].discharge.diameter
        c = 1e-3 * st.units[i].discharge.area  # conductance C_cv, m3/s per sqrt(m)

        def meas(c):
            units = [dict(u) for u in cond.units]
            units[i]["k_cvl"] = d**4 / (C_ML * c * c)
            s = simulate_gepa(st, ref_drv, replace(cond, units=units, dz_src=0.0))
            back = -float(s[f"{names[i]}.q"][0])
            return 100.0 * back / sum(float(s[f"{names[j]}.q"][0]) for j in duty)
    for _ in range(80):
        m = meas(c)
        if not m > 0:
            raise ValueError(f"{f.name}: no flow at the reference point")
        cn = c * f.magnitude / m
        if abs(m - f.magnitude) <= tol * f.magnitude:
            c = cn
            break
        c = cn
    else:
        raise ValueError(f"{f.name}: calibration did not converge")
    if f.name == "leak":
        return replace(cond, c_leak=c, beta=beta)
    units = [dict(u) for u in cond.units]
    units[i]["k_cvl"] = d**4 / (C_ML * c * c)
    return replace(cond, units=units)


# ------------------------------------------------------------------------------------------ network


def curve_tables(unit, w, trim, ab=None):
    """HEAD and EFFICIENCY tables (61 points, one column per wear value) of a unit's pump as built."""
    ab = unit.pump.asbuilt if ab is None else ab
    cat = unit.pump.with_asbuilt(AsBuilt())
    abd = dict(f_q=ab.f_q, f_h=ab.f_h, s_h=ab.s_h, f_l=ab.f_l, s_l=ab.s_l)
    w = np.atleast_1d(np.asarray(w, float))
    return tabulate(cat, abd, w, np.full(w.size, float(trim)))


def truth_inp(st, cond: GepaCondition, H_src0, H_res0, T0, x0, tables, title="plant") -> str:
    """The truth .inp (SI, LPS) of the station at a starting state (the per-period values are set through
    the toolkit)."""
    from .epaforms import C_ML

    inp = Inp()
    inp.title = title
    inp.viscosity = float(kinematic_viscosity(T0)) / NU_REF
    inp.emitter_exponent = float(cond.beta)
    low = min(H_src0, H_res0) - 50.0
    inp.reservoir("SUMP", H_src0)
    inp.reservoir("RES", H_res0)
    for j in ("HDR", "VIN", "VOUT"):
        inp.junction(j, low)
    inp.junction("LEAK", st.z_leak)
    energy = []
    for i, u in enumerate(st.units):
        uc = cond.units[i]
        S, D = f"S{i + 1}", f"D{i + 1}"
        inp.junction(S, low)
        inp.junction(D, low)
        ks = u.suction.k_minor * u.suction.u_minor + u.k_strainer * u.u_strainer + uc["k_block"]
        inp.pipe(f"LS{i + 1}", "SUMP", S, u.suction.length, u.suction.diameter, u.suction.roughness, ks)
        kd = u.discharge.k_minor * u.discharge.u_minor + (u.k_check * u.u_check if u.has_check else 0.0)
        inp.pipe(f"LD{i + 1}", D, "HDR", u.discharge.length, u.discharge.diameter, u.discharge.roughness, kd,
                 "CV" if u.has_check else "Open")
        Q, H, E = tables[i]
        inp.curve(f"C{i + 1}", Q[:, 0] * LPS, H[:, 0])
        inp.curve(f"E{i + 1}", Q[:, 0] * LPS, 100.0 * E[:, 0])
        inp.pump(f"PU{i + 1}", S, D, f"C{i + 1}", 1.0)
        energy.append(f" Pump\tPU{i + 1}\tEfficiency\tE{i + 1}")
        if uc["k_cvl"] > 0:  # a passing standby check valve: the A5.1 encoding, an extra CV pipe
            inp.pipe(f"CVL{i + 1}", "HDR", "SUMP", 0.001, u.discharge.diameter, 1e-6, uc["k_cvl"], "CV")
    del C_ML
    scal = float(cond.scaling)
    rough_main = max(st.main1.roughness, scal * (st.main1.roughness_stated or st.main1.roughness))
    inp.pipe("M1", "HDR", "LEAK", st.main1.length, st.main1.diameter, rough_main,
             st.main1.k_minor * st.main1.u_minor)
    rough2 = max(st.main2.roughness, scal * (st.main2.roughness_stated or st.main2.roughness))
    inp.pipe("M2", "LEAK", "VIN", st.main2.length, st.main2.diameter, rough2, st.main2.k_minor * st.main2.u_minor)
    if cond.c_leak > 0:
        inp.emitters.append(f" LEAK\t{cond.c_leak * LPS:.15g}")
    kv = float(st.valve.kv(x0)) * cond.valve_k
    inp.valve("V1", "VIN", "VOUT", st.main1.diameter, "TCV", float(tcv_setting_for_kv(max(kv, 1e-6),
                                                                                     st.main1.diameter)))
    inp.pipe("OUT", "VOUT", "RES", st.outlet.length, st.outlet.diameter, st.outlet.roughness,
             st.outlet.k_minor * st.outlet.u_minor)
    text = inp.text()
    return text.replace("[REPORT]", "[ENERGY]\n" + "\n".join(energy) + "\n\n[REPORT]")


class GepaNet:
    """An open toolkit project of the truth station with per-period setters."""

    def __init__(self, st, cond: GepaCondition, H_src0, H_res0, T0, x0, tables):
        self.st = st
        self.cond = cond
        self.tables = tables
        self.text = truth_inp(st, cond, H_src0, H_res0, T0, x0, tables)
        e = Toolkit(self.text)
        self.e = e
        self.ix = dict(SUMP=e.node("SUMP"), RES=e.node("RES"), HDR=e.node("HDR"), LEAK=e.node("LEAK"),
                       VIN=e.node("VIN"), VOUT=e.node("VOUT"), M1=e.link("M1"), M2=e.link("M2"),
                       V1=e.link("V1"), OUT=e.link("OUT"))
        self.ux = [dict(S=e.node(f"S{i + 1}"), D=e.node(f"D{i + 1}"), PU=e.link(f"PU{i + 1}"),
                        LD=e.link(f"LD{i + 1}"), C=e.curve(f"C{i + 1}"),
                        CVL=e.link(f"CVL{i + 1}") if cond.units[i]["k_cvl"] > 0 else None)
                   for i in range(len(st.units))]
        self.col = [0] * len(st.units)
        self.edge_periods = 0

    def close(self):
        self.e.close()

    def set_curve_column(self, i, j):
        if self.col[i] == j:
            return
        Q, H, _ = self.tables[i]
        self.e.set_curve(self.ux[i]["C"], Q[:, j] * LPS, H[:, j])
        self.col[i] = j

    def solve_period(self, H_src, H_res, T, on, f, x, n_warm):
        """One period: returns (outputs dict, speeds). ``n_warm``: per-unit speed guesses (rpm)."""
        e, st, cond = self.e, self.st, self.cond
        e.set_node(self.ix["SUMP"], EN_ELEVATION, H_src)
        e.set_node(self.ix["RES"], EN_ELEVATION, H_res)
        e.set_option(EN_SP_VISCOS, float(kinematic_viscosity(T)) / NU_REF)
        kv = float(st.valve.kv(x)) * cond.valve_k
        if kv <= 1e-9:
            e.set_link(self.ix["V1"], EN_INITSTATUS, 0)
        else:
            e.set_link(self.ix["V1"], EN_INITSETTING, float(tcv_setting_for_kv(kv, st.main1.diameter)))
        rho = float(density(T))
        nu_ = len(st.units)
        n = np.array(n_warm, float)
        run = [i for i in range(nu_) if on[i]]
        for i in range(nu_):
            if on[i]:
                e.set_link(self.ux[i]["PU"], EN_INITSTATUS, 1)
            else:
                e.set_link(self.ux[i]["PU"], EN_INITSTATUS, 0)
        # speed fixed point n = T(n) (the slip at EPANET's shaft power): secant steps, falling back to the plain
        # map (a contraction: slip is a few % of speed) whenever a secant step does not shrink the residual
        n_prev = phi_prev = None
        best = np.inf
        for it in range(100):
            for i in run:
                e.set_link(self.ux[i]["PU"], EN_INITSETTING, n[i] / st.units[i].pump.n_ref)
            e.solve()
            T_n = n.copy()
            P = np.zeros(nu_)
            for i in run:
                u = st.units[i]
                q = e.link_value(self.ux[i]["PU"], EN_FLOW) / LPS
                H = e.node_value(self.ux[i]["D"], EN_HEAD) - e.node_value(self.ux[i]["S"], EN_HEAD)
                s = n[i] / u.pump.n_ref
                P[i] = self.shaft_power(i, q, H, s, rho)
                m = u.motor
                T_n[i] = slip_speed(cond.units[i]["k_slow"], float(m.n_sync(f[i])), m.slip_rpm_fl, m.n_fl,
                                    m.p_rated, P[i])
            phi = n - T_n
            res = float(np.max(np.abs(phi[run]))) if run else 0.0
            if res <= 1e-11 * max(float(np.max(n[run])), 1.0) if run else True:
                break
            if n_prev is None or res >= best or it > 60:
                n_new = T_n
            else:
                with np.errstate(divide="ignore", invalid="ignore"):
                    den = phi - phi_prev
                    sec = n - phi * (n - n_prev) / den
                n_new = np.where(np.isfinite(sec) & (np.abs(den) > 0), sec, T_n)
            best = min(best, res)
            n_prev, phi_prev = n.copy(), phi.copy()
            n = n_new
        else:
            # a pump exactly at the edge of opening its check valve cycles between delivering (full-load slip)
            # and not (no-load speed), because EPANET closes a pump whose shut-off head is below the header's;
            # such a period is kept with a residual of at most 1e-3 of the speed and counted, otherwise fail
            if res > 1e-3 * max(float(np.max(n[run])), 1.0):
                raise GepaEdge(f"G-epa: a pump at the edge of delivery, speed fixed point residual {res:.3g} rpm")
            self.edge_periods += 1
        return self._outputs(on, n, P, H_src, rho), n

    def shaft_power(self, i, q, H, s, rho):
        Q, _, E = self.tables[i]
        j = self.col[i]
        x = q / s
        e = float(np.interp(x, Q[:, j], E[:, j]))  # held constant beyond the ends (EPANET interp)
        es = float(speed_efficiency(e, s))
        return rho * G * q * H / es if q > 0 else 0.0

    def _outputs(self, on, n, P, H_src, rho):
        e = self.e
        out = dict(H_hdr=e.node_value(self.ix["HDR"], EN_HEAD), H_leak=e.node_value(self.ix["LEAK"], EN_HEAD),
                   H_vin=e.node_value(self.ix["VIN"], EN_HEAD), H_vout=e.node_value(self.ix["VOUT"], EN_HEAD),
                   Q1=e.link_value(self.ix["M1"], EN_FLOW) / LPS, Q2=e.link_value(self.ix["M2"], EN_FLOW) / LPS)
        out["Q_leak"] = out["Q1"] - out["Q2"]
        for i in range(len(self.st.units)):
            hs = e.node_value(self.ux[i]["S"], EN_HEAD)
            hd = e.node_value(self.ux[i]["D"], EN_HEAD)
            if on[i]:
                q = e.link_value(self.ux[i]["PU"], EN_FLOW) / LPS
                out[f"{i}.H"] = hd - hs
            else:
                cvl = self.ux[i]["CVL"]
                q = -e.link_value(cvl, EN_FLOW) / LPS if cvl is not None else 0.0
                hs = hd = H_src
                out[f"{i}.H"] = 0.0
            out[f"{i}.q"] = q
            out[f"{i}.H_suc"] = hs
            out[f"{i}.H_dis"] = hd
            out[f"{i}.n"] = n[i] if on[i] else 0.0
            out[f"{i}.P"] = P[i] if on[i] else 0.0
        return out


def simulate_gepa(st, drv, cond: GepaCondition, ab_override=None, progress=None) -> SimResult:
    """G-epa truth simulation of a station over the drivers' grid (one EPANET solve per step, speed fixed
    point per step). ``ab_override``: {unit: AsBuilt} (the F1 counterfactual new pump). Signals as
    ``opsim.station.simulate_station``."""
    t = np.asarray(drv.t, float)
    N = t.size
    nu_ = len(st.units)
    T = np.broadcast_to(np.asarray(drv.t_c, float), (N,))
    H_src = np.broadcast_to(np.asarray(drv.z_src, float), (N,)) + np.broadcast_to(np.asarray(cond.dz_src, float),
                                                                                (N,))
    H_res = np.broadcast_to(np.asarray(drv.z_res, float), (N,))
    on = np.asarray(drv.on, bool).reshape(nu_, N)
    fr = np.asarray(drv.f, float).reshape(nu_, N)
    if np.any(on & ~(fr > 0)):
        raise ValueError("a running pump has a non-positive supply frequency")
    y = positioner_play(np.broadcast_to(np.asarray(drv.u_valve, float), (N,)).copy(), st.valve.deadband)
    tables = []
    day = np.floor((t - t[0]) / 86400.0).astype(int)
    for i, u in enumerate(st.units):
        ab = (ab_override or {}).get(u.name)
        uc = cond.units[i]
        wd = cond.wear_days.get(u.name)
        if wd is not None and ab_override is not None and u.name in ab_override:
            wd = np.zeros_like(wd)
        w = wd if wd is not None else np.array([uc["w"]])
        tables.append(curve_tables(u, w, uc["trim"], ab))
    net = GepaNet(st, cond, float(H_src[0]), float(H_res[0]), float(T[0]), float(y[0]), tables)
    try:
        sig = {k: np.zeros(N) for k in ("H_hdr", "H_leak", "H_vin", "H_vout", "Q1", "Q2", "Q_leak")}
        per = {k: np.zeros((nu_, N)) for k in ("q", "H", "H_suc", "H_dis", "n", "P")}
        n_warm = np.array([float(u.motor.n_fl) for u in st.units])
        for k in range(N):
            for i, u in enumerate(st.units):
                if u.name in cond.wear_days:
                    net.set_curve_column(i, min(int(day[k]), tables[i][0].shape[1] - 1))
            if not np.any(on[:, k]) and st.valve.kv(y[k]) <= 1e-9:
                raise ValueError("G-epa: no pump running with the valve shut (isolated pocket) is not simulated")
            out, n_now = net.solve_period(float(H_src[k]), float(H_res[k]), float(T[k]), on[:, k], fr[:, k],
                                          float(y[k]), n_warm)
            n_warm = np.where(on[:, k], n_now, n_warm)
            for key in sig:
                sig[key][k] = out[key]
            for i in range(nu_):
                for key in per:
                    per[key][i, k] = out[f"{i}.{key}"]
            if progress is not None and k % 10000 == 0:
                progress(k, N)
    finally:
        net.close()
    rho = density(T)
    res = dict(T=np.asarray(T, float).copy(), rho=rho, H_src=np.asarray(H_src, float).copy(),
               H_res=np.asarray(H_res, float).copy(), x_valve=y, x_cmd=np.broadcast_to(
                   np.asarray(drv.u_valve, float), (N,)).copy(), Q_store=np.zeros(N), **sig)
    for i, u in enumerate(st.units):
        r = on[i]
        P = np.where(r, per["P"][i], 0.0)
        load, em, ed, P_el = u.electrical(P, r)
        pre = f"{u.name}."
        res.update({pre + "on": r.astype(float), pre + "f": np.where(r, fr[i], 0.0), pre + "n": per["n"][i],
                    pre + "q": per["q"][i], pre + "q_imp": np.where(r, per["q"][i], 0.0), pre + "H": per["H"][i],
                    pre + "H_suc": per["H_suc"][i], pre + "H_dis": per["H_dis"][i], pre + "P_shaft": P,
                    pre + "P_el": P_el, pre + "load": load, pre + "eta_m": em, pre + "eta_d": ed,
                    pre + "npsha": np.full(N, np.nan), pre + "npsh3": np.full(N, np.nan), pre + "cav": np.zeros(N)})
    return SimResult(t=t.copy(), signals=res, info=dict(archetype="station", generator="G-epa",
                                                        edge_periods=int(net.edge_periods)))


def reference_signals(st, cond, ref_drv):
    """G-epa at the one-step reference operating point."""
    return simulate_gepa(st, ref_drv, replace(cond, dz_src=0.0))


def nominal_inp(st, info, title="Pump station") -> str:
    """plant.inp as agents receive it: the plant as documented (stated roughness and minor losses, the
    catalogue HEAD curve at catalogue speed, the valve as a TCV at its nominal position), at the reference
    levels. The title says nothing about how the truth was generated."""
    from opsim.epanet import station_inp
    from opsim.station import StationDrivers, simulate_station

    nu = len(st.units)
    on = np.array([[i in st.duty] for i in range(nu)])
    ref = StationDrivers(t=np.zeros(1), t_c=np.full(1, 15.0), z_src=np.full(1, 0.5 * (info["z_min"] + info["z_max"])),
                         z_res=np.full(1, info["z_res"]), on=on, f=np.full((nu, 1), 50.0),
                         u_valve=np.full(1, info["x_nom"]))
    res = simulate_station(st, ref)
    inp = station_inp(st, None, res, 0, mode="nominal")
    inp.title = title
    return inp.text()


__all__ = ["GepaCondition", "gepa_condition", "simulate_gepa", "truth_inp", "nominal_inp", "curve_tables",
           "Toolkit", "unit_blocks", "profile"]
