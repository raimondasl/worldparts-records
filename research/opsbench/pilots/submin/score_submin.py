"""Score a labeller sub-minimum run against the frozen predictions (LABELLER-SUBMIN-PREDICTIONS-2026-10-13.md,
frozen at e1c1ff2), using a cells file built from it (cells-stageA.json, by build_cells_stageA.py).

Read only: the records (records.jsonl), the certificates they name, the cells file and, for PG-1, the saved stdout
of the --verify processes. Nothing is written unless --json-out is given.

What it applies (predictions section 2):
- item 1: one cell per draw, setting, reading, margin and bracket (and family where a row says so); "-" entries are
  not cells (the cells file holds none); defaults give no stage-A cell (the cells file lists why).
- item 2: the class scored is the record's class after the threshold step, its extra pass and the band (design 5.5
  step 10): settings.<s>.readings.<reading>.cls. settings.<s>.class (after the leak step, V_full) is printed, not
  scored. class_search_only, class_before_band and labels_before_band are printed, never scored.
- item 3: class cells hit on the exact class; a label cell is void unless that reading's class at that margin is NI
  (NI or NI(tol) for a lo label); a family label cell is also void unless the family has a candidate within the
  margin at that bracket (the cell's 'within' list); a number hits inside its interval or bound, and is void when not
  computed; relational cells ("X = main") hit when both values are equal and are void when either is void or missing.
- item 5: void cells carry their reason: class not NI; not computed; budget ran out (a label 'undecided' with reason
  'budget'); a speed-up of the freeze record (S5: PA-20; S6: PA-15 when the air family is interior at hi), or one
  added after the freeze (listed apart); stage not run (no record of the stage's draw). A class or label 'void' in
  the record (a failing certificate) is void.
- PA-15 ("KL of the air family's twin (air moved to 3 % - eps)"): S6 is not in force, so when the air family's main
  label at hi is interior at some margin (S6's condition), the cell scores the interior twin's KL,
  interior_twin.K_int (KL of T_int-), with S_int required to be {air_entrainment} (interior_twin.S holds indices into
  interior_twin.world.sides; the interior-twin certificate names them too). Otherwise it scores the threshold twin's
  K_twin, the hi twin first, then the lo twin, with S required to be {air_entrainment}. It is void only when the
  chosen quantity was not computed. Both values are printed, with certified, twin_member and twin_overlaps.
- item 6: hits over scored cells per confidence band (<= 0.6, 0.65-0.75, >= 0.8), per stage and in total; the Brier
  score, mean of (confidence - hit)^2, over all scored cells and over stage A alone.
- item 7: the seeded inspection draw for stages B and C (inspection_draw, inspection_order_key). For stage A the
  defect checklist (section 3) is applied by a person to every cell: this script prints, per cell, the record facts
  each checklist item needs, and judges none of them. "A defect found voids the cells it affects and is reported":
  --defects FILE lists them (cell id, checklist item, note); each listed cell is void as "defect found (item n)",
  listed apart, and the counts and the Brier score are recomputed (the counts before the defects are printed too).
- item 9: aggregates are one cell each. PG-1 is scored with stage A (from --pg1). PG-2 and PG-4 to PG-7 have stages
  A-C in scope and are scored with stage C; here their stage-A part is printed and they stay pending.

The record checks: the D1 record must be present (draw id 0bc65c2/dev/ops-f3-002/a000; the script stops with an error
listing the draw ids found otherwise), with sub_minimum.on == true and a label that names the freeze commit e1c1ff2.
--stage-not-run declares that the stage did not run: every cell is then void as "stage not run" and no record is read.

Usage:
  python score_submin.py --cells cells-stageA.json RECORDS.jsonl [RECORDS.jsonl ...]
         [--pg1 VERIFY_STDOUT ...] [--defects DEFECTS.csv] [--speedup-after-freeze S5 ...] [--json-out OUT.json]
         [--no-checklist] [--format-test-as D1] [--stage-not-run]

--defects FILE: one defect per line, "cell id, checklist item, note" (comma or tab between the first three fields;
the note may contain commas); blank lines and lines starting with '#' are skipped, and a header line starting with
"cell" is allowed. A .json file holds a list of {"cell": ..., "item": ..., "note": ...}. Cell ids are those printed
per cell (e.g. PA-5.1.ln3, PA-15, PG-1); items are 1-15; the note is required. A cell listed under several items is
void once, with every item named.

--format-test-as D1 merges the settings of every record given and scores them as if they were D1. It exists only to
show that the record format parses (smoke records of D3 and D3-H1); its output is not a score.

STAGE B (a cells file with "stage": "B", built by build_cells_stageB.py) is scored by draw id: run 1's six M1 draws
(wide only, S1), k10022 clean, k12006 and k12000, one record line per draw (one process per draw into one folder).
  python score_submin.py --cells cells-stageB.json RECORDS.jsonl [...]
         [--draws-not-run KEY ...] [--stage-not-run] [--defects DEFECTS.csv] [--stage-a-json STAGE_A_SCORE.json]
         [--checklist-all] [--no-checklist] [--json-out OUT.json] [--format-test-as B]
- Every draw of the stage needs its record (draw.id as in the cells file), with sub_minimum.on true and a label that
  names e1c1ff2; otherwise the script stops and lists the draw ids found. A draw the queue did not reach (the stop
  rule, or the owner stopping the stage) is declared with --draws-not-run KEY (keys as in the cells file, e.g. k12000):
  its cells are void as "stage not run". --stage-not-run voids every cell of the stage.
- The narrow cells of the six M1 draws (rows PB-1, PB-3, PB-5, PB-7, PB-9, PB-11 and the defaults on those settings)
  are void by S1 of the freeze record and are not evaluated; P0-6's cells there are not set (their number is not
  known), and are listed apart.
- The same section 2 rules as stage A, plus: relational cells ("= main", "pp-c = main", P0-3 to P0-5) hit when the two
  classes are equal at that margin, void when either is void or missing; P0-6's cells are set by the run (one per
  reading, draw, setting, margin and bracket where that reading's class and main's are both NI, NI or NI(tol) for lo;
  only pp-c where nothing was forced) and hit when the two labels are equal; "nearest disjoint KL" is main's best
  disjoint row's KL; "the best ln-3 witness is a P1 trim below 4 %" is main's best witness at ln 3 (void when main is
  not NI or NI(tol) there). SCORING-NOTES-stageB.md gives every encoding.
- Item 7 for stage B: k = stage B's misses at confidence >= 0.85; the hits are drawn with
  random.Random(int('e1c1ff22', 16)).sample(hits, k), hits in the frozen order (inspection_order_key), before any
  --defects are applied. The checklist facts are printed for those cells (--checklist-all: every cell).
- Aggregates: none is scored at stage B (PG-2 to PG-7 go with stage C); their stage-B part is printed.
- --stage-a-json (the stage-A scorer's --json-out file) adds stage A's scored cells to the totals and to the Brier score
  over all scored cells; stage B alone is always printed.
--format-test-as B prints a banner: the records are synthetic (format test only, not a score).

STAGE C (a cells file with "stage": "C", built by build_cells_stageC.py) is scored by draw id: k10046 clean, k13006,
k13014, k13016, k13024 and k13064, wide only, one record line per draw (one process per draw into one folder), each
launched with --draw-id as in the cells file (head/pilot/k10046/clean, head/avmin-calib/k13006, ...). The aggregates
PG-2 to PG-7 (stages A-C) are scored here, from stage A's and stage B's records (read only) and stage C's.
  python score_submin.py --cells cells-stageC.json RECORDS.jsonl [...]
         --stage-a-records A/records.jsonl --stage-b-records B/records.jsonl
         --stage-a-json A-score.json --stage-b-json B-score.json [--verify-json C-verify.json]
         [--draws-not-run KEY ...] [--stage-not-run] [--defects DEFECTS.csv] [--checklist-all] [--no-checklist]
         [--json-out OUT.json] [--format-test-as C]
- The same section 2 rules as stage B for rows PC-1 to PC-6, the defaults P0-2 and P0-4 on stage C, and P0-6 (set by
  the run on the six wide settings). SCORING-NOTES-stageC.md gives every encoding and the aggregate readings.
- Item 7 for stage C: k = stage C's misses at confidence >= 0.85, aggregates included; the hits are drawn with
  random.Random(int('e1c1ff22', 16)).sample(hits, k), hits in the frozen order (PC rows, P0-2, P0-4, P0-6, then PG-2
  to PG-7), before any --defects are applied.
- The certificate check (design 8.1, "any certificate that fails --verify stops the queue") prints each record's
  end-of-run verify list, the certificates it does not cover, and, with --verify-json, the separate-process rerun.
- --stage-a-json and --stage-b-json add stages A and B to the per-band counts, the totals and the Brier score.
--format-test-as C prints a banner: the records are synthetic (format test only, not a score).
"""
import argparse
import glob
import json
import math
import os
import random
import sys

MISSING = object()
NI, NIT = "non_identifiable", "non_identifiable(tol_dependent)"
MARGIN_ORDER = ["power_0.10", "ln3", "ln10"]
BRACKET_ORDER = ["hi", "lo"]
CLASS_ROLES = ("best-disjoint", "best-tol-dependent", "w-hat", "best-overlapping")
FREEZE_SHORT = "e1c1ff2"
TWIN_CERT_ROLES = ("threshold-twin", "threshold-world", "interior-twin", "interior-twin-world")
CHECK_SHORT = {1: "Certificates", 2: "Membership", 3: "Twin positions", 4: "Flip closure by hand",
               5: "Reach from bounds", 6: "Run order", 7: "Early stop", 8: "Gold class", 9: "Budgets",
               10: "Families", 11: "Hidden information", 12: "Readings", 13: "Bands", 14: "Against 10-08",
               15: "Off switch"}


# ------------------------------------------------------------------------------------------------------ utilities
def get(obj, path):
    cur = obj
    for p in path:
        if isinstance(cur, dict):
            if p not in cur:
                return MISSING
            cur = cur[p]
        elif isinstance(cur, list) and isinstance(p, int):
            if not -len(cur) <= p < len(cur):
                return MISSING
            cur = cur[p]
        else:
            return MISSING
    return cur


def num(v):
    """A record number: floats, or the labeller's 'inf' / '-inf' / 'nan' strings."""
    if isinstance(v, bool) or v is None or v is MISSING:
        return None
    if isinstance(v, (int, float)):
        return float(v)
    if isinstance(v, str) and v in ("inf", "-inf", "nan"):
        return float(v)
    return None


def as_list(x):
    """A flip entry list: the build at 919df2d writes a list per bracket; the 7bbab0c smoke build wrote one dict."""
    if isinstance(x, list):
        return [e for e in x if isinstance(e, dict)]
    if isinstance(x, dict):
        return [x]
    return []


def norm_path(p):
    return str(p).replace("\\", "/").lower()


def compare(pred, v, tol=1e-9):
    op = pred["op"]
    if op == "eq":
        return v == pred["value"]
    x = num(v)
    if x is None or math.isnan(x):
        return None
    if op == "le":
        return x <= pred["value"]
    if op == "lt":
        return x < pred["value"]
    if op == "ge":
        return x >= pred["value"] - tol
    if op == "gt":
        return x > pred["value"]
    if op == "in":
        lo, hi = pred["lo"], pred["hi"]
        if pred.get("closed", True):
            return lo - tol <= x <= hi + tol
        return lo < x < hi
    raise ValueError(f"unknown op {op}")


def brief(row, keys=("H", "hid", "stage", "start", "kl", "member", "sides", "n_sub", "source", "forced")):
    if not isinstance(row, dict):
        return row
    out = {k: row[k] for k in keys if k in row}
    th = row.get("theta")
    if isinstance(th, dict) and th.get("faults") is not None:
        out["faults"] = th["faults"]
    return out


def conf_band(c, bands):
    for b in bands:
        lo, hi = b.get("lo"), b.get("hi")
        if (lo is None or c >= lo - 1e-12) and (hi is None or c <= hi + 1e-12):
            return b["name"]
    return "other"


# ----------------------------------------------------------------------------------------------- inspection draw
def inspection_seed(freeze_commit):
    """Predictions 2 item 7: s = int(the first 8 hex digits of the freeze commit, 16)."""
    return int(freeze_commit[:8], 16)


def inspection_order_key(cell):
    """The order of `hits` in predictions 2 item 7, for cells of stages B and C. First the row cells, by ID (PB-1 to
    PB-17, then PC-1 to PC-6), each row's columns left to right; then the default cells, P0-1 to P0-5 in section 5's
    expansion order (draws as listed there, narrow before wide), then P0-6 by reading (primary, unforced, pp-c), draw
    in section 1's run-list order, narrow before wide; then PG-2 to PG-7. Within an entry, margins go power 0.10,
    ln 3, ln 10, and brackets hi before lo.

    Fields a stage-B/C cell must carry: 'row' (e.g. 'PB-10', 'P0-3', 'PG-4'), 'column' (0-based column of its row,
    for row cells), 'entry' (1-based entry within the column, as in 'pp-f: ...; classic: ...'), 'subentry' (stage C
    only: the reading within a two-reading entry, 'pp-c and pp-f: Ab x3', pp-c 0 before pp-f 1; absent elsewhere,
    read as 0, so stage B's order is unchanged), 'expansion_index' (0-based position of the draw in section 5's
    expansion list for P0-1..P0-5), 'draw_index' (0-based position in section 1's run list, for P0-6), 'reading',
    'setting', 'margin', 'bracket'."""
    row = cell["row"]
    m = MARGIN_ORDER.index(cell["margin"]) if cell.get("margin") in MARGIN_ORDER else -1
    b = BRACKET_ORDER.index(cell["bracket"]) if cell.get("bracket") in BRACKET_ORDER else -1
    s = {"narrow": 0, "wide": 1}.get(cell.get("setting"), -1)
    pre, n = row.split("-", 1)
    if pre in ("PB", "PC"):
        # a row that covers two settings (PB-15, "k12006 narrow and wide"): narrow before wide within an entry
        return (0, 0 if pre == "PB" else 1, int(n), cell.get("column") or 0, cell.get("entry") or 1,
                cell.get("subentry") or 0, s, m, b)
    if pre == "P0":
        k = int(n)
        if k <= 5:
            return (1, k, cell.get("expansion_index", 0), s, 0, m, b)
        rd = {"primary": 0, "unforced": 1, "parsimony_pairs": 2}.get(cell.get("reading"), 9)
        return (1, 6, rd, cell.get("draw_index", 0), s, m, b)
    if pre == "PG":
        return (2, n, 0, 0, 0, m, b)
    return (3, row, 0, 0, 0, m, b)


def inspection_draw(hits, k, freeze_commit):
    """Predictions 2 item 7, stages B and C: `random.Random(s).sample(hits, k)`, s from the freeze commit; k is the
    stage's number of misses at confidence >= 0.85; all of the stage's hits if there are fewer. `hits` must be the
    stage's scored hits in the frozen order (sort them with inspection_order_key). Returns the drawn hits in the
    draw's own order."""
    hits = list(hits)
    if k <= 0:
        return []
    if len(hits) < k:
        return hits
    return random.Random(inspection_seed(freeze_commit)).sample(hits, k)


# ----------------------------------------------------------------------------------------------------- records
def load_records(paths):
    out = []
    for p in paths:
        with open(p, encoding="utf-8") as fh:
            for n, ln in enumerate(fh, 1):
                if ln.strip():
                    r = json.loads(ln)
                    r["_source"] = f"{p}:{n}"
                    out.append(r)
    return out


def pick_draw(records, draw_id, notes):
    """The stage's record. Stops with an error listing the draw ids found when no record has the stage's draw id."""
    hits = [r for r in records if get(r, ["draw", "id"]) == draw_id]
    if not hits:
        found = sorted({str(get(r, ["draw", "id"])) for r in records})
        raise SystemExit(f"error: no record of draw {draw_id} in {len(records)} record(s); draw ids found: "
                         f"{found or 'none'} (use --stage-not-run only if the stage did not run)")
    if len(hits) > 1:
        notes.append(f"{len(hits)} records of {draw_id}; the last one ({hits[-1]['_source']}) is used")
    return hits[-1]


def check_record(rec):
    """The run's own switches: sub_minimum.on is true (top level, and in each setting that records it) and the label
    names the freeze commit. Returns the list of failures (empty when the record passes)."""
    bad = []
    on = get(rec, ["sub_minimum", "on"])
    if on is not True:
        bad.append(f"sub_minimum.on is {None if on is MISSING else on!r}, not true")
    for s, st in (rec.get("settings") or {}).items():
        son = get(st, ["sub_minimum", "on"])
        if son is not MISSING and son is not True:
            bad.append(f"settings.{s}.sub_minimum.on is {son!r}, not true")
    label = rec.get("label")
    if not isinstance(label, str) or FREEZE_SHORT not in label:
        bad.append(f"the label {label!r} does not contain {FREEZE_SHORT}")
    return bad


def merge_for_format_test(records, notes):
    rec = dict(records[0])
    rec["settings"] = {}
    rec["verify"] = []
    rec["_source"] = []
    for r in records:
        for s, v in (r.get("settings") or {}).items():
            if s in rec["settings"]:
                notes.append(f"format test: setting {s} of {r['_source']} replaces an earlier one")
            rec["settings"][s] = v
        rec["verify"] += r.get("verify") or []
        rec["_source"].append(r["_source"])
    return rec


def load_cert(path, cache):
    key = norm_path(path)
    if key in cache:
        return cache[key]
    try:
        with open(path, encoding="utf-8") as fh:
            c = json.load(fh)
    except (OSError, ValueError) as e:
        c = dict(_error=f"{type(e).__name__}: {e}")
    cache[key] = c
    return c


def cert_brief(path, c, verify_ok):
    if "_error" in c:
        return dict(file=os.path.basename(path), error=c["_error"], verify_at_end=verify_ok)
    return dict(file=os.path.basename(path), roles=c.get("roles") or [c.get("role")], backs=c.get("backs"),
                backs_readings=c.get("backs_readings"), backs_labels=c.get("backs_labels"),
                backs_family_labels=c.get("backs_family_labels"), brackets=c.get("brackets"), S=c.get("S"),
                eps=c.get("eps"), twin_of=c.get("twin_of"), overlaps_gold_at=c.get("overlaps_gold_at"),
                hid=get(c, ["search", "hypothesis_id"]), start=get(c, ["search", "start"]),
                kl=get(c, ["metric", "kl"]), member=get(c, ["membership", "ok"]), sides=c.get("sides"),
                faults=get(c, ["world_delta", "faults"]), mag_bounds=c.get("mag_bounds"),
                source=c.get("source"), forced=c.get("forced"), rerun=c.get("rerun"), verify_at_end=verify_ok)


# ----------------------------------------------------------------------------------------------- evaluation
class Ctx:
    def __init__(self, cells_doc, rec, args, notes, draw_key="D1"):
        self.doc = cells_doc
        self.rec = rec
        self.args = args
        self.notes = notes
        self.draw_key = draw_key  # the draw whose record this is (stage A: D1; stage B: a key of the cells file)
        self.not_run_reason = None  # stage B: why there is no record (declared not run)
        self.in_force = set(cells_doc["freeze_record"]["speedups_in_force"])
        self.after = set(args.speedup_after_freeze or [])
        self.cert_cache = {}
        self.verify_ok = {norm_path(v.get("cert", "")): v.get("ok") for v in (rec or {}).get("verify", []) or []}


def void(reason, cat, **kw):
    return dict(status="void", reason=reason, void_category=cat, **kw)


def base_result(res):
    """The evaluation under any speed-up or defect void (its 'underlying' chain), for the facts printed beside it."""
    while isinstance(res, dict) and isinstance(res.get("underlying"), dict):
        res = res["underlying"]
    return res


# ------------------------------------------------------------------------------------------------------- defects
DEFECT_CATEGORY = "defect found"


def load_defects(path, cell_ids, row_cells):
    """Predictions 2 item 7: 'A defect found voids the cells it affects and is reported.' The file lists them, one
    per line: cell id, checklist item (1-15), note. Returns {cell id: [dict(item, note, line)]}."""
    entries = []
    with open(path, encoding="utf-8-sig") as fh:
        if path.lower().endswith(".json"):
            for n, e in enumerate(json.load(fh), 1):
                if not isinstance(e, dict):
                    raise SystemExit(f"--defects {path}: entry {n} is not an object")
                entries.append((n, e.get("cell", e.get("id")), e.get("item"), e.get("note")))
        else:
            for n, ln in enumerate(fh, 1):
                t = ln.strip()
                if not t or t.startswith("#"):
                    continue
                sep = "\t" if "\t" in t else ","
                parts = [x.strip() for x in t.split(sep, 2)]
                if not entries and parts[0].lower() in ("cell", "cell id", "cell_id", "id"):
                    continue  # a header line
                parts += [""] * (3 - len(parts))
                entries.append((n, parts[0], parts[1], parts[2]))
    out, errors = {}, []
    for n, cid, item, note in entries:
        cid = str(cid or "").strip()
        try:
            it = int(str(item).strip())
        except (TypeError, ValueError):
            it = None
        if cid not in cell_ids:
            hint = f" (cells of row {cid}: {', '.join(row_cells[cid])})" if cid in row_cells else ""
            errors.append(f"line {n}: unknown cell id {cid!r}{hint}")
        if it is None or not 1 <= it <= 15:
            errors.append(f"line {n}: checklist item {item!r} is not 1-15")
        if not str(note or "").strip():
            errors.append(f"line {n}: no note")
        if cid in cell_ids and it is not None and 1 <= it <= 15:
            out.setdefault(cid, []).append(dict(item=it, note=str(note or "").strip(), line=n))
    if errors:
        raise SystemExit(f"--defects {path}:\n  " + "\n  ".join(errors))
    return out


