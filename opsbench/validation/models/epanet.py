"""R2: the EPANET reference estimator (PREREGISTRATION 6.5), running EPANET 2.2 through the WNTR-bundled
toolkit library on the supplied nominal ``plant.inp``.

The network is the one agents receive (``opsim.epanet.station_inp(..., mode="nominal")``: stated
roughness and minor losses, the catalogue HEAD curves, the valve as a TCV), extended by R2 with an
emitter at the documented leak junction and a check-valve pipe from the header to the sump for each pump
(closed unless ``check_valve_passing`` is hypothesised). Each steady bin is one EPANET hydraulic solve at
the bin's mean inputs (reservoir heads, pumps running, speed, valve setting, viscosity).

R2's own forms and nuisance: EPANET's (Darcy-Weisbach with EPANET's friction, the multi-point HEAD curve as
EPANET interpolates it); the as-built pump as scales of the curve (flow and head, grade-2B bounds) and a
tilt of the head curve about the catalogue BEP, a scale and a tilt on the catalogue shaft power (as
``refstation._ab_bounds``), the power scaled by the water density; minor-loss multipliers of the pump
branches and the main, and a roughness factor of the main in [1/3, 3]; speed from the nameplate slip (linear
in the catalogue shaft power at the solved flow, one fixed-point pass per evaluation); viscosity from the
measured temperature (EPANET's relative viscosity option). Faults: wear a uniform head deficit of the curve;
slow and trim a speed factor; reverse and air entrainment curve scales (textbook values, as R-a); strainer a
suction minor loss; low level the sump head; throttling the TCV setting; a passing check valve the check
pipe's minor loss (the orifice law in EPANET's quadratic form) and a leak the emitter coefficient (EPANET's
exponent 0.5), both calibrated at the reference point; scaling the main's roughness.
"""

from __future__ import annotations

import ctypes
import os
import tempfile

import numpy as np

from ..doc import document_station
from ..engine import Param, ParamSpace
from .base import ForwardModel, station_inputs, tag_reading
from .refstation import AIR_H, AIR_P, REV, RefPumpCurve, RefValve, ref_density, ref_viscosity

G = 9.80665
# EPANET 2.2 enumerations (epanet2_enums.h)
EN_ELEVATION, EN_EMITTER, EN_HEAD = 0, 3, 10
EN_ROUGHNESS, EN_MINORLOSS, EN_INITSTATUS, EN_INITSETTING, EN_FLOW = 2, 3, 4, 5, 8
EN_SP_VISCOS = 13
NU_EPA_REF = 1.1e-5 * 0.3048**2  # EPANET's reference kinematic viscosity (VISCOSITY 1.0), m2/s


