"""Validation engine: known-answer cases (the task statement's list) and the rules of PREREGISTRATION 6.3-6.6.

The cases that fit a whole task (Asimov screens of 12-20 hypotheses, exact profiles, Monte Carlo) take
25 s to a few minutes each and are marked slow, except the F4 case."""

import numpy as np
import pytest

from opsim.faults import Fault
from opsim.sensors import SensorSpec
from validation.diagnosis import asimov_screen, label_of, resolves, verdict
from validation.engine import NONE, Hyp
from validation.fixtures import station_task
from validation.grade import grade_diagnosis, grade_number
from validation.keys import key_statistics
from validation.pipeline import ORACLE, TaskContext
from validation.spec import Measurement, floor_for

CANDS = ["none", "worn_pump", "pump_running_slow", "wrong_impeller_or_trim", "reverse_rotation",
         "blocked_suction_strainer", "low_suction_level", "air_entrainment", "throttled_valve", "check_valve_passing",
         "pipe_scaling", "leak", "pressure_sensor_fault", "flow_sensor_fault"]


def _screen(task):
    return asimov_screen(TaskContext(task), ORACLE, stratum=task.stratum)


# ------------------------------------------------------------------------------------------- F3 labels


@pytest.mark.slow
def test_no_fault_case_is_labelled_no_fault():
    """A healthy single-pump station with flow on both sides of the main, header, suction pressure and
    power: every candidate (distractors, sensor faults and the leak included) is excluded."""
    task = station_task(41, [], n_units=1, n_duty=1, days=1.0, stratum="no_fault", candidates=CANDS,
                        sensor_kw=dict(suction=True, flow2=True))
    scr = _screen(task)
    assert scr.label == "no_fault", scr.dchi2
    assert not scr.reasons
    assert all(d > 60.0 for h, d in scr.dchi2.items() if h != NONE)


@pytest.mark.slow
def test_single_fault_is_identified_with_its_magnitude():
    task = station_task(41, [Fault("leak", 6.0, beta=0.7)], n_units=1, n_duty=1, days=1.0, stratum="single",
                        candidates=CANDS, sensor_kw=dict(suction=True, flow2=True))
    scr = _screen(task)
    assert scr.label == "identified" and scr.faults == ("leak",), scr.dchi2
    assert not scr.reasons
    pr, fit = scr.fits[scr.truth]
    assert fit.theta[pr.space.index("leak")] == pytest.approx(6.0, abs=0.3)


@pytest.mark.slow
def test_slow_versus_trim_is_ambiguous_without_a_tachometer_and_a_tachometer_resolves_it():
    """A5.2: on a VFD pump, running slow and a trimmed impeller give the same head, flow and power; only
    the shaft speed separates them. Suction pressure does not."""
    task = station_task(31, [Fault("pump_running_slow", 6.0, "P1")], n_units=1, n_duty=1, vfd=True, days=1.0,
                        stratum="ambiguous", candidates=["none", "worn_pump", "pump_running_slow",
                                                         "wrong_impeller_or_trim", "throttled_valve", "pipe_scaling"])
    ctx = TaskContext(task)
    scr = asimov_screen(ctx, ORACLE, stratum="ambiguous")
    assert scr.label == "ambiguous"
    assert set(scr.faults) == {"pump_running_slow", "wrong_impeller_or_trim"}
    assert not scr.reasons
    tach = Measurement("tachometer", sensors=(SensorSpec("ST-410", "speed", "P1.n", (0.0, 3600.0), decimals=1),))
    suc = Measurement("suction_pressure", sensors=(SensorSpec("PT-211", "pressure", "P1.H_suc", (-1.0, 4.0),
                                                              z_mount=task.plant.units[0].z_eye, decimals=4),))
    assert resolves(ctx, ORACLE, scr, tach)
    assert not resolves(ctx, ORACLE, scr, suc)


# --------------------------------------------------------------------------------------- F1 and F4 keys