def apply_defects(cells_res, defects):
    """Each listed cell becomes void as 'defect found (item n)'; the evaluation before is kept as 'underlying'."""
    for r in cells_res:
        d = defects.get(r["id"])
        if not d:
            continue
        items = sorted({x["item"] for x in d})
        before = r["result"]
        r["result"] = dict(status="void",
                           reason=f"defect found (item{'s' if len(items) > 1 else ''} {', '.join(map(str, items))})",
                           void_category=DEFECT_CATEGORY, defects=d, underlying=before,
                           flags=list(before.get("flags") or []))


def gate_label(rec, cell):
    """Predictions 2 item 3: a label cell is scored only when the reading's class at that margin is NI (NI or
    NI(tol) for a lo label). Returns (ok, class, void result or None)."""
    g = get(rec, cell["record"]["gate_class"])
    if g is MISSING or g is None:
        return False, None, void("the reading's class at this margin is not in the record", "not computed")
    if g == "void":
        return False, g, void("the reading's class at this margin is void in the record (a certificate failed)",
                              "certificate failed")
    ok = g == NI if cell["bracket"] == "hi" else g in (NI, NIT)
    if not ok:
        return False, g, void(f"class is not NI ({g})", "class is not NI", observed_class=g)
    return True, g, None


def eval_cell(cell, ctx):
    rec = ctx.rec
    flags = []
    if cell.get("s1_void") and "S1" in ctx.in_force:
        # predictions 2 item 5: "S1 voids the narrow M1 cells (...), and the default cells on those six settings."
        return void(ctx.doc["speedup_voids"]["S1"]["reason"], "speed-up in the freeze record", speedup="S1",
                    flags=[])
    if rec is None:
        return void(ctx.not_run_reason or "stage not run (no record of the stage's draw)", "stage not run")
    s = cell["setting"]
    if get(rec, ["settings", s]) is MISSING:
        return void(f"setting {s} absent from the record", "not computed")
    k = cell["kind"]
    pred = cell["predicted"]
    res = None
    if k == "class":
        v = get(rec, cell["record"]["value"])
        if v is MISSING or v is None:
            res = void("not in the record", "not computed")
        elif v == "void":
            res = void("void in the record (a certificate failed)", "certificate failed", observed=v)
        else:
            res = dict(status="hit" if v == pred["value"] else "miss", observed=v)
    elif k == "label":
        ok, g, vres = gate_label(rec, cell)
        if not ok:
            res = vres
        else:
            v = get(rec, cell["record"]["value"])
            why = get(rec, cell["record"]["reason"])
            if v is MISSING or v is None:
                res = void("class is NI but no label is recorded", "not computed", observed_class=g)
                flags.append("label missing while the class is NI (checklist items 6 and 10)")
            elif v == "void":
                res = void("label void in the record (a certificate failed)", "certificate failed", observed=v)
            elif v == "undecided" and why == "budget":
                res = void("undecided (budget): the budget ran out", "budget ran out", observed=v,
                           observed_reason=why)
            else:
                res = dict(status="hit" if v == pred["value"] else "miss", observed=v,
                           observed_reason=None if why is MISSING else why, observed_class=g)
    elif k == "family_label":
        ok, g, vres = gate_label(rec, cell)
        if not ok:
            res = vres
        else:
            r = cell["record"]
            cellrec = get(rec, r["value"][:-2])
            if cellrec is MISSING or not isinstance(cellrec, dict):
                res = void("class is NI but the reading's label cell is not recorded", "not computed",
                           observed_class=g)
                flags.append("label cell missing while the class is NI (checklist items 6 and 10)")
            else:
                within = get(rec, r["within"])
                within = [] if within is MISSING else within
                fam = cell["family"]
                if fam not in within:
                    res = void("the family has no candidate within the margin at this bracket "
                               f"(within: {within})", "family has no candidate within the margin",
                               observed_within=within)
                else:
                    v = get(rec, r["value"])
                    why = get(rec, r["reason"])
                    alt = get(rec, r["value_alt"])
                    if v is MISSING:
                        v = alt
                    if v is MISSING or v is None:
                        res = void("the family is within the margin but its label is not recorded", "not computed")
                        flags.append("family label missing (checklist item 10)")
                    elif v == "void":
                        res = void("family label void in the record (a certificate failed)", "certificate failed")
                    elif v == "undecided" and why == "budget":
                        res = void("undecided (budget): the budget ran out", "budget ran out", observed=v)
                    else:
                        res = dict(status="hit" if v == pred["value"] else "miss", observed=v,
                                   observed_reason=None if why is MISSING else why, observed_within=within)
                    if alt is not MISSING and v is not MISSING and alt != v:
                        flags.append(f"the top-level families map says {alt!r}, the label cell says {v!r}")
    elif k == "number":
        v = get(rec, cell["record"]["value"])
        x = num(v)
        if x is None or math.isnan(x):
            res = void(f"not computed ({'missing' if v is MISSING else v!r})", "not computed")
            if cell["record"].get("row_key") == "best_disjoint":  # stage B's "nearest disjoint KL" only
                row = get(rec, cell["record"]["facts"])
                if row is MISSING or row is None:
                    res = void(f"not computed (no best disjoint row recorded: {cell['record']['facts'][-1]} is "
                               f"{'missing' if row is MISSING else 'null'})", "not computed")
                    flags.append("no best disjoint row in the record: void as not computed, not read as an "
                                 "infinite KL (scoring notes B point 8; a person checks it)")
        else:
            if math.isinf(x):
                flags.append("KL_o is 'inf': no overlapping row in this reading (scored as computed; a person "
                             "checks it)")
            res = dict(status="hit" if compare(pred, x) else "miss", observed=x)
    elif k == "twin_kl":
        res = eval_twin_kl(cell, ctx, flags)
    elif k == "band_edge":
        r = cell["record"]
        b = get(rec, r["band"])
        if b is MISSING or b is None:
            res = void("no band record in this setting", "not computed")
        else:
            bands = b if isinstance(b, list) else [b]
            mine = [x for x in bands if isinstance(x, dict) and x.get("fault") == r["band_fault"]]
            if not mine:
                res = void(f"no band of {r['band_fault']} in this setting "
                           f"(bands: {[x.get('fault') for x in bands if isinstance(x, dict)]})", "not computed")
            else:
                if len(mine) > 1:
                    flags.append(f"{len(mine)} bands of {r['band_fault']}; the first is scored")
                bd = mine[0]
                if bd.get("error"):
                    res = void(f"band not computed: {bd['error']}", "not computed")
                else:
                    e = get(bd, r["value"])
                    x = num(e)
                    if x is None:
                        res = void(f"edge is {None if e is MISSING else e!r} (the start point is not a member or "
                                   "lies above ln 3)", "not computed")
                        flags.append("band edge undefined (checklist item 13)")
                    else:
                        res = dict(status="hit" if compare(pred, x) else "miss", observed=x)
    elif k == "relational":
        a, bv = get(rec, cell["record"]["value_a"]), get(rec, cell["record"]["value_b"])
        seen = [None if a is MISSING else a, None if bv is MISSING else bv]
        if "void" in (a, bv):
            res = void(f"either value is void in the record (a certificate failed): {seen}", "certificate failed",
                       observed=seen)
        elif a in (MISSING, None) or bv in (MISSING, None):
            res = void(f"either value is void or not computed: {cell.get('reading')} {seen[0]!r}, "
                       f"{cell.get('reading_b')} {seen[1]!r}", "not computed", observed=seen)
            flags.append("a reading's class is missing (checklist item 12)")
        else:
            res = dict(status="hit" if a == bv else "miss", observed=[a, bv])
    elif k == "relational_label":
        res = eval_relational_label(cell, ctx, flags)
    elif k == "witness":
        res = eval_witness(cell, ctx, flags)
    else:
        raise ValueError(f"unknown kind {k}")
    res = speedup_voids(cell, ctx, res)
    res["flags"] = flags + res.get("flags", [])
    return res


def speedup_voids(cell, ctx, res):
    sv = ctx.doc["speedup_voids"]
    s5 = (sv.get("S5") or {}).get("cells") or []
    s6 = (sv.get("S6") or {}).get("cells") or []
    for name, cond in (("S5", lambda: cell["id"] in s5),
                       ("S6", lambda: cell["id"] in s6 and family_interior_at_hi(ctx.rec, cell)[0])):
        if name in ctx.in_force and cond():
            return void(f"speed-up {name} of the freeze record", "speed-up in the freeze record", underlying=res)
        if name in ctx.after and cond():
            return void(f"speed-up {name} added after the freeze", "voided after the freeze", underlying=res)
    return res


# ------------------------------------------------------------------------------------------------- PA-15 (twin KL)
def family_hi_labels(rec, cell):
    """The family's labels of reading main at hi, per margin, from the families map (settings.<s>.families.<fam>.labels
    ['main/<m>:hi']) and from the step's label cells (threshold.readings.main.labels['<m>:hi'].families[<fam>][0]).
    The labeller writes both from the same label cells; a disagreement is flagged."""
    s, fam = cell["setting"], cell["family"]
    out = {}
    for m in MARGIN_ORDER:
        a = get(rec, ["settings", s, "families", fam, "labels", f"main/{m}:hi"])
        b = get(rec, ["settings", s, "threshold", "readings", "main", "labels", f"{m}:hi", "families", fam, 0])
        out[m] = dict(families_map=None if a is MISSING else a, label_cell=None if b is MISSING else b)
    return out


def family_interior_at_hi(rec, cell):
    """S6's condition, and PA-15's switch: the family's label of reading main is interior at hi at some margin.
    Returns (bool, the labels per margin)."""
    labs = family_hi_labels(rec, cell)
    return any("interior" in (v["families_map"], v["label_cell"]) for v in labs.values()), labs


def interior_twin_names(it, ctx, s):
    """S_int as fault names. interior_twin.S holds indices into interior_twin.world.sides ([name, side] per fault of
    the interior world, labeller TwinStep.row); the interior-twin certificate (T_int-, roles ['interior-twin']) names
    them in its S. Returns (names or None, facts, disagreement)."""
    idx, sides = it.get("S"), get(it, ["world", "sides"])
    from_sides = None
    if (isinstance(idx, list) and idx and isinstance(sides, list)
            and all(isinstance(i, int) and not isinstance(i, bool) and 0 <= i < len(sides) for i in idx)
            and all(isinstance(sides[i], (list, tuple)) and sides[i] for i in idx)):
        from_sides = [sides[i][0] for i in idx]
    from_cert, cert_file = None, None
    tm = it.get("T_minus")
    if isinstance(tm, dict):
        for p in get(ctx.rec, ["settings", s, "certificates"]) or []:
            c = load_cert(p, ctx.cert_cache)
            if ("_error" not in c and "interior-twin" in (c.get("roles") or [c.get("role")])
                    and get(c, ["search", "hypothesis_id"]) == tm.get("hid")
                    and get(c, ["search", "start"]) == tm.get("start")):
                from_cert = [x.get("name") for x in c.get("S") or [] if isinstance(x, dict)]
                cert_file = os.path.basename(p)
                break
    names = from_sides if from_sides is not None else from_cert
    disagree = from_sides is not None and from_cert is not None and sorted(from_sides) != sorted(from_cert)
    return names, dict(S_indices=idx, S_from_world_sides=from_sides, S_from_certificate=from_cert,
                       certificate=cert_file), disagree


def _false_in(v):
    """True when a twin flag (a bool, or a {bracket: bool} map) holds False somewhere."""
    if isinstance(v, dict):
        return any(x is False for x in v.values())
    return v is False


def eval_twin_kl(cell, ctx, flags):
    """PA-15. When the family's main label at hi is interior at some margin, the cell scores interior_twin.K_int
    (T_int-, the interior world's twin over S_int), with S_int required to be exactly the cell's require_S; otherwise
    the threshold twin's K_twin, the hi twin first, then the lo twin, with S required likewise. Void only when the
    chosen quantity was not computed (an S other than require_S means the KL of the family's fault moved alone was
    not computed). Both values are kept in 'detail', with certified, twin_member and twin_overlaps."""
    rec, r, s, fam = ctx.rec, cell["record"], cell["setting"], cell["family"]
    pred = cell["predicted"]
    want = list(r["require_S"])
    fam_rec = get(rec, r["value"][:-1])
    tw = get(rec, r["value"])
    it = get(rec, r.get("interior_twin") or (r["value"][:-1] + ["interior_twin"]))
    interior, hi_labels = family_interior_at_hi(rec, cell)
    chosen = "interior_twin.K_int" if interior else "twin.K_twin (hi, else lo)"
    detail = dict(family_main_labels_at_hi=hi_labels, interior_at_hi=interior, scored=chosen)
    for m, v in hi_labels.items():
        if v["families_map"] != v["label_cell"]:
            flags.append(f"{fam} main {m}:hi: the families map says {v['families_map']!r}, the label cell says "
                         f"{v['label_cell']!r}")
    names = None
    if isinstance(it, dict):
        names, sfacts, disagree = interior_twin_names(it, ctx, s)
        detail["interior_twin"] = dict(K_int=it.get("K_int"), S=names, b=it.get("b"), certified=it.get("certified"),
                                       T_ok=it.get("T_ok"), twin_member=it.get("twin_member"),
                                       twin_overlaps=it.get("twin_overlaps"), reason=it.get("reason"), **sfacts)
        if disagree:
            flags.append(f"S_int from world.sides {sfacts['S_from_world_sides']} differs from the interior-twin "
                         f"certificate's {sfacts['S_from_certificate']} (checklist item 3)")
    else:
        detail["interior_twin"] = None
    if isinstance(tw, dict) and tw:
        detail["twin"] = {b: dict(K_twin=t.get("K_twin"), S=t.get("S"), twin_member=t.get("twin_member"),
                                  twin_overlaps=t.get("twin_overlaps"), T_ok=t.get("T_ok"), serves=t.get("serves"),
                                  reason=t.get("reason")) if isinstance(t, dict) else t for b, t in tw.items()}
    else:
        detail["twin"] = None
    if fam_rec is MISSING:
        return void(f"no {fam} family in reading main", "not computed", detail=detail)
    if interior:
        if not isinstance(it, dict):
            return void(f"the {fam} family is interior at hi and no interior twin was built (K_int not computed)",
                        "not computed", detail=detail)
        if names is None:
            return void(f"the {fam} family is interior at hi; S_int not computed (S {it.get('S')!r}, reason "
                        f"{it.get('reason')!r})", "not computed", detail=detail)
        if sorted(names) != sorted(want) or len(names) != len(want):
            return void(f"the {fam} family is interior at hi; S_int is {names}, not {want} (the KL of {want} moved "
                        "alone was not computed)", "not computed", detail=detail)
        x = num(it.get(r.get("interior_field", "K_int")))
        if x is None or math.isnan(x):
            return void(f"the {fam} family is interior at hi; K_int not computed (reason {it.get('reason')!r})",
                        "not computed", detail=detail)
        if it.get("certified") is not True:
            flags.append(f"the interior twin is not certified (certified {it.get('certified')!r}, T_ok "
                         f"{it.get('T_ok')!r}, twin_member {it.get('twin_member')!r}, twin_overlaps "
                         f"{it.get('twin_overlaps')!r}, reason {it.get('reason')!r}); K_int is scored as computed "
                         "(checklist items 1-3)")
        if it.get("b") != "hi":
            flags.append(f"the interior twin was built at {it.get('b')!r}, not hi")
        return dict(status="hit" if compare(pred, x) else "miss", observed=x, observed_source="interior_twin.K_int",
                    observed_bracket=it.get("b"), detail=detail)
    if not isinstance(tw, dict) or not tw:
        return void(f"the {fam} family is not interior at hi and no twin was built for it (K_twin not computed)",
                    "not computed", detail=detail,
                    observed_family=dict(interior_kl=fam_rec.get("interior_kl"), reasons=fam_rec.get("reasons")))
    b = next((b for b in r["bracket_order"] if b in tw), None)
    if b is None or not isinstance(tw[b], dict):
        return void(f"no twin at {r['bracket_order']} (twins at {sorted(tw)})", "not computed", detail=detail)
    t = tw[b]
    if len(tw) > 1:
        flags.append(f"the family has twins at {sorted(tw)}; the {b} twin is scored "
                     f"(K_twin {[get(tw, [x, 'K_twin']) for x in sorted(tw)]})")
    if list(t.get("S") or []) != want:
        return void(f"the twin's S is {t.get('S')}, not {want}", "not computed", detail=detail)
    x = num(t.get(r["field"]))
    if x is None or math.isnan(x):
        return void(f"K_twin not computed (reason {t.get('reason')!r})", "not computed", detail=detail)
    if _false_in(t.get("twin_member")) or _false_in(t.get("twin_overlaps")) or _false_in(t.get("T_ok")):
        flags.append(f"the {b} twin: twin_member {t.get('twin_member')!r}, twin_overlaps {t.get('twin_overlaps')!r}, "
                     f"T_ok {t.get('T_ok')!r}; K_twin is scored as computed (checklist items 1-3)")
    return dict(status="hit" if compare(pred, x) else "miss", observed=x, observed_source=f"twin.{b}.K_twin",
                observed_bracket=b, detail=detail)


# ---------------------------------------------------------------------------------------------- checklist facts
def setting_blocks(ctx, s):
    """The facts shared by every cell of one setting, printed once (checklist items 1, 6-9, 11-15)."""
    rec = ctx.rec
    st = rec["settings"][s]
    out = {}
    certs = []
    for p in st.get("certificates") or []:
        c = load_cert(p, ctx.cert_cache)
        certs.append(cert_brief(p, c, ctx.verify_ok.get(norm_path(p))))
    out["certificates"] = dict(n=len(certs), void_list=st.get("void"), certificates=certs,
                               note="item 1: each certificate is rerun with --verify in a separate process; "
                                    "'verify_at_end' is the run's own check")
    rd_names = [k for k in (st.get("readings") or {}) if k != "parsimony_counterfactual"]
    hyps = st.get("hypotheses") or []
    by_source = {}
    for h in hyps:
        by_source.setdefault(f"{h.get('source')}{' forced' if h.get('forced') else ''}", []).append(
            f"{h.get('hid')}/{h.get('start')} kl={h.get('kl')} {h.get('disjoint')}")
    out["run_order"] = dict(
        readings={rd: dict(class_search_only=get(st, ["readings", rd, "class_search_only"]),
                           class_before_band=get(st, ["readings", rd, "class_before_band"]),
                           final=get(st, ["readings", rd, "cls"])) for rd in rd_names},
        class_V_int=st.get("class_V_int"), class_after_leak_step=st.get("class"),
        class_leak_within_1e9=st.get("class_leak_within_1e9"),
        threshold_second_pass=get(st, ["threshold", "second_pass"]),
        label_before_pass=get(st, ["threshold", "label_before_pass"]),
        threshold_events=get(st, ["threshold", "events"]),
        labels_before_band={rd: get(st, ["threshold", "readings", rd, "labels_before_band"])
                            for rd in (get(st, ["threshold", "readings"]) or {}) if rd},
        listed_rows_by_source=by_source,
        classic_best_rows={k_: brief(get(st, ["readings", "classic", k_]))
                           for k_ in ("best_disjoint", "best_tol_dependent", "best_overlapping", "best_any")},
        note="item 6: the class scored is readings.<r>.cls (after step 10); the leak-step class is not scored")
    out["early_stop"] = dict(budget=st.get("budget"), best_disjoint=brief(st.get("best_disjoint")))
    out["gold_class"] = dict(w_star_in_WD=st.get("w_star_in_WD"), gold_star=st.get("gold_star"),
                             main_best_overlapping=brief(get(st, ["readings", "main", "best_overlapping"])),
                             gold_class_fill=st.get("gold_class_fill"), fill_twin=st.get("fill_twin"),
                             stage1f=st.get("stage1f"))
    step_secs = sorted([(h.get("seconds"), h.get("hid"), h.get("source")) for h in hyps
                        if h.get("source") in ("step", "reading") and isinstance(h.get("seconds"), (int, float))],
                       reverse=True)[:5]
    budget_labels = []
    for rd, t in (get(st, ["threshold", "readings"]) or {}).items():
        for cell, v in (t.get("labels") or {}).items():
            if v.get("reason") == "budget" or "budget" in str(v.get("families", "")):
                budget_labels.append(dict(reading=rd, cell=cell, label=v.get("label"), reason=v.get("reason"),
                                          families=v.get("families")))
    out["budgets"] = dict(threshold_cpu_s=get(st, ["threshold", "cpu_s"]),
                          threshold_cap_s=get(st, ["threshold", "cap_s"]),
                          reading_refits=st.get("reading_refits"), search_budget=st.get("budget"),
                          longest_listed_step_or_reading_rows=step_secs, labels_naming_budget=budget_labels)
    taus = {}
    for t in (get(st, ["threshold", "readings"]) or {}).values():
        for f in (t.get("families") or {}).values():
            for key in ("flip", "flip_rows"):
                for b, lst in (f.get(key) or {}).items():
                    for e in as_list(lst):
                        for nn in (e.get("N") or []) + (e.get("N_star") or []):
                            taus.setdefault(nn.get("name"), set()).add((b, nn.get("tau")))
    tt = ctx.doc["tau_table"]["numbers"]
    out["hidden_information"] = dict(
        tau_seen_in_flip_records={f: sorted([list(x) for x in v], key=str) for f, v in taus.items()},
        tau_table={f: dict(tau_lo=tt[f]["tau_lo"], tau_hi=tt[f]["tau_hi"], sub_cap=tt[f]["sub_cap"])
                   for f in taus if f in tt},
        setting=s, sub_minimum=st.get("sub_minimum"),
        main_best_rows={k_: brief(get(st, ["readings", "main", k_]))
                        for k_ in ("best_disjoint", "best_tol_dependent", "best_overlapping", "best_any")},
        primary_best_rows={k_: brief(get(st, ["readings", "primary", k_]))
                           for k_ in ("best_disjoint", "best_tol_dependent", "best_overlapping", "best_any")})
    out["readings"] = dict(parsimony=st.get("parsimony"), readings_present=sorted((st.get("readings") or {}).keys()),
                           classic_best_rows=out["run_order"]["classic_best_rows"],
                           rows_with_sub_forced_filltwin_or_step=[
                               dict(hid=h.get("hid"), start=h.get("start"), kl=h.get("kl"), n_sub=h.get("n_sub"),
                                    forced=h.get("forced"), source=h.get("source"))
                               for h in hyps if h.get("n_sub") or h.get("forced")
                               or h.get("source") in ("fill_twin", "step")])
    band = st.get("band")
    bands = band if isinstance(band, list) else ([band] if band else [])
    out["bands"] = [dict(fault=b.get("fault"), error=b.get("error"), profiled=b.get("profiled"),
                         start_value=b.get("start_value"), edges=b.get("edges"),
                         rows=[[r.get("direction"), r.get("value"), r.get("kl"), r.get("member"), r.get("side")]
                               for r in b.get("rows") or []]) for b in bands if isinstance(b, dict)]
    out["families"] = st.get("families")
    d1 = ctx.doc["draws"][ctx.draw_key]["ten_oh_eight"]
    out["against_10_08"] = dict(ten_oh_eight_main_class=d1[f"main_{s}"], ten_oh_eight_gp_class=d1[f"gp_{s}"],
                                classic_final=get(st, ["readings", "classic", "cls"]),
                                classic_search_only=get(st, ["readings", "classic", "class_search_only"]),
                                main_final=get(st, ["readings", "main", "cls"]), budget=st.get("budget"),
                                frozen_text=d1["frozen_text"])
    return out


