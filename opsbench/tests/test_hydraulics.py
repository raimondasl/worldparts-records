"""Pipes, valves, leaks and the root solver against hand calculations."""
import numpy as np
import pytest

from opsim.hydraulics import C_KV, SHUTOFF_CMD, Pipe, Valve, friction_factor, leak_flow, minor_loss, positioner_play
from opsim.roots import ConvergenceError, rtsafe
from opsim.water import G


def test_colebrook_residual_machine_precision():
    re = np.geomspace(4000, 1e8, 400)
    for rr in (0.0, 1e-6, 1e-4, 1e-3, 1e-2, 5e-2):
        f, _ = friction_factor(re, np.full(re.size, rr))
        res = 1 / np.sqrt(f) + 2 * np.log10(rr / 3.7 + 2.51 / (re * np.sqrt(f)))
        assert np.max(np.abs(res)) < 1e-12


def test_colebrook_reference_values():
    # values from iterating the Colebrook equation by hand (fixed point, 50 iterations)
    for re, rr in [(1e5, 1e-4), (1e6, 0.0), (3e4, 1e-3)]:
        y = 7.0
        for _ in range(50):
            y = -2 * np.log10(rr / 3.7 + 2.51 * y / re)
        f, _ = friction_factor(np.array([re]), np.array([rr]))
        assert f[0] == pytest.approx(1 / y**2, rel=1e-12)
    f, _ = friction_factor(np.array([1e5]), np.array([1e-4]))
    assert f[0] == pytest.approx(0.0185, abs=2e-4)  # Moody chart


def test_laminar_and_transition_continuity():
    f, d = friction_factor(np.array([1000.0, 2000.0]), np.zeros(2))
    assert f == pytest.approx([0.064, 0.032])
    assert d == pytest.approx([-1.0, -1.0])
    f4, _ = friction_factor(np.array([4000.0 - 1e-9, 4000.0]), np.zeros(2))
    assert f4[0] == pytest.approx(f4[1], rel=1e-9)


def test_dlnf_dlnre_matches_numerical():
    re = np.array([5e3, 5e4, 5e5, 5e6])
    rr = np.full(4, 1e-4)
    f, d = friction_factor(re, rr)
    f2, _ = friction_factor(re * (1 + 1e-6), rr)
    assert d == pytest.approx(np.log(f2 / f) / np.log(1 + 1e-6), rel=1e-4)


def test_pipe_loss_hand_calculation():
    p = Pipe(length=1000.0, diameter=0.3, roughness=0.1e-3, k_minor=2.0, u_minor=1.05)
    q, nu = 0.1, 1.0e-6
    v = q / (np.pi * 0.3**2 / 4)
    re = v * 0.3 / nu
    f, _ = friction_factor(np.array([re]), np.array([0.1e-3 / 0.3]))
    h_hand = (f[0] * 1000 / 0.3 + 2.0 * 1.05) * v**2 / (2 * G)
    h, dh = p.loss(q, nu)
    assert h == pytest.approx(h_hand, rel=1e-12)
    hm, _ = p.loss(-q, nu)
    assert hm == pytest.approx(-h_hand, rel=1e-12)  # odd in q
    h2, _ = p.loss(q * (1 + 1e-7), nu)
    assert dh == pytest.approx((h2 - h) / (q * 1e-7), rel=1e-5)
    # laminar limit at zero flow (Hagen-Poiseuille)
    _, d0 = p.loss(0.0, nu)
    assert d0 == pytest.approx(32 * nu * 1000 / (G * 0.3**2 * (np.pi * 0.3**2 / 4)), rel=1e-12)


def test_scaling_raises_loss():
    p = Pipe(length=500.0, diameter=0.2, roughness=0.05e-3)
    h1, _ = p.loss(0.05, 1e-6)
    h5, _ = p.loss(0.05, 1e-6, scaling=5.0)
    assert h5 > h1 * 1.1


