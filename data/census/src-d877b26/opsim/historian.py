"""Historian export of simulated instruments (sealed appendix A4).

Pipeline per tag, deterministic given the task realisation (``SensorRealisation``) and a numpy
Generator for the bundle realisation:

1. the true reading on a 1-s scan (linear interpolation of the simulation grid);
2. realised gain, offset, drift and fault; white noise with sigma_1min * sqrt(60) per scan;
3. the 4-20 mA transmitter range: clipped to 3.8-20.5 mA (NAMUR NE 43), i.e. span_lo - 1.25 % and
   span_hi + 3.125 % of span; quantisation where the kind has a quantum;
4. exception deadband compression of 0.1 % of span on the scan (a value is stored when it differs
   from the last stored value by more than the deadband; the stored value is held until the next);
5. time-weighted averages over the export interval (1, 5 or 15 min) of the held signal;
6. export artefacts: frozen runs (0-3 per tag, 10-180 min, the last value repeated, quality Good),
   spikes (0.1 % of rows, 5-20 sigma of the exported average), 4-20 mA under-range spikes to the
   bottom of the span (0.02 %), dropouts (1 % of rows missing), timestamp jitter (+-5 s), local
   time with daylight saving when a time zone is given.

The artefact mask (one row per tag and interval, including dropped rows) is returned for the oracle.
"""

from __future__ import annotations

import bisect
from dataclasses import dataclass

import numpy as np
import pandas as pd

from .sensors import KINDS, SensorRealisation, SensorSpec, true_value

CLIP_LO = 0.0125  # the 4-20 mA transmitter range (NAMUR NE 43): readings clipped to span_lo - 1.25 % of span ...
CLIP_HI = 0.03125  # ... and span_hi + 3.125 % of span (3.8-20.5 mA)


@dataclass(frozen=True)
class HistorianConfig:
    avg_s: int = 60
    deadband_frac: float = 0.001
    p_dropout: float = 0.01
    p_spike: float = 0.001
    spike_sigma: tuple = (5.0, 20.0)
    p_underrange: float = 0.0002
    frozen_runs: tuple = (0, 3)
    frozen_minutes: tuple = (10.0, 180.0)
    jitter_s: float = 5.0
    t0_utc: str = "2026-03-01 00:00:00"
    tz: str | None = None  # e.g. "Europe/Vilnius" for local time with daylight saving
    quality: str = "Good"


# ------------------------------------------------------------------------------ exception deadband


SHORT_CHAIN = 48  # chains longer than this are resolved lazily, only if they are on the taken path


def _first_exceed(x, c, db, i0):
    """First index i >= i0 with |x[i] - x[c]| > db (len(x) if none), by doubling windows."""
    n = x.size
    ref = x[c]
    w = 256
    while i0 < n:
        seg = x[i0:i0 + w]
        hit = np.flatnonzero(np.abs(seg - ref) > db)
        if hit.size:
            return i0 + int(hit[0])
        i0 += w
        w *= 2
    return n


def exception_deadband(x, db, reported0: bool = True):
    """Exact exception-deadband compression: a sample is stored when |x_k - last stored| > db.

    Returns (held, stored_mask). The first sample is stored. Vectorised except for a pointer chase over
    the suppression chains: for every pair (k, k+1) within the deadband, the end of the chain that would
    start at k is found by a vectorised scan (skipping runs of equal values), then the chains that are
    actually taken are followed from the start.
    """
    x = np.asarray(x, float)
    n = x.size
    if n == 0 or db <= 0:
        return x.copy(), np.ones(n, bool)
    quiet = np.abs(np.diff(x)) <= db
    C = np.flatnonzero(quiet)  # candidate chain starts
    stored = np.ones(n, bool)
    if C.size == 0:
        return x.copy(), stored
    # end of the equal-value run containing each index
    brk = np.flatnonzero(np.diff(x) != 0)  # last index of each run (except the final run)
    run_end = np.empty(n, dtype=np.int64)
    ends = np.concatenate([brk, [n - 1]])
    starts = np.concatenate([[0], brk + 1])
    run_end[:] = np.repeat(ends, ends - starts + 1)
    # short chains: vectorised scan over offsets (skipping runs of equal values); unresolved = -1
    m = np.full(C.size, -1, dtype=np.int64)
    act = np.arange(C.size)
    pos = C + 2
    ref = x[C]
    for _ in range(SHORT_CHAIN):
        if act.size == 0:
            break
        p = pos[act]
        end_ = p >= n
        m[act[end_]] = n
        act = act[~end_]
        p = p[~end_]
        if act.size == 0:
            break
        exceed = np.abs(x[p] - ref[act]) > db
        m[act[exceed]] = p[exceed]
        keep = ~exceed
        n_act = act.size
        act = act[keep]
        pos[act] = run_end[p[keep]] + 1
        if act.size > 0.9 * n_act:  # chains are long (slow creep): resolve lazily on the taken path
            break
    Cl = C.tolist()
    ml = m.tolist()
    starts_taken = []
    ends_taken = []
    j = 0
    nc = len(Cl)
    while j < nc:
        c = Cl[j]
        e = ml[j]
        if e < 0:  # a long chain on the taken path: windowed search
            e = _first_exceed(x, c, db, int(pos[j]))
        starts_taken.append(c + 1)
        ends_taken.append(e)
        if e >= n:
            break
        j = bisect.bisect_left(Cl, e, j + 1)
    d = np.zeros(n + 1, dtype=np.int64)
    np.add.at(d, np.array(starts_taken), 1)
    np.add.at(d, np.array(ends_taken), -1)
    stored = np.cumsum(d[:n]) == 0
    stored[0] = stored[0] or reported0
    idx = np.where(stored, np.arange(n), 0)
    idx = np.maximum.accumulate(idx)
    return x[idx], stored


