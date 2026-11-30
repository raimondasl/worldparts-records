"""tables/*.csv: the equipment data as the bundle's CSV tables state them (plant.md says they hold the same data).

Every table is read with a fixed expected header; an unknown table, column or value form is not representable.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass

import numpy as np

from ..errors import NotRepresentable
from .files import dn_m, num

PIPE_COLS = ["pipe", "from", "to", "length_m", "diameter", "roughness_mm", "minor_loss_k", "notes"]
PUMPSET_COLS = ["unit", "rated_kw", "poles", "sync_rpm_50hz", "full_load_rpm", "eff_25", "eff_50", "eff_75", "eff_100",
                "drive", "drive_eff_25", "drive_eff_50", "drive_eff_75", "drive_eff_100", "strainer_k", "check_valve_k",
                "eye_elevation_m", "catalogue_speed_rpm", "bep_flow_m3h"]
CURVE_COLS = ["flow_m3h", "head_m", "efficiency_pct", "npsh3_m"]
FILTER_COLS = ["filter", "area_m2", "rated_flow_m3h", "rated_temperature_c", "clean_dp_bar", "branch_k",
               "branch_diameter", "media"]
INSTR_COLS = ["tag", "measurement", "location", "unit", "range_lo", "range_hi", "accuracy", "mounting_elevation_m",
              "decimals"]
KNOWN_TABLES = ("pipes", "pump_sets", "filters", "uv_reactor", "valve_kv", "instruments")


@dataclass
class PipeRow:
    name: str
    frm: str
    to: str
    length: float
    diameter: float
    roughness_stated: float  # m
    k_minor: float
    notes: str


@dataclass
class PumpSetRow:
    unit: str
    rated_kw: float
    poles: int
    sync_rpm: float
    n_fl: float
    eff: tuple
    drive: str  # 'DOL' or 'VFD'
    drive_eff: tuple | None
    strainer_k: float
    check_k: float
    z_eye: float
    cat_rpm: float
    q_bep: float


@dataclass
class Curve:
    q: tuple
    h: tuple
    eta: tuple
    npsh3: tuple


@dataclass
class FilterRow:
    name: str
    area: float
    q_rated: float  # m3/s
    t_rated: float
    dp_clean: float  # Pa
    k_branch: float
    d_branch: float
    media: str


@dataclass
class Instrument:
    tag: str
    measurement: str
    location: str
    unit: str
    lo: float
    hi: float
    accuracy: str
    z_mount: float | None
    decimals: int
    # flow, pressure, dp, power, level, temperature, turbidity, uv, uvt, position, frequency, command, speed
    kind: str = ""
    acc_basis: str = ""  # reading, span, abs, new_reading, exact
    acc_value: float = 0.0  # % (reading, span, new_reading) or absolute in the tag's unit
    acc_min_abs: float = 0.0
    i_new: float = 0.0

    @property
    def span(self) -> float:
        return self.hi - self.lo

    def stated_abs(self, value=None) -> float:
        """The stated accuracy in the tag's unit (at ``value`` for reading-based kinds)."""
        if self.acc_basis == "span":
            return self.acc_value / 100.0 * self.span
        if self.acc_basis == "abs":
            return self.acc_value
        if self.acc_basis == "new_reading":
            return self.acc_value / 100.0 * self.i_new
        if self.acc_basis == "reading":
            v = np.abs(np.asarray(value, float)) if value is not None else 0.0
            return np.maximum(self.acc_value / 100.0 * v, self.acc_min_abs)
        return 0.0


MEASUREMENT_KIND = {"flow": "flow", "differential pressure": "dp", "water temperature": "temperature",
                    "turbidity": "turbidity", "level": "level", "pressure (gauge)": "pressure",
                    "electrical input power": "power", "UV intensity": "uv", "UV transmittance (1 cm)": "uvt",
                    "valve position feedback": "position", "drive frequency command": "frequency",
                    "shaft speed": "speed", "valve travel command (flow controller output)": "command"}


