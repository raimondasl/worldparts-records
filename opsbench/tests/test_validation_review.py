"""Validation engine: tests for the fixes of the 2026-09-24 review of the engine (sealed appendix A6.9).

Fast tests exercise the rules and the numerical pieces on synthetic data; the slow ones reproduce the
review's scenarios on simulated tasks (a few minutes each)."""

import numpy as np
import pytest
import scipy.sparse as sp
from scipy.optimize import lsq_linear

from opsim.faults import Fault
from opsim.historian import exception_deadband
from opsim.sensors import KINDS, SensorSpec
from validation import engine
from validation.bins import TagObs, deadband_factor, sigma_sample_oracle
from validation.diagnosis import label_of, pair_hypotheses, screen_labels
from validation.engine import NONE, Hyp, Param, ParamSpace, Problem, SensorModel, TagTerm, project
from validation.keys import key_statistics
from validation.validate import Report, _answer, _validity

# ------------------------------------------------------------------------------ bounded least squares


def test_box_ls_matches_bvls():
    """The vectorised active-set box LS (every sensor column of a tag at once) against scipy's BVLS."""
    rng = np.random.default_rng(3)
    for k in (1, 2, 3, 4):
        R, n = 12, 40
        X = rng.normal(size=(R, n, k))
        X[:, :, 0] += 2.0  # correlated columns, as bias segments and a fault column are
        r = rng.normal(size=(R, n)) * 3.0
        w = rng.uniform(0.5, 2.0, size=n)
        lo = -rng.uniform(0.1, 1.0, size=k)
        hi = rng.uniform(0.1, 1.0, size=k)
        G, b, rr = engine._gram(X, r, w)
        c, obj = engine._box_ls(G, b, rr, lo, hi)
        for i in range(R):
            A = X[i] * np.sqrt(w)[:, None]
            ref = lsq_linear(A, r[i] * np.sqrt(w), bounds=(lo, hi), method="bvls")
            ref_obj = float(np.sum((A @ ref.x - r[i] * np.sqrt(w)) ** 2))
            assert obj[i] == pytest.approx(ref_obj, rel=1e-9, abs=1e-9)
            assert np.all(c[i] >= lo - 1e-12) and np.all(c[i] <= hi + 1e-12)


# ------------------------------------------------------------------ finding 3: sensor faults with recalibration

N_BIN = 96
T_REC = 4 * 86400.0


SIGMA_BIN = 0.005 / np.sqrt(15.0)  # a pressure transmitter (0-10 bar) bin mean of 15 one-minute samples


def _obs(y, spec, seg, sigma=SIGMA_BIN):
    t = (np.arange(N_BIN) + 0.5) * 3600.0
    return TagObs(tag=spec.tag, spec=spec, bins=np.arange(N_BIN), y=y, sigma=np.full(N_BIN, sigma),
                  n=np.full(N_BIN, 15.0), A=sp.identity(N_BIN, format="csr"), t=t, seg=seg, t_eval=t)


def test_sensor_fault_on_a_recalibrated_transmitter_fits_exactly():
    """The review's case: a pressure transmitter recalibrated at 0.6 T (its bias redrawn from -0.015 to +0.018
    bar), with a +0.08 bar offset fault from 0.3 T that the recalibration clears (A3). The truth sensor-fault
    hypothesis used to keep only the first segment's bias: chi2 7,387 with the post-recalibration residuals at
    13.9 sigma. Every segment's bias is now profiled with the fault."""
    t = (np.arange(N_BIN) + 0.5) * 3600.0
    recal = 0.6 * T_REC
    spec = SensorSpec("PT-101", "pressure", "H_hdr", (0.0, 10.0), recal_times=(recal,))
    seg = (t >= recal).astype(int)
    p = np.full(N_BIN, 5.0)
    y = p + np.where(seg == 0, -0.015, 0.018) + np.where((t >= 0.3 * T_REC) & (t < recal), 0.08, 0.0)
    acc = spec.accuracy_units()
    term = TagTerm(obs=_obs(y, spec, seg), sm=SensorModel("offset", 0.02, recal=(recal,)), fault=(2 * acc, 6 * acc),
                   t_end=T_REC, t_start=0.0, fault_grid=np.unique(np.concatenate([[0.0], t])))
    res, info = project(term, p[None, :])
    assert float(res[0] @ res[0]) < 1e-6
    t0, mode, m, _ = info["fault"][0]
    assert mode == "offset" and m == pytest.approx(0.08, abs=1e-6) and abs(t0 - 0.3 * T_REC) <= 3600.0
    assert info["offset0"][0] == pytest.approx(-0.015, abs=1e-6)
    assert info["offset1"][0] == pytest.approx(0.018, abs=1e-6)


