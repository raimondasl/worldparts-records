"""H3b E2g: the E2 analysis, planted defects M1 and M1b against their clean twins (work plan E2g; PREREG-H3B 9.7).

Standard library only. It reads records and writes only its --out file (analyse) or its new --out folder (collect).
It runs nothing: no draw, screen, AV-min decide, labeller or census_x. e2_zones.py gives the zone rule (E2b),
outcomes.py the readings, plant_type, cp() and AV-min's decision at T_fit 1.25, xweights.py census_x's X, klists_h3b.py
the E2 block's bounds.

Two steps (PREREG-H3B TODO-27):

    collect   reads E2's reported runs as the opsbench wrappers write them, and writes into a new folder the files that
              analyse reads. It reads run records, mutation.json files, screen verdict lines, scope lines, AV-min
              results rows and regrade lines, labeller records, and the diff baseline's census.json files; it hashes
              each task.pkl and unpickles nothing.
    analyse   the analysis below, on collect's folder (or on the M1/M1b pilot's own folder, research/pilot_m1_m1b.py).

collect's inputs: the outputs of opsbench research/e2_reported.py, e2_screen.py, e4_scope.py (block E2-M1),
avmin_reported.py, avmin_regrade.py, labeller_reported.py and e2_census.py, with the run names research/h3b_stage1.py
gives them (<c> its campaign tag). Only finished jobs are read (the job's run record ends with exit 0); the others are
listed.
    --e2-run DIR          an E2 draw run (D:/worldparts-data/mutation/reported/e2-<op>-<d>hz-<c>: one operator and
                          dose, its e2_run.json). Repeatable: v1's four runs. Per job k<k>: the clean twin's and the
                          mutated draw's task.pkl (each hashed and checked against the run record's end line), and the
                          mutated draw's mutation.json.
    --screen-run DIR      a screen run (.../e2-screen-clean-<c>, .../e2-screen-<op>-<d>hz-<c>), once `e2_screen.py collect
                          --run` has written its screens.jsonl (h3b-e2-screen/1 verdict lines). Repeatable.
    --scope-run DIR       the E2 scope run (.../e2-scope-<c>): the scope.jsonl lines (h3b-scope/1: SCOPE-H3A's plant
                          fields per k) of its finished scope jobs. Repeatable.
    --avmin-run DIR       an AV-min run (D:/worldparts-data/avmin/reported/e2-avmin-<tag>-<c>, tag clean or <op>-<d>hz):
                          each job's results.jsonl row (job k<k>.<clean|mut>). Repeatable.
    --avmin-regrade FILE  avmin_regrade.py's regrade.jsonl over those jobs (--t-fit 1.25 --no-gate-lookup). Repeatable;
                          the files' names are not read.
    --avmin-own-t-fit     development only: keep an AV-min row that has no regrade line, at the decide's own T_fit
    --labeller-run DIR    a labeller run (D:/worldparts-data/labeller/reported/e2-lab-<tag>-<c>): each job's
                          records.jsonl. Repeatable.
    --census-run DIR      a diff-baseline run (D:/worldparts-data/mutation/reported/e2-diff-<tag>-<c>, tag clean or
                          <op>-<d>hz; research/e2_census.py, whose e2_census_run.json names the E2 run it read): each
                          finished job's census.json, census_x's own check on a copy of one E2 draw. Repeatable.
    --out FOLDER          a new folder: mutations.jsonl, screens.jsonl, scope.jsonl, avmin.jsonl, labeller.jsonl,
                          census.jsonl and collect.json (each input's path, each file read with its SHA-256, each
                          output's SHA-256, and what was left out and why). No input path may pass through a folder
                          named census.

What collect writes:
- mutations.jsonl: one row per (k, op, dose) of a finished E2 job: k, op, dose, ok, why, entry, attempt, task_sha256
  (the mutated draw's pickle), clean_task_sha256, klist_sha256, e2_run, job. entry is the operator's entry of the
  record in mutation.json (generators.mutation's record, as mutation_draw.py writes it; the pilot's rows held the same
  entry). On M1b it holds the draw's thresholds: dose_leaves_gate_prior_hz p, dose_fails_2b_hz t, thresholds_monotone.
  ok is true when the record applied the operator, the mutated pickle exists, and mutation.json lists nothing as
  infeasible or not applicable (mutation_draw files its feasibility notes, a saturated valve, as infeasible); why gives
  what it lists. A job that found no clean draw gives a row with ok false, why "no clean draw". Every run draws a k's
  clean twin from its first clean attempt, so the runs' clean pickles of one k must be one pickle (refused otherwise);
  two rows of one (k, op, dose) are refused.
- screens.jsonl: the verdict lines. Each line's task_sha256 must be the pickle of the unit its id names in the E2 rows.
- scope.jsonl: the scope lines.
- avmin.jsonl: one results row per finished AV-min job, with the decision at T_fit 1.25 (PREREG-H3B 6.4), read by
  outcomes.at_t_fit (e3_analyses.py and e4_analysis.py read theirs the same way) as research/h3b_stage1.py reads E4's
  decisions: the regrade line of the row's decision.json must be at T_fit 1.25; when it reproduces the record, its
  regraded decision and reasons replace the row's (the recorded decision is kept as decision_as_recorded; a gate or
  explicit tol in the line replaces the row's tol_source, the line's floor reading replaces the row's; provisional_R2b
  is set again as the harness sets it); when the record has no readings, its own decision stands; a line that does not
  reproduce holds the row (left out, listed). OUT_OF_SCOPE rows stand as written. A row with no regrade line is left
  out and listed (awaiting the regrade), unless --avmin-own-t-fit.
- labeller.jsonl: the records of the finished labeller jobs.
- census.jsonl: one line per finished diff-baseline job (h3b-e2-census/1): k, op, dose and variant of its unit,
  task_sha256 (the pickle the job's run record says census_x checked: it names the unit, as for the screens; refused
  when no E2 row names it, or when the record's k or variant is not that unit's), census_json_sha256 (the run record's
  end line's, checked against the file), X and X_without_frozen_tag (xweights.indicators: H3a 5.4's X), error and
  errors (census.json's summary.errors), x_rows (channel:kind of each X finding), run, job. A run whose pin names
  another E2 run or k list than the --e2-run given is refused, and so are two lines of one unit.

analyse's inputs:
    --run DIR             mutations.jsonl and screens.jsonl: collect's folder, or the pilot's. mutations rows: k, op,
                          dose, ok, why and the operator's entry (the M1b entry holds the thresholds), and from collect
                          the pickles' SHA-256; screen rows: a path or id naming k<k> and clean, M1_<d> or M1b_<d>,
                          with accepted, rejections, fitcheck_proxy
    --scope SCOPE.jsonl   scope lines (collect's scope.jsonl): k, status and SCOPE-H3A's plant fields. Repeatable. They
                          give draw_types; without them every draw's type is unknown (development).
    --avmin RESULTS.jsonl AV-min rows (collect's avmin.jsonl; or harness rows whose id names <...>/k<k>/<op>_<dose>, or
                          with k, variant and dose). Repeatable.
    --labeller RECORDS.jsonl  labeller records (labeller-record/1). Repeatable.
    --census CENSUS.jsonl the diff baseline's lines (collect's census.jsonl, h3b-e2-census/1). Repeatable.
    --doses 1,2           v1 reports 1 and 2 Hz (OD18 with REPLAN-2026-10-19 item 3: the 0.5 Hz dose is stage 2)
    --klists KLISTS-H3B.json --klists-sha256 HEX
                          the E2 order (lists.E2.M1). The E2 rows' k-list digest, where they give one, must be this
                          file's. Without it the draws are taken in k order and a k below 10000 is refused before
                          anything of it is read.
    --n-admit 6           the first 6 admitted draws in the order are E2's draws (OD19)
    --y-setting S         development only: read Y from labeller setting S, without the A(a) check
An AV-min row, labeller record or census line is matched to its unit by the SHA-256 of the pickle it read (the row's
reported.task_sha256, the record's draw.task_sha256, the line's task_sha256) when the E2 rows name pickles: refused
when its id names another unit, not used when no E2 row names its pickle. Without pickle hashes (the pilot) its id
names the unit.

Output (--out JSON, a summary on stdout).

The rules (drafts until the H3b freeze):
1. Draws. A draw is admitted when its clean twin's screen accepts (OD19). The first --n-admit admitted draws in the
   order are E2's; the others are listed. A (k, op, dose) whose mutations row has ok false is infeasible: recorded,
   never counted (E2a). A draw whose thresholds are not monotone is flagged and kept out of every count (e2_zones).
2. Zones (E2b): e2_zones.zone(dose, p, t) from the draw's M1b thresholds; M1 and M1b at one (draw, dose) share it. The
   thresholds depend on the clean draw only, so each M1b entry of the draw gives them, infeasible unit or not. A draw
   with no M1b entry has the zone "unknown: no thresholds in the reported records": it is listed
   (thresholds_unknown) and counted by dose, not by zone.
3. Detectors at each (draw, op, dose), and on the clean twin at dose 0:
   - screen: the acceptance screen rejects (the stand-in for the original gate, OD20);
   - screen_or_proxy: the screen rejects or the fit proxy is out of [0.8, 1.25] (OD20's sensitivity reading);
   - avmin: AV-min's REJECT (ACCEPT is not fired; BAND_DEPENDENT, MARGIN_DEPENDENT and the listed outcomes are
     unknown at that dose, counted apart);
   - labeller: Y interior (a boundary case or not Y is not fired; void and no record are unknown);
   - labeller_any_NI: interior or a boundary case, labelled as pooling (VALIDITY-FRAMEWORK 4).
   A screen not run at a dose (the pilot screened M1 at 1 and 3 Hz only) is unknown.
4. Counts by operator and zone, and by operator and dose: cases; screen and screen-or-proxy rejects; AV-min outcomes;
   labeller groups; and the cross counts the claim reads: Y interior and screen accepts (the hidden-information
   check passes a certified-invalid draw), Y interior and AV-min ACCEPT, not Y and AV-min REJECT.
5. Onset interval of a detector on one (draw, op): over the clean twin (dose 0) and the doses, the onset is in
   (lo, hi]: hi is the smallest dose where it fires and lo the largest dose below hi where it is known not to fire.
   "fires on the clean twin" when hi is 0; "right-censored" (onset > the largest known dose) when it never fires;
   "left-open" when nothing below hi is known; "not monotone" when it does not fire at some dose above hi.
6. AV-min against labeller onset gap on one (draw, op): AV-min's onset minus the labeller's, as the interval
   (a_lo - l_hi, a_hi - l_lo) in Hz, and its order: avmin_later (a_lo >= l_hi), avmin_earlier (a_hi <= l_lo),
   same_interval, overlapping, avmin_fires_on_clean, or undetermined (both right-censored, or an onset unknown).
7. Plant types and AV-min (OWNER-1, approved 2026-10-19; PREREG-H3B 6.6 item 5, 9.1 item 4, 9.4 item 3). draw_types is
   {k: outcomes.plant_type of the k's scope line} for each k of the run with a scope line (null without --scope).
   OD29's exclusions bind AV-min's own measurements only, so AV-min's reading counts on draws of a kept type, which
   among E2's DOL trains is "DOL train, valve_flow": its outcomes in the counts, the two cross counts that read it (Y
   interior and AV-min ACCEPT; not Y and AV-min REJECT), its onsets and its gaps to the labeller. On a draw of
   another type ("DOL train, fixed", an excluded type) or of an unknown type, they are reported apart, by type
   (avmin_apart). The screen, the labeller and the screen's cross count stay on all admitted draws, and units lists
   every measurement, AV-min's included (avmin_counted says whether it counts).
8. The diff baseline (PREREG-H3B 9.4 item 5 and 9.5): census_x's own `check --checks all` on a copy of each draw
   (research/e2_census.py); the mutated draw's planted defect is the positive case, the clean twin the control. It is a
   detector beside those of rule 3: census fires when census_x flags the draw, that is when its X holds (summary.X > 0,
   xweights.indicators, H3a 5.4); a census error (summary.errors not empty) is unknown at that dose and counted apart
   (census_errors, as H3a 5.9.1 sets errors apart), and a draw not checked is unknown. It is not AV-min, so OD29 does
   not bind it: it counts on every admitted draw, of any type. Its counts by operator and zone and by operator and dose
   (rule 4: census_run, census_flags, census_errors), its fire rate on the clean twins, which are its false positives
   (census_on_clean_twins, with cp()), and its onsets (rule 5).
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import math
import os
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))


def _load(name: str):
    spec = importlib.util.spec_from_file_location(f"h3b_{name}", os.path.join(HERE, f"{name}.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


OC = _load("outcomes")
Z = _load("e2_zones")
XW = _load("xweights")

OPS = ("M1", "M1b")
DOSES_V1 = (1.0, 2.0)  # OD18 {0.5, 1, 2} Hz, with the 0.5 Hz dose moved to stage 2 (REPLAN-2026-10-19 item 3)
N_ADMIT = 6  # OD19: walk the order until 6 admitted DOL trains
E2_LIST = ("E2", "M1")
DETECTORS = ("screen", "screen_or_proxy", "avmin", "labeller", "labeller_any_NI", "census")
INF = math.inf
AVMIN_TYPES = OC.KEPT_TYPES  # OD29 binds AV-min's own measurements (OWNER-1); of E2's types, "DOL train, valve_flow"
TYPE_UNKNOWN = "type unknown"
NO_THRESHOLDS = "unknown: no thresholds in the reported records"
T_FIT = OC.AVMIN_T_FIT  # AV-min's calibrated T_fit (PREREG-H3B 6.4); the decide runs at its default, the regrade 1.25
PLANT_KEYS = ("status", "archetype", "control", "drive")
CENSUS_SCHEMA = "h3b-e2-census/1"


# ------------------------------------------------------------------------------------------------------ inputs


def thresholds(mut_rows: list) -> tuple:
    """({k: (p, t, monotone)} from the M1b rows' entries, refused when a draw's entries disagree or a feasible M1b row
    has none; {(k, op, dose): why} for the rows with ok false). The thresholds depend on the clean draw only, so an
    infeasible unit's entry gives them too."""
    thr, bad = {}, {}
    for r in mut_rows:
        k, op, dose = int(r["k"]), r.get("op"), float(r["dose"])
        if not r.get("ok"):
            bad[(k, op, dose)] = r.get("why") or "not ok"
        if op != "M1b":
            continue
        e = r.get("entry") or {}
        if "thresholds_monotone" not in e:
            if r.get("ok"):
                raise ValueError(f"k{k} M1b {dose}: the row records no thresholds_monotone")
            continue
        v = (e.get("dose_leaves_gate_prior_hz"), e.get("dose_fails_2b_hz"), bool(e["thresholds_monotone"]))
        if thr.setdefault(k, v) != v:
            raise ValueError(f"k{k}: the M1b rows disagree on the thresholds")
    return thr, bad


