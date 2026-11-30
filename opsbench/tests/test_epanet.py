"""Solver check (PREREGISTRATION 6.1): with slip and temperature effects off, opsim's elements exported to
EPANET 2.2 (>= 41 pump-curve points, matched resistances) agree with EPANET's steady flows and heads
within 0.2 % on each nominal archetype. Faulted states exercise the G-epa encodings."""
from dataclasses import replace

import numpy as np
import pytest

from opsim.design import (
    filtration_drivers,
    random_filtration,
    random_station,
    random_train,
    station_drivers,
    station_frequencies,
    train_drivers,
)
from opsim.epanet import (
    N_CURVE,
    filtration_check,
    filtration_inp,
    run_wntr,
    station_check,
    station_inp,
    train_check,
    train_inp,
)
from opsim.filtration import FiltrationCondition, simulate_filtration
from opsim.pump import w_for_deficit
from opsim.pumpunit import UnitCondition
from opsim.station import StationCondition, simulate_station
from opsim.train import TrainCondition, simulate_train

LIMIT = 0.002
pytestmark = pytest.mark.filterwarnings("ignore::UserWarning")


def test_curve_has_at_least_41_points():
    assert N_CURVE >= 41


@pytest.mark.parametrize("seed", range(5))
def test_station_nominal_agrees_with_epanet(seed):
    rng = np.random.default_rng(500 + seed)
    st, info = random_station(rng)
    drv = station_drivers(rng, st, info, 3, dt=3600.0, switching=False)
    on = drv.on.copy()
    on[:, :] = False
    on[: len(st.units), 0] = True  # every pump in parallel at step 0, at one speed (the operating rule)
    drv = replace(drv, on=on, f=station_frequencies(st, on, np.array([46.0, 43.0, 50.0])))
    res = simulate_station(st, drv, slip=False, temperature_effects=False)
    for k in range(3):
        fe, he, det = station_check(st, None, res, k)
        assert fe < LIMIT and he < LIMIT, (k, det)


@pytest.mark.parametrize("seed", range(5))
def test_filtration_nominal_agrees_with_epanet(seed):
    rng = np.random.default_rng(600 + seed)
    pl, info = random_filtration(rng, feed_mode=["pump", "head", "flow", "pump", "head"][seed])
    drv = filtration_drivers(rng, pl, info, 3, dt=3600.0)
    res = simulate_filtration(pl, drv, slip=False, temperature_effects=False)
    fe, he, det = filtration_check(pl, None, res, 2)
    assert fe < LIMIT and he < LIMIT, det


@pytest.mark.parametrize("seed", range(6))
def test_train_nominal_agrees_with_epanet(seed):
    rng = np.random.default_rng(700 + seed)
    tr, info = random_train(rng, control=["fixed", "valve_flow", "vfd_flow"][seed % 3],
                            meter=["up", "down"][seed % 2])
    drv = train_drivers(rng, tr, info, 3, dt=3600.0)
    res = simulate_train(tr, drv, slip=False, temperature_effects=False)
    fe, he, det = train_check(tr, None, res, 1)
    assert fe < LIMIT and he < LIMIT, det


def test_station_faults_g_epa_encodings():
    """Wear (tabulated curve), trim, strainer, throttling, scaling, a passing standby check valve
    and a leak emitter, all encoded in EPANET, still agree."""
    rng = np.random.default_rng(801)
    st, info = random_station(rng, n_units=3, n_duty=2)
    drv = station_drivers(rng, st, info, 2, dt=3600.0, switching=False)
    w = w_for_deficit(st.units[0].pump, 12.0)
    cond = StationCondition(units=(UnitCondition(w=w, k_block=3.0), UnitCondition(trim=0.93),
                                   UnitCondition(c_cv=0.02 * st.units[2].discharge.area)),
                            valve_k=0.6, scaling=7.0, c_leak=2e-4 * st.main1.area * 30, beta_leak=0.63)
    res = simulate_station(st, drv, cond, slip=False, temperature_effects=False)
    assert res["P3.q"][0] < 0  # backflow through the passing standby valve
    fe, he, det = station_check(st, cond, res, 0)
    assert fe < LIMIT and he < LIMIT, det
    # the backflow path is the extra CV pipe in EPANET
    _, flows = run_wntr(station_inp(st, cond, res, 0))
    assert flows["CVL3"] == pytest.approx(-res["P3.q"][0], rel=LIMIT)


