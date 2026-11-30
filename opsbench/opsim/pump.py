"""Rotodynamic pump model of opsim (G-ind), with motor, drive, as-built deviation and wear.

New-pump model (sealed appendix A2). With x = Q_imp / (r Q_s) the flow coefficient at speed ratio
r = n / n_ref, the head and shaft power are

    H = r^2 H_s h(x),                  h(x) = (theta0 - theta1 x)                    Euler head
                                              - kf x^2 - ks (x - xi)^2               friction, shock
                                              - kr exp(-x / xr)                      recirculation
    P = rho g Q_s H_s r^3 p(x),        p(x) = x (theta0 - theta1 x)                  Euler (internal) power
                                              + d0 + d1 exp(-x / xr)                 disk friction,
                                                                                     recirculation power
with theta1 = 2 ks xi + kr / xr + mu (mu >= mu_min > 0). Every coefficient is non-negative, so
    * h is strictly decreasing and concave for x >= 0 (monotone in Q), h'(0) = -mu;
    * P - rho g Q H = rho g Q_s H_s r^3 [x (kf x^2 + ks (x-xi)^2 + kr e) + d0 + d1 e] >= 0,
      so shaft power is never below hydraulic power;
    * H(lam Q, lam n) = lam^2 H(Q, n) and P(lam Q, lam n) = lam^3 P(Q, n): the affinity laws hold
      exactly, including beyond the catalogue range.
The fit to catalogue points is linear least squares with non-negativity bounds for fixed (xi, xr),
with an outer search over (xi, xr). It is neither a single quadratic in Q nor PCHIP.

As built (A2): H_ab = r^2 H_s [f_h h(x/f_q) + s_h (x - 1)], and the loss power is scaled by
f_q f_h f_l [1 + s_l (x - 1)], so P_ab = rho g Q H_ab + L_ab with L_ab >= 0.

Wear (A2): wear-ring leakage Q_rec = C_w sqrt(H_imp), with C_w = w Q_s / sqrt(H_s) (w is the leakage
at the BEP head as a fraction of Q_s); impeller erosion multiplies the head coefficient by
(1 - KAPPA_E w). The delivered flow is Q = Q_imp - Q_rec; power is computed at Q_imp.
Both scale with the affinity laws, so a worn curve still obeys them.
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace

import numpy as np
from scipy.optimize import lsq_linear, minimize

from .water import G

# erosion: head-coefficient loss per unit recirculation fraction w (form constant). 0.1 keeps erosion the
# "small multiplier" of A2 (13-22 % of the BEP head deficit), so wear is leakage-dominated: at part load
# the pump handles Q + Q_rec and shaft power at a given delivered flow rises, as in wear-ring clearance
# tests. With 0.4 (the first value) erosion supplied 37-57 % of the deficit and a grade-2B as-built
# deviation could mimic a 5 pp wear within 0.1 % of head and 0.6 % of power (review of 2026-09-24).
KAPPA_E = 0.1
MU_MIN = 1e-3  # minimum |h'(0)| (strict monotonicity)
XI_BOUNDS = (0.8, 1.2)  # shock-free flow coefficient: near the best-efficiency flow
XR_BOUNDS = (0.05, 1.5)  # recirculation decay flow coefficient
# distractor forward models (sealed appendix A5)
REV_C_H, REV_C_Q, REV_C_P = 0.50, 0.65, 0.80  # reverse rotation: head, flow and power scales
AIR_K_H, AIR_K_P = 2.5, 1.0  # air entrainment: head and power loss per unit gas volume fraction
CAV_DROP = 0.03  # head drop at NPSHa = NPSH3 (definition of NPSH3)
CAV_ONSET = 1.5  # no head drop for NPSHa >= 1.5 NPSH3
# suction specific speed of synthetic catalogues, S = n sqrt(Q_bep)/NPSH3_bep^0.75 (rpm, m3/s, m); US
# N_ss = 51.64 S, so 150-230 is N_ss 7,700-11,900: the Hydraulic Institute's "about 8,500 for most
# impellers", up to the ~12,000 that modern single-suction designs reach
S_RANGE = (150.0, 230.0)

# ISO 9906:2012 Table 8 (identical to ANSI/HI 14.6-2016 Table 14.6.3.4): acceptance grades
# tolerance factors: (t_Q, t_H) bilateral (+-), t_P upper, t_eta lower, all as fractions.
ISO9906_GRADES = {
    "1B": dict(tq=0.05, th=0.03, tp=0.04, teta=-0.03),
    "1E": dict(tq=0.05, th=0.03, tp=0.04, teta=0.0),
    "2B": dict(tq=0.08, th=0.05, tp=0.08, teta=-0.05),
    "3B": dict(tq=0.09, th=0.07, tp=0.09, teta=-0.07),
}
# ISO 9906:2012 4.4.2: pumps with shaft power input up to 10 kW: t_Q = +-10 %, t_H = +-8 % and the
# efficiency tolerance of formula (25), t_eta = -[10 (1 - P2/10) + 7] %, P2 the maximum shaft power in kW
ISO9906_SMALL = dict(tq=0.10, th=0.08)


def iso9906_small_teta(p2_kw: float) -> float:
    """ISO 9906:2012 formula (25): efficiency tolerance factor of a pump of at most 10 kW (fraction)."""
    return -(10.0 * (1.0 - p2_kw / 10.0) + 7.0) / 100.0


# ------------------------------------------------------------------------------ normalised shape


@dataclass(frozen=True)
class PumpShape:
    """Normalised new-pump characteristic (all coefficients >= 0)."""

    theta0: float
    mu: float
    kf: float
    ks: float
    kr: float
    xr: float
    d0: float
    d1: float
    xi: float = 1.0

    @property
    def theta1(self) -> float:
        return 2.0 * self.ks * self.xi + self.kr / self.xr + self.mu

    def h(self, x):
        x = np.asarray(x, dtype=float)
        e = np.exp(-x / self.xr)
        return (self.theta0 - self.theta1 * x - self.kf * x * x - self.ks * (x - self.xi) ** 2
                - self.kr * e)

    def dh(self, x):
        x = np.asarray(x, dtype=float)
        e = np.exp(-x / self.xr)
        return -self.theta1 - 2.0 * self.kf * x - 2.0 * self.ks * (x - self.xi) + self.kr / self.xr * e

    def p(self, x):
        x = np.asarray(x, dtype=float)
        e = np.exp(-x / self.xr)
        return x * (self.theta0 - self.theta1 * x) + self.d0 + self.d1 * e

    def dp(self, x):
        x = np.asarray(x, dtype=float)
        e = np.exp(-x / self.xr)
        return self.theta0 - 2.0 * self.theta1 * x - self.d1 / self.xr * e

    def ell(self, x):
        """Loss power p - x h (>= 0 for x >= 0)."""
        x = np.asarray(x, dtype=float)
        e = np.exp(-x / self.xr)
        return x * (self.kf * x * x + self.ks * (x - self.xi) ** 2 + self.kr * e) + self.d0 + self.d1 * e

    def dell(self, x):
        x = np.asarray(x, dtype=float)
        e = np.exp(-x / self.xr)
        return (self.kf * x * x + self.ks * (x - self.xi) ** 2 + self.kr * e
                + x * (2.0 * self.kf * x + 2.0 * self.ks * (x - self.xi) - self.kr / self.xr * e)
                - self.d1 / self.xr * e)

    def all(self, x):
        """h, h', ell, ell' with a single exponential (the hot path)."""
        x = np.asarray(x, dtype=float)
        e = np.exp(-x / self.xr)
        xs = x - self.xi
        kre = self.kr * e
        h = self.theta0 - self.theta1 * x - self.kf * x * x - self.ks * xs * xs - kre
        dh = -self.theta1 - 2.0 * self.kf * x - 2.0 * self.ks * xs + kre / self.xr
        m = self.kf * x * x + self.ks * xs * xs + kre
        ell = x * m + self.d0 + self.d1 * e
        dell = m + x * (2.0 * self.kf * x + 2.0 * self.ks * xs - kre / self.xr) - self.d1 / self.xr * e
        return h, dh, ell, dell

    def eta(self, x):
        x = np.asarray(x, dtype=float)
        with np.errstate(divide="ignore", invalid="ignore"):
            return np.where(x > 0, x * self.h(x) / self.p(x), 0.0)

    def x_bep(self) -> float:
        xs = np.linspace(0.3, 2.0, 3401)
        return float(xs[np.argmax(self.eta(xs))])

    def x_runout(self) -> float:
        """x where h(x) = 0."""
        lo, hi = 0.0, 1.0
        while self.h(hi) > 0:
            hi *= 1.5
        for _ in range(200):
            m = 0.5 * (lo + hi)
            if self.h(m) > 0:
                lo = m
            else:
                hi = m
        return 0.5 * (lo + hi)


# --------------------------------------------------------------------------------- catalogue


@dataclass(frozen=True)
class Catalogue:
    """Published pump data as a manufacturer would state it (what plant.md shows).

    q in m3/h, h in m, eta in % (None where not given, e.g. at shut-off), p_kw optional shaft power,
    npsh3 in m (optional, None where not given). ``q_bep`` is the stated best-efficiency flow (m3/h).
    """

    name: str
    n_rpm: float
    q: tuple
    h: tuple
    eta: tuple
    q_bep: float
    impeller_mm: float = 0.0
    rho: float = 998.2
    p_kw: tuple | None = None
    npsh3: tuple | None = None


def synth_catalogue(rng: np.random.Generator, q_bep_m3h: float, h_bep: float, n_rpm: float,
                    n_points: int = 7, name: str = "pump", impeller_mm: float = 0.0,
                    eta_bep_range=(0.70, 0.86)) -> Catalogue:
    """Draw a plausible radial-pump catalogue (6 to 8 points) around a best-efficiency point.

    The points come from a randomly drawn physical characteristic of the same family (with
    xi and xr free), rescaled so that its efficiency peak is at the requested flow and head, then
    rounded as published (head 0.1 m, efficiency 0.1 %, flow 0.1 m3/h). Rejection sampling keeps
    realistic shapes: shut-off head 1.08-1.40 x BEP head, BEP efficiency in ``eta_bep_range``,
    shut-off power 30-65 % of BEP power, strictly falling head.
    """
    for _ in range(10000):
        shp = PumpShape(
            theta0=rng.uniform(1.3, 2.2), mu=rng.uniform(0.02, 0.4), kf=rng.uniform(0.02, 0.25),
            ks=rng.uniform(0.05, 0.6), kr=rng.uniform(0.0, 0.25), xr=rng.uniform(0.15, 0.6),
            d0=rng.uniform(0.02, 0.12), d1=rng.uniform(0.0, 0.25), xi=rng.uniform(0.9, 1.1))
        xb = shp.x_bep()
        hb = float(shp.h(xb))
        if hb <= 0:
            continue
        eb = float(shp.eta(xb))
        h0 = float(shp.h(0.0)) / hb
        pb = float(shp.p(xb))
        p0 = float(shp.p(0.0)) / pb
        xs = np.linspace(0, 1.45 * xb, 50)
        mono = np.all(np.diff(shp.h(xs)) < 0) and np.all(shp.dp(np.linspace(0, xb, 50)) > 0)
        if (eta_bep_range[0] <= eb <= eta_bep_range[1] and 1.08 <= h0 <= 1.40 and 0.30 <= p0 <= 0.65
                and mono and shp.h(1.35 * xb) > 0.3 * hb):
            break
    else:  # pragma: no cover
        raise RuntimeError("synth_catalogue: no acceptable shape")
    qscale = q_bep_m3h / xb
    hscale = h_bep / hb
    # point flows: shut-off plus n_points-1 flows spread over 0.25..1.3 x BEP
    rel = np.linspace(0.25, 1.30, n_points - 1)
    rel = rel + rng.uniform(-0.03, 0.03, size=rel.size)
    rel[np.argmin(np.abs(rel - 1.0))] = 1.0
    fr = np.concatenate([[0.0], np.sort(rel)])
    xq = fr * xb
    q = np.round(xq * qscale, 1)
    hh = np.round(shp.h(xq) * hscale, 1)
    eta = shp.eta(xq)
    eta_out = tuple(None if v == 0 else round(float(v) * 100.0, 1) for v in eta)
    # NPSH3 at the BEP from a suction specific speed S = n sqrt(Q_bep)/NPSH3^0.75 (rpm, m3/s, m) drawn
    # in S_RANGE, rising with flow as N_b (a + (1 - a) x^2)
    nb = (n_rpm * np.sqrt(q_bep_m3h / 3600.0) / rng.uniform(*S_RANGE)) ** (4.0 / 3.0)
    a = rng.uniform(0.35, 0.6)
    npsh = [None if v == 0 else round(float(nb * (a + (1 - a) * (x / xb) ** 2)), 1)
            for v, x in zip(fr, xq, strict=True)]
    return Catalogue(name=name, n_rpm=float(n_rpm), q=tuple(float(v) for v in q),
                     h=tuple(float(v) for v in hh), eta=eta_out, q_bep=round(float(q_bep_m3h), 1),
                     impeller_mm=float(impeller_mm), npsh3=tuple(npsh))


@dataclass(frozen=True)
class FitResult:
    shape: PumpShape
    q_s: float  # m3/s
    h_s: float  # m
    npsh_s: float
    npsh_a: float
    head_resid_pct: tuple  # (H_model - H_cat)/H_cat(Q_bep) * 100 at each point
    eta_resid_pp: tuple  # model - catalogue efficiency, percentage points
    within_2b: bool


def _design_rows(x, xi, xr):
    """Design matrices for head and power in the non-negative variables
    (theta0', mu', kf, ks, kr, d0, d1), with theta0 = theta0' + d1/xr so that the power slope at
    shut-off, p'(0) = theta0 - d1/xr = theta0', is never negative (with slip, a power curve falling from
    shut-off would raise the speed with flow and could make the head non-monotone)."""
    e = np.exp(-x / xr)
    z = np.zeros_like(x)
    one = np.ones_like(x)
    head = np.stack([one, -x, -x * x, -(x * x + xi * xi), -(x / xr + e), z, one / xr], axis=1)
    power = np.stack([x, -x * x, z, -2.0 * xi * x * x, -(x * x) / xr, one, x / xr + e], axis=1)
    return head, power


def fit_catalogue(cat: Catalogue, w_power: float = 0.5) -> FitResult:
    """Least-squares fit of the opsim pump model to catalogue points (see module docstring)."""
    q = np.asarray(cat.q, float)
    h = np.asarray(cat.h, float)
    q_s = cat.q_bep / 3600.0
    h_s = float(np.interp(cat.q_bep, q, h))
    x = q / cat.q_bep
    hn = h / h_s
    eta = np.array([np.nan if v is None else v / 100.0 for v in cat.eta])
    if cat.p_kw is not None:
        pw = np.array([np.nan if v is None else v * 1000.0 for v in cat.p_kw])
        pn = pw / (cat.rho * G * q_s * h_s)
    else:
        with np.errstate(divide="ignore", invalid="ignore"):
            pn = np.where(np.isfinite(eta) & (eta > 0), x * hn / eta, np.nan)
    pm = np.isfinite(pn)
    sig_h = 0.005
    sig_p = sig_h / w_power
    lam = 1e-3

    def solve(xi, xr):
        hr, pr = _design_rows(x, xi, xr)
        # mu = MU_MIN + mu' with mu' >= 0: move the constant part to the right-hand side
        a_rows = [hr / sig_h, pr[pm] / sig_p, lam * np.eye(7)[2:]]
        # head column for mu is -x: h = ... - (MU_MIN + mu') x  ->  rhs + MU_MIN x
        b_h = (hn + MU_MIN * x) / sig_h
        b_p = (pn[pm] + MU_MIN * x[pm] ** 2) / sig_p
        A = np.vstack(a_rows)
        b = np.concatenate([b_h, b_p, np.zeros(5)])
        res = lsq_linear(A, b, bounds=(0.0, np.inf), method="bvls", tol=1e-12)
        return res.x, float(np.sum((A @ res.x - b) ** 2))

    best = None
    for xi in np.linspace(XI_BOUNDS[0], XI_BOUNDS[1], 9):
        for xr in np.geomspace(XR_BOUNDS[0], XR_BOUNDS[1], 15):
            v, c = solve(xi, xr)
            if best is None or c < best[2]:
                best = (xi, xr, c, v)

    def obj(z):
        return solve(z[0], np.exp(z[1]))[1]

    bounds = [(XI_BOUNDS[0], XI_BOUNDS[1]), (np.log(XR_BOUNDS[0]), np.log(XR_BOUNDS[1]))]
    r = minimize(obj, x0=[best[0], np.log(best[1])], method="Nelder-Mead", bounds=bounds,
                 options=dict(xatol=1e-6, fatol=1e-12, maxiter=2000))
    xi, xr = float(r.x[0]), float(np.exp(r.x[1]))
    v, c = solve(xi, xr)
    if c > best[2]:
        xi, xr, _, v = best
    shp = PumpShape(theta0=v[0] + v[6] / xr, mu=MU_MIN + v[1], kf=v[2], ks=v[3], kr=v[4], xr=xr, d0=v[5],
                    d1=v[6], xi=xi)
    hm = shp.h(x) * h_s
    head_res = (hm - h) / h_s * 100.0
    eta_res = np.where(np.isfinite(eta), (shp.eta(x) - eta) * 100.0, 0.0)
    # NPSH3 fit N = npsh_s (a + (1-a) x^2)
    if cat.npsh3 is not None and any(v is not None for v in cat.npsh3):
        nq = np.array([np.nan if v is None else v for v in cat.npsh3])
        m = np.isfinite(nq)
        A = np.stack([np.ones(m.sum()), x[m] ** 2], axis=1)
        coef = lsq_linear(A, nq[m], bounds=(0.0, np.inf)).x
        npsh_s = float(coef[0] + coef[1])
        npsh_a = float(coef[0] / npsh_s) if npsh_s > 0 else 0.5
    else:
        npsh_s, npsh_a = 0.0, 0.5
    tol = ISO9906_GRADES["2B"]
    within = bool(np.all(np.abs(head_res) <= tol["th"] * 100.0))
    return FitResult(shape=shp, q_s=q_s, h_s=h_s, npsh_s=npsh_s, npsh_a=npsh_a,
                     head_resid_pct=tuple(float(v) for v in head_res),
                     eta_resid_pp=tuple(float(v) for v in eta_res), within_2b=within)


# -------------------------------------------------------------------------------- pump model


@dataclass(frozen=True)
class AsBuilt:
    """As-built deviation from the catalogue (A2). Identity by default."""

    f_q: float = 1.0
    f_h: float = 1.0
    s_h: float = 0.0
    f_l: float = 1.0
    s_l: float = 0.0


@dataclass(frozen=True)
class PumpModel:
    shape: PumpShape
    q_s: float  # m3/s, catalogue best-efficiency flow (the normalising flow)
    h_s: float  # m, catalogue head at q_s (the normalising head)
    n_ref: float  # rpm, catalogue speed
    rho_ref: float = 998.2
    npsh_s: float = 0.0  # NPSH3 at q_s (m) at n_ref; 0 disables cavitation
    npsh_a: float = 0.5
    asbuilt: AsBuilt = field(default_factory=AsBuilt)
    name: str = ""

    @classmethod
    def from_fit(cls, fit: FitResult, cat: Catalogue, asbuilt: AsBuilt | None = None) -> PumpModel:
        return cls(shape=fit.shape, q_s=fit.q_s, h_s=fit.h_s, n_ref=cat.n_rpm, rho_ref=cat.rho,
                   npsh_s=fit.npsh_s, npsh_a=fit.npsh_a, asbuilt=asbuilt or AsBuilt(), name=cat.name)

    def with_asbuilt(self, ab: AsBuilt) -> PumpModel:
        return replace(self, asbuilt=ab)

    # g(x) = f_h h(x/f_q) + s_h (x - 1): normalised as-built head coefficient
    def _g(self, x):
        ab = self.asbuilt
        xa = x / ab.f_q
        return ab.f_h * self.shape.h(xa) + ab.s_h * (x - 1.0), ab.f_h * self.shape.dh(xa) / ab.f_q + ab.s_h

    def curves(self, q_imp, r_h, rho, w=0.0, alpha=0.0, reverse=False):
        """Pre-cavitation impeller head and shaft power with derivatives.

        Returns H, dH/dQ, dH/dr, P, dP/dQ, dP/dr for impeller flow ``q_imp`` (m3/s), hydraulic
        speed ratio ``r_h`` (speed ratio times trim ratio), density ``rho``, wear ``w``, gas
        fraction ``alpha`` and the reverse-rotation flag (distractor).
        """
        q_imp = np.asarray(q_imp, float)
        r_h = np.asarray(r_h, float)
        ab = self.asbuilt
        rev = np.asarray(reverse, bool)
        if np.any(rev):
            c_h = np.where(rev, REV_C_H, 1.0)
            c_q = np.where(rev, REV_C_Q, 1.0)
            c_p = np.where(rev, REV_C_P, 1.0)
        else:
            c_h = c_q = c_p = 1.0
        alpha = np.asarray(alpha, float)
        a_h = 1.0 - AIR_K_H * alpha
        a_p = 1.0 - AIR_K_P * alpha
        er = 1.0 - KAPPA_E * np.asarray(w, float)
        qs, hs = self.q_s, self.h_s
        x = q_imp / (c_q * r_h * qs)
        xa = x / ab.f_q
        h, dh, ell, dell = self.shape.all(xa)
        g = ab.f_h * h + ab.s_h * (x - 1.0)
        dg = ab.f_h * dh / ab.f_q + ab.s_h
        m = 1.0 + ab.s_l * (x - 1.0)
        pos = m > 0
        m = np.where(pos, m, 0.0)
        cl = ab.f_q * ab.f_h * ab.f_l
        lsc = cl * m * ell
        dlsc = cl * (np.where(pos, ab.s_l, 0.0) * ell + m * dell / ab.f_q)
        ch = c_h * a_h * er
        H = ch * r_h**2 * hs * g
        dHdQ = ch * r_h * hs * dg / (c_q * qs)
        dHdr = ch * hs * r_h * (2.0 * g - x * dg)
        k = rho * G * qs * hs
        pi = x * er * g + lsc
        dpi = er * (g + x * dg) + dlsc
        cp = c_p * a_p * k
        P = cp * r_h**3 * pi
        dPdQ = cp * r_h**2 * dpi / (c_q * qs)
        dPdr = cp * r_h**2 * (3.0 * pi - x * dpi)
        return H, dHdQ, dHdr, P, dPdQ, dPdr

    def npsh3(self, q_imp, r_h):
        x = np.asarray(q_imp, float) / (np.asarray(r_h, float) * self.q_s)
        return np.asarray(r_h, float) ** 2 * self.npsh_s * (self.npsh_a + (1.0 - self.npsh_a) * x * x)

    def c_w(self, w):
        """Wear-ring leakage coefficient C_w (m3/s per sqrt(m)) for a leakage fraction w at BEP head."""
        return np.asarray(w, float) * self.q_s / np.sqrt(self.h_s)

    def x_runout(self) -> float:
        """Runout flow coefficient of the as-built pump (g(x) = 0)."""
        lo, hi = 0.0, 1.0
        while self._g(hi)[0] > 0:
            hi *= 1.5
        for _ in range(200):
            m = 0.5 * (lo + hi)
            if self._g(m)[0] > 0:
                lo = m
            else:
                hi = m
        return hi

    # convenience for tables and tests ------------------------------------------------------
    def delivered_curve(self, r_h=1.0, w=0.0, rho=None, n=61, x_max=None, alpha=0.0, reverse=False):
        """(Q, H, P) of the delivered flow at a hydraulic speed ratio, without cavitation.

        Parametrised by impeller flow from zero delivery to runout."""
        rho = self.rho_ref if rho is None else rho
        cw = float(self.c_w(w))
        x_max = self.x_runout() if x_max is None else x_max
        # zero-delivery impeller flow: q = cw sqrt(H(q))
        q0 = 0.0
        for _ in range(200):
            H0 = self.curves(q0, r_h, rho, w, alpha, reverse)[0]
            q0 = cw * np.sqrt(max(float(H0), 0.0))
        qi = np.linspace(q0, x_max * r_h * self.q_s, n)
        H, _, _, P, _, _ = self.curves(qi, r_h, rho, w, alpha, reverse)
        Q = qi - cw * np.sqrt(np.maximum(H, 0.0))
        return Q, H, P


def delivered_head_at(model: PumpModel, q, r_h=1.0, w=0.0, rho=None):
    """Delivered head at delivered flow q (m3/s) of a worn pump (vectorised over q and w): bisection
    on the impeller flow, whose delivered flow q_imp - C_w sqrt(H) is increasing."""
    rho = model.rho_ref if rho is None else rho
    q, w = np.broadcast_arrays(np.asarray(q, float), np.asarray(w, float))
    cw = model.c_w(w)
    lo = q.copy()
    hi = q + 2.0 * cw * np.sqrt(np.maximum(1.5 * model.h_s * np.asarray(r_h, float) ** 2, 0.0)) + 1e-9
    for _ in range(80):
        m = 0.5 * (lo + hi)
        H = model.curves(m, r_h, rho, w)[0]
        below = m - cw * np.sqrt(np.maximum(H, 0.0)) < q
        lo = np.where(below, m, lo)
        hi = np.where(below, hi, m)
    out = model.curves(0.5 * (lo + hi), r_h, rho, w)[0]
    return float(out) if out.ndim == 0 else out


def wear_deficit_pp(model: PumpModel, w, catalogue_model: PumpModel | None = None):
    """worn_pump magnitude: head deficit caused by wear at the catalogue BEP flow and catalogue
    speed, in percentage points of the catalogue head there (A5). Vectorised over w."""
    cat = catalogue_model or replace(model, asbuilt=AsBuilt())
    h_cat = float(cat.curves(cat.q_s, 1.0, cat.rho_ref)[0])
    h_ab = delivered_head_at(model, model.q_s, 1.0, 0.0)
    h_w = delivered_head_at(model, model.q_s, 1.0, w)
    return 100.0 * (h_ab - h_w) / h_cat


def w_for_deficit(model: PumpModel, deficit_pp):
    """Invert ``wear_deficit_pp`` (monotone in w) by vectorised bisection."""
    d = np.asarray(deficit_pp, float)
    lo = np.zeros_like(d)
    hi = np.full_like(d, 1.0)
    for _ in range(8):
        short = wear_deficit_pp(model, hi) < d
        if not np.any(short):
            break
        hi = np.where(short, hi * 2.0, hi)
    else:
        raise ValueError("deficit not reachable")
    for _ in range(60):
        m = 0.5 * (lo + hi)
        below = wear_deficit_pp(model, m) < d
        lo = np.where(below, m, lo)
        hi = np.where(below, hi, m)
    out = np.where(d <= 0, 0.0, 0.5 * (lo + hi))
    return float(out) if out.ndim == 0 else out


# ---------------------------------------------------------------------------- ISO 9906 as-built


def passes_iso9906(model: PumpModel, q_g: float, h_g: float, eta_g: float | None, grade: str = "2B",
                   p2_max_w: float | None = None) -> bool:
    """Does the as-built curve of ``model`` meet an ISO 9906:2012 acceptance grade at the guarantee
    point (q_g m3/s, h_g m, eta_g fraction)? Clause 4.4.3: accepted if the head-flow curve crosses the
    horizontal bar (+-t_Q at H_G) or the vertical bar (+-t_H at Q_G) of the tolerance cross. Clause
    4.4.4: efficiency is read where the curve meets the line through the origin and the guarantee
    point, and must be at least eta_G (1 + t_eta). Pumps whose maximum shaft power ``p2_max_w`` is at
    most 10 kW use clause 4.4.2: t_Q = +-10 %, t_H = +-8 % and t_eta from formula (25).
    """
    tol = dict(ISO9906_GRADES[grade])
    if p2_max_w is not None and p2_max_w <= 10e3:
        tol.update(ISO9906_SMALL)
        tol["teta"] = iso9906_small_teta(p2_max_w / 1e3)
    rho = model.rho_ref

    def head(q):
        return float(model.curves(q, 1.0, rho)[0])

    h_at_qg = head(q_g)
    vertical = abs(h_at_qg - h_g) <= tol["th"] * h_g
    hl, hr = head(q_g * (1 - tol["tq"])), head(q_g * (1 + tol["tq"]))
    horizontal = hr <= h_g <= hl
    if not (vertical or horizontal):
        return False
    if eta_g is None:
        return True
    # intersection with H = (h_g/q_g) q
    lo, hi = 1e-9, 5.0 * q_g
    for _ in range(200):
        m = 0.5 * (lo + hi)
        if head(m) - h_g / q_g * m > 0:
            lo = m
        else:
            hi = m
    qi = 0.5 * (lo + hi)
    H, _, _, P, _, _ = model.curves(qi, 1.0, rho)
    eta = rho * G * qi * float(H) / float(P)
    return eta >= eta_g * (1.0 + tol["teta"])


def is_monotone(model: PumpModel, x_max: float = 1.6) -> bool:
    xs = np.linspace(0.0, x_max, 400)
    g, dg = model._g(xs)
    return bool(np.all(dg < 0))


ASBUILT_PRIOR = dict(f_q=(0.95, 1.05), f_h=(0.97, 1.03), s_h=(-0.03, 0.03), f_l=(0.90, 1.25), s_l=(-0.10, 0.10))


def draw_asbuilt(rng: np.random.Generator, model: PumpModel, q_g: float | None = None,
                 h_g: float | None = None, eta_g: float | None = None, grade: str = "2B",
                 p2_max_w: float | None = None, max_tries: int = 10000) -> AsBuilt:
    """Draw an as-built deviation from the prior ``ASBUILT_PRIOR`` (independent uniforms),
    conditioned on passing the acceptance grade at the guarantee point (default: catalogue BEP)
    and on a strictly falling head curve (rejection sampling). ``p2_max_w``: the pump's maximum shaft
    power, which selects the small-pump tolerances of ISO 9906:2012 4.4.2 at 10 kW or less."""
    base = replace(model, asbuilt=AsBuilt())
    q_g = model.q_s if q_g is None else q_g
    h_g = float(base.curves(q_g, 1.0, model.rho_ref)[0]) if h_g is None else h_g
    if eta_g is None:
        H, _, _, P, _, _ = base.curves(q_g, 1.0, model.rho_ref)
        eta_g = model.rho_ref * G * q_g * float(H) / float(P)
    for _ in range(max_tries):
        ab = AsBuilt(**{k: rng.uniform(*v) for k, v in ASBUILT_PRIOR.items()})
        m = replace(model, asbuilt=ab)
        if is_monotone(m) and passes_iso9906(m, q_g, h_g, eta_g, grade, p2_max_w):
            return ab
    raise RuntimeError("draw_asbuilt: no acceptable draw")


def certificate_points(model: PumpModel, q_m3h, digits_h: int = 2, digits_eta: int = 1):
    """Works test certificate of the as-built pump at catalogue speed: (q m3/h, H m, eta %)."""
    q = np.asarray(q_m3h, float) / 3600.0
    H, _, _, P, _, _ = model.curves(q, 1.0, model.rho_ref)
    eta = np.where(q > 0, model.rho_ref * G * q * H / P, 0.0)
    return (np.round(q * 3600.0, 1), np.round(H, digits_h), np.round(eta * 100.0, digits_eta))


# ------------------------------------------------------------------------------ motor and drive

LOADS = (0.25, 0.50, 0.75, 1.00)


@dataclass(frozen=True)
class Motor:
    """Induction motor nameplate. Slip is linear in load torque (constant-flux V/f): the slip speed
    at rated torque is n_sync(f_nom) - n_fl at every supply frequency, so at f_nom the slip is
    s = s_fl T/T_fl (A2). Efficiency: linear interpolation of the table in load fraction, held
    constant outside 25-100 % load (the interpolation stated in plant.md)."""

    p_rated: float  # W, rated shaft output
    poles: int
    n_fl: float  # rpm at full load and f_nom
    eff: tuple = (0.90, 0.93, 0.94, 0.94)
    f_nom: float = 50.0
    name: str = ""

    def n_sync(self, f):
        return 120.0 * np.asarray(f, float) / self.poles

    @property
    def slip_rpm_fl(self) -> float:
        return float(self.n_sync(self.f_nom)) - self.n_fl

    def efficiency(self, load):
        return np.interp(np.asarray(load, float), LOADS, self.eff)


@dataclass(frozen=True)
class Drive:
    """Variable-frequency drive efficiency table at 25/50/75/100 % motor load, same interpolation."""

    eff: tuple = (0.93, 0.96, 0.97, 0.975)
    name: str = ""

    def efficiency(self, load):
        return np.interp(np.asarray(load, float), LOADS, self.eff)


def standard_motor_kw(p_kw: float) -> float:
    """Next IEC standard motor rating at or above p_kw."""
    sizes = [0.75, 1.1, 1.5, 2.2, 3, 4, 5.5, 7.5, 11, 15, 18.5, 22, 30, 37, 45, 55, 75, 90, 110, 132,
             160, 200, 250, 315, 355, 400, 450, 500, 560, 630, 710, 800, 900, 1000]
    for s in sizes:
        if s >= p_kw:
            return float(s)
    return float(np.ceil(p_kw / 100.0) * 100.0)


def head_deficit_vs_catalogue_pp(model: PumpModel, w: float = 0.0, trim: float = 1.0) -> float:
    """F1 key head_deficit_bep_pp: deficit of the actual delivered head versus the catalogue curve at
    the catalogue best-efficiency flow and catalogue speed, pp of catalogue head (as built + wear +
    trim)."""
    cat = replace(model, asbuilt=AsBuilt())
    h_cat = float(cat.curves(cat.q_s, 1.0, cat.rho_ref)[0])
    h = delivered_head_at(model, model.q_s, trim, w)
    return 100.0 * (h_cat - h) / h_cat