def test_scaling_is_defined_against_the_stated_roughness():
    """pipe_scaling m gives m x the stated roughness, whatever the hidden realised roughness (review
    2026-09-24: the fault used to multiply the realised roughness, so m = 5 gave 2.7-9.8 x stated)."""
    for real in (0.5, 1.0, 2.0):  # the nuisance band realised/stated
        p = Pipe(length=800.0, diameter=0.3, roughness=real * 0.1e-3, roughness_stated=0.1e-3)
        assert p.roughness_at(0.0) == pytest.approx(real * 0.1e-3)
        assert p.roughness_at(8.0) == pytest.approx(0.8e-3, rel=1e-15)
        assert p.roughness_at(0.3) == pytest.approx(real * 0.1e-3)  # a thin scale does not smooth the pipe
        ref = Pipe(length=800.0, diameter=0.3, roughness=0.8e-3, roughness_stated=0.1e-3)
        assert p.loss(0.1, 1.1e-6, 8.0)[0] == pytest.approx(ref.loss(0.1, 1.1e-6)[0], rel=1e-15)
    # scaling given per step (a ramp) broadcasts over the flow array
    p = Pipe(length=800.0, diameter=0.3, roughness=0.15e-3, roughness_stated=0.1e-3)
    h, _ = p.loss(np.full(4, 0.1), 1.1e-6, np.array([0.0, 1.0, 5.0, 10.0]))
    assert h[0] == h[1] and np.all(np.diff(h[1:]) > 0)


def test_minor_loss():
    h, d = minor_loss(0.05, 3.0, 0.01)
    assert h == pytest.approx(3.0 * (5.0**2) / (2 * G))
    assert d == pytest.approx(2 * h / 0.05)


def test_valve_inherent_characteristic_hand_values():
    """VDI/VDE 2173 equal percentage R^(x-1) above a linear toe tangent at x_t = 1/ln R."""
    for R in (30.0, 50.0):
        v = Valve(kv_max=400.0, rangeability=R)
        xt = 1 / np.log(R)
        assert v.x_toe == pytest.approx(xt)
        assert v.kv(0.0) == 0.0  # the toe closes the valve
        assert v.kv(1.0) == pytest.approx(400.0)
        assert v.kv(0.5) == pytest.approx(400.0 * R**-0.5, rel=1e-14)
        assert v.kv(0.8) == pytest.approx(400.0 * R**-0.2, rel=1e-14)
        assert v.kv(0.2) == pytest.approx(400.0 * np.e * np.log(R) * 0.2 / R, rel=1e-14)  # toe (0.2 < x_t)
        # continuous with a continuous slope at the toe
        e = 1e-9
        assert v.kv(xt - e) == pytest.approx(v.kv(xt + e), rel=1e-7)
        s_lo = (v.kv(xt - e) - v.kv(xt - 2 * e)) / e
        s_hi = (v.kv(xt + 2 * e) - v.kv(xt + e)) / e
        assert s_lo == pytest.approx(s_hi, rel=1e-5)
        x = np.linspace(0.0, 1, 101)
        assert v.position_for_kv(v.kv(x)) == pytest.approx(x, abs=1e-12)
        assert np.all(np.diff(v.kv(x)) > 0)
        assert v.position_for_kv(-1.0) < 0 and v.position_for_kv(500.0) > 1  # unclipped inverse


def test_valve_form_is_not_the_zero_at_closed_shifted_form():
    """Independence review 2026-09-24: the first form, (R^(x-1) - 1/R)/(1 - 1/R), is worldparts' valve
    formula (up to its leakage floor). The truth form differs from it by 1-11 % over the operating travel."""
    for R in (30.0, 50.0):
        v = Valve(kv_max=1.0, rangeability=R)
        x = np.linspace(0.6, 0.9, 31)
        shifted = (R ** (x - 1) - 1 / R) / (1 - 1 / R)
        assert np.min(v.kv(x) / shifted - 1) > 0.009


