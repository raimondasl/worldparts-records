"""Vectorised bracketed root finding for monotone one-dimensional residuals.

Every quasi-steady archetype solve in opsim reduces to monotone one-dimensional roots, one per time
step, solved together over the whole time grid. The method is the safeguarded Newton-bisection of
Press et al., Numerical Recipes (3rd ed., 2007), section 9.4 ("rtsafe"): a Newton step is taken only
when it stays strictly inside the current bracket and at least halves the previous step; otherwise the
bracket is bisected. The bracket always contains the root, so convergence is guaranteed for a
continuous residual with a sign change, whatever the quality of the derivative.

The residual is called as ``fun(x, idx)``: ``idx`` is ``None`` when ``x`` covers every element, or an
integer array naming the (still unconverged) elements that ``x`` holds. Converged elements are frozen
and no longer evaluated. The loop ends when all have converged or raises ``ConvergenceError`` (an
unconverged value is never returned silently).
"""

from __future__ import annotations

import numpy as np


class ConvergenceError(RuntimeError):
    """A solve did not converge or could not be bracketed."""


def rtsafe(fun, lo, hi, x0=None, *, xtol=1e-12, rtol=1e-13, maxiter=200, f_lo=None, f_hi=None,
           name="root"):
    """Solve fun(x) = 0 elementwise with x in [lo, hi] (1-D arrays). Returns x."""
    lo, hi = np.broadcast_arrays(np.asarray(lo, dtype=float), np.asarray(hi, dtype=float))
    lo = np.array(lo, dtype=float).ravel()
    hi = np.array(hi, dtype=float).ravel()
    n = lo.size
    if n == 0:
        return lo.copy()
    if f_lo is None:
        f_lo, _ = fun(lo, None)
    if f_hi is None:
        f_hi, _ = fun(hi, None)
    f_lo = np.broadcast_to(np.asarray(f_lo, dtype=float), (n,))
    f_hi = np.broadcast_to(np.asarray(f_hi, dtype=float), (n,))
    bad = ~(np.isfinite(f_lo) & np.isfinite(f_hi)) | (f_lo * f_hi > 0)
    if np.any(bad):
        k = int(np.flatnonzero(bad)[0])
        raise ConvergenceError(
            f"{name}: {int(bad.sum())} element(s) not bracketed; first at {k}: "
            f"f({lo[k]:.9g})={f_lo[k]:.6g}, f({hi[k]:.9g})={f_hi[k]:.6g}")
    swap = f_lo > 0
    xl = np.where(swap, hi, lo)
    xh = np.where(swap, lo, hi)
    x = np.where(f_lo == 0, lo, np.where(f_hi == 0, hi, 0.5 * (lo + hi)))
    done = (f_lo == 0) | (f_hi == 0)
    if x0 is not None:
        x0 = np.broadcast_to(np.asarray(x0, dtype=float), (n,))
        inside = (x0 > np.minimum(xl, xh)) & (x0 < np.maximum(xl, xh)) & np.isfinite(x0)
        x = np.where(~done & inside, x0, x)
    dxold = np.abs(xh - xl)
    dx = dxold.copy()
    act = np.flatnonzero(~done)
    if act.size == 0:
        return x
    full = act.size == n
    f, df = fun(x if full else x[act], None if full else act)
    for _ in range(maxiter):
        xa = x[act]
        xla = xl[act]
        xha = xh[act]
        neg = f < 0
        zero = f == 0
        xla = np.where(neg, xa, xla)
        xha = np.where(~neg, xa, xha)
        dxo = dxold[act]
        dxa = dx[act]
        with np.errstate(divide="ignore", invalid="ignore"):
            step = f / df
            xn = xa - step
            lo_b = np.minimum(xla, xha)
            hi_b = np.maximum(xla, xha)
            tol = xtol + rtol * np.abs(xa)
            tiny = np.isfinite(step) & (np.abs(step) <= tol)
            # as in Numerical Recipes, a Newton step landing on a bracket end is acceptable
            use_bis = ~tiny & ((~np.isfinite(xn)) | (xn < lo_b) | (xn > hi_b)
                               | (np.abs(2.0 * f) > np.abs(dxo * df)))
        dx_new = np.where(use_bis, 0.5 * (xha - xla), step)
        x_new = np.where(use_bis, xla + 0.5 * (xha - xla), np.clip(xn, lo_b, hi_b))
        conv = zero | (np.abs(dx_new) <= tol) | (np.abs(xha - xla) <= tol)
        x[act] = np.where(zero, xa, x_new)
        xl[act] = xla
        xh[act] = xha
        dxold[act] = dxa
        dx[act] = dx_new
        keep = ~conv
        act = act[keep]
        if act.size == 0:
            return x
        f, df = fun(x[act], act)
    raise ConvergenceError(f"{name}: {act.size} element(s) did not converge in {maxiter} iterations")


def expand_upper(fval, lo, hi, *, target_sign, factor=2.0, maxiter=60, name="bracket"):
    """Grow ``hi`` (away from ``lo``) until ``sign(fval(hi, idx)) == target_sign`` elementwise.

    ``fval(x, idx)`` returns the residual only. Returns ``(hi, f_hi)``.
    """
    hi = np.array(hi, dtype=float, copy=True)
    lo = np.asarray(lo, dtype=float)
    f = np.asarray(fval(hi, None), dtype=float).copy()
    for _ in range(maxiter):
        bad = np.flatnonzero(~((np.sign(f) == target_sign) | (f == 0)))
        if bad.size == 0:
            return hi, f
        width = hi[bad] - lo[bad]
        width = np.where(width == 0, 1.0, width)
        hi[bad] = lo[bad] + factor * width
        f[bad] = fval(hi[bad], bad)
    raise ConvergenceError(f"{name}: could not bracket")


def rtsafe_warm(fun, x0, lo, hi, *, rel=1e-4, abs_=1e-9, f_lo=None, f_hi=None, name="root", **kw):
    """``rtsafe`` from a warm start: first try the tight bracket x0 (1 -+ rel) -+ abs_ (clipped to
    [lo, hi]); elements it does not bracket fall back to the wide bracket [lo, hi]. ``f_lo``/``f_hi``
    may be callables returning the wide-bracket residuals for a subset (evaluated lazily)."""
    x0 = np.asarray(x0, float)
    lo = np.asarray(lo, float)
    hi = np.asarray(hi, float)
    d = rel * np.abs(x0) + abs_
    a = np.clip(x0 - d, lo, hi)
    b = np.clip(x0 + d, lo, hi)
    fa, _ = fun(a, None)
    fb, _ = fun(b, None)
    bad = np.flatnonzero(~(np.isfinite(fa) & np.isfinite(fb)) | (fa * fb > 0))
    if bad.size:
        a[bad] = lo[bad]
        b[bad] = hi[bad]
        fa[bad] = fun(a[bad], bad)[0] if f_lo is None else f_lo(bad)
        fb[bad] = fun(b[bad], bad)[0] if f_hi is None else f_hi(bad)
    return rtsafe(fun, a, b, x0=x0, f_lo=fa, f_hi=fb, name=name, **kw)