def test_sensor_fault_with_drift_and_recalibration_fits_exactly():
    """A drifting gain instrument (UV-like: gain bias per calibration segment and a window-fouling drift reset at
    a cleaning) with a drift fault from about 0.25 T and a recalibration at 0.8 T: exact fit, fault recovered."""
    t = (np.arange(N_BIN) + 0.5) * 3600.0
    t_f = t[24]  # an onset on the evaluation-sample grid (the profile searches onsets there)
    recal, clean = 0.8 * T_REC, 0.5 * T_REC
    spec = SensorSpec("FT-101", "flow", "Q1", (0.0, 600.0), recal_times=(recal,), clean_times=(clean,))
    seg = (t >= recal).astype(int)
    p = 300.0 + 40.0 * np.sin(t / 20000.0)
    since = (t - np.where(t >= clean, clean, 0.0)) / (30.0 * 86400.0)
    gain = np.where(seg == 0, 0.003, -0.002) - 0.02 * since
    fshape = np.clip((t - t_f) / (T_REC - t_f), 0.0, 1.0) * (t < recal)
    y = p * (1.0 + gain + 0.02 * fshape)
    sm = SensorModel("gain", 0.004, drift=(-0.05, 0.0), recal=(recal,), clean=(clean,))
    term = TagTerm(obs=_obs(y, spec, seg, sigma=0.3), sm=sm, fault=(0.01, 0.03), t_end=T_REC, t_start=0.0,
                   fault_grid=np.unique(np.concatenate([[0.0], t])))
    res, info = project(term, p[None, :])
    assert float(res[0] @ res[0]) < 1e-6
    t0, mode, m, _ = info["fault"][0]
    assert mode == "drift" and t0 == t_f and m == pytest.approx(0.02, rel=1e-6)
    assert info["drift"][0] == pytest.approx(-0.02, rel=1e-6)
    assert info["gain0"][0] == pytest.approx(0.003, rel=1e-6) and info["gain1"][0] == pytest.approx(-0.002, rel=1e-6)


# ---------------------------------------------------------- finding 2: a member's own noise-free data set


class _Toy:
    """A linear toy forward model y = a x + b on one pressure-like tag, for Problem-level tests."""

    def __init__(self, x, spec, sm):
        self.x = x
        self.spec = spec
        self.sm = sm
        self.specs = {spec.tag: spec}

    def observable(self):
        return [self.spec.tag]

    def sensor_model(self, s, mode):
        return self.sm

    def sensor_fault_bounds(self, s, name):
        acc = s.accuracy_units()
        return 2 * acc, 6 * acc

    def param_space(self, hyp):
        return ParamSpace([Param("a", 0.0, 10.0, 5.0, 1.0), Param("b", -1.0, 1.0, 0.0, 0.5)])

    def predict(self, Theta, hyp):
        Theta = np.atleast_2d(Theta)
        return {self.spec.tag: Theta[:, :1] * self.x[None, :] + Theta[:, 1:2]}

    def penalty(self, Theta, hyp):
        return None


def test_fitted_readings_carry_every_profiled_sensor_term():
    """``Problem.fitted_readings`` (the data a member of a consistent set predicts, used by ``resolves``) holds
    the prediction plus the member's profiled sensor terms: the bias of each calibration segment, the drift and
    the sensor fault. Refitting the member to them gives chi2 = 0 at any parameter vector (the old
    reconstruction dropped a sensor-fault member's fault and bias: chi2 1,885 instead of 0)."""
    t = (np.arange(N_BIN) + 0.5) * 3600.0
    recal = 0.7 * T_REC
    spec = SensorSpec("PT-101", "pressure", "H_hdr", (0.0, 10.0), recal_times=(recal,))
    seg = (t >= recal).astype(int)
    x = 1.0 + 0.5 * np.sin(t / 30000.0)
    y = 2.0 * x + 0.3 + np.where(seg == 0, 0.01, -0.012) + np.where((t >= 0.35 * T_REC) & (t < recal), 0.07, 0.0)
    sm = SensorModel("offset", 0.02, recal=(recal,))
    obs = {spec.tag: _obs(y, spec, seg)}
    hyp = Hyp((("pressure_sensor_fault", spec.tag),))
    pr = Problem(_Toy(x, spec, sm), hyp, obs, "oracle", 0.0, T_REC)
    fit = pr.fit(max_iter=40)
    assert fit.chi2 < 1e-6
    from dataclasses import replace

    for theta in (fit.theta, fit.theta + np.array([0.01, -0.02])):
        fr = pr.fitted_readings(theta)
        pr2 = Problem(_Toy(x, spec, sm), hyp, {spec.tag: replace(obs[spec.tag], y=fr[spec.tag])}, "oracle", 0.0, T_REC)
        R, _ = pr2.residuals(theta[None, :])
        assert float(R[0] @ R[0]) < 1e-8