def test_valve_datasheet_table():
    """plant.md prints the characteristic as a Kv table at 10 % travel (3 significant figures);
    interpolating it log-linearly in the equal-percentage range reproduces the truth within the rounding."""
    v = Valve(kv_max=412.0, rangeability=30.0)
    trav, kv = v.datasheet_table()
    assert trav.tolist() == list(range(0, 101, 10)) and kv[0] == 0.0 and kv[-1] == 412.0
    assert kv == pytest.approx(v.kv(trav / 100), rel=5e-3)
    x = np.linspace(0.3, 1.0, 71)
    ok = trav >= 30
    est = np.exp(np.interp(x * 100, trav[ok], np.log(kv[ok])))
    assert est == pytest.approx(v.kv(x), rel=6e-3)
    # even plain linear interpolation of the table stays inside the 5 % Kv tolerance floor
    assert np.interp(x * 100, trav, kv) == pytest.approx(v.kv(x), rel=0.03)


def test_valve_head_loss_kv_definition():
    # Kv: 1 bar at Kv m3/h of water; head loss is density-independent: h = 1e5/(1000 g) (Q/Kv)^2
    v = Valve(kv_max=100.0)
    h, _ = v.loss(100.0 / 3600.0, 1.0)
    assert h == pytest.approx(1e5 / (1000 * G))
    assert C_KV == pytest.approx(1e5 / (1000 * G))


def naive_play(u, db):
    y = np.empty_like(u)
    last = u[0]
    for k, uk in enumerate(u):
        last = min(max(last, uk - db), uk + db)
        y[k] = 0.0 if uk <= SHUTOFF_CMD else last
    return y


def test_positioner_play_matches_loop():
    rng = np.random.default_rng(3)
    for _ in range(20):
        u = np.clip(np.cumsum(rng.normal(0, 0.004, 500)) + 0.5, 0, 1)
        u[rng.integers(0, 500, 5)] = 0.0
        assert positioner_play(u, 0.005) == pytest.approx(naive_play(u, 0.005), abs=1e-15)


def test_positioner_step_lags_by_deadband():
    y = positioner_play(np.r_[np.full(5, 0.5), np.full(5, 0.6)], 0.005)
    assert y[-1] == pytest.approx(0.595)
    y = positioner_play(np.r_[np.full(5, 0.6), np.full(5, 0.5)], 0.005)
    assert y[-1] == pytest.approx(0.505)


def test_leak_law():
    q, dq = leak_flow(np.array([0.0, 4.0, 9.0, -1.0]), 0.002, 0.7)
    assert q == pytest.approx([0.0, 0.002 * 4**0.7, 0.002 * 9**0.7, 0.0])
    assert dq[3] == 0.0 and dq[1] == pytest.approx(0.002 * 0.7 * 4**-0.3)


def test_rtsafe_monotone_roots_and_bracket_check():
    a = np.linspace(0.5, 5, 1000)

    def fun(x, idx):
        aa = a if idx is None else a[idx]
        return x**3 + aa * x - 10.0, 3 * x**2 + aa

    x = rtsafe(fun, np.zeros(1000), np.full(1000, 5.0))
    assert np.max(np.abs(x**3 + a * x - 10)) < 1e-10
    with pytest.raises(ConvergenceError):
        rtsafe(fun, np.full(1000, 4.0), np.full(1000, 5.0))


def test_rtsafe_bad_derivative_still_converges():
    def fun(x, idx):
        return np.tanh(5 * (x - 0.123)), np.full_like(x, 1e-3)  # wildly wrong slope

    x = rtsafe(fun, np.zeros(5), np.ones(5), xtol=1e-14)
    assert x == pytest.approx(0.123, abs=1e-12)


def test_rtsafe_exact_warm_start_converges_immediately():
    calls = []

    def fun(x, idx):
        calls.append(x.size)
        return x - 0.3, np.ones_like(x)

    rtsafe(fun, np.zeros(10), np.ones(10), x0=np.full(10, 0.3), f_lo=-np.ones(10), f_hi=np.ones(10))
    assert len(calls) == 1
