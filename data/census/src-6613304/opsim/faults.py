"""F3 fault vocabulary: forward models, magnitudes, bounds, G-epa encodings (sealed appendix A5).

A fault is applied by turning its magnitude into a plant-condition parameter (``opsim`` condition
objects) or a sensor fault. Magnitudes always grow with severity and are defined at stated
conditions, so the truth value is a property of the fault, not of the data:

* pump faults at the catalogue best-efficiency flow and catalogue speed;
* flows (check-valve backflow, leak) at the plant's reference operating point, with the fault present;
* sensor faults in the tag's unit (or % of reading for reading-based instruments).

A fault can start at ``t_start`` and grow linearly over ``ramp_s`` (a step when 0).
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace

import numpy as np

from .core import Ctx
from .filtration import FiltrationCondition, simulate_filtration
from .pump import CAV_ONSET, w_for_deficit
from .pumpunit import UnitCondition
from .sensors import SensorFault
from .station import StationCondition, simulate_station
from .train import TrainCondition, simulate_train
from .water import P_ATM, G, density, kinematic_viscosity, vapour_pressure, viscosity

ARCH = ("station", "filtration", "train")


@dataclass(frozen=True)
class FaultInfo:
    name: str
    unit: str
    m_min: float | None
    m_max: float | None
    floor: str  # tolerance floor (PREREGISTRATION 6.4 or A5)
    hosts: tuple  # archetypes that can host it
    requires: str  # plant feature needed (for the candidate list)
    epa: str  # G-epa encoding
    distractor: bool = False
    magnitude_def: str = ""


VOCABULARY = {
    "none": FaultInfo("none", "", None, None, "", ARCH, "", "none", magnitude_def="no fault parameters"),
    "worn_pump": FaultInfo(
        "worn_pump", "pp", 5.0, 30.0, "1 pp (head deficit)", ARCH, "a pump",
        "HEAD curve (and EFFICIENCY curve) tabulated at >= 41 points from the G-ind wear model "
        "(delivered flow vs head at catalogue speed, as built, wear applied)",
        magnitude_def="head deficit caused by wear versus the as-built curve at the catalogue BEP flow and "
                      "catalogue speed, pp of catalogue head"),
    "pump_running_slow": FaultInfo(
        "pump_running_slow", "% speed", 3.0, 15.0, "1 % (speed)", ARCH, "a pump on a variable-speed drive",
        "pump SPEED setting multiplied by (1 - m/100)",
        magnitude_def="actual speed below the expected speed (from the commanded frequency and nameplate slip "
                      "at the actual load), %; a drive fault, so only units on a VFD host it (a direct-on-line "
                      "motor can run 3-15 % slow only through excess slip, with a rotor loss the motor would "
                      "not survive)"),
    "wrong_impeller_or_trim": FaultInfo(
        "wrong_impeller_or_trim", "% diameter", 4.0, 15.0, "1 pp (as speed)", ARCH, "a pump",
        "HEAD curve scaled by the trim law (Q x d, H x d^2) with d = 1 - m/100",
        magnitude_def="impeller diameter below the stated diameter, %; trim law Q ~ d, H ~ d^2, P ~ d^3"),
    "reverse_rotation": FaultInfo(
        "reverse_rotation", "identity", None, None, "", ARCH, "a pump", "G-ind only (distractor)",
        distractor=True,
        magnitude_def="identity only: head x 0.50, flow scale x 0.65, power x 0.80 of forward rotation"),
    "blocked_suction_strainer": FaultInfo(
        "blocked_suction_strainer", "m", 0.3, 3.0, "0.1 m or 20 %, whichever is larger", ARCH,
        "a pump with a suction strainer",
        "suction pipe minor-loss coefficient increased by K = 2 g m A_s^2 / Q_bep^2",
        magnitude_def="extra suction loss at the catalogue BEP flow, m; truths are capped per plant by "
                      "truth_m_max (no cavitation at the minimum operating level)"),
    "low_suction_level": FaultInfo(
        "low_suction_level", "m", 0.5, 3.0, "0.1 m", ("station", "filtration", "train"),
        "a pump drawing from a sump or tank",
        "source reservoir head pattern lowered by the shift",
        magnitude_def="mean source level during the fault below the minimum operating level, m; truths are "
                      "capped per plant by truth_m_max (intake submergence and NPSH kept)"),
    "air_entrainment": FaultInfo(
        "air_entrainment", "% gas", 3.0, 6.0, "", ARCH, "a pump", "G-ind only (distractor)", distractor=True,
        magnitude_def="inlet gas volume fraction, %: head x (1 - 2.5 a), power x (1 - a)"),
    "throttled_valve": FaultInfo(
        "throttled_valve", "% Kv", 20.0, 80.0, "5 pp (valve Kv)", ("station", "train"), "a control valve",
        "TCV setting divided by (1 - m/100)^2",
        magnitude_def="reduction of the effective Kv versus the stated characteristic at the actual position, %"),
    "check_valve_passing": FaultInfo(
        "check_valve_passing", "% duty flow", 3.0, 20.0, "20 % (flow)", ("station",),
        "a standby pump behind a check valve",
        "extra CV pipe from the header to the suction node with minor loss K = 2 g A^2 / C_cv^2 (a quadratic "
        "law equal to C_cv sqrt(dH))",
        magnitude_def="backflow through the standby check valve at the reference point (duty pumps running), "
                      "% of the duty flow"),
    "clogged_filter": FaultInfo(
        "clogged_filter", "x rated", 1.3, 3.0, "0.01 bar or 3 %, whichever is larger (as clean-bed dp)",
        ("filtration", "train"), "a media filter",
        "filter TCV loss coefficient multiplied so the clean drop at rated flow is m x rated",
        magnitude_def="clean-bed vessel drop at rated flow and rated temperature at the end of the record "
                      "(irreversible fouling included), relative to the rated new-media drop"),
    "pipe_scaling": FaultInfo(
        "pipe_scaling", "x roughness", 8.0, 50.0, "20 %", ARCH, "a main pipe",
        "pipe D-W roughness set to m x the stated roughness (the .inp's roughness multiplied by m)",
        magnitude_def="main-pipe roughness relative to the stated roughness: a scaled pipe has roughness "
                      "max(realised, m x stated), which is m x stated at every m >= m_min"),
    "leak": FaultInfo(
        "leak", "% station flow", 2.0, 20.0, "20 % (leak flow)", ARCH, "a main pipe",
        "EPANET emitter at the leak junction, coefficient C_L, EMITTER EXPONENT beta",
        magnitude_def="leak flow at the reference point, % of the flow entering the main"),
    "uv_lamp_degraded": FaultInfo(
        "uv_lamp_degraded", "pp", 20.0, 60.0, "3 pp (UV lamp output)", ("train",), "a UV reactor",
        "G-ind only (EPANET has no UV reactor)",
        magnitude_def="lamp output deficit versus a new lamp at the end of the record, pp"),
    "pressure_sensor_fault": FaultInfo(
        "pressure_sensor_fault", "bar", None, None, "0.5 x stated accuracy", ARCH, "a pressure transmitter",
        "sensor layer (generator-independent)",
        magnitude_def="offset, or drift reached at the end of the record, bar; m_min 2x, max 6x stated accuracy"),
    "flow_sensor_fault": FaultInfo(
        "flow_sensor_fault", "% of reading", 1.0, 3.0, "0.25 % of reading (0.5 x stated)", ARCH, "a flowmeter",
        "sensor layer (generator-independent)",
        magnitude_def="gain error (offset) or gain drift reached at the end of the record, % of reading"),
}
PUMP_FAULTS = ("worn_pump", "pump_running_slow", "wrong_impeller_or_trim", "reverse_rotation",
               "blocked_suction_strainer", "air_entrainment", "check_valve_passing")

EQUIVALENCES = [
    dict(members=("pump_running_slow", "wrong_impeller_or_trim"),
         breakers=("tachometer (shaft speed)",),
         note="on units with a VFD (the only hosts of pump_running_slow): identical head, flow, shaft and "
              "electrical power at a given hydraulic speed x trim (same load, so same motor and drive "
              "efficiency); slip differs negligibly"),
    dict(members=("worn_pump", "check_valve_passing"),
         breakers=("duty rotation (the recirculation moves with the standby pump, wear stays)",
                   "pump-off pressure hold with the discharge valve shut (decays only with a passing valve)",
                   "per-pump flowmeters"),
         note="both recirculate flow the duty pump has already pumped (wear inside the pump, a passing valve "
              "through the standby unit): station flow falls against the header head and wire-to-water "
              "efficiency drops. Wear shifts the head curve to lower flow by the leakage, so its head deficit "
              "grows with flow and its efficiency loss is largest at part load"),
    dict(members=("throttled_valve", "pipe_scaling"),
         breakers=("a valve step (the valve loss changes with position, the pipe loss does not)",
                   "a pressure tap between the main and the valve"),
         note="both add a near-quadratic loss at a fixed valve position"),
    dict(members=("low_suction_level", "worn_pump", "pump_running_slow"),
         breakers=("suction pressure", "sump level"),
         note="all lower the discharge head when only downstream sensors exist"),
    dict(members=("low_suction_level", "blocked_suction_strainer"),
         breakers=("sump level", "a flow change (the strainer loss is quadratic in flow, the level shift is not)"),
         note="both lower the suction pressure"),
    dict(members=("leak", "flow_sensor_fault"),
         breakers=("a second flowmeter on the other side of the leak", "a reservoir volume balance",
                   "the pressure profile along the main"),
         note="a downstream meter reads low in both cases"),
    dict(members=("uv_lamp_degraded",),
         breakers=("UVT analyser reading (separates water quality from lamp output)",
                   "sensor window cleaning event (separates window fouling from lamp output)"),
         note="the intensity sensor also falls with UVT and window fouling"),
]


@dataclass(frozen=True)
class Fault:
    """One fault instance. ``target``: pump-unit name, filter name, sensor tag (sensor faults)."""

    name: str
    magnitude: float | None = None
    target: str | None = None
    t_start: float | None = None
    ramp_s: float = 0.0
    beta: float | None = None  # leak exponent, drawn U(0.5, 1.0) by the generator
    mode: str = "offset"  # sensor faults: offset | drift
    sign: float = 1.0  # sensor faults: direction


def profile(f: Fault, t):
    """Fraction of the fault magnitude present at times t (0 before onset, linear ramp, then 1)."""
    t = np.asarray(t, float)
    if f.t_start is None:
        return np.ones_like(t)
    if f.ramp_s <= 0:
        return (t >= f.t_start).astype(float)
    return np.clip((t - f.t_start) / f.ramp_s, 0.0, 1.0)


def _unit_index(units, target):
    for i, u in enumerate(units):
        if target is None or u.name == target:
            return i
    raise KeyError(f"no pump unit {target!r}")


def _wear_param(model, m_t):
    """w(t) for a deficit trajectory m(t) (tabulated inversion, monotone)."""
    mmax = float(np.max(m_t)) if np.size(m_t) else 0.0
    if mmax <= 0:
        return np.zeros_like(m_t)
    grid = np.linspace(0.0, mmax, 201)
    wg = w_for_deficit(model, grid)
    return np.interp(m_t, grid, wg)


def _unit_updates(unit, f: Fault, t, z_src=None, z_min_op=None):
    """Condition fields for a pump-unit fault (as per-step arrays)."""
    p = profile(f, t)
    m = (f.magnitude or 0.0) * p
    if f.name == "worn_pump":
        return dict(w=_wear_param(unit.pump, m))
    if f.name == "pump_running_slow":
        if unit.drive is None:
            raise ValueError(f"pump_running_slow: {unit.name} is direct on line; only units on a VFD host it")
        return dict(k_slow=1.0 - m / 100.0)
    if f.name == "wrong_impeller_or_trim":
        return dict(trim=1.0 - m / 100.0)
    if f.name == "blocked_suction_strainer":
        a = unit.suction.area
        return dict(k_block=m * 2.0 * G * a * a / unit.pump.q_s**2)
    if f.name == "air_entrainment":
        return dict(alpha=m / 100.0)
    if f.name == "reverse_rotation":
        return dict(reverse=p > 0)
    raise KeyError(f.name)


def _merge_unit(uc: UnitCondition, upd: dict) -> UnitCondition:
    kw = {}
    for k, v in upd.items():
        old = getattr(uc, k)
        if k == "reverse":
            kw[k] = np.logical_or(old, v)
        elif k in ("k_slow", "trim"):
            kw[k] = np.asarray(old, float) * v
        else:
            kw[k] = np.asarray(old, float) + v
    return replace(uc, **kw)


def level_shift(f: Fault, t, z_src, z_min_op):
    """dz_src(t) for low_suction_level: the mean level over the fault period sits m below z_min_op."""
    p = profile(f, t)
    act = p > 0
    zbar = float(np.mean(np.asarray(z_src, float)[act])) if np.any(act) else float(np.mean(z_src))
    return p * (z_min_op - f.magnitude - zbar)


def sensor_faults(faults, t_end):
    out = []
    for f in faults:
        if f.name in ("pressure_sensor_fault", "flow_sensor_fault"):
            out.append(SensorFault(tag=f.target, mode=f.mode, magnitude=f.sign * float(f.magnitude),
                                   t_start=0.0 if f.t_start is None else f.t_start))
    return out


# ------------------------------------------------------------------------------ reference points


def _calibrate(measure, target, c0, name, tol=1e-10):
    """Find c > 0 with measure(c) = target for a measure proportional to c to first order."""
    c = c0
    for _ in range(60):
        m = measure(c)
        if m <= 0:
            raise ValueError(f"{name}: no flow at the reference point")
        c_new = c * target / m
        if abs(c_new - c) <= tol * c:
            return c_new
        c = c_new
    raise ValueError(f"{name}: calibration did not converge")


def station_condition(st, faults, drv, ref_drv=None):
    """StationCondition, drivers (level shift applied) and sensor faults for a fault list.

    ``ref_drv``: one-step StationDrivers of the reference operating point (needed for
    check_valve_passing and leak)."""
    t = np.asarray(drv.t, float)
    n = t.size
    ucs = [UnitCondition() for _ in st.units]
    cond = dict(valve_k=np.ones(n), scaling=np.zeros(n), c_leak=np.zeros(n), beta_leak=0.75,
                dz_src=np.zeros(n))
    pending = []
    for f in faults:
        if f.name in ("none", "pressure_sensor_fault", "flow_sensor_fault"):
            continue
        if f.name in ("worn_pump", "pump_running_slow", "wrong_impeller_or_trim", "blocked_suction_strainer",
                      "air_entrainment", "reverse_rotation"):
            i = _unit_index(st.units, f.target)
            ucs[i] = _merge_unit(ucs[i], _unit_updates(st.units[i], f, t))
        elif f.name == "low_suction_level":
            cond["dz_src"] = cond["dz_src"] + level_shift(f, t, drv.z_src, st.z_min_op)
        elif f.name == "throttled_valve":
            cond["valve_k"] = cond["valve_k"] * (1.0 - f.magnitude * profile(f, t) / 100.0)
        elif f.name == "pipe_scaling":
            cond["scaling"] = np.maximum(cond["scaling"], f.magnitude * profile(f, t))
        elif f.name in ("check_valve_passing", "leak"):
            pending.append(f)
        else:
            raise KeyError(f"{f.name} cannot be hosted by a pump station")
    c = StationCondition(units=tuple(ucs), **cond)
    for f in pending:
        if ref_drv is None:
            raise ValueError(f"{f.name} needs a reference operating point")
        c = _calibrate_station(st, c, f, ref_drv, t)
    return c, sensor_faults(faults, float(t[-1]))


def _scalar_cond(c: StationCondition, k=0):
    """Take one step of a StationCondition (arrays -> scalars) for a reference solve."""

    def one(v):
        a = np.asarray(v)
        return a.ravel()[k] if a.ndim else v

    units = tuple(UnitCondition(**{fld: one(getattr(u, fld)) for fld in u.__dataclass_fields__}) for u in c.units)
    return replace(c, units=units, valve_k=one(c.valve_k), scaling=one(c.scaling), c_leak=one(c.c_leak),
                   dz_src=0.0)


def _calibrate_station(st, c, f, ref_drv, t):
    p = profile(f, t)
    base = _scalar_cond(c, int(np.argmax(p)) if np.any(p > 0) else 0)
    if f.name == "leak":
        beta = 0.75 if f.beta is None else float(f.beta)

        def meas(cl):
            r = simulate_station(st, ref_drv, replace(base, c_leak=cl, beta_leak=beta))
            return 100.0 * float(r["Q_leak"][0]) / float(r["Q1"][0])

        cl = _calibrate(meas, f.magnitude, 1e-3 * float(st.main1.area), "leak")
        return replace(c, c_leak=np.asarray(c.c_leak, float) + cl * p, beta_leak=beta)
    i = _unit_index(st.units, f.target)
    duty = [j for j in range(len(st.units)) if bool(np.asarray(ref_drv.on)[j].ravel()[0])]
    if i in duty:
        raise ValueError("check_valve_passing: the passing unit must be on standby at the reference point")

    def meas(cc):
        ucs = list(base.units)
        ucs[i] = replace(ucs[i], c_cv=cc)
        r = simulate_station(st, ref_drv, replace(base, units=tuple(ucs)))
        back = -float(r[f"{st.units[i].name}.q"][0])
        duty_q = sum(float(r[f"{st.units[j].name}.q"][0]) for j in duty)
        return 100.0 * back / duty_q

    cc = _calibrate(meas, f.magnitude, 1e-3 * float(st.units[i].discharge.area), "check_valve_passing")
    ucs = list(c.units)
    ucs[i] = replace(ucs[i], c_cv=np.asarray(ucs[i].c_cv, float) + cc * p)
    return replace(c, units=tuple(ucs))


def clog_factor(fl, m, q_r, t_r, m_irr=0.0):
    """clogged_filter: factor c on the Kozeny-Carman clean-bed term such that the clean vessel drop at
    rated flow ``q_r`` and rated temperature ``t_r``, with irreversible deposit ``m_irr`` (kg/m2), is
    m x the rated new-media drop. The underdrain term is unchanged."""
    kc = fl.r_kc * float(viscosity(t_r)) * q_r
    ku = fl.k_u * q_r**2
    c = (m * (kc + ku) - ku) / (kc * (1.0 + fl.a_dep * m_irr))
    if not c > 1.0:
        raise ValueError(f"clogged_filter m={m}: {fl.name}'s fouling at the record end already reaches it")
    return c


def clean_bed_ratio(fl, q_r, t_r, m_irr=0.0, clog=1.0):
    """Clean vessel drop at rated flow and temperature with deposit m_irr and factor clog, / rated drop."""
    mu = float(viscosity(t_r))
    return float(fl.clean_dp(q_r, mu, m_irr, clog) / fl.clean_dp(q_r, mu))


def _clog_trajectory(f, t, c):
    """Per-step clean-bed factor of a clogged_filter fault whose factor at the record end is ``c``."""
    p = profile(f, t)
    if not p[-1] > 0:
        raise ValueError("clogged_filter must be present at the end of the record (its magnitude is defined there)")
    return 1.0 + (c - 1.0) * p / p[-1]


def _m_irr_needed(name, m_irr_end, key):
    if m_irr_end is None:
        raise ValueError(f"{name} needs the irreversible deposit at the record end (m_irr_end); "
                         "use simulate_filtration_faults / simulate_train_faults, which make it self-consistent")
    return float(m_irr_end[key]) if isinstance(m_irr_end, dict) else float(m_irr_end)


def filtration_condition(pl, faults, drv, ref_drv=None, rated=None, m_irr_end=None):
    """FiltrationCondition and sensor faults. ``rated``: {filter name: (q_rated m3/s, t_rated C)};
    ``m_irr_end``: {filter name: irreversible deposit at the record end, kg/m2} (needed by clogged_filter,
    whose magnitude is the clean-bed ratio at the record end, fouling included)."""
    t = np.asarray(drv.t, float)
    n = t.size
    nf = len(pl.filters)
    uc = UnitCondition()
    clog = [np.ones(n) for _ in range(nf)]
    rough = np.zeros(n)
    dz = np.zeros(n)
    pending = []
    for f in faults:
        if f.name in ("none", "pressure_sensor_fault", "flow_sensor_fault"):
            continue
        if f.name in ("worn_pump", "pump_running_slow", "wrong_impeller_or_trim", "blocked_suction_strainer",
                      "air_entrainment", "reverse_rotation"):
            if pl.feed_unit is None:
                raise KeyError(f"{f.name}: no feed pump")
            uc = _merge_unit(uc, _unit_updates(pl.feed_unit, f, t))
        elif f.name == "low_suction_level":
            if pl.feed_mode != "pump":
                raise KeyError("low_suction_level needs a feed pump")
            dz = dz + level_shift(f, t, drv.z_src, pl.z_min_op)
        elif f.name == "clogged_filter":
            j = [fl.name for fl in pl.filters].index(f.target)
            fl = pl.filters[j]
            q_r, t_r = rated[fl.name]
            c_end = clog_factor(fl, f.magnitude, q_r, t_r, _m_irr_needed(f.name, m_irr_end, fl.name))
            clog[j] = clog[j] * _clog_trajectory(f, t, c_end)
        elif f.name == "pipe_scaling":
            rough = np.maximum(rough, f.magnitude * profile(f, t))
        elif f.name == "leak":
            pending.append(f)
        else:
            raise KeyError(f"{f.name} cannot be hosted by a filtration stage")
    c = FiltrationCondition(unit=uc, clog=tuple(clog), scaling=rough, dz_src=dz)
    for f in pending:
        beta = 0.75 if f.beta is None else float(f.beta)
        p = profile(f, t)
        k = int(np.argmax(p)) if np.any(p > 0) else 0
        ucs = {fld: (np.asarray(getattr(uc, fld)).ravel()[k] if np.ndim(getattr(uc, fld)) else getattr(uc, fld))
               for fld in uc.__dataclass_fields__}
        base = replace(c, unit=UnitCondition(**ucs), clog=tuple(float(np.asarray(x).ravel()[k]) for x in clog),
                       scaling=float(rough[k]), dz_src=0.0)

        def meas(cl, base=base, beta=beta):
            r = simulate_filtration(pl, ref_drv, replace(base, c_leak=cl, beta_leak=beta))
            return 100.0 * float(r["Q_leak"][0]) / float(r["Q_feed"][0])

        cl = _calibrate(meas, f.magnitude, 1e-3 * float(pl.feed1.area), "leak")
        c = replace(c, c_leak=cl * p, beta_leak=beta)
    return c, sensor_faults(faults, float(t[-1]))


def train_condition(tr, faults, drv, ref_drv=None, rated=None, lamp_hours_end=None, m_irr_end=None):
    """TrainCondition and sensor faults. ``rated``: (q_rated, t_rated) of the filter;
    ``lamp_hours_end``: lamp age at the end of the record (for uv_lamp_degraded); ``m_irr_end``: the
    filter's irreversible deposit at the record end, kg/m2 (for clogged_filter)."""
    t = np.asarray(drv.t, float)
    n = t.size
    uc = UnitCondition()
    kw = dict(clog=np.ones(n), scaling=np.zeros(n), valve_k=np.ones(n), lamp_k=np.ones(n), dz_src=np.zeros(n))
    pending = []
    for f in faults:
        if f.name in ("none", "pressure_sensor_fault", "flow_sensor_fault"):
            continue
        if f.name in ("worn_pump", "pump_running_slow", "wrong_impeller_or_trim", "blocked_suction_strainer",
                      "air_entrainment", "reverse_rotation"):
            uc = _merge_unit(uc, _unit_updates(tr.unit, f, t))
        elif f.name == "low_suction_level":
            kw["dz_src"] = kw["dz_src"] + level_shift(f, t, drv.z_src, tr.z_min_op)
        elif f.name == "clogged_filter":
            fl = tr.filt
            q_r, t_r = rated
            c_end = clog_factor(fl, f.magnitude, q_r, t_r, _m_irr_needed(f.name, m_irr_end, fl.name))
            kw["clog"] = kw["clog"] * _clog_trajectory(f, t, c_end)
        elif f.name == "throttled_valve":
            kw["valve_k"] = kw["valve_k"] * (1.0 - f.magnitude * profile(f, t) / 100.0)
        elif f.name == "pipe_scaling":
            kw["scaling"] = np.maximum(kw["scaling"], f.magnitude * profile(f, t))
        elif f.name == "uv_lamp_degraded":
            l_age = float(tr.uv.lamp_output(lamp_hours_end))
            k = (1.0 - f.magnitude / 100.0) / l_age
            kw["lamp_k"] = kw["lamp_k"] * (1.0 - (1.0 - k) * profile(f, t))
        elif f.name == "leak":
            pending.append(f)
        else:
            raise KeyError(f"{f.name} cannot be hosted by a treatment train")
    c = TrainCondition(unit=uc, **kw)
    for f in pending:
        beta = 0.75 if f.beta is None else float(f.beta)
        p = profile(f, t)
        k = int(np.argmax(p)) if np.any(p > 0) else 0

        def one(v, k=k):
            a = np.asarray(v)
            return a.ravel()[k] if a.ndim else v

        base = replace(c, unit=UnitCondition(**{fld: one(getattr(uc, fld)) for fld in uc.__dataclass_fields__}),
                       **{key: one(val) for key, val in kw.items() if key != "dz_src"}, dz_src=0.0)

        def meas(cl, base=base, beta=beta):
            r = simulate_train(tr, ref_drv, replace(base, c_leak=cl, beta_leak=beta))
            return 100.0 * float(r["Q_leak"][0]) / float(r["Q1"][0])

        cl = _calibrate(meas, f.magnitude, 1e-3 * float(tr.pipe3.area), "leak")
        c = replace(c, c_leak=cl * p, beta_leak=beta)
    return c, sensor_faults(faults, float(t[-1]))