def deciding_rows(st, reading_path, cls):
    """The rows behind a class (item 2): NI -> best disjoint, NI(tol) -> best tol-dependent, absorbed -> best
    overlapping, misfit -> best any."""
    key = {NI: "best_disjoint", NIT: "best_tol_dependent", "absorbed": "best_overlapping"}.get(
        cls, "best_any" if isinstance(cls, str) and cls.startswith("misfit") else None)
    if key is None:
        return dict(note=f"class {cls!r}: no deciding row named")
    return {key: brief(get(st, reading_path + [key])), "kl_overlapping": get(st, reading_path + ["kl_overlapping"])}


def certs_for(ctx, s, pred, full=False):
    st = ctx.rec["settings"][s]
    out = []
    for p in st.get("certificates") or []:
        c = load_cert(p, ctx.cert_cache)
        if "_error" not in c and pred(c):
            cb = cert_brief(p, c, ctx.verify_ok.get(norm_path(p)))
            out.append(cb if full else dict(file=cb["file"], roles=cb["roles"], verify_at_end=cb["verify_at_end"],
                                            details=f"see block {s}:certificates"))
    return out


def family_facts(st, reading, fam, b):
    f = get(st, ["threshold", "readings", reading, "families", fam])
    if f is MISSING:
        return None
    return dict(flip=as_list(get(f, ["flip", b])), flip_rows=as_list(get(f, ["flip_rows", b])),
                candidates=get(f, ["candidates", b]),
                interior_kl=f.get("interior_kl"), interior_world=f.get("interior_world"), twin=f.get("twin"),
                gold_near=f.get("gold_near"), reasons=f.get("reasons"),
                buffered=[x for x in f.get("buffered") or [] if x.get("b") == b],
                interior_twin=f.get("interior_twin"), distractor_only=f.get("distractor_only"))


def twin_values(ctx, s, twin):
    """Item 3: T's and T-'s magnitudes of the faults of S, from their certificates when written."""
    if not isinstance(twin, dict):
        return None
    tt = ctx.doc["tau_table"]["numbers"]
    out = dict(S=twin.get("S"), T=brief(twin.get("T")), T_minus=brief(twin.get("T_minus")), K_T=twin.get("K_T"),
               K_twin=twin.get("K_twin"), twin_member=twin.get("twin_member"), twin_overlaps=twin.get("twin_overlaps"),
               T_ok=twin.get("T_ok"), reason=twin.get("reason"),
               m_min_eps={f: dict(m_min=tt.get(f, {}).get("m_min"), eps=tt.get(f, {}).get("eps"))
                          for f in twin.get("S") or []})
    for role, w in (("T_cert", twin.get("T")), ("T_minus_cert", twin.get("T_minus"))):
        if isinstance(w, dict):
            cs = certs_for(ctx, s, lambda c, w=w: get(c, ["search", "hypothesis_id"]) == w.get("hid")
                           and get(c, ["search", "start"]) == w.get("start"), full=True)
            out[role] = [dict(file=c["file"], faults=c["faults"], S=c["S"], eps=c["eps"], twin_of=c["twin_of"])
                         for c in cs] or "no certificate of this world"
    return out


def interior_twin_values(ctx, s, it):
    """Item 3 for the interior twin: T_int's and T_int-'s magnitudes of the faults of S_int, from their certificates
    when written."""
    if not isinstance(it, dict):
        return "no interior twin in this family"
    tt = ctx.doc["tau_table"]["numbers"]
    names, sfacts, _ = interior_twin_names(it, ctx, s)
    out = dict(S=names, **sfacts, b=it.get("b"), world=brief(it.get("world")), T=brief(it.get("T")),
               T_minus=brief(it.get("T_minus")), K_int=it.get("K_int"), certified=it.get("certified"),
               T_ok=it.get("T_ok"), twin_member=it.get("twin_member"), twin_overlaps=it.get("twin_overlaps"),
               reason=it.get("reason"),
               m_min_eps={f: dict(m_min=tt.get(f, {}).get("m_min"), eps=tt.get(f, {}).get("eps")) for f in names or []})
    for role, w in (("T_cert", it.get("T")), ("T_minus_cert", it.get("T_minus"))):
        if isinstance(w, dict):
            cs = certs_for(ctx, s, lambda c, w=w: get(c, ["search", "hypothesis_id"]) == w.get("hid")
                           and get(c, ["search", "start"]) == w.get("start"), full=True)
            out[role] = [dict(file=c["file"], roles=c["roles"], faults=c["faults"], S=c["S"], eps=c["eps"],
                              twin_of=c["twin_of"]) for c in cs] or "no certificate of this world"
    return out


def cell_checklist(cell, res, ctx, blocks):
    s = cell["setting"]
    st = ctx.rec["settings"][s]
    k = cell["kind"]
    ref = lambda name: f"see block {s}:{name}"  # noqa: E731
    items = {}
    m, b, rd = cell.get("margin"), cell.get("bracket"), cell.get("reading")
    rpath = ["readings"] + rd.split(".") if rd else None
    # item 1
    if k == "class":
        rdk = rd.split(".")[0]
        cls = get(st, cell["record"]["value"][2:])
        role = {NI: "best-disjoint", NIT: "best-tol-dependent", "absorbed": "best-overlapping"}.get(
            cls, "w-hat" if isinstance(cls, str) and cls.startswith("misfit") else None)

        def backs_class(c):
            # as the labeller's void_margins (main's class) and backs_readings (every reading's class)
            roles = set(c.get("roles") or [])
            main_hit = rdk == "main" and role in roles and (role == "w-hat" or m in (c.get("backs") or []))
            return main_hit or m in ((c.get("backs_readings") or {}).get(rdk) or [])
        items[1] = certs_for(ctx, s, backs_class) or f"no certificate backs {rd} at {m} (class {cls!r})"
    elif k == "label":
        key = f"{rd}/{m}:{b}"
        items[1] = certs_for(ctx, s, lambda c: key in (c.get("backs_labels") or [])) or f"no certificate backs {key}"
    elif k == "family_label":
        key = f"{rd}/{m}:{b}"
        items[1] = certs_for(ctx, s, lambda c: [key, cell["family"]] in (c.get("backs_family_labels") or [])) \
            or f"no certificate backs the family label {key} {cell['family']}"
    elif k == "number":
        rk = cell["record"].get("row_key", "best_overlapping")
        bo = get(st, rpath + [rk])
        items[1] = (certs_for(ctx, s, lambda c: isinstance(bo, dict)
                              and get(c, ["search", "hypothesis_id"]) == bo.get("hid")
                              and get(c, ["search", "start"]) == bo.get("start"))
                    or ("no certificate of the best overlapping row" if rk == "best_overlapping"
                        else f"no certificate of the {rk} row"))
    elif k == "twin_kl":
        def twin_cert(c):
            return bool(set(c.get("roles") or []) & set(TWIN_CERT_ROLES)) and any(
                isinstance(x, dict) and x.get("name") == cell["family"] for x in c.get("S") or [])
        items[1] = certs_for(ctx, s, twin_cert) \
            or "no threshold-twin or interior-twin certificate with this family's fault in S"
    elif k == "band_edge":
        items[1] = certs_for(ctx, s, lambda c: c.get("source") == "band") or "no certificate of a band row"
    # item 2 (deciding worlds)
    if k == "class":
        items[2] = deciding_rows(st, rpath, res.get("observed"))
    elif k in ("label", "family_label"):
        cellrec = get(st, ["threshold", "readings", rd, "labels", f"{m}:{b}"])
        fams = [cell["family"]] if k == "family_label" else (cellrec.get("within", []) if isinstance(cellrec, dict)
                                                             else [])
        items[2] = {f: dict(interior_world=get(st, ["threshold", "readings", rd, "families", f, "interior_world"]),
                            twin=get(st, ["threshold", "readings", rd, "families", f, "twin", b]))
                    for f in fams}
    elif k == "number":
        rk = cell["record"].get("row_key", "best_overlapping")
        items[2] = {rk: brief(get(st, rpath + [rk]))}
        if cell["record"].get("also"):
            items[2]["also"] = brief(get(ctx.rec, cell["record"]["also"]))
    elif k == "twin_kl":
        # the record paths start at the record, not at the setting
        r_ = cell["record"]
        items[2] = dict(scored=get(res, ["detail", "scored"]), twin=get(ctx.rec, r_["value"]),
                        interior_twin=get(ctx.rec, r_.get("interior_twin") or (r_["value"][:-1] + ["interior_twin"])))
    elif k == "band_edge":
        items[2] = [x for x in blocks["bands"] if x["fault"] == cell["record"]["band_fault"]] or "no band record"
    # item 3 (twin positions)
    if k in ("label", "family_label", "twin_kl"):
        fams = items[2].keys() if k != "twin_kl" else [cell["family"]]
        tws = {}
        for f in fams:
            tw = get(st, ["threshold", "readings", rd, "families", f, "twin"])
            if tw not in (MISSING, None, {}):
                tws[f] = {bb: twin_values(ctx, s, t) for bb, t in tw.items()}
        items[3] = dict(twins=tws or "no twin in these families", fill_twin=st.get("fill_twin"))
        if k == "twin_kl":
            items[3]["interior_twin"] = interior_twin_values(ctx, s, items[2]["interior_twin"])
    else:
        items[3] = dict(note="no twin row is named by this cell", fill_twin=st.get("fill_twin"))
    # item 4 (flip closure) and item 5 (reach from bounds)
    gold = st.get("gold_star")
    if k in ("label", "family_label", "twin_kl"):
        fams = list(items[2].keys()) if k != "twin_kl" else [cell["family"]]
        bb = b or "hi"
        ff = {f: family_facts(st, rd, f, bb) for f in fams}
        items[4] = dict(gold_star=gold, families={f: None if v is None else dict(flip=v["flip"],
                                                                                   flip_rows=v["flip_rows"],
                                                                                   gold_near=v["gold_near"])
                                                  for f, v in ff.items()},
                        tau_table="see block tau_table")
        items[5] = {f: None if v is None else dict(interior_world=v["interior_world"], interior_kl=v["interior_kl"],
                                                   buffered=v["buffered"], candidates=v["candidates"],
                                                   reasons=v["reasons"]) for f, v in ff.items()}
    else:
        dec = items.get(2)
        hid = None
        if isinstance(dec, dict):
            for v in dec.values():
                if isinstance(v, dict) and v.get("hid"):
                    hid = (v.get("hid"), v.get("start"))
                    break
        found = []
        if hid:
            for trd, t in (get(st, ["threshold", "readings"]) or {}).items():
                for f, fv in (t.get("families") or {}).items():
                    for bb, lst in (fv.get("flip_rows") or {}).items():
                        for e in as_list(lst):
                            if (get(e, ["row", "hid"]), get(e, ["row", "start"])) == hid:
                                found.append(dict(reading=trd, family=f, bracket=bb, flip=e))
        items[4] = dict(gold_star=gold, deciding_row=hid, flip_records_of_the_deciding_row=found or
                        "the deciding row has no flip record (it is not a disjoint row of a labelled reading)")
        items[5] = dict(note="no buffered refit is named by this cell")
    # item 6 (run order)
    if k == "class":
        items[6] = dict(class_search_only=get(st, rpath + ["class_search_only", m]),
                        class_before_band=get(st, rpath + ["class_before_band", m]),
                        final=get(st, rpath + ["cls", m]))
        if rd.split(".")[0] == "main":
            items[6]["class_after_leak_step"] = get(st, ["class", m])
        else:
            # the record keeps one leak-step class per setting (settings.<s>.class), and it is main's: before
            # 2026-10-14 (stage C) this fact printed it as this reading's own (stage-B results, finding 6)
            items[6]["class_after_leak_step"] = (f"not recorded for {rd.split('.')[0]} (settings.{s}.class, the leak "
                                                 "step's class, is main's)")
            items[6]["main_class_after_leak_step"] = get(st, ["class", m])
        items[6]["block"] = ref("run_order")
    elif k in ("label", "family_label"):
        items[6] = dict(labels_before_band=get(st, ["threshold", "readings", rd, "labels_before_band", f"{m}:{b}"]),
                        label_before_pass=get(st, ["threshold", "label_before_pass", f"{rd}/{m}:{b}"]),
                        class_search_only=get(st, ["readings", rd, "class_search_only", m]),
                        class_before_band=get(st, ["readings", rd, "class_before_band", m]),
                        final_class=get(st, ["readings", rd, "cls", m]), block=ref("run_order"))
    else:
        items[6] = ref("run_order")
    items[7] = ref("early_stop")
    if k == "number":
        rk = cell["record"].get("row_key", "best_overlapping")
        items[8] = {rk: brief(get(st, rpath + [rk])), "block": ref("gold_class")}
    else:
        items[8] = ref("gold_class")
    if k in ("label", "family_label"):
        items[9] = dict(reason=get(st, ["threshold", "readings", rd, "labels", f"{m}:{b}", "reason"]),
                        block=ref("budgets"))
    else:
        items[9] = ref("budgets")
    if k in ("label", "family_label"):
        cr = get(st, ["threshold", "readings", rd, "labels", f"{m}:{b}"])
        items[10] = dict(label_cell=cr if cr is not MISSING else None,
                         families_top=f"see block {s}:families",
                         label_order=["interior", "threshold_tie", "near_threshold", "gold_near_threshold",
                                      "undecided"])
    else:
        items[10] = f"see block {s}:families"
    items[11] = ref("hidden_information")
    items[12] = ref("readings")
    items[13] = (dict(band=items[2]) if k == "band_edge" else ref("bands"))
    items[14] = ref("against_10_08")
    items[15] = ("see the PG-1 result" if cell.get("stage", "A") == "A"
                 else "PG-1 (stage A): the 49 old certificates were re-verified before the D1 run")
    if cell.get("claim_rule_cell"):
        items[10] = dict(items[10], primary_label_beside=get(st, ["labels", f"primary/{m}:{b}"]))
    return items


# ------------------------------------------------------------------------------------------------- aggregates
def pg1(ctx, files):
    agg = next(a for a in ctx.doc["aggregates"] if a["id"] == "PG-1")
    if not files:
        return dict(status="pending", reason="no --pg1 output supplied (the stdout of stage A's two --verify "
                                             "processes)")
    results = []
    for p in files:
        with open(p, encoding="utf-8") as fh:
            txt = fh.read()
        dec, i = json.JSONDecoder(), 0
        while i < len(txt):
            while i < len(txt) and txt[i] not in "{[":
                i += 1
            if i >= len(txt):
                break
            try:
                obj, j = dec.raw_decode(txt, i)
            except ValueError:
                i += 1
                continue
            i = j
            if isinstance(obj, dict) and "cert" in obj and "ok" in obj:
                results.append(dict(cert=norm_path(obj["cert"]), ok=bool(obj["ok"]), error=obj.get("error")))
    want = [norm_path(x) for x in agg["record"]["expected_certificates"]]
    found = {w: [r for r in results if r["cert"].endswith("/" + w)] for w in want}
    missing = [w for w, v in found.items() if not v]
    failed = [r for r in results if not r["ok"]]
    extra = [r["cert"] for r in results if not any(r["cert"].endswith("/" + w) for w in want)]
    facts = dict(n_results=len(results), n_expected=len(want), missing=missing, failed=failed, extra=extra)
    if failed:
        return dict(status="miss", facts=facts)
    if missing:
        return dict(status="void", reason=f"{len(missing)} of the 49 certificates not found in the output",
                    void_category="not computed", facts=facts)
    return dict(status="hit", facts=facts)


def recompute_classes(st, margins, drop_source=None):
    """classes_of (labeller) on the record's listed rows: member and not listed as grade-inconsistent."""
    hyps = st.get("hypotheses") or []
    inc = {(g.get("H"), g.get("kl")) for g in st.get("grade_inconsistent") or []}
    rows = [h for h in hyps if h.get("member") and (h.get("H"), h.get("kl")) not in inc]
    if drop_source:
        rows = [h for h in rows if h.get("source") != drop_source]

    def best(lst):
        lst = [h for h in lst if num(h.get("kl")) is not None]
        return min(lst, key=lambda h: num(h["kl"])) if lst else None

    br = best([h for h in rows if h.get("disjoint") == "robust"])
    bt = best([h for h in rows if h.get("disjoint") == "tol_dependent"])
    bo = best([h for h in rows if h.get("disjoint") != "robust"])
    ba = best(rows)
    kl_o = num(bo["kl"]) if bo else float("inf")
    cls = {}
    for name, mu in margins.items():
        if br and num(br["kl"]) <= mu:
            c = NI
        elif bt and num(bt["kl"]) <= mu:
            c = NIT
        elif kl_o <= mu:
            c = "absorbed"
        elif ba is not None and ba.get("disjoint") == "robust":
            c = "misfit_answer_changing"
        else:
            c = "misfit_answer_preserving"
        cls[name] = c
    kls = [num(h.get("kl")) for h in hyps if num(h.get("kl")) is not None]
    return cls, dict(n_listed=len(hyps), largest_listed_kl=max(kls) if kls else None,
                     fill_twin_rows=[(h.get("hid"), h.get("start"), h.get("kl"), h.get("disjoint"))
                                     for h in hyps if h.get("source") == "fill_twin"])


def aggregate_parts(ctx, cells_res):
    """The stage-A part of PG-2 and PG-4 to PG-7 (scored with stage C): facts only, status pending."""
    rec = ctx.rec
    out = {}
    if rec is None:
        for a in ctx.doc["aggregates"]:
            if a["id"] != "PG-1":
                out[a["id"]] = dict(status="pending", stage_A_part="no stage-A record")
        return out
    margins = ctx.doc["margins"]["labeller_thresholds"]
    ver = rec.get("verify") or []
    out["PG-2"] = dict(status="pending (scored with stage C)",
                       stage_A_part=dict(n_certificates=len(ver), failed=[v.get("cert") for v in ver
                                                                          if not v.get("ok")]))
    und, near_hi, gold_near, n_main = [], [], [], 0
    for s, st in (rec.get("settings") or {}).items():
        for key, lab in (st.get("labels") or {}).items():
            if not key.startswith("main/"):
                continue
            n_main += 1
            if lab == "undecided":
                und.append(f"{s} {key}")
            if lab == "near_threshold" and key.endswith(":hi"):
                near_hi.append(f"{s} {key}")
            if lab == "gold_near_threshold":
                gold_near.append(f"{s} {key}")
    und_cells = [r["id"] + (" (void: defect found)" if r["result"].get("void_category") == DEFECT_CATEGORY else "")
                 for r in cells_res if r["kind"] in ("label",) and r["reading"] == "main"
                 and base_result(r["result"]).get("observed") == "undecided"]
    out["PG-4"] = dict(status="pending (scored with stage C)",
                       stage_A_part=dict(main_labels_in_record=n_main, undecided=und,
                                         undecided_among_predicted_main_label_cells=und_cells))
    out["PG-5"] = dict(status="pending (scored with stage C)",
                       stage_A_part=dict(main_hi_labels=sum(1 for s, st in (rec.get('settings') or {}).items()
                                                           for k_ in (st.get('labels') or {})
                                                           if k_.startswith('main/') and k_.endswith(':hi')),
                                         near_threshold_at_hi=near_hi))
    out["PG-6"] = dict(status="pending (scored with stage C)",
                       stage_A_part=dict(main_labels_in_record=n_main, gold_near_threshold=gold_near))
    pg7 = {}
    for s, st in (rec.get("settings") or {}).items():
        with_all, info = recompute_classes(st, margins)
        without, _ = recompute_classes(st, margins, drop_source="fill_twin")
        rec_cls = get(st, ["readings", "main", "cls"])
        pg7[s] = dict(fill_twin=st.get("fill_twin"), recorded_main=rec_cls, recomputed_all_rows=with_all,
                      recomputation_reproduces_record=(with_all == rec_cls),
                      recomputed_without_fill_twin_rows=without,
                      changed_margins=[m for m in margins if with_all.get(m) != without.get(m)], listing=info)
    out["PG-7"] = dict(status="pending (scored with stage C)", stage_A_part=pg7)
    return out