def _cols(df, cols, name):
    if list(df.columns) != cols:
        raise NotRepresentable(f"tables/{name}.csv columns {list(df.columns)}")


def _s(v) -> str:
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return ""
    return str(v).strip()


def parse_pipes(df) -> list:
    _cols(df, PIPE_COLS, "pipes")
    out = []
    for _, r in df.iterrows():
        out.append(PipeRow(name=_s(r["pipe"]), frm=_s(r["from"]), to=_s(r["to"]),
                           length=num(r["length_m"], "pipe length"), diameter=dn_m(r["diameter"], "pipe"),
                           roughness_stated=num(r["roughness_mm"], "roughness") / 1000.0,
                           k_minor=num(r["minor_loss_k"], "minor-loss K"), notes=_s(r["notes"])))
    return out


def parse_pump_sets(df) -> list:
    _cols(df, PUMPSET_COLS, "pump_sets")
    out = []
    for _, r in df.iterrows():
        drive = _s(r["drive"])
        if drive not in ("DOL", "VFD"):
            raise NotRepresentable(f"pump set drive {drive!r}")
        deff = None
        if drive == "VFD":
            deff = tuple(num(r[f"drive_eff_{k}"], "drive efficiency") for k in (25, 50, 75, 100))
        elif any(_s(r[f"drive_eff_{k}"]) for k in (25, 50, 75, 100)):
            raise NotRepresentable("a DOL set with drive efficiencies")
        out.append(PumpSetRow(unit=_s(r["unit"]), rated_kw=num(r["rated_kw"], "rated kW"),
                              poles=int(num(r["poles"], "poles")), sync_rpm=num(r["sync_rpm_50hz"], "sync rpm"),
                              n_fl=num(r["full_load_rpm"], "full-load rpm"),
                              eff=tuple(num(r[f"eff_{k}"], "motor efficiency") for k in (25, 50, 75, 100)), drive=drive,
                              drive_eff=deff, strainer_k=num(r["strainer_k"], "strainer K"),
                              check_k=num(r["check_valve_k"], "check valve K"), z_eye=num(r["eye_elevation_m"], "eye"),
                              cat_rpm=num(r["catalogue_speed_rpm"], "catalogue rpm"),
                              q_bep=num(r["bep_flow_m3h"], "BEP")))
    return out


def parse_curve(df, name) -> Curve:
    _cols(df, CURVE_COLS, name)

    def opt(v):
        s = _s(v)
        return None if s == "" else num(s, name)

    return Curve(q=tuple(num(v, name) for v in df["flow_m3h"]), h=tuple(num(v, name) for v in df["head_m"]),
                 eta=tuple(opt(v) for v in df["efficiency_pct"]), npsh3=tuple(opt(v) for v in df["npsh3_m"]))


def parse_filters(df) -> list:
    _cols(df, FILTER_COLS, "filters")
    out = []
    for _, r in df.iterrows():
        out.append(FilterRow(name=_s(r["filter"]), area=num(r["area_m2"], "area"),
                             q_rated=num(r["rated_flow_m3h"], "rated flow") / 3600.0,
                             t_rated=num(r["rated_temperature_c"], "rated temperature"),
                             dp_clean=num(r["clean_dp_bar"], "clean drop") * 1e5,
                             k_branch=num(r["branch_k"], "branch K"),
                             d_branch=dn_m(r["branch_diameter"], "branch"), media=_s(r["media"])))
    return out


