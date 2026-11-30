# ruff: noqa: PIE808 (cp() below is a verbatim, hash-checked copy, so its range(0, k + 1) stays)
"""H3b: the per-draw readings that the E2, E3 and E4 analyses share (work plan E2g, E3c, E4d).

Standard library only. It reads records and runs nothing: no draw, no labeller, no AV-min decide.

What it holds:
- cp(k, n): the exact (Clopper-Pearson) two-sided 95 % interval, rounded to 3 decimals. A verbatim copy of cp() in
  paper/canon_numbers.py, lines 212-223 at b7f77a0 (work plan E4d: "reuse cp() from paper/canon_numbers.py:212").
  That file is not imported: at import time it reads run folders that H3b agents may not open. The selftest finds
  the function in the source as text, checks its SHA-256 against CP_SHA256 and checks that the copy here is the same
  text.
- plant_type(plant): the five plant types of the AV-min precondition, from SCOPE-H3A's plant fields (archetype,
  control, drive per unit). A verbatim copy of plant_type() in
  pilots/predictions-avmin-h3b-calibration-2026-10-17/precondition_read.py, lines 105-119 at b456c85, checked the
  same way. KEPT_TYPES are the two types the precondition kept (OD29, taken 2026-10-19; RESULTS-AVMIN-H3B-A8 9.1).
- y_reading(record): Y, from one labeller record (schema labeller-record/1).
- w_reading(row): W, from one AV-min harness results row (research/avmin_harness.py results.jsonl).
- at_t_fit(row, line) and read_avmin(paths, regrade_paths): AV-min's decision at T_fit 1.25, from the regrade lines
  (below); e2_analysis.py's collect, e3_analyses.py and e4_analysis.py read every AV-min row through them.
- z_reading(row): Z, from one screen row (the acceptance screen's output, as the M1/M1b pilot's screens.jsonl).

Y (draft constants, H3b work plan L10, OD23 and OD25; final at the H3b freeze):
- The record's documented setting with overrides dol_band 0.05 and slip print and open rows A(a) (OD3 rule "A(a)
  only"); a record of another setting is refused unless the caller names it (development records only).
- The class is read before the leak step (class_V_int), at the primary margin power_0.10; a final class
  rescued_by_leak is flagged and reported apart, never changing Y.
- An NI class is split by the threshold label of the primary reading at that margin and the hi bracket
  (settings.<s>.labels["primary/power_0.10:hi"]): interior is Y; threshold_tie, near_threshold, gold_near_threshold
  and undecided are boundary cases (VALIDITY-FRAMEWORK 4). An NI margin with no label recorded is undecided, flagged.
- non_identifiable(tol_dependent) is its own boundary row, tol_dependent. absorbed and both misfit classes are not Y,
  each its own row: a misfit is bounded by the families searched and is not a certificate (STUDY-PLAN 2).
- A margin whose final class is void (a failing certificate) is the row void: not Y and not "not Y". The analyses
  treat it as H3a 5.9.1 treats a census error.
- E4 also reports the row "AV-min's world" (TODO-28): the same rule at the main reading's label (Y_AVMIN_READING,
  labels["main/power_0.10:hi"]). The main reading keeps the forced (1f) rows that AV-min's worlds enter by
  (--stage1-also); the primary reading drops them. Main also leaves out the primary reading's parsimony rule, so the
  row is the main reading, which includes AV-min's worlds. It is reported apart and never changes Y.

W (AV-min's own outcomes; AVMIN.md 17k):
- REJECT is W = 1 and ACCEPT is W = 0. BAND_DEPENDENT and MARGIN_DEPENDENT are reported apart, never pooled; ERROR,
  NEEDS_RERUN, OUT_OF_SCOPE and NO_RECORD are listed.
- AV-min's boundary reasons (VALIDITY-FRAMEWORK 4): a borderline R2m (the reason carries borderline true) and a twin
  tie (an R3 whose competitor is a threshold twin, written [sub:...] or [present:...] in the reason). A REJECT is
  boundary_only when every reason it has is one of these.
- The floor reading (owner decision 2026-10-12, OD22): where the gold's tol is the gate's, the record's floor_reading
  gives the floor's decision; elsewhere the record's own decision is the floor's (an R2b there is provisional).
- r2b_only: a REJECT whose every reason is R2b (OD22: W and E4 are also reported without them).

AV-min's decision at T_fit 1.25 (PREREG-H3B 6.4 and 6.7: every reported AV-min decision is graded at 1.25 by
research/avmin_regrade.py --t-fit 1.25; the decide's own default is 1.5). at_t_fit reads one results row with the
regrade line of its decision.json, as research/h3b_stage1.py reads E4's decisions:
- an OUT_OF_SCOPE row stands as written (it was not sent to AV-min);
- a row with no regrade line is left out, "awaiting the regrade at T_fit 1.25": it is never counted with the decide's
  own decision, unless the caller passes own_t_fit (development only);
- a line whose applied T_fit is not 1.25 holds the row, and so does a line that does not reproduce its record; a line
  whose id is not the row's is refused;
- a line that reproduces its record gives the decision and reasons (the recorded decision is kept as
  decision_as_recorded). A gate or explicit tol in the line replaces the row's tol_source (the recorded one is kept as
  tol_source_as_recorded), the line's floor reading and accepted_under_grader_tol replace the row's (a line without
  them leaves none: the harness writes none where the tol is not the gate's), and provisional_R2b is set again as the
  harness sets it (an R2b reason at the floor tol);
- a line of a record with no readings (reproduces null: R0, R4, ERROR) leaves the record's own decision.
The line of a row is found by its decision.json, <the folder of the row's results.jsonl>/<id, / as __>/decision.json,
as the harness writes it and avmin_regrade.py finds it. t_fit_source says how each kept row was read.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
from math import comb

HERE = os.path.dirname(os.path.abspath(__file__))
PAPER = os.path.normpath(os.path.join(HERE, os.pardir))
OPSBENCH = os.path.normpath(os.path.join(PAPER, os.pardir))

CP_SOURCE = os.path.join(PAPER, "canon_numbers.py")
CP_SHA256 = "2a2ad35e1ac603413ddaf65a0b3c3ec26260700b2feaabcb26a3784f12d0c4a4"  # lines 212-223 at b7f77a0
PT_SOURCE = os.path.join(OPSBENCH, "pilots", "predictions-avmin-h3b-calibration-2026-10-17", "precondition_read.py")
PT_SHA256 = "3144770892442c82fd493ac20d7be39123a75e8d97de399cce3b723e6ef5d892"  # lines 105-119 at b456c85

VERSIONS = ("0bc65c2", "6613304")  # H3a 5.1: the old version and HEAD
DEV_K_MIN = 10000  # development census k start here (PREREG-H3A 3.3.1)


# ------------------------------------------------------------------------------------- copies (checked by hash)


def cp(k: int, n: int) -> list[float]:
    """Exact (Clopper-Pearson) 95 % interval, by bisection."""
    def tail(p, lo):
        return sum(comb(n, i) * p**i * (1 - p)**(n - i) for i in (range(k, n + 1) if lo else range(0, k + 1)))
    def solve(f, target, up):
        a, b = 0.0, 1.0
        for _ in range(60):
            mid = (a + b) / 2
            a, b = (mid, b) if (f(mid) < target) == up else (a, mid)
        return (a + b) / 2
    return [0.0 if k == 0 else round(solve(lambda q: tail(q, True), 0.025, True), 3),
            1.0 if k == n else round(solve(lambda q: tail(q, False), 0.025, False), 3)]


TYPES = ("station, every pump on a drive", "station, mixed", "station, every pump DOL", "DOL train, fixed",
         "DOL train, valve_flow")
KEPT_TYPES = (TYPES[0], TYPES[4])  # OD29 (2026-10-19): the precondition kept these two; the other three are excluded


class Refused(Exception):
    pass


def plant_type(plant):
    """One of TYPES from SCOPE-H3A's plant fields (archetype, control, drive per unit); None for a drive train or a
    vfd_flow train (unsupported: R0 in this build, never counted)."""
    arch, ctl, drive = plant.get("archetype"), plant.get("control"), list(plant.get("drive") or [])
    if arch == "station":
        if drive and all(drive):
            return TYPES[0]
        if any(drive):
            return TYPES[1]
        return TYPES[2]
    if arch == "train":
        if any(drive) or ctl == "vfd_flow":
            return None
        return TYPES[3] if ctl == "fixed" else (TYPES[4] if ctl == "valve_flow" else None)
    raise Refused(f"archetype {arch!r} is not a calibration archetype")


def function_text(text: str, name: str) -> str:
    """A top-level function's lines, from its def line to its last non-blank indented line, each with its LF (the
    line-range convention of PREREG-H3A 5.2.1)."""
    lines = text.split("\n")
    start = next((i for i, ln in enumerate(lines) if ln.startswith(f"def {name}(")), None)
    if start is None:
        raise ValueError(f"no top-level def {name}( found")
    end = start + 1
    while end < len(lines) and (not lines[end].strip() or lines[end][:1] in (" ", "\t")):
        end += 1
    while not lines[end - 1].strip():
        end -= 1
    return "".join(ln + "\n" for ln in lines[start:end])


def check_copy(source: str, name: str, want_sha256: str) -> dict:
    """The source function's SHA-256 and whether this file's copy is the same text. The source is read as text and
    never run."""
    with open(source, "rb") as fh:
        src = function_text(fh.read().decode("utf-8"), name)
    with open(os.path.abspath(__file__), "rb") as fh:
        mine = function_text(fh.read().decode("utf-8").replace("\r\n", "\n"), name)
    got = hashlib.sha256(src.encode("utf-8")).hexdigest()
    return {"source": source, "sha256": got, "pinned": got == want_sha256, "copy_identical": src == mine}


# ------------------------------------------------------------------------------------------------- small helpers


def read_jsonl(path: str) -> list:
    with open(path, encoding="utf-8") as fh:
        return [json.loads(ln) for ln in fh if ln.strip()]


def rate(k: int, n: int) -> dict:
    """A count, its share and its exact interval; n = 0 gives no share."""
    if n == 0:
        return {"k": k, "n": 0, "share": None, "ci95_cp": None}
    return {"k": k, "n": n, "share": k / n, "ci95_cp": cp(k, n)}


def version_of(v) -> str:
    """'0bc65c2' or '6613304' when the string names one of the two versions; the string itself otherwise
    (development records name other commits)."""
    s = str(v or "")
    for x in VERSIONS:
        if s.startswith(x):
            return x
    return s


K_RE = re.compile(r"(?:^|[/\\_])k(\d+)(?=$|[/\\_.])")
OP_RE = re.compile(r"(?:^|[/\\])(clean|M1b|M1|M8)(?:_([0-9]+(?:\.[0-9]+)?))?(?:\.pkl)?$")


def k_of(text: str):
    """The census k a draw id or path names (k<digits> between separators), or None."""
    m = K_RE.findall(str(text or ""))
    return int(m[-1]) if m else None


def op_dose_of(text: str):
    """(op, dose) from an E2 id or pickle path ending clean, M1_<d>, M1b_<d> or M8_<d>; (None, None) otherwise. The
    clean twin is dose 0."""
    m = OP_RE.search(str(text or ""))
    if not m:
        return None, None
    return m.group(1), (0.0 if m.group(1) == "clean" else float(m.group(2)) if m.group(2) else None)


# -------------------------------------------------------------------------------------------------------------- Y

Y_SETTING = "documented"
Y_READING = "primary"
Y_MARGIN = "power_0.10"
Y_BRACKET = "hi"
Y_OVERRIDES = {"dol_band": 0.05, "slip": "print"}
Y_OPEN_ROWS = "A(a)"
Y_AVMIN_READING = "main"  # TODO-28: E4's row "AV-min's world" (reported only; Y stays at Y_READING)
LABELS = ("interior", "threshold_tie", "near_threshold", "gold_near_threshold", "undecided")  # labeller LABEL_ORDER
BOUNDARY_ROWS = ("threshold_tie", "near_threshold", "gold_near_threshold", "undecided", "tol_dependent")
NOT_Y_ROWS = ("absorbed", "misfit_answer_changing", "misfit_answer_preserving")
Y_ROWS = ("interior",) + BOUNDARY_ROWS + NOT_Y_ROWS + ("void",)
V_INT_CLASSES = ("non_identifiable", "non_identifiable(tol_dependent)") + NOT_Y_ROWS


def y_group(row) -> str:
    """'Y', 'boundary', 'not_Y', 'void' or 'pending' (no record)."""
    if row is None:
        return "pending"
    if row == "interior":
        return "Y"
    if row in BOUNDARY_ROWS:
        return "boundary"
    if row in NOT_Y_ROWS:
        return "not_Y"
    if row == "void":
        return "void"
    raise ValueError(f"not a Y row: {row!r}")


def y_reading(rec: dict, setting: str = Y_SETTING, reading: str = Y_READING, margin: str = Y_MARGIN,
              bracket: str = Y_BRACKET, check_setting: bool = True) -> dict:
    """Y of one labeller record. check_setting (the reported rule) refuses a documented setting whose overrides or
    open rows are not A(a) at 0.05 Hz with print slip; development records pass check_setting=False."""
    if rec.get("schema") != "labeller-record/1":
        raise ValueError(f"not a labeller-record/1: schema {rec.get('schema')!r}")
    d = rec.get("draw") or {}
    s = (rec.get("settings") or {}).get(setting)
    if s is None:
        raise ValueError(f"{d.get('id')}: no setting {setting!r} in the record")
    doc = s.get("documented") or {}
    if check_setting and setting == "documented" and (doc.get("overrides") != Y_OVERRIDES
                                                      or doc.get("open_rows") != Y_OPEN_ROWS):
        raise ValueError(f"{d.get('id')}: documented setting with overrides {doc.get('overrides')} and open rows "
                         f"{doc.get('open_rows')}, not {Y_OVERRIDES} and {Y_OPEN_ROWS}")
    final = (s.get("class") or {}).get(margin)
    v_int = (s.get("class_V_int") or {}).get(margin) if "class_V_int" in s else final  # early return: one class
    key = f"{reading}/{margin}:{bracket}"
    label = (s.get("labels") or {}).get(key)
    flags = []
    if final == "void":
        row = "void"
    elif v_int == "non_identifiable":
        if label in LABELS:
            row = label
        else:
            row = "undecided"
            flags.append(f"NI with no {key} label recorded: read as undecided")
    elif v_int == "non_identifiable(tol_dependent)":
        row = "tol_dependent"
    elif v_int in NOT_Y_ROWS:
        row = v_int
    else:
        raise ValueError(f"{d.get('id')}: class {v_int!r} at {margin} is not one this reading knows")
    dep = (doc.get("label_dependence") or {}).get(key) or {}
    budget = s.get("budget") or {}
    return {"id": d.get("id"), "version": version_of(d.get("version")), "k": k_of(d.get("id")),
            "op_dose": op_dose_of(d.get("id")), "setting": setting, "key": key, "class_V_int": v_int, "class": final,
            "label": label, "row": row, "group": y_group(row), "y": 1 if row == "interior" else 0,
            "rescued_by_leak": v_int == "non_identifiable" and final == "rescued_by_leak",
            "budget_bound": bool(budget.get("exhausted")), "slip_dependent": dep.get("slip_dependent"),
            "fails_claim_2b": dep.get("fails_claim_2b"), "flags": flags}


# -------------------------------------------------------------------------------------------------------------- W

W_DECISIONS = ("ACCEPT", "REJECT", "BAND_DEPENDENT", "MARGIN_DEPENDENT", "NEEDS_RERUN", "OUT_OF_SCOPE", "ERROR",
               "NO_RECORD")
W_APART = ("BAND_DEPENDENT", "MARGIN_DEPENDENT")
W_LISTED = ("NEEDS_RERUN", "OUT_OF_SCOPE", "ERROR", "NO_RECORD")
TWIN_MARKS = ("[sub:", "[present:")  # fit/classes.threshold_twins: a twin world's id


def _rules(reasons) -> list:
    return [x.get("rule") if isinstance(x, dict) else str(x) for x in reasons or []]


def boundary_reason(x) -> str | None:
    """'borderline R2m', 'twin tie' or None for one AV-min reason."""
    if not isinstance(x, dict):
        return None
    if x.get("rule") == "R2m" and x.get("borderline"):
        return "borderline R2m"
    if x.get("rule") == "R3" and any(m in str(x.get("detail") or "") for m in TWIN_MARKS):
        return "twin tie"
    return None


def w_reading(row: dict) -> dict:
    """W of one AV-min harness results row."""
    dec = row.get("decision")
    if dec not in W_DECISIONS:
        raise ValueError(f"{row.get('id')}: decision {dec!r} is not an AV-min outcome")
    reasons = row.get("reasons") or []
    rules = _rules(reasons)
    marks = [boundary_reason(x) for x in reasons]
    tol = row.get("tol_source")
    fr = row.get("floor_reading") or {}
    floor = fr.get("decision") if tol == "gate" and fr else dec
    oid = row.get("id") or ""
    op, dose = op_dose_of(oid)
    if row.get("variant") is not None:
        op = "clean" if row["variant"] in ("clean", "dev-clean") else row["variant"]
        dose = 0.0 if op == "clean" else row.get("dose")
    k = row.get("k") if row.get("k") is not None else k_of(oid)
    return {"id": oid, "k": None if k is None else int(k), "op": op, "dose": None if dose is None else float(dose),
            "decision": dec, "w": 1 if dec == "REJECT" else 0 if dec == "ACCEPT" else None, "rules": rules,
            "boundary_marks": sorted({m for m in marks if m}),
            "boundary_only": dec == "REJECT" and bool(marks) and all(marks),
            "r2b_only": dec == "REJECT" and bool(rules) and all(r == "R2b" for r in rules),
            "provisional_R2b": bool(row.get("provisional_R2b")), "tol_source": tol, "floor_decision": floor,
            "floor_needs_rerun": bool(fr.get("needs_rerun")) if tol == "gate" and fr else False,
            "accepted_under_grader_tol": bool(row.get("accepted_under_grader_tol")),
            "censored": bool(row.get("censored")), "archetype": row.get("archetype"), "control": row.get("control"),
            "t_fit_source": row.get("t_fit_source")}


# ------------------------------------------------------------------------------------------ W at T_fit 1.25

AVMIN_T_FIT = 1.25  # AV-min's calibrated T_fit (PREREG-H3B 6.4); the decide runs at its default, the regrade at 1.25
AWAITING = f"awaiting the regrade at T_fit {AVMIN_T_FIT:g}"


def norm_path(p: str) -> str:
    """A path as the regrade lines are matched: absolute, case-normalised, forward slashes."""
    return os.path.normcase(os.path.abspath(p)).replace("\\", "/").rstrip("/")


def decision_json(results_dir: str, row: dict) -> str:
    """The decision.json of an AV-min results row: <the folder of its results.jsonl>/<id, / as __>/decision.json."""
    return os.path.join(results_dir, str(row.get("id")).replace("/", "__"), "decision.json")


def regrade_index(paths, read=read_jsonl) -> dict:
    """{normalised decision.json path: regrade line} from avmin_regrade.py's regrade.jsonl files (read: the function
    that reads one file's lines). Two lines for one decision.json are refused."""
    idx = {}
    for p in paths or ():
        for ln in read(p):
            if ln.get("decision_json"):
                key = norm_path(ln["decision_json"])
                if key in idx:
                    raise ValueError(f"two regrade lines for {ln['decision_json']}")
                idx[key] = ln
    return idx