# ------------------------------------------------------------------------ finding 5: converged refits


class _Valley:
    """A linear least-squares problem (unit noise) with a shallow valley: curvatures 2e6 and 0.2 along (1, 1) and
    (1, -1). Levenberg-Marquardt with a damping floor of 1e-5 of the squared column norms crawls along it."""

    def __init__(self):
        self.space = ParamSpace([Param("u", -10.0, 10.0, 0.0, 1.0), Param("v", -10.0, 10.0, 0.0, 1.0)])
        self.A = np.array([[1000.0, 1000.0], [0.3162, -0.3162]])
        self.c = np.array([1000.0, 0.1581])

    def residuals(self, Th):
        Th = np.atleast_2d(Th)
        return Th @ self.A.T - self.c[None, :], {}

    def jacobian(self, th):
        return self.A.copy(), self.residuals(th[None, :])[0][0]


def test_lm_converge_mode_reaches_the_optimum_along_a_shallow_valley():
    prob = _Valley()
    opt = np.linalg.solve(prob.A, prob.c)
    sd = np.sqrt(np.diag(np.linalg.inv(prob.A.T @ prob.A)))  # the parameters' noise SD
    th, chi2, _, _ = engine.lm_solve(prob, np.zeros(2), max_iter=40)
    assert chi2 > 1e-3 and np.max(np.abs(th - opt) / sd) > 0.05  # the damped steps stall along the valley
    st = {}
    th, chi2, _, _ = engine.lm_solve(prob, np.zeros(2), max_iter=40, converge=True, stats=st)
    assert st["converged"] and st["pred_gn"] <= engine.GN_ABS and chi2 < 1e-9
    assert np.max(np.abs(th - opt) / sd) < 1e-3


# ------------------------------------------------------------------------------- finding 11: deadband


@pytest.mark.parametrize("spec,value,avg", [
    (SensorSpec("FT", "flow", "Q", (0.0, 600.0)), 60.0, 60),  # 10 % of span, rho 1.2
    (SensorSpec("FT", "flow", "Q", (0.0, 1200.0)), 110.0, 300),  # 9 % of span, rho 1.1
    (SensorSpec("ST", "speed", "n", (0.0, 3600.0)), 1480.0, 60),  # tachometer, rho 1.6
    (SensorSpec("LT", "level", "H", (0.0, 12.0)), 3.0, 300),  # rho 1.3
    (SensorSpec("PT", "pressure", "H", (0.0, 10.0)), 5.0, 60),  # rho 3.9
    (SensorSpec("FT", "flow", "Q", (0.0, 1200.0)), 50.0, 60),  # 4 % of span, rho 0.48: factor about 4
])
def test_oracle_sigma_includes_the_exception_deadband(spec, value, avg):
    """The oracle's export-average sigma (A3 noise, quantisation and the A4 deadband factor) against a direct
    simulation of the historian's scan pipeline with a slowly varying true reading (a different process variation
    and seed from the curve's): within 8 % in variance (the simulation's own sampling error is 2-4 %)."""
    rng = np.random.default_rng(11)
    k = KINDS[spec.kind]
    s1 = k["sigma"] / 100 * value if k["nbasis"] == "reading" else (
        k["sigma"] / 100 * spec.span_width if k["nbasis"] == "span" else k["sigma"])
    n_int = 3000 if avg == 60 else 1200
    t = np.arange(n_int * avg, dtype=float)
    true = value + 3.0 * 0.001 * spec.span_width * np.sin(2 * np.pi * t / 20000.0)
    x = true + s1 * np.sqrt(60.0) * rng.standard_normal(t.size)
    if k["quant"] > 0:
        x = np.round(x / k["quant"]) * k["quant"]
    held, _ = exception_deadband(x, 0.001 * spec.span_width)
    err = held.reshape(n_int, avg).mean(axis=1) - true.reshape(n_int, avg).mean(axis=1)
    sig = sigma_sample_oracle(spec, np.array([value]), avg)[0]
    assert np.var(err) / sig**2 == pytest.approx(1.0, abs=0.08)