def test_filtration_faults_g_epa_encodings():
    rng = np.random.default_rng(802)
    pl, info = random_filtration(rng, n_filters=3, feed_mode="pump")
    drv = filtration_drivers(rng, pl, info, 2, dt=3600.0)
    w = w_for_deficit(pl.feed_unit.pump, 8.0)
    cond = FiltrationCondition(unit=UnitCondition(w=w), clog=(1.0, 1.8, 1.0), c_leak=1e-3 * pl.feed1.area * 20,
                               beta_leak=0.9, scaling=6.0)
    res = simulate_filtration(pl, drv, cond, slip=False, temperature_effects=False)
    fe, he, det = filtration_check(pl, cond, res, 1)
    assert fe < LIMIT and he < LIMIT, det


def test_train_faults_g_epa_encodings():
    rng = np.random.default_rng(803)
    tr, info = random_train(rng, control="fixed")
    drv = train_drivers(rng, tr, info, 2, dt=3600.0)
    cond = TrainCondition(unit=UnitCondition(trim=0.95), clog=1.5, valve_k=0.7, c_leak=1e-3 * tr.pipe3.area * 10,
                          beta_leak=0.55, scaling=9.0)
    res = simulate_train(tr, drv, cond, slip=False, temperature_effects=False)
    fe, he, det = train_check(tr, cond, res, 1)
    assert fe < LIMIT and he < LIMIT, det


def test_nominal_inp_files_run_in_epanet():
    """plant.inp (nominal mode: stated roughness and losses, catalogue curve, filters and UV as TCVs at
    rated drop) is valid EPANET 2.2 input."""
    rng = np.random.default_rng(804)
    st, info = random_station(rng)
    res = simulate_station(st, station_drivers(rng, st, info, 2, dt=3600.0, switching=False))
    run_wntr(station_inp(st, None, res, 0, mode="nominal"))
    pl, info = random_filtration(rng, feed_mode="pump")
    res = simulate_filtration(pl, filtration_drivers(rng, pl, info, 2, dt=3600.0))
    rated = {f.name: (info["q_rated"] / len(pl.filters), 15.0) for f in pl.filters}
    inp = filtration_inp(pl, None, res, 0, mode="nominal", rated=rated)
    assert "TCVs at their rated clean drop" in inp.text()
    run_wntr(inp)
    tr, info = random_train(rng)
    res = simulate_train(tr, train_drivers(rng, tr, info, 2, dt=3600.0))
    run_wntr(train_inp(tr, None, res, 0, mode="nominal", rated=(info["q_design"], 15.0)))


def test_nominal_inp_carries_the_catalogue_curve_not_the_as_built():
    """plant.inp must not reveal the hidden as-built deviation: its HEAD curve is the catalogue curve."""
    from opsim.pump import AsBuilt

    rng = np.random.default_rng(805)
    st, info = random_station(rng, n_units=1)
    u = st.units[0]
    assert u.pump.asbuilt != AsBuilt()
    res = simulate_station(st, station_drivers(rng, st, info, 2, dt=3600.0, switching=False))
    text = station_inp(st, None, res, 0, mode="nominal").text()
    rows = [ln.split("\t") for ln in text.splitlines() if ln.startswith(" C1\t")]
    q = np.array([float(r[1]) for r in rows]) / 1000.0
    h = np.array([float(r[2]) for r in rows])
    cat = u.pump.with_asbuilt(AsBuilt())
    Qc, Hc, _ = cat.delivered_curve(n=N_CURVE)
    keep = Hc >= 0
    Qc, Hc = Qc[keep], Hc[keep]
    Qc[0] = max(Qc[0], 0.0)
    assert np.allclose(q, Qc, rtol=1e-9, atol=1e-12) and np.allclose(h, Hc, rtol=1e-9)
    Qa, Ha, _ = u.pump.delivered_curve(n=N_CURVE)
    assert not np.allclose(q, Qa[Ha >= 0], rtol=1e-4)
