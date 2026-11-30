"""Helpers shared by the family generators: instrument spans and tags, historian settings (time zone,
daylight saving), record lengths and export intervals (PREREGISTRATION 5), recalibration events, and the
reference operating points (sealed appendix A5.1).
"""

from __future__ import annotations

from dataclasses import replace

import numpy as np
import pandas as pd

from opsim import historian
from opsim.sensors import SensorSpec

ZONES = ("Europe/Vilnius", "Europe/Berlin", "Europe/London", "America/Chicago", "America/Toronto")
DST_SHARE = 0.20  # A4: a daylight-saving change in the local timestamps of 20 % of tasks
MAX_TAGS = {300: 7, 900: 14}  # PREREGISTRATION 5: 5-min exports at most 7 tags, 15-min at most 14


def span_up(x, steps=(1, 1.2, 1.5, 2, 2.5, 3, 4, 5, 6, 8, 10)):
    """A round instrument span at or above x."""
    e = 10.0 ** np.floor(np.log10(max(float(x), 1e-9)))
    for s in steps:
        if s * e >= x:
            return float(s * e)
    return float(10 * e)


def export_interval(days: float, n_tags: int) -> int:
    """PREREGISTRATION 5: records of 7 days or less at 1 min; longer records at 5 min with at most 7 tags,
    else 15 min with at most 14 tags."""
    if days <= 7.0 + 1e-9:
        return 60
    if n_tags <= MAX_TAGS[300]:
        return 300
    if n_tags <= MAX_TAGS[900]:
        return 900
    raise ValueError(f"{n_tags} tags exceed the 14-tag limit of a 15-min export")


def _dst_transitions(zone, years=(2025, 2026)):
    """UTC instants of the daylight-saving changes of a zone in the given years."""
    out = []
    for y in years:
        idx = pd.date_range(f"{y}-01-01", f"{y + 1}-01-01", freq="h", tz="UTC")
        off = idx.tz_convert(zone).map(lambda t: t.utcoffset().total_seconds()).to_numpy()
        ch = np.flatnonzero(np.diff(off) != 0)
        out += [idx[i + 1] for i in ch]
    return out


def draw_historian(rng, days: float, avg_s: int, dst: bool | None = None) -> historian.HistorianConfig:
    """Historian settings of one task: a local time zone, and a record start that puts a daylight-saving
    change inside the record in DST_SHARE of the tasks (or where ``dst`` says) and nowhere else."""
    zone = str(rng.choice(ZONES))
    dst = bool(rng.random() < DST_SHARE) if dst is None else dst
    trans = _dst_transitions(zone)
    span = pd.Timedelta(days=float(days))
    if dst:
        tr = trans[int(rng.integers(len(trans)))]
        start = tr - span * float(rng.uniform(0.2, 0.8))
    else:
        for _ in range(1000):
            start = pd.Timestamp("2025-01-06", tz="UTC") + pd.Timedelta(days=float(rng.uniform(0, 700)))
            if not any(start <= tr <= start + span + pd.Timedelta(hours=2) for tr in trans):
                break
    start = start.floor("h")
    return historian.HistorianConfig(avg_s=int(avg_s), t0_utc=start.strftime("%Y-%m-%d %H:%M:%S"), tz=zone)


def local_time(cfg, t_s):
    """Local timestamp strings (as the historian writes them) of record times t_s (s from the start)."""
    base = pd.Timestamp(cfg.t0_utc, tz="UTC")
    ts = base + pd.to_timedelta(np.asarray(t_s, float), unit="s")
    if cfg.tz:
        ts = ts.tz_convert(cfg.tz)
    return list(ts.tz_localize(None).strftime("%Y-%m-%d %H:%M:%S"))


def with_recalibration(rng, specs, t_end, exclude=(), p=0.3):
    """With probability p, one pressure or flow transmitter (not in ``exclude``) is recalibrated at a random
    time in [0.25, 0.75] of the record (its bias is redrawn; events.csv lists it)."""
    cands = [i for i, s in enumerate(specs) if s.kind in ("pressure", "flow") and s.tag not in exclude]
    if not cands or rng.random() >= p:
        return tuple(specs)
    i = int(rng.choice(cands))
    tr = float(np.round(rng.uniform(0.25, 0.75) * t_end / 60.0) * 60.0)
    specs = list(specs)
    specs[i] = replace(specs[i], recal_times=(tr,))
    return tuple(specs)


def hold_steps(rng, x, t, lo_h=3.0, hi_h=9.0, digits=None):
    """A setpoint schedule as an operator sets it: piecewise constant, changed every U(lo_h, hi_h) hours to the
    value the smooth schedule ``x`` has at the change (so events.csv can list every change exactly)."""
    x = np.asarray(x, float)
    t = np.asarray(t, float)
    out = np.empty_like(x)
    k = 0
    while k < x.size:
        n = max(int(rng.uniform(lo_h, hi_h) * 3600.0 / (t[1] - t[0])), 1)
        v = x[k] if digits is None else round(float(x[k]), digits)
        out[k:k + n] = v
        k += n
    return out


def spec(tag, kind, signal, span, z_mount=0.0, decimals=4, **kw):
    return SensorSpec(tag, kind, signal, (float(span[0]), float(span[1])), z_mount=float(z_mount),
                      decimals=int(decimals), **kw)


def uniform(rng, lo, hi, digits=None):
    v = float(rng.uniform(lo, hi))
    return round(v, digits) if digits is not None else v


__all__ = ["span_up", "export_interval", "draw_historian", "local_time", "with_recalibration", "spec", "uniform",
           "MAX_TAGS", "ZONES"]
