"""The component forms of G-epa (EPANET 2.2), shared by the G-epa generator and the G-epa oracle.

G-epa runs EPANET 2.2 (the toolkit library bundled with WNTR) on the plant's .inp perturbed to the truth
state, one hydraulic solve per simulation step ("each period is a separate run", PREREGISTRATION 6.1).
What EPANET does not model (motor slip and efficiency, shaft power, water density) is computed around it
with the forms below. The G-epa oracle (``validation.models.gepa``) knows these forms; it reproduces
EPANET's steady solution with its own vectorised solver, and ``tests/test_gepa.py`` checks that it agrees
with the DLL to 1e-9 relative.

EPANET 2.2 forms (source: EPANET 2.2 hydcoeffs.c, inpfile.c and hydraul.c, as bundled with WNTR 1.5; the
efficiency adjustment is checked against the DLL's EN_PUMP_EFFIC in the tests):

* pipes: Darcy-Weisbach, h = f L/D v^2/(2 g_E) with EPANET's g_E = 32.2 ft/s^2 = 9.81456 m/s^2 and
  EPANET's friction factor: Swamee-Jain above Re 4000, Dunlop's cubic interpolation between 2000 and 4000,
  64/Re below;
* minor losses and TCVs: h = 0.02517 K Q^2/D^4 in US units (EPANET's rounded 8/(g pi^2)), i.e. 0.02517/0.3048
  K Q^2/D^4 in SI;
* unit conversion: EPANET's rounded 28.317 litres per cubic foot scales the flow its loss formulas see by
  28.316846592/28.317 (``Q_SCALE``);
* pumps: a multi-point HEAD curve, linear between points and linearly extrapolated beyond the end
  segments, with the speed setting s: H = s^2 h(Q/s);
* pump efficiency: the EFFICIENCY curve read at Q/s (held constant beyond its ends), adjusted for speed
  by Sarbu and Borza's formula e_s = 100 - (100 - e) s^-0.1, clamped to [1, 100] %;
* emitters: Q = C p^beta (EMITTER EXPONENT beta);
* kinematic viscosity: the VISCOSITY option times 1.1e-5 ft^2/s.

G-epa encodings (sealed appendix A5.1 and A6.10):

* the HEAD curve has 61 points at delivered flows equally spaced from zero to the runout flow (zero head)
  of the pump as built, worn and trimmed at catalogue speed, from the G-ind pump and wear models (so a worn
  curve is tabulated from the wear model, never a uniform head fraction); the EFFICIENCY curve is the
  hydraulic power at catalogue density over the shaft power of the same model at the same points;
* shaft power P = rho(T) g Q H / e_s (EPANET's energy form at the water's density); electrical input from
  the motor and drive tables of plant.md; speed n = k_slow (n_sync(f) - dn_fl (P/P_rated)(n_fl/n)) (the
  nameplate slip, as G-ind) solved together with the hydraulics by a fixed point per period.
"""

from __future__ import annotations

import numpy as np

from opsim.pump import AsBuilt
from opsim.water import G

G_E = 32.2 * 0.3048  # EPANET's gravitational acceleration, m/s2
NU_REF = 1.1e-5 * 0.3048**2  # EPANET's reference kinematic viscosity (VISCOSITY 1.0), m2/s
C_ML = 0.02517 / 0.3048  # EPANET minor-loss constant in SI: h = C_ML K Q^2 / D^4 (Q m3/s, D m, h m)
# EPANET converts litres per second to cubic feet per second with its rounded LPSperCFS = 28.317 (the exact
# value is 28.316846592), so the flow its loss formulas see is Q_SCALE times the true flow (the pump curve's
# flows are converted by the same factor and so stay exact in LPS)
Q_SCALE = 28.316846592 / 28.317
N_PTS = 61  # HEAD and EFFICIENCY curve points
RHO_CAT = 998.2  # catalogue density of the efficiency tabulation
# EPANET 2.2 friction-factor constants (hydcoeffs.c)
_A1 = 3.14159265358979  # 1000 pi / 1000: w = Re pi/4 at Re 4000 is A1 * 1000
_AB = 3.28895476345e-03  # 5.74 / 4000^0.9
_A9 = -8.685889638e-01  # -2 / ln(10)
_AC = -5.14214965799e-03  # AB * A9


