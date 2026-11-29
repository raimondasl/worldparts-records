"""Fault forward models: magnitudes round-trip through the plant parameters."""
from dataclasses import replace

import numpy as np
import pytest

from opsim.design import (
    filtration_drivers,
    random_filtration,
    random_station,
    random_train,
    station_drivers,
    train_drivers,
)
from opsim.faults import (
    EQUIVALENCES,
    VOCABULARY,
    Fault,
    candidates,
    clean_bed_ratio,
    filtration_condition,
    level_limit,
    simulate_filtration_faults,
    simulate_train_faults,
    station_condition,
    train_condition,
    truth_m_max,
)
from opsim.filtration import simulate_filtration
from opsim.pump import wear_deficit_pp
from opsim.station import StationDrivers, simulate_station
from opsim.train import simulate_train
from opsim.water import G, viscosity

VOCAB16 = ["none", "worn_pump", "pump_running_slow", "wrong_impeller_or_trim", "reverse_rotation",
           "blocked_suction_strainer", "low_suction_level", "air_entrainment", "throttled_valve",
           "check_valve_passing", "clogged_filter", "pipe_scaling", "leak", "uv_lamp_degraded",
           "pressure_sensor_fault", "flow_sensor_fault"]


def test_vocabulary_is_the_preregistered_16():
    assert list(VOCABULARY) == VOCAB16
    assert {k for k, v in VOCABULARY.items() if v.distractor} == {"reverse_rotation", "air_entrainment"}
    for v in VOCABULARY.values():
        if v.m_min is not None:
            assert v.m_max > v.m_min
    # proposed m_min confirmed, except pipe_scaling: 5 -> 8 x stated (A5.1, review of 2026-09-24)
    assert VOCABULARY["worn_pump"].m_min == 5 and VOCABULARY["pump_running_slow"].m_min == 3
    assert VOCABULARY["wrong_impeller_or_trim"].m_min == 4 and VOCABULARY["blocked_suction_strainer"].m_min == 0.3
    assert VOCABULARY["low_suction_level"].m_min == 0.5 and VOCABULARY["throttled_valve"].m_min == 20
    assert VOCABULARY["check_valve_passing"].m_min == 3 and VOCABULARY["clogged_filter"].m_min == 1.3
    assert VOCABULARY["pipe_scaling"].m_min == 8 and VOCABULARY["leak"].m_min == 2
    assert VOCABULARY["uv_lamp_degraded"].m_min == 20


def test_known_equivalences_listed_with_breakers():
    pairs = [set(e["members"]) for e in EQUIVALENCES]
    assert {"pump_running_slow", "wrong_impeller_or_trim"} in pairs
    assert {"worn_pump", "check_valve_passing"} in pairs
    assert {"throttled_valve", "pipe_scaling"} in pairs
    assert {"low_suction_level", "worn_pump", "pump_running_slow"} in pairs
    assert all(e["breakers"] for e in EQUIVALENCES)


@pytest.fixture(scope="module")
def station():
    rng = np.random.default_rng(31)
    st, info = random_station(rng, n_units=2, n_duty=1, vfd=True)
    drv = station_drivers(rng, st, info, 200, dt=600.0, switching=False)
    ref = StationDrivers(t=np.zeros(1), t_c=np.full(1, 15.0), z_src=np.full(1, 0.5 * (info["z_min"] + info["z_max"])),
                         z_res=np.full(1, info["z_res"]), on=np.array([[True], [False]]), f=np.full((2, 1), 50.0),
                         u_valve=np.full(1, info["x_nom"]))
    return st, info, drv, ref


def test_pump_fault_parameters(station):
    st, info, drv, ref = station
    u = st.units[0]
    c, _ = station_condition(st, [Fault("worn_pump", 8.0, "P1"), Fault("blocked_suction_strainer", 0.6, "P1")], drv)
    w = float(np.asarray(c.units[0].w).ravel()[0])
    assert wear_deficit_pp(u.pump, w) == pytest.approx(8.0, abs=1e-6)
    kb = float(np.asarray(c.units[0].k_block).ravel()[0])
    assert kb * (u.pump.q_s / u.suction.area) ** 2 / (2 * G) == pytest.approx(0.6)
    c, _ = station_condition(st, [Fault("pump_running_slow", 5.0, "P1"),
                                  Fault("wrong_impeller_or_trim", 6.0, "P1")], drv)
    assert float(np.asarray(c.units[0].k_slow)[0]) == pytest.approx(0.95)
    assert float(np.asarray(c.units[0].trim)[0]) == pytest.approx(0.94)