def by_construction(ctx):
    """The section-5 'by construction' rows that bear on D1: printed, never scored."""
    rec = ctx.rec
    if rec is None:
        return {}
    out = {}
    for s, st in (rec.get("settings") or {}).items():
        rd = st.get("readings") or {}
        c = {k: get(rd, [k, "cls"]) for k in ("main", "unforced", "primary")}
        labs = st.get("labels") or {}
        lab_eq = {}
        for key, v in labs.items():
            r_, cell = key.split("/", 1)
            if r_ == "main":
                lab_eq[cell] = dict(main=v, unforced=labs.get(f"unforced/{cell}"), primary=labs.get(f"primary/{cell}"))
        removes = {}
        for r_ in ("unforced", "primary", "parsimony_pairs", "parsimony_order", "parsimony_pairs_fitted"):
            if r_ in rd and "cls" in rd[r_]:
                removes[r_] = [m for m, v in rd[r_]["cls"].items()
                               if str(v).startswith("non_identifiable")
                               and not str(get(rd, ["main", "cls", m])).startswith("non_identifiable")]
        hi_lo = []
        for key, v in labs.items():
            if key.endswith(":hi") and v == "interior":
                hi_lo.append(dict(cell=key, lo=labs.get(key[:-3] + ":lo")))
        out[s] = dict(primary_unforced_main_classes=c, primary_unforced_main_labels=lab_eq,
                      pp_po_readings_present=[k for k in rd if k.startswith("parsimony_") and
                                              k != "parsimony_counterfactual"],
                      sentence_detected=get(st, ["parsimony", "sentence_detected"]),
                      row_removing_reading_NI_where_main_is_not=removes,
                      interior_at_hi_and_its_lo_label=hi_lo)
    return out


# ------------------------------------------------------------------------------------------------------- report
def _default(o):
    return "(not in the record)" if o is MISSING else str(o)


def jdump(x):
    return json.dumps(x, ensure_ascii=False, default=_default)


def tally(cells_all, bands):
    """Predictions 2 item 6: hits over scored cells per confidence band, per stage and in total; the Brier score."""
    scored = [r for r in cells_all if r["result"]["status"] in ("hit", "miss")]

    def hits(lst):
        return sum(r["result"]["status"] == "hit" for r in lst)

    def brier(lst):
        return (sum((r["confidence"] - (1.0 if r["result"]["status"] == "hit" else 0.0)) ** 2 for r in lst)
                / len(lst)) if lst else None

    by_band = {}
    for name in [b["name"] for b in bands] + ["other"]:
        sc = [r for r in scored if conf_band(r["confidence"], bands) == name]
        if sc or name != "other":
            by_band[name] = [hits(sc), len(sc)]
    st_a = [r for r in scored if r["stage"] == "A"]
    return dict(by_band=by_band, stage_A=[hits(st_a), len(st_a)], total=[hits(scored), len(scored)],
                cells=len(cells_all), void=sum(r["result"]["status"] == "void" for r in cells_all),
                pending=sum(r["result"]["status"] == "pending" for r in cells_all),
                brier_all=brier(scored), brier_stage_A=brier(st_a))


def print_tally(t, indent="  "):
    for name, (h, n) in t["by_band"].items():
        print(f"{indent}confidence {name:10}: {h} / {n}")
    print(f"{indent}stage A            : {t['stage_A'][0]} / {t['stage_A'][1]}")
    print(f"{indent}total              : {t['total'][0]} / {t['total'][1]}  (cells: {t['cells']}; void {t['void']}; "
          f"pending {t['pending']})")
    ba, bs = t["brier_all"], t["brier_stage_A"]
    print(f"{indent}BRIER (mean of (confidence - hit)^2): all scored cells {ba if ba is None else round(ba, 4)}; "
          f"stage A {bs if bs is None else round(bs, 4)}")


def twin_detail_lines(d):
    """PA-15's printout: the family's main labels at hi, which value is scored, and both values with certified,
    twin_member and twin_overlaps."""
    labs = d.get("family_main_labels_at_hi") or {}
    lab_txt = ", ".join(f"{m} {v['families_map']!r}" + ("" if v["label_cell"] == v["families_map"]
                                                         else f" (label cell {v['label_cell']!r})")
                        for m, v in labs.items())
    out = [f"main labels at hi: {lab_txt}; interior at hi: {d.get('interior_at_hi')}; scored: {d.get('scored')}"]
    it = d.get("interior_twin")
    if not isinstance(it, dict):
        out.append("interior twin: none built (K_int not computed)")
    else:
        out.append(f"interior twin: K_int {it.get('K_int')!r}; S_int {it.get('S')} (indices {it.get('S_indices')}, "
                   f"from world.sides {it.get('S_from_world_sides')}, from certificate "
                   f"{it.get('S_from_certificate')}); b {it.get('b')!r}; certified {it.get('certified')!r}; T_ok "
                   f"{it.get('T_ok')!r}; twin_member {it.get('twin_member')!r}; twin_overlaps "
                   f"{it.get('twin_overlaps')!r}; reason {it.get('reason')!r}")
    tw = d.get("twin")
    if not isinstance(tw, dict) or not tw:
        out.append("threshold twin: none built (K_twin not computed)")
    else:
        for b, t in tw.items():
            if not isinstance(t, dict):
                out.append(f"threshold twin {b}: {t!r}")
                continue
            out.append(f"threshold twin {b}: K_twin {t.get('K_twin')!r}; S {t.get('S')}; serves {t.get('serves')}; "
                       f"twin_member {t.get('twin_member')!r}; twin_overlaps {t.get('twin_overlaps')!r}; T_ok "
                       f"{t.get('T_ok')!r}; reason {t.get('reason')!r}")
    return out


# ================================================================================================== stage B
SHORT_READING = {"main": "main", "primary": "primary", "unforced": "unforced", "parsimony_pairs": "ppc",
                 "parsimony_pairs_fitted": "ppf", "parsimony_order": "po", "classic": "classic",
                 "mag_margin": "mm", "generator_policy": "gp"}


def label_void_or_none(v, why):
    """For a relational label cell: (void category, reason) when one label cannot be compared, else None."""
    if v is MISSING or v is None:
        return "not computed", "no label recorded"
    if v == "void":
        return "certificate failed", "label void in the record (a certificate failed)"
    if v == "undecided" and why == "budget":
        return "budget ran out", "undecided (budget): the budget ran out"
    return None


def eval_relational_label(cell, ctx, flags):
    """P0-6: the reading's label equals main's at this margin and bracket (predictions 2 item 3, relational cells:
    void when either value is void or was not computed; an 'undecided' (budget) label is void, as for stage A's label
    cells). The cell exists only where both classes are NI (NI or NI(tol) for lo): the scorer set it from the run."""
    rec, r = ctx.rec, cell["record"]
    if cell.get("existence_void"):
        return void(cell["existence_void"], "certificate failed", observed_classes=cell.get("existence"))
    la, lb = get(rec, r["value_a"]), get(rec, r["value_b"])
    ra, rb_ = get(rec, r["reason_a"]), get(rec, r["reason_b"])
    seen = [None if la is MISSING else la, None if lb is MISSING else lb]
    whys = [None if ra is MISSING else ra, None if rb_ is MISSING else rb_]
    for side, v, why in (("the reading's", la, ra), ("main's", lb, rb_)):
        bad = label_void_or_none(v, why)
        if bad:
            if bad[0] == "not computed":
                flags.append(f"{side} label is missing while both classes are NI (checklist items 6 and 10)")
            return void(f"{side} {bad[1]}", bad[0], observed=seen, observed_reason=whys)
    return dict(status="hit" if la == lb else "miss", observed=seen, observed_reason=whys,
                observed_classes=cell.get("existence"))


def eval_witness(cell, ctx, flags):
    """PB-16 'the best ln-3 witness is a P1 trim below 4 %': main's best witness at ln 3 (the best disjoint row when
    main is NI there, the best tol-dependent row when NI(tol)); void when main is neither at ln 3 (no witness). A hit
    when the world's only fault is wrong_impeller_or_trim on host P1 on its sub side (below 4 %), with no sensor
    fault. A fitted sensor fault is not in theta (the fit's delta; theta.sensor stays None for a profiled sensor
    fault): it is in the row's 'sides' (every fault with an effect, sensor included) and its 'H', so 'the only
    fault' is one theta fault and one 'sides' entry. The lenient reading (a P1 trim below 4 % and the answer 'no
    fault') is printed beside it."""
    rec, r, pred = ctx.rec, cell["record"], cell["predicted"]
    g = get(rec, r["gate_class"])
    if g is MISSING or g is None:
        return void("main's class at ln 3 is not in the record", "not computed")
    if g == "void":
        return void("main's class at ln 3 is void in the record (a certificate failed)", "certificate failed")
    if g == NI:
        row, src = get(rec, r["row_ni"]), "best_disjoint"
    elif g == NIT:
        row, src = get(rec, r["row_nit"]), "best_tol_dependent"
    else:
        return void(f"no ln-3 witness: main's class at ln 3 is {g} (class is not NI)", "class is not NI",
                    observed_class=g)
    if not isinstance(row, dict):
        return void(f"main is {g} at ln 3 but readings.main.{src} is not recorded", "not computed")
    kl = num(row.get("kl"))
    thr = ctx.doc["margins"]["labeller_thresholds"]["ln3"]
    if kl is None or kl > thr * (1 + 1e-9):
        flags.append(f"the {src} row's KL {row.get('kl')!r} is not within ln 3 while main is {g} there "
                     "(checklist item 2)")
    faults = get(row, ["theta", "faults"])
    faults = faults if isinstance(faults, list) else []
    side_list = row.get("sides") or []
    side_list = side_list if isinstance(side_list, list) else []
    sides = {x[0]: x[1] for x in side_list if isinstance(x, (list, tuple)) and len(x) == 2}
    answer = get(row, ["gold", "faults"])
    trims = [f for f in faults if isinstance(f, (list, tuple)) and len(f) >= 3 and f[0] == pred["fault"]
             and f[1] == pred["host"]]
    t_mag = num(trims[0][2]) if trims else None
    t_side = sides.get(pred["fault"]) if trims else None
    below = t_mag is not None and t_mag < pred["below"]
    if trims and (t_side == "sub") != below:
        flags.append(f"the trim's side {t_side!r} and its magnitude {t_mag!r} disagree about 'below 4 %'")
    # the only fault: one theta fault (the trim) and one 'sides' entry (a fitted sensor fault shows only in 'sides')
    strict = len(faults) == 1 and len(trims) == 1 and t_side == "sub" and below and len(side_list) == 1
    lenient = bool(trims) and t_side == "sub" and below and answer == []
    if lenient and not strict:
        flags.append("lenient reading (a P1 trim below 4 % among the faults, answer 'no fault') would hit; the "
                     "committed strict reading (the trim is the world's only fault) misses")
    obs = (f"{row.get('H')} [{row.get('hid')}/{row.get('start')}] kl={row.get('kl')!r} faults="
           f"{[[f[0], f[1], f[2]] for f in faults if isinstance(f, (list, tuple))]} "
           f"sides={row.get('sides')} answer={None if answer is MISSING else answer}")
    return dict(status="hit" if strict else "miss", observed=obs, observed_source=f"readings.main.{src}",
                detail=dict(strict=strict, lenient=lenient, main_class_ln3=g, n_sides=len(side_list),
                            row=brief(row)))


def setting_forced(st):
    """'Where nothing was forced' (P0-6): something was forced when the setting holds a forced row (stage 1f): a
    listed hypotheses row with forced true, or a non-empty stage1f.fits."""
    hyps = st.get("hypotheses") or []
    s1f = st.get("stage1f")
    fits = s1f.get("fits") if isinstance(s1f, dict) else None
    n_rows = sum(1 for h in hyps if h.get("forced"))
    n_usable = sum(1 for h in hyps if h.get("forced") and h.get("member"))
    forced = bool(n_rows or fits)
    return forced, dict(forced_rows_listed=n_rows, forced_member_rows_listed=n_usable,
                        stage1f_fits=len(fits or []), stage1f_labels=s1f.get("labels") if isinstance(s1f, dict)
                        else None)


def p0_6_cells(doc, ctxs, notes, stage="B"):
    """P0-6's cells, set by the run (predictions 5): one per reading (primary, unforced, pp-c), draw, setting, margin
    and bracket where that reading's class and main's are both NI (NI or NI(tol) for a lo label); only pp-c where
    nothing was forced. Returns (cells, facts per candidate setting). 'stage' is the stage the cells belong to."""
    spec = doc["p0_6"]
    out, facts = [], []
    for cand in spec["candidates"]:
        key, s = cand["draw"], cand["setting"]
        ctx = ctxs[key]
        f = dict(draw=cand["draw_name"], setting=s)
        if ctx.rec is None:
            f.update(cells=None, note=f"{ctx.not_run_reason}: P0-6's cells here are not set")
            facts.append(f)
            continue
        st = get(ctx.rec, ["settings", s])
        if not isinstance(st, dict):
            f.update(cells=None, note="setting absent from the record: P0-6's cells here are not set")
            notes.append(f"P0-6: {cand['draw_name']} {s} is absent from the record; its P0-6 cells are not set")
            facts.append(f)
            continue
        forced, ff = setting_forced(st)
        rds = list(spec["readings"]) if forced else ["parsimony_pairs"]
        n0 = len(out)
        for rd in rds:
            for m in MARGIN_ORDER:
                for b in BRACKET_ORDER:
                    ca, cm = get(st, ["readings", rd, "cls", m]), get(st, ["readings", "main", "cls", m])
                    okset = (NI,) if b == "hi" else (NI, NIT)
                    exists = ca in okset and cm in okset
                    undecidable = ((ca == "void" and (cm in okset or cm == "void"))
                                   or (cm == "void" and ca in okset))
                    if not (exists or undecidable):
                        continue
                    sr = SHORT_READING[rd]
                    c = dict(id=f"P0-6.{key}.{s}.{sr}.{m}:{b}", row="P0-6", stage=stage, draw=key,
                             draw_id=cand["draw_id"], draw_name=cand["draw_name"], setting=s,
                             kind="relational_label", quantity=f"{rd} label = main label at {b} (relational)",
                             reading=rd, reading_b="main", margin=m, bracket=b, family=None,
                             predicted=dict(op="equal", a=rd, b="main"), predicted_text=f"{sr} = main",
                             tolerance=None, confidence=spec["confidence"], draw_index=cand["draw_index"],
                             column=None, entry=None, s1_void=False, frozen_text=spec["frozen_text"],
                             frozen_expansion_row=spec["frozen_expansion_row"],
                             existence=dict(class_reading=None if ca is MISSING else ca,
                                            class_main=None if cm is MISSING else cm),
                             record=dict(value_a=["settings", s, "labels", f"{rd}/{m}:{b}"],
                                         value_b=["settings", s, "labels", f"main/{m}:{b}"],
                                         reason_a=["settings", s, "threshold", "readings", rd, "labels", f"{m}:{b}",
                                                   "reason"],
                                         reason_b=["settings", s, "threshold", "readings", "main", "labels",
                                                   f"{m}:{b}", "reason"]))
                    if undecidable:
                        c["existence_void"] = ("a class is void in the record (a certificate failed): whether this "
                                               "cell exists cannot be set")
                    out.append(c)
        f.update(forced=forced, forced_facts=ff, readings_counted=rds, cells=len(out) - n0)
        # a reading (or main) whose class is not in the record sets no cell and voids none: flag it so it is seen
        absent = [f"{rd}:{m}" for rd in list(rds) + ["main"] for m in MARGIN_ORDER
                  if get(st, ["readings", rd, "cls", m]) in (MISSING, None)]
        if absent:
            f["flag_missing_class"] = (f"class not in the record at {absent}: P0-6 sets no cell there and voids none "
                                       "(for pp-c, the parsimony sentence may not have been detected; checklist "
                                       "item 12)")
            notes.append(f"P0-6: {cand['draw_name']} {s}: class not in the record at {absent}; no P0-6 cell is set "
                         "there (checklist item 12)")
        if forced and ff["forced_member_rows_listed"] == 0:
            f["flag"] = ("something was forced but no listed forced row is a member: primary and unforced may equal "
                         "pp-c and main by construction here (checklist item 12)")
        facts.append(f)
    return out, facts


def check_record_b(rec, d, key, notes):
    """Stage B's own record facts (printed; none stops the run): the settings run against the run list (S1: the M1
    draws run wide only), and the forced label on k10022 clean."""
    have = sorted((rec.get("settings") or {}).keys())
    want = sorted(d["settings_run"])
    for s in d["settings_void_S1"]:
        if s in have:
            notes.append(f"{d['name']}: the record holds a {s} setting, but S1 voids its cells; it is not scored")
    missing = [s for s in want if s not in have]
    if missing:
        notes.append(f"{d['name']}: setting(s) {missing} absent from the record; their cells are void (not computed)")
    sa = get(rec, ["sub_minimum", "stage1_also"])
    if d.get("forced_expected") and sa in (MISSING, None, ""):
        notes.append(f"{d['name']}: no --stage1-also in the record (sub_minimum.stage1_also {sa!r}); the design "
                     "names --stage1-also \"pipe_scaling\"")
    if not d.get("forced_expected") and sa not in (MISSING, None, ""):
        notes.append(f"{d['name']}: sub_minimum.stage1_also is {sa!r}; nothing was to be forced on this draw")
    return dict(settings=have, stage1_also=None if sa is MISSING else sa, label=rec.get("label"))


def tally_b(results, bands, stage_a=None):
    """Predictions 2 item 6 for stage B: hits over scored cells per confidence band and in total, the Brier score;
    with stage A's scored cells (--stage-a-json), also the totals and the Brier score over all scored cells."""
    scored = [(r["confidence"], r["result"]["status"] == "hit") for r in results
              if r["result"]["status"] in ("hit", "miss")]

    def hb(lst):
        return [sum(h for _, h in lst), len(lst)]

    def brier(lst):
        return sum((c - (1.0 if h else 0.0)) ** 2 for c, h in lst) / len(lst) if lst else None

    out = dict(by_band_stage_B={}, stage_B=hb(scored), brier_stage_B=brier(scored),
               cells=len(results), void=sum(r["result"]["status"] == "void" for r in results),
               pending=sum(r["result"]["status"] == "pending" for r in results))
    for b in bands:
        out["by_band_stage_B"][b["name"]] = hb([x for x in scored if conf_band(x[0], bands) == b["name"]])
    if stage_a is not None:
        allc = stage_a + scored
        out.update(stage_A=hb(stage_a), brier_stage_A=brier(stage_a), total=hb(allc), brier_all=brier(allc),
                   by_band_total={b["name"]: hb([x for x in allc if conf_band(x[0], bands) == b["name"]])
                                  for b in bands})
    return out


def print_tally_b(t, indent="  "):
    for name, (h, n) in t["by_band_stage_B"].items():
        tot = t.get("by_band_total", {}).get(name)
        print(f"{indent}confidence {name:10}: {h} / {n} (stage B)" + (f";  {tot[0]} / {tot[1]} (stages A and B)"
                                                                      if tot else ""))
    print(f"{indent}stage B            : {t['stage_B'][0]} / {t['stage_B'][1]}  (cells: {t['cells']}; void "
          f"{t['void']}; pending {t['pending']})")
    if "total" in t:
        print(f"{indent}stage A            : {t['stage_A'][0]} / {t['stage_A'][1]}  (from --stage-a-json)")
        print(f"{indent}total (A and B)    : {t['total'][0]} / {t['total'][1]}")
    bb = t["brier_stage_B"]
    line = f"{indent}BRIER (mean of (confidence - hit)^2): stage B {bb if bb is None else round(bb, 4)}"
    if "total" in t:
        ba, bs = t["brier_all"], t["brier_stage_A"]
        line += (f"; all scored cells (stages A and B) {ba if ba is None else round(ba, 4)}; stage A "
                 f"{bs if bs is None else round(bs, 4)}")
    else:
        line += " (stage A and the total over all scored cells: give --stage-a-json)"
    print(line)


def stage_a_scored(path):
    """Stage A's scored cells from the stage-A scorer's --json-out file: (confidence, hit) for every PA cell and PG-1
    that is a hit or a miss there (after its defects, if any)."""
    with open(path, encoding="utf-8") as fh:
        d = json.load(fh)
    if d.get("format_test"):
        raise SystemExit(f"--stage-a-json {path}: a format test, not stage A's score")
    out = [(r["confidence"], r["result"]["status"] == "hit") for r in d.get("results") or []
           if r["result"]["status"] in ("hit", "miss")]
    pg = d.get("pg1") or {}
    if pg.get("status") in ("hit", "miss"):
        out.append((0.95, pg["status"] == "hit"))
    return out


def cell_checklist_any(cell, res, ctx, blocks):
    """The checklist facts of any stage-B cell: relational and witness cells get the facts of each class or label they
    compare (as class or label cells), keyed by reading."""
    k = cell["kind"]
    if k not in ("relational", "relational_label", "witness"):
        return cell_checklist(cell, res, ctx, blocks)
    s = cell["setting"]
    subs = {}
    if k == "relational":
        for rd, path in ((cell["reading"], cell["record"]["value_a"]), (cell["reading_b"], cell["record"]["value_b"])):
            obs = get(ctx.rec, path)
            pc = dict(cell, kind="class", reading=rd, record=dict(value=path))
            subs[rd] = cell_checklist(pc, dict(observed=None if obs is MISSING else obs), ctx, blocks)
    elif k == "relational_label":
        for rd in (cell["reading"], "main"):
            pc = dict(cell, kind="label", reading=rd,
                      record=dict(value=["settings", s, "labels", f"{rd}/{cell['margin']}:{cell['bracket']}"]))
            subs[rd] = cell_checklist(pc, {}, ctx, blocks)
    else:
        path = cell["record"]["gate_class"]
        obs = get(ctx.rec, path)
        pc = dict(cell, kind="class", reading="main", margin="ln3", record=dict(value=path))
        subs["main ln3 (the witness)"] = cell_checklist(pc, dict(observed=None if obs is MISSING else obs), ctx,
                                                         blocks)
    return {i: {name: v[i] for name, v in subs.items()} for i in range(1, 16)}