def _f1_efficiency_interval(power, pressure):
    from validation.diagnosis import fit_hypothesis
    from validation.engine import profile_exact, profile_linear
    from validation.keys import F1Keys
    from validation.validate_f1 import KEY_RANGES, _gradient, _must

    task = station_task(23, n_units=1, n_duty=1, vfd=False, days=2, family="F1", switching=False,
                        f1=dict(target="P1", d0=4.0, d1=9.0),
                        sensor_kw=dict(power=power, header=pressure, suction=pressure))
    ctx = TaskContext(task, must=_must(task))
    model = ctx.model(ORACLE)
    model.f1 = {"target": "P1"}
    model, obs = ctx.prepare(ORACLE, None)
    pr, fit = fit_hypothesis(model, obs, NONE, "oracle", 0.0, task.t_end)
    keys = F1Keys(ctx, model, "P1")
    key = "wire_to_water_efficiency_pct"
    g0, grad = _gradient(keys, fit.theta, ctx.asimov_samples)
    lin = profile_linear(fit, pr.space, grad[key], g0[key], KEY_RANGES[key])
    lo, hi = profile_exact(pr, fit, lambda Th: keys.values(Th, NONE, ctx.asimov_samples, which=key)[key], g0[key],
                           KEY_RANGES[key], guess=lin)
    L, U = KEY_RANGES[key]
    return lo, hi, (hi - lo) / (U - L), g0[key], task.truth[key]


@pytest.mark.slow
def test_efficiency_without_a_power_meter_is_only_bounded_by_the_prior():
    """With a power meter the wire-to-water efficiency is determined to about +-1 pp (W <= 0.2, estimate
    within the 2 pp floor). Without one (and without pressures) the interval is several times wider: the
    flow and the stated system still pin the operating point, so the wear, and the grade-2B acceptance
    in the as-built prior bounds the pump's power characteristic, so it stays below half the plausible
    range (A6 finding 3: under the A2 prior this key is weakly determinable, not undeterminable). The
    truth lies inside the wide interval."""
    lo_p, hi_p, w_p, est, truth = _f1_efficiency_interval(power=True, pressure=True)
    assert w_p <= 0.2 and abs(est - truth) <= 2.0
    lo_n, hi_n, w_n, _, truth_n = _f1_efficiency_interval(power=False, pressure=False)
    assert w_n >= 3.0 * w_p
    assert lo_n <= truth_n <= hi_n


def test_f4_valve_kv_needs_a_tap_before_the_valve():
    """F4 on a station with an unknown wear and an unknown valve throttling: from one steady point the valve
    Kv is not determinable (valve loss and main friction trade off); a pressure tap between the main and
    the valve is the one candidate that makes it determinable, and a second point (a valve step) helps.
    Fisher and Monte Carlo agree; the references agree; the naive rule fails."""
    from validation.f4 import F4Spec, grade_f4, validate_f4

    task = station_task(61, [Fault("worn_pump", 8.0, "P1"), Fault("throttled_valve", 30.0)], n_units=1, n_duty=1,
                        days=0.2, family="F4", sensor_kw=dict(power=True))
    info = task.info
    pt = dict(on=[True], f=[50.0], x=info["x_nom"], z_src=0.5 * (info["z_min"] + info["z_max"]), z_res=info["z_res"],
              T=15.0, minutes=60.0)
    u = task.plant.units[0]
    cands = (Measurement("pressure_before_valve", sensors=(SensorSpec("PT-301", "pressure", "H_vin", (0.0, 10.0),
                                                                      decimals=4),)),
             Measurement("tachometer", sensors=(SensorSpec("ST-410", "speed", "P1.n", (0.0, 3600.0), decimals=1),)),
             Measurement("suction_pressure", sensors=(SensorSpec("PT-211", "pressure", "P1.H_suc", (-1.0, 4.0),
                                                                 z_mount=u.z_eye, decimals=4),)))
    spec = F4Spec(points=[pt], unknowns=Hyp((("worn_pump", "P1"), ("throttled_valve", None))),
                  quantities={"pump_head_deficit": {"param": "worn_pump@P1"},
                              "valve_kv": {"param": "throttled_valve", "affine": (1.0, -0.01)},
                              "pump_efficiency": {"derived": "efficiency", "unit_name": "P1"}},
                  X=5.0, target="valve_kv", second_point=dict(pt, x=max(info["x_nom"] - 0.25, 0.35)), candidates=cands,
                  direct={"pump_efficiency": ("FT-101", "PT-101", "JT-310"), "pump_head_deficit": ("FT-101", "PT-101")})
    task.f4 = dict(spec=spec)
    res = validate_f4(task, n_mc=60, log=lambda *a: None)
    assert not res.rejections, res.rejections
    assert res.truth == dict(determinable_set=["pump_efficiency"], best_added_sensor="pressure_before_valve",
                             two_point_test_helps=True)
    assert grade_f4(res.answers["R-a"], res.truth) and grade_f4(res.answers["R-b"], res.truth)
    assert grade_f4(res.answers["R2"], res.truth)
    assert not grade_f4(res.answers["naive"], res.truth)


