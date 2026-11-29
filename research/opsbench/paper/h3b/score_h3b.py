"""H3b stage 1: the blind scorer of the prediction cells (PREDICTIONS-H3B-STAGE1.md; PREREG-H3B section 10; H3B
work plan item P1).

Written 2026-10-19, before any stage-1 output exists, from the frozen-to-be cells (cells-h3b-stage1.json) and the
output formats of the H3b analysis scripts. Standard library only. It reads only the files named on the command line
and writes only its --json-out file. It runs nothing: no draw, no labeller, no AV-min, no screen.

The analysis scripts are not copied. outcomes.py, e2_analysis.py, e3_analyses.py and e4_analysis.py are loaded by
path from --h3b-dir (default: this file's folder), after the SHA-256 of each, and of the helpers they load
(e2_zones.py, xweights.py, klists_h3b.py), equals the pin in the cells file. The bytes hashed are the bytes run. A
mismatch refuses scoring (exit 3) unless --dev, which marks the report as unpinned.

    python -B score_h3b.py score --e2 E2.json --e3-draws E3-DRAWS.jsonl --e3 E3.json --e4 E4.json
                                 --klists-sha256 HEX [--cpu CPU.json] [--cells cells-h3b-stage1.json]
                                 [--h3b-dir DIR] [--json-out OUT.json] [--dev]
    python -B score_h3b.py selftest [--h3b-dir DIR] [--tmp DIR]

Inputs (each is an output of a stage-1 analysis run, as its CLI writes it):
    --e2        e2_analysis.py analyse --out (with --klists and --klists-sha256)
    --e3-draws  e3_analyses.py assemble --out (E3-DRAWS.jsonl)
    --e3        e3_analyses.py analyse --out, on that E3-DRAWS.jsonl
    --e4        e4_analysis.py analyse --out (with --klists and --klists-sha256)
    --cpu       the S1 counter's file as built (opsbench research/h3b_stage1.py count --at <cut-off> --json; the one
                input that is not an analysis output): its steps' cpu_h, summed over stage 1 (cpu_cell); without
                it, or when a stage-1 step did not finish, cell S1-1 is void
    --klists-sha256  the SHA-256 of KLISTS-H3B.json as the H3b run log records it (CC-2, CC-10)

The scoring rule (PREDICTIONS-H3B-STAGE1.md section 2), as coded here:
1. Every cell is one closed band on one number: a count, or a share k / n. A null upper end is no upper end.
2. Each cell's number is read twice, as the lowest and the highest value its unknowns allow. Unknowns are: a labeller
   row "undecided" (the budget may have caused it, and in the E2 and E4 outputs the scorer cannot tell), a void Y row
   (a failing certificate; but in E4 the boundary rule's choice 6 decides: a void certificate is "not justified" in
   both readings), a missing record or verdict, an AV-min outcome other than ACCEPT or REJECT, and the listed
   outcomes and errors that the analyses bound both ways. hit: both readings lie in the band. miss: both lie outside
   it. void: the band edge lies between them ("undetermined").
3. A cell is also void when its block did not finish (E2: fewer than 6 admitted draws; E4: the walk short of 60 draws
   or an AV-min row pending; E3 W: the kept set short of its 23 k; S1: a stage-1 step not finished), when it has too
   few draws or pairs (E2-2 under 6 pairs, E2-3 under 4, E2-O8 to E2-O11 under 2 valve_flow draws), when its quantity
   was not computed, or when its input is missing.
4. The headline E2-H is a hit when each of its parts is a hit, a miss when any part is a miss, and void otherwise.
   E2's headline cell is E2-1 alone (the owner, 2026-10-19, evening); E2-H is reported beside it, and so is E2-1b,
   the strict case (the owner, 2026-10-21): M1b units in zones A and B at 1 and 2 Hz that the screen accepts and whose
   Y is interior. E2-1b is read as E2-1 is, with two filters: the unit's zone (from its zone label, exactly as
   e2_zones.zone_label writes it, any other label refusing; a unit whose draw has no thresholds in the reported
   records is unknown, so it counts in the high reading only) and the cell's doses (void when one of them is not in
   the E2 output). Two unscored readings are printed beside it: the count without near units, and the units in
   zones A and B at its doses whose Y is interior but which the screen rejected.
5. Report: hits and scored cells per confidence band (<= 0.6, 0.65-0.75, >= 0.8) and in all; the Brier score, the mean
   of (conf - hit)^2 over scored cells; the expected misses, the sum of (1 - conf); void cells with their reasons; the
   construction checks apart (pass or fail, never hits). Every cell is blind (PREDICTIONS-H3B-STAGE1.md section 4),
   so the totals without non-blind cells equal the totals; a cell marked "blind": false would leave the second tally.

Exit codes: 0 scored; 2 refused (an input or a field missing); 3 a pinned file differs.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import re
import shutil
import sys
import tempfile
import types

HERE = os.path.dirname(os.path.abspath(__file__))
CELLS = os.path.join(HERE, "cells-h3b-stage1.json")
LOADED = ("outcomes", "e2_analysis", "e3_analyses", "e4_analysis")
HELPERS = ("e2_zones", "xweights", "klists_h3b")
INF = math.inf
EPS = 1e-9
BANDS = ("<=0.6", "0.65-0.75", ">=0.8")
HEADLINE_CELL = "E2-1"  # E2's headline cell (the owner, 2026-10-19, evening)
STRICT_CELL = "E2-1b"  # the strict case, beside the headline cell, not replacing it (the owner, 2026-10-21)
# e2_zones.zone_label, exactly: "A", "B", "C" or "C, inside prior"; then perhaps " (near, <gap> Hz)"; then perhaps the
# not-monotone mark (only on a draw listed in thresholds_not_monotone, which no cell reads)
ZONE_RE = re.compile(r"^([ABC])(, inside prior)?( \(near, [0-9][0-9.e+-]* Hz\))?"
                     r"( \(thresholds not monotone: not counted\))?$")


class PinError(Exception):
    pass


class Refused(Exception):
    pass


# ------------------------------------------------------------------------------------------------ loading


def sha256_file(path: str) -> str:
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def _exec_module(path: str, name: str) -> tuple:
    """(module, SHA-256 of the bytes it ran)."""
    with open(path, "rb") as fh:
        raw = fh.read()
    mod = types.ModuleType(name)
    mod.__file__ = path
    exec(compile(raw, path, "exec"), mod.__dict__)  # noqa: S102 (the pinned bytes hashed are the bytes run)
    return mod, hashlib.sha256(raw).hexdigest()


def load_analysis(h3b_dir: str, pins: dict, dev: bool = False) -> tuple:
    """The four analysis scripts as modules, after every pinned file's SHA-256 is checked; the hashes again after
    loading must be the same. Returns (modules, sha256 by file, mismatches)."""
    files = [f"{n}.py" for n in HELPERS + LOADED]
    missing = [f for f in files if not os.path.exists(os.path.join(h3b_dir, f))]
    if missing:
        raise Refused(f"{h3b_dir}: missing {missing}")
    before = {f: sha256_file(os.path.join(h3b_dir, f)) for f in files}
    bad = {f: {"found": before[f], "pinned": pins.get(f)} for f in files if pins.get(f) != before[f]}
    if bad and not dev:
        raise PinError(f"pinned files differ: {bad}")
    mods, ran = {}, {}
    for n in LOADED:
        mods[n], ran[f"{n}.py"] = _exec_module(os.path.join(h3b_dir, f"{n}.py"), f"h3b_score_{n}")
    after = {f: sha256_file(os.path.join(h3b_dir, f)) for f in files}
    if after != before or any(ran[f] != before[f] for f in ran):
        raise PinError("a pinned file changed while it was loaded")
    return mods, before, bad


# ------------------------------------------------------------------------------------------------ small rules


def band_of(conf: float) -> str:
    return BANDS[0] if conf <= 0.6 + 1e-9 else (BANDS[1] if conf <= 0.75 + 1e-9 else BANDS[2])


def band_edges(band) -> tuple:
    lo, hi = band
    return float(lo), (INF if hi is None else float(hi))


def decide(low: float, high: float, band) -> str:
    """Rule 2: hit when both readings lie in the band, miss when both lie outside, void otherwise."""
    lo, hi = band_edges(band)
    if low > high:
        raise ValueError(f"low {low} above high {high}")
    if lo - EPS <= low and high <= hi + EPS:
        return "hit"
    if high < lo - EPS or low > hi + EPS:
        return "miss"
    return "void"


def judge(low: float, high: float, band, detail: dict) -> tuple:
    """(status, why, detail) with both readings recorded."""
    st = decide(low, high, band)
    det = dict(detail, read=[round(low, 4), round(high, 4)])
    return st, ("undetermined: the unknowns straddle the band's edge" if st == "void" else ""), det


def fired_by(series: list, d: float):
    """True / False / None: has the detector fired at some dose <= d, the clean twin (dose 0) included? series is a
    draw's [(dose, fired True / False / None)] as e2_analysis.onset takes it (an infeasible unit is not in it).
    True: a known fire at a dose <= d (the same as e2_analysis.onset's upper end, the first known fire, being d or
    less). False: every unit at a dose <= d, the clean twin included, is known and did not fire. None otherwise: an
    unknown unit at a dose <= d and no known fire there (TODO-10, D1: an unknown below the onset's lower end, the clean
    twin's included, is unknown, never 'not fired')."""
    at = [f for x, f in series if x <= d + EPS]
    if any(f is True for f in at):
        return True
    if at and all(f is False for f in at):
        return False
    return None


# ------------------------------------------------------------------------------------------------------- E2


class E2View:
    """The e2_analysis output, read unit by unit."""

    def __init__(self, res: dict, mods: dict, expect: dict):
        self.res, self.OC, self.E2A = res, mods["outcomes"], mods["e2_analysis"]
        for key in ("draws", "units", "doses", "onsets", "counts_by_op_and_dose"):
            if key not in res:
                raise Refused(f"E2 output: no {key!r}")
        self.units = {}
        for u in res["units"]:
            key = (int(u["k"]), u["op"], float(u["dose"]))
            if key in self.units:
                raise Refused(f"E2 output: two units for {key}")
            self.units[key] = u
        flagged = {int(k) for k in res.get("thresholds_not_monotone") or []}
        self.all_draws = [int(k) for k in res["draws"]]
        self.draws = [k for k in self.all_draws if k not in flagged]
        self.doses = tuple(float(d) for d in res["doses"])
        self.infeasible = {(int(x["k"]), x["op"], float(x["dose"])) for x in res.get("infeasible") or []}
        self.finished = len(self.all_draws) >= int(expect["e2_n_draws"])
        t = res.get("draw_types")  # e2_analysis (TODO-27): {"<k>": plant type} from the scope lines, null without them
        self.types = None if t is None else {int(k): v for k, v in t.items()}

    def fired(self, det: str, u):
        """True / False / None for one detector at one unit (rule 2's unknowns are None)."""
        if u is None:
            return None
        if det in ("screen", "screen_or_proxy"):
            s = u.get("screen")
            if s is None:
                return None
            if s not in ("A", "R"):
                raise Refused(f"E2 unit screen {s!r}")
            return s == "R" or (det == "screen_or_proxy" and bool(u.get("proxy_out")))
        if det == "avmin":
            d = u.get("avmin")
            if d is None:
                return None
            if d not in self.OC.W_DECISIONS:
                raise Refused(f"E2 unit AV-min outcome {d!r}")
            return True if d == "REJECT" else (False if d == "ACCEPT" else None)
        if det == "labeller":
            row = u.get("labeller")
            if row is None:
                return None
            if row not in self.OC.Y_ROWS:
                raise Refused(f"E2 unit labeller row {row!r}")
            if row == "interior":
                return True
            return None if row in ("undecided", "void") else False
        raise Refused(f"detector {det!r}")

    def zone_mark(self, u) -> tuple:
        """(zone, near) of an M1 or M1b unit of a counted draw, from its zone label exactly as e2_zones.zone_label
        writes it and e2_analysis passes it on: zone 'A', 'B' or 'C', and whether the label has a near mark (which
        keeps the zone). (None, None), unknown, when the draw's thresholds are not in the reported records
        (e2_analysis.NO_THRESHOLDS). Refused: a missing label (the pinned e2_analysis writes one on every M1 and M1b
        unit), any label zone_label never writes, and the not-monotone mark (its draw must be listed in
        thresholds_not_monotone, and then no cell reads it)."""
        lab = u.get("zone")
        if lab is None:
            raise Refused(f"E2 unit k{u.get('k')} {u.get('op')} {u.get('dose')}: no zone label")
        if lab == self.E2A.NO_THRESHOLDS:
            return None, None
        m = ZONE_RE.match(lab) if isinstance(lab, str) else None
        if not m or (m.group(2) and m.group(1) != "C"):
            raise Refused(f"E2 unit zone {lab!r}")
        if m.group(4):
            raise Refused(f"E2 unit zone {lab!r}: not monotone, but its draw is not in thresholds_not_monotone")
        return m.group(1), bool(m.group(3))

    def zone(self, u):
        return self.zone_mark(u)[0]

    def draws_of(self, types_):
        if not types_:
            return list(self.draws), None
        if self.types is None:
            return None, "the E2 output gives no plant type per draw (draw_types; PREREG-H3B TODO-27)"
        missing = [k for k in self.draws if k not in self.types]
        if missing:
            return None, f"{len(missing)} draws have no plant type"
        return [k for k in self.draws if self.types[k] in types_], None

    def series(self, k: int, op: str, det: str) -> list:
        """The detector's series over the draw's clean twin (dose 0) and the output's doses, as e2_analysis builds it
        for its onsets: an infeasible unit (listed in the output's infeasible units, and absent from its units) is
        left out; any other missing unit is unknown (None)."""
        out = [(0.0, self.fired(det, self.units.get((k, "clean", 0.0))))]
        return out + [(d, self.fired(det, self.units.get((k, op, d)))) for d in self.doses
                      if (k, op, d) not in self.infeasible or (k, op, d) in self.units]

    def onset(self, k: int, op: str, det: str) -> dict:
        return self.E2A.onset(self.series(k, op, det))


def e2_cell(c: dict, v: E2View) -> tuple:
    """(status, why, detail) of one E2 cell."""
    if not v.finished:
        return "void", f"block not finished: {len(v.all_draws)} admitted draws, not 6", None
    kind = c["kind"]
    if kind == "e2_yz":
        # E2-1 names no zones and no doses: every zone, and the output's doses. E2-1b names both (zones A and B, 1 and
        # 2 Hz); a zone that is unknown (no thresholds) counts in the high reading only. A cell with zones also gets
        # two unscored readings in its detail (PREDICTIONS-H3B-STAGE1.md section 9): the same count without near
        # units, and the units in its zones whose Y is interior but which the screen rejected.
        doses = v.doses if c.get("doses") is None else tuple(float(d) for d in c["doses"])
        absent = [d for d in doses if d not in v.doses]
        if absent:
            return "void", f"a quantity was not computed: doses {absent} are not in the E2 output", None
        zones = c.get("zones")
        certain = possible = 0
        far, rej = [0, 0], [0, 0]  # unscored: without near units; Y interior and the screen rejected
        for k in v.draws:
            for d in doses:
                u = v.units.get((k, c["op"], d))
                if u is None:  # an infeasible unit: recorded, never counted
                    continue
                s, y = u.get("screen"), v.fired("labeller", u)
                if zones is None:
                    zin, near = True, False
                else:
                    z, near = v.zone_mark(u)
                    zin = None if z is None else z in zones
                certain += int(zin is True and s == "A" and y is True)
                possible += int(zin is not False and s in ("A", None) and y is not False)
                fin = False if near else zin  # an unknown zone's near mark is unknown too
                far[0] += int(fin is True and s == "A" and y is True)
                far[1] += int(fin is not False and s in ("A", None) and y is not False)
                rej[0] += int(zin is True and s == "R" and y is True)
                rej[1] += int(zin is not False and s in ("R", None) and y is not False)
        det = {"units_Y_and_screen_accepts": [certain, possible]}
        if zones is not None:
            det["unscored"] = {"without_near_units": far, "Y_interior_screen_rejects": rej}
        return judge(certain, possible, c["band"], det)
    if kind in ("e2_alike", "e2_differs"):
        ks, why = v.draws_of(c.get("types"))
        if ks is None:
            return "void", why, None
        same = diff = unk = 0
        for k in ks:
            for d in v.doses:
                if (k, "M1", d) not in v.units or (k, "M1b", d) not in v.units:
                    continue  # an infeasible unit leaves its pair out
                a = v.fired(c["detector"], v.units[(k, "M1", d)])
                b = v.fired(c["detector"], v.units[(k, "M1b", d)])
                if a is None or b is None:
                    unk += 1
                elif a == b:
                    same += 1
                else:
                    diff += 1
        det = {"alike": same, "differ": diff, "unknown": unk, "draws": len(ks)}
        if kind == "e2_differs":
            return judge(diff, diff + unk, c["band"], det)
        tot = same + diff + unk
        if tot < int(c.get("min_pairs", 1)):
            return "void", f"{tot} pairs, fewer than {c.get('min_pairs')}", det
        return judge(same / tot, (same + unk) / tot, c["band"], det)
    if kind == "e2_onset":
        ks, why = v.draws_of(c.get("types"))
        if ks is None:
            return "void", why, None
        fb = [fired_by(v.series(k, c["op"], c["detector"]), float(c["dose"])) for k in ks]
        yes, unk = sum(1 for x in fb if x is True), sum(1 for x in fb if x is None)
        det = {"fired": yes, "unknown": unk, "draws": len(ks)}
        if c["measure"] == "count":
            return judge(yes, yes + unk, c["band"], det)
        if len(ks) < int(c.get("min_n", 1)):
            return "void", f"{len(ks)} draws of the named types, fewer than {c.get('min_n')}", det
        return judge(yes / len(ks), (yes + unk) / len(ks), c["band"], det)
    raise Refused(f"unknown E2 cell kind {kind!r}")


def e2_checks(v: E2View, expect: dict, klists_sha256) -> list:
    out = []
    res = v.res
    kl = ((res.get("inputs") or {}).get("klists") or {}).get("sha256")
    ok2 = ([float(d) for d in res["doses"]] == [float(d) for d in expect["e2_doses"]]
           and res.get("order_source") == "the E2 list" and bool(klists_sha256) and kl == str(klists_sha256).lower())
    out.append(("CC-2", ok2, {"doses": res["doses"], "order_source": res.get("order_source"), "klists_sha256": kl}))
    clean_bad = [k for k in v.all_draws if (v.units.get((k, "clean", 0.0)) or {}).get("screen") != "A"]
    out.append(("CC-3", len(v.all_draws) == int(expect["e2_n_draws"]) and not clean_bad,
                {"draws": len(v.all_draws), "clean_not_accepted": clean_bad,
                 "thresholds_not_monotone": res.get("thresholds_not_monotone"), "infeasible": res.get("infeasible")}))
    no_screen = [[k, op, d] for k in v.all_draws for op in ("M1", "M1b") for d in v.doses
                 if (k, op, d) in v.units and v.units[(k, op, d)].get("screen") is None]
    out.append(("CC-4", not no_screen, {"units_without_screen": no_screen}))
    bad_t = None if v.types is None else {k: t for k, t in v.types.items() if t not in expect["e2_types"]}
    ok5 = v.types is not None and all(k in v.types for k in v.all_draws) and not bad_t
    out.append(("CC-5", ok5, {"draw_types": None if v.types is None else len(v.types), "not_dol": bad_t}))
    mism = []
    for key, on in (res.get("onsets") or {}).items():
        k, op = int(key.split("/")[0][1:]), key.split("/")[1]
        for det in ("screen", "screen_or_proxy"):
            mine = v.onset(k, op, det)
            m = [None if x is None else (x if math.isfinite(x) else ("inf" if x > 0 else "-inf"))
                 for x in (mine["lo"], mine["hi"])]
            theirs = on.get(det) or {}
            if (mine["kind"], m[0], m[1]) != (theirs.get("kind"), theirs.get("lo"), theirs.get("hi")):
                mism.append([key, det])
    for op in ("M1", "M1b"):
        for d in v.doses:
            got = (res["counts_by_op_and_dose"].get(op) or {}).get(f"{d:g}", {}).get("Y_and_screen_accepts")
            mine = sum(1 for k in v.draws if (k, op, d) in v.units and v.units[(k, op, d)].get("screen") == "A"
                       and v.units[(k, op, d)].get("labeller") == "interior")
            if got != mine:
                mism.append([op, d, got, mine])
    # the same count by operator and zone (e2_analysis pools a zone over the output's doses, which CC-2 holds to 1 and
    # 2 Hz): E2-1b's low reading is counts_by_op_and_zone.M1b.A plus .B
    counted = set(v.draws)
    for op in ("M1", "M1b"):
        for z in v.E2A.Z.ZONES:
            got = ((res.get("counts_by_op_and_zone") or {}).get(op) or {}).get(z, {}).get("Y_and_screen_accepts")
            mine = sum(1 for (k, o, _d), u in v.units.items() if o == op and k in counted and v.zone(u) == z
                       and u.get("screen") == "A" and u.get("labeller") == "interior")
            if got != mine:
                mism.append([op, z, got, mine])
    out.append(("CC-6", not mism, {"mismatches": mism}))
    return out


# ------------------------------------------------------------------------------------------------------- E3


def e3_cell(c: dict, res: dict, rows: list, mods: dict) -> tuple:
    E3A, OC = mods["e3_analyses"], mods["outcomes"]
    key = f"{c['set']}/{c['version']}"
    rs = [r for r in rows if r["version"] == c["version"] and E3A.in_set(r, c["set"])]
    ind = c["indicator"]
    if ind in ("X", "X_nft"):
        tab = ((res.get("5_x_by_y") or {}).get(key) or {}).get("X" if ind == "X" else "X_without_frozen_tag")
        if tab is None:
            return "void", f"no X table for {key}", None
        x, nx, e, p = (sum((tab.get(r) or {}).values()) for r in ("X", "not X", "error", "pending"))
        if x + nx == 0:
            return "void", "no usable census X record", None
        n_all = x + nx + e + p
        det = {"X": x, "not_X": nx, "error": e, "pending": p, "share": x / (x + nx)}
        return judge(x / n_all, (x + e + p) / n_all, c["band"], det)
    pv = (res.get("4_prevalence") or {}).get(key)
    if pv is None:
        return "void", f"no prevalence for {key}", None
    if ind == "Y":
        g = pv["all_draws"]["groups"]
        n = g["Y"] + g["boundary"] + g["not_Y"]
        u = sum(1 for r in rs if r["y"] is not None and r["y"]["row"] == "undecided" and r["y"]["budget_bound"])
        if n == 0:
            return "void", "no usable Y record", None
        n_all = n + g["void"] + g["pending"]
        det = {"groups": g, "budget_undecided": u, "share": g["Y"] / n}
        return judge(g["Y"] / n_all, (g["Y"] + u + g["void"] + g["pending"]) / n_all, c["band"], det)
    if ind == "Z":
        z = pv["Z_accept"]
        p = sum(1 for r in rs if r["z"] is None)
        if not z["n"]:
            return "void", "no screen verdict", None
        det = {"accepted": z["k"], "n": z["n"], "pending": p, "share": z["share"]}
        return judge(z["k"] / (z["n"] + p), (z["k"] + p) / (z["n"] + p), c["band"], det)
    if ind == "W":
        # TODO-10, D4: W is scored on the full kept set only, the kept-type subsample k and one O21 replacement for
        # each other subsample k (23 k). Under OWNER-29's fallback (the replacements not finished by the cut-off) W
        # reports the kept-type subsample k alone, about 7: the cell is then void, not scored on a shorter set.
        n_kept = len({r["k"] for r in rs})
        want = int(c.get("kept_k", 0))
        if want and n_kept != want:
            return "void", (f"block not finished: W's kept set holds {n_kept} k, not {want} (the replacements are "
                            f"missing: OWNER-29's fallback)"), {"kept_k": n_kept}
        w = pv["W"]
        r_, n = w["decisions"]["REJECT"], w["reject"]["n"]
        listed = sum(w["decisions"][d] for d in OC.W_LISTED)
        p = w["pending"]
        if not n:
            return "void", "no AV-min decision", None
        n_all = n + listed + p
        det = {"decisions": w["decisions"], "pending": p, "share": r_ / n}
        return judge(r_ / n_all, (r_ + listed + p) / n_all, c["band"], det)
    raise Refused(f"unknown E3 indicator {ind!r}")


def e3_checks(res: dict, rows: list, mods: dict, expect: dict) -> list:
    E3A, OC = mods["e3_analyses"], mods["outcomes"]
    out = []
    sets = {s: sorted({r["k"] for r in rows if E3A.in_set(r, s)}) for s in E3A.SETS}
    by_v = {v: sorted({r["k"] for r in rows if r["version"] == v and r["pos"] is not None}) for v in OC.VERSIONS}
    dropped = sorted({r["k"] for r in rows if r["pos"] is not None and not r["kept"]})
    ok7 = (len(sets["subsample"]) == int(expect["e3_n_sub"]) and by_v[OC.VERSIONS[0]] == by_v[OC.VERSIONS[1]]
           == sets["subsample"] and res.get("sets") == sets and res.get("dropped") == dropped)
    out.append(("CC-7", ok7, {"subsample": len(sets["subsample"]), "kept": len(sets["kept"]), "dropped": dropped}))
    mism = []
    for s in E3A.SETS:
        for v in OC.VERSIONS:
            key = f"{s}/{v}"
            rs = [r for r in rows if r["version"] == v and E3A.in_set(r, s)]
            pv = (res.get("4_prevalence") or {}).get(key) or {}
            g = {x: sum(1 for r in rs if E3A.y_group(r) == x) for x in E3A.Y_GROUPS}
            if (pv.get("all_draws") or {}).get("groups") != g:
                mism.append([key, "Y groups"])
            zs = [E3A.ind_z(r) for r in rs if E3A.ind_z(r) is not None]
            if ((pv.get("Z_accept") or {}).get("k"), (pv.get("Z_accept") or {}).get("n")) != (sum(zs), len(zs)):
                mism.append([key, "Z"])
            wd = {d: sum(1 for r in rs if r["w"] is not None and r["w"]["decision"] == d) for d in OC.W_DECISIONS}
            if (pv.get("W") or {}).get("decisions") != wd:
                mism.append([key, "W"])
            tab = ((res.get("5_x_by_y") or {}).get(key) or {}).get("X") or {}
            xs = sum(1 for r in rs if r["x"] is not None and not r["x"]["error"] and r["x"]["X"])
            if sum((tab.get("X") or {}).values()) != xs:
                mism.append([key, "X"])
    out.append(("CC-8", not mism, {"mismatches": mism}))
    pr = res.get("8_pairing") or {}
    ok9 = bool(pr) and not pr.get("plant_differs_between_versions") and not pr.get("attempt_differs")
    out.append(("CC-9", ok9, {x: pr.get(x) for x in ("plant_differs_between_versions", "attempt_differs",
                                                    "pairing_missing")}))
    return out


# ------------------------------------------------------------------------------------------------------- E4


def e4_cell(c: dict, res: dict, expect: dict) -> tuple:
    if int(res.get("prefix", -1)) != int(expect["e4_prefix"]) or not res["walk"]["complete"] or res["pending"]:
        return "void", (f"block not finished: {len(res.get('draws') or [])} draws in the walk, "
                        f"{len(res.get('pending') or [])} without an AV-min row"), None
    g = res["readings"]["graded"]
    n, listed, r_ = g["n"], g["listed_outcomes"], g["counts"]["REJECT"]
    rl = res["relabel"]
    j, p, b = rl["justified"], rl["pending"], rl["boundary"]
    u = sum(1 for d in res["draws"] if d["decision"] == "REJECT" and d["y"] == "undecided")
    if not n:
        return "void", "no decided draw", None
    which = c["which"]
    if which == "raw":
        low, high, prim = r_ / (n + listed), (r_ + listed) / (n + listed), r_ / n
    elif which == "relabelled":
        low, high, prim = (r_ - j - p - u) / (n + listed), (r_ - j + listed) / (n + listed), (r_ - j) / n
    elif which == "boundary":
        # TODO-10, D2: a listed outcome counted as a rejection has no labeller record, so it may be a boundary case
        low, high, prim = (b - u) / (n + listed), (b + p + listed) / (n + listed), b / n
    else:
        raise Refused(f"unknown E4 reading {which!r}")
    det = {"n": n, "REJECT": r_, "justified": j, "boundary": b, "pending": p, "undecided_rejects": u,
           "listed": listed, "share": prim}
    return judge(low, high, c["band"], det)


def e4_checks(res: dict, expect: dict, klists_sha256) -> list:
    kl = ((res.get("inputs") or {}).get("klists") or {}).get("sha256")
    bad_t = [d["k"] for d in res.get("draws") or [] if d["type"] not in expect["kept_types"]]
    ok10 = (int(res.get("prefix", -1)) == int(expect["e4_prefix"]) and not bad_t and bool(klists_sha256)
            and kl == str(klists_sha256).lower())
    out = [("CC-10", ok10, {"prefix": res.get("prefix"), "not_kept": bad_t, "klists_sha256": kl,
                            "complete": (res.get("walk") or {}).get("complete")})]
    g = res["readings"]["graded"]
    dec = [d["decision"] for d in res["draws"] if d["decision"] is not None]
    n = sum(1 for x in dec if x in ("ACCEPT", "REJECT", "BAND_DEPENDENT", "MARGIN_DEPENDENT"))
    rl = res["relabel"]
    parts = rl["justified"] + rl["boundary"] + rl["not_justified"] + rl["pending"]
    ok11 = g["n"] == n and g["counts"]["REJECT"] == dec.count("REJECT") == rl["rejections"] == parts
    out.append(("CC-11", ok11, {"n": [g["n"], n], "REJECT": [g["counts"]["REJECT"], dec.count("REJECT"),
                                                              rl["rejections"], parts]}))
    return out


# -------------------------------------------------------------------------------------------- stage-1 CPU


def cpu_cell(c: dict, cpu) -> tuple:
    """S1-1 (TODO-10, D11) from the S1 counter's file as built: opsbench research/h3b_stage1.py count --at <cut-off>
    --json. Each of its steps has step, stage, built, done, failed, started, waiting and cpu_h; cpu_h sums the cpu_s
    of the step's built jobs' DONE.json files in the runner's output folder (courtesy_run.py: the job's whole process
    tree, its last attempt). The cell reads the sum of cpu_h over the stage-1 steps the cell names, and is scored only
    when every one of them finished: nothing waiting, every built job done (so no job failed or still running), and
    the steps the cell names built as many jobs as it says (E3 Y on 46 draws; W on 23 kept draws). So the sum is the
    CPU of each stage-1 job's finishing attempt: a retried job's earlier attempts (DONE.json moved aside) and attempts
    ended at a stop (no DONE.json) are not in it, nor any job the builder does not build (the operator's)."""
    if cpu is None:
        return "void", "an input is missing: no S1 counter file (h3b_stage1.py count)", None
    steps = cpu.get("steps")
    if not isinstance(steps, list):
        return "void", "a field is missing: the S1 counter's file has no steps", None
    s1 = {str(s.get("step")): s for s in steps if isinstance(s, dict) and s.get("stage") == "stage 1"}
    want = list(c["steps"])
    if sorted(s1) != sorted(want) or len(s1) != sum(1 for s in steps if isinstance(s, dict)
                                                    and s.get("stage") == "stage 1"):
        return "void", f"a field is missing: the counter's stage-1 steps are {sorted(s1)}, not {want}", None
    det = {st: {x: s1[st].get(x) for x in ("built", "done", "failed", "started", "cpu_h")} for st in want}
    open_ = [st for st in want if s1[st].get("waiting") or s1[st].get("done") != s1[st].get("built")]
    if open_:
        return "void", f"block not finished: stage-1 steps {open_} have a waiting item or a job not done", det
    short = {st: s1[st].get("built") for st, n in (c.get("built") or {}).items() if s1[st].get("built") != n}
    if short:
        return "void", (f"block not finished: jobs built {short}, not {c['built']} (E3 Y on the 46 draws; W on 23 "
                        f"kept draws, so with the replacements: OWNER-29's fallback voids it)"), det
    vals = [s1[st].get("cpu_h") for st in want]
    if any(isinstance(x, bool) or not isinstance(x, (int, float)) or not math.isfinite(x) or x < 0 for x in vals):
        return "void", "a quantity was not computed: a stage-1 step has no CPU-h", det
    h = float(sum(vals))
    return judge(h, h, c["band"], {"steps": det, "cpu_h": round(h, 2)})


# --------------------------------------------------------------------------------------------- score, report


def read_json(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def read_jsonl(path):
    with open(path, encoding="utf-8") as fh:
        return [json.loads(ln) for ln in fh if ln.strip()]


def score(cells: dict, mods: dict, e2=None, e3_rows=None, e3=None, e4=None, cpu=None, klists_sha256=None) -> tuple:
    """(cell results, construction checks). Each input may be None (its cells are then void)."""
    expect = cells["expect"]
    res, ccs = [], []
    OC = mods["outcomes"]
    ccs.append(("CC-1b", list(OC.KEPT_TYPES) == list(expect["kept_types"])
                and list(OC.VERSIONS) == list(expect["e3_versions"]), {"kept_types": list(OC.KEPT_TYPES)}))
    v2 = None
    if e2 is not None:
        v2 = E2View(e2, mods, expect)
        ccs += e2_checks(v2, expect, klists_sha256)
    if e3 is not None and e3_rows is not None:
        ccs += e3_checks(e3, e3_rows, mods, expect)
    if e4 is not None:
        ccs += e4_checks(e4, expect, klists_sha256)
    by_id = {}
    for c in cells["cells"]:
        kind = c["kind"]
        if kind == "e2_headline":
            continue
        if kind.startswith("e2_"):
            st = ("void", "no E2 output", None) if v2 is None else e2_cell(c, v2)
        elif kind == "e3_share":
            st = ("void", "no E3 output", None) if e3 is None or e3_rows is None else e3_cell(c, e3, e3_rows, mods)
        elif kind == "e4_rate":
            st = ("void", "no E4 output", None) if e4 is None else e4_cell(c, e4, expect)
        elif kind == "cpu":
            st = cpu_cell(c, cpu)
        else:
            raise Refused(f"unknown cell kind {kind!r}")
        by_id[c["id"]] = st
    for c in cells["cells"]:
        if c["kind"] == "e2_headline":
            parts = [by_id[p][0] for p in c["parts"]]
            st = "hit" if all(x == "hit" for x in parts) else ("miss" if "miss" in parts else "void")
            by_id[c["id"]] = (st, "" if st != "void" else "a part is void and none is a miss",
                              dict(zip(c["parts"], parts)))
    for c in cells["cells"]:
        st, why, det = by_id[c["id"]]
        res.append({"id": c["id"], "exp": c["exp"], "conf": c["conf"], "status": st, "why": why,
                    "predicted": c.get("predicted"), "band": c.get("band"), "detail": det,
                    "blind": c.get("blind", True)})
    return res, [{"id": i, "status": "pass" if ok else "fail", "detail": d} for i, ok, d in ccs]


def tally(res: list) -> dict:
    scored = [r for r in res if r["status"] in ("hit", "miss")]
    by = {b: [0, 0] for b in BANDS}
    for r in scored:
        b = by[band_of(r["conf"])]
        b[0] += r["status"] == "hit"
        b[1] += 1
    hits = sum(r["status"] == "hit" for r in scored)
    return {"hits": hits, "misses": len(scored) - hits, "scored": len(scored),
            "by_band": {b: f"{h} of {n}" for b, (h, n) in by.items()},
            "brier": None if not scored else round(sum((r["conf"] - (r["status"] == "hit")) ** 2 for r in scored)
                                                   / len(scored), 4),
            "expected_misses": round(sum(1 - r["conf"] for r in scored), 2),
            "void": [[r["id"], r["why"]] for r in res if r["status"] == "void"]}


def report(res: list, ccs: list) -> dict:
    out = {"all": tally(res), "without_non_blind": tally([r for r in res if r["blind"]]), "cells": res,
           "construction": ccs}
    hc = [r for r in res if r["id"] == HEADLINE_CELL]
    out["headline_cell_E2_1"] = hc[0]["status"] if hc else None
    s = [r for r in res if r["id"] == STRICT_CELL]
    out["strict_case_E2_1b"] = s[0]["status"] if s else None
    out["strict_case_E2_1b_unscored"] = (s[0]["detail"] or {}).get("unscored") if s else None
    h = [r for r in res if r["exp"] == "E2" and r["id"] == "E2-H"]
    out["headline_E2H"] = h[0]["status"] if h else None
    return out


def print_report(rep: dict, info: dict) -> None:
    for k, v in info.items():
        print(f"{k}: {v}")
    for r in rep["cells"]:
        d = r["detail"] or {}
        val = d.get("read", {k: v for k, v in d.items() if k.startswith("E2-")} or "-")
        print(f"{r['id']:7s} conf {r['conf']:.2f}  {r['status']:4s}  predicted {r['predicted']}; band {r['band']}; "
              f"read (low, high) {val} {r['why']}")
    for c in rep["construction"]:
        print(f"{c['id']:7s} {c['status']}")
    t = rep["all"]
    print(f"hits {t['hits']}, misses {t['misses']}, scored {t['scored']}, void {len(t['void'])}; by band {t['by_band']};"
          f" Brier {t['brier']}; expected misses {t['expected_misses']}")
    print(f"without non-blind cells: hits {rep['without_non_blind']['hits']} of {rep['without_non_blind']['scored']},"
          f" Brier {rep['without_non_blind']['brier']}")
    print(f"the headline cell ({HEADLINE_CELL}): {rep['headline_cell_E2_1']}")
    print(f"the strict case (cell {STRICT_CELL}: M1b in zones A and B), beside the headline cell: "
          f"{rep['strict_case_E2_1b']}")
    un = rep["strict_case_E2_1b_unscored"] or {}
    print(f"  unscored, (low, high): without near units {un.get('without_near_units')}; Y interior but the screen "
          f"rejected {un.get('Y_interior_screen_rejects')}")
    print(f"E2's three-part headline E2-H, beside the headline cell: {rep['headline_E2H']}")


def main_score(a) -> int:
    cells_path = a.cells
    cells = read_json(cells_path)
    try:
        mods, shas, bad = load_analysis(a.h3b_dir, cells["pins"], a.dev)
    except PinError as e:
        print(f"refused (exit 3): {e}")
        return 3
    except Refused as e:
        print(f"refused (exit 2): {e}")
        return 2
    try:
        e2 = read_json(a.e2) if a.e2 else None
        e3_rows = read_jsonl(a.e3_draws) if a.e3_draws else None
        e3 = read_json(a.e3) if a.e3 else None
        e4 = read_json(a.e4) if a.e4 else None
        cpu = read_json(a.cpu) if a.cpu else None
        res, ccs = score(cells, mods, e2, e3_rows, e3, e4, cpu, a.klists_sha256)
    except (Refused, KeyError, ValueError, OSError) as e:
        print(f"refused (exit 2): {type(e).__name__}: {e}")
        return 2
    ccs.insert(0, {"id": "CC-1", "status": "pass" if not bad else "fail", "detail": {"unpinned": bad}})
    rep = report(res, ccs)
    inputs = {p: (None if not getattr(a, p) else {"path": os.path.abspath(getattr(a, p)),
                                                   "sha256": sha256_file(getattr(a, p))})
              for p in ("e2", "e3_draws", "e3", "e4", "cpu")}
    rep["inputs"] = {"cells": {"path": os.path.abspath(cells_path), "sha256": sha256_file(cells_path)},
                     "scorer_sha256": sha256_file(os.path.abspath(__file__)), "analysis_sha256": shas,
                     "dev_unpinned": bool(bad), **inputs}
    print_report(rep, {"cells sha256": rep["inputs"]["cells"]["sha256"], "scorer sha256": rep["inputs"]["scorer_sha256"],
                       "analysis scripts": shas, "unpinned (development)": bad or "none"})
    if a.json_out:
        if os.path.exists(a.json_out):
            print(f"{a.json_out} exists: nothing is overwritten")
            return 2
        with open(a.json_out, "w", encoding="utf-8", newline="\n") as fh:
            json.dump(rep, fh, indent=1, sort_keys=True)
            fh.write("\n")
    return 0


# ----------------------------------------------------------------------------------------------------- selftest
# Fake outputs only: the analysis scripts' own analyse() runs on fake inputs, and its output is written as its CLI
# writes it. E2 uses dev-e2 k (14000-14999); E3 and E4 use development k in 11000-11999. Nothing is drawn or opened.

VF, FX = ("train", "valve_flow", [False]), ("train", "fixed", [False])
ST_DRIVE, ST_MIXED, ST_DOL = ("station", None, [True, True]), ("station", None, [True, False]), ("station", None,
                                                                                                  [False, False])
FAKE_KLISTS = "ab" * 32


def _wj(path, obj):
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        if isinstance(obj, list):
            fh.writelines(json.dumps(x, sort_keys=True) + "\n" for x in obj)
        else:
            json.dump(obj, fh, indent=1, sort_keys=True)
            fh.write("\n")
    return path


def _lab(OC, version, did, row, budget=False):
    """A fake labeller-record/1 whose Y row is row (outcomes' own test helper, version and budget set here)."""
    if row in OC.LABELS:
        rec = OC._lab("non_identifiable", label=row, did=did)
    elif row == "void":
        rec = OC._lab("absorbed", final="void", did=did)
    else:
        rec = OC._lab(row, did=did)
    rec["draw"]["version"] = version
    rec["settings"]["documented"]["budget"] = {"exhausted": bool(budget)}
    return rec


E2_KS = (14002, 14010, 14018, 14026, 14034, 14042)
E2_TYPES = {14002: "DOL train, fixed", 14010: "DOL train, valve_flow", 14018: "DOL train, valve_flow",
            14026: "DOL train, fixed", 14034: "DOL train, valve_flow", 14042: "DOL train, valve_flow"}


def fake_e2(mods, tmp, scenario):
    """The 'hit' design: the screen accepts every M1 unit and rejects M1b at 1 Hz on two draws and at 2 Hz on one
    more; the labeller is interior on M1 and M1b at 2 Hz on the two fixed draws and on k14018 (valve_flow); AV-min
    rejects both operators at 2 Hz on three of the four valve_flow draws and accepts the rest. Every draw's M1b
    thresholds put 1 Hz in zone B and 2 Hz in zone C, except k14018's (both doses in zone B), so E2-1b reads k14018's
    M1b at 2 Hz alone. 'miss': no M1 unit is interior, nor k14018's M1b. 'void': k14018's M1b at 2 Hz is undecided
    (budget)."""
    E2A, OC = mods["e2_analysis"], mods["outcomes"]
    ks = list(E2_KS) + [14050]  # 14050: its clean twin is rejected, so it is not admitted
    muts, scr, av, lab = [], [], [], []
    for k in ks:
        t = 2.5 if k == 14018 else 1.5
        for d in (1.0, 2.0):
            muts += [E2A._mut(k, "M1", d), E2A._mut(k, "M1b", d, 0.5, t)]
    rej1, rej2 = {14002, 14026}, {14002, 14026, 14010}
    interior = {14002, 14026, 14018}
    av_rej = {14010, 14018, 14034}
    for k in ks:
        scr.append(E2A._scr(k, "clean", k != 14050))
        if k == 14050:
            continue
        for d, name in ((1.0, "1"), (2.0, "2")):
            if scenario != "void":  # the void scenario skips every M1 screen (CC-4)
                scr.append(E2A._scr(k, f"M1_{name}", True))
            scr.append(E2A._scr(k, f"M1b_{name}", k not in (rej1 if d == 1.0 else rej2)))
            for op in ("M1", "M1b"):
                dec = "REJECT" if (d == 2.0 and k in av_rej) else "ACCEPT"
                av.append({"id": f"x/k{k}/{op}_{name}", "decision": dec, "reasons": []})
                row = "interior" if (d == 2.0 and k in interior) else "absorbed"
                if scenario == "miss" and (op == "M1" or k == 14018):
                    row = "absorbed"
                strict_unit = (k, op, d) == (14018, "M1b", 2.0)
                if scenario == "void" and strict_unit:
                    row = "undecided"
                lab.append(_lab(OC, "6613304", f"head/e2/k{k}/{op}_{name}", row,
                                budget=scenario == "void" and strict_unit))
        av.append({"id": f"x/k{k}/clean", "decision": "ACCEPT", "reasons": []})
        lab.append(_lab(OC, "6613304", f"head/e2/k{k}/clean", "absorbed"))
    # the E2 scope lines (plant fields per k) from which e2_analysis writes draw_types (TODO-27); the void scenario
    # gives none, so its output has no plant types
    scope = None if scenario == "void" else [
        E2A._scope(k, "valve_flow" if E2_TYPES.get(k) == "DOL train, valve_flow" else "fixed") for k in ks]
    res = E2A.analyse(muts, scr, av, lab, doses=(1.0, 2.0), order=list(ks), n_admit=6, scope_rows=scope)
    res["inputs"] = {"klists": {"path": "fake/KLISTS-H3B.json", "sha256": FAKE_KLISTS}}
    return _wj(os.path.join(tmp, f"e2-{scenario}.json"), res)


STRICT_THR = {14102: (2.5, 3.0, True), 14110: (0.8, 2.5, True), 14118: (0.2, 0.9, True), 14126: (0.8, 2.5, True),
              14134: (0.8, 2.5, True), 14142: (0.8, 2.5, False), 14150: (0.8, 2.5, True)}
STRICT_Y = {(14102, "M1b", 1.0), (14110, "M1b", 2.0), (14118, "M1b", 0.5), (14118, "M1b", 2.0), (14126, "M1", 1.0),
            (14118, "M1", 1.0), (14110, "M1", 0.5), (14142, "M1b", 1.0)}
STRICT_INFEASIBLE = (14134, "M1b", 1.0)


def fake_e2_strict(mods, tmp):
    """A fixture for E2-1b's reader, built by e2_analysis.analyse: seven admitted draws at 0.5, 1 and 2 Hz (so the dose
    filter has a dose to drop), every unit screen-accepted. Y is interior on eight units: k14102's M1b at 1 Hz (zone A)
    and k14110's at 2 Hz (zone B), which count; k14118's M1b at 0.5 Hz (zone B, a dose E2-1b leaves out) and at 2 Hz
    (zone C); three M1 units (another operator), k14126's at 1 Hz (zone B), k14118's at 1 Hz (zone C) and k14110's at
    0.5 Hz (zone A), which E2-1 counts, so that E2-1 filtered by zone or by dose would read fewer than 3; and k14142's
    M1b at 1 Hz (zone B, on a draw whose thresholds are not monotone). k14134's M1b at 1 Hz is infeasible. Every other
    unit is absorbed."""
    E2A, OC = mods["e2_analysis"], mods["outcomes"]
    muts, scr, lab = [], [], []
    for k, (p, t, mono) in STRICT_THR.items():
        scr.append(E2A._scr(k, "clean", True))
        lab.append(_lab(OC, "6613304", f"head/e2/k{k}/clean", "absorbed"))
        for d in (0.5, 1.0, 2.0):
            for op in ("M1", "M1b"):
                feasible = (k, op, d) != STRICT_INFEASIBLE
                muts.append(E2A._mut(k, op, d, p, t, mono, ok=feasible))
                if feasible:
                    scr.append(E2A._scr(k, f"{op}_{d:g}", True))
                    lab.append(_lab(OC, "6613304", f"head/e2/k{k}/{op}_{d:g}",
                                    "interior" if (k, op, d) in STRICT_Y else "absorbed"))
    res = E2A.analyse(muts, scr, (), lab, doses=(0.5, 1.0, 2.0), order=list(STRICT_THR), n_admit=len(STRICT_THR))
    res["inputs"] = {"klists": {"path": "fake/KLISTS-H3B.json", "sha256": FAKE_KLISTS}}
    return _wj(os.path.join(tmp, "e2-strict.json"), res)


def check_strict_reader(mods, tmp, cells, ok) -> None:
    """E2-1b's reader on fake_e2_strict: the zone, dose and operator filters, the infeasible and non-monotone units, its
    hit, miss and void readings, its two unscored readings, the zone labels that refuse, E2-1 on the same output, and
    CC-6's count by zone."""
    E2A = mods["e2_analysis"]
    path = fake_e2_strict(mods, tmp)
    by_id = {c["id"]: c for c in cells["cells"]}
    expect = cells["expect"]

    def edited(*edits):
        r = read_json(path)
        u = {(x["k"], x["op"], x["dose"]): x for x in r["units"]}
        for key, field, value in edits:
            u[key][field] = value
        return r

    def read(r, cid=STRICT_CELL):
        st, _why, det = e2_cell(by_id[cid], E2View(r, mods, expect))
        return st, None if det is None else det["read"]

    def unscored(r):
        _st, _why, det = e2_cell(by_id[STRICT_CELL], E2View(r, mods, expect))
        un = det["unscored"]
        return un["without_near_units"], un["Y_interior_screen_rejects"]

    def refuses(r, what):
        try:
            read(r)
        except Refused:
            return
        ok(False, f"E2-1b: {what} must refuse")

    base = read_json(path)
    u0 = {(x["k"], x["op"], x["dose"]): x for x in base["units"]}
    ok(base["thresholds_not_monotone"] == [14142] and STRICT_INFEASIBLE not in u0
       and [u0[(14102, "M1b", 1.0)]["zone"], u0[(14110, "M1b", 2.0)]["zone"], u0[(14118, "M1b", 0.5)]["zone"],
            u0[(14118, "M1b", 2.0)]["zone"], u0[(14126, "M1", 1.0)]["zone"], u0[(14118, "M1", 1.0)]["zone"],
            u0[(14110, "M1", 0.5)]["zone"]] == ["A", "B", "B", "C", "B", "C", "A"]
       and all(u0[x]["screen"] == "A" and u0[x]["labeller"] == "interior" for x in STRICT_Y),
       f"E2-1b fixture: zones, flags and units as built {[(x, u0[x]['zone']) for x in sorted(STRICT_Y)]}")
    ok(read(base) == ("hit", [2, 2]), f"E2-1b: zones A and B at 1 and 2 Hz only, M1b only: {read(base)}")
    ok(read(base, HEADLINE_CELL) == ("hit", [3, 3]), f"E2-1 on the same output: every zone (C too) and dose (0.5 Hz "
                                                     f"too), M1 only: {read(base, HEADLINE_CELL)}")
    ok(unscored(base) == ([2, 2], [0, 0]), f"E2-1b unscored on the fixture: {unscored(base)}")
    a, b = (14102, "M1b", 1.0), (14110, "M1b", 2.0)
    near = edited((b, "zone", "B (near, 0.02 Hz)"))
    ok(read(near) == ("hit", [2, 2]) and unscored(near)[0] == [1, 1],
       f"E2-1b: a near unit counts, and the unscored reading without near units leaves it out: {unscored(near)}")
    unk = edited((a, "labeller", "absorbed"), (b, "zone", E2A.NO_THRESHOLDS))
    ok(unscored(unk)[0] == [0, 1], "E2-1b unscored: an unknown zone counts in the high reading without near units")
    rj = edited((b, "screen", "R"))
    ok(read(rj) == ("hit", [1, 1]) and unscored(rj)[1] == [1, 1],
       f"E2-1b unscored: an interior unit the screen rejected: {unscored(rj)}")
    rn = edited((a, "labeller", "absorbed"), (b, "screen", None))
    ok(unscored(rn)[1] == [0, 1], "E2-1b unscored: a missing screen verdict counts in the high reading of the rejects")
    ok(read(edited((a, "labeller", "absorbed"), (b, "screen", "R"))) == ("miss", [0, 0]), "E2-1b: miss")
    ok(read(edited((a, "labeller", "absorbed"), (b, "labeller", "undecided"))) == ("void", [0, 1]),
       "E2-1b: an undecided row is unknown (void)")
    ok(read(edited((a, "labeller", "absorbed"), (b, "labeller", "void"))) == ("void", [0, 1]), "E2-1b: a void row")
    ok(read(edited((a, "labeller", "absorbed"), (b, "labeller", None))) == ("void", [0, 1]), "E2-1b: no record")
    ok(read(edited((a, "labeller", "absorbed"), (b, "screen", None))) == ("void", [0, 1]), "E2-1b: no screen verdict")
    ok(read(edited((a, "labeller", "absorbed"), (b, "zone", E2A.NO_THRESHOLDS))) == ("void", [0, 1]),
       "E2-1b: a unit whose zone is unknown counts in the high reading only")
    ok(read(edited((a, "labeller", "absorbed"), (b, "zone", "C, inside prior"))) == ("miss", [0, 0]),
       "E2-1b: zone C inside prior is left out")
    ok(read(edited((b, "zone", "B (near, 0.02 Hz)"))) == ("hit", [2, 2]), "E2-1b: a near mark keeps its zone")
    ok(read(edited((a, "labeller", "absorbed"), (b, "labeller", "absorbed"), ((14118, "M1b", 2.0), "zone", "B")))
       == ("hit", [1, 1]), "E2-1b: the 2 Hz unit of k14118 counts once its zone is B")
    one = read_json(path)
    one["doses"], one["units"] = [0.5, 1.0], [x for x in one["units"] if x["dose"] != 2.0]
    st, why, _ = e2_cell(by_id[STRICT_CELL], E2View(one, mods, expect))
    ok(st == "void" and "not in the E2 output" in why, f"E2-1b: a dose not run voids it ({st}, {why})")
    for lab in ("D", "B, inside prior", "A x", "B (near)", "B (near, 0.02 Hz) x", "", "C (thresholds not monotone: "
                "not counted)"):
        refuses(edited((a, "zone", lab)), f"the zone label {lab!r} (zone_label never writes it on a counted draw)")
    refuses(edited((a, "zone", None)), "a missing zone label")
    gone = read_json(path)
    del [x for x in gone["units"] if (x["k"], x["op"], x["dose"]) == a][0]["zone"]
    refuses(gone, "a unit without its zone field")
    ok(read(edited((a, "labeller", "absorbed"), (b, "zone", "C, inside prior (near, 0.01 Hz)"))) == ("miss", [0, 0]),
       "E2-1b: 'C, inside prior' with a near mark is read as C")
    cc = dict((i, s) for i, s, _d in e2_checks(E2View(base, mods, expect), expect, FAKE_KLISTS))
    ok(cc["CC-6"] is True, "CC-6 by operator and zone on the E2-1b fixture")
    bad = read_json(path)
    bad["counts_by_op_and_zone"]["M1b"]["B"]["Y_and_screen_accepts"] += 1
    cc = dict((i, s) for i, s, _d in e2_checks(E2View(bad, mods, expect), expect, FAKE_KLISTS))
    ok(cc["CC-6"] is False, "CC-6 fails when the count by zone differs from the units")


def fake_e3(mods, tmp, scenario):
    """23 subsample k (9 of kept types) and 14 replacements; X at 0bc65c2 on all 23, the frozen-tag row alone at HEAD
    on 6; the screen accepts 16 of 23 at both versions; Y interior at 0bc65c2 on 2; AV-min rejects 4 of the 23 kept."""
    E3A, OC = mods["e3_analyses"], mods["outcomes"]
    XW = E3A.XW
    old, head = OC.VERSIONS
    d = os.path.join(tmp, f"e3-{scenario}")
    os.makedirs(d)
    sub = [11000 + i for i in range(23)]
    kept_sub = set(sub[:9])
    plants = {}
    for i, k in enumerate(sub):
        plants[k] = (ST_DRIVE if i % 2 else VF) if k in kept_sub else (ST_MIXED, ST_DOL, FX)[i % 3]
    reps = [11100 + i for i in range(14)]
    for i, k in enumerate(reps):
        plants[k] = ST_DRIVE if i % 2 else VF
    sp = _wj(os.path.join(d, "SUBSAMPLE.json"), {"status": "ok", "sub": sub, "full_gate_k": sub[:5]})
    subr = E3A.read_subsample(sp, sha256_file(sp))
    scope = [{"cell": E3A.CELL, "k": k, "attempt": 0, "status": "ok", "archetype": a, "control": c, "drive": dr}
             for k, (a, c, dr) in plants.items()]
    rep_rows = [{"k": k, "replaces": k0} for k, k0 in zip(reps, sorted(set(sub) - kept_sub))]
    croot = os.path.join(d, "census")
    for v in (old, head):
        for k in sub + (reps if v == head else []):
            x = [("gold_rule", "rule_unstated")] if v == old else (
                [("input_boundary", "frozen_tag_truth_moves")] if k in sub[:6] else [])
            kd = os.path.join(croot, v, "F3_G-ind", f"k{k:05d}", "a000")
            os.makedirs(kd)
            a, c, dr = plants[k]
            _wj(os.path.join(kd, "census.json"), XW._rec(E3A.CELL, k, v, x, plant=(a, c, dr)))
    pairing = {v: [_wj(os.path.join(d, f"pair-{v}.jsonl"), [dict(r) for r in scope])] for v in (old, head)}
    acc = set(sub[:16])
    screens = {old: [_wj(os.path.join(d, "scr-old.jsonl"), [{"k": k, "accepted": k in acc, "rejections": []}
                                                             for k in sub])],
               head: [_wj(os.path.join(d, "scr-head.jsonl"), [{"k": k, "accepted": k in acc or k in reps,
                                                               "rejections": []} for k in sub + reps])]}
    lab = []
    y_old = {sub[9], sub[12]}
    for k in sub:
        row = "interior" if k in y_old else "absorbed"
        budget = False
        if scenario == "void" and k in (sub[1], sub[2]):  # 4 interior and 1 budget-undecided: 4/23 to 5/23
            row = "interior"
        if scenario == "void" and k == sub[4]:
            row, budget = "undecided", True
        lab.append(_lab(OC, old, f"{old}/e3/census_f3_g-ind_k{k}_a000", row, budget))
        hrow = "interior" if (scenario == "miss" and k in sub[:3]) else "absorbed"
        lab.append(_lab(OC, head, f"{head}/e3/census_f3_g-ind_k{k}_a000", hrow))
    for k in reps:
        lab.append(_lab(OC, head, f"{head}/e3/census_f3_g-ind_k{k}_a000", "absorbed"))
    kept_all = sorted(kept_sub) + reps
    av = [{"id": f"rep/k{k}", "k": k, "decision": "REJECT" if i < 4 else "ACCEPT",
           "reasons": [{"rule": "R2m"}] if i < 4 else []} for i, k in enumerate(kept_all)]
    avp = {head: [_wj(os.path.join(d, "av-head.jsonl"), av)]}
    # each decision at T_fit 1.25 (PREREG-H3B 6.4): a regrade line that reproduces its record and keeps its decision
    rg = _wj(os.path.join(d, "regrade.jsonl"), [
        {"id": r["id"], "k": r["k"], "decision_json": OC.decision_json(d, r), "reproduces": True,
         "t_fit": {"record": 1.5, "applied": OC.AVMIN_T_FIT}, "tol": {"source": "record"},
         "regraded": {"decision": r["decision"], "reasons": r["reasons"]}} for r in av])
    rows = E3A.assemble(subr, scope, rep_rows, pairing, [croot], screens, None, lab, avp, [rg])
    rp = _wj(os.path.join(tmp, f"E3-DRAWS-{scenario}.jsonl"), rows)
    res = E3A.analyse(read_jsonl(rp))
    return rp, _wj(os.path.join(tmp, f"e3-{scenario}.json"), res)


def fake_e4(mods, tmp, scenario):
    """70 frame rows: 60 kept draws (with 6 skipped rows), 11 REJECTs (1 justified, 3 borderline-R2m-only, 7 plain),
    the first 10 ACCEPTs labelled. 'miss': 25 REJECTs. 'void': the frame stops at 59 kept draws. 'listed' (TODO-10,
    D2): 12 REJECTs, none justified, 7 of them borderline-R2m-only (boundary), then 3 ERRORs (listed outcomes)."""
    E4A = mods["e4_analysis"]
    frame, av, lab = [], [], []
    k = 11000
    n_kept = 59 if scenario == "void" else 60
    n_rej = {"miss": 25, "listed": 12}.get(scenario, 11)
    n_err = 3 if scenario == "listed" else 0
    i_kept = 0
    while i_kept < n_kept:
        k += 1
        if k % 11 == 0:  # an excluded type, skipped and listed
            frame.append(E4A._frame_row(k, *FX))
            continue
        plant = VF if k % 2 else ST_DRIVE
        frame.append(E4A._frame_row(k, *plant))
        i_kept += 1
        arch, ctl = plant[0], plant[1]
        if i_kept <= n_rej:
            if scenario == "listed":
                reasons = [{"rule": "R2m", "borderline": True}] if i_kept <= 7 else [{"rule": "R2b"}]
                row = "absorbed"
            else:
                reasons = [{"rule": "R2m", "borderline": True}] if 2 <= i_kept <= 4 else [{"rule": "R2b"}]
                row = "interior" if i_kept == 1 else "absorbed"
            av.append(E4A._av(k, "REJECT", reasons, arch=arch, ctl=ctl))
            lab.append(E4A._lab(k, row))
        elif i_kept <= n_rej + n_err:
            av.append(E4A._av(k, "ERROR", arch=arch, ctl=ctl))
        else:
            av.append(E4A._av(k, "ACCEPT", arch=arch, ctl=ctl))
            if i_kept <= n_rej + n_err + 10:
                lab.append(E4A._lab(k, "absorbed"))
    res = E4A.analyse(frame, av, lab, prefix=60)
    res["inputs"] = {"klists": {"path": "fake/KLISTS-H3B.json", "sha256": FAKE_KLISTS}}
    return _wj(os.path.join(tmp, f"e4-{scenario}.json"), res)


EXPECT_STATUS = {
    "hit": {c: "hit" for c in ("E2-H", "E2-1", "E2-1b", "E2-2", "E2-3", "E2-4", "E2-O1", "E2-O2", "E2-O3", "E2-O4",
                               "E2-O5", "E2-O6", "E2-O7", "E2-O8", "E2-O9", "E2-O10", "E2-O11", "E3-X0", "E3-XH",
                               "E3-XHn", "E3-Y0", "E3-YH", "E3-Z0", "E3-ZH", "E3-WH", "E4-1", "E4-2", "E4-3",
                               "S1-1")},
    "miss": {"E2-H": "miss", "E2-1": "miss", "E2-1b": "miss", "E2-2": "hit", "E2-O5": "miss", "E2-O7": "hit",
             "E3-YH": "miss", "E3-Y0": "hit", "E4-1": "miss", "E4-2": "miss", "E4-3": "hit", "S1-1": "miss"},
    "void": {"E2-H": "void", "E2-1": "void", "E2-1b": "void", "E2-3": "void", "E2-4": "void", "E2-O1": "void",
             "E2-O8": "void", "E2-O2": "hit", "E3-Y0": "void", "E3-YH": "hit", "E4-1": "void", "E4-2": "void",
             "E4-3": "void", "S1-1": "void"},
}
EXPECT_CC = {"hit": {}, "miss": {}, "void": {"CC-4": "fail", "CC-5": "fail", "CC-6": "pass", "CC-10": "pass"}}

_U, _F, _T = None, False, True
FIRED_BY_CASES = (  # (a draw's series, the clean twin at 0; d; fired_by; what)
    ([(0.0, _F), (1.0, _F), (2.0, _T)], 1.0, False, "an onset in (1, 2], not fired by 1 Hz"),
    ([(0.0, _F), (1.0, _F), (2.0, _T)], 2.0, True, "an onset in (1, 2], fired by 2 Hz"),
    ([(0.0, _F), (1.0, _F), (2.0, _F)], 2.0, False, "right-censored, every unit known"),
    ([(0.0, _F), (1.0, _F), (2.0, _U)], 2.0, None, "right-censored, 2 Hz unknown"),
    ([(0.0, _F), (1.0, _F), (2.0, _U)], 1.0, False, "known not fired by 1 Hz, 2 Hz unknown"),
    ([(0.0, _U), (1.0, _U), (2.0, _T)], 1.0, None, "left-open"),
    ([(0.0, _T), (1.0, _F)], 1.0, True, "fires on the clean twin"),
    ([(0.0, _F), (1.0, _U), (2.0, _T)], 1.0, None, "1 Hz unknown"),
    ([(0.0, _F), (1.0, _U), (2.0, _F)], 2.0, None, "D1: 1 Hz unknown, below a known non-fire at 2 Hz"),
    ([(0.0, _U), (1.0, _F), (2.0, _T)], 1.0, None, "D1: the clean twin unknown, below a known non-fire at 1 Hz"),
    ([(0.0, _U), (1.0, _F), (2.0, _F)], 2.0, None, "D1: the clean twin unknown, the rest known not fired"),
    ([(0.0, _F), (1.0, _T), (2.0, _F)], 2.0, True, "not monotone: a fire at 1 Hz is a fire by 2 Hz"),
    ([(0.0, _F), (2.0, _F)], 1.0, False, "an infeasible 1 Hz unit is not in the series"),
    ([(0.0, _U)], 1.0, None, "nothing known"),
)


def fake_count(total_h, edits=None) -> dict:
    """The S1 counter's file as opsbench research/h3b_stage1.py count writes it (the fields cpu_cell reads), with every
    stage-1 step finished and total_h split over the five steps; a stage-2 step beside them, which no cell reads.
    edits: {step: {field: value}}."""
    share = {"S1.1": 0.26, "S1.2": 0.09, "S1.3": 0.33, "S1.4": 0.27, "S1.5": 0.05}
    built = {"S1.1": 46, "S1.2": 16, "S1.3": 95, "S1.4": 140, "S1.5": 23}
    steps = [{"step": st, "stage": "stage 1", "built": built[st], "done": built[st], "failed": 0, "started": 0,
              "waiting": [], "cpu_h": total_h * share[st]} for st in share]
    steps.append({"step": "S2.2", "stage": "stage 2", "built": 2, "done": 2, "failed": 0, "started": 0, "waiting": [],
                  "cpu_h": 40.0})
    for s in steps:
        s.update((edits or {}).get(s["step"], {}))
    return {"at": "2026-11-02T11:00:00Z", "steps": steps}


def check_todo10_fixtures(mods, work, cells, ok) -> None:
    """The fixes of the second agent's check (TODO-10), each on a fixture: D1 (fired_by with an unknown unit below
    the onset, the clean twin's included, through the E2 cells), D2 (E4-3's high reading with listed outcomes), D4
    (E3-WH on a kept set short of 23 k) and D11 (S1-1 from the counter's file as built)."""
    by_id = {c["id"]: c for c in cells["cells"]}
    expect = cells["expect"]

    # D1 on the hit scenario's E2 output: each edit leaves the old rule's reading a hit and makes the cell void
    def e2_read(edits, cid):
        r = read_json(os.path.join(work, "e2-hit.json"))
        u = {(x["k"], x["op"], x["dose"]): x for x in r["units"]}
        for key, field, value in edits:
            u[key][field] = value
        st, _why, det = e2_cell(by_id[cid], E2View(r, mods, expect))
        return st, None if det is None else det["read"]

    ok(e2_read([], "E2-O4") == ("hit", [0, 0]), f"D1: E2-O4 on the hit output {e2_read([], 'E2-O4')}")
    got = e2_read([((k, "clean", 0.0), "labeller", "undecided") for k in (14002, 14010)], "E2-O4")
    ok(got == ("void", [0, 2]), f"D1: two clean twins undecided make E2-O4 (labeller, M1 by 1 Hz) unknown: {got}")
    ok(e2_read([], "E2-O5") == ("hit", [3, 3]), f"D1: E2-O5 on the hit output {e2_read([], 'E2-O5')}")
    got = e2_read([((14010, "M1", 1.0), "labeller", "void")], "E2-O5")
    ok(got == ("void", [3, 4]), f"D1: a void row at 1 Hz below a known non-fire at 2 Hz is unknown (E2-O5): {got}")
    ok(e2_read([], "E2-O8") == ("hit", [0, 0]), f"D1: E2-O8 on the hit output {e2_read([], 'E2-O8')}")
    got = e2_read([((k, "clean", 0.0), "avmin", "BAND_DEPENDENT") for k in (14010, 14018, 14034, 14042)], "E2-O8")
    ok(got == ("void", [0, 1.0]), f"D1: AV-min's clean twins unknown make E2-O8 (by 1 Hz) unknown: {got}")
    # an infeasible unit is left out of the series (as e2_analysis does), not read as unknown
    sv = E2View(read_json(fake_e2_strict(mods, work)), mods, expect)
    ser = sv.series(14134, "M1b", "screen")
    ok((14134, "M1b", 1.0) in sv.infeasible and [d for d, _f in ser] == [0.0, 0.5, 2.0]
       and fired_by(ser, 1.0) is False, f"D1: the infeasible unit k14134 M1b 1 Hz is not in the series {ser}")

    # D2: 57 decided draws and 3 listed (ERROR); 12 REJECTs, 7 of them boundary (borderline R2m alone)
    e4 = read_json(fake_e4(mods, work, "listed"))
    g, rl = e4["readings"]["graded"], e4["relabel"]
    ok((g["n"], g["listed_outcomes"], g["counts"]["REJECT"], rl["boundary"], rl["justified"], rl["pending"])
       == (57, 3, 12, 7, 0, 0), f"D2 fixture as built: {g['n']}, {g['listed_outcomes']}, {rl}")
    st, _why, det = e4_cell(by_id["E4-3"], e4, expect)
    ok(st == "void" and det["read"] == [round(7 / 60, 4), round(10 / 60, 4)],
       f"D2: E4-3's high reading counts the listed outcomes as possible boundary rejections, (b + p + listed) / "
       f"(n + listed): {st} {det['read']} (the old (b + p) / n gave 0.1228, a hit)")
    for cid, want in (("E4-1", [0.2, 0.25]), ("E4-2", [0.2, 0.25])):
        st, _why, det = e4_cell(by_id[cid], e4, expect)
        ok(st == "hit" and det["read"] == want, f"D2 fixture: {cid} {st} {det['read']}")

    # D4: E3-WH on the hit scenario's rows without the replacements (OWNER-29's fallback), and with them pending
    E3A = mods["e3_analyses"]
    rows = read_jsonl(os.path.join(work, "E3-DRAWS-hit.jsonl"))
    short = [r for r in rows if r["replaces"] is None]
    st, why, det = e3_cell(by_id["E3-WH"], E3A.analyse(short), short, mods)
    ok(st == "void" and "holds 9 k, not 23" in why, f"D4: E3-WH on 9 kept draws is void: {st} {why} {det}")
    pend = [dict(r, w=None) if r["replaces"] is not None else r for r in rows]
    st, why, det = e3_cell(by_id["E3-WH"], E3A.analyse(pend), pend, mods)
    ok(st == "void" and det["read"] == [round(4 / 23, 4), round(18 / 23, 4)],
       f"D4: the replacements' W pending counts both ways: {st} {det}")

    # D11: S1-1 from the counter's file as built
    def s1(cpu):
        return cpu_cell(by_id["S1-1"], cpu)

    st, _why, det = s1(fake_count(75.0))
    ok(st == "hit" and det["cpu_h"] == 75.0, f"D11: S1-1 sums the stage-1 steps only (stage 2 left out): {st} {det}")
    ok(s1(fake_count(50.0))[0] == "miss" and s1(fake_count(110.0))[0] == "miss", "D11: S1-1 misses")
    for what, cpu, part in (
            ("no file", None, "input is missing"),
            ("the old format", {"stage1_cpu_s": 75 * 3600.0}, "no steps"),
            ("a step missing", dict(fake_count(75.0), steps=[s for s in fake_count(75.0)["steps"]
                                                             if s["step"] != "S1.3"]), "not ['S1.1'"),
            ("a waiting item", fake_count(75.0, {"S1.1": {"waiting": ["no E3 draws manifest yet"]}}), "S1.1"),
            ("a failed job", fake_count(75.0, {"S1.4": {"done": 139, "failed": 1}}), "S1.4"),
            ("a job ended at the cut-off", fake_count(75.0, {"S1.3": {"done": 94, "started": 1}}), "S1.3"),
            ("OWNER-29's fallback: W on 7 draws, no replacement Y",
             fake_count(65.0, {"S1.2": {"built": 0, "done": 0}, "S1.5": {"built": 7, "done": 7}}), "'S1.5': 7"),
            ("E3 Y on fewer draws", fake_count(75.0, {"S1.1": {"built": 40, "done": 40}}), "'S1.1': 40"),
            ("no CPU-h", fake_count(75.0, {"S1.2": {"cpu_h": None}}), "not computed")):
        st, why, _det = s1(cpu)
        ok(st == "void" and part in why, f"D11: S1-1 with {what} is void: {st} {why}")


def selftest(h3b_dir: str, tmp=None) -> int:
    fails = []

    def ok(cond, msg):
        if not cond:
            fails.append(msg)

    # 1. the small rules
    ok(decide(1, 1, [1, None]) == "hit" and decide(0, 0, [1, None]) == "miss" and decide(0, 2, [1, None]) == "void",
       "decide on an open band")
    ok(decide(0.3, 0.3, [0.08, 0.30]) == "hit" and decide(0.31, 0.4, [0.08, 0.30]) == "miss", "decide edges")
    ok(decide(0.2, 0.35, [0.08, 0.30]) == "void", "decide straddle")
    ok(band_of(0.6) == "<=0.6" and band_of(0.65) == "0.65-0.75" and band_of(0.75) == "0.65-0.75"
       and band_of(0.8) == ">=0.8", "confidence bands")
    for series, d, want, what in FIRED_BY_CASES:
        ok(fired_by(series, d) is want, f"fired_by, {what}: {series} by {d} Hz is {fired_by(series, d)}, not {want}")
    t = tally([{"id": "a", "conf": 0.8, "status": "hit", "why": ""}, {"id": "b", "conf": 0.6, "status": "miss",
                                                                      "why": ""},
               {"id": "c", "conf": 0.7, "status": "void", "why": "x"}])
    ok(t["hits"] == 1 and t["scored"] == 2 and abs(t["brier"] - (0.04 + 0.36) / 2) < 1e-9
       and t["by_band"] == {"<=0.6": "0 of 1", "0.65-0.75": "0 of 0", ">=0.8": "1 of 1"} and t["void"] == [["c", "x"]],
       f"tally {t}")

    # 2. the cells file and the pins
    cells = read_json(CELLS)
    ids = [c["id"] for c in cells["cells"]]
    ok(len(ids) == len(set(ids)) == 29, f"29 distinct cells, found {len(ids)}")
    ok([c["id"] for c in cells["cells"] if c.get("headline_cell")] == [HEADLINE_CELL],
       f"the cells file flags {HEADLINE_CELL} alone as the headline cell")
    st_c = [c for c in cells["cells"] if c.get("strict")]
    ok([c["id"] for c in st_c] == [STRICT_CELL] and st_c[0]["kind"] == "e2_yz" and st_c[0]["op"] == "M1b"
       and st_c[0]["zones"] == ["A", "B"] and st_c[0]["doses"] == [1.0, 2.0] and st_c[0]["band"] == [1, None]
       and not st_c[0].get("headline_cell"),
       f"the cells file flags {STRICT_CELL} alone as the strict case, beside the headline cell")
    ok(all(0 < c["conf"] < 1 and abs(round(c["conf"] * 20) - c["conf"] * 20) < 1e-9 for c in cells["cells"]),
       "confidences in steps of 0.05")
    for c in cells["cells"]:
        if "band" in c:
            lo, hi = band_edges(c["band"])
            ok(lo <= hi, f"{c['id']}: band {c['band']}")
    try:
        mods, _shas, bad = load_analysis(h3b_dir, cells["pins"])
    except (PinError, Refused) as e:
        print(f"score_h3b selftest: FAIL (cannot load the pinned analysis scripts: {e})")
        return 1
    ok(not bad, "pins")
    wrong = dict(cells["pins"], **{"e4_analysis.py": "0" * 64})
    try:
        load_analysis(h3b_dir, wrong)
        ok(False, "a wrong pin must refuse")
    except PinError:
        pass
    ok(load_analysis(h3b_dir, wrong, dev=True)[2] != {}, "--dev reports the unpinned file")
    for series, d, _want, what in FIRED_BY_CASES:  # 'fired' is e2_analysis.onset's upper end being d or less
        on = mods["e2_analysis"].onset(series)
        ok((fired_by(series, d) is True) == (on["kind"] != "unknown" and on["hi"] <= d),
           f"fired_by and e2_analysis.onset disagree on 'fired', {what}: {on}")

    # 3. three scenarios on fake outputs written by the analysis scripts themselves
    base = tmp or tempfile.mkdtemp(prefix="score-h3b-selftest-")
    work = os.path.join(base, "score-h3b")
    if os.path.exists(work):
        shutil.rmtree(work)
    os.makedirs(work)
    for scen in ("hit", "miss", "void"):
        e2p = fake_e2(mods, work, scen)
        e3d, e3p = fake_e3(mods, work, scen)
        e4p = fake_e4(mods, work, scen)
        cpu = None if scen == "void" else fake_count(120.0 if scen == "miss" else 75.0)
        res, ccs = score(cells, mods, read_json(e2p), read_jsonl(e3d), read_json(e3p), read_json(e4p), cpu,
                         FAKE_KLISTS)
        st = {r["id"]: r["status"] for r in res}
        for cid, want in EXPECT_STATUS[scen].items():
            ok(st[cid] == want, f"{scen}: {cid} is {st[cid]}, expected {want} "
                                f"({next(r['detail'] for r in res if r['id'] == cid)})")
        cst = {c["id"]: c["status"] for c in ccs}
        want_cc = EXPECT_CC[scen] or {c: "pass" for c in cst}
        for cid, want in want_cc.items():
            ok(cst.get(cid) == want, f"{scen}: {cid} is {cst.get(cid)}, expected {want}")
        if scen == "hit":
            rep = report(res, ccs)
            exp_brier = sum((1 - c["conf"]) ** 2 for c in cells["cells"]) / len(cells["cells"])
            ok(rep["all"]["hits"] == len(cells["cells"]) and abs(rep["all"]["brier"] - round(exp_brier, 4)) < 1e-9
               and rep["headline_cell_E2_1"] == "hit" and rep["strict_case_E2_1b"] == "hit"
               and rep["headline_E2H"] == "hit"
               and rep["strict_case_E2_1b_unscored"] == {"without_near_units": [1, 1],
                                                         "Y_interior_screen_rejects": [0, 0]},
               f"hit tally {rep['all']}; E2-1b unscored {rep['strict_case_E2_1b_unscored']}")
            print(f"selftest, hit scenario: {rep['all']['hits']} of {rep['all']['scored']} hits, Brier "
                  f"{rep['all']['brier']}, expected misses {rep['all']['expected_misses']}")
        if scen == "void":
            print(f"selftest, void scenario: {sum(1 for r in res if r['status'] == 'void')} void cells")
    # 3b. E2-1b's reader on its own fixture (zones, doses, operator; hit, miss and void; CC-6 by zone)
    n_fail = len(fails)
    check_strict_reader(mods, work, cells, ok)
    print(f"selftest, E2-1b reader fixture: {'OK' if len(fails) == n_fail else 'FAIL'}")
    # 3c. the fixes of the second agent's check (TODO-10): D1, D2, D4 and D11, each on a fixture
    n_fail = len(fails)
    check_todo10_fixtures(mods, work, cells, ok)
    print(f"selftest, TODO-10 fixtures (D1 fired_by, D2 E4-3's high reading, D4 E3-WH's kept set, D11 S1-1 from the "
          f"counter): {'OK' if len(fails) == n_fail else 'FAIL'}")
    # 4. the CLI on the hit scenario: exit 0, and a pin mismatch exits 3
    args = ["score", "--h3b-dir", h3b_dir, "--e2", os.path.join(work, "e2-hit.json"), "--e3-draws",
            os.path.join(work, "E3-DRAWS-hit.jsonl"), "--e3", os.path.join(work, "e3-hit.json"), "--e4",
            os.path.join(work, "e4-hit.json"), "--klists-sha256", FAKE_KLISTS, "--json-out",
            os.path.join(work, "score-hit.json")]
    ok(main(args) == 0 and os.path.exists(os.path.join(work, "score-hit.json")), "the CLI scores the hit scenario")
    bad_cells = os.path.join(work, "cells-bad-pin.json")
    _wj(bad_cells, dict(cells, pins=wrong))
    ok(main(args[:-2] + ["--cells", bad_cells]) == 3, "the CLI refuses a pin mismatch with exit 3")
    if not tmp:
        shutil.rmtree(base, ignore_errors=True)
    if fails:
        print(f"score_h3b selftest: FAIL ({len(fails)})")
        for f in fails:
            print("  -", f)
        return 1
    print("score_h3b selftest: OK (rules, pins, three fake-output scenarios built by the analysis scripts, E2-1b's "
          "reader fixture, the TODO-10 fixtures, CLI)")
    return 0


# ---------------------------------------------------------------------------------------------------------- CLI


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    a = sp.add_parser("score")
    a.add_argument("--cells", default=CELLS)
    a.add_argument("--h3b-dir", default=HERE)
    a.add_argument("--e2", default=None)
    a.add_argument("--e3-draws", default=None)
    a.add_argument("--e3", default=None)
    a.add_argument("--e4", default=None)
    a.add_argument("--cpu", default=None)
    a.add_argument("--klists-sha256", default=None)
    a.add_argument("--json-out", default=None)
    a.add_argument("--dev", action="store_true", help="development: score with unpinned analysis scripts, marked")
    a = sp.add_parser("selftest")
    a.add_argument("--h3b-dir", default=HERE)
    a.add_argument("--tmp", default=None)
    a = ap.parse_args(argv)
    if a.cmd == "selftest":
        return selftest(a.h3b_dir, a.tmp)
    return main_score(a)


if __name__ == "__main__":
    sys.exit(main())
