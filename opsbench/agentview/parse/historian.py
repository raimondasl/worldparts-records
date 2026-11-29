"""data/historian.csv and events.csv: local time to a UTC minute grid.

plant.md states the export: long format (timestamp, tag, value, quality), 1-minute time-weighted averages labelled
with the interval start, "local time (<zone>), including any daylight-saving change". The labels carry a few seconds
of jitter (seen in the data, not documented), so each label is converted to UTC at full resolution first and only
then rounded to the nearest UTC minute. Rounding the local label first is wrong on both change nights: on a
spring-forward night a reading labelled 01:59:55-01:59:59 would round to 02:00, a local time that does not exist; on a
fall-back night a reading labelled hh:59:5x in the first pass would round into the hour after the repeated one.
A label that does not exist in the zone (inside a spring-forward gap) is not representable.

In the repeated autumn hour every label exists twice. plant.md does not say which pass a reading belongs to, and the
labels cannot: the export is in label order (timestamp, then tag), so the two passes interleave in the file, and the
jittered labels of the two passes look alike. AV-min therefore assigns the passes per tag from the values: no two
readings of one tag share a UTC minute, no reading falls outside the record, the tag's readings just before and just
after the repeated hour anchor the two passes, and among the assignments that remain the one whose two passes are the
smoothest series (least sum of squared steps, minimised exactly) is taken (ties: the earlier row in the file is the
first pass). The record's extent comes from the readings outside the repeated hour; when the record starts or ends
inside that hour (records start and end on whole UTC hours, so one can end exactly where the first pass ends, or
start where the second begins), the record's length from task.md ("the attached N days of historian data") fixes
the other end. Continuity places a reading only where the series is continuous across the hour's edges: a step that
starts and ends inside one pass (a pump stop or start, a drive or valve step) reads the same level at both anchors,
so its pass is not determined by the values, and AV-min does not claim to place it. Every grid minute a
repeated-hour reading could fall on is flagged in ``fold_rows`` and masked from the likelihood; the values are still
used as drivers. ``quality`` is ignored ("Good" on every row seen).

events.csv is chronological: an event whose local time is earlier than the previous event's is in the second pass of
a repeated hour (fold 1). An event of the record cannot precede the record's start, so a repeated-hour label whose
first pass lies before the start and whose second pass does not is in the second pass (a record that starts where the
second pass begins); the pre-record "backwash end" is the one event kind logged before the start, and keeps the first
pass. Its event strings form a closed vocabulary; anything else is not representable.
"""

from __future__ import annotations

import datetime as _dt
from dataclasses import dataclass, field
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

from ..errors import NotRepresentable

EVENT_TYPES = {
    "state at record start", "valve command", "setpoint change", "pump stop", "pump start",
    "backwash start (filter out of service)", "backwash end (in service)", "backwash end",
    "UV sleeve and sensor window wiped", "instrument recalibration", "analyser cleaning",
}


@dataclass
class Historian:
    t0_utc: pd.Timestamp
    t: np.ndarray  # s from the record start, minute grid
    tags: list
    values: np.ndarray  # (N, n_tags), NaN where no row
    fold_rows: np.ndarray  # bool (N,): grid minutes a reading of a repeated (ambiguous) local hour could fall on
    duplicates: int = 0
    counts: dict = field(default_factory=dict)

    def col(self, tag):
        return self.values[:, self.tags.index(tag)]


@dataclass
class Event:
    t: float  # s from the record start
    kind: str
    obj: str
    value: str
    unit: str
    note: str


def _to_utc(naive: pd.DatetimeIndex, tz: str):
    """Local labels to UTC at full (second) resolution, before any rounding: the instants of each label's first and
    of its second occurrence. They differ only inside a repeated autumn hour. A label inside a spring-forward gap
    does not exist in ``tz``: not representable."""
    n = len(naive)
    try:
        a = naive.tz_localize(tz, ambiguous=np.ones(n, bool), nonexistent="raise").tz_convert("UTC")
        b = naive.tz_localize(tz, ambiguous=np.zeros(n, bool), nonexistent="raise").tz_convert("UTC")
    except Exception as e:  # nonexistent local time (inside a spring-forward gap)
        raise NotRepresentable(f"local timestamps not representable in {tz}: {e}") from e
    # the earlier instant is the first occurrence, whatever the zone calls daylight time
    return a.where(a <= b, b), a.where(a >= b, b)