class Epa:
    """A minimal EPANET 2.2 project on the toolkit library (project API)."""

    def __init__(self, inp_text, directory=None):
        from wntr.epanet import toolkit

        self.lib = toolkit.ENepanet().ENlib
        self.ph = ctypes.c_uint64()
        self.dir = directory or tempfile.mkdtemp(prefix="r2_")
        path = os.path.join(self.dir, "plant.inp")
        if directory is None or not os.path.exists(path):
            with open(path, "w", encoding="ascii") as fh:
                fh.write(inp_text)
        self.lib.EN_createproject(ctypes.byref(self.ph))
        err = self.lib.EN_open(self.ph, path.encode(), os.path.join(self.dir, "r.rpt").encode(), b"")
        if err >= 100:
            raise RuntimeError(f"EPANET open error {err}")
        err = self.lib.EN_openH(self.ph)
        if err >= 100:
            raise RuntimeError(f"EPANET openH error {err}")
        self._t = ctypes.c_long()
        self._v = ctypes.c_double()
        # the hot calls, bound once, and one reused reference for the values read back (ctypes argument types
        # would slow the calls down: measured 1.1 us per set and 0.8 us per read without them, 1.4-1.5 us with)
        lib = self.lib
        self._setlink = lib.EN_setlinkvalue
        self._setnode = lib.EN_setnodevalue
        self._setopt = lib.EN_setoption
        self._getnode = lib.EN_getnodevalue
        self._getlink = lib.EN_getlinkvalue
        self._inith = lib.EN_initH
        self._runh = lib.EN_runH
        self._vref = ctypes.byref(self._v)
        self._tref = ctypes.byref(self._t)

    def node(self, name):
        i = ctypes.c_int()
        err = self.lib.EN_getnodeindex(self.ph, name.encode(), ctypes.byref(i))
        if err:
            raise KeyError(name)
        return i.value

    def link(self, name):
        i = ctypes.c_int()
        err = self.lib.EN_getlinkindex(self.ph, name.encode(), ctypes.byref(i))
        if err:
            raise KeyError(name)
        return i.value

    def curve(self, name):
        i = ctypes.c_int()
        err = self.lib.EN_getcurveindex(self.ph, name.encode(), ctypes.byref(i))
        if err:
            raise KeyError(name)
        return i.value

    def set_link(self, i, code, v):
        self._setlink(self.ph, i, code, ctypes.c_double(float(v)))

    def set_node(self, i, code, v):
        self._setnode(self.ph, i, code, ctypes.c_double(float(v)))

    def set_option(self, code, v):
        self._setopt(self.ph, code, ctypes.c_double(float(v)))

    def set_curve(self, i, xs, ys):
        """The curve's points, passed as pointers to contiguous float64 arrays (the same doubles; building two
        ctypes arrays point by point cost a fifth of a set)."""
        X = np.ascontiguousarray(xs, dtype=np.float64)
        Y = np.ascontiguousarray(ys, dtype=np.float64)
        dp = ctypes.POINTER(ctypes.c_double)
        err = self.lib.EN_setcurve(self.ph, i, X.ctypes.data_as(dp), Y.ctypes.data_as(dp), int(X.size))
        if err >= 100:  # e.g. 230, x values not increasing: a curve this parameter set makes invalid
            from ..spec import EstimatorFailure

            raise EstimatorFailure(f"EPANET setcurve error {err}")

    def solve(self):
        e1 = self._inith(self.ph, 0)
        e2 = self._runh(self.ph, self._tref)
        return max(e1, e2)

    def node_value(self, i, code):
        self._getnode(self.ph, i, code, self._vref)
        return self._v.value

    def link_value(self, i, code):
        self._getlink(self.ph, i, code, self._vref)
        return self._v.value

    def close(self):
        try:
            self.lib.EN_closeH(self.ph)
            self.lib.EN_close(self.ph)
            self.lib.EN_deleteproject(self.ph)
        except Exception:  # pragma: no cover
            pass


def nominal_inp_text(task):
    """plant.inp as agents receive it (nominal mode at the reference point)."""
    from opsim.epanet import station_inp
    from opsim.station import simulate_station

    st = task.plant
    res = simulate_station(st, task.ref_drivers)
    return station_inp(st, None, res, 0, mode="nominal").text()


def _extend(text, n_units, suction_diam):
    """R2's additions: an emitter at the leak junction and a closed check-valve pipe per pump."""
    lines = text.splitlines()
    out = []
    for ln in lines:
        out.append(ln)
        if ln.strip() == "[EMITTERS]":
            out.append(" LEAK\t0")
        if ln.strip() == "[PIPES]":
            for i in range(n_units):
                out.append(f" CVL{i + 1}\tHDR\tSUMP\t0.001\t{suction_diam[i] * 1000:.6g}\t0.001\t1e12\tCV")
    return "\n".join(out)


