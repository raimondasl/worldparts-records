"""Pump model, catalogue fit, as-built deviation, wear, motor and drive."""

import numpy as np
import pytest
from conftest import make_unit

from opsim.pump import (
    ASBUILT_PRIOR,
    ISO9906_GRADES,
    ISO9906_SMALL,
    AsBuilt,
    Drive,
    Motor,
    PumpModel,
    delivered_head_at,
    draw_asbuilt,
    fit_catalogue,
    head_deficit_vs_catalogue_pp,
    is_monotone,
    iso9906_small_teta,
    passes_iso9906,
    synth_catalogue,
    w_for_deficit,
    wear_deficit_pp,
)
from opsim.pumpunit import UnitCondition
from opsim.water import G, water_state


def test_iso9906_grade_2b_values():
    # ISO 9906:2012 Table 8 = ANSI/HI 14.6-2016 (HI/Europump white paper, Table 1)
    assert ISO9906_GRADES["2B"] == dict(tq=0.08, th=0.05, tp=0.08, teta=-0.05)
    assert ISO9906_SMALL == dict(tq=0.10, th=0.08)
    # 4.4.2, formula (25): t_eta = -[10 (1 - P2/10) + 7] %, P2 the maximum shaft power in kW
    assert iso9906_small_teta(10.0) == pytest.approx(-0.07)
    assert iso9906_small_teta(5.5) == pytest.approx(-0.115)
    assert iso9906_small_teta(2.0) == pytest.approx(-0.15)


def test_small_pump_efficiency_tolerance_applied():
    """Review 2026-09-24: a 2 kW pump 8.6 % below its guaranteed efficiency passes (ISO allows -14.9 %),
    and the designs pass the pump's maximum shaft power so the small-pump clause is used."""
    import inspect

    from opsim import design

    rng = np.random.default_rng(42)
    cat = synth_catalogue(rng, 30.0, 20.0, 2900.0, n_points=7)
    m = PumpModel.from_fit(fit_catalogue(cat), cat)
    H, _, _, P, _, _ = m.curves(m.q_s, 1.0, m.rho_ref)
    eta_g = m.rho_ref * G * m.q_s * H / P
    ab = m.with_asbuilt(AsBuilt(f_l=1.45))
    Hq, _, _, Pq, _, _ = ab.curves(m.q_s, 1.0, m.rho_ref)
    assert 0.05 < 1 - (m.rho_ref * G * m.q_s * Hq / Pq) / eta_g < 0.149
    p2 = design.p2_max(m)
    assert p2 < 10e3
    assert passes_iso9906(ab, m.q_s, float(H), float(eta_g), "2B", p2_max_w=p2)
    assert not passes_iso9906(ab, m.q_s, float(H), float(eta_g), "2B")  # grade 2B proper: -5 %
    assert "p2_max_w=p2_max(model)" in inspect.getsource(design.pump_for_duty)


def test_fit_residuals_within_grade_2b_and_recorded():
    rng = np.random.default_rng(7)
    for k in range(25):
        cat = synth_catalogue(rng, rng.uniform(40, 900), rng.uniform(10, 90), 2900 if k % 2 else 1450,
                              n_points=int(rng.integers(6, 9)))
        fit = fit_catalogue(cat)
        assert fit.within_2b
        assert max(abs(r) for r in fit.head_resid_pct) < 1.0  # far inside the 5 % head tolerance
        assert max(abs(r) for r in fit.eta_resid_pp) < 1.0
        sh = fit.shape
        assert min(sh.theta0, sh.mu, sh.kf, sh.ks, sh.kr, sh.d0, sh.d1) >= 0.0


def test_model_is_neither_quadratic_nor_pchip(pump_model):
    # the recirculation exponential makes the third difference of h non-zero
    x = np.linspace(0, 1.4, 50)
    h = pump_model.shape.h(x)
    assert np.max(np.abs(np.diff(h, 3))) > 1e-9 or pump_model.shape.kr == 0.0


def test_monotone_and_concave(pump_model):
    x = np.linspace(0, 3.0, 3001)
    h = pump_model.shape.h(x)
    assert np.all(np.diff(h) < 0)
    assert np.all(np.diff(h, 2) <= 1e-15)


def test_affinity_laws_exact(pump_model):
    q = np.linspace(0.0, 1.3 * pump_model.q_s, 30)
    for lam in (0.6, 0.83, 1.07):
        H1, _, _, P1, _, _ = pump_model.curves(q, 1.0, 998.0, w=0.1)
        H2, _, _, P2, _, _ = pump_model.curves(lam * q, lam, 998.0, w=0.1)
        assert H2 == pytest.approx(lam**2 * H1, rel=1e-12)
        assert P2 == pytest.approx(lam**3 * P1, rel=1e-12)


