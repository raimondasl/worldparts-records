"""Passive hydraulic elements: pipes (Colebrook-White), minor losses, control valves, leaks.

Conventions: flow Q in m3/s (signed; positive in the element's reference direction), head in m of
the flowing water, head losses are odd functions of Q. Every loss function returns ``(h, dh/dQ)``.

Pipe friction is Colebrook-White (Colebrook 1939, J. ICE 11, 133-156),
    1/sqrt(f) = -2 log10( eps/(3.7 D) + 2.51/(Re sqrt(f)) ),
solved to machine precision by Newton iteration on y = 1/sqrt(f) from the Swamee-Jain (1976)
starting value. Laminar flow (Re <= 2000) uses f = 64/Re; between Re 2000 and 4000 f is interpolated
linearly in Re between the laminar value at 2000 and the Colebrook value at 4000 (a documented opsim
choice; the benchmark plants run at Re > 3e4). Viscosity comes from ``opsim.water``.
"""

from __future__ import annotations

from dataclasses import dataclass, replace

import numpy as np

from .water import RHO_KV, G

RE_LAM = 2000.0
RE_TURB = 4000.0
LN10 = np.log(10.0)
# head (m) per (Q[m3/h]/Kv)^2: dp[bar] = (rho/1000) (Q/Kv)^2 and h = dp*1e5/(rho g)
C_KV = 1.0e5 / (RHO_KV * G)
SHUTOFF_CMD = 0.01  # positioner tight shut-off: commands <= 1 % close the valve fully


def _colebrook_y(re, rr):
    """y = 1/sqrt(f) from Colebrook-White, with d ln f / d ln Re. ``re`` > 0 arrays.

    Three Newton steps from the Swamee-Jain value reach machine precision (relative residual
    below 4e-16 for 4e3 <= Re <= 1e8 and 0 <= eps/D <= 0.05; checked in the tests)."""
    a = rr / 3.7
    b = 2.51 / re
    y = -2.0 * np.log10(a + 5.74 / re**0.9)
    for _ in range(3):
        u = a + b * y
        y = y - (y + 2.0 * np.log10(u)) / (1.0 + 2.0 * b / (u * LN10))
    u = a + b * y
    dF = 1.0 + 2.0 * b / (u * LN10)
    dlnf = -4.0 * b / (u * LN10 * dF)
    return y, dlnf


def friction_factor(re, rel_rough):
    """Darcy friction factor and d ln f / d ln Re (vectorised)."""
    re = np.asarray(re, dtype=float)
    rr = np.broadcast_to(np.asarray(rel_rough, dtype=float), re.shape)
    re_t = np.maximum(re, RE_TURB)
    y, dlnf = _colebrook_y(re_t, rr)
    f = 1.0 / (y * y)
    if np.any(re < RE_TURB):
        re_safe = np.maximum(re, 1e-12)
        f4 = f  # Colebrook at Re = 4000 where re < 4000
        f2 = 64.0 / RE_LAM
        w = (re_safe - RE_LAM) / (RE_TURB - RE_LAM)
        f_tra = f2 + w * (f4 - f2)
        d_tra = (f4 - f2) / (RE_TURB - RE_LAM) * re_safe / f_tra
        lam = re_safe <= RE_LAM
        tra = (~lam) & (re < RE_TURB)
        f = np.where(lam, 64.0 / re_safe, np.where(tra, f_tra, f))
        dlnf = np.where(lam, -1.0, np.where(tra, d_tra, dlnf))
    return f, dlnf


