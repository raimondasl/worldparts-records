"""Validation engine: unit checks of the estimation machinery, the cleaning and the forward models."""

import numpy as np
import pytest
from scipy.optimize import lsq_linear

from opsim import hydraulics
from opsim.faults import Fault
from validation import clean, engine
from validation.engine import Hyp, Param, ParamSpace
from validation.fixtures import station_task
from validation.models.refstation import RefStation, RefValve, friction, ref_density, ref_viscosity
from validation.models.station import OracleStation
from validation.pipeline import ORACLE, RA, RB, TaskContext

# ------------------------------------------------------------------------------------ bounded projections


def test_bls1_and_bls2_match_lsq_linear():
    rng = np.random.default_rng(0)
    for _ in range(50):
        n = 30
        x1 = rng.normal(size=(1, n))
        x2 = rng.normal(size=(1, n))
        r = rng.normal(size=(1, n)) * 3
        w = rng.uniform(0.5, 2.0, size=n)
        lo = np.array([-0.5, -1.0])
        hi = np.array([0.7, 0.3])
        c1, c2, obj = engine._bls2(x1, x2, r, w, lo, hi)
        A = np.stack([x1[0], x2[0]], axis=1) * np.sqrt(w)[:, None]
        ref = lsq_linear(A, r[0] * np.sqrt(w), bounds=(lo, hi), method="bvls")
        assert obj[0] == pytest.approx(float(np.sum((A @ ref.x - r[0] * np.sqrt(w)) ** 2)), rel=1e-9, abs=1e-9)
        c = engine._bls1(x1, r, w, lo[0], hi[0])
        ref1 = lsq_linear(x1[0][:, None] * np.sqrt(w)[:, None], r[0] * np.sqrt(w), bounds=(lo[0], hi[0]))
        assert c[0] == pytest.approx(ref1.x[0], abs=1e-9)


class _Linear:
    """A linear toy forward model y = X theta for the profile tests."""

    def __init__(self, X):
        self.X = X

    def residuals(self, Th):
        return Th @ self.X.T


def test_profile_linear_matches_the_analytic_interval():
    rng = np.random.default_rng(1)
    X = rng.normal(size=(40, 3))
    theta = np.array([0.3, -0.2, 0.5])
    space = ParamSpace([Param(f"p{j}", -10.0, 10.0, 0.0, 1.0) for j in range(3)])
    r = rng.normal(size=40) * 0.0
    fit = engine.FitResult(theta=theta, chi2=0.0, n_res=40, n_par=3, J=X, r=r)
    a = np.array([1.0, 0.0, 0.0])
    lo, hi = engine.profile_linear(fit, space, a, 0.3, (-np.inf, np.inf))
    C = np.linalg.inv(X.T @ X)
    half = np.sqrt(engine.PROFILE_95 * C[0, 0])
    assert lo == pytest.approx(0.3 - half, rel=1e-6) and hi == pytest.approx(0.3 + half, rel=1e-6)
    # with a bound active the interval is cut by the box (general path)
    space_b = ParamSpace([Param("p0", 0.25, 10.0, 0.3, 1.0), Param("p1", -10, 10, 0, 1), Param("p2", -10, 10, 0, 1)])
    lo_b, hi_b = engine.profile_linear(fit, space_b, a, 0.3, (-np.inf, np.inf))
    assert lo_b == pytest.approx(0.25, abs=1e-6) and hi_b == pytest.approx(hi, rel=1e-4)


# ------------------------------------------------------------------------------------------ cleaning


def test_hampel_removes_spikes_but_not_a_smooth_ramp():
    x = np.linspace(0, 1, 200) + np.random.default_rng(2).normal(0, 0.001, 200)
    x[50] += 0.05
    x[120] -= 0.03
    fl = clean.hampel_flags(x)
    assert fl[50] and fl[120]
    assert fl.sum() <= 4


@pytest.fixture(scope="module")
def small_task():
    return station_task(5, [Fault("throttled_valve", 30.0)], n_units=2, n_duty=1, days=1.0,
                        hist_kw=dict(tz="Europe/Vilnius", t0_utc="2026-10-24 12:00:00"))


def test_oracle_cleaning_drops_exactly_the_flagged_rows(small_task):
    from validation.realise import realisation

    data, mask = realisation(small_task, 1)
    n = int(mask.groupby("tag").size().iloc[0])
    smp = clean.oracle_samples(small_task, data, mask, n)
    for tag, g in mask.groupby("tag"):
        bad = (g.dropped | g.spike | g.underrange | g.frozen).to_numpy()
        assert smp.idx[tag].size == int((~bad).sum())