def test_deadband_factor_is_one_well_above_the_deadband_and_large_below_it():
    flow = SensorSpec("FT", "flow", "Q", (0.0, 1200.0))
    assert deadband_factor(flow, np.array([800.0]), 60)[0] == 1.0  # rho 9
    assert deadband_factor(flow, np.array([50.0]), 60)[0] > 3.0  # 4 % of span, rho 0.5


# ------------------------------------------------------------------- findings 1, 12, 15: labels and pairs


def test_a_double_fault_truth_is_labelled_identified_once():
    """Finding 1: with every single fault excluded, the truth pair used to enter the candidates twice and the
    doubled set was labelled target-ambiguous."""
    th = Hyp((("leak", None), ("wrong_impeller_or_trim", "P1")))
    other = Hyp((("worn_pump", "P1"), ("leak", None)))
    d = {th: 0.0, NONE: 1e7, Hyp((("leak", None),)): 8e6, Hyp((("wrong_impeller_or_trim", "P1"),)): 4.6e5,
         other: 1.9e6}
    cons, exc, gray, lab, names, reasons = screen_labels(d, th, "double", True)
    assert cons == [th] and lab == "identified" and names == ("leak", "wrong_impeller_or_trim")
    assert not reasons


def test_none_ambiguous_draws_are_rejected_with_their_own_rule():
    """Finding 12: a consistent set that holds none with faults (the truth fault is not separable from none) is
    rejected by an explicit rule; an estimator's ambiguous answer lists none when its consistent set holds it."""
    th = Hyp((("worn_pump", "P1"),))
    d = {th: 0.0, NONE: 0.4, Hyp((("leak", None),)): 900.0}
    cons, _, _, lab, names, reasons = screen_labels(d, th, "ambiguous", False)
    assert lab == "ambiguous" and "none" in names
    assert any(r.startswith("none-ambiguous") for r in reasons)
    ans = _answer("ambiguous", ("none", "pump_running_slow", "wrong_impeller_or_trim"), {}, "tachometer")
    assert ans["faults"] == ["none", "pump_running_slow", "wrong_impeller_or_trim"]


def test_same_name_pairs_are_neither_candidates_nor_truths():
    """Finding 15: worn_pump@P1 + worn_pump@P2 cannot be answered (magnitudes are keyed by fault name)."""
    singles = [Hyp((("worn_pump", "P1"),)), Hyp((("worn_pump", "P2"),)), Hyp((("leak", None),))]
    labels = {h.label for h in pair_hypotheses(singles)}
    assert labels == {"worn_pump@P1+leak", "worn_pump@P2+leak"}
    th = Hyp((("worn_pump", "P1"), ("worn_pump", "P2")))
    _, _, _, _, _, reasons = screen_labels({th: 0.0, NONE: 1e6}, th, "double", True)
    assert any("repeats a fault name" in r for r in reasons)
    assert label_of([th])[0] == "identified"


# --------------------------------------------------------------------------- finding 14: AIC parameters


def test_r_b_aic_counts_fitted_parameters():
    """Finding 14: R-b's AIC charges leak for its magnitude and its exponent beta (k = 2), a sensor fault for its
    magnitude and onset (k = 2), a pump fault for its magnitude (k = 1)."""
    from validation.fixtures import station_task
    from validation.models.refstation import RefStation
    from validation.validate import n_par_table

    task = station_task(5, [], n_units=1, n_duty=1, days=0.3)
    leak, worn = Hyp((("leak", None),)), Hyp((("worn_pump", "P1"),))
    sensor = Hyp((("flow_sensor_fault", "FT-101"),))
    k = n_par_table(RefStation(task, "R-b"), [NONE, leak, worn, sensor])
    assert k == {NONE: 0, leak: 2, worn: 1, sensor: 2}
    from validation.diagnosis import verdict

    chi2 = {NONE: 100.0, leak: 95.5}
    # k = number of fault names: AIC 100 against 97.5, so none is out by 2.5 and leak is identified
    assert verdict(chi2, "R-b") == [leak]
    # k = fitted parameters: AIC 100 against 99.5, both within 2: the data do not prefer the leak
    assert set(verdict(chi2, "R-b", n_par=k)) == {NONE, leak}