@dataclass(frozen=True)
class Pipe:
    """A pipe with Darcy-Weisbach/Colebrook friction plus lumped minor losses.

    ``k_minor`` is the stated sum of minor-loss coefficients (referred to this pipe's velocity) and
    ``u_minor`` the hidden realised multiplier, U(0.9, 1.1) in the benchmark. ``roughness`` is the
    realised absolute roughness in m. ``roughness_stated`` is what plant documents state.

    Scaling (the pipe_scaling fault) is defined against the stated roughness: a scaled pipe has
    roughness max(realised, scaling x stated), so at a magnitude m >= 5 (above the nuisance band
    realised/stated <= 2) the roughness is exactly m x stated, as in G-epa where the .inp carries the
    stated roughness. ``scaling`` = 0 means no scaling.
    """

    length: float
    diameter: float
    roughness: float
    k_minor: float = 0.0
    u_minor: float = 1.0
    roughness_stated: float | None = None
    name: str = ""

    @property
    def area(self) -> float:
        return 0.25 * np.pi * self.diameter**2

    def roughness_at(self, scaling=0.0):
        """Absolute roughness (m) under a scaling ratio (roughness/stated; 0 = no scaling)."""
        stated = self.roughness if self.roughness_stated is None else self.roughness_stated
        return np.maximum(self.roughness, np.asarray(scaling, dtype=float) * stated)

    def loss(self, q, nu, scaling=0.0):
        """Head loss (m) and its derivative for signed flow ``q`` (m3/s)."""
        q = np.asarray(q, dtype=float)
        a = self.area
        d = self.diameter
        aq = np.abs(q)
        re = aq * d / (a * nu)
        rr = self.roughness_at(scaling) / d
        f, dlnf = friction_factor(re, np.broadcast_to(rr, re.shape))
        coef = (f * self.length / d + self.k_minor * self.u_minor) / (2.0 * G * a * a)
        h = coef * q * aq
        # derivative: d/dq [ (fL/D + K) q|q| ] / (2gA^2) with d f/dq = f dlnf / q
        fric = f * self.length / d / (2.0 * G * a * a)
        dh = 2.0 * coef * aq + fric * dlnf * aq
        # laminar limit at q -> 0: h = 32 nu L q/(g D^2 A)
        small = re <= 1e-9
        if np.any(small):
            dh = np.where(small, 32.0 * np.broadcast_to(nu, q.shape) * self.length / (G * d * d * a), dh)
        return h, dh

    def with_(self, **kw) -> Pipe:
        return replace(self, **kw)


def minor_loss(q, k, area):
    """Pure quadratic loss K v^2/(2g); returns (h, dh/dq)."""
    q = np.asarray(q, dtype=float)
    c = np.asarray(k, dtype=float) / (2.0 * G * area * area)
    return c * q * np.abs(q), 2.0 * c * np.abs(q)


# --------------------------------------------------------------------------------------- valves


