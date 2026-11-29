"""Water properties as functions of temperature, from published standard correlations.

All functions are vectorised over numpy arrays and take the temperature in degrees Celsius.

* Density: Tanaka, Girard, Davis, Peuto and Bignell (2001), "Recommended table for the density of
  water between 0 C and 40 C based on recent experimental reports", Metrologia 38, 301-309, eq. (1),
  for air-free standard mean ocean water at 101.325 kPa. Valid 0-40 C.
* Dynamic viscosity: IAPWS R12-08 (2008), "Release on the IAPWS formulation 2008 for the viscosity of
  ordinary water substance", Huber et al. (2009), J. Phys. Chem. Ref. Data 38, 101-125, eqs. (10), (11)
  and (12) with the critical enhancement mu2 = 1 (valid away from the critical point), evaluated at the
  Tanaka density. The IAPWS check values are reproduced in the tests.
* Saturation (vapour) pressure: IAPWS-IF97 (2007 revision), region 4 saturation-pressure equation
  (30), with the check values of table 35 reproduced in the tests.
* Atmospheric pressure at an elevation: ICAO standard atmosphere (ISO 2533:1975), troposphere.

Nothing here is tuned; the constants are the published ones.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

G = 9.80665  # standard gravity, m/s2 (CGPM 1901; ISO 80000-3)
P_ATM = 101325.0  # standard atmosphere, Pa
T_REF_C = 20.0  # reference temperature when temperature effects are switched off
RHO_KV = 1000.0  # reference density in the Kv definition (VDI/VDE 2173, IEC 60534-1), kg/m3

# Tanaka et al. (2001) coefficients
_TA1 = -3.983035  # degC
_TA2 = 301.797  # degC
_TA3 = 522528.9  # degC^2
_TA4 = 69.34881  # degC
_TA5 = 999.974950  # kg/m3

# IAPWS 2008 viscosity
_T_STAR = 647.096  # K
_RHO_STAR = 322.0  # kg/m3
_MU_STAR = 1.0e-6  # Pa s
_H0 = np.array([1.67752, 2.20462, 0.6366564, -0.241605])
_H1 = np.zeros((6, 7))
for (_i, _j), _v in {
    (0, 0): 5.20094e-1, (1, 0): 8.50895e-2, (2, 0): -1.08374, (3, 0): -2.89555e-1,
    (0, 1): 2.22531e-1, (1, 1): 9.99115e-1, (2, 1): 1.88797, (3, 1): 1.26613, (5, 1): 1.20573e-1,
    (0, 2): -2.81378e-1, (1, 2): -9.06851e-1, (2, 2): -7.72479e-1, (3, 2): -4.89837e-1,
    (4, 2): -2.57040e-1,
    (0, 3): 1.61913e-1, (1, 3): 2.57399e-1,
    (0, 4): -3.25372e-2, (3, 4): 6.98452e-2,
    (4, 5): 8.72102e-3,
    (3, 6): -4.35673e-3, (5, 6): -5.93264e-4,
}.items():
    _H1[_i, _j] = _v

# IAPWS-IF97 region 4
_N = np.array([
    0.11670521452767e4, -0.72421316703206e6, -0.17073846940092e2, 0.12020824702470e5,
    -0.32325550322333e7, 0.14915108613530e2, -0.48232657361591e4, 0.40511340542057e6,
    -0.23855557567849, 0.65017534844798e3,
])


def density(t_c):
    """Density of air-free water at 101.325 kPa, kg/m3 (Tanaka et al. 2001)."""
    t = np.asarray(t_c, dtype=float)
    return _TA5 * (1.0 - (t + _TA1) ** 2 * (t + _TA2) / (_TA3 * (t + _TA4)))


def viscosity_iapws(temp_k, rho):
    """IAPWS 2008 dynamic viscosity (Pa s) from temperature (K) and density (kg/m3), mu2 = 1."""
    tb = np.asarray(temp_k, dtype=float) / _T_STAR
    rb = np.asarray(rho, dtype=float) / _RHO_STAR
    mu0 = 100.0 * np.sqrt(tb) / (_H0[0] + _H0[1] / tb + _H0[2] / tb**2 + _H0[3] / tb**3)
    a = 1.0 / tb - 1.0
    b = rb - 1.0
    s = 0.0
    for i in range(6):
        inner = 0.0
        for j in range(7):
            if _H1[i, j] != 0.0:
                inner = inner + _H1[i, j] * b**j
        s = s + a**i * inner
    mu1 = np.exp(rb * s)
    return _MU_STAR * mu0 * mu1


def viscosity(t_c):
    """Dynamic viscosity of liquid water at about 0.1 MPa, Pa s (IAPWS 2008 at the Tanaka density)."""
    t = np.asarray(t_c, dtype=float)
    return viscosity_iapws(t + 273.15, density(t))


def kinematic_viscosity(t_c):
    """Kinematic viscosity, m2/s."""
    return viscosity(t_c) / density(t_c)


def vapour_pressure(t_c):
    """Saturation pressure of water, Pa (IAPWS-IF97 eq. 30)."""
    tk = np.asarray(t_c, dtype=float) + 273.15
    n = _N
    th = tk + n[8] / (tk - n[9])
    a = th**2 + n[0] * th + n[1]
    b = n[2] * th**2 + n[3] * th + n[4]
    c = n[5] * th**2 + n[6] * th + n[7]
    return 1.0e6 * (2.0 * c / (-b + np.sqrt(b**2 - 4.0 * a * c))) ** 4


def atmospheric_pressure(elevation_m=0.0):
    """ICAO/ISO 2533 standard-atmosphere pressure at a site elevation, Pa."""
    z = np.asarray(elevation_m, dtype=float)
    return P_ATM * (1.0 - 2.25577e-5 * z) ** 5.25588


@dataclass(frozen=True)
class WaterState:
    """Water properties along a time grid (arrays broadcast to the grid)."""

    t_c: np.ndarray
    rho: np.ndarray
    mu: np.ndarray
    nu: np.ndarray
    p_vap: np.ndarray


def water_state(t_c, temperature_effects: bool = True, t_ref_c: float = T_REF_C) -> WaterState:
    """Properties on a grid. With temperature effects off, every property is taken at ``t_ref_c``
    (used for the EPANET solver check, where EPANET has a single viscosity)."""
    t = np.atleast_1d(np.asarray(t_c, dtype=float))
    if not temperature_effects:
        t = np.full_like(t, t_ref_c)
    rho = density(t)
    mu = viscosity(t)
    return WaterState(t_c=t, rho=rho, mu=mu, nu=mu / rho, p_vap=vapour_pressure(t))