def at_t_fit(row: dict, line, own_t_fit: bool = False) -> tuple:
    """(the row with AV-min's decision at T_fit 1.25, None), or (None, (kind, why)) for a row left out: kind
    'awaiting' (no regrade line) or 'held'. line: the regrade line of the row's decision.json, or None. The rules are
    this module's docstring's."""
    row = dict(row)
    if row.get("decision") == "OUT_OF_SCOPE":
        row["t_fit_source"] = "out of scope: not sent to AV-min"
        return row, None
    if line is None:
        if own_t_fit:
            row["t_fit_source"] = "the decide's own T_fit (development: no regrade line)"
            return row, None
        return None, ("awaiting", AWAITING)
    if line.get("id") is not None and row.get("id") is not None and line["id"] != row["id"]:
        raise ValueError(f"the regrade line of {row['id']}'s decision.json names {line['id']}")
    applied = (line.get("t_fit") or {}).get("applied")
    if applied != AVMIN_T_FIT:
        return None, ("held", f"the regrade line is at T_fit {applied}, not {AVMIN_T_FIT:g}")
    if line.get("reproduces") is None:
        row["t_fit_source"] = "not regradable (no readings): the record's own decision"
        return row, None
    if not line["reproduces"]:
        return None, ("held", "the regrade does not reproduce the record")
    rg = line.get("regraded") or {}
    reasons = rg.get("reasons") or []
    src = (line.get("tol") or {}).get("source")
    if src in ("gate", "explicit"):
        row.update(tol_source_as_recorded=row.get("tol_source"), tol_source=src)
    for x in ("floor_reading", "accepted_under_grader_tol"):
        row.pop(x, None)
        if x in line:
            row[x] = line[x]
    row.update(decision_as_recorded=row.get("decision"), decision=rg.get("decision"), reasons=reasons,
               provisional_R2b=any((x.get("rule") if isinstance(x, dict) else x) == "R2b" for x in reasons)
               and row.get("tol_source") == "harness_tol_floor", t_fit_source=f"regrade at T_fit {AVMIN_T_FIT:g}")
    return row, None