def _passes(k0, k1, v, occ, before, after, lo, hi) -> np.ndarray:
    """One tag's readings in one repeated hour, in file order: their first-pass and second-pass grid minutes k0, k1
    and values v; ``occ``: the minutes the tag's unambiguous readings hold; ``before``/``after``: the values of its
    last unambiguous reading before and first after the hour (None at a record edge); ``lo``/``hi``: the record's
    first and last grid minute. Returns True where a reading is taken as the second pass: fewest minutes held twice
    or outside the record, then the smoothest passes, then file order."""
    groups = []
    for m in np.unique(k0):
        g = np.flatnonzero(k0 == m)
        if g.size > 2:
            raise NotRepresentable("a local minute occurs more than twice for one tag")
        groups.append(g)
    # the minute after the first pass is the second pass's first minute; only one reading of the tag may hold it, so
    # the assignment is solved twice, with that minute open to the first pass only and to the second pass only
    shared = sorted(set(k0.tolist()) & set(k1.tolist()))
    if len(shared) > 1:
        raise NotRepresentable("a repeated local hour whose passes overlap by more than one minute")
    occ = set(occ)
    no1 = occ | {int(m) for m in k0 if not lo <= m <= hi}  # minutes a first-pass reading may not take
    no2 = occ | {int(m) for m in k1 if not lo <= m <= hi}
    runs = [(no1, no2 | set(shared)), (no1 | set(shared), no2)] if shared else [(no1, no2)]
    best = None
    for n1, n2 in runs:
        cost, fold = _viterbi(groups, k0, k1, v, n1, n2, before, after)
        if best is None or cost < best[0]:
            best = (cost, fold)
    return best[1]


def _viterbi(groups, k0, k1, v, no1, no2, before, after):
    """The exact best assignment of each minute group's readings to the two passes (``no1``/``no2``: minutes a
    first-/second-pass reading may not take). Cost: (barred minutes taken, sum of squared steps along each pass, from
    ``before`` into the first and from the last reading into ``after``); ties: the earliest groups keep file order
    (the earlier row is the first pass). A group of one reading leaves the other pass's last value as it was, so the
    state is the pair (last first-pass reading, last second-pass reading), not the group's option alone."""
    anchor = -1  # stands for ``before`` as the first pass's last value

    def val(i):
        return before if i == anchor else v[i]

    # state (last first-pass reading, last second-pass reading) -> (barred, steps, options taken so far)
    states = {(anchor if before is not None else None, None): (0, 0.0, ())}
    opts_all = []
    for g in groups:
        opts = [(g[0], None), (None, g[0])] if g.size == 1 else [(g[0], g[1]), (g[1], g[0])]
        opts_all.append(opts)
        new = {}
        for (i1, i2), (c, s, ch) in states.items():
            for o, (a, b) in enumerate(opts):
                c2, s2 = c, s
                if a is not None:
                    c2 += int(k0[a]) in no1
                    if i1 is not None:
                        s2 += (v[a] - val(i1)) ** 2
                if b is not None:
                    c2 += int(k1[b]) in no2
                    if i2 is not None:
                        s2 += (v[b] - val(i2)) ** 2
                key = (i1 if a is None else a, i2 if b is None else b)
                cand = (c2, s2, ch + (o,))
                if key not in new or cand < new[key]:
                    new[key] = cand
        states = new
    best = None
    for (i1, i2), (c, s, ch) in states.items():
        last = i2 if i2 is not None else i1
        if after is not None and last is not None:
            s = s + (after - val(last)) ** 2
        if best is None or (c, s, ch) < best:
            best = (c, s, ch)
    fold = np.zeros(k0.size, bool)
    for opts, o in zip(opts_all, best[2], strict=True):
        if opts[o][1] is not None:
            fold[opts[o][1]] = True
    return (best[0], best[1]), fold