def friction(re, rr):
    """EPANET 2.2 Darcy friction factor and d f / d Re for Reynolds number ``re`` and relative roughness
    ``rr`` (vectorised)."""
    re = np.asarray(re, float)
    rr = np.broadcast_to(np.asarray(rr, float), re.shape)
    out = np.empty_like(re)
    dout = np.empty_like(re)
    turb = re >= 4000.0
    lam = re <= 2000.0
    tra = ~turb & ~lam
    if np.any(turb):
        r = re[turb]
        y1 = 5.74 / r**0.9
        y2 = rr[turb] / 3.7 + y1
        y3 = _A9 * np.log(y2)
        f = 1.0 / (y3 * y3)
        out[turb] = f
        # df/dRe = -2 f / y3 * A9 / y2 * dy1/dRe, dy1/dRe = -0.9 y1 / Re
        dout[turb] = -2.0 * f / y3 * _A9 / y2 * (-0.9 * y1 / r)
    if np.any(tra):
        # Dunlop (1991) cubic interpolation of the Moody diagram, as coded in EPANET 2.2
        y2 = rr[tra] / 3.7 + _AB
        y3 = _A9 * np.log(y2)
        fa = 1.0 / (y3 * y3)
        fb = (2.0 + _AC / (y2 * y3)) * fa
        r = re[tra] / 2000.0
        x1 = 7.0 * fa - fb
        x2 = 0.128 - 17.0 * fa + 2.5 * fb
        x3 = -0.128 + 13.0 * fa - (fb + fb)
        x4 = 0.032 - 3.0 * fa + 0.5 * fb
        out[tra] = x1 + r * (x2 + r * (x3 + r * x4))
        dout[tra] = (x2 + r * (2.0 * x3 + 3.0 * r * x4)) / 2000.0
    if np.any(lam):
        r = np.maximum(re[lam], 1e-12)
        out[lam] = 64.0 / r
        dout[lam] = -64.0 / (r * r)
    return out, dout


def pipe_loss(q, length, diam, rough, k_minor, nu):
    """EPANET head loss (m) of a pipe with Darcy-Weisbach friction and minor loss K, and dh/dq (signed q)."""
    q = Q_SCALE * np.asarray(q, float)
    d = np.asarray(diam, float)
    area = 0.25 * np.pi * d * d
    aq = np.abs(q)
    re = aq * d / (area * nu)
    f, dfdre = friction(re, np.asarray(rough, float) / d)
    r_f = np.asarray(length, float) / (2.0 * G_E * d * area * area)  # friction resistance per unit f
    r_m = C_ML * np.asarray(k_minor, float) / d**4
    h = (f * r_f + r_m) * q * aq
    dre = d / (area * nu)
    dh = 2.0 * (f * r_f + r_m) * aq + r_f * dfdre * dre * q * q
    # the laminar limit at q -> 0 (dh/dq finite)
    small = re < 1e-9
    if np.any(small):
        dh = np.where(small, r_f * 64.0 * area * nu / d, dh)
    return h, Q_SCALE * dh


def minor_loss(q, k_minor, diam):
    """EPANET minor loss (or TCV with setting K) and dh/dq."""
    q = Q_SCALE * np.asarray(q, float)
    c = C_ML * np.asarray(k_minor, float) / np.asarray(diam, float) ** 4
    return c * q * np.abs(q), Q_SCALE * 2.0 * c * np.abs(q)


def tcv_setting_for_kv(kv, diam):
    """TCV loss coefficient that reproduces a Kv (m3/h at 1 bar, IEC 60534-1) at exact g_E:
    K v^2/(2 g_E) = 1e5/(1000 g) (3600 Q/Kv)^2 (EPANET then applies its rounded constant)."""
    area = 0.25 * np.pi * np.asarray(diam, float) ** 2
    return 1.0e5 / (1000.0 * G) * 3600.0**2 / np.asarray(kv, float) ** 2 * 2.0 * G_E * area**2


