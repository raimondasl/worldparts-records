"""Data of a task: the truth simulation, the known operating log, noise-free (Asimov) exports and the
historian realisations r_k.

* The truth simulation runs once per task (``truth_sim``).
* A realisation k is the historian export of that simulation with the task-level sensor realisation
  (biases, drifts, sensor faults: shared by every realisation) and realisation k's own generator
  (``TaskSpec.realisation_rng``): noise, deadband, quantisation and export artefacts. This is exactly
  what a bundle's ``data/*.csv`` holds (``opsim.historian.record``).
* The Asimov export is the expectation of the data without noise and artefacts: the export-interval
  average of the reading with the realised gain, offset, drift and sensor fault applied, no noise, no
  deadband, no quantisation.
* The operating log is what ``events.csv`` and the exact VFD tags give every estimator: per export
  interval, which pumps run, which filters are in service, the commanded frequency and valve command,
  and whether the discrete state was constant over the interval (a steady interval).
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from opsim import historian
from opsim.hydraulics import positioner_play
from opsim.sensors import true_value


def truth_sim(task):
    """The truth SimResult (cached on the task)."""
    if task.sim is None:
        raise ValueError(f"{task.task_id}: the generator must attach the truth simulation (TaskSpec.sim)")
    return task.sim


def export_grid(task):
    """Interval starts (s) and the export interval length (s)."""
    avg = int(task.hist.avg_s)
    t = np.asarray(task.drivers.t, float)
    t0 = float(t[0])
    n = int(np.floor((task.t_end - t0) / avg))
    return t0 + avg * np.arange(n, dtype=float), avg


def interval_mean(sim_t, x, t_int, avg):
    """Average over each export interval of the 1-s scan of x (linear interpolation of the simulation
    grid), exactly as the historian computes it."""
    x = np.asarray(x, float)
    n = t_int.size
    out = np.empty(n)
    # blocks to bound memory on long records
    blk = max(1, 2_000_000 // avg)
    for s in range(0, n, blk):
        e = min(n, s + blk)
        ts = t_int[s] + np.arange((e - s) * avg, dtype=float)
        out[s:e] = np.interp(ts, sim_t, x).reshape(e - s, avg).mean(axis=1)
    return out


def _state_const(sim_t, state, t_int, avg):
    """True where a discrete per-step state is constant over every simulation segment that overlaps the
    interval [a, a + avg) (the historian interpolates linearly between steps)."""
    state = np.asarray(state)
    dt = float(sim_t[1] - sim_t[0]) if sim_t.size > 1 else float(avg)
    k0 = np.clip(np.floor((t_int - sim_t[0]) / dt).astype(int), 0, sim_t.size - 1)
    k1 = np.clip(np.ceil((t_int + avg - sim_t[0]) / dt).astype(int), 0, sim_t.size - 1)
    change = np.concatenate([[0], np.cumsum(state[1:] != state[:-1])])
    return change[k1] == change[k0]


@dataclass
class OperatingLog:
    """Known inputs per export interval (the events log and exact tags)."""

    t: np.ndarray  # interval starts (s)
    avg: int
    steady: np.ndarray  # bool: the discrete state is constant over the interval
    on: np.ndarray  # (n_units, n) bool: pump running (station: per unit; filtration/train: feed pump)
    f: np.ndarray  # (n_units, n) commanded frequency, Hz (mean over the interval)
    u_valve: np.ndarray | None  # valve command (mean), fraction
    x_valve: np.ndarray | None  # actual valve position through the positioner (mean), fraction
    in_service: np.ndarray | None  # (n_filters, n) bool
    extra: dict


def operating_log(task) -> OperatingLog:
    """The operating log at export resolution (cached on the task as ``_log``)."""
    cached = getattr(task, "_log", None)
    if cached is not None:
        return cached
    drv = task.drivers
    sim_t = np.asarray(drv.t, float)
    t_int, avg = export_grid(task)
    n = t_int.size
    steady = np.ones(n, bool)
    extra = {}
    arch = task.archetype
    if arch == "station":
        on_s = np.asarray(drv.on, bool)
        f_s = np.asarray(drv.f, float)
        nu = on_s.shape[0]
        on = np.zeros((nu, n), bool)
        f = np.zeros((nu, n))
        for i in range(nu):
            steady &= _state_const(sim_t, on_s[i], t_int, avg)
            on[i] = interval_mean(sim_t, on_s[i].astype(float), t_int, avg) > 0.5
            f[i] = interval_mean(sim_t, f_s[i], t_int, avg)
        u = np.asarray(drv.u_valve, float) * np.ones(sim_t.size)
        steady &= _state_const(sim_t, u, t_int, avg)
        x = positioner_play(u, task.plant.valve.deadband)
        log = OperatingLog(t=t_int, avg=avg, steady=steady, on=on, f=f,
                           u_valve=interval_mean(sim_t, u, t_int, avg),
                           x_valve=interval_mean(sim_t, x, t_int, avg), in_service=None, extra=extra)
    elif arch == "filtration":
        svc = np.asarray(drv.in_service, bool)
        nf = svc.shape[0]
        ins = np.zeros((nf, n), bool)
        for j in range(nf):
            steady &= _state_const(sim_t, svc[j], t_int, avg)
            ins[j] = interval_mean(sim_t, svc[j].astype(float), t_int, avg) > 0.5
        on_s = np.ones(sim_t.size, bool) if drv.on is None else np.asarray(drv.on, bool) * np.ones(sim_t.size, bool)
        steady &= _state_const(sim_t, on_s, t_int, avg)
        pl = task.plant
        fr = np.full(sim_t.size, pl.feed_unit.motor.f_nom if pl.feed_unit is not None else 50.0)
        if drv.f is not None:
            fr = np.asarray(drv.f, float) * np.ones(sim_t.size)
        if drv.q_set is not None:
            extra["q_set"] = interval_mean(sim_t, np.asarray(drv.q_set, float) * np.ones(sim_t.size), t_int, avg)
        log = OperatingLog(t=t_int, avg=avg, steady=steady,
                           on=(interval_mean(sim_t, on_s.astype(float), t_int, avg) > 0.5)[None, :],
                           f=interval_mean(sim_t, fr, t_int, avg)[None, :], u_valve=None, x_valve=None,
                           in_service=ins, extra=extra)
    elif arch == "train":
        on_s = np.asarray(drv.on, bool) * np.ones(sim_t.size, bool)
        svc = np.ones(sim_t.size, bool) if drv.in_service is None else np.asarray(drv.in_service, bool)
        on_s = on_s & svc
        steady &= _state_const(sim_t, on_s, t_int, avg) & _state_const(sim_t, svc, t_int, avg)
        sim = truth_sim(task)
        fr = np.asarray(sim.signals[f"{task.plant.unit.name}.f"], float)
        extra["x_cmd"] = interval_mean(sim_t, sim.signals["x_cmd"], t_int, avg)
        if drv.q_sp is not None:
            extra["q_sp"] = interval_mean(sim_t, np.asarray(drv.q_sp, float) * np.ones(sim_t.size), t_int, avg)
        log = OperatingLog(t=t_int, avg=avg, steady=steady,
                           on=(interval_mean(sim_t, on_s.astype(float), t_int, avg) > 0.5)[None, :],
                           f=interval_mean(sim_t, fr, t_int, avg)[None, :],
                           u_valve=None if drv.u_valve is None else interval_mean(
                               sim_t, np.asarray(drv.u_valve, float) * np.ones(sim_t.size), t_int, avg),
                           x_valve=interval_mean(sim_t, sim.signals["x_valve"], t_int, avg),
                           in_service=(interval_mean(sim_t, svc.astype(float), t_int, avg) > 0.5)[None, :],
                           extra=extra)
    else:
        raise KeyError(arch)
    task._log = log
    return log


def truth_exports(task):
    """Per tag: export averages of the error-free reading (``true``) and of the noise-free reading with the
    realised gain, offset, drift and sensor fault (``asimov``). Cached on the task as ``_exports``."""
    cached = getattr(task, "_exports", None)
    if cached is not None:
        return cached
    sim = truth_sim(task)
    t_int, avg = export_grid(task)
    true, asim = {}, {}
    for spec in task.sensors:
        x = true_value(spec, sim)
        tv = interval_mean(sim.t, x, t_int, avg)
        real = task.sensor_reals[spec.tag]
        # the reading is affine in the true value with piecewise-linear gain/offset: average on the scan
        n = t_int.size
        blk = max(1, 2_000_000 // avg)
        rv = np.empty(n)
        for s in range(0, n, blk):
            e = min(n, s + blk)
            ts = t_int[s] + np.arange((e - s) * avg, dtype=float)
            xs = np.interp(ts, sim.t, x)
            rv[s:e] = real.reading(xs, ts).reshape(e - s, avg).mean(axis=1)
        true[spec.tag] = tv
        asim[spec.tag] = rv
    out = dict(t=t_int, avg=avg, true=true, asimov=asim)
    task._exports = out
    return out


def realisation(task, k: int, sensors=None, reals=None):
    """Historian export of realisation k: (data, mask) as opsim.historian.record returns them."""
    sim = truth_sim(task)
    sensors = task.sensors if sensors is None else sensors
    reals = task.sensor_reals if reals is None else reals
    data, mask, _ = historian.record(sim, sensors, reals, task.hist, task.realisation_rng(k),
                                     t_start=float(sim.t[0]), t_end=task.t_end)
    return data, mask


RANGE_CHI2 = 10.0  # the screen's limit on the chi2 the transmitter clip adds in expectation (every tag and
# evaluation sample): the oracle's admission threshold (spec.MC_CONSISTENT), so the clip alone cannot move a verdict


def clip_bias(a, s, lo, hi):
    """Expected clipped reading minus the reading: E[min(max(X, lo), hi)] - a for X ~ N(a, s^2) (s = 0: the clip)."""
    from scipy.stats import norm

    a = np.asarray(a, float)
    s = np.broadcast_to(np.asarray(s, float), a.shape)
    out = np.clip(a, lo, hi) - a
    pos = s > 0
    if np.any(pos):
        ap, sp = a[pos], s[pos]
        al, be = (lo - ap) / sp, (hi - ap) / sp
        ey = (lo * norm.cdf(al) + hi * norm.sf(be) + ap * (norm.cdf(be) - norm.cdf(al))
              + sp * (norm.pdf(al) - norm.pdf(be)))
        out[pos] = ey - ap
    return out


def transmitter_range(task, idx=None, limit: float = RANGE_CHI2) -> list:
    """The transmitter-range rule of the screens: a description of every tag whose readings the historian's clip to
    the 4-20 mA range (``opsim.historian``: span_lo - 1.25 % and span_hi + 3.125 % of span, NAMUR NE 43) biases,
    when the chi2 that bias adds in expectation, summed over every tag and export interval ``idx`` (the evaluation
    samples of the steady bins; None: every interval), exceeds ``limit`` (empty list: the draw passes). The limit is
    the oracle's admission threshold of 10 (a clip bias common to every hypothesis cancels in their Delta chi2; one
    that a hypothesis can absorb moves its Delta chi2 by at most the added chi2).

    Neither the oracle's model nor the Asimov data clip, so where a reading leaves the range every realisation
    misfits (review of 2026-09-26, finding 3: F3/G-epa acceptance draw 54 read flows up to 915 m3/h on a 0-800 m3/h
    span, clipped at 825, for 18 % of the record, and the truth fit's median reduced chi2 was 505). Per interval the
    added chi2 is (b / sigma)^2, b the bias of the clipped 1-s scan (``clip_bias``: noise-free reading with the
    realised gain, offset, drift and fault, scan SD sigma_1min sqrt 60) and sigma the oracle's SD of the export
    average (``bins.sigma_sample_oracle``); a bias constant over a bin adds the same sum to the bin's chi2. On the
    screen-passing F3 acceptance draws the clipped ones add 9,000 to 9e8 (flows or a pressure beyond the span), while
    readings merely near a clip add 0.1-15: an idle filter's differential pressure near zero (1.6 scan SDs above the
    lower clip; 3.5 on F3/G-ind 62, whose truth fit had a median reduced chi2 of 1.02 on 100 realisations), a valve
    position at 99.5 % (0.8-1.4)."""
    from opsim.historian import CLIP_HI, CLIP_LO

    from .bins import sigma_sample_oracle

    ex = truth_exports(task)
    avg = int(ex["avg"])
    parts = []
    total = 0.0
    for spec in task.sensors:
        lo, hi = (float(v) for v in spec.span)
        w = hi - lo
        a = ex["asimov"].get(spec.tag)
        if a is None or w <= 0:
            continue
        a = np.asarray(a, float)
        if idx is not None:
            a = a[np.asarray(idx)]
        if a.size == 0:
            continue
        s = np.asarray(task.sensor_reals[spec.tag].sigma_1min(a), float) * np.sqrt(60.0)
        b = clip_bias(a, s, lo - CLIP_LO * w, hi + CLIP_HI * w)
        se = np.asarray(sigma_sample_oracle(spec, a, avg), float)
        with np.errstate(divide="ignore", invalid="ignore"):
            c = np.where(se > 0, (b / se) ** 2, np.where(np.abs(b) > 0, np.inf, 0.0))
        tot = float(np.sum(c))
        if tot > 0.01:
            total += tot
            parts.append(f"{spec.tag} ({spec.signal}, span {lo:g}-{hi:g}): chi2 {tot:.3g} from "
                         f"{int(np.sum(c > 1e-3))} intervals (readings {a.min():.4g}-{a.max():.4g})")
    return parts if total > limit else []


def mask_table(mask: pd.DataFrame):
    """Wide per-tag tables of the mask (interval index -> flags), for the oracle."""
    out = {}
    for tag, g in mask.groupby("tag", sort=False):
        out[tag] = g.reset_index(drop=True)
    return out


def backwash_bookkeeping(task, t_int, avg):
    """Per filter and export interval, from the 1-min operating log: in-service seconds, whether the
    deposit is reset in the interval (a backwash), the in-service seconds after the last reset (``inc``),
    and, when a backwash starts in the interval, the in-service seconds before its start (``before``).
    With these the deposit recursion M_end = keep M_start + rate inc, M_irr += f_irr (M_start + rate before)
    reproduces the 1-min explicit Euler of opsim for a rate constant over the interval."""
    drv = task.drivers
    sim_t = np.asarray(drv.t, float)
    dt = float(sim_t[1] - sim_t[0])
    svc = np.asarray(drv.in_service, bool)
    if svc.ndim == 1:
        svc = svc[None, :]
    nf, N = svc.shape
    n = t_int.size
    per = int(round(avg / dt))
    out = {k: np.zeros((nf, n)) for k in ("sin", "inc", "before")}
    out["keep"] = np.ones((nf, n))
    out["bw"] = np.zeros((nf, n), bool)
    k0 = np.clip(np.round((t_int - sim_t[0]) / dt).astype(int), 0, N)
    for j in range(nf):
        s = svc[j]
        start = np.zeros(N, bool)
        start[1:] = s[:-1] & ~s[1:]
        for i in range(n):
            a = k0[i]
            b = min(a + per, N)
            seg = s[a:b]
            if seg.size == 0:
                continue
            out["sin"][j, i] = dt * seg.sum()
            if np.all(seg):
                out["inc"][j, i] = dt * seg.size
                continue
            # a reset inside the interval: the deposit restarts at the end of the (last) backwash
            out["keep"][j, i] = 0.0
            last_out = np.flatnonzero(~seg)[-1]
            out["inc"][j, i] = dt * seg[last_out + 1:].sum()
            st = np.flatnonzero(start[a:b])
            if st.size:
                out["bw"][j, i] = True
                out["before"][j, i] = dt * seg[: st[0]].sum()
    return out


def fine_sequence(task, t_int, avg, steady):
    """The integration sequence of the filter deposits: one element per steady export interval, and one
    element per simulation step (1 min) inside every non-steady interval (where a filter goes out of or
    comes back into service). Returns (parent export index, duration s, in-service (nf, m) bool,
    backwash-start (nf, m) bool) with the service state of each element from the 1-min operating log."""
    drv = task.drivers
    sim_t = np.asarray(drv.t, float)
    dt = float(sim_t[1] - sim_t[0])
    svc = np.asarray(drv.in_service, bool)
    if svc.ndim == 1:
        svc = svc[None, :]
    nf, N = svc.shape
    per = int(round(avg / dt))
    k0 = np.clip(np.round((t_int - sim_t[0]) / dt).astype(int), 0, N)
    parent, dur, sv = [], [], []
    for i in range(t_int.size):
        if steady[i] or per == 1:
            parent.append(i)
            dur.append(float(avg))
            sv.append(svc[:, min(k0[i], N - 1)])
        else:
            for k in range(k0[i], min(k0[i] + per, N)):
                parent.append(i)
                dur.append(dt)
                sv.append(svc[:, k])
    sv = np.array(sv, bool).T
    prev = np.concatenate([sv[:, :1], sv[:, :-1]], axis=1)
    start = prev & ~sv
    return np.array(parent), np.array(dur), sv, start
