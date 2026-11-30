"""Archetype solvers: conservation, element balances, energy order, slow states, determinism and
robustness over random draws."""
import os

import numpy as np
import pytest
from archetype_checks import filtration_euler, filtration_invariants, power_order, station_invariants, train_invariants

from opsim.design import (
    filtration_drivers,
    random_filtration,
    random_station,
    random_train,
    station_drivers,
    train_drivers,
)
from opsim.filtration import simulate_filtration
from opsim.pumpunit import UnitCondition
from opsim.station import StationCondition, simulate_station
from opsim.train import TrainCondition, simulate_train

TOL = 1e-9
N_DRAWS = int(os.environ.get("OPSIM_DRAWS", "40"))


def _station_case(seed, N=300, dt=600.0, faulty=False):
    rng = np.random.default_rng(seed)
    st, info = random_station(rng)
    drv = station_drivers(rng, st, info, N, dt=dt)
    cond = None
    if faulty:
        ucs = [UnitCondition(w=rng.uniform(0, 0.2), c_cv=rng.uniform(0, 2e-3) * st.units[0].discharge.area,
                             k_block=rng.uniform(0, 5)) for _ in st.units]
        cond = StationCondition(units=tuple(ucs), c_leak=rng.uniform(0, 1e-4) * st.main1.area * 100,
                                beta_leak=rng.uniform(0.5, 1.0), valve_k=rng.uniform(0.3, 1.0),
                                scaling=rng.uniform(0, 10))
        # a pump-off pressure hold: valve shut, pumps off for an hour
        on = drv.on.copy()
        u = drv.u_valve.copy()
        on[:, 100:106] = False
        u[99:107] = 0.0
        from dataclasses import replace
        drv = replace(drv, on=on, u_valve=u)
    return st, drv, cond


@pytest.mark.parametrize("seed", range(6))
@pytest.mark.parametrize("faulty", [False, True])
def test_station_conservation_and_balances(seed, faulty):
    st, drv, cond = _station_case(seed, faulty=faulty)
    res = simulate_station(st, drv, cond)
    cont, en = station_invariants(st, cond, res)
    assert cont < TOL
    assert en < TOL
    assert power_order(res, [u.name for u in st.units]) <= 1e-12


@pytest.mark.parametrize("seed", range(6))
def test_filtration_conservation_balances_and_euler(seed):
    rng = np.random.default_rng(100 + seed)
    pl, info = random_filtration(rng)
    drv = filtration_drivers(rng, pl, info, 400, dt=300.0, backwash_every_h=8)
    res = simulate_filtration(pl, drv)
    cont, en = filtration_invariants(pl, None, res)
    assert cont < TOL
    assert en < TOL
    assert filtration_euler(pl, drv, res) < 1e-8  # kg/m2 (relaxation tolerance 1e-11 relative)
    if pl.feed_mode == "pump":
        assert power_order(res, [pl.feed_unit.name]) <= 1e-12


@pytest.mark.parametrize("seed", range(6))
def test_train_conservation_and_balances(seed):
    rng = np.random.default_rng(200 + seed)
    tr, info = random_train(rng)
    drv = train_drivers(rng, tr, info, 400, dt=300.0)
    cond = TrainCondition(c_leak=rng.uniform(0, 1e-4) * tr.pipe3.area * 100, beta_leak=0.8)
    res = simulate_train(tr, drv, cond)
    cont, en = train_invariants(tr, cond, res)
    assert cont < TOL
    assert en < TOL
    assert power_order(res, [tr.unit.name]) <= 1e-12
    s = res.signals
    on = s[f"{tr.unit.name}.on"] > 0
    if tr.control == "vfd_flow":
        sp = np.asarray(drv.q_sp)[on]
        meas = (s["Q1"] if tr.meter == "up" else s["Q2"])[on]
        inside = (s[f"{tr.unit.name}.f"][on] > tr.f_min + 1e-9) & (s[f"{tr.unit.name}.f"][on] < tr.f_max - 1e-9)
        assert np.all(np.abs(meas - sp)[inside] <= 1e-9 * sp[inside])


def test_pocket_pressure_hold_tight_vs_passing():
    """Pumps off with the discharge valve shut: the header holds with tight check valves and decays to
    the sump level with a passing one."""
    rng = np.random.default_rng(5)
    st, info = random_station(rng, n_units=2, n_duty=1)
    N = 40
    drv = station_drivers(rng, st, info, N, dt=60.0, switching=False)
    from dataclasses import replace
    on = drv.on.copy()
    on[:, 20:] = False
    u = drv.u_valve.copy()
    u[19:] = 0.0
    drv = replace(drv, on=on, u_valve=u)
    tight = simulate_station(st, drv)
    passing = simulate_station(st, drv, StationCondition(units=(UnitCondition(), UnitCondition(c_cv=1e-3))))
    h_t = tight["H_hdr"]
    h_p = passing["H_hdr"]
    assert np.all(np.abs(np.diff(h_t[20:])) < 1e-9)  # holds
    assert h_p[-1] - passing["H_src"][-1] < 0.05 * (h_p[19] - passing["H_src"][19])  # decays


