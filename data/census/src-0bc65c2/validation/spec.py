"""Task specification consumed by the validation engine, and the A6 constants of the sealed appendix.

A generator hands the engine a ``TaskSpec``: the truth plant (an opsim object), its drivers, the truth
faults and condition, the historian tag list with the task-level sensor realisations, the answer keys
and their truth values. The estimators never read the truth fields: the oracle reads the documented
plant, the generator's priors and forms; the reference estimators read only ``doc`` (what plant.md and
tables/ state), the data and the known operating log.

Everything numeric that the pre-registration leaves to the sealed specification (plausible ranges,
tolerance floors, the steady-bin rule, Monte Carlo sizes and the Delta-chi2 thresholds) is defined here
once and cited in sealed/APPENDIX.md A6.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np


class EstimatorFailure(RuntimeError):
    """An estimator's model cannot evaluate this draw: a property of the draw, not a code bug (no steady interval, no
    admissible sensor-fault onset, an EPANET curve its parameters make invalid). Like ``opsim.roots.ConvergenceError``
    it rejects the draw as rule 'error' (``generators.scheduler.estimator_error``); any other exception from a job
    stops the unit instead (review of 2026-09-26, finding 7)."""


# ------------------------------------------------------------------------------------------------ A6 rules

# PREREGISTRATION 6.3 (Asimov screen) and 6.3 Monte Carlo confirmation
ASIMOV_CONSISTENT = 1.0  # Asimov Delta-chi2 below this: consistent
ASIMOV_EXCLUDED = 60.0  # above this: excluded; in [1, 60]: the draw is rejected
MC_CONSISTENT = 10.0  # realisation verdict: candidates within this Delta-chi2 of the best
N_REALISATIONS = 200  # oracle Monte Carlo (PREREGISTRATION 6.3, 6.4)
MC_MAX_ITER = 60  # at most this many Levenberg-Marquardt iterations per Monte Carlo refit (to the Gauss-Newton test)
MC_COLD_MARGIN = 30.0  # F3: hypotheses within this (x c_hat) of the best warm refit also get a cold refit
ORACLE_PASS = 0.95
REFERENCE_PASS = 0.90
NAIVE_FAIL = 0.70
CHI2_RED_BAND = (0.8, 1.25)  # median reduced chi-square of the truth hypothesis (6.2)
DET_W = 0.20  # determinable if the median 95 % interval width <= 0.20 (U - L)
NONDET_W = 0.50  # not determinable if >= 0.50 (U - L)
RANGE_RULE = 0.35  # a determinable key is kept only if 2 tol <= 0.35 (U - L)
TOL_INFO_RULE = True  # a determinable key is kept only if its median 95 % half-width <= tol (A6.9 finding 7:
# proposed to the owner; tol stays max(3 SD, floor) as PREREGISTRATION 6.4 states)
PROFILE_95 = 3.841458820694124  # chi2(1) 95 % quantile
PROFILE_90 = 2.705543454095404  # chi2(1) 90 % quantile
# reference selection rules (PREREGISTRATION 6.5)
RA_DCHI2 = 9.0  # R-a: a hypothesis is preferred over a simpler one only if it improves chi2 by >= 9
RB_DAIC = 2.0  # R-b: AIC, 2-unit rule
R2_DAIC = 2.0  # R2: consistent set within 2 AIC of the best
R2_SHARE = 0.5  # ... in at least 50 % of realisations

# steady bins (A6): export samples grouped into bins of fixed length aligned with the record start
BIN_S = {60: 900, 300: 3600, 900: 3600}  # export interval (s) -> bin length (s)
MIN_SAMPLES = 3  # a tag contributes a bin only with at least this many valid samples in it
MAX_BINS = None  # every steady bin enters a fit (review finding 9); an int caps them (keys' bins first, then an
# even spread) and the Delta-chi2 thresholds would then have to be restated for the bin count
HAMPEL_HALF = 3  # reference cleaning: Hampel window half-width (samples)
HAMPEL_K = 4.0  # ... and threshold in scaled MADs

# ----------------------------------------------------------------------------------- plausible ranges (A6)

RANGES = {
    # F1
    "head_deficit_bep_pp": (-10.0, 30.0),
    "wire_to_water_efficiency_pct": (20.0, 90.0),
    "extra_energy_mwh_per_yr": (0.0, 1000.0),
    # F2
    "hours_to_trigger": (0.0, 240.0),
    "clean_bed_dp_bar": (0.0, 1.0),
}
UNITS = {
    "head_deficit_bep_pp": "pp", "wire_to_water_efficiency_pct": "%", "extra_energy_mwh_per_yr": "MWh/yr",
    "hours_to_trigger": "h", "clean_bed_dp_bar": "bar",
}
# magnitude ranges for F3 identified answers: [0, vocabulary maximum] (sensor faults: signed, in their unit)
MAGNITUDE_RANGE = {
    "worn_pump": (0.0, 30.0), "pump_running_slow": (0.0, 15.0), "wrong_impeller_or_trim": (0.0, 15.0),
    "blocked_suction_strainer": (0.0, 3.0), "low_suction_level": (0.0, 3.0), "throttled_valve": (0.0, 80.0),
    "check_valve_passing": (0.0, 20.0), "clogged_filter": (1.0, 3.0), "pipe_scaling": (1.0, 50.0),
    "leak": (0.0, 20.0), "uv_lamp_degraded": (0.0, 60.0), "air_entrainment": (0.0, 6.0),
}
BOOLEAN_THRESHOLDS = {"deterioration_real": 2.0, "fouling_real": 0.05}

# ------------------------------------------------------------------------------------------- floors (6.4, A5.1)


def floor_for(key: str, truth: float, extra: dict | None = None) -> float:
    """Tolerance floor of a numeric key in its own unit (PREREGISTRATION 6.4; A5.1 for the fault
    magnitudes it does not name). ``extra``: per-task values the floor needs (rated drop, accuracy)."""
    extra = extra or {}
    a = abs(float(truth))
    if key == "head_deficit_bep_pp" or key == "worn_pump":
        return 1.0
    if key == "wire_to_water_efficiency_pct":
        return 2.0
    if key == "extra_energy_mwh_per_yr":
        return 0.10 * a
    if key.startswith("hours_to_trigger"):
        return max(0.10 * a, 3.0)
    if key == "clean_bed_dp_bar":
        return max(0.01, 0.03 * a)
    if key == "throttled_valve":
        return 5.0
    if key in ("leak", "check_valve_passing", "pipe_scaling"):
        return 0.20 * a
    if key in ("pump_running_slow", "wrong_impeller_or_trim"):
        return 1.0
    if key == "uv_lamp_degraded":
        return 3.0
    if key == "blocked_suction_strainer":
        return max(0.1, 0.2 * a)
    if key == "low_suction_level":
        return 0.1
    if key == "clogged_filter":
        rated_bar = extra.get("rated_dp_bar")
        return max(0.03 * a, 0.01 / rated_bar * 1.0) if rated_bar else 0.03 * a
    if key in ("pressure_sensor_fault", "flow_sensor_fault"):
        return 0.5 * float(extra["accuracy"])
    if key == "air_entrainment":
        return 0.5
    raise KeyError(f"no tolerance floor for {key!r}")


# --------------------------------------------------------------------------------------------- task spec


@dataclass(frozen=True)
class KeySpec:
    """One answer key (INTERFACE task.json): kind, unit and plausible range; ``target`` names the
    component the key refers to (a pump unit, a filter); ``options`` for choices and sets."""

    name: str
    kind: str  # estimate | estimate_or_undetermined | boolean | choice | set | diagnosis
    unit: str = ""
    range: tuple | None = None
    options: tuple = ()
    target: str | None = None


@dataclass(frozen=True)
class Measurement:
    """A resolving option (F3) or a candidate added sensor (F4): extra instruments at their stated
    accuracy, and optionally an experiment (extra steady points with changed operating inputs, e.g. a
    valve step, a duty rotation or a second speed)."""

    name: str
    sensors: tuple = ()  # opsim SensorSpec, logged over the same record
    experiment: dict | None = None  # {"u_valve": x} | {"on": {...}} | {"f": {...}}: overrides at extra points


@dataclass
class TaskSpec:
    """Everything the validation engine needs about one task (one draw of a cell)."""

    task_id: str
    family: str  # F1 | F2 | F3 | F4
    generator: str  # G-ind | G-epa
    archetype: str  # station | filtration | train
    plant: object  # opsim plant (truth)
    info: dict  # design info (catalogues, fits, nominal values, rated filter flows)
    drivers: object  # truth drivers on the simulation grid (1-min)
    faults: list  # truth faults (opsim.faults.Fault)
    cond: object  # truth condition
    sensors: tuple  # opsim SensorSpec, the historian tag list
    sensor_reals: dict  # task-level SensorRealisation per tag (shared by every realisation)
    hist: object  # opsim.historian.HistorianConfig
    keys: dict  # name -> KeySpec
    truth: dict = field(default_factory=dict)  # name -> truth value (generator)
    stratum: str | None = None  # F3 stratum
    candidates: tuple = ()  # F3 candidate fault names (after exclusions)
    excluded: dict = field(default_factory=dict)
    resolving: tuple = ()  # F3 resolving options (Measurement)
    ref_drivers: object = None  # one-step drivers of the reference operating point (A5.1)
    rated: object = None  # filter rated (q, T): dict per filter (filtration) or tuple (train)
    stated: dict = field(default_factory=dict)  # stated constants plant.md gives (e.g. an unlogged level)
    certificate: dict = field(default_factory=dict)  # unit name -> certificate points, if plant.md has one
    f4: dict = field(default_factory=dict)  # F4: quantities, X, test definition, candidate sensors
    f2: dict = field(default_factory=dict)  # F2: trigger dp, future inputs, reference flow
    f1: dict = field(default_factory=dict)  # F1: target unit and the truth wear trajectory (d0, d1)
    seed: int = 0  # realisation seed base
    sim: object = None  # truth SimResult (cached)

    @property
    def t_end(self) -> float:
        t = np.asarray(self.drivers.t, float)
        return float(t[-1] + (t[1] - t[0] if t.size > 1 else 60.0))

    def tag(self, name):
        for s in self.sensors:
            if s.tag == name:
                return s
        raise KeyError(name)

    def realisation_rng(self, k: int) -> np.random.Generator:
        """Generator of bundle realisation k (1-based): data noise and historian artefacts only."""
        return np.random.default_rng([int(self.seed), 7919, int(k)])
