"""EPANET 2.2 export of opsim plants and the solver check (PREREGISTRATION 6.1).

Two modes:

* ``matched``: the plant at one solved opsim state, element by element, so that EPANET's head loss of
  every element equals opsim's at the solved flow ("matched resistances"): pipe lengths are scaled by
  f_Colebrook/f_Swamee-Jain (EPANET 2.2 uses the Swamee-Jain approximation above Re 4000) and by
  g_EPANET/g (EPANET's gravity is 32.2 ft/s2 = 9.81456 m/s2); minor losses by g_EPANET/g; valves,
  filters and UV reactors are TCVs with the loss coefficient that reproduces their head loss at the
  solved flow (exact for the quadratic valve and UV laws); pumps are multi-point HEAD curves with at
  least 41 points tabulated from the opsim pump (as built, worn, trimmed) at catalogue speed, with
  the solved speed ratio as the SPEED setting (the opsim pump obeys the affinity laws exactly);
  leaks are emitters with the global EMITTER EXPONENT = beta; a passing check valve is an extra CV
  pipe from the header to the suction node whose quadratic minor loss equals C_cv sqrt(dH).
  The solver check runs opsim with slip and temperature effects off and compares steady flows and
  heads with EPANET (through WNTR) at this state.
* ``nominal``: the plant as documented (stated roughness and minor losses, catalogue pump curve,
  filters and UV reactors as TCVs at their rated clean drop, with a comment saying so), for bundles.
"""

from __future__ import annotations

import os
import tempfile
from dataclasses import dataclass, field

import numpy as np

from .hydraulics import C_KV, friction_factor
from .water import T_REF_C, G, density, kinematic_viscosity, viscosity

G_EPA = 32.2 * 0.3048  # EPANET's gravitational acceleration, m/s2
NU_EPA_REF = 1.1e-5 * 0.3048**2  # EPANET's reference kinematic viscosity (VISCOSITY 1.0), m2/s
N_CURVE = 61  # pump-curve points (>= 41)


def swamee_jain(re, rr):
    return 0.25 / np.log10(rr / 3.7 + 5.74 / re**0.9) ** 2


@dataclass
class Inp:
    title: str = "opsim export"
    junctions: list = field(default_factory=list)
    reservoirs: list = field(default_factory=list)
    pipes: list = field(default_factory=list)
    pumps: list = field(default_factory=list)
    valves: list = field(default_factory=list)
    emitters: list = field(default_factory=list)
    curves: list = field(default_factory=list)
    status: list = field(default_factory=list)
    comments: list = field(default_factory=list)
    viscosity: float = 1.0
    emitter_exponent: float = 0.5

    def junction(self, i, elev=0.0, demand=0.0):
        self.junctions.append(f" {i}\t{elev:.10g}\t{demand:.12g}")

    def reservoir(self, i, head):
        self.reservoirs.append(f" {i}\t{head:.12g}")

    def pipe(self, i, a, b, length, diam_m, rough_m, minor, status="Open"):
        self.pipes.append(f" {i}\t{a}\t{b}\t{length:.12g}\t{diam_m * 1000:.12g}\t{rough_m * 1000:.12g}"
                          f"\t{minor:.12g}\t{status}")

    def pump(self, i, a, b, curve, speed):
        self.pumps.append(f" {i}\t{a}\t{b}\tHEAD {curve}\tSPEED {speed:.12g}")

    def valve(self, i, a, b, diam_m, kind, setting, minor=0.0):
        self.valves.append(f" {i}\t{a}\t{b}\t{diam_m * 1000:.12g}\t{kind}\t{setting:.12g}\t{minor:.12g}")

    def curve(self, i, xs, ys):
        for x, y in zip(xs, ys, strict=True):
            self.curves.append(f" {i}\t{x:.12g}\t{y:.12g}")

    def text(self) -> str:
        out = [f"[TITLE]\n{self.title}"]
        for c in self.comments:
            out.append(f"; {c}")
        out.append("\n[JUNCTIONS]\n;ID\tElev\tDemand")
        out += self.junctions
        out.append("\n[RESERVOIRS]\n;ID\tHead")
        out += self.reservoirs
        out.append("\n[PIPES]\n;ID\tNode1\tNode2\tLength\tDiameter\tRoughness\tMinorLoss\tStatus")
        out += self.pipes
        out.append("\n[PUMPS]\n;ID\tNode1\tNode2\tParameters")
        out += self.pumps
        out.append("\n[VALVES]\n;ID\tNode1\tNode2\tDiameter\tType\tSetting\tMinorLoss")
        out += self.valves
        out.append("\n[EMITTERS]\n;Junction\tCoefficient")
        out += self.emitters
        out.append("\n[CURVES]\n;ID\tX\tY")
        out += self.curves
        out.append("\n[STATUS]")
        out += self.status
        out.append("\n[OPTIONS]\n Units\tLPS\n Headloss\tD-W\n Specific Gravity\t1.0\n"
                   f" Viscosity\t{self.viscosity:.12g}\n Trials\t500\n Accuracy\t0.0000001\n"
                   " Unbalanced\tSTOP\n Pattern\t1\n Demand Multiplier\t1.0\n"
                   f" Emitter Exponent\t{self.emitter_exponent:.12g}\n")
        out.append("[TIMES]\n Duration\t0:00\n Hydraulic Timestep\t1:00\n")
        out.append("[REPORT]\n Status\tNo\n Summary\tNo\n")
        out.append("[END]\n")
        return "\n".join(out)