def test_wear_ramp_grows_deficit(station):
    st, info, drv, ref = station
    f = Fault("worn_pump", 12.0, "P1", t_start=drv.t[50], ramp_s=drv.t[150] - drv.t[50])
    c, _ = station_condition(st, [f], drv)
    w = np.asarray(c.units[0].w)
    assert w[:51].max() == 0.0 and np.all(np.diff(w[50:151]) > 0) and w[-1] == pytest.approx(w[151])
    res = simulate_station(st, drv, c)
    assert np.all(np.isfinite(res["P1.q"]))


def test_low_suction_level(station):
    st, info, drv, ref = station
    c, _ = station_condition(st, [Fault("low_suction_level", 0.8)], drv)
    lvl = drv.z_src + c.dz_src
    assert lvl.mean() == pytest.approx(st.z_min_op - 0.8)


def test_check_valve_passing_calibrated_at_reference(station):
    st, info, drv, ref = station
    c, _ = station_condition(st, [Fault("check_valve_passing", 6.0, "P2")], drv, ref)
    units = tuple(replace(u, c_cv=np.asarray(u.c_cv).ravel()[0]) for u in c.units)
    r = simulate_station(st, ref, replace(c, units=units, valve_k=1.0, scaling=0.0, c_leak=0.0, dz_src=0.0))
    assert -r["P2.q"][0] / r["P1.q"][0] * 100 == pytest.approx(6.0, rel=1e-8)


def test_leak_calibrated_at_reference(station):
    st, info, drv, ref = station
    c, _ = station_condition(st, [Fault("leak", 4.0, beta=0.62)], drv, ref)
    r = simulate_station(st, ref, replace(c, c_leak=float(np.asarray(c.c_leak).ravel()[0]), valve_k=1.0,
                                          scaling=0.0, dz_src=0.0,
                                          units=tuple(replace(u) for u in c.units)))
    assert r["Q_leak"][0] / r["Q1"][0] * 100 == pytest.approx(4.0, rel=1e-8)
    assert c.beta_leak == 0.62


def test_valve_and_scaling(station):
    st, info, drv, ref = station
    c, _ = station_condition(st, [Fault("throttled_valve", 30.0), Fault("pipe_scaling", 8.0)], drv)
    assert np.asarray(c.valve_k) == pytest.approx(0.7)
    assert np.asarray(c.scaling) == pytest.approx(8.0)
    for p in (st.main1, st.main2):  # m x the stated roughness, whatever the realised one
        assert float(p.roughness_at(np.asarray(c.scaling)[0])) == pytest.approx(8.0 * p.roughness_stated, rel=1e-15)
    base = simulate_station(st, drv)
    bad = simulate_station(st, drv, c)
    on = base["P1.on"] > 0
    assert np.all(bad["Q1"][on] < base["Q1"][on])


def test_sensor_faults_mapping(station):
    st, info, drv, ref = station
    _, sf = station_condition(st, [Fault("pressure_sensor_fault", 0.08, "PT1", mode="drift", sign=-1.0),
                                   Fault("flow_sensor_fault", 1.5, "FT1", t_start=100.0)], drv)
    assert sf[0].tag == "PT1" and sf[0].mode == "drift" and sf[0].magnitude == -0.08
    assert sf[1].magnitude == 1.5 and sf[1].t_start == 100.0


def test_filter_faults():
    rng = np.random.default_rng(32)
    pl, info = random_filtration(rng, n_filters=3, feed_mode="pump")
    drv = filtration_drivers(rng, pl, info, 100, dt=900.0)
    rated = {f.name: (info["q_rated"] / 3, 15.0) for f in pl.filters}
    with pytest.raises(ValueError, match="m_irr_end"):
        filtration_condition(pl, [Fault("clogged_filter", 1.6, "F2")], drv, rated=rated)
    m_irr = {"F1": 0.0, "F2": 0.4, "F3": 0.0}
    c, _ = filtration_condition(pl, [Fault("clogged_filter", 1.6, "F2")], drv, rated=rated, m_irr_end=m_irr)
    fl = pl.filters[1]
    q, T = rated["F2"]
    clog = np.asarray(c.clog[1]).ravel()[-1]
    # the ratio at the record end includes the irreversible fouling there
    assert clean_bed_ratio(fl, q, T, 0.4, clog) == pytest.approx(1.6, rel=1e-12)
    assert fl.clean_dp(q, viscosity(T), 0.4, clog) / fl.clean_dp(q, viscosity(T)) == pytest.approx(1.6)
    ref = replace(drv, t=drv.t[:1], t_c=np.full(1, 15.0), z_src=drv.z_src[:1], z_out=drv.z_out[:1],
                  turb=drv.turb[:1], in_service=np.ones((3, 1), bool), on=np.ones(1, bool),
                  f=None if drv.f is None else drv.f[:1], q_set=None)
    c, _ = filtration_condition(pl, [Fault("leak", 3.0, beta=0.9)], drv, ref)
    res = simulate_filtration(pl, ref, replace(c, c_leak=float(np.asarray(c.c_leak).ravel()[0]), clog=(1.0, 1.0, 1.0),
                                               scaling=0.0, dz_src=0.0))
    assert res["Q_leak"][0] / res["Q_feed"][0] * 100 == pytest.approx(3.0, rel=1e-8)