def test_determinism():
    st, drv, cond = _station_case(3, faulty=True)
    a = simulate_station(st, drv, cond)
    b = simulate_station(st, drv, cond)
    for k in a.keys():
        assert np.array_equal(a[k], b[k], equal_nan=True), k
    rng1, rng2 = np.random.default_rng(9), np.random.default_rng(9)
    s1, _ = random_station(rng1)
    s2, _ = random_station(rng2)
    assert s1 == s2


def _run_draw(arch, seed, N=100):
    rng = np.random.default_rng(seed)
    if arch == "station":
        st, info = random_station(rng)
        drv = station_drivers(rng, st, info, N, dt=1800.0)
        res = simulate_station(st, drv)
    elif arch == "filtration":
        pl, info = random_filtration(rng)
        drv = filtration_drivers(rng, pl, info, N, dt=1800.0, backwash_every_h=12)
        res = simulate_filtration(pl, drv)
    else:
        tr, info = random_train(rng)
        drv = train_drivers(rng, tr, info, N, dt=1800.0)
        res = simulate_train(tr, drv)
    bad = [k for k, v in res.signals.items()
           if np.any(~np.isfinite(v)) and not (k.endswith("npsha") or k.endswith("npsh3") or k.endswith("turb_out"))]
    return bad


@pytest.mark.parametrize("arch", ["station", "filtration", "train"])
def test_random_draws_no_nan_no_failure(arch):
    """No NaN and no non-convergence over random draws (OPSIM_DRAWS, 1,000 in the release check)."""
    base = {"station": 10_000, "filtration": 20_000, "train": 30_000}[arch]
    for k in range(N_DRAWS):
        assert _run_draw(arch, base + k) == [], (arch, base + k)


def test_reservoir_level_mass_balance():
    """Reservoir level integrated explicitly: z[k+1] = z[k] + dt (Q_in - demand)/A to 1e-9 m."""
    from opsim.levels import simulate_with_balance

    rng = np.random.default_rng(77)
    st, info = random_station(rng, n_units=2, n_duty=1)
    drv = station_drivers(rng, st, info, 600, dt=300.0)
    base = simulate_station(st, drv)
    demand = base["Q2"].mean() * (1 + 0.3 * np.sin(2 * np.pi * drv.t / 86400))
    res, z = simulate_with_balance(lambda d: simulate_station(st, d), drv, "z_res", "Q2", 800.0, demand, info["z_res"])
    ref = np.empty_like(z)
    ref[0] = info["z_res"]
    for k in range(z.size - 1):
        ref[k + 1] = ref[k] + 300.0 * (res["Q2"][k] - demand[k]) / 800.0
    assert np.max(np.abs(z - ref)) < 1e-9
    assert np.array_equal(res["H_res"], z)


def test_zero_fault_station_runs_on_the_catalogue_fit_at_catalogue_speed():
    """No faults, identity as built, shaft at catalogue speed: every solved operating point lies on the
    fitted catalogue curve (which reproduces the catalogue within the recorded fit residual)."""
    from dataclasses import replace as rp

    from opsim.pump import AsBuilt

    rng = np.random.default_rng(88)
    st, info = random_station(rng, n_units=1, vfd=True)
    u = st.units[0]
    u = rp(u, pump=u.pump.with_asbuilt(AsBuilt()))
    st = rp(st, units=(u,))
    N = 50
    drv = station_drivers(rng, st, info, N, dt=3600.0, switching=False)
    f_cat = (u.pump.n_ref + u.motor.slip_rpm_fl) * u.motor.poles / 120.0
    z_res = info["z_res"] + np.linspace(-8, 4, N)  # sweep the operating point along the curve
    drv = rp(drv, f=np.full((1, N), f_cat), z_res=z_res)
    res = simulate_station(st, drv, slip=False)
    assert res["P1.n"] == pytest.approx(u.pump.n_ref, rel=1e-14)
    x = res["P1.q"] / u.pump.q_s
    h_fit = u.pump.h_s * u.pump.shape.h(x)
    assert res["P1.H"] == pytest.approx(h_fit, rel=1e-12)
    assert np.ptp(x) > 0.2
    fit = info["fit"]
    assert max(abs(r) for r in fit.head_resid_pct) < 5.0  # grade 2B


def test_parallel_pumps_are_never_dead_headed():
    """Review 2026-09-24: VFD units on their own phase-shifted schedules beside 50 Hz units ran dead-headed
    (24 of 125 units, up to 31 % of their running time). The drivers now run parallel pumps at one speed."""
    for seed in range(12):
        rng = np.random.default_rng(1000 + seed)
        st, info = random_station(rng, n_units=3, n_duty=2)
        drv = station_drivers(rng, st, info, 144 * 4, dt=600.0)
        res = simulate_station(st, drv)
        for u in st.units:
            on = res[f"{u.name}.on"] > 0
            assert np.all(res[f"{u.name}.q"][on] > 1e-6), (seed, u.name)