def emitter_flow(p, c, beta):
    """EPANET emitter flow (m3/s) at pressure head p (m) and dQ/dp."""
    p = np.asarray(p, float)
    pp = np.maximum(p, 0.0)
    c = np.asarray(c, float)
    q = c * pp**beta
    dq = np.where((c > 0) & (p > 0), c * beta * np.maximum(pp, 1e-9) ** (beta - 1.0), 0.0)
    return q, dq


# ----------------------------------------------------------------------------------- pump curves


def _asbuilt_rows(ab: dict, R: int):
    return AsBuilt(**{k: np.broadcast_to(np.asarray(ab[k], float), (R,)).copy() for k in
                      ("f_q", "f_h", "s_h", "f_l", "s_l")})


def tabulate(model, ab: dict, w, trim, alpha=0.0, reverse=False, n: int = N_PTS):
    """G-epa HEAD and EFFICIENCY curves of R pumps at catalogue speed: ``model`` the catalogue PumpModel
    (as-built identity), ``ab`` the as-built parameters (arrays (R,) or scalars), ``w`` the wear-ring leakage
    fraction, ``trim`` the impeller diameter ratio, ``alpha``/``reverse`` the distractor effects. Returns
    (Q (n, R) delivered flows m3/s equally spaced from 0 to runout, H (n, R) head m, E (n, R) efficiency as a
    fraction)."""
    shapes = [np.shape(np.atleast_1d(v)) for v in (w, trim, alpha, reverse, *ab.values())]
    R = int(np.broadcast_shapes(*shapes)[0])
    w = np.broadcast_to(np.asarray(w, float), (R,)).astype(float)
    trim = np.broadcast_to(np.asarray(trim, float), (R,)).astype(float)
    alpha = np.broadcast_to(np.asarray(alpha, float), (R,)).astype(float)
    reverse = np.broadcast_to(np.asarray(reverse, bool), (R,))
    m = model.with_asbuilt(_asbuilt_rows(ab, R))
    rho = RHO_CAT
    cw = model.c_w(w)

    def head(qi):  # impeller head at impeller flows qi (k, R)
        return m.curves(qi, trim, rho, w, alpha, reverse)[0]

    # runout: impeller flow where the head vanishes (no leakage there), by bisection
    lo = np.zeros(R)
    hi = np.full(R, 0.5 * model.q_s)
    for _ in range(60):
        pos = head(hi[None, :])[0] > 0
        if not np.any(pos):
            break
        hi = np.where(pos, 2.0 * hi, hi)
    for _ in range(80):
        mid = 0.5 * (lo + hi)
        pos = head(mid[None, :])[0] > 0
        lo = np.where(pos, mid, lo)
        hi = np.where(pos, hi, mid)
    q_run = 0.5 * (lo + hi)
    frac = np.linspace(0.0, 1.0, n)[:, None]
    Q = frac * q_run[None, :]
    # impeller flow of each delivered flow: q_imp - cw sqrt(H(q_imp)) = Q, increasing in q_imp (bisection)
    lo = np.broadcast_to(Q, (n, R)).copy()
    hi = Q + 2.0 * cw[None, :] * np.sqrt(np.maximum(1.5 * trim * trim * model.h_s, 0.0))[None, :] + 1e-12
    if np.any(cw > 0):
        for _ in range(70):
            mid = 0.5 * (lo + hi)
            below = mid - cw[None, :] * np.sqrt(np.maximum(head(mid), 0.0)) < Q
            lo = np.where(below, mid, lo)
            hi = np.where(below, hi, mid)
        qi = 0.5 * (lo + hi)
    else:
        qi = lo
    H, _, _, P, _, _ = m.curves(qi, trim, rho, w, alpha, reverse)
    H = np.maximum(H, 0.0)
    H[-1] = 0.0
    with np.errstate(divide="ignore", invalid="ignore"):
        E = np.where(P > 0, rho * G * Q * H / P, 0.0)
    return Q, H, np.clip(E, 0.0, 1.0)