def stage_b_aggregates(doc, ctxs, results):
    """The stage-B part of PG-2 to PG-7 (all scored with stage C; predictions 2 item 7): facts only."""
    out = {}
    for key, ctx in ctxs.items():
        if ctx.rec is None:
            out[key] = dict(note=ctx.not_run_reason)
            continue
        mine = [r for r in results if r["draw"] == key]
        parts = aggregate_parts(ctx, mine)
        out[key] = {pid: dict(status=v["status"], stage_B_part=v.get("stage_A_part")) for pid, v in parts.items()}
    pg3a, pg3b = {}, {}
    for key in ("k10022-clean", "k12006"):
        ctx = ctxs.get(key)
        if ctx is None or ctx.rec is None:
            pg3a[key] = "no record"
            continue
        pg3a[key] = {s: dict(main_hi_labels={k_: v for k_, v in (st.get("labels") or {}).items()
                                             if k_.startswith("main/") and k_.endswith(":hi")},
                             interior=[k_ for k_, v in (st.get("labels") or {}).items()
                                       if k_.startswith("main/") and k_.endswith(":hi") and v == "interior"])
                     for s, st in (ctx.rec.get("settings") or {}).items()}
    ctx = ctxs.get("k12000")
    margins = doc["margins"]["labeller_thresholds"]
    if ctx is not None and ctx.rec is not None:
        for s, st in (ctx.rec.get("settings") or {}).items():
            found = []
            for rd, t in (get(st, ["threshold", "readings"]) or {}).items():
                for fam, f in (t.get("families") or {}).items():
                    iw = get(f, ["interior_world", "hi"])
                    cands = [("interior_world", iw)] if isinstance(iw, dict) else []
                    cands += [("flip_rows", get(e, ["row"])) for e in as_list(get(f, ["flip_rows", "hi"]))
                              if e.get("interior") is True]
                    for where, w in cands:
                        if not isinstance(w, dict):
                            continue
                        counted = [x[0] for x in (w.get("sides") or []) if isinstance(x, (list, tuple))
                                   and len(x) == 2 and x[1] == "counted"]
                        kl = num(w.get("kl"))
                        found.append(dict(reading=rd, family=fam, where=where, H=w.get("H"), hid=w.get("hid"),
                                          start=w.get("start"), kl=w.get("kl"), counted_faults=counted,
                                          answers_no_fault=not counted,
                                          within={m: (kl is not None and kl <= mu) for m, mu in margins.items()}))
            pg3b[s] = dict(interior_at_hi_worlds=found,
                           naming_a_counted_fault=[x for x in found if x["counted_faults"]],
                           naming_a_counted_fault_within_ln10=[x for x in found if x["counted_faults"]
                                                               and x["within"].get("ln10")],
                           main_hi_labels={k_: v for k_, v in (st.get("labels") or {}).items()
                                           if k_.startswith("main/") and k_.endswith(":hi")})
    else:
        pg3b = "no record"
    return dict(per_draw=out, **{"PG-3a": pg3a, "PG-3b": pg3b})


def stage_b_by_construction(doc, ctxs):
    """Section 5's 'by construction' rows that bear on stage B: printed, never scored."""
    out = {}
    for key, ctx in ctxs.items():
        if ctx.rec is None:
            continue
        d = doc["draws"][key]
        base = by_construction(ctx)
        for s, st in (ctx.rec.get("settings") or {}).items():
            rd = st.get("readings") or {}
            cls = {k: get(rd, [k, "cls"]) for k in rd}
            forced, ff = setting_forced(st)
            extra = dict(forced=forced, forced_facts=ff,
                         primary_eq_ppc=(None if forced else cls.get("primary") == cls.get("parsimony_pairs")),
                         unforced_eq_main=(None if forced else cls.get("unforced") == cls.get("main")),
                         kl_o_main=get(rd, ["main", "kl_overlapping"]),
                         w_star_in_WD=st.get("w_star_in_WD"))
            if d["w_star_documented"]:
                extra["kl_o_is_0_where_w_star_documented"] = num(get(rd, ["main", "kl_overlapping"])) == 0.0
            if key in ("k10022-clean", "k12006"):
                extra["po_is_Ab_on_documented_gold_none"] = cls.get("parsimony_order")
            if key == "k12000":
                extra["pp_c_and_pp_f_best_disjoint"] = {k: brief(get(rd, [k, "best_disjoint"]))
                                                        for k in ("parsimony_pairs", "parsimony_pairs_fitted")}
            base.setdefault(s, {})["stage_B"] = extra
        out[key] = base
    return out


def stop_rule_facts(ctxs):
    """Design 8.1: 'an interior label at hi on k10022 clean, k12006 or k12000 stops the queue'. Printed only."""
    out = {}
    for key in ("k10022-clean", "k12006", "k12000"):
        ctx = ctxs.get(key)
        if ctx is None or ctx.rec is None:
            out[key] = "no record"
            continue
        out[key] = {s: [k_ for k_, v in (st.get("labels") or {}).items() if k_.endswith(":hi") and v == "interior"]
                    for s, st in (ctx.rec.get("settings") or {}).items()}
    return out


def main_stage_b(a, doc):
    notes = []
    if a.format_test_as not in (None, "B"):
        raise SystemExit("--format-test-as D1 is for the stage-A cells file")
    records = []
    for p in a.records:
        for q in sorted(glob.glob(p)) or [p]:
            records += load_records([q])
    keys = list(doc["draws"])
    not_run = list(a.draws_not_run or [])
    unknown = [k for k in not_run if k not in doc["draws"]]
    if unknown:
        raise SystemExit(f"--draws-not-run: unknown key(s) {unknown}; the keys are {keys}")
    ctxs, missing, rec_facts = {}, [], {}
    for key in keys:
        d = doc["draws"][key]
        if a.stage_not_run or key in not_run:
            ctx = Ctx(doc, None, a, notes, draw_key=key)
            ctx.not_run_reason = ("stage not run (declared with --stage-not-run)" if a.stage_not_run else
                                  "stage not run (the draw was not run: declared with --draws-not-run)")
            ctxs[key] = ctx
            continue
        hits = [r for r in records if get(r, ["draw", "id"]) == d["draw_id"]]
        if not hits:
            missing.append(key)
            continue
        if len(hits) > 1:
            notes.append(f"{len(hits)} records of {d['draw_id']}; the last one ({hits[-1]['_source']}) is used")
        rec = hits[-1]
        bad = check_record(rec)
        if bad:
            raise SystemExit(f"error: the record of {d['draw_id']} ({rec['_source']}) fails its checks: "
                             + "; ".join(bad))
        rec_facts[key] = check_record_b(rec, d, key, notes)
        extra_settings = [s for s in (rec.get("settings") or {}) if s not in d["settings_run"]]
        if extra_settings:
            # S1: a narrow M1 setting is not part of the stage; nothing downstream (cells, P0-6, aggregates, facts)
            # sees it
            rec = dict(rec, settings={s: v for s, v in rec["settings"].items() if s in d["settings_run"]})
        ctxs[key] = Ctx(doc, rec, a, notes, draw_key=key)
    if missing:
        found = sorted({str(get(r, ["draw", "id"])) for r in records})
        raise SystemExit(f"error: no record of {[doc['draws'][k]['draw_id'] for k in missing]} in {len(records)} "
                         f"record(s); draw ids found: {found or 'none'} (declare a draw the queue did not reach with "
                         f"--draws-not-run {' '.join(missing)}, or the whole stage with --stage-not-run)")
    known = {d["draw_id"] for d in doc["draws"].values()}
    for r in records:
        if get(r, ["draw", "id"]) not in known:
            notes.append(f"{r['_source']}: draw {get(r, ['draw', 'id'])} is not a stage-B draw; ignored")
    in_force = set(doc["freeze_record"]["speedups_in_force"])
    if a.format_test_as == "B":
        print("=" * 100)
        print("FORMAT TEST ONLY: synthetic records; every result below is meaningless as a score and is not reported "
              "as one.")
        print("=" * 100)
    if a.stage_not_run:
        print("STAGE NOT RUN (declared with --stage-not-run): every cell is void as 'stage not run' (S1's cells as S1)")
    print(f"cells: {a.cells} (stage B; {len(doc['cells'])} transcribed cells, P0-6 set by the run; frozen "
          f"{doc['frozen_commit'][:12]}, blob {doc['frozen_blob'][:12]}); speed-ups in the freeze record: "
          f"{sorted(in_force)}; after the freeze: {sorted(set(a.speedup_after_freeze or [])) or 'none'}")
    for key in keys:
        ctx = ctxs[key]
        if ctx.rec is None:
            print(f"draw {key:13} {doc['draws'][key]['draw_id']:30} {ctx.not_run_reason}")
        else:
            f = rec_facts[key]
            print(f"draw {key:13} {doc['draws'][key]['draw_id']:30} {ctx.rec['_source']}  settings {f['settings']}  "
                  f"stage1_also {f['stage1_also']!r}")
    if any(c.rec is not None for c in ctxs.values()):
        print(f"record checks passed (every record): draw ids; sub_minimum.on true; the label contains {FREEZE_SHORT}")
        labels = sorted({str(c.rec.get('label')) for c in ctxs.values() if c.rec is not None})
        for lb in labels:
            print(f"  label: {lb!r}")

    p6, p6facts = p0_6_cells(doc, ctxs, notes)
    cells = list(doc["cells"]) + p6
    results = []
    for c in cells:
        r = eval_cell(c, ctxs[c["draw"]])
        results.append(dict(id=c["id"], row=c["row"], stage="B", draw=c["draw"], draw_name=c["draw_name"],
                            setting=c["setting"], kind=c["kind"], reading=c["reading"],
                            reading_b=c.get("reading_b"), margin=c["margin"], bracket=c["bracket"],
                            family=c["family"], quantity=c["quantity"], predicted_text=c["predicted_text"],
                            confidence=c["confidence"], column=c.get("column"), entry=c.get("entry"),
                            expansion_index=c.get("expansion_index"), draw_index=c.get("draw_index"), result=r))
    cell_of = {c["id"]: c for c in cells}
    if len(cell_of) != len(cells):
        raise SystemExit("duplicate cell ids")

    # predictions 2 item 7, stage B: drawn before any defect is applied (the defects come from this inspection)
    ordered = sorted(results, key=inspection_order_key)
    keys_seen = [inspection_order_key(r) for r in ordered]
    if len(set(keys_seen)) != len(keys_seen):
        notes.append("inspection order: two cells share an order key (the cells file's order breaks the tie)")
    hits_ordered = [r["id"] for r in ordered if r["result"]["status"] == "hit"]
    misses85 = [r["id"] for r in ordered if r["result"]["status"] == "miss" and r["confidence"] >= 0.85 - 1e-12]
    k = len(misses85)
    drawn = inspection_draw(hits_ordered, k, doc["frozen_commit"])

    cell_ids = [c["id"] for c in cells]
    row_cells = {}
    for c in cells:
        row_cells.setdefault(c["row"], []).append(c["id"])
    defects = load_defects(a.defects, set(cell_ids), row_cells) if a.defects else {}
    if a.defects:
        print(f"defects: {a.defects} ({sum(len(v) for v in defects.values())} defect(s) on {len(defects)} cell(s))")
    for n in notes:
        print("note:", n)
    bands = doc["confidence_bands"]
    stage_a = stage_a_scored(a.stage_a_json) if a.stage_a_json else None
    before_defects = tally_b(results, bands, stage_a) if defects else None
    apply_defects(results, defects)

    print()
    print("PER-CELL RESULTS (stage B)")
    print(f"{'cell':40} {'set':6} {'quantity':40} {'pred':12} {'conf':5} {'status':7} observed / reason")
    last = None
    pos = {key: i for i, key in enumerate(keys)}
    for n, r in sorted(enumerate(results), key=lambda x: (pos[x[1]["draw"]],
                                                          0 if x[1]["setting"] == "narrow" else 1, x[0])):
        res = r["result"]
        if (r["draw"], r["setting"]) != last:
            print(f"-- {r['draw_name']} {r['setting']} ({doc['draws'][r['draw']]['draw_id']})")
            last = (r["draw"], r["setting"])
        where = "/".join(x for x in (r.get("margin"), r.get("bracket")) if x)
        q = f"{r['quantity'][:30]}{(' ' + where) if where else ''}"[:40]
        obs = res.get("observed")
        if res.get("speedup") == "S1":
            txt = "S1: run 1's M1 draws run wide only (this narrow setting was not run)"
        else:
            txt = (f"{obs if isinstance(obs, str) else repr(obs)}"
                   + (f" ({res['observed_reason']})" if res.get("observed_reason") else "")
                   + (f" [{res['observed_source']}]" if res.get("observed_source") else "")
                   if res["status"] in ("hit", "miss") else res.get("reason", ""))
        print(f"{r['id']:40} {str(r['setting'] or '-'):6} {q:40} {r['predicted_text'][:12]:12} "
              f"{r['confidence']:<5} {res['status']:7} {txt}")
        for fl in res.get("flags") or []:
            print(f"{'':40} flag: {fl}")
        if res.get("void_category") == DEFECT_CATEGORY:
            u = res["underlying"]
            print(f"{'':40} before the defect: {u['status']} "
                  f"{repr(u.get('observed')) if u['status'] in ('hit', 'miss') else u.get('reason', '')}")
        rec_ = ctxs[r["draw"]].rec
        if r["kind"] == "class" and r["reading"] == "primary" and rec_ is not None \
                and res["status"] in ("hit", "miss") and r["row"].startswith("PB"):
            st_ = get(rec_, ["settings", r["setting"]])
            ppc = get(st_, ["readings", "parsimony_pairs", "cls", r["margin"]])
            if isinstance(st_, dict) and not setting_forced(st_)[0] and ppc != res.get("observed"):
                print(f"{'':40} flag: pp-c's class here is {None if ppc is MISSING else ppc!r}: 'primary = pp-c' by "
                      "construction (nothing forced) does not hold (checklist item 12)")

    counts = tally_b(results, bands, stage_a)
    print()
    print("COUNTS (hits / scored cells)" + (" - after the defects found (listed apart below)" if defects else ""))
    print_tally_b(counts)
    print()
    print("CELL COUNTS BY DRAW AND SETTING (scored = hit or miss; void by reason; S1 = void by S1)")
    per = {}
    for r in results:
        kx = f"{r['draw_name']} {r['setting']}"
        o = per.setdefault(kx, dict(cells=0, scored=0, hit=0, void=0, void_S1=0, p0_6=0))
        o["cells"] += 1
        o["p0_6"] += r["row"] == "P0-6"
        st_ = r["result"]["status"]
        if st_ in ("hit", "miss"):
            o["scored"] += 1
            o["hit"] += st_ == "hit"
        elif r["result"].get("speedup") == "S1":
            o["void_S1"] += 1
        else:
            o["void"] += 1
    for kx, o in per.items():
        print(f"  {kx:22} {o}")
    print()
    print("VOID CELLS, BY REASON")
    groups = {}
    for r in results:
        if r["result"]["status"] == "void":
            g = r["result"].get("void_category", "other")
            if r["result"].get("speedup") == "S1":
                g = "speed-up in the freeze record (S1: narrow M1 settings not run)"
            groups.setdefault(g, []).append(r["id"])
    order = ["speed-up in the freeze record (S1: narrow M1 settings not run)", "stage not run",
             "voided after the freeze", DEFECT_CATEGORY]
    for g in sorted(groups, key=lambda g: (order.index(g) if g in order else -1, g)):
        ids = groups[g]
        show = ids if len(ids) <= 40 or a.checklist_all else ids[:20] + [f"... ({len(ids) - 20} more; all in "
                                                                          "--json-out)"]
        print(f"  {g} ({len(ids)}): {', '.join(show)}")
    if not groups:
        print("  none")
    print(f"  P0-6 on the six narrow M1 settings: void by S1, number not set ({doc['p0_6']['void_S1']['note']})")
    if defects:
        print()
        print("DEFECTS FOUND (predictions 2 item 7: 'A defect found voids the cells it affects and is reported'; "
              "listed apart)")
        for r in results:
            if r["result"].get("void_category") != DEFECT_CATEGORY:
                continue
            u = r["result"]["underlying"]
            print(f"  {r['id']} (conf {r['confidence']}; before: {u['status']}"
                  f"{' ' + repr(u.get('observed')) if u['status'] in ('hit', 'miss') else ''})")
            for dd in r["result"]["defects"]:
                print(f"     item {dd['item']} ({CHECK_SHORT[dd['item']]}): {dd['note']}")
        print("  counts before the defects:")
        print_tally_b(before_defects, indent="     ")

    print()
    print("P0-6 (set by the run; predictions 5)")
    for f in p6facts:
        print(f"  {jdump(f)}")
    print()
    print(f"INSPECTION SET (predictions 2 item 7; drawn before the defects): seed {inspection_seed(doc['frozen_commit'])}"
          f" (int('{doc['frozen_commit'][:8]}', 16)); k = stage B's misses at confidence >= 0.85 = {k}; stage B's "
          f"scored hits {len(hits_ordered)}")
    print(f"  misses at >= 0.85 ({k}): {', '.join(misses85) or 'none'}")
    print(f"  hits drawn ({len(drawn)}): {', '.join(drawn) or 'none'}")

    print()
    print("STOP RULE FACTS (design 8.1: an interior label at hi on k10022 clean, k12006 or k12000 stops the queue; "
          "printed only)")
    print(f"  {jdump(stop_rule_facts(ctxs))}")
    print()
    print("AGGREGATES WITH STAGE B IN SCOPE (none scored at stage B: PG-2 to PG-7 go with stage C; stage-B part only)")
    aggs = stage_b_aggregates(doc, ctxs, results)
    for key, v in aggs["per_draw"].items():
        print(f"  {key}: {jdump(v)}")
    print(f"  PG-3a (k10022 clean, k12006): {jdump(aggs['PG-3a'])}")
    print(f"  PG-3b (k12000): {jdump(aggs['PG-3b'])}")
    print()
    print("BY CONSTRUCTION (section 5; not scored)")
    bc = stage_b_by_construction(doc, ctxs)
    for key, v in bc.items():
        print(f"  {key}: {jdump(v)}")

    blocks_all, checklist_all = {}, {}
    want = set(misses85) | set(drawn)
    if a.checklist_all:
        want = {r["id"] for r in results if r["result"]["status"] in ("hit", "miss")}
    for key, ctx in ctxs.items():
        if ctx.rec is None:
            continue
        for s in ctx.rec.get("settings") or {}:
            if s in doc["draws"][key]["settings_run"]:
                blocks_all[f"{key}:{s}"] = setting_blocks(ctx, s)
    for r in results:
        if r["id"] not in want:
            continue
        c, ctx = cell_of[r["id"]], ctxs[r["draw"]]
        bk = f"{r['draw']}:{r['setting']}"
        if ctx.rec is None or bk not in blocks_all:
            continue
        checklist_all[r["id"]] = cell_checklist_any(c, base_result(r["result"]), ctx, blocks_all[bk])
    if not a.no_checklist and checklist_all:
        print()
        print("DEFECT CHECKLIST FACTS (section 3) for the inspection set" + (" (every scored cell: --checklist-all)"
                                                                            if a.checklist_all else "")
              + "; a person answers yes or no per item and cell; nothing is judged here. 'see block <setting>:<name>' "
                "refers to the block of the cell's own draw")
        texts = {x["item"]: x["frozen_text"] for x in doc["checklist"]}
        for r in results:
            if r["id"] not in checklist_all:
                continue
            print(f"-- {r['id']} ({r['draw_name']} {r['setting']}, {r['quantity']}, {r.get('margin') or ''} "
                  f"{r.get('bracket') or ''}; {r['result']['status']})")
            for it in range(1, 16):
                print(f"   [{it:2}] {CHECK_SHORT[it]}: {jdump(checklist_all[r['id']][it])}")
        print()
        print("SHARED FACT BLOCKS (per draw and setting)")
        print("== tau_table")
        for ln in doc["tau_table"]["design_rows"]:
            print(f"   {ln}")
        used = {f"{r['draw']}:{r['setting']}" for r in results if r["id"] in checklist_all}
        for bk, blk in blocks_all.items():
            if bk not in used:
                continue
            dk, sk = bk.split(":", 1)
            for name, v in blk.items():
                print(f"== {dk} {sk}:{name}")
                print(f"   {jdump(v)}")
        print()
        print("CHECKLIST ITEMS (frozen text)")
        for it in range(1, 16):
            print(f"  {texts[it]}")

    if a.json_out:
        out = dict(stage="B", format_test=a.format_test_as == "B", cells_file=a.cells,
                   records=[r["_source"] for r in records], results=results, p0_6=p6facts,
                   inspection=dict(seed=inspection_seed(doc["frozen_commit"]), k=k, misses_ge_085=misses85,
                                   hits_in_order=hits_ordered, drawn=drawn),
                   aggregates=aggs, by_construction=bc, stop_rule=stop_rule_facts(ctxs), checklist=checklist_all,
                   blocks=blocks_all, counts=counts, counts_before_defects=before_defects, defects=defects,
                   stage_not_run=a.stage_not_run, draws_not_run=not_run, notes=notes)
        with open(a.json_out, "w", encoding="utf-8", newline="\n") as fh:
            json.dump(out, fh, indent=1, ensure_ascii=False, default=_default)
        print(f"\nwrote {a.json_out}")
    return 0


# ================================================================================================== stage C
AGG_IDS = ["PG-2", "PG-3a", "PG-3b", "PG-4", "PG-5", "PG-6", "PG-7"]