def _second_pass(tag, v, k0, k1, amb, day, lo, hi) -> np.ndarray:
    """Which readings of a repeated autumn hour are taken as its second pass (bool per row; module docstring),
    per tag and per local day (a day has at most one repeated hour)."""
    fold = np.zeros(len(v), bool)
    rows = np.flatnonzero(amb)
    keys = pd.DataFrame({"tag": tag[rows], "day": day[rows]})
    for (t, _), pos in keys.groupby(["tag", "day"], sort=True).indices.items():
        r = rows[np.sort(pos)]  # file order
        fixed = np.flatnonzero((tag == t) & ~amb)  # the tag's unambiguous readings (k0 == k1 there)
        pre = fixed[k0[fixed] <= k0[r].min()]
        post = fixed[k0[fixed] >= k1[r].max()]
        before = float(v[pre[np.argmax(k0[pre])]]) if pre.size else None  # argmax/argmin: first in file on a tie
        after = float(v[post[np.argmin(k0[post])]]) if post.size else None
        fold[r] = _passes(k0[r], k1[r], v[r], k0[fixed].tolist(), before, after, lo, hi)
    return fold


def _record_extent(k0, k1, amb, minutes):
    """The record's first and last grid minute (the origin of k0/k1). Unambiguous readings on both sides of the
    repeated span fix both ends. A record that starts or ends inside the span has readings on one side only; they fix
    that end, and the record's length (``minutes``, from task.md) the other. Without the length it is not
    representable."""
    fixed = k0[~amb]
    if fixed.size == 0:
        raise NotRepresentable("no historian reading outside a repeated local hour")
    first, last = int(fixed.min()), int(fixed.max())
    pre, post = first < int(k0[amb].min()), last > int(k1[amb].max())
    if pre and post:
        return first, last
    if minutes is None:
        raise NotRepresentable("the record starts or ends inside a repeated local hour and its length is not given")
    if pre:
        return first, first + int(minutes) - 1
    if post:
        return last - int(minutes) + 1, last
    raise NotRepresentable("the record lies inside a repeated local hour")