# ------------------------------------------------------------------- findings 7 and 10: key statistics


def test_estimate_keys_need_determinability_and_the_range_rule():
    """Finding 10: an 'estimate' key (no cannot_determine answer) with W > 0.2 is rejected by its own rule, and
    the range rule applies to every kept key (it used to be skipped for a non-determinable 'estimate' key that
    was then graded as determinable)."""
    rng = np.random.default_rng(0)
    est = 50.0 + rng.normal(0.0, 70.0, 200)
    st = key_statistics("extra_energy_mwh_per_yr", 50.0, est, np.full(200, 600.0), kind="estimate")
    assert st["reject"] and "estimate key not determinable" in st["reject"] and not st["determinable"]
    st = key_statistics("extra_energy_mwh_per_yr", 50.0, est, np.full(200, 600.0))  # estimate_or_undetermined
    assert st["determinable"] is False and st["reject"] is None
    st = key_statistics("hours_to_trigger_F1", 100.0, 100.0 + rng.normal(0, 1.0, 200), np.full(200, 132.0),
                        kind="estimate")
    assert st["reject"]  # W = 0.55: the oracle could only have been graded against itself


def test_tolerance_must_cover_the_information():
    """Finding 7: tol = max(3 SD, floor) is the noise-only spread (realisations share the realised nuisance); a
    determinable key whose median 95 % profile half-width exceeds it is rejected."""
    rng = np.random.default_rng(1)
    est = 64.0 + rng.normal(0.0, 0.3, 200)
    ok = key_statistics("wire_to_water_efficiency_pct", 64.9, est, np.full(200, 2.4))  # half 1.2 <= tol 2
    assert ok["reject"] is None and ok["tol"] == 2.0 and ok["half95"] == pytest.approx(1.2)
    bad = key_statistics("wire_to_water_efficiency_pct", 64.9, est, np.full(200, 9.6))  # half 4.8 > tol 2
    assert bad["determinable"] and "narrower than the median 95 % half-width" in bad["reject"]


# ----------------------------------------------------------------------- finding 17: the naive estimator


def test_the_naive_estimator_profiles_no_sensor_bias():
    spec = SensorSpec("PT-101", "pressure", "H_hdr", (0.0, 10.0))
    assert engine.sensor_model(spec, "naive").bound == 0.0 and engine.sensor_model(spec, "naive").drift is None
    turb = SensorSpec("AT-001", "turbidity", "turb_in", (0.0, 20.0))
    assert engine.sensor_model(turb, "naive").drift is None and engine.sensor_model(turb, "reference").drift
    from validation.pipeline import NAIVE

    assert NAIVE.sensor_mode == "naive"


# ------------------------------------------------------------------------------ finding 13: validity


def _report(rates, bundle=1_000_000, med=1.0):
    rep = Report(task_id="x", family="F3", stratum="single")
    rep.rates = dict(rates)
    rep.info.update(chi2_red_median=med, bundle_bytes=bundle)
    return rep


def test_validity_requires_the_applicable_references_and_checks_the_bundle():
    rep = _report({"oracle": 1.0, "naive": 0.0})
    _validity(rep, ("oracle", "naive"), "station")
    assert not rep.accepted and {r[0] for r in rep.rejections} >= {"reference_missing", "reference_pass"}
    rep = _report({"oracle": 1.0, "R-a": 0.95, "R-b": 0.5, "R2": 0.92, "naive": 0.1})
    _validity(rep, ("oracle", "R-a", "R-b", "R2", "naive"), "station")
    assert rep.accepted  # two of three on a station
    rep = _report({"oracle": 1.0, "R-a": 0.95, "R-b": 0.5, "naive": 0.1})
    _validity(rep, ("oracle", "R-a", "R-b", "naive"), "train")
    assert not rep.accepted and rep.rejections[0][0] == "reference_pass"  # both on a train
    rep = _report({"oracle": 1.0, "R-a": 0.95, "R-b": 0.93, "naive": 0.1}, bundle=6_000_000)
    _validity(rep, ("oracle", "R-a", "R-b", "naive"), "filtration")
    assert [r[0] for r in rep.rejections] == ["bundle_size"]
    rep = _report({"oracle": 1.0, "R-a": 0.95, "R-b": 0.93})
    _validity(rep, ("oracle", "R-a", "R-b"), "filtration")
    assert [r[0] for r in rep.rejections] == ["naive_missing"]