def check_record_c(rec, d, notes):
    """Stage C's own record facts (printed; none stops the run): wide only (section 8), the --stage1-also label of
    the launch rule, S8 (addendum 1), and the draw's task and bundle hashes (design 8.1: the k13xxx r1 is compared
    with AV-min's outside this script)."""
    have = sorted((rec.get("settings") or {}).keys())
    extra = [s for s in have if s not in d["settings_run"]]
    if extra:
        notes.append(f"{d['name']}: the record holds setting(s) {extra}; stage C is wide only (section 8), so they are "
                     "not scored and nothing downstream sees them")
    missing = [s for s in d["settings_run"] if s not in have]
    if missing:
        notes.append(f"{d['name']}: setting(s) {missing} absent from the record; their cells are void (not computed)")
    sa = get(rec, ["sub_minimum", "stage1_also"])
    if sa != d["stage1_also_expected"]:
        notes.append(f"{d['name']}: sub_minimum.stage1_also is {None if sa is MISSING else sa!r}; the launch rule names "
                     f"{d['stage1_also_expected']!r} (checklist item 12)")
    s8 = get(rec, ["reading_refit_limits", "S8_in_force"])
    if s8 is not True:
        notes.append(f"{d['name']}: reading_refit_limits.S8_in_force is {None if s8 is MISSING else s8!r} (addendum 1: "
                     "stage C runs with --generator-policy-refits 1)")
    bsha = get(rec, ["draw", "bundle_sha256"])
    return dict(settings=have, stage1_also=None if sa is MISSING else sa,
                stage1_also_source=get(rec, ["sub_minimum", "stage1_also_source"]), label=rec.get("label"),
                S8_in_force=None if s8 is MISSING else s8, task_sha256=get(rec, ["draw", "task_sha256"]),
                bundle_dir=get(rec, ["draw", "bundle_dir"]),
                bundle_sha256=bsha if isinstance(bsha, dict) else None)


def parse_verify_objects(paths):
    """Every JSON object with 'cert' and 'ok' in the saved stdout of --verify processes (as pg1 reads them)."""
    out = []
    for p in paths or []:
        with open(p, encoding="utf-8") as fh:
            txt = fh.read()
        dec, i = json.JSONDecoder(), 0
        while i < len(txt):
            while i < len(txt) and txt[i] not in "{[":
                i += 1
            if i >= len(txt):
                break
            try:
                obj, j = dec.raw_decode(txt, i)
            except ValueError:
                i += 1
                continue
            i = j
            objs = obj if isinstance(obj, list) else [obj]
            for o in objs:
                if isinstance(o, dict) and "cert" in o and "ok" in o:
                    out.append(dict(cert=norm_path(o["cert"]), ok=o["ok"] is True, error=o.get("error"),
                                    file=os.path.basename(p)))
    return out


def certificate_check(ctxs, verify_json):
    """Design 8.1: 'any certificate that fails --verify stops the queue.' Per stage-C record: its own end-of-run
    'verify' list (failures, and certificates a setting lists that the list does not cover), the setting's 'void'
    lists; with --verify-json, the separate-process rerun (checklist item 1) matched to every stage-C certificate.
    Facts only: it judges nothing and stops nothing."""
    per, all_certs, failures = {}, {}, []
    for key, ctx in ctxs.items():
        if ctx.rec is None:
            per[key] = dict(note=ctx.not_run_reason)
            continue
        ver = ctx.rec.get("verify") or []
        vset = {norm_path(v.get("cert", "")) for v in ver}
        failed = [v.get("cert") for v in ver if v.get("ok") is not True]
        listed = [p for st in (ctx.rec.get("settings") or {}).values() for p in st.get("certificates") or []]
        unverified = [p for p in listed if norm_path(p) not in vset]
        voids = {s: st.get("void") for s, st in (ctx.rec.get("settings") or {}).items() if st.get("void")}
        per[key] = dict(n_in_run_verify=len(ver), failed_in_run=failed, listed_not_in_run_verify=unverified,
                        setting_void_lists=voids)
        failures += [(key, c) for c in failed]
        for c in list(vset) + [norm_path(p) for p in listed]:
            all_certs[c] = key
    sep = None
    if verify_json:
        res = parse_verify_objects(verify_json)
        by = {}
        for r in res:
            by.setdefault(r["cert"], []).append(r)
        sep = dict(files=[os.path.basename(p) for p in verify_json], n_results=len(res),
                   missing=sorted(c for c in all_certs if c not in by),
                   failed=sorted(c for c, v in by.items() if any(not x["ok"] for x in v)),
                   extra=sorted(c for c in by if c not in all_certs))
        failures += [("separate process", c) for c in sep["failed"]]
    return dict(per_draw=per, separate_process=sep, n_certificates=len(all_certs), failures=failures)


def load_scope_records(doc, a, ctxs, notes):
    """The records the aggregates read: stage A's and stage B's (read only; --stage-a-records, --stage-b-records),
    each found by draw id as its own stage's scorer finds it, with the settings its stage ran (stage B's M1 draws:
    wide only, S1); and stage C's own (the contexts already built). Returns one entry per draw of stages A-C."""
    out = []
    for stage, paths in (("A", a.stage_a_records), ("B", a.stage_b_records)):
        recs = []
        for p in paths or []:
            for q in sorted(glob.glob(p)) or [p]:
                recs += load_records([q])
        if not recs:
            raise SystemExit(f"error: the aggregates PG-2 to PG-7 need stage {stage}'s records "
                             f"(--stage-{stage.lower()}-records)")
        for key, d in doc["aggregate_scope"][stage].items():
            hits = [r for r in recs if get(r, ["draw", "id"]) == d["draw_id"]]
            if not hits:
                found = sorted({str(get(r, ["draw", "id"])) for r in recs})
                raise SystemExit(f"error: no stage-{stage} record of {d['draw_id']} in {len(recs)} record(s); draw ids "
                                 f"found: {found}")
            if len(hits) > 1:
                notes.append(f"aggregates: {len(hits)} stage-{stage} records of {d['draw_id']}; the last one is used")
            rec = hits[-1]
            bad = check_record(rec)
            if bad:
                raise SystemExit(f"error: the stage-{stage} record of {d['draw_id']} ({rec['_source']}) fails its "
                                 "checks: " + "; ".join(bad))
            rec = dict(rec, settings={s: v for s, v in (rec.get("settings") or {}).items() if s in d["settings_run"]})
            out.append(dict(stage=stage, key=key, name=d["name"], rec=rec, not_run=None))
    for key, ctx in ctxs.items():
        out.append(dict(stage="C", key=key, name=doc["draws"][key]["name"], rec=ctx.rec,
                        not_run=ctx.not_run_reason if ctx.rec is None else None))
    return out


def _in_scope(spec, entries):
    want = {tuple(x) for x in spec["scope"]}
    return [e for e in entries if (e["stage"], e["key"]) in want]


def main_labels(entries, bracket=None):
    """Every main label the records hold (the flat map settings.<s>.labels, keys main/<margin>:<bracket>; final
    labels, after step 10), with its reason and main's class there (gate_ok: NI at hi, NI or NI(tol) at lo)."""
    out = []
    for e in entries:
        if e["rec"] is None:
            continue
        for s, st in (e["rec"].get("settings") or {}).items():
            for k_, v in (st.get("labels") or {}).items():
                if not k_.startswith("main/") or v is None:
                    continue
                mb = k_.split("/", 1)[1]
                m, b = mb.split(":", 1)
                if bracket and b != bracket:
                    continue
                why = get(st, ["threshold", "readings", "main", "labels", mb, "reason"])
                cls = get(st, ["readings", "main", "cls", m])
                gate = cls == NI if b == "hi" else cls in (NI, NIT)
                out.append(dict(stage=e["stage"], draw=e["name"], setting=s, margin=m, bracket=b, label=v,
                                reason=None if why is MISSING else why, main_class=None if cls is MISSING else cls,
                                gate_ok=gate))
    return out


def _lab_txt(x):
    return (f"{x['stage']} {x['draw']} {x['setting']} main/{x['margin']}:{x['bracket']} = {x['label']}"
            + (f" ({x['reason']})" if x.get("reason") else ""))


def _agg_void(reason, cat, facts):
    return dict(status="void", reason=reason, void_category=cat, facts=facts)


def hi_interior_worlds(ctx_like_rec, s, margins, verify_ok, cert_cache):
    """Worlds the record shows as interior at hi in any labelled reading's threshold step (families' interior_world
    at hi; flip_rows and flip entries at hi with interior true), one entry per world (hid, start), with its counted
    faults (the 'sides' entries judged 'counted': the faults its answer names), KL, the margins it lies within, and
    whether a certificate of it failed --verify."""
    st = ctx_like_rec["settings"][s]
    seen = {}
    for rd, t in (get(st, ["threshold", "readings"]) or {}).items():
        for fam, f in (t.get("families") or {}).items():
            cands = []
            iw = get(f, ["interior_world", "hi"])
            if isinstance(iw, dict):
                cands.append(("interior_world", iw, None))
            for key in ("flip_rows", "flip"):
                for e in as_list(get(f, [key, "hi"])):
                    if e.get("interior") is True:
                        cands.append((key, e.get("row"), e))
            for where, w, e in cands:
                if not isinstance(w, dict):
                    continue
                k_ = (w.get("hid"), w.get("start"))
                o = seen.get(k_)
                if o is None:
                    sides = [x for x in (w.get("sides") or []) if isinstance(x, (list, tuple)) and len(x) == 2]
                    kl = num(w.get("kl"))
                    o = dict(H=w.get("H"), hid=w.get("hid"), start=w.get("start"), kl=w.get("kl"),
                             member=w.get("member"), source=w.get("source"),
                             counted_faults=[x[0] for x in sides if x[1] == "counted"],
                             sides=sides, within={m: (kl is not None and kl <= mu) for m, mu in margins.items()},
                             consistent=[], seen_in=[])
                    o["answers_no_fault"] = not o["counted_faults"]
                    seen[k_] = o
                o["seen_in"].append(f"{rd}/{fam}/{where}")
                if e is not None and "consistent" in e:
                    o["consistent"].append(e.get("consistent"))
    for o in seen.values():
        failed = []
        for p in st.get("certificates") or []:
            c = load_cert(p, cert_cache)
            if ("_error" not in c and get(c, ["search", "hypothesis_id"]) == o["hid"]
                    and get(c, ["search", "start"]) == o["start"] and verify_ok.get(norm_path(p)) is False):
                failed.append(os.path.basename(p))
        o["certificate_failed"] = failed
    return list(seen.values())


def stage_c_aggregates(doc, entries):
    """PG-2 to PG-7 over stages A-C, scored with stage C (predictions 2 item 9; the readings settled in
    SCORING-NOTES-stageC.md section 3). Returns {id: result with facts}."""
    margins = doc["margins"]["labeller_thresholds"]
    ln10 = margins["ln10"]
    specs = {x["id"]: x for x in doc["aggregates"]}
    out = {}
    cert_cache = {}

    if all(e["rec"] is None for e in entries if e["stage"] == "C"):
        # no stage-C draw ran: stage C did not run (as --stage-not-run)
        return {pid: _agg_void("stage not run (no stage-C draw ran)", "stage not run", {}) for pid in AGG_IDS}
    for pid in AGG_IDS:
        spec = specs[pid]
        # the draws of the scope that ran; a draw declared not run (the queue stopped, --draws-not-run) is set apart
        # and handled after the evaluation (SCORING-NOTES-stageC.md 3.1)
        nr = [f"{e['stage']} {e['name']}" for e in _in_scope(spec, entries) if e["rec"] is None]
        sc = [e for e in _in_scope(spec, entries) if e["rec"] is not None]
        if pid == "PG-2":
            certs, listed = {}, {}
            for e in sc:
                for v in e["rec"].get("verify") or []:
                    certs.setdefault(norm_path(v.get("cert", "")), []).append(
                        dict(ok=v.get("ok"), where=f"{e['stage']} {e['name']}"))
                for s, st in (e["rec"].get("settings") or {}).items():
                    for p in st.get("certificates") or []:
                        listed.setdefault(norm_path(p), f"{e['stage']} {e['name']} {s}")
            failed = sorted(c for c, v in certs.items() if any(x["ok"] is not True for x in v))
            unver = sorted(c for c in listed if c not in certs)
            per_stage = {st_: sum(1 for c, v in certs.items() if v[0]["where"].startswith(st_ + " "))
                         for st_ in ("A", "B", "C")}
            facts = dict(n_certificates=len(certs), per_stage=per_stage, failed=failed,
                         listed_but_not_in_the_run_verify=unver)
            if failed:
                out[pid] = dict(status="miss", facts=facts, observed=f"{len(failed)} of {len(certs)} fail")
            elif unver:
                out[pid] = _agg_void(f"{len(unver)} certificate(s) listed by a setting have no end-of-run --verify "
                                     "result (not computed)", "not computed", facts)
            elif not certs:
                out[pid] = _agg_void("no new certificate was written (a vacuous truth is not a hit)",
                                     "scope holds nothing to check", facts)
            else:
                out[pid] = dict(status="hit", facts=facts, observed=f"{len(certs)} of {len(certs)} pass")
        elif pid == "PG-3a":
            labs = main_labels(sc, "hi")
            inter = [_lab_txt(x) for x in labs if x["label"] == "interior"]
            voids = [_lab_txt(x) for x in labs if x["label"] == "void"]
            facts = dict(main_labels_at_hi=[_lab_txt(x) for x in labs], interior=inter, void=voids,
                         outside_gate=[_lab_txt(x) for x in labs if not x["gate_ok"]])
            if inter:
                out[pid] = dict(status="miss", facts=facts, observed=f"interior at hi: {inter}")
            elif voids:
                out[pid] = _agg_void(f"no interior label, but {len(voids)} main label(s) at hi read 'void' (a "
                                     "certificate failed) and could be interior", "certificate failed", facts)
            elif not labs:
                out[pid] = _agg_void("no main label at hi exists on the draws it names (a vacuous truth is not a hit)",
                                     "scope holds nothing to check", facts)
            else:
                out[pid] = dict(status="hit", facts=facts, observed=f"{len(labs)} main label(s) at hi, none interior")
        elif pid == "PG-3b":
            worlds, qual, nofault = [], [], []
            for e in sc:
                vok = {norm_path(v.get("cert", "")): v.get("ok") for v in e["rec"].get("verify") or []}
                for s in (e["rec"].get("settings") or {}):
                    for w in hi_interior_worlds(e["rec"], s, margins, vok, cert_cache):
                        w = dict(w, stage=e["stage"], draw=e["name"], setting=s)
                        worlds.append(w)
                        ok_kl = num(w["kl"]) is not None and num(w["kl"]) <= ln10
                        if (w["counted_faults"] and ok_kl and w["member"] is not False
                                and False not in w["consistent"]):
                            qual.append(w)
                        if w["answers_no_fault"]:
                            nofault.append(w)
            labs = main_labels(sc, "hi")
            brief_w = lambda w: (f"{w['stage']} {w['draw']} {w['setting']} {w['H']} [{w['hid']}/{w['start']}] "  # noqa: E731
                                 f"kl={w['kl']!r} counted={w['counted_faults']} in {sorted(set(w['seen_in']))}"
                                 + (f" certificate failed {w['certificate_failed']}" if w['certificate_failed'] else ""))
            facts = dict(interior_at_hi_worlds=[brief_w(w) for w in worlds],
                         naming_a_counted_fault_within_ln10=[brief_w(w) for w in qual],
                         naming_a_counted_fault_beyond_ln10=[brief_w(w) for w in worlds if w["counted_faults"]
                                                             and w not in qual],
                         answering_no_fault_by_construction=[brief_w(w) for w in nofault],
                         main_labels_at_hi=[_lab_txt(x) for x in labs])
            if nofault:
                facts["flag"] = ("a world answering 'no fault' is recorded as interior at hi on a draw where the "
                                 "frozen file says it cannot be (by construction, N1): checklist item 4")
            certified_q = [w for w in qual if not w["certificate_failed"]]
            if certified_q:
                out[pid] = dict(status="miss", facts=facts,
                                observed=f"{len(certified_q)} world(s) naming a counted fault interior at hi within "
                                         "ln 10")
            elif qual:
                out[pid] = _agg_void("every world naming a counted fault interior at hi within ln 10 has a certificate "
                                     "that failed --verify", "certificate failed", facts)
            elif not labs:
                out[pid] = _agg_void("no main label at hi exists on the draws it names (a vacuous truth is not a hit)",
                                     "scope holds nothing to check", facts)
            else:
                out[pid] = dict(status="hit", facts=facts,
                                observed=f"no world naming a counted fault interior at hi within ln 10 "
                                         f"({len(worlds)} interior-at-hi world(s) recorded)")
        elif pid in ("PG-4", "PG-5", "PG-6"):
            labs = main_labels(sc, "hi" if pid == "PG-5" else None)
            want = {"PG-4": "undecided", "PG-5": "near_threshold", "PG-6": "gold_near_threshold"}[pid]
            found = [x for x in labs if x["label"] == want]
            voids = [x for x in labs if x["label"] == "void"]
            per_stage = {st_: sum(1 for x in labs if x["stage"] == st_) for st_ in ("A", "B", "C")}
            facts = dict(main_labels=len(labs), per_stage=per_stage, **{want: [_lab_txt(x) for x in found]},
                         void=[_lab_txt(x) for x in voids],
                         outside_gate=[_lab_txt(x) for x in labs if not x["gate_ok"]])
            if pid == "PG-4":
                by_reason = {}
                for x in found:
                    by_reason[str(x["reason"])] = by_reason.get(str(x["reason"]), 0) + 1
                facts["undecided_by_reason"] = by_reason
                facts["undecided_per_stage"] = {st_: sum(1 for x in found if x["stage"] == st_) for st_ in "ABC"}
            if not labs:
                out[pid] = _agg_void("no main label " + ("at hi " if pid == "PG-5" else "")
                                     + "exists in stages A-C (a vacuous truth is not a hit)",
                                     "scope holds nothing to check", facts)
            elif pid == "PG-4":
                u, v = len(found), len(voids)
                if u > 3:
                    out[pid] = dict(status="miss", facts=facts, observed=f"{u} undecided main labels (> 3)")
                elif u + v <= 3:
                    out[pid] = dict(status="hit", facts=facts,
                                    observed=f"{u} undecided main label(s) of {len(labs)}"
                                             + (f" ({v} void, which cannot change it)" if v else ""))
                else:
                    out[pid] = _agg_void(f"{u} undecided and {v} void main label(s): the void labels (a certificate "
                                         "failed) decide whether the count exceeds 3", "certificate failed", facts)
            elif found:
                out[pid] = dict(status="miss", facts=facts, observed=f"{len(found)} {want} main label(s)")
            elif voids:
                out[pid] = _agg_void(f"no {want} label, but {len(voids)} main label(s) read 'void' (a certificate "
                                     "failed) and could be one", "certificate failed", facts)
            else:
                out[pid] = dict(status="hit", facts=facts, observed=f"no {want} main label among {len(labs)}")
        elif pid == "PG-7":
            tgt = tuple(spec["target"])
            settings, changes, unknown, any_rows = [], [], [], False
            for e in sc:
                for s, st in (e["rec"].get("settings") or {}).items():
                    hyps = st.get("hypotheses") or []
                    ft_rows = [h for h in hyps if h.get("source") == "fill_twin"]
                    ft = st.get("fill_twin") if isinstance(st.get("fill_twin"), dict) else {}
                    info = dict(stage=e["stage"], draw=e["name"], setting=s, fill_twin_built=ft.get("built"),
                                fill_twin_added=ft.get("added"),
                                fill_twin_rows=[(h.get("hid"), h.get("start"), h.get("kl"), h.get("disjoint"))
                                                for h in ft_rows])
                    if not ft_rows:
                        if ft.get("added") is True:
                            # the rows were added but fall outside the record's row listing (it keeps the best
                            # rows): rows whose KL exceeds a margin cannot change a class that is not a misfit class
                            # there (NI, NI(tol) and absorbed rest on rows within the margin), so the change is
                            # still known there; elsewhere it is not computed
                            any_rows = True
                            kls = [num(ft.get("kl_plus")), num(ft.get("kl_minus"))]
                            rec_cls = get(st, ["readings", "main", "cls"])
                            rec_cls = rec_cls if isinstance(rec_cls, dict) else {}
                            known, un = [], []
                            for m, mu in margins.items():
                                c_ = rec_cls.get(m)
                                if (all(x is not None and x > mu for x in kls)
                                        and c_ in (NI, NIT, "absorbed")):
                                    known.append(m)
                                else:
                                    un.append(m)
                                    unknown.append((e["stage"], e["key"], s, m))
                            info.update(note=("fill_twin.added is true but no fill_twin row is listed (the listing "
                                              "keeps the best rows); with kl_plus and kl_minus above the margin and "
                                              "a class that is not a misfit class, the rows cannot change it"),
                                        fill_twin_kls=kls, recorded_main=rec_cls, unchanged_margins=known,
                                        not_computed_margins=un)
                        settings.append(info)
                        continue
                    any_rows = True
                    with_all, li = recompute_classes(st, margins)
                    without, _ = recompute_classes(st, margins, drop_source="fill_twin")
                    rec_cls = get(st, ["readings", "main", "cls"])
                    rec_cls = rec_cls if isinstance(rec_cls, dict) else {}
                    ch, un = [], []
                    for m in margins:
                        if rec_cls.get(m) != with_all.get(m):
                            un.append(m)
                            unknown.append((e["stage"], e["key"], s, m))
                        elif with_all.get(m) != without.get(m):
                            ch.append(m)
                            changes.append((e["stage"], e["key"], s, m))
                    info.update(recorded_main=rec_cls, recomputed_all_rows=with_all,
                                recomputed_without_fill_twin_rows=without, changed_margins=ch,
                                not_reproduced_margins=un, n_listed=li["n_listed"])
                    settings.append(info)
            outside = [c for c in changes if c != tgt]
            facts = dict(target=list(tgt), changes=[list(c) for c in changes], not_computed=[list(c) for c in unknown],
                         settings_with_a_fill_twin_record=[x for x in settings
                                                           if x["fill_twin_rows"] or x.get("fill_twin_built")],
                         note=spec.get("fill_twin_not_on_stage_c"))
            if not any_rows:
                out[pid] = _agg_void("no fill-twin row was built in stages A-C (a vacuous truth is not a hit)",
                                     "scope holds nothing to check", facts)
            elif outside:
                out[pid] = dict(status="miss", facts=facts,
                                observed=f"fill-twin rows change a main class at {[list(c) for c in outside]}")
            elif tgt not in changes and tgt not in unknown:
                out[pid] = dict(status="miss", facts=facts,
                                observed="the fill-twin rows change no main class at k10002 M1@2 wide power 0.10"
                                         + ("" if changes else " (nor anywhere else)"))
            elif unknown:
                out[pid] = _agg_void(f"the recomputation does not reproduce the recorded main class at "
                                     f"{[list(c) for c in unknown]} (not computed there)", "not computed", facts)
            else:
                out[pid] = dict(status="hit", facts=facts,
                                observed="the fill-twin rows change a main class only at k10002 M1@2 wide power 0.10")
        if nr:
            # predictions 2 item 9: "An aggregate is void when a stage in its scope did not run." A stage stopped
            # part way (the queue stopped; design 8.1) is read so: the aggregate is void unless the draws that ran
            # already decide it as a miss, which no missing draw can undo (a failing certificate that stops the queue
            # must not be hidden by the stop it caused)
            res = out[pid]
            if res["status"] == "miss":
                res.setdefault("facts", {})["not_run"] = nr
                res["flags"] = [f"decided by the draws that ran: {', '.join(nr)} did not run, and no further draw can "
                                "undo a miss"]
            else:
                out[pid] = _agg_void(f"stage not run: {', '.join(nr)} in the scope did not run, and the draws that ran "
                                     f"do not decide it (they give {res['status']}{': ' + res['reason'] if res.get('reason') else ''})"
                                     " (predictions 2 item 9: 'An aggregate is void when a stage in its scope did not "
                                     "run.')", "stage not run", dict(not_run=nr, from_the_draws_that_ran=res))
    return out