def read_avmin(paths, regrade_paths=(), own_t_fit: bool = False, read=read_jsonl) -> tuple:
    """(rows at T_fit 1.25, left, info) from AV-min results.jsonl files, each in the folder the harness wrote it to,
    and avmin_regrade.py's regrade.jsonl files (at_t_fit). left: {id, k, results, kind, why} of each row left out
    (awaiting the regrade, or held). info: the regrade files, their lines and how many matched a row, own_t_fit."""
    idx = regrade_index(regrade_paths, read)
    rows, left, used = [], [], set()
    for p in paths or ():
        d = os.path.dirname(os.path.abspath(p))
        for r in read(p):
            key = norm_path(decision_json(d, r))
            out, why = at_t_fit(r, idx.get(key), own_t_fit)
            if key in idx:
                used.add(key)
            if out is None:
                k = r.get("k") if r.get("k") is not None else k_of(r.get("id"))
                left.append({"id": r.get("id"), "k": None if k is None else int(k), "results": norm_path(p),
                             "kind": why[0], "why": why[1]})
            else:
                rows.append(out)
    info = {"regrade_files": [norm_path(p) for p in regrade_paths or ()], "regrade_lines": len(idx),
            "regrade_lines_matched": len(used), "own_t_fit": bool(own_t_fit), "t_fit": AVMIN_T_FIT,
            "awaiting": sum(1 for x in left if x["kind"] == "awaiting"),
            "held": sum(1 for x in left if x["kind"] == "held")}
    return rows, left, info