# ---------------------------------------------------------- findings 4, 9, 16: floors, bins and F0 prior


@pytest.fixture(scope="module")
def clogged_filtration():
    from validation.fixtures import filtration_task

    return filtration_task(6, [Fault("clogged_filter", 1.4, "F2")], n_filters=3, days=0.5, family="F3")


def test_clogged_filter_floor_uses_the_rated_clean_drop(clogged_filtration):
    """Finding 4: A5.1's floor is max(3 %, 0.01 bar / rated drop) in ratio units; the rated drop is the target
    filter's documented clean drop (seed 6: F2 at 0.049 bar, floor 0.203, not 0.042)."""
    from validation.doc import document_filtration
    from validation.validate import _floor

    rated = next(f["dp_rated"] for f in document_filtration(clogged_filtration)["filters"] if f["name"] == "F2") / 1e5
    assert _floor(clogged_filtration, "clogged_filter") == pytest.approx(max(0.03 * 1.4, 0.01 / rated))
    assert _floor(clogged_filtration, "clogged_filter") > 0.15


def test_oracle_initial_fouling_prior_is_the_generator_prior(clogged_filtration):
    """Finding 16: the generators start every filter clean (M_irr0 = 0), so the oracle fixes F0 at 0 (it used
    to fit F0 in [0, 0.3], which let `none` reach a clean-bed ratio of 1.3 and nest clogged_filter at m_min).
    The references keep their own bound; a task can state a wider generator prior in info['F0_max']."""
    from dataclasses import replace

    from validation.models.filtration import OracleFiltration, RefFiltration

    names = OracleFiltration(clogged_filtration).param_space(NONE).names
    assert not any(n.endswith(".F0") for n in names)
    assert any(n.endswith(".F0") for n in RefFiltration(clogged_filtration, "R-b").param_space(NONE).names)
    wide = replace(clogged_filtration, info=dict(clogged_filtration.info, F0_max=0.1))
    sp_ = OracleFiltration(wide).param_space(NONE)
    assert sp_.params[sp_.index("F2.F0")].hi == pytest.approx(0.1)


def test_every_steady_bin_enters_the_fit():
    """Finding 9: the bins cover the whole record (MAX_BINS = None), and the usage is recorded."""
    from validation.fixtures import station_task
    from validation.pipeline import TaskContext

    task = station_task(41, [], n_units=1, n_duty=1, days=2.0)
    u = TaskContext(task).bins.usage()
    assert u["bins_used"] == u["bins_available"] and u["samples_used"] == u["samples_available"]
    assert u["bins_used"] > 120


# =============================================================================================== slow tests


@pytest.mark.slow
def test_double_fault_draw_is_identified():
    """Finding 1 on a simulated draw (station seed 41, leak 6 % and a 7 % trim on P1): every single fault is
    excluded, the truth pair is the only consistent hypothesis, the label is identified with no reasons."""
    from validation.diagnosis import asimov_screen
    from validation.fixtures import station_task
    from validation.pipeline import ORACLE, TaskContext

    task = station_task(41, [Fault("leak", 6.0, beta=0.7), Fault("wrong_impeller_or_trim", 7.0, "P1")], n_units=1,
                        n_duty=1, days=0.5, stratum="double",
                        candidates=["none", "worn_pump", "wrong_impeller_or_trim", "leak", "throttled_valve"],
                        sensor_kw=dict(suction=True, flow2=True))
    scr = asimov_screen(TaskContext(task), ORACLE, stratum="double")
    assert scr.label == "identified" and scr.faults == ("leak", "wrong_impeller_or_trim")
    assert scr.consistent == [scr.truth] and not scr.reasons