def aggregate_checklist(pid, res):
    """Checklist facts for an aggregate cell (section 3): the aggregate's own evidence, item by item where it bears."""
    f = res.get("facts") or {}
    see = "see the aggregate's facts (AGGREGATES section)"
    items = {i: see for i in range(1, 16)}
    if pid == "PG-2":
        items[1] = dict(failed=f.get("failed"), listed_but_not_in_the_run_verify=f.get("listed_but_not_in_the_run_verify"),
                        n=f.get("n_certificates"), note="rerun each certificate with --verify in a separate process")
    if pid == "PG-3b":
        items[2] = f.get("naming_a_counted_fault_within_ln10")
        items[4] = dict(worlds=f.get("interior_at_hi_worlds"), note="recompute each world's flip closure at hi by hand")
    if pid in ("PG-3a", "PG-4", "PG-5", "PG-6"):
        items[10] = {k: v for k, v in f.items() if k != "main_labels_at_hi"}
        items[9] = f.get("undecided_by_reason") if pid == "PG-4" else see
    if pid == "PG-7":
        items[6] = f.get("settings_with_a_fill_twin_record")
    return items


def stage_scored(path, stage):
    """(confidence, hit) for every scored cell of an earlier stage's scorer --json-out file (after its defects)."""
    if stage == "A":
        return stage_a_scored(path)
    with open(path, encoding="utf-8") as fh:
        d = json.load(fh)
    if d.get("format_test") or d.get("stage") != "B":
        raise SystemExit(f"--stage-b-json {path}: not stage B's score (stage {d.get('stage')!r}, format test "
                         f"{d.get('format_test')!r})")
    return [(r["confidence"], r["result"]["status"] == "hit") for r in d.get("results") or []
            if r["result"]["status"] in ("hit", "miss")]


def tally_c(results, bands, stage_a=None, stage_b=None):
    """Predictions 2 item 6 with stage C: hits over scored cells per confidence band, per stage and in total; the
    Brier score over all scored cells and over stage A alone (and stage C's own, labelled so)."""
    sc = [(r["confidence"], r["result"]["status"] == "hit", r["row"].startswith("PG")) for r in results
          if r["result"]["status"] in ("hit", "miss")]

    def hb(lst):
        return [sum(1 for x in lst if x[1]), len(lst)]

    def brier(lst):
        return sum((x[0] - (1.0 if x[1] else 0.0)) ** 2 for x in lst) / len(lst) if lst else None

    out = dict(stage_C=hb(sc), stage_C_cells_rows_defaults_p06=hb([x for x in sc if not x[2]]),
               stage_C_aggregates=hb([x for x in sc if x[2]]), brier_stage_C=brier(sc), cells=len(results),
               void=sum(r["result"]["status"] == "void" for r in results),
               pending=sum(r["result"]["status"] == "pending" for r in results),
               by_band_stage_C={b["name"]: hb([x for x in sc if conf_band(x[0], bands) == b["name"]]) for b in bands})
    if stage_a is not None and stage_b is not None:
        allc = [(c, h) for c, h in stage_a] + [(c, h) for c, h in stage_b] + [(x[0], x[1]) for x in sc]
        out.update(stage_A=hb(stage_a), stage_B=hb(stage_b), brier_stage_A=brier(stage_a),
                   brier_stage_B=brier(stage_b), total=hb(allc), brier_all=brier(allc),
                   by_band_total={b["name"]: hb([x for x in allc if conf_band(x[0], bands) == b["name"]])
                                  for b in bands})
    return out


def print_tally_c(t, indent="  "):
    for name, (h, n) in t["by_band_stage_C"].items():
        tot = t.get("by_band_total", {}).get(name)
        print(f"{indent}confidence {name:10}: {h} / {n} (stage C)" + (f";  {tot[0]} / {tot[1]} (stages A-C)"
                                                                      if tot else ""))
    r, g = t["stage_C_cells_rows_defaults_p06"], t["stage_C_aggregates"]
    print(f"{indent}stage C            : {t['stage_C'][0]} / {t['stage_C'][1]}  (rows, defaults and P0-6 {r[0]} / "
          f"{r[1]}; aggregates PG-2 to PG-7 {g[0]} / {g[1]}; cells: {t['cells']}; void {t['void']}; pending "
          f"{t['pending']})")
    if "total" in t:
        print(f"{indent}stage A            : {t['stage_A'][0]} / {t['stage_A'][1]}  (from --stage-a-json)")
        print(f"{indent}stage B            : {t['stage_B'][0]} / {t['stage_B'][1]}  (from --stage-b-json)")
        print(f"{indent}total (A to C)     : {t['total'][0]} / {t['total'][1]}")
    bc = t["brier_stage_C"]
    line = f"{indent}BRIER (mean of (confidence - hit)^2): stage C {bc if bc is None else round(bc, 4)}"
    if "total" in t:
        ba, bs, bb = t["brier_all"], t["brier_stage_A"], t["brier_stage_B"]
        line += (f"; all scored cells (stages A-C) {ba if ba is None else round(ba, 4)}; stage A "
                 f"{bs if bs is None else round(bs, 4)}; stage B {bb if bb is None else round(bb, 4)}")
    else:
        line += " (stages A and B and the total: give --stage-a-json and --stage-b-json)"
    print(line)


def stage_c_by_construction(doc, ctxs):
    """Section 5's 'by construction' rows that bear on stage C: printed, never scored."""
    out = {}
    margins = doc["margins"]["labeller_thresholds"]
    for key, ctx in ctxs.items():
        if ctx.rec is None:
            continue
        d = doc["draws"][key]
        base = by_construction(ctx)
        vok = {norm_path(v.get("cert", "")): v.get("ok") for v in ctx.rec.get("verify") or []}
        for s, st in (ctx.rec.get("settings") or {}).items():
            rd = st.get("readings") or {}
            cls = {k: get(rd, [k, "cls"]) for k in rd}
            forced, ff = setting_forced(st)
            extra = dict(forced=forced, forced_facts=ff,
                         unforced_eq_main=(None if forced else cls.get("unforced") == cls.get("main")),
                         primary_eq_ppc=(None if forced else cls.get("primary") == cls.get("parsimony_pairs")),
                         kl_o_main=get(rd, ["main", "kl_overlapping"]),
                         kl_o_is_0_where_w_star_documented=num(get(rd, ["main", "kl_overlapping"])) == 0.0,
                         w_star_in_WD=st.get("w_star_in_WD"), gold_star=st.get("gold_star"))
            if d.get("gold_none"):
                extra["po_is_Ab_on_documented_gold_none"] = cls.get("parsimony_order")
            if d.get("single_fault_gold"):
                extra["pp_c_and_pp_f_best_disjoint_counted_faults"] = {
                    k: [x[0] for x in (get(rd, [k, "best_disjoint", "sides"]) or [])
                        if isinstance(x, (list, tuple)) and len(x) == 2 and x[1] == "counted"]
                    if isinstance(get(rd, [k, "best_disjoint"]), dict) else None
                    for k in ("parsimony_pairs", "parsimony_pairs_fitted")}
            if d.get("gold_near_minimum"):
                ws = hi_interior_worlds(ctx.rec, s, margins, vok, ctx.cert_cache)
                extra["no_fault_worlds_interior_at_hi"] = [f"{w['H']} [{w['hid']}/{w['start']}] kl={w['kl']!r}"
                                                           for w in ws if w["answers_no_fault"]]
            base.setdefault(s, {})["stage_C"] = extra
        out[key] = base
    return out


AVMIN_READS = {"threshold_tie": "the tie is confirmed at the truth",
               "near_threshold": "at the truth the data separate the two sides (AV-min's tie came with one record's "
                                 "noise; bounded)",
               "gold_near_threshold": "the overlap needs the gold's own fault moved; the data were not tested",
               "interior": "the second answer reaches one tau from the minimum (AV-min's twins look only within 10 % "
                           "of m_min)",
               "undecided": "no reading given in design 8.2"}


def avmin_reading(doc, ctxs):
    """Design 8.2, how a stage-C result reads against AV-min's twin tie: main's class and hi label per margin, with
    the design's sentence. Printed only."""
    out = {}
    for key, ctx in ctxs.items():
        if ctx.rec is None:
            out[key] = ctx.not_run_reason
            continue
        st = get(ctx.rec, ["settings", "wide"])
        if not isinstance(st, dict):
            out[key] = "no wide setting"
            continue
        row = {}
        for m in MARGIN_ORDER:
            c = get(st, ["readings", "main", "cls", m])
            lab = get(st, ["labels", f"main/{m}:hi"])
            if c == "absorbed":
                txt = ("absorbed: no second answer was found within the search, so AV-min's tie is not confirmed at "
                       "the truth (bounded; not proof of a false rejection)")
            elif lab is not MISSING and lab is not None:
                txt = f"{lab}: {AVMIN_READS.get(lab, '')}"
            else:
                txt = f"class {None if c is MISSING else c}, no hi label"
            row[m] = txt
        out[key] = row
    return out


