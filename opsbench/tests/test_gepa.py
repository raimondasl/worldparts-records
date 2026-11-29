"""G-epa: EPANET 2.2 truth runs and the G-epa oracle's reproduction of them (sealed appendix A6.10)."""

from dataclasses import replace

import numpy as np
import pytest

from generators.epaforms import Curves, speed_efficiency, tabulate
from generators.gepa import Toolkit, gepa_condition, reference_signals, simulate_gepa
from opsim.faults import Fault
from opsim.pump import AsBuilt, delivered_head_at
from validation.engine import NONE, Hyp
from validation.fixtures import station_task
from validation.models.gepa import GepaOracleStation


def _task(seed=41, n_units=1, days=0.05, vfd=True):
    return station_task(seed, [], n_units=n_units, n_duty=1, days=days, vfd=vfd)


def test_tabulated_curve_is_the_wear_model_at_its_points():
    t = _task()
    u = t.plant.units[0]
    ab = u.pump.asbuilt
    abd = dict(f_q=ab.f_q, f_h=ab.f_h, s_h=ab.s_h, f_l=ab.f_l, s_l=ab.s_l)
    for w in (0.0, 0.12, 0.4):
        Q, H, E = tabulate(u.pump.with_asbuilt(AsBuilt()), abd, np.array([w]), 1.0)
        assert Q.shape == (61, 1) and Q[0, 0] == 0.0 and H[-1, 0] == 0.0
        assert np.all(np.diff(Q[:, 0]) > 0) and np.all(np.diff(H[:, 0]) < 0)
        np.testing.assert_allclose(delivered_head_at(u.pump, Q[1:-1, 0], 1.0, w), H[1:-1, 0], rtol=1e-12, atol=1e-9)


def test_efficiency_speed_adjustment_is_epanets():
    """EPANET 2.2's pump efficiency at speed s (Sarbu-Borza) read from the DLL (EN_PUMP_EFFIC) equals
    ``speed_efficiency``; the shaft power of G-epa is rho g Q H over it."""
    t = _task()
    st = t.plant
    cond, _ = gepa_condition(st, [], t.drivers, t.ref_drivers)
    from generators.gepa import curve_tables, truth_inp

    tables = [curve_tables(u, np.array([0.0]), 1.0) for u in st.units]
    text = truth_inp(st, cond, 3.0, st.valve.kv(0.8) * 0 + 40.0, 15.0, 0.8, tables)
    e = Toolkit(text)
    try:
        pu = e.link("PU1")
        Q, H, E = tables[0]
        for s in (1.0, 0.93, 0.85):
            e.set_link(pu, 5, s)
            e.solve()
            q = e.link_value(pu, 8) / 1000.0
            eff = e.link_value(pu, 17)
            ref = float(speed_efficiency(np.interp(q / s, Q[:, 0], E[:, 0]), s))
            assert eff == pytest.approx(ref, rel=1e-6)
    finally:
        e.close()


CASES = [
    (41, 1, [], NONE, 1e-9),
    (31, 1, [Fault("worn_pump", 8.0, "P1")], Hyp((("worn_pump", "P1"),)), 1e-9),
    (31, 1, [Fault("throttled_valve", 30.0)], Hyp((("throttled_valve", None),)), 1e-9),
    (41, 1, [Fault("leak", 5.0, beta=0.7)], Hyp((("leak", None),)), 1e-8),
    (31, 1, [Fault("blocked_suction_strainer", 1.0, "P1"), Fault("pipe_scaling", 10.0)],
     Hyp((("blocked_suction_strainer", "P1"), ("pipe_scaling", None))), 1e-9),
    # two units: EPANET's closed links (a stopped pump behind its check valve) pass a residual flow of about
    # 1e-7 of the station flow, which the oracle's tight check valve does not
    (41, 2, [Fault("check_valve_passing", 6.0, "P2")], Hyp((("check_valve_passing", "P2"),)), 1e-6),
    (41, 2, [Fault("pump_running_slow", 6.0, "P1")], Hyp((("pump_running_slow", "P1"),)), 1e-6),
]