class _Ex:
    """Helpers shared by the archetype exporters."""

    def __init__(self, mode, nu):
        self.mode = mode
        self.nu = nu
        self.inp = Inp()
        self.inp.viscosity = nu / NU_EPA_REF

    def pipe(self, i, a, b, pipe, q, scaling=0.0, extra_k=0.0, status="Open", extra_k_stated=None):
        k_tot = pipe.k_minor * pipe.u_minor + extra_k
        if self.mode == "nominal":
            eps = pipe.roughness_stated if pipe.roughness_stated is not None else pipe.roughness
            ks = pipe.k_minor + (extra_k if extra_k_stated is None else extra_k_stated)
            self.inp.pipe(i, a, b, pipe.length, pipe.diameter, eps, ks, status)
            return
        eps = float(pipe.roughness_at(scaling))
        re = abs(q) * pipe.diameter / (pipe.area * self.nu)
        scale = G_EPA / G
        L = pipe.length * scale
        if re >= 4000.0:
            f_cw, _ = friction_factor(np.array([re]), np.array([eps / pipe.diameter]))
            L = pipe.length * float(f_cw[0]) / float(swamee_jain(re, eps / pipe.diameter)) * scale
        self.inp.pipe(i, a, b, L, pipe.diameter, eps, k_tot * scale, status)

    def tcv(self, i, a, b, diam, h, q, status=None):
        """TCV whose loss at flow q equals h (matched), EPANET loss K v^2/(2 g_EPA)."""
        area = 0.25 * np.pi * diam**2
        if status == "Closed" or q == 0:
            k = 1e6 if h <= 0 else h * 2.0 * G_EPA * area**2 / max(q * q, 1e-20)
            self.inp.valve(i, a, b, diam, "TCV", k)
            if status == "Closed":
                self.inp.status.append(f" {i}\tClosed")
            return
        k = h * 2.0 * G_EPA * area**2 / (q * q)
        self.inp.valve(i, a, b, diam, "TCV", k)

    def pump_curve(self, cid, unit, w=0.0, trim=1.0, alpha=0.0, reverse=False, n=N_CURVE):
        pm = unit.pump
        if self.mode == "nominal":
            # plant.inp documents the catalogue curve: the realised as-built deviation is hidden (fixed
            # 2026-09-24: nominal mode used to tabulate the as-built curve and so revealed it)
            from .pump import AsBuilt

            pm = pm.with_asbuilt(AsBuilt())
        Q, H, _ = pm.delivered_curve(r_h=trim, w=w, n=n, alpha=alpha, reverse=reverse)
        keep = H >= 0
        Q, H = Q[keep], H[keep]
        Q[0] = max(Q[0], 0.0)
        self.inp.curve(cid, Q * 1000.0, H)


def _one(v, k):
    a = np.asarray(v)
    return a.ravel()[k] if a.ndim else v