def test_reference_cleaning_handles_dst_and_artefacts(small_task):
    """The record crosses the end of daylight saving (Europe/Vilnius, 25 Oct 2026): the repeated hour is
    dropped, jitter rounded away, and most artefacts removed; kept rows sit at their true intervals."""
    from validation.realise import realisation

    data, mask = realisation(small_task, 2)
    n = int(mask.groupby("tag").size().iloc[0])
    smp = clean.reference_samples(small_task, data, n, 0.0)
    for tag, g in mask.groupby("tag"):
        g = g.reset_index(drop=True)
        k = smp.idx[tag]
        clean_vals = np.round(g.value_clean.to_numpy(), next(s.decimals for s in small_task.sensors if s.tag == tag))
        # every kept value is the clean value of its interval unless it is an artefact the filter missed
        miss = (~np.isclose(smp.val[tag], clean_vals[k], rtol=0, atol=1e-9)).mean()
        assert miss < 0.01
        art = (g.spike | g.underrange).to_numpy()
        if art.sum() >= 3:
            assert np.isin(np.flatnonzero(art), k).mean() < 0.5


# ------------------------------------------------------------------------------------- forward models


def _truth_theta(task, model, hyp):
    sp = model.param_space(hyp)
    st = task.plant
    th = sp.x0.copy()
    for u in st.units:
        for k in ("f_q", "f_h", "s_h", "f_l", "s_l"):
            th[sp.index(f"{u.name}.{k}")] = getattr(u.pump.asbuilt, k)
    th[sp.index("main.lnr")] = np.log(st.main1.roughness / st.main1.roughness_stated)
    for f in task.faults:
        key = f"{f.name}@{f.target}" if f.target else f.name
        if key in sp.names:
            th[sp.index(key)] = f.magnitude
        if f.name == "leak":
            th[sp.index("leak.beta")] = f.beta
    over = {u.name: dict(rs=u.suction.roughness, us=u.suction.u_minor, ustr=u.u_strainer, rd=u.discharge.roughness,
                         ud=u.discharge.u_minor, uchk=u.u_check) for u in st.units}
    over["main"] = dict(rm=st.main1.roughness, um1=st.main1.u_minor, um2=st.main2.u_minor, ro=st.outlet.roughness,
                        uo=st.outlet.u_minor)
    return th, over


@pytest.mark.parametrize("seed,faults,kw", [
    (1, [], dict(n_units=2, n_duty=1)),
    (2, [Fault("throttled_valve", 30.0)], dict(n_units=3, n_duty=2)),
    (3, [Fault("worn_pump", 8.0, "P1")], dict(n_units=1, n_duty=1)),
    (4, [Fault("check_valve_passing", 6.0, "P2")], dict(n_units=2, n_duty=1, switching=False)),
    (5, [Fault("leak", 5.0, beta=0.7)], dict(n_units=2, n_duty=1)),
    (6, [Fault("pump_running_slow", 6.0, "P1")], dict(n_units=2, n_duty=1, vfd=True)),
])
def test_oracle_station_reproduces_opsim_at_the_truth(seed, faults, kw):
    """With the realised nuisance values, the oracle's forward model (opsim's component code with
    per-element parameters and its own network solve, bracketed and joint-Newton paths) reproduces
    opsim.simulate_station."""
    task = station_task(seed, faults, days=0.5, **kw)
    model = OracleStation(task)
    hyp = Hyp(tuple((f.name, f.target) for f in faults))
    th, over = _truth_theta(task, model, hyp)
    model.override = over
    drv = task.drivers
    x = hydraulics.positioner_play(np.asarray(drv.u_valve, float), task.plant.valve.deadband)
    model.inputs = dict(T=np.asarray(drv.t_c, float), H_src=np.asarray(drv.z_src, float),
                        H_res=np.asarray(drv.z_res, float),
                        on=np.asarray(drv.on, bool), f=np.asarray(drv.f, float), x=x, t=np.asarray(drv.t, float),
                        n=len(drv.t), level_mean=np.nan, t0=0.0, t_end=task.t_end)
    for _ in range(2):  # cold (bracketed) then warm (joint Newton)
        sig = model.simulate(th[None, :], hyp)
        for k in ["H_hdr", "Q1", "Q2", "H_leak", "H_vin"] + [f"{u.name}.{q}" for u in task.plant.units
                                                            for q in ("q", "n", "P_el", "H_suc", "H_dis")]:
            b = task.sim.signals[k]
            assert np.max(np.abs(sig[k][0] - b)) <= 1e-9 * max(np.max(np.abs(b)), 1e-9), k