@pytest.mark.slow
def test_resolves_rebuilds_a_sensor_fault_member_and_its_bias():
    """Finding 2 (station seed 41, a +1.5 % flowmeter fault on FT-101 from 0.4 T; members {truth, none}; option:
    the downstream flowmeter FT-102). Member A's rebuilt data are its own: A refits them to chi2 ~ 0 (1,885
    before), and the option resolves the pair (none refitted to the truth's data: Delta chi2 ~ 27,000)."""
    from validation.diagnosis import Screen, fit_hypothesis, member_data, resolves, truth_hyp
    from validation.fixtures import station_task
    from validation.pipeline import ORACLE, TaskContext
    from validation.spec import Measurement

    task = station_task(41, [Fault("flow_sensor_fault", 1.5, "FT-101", t_start=0.4 * 86400.0)], n_units=1, n_duty=1,
                        days=1.0, stratum="sensor", candidates=["none", "flow_sensor_fault"],
                        sensor_kw=dict(suction=True))
    ctx = TaskContext(task)
    model, obs = ctx.prepare(ORACLE, None)
    th = truth_hyp(task)
    t0, te = float(ctx.t_int[0]), task.t_end
    fits = {h: fit_hypothesis(model, obs, h, "oracle", t0, te) for h in (th, NONE)}
    scr = Screen(fits=fits, truth=th, dchi2={h: fits[h][1].chi2 - fits[th][1].chi2 for h in fits},
                 consistent=[th, NONE], excluded=[], gray=[], label="ambiguous", faults=())
    opt = Measurement("downstream_flow", sensors=(SensorSpec("FT-102", "flow", "Q2", (0.0, 400.0), decimals=2),))
    m2, obs_a = member_data(ctx, ORACLE, scr, th, opt)
    _, fa = fit_hypothesis(m2, obs_a, th, "oracle", t0, te)
    _, fb = fit_hypothesis(m2, obs_a, NONE, "oracle", t0, te)
    assert fa.chi2 < 0.05 and fb.chi2 > 1000.0
    assert resolves(ctx, ORACLE, scr, opt)


@pytest.mark.slow
def test_member_data_keeps_the_uv_window_drift():
    """Finding 2, drifting tags: a treatment train with a UV intensity sensor whose window drift and bias are
    profiled. Member `none` is moved off its optimum along the sleeve-fouling rate, so that the profiled window
    drift must compensate (non-zero); its rebuilt data carry that drift, and `none` reproduces them at that
    point to chi2 ~ 0 (the old reconstruction kept only the gain and offset entries and dropped every drift)."""
    from dataclasses import replace

    from validation.diagnosis import Screen, fit_hypothesis, member_data
    from validation.fixtures import train_task
    from validation.pipeline import ORACLE, TaskContext
    from validation.spec import Measurement

    task = train_task(3, [], control="fixed", days=1.5, stratum="no_fault", sensor_kw=dict(speed=True))
    ctx = TaskContext(task)
    model, obs = ctx.prepare(ORACLE, None)
    t0, te = float(ctx.t_int[0]), task.t_end
    pr, f = fit_hypothesis(model, obs, NONE, "oracle", t0, te)
    theta = f.theta.copy()
    j = pr.space.index("uv.rate")
    theta[j] = max(pr.space.lo[j], theta[j] - 0.004)  # a slower sleeve decline: the window drift takes it up
    info = pr.residuals(theta[None, :])[1]["AIT-201"]
    assert float(info["drift"][0]) < -1e-4
    scr = Screen(fits={NONE: (pr, replace(f, theta=theta))}, truth=NONE, dchi2={NONE: 0.0}, consistent=[NONE],
                 excluded=[], gray=[], label="no_fault", faults=())
    opt = Measurement("downstream_flow", sensors=(SensorSpec("FT-002", "flow", "Q2", (0.0, 400.0), decimals=2),))
    m2, obs_a = member_data(ctx, ORACLE, scr, NONE, opt)
    R, _ = Problem(m2, NONE, obs_a, "oracle", t0, te).residuals(theta[None, :])
    assert float(R[0] @ R[0]) < 1e-3


