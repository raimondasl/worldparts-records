"""Sensors and historian: error model, artefacts, mask, time handling, determinism."""
import numpy as np
import pandas as pd
import pytest

from opsim.core import SimResult
from opsim.historian import HistorianConfig, draw_realisations, exception_deadband, exception_deadband_reference, record
from opsim.sensors import KINDS, SensorFault, SensorSpec, draw_realisation, true_value


def _sim(N=7 * 1440, dt=60.0, q=0.08, H=40.0):
    t = np.arange(N) * dt
    days = t / 86400
    return SimResult(t=t, signals=dict(Q=np.full(N, q) * (1 + 0.1 * np.sin(2 * np.pi * days)), H=np.full(N, H),
                                       rho=np.full(N, 999.1), T=12 + 3 * np.sin(2 * np.pi * days / 7),
                                       P=np.full(N, 45e3), L=np.full(N, 3.2), f=np.full(N, 47.5)))


SPECS = [SensorSpec("FT1", "flow", "Q", (0, 500), decimals=2), SensorSpec("PT1", "pressure", "H", (0, 10), z_mount=1.5),
         SensorSpec("TT1", "temperature", "T", (0, 40), decimals=3), SensorSpec("JT1", "power", "P", (0, 100)),
         SensorSpec("LT1", "level", "L", (0, 5), z_mount=0.2), SensorSpec("SC1", "frequency", "f", (0, 50))]


