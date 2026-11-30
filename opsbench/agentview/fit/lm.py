"""Bounded Levenberg-Marquardt with AV-min's own forward-difference Jacobian, Broyden updates and budgets.

Each step solves the damped, bounded linearised problem min ||r + J d||^2 + lam ||D d||^2 subject to the box (a small
bounded least squares on the Cholesky factor of J'J + lam D^2, D = diag(J'J)^1/2). A fresh forward-difference
Jacobian (relative step 1e-6; opsim's roots converge to 1e-13 and its deposit relaxation to 1e-11) is taken at the
start, after two rejected steps in a row and after every third accepted Broyden step. The fit is converged when, at a
fresh Jacobian, the bounded Gauss-Newton step predicts a chi2 decrease below CONV_DCHI2. An unconverged fit's chi2 is
an upper bound on the minimum and is labelled so.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field

import numpy as np
from scipy.optimize import lsq_linear

CONV_DCHI2 = 0.02
REL_STEP = 1e-6


@dataclass
class FitResult:
    x: np.ndarray
    chi2: float
    r: np.ndarray
    J: np.ndarray | None
    nsim: int
    njac: int
    converged: bool
    stop: str
    cpu: float
    history: list = field(default_factory=list)


def fd_jacobian(fun, x, r0, lo, hi, typ):
    if getattr(fun, "batch_ok", False):
        return fd_jacobian_batched(fun, x, r0, hi, typ)
    n = x.size
    J = np.empty((r0.size, n))
    for j in range(n):
        h = REL_STEP * max(abs(x[j]), typ[j])
        if x[j] + h > hi[j]:
            h = -h
        xp = x.copy()
        xp[j] += h
        J[:, j] = (fun(xp) - r0) / h
    return J


def fd_jacobian_batched(fun, x, r0, hi, typ):
    """Speed-up A: ``fd_jacobian`` with the columns' points evaluated together (``fun.call_many``: one stacked opsim
    solve on a station). The same steps; each column's residuals are the bits of ``fun(xp)``, so the Jacobian is the
    same bits as the column-by-column loop above."""
    n = x.size
    J = np.empty((r0.size, n))
    hs, xps = [], []
    for j in range(n):
        h = REL_STEP * max(abs(x[j]), typ[j])
        if x[j] + h > hi[j]:
            h = -h
        xp = x.copy()
        xp[j] += h
        hs.append(h)
        xps.append(xp)
    for j, r in enumerate(fun.call_many(xps)):
        J[:, j] = (r - r0) / hs[j]
    return J


def bounded_step(H, g, lam, dlo, dhi):
    """argmin_d 2 g'd + d'(H + lam diag(H))d over dlo <= d <= dhi; returns (d, predicted change of the cost)."""
    n = g.size
    dg = np.maximum(np.diag(H), 1e-30)
    s = 1.0 / np.sqrt(dg)
    Hs = H * np.outer(s, s)
    gs = g * s
    M = Hs + (lam + 1e-12) * np.eye(n)
    try:
        L = np.linalg.cholesky(M)
    except np.linalg.LinAlgError:
        M = M + 1e-8 * np.eye(n)
        L = np.linalg.cholesky(M)
    b = -np.linalg.solve(L, gs)
    lo = dlo / s
    hi = dhi / s
    hi = np.where(hi <= lo, lo + 1e-15, hi)
    z = lsq_linear(L.T, b, bounds=(lo, hi), method="bvls", tol=1e-12).x
    d = z * s
    pred = 2.0 * float(g @ d) + float(d @ H @ d)
    return d, pred


class PausedLM:
    """Speed-up B: an LM fit paused before its (pause_jac + 1)-th Jacobian (``lm(..., pause_jac=k)``). It holds the
    fit's whole state (a suspended generator), so ``resume()`` runs on exactly as if the fit had never stopped: the same
    points, the same arithmetic, the same result. The snapshot fields describe the paused point: x, its residual
    vector r and chi2 = r'r (penalty entries included, as the LM minimises it), the Broyden-updated Jacobian J, the
    evaluations (nsim) and Jacobians (njac) so far, the accepted chi2 values (history), the chi2 at each Jacobian taken
    (jac_chi2), and the fit's budget (max_jac, max_sim)."""

    def __init__(self, gen, snap):
        self._gen = gen
        self.done = False
        for k, v in snap.items():
            setattr(self, k, v)

    def resume(self, pause_jac=None):
        """Run on to the fit's own budget (or pause again before the (pause_jac + 1)-th Jacobian). Returns the
        FitResult, or a new PausedLM."""
        if self.done:
            raise RuntimeError("this paused fit was already resumed")
        self.done = True
        return _advance(self._gen, pause_jac)

    def close(self):
        """Drop the suspended state (the fit will not be resumed)."""
        self.done = True
        self._gen.close()