def test_reference_forms_differ_from_the_oracle(small_task):
    """R-a and R-b use their own forms (6.5): pump curve (quadratic / PCHIP versus opsim's loss model),
    valve characteristic (log-linear / linear interpolation of the Kv table versus R^(x-1) with a toe),
    pipe friction (Swamee-Jain / Colebrook), water properties (Vogel, Thiesen versus IAPWS, Tanaka), and
    they never hold a truth-plant object."""
    import opsim.hydraulics as H
    import opsim.pump as P
    from opsim.water import density, viscosity

    task = small_task
    u = task.plant.units[0]
    cat = task.info["catalogue"]
    q = np.linspace(0.3, 1.25, 9) * cat.q_bep / 3600.0
    h_cat = u.pump.with_asbuilt(P.AsBuilt()).curves(q, 1.0, 998.2)[0]
    for _est, variant in ((RA, "R-a"), (RB, "R-b")):
        m = RefStation(task, variant)
        for obj in [m, *m.units, m.main, m.main.valve]:
            for v in vars(obj).values():
                assert not isinstance(v, P.PumpModel | H.Pipe | H.Valve), (variant, v)
        hc = m.units[0].curve.head(q)[0]
        assert np.max(np.abs(hc - h_cat) / h_cat) > 1e-4  # a different curve form
        x = np.linspace(0.35, 0.95, 13)
        kv_ref = RefValve(m.doc["valve"], variant).kv(x)
        kv_true = task.plant.valve.kv(x)
        assert np.max(np.abs(kv_ref / kv_true - 1)) > 1e-4
    re = np.array([5e4, 2e5])
    assert not np.allclose(friction(re, 1e-4, "swamee"), friction(re, 1e-4, "colebrook"), rtol=1e-4)
    f_true, _ = H.friction_factor(re, 1e-4)
    assert np.max(np.abs(friction(re, 1e-4, "swamee") / f_true - 1)) > 1e-4
    t = np.array([8.0, 15.0, 22.0])
    assert np.max(np.abs(ref_viscosity(t) / viscosity(t) - 1)) > 1e-4
    assert np.max(np.abs(ref_density(t) / density(t) - 1)) < 1e-3  # both standard: close but not identical
    assert np.max(np.abs(ref_density(t) / density(t) - 1)) > 1e-7


def test_asimov_truth_fit_is_exact_and_magnitude_recovered(small_task):
    """The oracle fits the noise-free data under the truth hypothesis to chi2 << 1 (its nuisance
    parametrisation, bins and neglected input biases cost nothing measurable) and recovers the magnitude."""
    from validation.diagnosis import fit_hypothesis, magnitudes, truth_hyp

    ctx = TaskContext(small_task)
    model, obs = ctx.prepare(ORACLE, None)
    h = truth_hyp(small_task)
    pr, fit = fit_hypothesis(model, obs, h, "oracle", 0.0, small_task.t_end)
    assert fit.chi2 < 0.5
    assert magnitudes(pr, fit, h)["throttled_valve"] == pytest.approx(30.0, abs=2.0)


# ------------------------------------------------------------------------------------- trivial policies


def test_trivial_policy_checks_flag_easy_keys():
    from validation.trivial import check

    tasks = []
    for i in range(20):
        det = i % 5 != 0
        tasks.append(dict(
            meta={"head_deficit_bep_pp": dict(kind="estimate_or_undetermined", range=(-10.0, 30.0)),
                  "deterioration_real": dict(kind="boolean"),
                  "first_to_trigger": dict(kind="choice", options=["F-1", "F-2", "F-3"])},
            truth={"keys": {"head_deficit_bep_pp": dict(value=2.0 + i, tol=1.0, determinable=det, range=(-10.0, 30.0)),
                            "deterioration_real": dict(value=i < 3),
                            "first_to_trigger": dict(value=["F-1", "F-2", "F-3"][i % 3])}},
            datasheet={"head_deficit_bep_pp": 0.0}))
    res = check(tasks)
    r = res["rates"]
    assert r["head_deficit_bep_pp"]["cannot_determine"] == pytest.approx(0.2)
    assert r["deterioration_real"]["false"] == pytest.approx(0.85)
    kinds = {(v[0], v[1], v[2]) for v in res["violations"]}
    assert ("policy", "deterioration_real", "false") in kinds  # always-false passes 85 % > 65 %
    assert ("minority", "deterioration_real", "true share") in kinds  # 15 % < 35 %
    assert not any(v[1] == "first_to_trigger" for v in res["violations"])  # 1/3 + 15 % = 48 % allowed
    assert res["task_level"][0] <= 1.0