def station_inp(st, cond, res, k: int = 0, mode: str = "matched") -> Inp:
    """EPANET model of a pump station at step k of an opsim result (matched) or as documented."""
    from .station import StationCondition

    cond = cond or StationCondition()
    s = res.signals
    nu = float(kinematic_viscosity(s["T"][k]))
    ex = _Ex(mode, nu)
    inp = ex.inp
    inp.title = f"{st.name}: opsim {mode} export"
    beta = float(cond.beta_leak)
    inp.emitter_exponent = beta
    H_src, H_res = float(s["H_src"][k]), float(s["H_res"][k])
    low = min(H_src, H_res) - 50.0
    inp.reservoir("SUMP", H_src)
    inp.reservoir("RES", H_res)
    for j in ("HDR", "VIN", "VOUT"):
        inp.junction(j, low)
    inp.junction("LEAK", st.z_leak)
    units_c = list(cond.units) + [None] * (len(st.units) - len(cond.units))
    for i, u in enumerate(st.units):
        uc = units_c[i]
        def g(f, d, uc=uc):
            return d if uc is None else float(_one(getattr(uc, f), k))

        on = bool(s[f"{u.name}.on"][k] > 0)
        q = float(s[f"{u.name}.q"][k])
        S, D = f"S{i + 1}", f"D{i + 1}"
        inp.junction(S, low)
        inp.junction(D, low)
        k_block = g("k_block", 0.0)
        ex.pipe(f"LS{i + 1}", "SUMP", S, u.suction, q, extra_k=u.k_strainer * u.u_strainer + k_block,
                extra_k_stated=u.k_strainer)
        ex.pipe(f"LD{i + 1}", D, "HDR", u.discharge, q, extra_k=u.k_check * u.u_check, extra_k_stated=u.k_check,
                status="CV" if u.has_check else "Open")
        cid = f"C{i + 1}"
        if mode == "nominal":
            ex.pump_curve(cid, u)
            speed = 1.0
        else:
            ex.pump_curve(cid, u, w=g("w", 0.0), trim=g("trim", 1.0), alpha=g("alpha", 0.0),
                          reverse=bool(g("reverse", False)))
            speed = float(s[f"{u.name}.n"][k]) / u.pump.n_ref if on else 1.0
        inp.pump(f"PU{i + 1}", S, D, cid, speed)
        if not on:
            inp.status.append(f" PU{i + 1}\tClosed")
            c_cv = g("c_cv", 0.0)
            if mode == "matched" and c_cv > 0:
                d = u.discharge.diameter
                area = 0.25 * np.pi * d * d
                kl = 2.0 * G_EPA * area**2 / c_cv**2
                inp.pipe(f"CVL{i + 1}", "HDR", "SUMP", 0.001, d, 1e-6, kl, "CV")
    Q1 = float(s["Q1"][k]) - float(s["Q_store"][k])
    Q2 = float(s["Q2"][k])
    scal = float(_one(cond.scaling, k))
    ex.pipe("M1", "HDR", "LEAK", st.main1, Q1, scaling=scal)
    ex.pipe("M2", "LEAK", "VIN", st.main2, Q2, scaling=scal)
    c_leak = float(_one(cond.c_leak, k))
    if mode == "matched" and c_leak > 0:
        inp.emitters.append(f" LEAK\t{c_leak * 1000.0:.12g}")
    y = float(s["x_valve"][k])
    vk = float(_one(cond.valve_k, k))
    kv = float(st.valve.kv(y)) * (vk if mode == "matched" else 1.0)
    d = st.main1.diameter
    area = 0.25 * np.pi * d * d
    if kv <= 1e-9:
        ex.tcv("V1", "VIN", "VOUT", d, 1.0, 0.0, status="Closed")
    else:
        kt = C_KV * 3600.0**2 / kv**2 * 2.0 * G_EPA * area**2
        inp.valve("V1", "VIN", "VOUT", d, "TCV", kt)
    ex.pipe("OUT", "VOUT", "RES", st.outlet, Q2)
    return inp