def _self_consistent(build, simulate, names, m0, tol, max_iter, needed):
    """Iterate the record-end irreversible deposit until the clogged_filter calibration and the
    simulated fouling agree (the map is a strong contraction: a clogged filter takes a little less
    flow and so collects a little less deposit)."""
    m_irr = dict(m0)
    for _ in range(max_iter):
        cond, sf = build(m_irr)
        res = simulate(cond)
        if not needed:
            return cond, sf, res
        new = {k: float(res[f"{k}.M_irr"][-1]) for k in names}
        if all(abs(new[k] - m_irr[k]) <= tol * (1.0 + abs(m_irr[k])) for k in names):
            return cond, sf, res
        m_irr = new
    raise ValueError("clogged_filter: record-end fouling did not converge")


def simulate_filtration_faults(pl, faults, drv, ref_drv=None, rated=None, *, M0=(), M_irr0=(), tol=1e-10,
                               max_iter=30, **sim_kw):
    """Condition, sensor faults and simulation of a faulted filtration stage, with clogged_filter
    calibrated self-consistently at the record end (its magnitude includes the fouling simulated there)."""
    from .filtration import simulate_filtration as _sim

    names = [fl.name for fl in pl.filters]
    m0 = {k: (float(M_irr0[j]) if j < len(M_irr0) else 0.0) for j, k in enumerate(names)}

    def build(m_irr):
        c, sf = filtration_condition(pl, faults, drv, ref_drv, rated, m_irr_end=m_irr)
        return replace(c, M0=tuple(M0), M_irr0=tuple(M_irr0)), sf

    return _self_consistent(build, lambda c: _sim(pl, drv, c, **sim_kw), names, m0, tol, max_iter,
                            any(f.name == "clogged_filter" for f in faults))


