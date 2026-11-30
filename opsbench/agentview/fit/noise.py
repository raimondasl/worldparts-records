"""Artefact masks and the noise model (AVMIN.md sections 5 and 6).

Masks (each applied to the agent view only, each counted):
1. event transitions: rows within +-EVENT_MASK of an operating event (the data move about 30 s before the event
   minute, since a logged minute averages the interval that starts at its label);
2. range-floor singletons: an isolated value equal to range_lo or 0.00 whose nearest logged neighbours (dropouts
   skipped) differ by > 20 sigma (> 10 deadbands on an exact command tag);
3. outliers: |y - centred 5-row median| > 8 sigma, iterated once after sigma is re-estimated;
4. frozen runs of exactly repeated values of L_MEAS rows or more on a measured tag: masked for that tag, and for
   every tag when the tag is a driver (LT, TT, AT): values are never interpolated across the run for the fit; the
   first value of a run is kept (it was stored while the reading was live), unless the run starts where another ends;
5. command tags: a drive frequency command (SC) constant for L_CMD rows or more, over the rows where the drive runs
   on its own command, is a possible frozen run and its rows are masked for every tag (applied by the station model);
   so is a constant SC run of L_MEAS rows or more that ends in a jump of more than two deadbands with no pump starting
   or stopping beside it (``frozen_command_runs``);
   a logged controller output (FC, an observation) is checked against the fitted model after the no-fault fit
   (``frozen_exact_vs_model``);
6. rows with no flow (pump off), backwash and isolated-pocket rows are excluded by the model's row selection.

Noise (stated choice, AVMIN.md section 6): estimated from the data, per tag, as sigma = 1.4826 MAD(D2 y)/sqrt(6)
over unmasked steady rows whose second difference spans no event; relative (D2 y / y) for reading-based kinds;
floored at the print quantum 10^-decimals/sqrt(12). Exact tags: max(10^-decimals, 0.001 x span)/sqrt(12).
"""

from __future__ import annotations

import numpy as np
import pandas as pd

L_MEAS = 10
L_CMD = 60
EVENT_MASK = 2
OUTLIER_Z = 8.0
FLOOR_Z = 20.0
READING_KIND_SET = ("flow", "power", "speed", "uv", "turbidity")
DRIVER_KIND_SET = ("level", "temperature", "turbidity", "uvt")


def runs_of_repeats(y, min_len):
    """(start, end) index pairs (end exclusive) of runs of exactly equal finite values, length >= min_len; the
    first value of a run is genuine, so the masked part starts one row later."""
    y = np.asarray(y, float)
    out = []
    n = y.size
    i = 0
    while i < n:
        if not np.isfinite(y[i]):
            i += 1
            continue
        j = i + 1
        while j < n and (y[j] == y[i] or not np.isfinite(y[j])):
            j += 1
        # a run of equal values (dropouts inside a run do not break it)
        vals = y[i:j]
        cnt = int(np.sum(np.isfinite(vals)))
        if cnt >= min_len:
            out.append((i, j))
        i = j
    return out


def centred_median(y, w=5):
    return pd.Series(y).rolling(w, center=True, min_periods=1).median().to_numpy()


def logged_neighbours(y):
    """For each row, the nearest logged (finite) value before it and after it: dropouts are skipped, so a dropout next
    to a spike does not hide the spike (k13046: an FC-001 under-range spike beside a dropout was kept). NaN where no
    logged value exists on that side."""
    s = pd.Series(np.asarray(y, float))
    return s.shift(1).ffill().to_numpy(), s.shift(-1).bfill().to_numpy()


def sigma_from_d2(y, ok, relative=False, ref=None):
    """Robust sigma of white noise from second differences on rows where ok[k-1], ok[k], ok[k+1]."""
    y = np.asarray(y, float)
    good = ok[:-2] & ok[1:-1] & ok[2:] & np.isfinite(y[:-2]) & np.isfinite(y[1:-1]) & np.isfinite(y[2:])
    d2 = y[:-2] - 2.0 * y[1:-1] + y[2:]
    if relative:
        r = np.abs(ref[1:-1]) if ref is not None else np.abs(y[1:-1])
        good &= r > 0
        d2 = np.where(good, d2 / np.where(r > 0, r, 1.0), 0.0)
    d = d2[good]
    if d.size < 20:
        return np.nan, int(d.size)
    mad = np.median(np.abs(d - np.median(d)))
    return float(1.4826 * mad / np.sqrt(6.0)), int(d.size)


