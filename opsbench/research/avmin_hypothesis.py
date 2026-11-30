"""E4b: AV-min's competing worlds as the labeller's --stage1-also labels (H3B-WORKPLAN E4b; labeller_reported.py).

A small, pure function, hashed apart: research/labeller_reported.py pins this file's SHA-256 and records it in every
E4 run record. Standard library only; it reads one decision.json (schema avmin-decision/1, AVMIN.md 10.6) as a dict
and imports nothing of AV-min or of the labeller.

**Which worlds** (``extract``). From the primary reading (``primary.reading``, documented/ticket on an H3b record):
1. its best world, when a reason of the R2 family (R2, R2a, R2b, R2m) is among ``reasons``: the world whose answer
   R2 grades against the gold;
2. the margin record's competitor (``margin.competitor``, OD2 (c)'s nearest other class), whenever the record has
   one: the world behind an R3, and on an ACCEPT the nearest other class.
Nothing else is read: not the gold, not a grade, not a magnitude. A world that occurs twice is given once.

**The label of a world** (``label_of``), in the labeller's grammar (labeller.py resolve_forced: '<fault>[@<host>]
[:sub]', terms joined by '+', labels by ';'). The world's id (``world_id``: the hypothesis's fault ids joined by '+',
an optional ``[constraint]``, an optional ``+uv_lamp_degraded[<uv>]``) gives the faults and hosts; its answer class
(``cls``: the counted fault names) gives each fault's side: counted when its name is in the class, ``:sub``
otherwise. A counted name of the class that is no fitted fault (a low suction level read from the logged level) is
added as a counted term. The labeller's targetless faults take no host. A world is skipped, with the reason, when it
has no fault, a sensor fault (the labeller forces no sensor hypothesis), one fault name twice (its side cannot be
read from the class) or an id this grammar does not parse.
"""

from __future__ import annotations

import re

SCHEMA = "avmin-decision/1"
R2_RULES = ("R2", "R2a", "R2b", "R2m")
SENSOR = ("pressure_sensor_fault", "flow_sensor_fault")
UV = "uv_lamp_degraded"
# the frozen labeller's TARGETLESS (labeller.py of package d014493748e7; tests check the two agree)
TARGETLESS = ("throttled_valve", "pipe_scaling", "leak", "low_suction_level", "uv_lamp_degraded")
UV_RE = re.compile(r"^(?:(?P<hyd>.+)\+)?uv_lamp_degraded\[(?P<uv>[a-z]+)\]$")
CON_RE = re.compile(r"^(?P<hyp>[^\[\]]+)(?:\[(?P<con>[^\[\]]*)\])?$")
FAULT_RE = re.compile(r"^(?P<name>[a-z_]+)(?:@(?P<host>[^:@+\[\]]+))?(?::(?P<form>offset|drift)@(?P<onset>[0-9.]+))?$")


def parse_world_id(wid) -> tuple:
    """(faults [(name, host or None, sensor)], uv or None) of an AV-min world id; ValueError if it does not parse."""
    s = str(wid)
    uv = None
    m = UV_RE.match(s)
    if m:
        uv, s = m.group("uv"), m.group("hyd") or "none"
    m = CON_RE.match(s)
    if not m:
        raise ValueError(f"world id {wid!r} does not parse")
    hyp = m.group("hyp")
    faults = []
    if hyp != "none":
        for fid in hyp.split("+"):
            f = FAULT_RE.match(fid)
            if not f:
                raise ValueError(f"fault id {fid!r} of world {wid!r} does not parse")
            name = f.group("name")
            faults.append((name, f.group("host"), name in SENSOR or f.group("form") is not None))
    return faults, uv


def label_of(wid, cls) -> tuple:
    """(label or None, why it is None) of one world, from its id and its answer class."""
    try:
        faults, uv = parse_world_id(wid)
    except ValueError as e:
        return None, str(e)
    if any(sensor for _, _, sensor in faults):
        return None, "a sensor fault: the labeller forces no sensor hypothesis"
    names = [n for n, _, _ in faults] + ([UV] if uv is not None else [])
    if len(set(names)) != len(names):
        return None, "a fault name twice: its side cannot be read from the class"
    counted = {str(c) for c in (cls or []) if c != "no_fault"}
    terms = []
    for name, host, _ in faults + ([(UV, None, False)] if uv is not None else []):
        t = name if (name in TARGETLESS or not host) else f"{name}@{host}"
        terms.append(t if name in counted else t + ":sub")
    terms += sorted(n for n in counted - set(names))
    if not terms:
        return None, "no fault: nothing to force"
    return "+".join(sorted(terms)), ""


def extract(rec) -> dict:
    """The worlds of a decision.json record (a dict) that the labeller gets via --stage1-also, their labels, and the
    worlds skipped. ``labels`` is None when there is nothing to force. ValueError when the record is not an H3b
    AV-min decision (its schema, or no primary reading with a best world)."""
    if not isinstance(rec, dict) or rec.get("schema") != SCHEMA:
        raise ValueError(f"not an AV-min decision record ({SCHEMA})")
    key = (rec.get("primary") or {}).get("reading")
    reading = (rec.get("readings") or {}).get(key) if key else None
    best = (reading or {}).get("best")
    if not isinstance(best, dict) or "id" not in best:
        raise ValueError("the record names no primary reading with a best world (an H3b record has one)")
    rules = [r.get("rule") for r in rec.get("reasons") or [] if isinstance(r, dict)]
    cands = []
    if any(r in R2_RULES for r in rules):
        cands.append(("R2 best world", best["id"], best.get("cls")))
    comp = (rec.get("margin") or {}).get("competitor")
    if isinstance(comp, dict) and comp.get("id") is not None:
        cands.append(("margin competitor", comp["id"], comp.get("cls")))
    worlds, skipped, labels = [], [], []
    for role, wid, cls in cands:
        lab, why = label_of(wid, cls)
        if lab is None:
            skipped.append(dict(role=role, id=wid, cls=cls, why=why))
            continue
        worlds.append(dict(role=role, id=wid, cls=cls, label=lab))
        if lab not in labels:
            labels.append(lab)
    return dict(schema=SCHEMA, reading=key, rules=rules, worlds=worlds, skipped=skipped,
                labels=";".join(labels) if labels else None)