def pickles(mut_rows: list) -> dict:
    """{task.pkl SHA-256: (k, op, dose)} from the E2 rows that name their pickles (collect's rows; the pilot's name
    none): each mutated draw, and each k's clean twin at dose 0. Refused when one pickle names two units."""
    out = {}
    for r in mut_rows:
        k = int(r["k"])
        for sha, key in ((r.get("task_sha256"), (k, r.get("op"), float(r["dose"]))),
                         (r.get("clean_task_sha256"), (k, "clean", 0.0))):
            if sha is not None and out.setdefault(sha, key) != key:
                raise ValueError(f"pickle {sha[:12]}: named by k{out[sha][0]} {out[sha][1]} and k{key[0]} {key[1]}")
    return out


def screens(rows: list) -> dict:
    out = {}
    for r in rows:
        src = r.get("path") or r.get("id")
        k, (op, dose) = OC.k_of(src), OC.op_dose_of(src)
        if k is None or op is None:
            raise ValueError(f"screen row {src!r}: no k, op and dose in its path")
        if (k, op, dose) in out:
            raise ValueError(f"two screen rows for k{k} {op} {dose}")
        out[(k, op, dose)] = OC.z_reading(r)
    return out


def avmin_sha(row: dict):
    """The SHA-256 of the pickle an AV-min row read (avmin_reported.py's reported.task_sha256), or None."""
    return (row.get("reported") or {}).get("task_sha256")


def labeller_sha(rec: dict):
    """The SHA-256 of the pickle a labeller record read (draw.task_sha256), or None."""
    return (rec.get("draw") or {}).get("task_sha256")


def census_reading(line: dict) -> dict:
    """The diff baseline at one unit, from one census line (collect's census.jsonl): X (0 or 1) and error (rule 8)."""
    if line.get("schema") != CENSUS_SCHEMA:
        raise ValueError(f"census line {line.get('id')}: schema {line.get('schema')!r}, not {CENSUS_SCHEMA}")
    if line.get("X") not in (0, 1) or type(line.get("error")) is not bool:
        raise ValueError(f"census line {line.get('id')}: X must be 0 or 1 and error true or false")
    k, (op, dose) = line.get("k"), OC.op_dose_of(line.get("id"))
    return {"id": line.get("id"), "k": None if k is None else int(k), "op": line.get("op", op),
            "dose": None if line.get("dose", dose) is None else float(line.get("dose", dose)), "X": int(line["X"]),
            "error": line["error"], "x_rows": list(line.get("x_rows") or [])}


def keyed(pairs: list, what: str, by_sha=None) -> tuple:
    """{(k, op, dose): reading} for readings that name an E2 unit, and the ids of those that do not. pairs: (reading,
    the SHA-256 of the pickle it read, or None). With by_sha (the E2 rows' pickles), a reading with a hash is its
    pickle's unit (refused when its id names another unit; not used when no E2 row names the pickle); a reading
    without a hash, or without by_sha, is keyed by its id."""
    by_sha = by_sha or {}
    out, other = {}, []
    for x, sha in pairs:
        k = x.get("k")
        op, dose = (x["op"], x["dose"]) if "op" in x else x["op_dose"]
        named = None if k is None or op not in ("clean",) + OPS or dose is None else (int(k), op, float(dose))
        if sha is not None and by_sha:
            key = by_sha.get(sha)
            if key is None:
                other.append(f"{x.get('id')} (its pickle is no E2 row's)")
                continue
            if named is not None and named != key:
                raise ValueError(f"{what}: {x.get('id')} names k{named[0]} {named[1]} {named[2]:g}, but its pickle is "
                                 f"k{key[0]} {key[1]} {key[2]:g}'s")
        else:
            key = named
            if key is None:
                other.append(x.get("id"))
                continue
        if key in out:
            raise ValueError(f"{what}: two records for k{key[0]} {key[1]} {key[2]}")
        out[key] = x
    return out, other


def plant_types(scope_rows, ks) -> tuple:
    """({k: plant type or None}, [k of ks without a scope line], {k: plant fields}) for the k of ks. The type is
    outcomes.plant_type of the line's plant fields (archetype, control, drive), None when its status is not ok;
    refused when a line's own type field says otherwise, or two lines of one k differ in them."""
    plants = {}
    for r in scope_rows:
        k = int(r["k"])
        if k not in ks:
            continue
        p = {x: r.get(x) for x in PLANT_KEYS}
        if plants.setdefault(k, p) != p:
            raise ValueError(f"k{k}: two scope lines with other plant fields")
        t = OC.plant_type(p) if p["status"] == "ok" else None
        if "type" in r and r["type"] != t:
            raise ValueError(f"k{k}: the scope line's type {r['type']!r} is not plant_type's {t!r}")
    types = {k: (OC.plant_type(p) if p["status"] == "ok" else None) for k, p in plants.items()}
    return types, sorted(k for k in ks if k not in plants), plants


def read_order(path: str, want_sha256: str, block=None) -> tuple:
    """The E2 M1 order of a KLISTS-H3B.json after its SHA-256 check; every k must lie in the E2 block."""
    if not want_sha256:
        raise ValueError("--klists needs --klists-sha256")
    with open(path, "rb") as fh:
        raw = fh.read()
    got = hashlib.sha256(raw).hexdigest()
    if got != str(want_sha256).lower():
        raise ValueError(f"{path}: SHA-256 {got} is not --klists-sha256 {want_sha256}")
    ks = (json.loads(raw).get("lists") or {}).get(E2_LIST[0], {}).get(E2_LIST[1])
    if not isinstance(ks, list) or not ks:
        raise ValueError(f"{path}: no lists.{E2_LIST[0]}.{E2_LIST[1]}")
    if block is None:
        kh = _load("klists_h3b")
        b = kh.block(kh.E2_BLOCK)
        block = (b["lo"], b["hi"])
    bad = sum(1 for k in ks if type(k) is not int or not block[0] <= k <= block[1])
    if bad or len(set(ks)) != len(ks):
        raise ValueError(f"{path}: {bad} listed k outside the E2 block, or a k listed twice")
    return ks, {"path": os.path.abspath(path), "sha256": got}


# ------------------------------------------------------------------------------------------------ onset and gap


def onset(series: list) -> dict:
    """series: [(dose, fired True / False / None)] including the clean twin at dose 0. Rule 5."""
    known = sorted((d, f) for d, f in series if f is not None)
    if not known:
        return {"kind": "unknown", "lo": None, "hi": None, "monotone": None}
    fired = [d for d, f in known if f]
    if not fired:
        return {"kind": "right-censored", "lo": known[-1][0], "hi": INF, "monotone": True}
    hi = fired[0]
    below = [d for d, f in known if d < hi and not f]
    mono = all(f for d, f in known if d >= hi)
    if hi == 0.0:
        kind = "fires on the clean twin"
    elif below:
        kind = "interval"
    else:
        kind = "left-open"
    lo = max(below) if below else (-INF if hi == 0.0 else 0.0)
    return {"kind": kind if mono else kind + ", not monotone", "lo": lo, "hi": hi, "monotone": mono}


def _sub(a, b):
    """a - b with infinities; inf - inf is undefined (None)."""
    if a is None or b is None or (math.isinf(a) and math.isinf(b) and (a > 0) == (b > 0)):
        return None
    return a - b


def _num(x):
    """A number as the output gives it: an infinity as the string inf or -inf."""
    return None if x is None else (x if math.isfinite(x) else ("inf" if x > 0 else "-inf"))


def gap(a: dict, lab: dict) -> dict:
    """AV-min's onset minus the labeller's (rule 6)."""
    if a["kind"] == "unknown" or lab["kind"] == "unknown":
        return {"order": "undetermined", "hz": None}
    if a["kind"].startswith("fires on the clean twin"):
        return {"order": "avmin_fires_on_clean", "hz": None}
    if a["kind"].startswith("right-censored") and lab["kind"].startswith("right-censored"):
        return {"order": "undetermined", "hz": None}
    hz = [_sub(a["lo"], lab["hi"]), _sub(a["hi"], lab["lo"])]
    if (a["lo"], a["hi"]) == (lab["lo"], lab["hi"]):
        order = "same_interval"
    elif a["lo"] >= lab["hi"]:
        order = "avmin_later"
    elif a["hi"] <= lab["lo"]:
        order = "avmin_earlier"
    else:
        order = "overlapping"
    return {"order": order, "hz": [_num(x) for x in hz]}


def _shown(o: dict, thr) -> dict:
    """An onset as the output gives it: infinities as strings, and the zone of its upper end when that is a dose and the
    draw's thresholds are known."""
    out = dict(o)
    if thr is not None and o["hi"] is not None and math.isfinite(o["hi"]) and o["hi"] > 0:
        out["zone_at_onset"] = Z.zone(o["hi"], thr[0], thr[1])["zone"]
    out["lo"], out["hi"] = _num(o["lo"]), _num(o["hi"])
    return out


# ------------------------------------------------------------------------------------------------- the analysis


def fired(det: str, s, w, y, c=None):
    """True / False / None for one detector at one unit (rules 3 and 8)."""
    if det == "census":
        return None if c is None or c["error"] else bool(c["X"])
    if det == "screen":
        return None if s is None else not s["z"]
    if det == "screen_or_proxy":
        return None if s is None else s["screen_or_proxy_rejects"]
    if det == "avmin":
        return None if w is None or w["w"] is None else bool(w["w"])
    if y is None or y["group"] == "void":
        return None
    if det == "labeller":
        return y["group"] == "Y"
    return y["group"] in ("Y", "boundary")  # labeller_any_NI: pooled


def _blank_w() -> dict:
    """AV-min's counts on one cell: its outcomes and the two cross counts that read it."""
    return {"cases": 0, "avmin": {d: 0 for d in OC.W_DECISIONS + ("pending",)}, "Y_and_avmin_accepts": 0,
            "not_Y_and_avmin_rejects": 0}


def _blank_counts() -> dict:
    """avmin holds the units whose AV-min reading counts (rule 7); avmin_apart counts the others."""
    return {"cases": 0, "screen_run": 0, "screen_rejects": 0, "screen_or_proxy_rejects": 0,
            "avmin": {d: 0 for d in OC.W_DECISIONS + ("pending",)}, "avmin_apart": 0,
            "labeller": {g: 0 for g in ("Y", "boundary", "not_Y", "void", "pending")},
            "labeller_rows": {}, "Y_and_screen_accepts": 0, "Y_and_avmin_accepts": 0, "not_Y_and_avmin_rejects": 0,
            "census_run": 0, "census_flags": 0, "census_errors": 0}


def _add_w(c: dict, u: dict) -> None:
    w, y = u["avmin"], u["labeller"]
    g = "pending" if y is None else y["group"]
    c["avmin"]["pending" if w is None else w["decision"]] += 1
    c["Y_and_avmin_accepts"] += int(g == "Y" and w is not None and w["decision"] == "ACCEPT")
    c["not_Y_and_avmin_rejects"] += int(g == "not_Y" and w is not None and w["decision"] == "REJECT")


def _add(c: dict, u: dict) -> None:
    s, y = u["screen"], u["labeller"]
    c["cases"] += 1
    if s is not None:
        c["screen_run"] += 1
        c["screen_rejects"] += int(not s["z"])
        c["screen_or_proxy_rejects"] += int(s["screen_or_proxy_rejects"])
    g = "pending" if y is None else y["group"]
    c["labeller"][g] += 1
    if y is not None:
        c["labeller_rows"][y["row"]] = c["labeller_rows"].get(y["row"], 0) + 1
    c["Y_and_screen_accepts"] += int(g == "Y" and s is not None and bool(s["z"]))
    cx = u["census"]  # rule 8: on every admitted draw, whatever its type
    if cx is not None:
        c["census_run"] += 1
        c["census_errors"] += int(cx["error"])
        c["census_flags"] += int(fired("census", None, None, None, cx) is True)
    if u["apart"] is None:
        _add_w(c, u)
    else:
        c["avmin_apart"] += 1


def _add_apart(c: dict, u: dict) -> None:
    c["cases"] += 1
    _add_w(c, u)