def filtration_inp(pl, cond, res, k: int = 0, mode: str = "matched", rated=None) -> Inp:
    """EPANET model of a filtration stage (filters as TCVs)."""
    from .filtration import FiltrationCondition

    cond = cond or FiltrationCondition()
    s = res.signals
    nu = float(kinematic_viscosity(s["T"][k]))
    ex = _Ex(mode, nu)
    inp = ex.inp
    inp.title = f"{pl.name}: opsim {mode} export"
    inp.comments.append("Filters are TCVs: matched to the opsim branch loss at the solved flow"
                        if mode == "matched" else "Filters are TCVs at their rated clean drop")
    inp.emitter_exponent = float(cond.beta_leak)
    low = min(float(s["H_src"][k]), float(s["H_down"][k])) - 50.0
    inp.reservoir("CW", float(s["H_down"][k]))
    if pl.feed_mode != "head":
        inp.junction("F0", low, -float(s["Q_feed"][k]) * 1000.0 if pl.feed_mode == "flow" else 0.0)
    for j in ("LEAK", "INH", "OUTH"):
        inp.junction(j, pl.z_leak if j == "LEAK" else low)
    qf = float(s["Q_feed"][k])
    scal = float(_one(cond.scaling, k))
    if pl.feed_mode == "pump":
        u = pl.feed_unit
        inp.reservoir("SRC", float(s["H_src"][k]))
        inp.junction("S1", low)
        inp.junction("D1", low)
        uc = cond.unit
        k_block = float(_one(uc.k_block, k))
        ex.pipe("LS1", "SRC", "S1", u.suction, qf, extra_k=u.k_strainer * u.u_strainer + k_block,
                extra_k_stated=u.k_strainer)
        ex.pipe("LD1", "D1", "F0", u.discharge, qf, extra_k=u.k_check * u.u_check, extra_k_stated=u.k_check,
                status="CV" if u.has_check else "Open")
        if mode == "nominal":
            ex.pump_curve("C1", u)
            speed = 1.0
        else:
            ex.pump_curve("C1", u, w=float(_one(uc.w, k)), trim=float(_one(uc.trim, k)),
                          alpha=float(_one(uc.alpha, k)), reverse=bool(_one(uc.reverse, k)))
            speed = float(s[f"{u.name}.n"][k]) / u.pump.n_ref
        inp.pump("PU1", "S1", "D1", "C1", speed)
        ex.pipe("FEED1", "F0", "LEAK", pl.feed1, qf, scaling=scal)
    elif pl.feed_mode == "head":
        inp.reservoir("SRC", float(s["H_src"][k]))
        ex.pipe("FEED1", "SRC", "LEAK", pl.feed1, qf, scaling=scal)
    else:
        ex.pipe("FEED1", "F0", "LEAK", pl.feed1, qf, scaling=scal)
    c_leak = float(_one(cond.c_leak, k))
    if mode == "matched" and c_leak > 0:
        inp.emitters.append(f" LEAK\t{c_leak * 1000.0:.12g}")
    ex.pipe("FEED2", "LEAK", "INH", pl.feed2, float(s["Q_f"][k]), scaling=scal)
    rho = float(s["rho"][k])
    for j, fl in enumerate(pl.filters):
        a, b = f"FI{j + 1}", f"FO{j + 1}"
        inp.junction(a, low)
        inp.junction(b, low)
        inp.pipe(f"FA{j + 1}", "INH", a, 0.01, 2.0, 1e-6, 0.0)
        inp.pipe(f"FB{j + 1}", b, "OUTH", 0.01, 2.0, 1e-6, 0.0)
        q = float(s[f"{fl.name}.q"][k])
        insvc = bool(s[f"{fl.name}.in_service"][k] > 0)
        if mode == "matched":
            h = float(s[f"{fl.name}.dp"][k]) / (rho * G) + fl.k_branch * fl.u_branch * q * abs(q) / (
                2.0 * G * fl.branch_area**2)
            ex.tcv(f"FV{j + 1}", a, b, fl.d_branch, h, q, status=None if insvc else "Closed")
        else:
            q_r, t_r = rated[fl.name]
            h = fl.clean_dp(q_r, float(viscosity(t_r))) / (float(density(t_r)) * G) + fl.k_branch * q_r**2 / (
                2.0 * G * fl.branch_area**2)
            ex.tcv(f"FV{j + 1}", a, b, fl.d_branch, h, q_r)
    ex.pipe("OUTL", "OUTH", "CW", pl.outlet, float(s["Q_f"][k]))
    return inp