UV_ITEMS = {
    "Reactor volume": (r"([\d.]+) L", "volume_l"),
    "Fluence rate at reference UVT, new lamp, clean sleeve": (r"([\d.]+) mW/cm²", "e0"),
    "Reference UVT": (r"([\d.]+) % \(1 cm\)", "uvt_ref"),
    "Effective optical path": (r"([\d.]+) cm", "path_cm"),
    "Sensor water layer": (r"([\d.]+) cm", "sensor_cm"),
    "Sensor reading, new lamp, clean sleeve, reference UVT": (r"([\d.]+) W/m²", "i0"),
    "Rated lamp life": (r"([\d.]+) h", "life_h"),
    "End-of-lamp-life output factor": (r"([\d.]+) \(output falls linearly with running hours\)", "eoll"),
    "Inlet loss coefficient K": (r"([\d.]+) on (DN \d+)", "k_loss"),
    "Lamp running hours at the record start": (r"([\d.]+) h", "hours0"),
}


def parse_uv(df) -> dict:
    _cols(df, ["item", "value"], "uv_reactor")
    out = {}
    for _, r in df.iterrows():
        item, val = _s(r["item"]), _s(r["value"])
        if item not in UV_ITEMS:
            raise NotRepresentable(f"UV item {item!r}")
        pat, key = UV_ITEMS[item]
        m = re.fullmatch(pat, val)
        if not m:
            raise NotRepresentable(f"UV value {item}: {val!r}")
        out[key] = float(m.group(1))
        if key == "k_loss":
            out["d_inlet"] = dn_m(m.group(2), "UV inlet")
    if set(out) != {v[1] for v in UV_ITEMS.values()} | {"d_inlet"}:
        raise NotRepresentable("UV table incomplete")
    return out


def parse_valve_kv(df) -> tuple:
    _cols(df, ["travel_pct", "kv_m3h"], "valve_kv")
    return tuple(num(v, "travel") for v in df["travel_pct"]), tuple(num(v, "kv") for v in df["kv_m3h"])


def _accuracy(ins: Instrument):
    a = ins.accuracy.strip()
    m = re.fullmatch(r"\+-([\d.]+) % of reading(?: \(at least ([\d.]+) \S+\))?", a)
    if m:
        ins.acc_basis, ins.acc_value = "reading", float(m.group(1))
        ins.acc_min_abs = float(m.group(2)) if m.group(2) else 0.0
        return
    m = re.fullmatch(r"\+-([\d.]+) % of span", a)
    if m:
        ins.acc_basis, ins.acc_value = "span", float(m.group(1))
        return
    m = re.fullmatch(r"\+-([\d.]+) % of the new-lamp reading \(([\d.]+) W/m2\)", a)
    if m:
        ins.acc_basis, ins.acc_value, ins.i_new = "new_reading", float(m.group(1)), float(m.group(2))
        return
    m = re.fullmatch(r"\+-([\d.]+) (degC|m|%)", a)
    if m:
        ins.acc_basis, ins.acc_value = "abs", float(m.group(1))
        return
    if a == "exact (commanded value)":
        ins.acc_basis = "exact"
        return
    raise NotRepresentable(f"{ins.tag}: stated accuracy {a!r}")


def parse_instruments(df) -> list:
    _cols(df, INSTR_COLS, "instruments")
    out = []
    for _, r in df.iterrows():
        meas = _s(r["measurement"])
        if meas not in MEASUREMENT_KIND:
            raise NotRepresentable(f"instrument measurement {meas!r}")
        z = _s(r["mounting_elevation_m"])
        ins = Instrument(tag=_s(r["tag"]), measurement=meas, location=_s(r["location"]), unit=_s(r["unit"]),
                         lo=num(r["range_lo"], "range"), hi=num(r["range_hi"], "range"), accuracy=_s(r["accuracy"]),
                         z_mount=None if z == "" else num(z, "mounting elevation"),
                         decimals=int(num(r["decimals"], "decimals")), kind=MEASUREMENT_KIND[meas])
        _accuracy(ins)
        if ins.kind in ("pressure", "level") and ins.z_mount is None:
            raise NotRepresentable(f"{ins.tag}: no mounting or zero elevation")
        out.append(ins)
    tags = [i.tag for i in out]
    if len(set(tags)) != len(tags):
        raise NotRepresentable("duplicate instrument tags")
    return out