def analyse(mut_rows: list, screen_rows: list, avmin_rows=(), lab_records=(), doses=DOSES_V1, order=None,
            n_admit: int = N_ADMIT, y_setting=None, dev_k_min: int = OC.DEV_K_MIN, scope_rows=None,
            klist_sha256=None, census_rows=()) -> dict:
    doses = tuple(sorted(float(d) for d in doses))
    thr, infeasible = thresholds(mut_rows)
    by_sha = pickles(mut_rows)
    sc = screens(screen_rows)
    ks = sorted({k for k, _, _ in sc} | {int(r["k"]) for r in mut_rows})
    if klist_sha256 is not None:
        named = {r.get("klist_sha256") for r in mut_rows} - {None}
        if named and named != {str(klist_sha256).lower()}:
            raise ValueError(f"the E2 rows' k lists {sorted(named)} are not --klists ({klist_sha256})")
    if order is None:
        low = sum(1 for k in ks if k < dev_k_min)
        if low:
            raise ValueError(f"{low} k below {dev_k_min}: reported k need --klists and --klists-sha256")
        order = ks
    else:
        stray = sum(1 for k in ks if k not in set(order))
        if stray:
            raise ValueError(f"{stray} k of the run are not in the E2 list")
    av, av_other = keyed([(OC.w_reading(r), avmin_sha(r)) for r in avmin_rows], "AV-min rows", by_sha)
    ys = [OC.y_reading(r, setting=y_setting, check_setting=False) if y_setting else OC.y_reading(r)
          for r in lab_records]
    yk, y_other = keyed(list(zip(ys, [labeller_sha(r) for r in lab_records], strict=True)), "labeller records",
                        by_sha)
    cx, c_other = keyed([(census_reading(r), r.get("task_sha256")) for r in census_rows], "census lines", by_sha)
    types, no_type, plants = (None, None, {}) if scope_rows is None else plant_types(scope_rows, set(ks))

    def apart_label(k):
        t = (types or {}).get(k)
        return None if t in AVMIN_TYPES else (t or TYPE_UNKNOWN)

    admitted, not_admitted, not_run = [], [], []
    for k in order:
        if k not in ks:
            continue
        cl = sc.get((k, "clean", 0.0))
        if cl is None:
            not_run.append(k)
        elif cl["z"]:
            admitted.append(k)
        else:
            not_admitted.append(k)
    draws = admitted[:n_admit]
    units, flagged, no_thr = [], [], []
    for k in draws:
        known = k in thr
        p, t, mono = thr[k] if known else (None, None, None)
        if known and not mono:
            flagged.append(k)
        if not known:
            no_thr.append(k)
        ap = apart_label(k)
        for op in ("clean",) + OPS:
            for d in ((0.0,) if op == "clean" else doses):
                key = (k, op, d)
                if key in infeasible:
                    continue
                zz = Z.zone(d, p, t, mono) if op != "clean" and known else None
                label = Z.zone_label(zz) if zz is not None else (None if op == "clean" else NO_THRESHOLDS)
                units.append({"k": k, "op": op, "dose": d, "zone": None if zz is None else zz["zone"],
                              "zone_label": label, "monotone": mono, "apart": ap,
                              "screen": sc.get(key), "avmin": av.get(key), "labeller": yk.get(key),
                              "census": cx.get(key)})
    apart = {}

    def apart_of(label):
        return apart.setdefault(label, {
            "draws": [], "counts_by_op_and_zone": {op: {z: _blank_w() for z in Z.ZONES} for op in OPS},
            "counts_by_op_and_dose": {op: {f"{d:g}": _blank_w() for d in doses} for op in OPS},
            "clean_twins": _blank_w(), "onsets": {}, "gaps": {}, "gap_orders": {op: {} for op in OPS}})

    for k in draws:
        if apart_label(k) is not None:
            apart_of(apart_label(k))["draws"].append(k)
    by_zone = {op: {z: _blank_counts() for z in Z.ZONES} for op in OPS}
    by_dose = {op: {f"{d:g}": _blank_counts() for d in doses} for op in OPS}
    clean = _blank_counts()
    for u in units:
        a = None if u["apart"] is None else apart_of(u["apart"])
        if u["op"] == "clean":
            _add(clean, u)
            if a is not None:
                _add_apart(a["clean_twins"], u)
            continue
        if u["monotone"] is False:  # rule 1: a draw whose thresholds are not monotone is kept out of every count
            continue
        dk = f"{u['dose']:g}"
        _add(by_dose[u["op"]][dk], u)
        if a is not None:
            _add_apart(a["counts_by_op_and_dose"][u["op"]][dk], u)
        if u["zone"] is not None:
            _add(by_zone[u["op"]][u["zone"]], u)
            if a is not None:
                _add_apart(a["counts_by_op_and_zone"][u["op"]][u["zone"]], u)
    onsets, gaps = {}, {}
    for k in draws:
        if k in flagged:
            continue
        ap = apart_label(k)
        for op in OPS:
            us = [u for u in units if u["k"] == k and u["op"] in ("clean", op)]
            raw = {det: onset([(u["dose"], fired(det, u["screen"], u["avmin"], u["labeller"], u["census"]))
                               for u in us]) for det in DETECTORS}
            g = {"labeller": gap(raw["avmin"], raw["labeller"]),
                 "labeller_any_NI (pooled)": gap(raw["avmin"], raw["labeller_any_NI"])}
            on = {det: _shown(o, thr.get(k)) for det, o in raw.items()}
            key = f"k{k}/{op}"
            if ap is None:
                onsets[key], gaps[key] = on, g
            else:
                a = apart_of(ap)
                a["onsets"][key], a["gaps"][key] = on.pop("avmin"), g
                onsets[key] = on
    orders = {op: {} for op in OPS}
    for key, g in gaps.items():
        o = g["labeller"]["order"]
        orders[key.split("/")[1]][o] = orders[key.split("/")[1]].get(o, 0) + 1
    for a in apart.values():
        for key, g in a["gaps"].items():
            o = g["labeller"]["order"]
            a["gap_orders"][key.split("/")[1]][o] = a["gap_orders"][key.split("/")[1]].get(o, 0) + 1
    ctl = []
    for r in mut_rows:
        e, p = r.get("entry") or {}, plants.get(int(r["k"]))
        if p is not None and e.get("control") is not None and e["control"] != p["control"]:
            ctl.append([int(r["k"]), r.get("op"), float(r["dose"]), e["control"], p["control"]])
    used = {(u["k"], u["op"], u["dose"]) for u in units}
    checked = clean["census_run"] - clean["census_errors"]
    census_clean = {"checked": clean["census_run"], "errors": clean["census_errors"],
                    "not_run": clean["cases"] - clean["census_run"], "flags": clean["census_flags"],
                    "false_positive_rate": OC.rate(clean["census_flags"], checked)}

    def unused(idx, other):
        return sorted(f"k{k} {op} {d:g}" for (k, op, d) in idx if (k, op, d) not in used) + [str(x) for x in other]

    def cen(c):
        return None if c is None else ("error" if c["error"] else ("X" if c["X"] else "not X"))

    return {"doses": list(doses), "order_source": "k order (development)" if order is ks else "the E2 list",
            "draws": draws, "admitted_beyond_n": admitted[n_admit:], "not_admitted": not_admitted,
            "clean_screen_not_run": not_run, "thresholds_not_monotone": flagged, "thresholds_unknown": no_thr,
            "infeasible": [{"k": k, "op": op, "dose": d, "why": why} for (k, op, d), why in sorted(infeasible.items())
                           if k in draws],
            "draw_types": None if types is None else {str(k): types[k] for k in sorted(types)},
            "draw_types_missing": no_type, "entry_control_differs_from_scope": ctl,
            "avmin_counted_types": list(AVMIN_TYPES),
            "units": [{"k": u["k"], "op": u["op"], "dose": u["dose"], "zone": u["zone_label"],
                       "screen": None if u["screen"] is None else ("A" if u["screen"]["z"] else "R"),
                       "proxy_out": None if u["screen"] is None else u["screen"]["proxy_out"],
                       "avmin": None if u["avmin"] is None else u["avmin"]["decision"],
                       "avmin_counted": u["apart"] is None,
                       "labeller": None if u["labeller"] is None else u["labeller"]["row"],
                       "census": cen(u["census"])} for u in units],
            "counts_by_op_and_zone": by_zone, "counts_by_op_and_dose": by_dose, "clean_twins": clean,
            "census_on_clean_twins": census_clean,
            "onsets": onsets, "gaps": gaps, "gap_orders": orders, "avmin_apart": apart,
            "records_not_used": {"avmin": unused(av, av_other), "labeller": unused(yk, y_other),
                                 "census": unused(cx, c_other)}}


def summary_text(res: dict) -> str:
    out = [(f"E2: {len(res['draws'])} draws {res['draws']}, doses {res['doses']} Hz; not admitted "
            f"{res['not_admitted']}; infeasible units {len(res['infeasible'])}; thresholds unknown "
            f"{res['thresholds_unknown']}")]
    if res["draw_types"] is None:
        out.append("  plant types: not given (no --scope): every draw's AV-min reading is reported apart")
    else:
        out.append(f"  plant types of the draws: {[res['draw_types'].get(str(k)) for k in res['draws']]}; AV-min "
                   f"counts on {res['avmin_counted_types']}")
    for op in OPS:
        for z, c in res["counts_by_op_and_zone"][op].items():
            if c["cases"]:
                out.append(f"  {op} zone {z}: {c['cases']} cases; screen rejects {c['screen_rejects']} of "
                           f"{c['screen_run']}; AV-min REJECT {c['avmin']['REJECT']}, pending {c['avmin']['pending']},"
                           f" apart {c['avmin_apart']}; labeller Y {c['labeller']['Y']}, boundary "
                           f"{c['labeller']['boundary']}, pending {c['labeller']['pending']}; Y and screen accepts "
                           f"{c['Y_and_screen_accepts']}; census flags {c['census_flags']} of {c['census_run']}")
        out.append(f"  {op} AV-min against labeller onset: {res['gap_orders'][op]}")
    cc = res["census_on_clean_twins"]
    out.append(f"  diff baseline on the clean twins (false positives): {cc['flags']} of {cc['checked'] - cc['errors']}"
               f" checked; errors {cc['errors']}, not run {cc['not_run']}")
    for label, a in res["avmin_apart"].items():
        rej = sum(c["avmin"]["REJECT"] for op in OPS for c in a["counts_by_op_and_dose"][op].values())
        n = sum(c["cases"] for op in OPS for c in a["counts_by_op_and_dose"][op].values())
        out.append(f"  AV-min apart, {label}: draws {a['draws']}; REJECT {rej} of {n} units; onset gaps "
                   f"{a['gap_orders']}")
    return "\n".join(out)


# ----------------------------------------------------------------------------------------------------- collect

E2_PIN, E2_RECORD = "e2_run.json", "e2_reported.jsonl"
SCREENS_FILE, SCREEN_SCHEMA = "screens.jsonl", "h3b-e2-screen/1"
SCOPE_RECORD, SCOPE_FILE, SCOPE_SCHEMA, SCOPE_BLOCK = "e4_scope.jsonl", "scope.jsonl", "h3b-scope/1", "E2-M1"
AVMIN_RECORD, AVMIN_RESULTS = "avmin_reported.jsonl", "results.jsonl"
LAB_RECORD, LAB_RECORDS = "labeller_reported.jsonl", "records.jsonl"
CENSUS_RECORD, CENSUS_PIN, CENSUS_FILE = "e2_census.jsonl", "e2_census_run.json", "census.jsonl"
COLLECT_SCHEMA = "h3b-e2-collect/1"
DRAW_ATTEMPT = re.compile(r"^a(\d{3})$")


class Refused(ValueError):
    """collect: an input that does not hold."""


def _norm(p: str) -> str:
    return os.path.normcase(os.path.abspath(p)).replace("\\", "/").rstrip("/")


def _guard(path: str) -> str:
    if any(part.lower() == "census" for part in re.split(r"[\\/]", os.path.abspath(path))):
        raise Refused(f"{path}: collect reads nothing under a folder named census")
    return path


def _sha_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for b in iter(lambda: fh.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


class Reads:
    """Every file collect reads, with its SHA-256 (collect.json's files_read)."""

    def __init__(self):
        self.files = {}

    def jsonl(self, path: str) -> list:
        self.files[_norm(path)] = _sha_file(path)
        return OC.read_jsonl(path)

    def json(self, path: str):
        self.files[_norm(path)] = _sha_file(path)
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)


def _record(reads: Reads, path: str) -> tuple:
    """(start line, last end line) of a wrapper's run record; (None, None) without one."""
    if not os.path.isfile(path):
        return None, None
    lines = reads.jsonl(path)
    ends = [x for x in lines if x.get("event") == "end"]
    return next((x for x in lines if x.get("event") == "start"), None), (ends[-1] if ends else None)


def _finished(end) -> bool:
    return end is not None and end.get("exit") == 0


def _jobs(run: str) -> list:
    """(name, folder) of each job folder of a run, in name order; superseded/ is not a job."""
    _guard(run)
    if not os.path.isdir(run):
        raise Refused(f"{run}: no such run folder")
    return [(n, os.path.join(run, n)) for n in sorted(os.listdir(run))
            if n != "superseded" and os.path.isdir(os.path.join(run, n))]