@pytest.mark.slow
@pytest.mark.parametrize("arch", ["station", "filtration", "train"])
def test_oracle_noise_model_per_tag(arch):
    """Findings 8 and 11: per-tag chi2/n of the truth hypothesis at its Asimov optimum on 4 realisations. With the
    noise of the measured inputs and the deadband in the oracle's sigma, every tag lies within 3 standard errors
    of 1 (about 280 bins a tag: [0.75, 1.25]) and the median over the tags within [0.9, 1.1]; before, the train's
    UV intensity and filter dp read 1.44 and 1.78."""
    from validation.diagnosis import fit_hypothesis, truth_hyp
    from validation.fixtures import filtration_task, station_task, train_task
    from validation.pipeline import ORACLE, TaskContext
    from validation.realise import realisation

    if arch == "station":
        task = station_task(41, [Fault("leak", 6.0, beta=0.7)], n_units=1, n_duty=1, days=1.0, stratum="single",
                            sensor_kw=dict(suction=True, flow2=True))
    elif arch == "filtration":
        task = filtration_task(5, [], n_filters=3, days=2.0, avg_s=60, family="F3", stratum="no_fault")
    else:
        task = train_task(3, [], control="fixed", days=2.0, stratum="no_fault", sensor_kw=dict(speed=True))
    ctx = TaskContext(task)
    th = truth_hyp(task)
    ctx.setup_input_noise(ORACLE, th)
    model, obs_a = ctx.prepare(ORACLE, None)
    t0, te = float(ctx.t_int[0]), task.t_end
    _, fit = fit_hypothesis(model, obs_a, th, "oracle", t0, te)
    z2 = {}
    for k in range(1, 5):
        data, mask = realisation(task, k)
        model, obs = ctx.prepare(ORACLE, k, data, mask)
        pk = Problem(model, th, obs, "oracle", t0, te)
        r = pk.residuals(fit.theta[None, :])[0][0]
        off = 0
        for term in pk.terms:
            n = term.obs.y.size
            z2.setdefault(term.obs.tag, []).append(r[off:off + n][np.isfinite(term.obs.sigma)] ** 2)
            off += n
    ratios = {tag: float(np.mean(np.concatenate(v))) for tag, v in z2.items()}
    assert all(0.75 <= v <= 1.25 for v in ratios.values()), ratios
    assert 0.9 <= float(np.median(list(ratios.values()))) <= 1.1, ratios


@pytest.mark.slow
def test_monte_carlo_refits_are_converged():
    """Finding 5 (station seed 23, 8 pp of wear): each realisation's refit (the chord, Levenberg-Marquardt to the
    Gauss-Newton test, and a cold multi-start from the prior centre) is not anchored at the Asimov optimum.
    60 more iterations lower chi2 by at most 0.05 and move the magnitude by at most 0.2 of its SD (the linearised
    SD at the optimum), where the old three polish iterations left up to 2.5 chi2. A fresh multi-start fit from
    the prior centre (the Asimov screen's fit) does not beat it by more than 0.05 either. (On this flat-bottomed
    profile the exact minimum can lie a few tenths of chi2 lower still; A6.9 finding 5.)"""
    from validation.diagnosis import fit_hypothesis, magnitudes, truth_hyp
    from validation.fixtures import station_task
    from validation.pipeline import ORACLE, TaskContext
    from validation.realise import realisation
    from validation.validate import _chord, _hyp_sigma

    task = station_task(23, [Fault("worn_pump", 8.0, "P1")], n_units=1, n_duty=1, days=1.0, stratum="single",
                        sensor_kw=dict(suction=True, power=True))
    ctx = TaskContext(task)
    th = truth_hyp(task)
    ctx.setup_input_noise(ORACLE, th)
    model, obs_a = ctx.prepare(ORACLE, None)
    t0, te = float(ctx.t_int[0]), task.t_end
    pr, fa = fit_hypothesis(model, obs_a, th, "oracle", t0, te)
    j = pr.space.index("worn_pump@P1")
    for k in (2, 4, 5):
        data, mask = realisation(task, k)
        model, obs = ctx.prepare(ORACLE, k, data, mask)
        pk = Problem(model, th, obs, "oracle", t0, te)
        f = _chord(pk, fa.theta, fa.J, _hyp_sigma(pr))
        g = pk.fit(x0=f.theta, max_iter=60)
        free = np.flatnonzero((f.theta > pk.space.lo + 1e-9) & (f.theta < pk.space.hi - 1e-9))
        cov = np.linalg.pinv(f.J[:, free].T @ f.J[:, free])
        jj = list(free).index(j)
        sd = float(np.sqrt(cov[jj, jj]))
        m1, m2 = magnitudes(pk, f, th)["worn_pump"], magnitudes(pk, g, th)["worn_pump"]
        assert f.chi2 - g.chi2 <= 0.05, (k, f.chi2, g.chi2)
        assert abs(m2 - m1) <= 0.2 * sd, (k, m1, m2, sd)
        _, cold = fit_hypothesis(model, obs, th, "oracle", t0, te)
        assert f.chi2 - cold.chi2 <= 0.05, (k, f.chi2, cold.chi2)
