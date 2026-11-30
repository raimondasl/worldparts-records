"""Explicit integration of slow states coupled to the quasi-steady solve, vectorised over time.

Slow states s (filter deposits, tank levels) are integrated explicitly between steps:

    s[k+1] = s[k] + dt_k * rate(solve(s[k]))_k       (with resets, e.g. at backwashes)

Written for the whole trajectory, s = Phi(s) with Phi causal (s[k+1] depends only on s[0..k]); the
sequential explicit-Euler solution is its unique fixed point. It is found by Picard iteration on the
whole trajectory, accelerated with Anderson mixing (Walker and Ni 2011, SIAM J. Numer. Anal. 49,
1715-1735), until max |Phi(s) - s| / scale <= tol. The returned trajectory therefore satisfies the
explicit-Euler recursion to that tolerance, and the solve is vectorised over all time steps at once.
Long records are processed in windows (the state at a window end starts the next window).
"""

from __future__ import annotations

import numpy as np

from .roots import ConvergenceError


def anderson_fixed_point(phi, s0, scale, *, tol=1e-12, maxiter=300, m=6, name="relax"):
    """Solve s = phi(s) for a flat array. Returns (s, iterations)."""
    s = np.asarray(s0, float).copy()
    scale = np.broadcast_to(np.asarray(scale, float), s.shape)
    dF, dG = [], []
    g_prev = f_prev = None
    best = None
    for it in range(1, maxiter + 1):
        g = phi(s)
        f = g - s
        err = float(np.max(np.abs(f) / scale)) if f.size else 0.0
        if best is None or err < best[0]:
            best = (err, s.copy())
        if err <= tol:
            return s, it
        if g_prev is not None:
            dF.append(f - f_prev)
            dG.append(g - g_prev)
            if len(dF) > m:
                dF.pop(0)
                dG.pop(0)
        g_prev, f_prev = g, f
        if dF:
            Fm = np.stack(dF, axis=1) / scale[:, None]
            gam, *_ = np.linalg.lstsq(Fm, f / scale, rcond=None)
            s_new = g - np.stack(dG, axis=1) @ gam
            if not np.all(np.isfinite(s_new)):
                dF.clear()
                dG.clear()
                s_new = g
        else:
            s_new = g
        s = s_new
    raise ConvergenceError(f"{name}: waveform relaxation did not converge (max scaled residual {best[0]:.3e})")


def integrate_euler(s0, dt, rate, reset=None, reset_value=None):
    """Explicit Euler along a trajectory: s[0] = s0; s[k+1] = s[k] + dt[k] rate[k], except that
    where ``reset[k]`` is true s[k+1] = reset_value[k]. Vectorised (segment-wise cumulative sums)."""
    rate = np.asarray(rate, float)
    n = rate.size
    inc = np.asarray(dt, float) * rate
    s = np.empty(n)
    s[0] = s0
    if reset is None or not np.any(reset):
        s[1:] = s0 + np.cumsum(inc[:-1])
        return s
    reset = np.asarray(reset, bool)
    rv = np.broadcast_to(np.asarray(0.0 if reset_value is None else reset_value, float), (n,))
    # s[k+1] = base_j + sum_{j<i<=k} inc[i] where j is the last reset at or before k
    c = np.concatenate([[0.0], np.cumsum(inc)])  # c[k+1] = sum_{i<=k} inc[i]
    k = np.arange(n - 1)
    last = np.where(reset[:-1], k, -1)
    last = np.maximum.accumulate(last)
    base = np.where(last >= 0, rv[np.maximum(last, 0)], s0)
    start = np.where(last >= 0, c[np.maximum(last, 0) + 1], 0.0)
    s[1:] = base + (c[k + 1] - start)
    # at a reset step the increment of that step is not added
    return s