def _draw_folders(job_dir: str) -> dict:
    """{variant: (folder, attempt)} of mutation_draw's draw folders under <job>/draw (F3_G-ind/k<k>/a<attempt>/...)."""
    out = {}
    for root, dirs, _ in os.walk(os.path.join(job_dir, "draw")):
        dirs.sort()
        m = DRAW_ATTEMPT.match(os.path.basename(root))
        if m:
            for v in ("clean", "mut"):
                if v in dirs:
                    if v in out:
                        raise Refused(f"{job_dir}: two {v} draw folders")
                    out[v] = (os.path.join(root, v), int(m.group(1)))
            dirs[:] = []
    return out


def collect_e2(run: str, reads: Reads, left: dict) -> tuple:
    """(the mutations rows of one E2 run, its pin)."""
    _guard(run)
    if not os.path.isfile(os.path.join(run, E2_PIN)):
        raise Refused(f"{run}: no {E2_PIN}, so not an E2 run of research/e2_reported.py")
    pin = reads.json(os.path.join(run, E2_PIN))
    parts = str(pin.get("op") or "").split(":")
    op = parts[0]
    try:
        dose = float(parts[1])
    except (IndexError, ValueError):
        dose = None
    if op not in OPS or dose is None:
        raise Refused(f"{run}: its pin names {pin.get('op')!r}, not M1 or M1b at a dose")
    rows = []
    for job, jd in _jobs(run):
        start, end = _record(reads, os.path.join(jd, E2_RECORD))
        if not _finished(end):
            left["e2_jobs_not_finished"].append(_norm(jd))
            continue
        sop = (start or {}).get("op") or {}
        if sop.get("op") != op or sop.get("dose") is None or float(sop["dose"]) != dose:
            raise Refused(f"{jd}: a job of {sop.get('text')!r} in a run of {pin.get('op')!r}")
        k = int(start["k"])
        recd = {e.get("variant"): e for e in end.get("draws") or []}
        found = _draw_folders(jd)
        if set(found) != set(recd):
            raise Refused(f"{jd}: its run record lists draws {sorted(recd)}, the folder holds {sorted(found)}")
        row = {"k": k, "op": op, "dose": dose, "ok": False, "why": "no clean draw", "entry": None, "attempt": None,
               "task_sha256": None, "clean_task_sha256": None, "klist_sha256": pin.get("klist_sha256"),
               "e2_run": _norm(run), "job": job}
        if "clean" not in found:
            rows.append(row)
            continue
        shas = {}
        for v, (d, _att) in found.items():
            p = os.path.join(d, "task.pkl")
            got = _sha_file(p) if os.path.isfile(p) else None
            if got != recd[v].get("task.pkl"):
                raise Refused(f"{d}: task.pkl's SHA-256 {got} is not its run record's {recd[v].get('task.pkl')}")
            shas[v] = got
        side = reads.json(os.path.join(found["mut"][0], "mutation.json")) if "mut" in found else {}
        if side.get("attempt") is not None and side["attempt"] != found["clean"][1]:
            raise Refused(f"{jd}: mutation.json's attempt {side['attempt']} is not the draw folder's")
        entry = next((e for e in ((side.get("record") or {}).get("ops") or []) if e.get("op") == op), None)
        why = ([f"infeasible ({key}): {val}" for key, val in sorted((side.get("infeasible") or {}).items())]
               + [f"not applicable ({key}): {val}" for key, val in sorted((side.get("not_applicable") or {}).items())])
        ok = entry is not None and entry.get("applied") is not False and shas.get("mut") is not None and not why
        row.update(ok=ok, why=None if ok else ("; ".join(why) or "not applied"), entry=entry,
                   attempt=found["clean"][1], task_sha256=shas.get("mut"), clean_task_sha256=shas["clean"])
        rows.append(row)
    return rows, pin


def collect_screens(run: str, by_sha: dict, reads: Reads) -> list:
    _guard(run)
    p = os.path.join(run, SCREENS_FILE)
    if not os.path.isfile(p):
        raise Refused(f"{run}: no {SCREENS_FILE} (run e2_screen.py collect --run on it first)")
    rows = reads.jsonl(p)
    for r in rows:
        if r.get("schema") != SCREEN_SCHEMA:
            raise Refused(f"{p}: a line that is not {SCREEN_SCHEMA}")
        key = (OC.k_of(r.get("id")),) + OC.op_dose_of(r.get("id"))
        if by_sha.get(r.get("task_sha256")) != key:
            raise Refused(f"{p}: the verdict line {r.get('id')} screened a pickle that is not that unit's in the E2 "
                          "runs")
    return rows


def collect_scope(run: str, reads: Reads, left: dict) -> list:
    lines = []
    for _job, jd in _jobs(run):
        start, end = _record(reads, os.path.join(jd, SCOPE_RECORD))
        if not _finished(end):
            left["scope_jobs_not_finished"].append(_norm(jd))
            continue
        if (start or {}).get("command") != "scope":
            continue
        for ln in reads.jsonl(os.path.join(jd, SCOPE_FILE)):
            if ln.get("schema") != SCOPE_SCHEMA or ln.get("block") != SCOPE_BLOCK:
                raise Refused(f"{jd}: a scope line that is not {SCOPE_SCHEMA} of block {SCOPE_BLOCK}")
            lines.append(ln)
    return lines


def regrade_lines(paths, reads: Reads) -> dict:
    """{normalised decision.json path: regrade line} from avmin_regrade.py's regrade.jsonl files
    (outcomes.regrade_index)."""
    try:
        return OC.regrade_index(paths, lambda p: reads.jsonl(_guard(p)))
    except Refused:
        raise
    except ValueError as e:
        raise Refused(str(e)) from None


def collect_avmin(run: str, regrade: dict, own_t_fit: bool, reads: Reads, left: dict) -> list:
    """Each finished job's results row at T_fit 1.25 (outcomes.at_t_fit); the rows left out are listed."""
    rows = []
    for _job, jd in _jobs(run):
        _start, end = _record(reads, os.path.join(jd, AVMIN_RECORD))
        rp = os.path.join(jd, AVMIN_RESULTS)
        if not _finished(end) or not os.path.isfile(rp):
            left["avmin_jobs_not_finished"].append(_norm(jd))
            continue
        rs = reads.jsonl(rp)
        if len(rs) != 1:
            raise Refused(f"{rp}: {len(rs)} rows, not one")
        try:
            row, why = OC.at_t_fit(rs[0], regrade.get(OC.norm_path(OC.decision_json(jd, rs[0]))), own_t_fit)
        except ValueError as e:
            raise Refused(f"{rp}: {e}") from None
        if row is None:
            if why[0] == "awaiting":
                left["avmin_awaiting_regrade"].append(_norm(jd))
            else:
                left["avmin_held"].append([_norm(jd), why[1]])
            continue
        rows.append(row)
    return rows


def collect_labeller(run: str, reads: Reads, left: dict) -> list:
    recs = []
    for _job, jd in _jobs(run):
        _start, end = _record(reads, os.path.join(jd, LAB_RECORD))
        rp = os.path.join(jd, LAB_RECORDS)
        if not _finished(end) or not os.path.isfile(rp):
            left["labeller_jobs_not_finished"].append(_norm(jd))
            continue
        recs += reads.jsonl(rp)
    return recs


def collect_census(run: str, by_sha: dict, e2_runs: set, klist, reads: Reads, left: dict) -> list:
    """The census lines (census.jsonl, rule 8) of one diff-baseline run of research/e2_census.py: each finished job's
    census.json, matched to its unit by the pickle its run record says census_x checked."""
    _guard(run)
    pp = os.path.join(run, CENSUS_PIN)
    if not os.path.isfile(pp):
        raise Refused(f"{run}: no {CENSUS_PIN}, so not a run of research/e2_census.py")
    pin = reads.json(pp)
    if _norm(str(pin.get("e2_run"))) not in e2_runs:
        raise Refused(f"{run}: it checked the draws of the E2 run {pin.get('e2_run')}, which no --e2-run names")
    if pin.get("klist_sha256") != klist:
        raise Refused(f"{run}: its k list {pin.get('klist_sha256')} is not the E2 runs' {klist}")
    lines = []
    for job, jd in _jobs(run):
        start, end = _record(reads, os.path.join(jd, CENSUS_RECORD))
        if not _finished(end):
            left["census_jobs_not_finished"].append(_norm(jd))
            continue
        dr = (start or {}).get("draw") or {}
        key = by_sha.get(dr.get("task_sha256"))
        if key is None:
            raise Refused(f"{jd}: census_x checked a pickle that is not a unit's in the E2 runs")
        k, op, dose = key
        named = (start or {}).get("k")
        if named != k or dr.get("variant") != ("clean" if op == "clean" else "mut"):
            raise Refused(f"{jd}: its record names k{named} {dr.get('variant')}, its pickle is k{k} {op}'s")
        found = _draw_folders(jd)
        if set(found) != {dr["variant"]}:
            raise Refused(f"{jd}: it holds the draw folders {sorted(found)}, not its record's {dr['variant']}")
        cj = os.path.join(found[dr["variant"]][0], "census.json")
        want = (end.get("census_json") or {}).get("sha256")
        if not os.path.isfile(cj):
            raise Refused(f"{jd}: a finished job without census.json")
        rec = reads.json(cj)
        if reads.files[_norm(cj)] != want:
            raise Refused(f"{cj}: SHA-256 {reads.files[_norm(cj)]}, not its run record's {want}")
        try:
            ind = XW.indicators(rec)
        except (KeyError, TypeError, ValueError) as e:
            raise Refused(f"{cj}: not a census.json census_x's X can be read from ({e})") from None
        name = "clean" if op == "clean" else f"{op}_{dose:g}"
        lines.append({"schema": CENSUS_SCHEMA, "id": f"k{k:05d}/{name}", "k": k, "op": op, "dose": dose,
                      "variant": dr["variant"], "task_sha256": dr["task_sha256"], "census_json_sha256": want,
                      "X": ind["X"], "X_without_frozen_tag": ind["X_without_frozen_tag"], "error": ind["error"],
                      "errors": list((rec.get("summary") or {}).get("errors") or []),
                      "x_rows": sorted({f"{f.get('channel')}:{f.get('kind')}" for f in rec.get("findings") or []
                                        if f.get("cls") == "X"}),
                      "run": _norm(run), "job": job})
    return lines


def collect(e2_runs, screen_runs=(), scope_runs=(), avmin_runs=(), regrade=(), labeller_runs=(),
            own_t_fit: bool = False, census_runs=()) -> tuple:
    """({file name: rows} for the six files, collect.json's content)."""
    if not e2_runs:
        raise Refused("collect needs an --e2-run")
    reads = Reads()
    left = {x: [] for x in ("e2_jobs_not_finished", "scope_jobs_not_finished", "avmin_jobs_not_finished",
                            "avmin_awaiting_regrade", "avmin_held", "labeller_jobs_not_finished",
                            "census_jobs_not_finished")}
    muts, pins = [], []
    for run in e2_runs:
        rows, pin = collect_e2(run, reads, left)
        muts += rows
        pins.append({"run": _norm(run), "op": pin.get("op"), "klist_sha256": pin.get("klist_sha256"),
                     "development": pin.get("development"), "rows": len(rows)})
    if len({p["klist_sha256"] for p in pins}) > 1:
        raise Refused("the E2 runs name different k lists")
    seen, clean = set(), {}
    for r in muts:
        key = (r["k"], r["op"], r["dose"])
        if key in seen:
            raise Refused(f"two E2 rows for k{key[0]} {key[1]} {key[2]:g}")
        seen.add(key)
        sha = r["clean_task_sha256"]
        if sha is not None and clean.setdefault(r["k"], sha) != sha:
            raise Refused(f"k{r['k']}: the E2 runs drew different clean pickles")
    by_sha = pickles(muts)
    scr = [x for run in screen_runs for x in collect_screens(run, by_sha, reads)]
    scope = [x for run in scope_runs for x in collect_scope(run, reads, left)]
    idx = regrade_lines(regrade, reads)
    av = [x for run in avmin_runs for x in collect_avmin(run, idx, own_t_fit, reads, left)]
    lab = [x for run in labeller_runs for x in collect_labeller(run, reads, left)]
    cen = [x for run in census_runs for x in collect_census(run, by_sha, {p["run"] for p in pins},
                                                            pins[0]["klist_sha256"], reads, left)]
    units = [(x["k"], x["op"], x["dose"]) for x in cen]
    if len(set(units)) != len(units):
        raise Refused("two census jobs of one unit")
    files = {"mutations.jsonl": muts, "screens.jsonl": scr, "scope.jsonl": scope, "avmin.jsonl": av,
             "labeller.jsonl": lab, CENSUS_FILE: cen}
    info = {"schema": COLLECT_SCHEMA, "e2_runs": pins,
            "runs": {"screen": [_norm(x) for x in screen_runs], "scope": [_norm(x) for x in scope_runs],
                     "avmin": [_norm(x) for x in avmin_runs], "avmin_regrade": [_norm(x) for x in regrade],
                     "labeller": [_norm(x) for x in labeller_runs], "census": [_norm(x) for x in census_runs]},
            "avmin_own_t_fit": bool(own_t_fit), "left_out": left, "rows": {n: len(v) for n, v in files.items()},
            "files_read": reads.files}
    return files, info


def write_collected(out: str, files: dict, info: dict) -> dict:
    if os.path.exists(out):
        raise Refused(f"{out} exists: collect writes a new folder")
    os.makedirs(out)
    shas = {}
    for name, rows in files.items():
        p = os.path.join(out, name)
        with open(p, "w", encoding="utf-8", newline="\n") as fh:
            fh.writelines(json.dumps(r, sort_keys=True, default=str) + "\n" for r in rows)
        shas[name] = _sha_file(p)
    info = dict(info, outputs=shas, written_utc=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))
    with open(os.path.join(out, "collect.json"), "w", encoding="utf-8", newline="\n") as fh:
        json.dump(info, fh, indent=1, sort_keys=True)
        fh.write("\n")
    return info


