"""plant.md: the plant documentation as an agent reads it.

Parsed: the archetype (from the title, cross-checked with the table set), elevations, held levels, the pump-set
text (catalogue density, acceptance grade, motor frequency, starter or drive, strainer and check-valve K, checked
against tables/pump_sets.csv), the control valve, the controls and reference operating point, and the historian
section (interval and time zone). Sentences of the Controls section must each be one AV-min knows; anything else
is not representable (fail closed).
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from ..errors import NotRepresentable, OutOfScope
from .files import md_sections, norm_ws

F = r"(-?[\d.]+)"


@dataclass
class ValveDoc:
    rangeability: float
    kv_max: float
    dn: float
    deadband: float
    x_nom: float
    where: str


@dataclass
class PlantDoc:
    archetype: str
    tz: str
    avg_min: int
    site_elevation: float
    z_min_op: float
    z_leak: float
    valve: ValveDoc
    cat_rho: dict  # unit -> catalogue density
    motor_f_nom: dict  # unit -> Hz
    starter: dict  # unit -> 'DOL' | 'VFD'
    strainer_k: dict
    check_k: dict
    eye: dict
    # train
    control: str = ""  # fixed | valve_flow | vfd_flow
    dol_text: str = ""  # the motor sentence variant (D1 printed 'runs at a fixed frequency command')
    meter: str = ""  # FT-001 'up' or 'down' of the intermediate chamber
    fc_logged_text: bool = False
    # station
    z_eye_common: float | None = None
    z_header: float | None = None
    z_range: tuple | None = None
    z_res_nom: float | None = None
    held: dict = field(default_factory=dict)  # 'src' / 'res' -> level (m)
    duty: tuple = ()
    parallel_one_speed: bool = False
    # reference operating point
    ref: dict = field(default_factory=dict)
    assumptions: list = field(default_factory=list)


def _f(pat, text, what):
    m = re.search(pat, text)
    if not m:
        raise NotRepresentable(f"plant.md: {what} not found")
    return m


def _pump_sections(sec):
    out = {}
    for k, body in sec.items():
        m = re.fullmatch(r"Pump set (\S+)", k)
        if m:
            out[m.group(1)] = norm_ws(body)
    if not out:
        raise NotRepresentable("plant.md: no pump set section")
    return out


def parse_plantdoc(md: str) -> PlantDoc:
    sec = md_sections(md)
    title = next((k for k in sec if k.startswith("#title:")), "")
    arch = {"#title:Plant documentation: treatment train": "train",
            "#title:Plant documentation: raw-water pumping station": "station",
            "#title:Plant documentation: pressure filtration stage": "filtration"}.get(title)
    if arch is None:
        raise NotRepresentable(f"plant.md title {title!r}")
    if arch == "filtration":
        raise OutOfScope("F3 filtration plants are out of scope in build 1")
    hist = norm_ws(sec.get("Historian export", ""))
    m = _f(r"time-weighted averages over (\d+)-minute intervals, labelled with the interval start", hist, "interval")
    avg = int(m.group(1))
    if avg != 1:
        raise NotRepresentable(f"historian interval {avg} min (build 1 reads 1-minute exports)")
    tz = _f(r"Timestamps are local time \(([A-Za-z_/]+)\), including any daylight-saving change", hist,
            "time zone").group(1)
    if "exception deadband" not in hist or "0.1 % of the instrument span" not in hist:
        raise NotRepresentable("historian deadband sentence")
    lay = norm_ws(sec.get("Layout", ""))
    pumps = _pump_sections(sec)
    cat_rho, f_nom, starter, sk, ck, eye = {}, {}, {}, {}, {}, {}
    for u, body in pumps.items():
        cat_rho[u] = float(_f(r"catalogue density ([\d.]+) kg/m³", body, f"{u} catalogue density").group(1))
        if "Acceptance: ISO 9906:2012 grade 2B at the catalogue best-efficiency point." not in body:
            raise NotRepresentable(f"{u}: acceptance grade text")
        if "No works-test certificate is on file." not in body:
            raise NotRepresentable(f"{u}: a works-test certificate (not in build 1)")
        f_nom[u] = float(_f(r"poles, ([\d.]+) Hz; synchronous speed", body, f"{u} motor frequency").group(1))
        if "- Starter: direct on line (no drive); the power meter measures the motor input." in body:
            starter[u] = "DOL"
        elif re.search(r"- Drive: variable-frequency drive; efficiency at 25/50/75/100 % motor load .* The power meter "
                       r"measures the drive input\.", body):
            starter[u] = "VFD"
        else:
            raise NotRepresentable(f"{u}: starter / drive text")
        m = _f(r"Suction strainer: loss coefficient K = ([\d.]+) \(referred to the suction pipe velocity\)\. "
               r"Check valve "
               r"on the discharge: K = ([\d.]+) open \(discharge pipe velocity\); it closes on reverse flow\.", body,
               f"{u} strainer/check valve")
        sk[u], ck[u] = float(m.group(1)), float(m.group(2))
        eye[u] = float(_f(r"Impeller eye elevation: " + F + " m\\.", body, f"{u} eye").group(1))
    vsec = norm_ws(sec.get("Control valve V-1", ""))
    m = _f(r"Globe control valve, equal-percentage trim, rangeability R = ([\d.]+), Kvs = ([\d.]+) m³/h, DN (\d+); "
           r"installed (.*?)\.", vsec, "valve")
    R, kvs, dn, where = float(m.group(1)), float(m.group(2)), int(m.group(3)) / 1000.0, m.group(4)
    db = float(_f(r"Positioner deadband \+-([\d.]+) % of travel; a command of 1 % or less closes the valve tight\.",
                  vsec, "positioner").group(1)) / 100.0
    x_nom = float(_f(r"Nominal position: ([\d.]+) % travel\.", vsec, "nominal position").group(1)) / 100.0
    valve = ValveDoc(rangeability=R, kv_max=kvs, dn=dn, deadband=db, x_nom=x_nom, where=where)
    site = float(_f(r"[Ss]ite elevation " + F + " m above sea level", lay, "site elevation").group(1))
    ctl = sec.get("Controls and operation", "")
    lines = [norm_ws(x[2:]) for x in ctl.splitlines() if x.startswith("- ")]
    doc = PlantDoc(archetype=arch, tz=tz, avg_min=avg, site_elevation=site, z_min_op=0.0, z_leak=0.0, valve=valve,
                   cat_rho=cat_rho, motor_f_nom=f_nom, starter=starter, strainer_k=sk, check_k=ck, eye=eye)
    if arch == "train":
        _train(doc, lay, lines, sec)
    else:
        _station(doc, lay, lines, sec)
    return doc


def _train(doc, lay, lines, sec):
    m = _f(r"Source tank: floor at the datum 0\.00 m; minimum operating level " + F + " m\\.", lay, "source tank")
    doc.z_min_op = float(m.group(1))
    doc.z_leak = float(_f(r"Intermediate chamber elevation " + F + " m;", lay, "intermediate chamber").group(1))
    if len(doc.starter) != 1:
        raise NotRepresentable("a train with more than one pump set")
    u = next(iter(doc.starter))
    known = 0
    for s in lines:
        if s.startswith("The pump ") and s.endswith(" and the valve holds its commanded position."):
            doc.control = "fixed"
            doc.dol_text = s[len("The pump "):-len(" and the valve holds its commanded position.")]
            known += 1
        elif s.startswith("A flow controller holds the flow measured by FT-001 at its setpoint by moving valve V-1"):
            doc.control = "valve_flow"
            doc.fc_logged_text = "logged as FC-001" in s
            mm = re.search(r"; the pump (.*)\.$", s)
            if not mm:
                raise NotRepresentable(f"controls: {s!r}")
            doc.dol_text = mm.group(1)
            known += 1
        elif s.startswith("A flow controller holds the flow measured by FT-001 at its setpoint through the "
                          "pump's drive"):
            raise NotRepresentable("vfd_flow train (not verified from files in build 1)")
        elif re.fullmatch(r"Flowmeter FT-001 is (upstream|downstream) of the intermediate chamber\.", s):
            doc.meter = "up" if "upstream" in s else "down"
            known += 1
        elif s.startswith("Reference operating point (the point at which a leak is stated): "):
            doc.ref = _train_ref(s)
            known += 1
        else:
            raise NotRepresentable(f"controls sentence not known to AV-min: {s!r}")
    if known != 3 or not doc.control or not doc.meter:
        raise NotRepresentable("train controls incomplete")
    # the pump's frequency: DOL runs at the grid frequency. D1's bundle printed 'runs at a fixed frequency command'
    # for a DOL pump; the Starter line and pump_sets.csv take precedence (AVMIN.md section 3)
    if doc.starter[u] == "VFD":
        raise NotRepresentable("a train pump on a drive (Hz command events not verified from files in build 1)")
    if doc.dol_text == "runs direct on line at the grid frequency (50 Hz)":
        pass
    elif doc.dol_text == "runs at a fixed frequency command":
        doc.assumptions.append("controls text says 'runs at a fixed frequency command' for a direct-on-line pump; "
                               "read as the grid frequency (Starter line and pump_sets.csv take precedence)")
    else:
        raise NotRepresentable(f"pump frequency text {doc.dol_text!r}")
    ws = norm_ws(sec.get("Water", ""))
    if "Use standard properties of pure water at the logged temperature." not in ws:
        raise NotRepresentable("water section")


def _train_ref(s):
    body = s.split(": ", 1)[1].rstrip(".")
    parts = [p.strip() for p in body.split(", ")]
    ref = {}
    for p in parts:
        if p == "the pump at the grid frequency":
            ref["f"] = "grid"
        elif m := re.fullmatch(r"the flow controller at ([\d.]+) m³/h", p):
            ref["q_sp"] = float(m.group(1)) / 3600.0
        elif m := re.fullmatch(r"valve V-1 at ([\d.]+) % travel", p):
            ref["u_valve"] = float(m.group(1)) / 100.0
        elif m := re.fullmatch(r"source tank at " + F + " m", p):
            ref["z_src"] = float(m.group(1))
        elif m := re.fullmatch(r"clearwell at " + F + " m", p):
            ref["z_cw"] = float(m.group(1))
        elif p == "the filter in service with clean media":
            ref["clean"] = True
        elif m := re.fullmatch(r"water at ([\d.]+) °C", p):
            ref["t_c"] = float(m.group(1))
        elif m := re.fullmatch(r"the drive at ([\d.]+) Hz", p):
            ref["f"] = float(m.group(1))
        else:
            raise NotRepresentable(f"reference point part {p!r}")
    for k in ("f", "z_src", "z_cw", "clean", "t_c"):
        if k not in ref:
            raise NotRepresentable(f"reference point lacks {k}")
    return ref


def _station(doc, lay, lines, sec):
    m = _f(r"Wet well: normal operating range " + F + " to " + F + " m; minimum operating level " + F + " m\\.", lay,
           "wet well")
    doc.z_range = (float(m.group(1)), float(m.group(2)))
    doc.z_min_op = float(m.group(3))
    m = _f(r"Pump impeller eyes: " + F + r" m\. Discharge header: " + F + r" m\.", lay, "eyes/header")
    doc.z_eye_common, doc.z_header = float(m.group(1)), float(m.group(2))
    doc.z_leak = float(_f(r"Intermediate chamber \(end of main 1\): " + F + " m\\.", lay,
                          "intermediate chamber").group(1))
    doc.z_res_nom = float(_f(r"Reservoir: nominal water level " + F + " m\\.", lay, "reservoir").group(1))
    for mm in re.finditer(r"The wet-well level is held at " + F + " m by the inlet control; it is not logged\\.", lay):
        doc.held["src"] = float(mm.group(1))
    for mm in re.finditer(r"The reservoir level is held at " + F + " m; it is not logged\\.", lay):
        doc.held["res"] = float(mm.group(1))
    known = set()
    for s in lines:
        if m := re.fullmatch(r"Duty pumps?: ([A-Z0-9, ]+); (a single set\.|the other sets are standby and join or "
                             r"rotate as the events log shows\.)", s):
            doc.duty = tuple(x.strip() for x in m.group(1).split(","))
            known.add("duty")
        elif s == ("Pumps on a variable-frequency drive follow the frequency command logged under their SC tag; "
                   "direct-on-line pumps run at the grid frequency (50 Hz). Parallel pumps run at one speed."):
            doc.parallel_one_speed = True
            known.add("speed")
        elif s == "The control valve holds its commanded position (events.csv lists every command).":
            doc.control = "fixed"
            known.add("valve")
        elif s.startswith("Reference operating point (the point at which a leak and a check-valve backflow are "
                          "stated): "):
            doc.ref = _station_ref(s)
            known.add("ref")
        else:
            raise NotRepresentable(f"controls sentence not known to AV-min: {s!r}")
    if known != {"duty", "speed", "valve", "ref"}:
        raise NotRepresentable(f"station controls incomplete: {sorted(known)}")
    for u in doc.motor_f_nom:
        if doc.motor_f_nom[u] != 50.0:
            raise NotRepresentable(f"{u}: motor nominal frequency {doc.motor_f_nom[u]}")
    ws = norm_ws(sec.get("Water", ""))
    if "Use standard properties of pure water at the logged temperature." not in ws:
        raise NotRepresentable("water section")


def _station_ref(s):
    body = s.split(": ", 1)[1].rstrip(".")
    m = re.fullmatch(r"([A-Z0-9, ]+) running at 50 Hz, valve V-1 at ([\d.]+) % travel, wet well at " + F +
                     r" m, reservoir at " + F + r" m, water at ([\d.]+) °C", body)
    if not m:
        raise NotRepresentable(f"station reference point {body!r}")
    return dict(on=tuple(x.strip() for x in m.group(1).split(",")), f=50.0, u_valve=float(m.group(2)) / 100.0,
                z_src=float(m.group(3)), z_res=float(m.group(4)), t_c=float(m.group(5)))
