"""Tank levels integrated explicitly between steps by mass balance (reservoir, clearwell).

    z[k+1] = z[k] + dt_k (Q_in[k](z[k]) - Q_out[k]) / A

Q_in depends on the level through the downstream head, so the level trajectory is a causal fixed point.
It is solved on the whole trajectory by Newton's method: the residual G_{k+1} = z_{k+1} - z_k -
dt_k (Q_in,k - Q_out,k)/A has a lower-bidiagonal Jacobian (1 on the diagonal, -(1 + dt_k dQ_in/dz / A)
below it), so each Newton step is a first-order linear recurrence solved in closed form (cumulative
products and sums in blocks). dQ_in/dz comes from one extra solve with the level shifted by dz_fd
(recomputed each iteration). Converges when max |G| <= tol (m). The sump level stays a prescribed
process variation (A4).
"""

from __future__ import annotations

from dataclasses import replace

import numpy as np

from .roots import ConvergenceError


def _linear_recurrence(a, b):
    """x[0] = 0, x[k+1] = a[k] x[k] + b[k] (k = 0..n-2), in blocks to avoid over/underflow."""
    n = a.size + 1
    x = np.zeros(n)
    blk = 256
    for s in range(0, n - 1, blk):
        e = min(n - 1, s + blk)
        aa = a[s:e]
        bb = b[s:e]
        P = np.concatenate([[1.0], np.cumprod(aa)])  # P[i] = prod a[s..s+i-1]
        # x[s+i] = P[i] (x[s] + sum_{j<i} bb[j]/P[j+1])
        acc = np.concatenate([[0.0], np.cumsum(bb / P[1:])])
        x[s:e + 1] = P * (x[s] + acc)
    return x


def simulate_with_balance(simulate, drv, level_attr: str, inflow_key: str, area: float, q_out, z0: float,
                          *, tol: float = 1e-9, maxiter: int = 30, dz_fd: float = 1e-3):
    """Run ``simulate(drv)`` with the tank level ``drv.<level_attr>`` integrated by mass balance.

    ``inflow_key``: the result signal flowing into the tank (m3/s); ``q_out``: outflow (demand) per
    step, m3/s; ``area``: tank plan area, m2; ``z0``: initial level (m, datum). Returns the result of
    the converged trajectory with signals ``level_balance`` (the residual) and ``level_q_out``.
    """
    t = np.asarray(drv.t, float)
    n = t.size
    dt = np.diff(t)
    q_out = np.broadcast_to(np.asarray(q_out, float), (n,))
    z = np.full(n, float(z0))
    for it in range(1, maxiter + 1):
        res = simulate(replace(drv, **{level_attr: z}))
        q_in = np.asarray(res[inflow_key], float)
        G = z[1:] - z[:-1] - dt * (q_in[:-1] - q_out[:-1]) / area
        err = float(np.max(np.abs(G))) if G.size else 0.0
        if err <= tol:
            res.signals["level_balance"] = np.concatenate([[0.0], G])
            res.signals["level_q_out"] = np.array(q_out)
            res.info["level_iterations"] = it
            return res, z
        res2 = simulate(replace(drv, **{level_attr: z + dz_fd}))
        dq = (np.asarray(res2[inflow_key], float) - q_in) / dz_fd
        a = 1.0 + dt * dq[:-1] / area
        delta = _linear_recurrence(a, -G)
        z = z + delta
    raise ConvergenceError(f"level balance did not converge (max residual {err:.3e} m)")