def main_stage_c(a, doc):
    notes = []
    if a.format_test_as not in (None, "C"):
        raise SystemExit("--format-test-as C is the only format test for stage C's cells file")
    if bool(a.stage_a_json) != bool(a.stage_b_json):
        raise SystemExit("give both --stage-a-json and --stage-b-json (or neither)")
    if not a.stage_not_run and not (a.stage_a_records and a.stage_b_records):
        raise SystemExit("error: the aggregates PG-2 to PG-7 need stage A's and stage B's records (--stage-a-records "
                         "and --stage-b-records)")
    records = []
    for p in a.records:
        for q in sorted(glob.glob(p)) or [p]:
            records += load_records([q])
    keys = list(doc["draws"])
    not_run = list(a.draws_not_run or [])
    unknown = [k for k in not_run if k not in doc["draws"]]
    if unknown:
        raise SystemExit(f"--draws-not-run: unknown key(s) {unknown}; the keys are {keys}")
    ctxs, missing, rec_facts = {}, [], {}
    for key in keys:
        d = doc["draws"][key]
        if a.stage_not_run or key in not_run:
            ctx = Ctx(doc, None, a, notes, draw_key=key)
            ctx.not_run_reason = ("stage not run (declared with --stage-not-run)" if a.stage_not_run else
                                  "stage not run (the draw was not run: declared with --draws-not-run)")
            ctxs[key] = ctx
            continue
        hits = [r for r in records if get(r, ["draw", "id"]) == d["draw_id"]]
        if not hits:
            missing.append(key)
            continue
        if len(hits) > 1:
            notes.append(f"{len(hits)} records of {d['draw_id']}; the last one ({hits[-1]['_source']}) is used")
        rec = hits[-1]
        bad = check_record(rec)
        if bad:
            raise SystemExit(f"error: the record of {d['draw_id']} ({rec['_source']}) fails its checks: "
                             + "; ".join(bad))
        rec_facts[key] = check_record_c(rec, d, notes)
        if [s for s in (rec.get("settings") or {}) if s not in d["settings_run"]]:
            rec = dict(rec, settings={s: v for s, v in rec["settings"].items() if s in d["settings_run"]})
        ctxs[key] = Ctx(doc, rec, a, notes, draw_key=key)
    if missing:
        found = sorted({str(get(r, ["draw", "id"])) for r in records})
        raise SystemExit(f"error: no record of {[doc['draws'][k]['draw_id'] for k in missing]} in {len(records)} "
                         f"record(s); draw ids found: {found or 'none'} (declare a draw the queue did not reach with "
                         f"--draws-not-run {' '.join(missing)}, or the whole stage with --stage-not-run)")
    known = {d["draw_id"] for d in doc["draws"].values()}
    for r in records:
        if get(r, ["draw", "id"]) not in known:
            notes.append(f"{r['_source']}: draw {get(r, ['draw', 'id'])} is not a stage-C draw; ignored")
    in_force = set(doc["freeze_record"]["speedups_in_force"])
    if a.format_test_as == "C":
        print("=" * 100)
        print("FORMAT TEST ONLY: synthetic records; every result below is meaningless as a score and is not reported "
              "as one.")
        print("=" * 100)
    if a.stage_not_run:
        print("STAGE NOT RUN (declared with --stage-not-run): every stage-C cell and every aggregate is void as "
              "'stage not run'")
    print(f"cells: {a.cells} (stage C; {len(doc['cells'])} transcribed cells, P0-6 set by the run, aggregates PG-2 to "
          f"PG-7; frozen {doc['frozen_commit'][:12]}, blob {doc['frozen_blob'][:12]}); speed-ups in the freeze "
          f"record: {sorted(in_force)}; after the freeze: {sorted(set(a.speedup_after_freeze or [])) or 'none'}")
    for key in keys:
        ctx = ctxs[key]
        if ctx.rec is None:
            print(f"draw {key:13} {doc['draws'][key]['draw_id']:26} {ctx.not_run_reason}")
        else:
            f = rec_facts[key]
            print(f"draw {key:13} {doc['draws'][key]['draw_id']:26} {ctx.rec['_source']}  settings {f['settings']}  "
                  f"stage1_also {f['stage1_also']!r}  S8 {f['S8_in_force']!r}")
    if any(c.rec is not None for c in ctxs.values()):
        print(f"record checks passed (every record): draw ids; sub_minimum.on true; the label contains {FREEZE_SHORT}")
        for lb in sorted({str(c.rec.get('label')) for c in ctxs.values() if c.rec is not None}):
            print(f"  label: {lb!r}")

    print()
    print("CERTIFICATE CHECK (design 8.1: 'any certificate that fails --verify stops the queue'; facts only)")
    cc = certificate_check(ctxs, a.verify_json)
    for key, v in cc["per_draw"].items():
        print(f"  {key}: {jdump(v)}")
    if cc["separate_process"] is not None:
        print(f"  separate-process --verify (checklist item 1): {jdump(cc['separate_process'])}")
    else:
        print("  separate-process --verify: not given (--verify-json)")
    print(f"  {'CERTIFICATE FAILURE: ' + jdump(cc['failures']) if cc['failures'] else 'no failing certificate'} "
          f"({cc['n_certificates']} stage-C certificate(s))")

    p6, p6facts = p0_6_cells(doc, ctxs, notes, stage="C")
    cells = list(doc["cells"]) + p6
    results = []
    for c in cells:
        r = eval_cell(c, ctxs[c["draw"]])
        results.append(dict(id=c["id"], row=c["row"], stage="C", draw=c["draw"], draw_name=c["draw_name"],
                            setting=c["setting"], kind=c["kind"], reading=c["reading"],
                            reading_b=c.get("reading_b"), margin=c["margin"], bracket=c["bracket"],
                            family=c["family"], quantity=c["quantity"], predicted_text=c["predicted_text"],
                            confidence=c["confidence"], column=c.get("column"), entry=c.get("entry"),
                            subentry=c.get("subentry"), expansion_index=c.get("expansion_index"),
                            draw_index=c.get("draw_index"), result=r))
    # the aggregates PG-2 to PG-7 (predictions 2 item 9; scored with stage C, item 7)
    if a.stage_not_run:
        agg = {pid: _agg_void("stage not run (stage C declared with --stage-not-run)", "stage not run", {})
               for pid in AGG_IDS}
        entries = []
    else:
        entries = load_scope_records(doc, a, ctxs, notes)
        agg = stage_c_aggregates(doc, entries)
        # PG-4 counts every main label of the records (notes 3.2); the count among the predicted main label cells is
        # printed beside it (stage C's from this run; stages A and B from their score files when given)
        und_pred = [r["id"] for r in results if r["kind"] == "label" and r["reading"] == "main"
                    and base_result(r["result"]).get("observed") == "undecided"]
        for st_, path in (("A", a.stage_a_json), ("B", a.stage_b_json)):
            if path:
                with open(path, encoding="utf-8") as fh:
                    dd = json.load(fh)
                und_pred += [f"{st_}:{r['id']}" for r in dd.get("results") or []
                             if r.get("kind") == "label" and r.get("reading") == "main"
                             and base_result(r["result"]).get("observed") == "undecided"]
        b4 = base_result(agg["PG-4"])
        if isinstance(b4.get("facts"), dict):
            b4["facts"]["undecided_among_predicted_main_label_cells"] = und_pred
    specs = {x["id"]: x for x in doc["aggregates"]}
    for pid in AGG_IDS:
        sp = specs[pid]
        results.append(dict(id=pid, row=pid, stage="C", draw=None, draw_name="stages A-C", setting=None,
                            kind="aggregate", reading=None, reading_b=None, margin=None, bracket=None, family=None,
                            quantity=sp["quantity"], predicted_text=sp["frozen_text"].split("|")[2].strip(),
                            confidence=sp["confidence"], column=None, entry=None, subentry=None,
                            expansion_index=None, draw_index=None, result=agg[pid]))
    cell_of = {c["id"]: c for c in cells}
    if len(cell_of) != len(cells) or any(pid in cell_of for pid in AGG_IDS):
        raise SystemExit("duplicate cell ids")

    # predictions 2 item 7, stage C: drawn before any defect is applied (the defects come from this inspection)
    ordered = sorted(results, key=inspection_order_key)
    keys_seen = [inspection_order_key(r) for r in ordered]
    if len(set(keys_seen)) != len(keys_seen):
        notes.append("inspection order: two cells share an order key (the cells file's order breaks the tie)")
    hits_ordered = [r["id"] for r in ordered if r["result"]["status"] == "hit"]
    misses85 = [r["id"] for r in ordered if r["result"]["status"] == "miss" and r["confidence"] >= 0.85 - 1e-12]
    k = len(misses85)
    drawn = inspection_draw(hits_ordered, k, doc["frozen_commit"])

    cell_ids = [r["id"] for r in results]
    row_cells = {}
    for r in results:
        row_cells.setdefault(r["row"], []).append(r["id"])
    defects = load_defects(a.defects, set(cell_ids), row_cells) if a.defects else {}
    if a.defects:
        print(f"defects: {a.defects} ({sum(len(v) for v in defects.values())} defect(s) on {len(defects)} cell(s))")
    for n in notes:
        print("note:", n)
    bands = doc["confidence_bands"]
    stage_a = stage_scored(a.stage_a_json, "A") if a.stage_a_json else None
    stage_b = stage_scored(a.stage_b_json, "B") if a.stage_b_json else None
    before_defects = tally_c(results, bands, stage_a, stage_b) if defects else None
    apply_defects(results, defects)

    print()
    print("PER-CELL RESULTS (stage C)")
    print(f"{'cell':40} {'set':6} {'quantity':40} {'pred':12} {'conf':5} {'status':7} observed / reason")
    last = None
    pos = {key: i for i, key in enumerate(keys)}
    for n, r in sorted(enumerate(results), key=lambda x: (pos.get(x[1]["draw"], len(keys)), x[0])):
        res = r["result"]
        if (r["draw"], r["setting"]) != last:
            if r["draw"] is None:
                print("-- aggregates PG-2 to PG-7 (stages A-C; scored with stage C)")
            else:
                print(f"-- {r['draw_name']} {r['setting']} ({doc['draws'][r['draw']]['draw_id']})")
            last = (r["draw"], r["setting"])
        where = "/".join(x for x in (r.get("margin"), r.get("bracket")) if x)
        q = f"{r['quantity'][:30]}{(' ' + where) if where else ''}"[:40]
        obs = res.get("observed")
        txt = (f"{obs if isinstance(obs, str) else repr(obs)}"
               + (f" ({res['observed_reason']})" if res.get("observed_reason") else "")
               + (f" [{res['observed_source']}]" if res.get("observed_source") else "")
               if res["status"] in ("hit", "miss") else res.get("reason", ""))
        print(f"{r['id']:40} {str(r['setting'] or '-'):6} {q:40} {r['predicted_text'][:12]:12} "
              f"{r['confidence']:<5} {res['status']:7} {txt}")
        for fl in res.get("flags") or []:
            print(f"{'':40} flag: {fl}")
        if res.get("void_category") == DEFECT_CATEGORY:
            u = res["underlying"]
            print(f"{'':40} before the defect: {u['status']} "
                  f"{repr(u.get('observed')) if u['status'] in ('hit', 'miss') else u.get('reason', '')}")

    counts = tally_c(results, bands, stage_a, stage_b)
    print()
    print("COUNTS (hits / scored cells)" + (" - after the defects found (listed apart below)" if defects else ""))
    print_tally_c(counts)
    print()
    print("CELL COUNTS BY DRAW (scored = hit or miss)")
    per = {}
    for r in results:
        kx = f"{r['draw_name']} {r['setting'] or ''}".strip()
        o = per.setdefault(kx, dict(cells=0, scored=0, hit=0, void=0, p0_6=0))
        o["cells"] += 1
        o["p0_6"] += r["row"] == "P0-6"
        st_ = r["result"]["status"]
        if st_ in ("hit", "miss"):
            o["scored"] += 1
            o["hit"] += st_ == "hit"
        else:
            o["void"] += 1
    for kx, o in per.items():
        print(f"  {kx:22} {o}")
    print()
    print("VOID CELLS, BY REASON")
    groups = {}
    for r in results:
        if r["result"]["status"] == "void":
            groups.setdefault(r["result"].get("void_category", "other"), []).append(r["id"])
    order = ["stage not run", "voided after the freeze", DEFECT_CATEGORY]
    for g in sorted(groups, key=lambda g: (order.index(g) if g in order else -1, g)):
        ids = groups[g]
        show = ids if len(ids) <= 40 or a.checklist_all else ids[:20] + [f"... ({len(ids) - 20} more; all in "
                                                                          "--json-out)"]
        print(f"  {g} ({len(ids)}): {', '.join(show)}")
    if not groups:
        print("  none")
    if defects:
        print()
        print("DEFECTS FOUND (predictions 2 item 7: 'A defect found voids the cells it affects and is reported'; "
              "listed apart)")
        for r in results:
            if r["result"].get("void_category") != DEFECT_CATEGORY:
                continue
            u = r["result"]["underlying"]
            print(f"  {r['id']} (conf {r['confidence']}; before: {u['status']}"
                  f"{' ' + repr(u.get('observed')) if u['status'] in ('hit', 'miss') else ''})")
            for dd in r["result"]["defects"]:
                print(f"     item {dd['item']} ({CHECK_SHORT[dd['item']]}): {dd['note']}")
        print("  counts before the defects:")
        print_tally_c(before_defects, indent="     ")

    print()
    print("P0-6 (set by the run; predictions 5)")
    for f in p6facts:
        print(f"  {jdump(f)}")
    print()
    print(f"INSPECTION SET (predictions 2 item 7; drawn before the defects): seed {inspection_seed(doc['frozen_commit'])}"
          f" (int('{doc['frozen_commit'][:8]}', 16)); k = stage C's misses at confidence >= 0.85 = {k}; stage C's "
          f"scored hits {len(hits_ordered)} (aggregates PG-2 to PG-7 included, last in the order)")
    print(f"  misses at >= 0.85 ({k}): {', '.join(misses85) or 'none'}")
    print(f"  hits drawn ({len(drawn)}): {', '.join(drawn) or 'none'}")

    print()
    print("AGGREGATES PG-2 TO PG-7 (stages A-C; readings in SCORING-NOTES-stageC.md section 3)")
    for pid in AGG_IDS:
        r = next(x for x in results if x["id"] == pid)
        res = r["result"]
        base_ = base_result(res)
        print(f"  {pid} ({r['confidence']}): {res['status']}"
              + (f" - {res.get('observed')}" if res["status"] in ("hit", "miss") else f" - {res.get('reason')}"))
        print(f"     {jdump(base_.get('facts'))}")
    print()
    print("HOW EACH STAGE-C RESULT READS AGAINST AV-MIN'S TWIN TIE (design 8.2; printed, not scored)")
    for key, v in avmin_reading(doc, ctxs).items():
        print(f"  {key}: {jdump(v)}")
    print()
    print("DRAW FACTS (design 8.1: the labeller's r1 sha256 against AV-min's is compared outside this script)")
    for key, f in rec_facts.items():
        print(f"  {key}: {jdump(dict(task_sha256=f['task_sha256'], bundle_dir=f['bundle_dir'], stage1_also=f['stage1_also'], stage1_also_source=f['stage1_also_source'], bundle_files=len(f['bundle_sha256'] or {})))}")
    print()
    print("BY CONSTRUCTION (section 5; not scored)")
    bc = stage_c_by_construction(doc, ctxs)
    for key, v in bc.items():
        print(f"  {key}: {jdump(v)}")

    blocks_all, checklist_all = {}, {}
    want = set(misses85) | set(drawn)
    if a.checklist_all:
        want = {r["id"] for r in results if r["result"]["status"] in ("hit", "miss")}
    for key, ctx in ctxs.items():
        if ctx.rec is None:
            continue
        for s in ctx.rec.get("settings") or {}:
            if s in doc["draws"][key]["settings_run"]:
                blocks_all[f"{key}:{s}"] = setting_blocks(ctx, s)
    for r in results:
        if r["id"] not in want:
            continue
        if r["kind"] == "aggregate":
            checklist_all[r["id"]] = aggregate_checklist(r["id"], base_result(r["result"]))
            continue
        c, ctx = cell_of[r["id"]], ctxs[r["draw"]]
        bk = f"{r['draw']}:{r['setting']}"
        if ctx.rec is None or bk not in blocks_all:
            continue
        checklist_all[r["id"]] = cell_checklist_any(c, base_result(r["result"]), ctx, blocks_all[bk])
    if not a.no_checklist and checklist_all:
        print()
        print("DEFECT CHECKLIST FACTS (section 3) for the inspection set" + (" (every scored cell: --checklist-all)"
                                                                            if a.checklist_all else "")
              + "; a person answers yes or no per item and cell; nothing is judged here. 'see block <setting>:<name>' "
                "refers to the block of the cell's own draw")
        texts = {x["item"]: x["frozen_text"] for x in doc["checklist"]}
        for r in results:
            if r["id"] not in checklist_all:
                continue
            print(f"-- {r['id']} ({r['draw_name']} {r['setting'] or ''}, {r['quantity'][:80]}, {r.get('margin') or ''} "
                  f"{r.get('bracket') or ''}; {r['result']['status']})")
            for it in range(1, 16):
                print(f"   [{it:2}] {CHECK_SHORT[it]}: {jdump(checklist_all[r['id']][it])}")
        print()
        print("SHARED FACT BLOCKS (per draw and setting)")
        print("== tau_table")
        for ln in doc["tau_table"]["design_rows"]:
            print(f"   {ln}")
        used = {f"{r['draw']}:{r['setting']}" for r in results if r["id"] in checklist_all and r["draw"]}
        for bk, blk in blocks_all.items():
            if bk not in used:
                continue
            dk, sk = bk.split(":", 1)
            for name, v in blk.items():
                print(f"== {dk} {sk}:{name}")
                print(f"   {jdump(v)}")
        print()
        print("CHECKLIST ITEMS (frozen text)")
        for it in range(1, 16):
            print(f"  {texts[it]}")

    if a.json_out:
        out = dict(stage="C", format_test=a.format_test_as == "C", cells_file=a.cells,
                   records=[r["_source"] for r in records],
                   scope_records=[dict(stage=e["stage"], key=e["key"], source=(e["rec"] or {}).get("_source"))
                                  for e in entries],
                   results=results, p0_6=p6facts,
                   inspection=dict(seed=inspection_seed(doc["frozen_commit"]), k=k, misses_ge_085=misses85,
                                   hits_in_order=hits_ordered, drawn=drawn),
                   certificate_check=cc, by_construction=bc, avmin_reading=avmin_reading(doc, ctxs),
                   checklist=checklist_all, blocks=blocks_all, counts=counts, counts_before_defects=before_defects,
                   defects=defects, stage_not_run=a.stage_not_run, draws_not_run=not_run, notes=notes)
        with open(a.json_out, "w", encoding="utf-8", newline="\n") as fh:
            json.dump(out, fh, indent=1, ensure_ascii=False, default=_default)
        print(f"\nwrote {a.json_out}")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("records", nargs="*", help="labeller records.jsonl (one or more)")
    ap.add_argument("--cells", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "cells-stageA.json"))
    ap.add_argument("--pg1", nargs="*", default=[], help="saved stdout of the stage-A --verify processes (PG-1)")
    ap.add_argument("--defects", help="checklist defects found (predictions 2 item 7): one per line, 'cell id, "
                                      "checklist item, note'; each listed cell is void as 'defect found (item n)'")
    ap.add_argument("--speedup-after-freeze", nargs="*", default=[], help="speed-ups taken after the freeze")
    ap.add_argument("--format-test-as", choices=["D1", "B", "C"],
                    help="D1: treat every record as D1 (stage A format test, not a score); B or C: stage-B or "
                         "stage-C synthetic records (banner only)")
    ap.add_argument("--stage-not-run", action="store_true",
                    help="the stage did not run (not approved, or stopped): every cell is void as 'stage not run'; "
                         "no record is read")
    ap.add_argument("--draws-not-run", nargs="*", default=[],
                    help="stages B and C: draws (cells-file keys, e.g. k12000, k13016) the queue did not reach; "
                         "their cells are void as 'stage not run'")
    ap.add_argument("--stage-a-json", help="stages B and C: the stage-A scorer's --json-out file, for the totals and "
                                           "the Brier score over all scored cells")
    ap.add_argument("--checklist-all", action="store_true",
                    help="stages B and C: print the checklist facts of every scored cell, not only the inspection "
                         "set")
    ap.add_argument("--stage-b-json", help="stage C: the stage-B scorer's --json-out file, for the totals and the "
                                           "Brier score over all scored cells")
    ap.add_argument("--stage-a-records", nargs="*", default=[],
                    help="stage C: stage A's records.jsonl (read only), for the aggregates PG-2 to PG-7")
    ap.add_argument("--stage-b-records", nargs="*", default=[],
                    help="stage C: stage B's records.jsonl (read only), for the aggregates PG-2 to PG-7")
    ap.add_argument("--verify-json", nargs="*", default=[],
                    help="stage C: saved stdout of the separate-process --verify of the stage-C certificates "
                         "(checklist item 1), matched in the certificate check")
    ap.add_argument("--json-out", help="write every result and fact to this file")
    ap.add_argument("--no-checklist", action="store_true", help="omit the checklist facts from the printout")
    a = ap.parse_args(argv)
    if a.stage_not_run and (a.records or a.format_test_as):
        ap.error("--stage-not-run takes no records and no --format-test-as")
    if not a.stage_not_run and not a.records:
        ap.error("give the records (or --stage-not-run)")
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except AttributeError:
        pass
    with open(a.cells, encoding="utf-8") as fh:
        doc = json.load(fh)
    c_only = a.format_test_as == "C" or a.stage_b_json or a.stage_a_records or a.stage_b_records or a.verify_json
    if doc.get("stage") == "C":
        return main_stage_c(a, doc)
    if c_only:
        ap.error("--format-test-as C, --stage-b-json, --stage-a-records, --stage-b-records and --verify-json are for "
                 "stage C's cells file")
    if doc.get("stage") == "B":
        return main_stage_b(a, doc)
    if a.format_test_as == "B" or a.draws_not_run or a.stage_a_json or a.checklist_all:
        ap.error("--format-test-as B, --draws-not-run, --stage-a-json and --checklist-all are for stage B's cells file")
    cell_ids = [c["id"] for c in doc["cells"]] + ["PG-1"]
    row_cells = {}
    for c in doc["cells"]:
        row_cells.setdefault(c["row"], []).append(c["id"])
    defects = load_defects(a.defects, set(cell_ids), row_cells) if a.defects else {}
    notes = []
    records = []
    for p in a.records:
        for q in sorted(glob.glob(p)) or [p]:
            records += load_records([q])
    d1 = doc["draws"]["D1"]
    if a.stage_not_run:
        rec = None
        print("STAGE NOT RUN (declared with --stage-not-run): every cell is void as 'stage not run'")
    elif a.format_test_as:
        for r in records:
            bad = check_record(r)
            if bad:
                raise SystemExit(f"error: {r['_source']}: " + "; ".join(bad))
        rec = merge_for_format_test(records, notes)
        print("=" * 100)
        print("FORMAT TEST ONLY: these records are not D1 (other draws); every result below is meaningless as a "
              "score and is not reported as one.")
        print(f"records: {rec['_source']}; their draws: {sorted({get(r, ['draw', 'id']) for r in records})}")
        print("=" * 100)
    else:
        rec = pick_draw(records, d1["draw_id"], notes)
        bad = check_record(rec)
        if bad:
            raise SystemExit(f"error: the record of {d1['draw_id']} ({rec['_source']}) fails its checks: "
                             + "; ".join(bad))
    ctx = Ctx(doc, rec, a, notes)
    print(f"cells: {a.cells} ({doc['cell_count']['total']} stage-A cells; frozen {doc['frozen_commit'][:12]}, blob "
          f"{doc['frozen_blob'][:12]}); speed-ups in the freeze record: {sorted(ctx.in_force)}; after the freeze: "
          f"{sorted(ctx.after) or 'none'}")
    if rec is not None:
        if not a.format_test_as:
            print(f"record: {rec['_source']}  draw {get(rec, ['draw', 'id'])}  label {rec.get('label')!r}")
        print(f"record checks passed{' (every record)' if a.format_test_as else ''}: "
              f"{'' if a.format_test_as else 'draw id ' + d1['draw_id'] + '; '}sub_minimum.on true; the label "
              f"contains {FREEZE_SHORT}")
    if a.defects:
        print(f"defects: {a.defects} ({sum(len(v) for v in defects.values())} defect(s) on {len(defects)} cell(s))")
    for n in notes:
        print("note:", n)

    results = []
    for c in doc["cells"]:
        r = eval_cell(c, ctx)
        results.append(dict(id=c["id"], row=c["row"], stage=c["stage"], setting=c["setting"], kind=c["kind"],
                            reading=c["reading"], margin=c["margin"], bracket=c["bracket"], family=c["family"],
                            quantity=c["quantity"], predicted_text=c["predicted_text"], confidence=c["confidence"],
                            result=r))
    pg = (void("stage not run (declared with --stage-not-run)", "stage not run") if a.stage_not_run
          else pg1(ctx, a.pg1))
    pg_cell = dict(id="PG-1", row="PG-1", stage="A", setting=None, kind="aggregate", reading=None, margin=None,
                   bracket=None, family=None, quantity="the 49 old certificates pass re-verification",
                   predicted_text="all 49 pass", confidence=0.95, result=pg)
    all_cells = results + [pg_cell]
    bands = doc["confidence_bands"]
    before_defects = tally(all_cells, bands) if defects else None
    apply_defects(all_cells, defects)

    # per-cell lines
    print()
    print("PER-CELL RESULTS (stage A)")
    print(f"{'cell':22} {'set':6} {'quantity':44} {'pred':12} {'conf':5} {'status':7} observed / reason")
    for r in all_cells:
        res = r["result"]
        where = "/".join(x for x in (r.get("margin"), r.get("bracket"), r.get("family")) if x)
        q = f"{r['quantity'][:34]}{(' ' + where) if where else ''}"[:44]
        obs = res.get("observed")
        txt = (f"{obs!r}" + (f" ({res['observed_reason']})" if res.get("observed_reason") else "")
               + (f" [{res['observed_source']}]" if res.get("observed_source") else "")
               if res["status"] in ("hit", "miss") else res.get("reason", ""))
        print(f"{r['id']:22} {str(r['setting'] or '-'):6} {q:44} {r['predicted_text']:12} {r['confidence']:<5} "
              f"{res['status']:7} {txt}")
        for fl in res.get("flags") or []:
            print(f"{'':22} flag: {fl}")
        if res.get("void_category") == DEFECT_CATEGORY:
            u = res["underlying"]
            print(f"{'':22} before the defect: {u['status']} "
                  f"{repr(u.get('observed')) if u['status'] in ('hit', 'miss') else u.get('reason', '')}")
        det = base_result(res).get("detail")
        if isinstance(det, dict) and "interior_at_hi" in det:
            for ln in twin_detail_lines(det):
                print(f"{'':22} {ln}")
        if r["id"] == "PA-11.power_0.10" and rec is not None:
            pl = get(rec, ['settings', 'wide', 'labels', 'primary/power_0.10:hi'])
            print(f"{'':22} claim rule: primary's wide power_0.10:hi label = "
                  f"{'not in the record' if pl is MISSING else repr(pl)} (main's is scored; "
                  "primary = main on D1 by construction)")

    # counts and Brier (after any defects found)
    counts = tally(all_cells, bands)
    scored_cells = [r for r in all_cells if r["result"]["status"] in ("hit", "miss")]
    b_all, b_a = counts["brier_all"], counts["brier_stage_A"]
    print()
    print("COUNTS (hits / scored cells)" + (" - after the defects found (listed apart below)" if defects else ""))
    print_tally(counts)
    print()
    print("VOID CELLS, BY REASON")
    groups = {}
    for r in all_cells:
        if r["result"]["status"] == "void":
            groups.setdefault(r["result"].get("void_category", "other"), []).append(r["id"])
    order = ["stage not run", "voided after the freeze", DEFECT_CATEGORY]
    for g in sorted(groups, key=lambda g: (order.index(g) if g in order else -1, g)):
        print(f"  {g} ({len(groups[g])}): {', '.join(groups[g])}")
    if not groups:
        print("  none")
    if defects:
        print()
        print("DEFECTS FOUND (predictions 2 item 7: 'A defect found voids the cells it affects and is reported'; "
              "listed apart)")
        for r in all_cells:
            if r["result"].get("void_category") != DEFECT_CATEGORY:
                continue
            u = r["result"]["underlying"]
            print(f"  {r['id']} (conf {r['confidence']}; before: {u['status']}"
                  f"{' ' + repr(u.get('observed')) if u['status'] in ('hit', 'miss') else ''})")
            for d in r["result"]["defects"]:
                print(f"     item {d['item']} ({CHECK_SHORT[d['item']]}): {d['note']}")
        print("  counts before the defects:")
        print_tally(before_defects, indent="     ")

    if a.format_test_as:
        # predictions 2 item 7 is for stages B and C; here the function runs on this format test's own hits (in the
        # cells file's order), only to show that it runs
        hits = [r["id"] for r in results if r["result"]["status"] == "hit"]
        k = sum(1 for r in results if r["result"]["status"] == "miss" and r["confidence"] >= 0.85)
        print()
        print(f"INSPECTION DRAW, format check only (seed {inspection_seed(doc['frozen_commit'])} from "
              f"{doc['frozen_commit'][:8]}; k = misses at >= 0.85 = {k}; hits {len(hits)}): "
              f"{inspection_draw(hits, k, doc['frozen_commit'])}")

    print()
    print("AGGREGATES WITH STAGE A IN SCOPE (scored with stage C; stage-A part only)")
    aggs = aggregate_parts(ctx, results)
    for k_, v in aggs.items():
        print(f"  {k_}: {v['status']}")
        print(f"     {jdump(v.get('stage_A_part'))}")
    print(f"  PG-1 (stage A): {pg_cell['result']['status']}"
          f"{' (' + pg_cell['result']['reason'] + ')' if pg_cell['result'] is not pg else ''}  "
          f"{jdump(pg.get('facts', pg.get('reason')))}")

    print()
    print("BY CONSTRUCTION (section 5; not scored)")
    bc = by_construction(ctx)
    for s, v in bc.items():
        print(f"  {s}: {jdump(v)}")

    blocks_all, checklist_all = {}, {}
    if rec is not None:
        for s in rec.get("settings") or {}:
            blocks_all[s] = setting_blocks(ctx, s)
        for c, r in zip(doc["cells"], results, strict=True):
            if c["setting"] in (rec.get("settings") or {}):
                checklist_all[c["id"]] = cell_checklist(c, base_result(r["result"]), ctx, blocks_all[c["setting"]])
    if not a.no_checklist and rec is not None:
        print()
        print("DEFECT CHECKLIST FACTS (section 3; a person answers yes or no per item and cell; nothing is judged "
              "here)")
        texts = {x["item"]: x["frozen_text"] for x in doc["checklist"]}
        for c in doc["cells"]:
            if c["id"] not in checklist_all:
                print(f"-- {c['id']}: no record of setting {c['setting']}")
                continue
            print(f"-- {c['id']} ({c['setting']}, {c['quantity']}, {c.get('margin') or ''} {c.get('bracket') or ''}"
                  f" {c.get('family') or ''})")
            for it in range(1, 16):
                print(f"   [{it:2}] {CHECK_SHORT[it]}: {jdump(checklist_all[c['id']][it])}")
        print("-- PG-1")
        print(f"   [15] {CHECK_SHORT[15]}: {jdump(pg)}")
        print()
        print("SHARED FACT BLOCKS (referenced above as 'see block <setting>:<name>')")
        print("== tau_table")
        for ln in doc["tau_table"]["design_rows"]:
            print(f"   {ln}")
        for s, blk in blocks_all.items():
            for name, v in blk.items():
                print(f"== {s}:{name}")
                print(f"   {jdump(v)}")
        print()
        print("CHECKLIST ITEMS (frozen text)")
        for it in range(1, 16):
            print(f"  {texts[it]}")

    if a.json_out:
        out = dict(format_test=bool(a.format_test_as), cells_file=a.cells, records=[r["_source"] for r in records],
                   results=results, pg1=pg, aggregates=aggs, by_construction=bc, checklist=checklist_all,
                   blocks=blocks_all, counts=dict(scored=len(scored_cells),
                                                  hits=sum(r["result"]["status"] == "hit" for r in scored_cells),
                                                  detail=counts),
                   brier=dict(all=b_all, stage_A=b_a), defects=defects, counts_before_defects=before_defects,
                   stage_not_run=a.stage_not_run, notes=notes)
        with open(a.json_out, "w", encoding="utf-8", newline="\n") as fh:
            json.dump(out, fh, indent=1, ensure_ascii=False, default=_default)
        print(f"\nwrote {a.json_out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