# -------------------------------------------------------------------------------------------------------------- Z

PROXY_BAND = (0.8, 1.25)  # the gate's fit-check band (e2_zones.PROXY_BAND)


def z_reading(row: dict) -> dict:
    """Z of one screen row: Z = 1 when the screen accepts. The fit proxy (1 + truth Asimov chi2 / dof) out of the gate's
    band is the sensitivity reading of OD20."""
    if type(row.get("accepted")) is not bool:
        raise ValueError(f"{row.get('path') or row.get('k')}: a screen row needs 'accepted' true or false")
    px = row.get("fitcheck_proxy")
    out = px is not None and not PROXY_BAND[0] <= px <= PROXY_BAND[1]
    return {"z": int(row["accepted"]), "rejections": [r[0] if isinstance(r, list) and r else r
                                                       for r in row.get("rejections") or []],
            "proxy": px, "proxy_out": out, "screen_or_proxy_rejects": (not row["accepted"]) or out}


# ----------------------------------------------------------------------------------------------------- selftest


def _lab(v_int, final=None, label=None, setting="documented", overrides=None, rows="A(a)", early=False, did="x/k10001"):
    s = {"documented": {"overrides": dict(Y_OVERRIDES) if overrides is None else overrides, "open_rows": rows},
         "class": {"power_0.10": final or v_int, "ln3": final or v_int, "ln10": final or v_int},
         "labels": {} if label is None else {"primary/power_0.10:hi": label}, "budget": {"exhausted": False}}
    if not early:
        s["class_V_int"] = {"power_0.10": v_int, "ln3": v_int, "ln10": v_int}
    return {"schema": "labeller-record/1", "draw": {"id": did, "version": "6613304abc"}, "settings": {setting: s}}