def test_deadband_exact_random_cases():
    rng = np.random.default_rng(1)
    for _ in range(30):
        n = int(rng.integers(50, 3000))
        kind = rng.integers(0, 4)
        if kind == 0:
            x = rng.normal(0, 1, n)
        elif kind == 1:
            x = np.round(np.cumsum(rng.normal(0, 0.1, n)), 1)
        elif kind == 2:
            x = np.repeat(rng.normal(0, 1, n // 10 + 1), 10)[:n]
        else:
            x = np.sin(np.arange(n) / rng.uniform(5, 500)) * 3
        db = rng.uniform(0.001, 0.5)
        assert np.array_equal(exception_deadband(x, db)[0], exception_deadband_reference(x, db))


def test_true_value_conversions():
    sim = _sim(N=10)
    assert true_value(SPECS[0], sim)[0] == pytest.approx(0.08 * 3600)
    assert true_value(SPECS[1], sim)[0] == pytest.approx(999.1 * 9.80665 * (40 - 1.5) / 1e5)
    assert true_value(SPECS[4], sim)[0] == pytest.approx(3.0)
    assert true_value(SPECS[3], sim)[0] == pytest.approx(45.0)


def test_noise_and_bias_statistics_steady():
    N = 3 * 1440
    sim = _sim(N=N)
    sim.signals["Q"] = np.full(N, 0.08)
    spec = SensorSpec("FT1", "flow", "Q", (0, 300))
    real = draw_realisation(spec, np.random.default_rng(3), 0, N * 60.0)
    cfg = HistorianConfig(avg_s=60, deadband_frac=0.0, p_spike=0, p_dropout=0, p_underrange=0, frozen_runs=(0, 0))
    _, mask, _ = record(sim, [spec], {"FT1": real}, cfg, np.random.default_rng(4))
    r = mask.value_clean / mask.value_true - 1
    assert r.mean() == pytest.approx(real.bias_values[0], abs=3 * 0.0015 / np.sqrt(len(r)))
    assert r.std() == pytest.approx(0.0015, rel=0.05)  # 0.15 % of reading at 1-min averaging
    assert abs(real.bias_values[0]) <= 0.004


def test_bias_priors_within_stated_accuracy():
    rng = np.random.default_rng(5)
    for spec in SPECS:
        k = KINDS[spec.kind]
        for _ in range(50):
            real = draw_realisation(spec, rng, 0, 1)
            b = real.bias_values[0]
            if k["bias"] == "gain":
                assert abs(b) * 100 <= k["b"] < k["stated"]
            elif k["bias"] == "offset_span":
                assert abs(b) <= k["b"] / 100 * spec.span_width
            elif k["bias"] == "offset_abs":
                assert abs(b) <= k["b"]


def test_artefact_rates_mask_and_values():
    sim = _sim()
    reals = draw_realisations(SPECS, np.random.default_rng(6), 0.0, sim.t[-1] + 60)
    cfg = HistorianConfig(avg_s=60, p_spike=0.01, p_underrange=0.005)  # inflated rates to test the mechanics
    data, mask, clean = record(sim, SPECS, reals, cfg, np.random.default_rng(7))
    n = len(mask)
    assert mask.dropped.mean() == pytest.approx(0.01, abs=0.004)
    assert len(data) == int((~mask.dropped).sum())
    # under-range rows sit at the bottom of the span
    ur = mask[mask.underrange & ~mask.dropped]
    for tag, grp in ur.groupby("tag"):
        lo = next(s.span[0] for s in SPECS if s.tag == tag)
        vals = data[(data.tag == tag) & data.timestamp.isin(grp.timestamp)].value
        assert np.all(vals == lo)
    # spikes are 5-20 sigma away from the clean value
    sp = mask[mask.spike & ~mask.frozen]
    assert len(sp) > 0.5 * 0.01 * n
    assert not mask[mask.tag == "SC1"].spike.any()  # exact tag: no noise, no spikes
    # frozen runs: constant, equal to the value before, 10-180 min long
    for _, g in mask.groupby("tag"):
        fr = g.frozen.to_numpy()
        if fr.any():
            edges = np.flatnonzero(np.diff(np.r_[0, fr.astype(int), 0]))
            for a, b in zip(edges[::2], edges[1::2], strict=True):
                assert 10 <= (b - a) <= 181
    assert np.all(np.abs(mask.jitter_s) <= 5)
    assert set(data.quality) == {"Good"}


def test_frozen_values_repeat_last_value():
    sim = _sim(N=2 * 1440)
    spec = SPECS[2]
    reals = draw_realisations([spec], np.random.default_rng(8), 0.0, sim.t[-1] + 60)
    cfg = HistorianConfig(avg_s=60, p_spike=0, p_dropout=0, p_underrange=0, frozen_runs=(3, 3))
    data, mask, _ = record(sim, [spec], reals, cfg, np.random.default_rng(9))
    v = data.value.to_numpy()
    fr = mask.frozen.to_numpy()
    idx = np.flatnonzero(fr)
    assert idx.size >= 3 * 10
    assert np.all(v[idx] == v[idx - 1])


def test_daylight_saving_local_time():
    sim = _sim(N=2 * 1440)
    spec = SPECS[2]
    reals = draw_realisations([spec], np.random.default_rng(10), 0.0, sim.t[-1] + 60)
    cfg = HistorianConfig(avg_s=60, p_dropout=0, jitter_s=0, tz="Europe/Vilnius", t0_utc="2026-03-28 12:00:00")
    data, _, _ = record(sim, [spec], reals, cfg, np.random.default_rng(11))
    ts = pd.to_datetime(data.timestamp)
    gaps = np.diff(ts.to_numpy()).astype("timedelta64[s]").astype(int)
    assert 3660 in gaps  # 03:00 local does not exist: +1 h jump
    cfg = HistorianConfig(avg_s=60, p_dropout=0, jitter_s=0, tz="Europe/Vilnius", t0_utc="2026-10-24 12:00:00")
    data, _, _ = record(sim, [spec], reals, cfg, np.random.default_rng(11))
    assert data.timestamp.duplicated().any()  # 03:00-04:00 local repeats


def test_sensor_faults_offset_drift_and_recalibration():
    t = np.linspace(0, 10 * 86400, 1001)
    spec = SensorSpec("PT1", "pressure", "H", (0, 10), recal_times=(8 * 86400.0,))
    rng = np.random.default_rng(12)
    off = draw_realisation(spec, rng, 0, t[-1], SensorFault("PT1", "offset", 0.1, t_start=2 * 86400.0))
    g, o = off.gain_offset(t)
    b0, b1 = off.bias_values
    assert o[t < 2 * 86400] == pytest.approx(b0)
    assert o[(t >= 2 * 86400) & (t < 8 * 86400)] == pytest.approx(b0 + 0.1)
    assert o[t >= 8 * 86400] == pytest.approx(b1)  # recalibration: new bias, fault cleared
    spec2 = SensorSpec("FT1", "flow", "Q", (0, 500))
    dr = draw_realisation(spec2, rng, 0, t[-1], SensorFault("FT1", "drift", -2.0, t_start=0.0))
    g, o = dr.gain_offset(t)
    assert g[-1] - dr.bias_values[0] == pytest.approx(-0.02)
    assert g[500] - dr.bias_values[0] == pytest.approx(-0.01)
    x = np.linspace(100, 200, t.size)
    assert dr.invert(dr.reading(x, t), t) == pytest.approx(x)


def test_determinism_and_realisation_separation():
    sim = _sim(N=1440)
    reals = draw_realisations(SPECS, np.random.default_rng(13), 0.0, sim.t[-1] + 60)
    cfg = HistorianConfig(avg_s=300)
    d1, m1, _ = record(sim, SPECS, reals, cfg, np.random.default_rng(14))
    d2, m2, _ = record(sim, SPECS, reals, cfg, np.random.default_rng(14))
    pd.testing.assert_frame_equal(d1, d2)
    pd.testing.assert_frame_equal(m1, m2)
    d3, m3, _ = record(sim, SPECS, reals, cfg, np.random.default_rng(15))
    assert not m1.value_clean.equals(m3.value_clean)
    # the realised biases are shared: the long-run mean error agrees across realisations
    for tag in ("PT1", "TT1"):
        e1 = (m1[m1.tag == tag].value_clean - m1[m1.tag == tag].value_true).mean()
        e3 = (m3[m3.tag == tag].value_clean - m3[m3.tag == tag].value_true).mean()
        assert e1 == pytest.approx(e3, abs=0.02 * next(s.span_width for s in SPECS if s.tag == tag) / 100 + 0.01)


def test_time_weighted_average_of_held_signal():
    N = 120
    sim = SimResult(t=np.arange(N) * 60.0, signals=dict(T=np.linspace(10, 12, N)))
    spec = SensorSpec("TT1", "temperature", "T", (0, 40))
    real = draw_realisation(spec, np.random.default_rng(1), 0, N * 60.0)
    real.bias_values[:] = 0.0
    real = type(real)(spec=spec, bias_times=real.bias_times, bias_values=np.zeros(1))
    cfg = HistorianConfig(avg_s=300, deadband_frac=0.0, p_spike=0, p_dropout=0, p_underrange=0, frozen_runs=(0, 0))
    import opsim.sensors as S
    k = dict(S.KINDS["temperature"])
    S.KINDS["temperature"] = dict(k, sigma=0.0)
    try:
        _, mask, _ = record(sim, [spec], {"TT1": real}, cfg, np.random.default_rng(2))
    finally:
        S.KINDS["temperature"] = k
    ts = np.arange((N * 60) // 300 * 300)
    ref = np.interp(ts, sim.t, sim.signals["T"]).reshape(-1, 300).mean(axis=1)
    assert mask.value_clean.to_numpy() == pytest.approx(ref, abs=1e-12)