def simulate_train_faults(tr, faults, drv, ref_drv=None, rated=None, lamp_hours_end=None, *, M0=0.0, M_irr0=0.0,
                          tol=1e-10, max_iter=30, **sim_kw):
    """As ``simulate_filtration_faults``, for the treatment train."""
    from .train import simulate_train as _sim

    name = tr.filt.name

    def build(m_irr):
        c, sf = train_condition(tr, faults, drv, ref_drv, rated, lamp_hours_end, m_irr_end=m_irr[name])
        return replace(c, M0=float(M0), M_irr0=float(M_irr0)), sf

    return _self_consistent(build, lambda c: _sim(tr, drv, c, **sim_kw), [name], {name: float(M_irr0)}, tol,
                            max_iter, any(f.name == "clogged_filter" for f in faults))


# ------------------------------------------------------------------------ per-plant truth maxima

T_LIMIT_C = 22.0  # warmest water of the benchmark records (highest vapour pressure)
Q_LIMIT = 1.3  # pump flow for the NPSH checks, x catalogue BEP flow at no-slip speed


def _npsh_terms(unit, t_c=T_LIMIT_C, p_atm=P_ATM):
    """(flow m3/s, NPSH3 m, suction loss m, atmospheric-less-vapour head + velocity head m) of a pump set
    at Q_LIMIT x BEP flow and its no-slip speed at the nominal frequency."""
    pump = unit.pump
    r = float(unit.motor.n_sync(unit.motor.f_nom)) / pump.n_ref
    q = Q_LIMIT * r * pump.q_s
    rho = float(density(t_c))
    nu = float(kinematic_viscosity(t_c))
    ctx = Ctx(nu=nu, k_block=0.0)
    h_s = float(unit.suction_loss(q, ctx)[0])
    v = q / unit.suction.area
    head = (p_atm - float(vapour_pressure(t_c))) / (rho * G) + v * v / (2.0 * G)
    return q, float(pump.npsh3(q, r)), h_s, head