def selftest() -> int:
    fails = []

    def ok(cond, msg):
        if not cond:
            fails.append(msg)

    def refuses(fn, why):
        try:
            fn()
            ok(False, f"must refuse: {why}")
        except (ValueError, Refused):
            pass

    # 1. the copies are the sources' text, and the sources still hash to the pins
    for src, name, pin in ((CP_SOURCE, "cp", CP_SHA256), (PT_SOURCE, "plant_type", PT_SHA256)):
        if os.path.exists(src):
            c = check_copy(src, name, pin)
            ok(c["pinned"], f"{name}: source SHA-256 {c['sha256']} is not the pin {pin}")
            ok(c["copy_identical"], f"{name}: the copy here differs from the source")
        else:
            print(f"outcomes selftest: {src} absent; the {name} copy is checked by its own tests only")
    # 2. cp: known values (0/23 gives 14.8 %, the H3a 6.5.6 bound; 0/60 about 6 %, 0/100 3.6 %, REPLAN item 4)
    ok(cp(0, 23) == [0.0, 0.148] and cp(0, 60)[1] == 0.06 and cp(0, 100)[1] == 0.036, f"cp bounds {cp(0, 23)}")
    ok(cp(5, 5) == [0.478, 1.0] and cp(1, 11) == [0.002, 0.413], f"cp {cp(5, 5)} {cp(1, 11)}")
    ok(rate(0, 0)["share"] is None and rate(2, 8)["ci95_cp"] == cp(2, 8), "rate")
    # 3. plant types
    ok(plant_type({"archetype": "station", "drive": [True, True]}) == KEPT_TYPES[0], "all-drive station")
    ok(plant_type({"archetype": "station", "drive": [True, False]}) == TYPES[1], "mixed station")
    ok(plant_type({"archetype": "station", "drive": [False]}) == TYPES[2], "DOL station")
    ok(plant_type({"archetype": "train", "control": "valve_flow", "drive": [False]}) == KEPT_TYPES[1], "DOL vf train")
    ok(plant_type({"archetype": "train", "control": "fixed", "drive": [False]}) == TYPES[3], "DOL fixed train")
    ok(plant_type({"archetype": "train", "control": "valve_flow", "drive": [True]}) is None, "drive train")
    ok(plant_type({"archetype": "train", "control": "vfd_flow", "drive": [False]}) is None, "vfd_flow train")
    refuses(lambda: plant_type({"archetype": "filtration"}), "an archetype outside the calibration")
    # 4. ids
    ok(k_of("head/pilot/k10022/M1b_2") == 10022 and k_of(r"D:/x\draws\k10002\M1b_0.1.pkl") == 10002, "k of ids")
    ok(k_of("census_f3_g-ind_k12034_a000") == 12034 and k_of("new/k13062") == 13062 and k_of("pk1") is None, "k")
    ok(op_dose_of("head/pilot/k10022/M1b_2") == ("M1b", 2.0) and op_dose_of(r"x\k1\clean.pkl") == ("clean", 0.0),
       "op and dose")
    ok(op_dose_of("run1/k10042/M1_0.25") == ("M1", 0.25) and op_dose_of("new/k13062") == (None, None), "op, dose")
    ok(version_of("6613304abcd") == "6613304" and version_of("d877b26") == "d877b26", "versions")
    # 5. Y
    y = y_reading(_lab("non_identifiable", label="interior"))
    ok(y["row"] == "interior" and y["y"] == 1 and y["group"] == "Y" and y["k"] == 10001, "interior is Y")
    for lab in LABELS[1:]:
        ok(y_reading(_lab("non_identifiable", label=lab))["group"] == "boundary", f"{lab} is a boundary case")
    yn = y_reading(_lab("non_identifiable"))
    ok(yn["row"] == "undecided" and yn["flags"], "NI without a label: undecided, flagged")
    ya = _lab("non_identifiable")
    ya["settings"]["documented"]["labels"] = {"main/power_0.10:hi": "interior"}  # NI only through a 1f row
    ok(y_reading(ya)["row"] == "undecided" and y_reading(ya, reading=Y_AVMIN_READING)["row"] == "interior",
       "TODO-28: AV-min's world reads the main label; Y stays undecided")
    ok(y_reading(_lab("non_identifiable(tol_dependent)"))["row"] == "tol_dependent", "tol-dependent row")
    for c in NOT_Y_ROWS:
        ok(y_reading(_lab(c))["group"] == "not_Y", f"{c} is not Y")
    ok(y_reading(_lab("absorbed", final="void"))["group"] == "void", "a void margin")
    yr = y_reading(_lab("non_identifiable", final="rescued_by_leak", label="interior"))
    ok(yr["y"] == 1 and yr["rescued_by_leak"], "Y is read before the leak step; rescued_by_leak flagged")
    ok(y_reading(_lab("absorbed", early=True))["row"] == "absorbed", "an early-return setting (one class)")
    refuses(lambda: y_reading(_lab("absorbed", overrides={"dol_band": 0.5, "slip": "iec"})), "another band")
    refuses(lambda: y_reading(_lab("absorbed", rows="widest")), "other open rows")
    refuses(lambda: y_reading(_lab("absorbed", setting="wide")), "no documented setting")
    ok(y_reading(_lab("absorbed", setting="wide"), setting="wide")["row"] == "absorbed", "a named dev setting")
    refuses(lambda: y_reading(_lab("no_gold")), "a class this reading does not know")
    refuses(lambda: y_reading({"schema": "x"}), "another schema")
    # 6. W
    r2m_b = {"rule": "R2m", "borderline": True}
    tw = {"rule": "R3", "detail": "class ['no_fault'] (wrong_impeller_or_trim@P1[sub:wrong_impeller_or_trim]) within"}
    w = w_reading({"id": "new/k13067", "k": 13067, "variant": "clean", "decision": "REJECT", "reasons": [r2m_b]})
    ok(w["w"] == 1 and w["boundary_only"] and w["boundary_marks"] == ["borderline R2m"] and w["op"] == "clean", "W")
    w = w_reading({"id": "new/k13064", "k": 13064, "decision": "REJECT", "reasons": [{"rule": "R2b"}, tw]})
    ok(not w["boundary_only"] and w["boundary_marks"] == ["twin tie"] and not w["r2b_only"], "R2b plus a twin tie")
    w = w_reading({"id": "n/k1", "decision": "REJECT", "reasons": [{"rule": "R2b"}], "tol_source": "harness_tol_floor",
                   "provisional_R2b": True})
    ok(w["r2b_only"] and w["provisional_R2b"] and w["floor_decision"] == "REJECT", "provisional R2b at the floor")
    w = w_reading({"id": "n/k2", "decision": "ACCEPT", "reasons": [], "tol_source": "gate",
                   "floor_reading": {"decision": "NEEDS_RERUN", "needs_rerun": True},
                   "accepted_under_grader_tol": True})
    ok(w["w"] == 0 and w["floor_decision"] == "NEEDS_RERUN" and w["floor_needs_rerun"], "the gate tol's floor")
    ok(w_reading({"id": "n/k3", "decision": "BAND_DEPENDENT", "reasons": [r2m_b]})["w"] is None, "band-dependent")
    ok(w_reading({"id": "run1/k10022/M1_0.25", "decision": "REJECT", "reasons": ["R2a"]})["dose"] == 0.25, "old row")
    refuses(lambda: w_reading({"decision": "MAYBE"}), "an unknown decision")
    # 6b. W at T_fit 1.25 (development k only)
    def rgl(rid, applied=1.25, rep=True, dec="REJECT", rules=("R1",), src="record", **extra):
        ln = {"id": rid, "t_fit": {"record": 1.5, "applied": applied}, "reproduces": rep, "tol": {"source": src}}
        if rep:
            ln["regraded"] = {"decision": dec, "reasons": [{"rule": x} for x in rules]}
        ln.update(extra)
        return ln

    acc = {"id": "E4/k11001", "k": 11001, "decision": "ACCEPT", "reasons": [], "tol_source": "harness_tol_floor",
           "t_fit_source": "default"}
    r, why = at_t_fit(acc, rgl("E4/k11001"))
    ok(why is None and r["decision"] == "REJECT" and r["decision_as_recorded"] == "ACCEPT"
       and r["reasons"] == [{"rule": "R1"}] and r["t_fit_source"] == "regrade at T_fit 1.25"
       and w_reading(r)["t_fit_source"] == "regrade at T_fit 1.25" and acc["decision"] == "ACCEPT",
       f"the regrade's decision at T_fit 1.25 replaces the row's: {r}")
    ok(at_t_fit(acc, None) == (None, ("awaiting", AWAITING)), "no regrade line: awaiting, not counted")
    ok(at_t_fit(acc, None, own_t_fit=True)[0]["decision"] == "ACCEPT", "own_t_fit keeps the decide's own (development)")
    ok(at_t_fit(acc, rgl("E4/k11001", applied=1.5)) == (None, ("held", "the regrade line is at T_fit 1.5, not 1.25")),
       "a line at another T_fit holds the row")
    ok(at_t_fit(acc, rgl("E4/k11001", rep=False))[1] == ("held", "the regrade does not reproduce the record"),
       "a line that does not reproduce holds the row")
    err = dict(acc, decision="ERROR")
    r, _ = at_t_fit(err, rgl("E4/k11001", rep=None))
    ok(r["decision"] == "ERROR" and "decision_as_recorded" not in r, "no readings: the record's own decision")
    oos = dict(acc, decision="OUT_OF_SCOPE")
    ok(at_t_fit(oos, None)[0]["decision"] == "OUT_OF_SCOPE", "OUT_OF_SCOPE stands as written")
    refuses(lambda: at_t_fit(acc, rgl("E4/k11002")), "a regrade line that names another row")
    r, _ = at_t_fit(acc, rgl("E4/k11001", dec="REJECT", rules=("R2b",)))
    ok(r["provisional_R2b"] and w_reading(r)["r2b_only"], "an R2b at the floor tol is provisional")
    fr = {"decision": "REJECT", "reasons": [], "needs_rerun": False}
    gate = dict(acc, floor_reading={"decision": "ACCEPT"}, accepted_under_grader_tol=False)
    r, _ = at_t_fit(gate, rgl("E4/k11001", dec="ACCEPT", rules=(), src="gate", floor_reading=fr,
                              accepted_under_grader_tol=True))
    w = w_reading(r)
    ok(r["tol_source"] == "gate" and r["tol_source_as_recorded"] == "harness_tol_floor"
       and w["floor_decision"] == "REJECT" and w["accepted_under_grader_tol"] and not w["provisional_R2b"],
       f"a gate tol in the line: its floor reading at T_fit 1.25 replaces the row's ({w})")
    r, _ = at_t_fit(dict(gate, tol_source="gate"), rgl("E4/k11001", dec="ACCEPT", rules=()))
    ok("floor_reading" not in r and "accepted_under_grader_tol" not in r, "a line without a floor reading leaves none")
    import tempfile

    with tempfile.TemporaryDirectory(prefix="outcomes-selftest-") as td:
        run = os.path.join(td, "k11001")
        os.makedirs(run)
        rp = os.path.join(run, "results.jsonl")
        rows = [acc, dict(acc, id="E4/k11002", k=11002), dict(acc, id="E4/k11003", k=None)]
        with open(rp, "w", encoding="utf-8") as fh:
            fh.writelines(json.dumps(x) + "\n" for x in rows)
        lines = [dict(rgl("E4/k11001"), decision_json=decision_json(run, rows[0]).replace("\\", "/")),
                 dict(rgl("E4/k11002", applied=1.5), decision_json=decision_json(run, rows[1]).replace("/", "\\")),
                 dict(rgl("E4/k19999"), decision_json=os.path.join(td, "other", "decision.json"))]
        gp = os.path.join(td, "regrade.jsonl")
        with open(gp, "w", encoding="utf-8") as fh:
            fh.writelines(json.dumps(x) + "\n" for x in lines)
        got, left, info = read_avmin([rp], [gp])
        ok([x["decision"] for x in got] == ["REJECT"] and [(x["k"], x["kind"]) for x in left] == [
            (11002, "held"), (11003, "awaiting")], f"read_avmin: {got}, {left}")
        ok(info["regrade_lines"] == 3 and info["regrade_lines_matched"] == 2 and info["held"] == 1
           and info["awaiting"] == 1, f"read_avmin info {info}")
        ok(len(read_avmin([rp], [gp], own_t_fit=True)[0]) == 2, "own_t_fit keeps the row with no line")
        refuses(lambda: read_avmin([rp], [gp, gp]), "two regrade lines for one decision.json")
    # 7. Z
    z = z_reading({"accepted": True, "rejections": [], "fitcheck_proxy": 1.3})
    ok(z["z"] == 1 and z["proxy_out"] and z["screen_or_proxy_rejects"], "Z with the proxy out of band")
    ok(z_reading({"accepted": False, "rejections": [["asimov", "oracle", "gray"]]})["rejections"] == ["asimov"], "Z")
    refuses(lambda: z_reading({"accepted": "yes"}), "a screen row without a boolean")

    if fails:
        print(f"outcomes selftest: FAIL ({len(fails)})")
        for f in fails:
            print("  -", f)
        return 1
    print("outcomes selftest: OK (cp and plant_type copies pinned; Y, W and Z readings; W at T_fit 1.25)")
    return 0


if __name__ == "__main__":
    raise SystemExit(selftest())