# ------------------------------------------------------------------------------------ tolerance rules


def test_tolerance_floors_of_section_6_4():
    assert floor_for("head_deficit_bep_pp", 7.0) == 1.0
    assert floor_for("wire_to_water_efficiency_pct", 60.0) == 2.0
    assert floor_for("extra_energy_mwh_per_yr", 50.0) == pytest.approx(5.0)
    assert floor_for("hours_to_trigger_F1", 20.0) == 3.0 and floor_for("hours_to_trigger_F1", 80.0) == 8.0
    assert floor_for("clean_bed_dp_bar", 0.2) == pytest.approx(0.01) and floor_for("clean_bed_dp_bar", 0.5) == 0.015
    assert floor_for("throttled_valve", 35.0) == 5.0
    assert floor_for("leak", 6.0) == pytest.approx(1.2)
    assert floor_for("pressure_sensor_fault", 0.08, {"accuracy": 0.025}) == pytest.approx(0.0125)
    assert floor_for("pump_running_slow", 6.0) == 1.0 and floor_for("uv_lamp_degraded", 30.0) == 3.0


def test_tolerance_is_the_larger_of_three_sd_and_the_floor_and_determinability_bands():
    rng = np.random.default_rng(0)
    est = 7.0 + rng.normal(0, 0.05, 200)  # tiny spread: the floor wins
    st = key_statistics("head_deficit_bep_pp", 7.0, est, np.full(200, 2.0))
    assert st["tol"] == 1.0 and st["determinable"] is True and st["reject"] is None
    est = 7.0 + rng.normal(0, 0.8, 200)  # 3 SD wins
    st = key_statistics("head_deficit_bep_pp", 7.0, est, np.full(200, 2.0))
    assert st["tol"] == pytest.approx(3 * np.std(est, ddof=1))
    st = key_statistics("head_deficit_bep_pp", 7.0, est, np.full(200, 25.0))  # W = 25/40 >= 0.5
    assert st["determinable"] is False
    st = key_statistics("head_deficit_bep_pp", 7.0, est, np.full(200, 12.0))  # W = 0.3: gray, rejected
    assert st["determinable"] is None and st["reject"]
    est = 7.0 + rng.normal(0, 3.0, 200)  # 2 tol > 0.35 (U - L) = 14
    st = key_statistics("head_deficit_bep_pp", 7.0, est, np.full(200, 2.0))
    assert "0.35" in st["reject"]


def test_non_determinable_numbers_grade_as_the_preregistration_says():
    t = dict(value=60.0, tol=2.0, determinable=False, range=(20.0, 90.0))
    assert grade_number("cannot_determine", t)
    assert grade_number({"value": 60.0, "lo90": 30.0, "hi90": 70.0}, t)  # covers 40 of 70 and the truth
    assert not grade_number({"value": 60.0, "lo90": 50.0, "hi90": 70.0}, t)
    assert not grade_number(60.0, t)
    t = dict(value=60.0, tol=2.0, determinable=True, range=(20.0, 90.0))
    assert grade_number(61.5, t) and not grade_number(62.5, t) and not grade_number("cannot_determine", t)


# -------------------------------------------------------------------------------- verdicts and grading


