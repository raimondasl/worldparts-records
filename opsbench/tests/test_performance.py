"""Speed: a 60-day record at 1-minute resolution simulates in seconds (vectorised)."""
import time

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
from opsim.filtration import simulate_filtration
from opsim.station import simulate_station
from opsim.train import simulate_train

N60 = 60 * 1440
pytestmark = pytest.mark.slow


def _timed(fn):
    t0 = time.perf_counter()
    out = fn()
    return out, time.perf_counter() - t0


@pytest.mark.parametrize("n_units", [1, 2, 3])
def test_station_60_days(n_units):
    rng = np.random.default_rng(900 + n_units)
    st, info = random_station(rng, n_units=n_units, n_duty=1 if n_units < 3 else 2)
    drv = station_drivers(rng, st, info, N60, dt=60.0)
    res, dt = _timed(lambda: simulate_station(st, drv))
    print(f"station {n_units} pumps: {dt:.1f} s")
    assert dt < 20.0


def test_filtration_60_days():
    rng = np.random.default_rng(910)
    pl, info = random_filtration(rng, n_filters=4, feed_mode="pump")
    drv = filtration_drivers(rng, pl, info, N60, dt=60.0)
    res, dt = _timed(lambda: simulate_filtration(pl, drv))
    print(f"filtration: {dt:.1f} s")
    assert dt < 30.0


def test_train_60_days():
    rng = np.random.default_rng(920)
    tr, info = random_train(rng, control="valve_flow")
    drv = train_drivers(rng, tr, info, N60, dt=60.0)
    res, dt = _timed(lambda: simulate_train(tr, drv))
    print(f"train: {dt:.1f} s")
    assert dt < 30.0