def level_limit(unit, t_c=T_LIMIT_C, p_atm=P_ATM) -> float:
    """Lowest source level (m) at which a pump set stays inside opsim's validated regime: its intake
    keeps the ANSI/HI 9.8 minimum submergence (``unit.z_intake_min``), the suction stays flooded (level
    above the impeller eye) and NPSHa >= 1.5 NPSH3 (no cavitation head drop) at 1.3 x the BEP flow,
    no-slip speed and 22 C water."""
    q, n3, h_s, head = _npsh_terms(unit, t_c, p_atm)
    z_npsh = unit.z_eye + CAV_ONSET * n3 + h_s - head
    return max(float(unit.z_intake_min), float(unit.z_eye), z_npsh)


def truth_m_max(name, units=(), z_min_op=None, z_src=None) -> float:
    """Largest magnitude a *truth* of fault ``name`` may take on a plant (hypotheses are still fitted up
    to the vocabulary maximum). Physical caps (sealed appendix A5.1):

    * low_suction_level: the lowest level during the fault, z_min_op - m - (mean - min of the source
      variation ``z_src``), stays at or above every running unit's ``level_limit``;
    * blocked_suction_strainer: at the minimum operating level the extra loss m (Q/Q_bep)^2 at 1.3 x
      the BEP flow keeps NPSHa >= 1.5 NPSH3 (``units``: the unit carrying the strainer).
    Other faults: the vocabulary maximum."""
    info = VOCABULARY[name]
    m = info.m_max
    if name == "low_suction_level":
        z = np.asarray(z_src, float)
        dip = float(np.mean(z) - np.min(z))
        return min(m, float(z_min_op) - dip - max(level_limit(u) for u in units))
    if name == "blocked_suction_strainer":
        caps = []
        for u in units:
            q, n3, h_s, head = _npsh_terms(u)
            npsha = float(z_min_op) - h_s - u.z_eye + head
            caps.append((npsha - CAV_ONSET * n3) / (q / u.pump.q_s) ** 2)
        return min(m, min(caps))
    return m