def exception_deadband_reference(x, db):
    """Plain loop (for tests)."""
    x = np.asarray(x, float)
    out = np.empty_like(x)
    last = x[0]
    for k, v in enumerate(x):
        if abs(v - last) > db:
            last = v
        out[k] = last
    return out


# ------------------------------------------------------------------------------ recording


def _scan(spec: SensorSpec, real: SensorRealisation, sim, t_scan, rng):
    k = KINDS[spec.kind]
    true = np.interp(t_scan, sim.t, true_value(spec, sim))
    read = real.reading(true, t_scan)
    sig = real.sigma_1min(read) * np.sqrt(60.0)
    if np.any(sig > 0):
        read = read + sig * rng.standard_normal(read.size)
    lo, hi = spec.span
    w = spec.span_width
    read = np.clip(read, lo - CLIP_LO * w, hi + CLIP_HI * w)
    if k["quant"] > 0:
        read = np.round(read / k["quant"]) * k["quant"]
    return true, read


def record(sim, sensors, reals: dict, cfg: HistorianConfig, rng: np.random.Generator,
           t_start: float | None = None, t_end: float | None = None):
    """Historian export. Returns (data, mask, clean):

    * data: long DataFrame [timestamp, tag, value, quality] as exported (artefacts applied);
    * mask: one row per tag and export interval: t_utc_s, timestamp, dropped, spike, underrange, frozen,
      jitter_s, value_clean (the average before export artefacts) and value_true (the average of the
      error-free reading);
    * clean: wide DataFrame of value_clean indexed by interval start (s).
    """
    t0 = float(sim.t[0]) if t_start is None else float(t_start)
    dt_sim = float(sim.t[1] - sim.t[0]) if sim.t.size > 1 else 60.0
    t1 = float(sim.t[-1] + dt_sim) if t_end is None else float(t_end)
    avg = int(cfg.avg_s)
    n_int = int(np.floor((t1 - t0) / avg))
    t_scan = t0 + np.arange(n_int * avg, dtype=float)
    t_int = t0 + avg * np.arange(n_int, dtype=float)
    base = pd.Timestamp(cfg.t0_utc, tz="UTC")
    rows = []
    masks = []
    clean = {}
    for spec in sensors:
        real = reals[spec.tag]
        true, read = _scan(spec, real, sim, t_scan, rng)
        held, _ = exception_deadband(read, cfg.deadband_frac * spec.span_width)
        v = held.reshape(n_int, avg).mean(axis=1)
        vtrue = true.reshape(n_int, avg).mean(axis=1)
        vclean = v.copy()
        clean[spec.tag] = vclean
        frozen = np.zeros(n_int, bool)
        nfr = int(rng.integers(cfg.frozen_runs[0], cfg.frozen_runs[1] + 1))
        for _ in range(nfr):
            L = int(np.ceil(rng.uniform(*cfg.frozen_minutes) * 60.0 / avg))
            s0 = int(rng.integers(0, max(n_int - L - 1, 1)))
            v[s0 + 1: s0 + 1 + L] = v[s0]
            frozen[s0 + 1: s0 + 1 + L] = True
        sig_exp = real.sigma_1min(v) / np.sqrt(avg / 60.0)
        spike = (rng.random(n_int) < cfg.p_spike) & ~frozen & (sig_exp > 0)
        amp = rng.uniform(*cfg.spike_sigma, size=n_int) * np.where(rng.random(n_int) < 0.5, -1.0, 1.0)
        v = np.where(spike, v + amp * sig_exp, v)
        under = (rng.random(n_int) < cfg.p_underrange) & ~frozen
        v = np.where(under, spec.span[0], v)
        drop = rng.random(n_int) < cfg.p_dropout
        jit = np.round(rng.uniform(-cfg.jitter_s, cfg.jitter_s, size=n_int))
        ts = base + pd.to_timedelta(t_int + jit, unit="s")
        if cfg.tz:
            ts = ts.tz_convert(cfg.tz)
        ts = ts.tz_localize(None).strftime("%Y-%m-%d %H:%M:%S")
        vals = np.round(v, spec.decimals)
        keep = ~drop
        rows.append(pd.DataFrame({"timestamp": np.asarray(ts)[keep], "tag": spec.tag, "value": vals[keep],
                                  "quality": cfg.quality}))
        masks.append(pd.DataFrame({"tag": spec.tag, "t_utc_s": t_int, "timestamp": np.asarray(ts), "dropped": drop,
                                   "spike": spike, "underrange": under, "frozen": frozen, "jitter_s": jit,
                                   "value_clean": vclean, "value_true": vtrue}))
    data = pd.concat(rows, ignore_index=True) if rows else pd.DataFrame(columns=["timestamp", "tag", "value",
                                                                                  "quality"])
    data = data.sort_values(["timestamp", "tag"], kind="stable").reset_index(drop=True)
    mask = pd.concat(masks, ignore_index=True) if masks else pd.DataFrame()
    return data, mask, pd.DataFrame(clean, index=t_int)


def draw_realisations(sensors, rng: np.random.Generator, t_start: float, t_end: float, faults=()):
    """Task-level realised errors for every tag (faults: SensorFault list)."""
    from .sensors import draw_realisation

    fmap = {f.tag: f for f in faults}
    return {s.tag: draw_realisation(s, rng, t_start, t_end, fmap.get(s.tag)) for s in sensors}