@pytest.mark.parametrize("seed,nu,faults,hyp,tol", CASES)
def test_gepa_oracle_reproduces_epanet_at_the_truth(seed, nu, faults, hyp, tol):
    """The oracle's vectorised EPANET forms at the true parameters (hidden multipliers placed exactly) give
    EPANET's flows, heads, speeds and powers of every period."""
    t = station_task(seed, [], n_units=nu, n_duty=1, days=0.05, vfd=True)
    st = t.plant
    cond, _ = gepa_condition(st, faults, t.drivers, t.ref_drivers)
    sim = simulate_gepa(st, t.drivers, cond)
    t2 = replace(t, generator="G-epa", faults=faults, sim=sim)
    m = GepaOracleStation(t2)
    ov = {u.name: dict(rs=u.suction.roughness, us=u.suction.u_minor, ustr=u.u_strainer, rd=u.discharge.roughness,
                       ud=u.discharge.u_minor, uchk=u.u_check) for u in st.units}
    ov["main"] = dict(rm=st.main1.roughness, um1=st.main1.u_minor, um2=st.main2.u_minor, uo=st.outlet.u_minor,
                      ro=st.outlet.roughness)
    m.override = ov
    s = sim.signals
    N = len(t.drivers.t)
    m.inputs = dict(T=s["T"], H_src=np.asarray(t.drivers.z_src, float), H_res=s["H_res"],
                    on=np.asarray(t.drivers.on, bool), f=np.asarray(t.drivers.f, float), x=s["x_valve"],
                    t=np.asarray(t.drivers.t, float), n=N, level_mean=np.nan, t0=0.0, t_end=t.t_end)
    sp = m.param_space(hyp)
    th = sp.x0.copy()
    for u in st.units:
        for k in ("f_q", "f_h", "s_h", "f_l", "s_l"):
            th[sp.index(f"{u.name}.{k}")] = getattr(u.pump.asbuilt, k)
    for f in faults:
        key = f"{f.name}@{f.target}" if f.name not in ("leak", "throttled_valve", "pipe_scaling") else f.name
        th[sp.index(key)] = f.magnitude
        if f.name == "leak":
            th[sp.index("leak.beta")] = f.beta
    out = m.simulate(th[None, :], hyp)
    for k in ["Q1", "Q2", "H_hdr", "H_leak", "H_vin"] + [f"{u.name}.{q}" for u in st.units
                                                        for q in ("q", "H_suc", "H_dis", "P_el", "n")]:
        a, b = out[k][0], s[k]
        assert np.max(np.abs(a - b)) <= tol * max(np.max(np.abs(b)), 1e-9), k


def test_flow_fault_magnitudes_hold_at_the_reference_point():
    t = _task(n_units=2)
    st = t.plant
    cond, _ = gepa_condition(st, [Fault("leak", 4.0, beta=0.8), Fault("check_valve_passing", 7.0, "P2")],
                             t.drivers, t.ref_drivers)
    r = reference_signals(st, cond, t.ref_drivers)
    back = -r["P2.q"][0] / r["P1.q"][0] * 100.0
    assert back == pytest.approx(7.0, rel=1e-8)
    assert r["Q_leak"][0] > 0.0


def test_daily_wear_steps_under_gepa():
    """F1 under G-epa: the first day runs at d0 and the last at d1 (tabulated from the wear model)."""
    t = station_task(23, [], n_units=1, n_duty=1, days=3.0, vfd=False, switching=False)
    st = t.plant
    cond, _ = gepa_condition(st, [], t.drivers, t.ref_drivers, f1=dict(target="P1", d0=4.0, d1=9.0))
    wd = cond.wear_days["P1"]
    assert wd.size == 3
    from opsim.pump import wear_deficit_pp

    np.testing.assert_allclose(wear_deficit_pp(st.units[0].pump, wd), [4.0, 6.5, 9.0], atol=1e-6)
    Q, H, E = tabulate(st.units[0].pump.with_asbuilt(AsBuilt()), {k: getattr(st.units[0].pump.asbuilt, k) for k in
                                                                     ("f_q", "f_h", "s_h", "f_l", "s_l")}, wd, 1.0)
    h = Curves(Q, H, E).head(np.full(3, st.units[0].pump.q_s), np.arange(3))[0]
    assert np.all(np.diff(h) < 0)


def test_r2_tachometer_reads_the_shaft_not_the_trim():
    """R2 treats a trimmed impeller as a speed factor on the hydraulics; its tachometer reading is the shaft
    speed, which a trim does not lower (generator-stage finding: it used to read the trim as a slower shaft).
    A drive speed deficit does lower it."""
    from validation.pipeline import ESTIMATORS, TaskContext

    t = station_task(31, [], n_units=1, n_duty=1, days=0.05, vfd=True, sensor_kw=dict(speed=True))
    ctx = TaskContext(t)
    model = ctx.model(ESTIMATORS["R2"])
    model.bin_of = ctx.bins.bin_of
    model.set_inputs(ctx.samples(ESTIMATORS["R2"], None), ctx.log, ctx.bins.eval_idx, ctx.t_int)
    out = {}
    for name in ("none", "wrong_impeller_or_trim", "pump_running_slow"):
        hyp = NONE if name == "none" else Hyp(((name, "P1"),))
        sp = model.param_space(hyp)
        th = sp.x0.copy()
        if name != "none":
            th[sp.index(f"{name}@P1")] = 8.0
        out[name] = float(np.median(model.simulate(th[None, :], hyp)["P1.n"][0]))
    assert abs(out["wrong_impeller_or_trim"] / out["none"] - 1.0) < 0.01  # only the load's slip changes
    assert abs(out["pump_running_slow"] / out["none"] - 0.92) < 0.01