def test_shaft_power_not_below_hydraulic(pump_model):
    q = np.linspace(0.0, 2.5 * pump_model.q_s, 300)
    for w in (0.0, 0.2):
        for r in (0.5, 1.0, 1.1):
            H, _, _, P, _, _ = pump_model.curves(q, r, 998.0, w=w)
            ok = H > 0
            assert np.all(P[ok] >= 998.0 * G * q[ok] * H[ok] - 1e-9)


def test_derivatives_match_numerical(pump_model):
    m = pump_model.with_asbuilt(AsBuilt(1.03, 0.98, -0.01, 1.1, 0.05))
    q = np.linspace(0.02, 1.4, 20) * m.q_s
    r = 0.93
    H, dHdQ, dHdr, P, dPdQ, dPdr = m.curves(q, r, 999.0, w=0.07, alpha=0.01)
    e = 1e-7
    Hq, _, _, Pq, _, _ = m.curves(q * (1 + e), r, 999.0, w=0.07, alpha=0.01)
    Hr, _, _, Pr, _, _ = m.curves(q, r * (1 + e), 999.0, w=0.07, alpha=0.01)
    assert dHdQ == pytest.approx((Hq - H) / (q * e), rel=1e-5, abs=1e-6)
    assert dPdQ == pytest.approx((Pq - P) / (q * e), rel=1e-5)
    assert dHdr == pytest.approx((Hr - H) / (r * e), rel=1e-5)
    assert dPdr == pytest.approx((Pr - P) / (r * e), rel=1e-5)


def test_asbuilt_draws_pass_2b_and_stay_monotone(pump_model):
    rng = np.random.default_rng(11)
    H0 = float(pump_model.curves(pump_model.q_s, 1.0, 998.2)[0])
    for _ in range(40):
        ab = draw_asbuilt(rng, pump_model)
        m = pump_model.with_asbuilt(ab)
        assert is_monotone(m)
        assert passes_iso9906(m, pump_model.q_s, H0, None)
        for k, (lo, hi) in ASBUILT_PRIOR.items():
            assert lo <= getattr(ab, k) <= hi


def test_passes_iso9906_rejects_large_deviation(pump_model):
    H0 = float(pump_model.curves(pump_model.q_s, 1.0, 998.2)[0])
    bad = pump_model.with_asbuilt(AsBuilt(f_q=0.8, f_h=0.85))
    assert not passes_iso9906(bad, pump_model.q_s, H0, None)


def test_wear_deficit_monotone_and_inverse(pump_model):
    ws = np.linspace(0, 0.4, 9)
    d = [wear_deficit_pp(pump_model, w) for w in ws]
    assert d[0] == pytest.approx(0.0, abs=1e-9)
    assert np.all(np.diff(d) > 0)
    for target in (5.0, 12.0, 30.0):
        assert wear_deficit_pp(pump_model, w_for_deficit(pump_model, target)) == pytest.approx(target, abs=1e-6)


def test_head_at_fixed_flow_monotone_in_wear(pump_model):
    for qrel in (0.3, 0.7, 1.0, 1.2):
        h = [delivered_head_at(pump_model, qrel * pump_model.q_s, 1.0, w) for w in np.linspace(0, 0.4, 11)]
        assert np.all(np.diff(h) < 0)


def test_wear_changes_shape_not_just_scale(pump_model):
    # the leakage shifts the head curve to lower flow; the curve is steepest at high flow, so the relative
    # head deficit grows with flow (it is not a uniform head fraction)
    w = w_for_deficit(pump_model, 10.0)
    q = np.array([0.4, 1.0, 1.25]) * pump_model.q_s
    rel = 1 - delivered_head_at(pump_model, q, 1.0, w) / delivered_head_at(pump_model, q, 1.0, 0.0)
    assert np.all(np.diff(rel) > 0) and np.ptp(rel) > 0.01


def _power_at_delivered(model, q, w):
    """Shaft power at delivered flow q (impeller flow found by bisection)."""
    lo, hi = q.copy(), q + 2 * model.c_w(w) * np.sqrt(1.5 * model.h_s) + 1e-9
    for _ in range(80):
        m = 0.5 * (lo + hi)
        below = m - model.c_w(w) * np.sqrt(np.maximum(model.curves(m, 1.0, 998.2, w)[0], 0)) < q
        lo, hi = np.where(below, m, lo), np.where(below, hi, m)
    return model.curves(0.5 * (lo + hi), 1.0, 998.2, w)[3]