# ----------------------------------------------------------------------------------------------------- selftest

PILOT = Z.PILOT
DEV_AVMIN = "D:/worldparts-data/avmin/runs/checks-feb3039-combined/results.jsonl"  # run 1's k10022 and k10042
DEV_LABELLER = "D:/worldparts-data/labeller/runs/submin-20261014-B/records.jsonl"  # wide setting, run 1's M1 draws
DEV_E2 = "D:/worldparts-data/mutation/dev-e2"  # E2c and E2d smokes of 2026-10-19 (dev-e2 k 14002 and 14006)
DEV_E2_RUNS = ("e2c-smoke-m1-1hz", "e2c-smoke-m1-2hz", "e2c-smoke-m1b-2hz")
DEV_E2_SCREENS = "e2screen-smoke-20261019"
DEV_E2_CENSUS = "e2e-smoke-m1-2hz"  # E2e's smoke of 2026-10-19: census_x's check on k14002's clean twin and M1 at 2 Hz
VF, FX = OC.TYPES[4], OC.TYPES[3]


def _mut(k, op, dose, p=0.5, t=1.5, mono=True, ok=True):
    e = {"op": op, "dose": dose}
    if op == "M1b":
        e.update(dose_leaves_gate_prior_hz=p, dose_fails_2b_hz=t, thresholds_monotone=mono)
    return {"k": k, "op": op, "dose": dose, "ok": ok, "why": None if ok else "infeasible", "entry": e if ok else None}


def _scr(k, name, acc, proxy=1.0):
    return {"path": f"D:/x/draws\\k{k}\\{name}.pkl", "accepted": acc, "rejections": [] if acc else [["asimov"]],
            "fitcheck_proxy": proxy}


def _scope(k, control, archetype="train", drive=(False,), status="ok"):
    """A scope line of the E2 scope run (e4_scope.py, h3b-scope/1) with SCOPE-H3A's plant fields."""
    return {"schema": SCOPE_SCHEMA, "block": SCOPE_BLOCK, "k": k, "status": status, "archetype": archetype,
            "control": control, "drive": list(drive)}


def _lab(k, name, row, did=None, sha=None):
    v = {"interior": "non_identifiable", "threshold_tie": "non_identifiable", "absorbed": "absorbed"}[row]
    s = {"documented": {"overrides": dict(OC.Y_OVERRIDES), "open_rows": OC.Y_OPEN_ROWS},
         "class_V_int": {"power_0.10": v}, "class": {"power_0.10": v},
         "labels": {"primary/power_0.10:hi": row} if v == "non_identifiable" else {}}
    rec = {"schema": "labeller-record/1", "draw": {"id": did or f"head/e2/k{k}/{name}", "version": "6613304"},
           "settings": {"documented": s}}
    if sha is not None:
        rec["draw"]["task_sha256"] = sha
    return rec


def _fake_reported(base: str) -> dict:
    """A fake reported layout under base, dev-e2 k only, nothing drawn: four E2 runs, two screen runs, a scope run,
    AV-min runs with a regrade file, labeller runs, diff-baseline runs (and one whose job checked a stray pickle).
    k14002 is a fixed train, k14010 a valve_flow train; k14010's M1 at 2 Hz has a feasibility note and its M1b at 1 Hz
    no draw; k14018's jobs did not finish; k14026 has no clean draw."""
    def wj(path, obj, lines=False):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8", newline="\n") as fh:
            if lines:
                fh.writelines(json.dumps(x) + "\n" for x in obj)
            else:
                json.dump(obj, fh)
        return path

    def wb(path, data):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as fh:
            fh.write(data)
        return hashlib.sha256(data).hexdigest()

    kl = "cd" * 32
    thr = {14002: (0.5, 1.5), 14010: (1.2, 1.8)}
    out = {"e2": [], "sha": {}, "base": base}
    for op in OPS:
        for d in (1.0, 2.0):
            run = os.path.join(base, "mutation", f"e2-{op.lower()}-{d:g}hz-t")
            out["e2"].append(run)
            wj(os.path.join(run, E2_PIN), {"op": f"{op}:{d:g}", "klist_sha256": kl, "development": False})
            for k in (14002, 14010, 14018, 14026):
                jd = os.path.join(run, f"k{k}")
                start = {"event": "start", "k": k, "op": {"op": op, "dose": d, "opts": {}, "text": f"{op}:{d:g}"}}
                if k == 14018:  # an unfinished job
                    wj(os.path.join(jd, E2_RECORD), [start], lines=True)
                    continue
                if k == 14026:  # no clean draw in 10 attempts
                    wj(os.path.join(jd, E2_RECORD), [start, {"event": "end", "exit": 0, "draws": []}], lines=True)
                    continue
                dd = os.path.join(jd, "draw", "F3_G-ind", f"k{k}", "a000")
                cs = wb(os.path.join(dd, "clean", "task.pkl"), f"clean twin of k{k}".encode())
                entry = {"op": op, "dose": d, "applied": True, "control": "fixed" if k == 14002 else "valve_flow"}
                if op == "M1b":
                    entry.update(dose_leaves_gate_prior_hz=thr[k][0], dose_fails_2b_hz=thr[k][1],
                                 thresholds_monotone=True)
                side = {"record": {"ops": [entry]}, "infeasible": {}, "not_applicable": {}, "attempt": 0}
                ms = wb(os.path.join(dd, "mut", "task.pkl"), f"{op} at {d:g} Hz on k{k}".encode())
                if (k, op, d) == (14010, "M1", 2.0):
                    side["infeasible"] = {"feasibility": "valve V-1 saturated open in 3.10 % of the running steps"}
                if (k, op, d) == (14010, "M1b", 1.0):
                    os.remove(os.path.join(dd, "mut", "task.pkl"))
                    ms = None
                    side.update(record=None, infeasible={"draw": "MutationInfeasible: no such curve"})
                wj(os.path.join(dd, "mut", "mutation.json"), side)
                out["sha"][(k, "clean", 0.0)] = cs
                out["sha"][(k, op, d)] = ms
                draws = [{"variant": "clean", "task.pkl": cs}, {"variant": "mut", "task.pkl": ms}]
                wj(os.path.join(jd, E2_RECORD), [start, {"event": "end", "exit": 0, "draws": draws}], lines=True)
    sha = out["sha"]

    def line(k, name, acc, proxy=1.0):
        op, d = OC.op_dose_of(name)
        return {"schema": SCREEN_SCHEMA, "id": f"k{k:05d}/{name}", "k": k, "accepted": acc, "rejections": [],
                "fitcheck_proxy": proxy, "task_sha256": sha[(k, op, d)]}
    out["screens"] = [os.path.join(base, "mutation", "e2-screen-clean-t"), os.path.join(base, "mutation",
                                                                                        "e2-screen-mut-t")]
    wj(os.path.join(out["screens"][0], SCREENS_FILE), [line(14002, "clean", True), line(14010, "clean", True)],
       lines=True)
    wj(os.path.join(out["screens"][1], SCREENS_FILE),
       [line(k, f"{op}_{d}", not (op == "M1b" and d == "2")) for k in (14002, 14010) for op in OPS for d in ("1", "2")
        if (k, op, d) not in ((14010, "M1b", "1"), (14010, "M1", "2"))], lines=True)
    out["scope"] = os.path.join(base, "mutation", "e2-scope-t")
    sj = os.path.join(out["scope"], "p001-030")
    wj(os.path.join(sj, SCOPE_RECORD), [{"event": "start", "command": "scope"}, {"event": "end", "exit": 0}],
       lines=True)
    wj(os.path.join(sj, SCOPE_FILE), [dict(_scope(14002, "fixed"), type=FX), dict(_scope(14010, "valve_flow"), type=VF),
                                     dict(_scope(14018, "valve_flow"), type=VF), dict(_scope(14026, "fixed"), type=FX),
                                     dict(_scope(14034, None, "station", (True, True)), type=OC.TYPES[0])],
       lines=True)
    # AV-min: (k, op, dose) -> (decision as recorded, regrade: None | (T_fit, reproduces, regraded decision, rules))
    avs = {(14002, "clean", 0.0): ("ACCEPT", (1.25, True, "ACCEPT", [])),
           (14002, "M1", 1.0): ("ACCEPT", None),
           (14002, "M1", 2.0): ("REJECT", (1.25, True, "REJECT", ["R2m"])),
           (14002, "M1b", 1.0): ("ACCEPT", (1.5, True, "ACCEPT", [])),
           (14010, "clean", 0.0): ("ACCEPT", (1.25, True, "ACCEPT", [])),
           (14010, "M1", 1.0): ("ACCEPT", (1.25, True, "REJECT", ["R1"])),
           (14010, "M1", 2.0): ("REJECT", (1.25, True, "REJECT", ["R1"])),
           (14010, "M1b", 2.0): ("REJECT", (1.25, None, None, None))}
    out["avmin"], regrade = [], []
    for (k, op, d), (dec, rg) in avs.items():
        tag = "clean" if op == "clean" else f"{op.lower()}-{d:g}hz"
        variant = "clean" if op == "clean" else "mut"
        run = os.path.join(base, "avmin", f"e2-avmin-{tag}-t")
        if run not in out["avmin"]:
            out["avmin"].append(run)
        jd = os.path.join(run, f"k{k:05d}.{variant}")
        iid = f"E2-M1/k{k:05d}/{variant}"
        wj(os.path.join(jd, AVMIN_RECORD), [{"event": "start"}, {"event": "end", "exit": 0}], lines=True)
        wj(os.path.join(jd, AVMIN_RESULTS), [{"id": iid, "variant": variant, "k": k, "decision": dec,
                                             "reasons": [{"rule": "R2m"}] if dec == "REJECT" else [],
                                             "tol_source": "harness_tol_floor",
                                             "reported": {"block": "E2-M1", "k": k, "task_sha256": sha[(k, op, d)]}}],
           lines=True)
        if rg is not None:
            ln = {"id": iid, "k": k, "decision_json": os.path.join(jd, iid.replace("/", "__"), "decision.json"),
                  "t_fit": {"record": 1.5, "applied": rg[0]}, "reproduces": rg[1],
                  "record": {"decision": dec}}
            if rg[1]:
                ln["regraded"] = {"decision": rg[2], "reasons": [{"rule": x} for x in rg[3]]}
            regrade.append(ln)
    out["regrade"] = wj(os.path.join(base, "avmin", "regrade", "e2-t-tfit", "regrade.jsonl"), regrade, lines=True)
    labs = {(14002, "clean", 0.0): "absorbed", (14002, "M1", 2.0): "interior", (14010, "clean", 0.0): "absorbed",
            (14010, "M1", 1.0): "interior", (14010, "M1b", 2.0): "threshold_tie"}
    out["labeller"] = []
    for (k, op, d), row in labs.items():
        tag = "clean" if op == "clean" else f"{op.lower()}-{d:g}hz"
        run = os.path.join(base, "labeller", f"e2-lab-{tag}-t")
        if run not in out["labeller"]:
            out["labeller"].append(run)
        jd = os.path.join(run, f"k{k:05d}")
        wj(os.path.join(jd, LAB_RECORD), [{"event": "start"}, {"event": "end", "exit": 0}], lines=True)
        wj(os.path.join(jd, LAB_RECORDS), [_lab(k, "x", row, did=f"head/e2/k{k:05d}/draw", sha=sha[(k, op, d)])],
           lines=True)
    # the diff baseline (research/e2_census.py): (tag, the E2 run it reads) -> {(k, op, dose): X rows, "error", or
    # None for an unfinished job}; the clean twins are read from the M1 2 Hz run, as research/h3b_stage1.py builds them
    e2run = {(op, d): out["e2"][2 * OPS.index(op) + int(d) - 1] for op in OPS for d in (1.0, 2.0)}
    cens = {("clean", ("M1", 2.0)): {(14002, "clean", 0.0): [], (14010, "clean", 0.0): []},
            ("m1-2hz", ("M1", 2.0)): {(14002, "M1", 2.0): [("input_boundary", "convention_mismatch")],
                                      (14010, "M1", 2.0): [("input_boundary", "convention_mismatch")]},
            ("m1b-2hz", ("M1b", 2.0)): {(14002, "M1b", 2.0): "error", (14010, "M1b", 2.0): None},
            ("stray", ("M1", 2.0)): {(14002, "M1", 2.0): "stray"}}
    out["census"] = {}
    for (tag, src), units in cens.items():
        run = os.path.join(base, "mutation", f"e2-diff-{tag}-t")
        out["census"][tag] = run
        wj(os.path.join(run, CENSUS_PIN), {"block": "E2-M1", "klist_sha256": kl, "e2_run": _norm(e2run[src]),
                                           "e2_op": f"{src[0]}:{src[1]:g}", "development": False})
        for (k, op, d), x in units.items():
            variant = "clean" if op == "clean" else "mut"
            jd = os.path.join(run, f"k{k:05d}.{variant}")
            pk = "ab" * 32 if x == "stray" else sha[(k, op, d)]
            start = {"event": "start", "k": k, "draw": {"variant": variant, "attempt": 0, "task_sha256": pk}}
            if x is None:
                wj(os.path.join(jd, CENSUS_RECORD), [start], lines=True)
                continue
            rec = XW._rec("F3/G-ind", k, "6613304", [] if x in ("error", "stray") else x,
                          errors=["check d2: a crash"] if x == "error" else ())
            cj = wj(os.path.join(jd, "draw", "F3_G-ind", f"k{k}", "a000", variant, "census.json"), rec)
            end = {"event": "end", "exit": 0, "census_json": {"path": _norm(cj), "sha256": _sha_file(cj)}}
            wj(os.path.join(jd, CENSUS_RECORD), [start, end], lines=True)
    return out