def train_inp(tr, cond, res, k: int = 0, mode: str = "matched", rated=None, x_valve=None) -> Inp:
    """EPANET model of a treatment train (filter and UV reactor as TCVs). ``x_valve`` overrides the valve
    position of ``res`` (the nominal export takes the documented position: under valve flow control the solved
    position is the controller's output, which documents do not state)."""
    from .train import TrainCondition

    cond = cond or TrainCondition()
    s = res.signals
    nu = float(kinematic_viscosity(s["T"][k]))
    ex = _Ex(mode, nu)
    inp = ex.inp
    inp.title = f"{tr.name}: opsim {mode} export"
    inp.comments.append("Filter and UV reactor are TCVs" + (" matched at the solved flow" if mode == "matched"
                                                              else " at their rated clean drop / rated loss"))
    inp.emitter_exponent = float(cond.beta_leak)
    low = min(float(s["H_src"][k]), float(s["H_cw"][k])) - 50.0
    inp.reservoir("SRC", float(s["H_src"][k]))
    inp.reservoir("CW", float(s["H_cw"][k]))
    for j in ("S1", "D1", "PO", "FA", "FB", "UA", "UB", "VIN", "VOUT"):
        inp.junction(j, low)
    inp.junction("LEAK", tr.z_leak)
    u = tr.unit
    uc = cond.unit
    q1 = float(s["Q1"][k])
    q2 = float(s["Q2"][k])
    scal = float(_one(cond.scaling, k))
    ex.pipe("LS1", "SRC", "S1", u.suction, q1, extra_k=u.k_strainer * u.u_strainer + float(_one(uc.k_block, k)),
            extra_k_stated=u.k_strainer)
    ex.pipe("LD1", "D1", "PO", u.discharge, q1, extra_k=u.k_check * u.u_check, extra_k_stated=u.k_check,
            status="CV" if u.has_check else "Open")
    if mode == "nominal":
        ex.pump_curve("C1", u)
        speed = 1.0
    else:
        ex.pump_curve("C1", u, w=float(_one(uc.w, k)), trim=float(_one(uc.trim, k)), alpha=float(_one(uc.alpha, k)),
                      reverse=bool(_one(uc.reverse, k)))
        speed = float(s[f"{u.name}.n"][k]) / u.pump.n_ref
    inp.pump("PU1", "S1", "D1", "C1", speed)
    ex.pipe("P1", "PO", "FA", tr.pipe1, q1, scaling=scal)
    rho = float(s["rho"][k])
    fl = tr.filt
    if mode == "matched":
        h = float(s[f"{fl.name}.dp"][k]) / (rho * G) + fl.k_branch * fl.u_branch * q1 * abs(q1) / (
            2.0 * G * fl.branch_area**2)
        ex.tcv("FV", "FA", "FB", fl.d_branch, h, q1)
    else:
        q_r, t_r = rated
        h = fl.clean_dp(q_r, float(viscosity(t_r))) / (float(density(t_r)) * G) + fl.k_branch * q_r**2 / (
            2.0 * G * fl.branch_area**2)
        ex.tcv("FV", "FA", "FB", fl.d_branch, h, q_r)
    ex.pipe("P2", "FB", "UA", tr.pipe2, q1, scaling=scal)
    uv = tr.uv
    if mode == "matched":
        ex.tcv("UV", "UA", "UB", uv.d_inlet, float(uv.loss(q1)[0]), q1)
    else:
        inp.valve("UV", "UA", "UB", uv.d_inlet, "TCV", uv.k_loss)
    ex.pipe("P3", "UB", "LEAK", tr.pipe3, q1, scaling=scal)
    c_leak = float(_one(cond.c_leak, k))
    if mode == "matched" and c_leak > 0:
        inp.emitters.append(f" LEAK\t{c_leak * 1000.0:.12g}")
    ex.pipe("P4", "LEAK", "VIN", tr.pipe4, q2, scaling=scal)
    y = float(s["x_valve"][k]) if x_valve is None else float(x_valve)
    kv = float(tr.valve.kv(y)) * (float(_one(cond.valve_k, k)) if mode == "matched" else 1.0)
    d = tr.pipe4.diameter
    area = 0.25 * np.pi * d * d
    if kv <= 1e-9:
        ex.tcv("V1", "VIN", "VOUT", d, 1.0, 0.0, status="Closed")
    else:
        inp.valve("V1", "VIN", "VOUT", d, "TCV", C_KV * 3600.0**2 / kv**2 * 2.0 * G_EPA * area**2)
    ex.pipe("P5", "VOUT", "CW", tr.pipe5, q2)
    return inp


# ------------------------------------------------------------------------------ WNTR check