def test_wear_is_leakage_dominated():
    """KAPPA_E = 0.1 (review 2026-09-24): erosion supplies a small share of the BEP deficit, and at part
    load the worn pump draws more power at the same delivered flow (it pumps Q + Q_rec), with its largest
    relative efficiency loss there."""
    from opsim import pump as P

    assert P.KAPPA_E == 0.1
    rng = np.random.default_rng(12)
    for k in range(6):
        cat = synth_catalogue(rng, rng.uniform(40, 900), rng.uniform(10, 80), (2900.0, 1450.0)[k % 2])
        m = P.PumpModel.from_fit(fit_catalogue(cat), cat)
        w = w_for_deficit(m, 5.0)
        H_bep = float(m.curves(m.q_s, 1.0, 998.2)[0])
        assert 100 * P.KAPPA_E * w * H_bep / m.h_s < 0.25 * 5.0  # erosion part < 25 % of the deficit
        q = np.array([0.5, 0.75, 1.0]) * m.q_s
        P0, Pw = _power_at_delivered(m, q, 0.0), _power_at_delivered(m, q, w)
        assert np.all(Pw[:2] > P0[:2])
        H0, Hw = delivered_head_at(m, q, 1.0, 0.0), delivered_head_at(m, q, 1.0, w)
        d_eta_rel = 1 - (Hw / Pw) / (H0 / P0)
        assert d_eta_rel[0] > d_eta_rel[2]


def test_head_deficit_vs_catalogue(pump_model):
    assert head_deficit_vs_catalogue_pp(pump_model, 0.0) == pytest.approx(0.0, abs=1e-9)
    m = pump_model.with_asbuilt(AsBuilt(f_h=0.97))
    assert head_deficit_vs_catalogue_pp(m, 0.0) == pytest.approx(3.0, abs=0.3)


def test_motor_slip_and_efficiency_tables():
    m = Motor(p_rated=55e3, poles=4, n_fl=1475.0, eff=(0.90, 0.93, 0.94, 0.945))
    assert m.n_sync(50.0) == pytest.approx(1500.0)
    assert m.slip_rpm_fl == pytest.approx(25.0)
    assert m.efficiency(0.625) == pytest.approx(0.935)
    assert m.efficiency(0.1) == pytest.approx(0.90) and m.efficiency(1.2) == pytest.approx(0.945)
    d = Drive(eff=(0.93, 0.96, 0.97, 0.975))
    assert d.efficiency(0.375) == pytest.approx(0.945)


def _ctx(unit, n, f=50.0, slip=True, cond=None, H_src=2.0):
    ws = water_state(np.full(n, 15.0))
    return unit.context(n, cond or UnitCondition(), H_src, f, ws, 101325.0, slip)


def test_slip_linear_in_torque(unit):
    """n = n_sync - dn_fl (T/T_fl): check the converged speed satisfies it and full-load slip."""
    q = np.linspace(0.2, 1.3, 12) * unit.pump.q_s
    c = _ctx(unit, q.size)
    st = unit.eval(q, c)
    m = unit.motor
    T_ratio = (st["P"] / m.p_rated) * (m.n_fl / st["n"])
    assert st["n"] == pytest.approx(m.n_sync(50.0) - m.slip_rpm_fl * T_ratio, rel=1e-12)
    assert np.all(np.diff(st["n"]) < 0)  # more flow, more torque, more slip


def test_vfd_slip_speed_constant_per_torque(unit):
    q = np.full(3, unit.pump.q_s * 0.8)
    for f in (30.0, 40.0, 50.0):
        c = _ctx(unit, 3, f=f)
        st = unit.eval(q * f / 50.0, c)
        slip_rpm = unit.motor.n_sync(f) - st["n"]
        T_ratio = (st["P"] / unit.motor.p_rated) * (unit.motor.n_fl / st["n"])
        assert slip_rpm == pytest.approx(unit.motor.slip_rpm_fl * T_ratio, rel=1e-12)


def test_zero_fault_reproduces_catalogue_at_catalogue_speed(catalogue_fit, pump_model):
    """Through the full pump-unit path: at the catalogue speed the pump head equals the fitted curve,
    which reproduces the catalogue points within the recorded fit residual."""
    cat, fit = catalogue_fit
    u = make_unit(pump_model)
    # a VFD frequency and slip off such that the shaft runs at exactly the catalogue speed
    f = (cat.n_rpm + u.motor.slip_rpm_fl) * u.motor.poles / 120.0
    q = np.array(cat.q) / 3600.0
    c = _ctx(u, q.size, f=f, slip=False, H_src=5.0)
    st = u.eval(q, c)
    assert st["n"] == pytest.approx(cat.n_rpm, rel=1e-14)
    assert np.all(st["delta"] == 0.0)  # no cavitation at this suction head
    resid = (st["H_imp"] - np.array(cat.h)) / fit.h_s * 100.0
    assert resid == pytest.approx(np.array(fit.head_resid_pct), abs=1e-9)
    assert np.max(np.abs(resid)) <= 5.0  # grade 2B head tolerance
    eta = np.where(q > 0, c.rho * G * q * st["H_imp"] / st["P"], 0.0) * 100.0
    cat_eta = np.array([np.nan if v is None else v for v in cat.eta])
    ok = np.isfinite(cat_eta)
    # efficiency at 15 C differs from the 20 C catalogue only through density (cancels in eta)
    assert eta[ok] - cat_eta[ok] == pytest.approx(np.array(fit.eta_resid_pp)[ok], abs=1e-6)