def selftest(dev: bool = True, tmp=None) -> int:
    import shutil
    import tempfile

    fails = []

    def ok(cond, msg):
        if not cond:
            fails.append(msg)

    def refuses(fn, why):
        try:
            fn()
            ok(False, f"must refuse: {why}")
        except ValueError:
            pass

    # 1. onset and gap
    o = onset([(0.0, False), (0.5, False), (1.0, True), (2.0, True)])
    ok((o["kind"], o["lo"], o["hi"]) == ("interval", 0.5, 1.0), f"onset interval {o}")
    o = onset([(0.0, False), (1.0, False), (2.0, False)])
    ok((o["kind"], o["lo"], o["hi"]) == ("right-censored", 2.0, INF), "right-censored")
    o = onset([(0.0, True), (1.0, True)])
    ok(o["kind"] == "fires on the clean twin" and o["hi"] == 0.0, "fires on the clean twin")
    o = onset([(0.0, None), (1.0, None), (2.0, True)])
    ok((o["kind"], o["lo"], o["hi"]) == ("left-open", 0.0, 2.0), "left-open")
    o = onset([(0.0, False), (1.0, True), (2.0, False)])
    ok(o["kind"] == "interval, not monotone" and o["hi"] == 1.0, "not monotone")
    ok(onset([(0.0, None)])["kind"] == "unknown", "unknown")
    a, b = onset([(0.0, False), (1.0, False), (2.0, True)]), onset([(0.0, False), (1.0, True), (2.0, True)])
    ok(gap(a, b) == {"order": "avmin_later", "hz": [0.0, 2.0]}, f"gap later {gap(a, b)}")
    ok(gap(b, a)["order"] == "avmin_earlier" and gap(a, a)["order"] == "same_interval", "gap earlier, same")
    rc = onset([(0.0, False), (2.0, False)])
    ok(gap(rc, b) == {"order": "avmin_later", "hz": [1.0, "inf"]}, f"gap right-censored {gap(rc, b)}")
    ok(gap(rc, rc)["order"] == "undetermined", "both right-censored")
    ok(gap(onset([(0.0, True)]), b)["order"] == "avmin_fires_on_clean", "AV-min fires on the clean twin")
    lo = onset([(0.0, None), (2.0, True)])
    ok(gap(lo, b)["order"] == "overlapping", "overlapping intervals")

    # 2. a fake run: 3 draws (one not admitted), M1 and M1b at 1 and 2 Hz, an infeasible unit, a non-monotone draw;
    #    plant types: 11002 and 11018 valve_flow trains, 11010 and 11026 fixed trains (AV-min's reading apart)
    muts = []
    for k, p, t, mono in ((11002, 0.5, 1.5, True), (11010, 1.2, 1.8, True), (11018, 0.3, 0.9, False),
                          (11026, 0.5, 1.5, True)):
        for d in (1.0, 2.0):
            muts += [_mut(k, "M1", d, ok=not (k == 11010 and d == 2.0)), _mut(k, "M1b", d, p, t, mono)]
    scr = [_scr(11002, "clean", True), _scr(11002, "M1b_1", True, 1.3), _scr(11002, "M1b_2", False),
           _scr(11002, "M1_1", True), _scr(11002, "M1_2", True),
           _scr(11010, "clean", True), _scr(11010, "M1b_1", True), _scr(11010, "M1b_2", False),
           _scr(11010, "M1_1", True),
           _scr(11018, "clean", True), _scr(11018, "M1b_1", False), _scr(11018, "M1b_2", False),
           _scr(11026, "clean", False)]
    av = [{"id": f"x/k{k}/{n}", "decision": dec, "reasons": []} for k, n, dec in (
        (11002, "clean", "ACCEPT"), (11002, "M1_1", "ACCEPT"), (11002, "M1_2", "REJECT"), (11002, "M1b_1", "ACCEPT"),
        (11002, "M1b_2", "REJECT"), (11010, "clean", "REJECT"), (11010, "M1_1", "REJECT"),
        (11010, "M1b_1", "BAND_DEPENDENT"), (11010, "M1b_2", "REJECT"))]
    lab = [_lab(11002, "clean", "absorbed"), _lab(11002, "M1_1", "interior"), _lab(11002, "M1_2", "interior"),
           _lab(11002, "M1b_1", "absorbed"), _lab(11002, "M1b_2", "threshold_tie"), _lab(11010, "M1_1", "interior"),
           _lab(11010, "M1b_2", "interior")]
    scope = [_scope(11002, "valve_flow"), _scope(11010, "fixed"), _scope(11018, "valve_flow"),
             _scope(11026, "fixed"), _scope(11034, None, "station", (True, True))]
    # the diff baseline (rule 8): census_x flags k11002 M1 at 2 Hz and M1b at 2 Hz, errs on M1b at 1 Hz, and flags the
    # fixed draw k11010's clean twin (a false positive) and its M1 at 1 Hz; k11010's M1 at 2 Hz is infeasible
    cen = [{"schema": CENSUS_SCHEMA, "id": f"k{k}/{n}", "k": k, "op": OC.op_dose_of(n)[0], "dose": OC.op_dose_of(n)[1],
            "X": x, "error": e} for k, n, x, e in (
        (11002, "clean", 0, False), (11002, "M1_1", 0, False), (11002, "M1_2", 1, False), (11002, "M1b_1", 0, True),
        (11002, "M1b_2", 1, False), (11010, "clean", 1, False), (11010, "M1_1", 1, False), (11010, "M1_2", 1, False))]
    res = analyse(muts, scr, av, lab, doses=(1.0, 2.0), n_admit=6, scope_rows=scope, census_rows=cen)
    ok(res["draws"] == [11002, 11010, 11018] and res["not_admitted"] == [11026], f"draws {res['draws']}")
    ok(res["thresholds_not_monotone"] == [11018] and res["infeasible"] == [
        {"k": 11010, "op": "M1", "dose": 2.0, "why": "infeasible"}], "flags and infeasible units")
    ok(res["draw_types"] == {"11002": VF, "11010": FX, "11018": VF, "11026": FX} and res["draw_types_missing"] == [],
       f"draw_types of the run's k, from the scope lines (the station k11034 is not the run's): {res['draw_types']}")
    c = res["counts_by_op_and_zone"]
    ok([c["M1b"][z]["cases"] for z in "ABC"] == [1, 1, 2] and [c["M1"][z]["cases"] for z in "ABC"] == [1, 1, 1],
       f"M1b zones {[(z, c['M1b'][z]['cases']) for z in 'ABC']}")
    ok(c["M1"]["B"]["Y_and_screen_accepts"] == 1 and c["M1"]["C"]["Y_and_screen_accepts"] == 1,
       "Y and screen accepts on M1 (k11002 at 1 and 2 Hz)")
    ok(c["M1b"]["B"]["screen_or_proxy_rejects"] == 1 and c["M1b"]["B"]["screen_rejects"] == 0
       and c["M1b"]["C"]["screen_rejects"] == 2, "the proxy reading")
    # AV-min counts on the valve_flow draw k11002 only; the fixed draw k11010's outcomes are apart
    ok(c["M1"]["A"]["avmin"]["REJECT"] == 0 and c["M1"]["A"]["avmin_apart"] == 1
       and c["M1b"]["A"]["avmin"]["BAND_DEPENDENT"] == 0 and c["M1b"]["A"]["avmin_apart"] == 1,
       "AV-min on the fixed draw is not counted")
    ok(c["M1"]["C"]["avmin"]["REJECT"] == 1 and c["M1b"]["C"]["avmin"]["REJECT"] == 1
       and c["M1b"]["C"]["avmin_apart"] == 1, "AV-min outcomes on the valve_flow draw")
    ok(all(sum(x["avmin"].values()) + x["avmin_apart"] == x["cases"] for op in OPS for x in c[op].values()),
       "every case is an AV-min count or apart")
    fx = res["avmin_apart"][FX]
    ok(fx["draws"] == [11010] and list(res["avmin_apart"]) == [FX], f"apart {list(res['avmin_apart'])}")
    ok(fx["counts_by_op_and_zone"]["M1"]["A"]["avmin"]["REJECT"] == 1
       and fx["counts_by_op_and_zone"]["M1b"]["A"]["avmin"]["BAND_DEPENDENT"] == 1
       and fx["counts_by_op_and_dose"]["M1b"]["2"]["avmin"]["REJECT"] == 1 and fx["clean_twins"]["avmin"]["REJECT"]
       == 1, "the fixed draw's AV-min outcomes, apart")
    ok(fx["counts_by_op_and_dose"]["M1b"]["2"]["not_Y_and_avmin_rejects"] == 0
       and res["counts_by_op_and_dose"]["M1b"]["2"]["Y_and_avmin_accepts"] == 0
       and c["M1"]["B"]["Y_and_avmin_accepts"] == 1, "AV-min's cross counts follow its reading")
    ok(res["clean_twins"]["avmin"]["ACCEPT"] == 1 and res["clean_twins"]["avmin"]["pending"] == 1
       and res["clean_twins"]["avmin_apart"] == 1, "clean twins: AV-min counted on the valve_flow draws only")
    ok(c["M1b"]["C"]["labeller"]["boundary"] == 1 and c["M1b"]["C"]["labeller_rows"] == {"threshold_tie": 1,
                                                                                          "interior": 1},
       "a boundary case counted apart")
    ok(c["M1b"]["C"]["labeller"]["Y"] == 1 and c["M1b"]["C"]["Y_and_screen_accepts"] == 0,
       "Y interior where the screen rejects is not a Y-and-Z case (the labeller stays on every draw)")
    ok(sum(v["cases"] for op in ("M1", "M1b") for v in c[op].values()) == 7, "counted units: 11018 kept out")
    on = res["onsets"]
    ok(on["k11002/M1b"]["screen"]["lo"] == 1.0 and on["k11002/M1b"]["screen"]["hi"] == 2.0, "screen onset")
    ok(on["k11002/M1b"]["screen_or_proxy"]["hi"] == 1.0, "screen or proxy fires earlier")
    ok(on["k11002/M1"]["labeller"]["kind"] == "interval" and on["k11002/M1"]["labeller"]["hi"] == 1.0,
       "labeller onset on M1")
    ok(on["k11002/M1"]["screen"]["kind"] == "right-censored", "the screen never fires on M1")
    ok("k11018/M1" not in on, "no onset for a non-monotone draw")
    ok("avmin" in on["k11002/M1"] and "avmin" not in on["k11010/M1"] and "screen" in on["k11010/M1"]
       and fx["onsets"]["k11010/M1"]["kind"] == "fires on the clean twin", "AV-min's onset on the fixed draw, apart")
    g = res["gaps"]
    ok(g["k11002/M1"]["labeller"] == {"order": "avmin_later", "hz": [0.0, 2.0]}, f"gap {g['k11002/M1']}")
    ok("k11010/M1" not in g and fx["gaps"]["k11010/M1"]["labeller"]["order"] == "avmin_fires_on_clean",
       "AV-min rejects the fixed draw's clean twin: its gap is apart")
    ok(g["k11002/M1b"]["labeller"] == {"order": "avmin_earlier", "hz": ["-inf", 0.0]},
       f"labeller never interior on M1b up to 2 Hz, AV-min fires at 2 Hz: {g['k11002/M1b']}")
    ok(g["k11002/M1b"]["labeller_any_NI (pooled)"]["order"] == "same_interval", "pooled reading")
    ok(res["gap_orders"]["M1"] == {"avmin_later": 1} and fx["gap_orders"]["M1"] == {"avmin_fires_on_clean": 1},
       f"orders {res['gap_orders']}, apart {fx['gap_orders']}")
    u = {(x["k"], x["op"], x["dose"]): x for x in res["units"]}
    ok(u[(11010, "M1", 1.0)]["avmin"] == "REJECT" and not u[(11010, "M1", 1.0)]["avmin_counted"]
       and u[(11002, "M1", 1.0)]["avmin_counted"], "units list AV-min on every draw, with avmin_counted")
    # the diff baseline (rule 8): on every admitted draw, the fixed one included
    cd = res["counts_by_op_and_dose"]
    ok([(cd["M1"][x]["census_run"], cd["M1"][x]["census_flags"]) for x in ("1", "2")] == [(2, 1), (1, 1)]
       and (cd["M1b"]["1"]["census_run"], cd["M1b"]["1"]["census_errors"], cd["M1b"]["1"]["census_flags"]) == (1, 1, 0)
       and c["M1"]["A"]["census_flags"] == 1 and c["M1"]["A"]["avmin_apart"] == 1,
       f"census counts by dose and zone, the fixed draw counted: {[(x, cd['M1'][x]['census_flags']) for x in cd['M1']]}")
    cc = res["census_on_clean_twins"]
    ok((cc["checked"], cc["errors"], cc["not_run"], cc["flags"]) == (2, 0, 1, 1)
       and cc["false_positive_rate"] == OC.rate(1, 2), f"census on the clean twins {cc}")
    ok((on["k11002/M1"]["census"]["kind"], on["k11002/M1"]["census"]["lo"], on["k11002/M1"]["census"]["hi"])
       == ("interval", 1.0, 2.0) and (on["k11002/M1b"]["census"]["lo"], on["k11002/M1b"]["census"]["hi"]) == (0.0, 2.0)
       and on["k11010/M1"]["census"]["kind"] == "fires on the clean twin", "census onsets (an error is unknown)")
    ok(u[(11002, "M1b", 1.0)]["census"] == "error" and u[(11002, "M1", 2.0)]["census"] == "X"
       and u[(11018, "M1b", 1.0)]["census"] is None and res["records_not_used"]["census"] == ["k11010 M1 2"],
       "census in units; the infeasible unit's line is not used")
    refuses(lambda: analyse(muts, scr, census_rows=[dict(cen[0], schema="x")]), "a census line of another schema")
    refuses(lambda: analyse(muts, scr, census_rows=[dict(cen[0], X=2)]), "a census line whose X is not 0 or 1")
    refuses(lambda: analyse(muts, scr, census_rows=cen + cen[:1]), "two census lines for one unit")
    # without scope lines every draw's type is unknown, and AV-min's reading is apart
    nt = analyse(muts, scr, av, lab, doses=(1.0, 2.0))
    ok(nt["draw_types"] is None and list(nt["avmin_apart"]) == [TYPE_UNKNOWN]
       and nt["avmin_apart"][TYPE_UNKNOWN]["draws"] == [11002, 11010, 11018] and nt["gaps"] == {}
       and nt["counts_by_op_and_zone"]["M1"]["C"]["avmin_apart"] == 1, "no scope lines: types unknown")
    nt = analyse(muts, scr, av, lab, doses=(1.0, 2.0), scope_rows=scope[1:])
    ok(nt["draw_types_missing"] == [11002] and nt["avmin_apart"][TYPE_UNKNOWN]["draws"] == [11002],
       "a draw without a scope line: type unknown, apart")
    refuses(lambda: analyse(muts, scr, scope_rows=scope + [_scope(11002, "fixed")]), "two scope lines that differ")
    refuses(lambda: analyse(muts, scr, scope_rows=[dict(_scope(11002, "valve_flow"), type=FX)]),
            "a scope line whose type is not plant_type's")
    # thresholds: from an infeasible unit's entry, or unknown when no M1b entry exists
    m3 = [dict(m) for m in muts]
    for i, m in enumerate(m3):
        if m["k"] == 11002 and m["op"] == "M1b":
            m3[i] = dict(m, ok=False, why="infeasible (feasibility): valve saturated") if m["dose"] == 1.0 else \
                dict(m, ok=False, why="infeasible (draw): MutationInfeasible", entry=None)
        if m["k"] == 11010 and m["op"] == "M1b":
            m3[i] = dict(m, ok=False, why="infeasible (draw): MutationInfeasible", entry=None)
    r3 = analyse(m3, scr, av, lab, doses=(1.0, 2.0), scope_rows=scope)
    u3 = {(x["k"], x["op"], x["dose"]): x for x in r3["units"]}
    ok(r3["thresholds_unknown"] == [11010] and u3[(11002, "M1", 1.0)]["zone"] == "B"
       and u3[(11010, "M1", 1.0)]["zone"] == NO_THRESHOLDS, "thresholds from an infeasible unit's entry; unknown")
    ok(r3["counts_by_op_and_dose"]["M1"]["1"]["cases"] == 2 and r3["counts_by_op_and_zone"]["M1"]["A"]["cases"] == 0
       and "zone_at_onset" not in r3["onsets"]["k11010/M1"]["labeller"]
       and r3["onsets"]["k11002/M1"]["labeller"]["zone_at_onset"] == "B",
       "a draw with no thresholds counts by dose, not by zone")
    refuses(lambda: analyse(muts, scr + scr[:1]), "two screen rows for one unit")
    refuses(lambda: analyse(muts, scr, av + av[:1]), "two AV-min rows for one unit")
    refuses(lambda: analyse(muts, scr, dev_k_min=11003), "a k below the floor without --klists")
    refuses(lambda: analyse(muts, scr, order=[11002]), "run k not in the E2 list")
    m2 = [dict(m) for m in muts]
    m2[1] = _mut(11002, "M1b", 1.0, 0.6, 1.5)
    refuses(lambda: analyse(m2, scr), "M1b rows that disagree on the thresholds")
    ok(analyse(muts, scr, order=[11010, 11002, 11018, 11026], n_admit=1)["draws"] == [11010], "the list's order")

    # 3. collect on a fake reported layout (dev-e2 k), then analyse on its folder
    base = tmp or tempfile.mkdtemp(prefix="e2-selftest-")
    work = os.path.join(base, "e2-collect")
    if os.path.exists(work):
        shutil.rmtree(work)
    fk = _fake_reported(os.path.join(work, "data"))
    sha = fk["sha"]
    cruns = [fk["census"][x] for x in ("clean", "m1-2hz", "m1b-2hz")]
    files, info = collect(fk["e2"], fk["screens"], [fk["scope"]], fk["avmin"], [fk["regrade"]], fk["labeller"],
                          census_runs=cruns)
    outd = os.path.join(work, "collected")
    info = write_collected(outd, files, info)
    ok(sorted(os.listdir(outd)) == sorted(list(files) + ["collect.json"]) and len(files) == 6,
       "collect writes its seven files")
    mr = {(r["k"], r["op"], r["dose"]): r for r in OC.read_jsonl(os.path.join(outd, "mutations.jsonl"))}
    ok(len(mr) == 12 and mr[(14010, "M1b", 2.0)]["entry"]["dose_fails_2b_hz"] == 1.8 and mr[(14010, "M1b", 2.0)]["ok"],
       f"mutations rows from the runs: {sorted(mr)}")
    ok(not mr[(14010, "M1", 2.0)]["ok"] and mr[(14010, "M1", 2.0)]["why"].startswith("infeasible (feasibility)")
       and mr[(14010, "M1", 2.0)]["task_sha256"] == sha[(14010, "M1", 2.0)], "a feasibility note: not ok")
    ok(not mr[(14010, "M1b", 1.0)]["ok"] and mr[(14010, "M1b", 1.0)]["task_sha256"] is None
       and mr[(14026, "M1", 1.0)]["why"] == "no clean draw", "no mutated draw; no clean draw")
    left = info["left_out"]
    ok(len(left["e2_jobs_not_finished"]) == 4 and all(x.endswith("/k14018") for x in left["e2_jobs_not_finished"]),
       f"unfinished E2 jobs listed: {left['e2_jobs_not_finished']}")
    ok(len(left["avmin_awaiting_regrade"]) == 1 and left["avmin_awaiting_regrade"][0].endswith("/k14002.mut")
       and len(left["avmin_held"]) == 1 and "T_fit 1.5" in left["avmin_held"][0][1],
       f"AV-min rows without a regrade at T_fit 1.25: {left['avmin_awaiting_regrade']}, {left['avmin_held']}")
    ok(info["rows"]["avmin.jsonl"] == 6, f"AV-min rows kept: {info['rows']}")
    rows14010 = [r for r in OC.read_jsonl(os.path.join(outd, "avmin.jsonl")) if r["k"] == 14010]
    m1 = [r for r in rows14010 if r["reported"]["task_sha256"] == sha[(14010, "M1", 1.0)]][0]
    ok(m1["decision"] == "REJECT" and m1["decision_as_recorded"] == "ACCEPT" and m1["reasons"] == [{"rule": "R1"}]
       and m1["t_fit_source"] == "regrade at T_fit 1.25", "the regrade's decision at T_fit 1.25 replaces the row's")
    ok(info["files_read"] and all(len(v) == 64 for v in info["files_read"].values()), "files read, with SHA-256")
    cl = {(r["k"], r["op"], r["dose"]): r for r in OC.read_jsonl(os.path.join(outd, CENSUS_FILE))}
    ok(len(cl) == 5 and cl[(14002, "M1", 2.0)]["X"] == 1 and cl[(14002, "M1", 2.0)]["x_rows"] == [
        "input_boundary:convention_mismatch"] and cl[(14002, "M1b", 2.0)]["error"] and cl[(14002, "clean", 0.0)]["X"] == 0
       and cl[(14002, "M1", 2.0)]["task_sha256"] == sha[(14002, "M1", 2.0)] and cl[(14002, "M1", 2.0)]["id"] ==
       "k14002/M1_2", f"census lines: {sorted(cl)}")
    ok(len(left["census_jobs_not_finished"]) == 1 and left["census_jobs_not_finished"][0].endswith("/k14010.mut"),
       f"an unfinished census job is listed: {left['census_jobs_not_finished']}")
    rc = analyse(OC.read_jsonl(os.path.join(outd, "mutations.jsonl")), OC.read_jsonl(os.path.join(outd,
                                                                                               "screens.jsonl")),
                 OC.read_jsonl(os.path.join(outd, "avmin.jsonl")), OC.read_jsonl(os.path.join(outd, "labeller.jsonl")),
                 doses=(1.0, 2.0), scope_rows=OC.read_jsonl(os.path.join(outd, "scope.jsonl")),
                 klist_sha256="cd" * 32, census_rows=OC.read_jsonl(os.path.join(outd, CENSUS_FILE)))
    ok(rc["draws"] == [14002, 14010] and rc["clean_screen_not_run"] == [14026], f"collected draws {rc['draws']}")
    ok(rc["draw_types"] == {"14002": FX, "14010": VF, "14026": FX}, f"collected draw types {rc['draw_types']}")
    uc = {(x["k"], x["op"], x["dose"]): x for x in rc["units"]}
    ok([uc[(14002, "M1", 1.0)]["zone"], uc[(14002, "M1b", 2.0)]["zone"], uc[(14010, "M1", 1.0)]["zone"],
        uc[(14010, "M1b", 2.0)]["zone"]] == ["B", "C", "A", "C"], "zones from mutation.json's M1b entries")
    ok((14010, "M1", 2.0) not in uc and (14010, "M1b", 1.0) not in uc
       and {(x["k"], x["op"], x["dose"]) for x in rc["infeasible"]} == {(14010, "M1", 2.0), (14010, "M1b", 1.0)},
       f"infeasible units {rc['infeasible']}")
    ok(uc[(14010, "M1", 1.0)]["labeller"] == "interior" and uc[(14002, "M1", 2.0)]["labeller"] == "interior"
       and uc[(14010, "M1b", 2.0)]["labeller"] == "threshold_tie", "labeller records matched by their pickles")
    ok(uc[(14010, "M1", 1.0)]["avmin"] == "REJECT" and uc[(14010, "M1b", 2.0)]["avmin"] == "REJECT"
       and uc[(14002, "M1", 1.0)]["avmin"] is None and uc[(14002, "M1b", 1.0)]["avmin"] is None,
       "AV-min rows matched by their pickles; held and awaiting rows pending")
    ok(uc[(14002, "M1b", 2.0)]["screen"] == "R" and uc[(14002, "clean", 0.0)]["screen"] == "A", "screens matched")
    ok(rc["records_not_used"]["avmin"] == ["k14010 M1 2"], f"the infeasible unit's AV-min row is not used: "
                                                          f"{rc['records_not_used']}")
    ok(rc["onsets"]["k14010/M1"]["avmin"]["kind"] == "interval" and rc["gaps"]["k14010/M1"]["labeller"]["order"]
       == "same_interval" and rc["avmin_apart"][FX]["onsets"]["k14002/M1"]["hi"] == 2.0,
       "AV-min on the valve_flow draw counts; on the fixed draw it is apart")
    ok(rc["counts_by_op_and_dose"]["M1"]["2"]["Y_and_screen_accepts"] == 1, "the screen's cross count on every draw")
    ok(rc["entry_control_differs_from_scope"] == [], "the records' control agrees with the scope lines")
    ok(uc[(14002, "M1", 2.0)]["census"] == "X" and uc[(14002, "M1b", 2.0)]["census"] == "error"
       and uc[(14010, "M1b", 2.0)]["census"] is None and uc[(14010, "clean", 0.0)]["census"] == "not X"
       and rc["records_not_used"]["census"] == ["k14010 M1 2"]
       and rc["counts_by_op_and_dose"]["M1"]["2"]["census_flags"] == 1
       and rc["census_on_clean_twins"]["false_positive_rate"] == OC.rate(0, 2),
       "census lines matched by their pickles; the fixed draw k14002 counts; no false positive on the clean twins")
    refuses(lambda: collect(fk["e2"][2:], census_runs=[fk["census"]["clean"]]),
            "a census run whose pin names an E2 run not given")
    refuses(lambda: collect(fk["e2"], census_runs=[fk["census"]["stray"]]), "a census job of a pickle no E2 row names")
    refuses(lambda: collect(fk["e2"], census_runs=[fk["census"]["clean"]] * 2), "two census jobs of one unit")
    cjp = os.path.join(fk["census"]["m1-2hz"], "k14002.mut", "draw", "F3_G-ind", "k14002", "a000", "mut",
                       "census.json")
    with open(cjp, "ab") as fh:
        fh.write(b" ")
    refuses(lambda: collect(fk["e2"], census_runs=[fk["census"]["m1-2hz"]]),
            "a census.json whose SHA-256 is not its run record's")
    refuses(lambda: analyse(files["mutations.jsonl"], files["screens.jsonl"], klist_sha256="ef" * 32),
            "E2 rows of another k list")
    refuses(lambda: analyse(files["mutations.jsonl"], files["screens.jsonl"],
                            lab_records=[_lab(14002, "x", "absorbed", did="head/e2/k14002/M1_1",
                                              sha=sha[(14002, "M1b", 2.0)])]),
            "a record whose id names another unit than its pickle")
    stray = analyse(files["mutations.jsonl"], files["screens.jsonl"],
                    lab_records=[_lab(14002, "x", "absorbed", sha="ab" * 32)])
    ok(stray["records_not_used"]["labeller"] == ["head/e2/k14002/x (its pickle is no E2 row's)"],
       "a record of another pickle is not used")
    own = collect(fk["e2"], avmin_runs=fk["avmin"], regrade=[fk["regrade"]], own_t_fit=True)[0]["avmin.jsonl"]
    ok(len(own) == 7, "--avmin-own-t-fit keeps the row with no regrade line (development)")
    refuses(lambda: write_collected(outd, files, info), "an existing output folder")
    refuses(lambda: collect(fk["e2"] + fk["e2"][:1]), "two rows for one unit")
    bad = os.path.join(fk["base"], "census", "x")
    refuses(lambda: collect([bad]), "a folder under census")
    pk = os.path.join(fk["e2"][0], "k14002", "draw", "F3_G-ind", "k14002", "a000", "mut", "task.pkl")
    with open(pk, "ab") as fh:
        fh.write(b"!")
    refuses(lambda: collect(fk["e2"][:1]), "a pickle whose SHA-256 is not its run record's")
    refuses(lambda: collect(fk["e2"][1:], fk["screens"]), "a verdict line of a pickle no E2 run drew")

    # 4. the pilot (development, in the repository): the zone counts of E2-DOSE-ZONES and the pilot report
    pilot_ok = smoke_ok = None
    if os.path.exists(os.path.join(PILOT, "screens.jsonl")):
        mut = OC.read_jsonl(os.path.join(PILOT, "mutations.jsonl"))
        scr = OC.read_jsonl(os.path.join(PILOT, "screens.jsonl"))
        res = analyse(mut, scr, doses=Z.PILOT_DOSES)
        ok(res["draws"] == [10002, 10022, 10042, 10046, 10050, 10054] and res["not_admitted"] == [10018, 10038],
           "pilot: 6 admitted, k10018 and k10038 not")
        c = res["counts_by_op_and_zone"]["M1b"]
        ok([c[z]["cases"] for z in Z.ZONES] == [13, 11, 12], "pilot: cases per zone 13 / 11 / 12 (as e2_zones)")
        ok([c[z]["screen_rejects"] for z in Z.ZONES] == [0, 3, 8], "pilot: M1b screen rejects 0 / 3 / 8")
        m1 = res["counts_by_op_and_zone"]["M1"]
        ok(sum(m1[z]["screen_run"] for z in Z.ZONES) == 12 and sum(m1[z]["screen_rejects"] for z in Z.ZONES) == 0,
           "pilot: M1 screened 12 times, accepted 12 of 12")
        on = res["onsets"]
        ok((on["k10022/M1b"]["screen"]["lo"], on["k10022/M1b"]["screen"]["hi"]) == (0.25, 0.5), "k10022 M1b onset")
        ok((on["k10046/M1b"]["screen"]["lo"], on["k10046/M1b"]["screen"]["hi"]) == (1.0, 2.0), "k10046 M1b onset")
        ok(on["k10046/M1b"]["screen_or_proxy"]["hi"] == 1.0, "k10046: the proxy is out of band at 1 Hz (1.29)")
        ok((on["k10054/M1b"]["screen"]["lo"], on["k10054/M1b"]["screen"]["hi"]) == (0.1, 0.25), "k10054 onset")
        ok(on["k10002/M1b"]["screen"]["kind"] == "right-censored" and on["k10050/M1b"]["screen"]["lo"] == 3.0,
           "k10002 and k10050: the screen never rejects M1b")
        ok(on["k10046/M1b"]["screen"]["zone_at_onset"] == "C", "k10046's screen onset lies in zone C")
        v1 = analyse(mut, scr)
        ok(v1["doses"] == [1.0, 2.0] and sum(v1["counts_by_op_and_zone"]["M1b"][z]["cases"] for z in Z.ZONES) == 12,
           "pilot at v1's doses: 12 M1b cases")
        pilot_ok = True
        # 5. development AV-min and labeller records on run 1's draws (wide setting; old builds). The pilot's draws
        #    are DOL trains (M1 applies only there); their plant types are made here from selection.json's control,
        #    for this test only.
        if dev and os.path.exists(DEV_AVMIN) and os.path.exists(DEV_LABELLER):
            with open(os.path.join(PILOT, "selection.json"), encoding="utf-8") as fh:
                pscope = [_scope(int(x["k"]), x["control"]) for x in json.load(fh)["chosen"]]
            res = analyse(mut, scr, OC.read_jsonl(DEV_AVMIN), OC.read_jsonl(DEV_LABELLER), doses=Z.PILOT_DOSES,
                          y_setting="wide", scope_rows=pscope)
            on, g, fx = res["onsets"], res["gaps"], res["avmin_apart"].get(FX) or {"onsets": {}, "gaps": {}}
            ok(res["draw_types"]["10022"] == FX and res["draw_types"]["10042"] == VF, "dev: pilot plant types")
            ok((on["k10042/M1"]["avmin"]["lo"], on["k10042/M1"]["avmin"]["hi"]) == (2.0, 3.0), "dev: k10042 AV-min")
            ok("avmin" not in on["k10022/M1"] and fx["onsets"]["k10022/M1"]["kind"] == "fires on the clean twin",
               "dev: k10022 (a fixed train): its rejected clean twin is reported apart")
            ok((on["k10022/M1"]["labeller"]["lo"], on["k10022/M1"]["labeller"]["hi"]) == (0.0, 2.0),
               "dev: k10022 labeller interior from 2 Hz, clean absorbed")
            ok(on["k10042/M1"]["labeller"]["kind"] == "right-censored"
               and on["k10042/M1"]["labeller_any_NI"]["kind"] == "left-open", "dev: k10042 NI without a label")
            ok(g["k10042/M1"]["labeller"]["order"] == "avmin_earlier", "dev: k10042 gap")
            ok(fx["gaps"]["k10022/M1"]["labeller"]["order"] == "avmin_fires_on_clean", "dev: k10022 gap, apart")
            ok("k10022 M1 2" not in res["records_not_used"]["labeller"] and any(
                x.startswith(("D1", "dev")) for x in res["records_not_used"]["avmin"]),
               "dev: rows of other draws listed, not used")
            print("e2 selftest, development (pilot, run 1's AV-min and wide labeller records):")
            print(summary_text(res))
    # 6. the dev-e2 smokes of 2026-10-19 (read only): collect and analyse what E2c and E2d wrote for k14002
    if dev and all(os.path.isdir(os.path.join(DEV_E2, x)) for x in DEV_E2_RUNS + (DEV_E2_SCREENS,)):
        dcen = [os.path.join(DEV_E2, DEV_E2_CENSUS)] if os.path.isdir(os.path.join(DEV_E2, DEV_E2_CENSUS)) else []
        files, info = collect([os.path.join(DEV_E2, x) for x in DEV_E2_RUNS], [os.path.join(DEV_E2, DEV_E2_SCREENS)],
                              census_runs=dcen)
        res = analyse(files["mutations.jsonl"], files["screens.jsonl"], census_rows=files[CENSUS_FILE])
        u = {(x["k"], x["op"], x["dose"]): x for x in res["units"]}
        m1b = [r for r in files["mutations.jsonl"] if (r["k"], r["op"], r["dose"]) == (14002, "M1b", 2.0)]
        ok(len(m1b) == 1 and m1b[0]["ok"] and m1b[0]["entry"]["thresholds_monotone"] is True
           and m1b[0]["entry"]["dose_leaves_gate_prior_hz"] == 0.0083 and m1b[0]["entry"]["dose_fails_2b_hz"] == 1.003,
           "dev-e2: mutation.json's M1b entry records the thresholds (k14002: p 0.0083 Hz, t 1.003 Hz)")
        ok(14002 in res["draws"] and u[(14002, "M1b", 1.0)]["zone"].startswith("B (near")
           and u[(14002, "M1b", 2.0)]["zone"] == "C" and u[(14002, "M1b", 2.0)]["screen"] == "A"
           and u[(14002, "M1b", 2.0)]["proxy_out"] is True and u[(14002, "clean", 0.0)]["screen"] == "A",
           f"dev-e2: k14002's zones and screens {[(k, v['zone'], v['screen']) for k, v in u.items() if k[0] == 14002]}")
        if dcen:
            cm = {(r["k"], r["op"], r["dose"]): r for r in files[CENSUS_FILE]}
            ok(sorted(cm) == [(14002, "M1", 2.0), (14002, "clean", 0.0)] and u[(14002, "clean", 0.0)]["census"] == "not X"
               and u[(14002, "M1", 2.0)]["census"] == "X"
               and cm[(14002, "M1", 2.0)]["x_rows"] == ["input_boundary:convention_mismatch"]
               and (res["onsets"]["k14002/M1"]["census"]["kind"], res["onsets"]["k14002/M1"]["census"]["hi"])
               == ("interval", 2.0), f"dev-e2: the diff baseline flags M1 at 2 Hz, not the clean twin: {cm}")
        smoke_ok = True
        print(f"e2 selftest, dev-e2 smokes: {info['rows']}; {summary_text(res).splitlines()[0]}")
    if not tmp:
        shutil.rmtree(base, ignore_errors=True)
    if fails:
        print(f"e2_analysis selftest: FAIL ({len(fails)})")
        for f in fails:
            print("  -", f)
        return 1
    print(f"e2_analysis selftest: OK (onset and gap rules, a fake run with the diff baseline, collect on a fake reported "
          f"layout; pilot {'reproduced' if pilot_ok else 'absent'}; dev-e2 smokes {'read' if smoke_ok else 'absent'})")
    return 0


