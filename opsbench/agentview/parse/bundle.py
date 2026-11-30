"""One bundle folder read the way an agent reads it: task.md, plant.md, tables/*.csv, events.csv, data/historian.csv.

Never opened: task.json (it names the slot and the generator) and anything outside the folder. plant.inp is read
only by the leak check (``agentview.model.leakcheck``).
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from ..errors import NotRepresentable
from .files import BundleFiles
from .historian import Event, Historian, parse_events, parse_historian
from .plantdoc import PlantDoc, parse_plantdoc
from .tables import (
    KNOWN_TABLES,
    Curve,
    FilterRow,
    Instrument,
    PipeRow,
    PumpSetRow,
    parse_curve,
    parse_filters,
    parse_instruments,
    parse_pipes,
    parse_pump_sets,
    parse_uv,
    parse_valve_kv,
)
from .ticket import Ticket, parse_ticket


@dataclass
class Bundle:
    folder: str
    files: BundleFiles
    ticket: Ticket
    doc: PlantDoc
    pipes: list
    pump_sets: list
    curves: dict
    filters: list
    uv: dict | None
    valve_kv: tuple
    instruments: list
    events: list
    hist: Historian
    checks: dict = field(default_factory=dict)

    @property
    def archetype(self) -> str:
        return self.doc.archetype

    def instrument(self, tag) -> Instrument:
        for i in self.instruments:
            if i.tag == tag:
                return i
        raise KeyError(tag)

    def pipe(self, name) -> PipeRow:
        for p in self.pipes:
            if p.name == name:
                return p
        raise NotRepresentable(f"pipe {name!r} not in tables/pipes.csv")


def read_ticket(folder: str) -> tuple:
    files = BundleFiles(folder)
    return files, parse_ticket(files.read_text("task.md"))


def read_bundle(folder: str, files: BundleFiles | None = None, ticket: Ticket | None = None) -> Bundle:
    if files is None:
        files, ticket = read_ticket(folder)
    doc = parse_plantdoc(files.read_text("plant.md"))
    names = files.list_tables()
    curves = {}
    for f in names:
        base = f[:-4]
        if base in KNOWN_TABLES:
            continue
        if base.startswith("pump_curve_"):
            curves[base[len("pump_curve_"):]] = parse_curve(files.read_csv(f"tables/{f}", keep_default_na=False,
                                                                           dtype=str), base)
        else:
            raise NotRepresentable(f"unknown table tables/{f}")
    def csv(name):
        return files.read_csv(f"tables/{name}.csv", keep_default_na=False, dtype=str)

    pipes = parse_pipes(csv("pipes"))
    sets = parse_pump_sets(csv("pump_sets"))
    instruments = parse_instruments(csv("instruments"))
    kv = parse_valve_kv(csv("valve_kv"))
    filters = parse_filters(csv("filters")) if "filters.csv" in names else []
    uv = parse_uv(csv("uv_reactor")) if "uv_reactor.csv" in names else None
    if doc.archetype == "train" and (len(filters) != 1 or uv is None):
        raise NotRepresentable("a treatment train needs one filter and a UV reactor table")
    if doc.archetype == "station" and (filters or uv is not None):
        raise NotRepresentable("a pumping station with filter or UV tables")
    # the record's length (task.md, "the attached N days of historian data") places a record that starts or ends
    # inside a repeated autumn hour
    hist = parse_historian(files.read_csv("data/historian.csv", dtype={"timestamp": str, "tag": str,
                                                                       "quality": str}), doc.tz,
                           minutes=int(round(ticket.days * 1440)))
    if hist.fold_rows.any():
        # plant.md does not say which pass of a repeated autumn hour a reading belongs to: declare AV-min's reading
        doc.assumptions.append(f"repeated autumn hour: each repeated local label is assigned to a pass per tag by "
                               f"continuity of the values (parse/historian.py); a step that starts and ends inside "
                               f"one pass (a pump stop, a drive or valve step) is not placed by that rule and may sit "
                               f"in the other pass; the {int(hist.fold_rows.sum())} grid minutes such readings could "
                               f"fall on are masked from the likelihood but still drive the model")
    events = parse_events(files.read_csv("events.csv", keep_default_na=False, dtype=str), doc.tz, hist.t0_utc)
    b = Bundle(folder=folder, files=files, ticket=ticket, doc=doc, pipes=pipes, pump_sets=sets, curves=curves,
               filters=filters, uv=uv, valve_kv=kv, instruments=instruments, events=events, hist=hist)
    _cross_checks(b)
    return b


def _sig3(x):
    if x == 0:
        return 0.0
    return float(f"{x:.3g}")


def _cross_checks(b: Bundle):
    from opsim.hydraulics import Valve

    doc = b.doc
    # pump sets: plant.md text against pump_sets.csv
    units = [s.unit for s in b.pump_sets]
    if sorted(units) != sorted(doc.starter):
        raise NotRepresentable(f"pump sets in plant.md {sorted(doc.starter)} and pump_sets.csv {units} differ")
    for s in b.pump_sets:
        if s.drive != doc.starter[s.unit]:
            raise NotRepresentable(f"{s.unit}: starter in plant.md and pump_sets.csv differ")
        if abs(s.strainer_k - doc.strainer_k[s.unit]) > 1e-9 or abs(s.check_k - doc.check_k[s.unit]) > 1e-9:
            raise NotRepresentable(f"{s.unit}: strainer/check K differ between plant.md and pump_sets.csv")
        if abs(round(s.z_eye, 2) - doc.eye[s.unit]) > 1e-9:
            raise NotRepresentable(f"{s.unit}: eye elevation differs")
        if s.unit not in b.curves:
            raise NotRepresentable(f"{s.unit}: no catalogue curve table")
        if abs(s.sync_rpm - 120.0 * doc.motor_f_nom[s.unit] / s.poles) > 1e-6:
            raise NotRepresentable(f"{s.unit}: synchronous speed inconsistent")
    # valve: the analytic equal-percentage law against the manufacturer's table (3 significant figures)
    v = Valve(kv_max=doc.valve.kv_max, rangeability=doc.valve.rangeability)
    travel, kv = b.valve_kv
    law = [_sig3(float(v.kv(x / 100.0))) if x > 0 else 0.0 for x in travel]
    bad = [(x, a, c) for x, a, c in zip(travel, kv, law, strict=True) if abs(a - c) > 1e-9 * max(1.0, abs(c))]
    if bad:
        raise NotRepresentable(f"valve Kv table differs from the analytic law at {bad[:3]}")
    b.checks["kv_table"] = "matches the analytic equal-percentage law (3 significant figures)"
    # instruments against historian tags
    logged = set(b.hist.tags)
    listed = {i.tag for i in b.instruments}
    if logged != listed:
        raise NotRepresentable(f"historian tags {sorted(logged ^ listed)} not matched by instruments.csv")
    b.checks["tags"] = f"{len(listed)} instruments, all logged"
    # record length
    days = b.hist.t[-1] / 86400.0 + 1.0 / 1440.0
    if abs(days - b.ticket.days) > 0.02:
        raise NotRepresentable(f"record of {days:.3f} days, ticket says {b.ticket.days}")
    for e in b.events:
        if abs(e.t / 60.0 - round(e.t / 60.0)) > 1e-6:
            raise NotRepresentable(f"event {e.kind} not on the minute grid")
    if np.any(~np.isfinite(b.hist.t)):
        raise NotRepresentable("historian grid")


__all__ = ["Bundle", "read_bundle", "read_ticket", "Event", "Historian", "Instrument", "PipeRow", "PumpSetRow",
           "Curve", "FilterRow"]