def test_train_faults():
    rng = np.random.default_rng(33)
    tr, info = random_train(rng, control="fixed")
    drv = train_drivers(rng, tr, info, 100, dt=900.0)
    hours_end = drv.lamp_hours0 + 100 * 900 / 3600
    c, _ = train_condition(tr, [Fault("uv_lamp_degraded", 30.0)], drv, lamp_hours_end=hours_end)
    k = float(np.asarray(c.lamp_k).ravel()[0])
    assert 1 - k * tr.uv.lamp_output(hours_end) == pytest.approx(0.30)
    res = simulate_train(tr, drv, c)
    on = res[f"{tr.unit.name}.on"] > 0
    # the lamp signal at the end reflects the degraded output (up to the last step's hours)
    assert res["UV1.lamp"][-1] == pytest.approx(0.70, abs=0.002)
    ref = replace(drv, t=drv.t[:1], t_c=np.full(1, 15.0), z_src=drv.z_src[:1], z_cw=drv.z_cw[:1], turb=drv.turb[:1],
                  uvt=drv.uvt[:1], on=np.ones(1, bool), f=drv.f[:1], u_valve=drv.u_valve[:1], q_sp=drv.q_sp[:1],
                  in_service=np.ones(1, bool), sleeve_cleans=())
    c, _ = train_condition(tr, [Fault("leak", 5.0, beta=0.7)], drv, ref)
    base = replace(c, c_leak=float(np.asarray(c.c_leak).ravel()[0]), clog=1.0, scaling=0.0, valve_k=1.0,
                   lamp_k=1.0, dz_src=0.0)
    r = simulate_train(tr, ref, base)
    assert r["Q_leak"][0] / r["Q1"][0] * 100 == pytest.approx(5.0, rel=1e-8)
    assert np.all(np.isfinite(res["Q1"][on]))


def test_candidate_exclusions():
    cl = candidates("station", dict(has_pump=True, has_standby=False, has_valve=True, has_strainer=True,
                                    has_pressure_tx=True, has_flowmeter=True))
    assert "check_valve_passing" in cl.excluded and "uv_lamp_degraded" in cl.excluded
    assert "clogged_filter" in cl.excluded and "worn_pump" in cl.included
    cl = candidates("train", dict(has_pump=True, has_uv=True, has_valve=True, has_filter=True, has_strainer=True,
                                  has_pressure_tx=True, has_flowmeter=True))
    assert "uv_lamp_degraded" in cl.included and "check_valve_passing" in cl.excluded
    assert len(cl.included) + len(cl.excluded) == 16
    assert "pump_running_slow" in cl.excluded and "variable-speed drive" in cl.excluded["pump_running_slow"]
    cl = candidates("train", dict(has_pump=True, has_vfd=True, has_uv=True, has_valve=True, has_filter=True))
    assert "pump_running_slow" in cl.included


def test_running_slow_needs_a_vfd():
    """Review 2026-09-24: a direct-on-line motor cannot run 3-15 % slow without an excess slip whose rotor
    loss the model does not carry, so only units on a VFD host pump_running_slow."""
    rng = np.random.default_rng(35)
    st, info = random_station(rng, n_units=1, vfd=False)
    drv = station_drivers(rng, st, info, 5, dt=600.0)
    with pytest.raises(ValueError, match="direct on line"):
        station_condition(st, [Fault("pump_running_slow", 5.0, "P1")], drv)
    station_condition(st, [Fault("wrong_impeller_or_trim", 5.0, "P1")], drv)  # trim stays hostable


