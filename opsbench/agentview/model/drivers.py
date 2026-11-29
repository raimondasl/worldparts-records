"""The agent-view operating log: what the plant was told to do (events.csv) and the logged inputs (historian).

Every model input comes from a logged tag or an event: pump on/off and backwash periods, valve commands and
setpoints from events.csv; levels, temperature, turbidity, UVT and drive frequencies from their tags (smoothed by a
centred median of 5 rows for levels; a centred mean of 61 rows for temperature and UVT and of 31 rows for turbidity,
over unmasked rows). An input with no visible source is a
profiled nuisance (a held level, the DOL frequency), never a value from the generator side.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from ..errors import NotRepresentable
from ..parse.historian import event_value

W_LEVEL = 5  # levels: centred median of 5 rows
W_SLOW = 61  # temperature and UVT: centred mean of 61 rows (they vary over days)
W_TURB = 31  # turbidity: centred mean of 31 rows


@dataclass
class OperatingLog:
    N: int
    t: np.ndarray
    units: list
    on: np.ndarray  # (n_units, N)
    in_service: np.ndarray  # (N,)
    u_cmd: np.ndarray | None  # valve travel command fraction (N,)
    q_sp: np.ndarray | None  # flow setpoint m3/s (N,)
    wipes: tuple
    recal: dict  # tag -> tuple of times (s)
    cleanings: dict
    event_rows: list
    backwashes: int
    notes: list = field(default_factory=list)

    def row(self, t):
        return int(round(t / 60.0))


def _series(N, t_rows, values, initial, what):
    out = np.full(N, np.nan if initial is None else initial, float)
    order = np.argsort([r for r, _ in zip(t_rows, values, strict=True)], kind="stable")
    for k in order:
        r, v = t_rows[k], values[k]
        if r < 0:
            continue
        out[r:] = v
    if np.any(~np.isfinite(out)):
        raise NotRepresentable(f"{what}: no value at the record start")
    return out


def build_log(b) -> OperatingLog:
    N = b.hist.t.size
    t = b.hist.t
    doc = b.doc
    units = [s.unit for s in b.pump_sets]
    on = np.zeros((len(units), N), bool)
    svc = np.ones(N, bool)
    ev_rows = set()
    wipes, recal, clean = [], {}, {}
    vcmd_r, vcmd_v, sp_r, sp_v = [], [], [], []
    state_seen = set()
    bw = 0
    pump_ev = {u: [] for u in units}
    for e in b.events:
        r = int(round(e.t / 60.0))
        k = e.kind
        if k == "state at record start":
            if r != 0:
                raise NotRepresentable("'state at record start' not at the record start")
            if e.obj == "V-1 control valve":
                if e.unit != "% travel command":
                    raise NotRepresentable(f"valve state unit {e.unit!r}")
                vcmd_r.append(0)
                vcmd_v.append(event_value(e, "valve state") / 100.0)
            elif e.obj == "flow controller":
                if e.unit != "m³/h setpoint":
                    raise NotRepresentable(f"setpoint unit {e.unit!r}")
                sp_r.append(0)
                sp_v.append(event_value(e, "setpoint") / 3600.0)
            elif e.obj in units:
                if e.value not in ("running", "stopped"):
                    raise NotRepresentable(f"pump state {e.value!r}")
                pump_ev[e.obj].append((0, e.value == "running"))
            else:
                raise NotRepresentable(f"state at record start of {e.obj!r} (e.g. a drive Hz command) not in build 1")
            state_seen.add(e.obj)
            ev_rows.add(0)
        elif k == "valve command":
            if e.obj != "V-1 control valve" or e.unit != "% travel":
                raise NotRepresentable(f"valve command {e.obj} {e.unit}")
            vcmd_r.append(r)
            vcmd_v.append(event_value(e, "valve command") / 100.0)
            ev_rows.add(r)
        elif k == "setpoint change":
            if e.obj != "flow controller" or e.unit != "m³/h":
                raise NotRepresentable(f"setpoint change {e.obj} {e.unit}")
            sp_r.append(r)
            sp_v.append(event_value(e, "setpoint") / 3600.0)
            ev_rows.add(r)
        elif k in ("pump stop", "pump start"):
            if e.obj not in units:
                raise NotRepresentable(f"pump event for {e.obj!r}")
            pump_ev[e.obj].append((r, k == "pump start"))
            ev_rows.add(r)
        elif k == "backwash start (filter out of service)":
            svc[r:] = False
            bw += 1
            ev_rows.add(r)
        elif k == "backwash end (in service)":
            svc[r:] = True
            ev_rows.add(r)
        elif k == "backwash end":
            if e.t >= 0:
                raise NotRepresentable("a plain 'backwash end' inside the record")
        elif k == "UV sleeve and sensor window wiped":
            wipes.append(e.t)
            ev_rows.add(r)
        elif k == "instrument recalibration":
            recal.setdefault(e.obj, []).append(e.t)
        elif k == "analyser cleaning":
            clean.setdefault(e.obj, []).append(e.t)
    if doc.archetype == "train":
        u = units[0]
        st = True  # a train's pump runs unless stopped (no 'state at record start' row for it)
        for _ in sorted(pump_ev[u])[:1]:
            pass
        on[0, :] = st
        for r, v in sorted(pump_ev[u]):
            on[0, r:] = v
    else:
        for i, u in enumerate(units):
            evs = sorted(pump_ev[u])
            if not evs or evs[0][0] != 0:
                raise NotRepresentable(f"{u}: no state at record start")
            for r, v in evs:
                on[i, r:] = v
    u_cmd = _series(N, vcmd_r, vcmd_v, None, "valve command") if vcmd_r else None
    q_sp = _series(N, sp_r, sp_v, None, "flow setpoint") if sp_r else None
    for tag in recal:
        if tag not in b.hist.tags:
            raise NotRepresentable(f"recalibration of an unlogged tag {tag}")
    return OperatingLog(N=N, t=t, units=units, on=on, in_service=svc, u_cmd=u_cmd, q_sp=q_sp,
                        wipes=tuple(sorted(wipes)),
                        recal={k: tuple(sorted(v)) for k, v in recal.items()},
                        cleanings={k: tuple(sorted(v)) for k, v in clean.items()}, event_rows=sorted(ev_rows),
                        backwashes=bw)


def smooth_driver(y, valid, window, all_bad=None):
    """Centred rolling median (window <= 5) or mean over valid rows; gaps (dropouts, masked rows) take the value of
    their neighbours and, where a whole window is missing (a frozen run on a driver), a linear fill used only as
    simulation input (those rows are excluded from the chi2 of the block that uses the driver)."""
    s = pd.Series(np.where(valid, y, np.nan))
    roll = s.rolling(window, center=True, min_periods=1)
    m = roll.median() if window <= 5 else roll.mean()
    if m.isna().any():
        m = m.interpolate(limit_direction="both")
    return m.to_numpy(float)