def test_verdict_rules_and_parsimony():
    a, b, c = Hyp((("worn_pump", "P1"),)), Hyp((("leak", None),)), Hyp((("worn_pump", "P1"), ("leak", None)))
    chi2 = {NONE: 100.0, a: 95.0, b: 400.0, c: 94.0}
    # the oracle admits everything within 10 of the best; the pair is not a candidate while singles are
    assert set(verdict(chi2, "oracle")) == {NONE, a}
    assert label_of(verdict(chi2, "oracle"))[0] == "ambiguous"
    # R-a: excluded only by >= 9
    assert set(verdict({NONE: 100.0, a: 91.0}, "R-a")) == {a}
    assert set(verdict({NONE: 100.0, a: 91.5}, "R-a")) == {NONE, a}
    # R-b: AIC with k = number of magnitudes; within 2
    assert set(verdict({NONE: 100.0, a: 97.5}, "R-b")) == {NONE, a}
    # pairs enter only when none and every single fault are out
    assert verdict({NONE: 500.0, a: 480.0, c: 90.0}, "oracle") == [c]
    # c_hat scales chi2 (checklist item 6)
    assert set(verdict({NONE: 100.0, a: 60.0}, "R-a", c_hat=10.0)) == {NONE, a}


def test_grade_diagnosis_table_of_section_6_6():
    single = dict(label="identified", faults=["leak"], magnitudes={"leak": {"value": 6.0, "tol": 1.2}})
    ok = {"verdict": "identified", "faults": ["leak"], "magnitudes": {"leak": {"value": 6.5}}}
    assert grade_diagnosis(ok, single) == (True, "pass")
    assert grade_diagnosis(dict(ok, magnitudes={"leak": {"value": 8.0}}), single)[1] == "wrong magnitude"
    assert grade_diagnosis({"verdict": "ambiguous", "faults": ["leak", "flow_sensor_fault"]}, single)[1] == \
        "under-commitment"
    assert grade_diagnosis({"verdict": "no_fault", "faults": []}, single)[1] == "confident wrong"
    pair = dict(label="identified", faults=["leak", "worn_pump"],
                magnitudes={"leak": {"value": 6.0, "tol": 1.2}, "worn_pump": {"value": 8.0, "tol": 1.0}})
    assert grade_diagnosis({"verdict": "identified", "faults": ["leak"], "magnitudes": {"leak": 6.0}}, pair)[1] == \
        "incomplete"
    amb = dict(label="ambiguous", faults=["pump_running_slow", "wrong_impeller_or_trim"], resolving=["tachometer"])
    good = {"verdict": "ambiguous", "faults": ["pump_running_slow", "wrong_impeller_or_trim", "worn_pump"],
            "resolving_measurement": "tachometer"}
    assert grade_diagnosis(good, amb)[0]
    assert not grade_diagnosis(dict(good, resolving_measurement="suction_pressure"), amb)[0]
    assert not grade_diagnosis(dict(good, faults=good["faults"] + ["leak"]), amb)[0]  # |S| + 2
    none = dict(label="no_fault", faults=[])
    assert grade_diagnosis({"verdict": "no_fault", "faults": []}, none)[0]
    assert grade_diagnosis({"verdict": "ambiguous", "faults": ["leak"]}, none)[1] == "under-commitment"


# ------------------------------------------------------------------------------------ Monte Carlo cases


@pytest.mark.slow
def test_monte_carlo_single_fault_validation():
    """Full validation of a single-fault draw on a few realisations: the oracle reproduces its label, the
    median reduced chi-square of the truth hypothesis is near 1, and the references identify the fault."""
    from validation.validate import validate_f3

    task = station_task(41, [Fault("leak", 6.0, beta=0.7)], n_units=1, n_duty=1, days=1.0, stratum="single",
                        candidates=CANDS, sensor_kw=dict(suction=True, flow2=True))
    rep = validate_f3(task, n_real=12, processes=4, log=lambda *a: None)
    assert rep.info["label_reproduced"] >= 0.9
    assert 0.7 <= rep.info["chi2_red_median"] <= 1.4
    assert rep.rates["oracle"] >= 0.9
    assert rep.rates["R-a"] >= 0.75 and rep.rates["R-b"] >= 0.75
