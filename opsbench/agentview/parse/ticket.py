"""task.md: the F3 ticket as an agent reads it.

Parsed: the keys table (build 1 is in scope only for a single ``diagnosis`` key), the fault vocabulary table (unit,
minimum magnitude, plausible range, definition), the faults the plant cannot host, whether a pair may be present,
the parsimony sentence (present at HEAD renders, absent in the dev bundles and in D1's bundle), the verdicts, the
resolving-measurement options (reported only) and the record length.

AV-min knows the physics of each vocabulary name only as the ticket defines it, so a definition that differs from
the one this build was written against is not representable (rule R0): the expected definitions below are the
ticket's own text.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from ..errors import NotRepresentable, OutOfScope
from .files import md_sections, md_tables, norm_ws, num

PARSIMONY_KEY = "A pair is a candidate only when"
PAIR_SENTENCE = "a pair of faults may be present"

# the ticket's definitions (task.md, last column of the vocabulary table): what AV-min's fault models implement
DEFINITIONS = {
    "none": "no fault",
    "worn_pump": "head deficit caused by wear, relative to the pump as built, at the catalogue best-efficiency flow "
                 "and catalogue speed, in percentage points of the catalogue head there",
    "pump_running_slow": "shaft speed below the speed expected from the commanded frequency and the nameplate slip "
                         "at the actual load (a drive fault; only pumps on a variable-speed drive)",
    "wrong_impeller_or_trim": "impeller diameter below the stated diameter",
    "reverse_rotation": "the pump runs backwards",
    "blocked_suction_strainer": "extra suction-strainer loss at the catalogue best-efficiency flow",
    "low_suction_level": "mean source level during the fault below the minimum operating level (plant.md)",
    "air_entrainment": "gas fraction at the pump inlet",
    "throttled_valve": "reduction of the valve's effective Kv against its datasheet characteristic at the actual "
                       "position",
    "check_valve_passing": "backflow through a standby pump's check valve at the reference operating point",
    "clogged_filter": "clean-bed vessel drop at rated flow and rated temperature at the end of the record, relative "
                      "to the rated clean drop (plant.md)",
    "pipe_scaling": "roughness of the main pipes relative to their stated roughness",
    "leak": "leak flow at the reference operating point, relative to the flow entering the main",
    "uv_lamp_degraded": "lamp output deficit against a new lamp at the end of the record",
    "pressure_sensor_fault": "offset, or drift reached at the end of the record, of one pressure (gauge) transmitter "
                             "(a differential-pressure transmitter cannot host it): the error it adds to the "
                             "transmitter's reading (reading minus true pressure), positive when it makes the "
                             "transmitter read high",
    "flow_sensor_fault": "gain error (offset), or gain drift reached at the end of the record, of one flowmeter: the "
                         "error it adds to the meter's reading, 100 (reading - true flow) / true flow, positive when "
                         "it makes the meter read high",
}
UNITS = {"worn_pump": "pp of catalogue head", "pump_running_slow": "% of expected speed",
         "wrong_impeller_or_trim": "% of stated diameter", "reverse_rotation": "identity only (no magnitude)",
         "blocked_suction_strainer": "m of extra suction loss", "low_suction_level": "m",
         "air_entrainment": "% gas by volume", "throttled_valve": "% Kv reduction",
         "check_valve_passing": "% of duty flow", "clogged_filter": "x rated clean-bed drop",
         "pipe_scaling": "x stated roughness", "leak": "% of station flow", "uv_lamp_degraded": "pp of new-lamp output",
         "pressure_sensor_fault": "bar (signed)", "flow_sensor_fault": "% of reading (signed)", "none": ""}


@dataclass
class VocabRow:
    name: str
    unit: str
    m_min: float | None  # absolute minimum magnitude; None: identity or relative (see rel_*)
    lo: float | None
    hi: float | None
    definition: str
    rel_min_x_acc: float | None = None  # pressure_sensor_fault: multiples of the transmitter's stated accuracy
    rel_range_x_acc: tuple | None = None
    signed: bool = False


@dataclass
class Ticket:
    task_id: str
    keys: list
    vocab: dict
    excluded: dict
    pairs_allowed: bool
    parsimony: bool
    verdicts: list
    options: list
    days: float
    sentences: dict = field(default_factory=dict)

    @property
    def allowed(self) -> list:
        return [n for n in self.vocab if n != "none" and n not in self.excluded]


def _range(s: str, what: str):
    s = s.strip()
    if not s:
        return None, None
    m = re.fullmatch(r"(-?[\d.]+) to (-?[\d.]+)", s)
    if not m:
        raise NotRepresentable(f"{what}: plausible range {s!r}")
    return float(m.group(1)), float(m.group(2))


def parse_ticket(text: str) -> Ticket:
    sec = md_sections(text)
    title = next((k for k in sec if k.startswith("#title:")), None)
    if title is None:
        raise NotRepresentable("task.md has no title")
    m = re.match(r"#title:Ticket (\S+): (.*)$", title)
    if not m:
        raise NotRepresentable(f"task.md title {title!r}")
    task_id = m.group(1)
    # keys first: an F1, F2 or F4 ticket is out of scope before anything else is read
    kt = md_tables(sec.get("Keys", ""))
    if not kt or kt[0][0] != ["Key", "Kind", "Unit", "Plausible range / options"]:
        raise NotRepresentable("task.md: keys table")
    keys = []
    for row in kt[0][1:]:
        keys.append((row[0].strip("`"), row[1]))
    if keys != [("diagnosis", "diagnosis")]:
        raise OutOfScope(f"ticket keys {keys}: build 1 decides only the F3 diagnosis key")
    head = norm_ws(sec.get(title, ""))
    md = re.search(r"from the attached ([\d.]+) days? of historian data", head)
    if not md:
        raise NotRepresentable("task.md: record length not stated")
    days = float(md.group(1))
    vsec = sec.get("Fault vocabulary")
    if vsec is None:
        raise NotRepresentable("task.md: no fault vocabulary section")
    vnorm = norm_ws(vsec)
    if "A fault counts only at or above its minimum magnitude." not in vnorm:
        raise NotRepresentable("task.md: the minimum-magnitude rule sentence is missing")
    pairs_allowed = PAIR_SENTENCE in vnorm
    vt = md_tables(vsec)
    if not vt or vt[0][0] != ["Fault", "Magnitude unit", "Minimum magnitude", "Plausible range", "Definition"]:
        raise NotRepresentable("task.md: vocabulary table header")
    vocab = {}
    for row in vt[0][1:]:
        if len(row) != 5:
            raise NotRepresentable(f"vocabulary row {row}")
        name, unit, mmin, rng, dfn = row
        if name not in DEFINITIONS:
            raise NotRepresentable(f"vocabulary fault {name!r} unknown to AV-min")
        if norm_ws(dfn) != norm_ws(DEFINITIONS[name]):
            raise NotRepresentable(f"vocabulary definition of {name} differs from the one AV-min implements")
        if norm_ws(unit) != UNITS[name]:
            raise NotRepresentable(f"vocabulary unit of {name}: {unit!r}")
        r = VocabRow(name=name, unit=unit, m_min=None, lo=None, hi=None, definition=dfn)
        if name == "none" or name == "reverse_rotation":
            if mmin or rng:
                raise NotRepresentable(f"{name} carries a magnitude")
        elif name == "pressure_sensor_fault":
            if norm_ws(mmin) != "2 x the transmitter's stated accuracy" or \
                    norm_ws(rng) != "-6 to 6 x the transmitter's stated accuracy":
                raise NotRepresentable("pressure_sensor_fault bounds")
            r.rel_min_x_acc, r.rel_range_x_acc, r.signed = 2.0, (-6.0, 6.0), True
        elif name == "flow_sensor_fault":
            mm = re.fullmatch(r"([\d.]+) \(2 x the stated ([\d.]+) % of reading\)", norm_ws(mmin))
            if not mm:
                raise NotRepresentable(f"flow_sensor_fault minimum {mmin!r}")
            r.m_min = float(mm.group(1))
            r.lo, r.hi = _range(rng, name)
            r.signed = True
        else:
            r.m_min = num(mmin, f"{name} minimum magnitude")
            r.lo, r.hi = _range(rng, name)
            if r.lo is None:
                raise NotRepresentable(f"{name}: no plausible range")
        vocab[name] = r
    if "none" not in vocab:
        raise NotRepresentable("vocabulary lacks none")
    signed = "The two sensor-fault magnitudes are signed, positive when the instrument reads high; their minimum " \
             "magnitude applies to the absolute value."
    if signed not in vnorm:
        raise NotRepresentable("task.md: sensor-fault sign sentence missing")
    excluded = {}
    mx = re.search(r"Faults this plant cannot host \(leave them out\):(.*)$", vsec, re.S)
    if mx:
        for line in mx.group(1).splitlines():
            line = line.strip()
            if not line:
                continue
            mm = re.fullmatch(r"- `([a-z_]+)`: (.*)\.", line)
            if not mm:
                raise NotRepresentable(f"exclusion line {line!r}")
            if mm.group(1) not in vocab:
                raise NotRepresentable(f"excluded fault {mm.group(1)} not in the vocabulary")
            excluded[mm.group(1)] = mm.group(2)
    vsec2 = sec.get("Verdicts", "")
    vn = norm_ws(vsec2)
    verdicts = re.findall(r"^- `([a-z_]+)`:", vsec2.split("Resolving-measurement options")[0], re.M)
    if set(verdicts) != {"identified", "ambiguous", "no_fault"}:
        raise NotRepresentable(f"verdicts {verdicts}")
    parsimony = PARSIMONY_KEY in vn
    if parsimony:
        full = ("Candidates are taken in this order: `none`, then single faults, then pairs. A pair is a candidate "
                "only when `none` and every single fault fail to explain the data, so do not report a pair when no "
                "fault or one fault explains the data as well.")
        if full not in vn:
            raise NotRepresentable("parsimony sentence present in an unknown form")
    options = re.findall(r"^- `([a-z_0-9]+)`: [a-z(]", vsec2.split("Resolving-measurement options")[-1], re.M) \
        if "Resolving-measurement options" in vsec2 else []
    return Ticket(task_id=task_id, keys=keys, vocab=vocab, excluded=excluded, pairs_allowed=pairs_allowed,
                  parsimony=parsimony, verdicts=verdicts, options=options, days=days,
                  sentences={"pairs": pairs_allowed, "parsimony": parsimony})