class TagNoise:
    def __init__(self, tag, kind, relative, sigma, floor, n, exact=False):
        self.tag, self.kind, self.relative, self.sigma, self.floor, self.n, self.exact = (
            tag, kind, relative, sigma, floor, n, exact)

    def sigma_rows(self, ref):
        """Per-row sigma (absolute) given a reference level (the smoothed observation) for relative kinds."""
        if self.relative:
            return np.maximum(self.sigma * np.abs(ref), self.floor)
        return np.full(np.shape(ref), max(self.sigma, self.floor))

    def as_dict(self, stated=None):
        d = dict(kind=self.kind, relative=self.relative, sigma=self.sigma, floor=self.floor, n=self.n,
                 exact=self.exact)
        if stated is not None:
            d["sigma_over_stated"] = stated
        return d


def build_masks(hist, instruments, event_rows, steady_rows, exact_cmd_tags=()):
    """Masks and noise per tag. ``event_rows``: row indices of operating events; ``steady_rows``: rows where the
    plant runs (pump on, in service). Returns (valid (N, n_tags) bool, noise {tag: TagNoise}, counts, all_rows_bad,
    driver_bad {driver tag: rows of its frozen runs}); the model masks a driver's frozen rows on every observation
    of the block that uses that driver."""
    N = hist.t.size
    tags = hist.tags
    ins = {i.tag: i for i in instruments}
    Y = hist.values
    valid = np.isfinite(Y)
    counts = {"dropouts": {t: int(np.sum(~valid[:, j])) for j, t in enumerate(tags)}, "event_rows": 0,
              "frozen": {}, "frozen_driver_rows": 0, "frozen_cmd_rows": 0, "outliers": {}, "floor": {},
              "fold_rows": int(hist.fold_rows.sum())}
    ev = np.zeros(N, bool)
    for k in event_rows:
        ev[max(0, k - EVENT_MASK): min(N, k + EVENT_MASK + 1)] = True
    counts["event_rows"] = int(ev.sum())
    all_bad = ev.copy() | hist.fold_rows
    driver_bad = {}
    tag_bad = np.zeros_like(valid)
    for j, t in enumerate(tags):
        i = ins[t]
        y = Y[:, j]
        if i.acc_basis == "exact":
            # 4-20 mA under-range singletons on a command tag: a value at range_lo (or 0) whose neighbours both
            # differ from it by more than ten deadbands
            db = 0.001 * i.span
            prev, nxt = logged_neighbours(y)
            far = (np.abs(y - prev) > 10 * db) & (np.abs(y - nxt) > 10 * db)
            fl = valid[:, j] & ((y == i.lo) | (y == 0.0)) & np.nan_to_num(far, nan=False).astype(bool)
            tag_bad[:, j] |= fl
            counts["floor"][t] = int(fl.sum())
            # frozen drive-frequency commands are judged by the model, over the rows where that drive follows its own
            # command (StationWorld): a VFD beside a running DOL pump holds 50 Hz legitimately
            continue
        # outside the transmitter's 4-20 mA range: saturated readings (a transmitter clips beyond its range; the
        # range is documented, the clip level is not), masked for that tag
        over = valid[:, j] & ((y > i.hi) | (y < i.lo))
        tag_bad[:, j] |= over
        counts.setdefault("over_range", {})[t] = int(over.sum())
        runs = runs_of_repeats(y, L_MEAS)
        counts["frozen"][t] = len(runs)
        prev_end = None
        for a, b in runs:
            # a run's first value is genuine when the reading was live just before it; a run that starts where another
            # ends has no live row before it (overlapping frozen runs: k13043's PT-212 began a second run at a value
            # held from earlier) and its masked neighbours hide it from the outlier rule, so it goes too
            s = a if a == prev_end else a + 1
            prev_end = b
            if i.kind in DRIVER_KIND_SET:
                driver_bad.setdefault(t, np.zeros(N, bool))[s:b] = True
                counts["frozen_driver_rows"] += b - s
            tag_bad[s:b, j] = True
    steady = np.zeros(N, bool)
    steady[steady_rows] = True
    noise = {}
    for _ in range(2):
        for j, t in enumerate(tags):
            i = ins[t]
            y = Y[:, j]
            ok = valid[:, j] & ~tag_bad[:, j] & ~all_bad
            if i.kind not in DRIVER_KIND_SET:
                ok &= steady
            q = 10.0 ** (-i.decimals) / np.sqrt(12.0)
            if i.acc_basis == "exact":
                s = max(10.0 ** (-i.decimals), 0.001 * i.span) / np.sqrt(12.0)
                noise[t] = TagNoise(t, i.kind, False, s, s, 0, exact=True)
                continue
            rel = i.kind in READING_KIND_SET
            med = centred_median(np.where(ok, y, np.nan))
            s, n = sigma_from_d2(y, ok, relative=rel, ref=med)
            if not np.isfinite(s):
                s, n = sigma_from_d2(y, valid[:, j] & ~tag_bad[:, j] & ~all_bad, relative=rel, ref=med)
            noise[t] = TagNoise(t, i.kind, rel, s if np.isfinite(s) else np.nan, q, n)
            # outliers and range-floor singletons against the current sigma
            sig = noise[t].sigma_rows(med) if np.isfinite(s) else None
            if sig is None:
                continue
            dev = np.abs(y - med)
            out = ok & (dev > OUTLIER_Z * sig)
            fl = np.zeros(N, bool)
            lo_hit = valid[:, j] & ((y == i.lo) | (y == 0.0))
            if np.any(lo_hit):
                prev, nxt = logged_neighbours(y)
                far = (np.abs(y - prev) > FLOOR_Z * sig) & (np.abs(y - nxt) > FLOOR_Z * sig)
                fl = lo_hit & np.nan_to_num(far, nan=False).astype(bool)
            tag_bad[:, j] |= out | fl
            counts["outliers"][t] = int(out.sum())
            counts["floor"][t] = int(fl.sum())
    for j, t in enumerate(tags):
        i = ins[t]
        valid[:, j] &= ~tag_bad[:, j]
    return valid, noise, counts, all_bad, driver_bad