# ---------------------------------------------------------------------------------------------------------- CLI


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    a = sp.add_parser("collect")
    a.add_argument("--e2-run", action="append", required=True)
    a.add_argument("--screen-run", action="append", default=[])
    a.add_argument("--scope-run", action="append", default=[])
    a.add_argument("--avmin-run", action="append", default=[])
    a.add_argument("--avmin-regrade", action="append", default=[])
    a.add_argument("--avmin-own-t-fit", action="store_true",
                   help="development only: keep AV-min rows with no regrade line, at the decide's own T_fit")
    a.add_argument("--labeller-run", action="append", default=[])
    a.add_argument("--census-run", action="append", default=[])
    a.add_argument("--out", required=True)
    a = sp.add_parser("analyse")
    a.add_argument("--run", required=True)
    a.add_argument("--scope", action="append", default=None)
    a.add_argument("--avmin", action="append", default=[])
    a.add_argument("--labeller", action="append", default=[])
    a.add_argument("--census", action="append", default=[])
    a.add_argument("--doses", default=",".join(f"{d:g}" for d in DOSES_V1))
    a.add_argument("--klists", default=None)
    a.add_argument("--klists-sha256", default=None)
    a.add_argument("--n-admit", type=int, default=N_ADMIT)
    a.add_argument("--y-setting", default=None, help="development only: another labeller setting, no A(a) check")
    a.add_argument("--out", default=None)
    a = sp.add_parser("selftest")
    a.add_argument("--no-dev", action="store_true")
    a.add_argument("--tmp", default=None)
    a = ap.parse_args(argv)
    if a.cmd == "selftest":
        return selftest(not a.no_dev, a.tmp)
    if a.cmd == "collect":
        try:
            files, info = collect(a.e2_run, a.screen_run, a.scope_run, a.avmin_run, a.avmin_regrade, a.labeller_run,
                                  a.avmin_own_t_fit, a.census_run)
            info = write_collected(a.out, files, info)
        except Refused as e:
            print(f"refused: {e}", file=sys.stderr)
            return 2
        left = {x: len(v) for x, v in info["left_out"].items() if v}
        print(f"collected into {a.out}: {info['rows']}; left out: {left}")
        return 0
    order, kinfo = None, None
    if a.klists:
        order, kinfo = read_order(a.klists, a.klists_sha256)
    elif a.klists_sha256:
        raise SystemExit("--klists-sha256 without --klists")
    scope = None if a.scope is None else [r for p in a.scope for r in OC.read_jsonl(p)]
    res = analyse(OC.read_jsonl(os.path.join(a.run, "mutations.jsonl")),
                  OC.read_jsonl(os.path.join(a.run, "screens.jsonl")),
                  [r for p in a.avmin for r in OC.read_jsonl(p)], [r for p in a.labeller for r in OC.read_jsonl(p)],
                  tuple(float(x) for x in a.doses.split(",")), order, a.n_admit, a.y_setting, scope_rows=scope,
                  klist_sha256=None if kinfo is None else kinfo["sha256"],
                  census_rows=[r for p in a.census for r in OC.read_jsonl(p)])
    paths = {x: [os.path.abspath(p) for p in getattr(a, x) or []] for x in ("scope", "avmin", "labeller", "census")}
    res["inputs"] = dict(paths, run=os.path.abspath(a.run), klists=kinfo, y_setting=a.y_setting or OC.Y_SETTING)
    print(summary_text(res))
    if a.out:
        if os.path.exists(a.out):
            raise SystemExit(f"{a.out} exists: nothing is overwritten")
        with open(a.out, "w", encoding="utf-8", newline="\n") as fh:
            json.dump(res, fh, indent=1, sort_keys=True)
            fh.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