def test_electrical_power_chain(unit):
    q = np.linspace(0.3, 1.2, 8) * unit.pump.q_s
    c = _ctx(unit, q.size)
    st = unit.eval(q, c)
    load, em, ed, P_el = unit.electrical(st["P"], np.ones(q.size, bool))
    assert np.all(P_el >= st["P"])
    assert np.all(st["P"] >= c.rho * G * st["q"] * st["H_imp"])
    assert P_el == pytest.approx(st["P"] / em)


def test_trim_equals_speed_hydraulically(unit):
    """wrong_impeller_or_trim vs pump_running_slow: same head-flow-power at equal hydraulic speed."""
    q = np.linspace(0.2, 1.1, 10) * unit.pump.q_s
    c1 = _ctx(unit, q.size, slip=False, cond=UnitCondition(trim=0.95))
    c2 = _ctx(unit, q.size, slip=False, cond=UnitCondition(k_slow=0.95))
    s1 = unit.eval(q, c1)
    s2 = unit.eval(q, c2)
    assert s1["H_imp"] == pytest.approx(s2["H_imp"], rel=1e-12)
    assert s1["P"] == pytest.approx(s2["P"], rel=1e-12)
    assert s1["n"] == pytest.approx(s2["n"] / 0.95, rel=1e-12)  # only a tachometer tells them apart


def test_unit_branch_monotone_in_impeller_flow(unit):
    q = np.linspace(0.0, 1.6, 400) * unit.pump.q_s
    for cond in (UnitCondition(), UnitCondition(w=0.25), UnitCondition(k_block=40.0),
                 UnitCondition(alpha=0.03), UnitCondition(reverse=True)):
        c = _ctx(unit, q.size, cond=cond, H_src=0.5)
        st = unit.eval(q, c)
        assert np.all(np.diff(st["H_out"]) < 0)
        assert np.all(np.diff(st["q"]) > 0)


def test_slip_coupled_head_monotone_over_random_designs():
    """With slip, the branch head must still fall with impeller flow for every designed pump."""
    from opsim.design import random_station

    for seed in range(15):
        st, _ = random_station(np.random.default_rng(700 + seed))
        for u in st.units:
            for f in (35.0, 50.0):
                q = np.linspace(0.0, 1.5, 600) * u.pump.q_s * f / 50.0
                c = _ctx(u, q.size, f=f, cond=UnitCondition(w=0.05), H_src=1.0)
                st_ = u.eval(q, c)
                assert np.all(np.diff(st_["H_out"]) < 0), (seed, u.name, f)


def test_synthetic_npsh3_has_realistic_suction_specific_speed():
    """Review 2026-09-24: NPSH3 ignored flow, giving S up to 1332 (US N_ss 69,000). It now follows a
    suction specific speed S = n sqrt(Q)/NPSH3^0.75 in S_RANGE (US N_ss 7,700-11,900)."""
    from opsim.pump import S_RANGE

    rng = np.random.default_rng(5)
    for q, h, n in ((50, 30, 2900), (250, 40, 1450), (800, 30, 960), (1500, 45, 960), (100, 15, 1450)):
        cat = synth_catalogue(rng, q, h, n, n_points=7)
        fit = fit_catalogue(cat)
        S = n * np.sqrt(cat.q_bep / 3600.0) / fit.npsh_s**0.75
        assert 0.95 * S_RANGE[0] <= S <= 1.05 * S_RANGE[1], (q, n, S)
        rises = [v for v in cat.npsh3 if v is not None]
        assert rises == sorted(rises)  # NPSH3 rises with flow


def test_design_motor_slip_matches_ie3_catalogue():
    """Review 2026-09-24: nameplate slip was 1.3-2.7 x the IE3 catalogue values for larger motors. The
    central value now follows ABB M2BAX IE3 rated speeds (9AKK107238 EN 11-2017)."""
    from opsim.design import SLIP_FIT

    catalogue = {2: {11: 1.9, 37: 1.63, 75: 0.73, 132: 0.6, 250: 0.5},
                 4: {15: 1.53, 37: 1.4, 75: 1.0, 132: 0.8, 250: 0.6}}
    for poles, pts in catalogue.items():
        a, b = SLIP_FIT[poles]
        for kw, s_pct in pts.items():
            assert 100 * a * kw**b == pytest.approx(s_pct, rel=0.35), (poles, kw)