def test_running_slow_equals_trim_in_electrical_power_on_a_vfd():
    rng = np.random.default_rng(36)
    st, info = random_station(rng, n_units=1, vfd=True)
    drv = station_drivers(rng, st, info, 20, dt=600.0)
    slow = simulate_station(st, drv, station_condition(st, [Fault("pump_running_slow", 5.0, "P1")], drv)[0])
    trim = simulate_station(st, drv, station_condition(st, [Fault("wrong_impeller_or_trim", 5.0, "P1")], drv)[0])
    assert slow["P1.P_el"] == pytest.approx(trim["P1.P_el"], rel=5e-3)  # a tachometer, not power, breaks it
    assert np.all(slow["P1.n"] < 0.96 * trim["P1.n"])


@pytest.fixture(scope="module")
def filt_case():
    rng = np.random.default_rng(37)
    pl, info = random_filtration(rng, n_filters=3, feed_mode="pump", fouling_30d=0.05)
    drv = filtration_drivers(rng, pl, info, 30 * 96, dt=900.0, backwash_every_h=24)
    return pl, info, drv


def test_clogged_filter_magnitude_at_record_end_includes_fouling(filt_case):
    """clogged_filter m is the clean-bed ratio at the record end, fouling included (review 2026-09-24:
    it was calibrated at M_irr = 0, so a truth of 1.3 ended the record at 2.1 x rated)."""
    pl, info, drv = filt_case
    rated = info["rated"]
    c, _, res = simulate_filtration_faults(pl, [Fault("clogged_filter", 1.3, "F2", t_start=drv.t[200], ramp_s=86400.0)],
                                           drv, rated=rated)
    fl = pl.filters[1]
    q, T = rated["F2"]
    m_end = res["F2.M_irr"][-1]
    assert m_end > 0
    assert clean_bed_ratio(fl, q, T, m_end, np.asarray(c.clog[1])[-1]) == pytest.approx(1.3, rel=1e-8)
    assert np.all(np.asarray(c.clog[1])[:201] == 1.0)  # onset kept


def test_no_fault_fouling_stays_well_below_the_clogged_minimum(filt_case):
    """60 days at the largest default fouling rate: the no-fault clean-bed rise stays near 10 %."""
    pl, info, drv = filt_case
    res = simulate_filtration(pl, drv)
    for fl in pl.filters:
        q, T = info["rated"][fl.name]
        r30 = clean_bed_ratio(fl, q, T, res[f"{fl.name}.M_irr"][-1])
        assert 1.0 < r30 < 1.08, (fl.name, r30)  # 30 days at 5 %/30 d, +- the turbidity and flow variation
        assert 2 * (r30 - 1) + 1 < VOCABULARY["clogged_filter"].m_min - 0.1


def test_train_clogged_filter_self_consistent():
    rng = np.random.default_rng(38)
    tr, info = random_train(rng, control="valve_flow", fouling_30d=0.04)
    drv = train_drivers(rng, tr, info, 10 * 96, dt=900.0)
    q, T = info["filter_rated"]
    c, _, res = simulate_train_faults(tr, [Fault("clogged_filter", 1.8)], drv, rated=(q, T))
    assert clean_bed_ratio(tr.filt, q, T, res["F1.M_irr"][-1], np.asarray(c.clog)[-1]) == pytest.approx(1.8, rel=1e-8)


def test_truth_caps_keep_plants_physical():
    """low_suction_level and blocked_suction_strainer truths are capped per plant so that the sump keeps
    the intake submergence and a flooded suction and the pump does not cavitate (review 2026-09-24: at
    3 m the sump drained below the impeller eye in every design)."""
    for seed in range(8):
        rng = np.random.default_rng(3100 + seed)
        st, info = random_station(rng, n_units=1)
        drv = station_drivers(rng, st, info, 144, dt=600.0)
        u = st.units[0]
        cap = truth_m_max("low_suction_level", st.units, st.z_min_op, drv.z_src)
        assert VOCABULARY["low_suction_level"].m_min <= cap <= 3.0
        drv22 = replace(drv, t_c=np.full(drv.t.size, 22.0))
        c, _ = station_condition(st, [Fault("low_suction_level", cap)], drv22)
        r = simulate_station(st, drv22, c)
        assert r["H_src"].min() >= level_limit(u) - 1e-9
        assert r["H_src"].min() >= max(u.z_intake_min, u.z_eye)
        assert np.all(r["P1.cav"] == 0.0)
        cap_s = truth_m_max("blocked_suction_strainer", st.units, st.z_min_op)
        assert cap_s >= VOCABULARY["blocked_suction_strainer"].m_min + 0.1
        c, _ = station_condition(st, [Fault("blocked_suction_strainer", cap_s, "P1")], drv22)
        assert np.all(simulate_station(st, drv22, c)["P1.cav"] == 0.0)
