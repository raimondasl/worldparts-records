"""Media filter, UV reactor and the explicit integrator against hand calculations."""
import numpy as np
import pytest

from opsim.relax import anderson_fixed_point, integrate_euler
from opsim.treatment import MediaFilter, UVReactor, branch_flow, kozeny_carman_r, sleeve_factor


def test_kozeny_carman_hand_calculation():
    # one layer: L 1 m, d 0.8 mm, eps 0.42, psi 0.8; A 10 m2; Q 100 m3/h; mu 1.138e-3 Pa s
    r = kozeny_carman_r([(1.0, 0.8e-3, 0.42, 0.8)], 10.0)
    v = 100 / 3600 / 10.0
    dp_hand = 180 * 1.138e-3 * (1 - 0.42) ** 2 * 1.0 * v / (0.42**3 * (0.8 * 0.8e-3) ** 2)
    assert r * 1.138e-3 * (100 / 3600) == pytest.approx(dp_hand, rel=1e-12)


def test_filter_dp_form():
    f = MediaFilter(name="F", area=10.0, r_kc=5e7, k_u=2e5, a_dep=0.4, b_dep=0.05)
    q, mu = 0.03, 1.1e-3
    for M, Mi, clog in [(0.0, 0.0, 1.0), (2.0, 0.3, 1.0), (1.0, 0.0, 1.5)]:
        dp, ddp = f.dp(q, mu, M, Mi, clog)
        lin = 5e7 * clog * (1 + 0.4 * Mi) * mu * (1 + 0.4 * M + 0.05 * M * M)
        assert dp == pytest.approx(lin * q + 2e5 * q * q, rel=1e-14)
        assert ddp == pytest.approx(lin + 4e5 * q)


def test_branch_flow_inverts_loss():
    a, b = 120.0, 3000.0
    d = np.array([-2.0, 0.0, 0.5, 3.0])
    q, dq = branch_flow(d, a, b)
    assert a * q + b * q * np.abs(q) == pytest.approx(d, abs=1e-13)
    assert dq == pytest.approx(1.0 / (a + 2 * b * np.abs(q)))


def test_uv_dose_is_fluence_rate_times_residence_time():
    uv = UVReactor(name="UV", volume=0.2, e0=10.0, uvt_ref=95.0, path_cm=5.0, sensor_cm=3.0, i0_sensor=100.0)
    q = 0.05
    assert uv.dose(q, 1.0, 1.0, 95.0) == pytest.approx(10.0 * 0.2 / 0.05)  # E V/Q
    assert uv.dose(q, 0.8, 0.9, 95.0) == pytest.approx(10.0 * 0.8 * 0.9 * 4.0)
    # sensor = lamp x sleeve x UVT^(d_s) relative to the reference
    assert uv.sensor(0.8, 0.9, 90.0) == pytest.approx(100.0 * 0.72 * (0.90 / 0.95) ** 3)
    # fluence-rate UVT factor: Beer-Lambert average over the path, 1 at the reference
    t = 0.90
    g = (1 - t**5) / (5 * np.log(1 / t))
    t0 = 0.95
    g0 = (1 - t0**5) / (5 * np.log(1 / t0))
    assert uv.fluence_rate(1.0, 1.0, 90.0) == pytest.approx(10.0 * g / g0)
    assert uv.dose(0.0, 1, 1, 95) == 0.0


def test_lamp_ageing_and_sleeve():
    uv = UVReactor(name="UV", volume=0.1, e0=10.0, lamp_life_h=12000.0, eoll=0.85)
    assert uv.lamp_output(0.0) == 1.0
    assert uv.lamp_output(12000.0) == pytest.approx(0.85)
    assert uv.lamp_output(6000.0, 0.9) == pytest.approx(0.9 * 0.925)
    t = np.arange(0, 3 * 86400, 3600.0)
    s = sleeve_factor(t, [86400.0], 0.02)
    assert s[0] == 1.0 and s[23] == pytest.approx(1 - 0.02 * 23 / 24)
    assert s[24] == 1.0  # wiped


def test_integrate_euler_with_resets():
    rng = np.random.default_rng(0)
    rate = rng.uniform(0, 1, 200)
    dt = rng.uniform(30, 90, 200)
    reset = rng.random(200) < 0.05
    s = integrate_euler(0.7, dt, rate, reset=reset, reset_value=0.0)
    ref = np.empty(200)
    ref[0] = 0.7
    for k in range(199):
        ref[k + 1] = 0.0 if reset[k] else ref[k] + dt[k] * rate[k]
    assert s == pytest.approx(ref, rel=1e-12, abs=1e-12)


def test_anderson_finds_explicit_euler_solution():
    # ds/dt = -s * (1 + sin t) as a causal fixed point on a grid vs the sequential recursion
    n = 400
    dt = np.full(n, 0.05)
    t = np.arange(n) * 0.05

    def phi(s):
        return integrate_euler(1.0, dt, -s * (1 + np.sin(t)))

    s, it = anderson_fixed_point(phi, np.ones(n), np.ones(n), tol=1e-13)
    ref = np.empty(n)
    ref[0] = 1.0
    for k in range(n - 1):
        ref[k + 1] = ref[k] - dt[k] * ref[k] * (1 + np.sin(t[k]))
    assert s == pytest.approx(ref, abs=1e-12)
    assert it < 60