@dataclass(frozen=True)
class Valve:
    """Control or throttling valve with an equal-percentage inherent characteristic.

    Inherent characteristic (A2 of the sealed appendix): the theoretical equal-percentage
    characteristic of VDI/VDE 2173 and IEC 60534-2-4, Kv/Kvs = R^(x-1) (the theoretical Kv at zero
    travel is Kvs/R, so it cannot close), joined near the seat to a linear toe from the closed
    position, as manufacturers' equal-percentage trims are (Fisher/Emerson Control Valve Handbook,
    flow characteristics). The toe is tangent to the curve at x_t = 1/ln R (an opsim choice):
        Kv(x) = Kv_max R^(x-1)             x_t <= x <= 1
        Kv(x) = Kv_max e ln(R) x / R       0 <= x < x_t     (continuous with a continuous slope)
    plant.md states the characteristic as the manufacturer's Kv table at 10 % travel steps
    (``datasheet_table``) with its type and R. The installed characteristic follows from the network
    (authority is not a separate formula). ``kv_max`` in m3/h at 1 bar. The realised valve is the
    stated one; a throttled-valve fault multiplies Kv by a factor k (<= 0.8 at m_min).
    """

    kv_max: float
    rangeability: float = 50.0
    deadband: float = 0.005  # positioner deadband, fraction of travel (+-0.5 %)
    name: str = ""

    def __post_init__(self):
        if not self.rangeability > np.e:
            raise ValueError("valve rangeability must exceed e (the toe must end inside the travel)")

    @property
    def x_toe(self) -> float:
        """Travel where the linear toe meets the equal-percentage curve, 1/ln R."""
        return 1.0 / np.log(self.rangeability)

    def kv(self, x):
        x = np.clip(np.asarray(x, dtype=float), 0.0, 1.0)
        lr = np.log(self.rangeability)
        return self.kv_max * np.where(x >= 1.0 / lr, np.exp(lr * (x - 1.0)), np.e * lr * x / self.rangeability)

    def position_for_kv(self, kv):
        """Inverse of the inherent characteristic (unclipped: Kv > Kv_max gives x > 1, Kv <= 0 gives x <= 0)."""
        r = self.rangeability
        lr = np.log(r)
        z = np.asarray(kv, dtype=float) / self.kv_max
        with np.errstate(divide="ignore", invalid="ignore"):
            return np.where(z >= np.e / r, 1.0 + np.log(np.maximum(z, 1e-300)) / lr, z * r / (np.e * lr))

    def datasheet_table(self, step_pct: int = 10, sig: int = 3):
        """The characteristic as a manufacturer states it: (travel %, Kv m3/h) at ``step_pct`` steps,
        Kv rounded to ``sig`` significant figures (what plant.md and tables/ print)."""
        travel = np.arange(0, 100 + step_pct, step_pct, dtype=float)
        kv = self.kv(travel / 100.0)
        out = np.array([float(f"{v:.{sig}g}") if v > 0 else 0.0 for v in kv])
        return travel, out

    def loss(self, q, x, kv_factor=1.0):
        """Head loss (m) for signed flow q (m3/s) at position x; the valve must be open."""
        kv = self.kv(x) * np.asarray(kv_factor, dtype=float)
        c = C_KV * 3600.0**2 / kv**2
        q = np.asarray(q, dtype=float)
        return c * q * np.abs(q), 2.0 * c * np.abs(q)

    def resistance(self, x, kv_factor=1.0):
        """c in h = c q|q| (q in m3/s); inf when closed."""
        kv = self.kv(x) * np.asarray(kv_factor, dtype=float)
        with np.errstate(divide="ignore"):
            return C_KV * 3600.0**2 / kv**2


def positioner_play(u, deadband, y0=None):
    """Actual valve position from the command through a positioner deadband (backlash/play operator).

    y_k = clip(y_{k-1}, u_k - db, u_k + db), y_{-1} = u_0 (or ``y0``); commands at or below 1 % give
    y = 0 (tight shut-off, a standard positioner function). Computed exactly and without a
    Python loop by a Hillis-Steele prefix scan of clamp maps: the composition of two clamps
    C2(C1(y)) is the clamp to [min(max(a1, a2), b2), max(min(b1, b2), a2)].
    """
    u = np.asarray(u, dtype=float)
    n = u.size
    if n == 0:
        return u.copy()
    a = u - deadband
    b = u + deadband
    shift = 1
    while shift < n:
        a1 = a[:-shift]
        b1 = b[:-shift]
        a2 = a[shift:]
        b2 = b[shift:]
        na = np.minimum(np.maximum(a1, a2), b2)
        nb = np.maximum(np.minimum(b1, b2), a2)
        a = np.concatenate([a[:shift], na])
        b = np.concatenate([b[:shift], nb])
        shift *= 2
    start = u[0] if y0 is None else float(y0)
    y = np.minimum(np.maximum(start, a), b)
    # tight shut-off: a command at or below the cut-off drives the valve fully closed
    return np.where(u <= SHUTOFF_CMD, 0.0, y)


# ---------------------------------------------------------------------------------------- leaks


def leak_flow(p_head, c_leak, beta):
    """Leak Q = C_L p^beta (m3/s) for pressure head p (m, >= 0), with dQ/dp (derivative floored)."""
    p_raw = np.asarray(p_head, dtype=float)
    p = np.maximum(p_raw, 0.0)
    c = np.asarray(c_leak, dtype=float)
    q = c * p**beta
    dq = c * beta * np.maximum(p, 1e-6) ** (beta - 1.0)
    dq = np.where((c > 0) & (p_raw > 0), dq, 0.0)
    return q, dq