class EpanetStation(ForwardModel):
    """R2 (``oracle=False``). The G-epa oracle (``oracle=True``) needs the G-epa generator's encoding and
    priors, which the generator stage has not fixed yet: it raises until then."""

    sensor_mode = "reference"

    def __init__(self, task, oracle=False):
        super().__init__(task)
        if oracle:
            raise NotImplementedError("the G-epa oracle follows the G-epa generator's encoding (A6.8 open item)")
        self.doc = document_station(task)
        self.names = [u["name"] for u in self.doc["units"]]
        self.curves = [RefPumpCurve(u["catalogue"], "pchip") for u in self.doc["units"]]
        self.valve = RefValve(self.doc["valve"], "R-a")  # the datasheet table, log-linear (equal percentage)
        self.input_signals = {"T", "H_src", "H_res"}
        self.level_tag = next((s for s in task.sensors if s.signal == "H_src"), None)
        self.res_tag = next((s for s in task.sensors if s.signal == "H_res"), None)
        self.temp_tag = next((s for s in task.sensors if s.signal == "T"), None)
        self.text = _extend(nominal_inp_text(task), len(self.names),
                            [u["suction"]["diameter"] for u in self.doc["units"]])
        self.epa = None
        self.f1 = None
        self.newpump = None
        self._n_cache = None
        # a works-test certificate fixes the as-built pump (fitted to R2's own curve form, as R-b's)
        from .refstation import _ab_bounds, fit_certificate

        self.cert = {}
        for cv, ud in zip(self.curves, self.doc["units"], strict=True):
            pts = self.doc.get("certificate", {}).get(ud["name"])
            if pts is not None:
                self.cert[ud["name"]] = fit_certificate(cv, pts, _ab_bounds(ud))

    # ------------------------------------------------------------------------------------ setup
    def _open(self):
        if self.epa is not None:
            return
        e = Epa(self.text, getattr(self, "_epa_dir", None))
        self._epa_dir = e.dir  # one written plant.inp per model, reopened for every realisation
        self.epa = e
        nu = len(self.names)
        self.ix = dict(SUMP=e.node("SUMP"), RES=e.node("RES"), HDR=e.node("HDR"), LEAK=e.node("LEAK"),
                       VIN=e.node("VIN"), VOUT=e.node("VOUT"), M1=e.link("M1"), M2=e.link("M2"), OUT=e.link("OUT"),
                       V1=e.link("V1"))
        self.ux = []
        for i in range(nu):
            self.ux.append(dict(S=e.node(f"S{i + 1}"), D=e.node(f"D{i + 1}"), PU=e.link(f"PU{i + 1}"),
                                LS=e.link(f"LS{i + 1}"), LD=e.link(f"LD{i + 1}"), CVL=e.link(f"CVL{i + 1}"),
                                C=e.curve(f"C{i + 1}")))
        self.base_minor = {k: self._minor(k) for k in ("M1", "M2", "OUT")}
        for i, u in enumerate(self.doc["units"]):
            self.base_minor[f"LS{i + 1}"] = u["suction"]["k_minor"] + u["k_strainer"]
            self.base_minor[f"LD{i + 1}"] = u["discharge"]["k_minor"] + u["k_check"]
        self.rough_main = self.doc["main1"]["roughness"] * 1000.0  # mm
        area = 0.25 * np.pi * self.doc["main1"]["diameter"] ** 2
        d = self.doc["main1"]["diameter"]
        # the TCV loss coefficient for a Kv: h = C_KV (3600 Q / Kv)^2 = K v^2 / (2 g_EPA) -> K
        from opsim.epanet import G_EPA

        self.kv_to_k = 1.0e5 / (1000.0 * G) * 3600.0**2 * 2.0 * G_EPA * area**2
        del d

    def _minor(self, key):
        doc = self.doc
        return {"M1": doc["main1"]["k_minor"], "M2": doc["main2"]["k_minor"], "OUT": doc["outlet"]["k_minor"]}[key]

    def supports(self, signal):
        base = signal.split(".")[-1]
        if "." in signal:
            return base in ("q", "H_suc", "H_dis", "P_el", "n")
        return signal in ("Q1", "Q2", "H_hdr", "H_leak", "H_vin", "x_valve")

    def make_inputs(self, samples, log, idx, t_int):
        return station_inputs(self, samples, log, idx, t_int, self.doc["stated"])

    def set_inputs(self, samples, log, eval_idx, t_int):
        """Inputs of one realisation (or the Asimov data). The EPANET project is reopened from plant.inp, so that
        every realisation starts from the same toolkit state: a reservoir's elevation is set by an increment
        (EPANET 2.2 adds the difference to its head), whose rounding otherwise carries the history of every
        earlier solve in the process into the next (results differing in the last bits between processes)."""
        self.inputs, self.eval_valid = self.make_inputs(samples, log, eval_idx, t_int)
        self._n_cache = None
        if self.epa is not None:
            self.epa.close()
            self.epa = None

    # ------------------------------------------------------------------------------ parameters
    def param_space(self, hyp):
        ps = []
        for u, ud in zip(self.names, self.doc["units"], strict=True):
            small = ud["motor"]["p_rated"] <= 11e3
            tq, th = (0.10, 0.08) if small else (0.08, 0.05)
            if u not in self.cert:
                ps += [Param(f"{u}.fQ", 1 - tq, 1 + tq, 1.0, tq / 2), Param(f"{u}.fH", 1 - th, 1 + th, 1.0, th / 2),
                       Param(f"{u}.fP", 0.95, 1.08, 1.0, 0.03), Param(f"{u}.tH", -th, th, 0.0, th / 2),
                       Param(f"{u}.tP", -0.10, 0.10, 0.0, 0.05)]
            ps += [Param(f"{u}.ms", 0.7, 1.3, 1.0, 0.15), Param(f"{u}.md", 0.7, 1.3, 1.0, 0.15)]
        a, b = np.log(1 / 3), np.log(3)
        ps += [Param("main.lnr", a, b, 0.0, (b - a) / 4), Param("main.um", 0.8, 1.2, 1.0, 0.1)]
        if self.f1 is not None:
            nm = self.f1["target"]
            ps += [Param(f"{nm}.d0", 0.0, 30.0, 5.0, 5.0, "fault"), Param(f"{nm}.d1", 0.0, 30.0, 5.0, 5.0, "fault")]
        for name, tgt in hyp.faults:
            if name in ("pressure_sensor_fault", "flow_sensor_fault", "reverse_rotation"):
                continue
            key = f"{name}@{tgt}" if tgt else name
            lo, hi = self.magnitude_bounds(name)
            ps.append(Param(key, lo, hi, np.sqrt(lo * hi) if lo > 0 else 0.5 * (lo + hi), (hi - lo) / 4, "fault"))
        return ParamSpace(ps)

    # -------------------------------------------------------------------------------- solving
    def _curve_base(self, row, i, u):
        """The HEAD curve of one parameter set before the wear deficit: (flows, heads) at 41 points."""
        cv = self.curves[i]
        q = np.linspace(0.0, 1.2 * cv.q_run, 41)
        h = cv.head(q)[0] + row.get(f"{u}.tH", 0.0) * cv.h_bep * (q / cv.q_bep - 1.0)  # as-built tilt
        fq, fh = row[f"{u}.fQ"], row[f"{u}.fH"]
        q2, h2 = q * fq, h * fh
        if row.get(f"reverse_rotation@{u}", 0.0):
            q2, h2 = q2 * REV[1], h2 * REV[0]
        alpha = row.get(f"air_entrainment@{u}", 0.0) / 100.0
        h2 = h2 * (1.0 - AIR_H * alpha)
        return q2, h2

    def _set_curve(self, row, i, u, wear_pp=None, base=None):
        """Set the pump's HEAD curve: ``base`` (``_curve_base`` of the same row, computed once per parameter set)
        less the uniform wear deficit. F1's wear moves with time, so the curve is set at every point: rebuilding the
        whole curve there (a PCHIP evaluation and a linspace per point) was three quarters of R2's F1 time; the
        numbers are the same, the same operations in the same order."""
        cv = self.curves[i]
        q2, h2 = self._curve_base(row, i, u) if base is None else base
        m = row.get(f"worn_pump@{u}", 0.0) if wear_pp is None else wear_pp
        h2 = h2 - m / 100.0 * cv.h_bep
        keep = h2 > 0.0
        keep[0] = True
        self.epa.set_curve(self.ux[i]["C"], q2[keep] * 1000.0, np.maximum(h2[keep], 1e-6))

    def _apply_set(self, row, hyp):
        """Curves, roughness and minor losses of one parameter set."""
        e = self.epa
        for i, u in enumerate(self.names):
            cv = self.curves[i]
            self._set_curve(row, i, u)
            ks = self.base_minor[f"LS{i + 1}"] * row[f"{u}.ms"]
            sa = 0.25 * np.pi * self.doc["units"][i]["suction"]["diameter"] ** 2
            ks += row.get(f"blocked_suction_strainer@{u}", 0.0) * 2.0 * G * sa**2 / cv.q_bep**2
            e.set_link(self.ux[i]["LS"], EN_MINORLOSS, ks)
            e.set_link(self.ux[i]["LD"], EN_MINORLOSS, self.base_minor[f"LD{i + 1}"] * row[f"{u}.md"])
            e.set_link(self.ux[i]["CVL"], EN_MINORLOSS, row.get(f"_kcv{i}", 1e12))
        scal = row.get("pipe_scaling", 0.0)
        rough = self.rough_main * max(np.exp(row["main.lnr"]), scal)
        for k in ("M1", "M2"):
            e.set_link(self.ix[k], EN_ROUGHNESS, rough)
            e.set_link(self.ix[k], EN_MINORLOSS, self.base_minor[k] * row["main.um"])
        e.set_link(self.ix["OUT"], EN_MINORLOSS, self.base_minor["OUT"] * row["main.um"])
        e.set_node(self.ix["LEAK"], EN_EMITTER, row.get("_cleak", 0.0))

    def _speed_factor(self, row, i, u):
        k = 1.0 - row.get(f"pump_running_slow@{u}", 0.0) / 100.0
        return k * (1.0 - row.get(f"wrong_impeller_or_trim@{u}", 0.0) / 100.0)

    def _solve_points(self, row, hyp, T, H_src, H_res, on, f, x, n_prev=None):
        """One parameter set at points (arrays over points). Returns signals over the points."""
        e = self.epa
        self._apply_set(row, hyp)
        npts = T.size
        nu = len(self.names)
        out = {k: np.zeros(npts) for k in ("Q1", "Q2", "H_hdr", "H_leak", "H_vin", "Q_leak")}
        for u in self.names:
            for k in ("q", "H_suc", "H_dis", "P_el", "n", "H", "P_shaft"):
                out[f"{u}.{k}"] = np.zeros(npts)
        vk = 1.0 - row.get("throttled_valve", 0.0) / 100.0
        kv_all = self.valve.kv(x) * vk
        nu_rel = ref_viscosity(T) / ref_density(T) / NU_EPA_REF
        n_now = np.zeros((nu, npts)) if n_prev is None else n_prev.copy()
        f1_i = None
        if self.f1 is not None:
            tgt = self.f1["target"]
            f1_i = self.names.index(tgt)
            d0, d1 = row.get(f"{tgt}.d0", 0.0), row.get(f"{tgt}.d1", 0.0)
            inp = self._cur_inputs
            frac = (inp["t_pts"] - inp["t0"]) / max(inp["t_end"] - inp["t0"], 1.0)
            wear_t = d0 + (d1 - d0) * frac
        # per-point invariants, hoisted (the same numbers as before, computed once per call)
        motors = [self.doc["units"][i]["motor"] for i in range(nu)]
        sf = [self._speed_factor(row, i, u) for i, u in enumerate(self.names)]
        cn = [self.curves[i].n for i in range(nu)]
        slip0 = [(120.0 * m["f_nom"] / m["poles"] - m["n_fl"]) * 0.8 for m in motors]
        ix, ux = self.ix, self.ux
        i_sump, i_res, i_v1 = ix["SUMP"], ix["RES"], ix["V1"]
        i_hdr, i_leak, i_vin, i_m1, i_m2 = ix["HDR"], ix["LEAK"], ix["VIN"], ix["M1"], ix["M2"]
        o_hdr, o_leak, o_vin, o_q1, o_q2 = out["H_hdr"], out["H_leak"], out["H_vin"], out["Q1"], out["Q2"]
        o_u = [(out[f"{u}.q"], out[f"{u}.H_suc"], out[f"{u}.H_dis"], out[f"{u}.H"]) for u in self.names]
        set_node, set_link, node_value, link_value = e.set_node, e.set_link, e.node_value, e.link_value
        f1_base = self._curve_base(row, f1_i, self.names[f1_i]) if f1_i is not None else None
        for p in range(npts):
            if f1_i is not None:
                self._set_curve(row, f1_i, self.names[f1_i], wear_pp=float(wear_t[p]), base=f1_base)
            set_node(i_sump, EN_ELEVATION, H_src[p])
            set_node(i_res, EN_ELEVATION, H_res[p])
            e.set_option(EN_SP_VISCOS, nu_rel[p])
            kv = kv_all[p]
            if kv <= 1e-9:
                set_link(i_v1, EN_INITSTATUS, 0)
            else:
                set_link(i_v1, EN_INITSTATUS, 1)
                set_link(i_v1, EN_INITSETTING, self.kv_to_k / kv**2)
            for i in range(nu):
                m = motors[i]
                n_sync = 120.0 * f[i, p] / m["poles"]
                if n_now[i, p] <= 0:
                    n_now[i, p] = n_sync - slip0[i]
                if on[i, p]:
                    set_link(ux[i]["PU"], EN_INITSTATUS, 1)
                    set_link(ux[i]["PU"], EN_INITSETTING, n_now[i, p] / cn[i] * sf[i])
                else:
                    set_link(ux[i]["PU"], EN_INITSTATUS, 0)
            e.solve()
            o_hdr[p] = node_value(i_hdr, EN_HEAD)
            o_leak[p] = node_value(i_leak, EN_HEAD)
            o_vin[p] = node_value(i_vin, EN_HEAD)
            o_q1[p] = link_value(i_m1, EN_FLOW) / 1000.0
            o_q2[p] = link_value(i_m2, EN_FLOW) / 1000.0
            for i in range(nu):
                hs = node_value(ux[i]["S"], EN_HEAD)
                hd = node_value(ux[i]["D"], EN_HEAD)
                if on[i, p]:
                    q = link_value(ux[i]["PU"], EN_FLOW) / 1000.0
                else:
                    q = -link_value(ux[i]["CVL"], EN_FLOW) / 1000.0
                    hs = hd = H_src[p]
                oq, ohs, ohd, oh = o_u[i]
                oq[p] = q
                ohs[p] = hs
                ohd[p] = hd
                oh[p] = hd - hs
        # shaft and electrical power from the catalogue power curve at the solved flow; slip update
        rho = ref_density(T)
        for i, u in enumerate(self.names):
            ud = self.doc["units"][i]
            m = ud["motor"]
            cv = self.curves[i]
            r = n_now[i] / cv.n * self._speed_factor(row, i, u)
            q = out[f"{u}.q"]
            with np.errstate(divide="ignore", invalid="ignore"):
                x = q / np.maximum(r * row[f"{u}.fQ"], 1e-9)
                tilt = 1.0 + row.get(f"{u}.tP", 0.0) * (x / cv.q_bep - 1.0)
                P = row[f"{u}.fP"] * r**3 * cv.power(x)[0] * tilt * rho / cv_rho(cv)
            P = np.where(on[i], np.maximum(P, 0.0), 0.0)
            if row.get(f"reverse_rotation@{u}", 0.0):
                P = P * REV[2]
            P = P * (1.0 - AIR_P * row.get(f"air_entrainment@{u}", 0.0) / 100.0)
            load = P / m["p_rated"]
            em = np.interp(load, (0.25, 0.5, 0.75, 1.0), m["eff"])
            ed = np.interp(load, (0.25, 0.5, 0.75, 1.0), ud["drive"]["eff"]) if ud["drive"] else np.ones_like(load)
            out[f"{u}.P_shaft"] = P
            out[f"{u}.P_el"] = np.where(on[i], P / (em * ed), 0.0)
            n_sync = 120.0 * f[i] / m["poles"]
            slip_fl = 120.0 * m["f_nom"] / m["poles"] - m["n_fl"]
            n_new = n_sync - slip_fl * load
            # the shaft turns at the motor speed times the drive's speed deficit; a trimmed impeller acts as a
            # speed factor on the hydraulics only (generator-stage finding: the tachometer used to read the trim)
            k_slow = 1.0 - row.get(f"pump_running_slow@{u}", 0.0) / 100.0
            out[f"{u}.n"] = np.where(on[i], n_new * k_slow, 0.0)
            n_now[i] = n_new
        out["rho"] = rho
        return out, n_now

    def _rows(self, Theta, space):
        rows = [{n: float(v) for n, v in zip(space.names, th, strict=True)} for th in np.atleast_2d(Theta)]
        for u, ab in self.cert.items():
            for r in rows:
                for k, v in ab.items():
                    r.setdefault(f"{u}.{k}", v)
        if self.newpump is not None:
            nm = self.newpump
            for r in rows:
                r.update({f"{nm}.fQ": 1.0, f"{nm}.fH": 1.0, f"{nm}.fP": 1.0, f"{nm}.tH": 0.0, f"{nm}.tP": 0.0,
                          f"{nm}.d0": 0.0, f"{nm}.d1": 0.0})
        return rows

    def units_have_drive(self, i):
        return self.doc["units"][i]["drive"] is not None

    def head_deficit_end(self, Theta, space, tgt):
        """F1 key in R2's forms: the as-built deficit at the catalogue BEP plus the (uniform) wear deficit."""
        rows = self._rows(Theta, space)
        cv = self.curves[self.names.index(tgt)]
        out = []
        for r in rows:
            x = cv.q_bep / r[f"{tgt}.fQ"]
            g = cv.head(x)[0] + r.get(f"{tgt}.tH", 0.0) * cv.h_bep * (x / cv.q_bep - 1.0)
            out.append(100.0 * (1.0 - r[f"{tgt}.fH"] * g / cv.h_bep) + r[f"{tgt}.d1"])
        return np.array(out)

    def _calibrate(self, row, hyp):
        """check_valve_passing and leak magnitudes at the reference point (R2's own model)."""
        rd = self.task.ref_drivers
        nu = len(self.names)
        T = np.array([float(np.asarray(rd.t_c).ravel()[0])])
        Hs = np.array([float(np.asarray(rd.z_src).ravel()[0])])
        Hr = np.array([float(np.asarray(rd.z_res).ravel()[0])])
        on = np.asarray(rd.on, bool).reshape(nu, 1)
        f = np.asarray(rd.f, float).reshape(nu, 1)
        x = np.array([float(np.asarray(rd.u_valve).ravel()[0])])
        duty = [j for j in range(nu) if on[j, 0]]
        for name, tgt in hyp.faults:
            key = f"{name}@{tgt}" if tgt else name
            if name == "check_valve_passing":
                i = self.names.index(tgt)
                d = self.doc["units"][i]["suction"]["diameter"]
                area = 0.25 * np.pi * d * d
                from opsim.epanet import G_EPA

                c = 1e-3 * area
                for _ in range(30):
                    row[f"_kcv{i}"] = 2.0 * G_EPA * area**2 / c**2
                    sig, _ = self._solve_points(row, hyp, T, Hs, Hr, on, f, x)
                    meas = 100.0 * sig[f"{tgt}.q"][0] * -1.0 / sum(sig[f"{self.names[j]}.q"][0] for j in duty)
                    cn = c * row[key] / max(meas, 1e-12)
                    if abs(cn - c) <= 1e-8 * c:
                        c = cn
                        break
                    c = cn
                row[f"_kcv{i}"] = 2.0 * G_EPA * area**2 / c**2
            elif name == "leak":
                c = 1e-3
                for _ in range(30):
                    row["_cleak"] = c
                    sig, _ = self._solve_points(row, hyp, T, Hs, Hr, on, f, x)
                    ql = sig["Q1"][0] - sig["Q2"][0]
                    meas = 100.0 * ql / sig["Q1"][0]
                    cn = c * row[key] / max(meas, 1e-12)
                    if abs(cn - c) <= 1e-8 * c:
                        c = cn
                        break
                    c = cn
                row["_cleak"] = c
        return row

    def simulate(self, Theta, hyp, space=None, inputs=None, keep_warm=True):
        """Signals at every evaluation sample: each bin is solved once at its mean inputs, and its samples
        take the bin's values (R2 works per steady bin)."""
        self._open()
        space = space or self.param_space(hyp)
        inp = inputs or self.inputs
        rows = self._rows(Theta, space)
        n = inp["n"]
        bins = getattr(self, "bin_of", None)
        if bins is None or bins.size != n:
            bins = np.arange(n)
        nb = int(bins.max()) + 1
        cnt = np.bincount(bins, minlength=nb).astype(float)

        def bmean(v):
            return np.bincount(bins, weights=v, minlength=nb) / np.maximum(cnt, 1.0)

        T, Hs, Hr, x = bmean(inp["T"]), bmean(inp["H_src"]), bmean(inp["H_res"]), bmean(inp["x"])
        self._cur_inputs = dict(t_pts=bmean(inp["t"]), t0=inp["t0"], t_end=inp["t_end"])
        on = np.stack([bmean(inp["on"][i].astype(float)) > 0.5 for i in range(len(self.names))])
        f = np.stack([bmean(inp["f"][i]) for i in range(len(self.names))])
        if hyp.has("low_suction_level") and self.level_tag is None:
            pass
        out = {}
        for s, row in enumerate(rows):
            Hs_s = Hs
            if hyp.has("low_suction_level") and self.level_tag is None:
                Hs_s = np.full(nb, self.doc["z_min_op"] - row["low_suction_level"])
            if hyp.has("check_valve_passing") or hyp.has("leak"):
                row = self._calibrate(dict(row), hyp)
            n_prev = self._n_cache if (self._n_cache is not None and self._n_cache.shape[1] == nb) else None
            sig, n_now = self._solve_points(row, hyp, T, Hs_s, Hr, on, f, x, n_prev)
            if keep_warm and s == 0:
                sig, n_now = self._solve_points(row, hyp, T, Hs_s, Hr, on, f, x, n_now)
                self._n_cache = n_now
            for k, v in sig.items():
                out.setdefault(k, np.zeros((len(rows), n)))
                out[k][s] = np.asarray(v)[bins]
        out["x_valve"] = np.tile(inp["x"], (len(rows), 1))
        return out

    def predict(self, Theta, hyp):
        sig = self.simulate(Theta, hyp)
        rho = sig["rho"]
        return {tag: tag_reading(self.specs[tag], sig[self.specs[tag].signal], rho) for tag in self.observable()}


def cv_rho(cv):
    return 998.2