def frozen_command_runs(y, ok, deadband, steps, min_len=L_MEAS, event_mask=EVENT_MASK):
    """Rows of a logged drive-frequency command (an SC tag, a model input) held by a frozen export run.

    plant.md (Historian export): the historian stores a value when it moves by more than 0.1 % of the instrument span
    (``deadband``), so a command that moves is stored as it moves, about one deadband at a time. The documents name
    one cause of a step in a drive command: a pump starting or stopping beside the drive (plant.md, Controls and
    operation: parallel pumps run at one speed; ``steps``: rows where a pump's state changes, from events.csv). An
    operator's drive-command change would be an event, and the parser rejects such events (R0) in this build.
    Assumption (labelled): no other step occurs. task.md: frozen runs are data-quality artefacts. So a run of
    ``min_len`` or more identical stored values (over the logged rows ``ok``) whose next stored value differs by more
    than two deadbands (the step threshold of ``model.world.reconstruct_command``), with no pump step within
    ``event_mask`` rows of that change, is read as an export that stopped storing while the command moved (k13019,
    k13043, k13048: the shaft speed ST-410 moves inside such runs). Returned: the run's rows after its first, genuine,
    value, up to the row before the change; the drive frequency there is unknown. A run that reaches the record end is
    not judged (the L_CMD rule still applies to it)."""
    y = np.where(ok, np.asarray(y, float), np.nan)
    n = y.size
    bad = np.zeros(n, bool)
    st = np.flatnonzero(steps)
    for a, z in runs_of_repeats(y, min_len):
        if z >= n or abs(y[z] - y[a]) <= 2.0 * deadband:
            continue
        if st.size and np.any(np.abs(st - z) <= event_mask):
            continue
        bad[a + 1:z] = True
    return bad


def frozen_exact_vs_model(y, yhat, rows_ok, deadband, min_len=L_MEAS, offset_db=5.0):
    """Rows of an exact observation tag (a logged command) in a constant run (min_len rows or more) that the fitted
    model contradicts: either the model moves by more than two deadbands within the run (the historian would have
    stored a change), or the run's mean residual departs from the tag's median residual outside such runs by more
    than offset_db deadbands (an export frozen at an earlier value). Such a run is an export artefact."""
    bad = np.zeros(y.size, bool)
    runs = runs_of_repeats(np.where(rows_ok, y, np.nan), min_len)
    in_run = np.zeros(y.size, bool)
    for a, b in runs:
        in_run[a:b] = True
    res = y - yhat
    ok = rows_ok & np.isfinite(res)
    ref = np.median(res[ok & ~in_run]) if np.any(ok & ~in_run) else 0.0
    for a, b in runs:
        seg = yhat[a:b]
        fin = np.isfinite(seg)
        if not fin.any():
            continue
        moves = np.max(seg[fin]) - np.min(seg[fin]) > 2.0 * deadband
        rr = res[a:b][fin & ok[a:b]]
        off = rr.size and abs(float(np.mean(rr)) - ref) > offset_db * deadband
        if moves or off:
            bad[a + 1:b] = True
    return bad
