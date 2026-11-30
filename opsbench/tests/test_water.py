"""Water properties against the published check values."""
import numpy as np
import pytest

from opsim import water


@pytest.mark.parametrize("T,rho,mu", [
    # IAPWS R12-08 table 4 (mu2 = 1): T K, rho kg/m3, mu uPa s
    (298.15, 998.0, 889.735100), (298.15, 1200.0, 1437.649467), (373.15, 1000.0, 307.883622),
    (433.15, 1.0, 14.538324), (433.15, 1000.0, 217.685358), (873.15, 1.0, 32.619287),
    (873.15, 100.0, 35.802262), (873.15, 600.0, 77.430195), (1173.15, 1.0, 44.217245),
    (1173.15, 100.0, 47.640433), (1173.15, 400.0, 64.154608)])
def test_iapws_viscosity_check_values(T, rho, mu):
    assert water.viscosity_iapws(T, rho) * 1e6 == pytest.approx(mu, abs=5e-7)


@pytest.mark.parametrize("T,p", [(300.0, 0.353658941e-2), (500.0, 0.263889776e1), (600.0, 0.123443146e2)])
def test_if97_saturation_pressure_check_values(T, p):
    # IAPWS-IF97 table 35
    assert water.vapour_pressure(T - 273.15) / 1e6 == pytest.approx(p, rel=1e-8)


def test_tanaka_density():
    # maximum at 3.983035 C equals a5; 20 C = 998.2067 kg/m3 (IAPWS-95 at 0.101325 MPa)
    assert water.density(3.983035) == pytest.approx(999.974950, abs=1e-9)
    assert water.density(20.0) == pytest.approx(998.2067, abs=2e-3)
    t = np.linspace(0, 40, 81)
    assert np.all(water.density(t) <= 999.97495 + 1e-12)


def test_viscosity_20C_iso_tr_3666():
    # ISO/TR 3666:1998 recommended value 1.0016 mPa s at 20 C
    assert water.viscosity(20.0) * 1e3 == pytest.approx(1.0016, abs=2e-4)


def test_viscosity_decreasing_in_temperature():
    t = np.linspace(8, 22, 50)
    assert np.all(np.diff(water.viscosity(t)) < 0)


def test_water_state_reference_mode():
    ws = water.water_state([8.0, 22.0], temperature_effects=False)
    assert np.all(ws.t_c == water.T_REF_C)
    assert ws.rho[0] == ws.rho[1]