@dataclass(frozen=True)
class CandidateList:
    included: tuple
    excluded: dict = field(default_factory=dict)


def candidates(archetype: str, features: dict) -> CandidateList:
    """Vocabulary faults a plant can host (``features``: flags such as has_standby, has_uv,
    has_valve, has_filter, has_pump, has_vfd, has_strainer, has_pressure_tx, has_flowmeter)."""
    inc, exc = [], {}
    need = {
        "pump_running_slow": ("has_vfd", "no pump on a variable-speed drive (a direct-on-line motor cannot run "
                                         "3-15 % slow)"),
        "check_valve_passing": ("has_standby", "no standby pump behind a check valve"),
        "uv_lamp_degraded": ("has_uv", "no UV reactor in this plant"),
        "throttled_valve": ("has_valve", "no control or throttling valve"),
        "clogged_filter": ("has_filter", "no media filter"),
        "blocked_suction_strainer": ("has_strainer", "no suction strainer"),
        "pressure_sensor_fault": ("has_pressure_tx", "no pressure transmitter"),
        "flow_sensor_fault": ("has_flowmeter", "no flowmeter"),
        "low_suction_level": ("has_pump", "no pump drawing from a sump or tank"),
    }
    for name, info in VOCABULARY.items():
        if archetype not in info.hosts:
            exc[name] = f"not hosted by a {archetype}"
            continue
        if name in PUMP_FAULTS and name != "check_valve_passing" and not features.get("has_pump", True):
            exc[name] = "no pump in this plant"
            continue
        if name in need and not features.get(need[name][0], False):
            exc[name] = need[name][1]
            continue
        inc.append(name)
    return CandidateList(tuple(inc), exc)