def parse_historian(df: pd.DataFrame, tz: str, minutes: int | None = None) -> Historian:
    """``minutes``: the record's length in minutes (task.md); needed only when the record starts or ends inside a
    repeated local hour."""
    if list(df.columns) != ["timestamp", "tag", "value", "quality"]:
        raise NotRepresentable(f"historian columns {list(df.columns)}")
    ts = pd.DatetimeIndex(pd.to_datetime(df["timestamp"], format="%Y-%m-%d %H:%M:%S"))
    first, second = _to_utc(ts, tz)  # convert first ...
    m0, m1 = first.round("min"), second.round("min")  # ... then round, in UTC
    amb = np.asarray(first != second)
    v = pd.to_numeric(df["value"], errors="coerce").to_numpy(float)
    if np.any(~np.isfinite(v)):
        raise NotRepresentable("non-numeric historian values")
    fold = np.zeros(len(df), bool)
    if amb.any():
        ref = m0.min()
        k0 = np.asarray((m0 - ref) // pd.Timedelta(minutes=1), dtype=np.int64)
        k1 = np.asarray((m1 - ref) // pd.Timedelta(minutes=1), dtype=np.int64)
        lo, hi = _record_extent(k0, k1, amb, minutes)
        fold = _second_pass(df["tag"].to_numpy(), v, k0, k1, amb, np.asarray(ts.normalize()), lo, hi)
    utc = m0.where(~fold, m1)
    t0 = utc.min()
    k = ((utc - t0).total_seconds().to_numpy() / 60.0).round().astype(int)
    tags = sorted(df["tag"].unique().tolist())
    tag_i = {t: i for i, t in enumerate(tags)}
    N = int(k.max()) + 1
    vals = np.full((N, len(tags)), np.nan)
    ti = df["tag"].map(tag_i).to_numpy()
    flat = k * len(tags) + ti
    _, first_row = np.unique(flat, return_index=True)
    dup = len(flat) - first_row.size
    vals[k[first_row], ti[first_row]] = v[first_row]
    fold_rows = np.zeros(N, bool)
    if amb.any():
        # every grid minute a repeated-hour reading could belong to, from the earliest first-pass minute to the
        # latest second-pass minute of each repeated hour
        g0 = ((m0 - t0).total_seconds().to_numpy() / 60.0).round().astype(int)
        g1 = ((m1 - t0).total_seconds().to_numpy() / 60.0).round().astype(int)
        day = np.asarray(ts.normalize())
        for d in np.unique(day[amb]):
            sel = amb & (day == d)
            lo, hi = max(int(g0[sel].min()), 0), min(int(g1[sel].max()), N - 1)
            fold_rows[lo: hi + 1] = True
    return Historian(t0_utc=t0, t=np.arange(N) * 60.0, tags=tags, values=vals, fold_rows=fold_rows, duplicates=int(dup),
                     counts={"rows": int(len(df)), "grid": N, "fold_rows": int(fold_rows.sum())})


def parse_events(df: pd.DataFrame, tz: str, t0_utc: pd.Timestamp) -> list:
    if list(df.columns) != ["timestamp", "event", "object", "value", "unit", "note"]:
        raise NotRepresentable(f"events.csv columns {list(df.columns)}")
    z = ZoneInfo(tz)
    out = []
    prev = None
    fold_on = False
    for _, r in df.iterrows():
        kind = str(r["event"]).strip()
        if kind not in EVENT_TYPES:
            raise NotRepresentable(f"event {kind!r} not in AV-min's event vocabulary")
        d = _dt.datetime.strptime(str(r["timestamp"]).strip(), "%Y-%m-%d %H:%M:%S")
        if prev is not None and d < prev:
            fold_on = True
        a = d.replace(tzinfo=z, fold=0).utcoffset()
        b = d.replace(tzinfo=z, fold=1).utcoffset()
        fold = 1 if (a != b and fold_on) else 0
        if a == b:
            fold_on = False
        elif not fold_on and kind != "backwash end":
            # an event of the record cannot precede its start: a record that starts inside the repeated hour starts
            # in its second pass, and so do the hour's events up to the first unambiguous one
            u0 = pd.Timestamp(d.replace(tzinfo=z, fold=0).astimezone(_dt.UTC))
            u1 = pd.Timestamp(d.replace(tzinfo=z, fold=1).astimezone(_dt.UTC))
            if u0 < t0_utc <= u1:
                fold, fold_on = 1, True
        aware = d.replace(tzinfo=z, fold=fold)
        back = aware.astimezone(_dt.UTC).astimezone(z)
        if back.replace(tzinfo=None) != d:
            raise NotRepresentable(f"event time {d} does not exist in {tz}")
        t = (pd.Timestamp(aware.astimezone(_dt.UTC)) - t0_utc).total_seconds()
        prev = d

        def s(x):
            return "" if (x is None or (isinstance(x, float) and np.isnan(x))) else str(x).strip()

        out.append(Event(t=float(t), kind=kind, obj=s(r["object"]), value=s(r["value"]), unit=s(r["unit"]),
                         note=s(r["note"])))
    return out


def event_value(e: Event, what: str) -> float:
    try:
        return float(e.value)
    except ValueError as err:
        raise NotRepresentable(f"{what}: event value {e.value!r}") from err


def check_time_grid(t_events, N):
    for t in t_events:
        if abs(t / 60.0 - round(t / 60.0)) > 1e-9:
            raise NotRepresentable(f"event at {t} s is not on the minute grid")


__all__ = ["Historian", "Event", "parse_historian", "parse_events", "event_value", "EVENT_TYPES"]
