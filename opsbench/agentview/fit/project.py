"""Variable projection: per tag, the linear parameters (bias per recalibration segment, a sensor-fault column) are
profiled by a small bounded least squares inside every residual evaluation (AVMIN.md section 9.2)."""

from __future__ import annotations

import numpy as np
from scipy.optimize import lsq_linear


def sensor_column(t, t_end, form, onset_frac, recal_times=()):
    """Fraction of a sensor fault present at times t: a step at the onset (offset) or a ramp from the onset to 1 at
    the record end (drift). A recalibration after the onset clears it (the transmitter's zero and span are reset)."""
    t_on = onset_frac * t_end
    if form == "offset":
        w = (t >= t_on).astype(float)
    else:
        w = np.clip((t - t_on) / max(t_end - t_on, 60.0), 0.0, 1.0)
    for tr in recal_times:
        if tr > t_on:
            w = np.where(t >= tr, 0.0, w)
    return w


def project(y, yhat, sig, seg, nseg, bias, hw, extra=None):
    """Weighted residuals after profiling the linear columns.

    bias: 'offset' (one column per segment, +-hw) | 'gain' (yhat x segment indicator, +-hw) | None.
    extra: optional (column, lo, hi) of a sensor fault in ticket units. Build 5 (b): lo == hi pins the coefficient
    there (the magnitude profile, fit.interval): the pinned column is subtracted, only the biases are fitted, and the
    pinned value is reported as the last coefficient, not counted as a fitted column.
    Returns (weighted residual vector, coefficients list, number of fitted columns)."""
    if extra is not None and extra[1] == extra[2]:
        c, a, _ = extra
        r, coef, nc = project(y - c * a, yhat, sig, seg, nseg, bias, hw, None)
        return r, list(coef) + [a], nc
    w = 1.0 / sig
    b = (y - yhat) * w
    cols, lo, hi = [], [], []
    if bias is not None:
        for s in range(nseg):
            ind = seg == s
            if not np.any(ind):
                continue
            cols.append(np.where(ind, 1.0 if bias == "offset" else yhat, 0.0))
            lo.append(-hw)
            hi.append(hw)
    if extra is not None:
        c, a, z = extra
        if np.any(c != 0):
            cols.append(c)
            lo.append(a)
            hi.append(z)
    if not cols:
        return b, [], 0
    A = np.stack(cols, axis=1) * w[:, None]
    lo = np.asarray(lo)
    hi = np.asarray(hi)
    coef, *_ = np.linalg.lstsq(A, b, rcond=None)
    if np.any(coef < lo - 1e-15) or np.any(coef > hi + 1e-15):
        coef = lsq_linear(A, b, bounds=(lo, hi), method="bvls", tol=1e-12).x
    return b - A @ coef, list(coef), len(cols)