class Curves:
    """Tabulated pump curves (columns are curves) with EPANET's evaluation: the head curve linear between
    points and extrapolated linearly beyond the end segments; the efficiency curve held beyond its ends.
    Points are equally spaced in flow, so a segment is found by division."""

    def __init__(self, Q, H, E):
        self.Q = np.asarray(Q, float)
        self.H = np.asarray(H, float)
        self.E = np.asarray(E, float)
        self.n = self.Q.shape[0]
        self.dq = self.Q[-1] / (self.n - 1)

    def _seg(self, x, rows):
        dq = self.dq[rows]
        k = np.clip(np.floor(x / dq).astype(np.int64), 0, self.n - 2)
        return k, dq

    def head(self, x, rows):
        """h(x) and dh/dx at flows x for curve columns ``rows`` (elementwise)."""
        k, dq = self._seg(x, rows)
        h0 = self.H[k, rows]
        h1 = self.H[k + 1, rows]
        slope = (h1 - h0) / dq
        return h0 + slope * (x - k * dq), slope

    def eff(self, x, rows):
        """e(x) (fraction), held constant beyond the ends, and de/dx."""
        k, dq = self._seg(x, rows)
        e0 = self.E[k, rows]
        e1 = self.E[k + 1, rows]
        slope = (e1 - e0) / dq
        e = e0 + slope * (x - k * dq)
        below = x <= 0.0
        above = x >= self.Q[-1, rows]
        e = np.where(below, self.E[0, rows], np.where(above, self.E[-1, rows], e))
        return e, np.where(below | above, 0.0, slope)


def speed_efficiency(e, s):
    """EPANET 2.2 efficiency at speed setting s (Sarbu and Borza): 100 - (100 - e) s^-0.1 in %, as a
    fraction clamped to [0.01, 1]."""
    es = 1.0 - (1.0 - np.asarray(e, float)) * np.asarray(s, float) ** -0.1
    return np.clip(es, 0.01, 1.0)


def pump_state(curves, rows, q, s, rho):
    """Head gain H = s^2 h(q/s), its derivatives and the shaft power rho g q H / e_s for pump flow q (m3/s)
    and speed setting s. Returns H, dH/dq, dH/ds, P, dP/dq, dP/ds."""
    x = q / s
    h, dh = curves.head(x, rows)
    H = s * s * h
    dHdq = s * dh
    dHds = 2.0 * s * h - q * dh
    e, de = curves.eff(x, rows)
    es_raw = 1.0 - (1.0 - e) * s**-0.1
    es = np.clip(es_raw, 0.01, 1.0)
    clamped = (es_raw < 0.01) | (es_raw > 1.0)
    des_dx = np.where(clamped, 0.0, s**-0.1 * de)
    des_ds = np.where(clamped, 0.0, 0.1 * (1.0 - e) * s**-1.1)
    hyd = rho * G * q * H
    P = hyd / es
    dhyd_dq = rho * G * (H + q * dHdq)
    dhyd_ds = rho * G * q * dHds
    dPdq = dhyd_dq / es - hyd / es**2 * des_dx / s
    dPds = dhyd_ds / es - hyd / es**2 * (des_ds - des_dx * x / s)
    return H, dHdq, dHds, P, dPdq, dPds


def slip_speed(k_slow, n_sync, slip_fl, n_fl, p_rated, P):
    """Speed n from n = k (n_sync - slip_fl (P/P_rated)(n_fl/n)) at a given shaft power P (root of the
    quadratic n^2 - k n_sync n + k slip_fl P n_fl / P_rated = 0, the physical branch)."""
    a = k_slow * n_sync
    c = k_slow * slip_fl * np.maximum(P, 0.0) * n_fl / p_rated
    disc = np.maximum(a * a - 4.0 * c, 0.0)
    return 0.5 * (a + np.sqrt(disc))


__all__ = ["G_E", "NU_REF", "C_ML", "N_PTS", "friction", "pipe_loss", "minor_loss", "tcv_setting_for_kv",
           "emitter_flow", "tabulate", "Curves", "speed_efficiency", "pump_state", "slip_speed"]