def _advance(gen, arg):
    try:
        snap = gen.send(arg)
    except StopIteration as e:
        return e.value
    return PausedLM(gen, snap)


def lm(fun, x0, lo, hi, typ, max_jac=12, max_sim=None, J0=None, lam0=1e-3, pause_jac=None):
    """Minimise ||fun(x)||^2 over the box [lo, hi]. ``fun`` returns the weighted residual vector.

    pause_jac (speed-up B, AVMIN.md section 17g): when the fit asks for its (pause_jac + 1)-th Jacobian, return a
    PausedLM instead of going on; its ``resume()`` continues the fit to the same budget (max_jac, and max_sim from
    max_jac) with nothing changed. Without it the fit runs straight through, as in build 2."""
    return _advance(_lm_run(fun, x0, lo, hi, typ, max_jac, max_sim, J0, lam0, pause_jac), None)


def _lm_run(fun, x0, lo, hi, typ, max_jac, max_sim, J0, lam0, pause_jac):
    """The LM loop: a generator that yields only at a requested pause and returns the FitResult."""
    c0 = time.process_time()
    lo = np.asarray(lo, float)
    hi = np.asarray(hi, float)
    typ = np.asarray(typ, float)
    x = np.clip(np.asarray(x0, float), lo, hi)
    n = x.size
    r = fun(x)
    nsim = 1
    c = float(r @ r)
    hist = [c]
    if n == 0:
        return FitResult(x, c, r, None, nsim, 0, True, "no free parameters", time.process_time() - c0, hist)
    if max_sim is None:
        max_sim = max_jac * (n + 4)
    if J0 is not None and J0.shape == (r.size, n):
        J = J0.copy()
        fresh = False
        njac = 0
    else:
        J = fd_jacobian(fun, x, r, lo, hi, typ)
        nsim += n
        fresh = True
        njac = 1
    jac_chi2 = [c] if njac else []  # chi2 at each Jacobian taken (the trajectory speed-up B reads)
    lam = lam0
    fails = 0
    broyden_steps = 0
    converged = False
    stop = "budget"
    while True:
        H = J.T @ J
        g = J.T @ r
        if fresh:
            _, pred0 = bounded_step(H, g, 0.0, lo - x, hi - x)
            if -pred0 < CONV_DCHI2:
                converged, stop = True, "converged"
                break
        if nsim >= max_sim:
            stop = "budget"
            break
        d, pred = bounded_step(H, g, lam, lo - x, hi - x)
        xn = np.clip(x + d, lo, hi)
        step = xn - x
        accepted = False
        if np.any(step != 0):
            rn = fun(xn)
            nsim += 1
            cn = float(rn @ rn)
            if np.isfinite(cn) and cn < c:
                J = J + np.outer(rn - r - J @ step, step) / float(step @ step)
                ratio = (c - cn) / max(-pred, 1e-30)
                x, r, c = xn, rn, cn
                hist.append(c)
                lam = lam / 3.0 if ratio > 0.25 else lam
                lam = max(lam, 1e-9)
                fails = 0
                broyden_steps += 1
                fresh = False
                accepted = True
        if not accepted:
            fails += 1
            lam = min(lam * 4.0, 1e8)
        need = (not fresh) and (fails >= 2 or broyden_steps >= 3 or (not accepted and lam > 1e3))
        if need:
            if pause_jac is not None and njac >= pause_jac:
                t_pause = time.process_time()
                # J is shared, not copied: the loop only ever rebinds J to a new array, never writes into it
                pause_jac = yield dict(x=x.copy(), r=r.copy(), chi2=c, J=J, nsim=nsim, njac=njac,
                                       history=list(hist), jac_chi2=list(jac_chi2), lam=lam, cpu=t_pause - c0,
                                       max_jac=max_jac, max_sim=max_sim)
                c0 += time.process_time() - t_pause  # the time spent paused is not this fit's CPU
            if njac >= max_jac or nsim + n > max_sim:
                stop = "budget"
                break
            J = fd_jacobian(fun, x, r, lo, hi, typ)
            jac_chi2.append(c)
            nsim += n
            njac += 1
            fresh = True
            fails = 0
            broyden_steps = 0
            lam = min(max(lam, 1e-4), 1e2)
        elif fresh and fails >= 8:
            stop = "no decrease at a fresh Jacobian"
            break
    return FitResult(x, c, r, J, nsim, njac, converged, stop, time.process_time() - c0, hist)
