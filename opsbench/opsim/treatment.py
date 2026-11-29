"""Treatment components: pressure media filter and UV reactor.

Media filter (sealed appendix A2). The filter-vessel pressure drop (bed, nozzles and underdrain) is

    dP = dP_KC(mu(T), Q) * c_clog * (1 + a M_irr) * (1 + a M + b M^2) + k_u Q |Q|

* dP_KC = r_KC mu Q is the laminar Kozeny-Carman clean-bed term (Carman 1937, Trans. IChemE 15, 150;
  e.g. Crittenden et al., MWH's Water Treatment, 3rd ed. 2012, eq. 11-12):
      dP/L = 180 mu (1 - eps)^2 v / (eps^3 (psi d)^2)   per layer, v = Q/A,
  so r_KC = sum over layers of 180 (1 - eps)^2 L / (eps^3 psi^2 d^2 A)  (1/m^3);
* M (kg/m2) is the solids retained since the last backwash, dM/dt = c_TSS * turbidity * Q * capture / A,
  an Ives-type head-loss growth with specific deposit (Ives 1961; the polynomial form is the appendix's);
* at each backwash a fraction f_irr of M stays as irreversible deposit M_irr, which raises the
  clean-bed term (media fouling); c_clog is the clogged_filter fault factor;
* k_u Q|Q| is the turbulent nozzle/underdrain loss (no viscosity dependence).

UV reactor (A2): the intensity-sensor reading is lamp output x sleeve factor x f(UVT), with
f(UVT) = T10^(d_s) the transmittance of the water layer between sleeve and sensor window (T10 = UVT/100
per cm); the average fluence rate is E = E0 * lamp * sleeve * g(UVT)/g(UVT_ref), with
g = (1 - T10^L) / (L ln(1/T10)) the Beer-Lambert average over an effective path length L (cm); the
dose is E * V / Q (mJ/cm2, no residence-time distribution). Lamp output falls linearly with operating
hours to the end-of-lamp-life factor at rated life; sleeve fouling drifts linearly between wipes.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .water import G


def kozeny_carman_r(layers, area: float) -> float:
    """r_KC (1/m3) from media layers [(depth m, grain d10 m, porosity, sphericity), ...]."""
    r = 0.0
    for depth, d, eps, psi in layers:
        r += 180.0 * (1.0 - eps) ** 2 * depth / (eps**3 * (psi * d) ** 2)
    return r / area


@dataclass(frozen=True)
class MediaFilter:
    name: str
    area: float  # m2
    r_kc: float  # 1/m3: clean-bed dP_KC = r_kc * mu * Q (Pa)
    k_u: float  # Pa/(m3/s)^2: nozzle/underdrain loss k_u Q|Q|
    a_dep: float  # 1/(kg/m2)
    b_dep: float  # 1/(kg/m2)^2
    capture: float = 0.95  # fraction of inflow solids retained
    f_irr: float = 0.005  # irreversible fraction of retained solids per backwash
    k_branch: float = 3.0  # branch fittings/valves loss coefficient on the branch pipe area (stated)
    u_branch: float = 1.0  # hidden multiplier
    d_branch: float = 0.2  # branch pipe diameter, m
    media: tuple = ()  # layers used to derive r_kc (documentation)
    z_in: float = 0.0  # inlet nozzle elevation, m (for pressure taps)

    @property
    def branch_area(self) -> float:
        return 0.25 * np.pi * self.d_branch**2

    def dp(self, q, mu, M, M_irr, clog=1.0):
        """Vessel pressure drop (Pa) and dP/dQ."""
        q = np.asarray(q, float)
        lin = self.r_kc * clog * (1.0 + self.a_dep * M_irr) * mu * (1.0 + self.a_dep * M + self.b_dep * M * M)
        return lin * q + self.k_u * q * np.abs(q), lin + 2.0 * self.k_u * np.abs(q)

    def coeffs(self, rho, mu, M, M_irr, clog=1.0):
        """(alpha, beta) of the branch head loss h = alpha Q + beta Q|Q| in m: vessel plus fittings."""
        lin = self.r_kc * clog * (1.0 + self.a_dep * M_irr) * mu * (1.0 + self.a_dep * M + self.b_dep * M * M)
        a = self.branch_area
        alpha = lin / (rho * G)
        beta = self.k_u / (rho * G) + self.k_branch * self.u_branch / (2.0 * G * a * a)
        return alpha, beta

    def clean_dp(self, q, mu, M_irr=0.0, clog=1.0):
        """Clean-bed vessel drop (M = 0), Pa."""
        return self.dp(q, mu, 0.0, M_irr, clog)[0]


def branch_flow(delta, alpha, beta):
    """Flow through h = alpha Q + beta Q|Q| for head difference delta (odd), with dQ/d(delta)."""
    d = np.asarray(delta, float)
    ad = np.abs(d)
    q = 2.0 * ad / (alpha + np.sqrt(alpha * alpha + 4.0 * beta * ad))
    dq = 1.0 / (alpha + 2.0 * beta * q)
    return np.sign(d) * q, dq


@dataclass(frozen=True)
class UVReactor:
    name: str
    volume: float  # m3, irradiated volume
    e0: float  # mW/cm2 average fluence rate, new lamps, clean sleeves, UVT = uvt_ref
    uvt_ref: float = 95.0  # %/cm
    path_cm: float = 5.0  # effective radial path length, cm
    sensor_cm: float = 3.0  # water layer between sleeve and sensor window, cm
    i0_sensor: float = 100.0  # W/m2 sensor reading at new lamps, clean sleeves, uvt_ref
    lamp_life_h: float = 12000.0
    eoll: float = 0.85  # end-of-lamp-life output factor
    k_loss: float = 2.0  # head-loss coefficient on the inlet area (stated)
    u_loss: float = 1.0  # hidden multiplier
    d_inlet: float = 0.3  # m

    @property
    def inlet_area(self) -> float:
        return 0.25 * np.pi * self.d_inlet**2

    def lamp_output(self, hours, k_fault=1.0):
        """Lamp output relative to new."""
        return np.asarray(k_fault, float) * (1.0 - (1.0 - self.eoll) * np.asarray(hours, float) / self.lamp_life_h)

    @staticmethod
    def _g(uvt, path_cm):
        t = np.clip(np.asarray(uvt, float) / 100.0, 1e-6, 1.0 - 1e-12)
        a = -np.log(t) * path_cm
        return (1.0 - np.exp(-a)) / a

    def fluence_rate(self, lamp, sleeve, uvt):
        return self.e0 * lamp * sleeve * self._g(uvt, self.path_cm) / self._g(self.uvt_ref, self.path_cm)

    def sensor(self, lamp, sleeve, uvt):
        t = np.asarray(uvt, float) / 100.0
        return self.i0_sensor * lamp * sleeve * (t / (self.uvt_ref / 100.0)) ** self.sensor_cm

    def dose(self, q, lamp, sleeve, uvt):
        """Dose mJ/cm2 = fluence rate (mW/cm2) x V/Q (s); zero where there is no flow."""
        q = np.asarray(q, float)
        with np.errstate(divide="ignore"):
            return np.where(q > 0, self.fluence_rate(lamp, sleeve, uvt) * self.volume / np.maximum(q, 1e-12), 0.0)

    def loss(self, q):
        q = np.asarray(q, float)
        c = self.k_loss * self.u_loss / (2.0 * G * self.inlet_area**2)
        return c * q * np.abs(q), 2.0 * c * np.abs(q)


def sleeve_factor(t, clean_times, rate_per_day, floor=0.5):
    """Sleeve transmission: 1 - rate * days since the last wipe (or the record start), floored."""
    t = np.asarray(t, float)
    last = np.full(t.shape, t[0] if t.size else 0.0)
    for tc in sorted(clean_times):
        last = np.where(t >= tc, tc, last)
    return np.maximum(1.0 - rate_per_day * (t - last) / 86400.0, floor)
