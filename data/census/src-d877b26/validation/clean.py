"""From a historian export to per-tag samples on the export grid (A6).

Three policies:

* ``oracle``: the oracle receives the artefact mask (PREREGISTRATION 6.2). It keeps the rows that were
  exported with no artefact (not dropped, spiked, under-range or frozen), at their exact interval start.
* ``reference``: the shared cleaning of every reference estimator (6.5): local timestamps are converted
  to UTC with the stated time zone (the repeated autumn hour, whose rows cannot be ordered, is dropped),
  jitter is removed by rounding to the export grid, under-range values at the bottom of the 4-20 mA span
  are removed, frozen runs (a value equal to its predecessor) are removed, and a Hampel filter (window
  +-3 samples, threshold 4 scaled MADs) removes spikes.
* ``naive``: no cleaning. Local timestamps are read as if they were UTC and floored to the grid.

The result is ``Samples``: per tag, the export-interval indices and values of the kept rows.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from opsim.sensors import KINDS

from .spec import HAMPEL_HALF, HAMPEL_K


@dataclass
class Samples:
    """Kept samples per tag: ``idx[tag]`` export-interval indices, ``val[tag]`` values (tag units)."""

    idx: dict
    val: dict
    n_intervals: int

    def dense(self, tag):
        """Values on the full grid with NaN where no sample was kept."""
        out = np.full(self.n_intervals, np.nan)
        if tag in self.idx:
            out[self.idx[tag]] = self.val[tag]
        return out


def oracle_samples(task, data: pd.DataFrame, mask: pd.DataFrame, n_intervals: int) -> Samples:
    """Rows without artefacts, from the mask (the exported value of such a row is its clean average
    rounded to the tag's decimals)."""
    idx, val = {}, {}
    dec = {s.tag: s.decimals for s in task.sensors}
    for tag, g in mask.groupby("tag", sort=False):
        ok = ~(g["dropped"].to_numpy() | g["spike"].to_numpy() | g["underrange"].to_numpy() | g["frozen"].to_numpy())
        i = np.flatnonzero(ok)
        idx[tag] = i
        val[tag] = np.round(g["value_clean"].to_numpy()[i], dec.get(tag, 3))
    return Samples(idx=idx, val=val, n_intervals=n_intervals)


def _utc_seconds(ts: pd.Series, tz, t0_utc) -> np.ndarray:
    """Seconds since t0 (UTC) of local timestamp strings; the ambiguous autumn hour gives NaN."""
    dt = pd.to_datetime(ts, format="%Y-%m-%d %H:%M:%S")
    if tz:
        loc = dt.dt.tz_localize(tz, ambiguous="NaT", nonexistent="NaT")
        utc = loc.dt.tz_convert("UTC").dt.tz_localize(None)
    else:
        utc = dt
    base = pd.Timestamp(t0_utc)
    return ((utc - base).dt.total_seconds()).to_numpy(dtype=float)


def hampel_flags(x: np.ndarray, half: int = HAMPEL_HALF, k: float = HAMPEL_K, scale_floor: float = 0.0):
    """Hampel identifier: |x - rolling median| > k * 1.4826 * rolling MAD (window 2 half + 1)."""
    s = pd.Series(x)
    w = 2 * half + 1
    med = s.rolling(w, center=True, min_periods=half + 1).median()
    mad = (s - med).abs().rolling(w, center=True, min_periods=half + 1).median()
    scale = np.maximum(1.4826 * mad.to_numpy(), scale_floor)
    return np.abs(x - med.to_numpy()) > k * scale


def reference_samples(task, data: pd.DataFrame, n_intervals: int, t0_s: float = 0.0) -> Samples:
    """The reference estimators' shared cleaning (see the module docstring)."""
    cfg = task.hist
    avg = int(cfg.avg_s)
    idx, val = {}, {}
    specs = {s.tag: s for s in task.sensors}
    for tag, g in data.groupby("tag", sort=False):
        spec = specs.get(tag)
        if spec is None:
            continue
        sec = _utc_seconds(g["timestamp"], cfg.tz, cfg.t0_utc)
        v = g["value"].to_numpy(dtype=float)
        ok = np.isfinite(sec)
        k = np.rint((sec - t0_s) / avg)
        ok &= (k >= 0) & (k < n_intervals)
        k = k[ok].astype(int)
        v = v[ok]
        order = np.argsort(k, kind="stable")
        k, v = k[order], v[order]
        # duplicates (should not occur after the ambiguous hour is dropped): keep the first
        first = np.concatenate([[True], k[1:] != k[:-1]])
        k, v = k[first], v[first]
        keep = np.ones(k.size, bool)
        # 4-20 mA under-range: readings at the bottom of the span
        keep &= v > spec.span[0] + 1e-9 * max(spec.span_width, 1.0)
        kind = KINDS[spec.kind]
        if kind["basis"] != "exact":
            # frozen runs: a value repeated exactly from the previous exported row
            rep = np.concatenate([[False], v[1:] == v[:-1]])
            keep &= ~rep
            vv = v[keep]
            if vv.size > 2 * HAMPEL_HALF + 1:
                # the Hampel window runs over consecutive kept samples; scale floored at 1e-5 of span
                fl = hampel_flags(vv, scale_floor=1e-5 * spec.span_width)
                sel = np.flatnonzero(keep)
                keep[sel[fl]] = False
        idx[tag] = k[keep]
        val[tag] = v[keep]
    return Samples(idx=idx, val=val, n_intervals=n_intervals)


def naive_samples(task, data: pd.DataFrame, n_intervals: int, t0_s: float = 0.0) -> Samples:
    """No cleaning: local timestamps read as UTC, floored to the grid."""
    cfg = task.hist
    avg = int(cfg.avg_s)
    idx, val = {}, {}
    for tag, g in data.groupby("tag", sort=False):
        sec = _utc_seconds(g["timestamp"], None, cfg.t0_utc)
        k = np.floor((sec - t0_s) / avg).astype(int)
        ok = (k >= 0) & (k < n_intervals)
        k = k[ok]
        v = g["value"].to_numpy(dtype=float)[ok]
        order = np.argsort(k, kind="stable")
        k, v = k[order], v[order]
        first = np.concatenate([[True], k[1:] != k[:-1]]) if k.size else np.zeros(0, bool)
        idx[tag] = k[first]
        val[tag] = v[first]
    return Samples(idx=idx, val=val, n_intervals=n_intervals)


def asimov_samples(task, exports: dict) -> Samples:
    """Every interval of every tag, at its noise-free reading (the Asimov data set)."""
    n = exports["t"].size
    idx = {s.tag: np.arange(n) for s in task.sensors}
    val = {s.tag: np.asarray(exports["asimov"][s.tag], float) for s in task.sensors}
    return Samples(idx=idx, val=val, n_intervals=n)