def run_wntr(inp: Inp):
    """Run EPANET 2.2 (through WNTR) on an Inp; returns (heads dict m, flows dict m3/s)."""
    import wntr

    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
        path = os.path.join(d, "model.inp")
        with open(path, "w", encoding="ascii") as fh:
            fh.write(inp.text())
        wn = wntr.network.WaterNetworkModel(path)
        sim = wntr.sim.EpanetSimulator(wn)
        try:
            r = sim.run_sim(file_prefix=os.path.join(d, "run"))
        except Exception as e:
            rpt = os.path.join(d, "run.rpt")
            msg = open(rpt, encoding="latin-1").read()[-3000:] if os.path.exists(rpt) else ""
            raise RuntimeError("EPANET failed: " + str(e) + chr(10) + msg) from e
    heads = {k: float(v) for k, v in r.node["head"].iloc[0].items()}
    flows = {k: float(v) for k, v in r.link["flowrate"].iloc[0].items()}
    return heads, flows


def compare(opsim_heads: dict, opsim_flows: dict, heads: dict, flows: dict):
    """Relative errors: flows relative to each flow (floored at 1 % of the largest), heads relative
    to the head range of the network. Returns (max_flow_err, max_head_err, details)."""
    qmax = max(abs(v) for v in opsim_flows.values()) or 1.0
    hvals = list(opsim_heads.values())
    hrange = (max(hvals) - min(hvals)) or 1.0
    det = {}
    fe = 0.0
    for kk, v in opsim_flows.items():
        e = abs(flows[kk] - v) / max(abs(v), 0.01 * qmax)
        det[kk] = (v, flows[kk], e)
        fe = max(fe, e)
    he = 0.0
    for kk, v in opsim_heads.items():
        e = abs(heads[kk] - v) / hrange
        det[kk] = (v, heads[kk], e)
        he = max(he, e)
    return fe, he, det


def station_check(st, cond, res, k=0):
    """Solver check of a station state (res simulated with slip and temperature effects off)."""
    s = res.signals
    heads = {"HDR": s["H_hdr"][k], "LEAK": s["H_leak"][k], "VIN": s["H_vin"][k]}
    flows = {"M1": s["Q1"][k], "M2": s["Q2"][k]}
    for i, u in enumerate(st.units):
        if s[f"{u.name}.on"][k] > 0:
            heads[f"S{i + 1}"] = s[f"{u.name}.H_suc"][k]
            heads[f"D{i + 1}"] = s[f"{u.name}.H_dis"][k]
            flows[f"PU{i + 1}"] = s[f"{u.name}.q"][k]
        flows[f"LD{i + 1}"] = max(float(s[f"{u.name}.q"][k]), 0.0)
    eh, ef = run_wntr(station_inp(st, cond, res, k))
    return compare({a: float(b) for a, b in heads.items()}, {a: float(b) for a, b in flows.items()}, eh, ef)


def filtration_check(pl, cond, res, k=0):
    s = res.signals
    heads = {"INH": s["H_in"][k], "OUTH": s["H_out"][k], "LEAK": s["H_leak"][k]}
    flows = {"FEED1": s["Q_feed"][k], "FEED2": s["Q_f"][k], "OUTL": s["Q_f"][k]}
    for j, fl in enumerate(pl.filters):
        flows[f"FV{j + 1}"] = s[f"{fl.name}.q"][k]
    eh, ef = run_wntr(filtration_inp(pl, cond, res, k))
    return compare({a: float(b) for a, b in heads.items()}, {a: float(b) for a, b in flows.items()}, eh, ef)


def train_check(tr, cond, res, k=0):
    s = res.signals
    heads = {"PO": s["H_po"][k], "LEAK": s["H_leak"][k], "VIN": s["H_vin"][k], "VOUT": s["H_vout"][k],
             "S1": s[f"{tr.unit.name}.H_suc"][k], "D1": s[f"{tr.unit.name}.H_dis"][k]}
    flows = {"PU1": s["Q1"][k], "P1": s["Q1"][k], "P4": s["Q2"][k], "V1": s["Q2"][k]}
    eh, ef = run_wntr(train_inp(tr, cond, res, k))
    return compare({a: float(b) for a, b in heads.items()}, {a: float(b) for a, b in flows.items()}, eh, ef)


def export_nominal(path, inp: Inp):
    with open(path, "w", encoding="ascii") as fh:
        fh.write(inp.text())


__all__ = ["Inp", "station_inp", "filtration_inp", "train_inp", "run_wntr", "compare", "station_check",
           "filtration_check", "train_check", "T_REF_C"]
