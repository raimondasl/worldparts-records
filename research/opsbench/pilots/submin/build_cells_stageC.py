"""Build cells-stageC.json from the frozen predictions file (read only).

The frozen file: ../LABELLER-SUBMIN-PREDICTIONS-2026-10-13.md, frozen at commit e1c1ff2 (blob 50339280...). The working
copy now carries dated addenda (section 12), so the frozen blob is read from the repository's object store (git
cat-file) and its hash is checked again (the stage-B builder's load_frozen). Every quoted text in the output ("frozen_*"
fields) is cut from that blob at build time, and the build fails if a quote is not found there verbatim, so a checker
can compare each cell with the frozen file.

Stage C (predictions 1, run list; section 8 "wide only; w* documented; HEAD tickets with the sentence"): k10046 clean;
k13006, k13014, k13016, k13024 and k13064.

What it transcribes:
- rows PC-1 to PC-6 (section 8): every margin, reading and bracket a row gives, the relational cells ("= main",
  "pp-c = main", "mm = main") and the two-reading entry "pp-c and pp-f: Ab x3"; "-" entries are not cells;
- the defaults that expand into stage C, from section 5's expansion table exactly: P0-2 (the six stage-C draws, wide,
  Ab x3, 0.8) and P0-4 (stage C: k10046, k13006, k13014, k13024, k13064); P0-1, P0-3 and P0-5 give no stage-C cell
  (each is listed with the frozen text that says why); P0-6's cells are set by the run, so the file holds its rule and
  its candidate positions, and the scorer instantiates them;
- the aggregates PG-2 to PG-7 (section 9), which go with stage C (predictions 2 item 7), with their scope draws over
  stages A to C and the readings settled in SCORING-NOTES-stageC.md (encoded in score_submin.py);
- the launch rule: each stage-C draw's --draw-id, path, --stage1-also label and --stage1-also-source text.

Usage: python build_cells_stageC.py   (writes cells-stageC.json beside this file)
"""
import hashlib
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build_cells_stageA as A  # noqa: E402  (helpers: section, tau table, CLS, LAB, MARGINS)
import build_cells_stageB as B  # noqa: E402  (helpers: load_frozen from the object store, columns, entries)

OUT = os.path.join(HERE, "cells-stageC.json")
FREEZE_COMMIT = A.FREEZE_COMMIT
FROZEN_BLOB = A.FROZEN_BLOB
MARGINS = A.MARGINS
CLS = A.CLS
LAB = A.LAB
READING = dict(B.READING)

# the stage-C draws, in section 1's run-list order: key, --draw-id, name, path, --stage1-also label, row
DRAWS = [
    ("k10046-clean", "head/pilot/k10046/clean", "k10046 clean",
     "D:/worldparts-data/mutation/pilot-m1m1b-20261007/draws/k10046/clean.pkl", "pipe_scaling", "PC-1"),
    ("k13006", "head/avmin-calib/k13006", "k13006", "D:/worldparts-data/avmin/calib/draws/k13006.pkl",
     "wrong_impeller_or_trim@TP1", "PC-2"),
    ("k13014", "head/avmin-calib/k13014", "k13014", "D:/worldparts-data/avmin/calib/draws/k13014.pkl",
     "wrong_impeller_or_trim@TP1", "PC-3"),
    ("k13016", "head/avmin-calib/k13016", "k13016", "D:/worldparts-data/avmin/calib/draws/k13016.pkl",
     "low_suction_level+throttled_valve", "PC-4"),
    ("k13024", "head/avmin-calib/k13024", "k13024", "D:/worldparts-data/avmin/calib/draws/k13024.pkl",
     "wrong_impeller_or_trim@P1:sub", "PC-5"),
    ("k13064", "head/avmin-calib/k13064", "k13064", "D:/worldparts-data/avmin/calib/draws/k13064.pkl",
     "wrong_impeller_or_trim@P1:sub", "PC-6"),
]
KEYS = [d[0] for d in DRAWS]
DRAW_ID = {d[0]: d[1] for d in DRAWS}
DRAW_NAME = {d[0]: d[2] for d in DRAWS}
N_B_DRAWS = 9  # stage B's run-list positions 0..8 (cells-stageB.json); stage C continues at 9 (P0-6 draw order)


def build():
    raw, text, src = B.load_frozen()
    quote = lambda s: A.quote(text, s)  # noqa: E731
    with open(A.FROZEN, encoding="utf-8") as fh:
        working = fh.read()
    addenda = working[working.index("## 12. Addenda after the freeze"):]

    def addendum(s):
        """A dated addendum's text (section 12 of the working copy; not part of the frozen blob, changes no cell)."""
        if s not in addenda:
            raise SystemExit(f"not found verbatim in section 12 of the working copy: {s!r}")
        return s
    cells = []

    head = quote("| ID | Draw (forced label) | Main class | Main labels hi | Main labels lo | `unforced`; `primary` | "
                 "Other |")
    COLS = ["ID", "Draw (forced label)", "Main class", "Main labels hi", "Main labels lo", "`unforced`; `primary`",
            "Other"]
    if B.columns_of(head) != COLS:
        raise SystemExit("section 8 table header")
    sec8_head = quote("## 8. Stage C (wide only; w* documented; HEAD tickets with the sentence)")

    def row_line(rid):
        lines = B.sec_lines(text, "## 8. Stage C", "## 9. Aggregate predictions")
        hits = [ln for ln in lines if ln.startswith(f"| {rid} |")]
        if len(hits) != 1:
            raise SystemExit(f"{rid}: {len(hits)} lines")
        return hits[0]

    def base(rid, draw, col, colname, entry, sub, line, coltext, entrytext, conf, kind, quantity, reading, margin,
             bracket, predicted, ptext, record, extra=None):
        c = dict(id=None, row=rid, stage="C", draw=draw, draw_id=DRAW_ID[draw], draw_name=DRAW_NAME[draw],
                 setting="wide", kind=kind, quantity=quantity, reading=reading, margin=margin, bracket=bracket,
                 family=None, predicted=predicted, predicted_text=ptext, tolerance=None, confidence=conf,
                 record=record, column=col, column_name=colname, entry=entry, subentry=sub, s1_void=False,
                 frozen_text=quote(line), frozen_column=quote(coltext), frozen_entry=quote(entrytext))
        if extra:
            c.update(extra)
        return c

    def h_class(reading_key, quantity=None):
        """'Ab x3 (c)', 'Ab / NI / NI (a / b / c)', 'mm: Ab x3 (c)', 'po: Ab / PCb / PCb (...)', and the two-reading
        entry 'pp-c and pp-f: Ab x3 (c)' (one cell per reading and margin, pp-c first)."""
        def h(rid, draw, ci, cn, ei, line, coltext, etext):
            prefix, pred, confs = B.parse_entry(etext)
            if prefix and " and " in prefix:
                rds = [READING[p.strip()] for p in prefix.split(" and ")]
            elif prefix:
                rds = [READING[prefix]]
            else:
                rds = [reading_key]
            cds = B.codes(pred)
            cf = B.per_margin_conf(confs, cds)
            out = []
            for sub, rd in enumerate(rds):
                for j, m in enumerate(MARGINS):
                    if cds[j] in ("–", "-"):
                        continue
                    out.append(base(rid, draw, ci, cn, ei, sub, line, coltext, etext, cf[j], "class",
                                    quantity or f"{rd} class", rd, m, None, dict(op="eq", value=CLS[cds[j]]), cds[j],
                                    dict(value=B.cls_path("wide", rd, m))))
            return out
        return h

    def h_label(bracket):
        def h(rid, draw, ci, cn, ei, line, coltext, etext):
            _, pred, confs = B.parse_entry(etext)
            cds = B.codes(pred)
            cf = B.per_margin_conf(confs, cds)
            out = []
            for j, m in enumerate(MARGINS):
                if cds[j] in ("–", "-"):
                    continue  # predictions 2 item 1: '–' entries are not cells
                out.append(base(rid, draw, ci, cn, ei, 0, line, coltext, etext, cf[j], "label",
                                f"main label at {bracket}", "main", m, bracket, dict(op="eq", value=LAB[cds[j]]),
                                cds[j],
                                dict(value=["settings", "wide", "labels", f"main/{m}:{bracket}"],
                                     reason=["settings", "wide", "threshold", "readings", "main", "labels",
                                             f"{m}:{bracket}", "reason"],
                                     gate_class=B.cls_path("wide", "main", m),
                                     gate_rule=("class is non_identifiable" if bracket == "hi" else
                                                "class is non_identifiable or non_identifiable(tol_dependent)"))))
            return out
        return h

    def h_rel(reading_a, reading_b, quantity, expect_pred):
        def h(rid, draw, ci, cn, ei, line, coltext, etext):
            _, pred, confs = B.parse_entry(etext)
            if pred != expect_pred:
                raise SystemExit(f"{rid}: relational entry {pred!r} != {expect_pred!r}")
            cf = B.per_margin_conf(confs, None)
            return [base(rid, draw, ci, cn, ei, 0, line, coltext, etext, cf[j], "relational", quantity, reading_a, m,
                         None, dict(op="equal", a=reading_a, b=reading_b), pred,
                         dict(value_a=B.cls_path("wide", reading_a, m), value_b=B.cls_path("wide", reading_b, m)),
                         extra=dict(reading_b=reading_b))
                    for j, m in enumerate(MARGINS)]
        return h

    def row(rid, draw, draw_text, cols):
        line = row_line(rid)
        cl = B.columns_of(line)
        if len(cl) != len(COLS):
            raise SystemExit(f"{rid}: {len(cl)} columns")
        if cl[0] != rid or cl[1] != draw_text:
            raise SystemExit(f"{rid}: frozen {cl[:2]} != {[rid, draw_text]}")
        for ci, spec in enumerate(cols, start=2):
            coltext = cl[ci]
            want = "; ".join(e[0] for e in spec)
            if coltext != want:
                raise SystemExit(f"{rid} column {COLS[ci]!r}: frozen {coltext!r} != {want!r}")
            for ei, (etext, handler) in enumerate(spec, start=1):
                if handler is None:
                    continue
                cells.extend(handler(rid, draw, ci, COLS[ci], ei, line, coltext, etext))

    T = lambda t, h=None: (t, h)  # noqa: E731
    MAIN = h_class("main", "main class")
    UNF = h_class("unforced", "unforced class")
    PRI = h_class("primary", "primary class")
    PPC_EQ = h_rel("parsimony_pairs", "main", "pp-c class = main class (relational)", "pp-c = main")
    MM_EQ = h_rel("mag_margin", "main", "mm class = main class (relational)", "mm = main")
    UNF_EQ = h_rel("unforced", "main", "unforced class = main class (relational)", "= main")
    PRI_EQ = h_rel("primary", "main", "primary class = main class (relational)", "= main")
    OTHER = h_class(None)

    row("PC-1", "k10046-clean", "k10046 clean, gold none (`pipe_scaling`)",
        [[T("Ab / NI / NI (0.8 / 0.5 / 0.55)", MAIN)], [T("– / T / T (0.55)", h_label("hi"))],
         [T("– / T / T (0.55)", h_label("lo"))], [T("Ab ×3 (0.7)", UNF), T("Ab ×3 (0.7)", PRI)],
         [T("mm: Ab ×3 (0.75)", OTHER), T("pp-c = main (0.85)", PPC_EQ)]])
    row("PC-2", "k13006", "k13006, gold none (`wrong_impeller_or_trim@TP1`)",
        [[T("Ab / NI / NI (0.75 / 0.5 / 0.6)", MAIN)], [T("– / T / T (0.6)", h_label("hi"))],
         [T("– / T / T (0.55)", h_label("lo"))], [T("Ab ×3 (0.55)", UNF), T("Ab ×3 (0.55)", PRI)],
         [T("mm: Ab ×3 (0.7)", OTHER), T("pp-c = main (0.85)", PPC_EQ)]])
    row("PC-3", "k13014", "k13014, gold none (`wrong_impeller_or_trim@TP1`)",
        [[T("Ab / NI / NI (0.55 / 0.6 / 0.65)", MAIN)], [T("– / T / T (0.65)", h_label("hi"))],
         [T("– / T / T (0.55)", h_label("lo"))], [T("Ab ×3 (0.6)", UNF), T("Ab ×3 (0.6)", PRI)],
         [T("mm: Ab ×3 (0.7)", OTHER), T("pp-c = main (0.85)", PPC_EQ)]])
    row("PC-4", "k13016", "k13016, gold low level 0.715 (`low_suction_level+throttled_valve`)",
        [[T("Ab / NI / NI (0.7 / 0.55 / 0.6)", MAIN)], [T("– / T / T (0.6)", h_label("hi"))],
         [T("– / T / T (0.55)", h_label("lo"))], [T("Ab ×3 (0.55)", UNF), T("Ab ×3 (0.85)", PRI)],
         [T("pp-c and pp-f: Ab ×3 (0.85)", OTHER), T("po: Ab ×3 (0.7)", OTHER), T("mm: Ab ×3 (0.7)", OTHER)]])
    row("PC-5", "k13024", "k13024, gold trim 6.044 on P1 (`wrong_impeller_or_trim@P1:sub`)",
        [[T("Ab / NI / NI (0.75 / 0.5 / 0.6)", MAIN)], [T("– / T / T (0.6)", h_label("hi"))],
         [T("– / I / I (0.85)", h_label("lo"))], [T("= main (0.7)", UNF_EQ), T("= main (0.7)", PRI_EQ)],
         [T("pp-c = main (0.8)", PPC_EQ), T("po: Ab / PCb / PCb (0.75 / 0.5 / 0.6)", OTHER),
          T("mm = main (0.75)", MM_EQ)]])
    row("PC-6", "k13064", "k13064, gold trim 5.388 on P1 (`wrong_impeller_or_trim@P1:sub`)",
        [[T("Ab / NI / NI (0.75 / 0.5 / 0.6)", MAIN)], [T("– / T / T (0.65)", h_label("hi"))],
         [T("– / T / T (0.55)", h_label("lo"))], [T("= main (0.7)", UNF_EQ), T("= main (0.7)", PRI_EQ)],
         [T("pp-c = main (0.8)", PPC_EQ), T("po: Ab / PCb / PCb (0.75 / 0.5 / 0.6)", OTHER),
          T("mm = main (0.75)", MM_EQ)]])
    row_cells = list(cells)

    # --------------------------------------------------------------------------------------- defaults into stage C
    p0 = {}
    for pid in ("P0-1", "P0-2", "P0-3", "P0-4", "P0-5", "P0-6"):
        lines = B.row_line(text, pid)
        if len(lines) != 2:
            raise SystemExit(f"{pid}: {len(lines)} lines")
        p0[pid] = dict(row=quote(lines[0]), expansion=quote(lines[1]), cols=B.columns_of(lines[0]),
                       exp_cols=B.columns_of(lines[1]))
    # P0-2: "the six stage-C draws, wide, Ab x3 (0.8)"; the draws in section 1's run-list order, after stage B's 18
    # settings in P0-2's expansion order. P0-4: "stage C: k10046, k13006, k13014, k13024, k13064", after stage B's 12.
    if "the six stage-C draws, wide, Ab ×3 (0.8)" not in p0["P0-2"]["expansion"]:
        raise SystemExit("P0-2 expansion text")
    if "stage C: k10046, k13006, k13014, k13024, k13064" not in p0["P0-4"]["expansion"]:
        raise SystemExit("P0-4 expansion text")
    if p0["P0-2"]["cols"][2] != "0.85; 0.8" or p0["P0-4"]["cols"][2] != "0.75":
        raise SystemExit("P0-2 / P0-4 confidences")
    EXP = {"P0-2": (KEYS, 18, 0.8), "P0-4": (["k10046-clean", "k13006", "k13014", "k13024", "k13064"], 12, 0.75)}
    defaults = []
    for pid, (lst, offset, conf) in EXP.items():
        pr = p0[pid]
        n0 = len(cells)
        for i, draw in enumerate(lst):
            common = dict(row=pid, stage="C", draw=draw, draw_id=DRAW_ID[draw], draw_name=DRAW_NAME[draw],
                          setting="wide", family=None, bracket=None, tolerance=None, confidence=conf,
                          expansion_index=offset + i, column=None, entry=None, subentry=None, s1_void=False,
                          frozen_text=pr["row"], frozen_expansion_row=pr["expansion"])
            for m in MARGINS:
                c = dict(common, id=None, margin=m)
                if pid == "P0-2":
                    c.update(kind="class", reading="generator_policy",
                             quantity="generator_policy class: Ab x3 on stage C (P0-2)",
                             predicted=dict(op="eq", value=CLS["Ab"]), predicted_text="Ab",
                             record=dict(value=B.cls_path("wide", "generator_policy", m)),
                             frozen_stage_c=quote("Ab ×3 on stage C"))
                else:
                    c.update(kind="relational", reading="parsimony_pairs_fitted", reading_b="parsimony_pairs",
                             quantity="pp-f class = pp-c class (relational)",
                             predicted=dict(op="equal", a="parsimony_pairs_fitted", b="parsimony_pairs"),
                             predicted_text="pp-f = pp-c",
                             record=dict(value_a=B.cls_path("wide", "parsimony_pairs_fitted", m),
                                         value_b=B.cls_path("wide", "parsimony_pairs", m)))
                cells.append(c)
        got = cells[n0:]
        mt = re.match(r"^(\d+)(?: \+ (\d+))?; (\d+)(?: \+ (\d+))?$", pr["exp_cols"][2])
        if not mt:
            raise SystemExit(f"{pid}: expansion counts {pr['exp_cols'][2]!r}")
        want_c = int(mt.group(2)) if pid == "P0-2" else 5  # P0-2: "18 + 6"; P0-4: 17 settings, 5 of them stage C
        if (len(got) // 3, len(got)) != (want_c, 3 * want_c):
            raise SystemExit(f"{pid}: {len(got)} stage-C cells against {want_c} settings")
        defaults.append(dict(id=pid, frozen_text=pr["row"], frozen_expansion_row=pr["expansion"], confidence=conf,
                             stage_C_settings=len(got) // 3, stage_C_cells=len(got),
                             expansion_order=[[DRAW_NAME[d], "wide"] for d in lst],
                             expansion_index_offset=offset))
    no_stage_c = [
        dict(id="P0-1", frozen_text=p0["P0-1"]["row"], why=quote("stages A and B (k10002 is given row by row)"),
             cells=0),
        dict(id="P0-3", frozen_text=p0["P0-3"]["row"],
             why=quote("stages A and B (stage C, k10022 clean and k10002 M1@2 wide are given row by row)"), cells=0),
        dict(id="P0-5", frozen_text=p0["P0-5"]["row"],
             why=quote("k10022 clean wide, k10046, k13006 and k13014 need no po cell: po is Ab there by construction "
                       "(below), and their pp-c cell is in the row (PB-14, PC-1 to PC-3)"),
             also=quote("(k10022 clean wide, k12000 narrow and stage C are given row by row)"),
             note="k13016, k13024 and k13064 have po row cells (PC-4 to PC-6)", cells=0),
    ]

    # ------------------------------------------------------------------------------------------------- P0-6
    p6 = p0["P0-6"]
    cand = [dict(draw=k, draw_name=DRAW_NAME[k], draw_id=DRAW_ID[k], setting="wide", draw_index=N_B_DRAWS + i)
            for i, k in enumerate(KEYS)]
    p0_6 = dict(
        id="P0-6", frozen_text=p6["row"], frozen_expansion_row=p6["expansion"], confidence=0.85,
        readings=["primary", "unforced", "parsimony_pairs"],
        rule=("set by the run: one cell per reading (primary, unforced, pp-c), draw, setting (wide), margin and "
              "bracket where that reading's class and main's class are both NI at that margin (hi), or both NI or "
              "NI(tol) (lo). Where nothing was forced, only the pp-c cell counts. A cell hits when the reading's label "
              "equals main's label there; it is void when either label is void, missing or 'undecided' (budget)."),
        forced_rule=("something was forced in a setting when its record holds a forced row (stage 1f): a hypotheses "
                     "row with forced true, or a non-empty stage1f.fits. Every stage-C draw is launched with "
                     "--stage1-also, so all three readings are expected to count"),
        candidates=cand,
        not_on=quote("Where nothing was forced, `unforced` = main and `primary` = pp-c by construction, so only the "
                     "pp-c cell counts there; on D1 no cell counts."))

    # ------------------------------------------------------------------------------------------- ids and order
    for n, c in enumerate(cells):
        c["id"] = cell_id(c)
        c["order"] = n + 1
    ids = [c["id"] for c in cells]
    if len(set(ids)) != len(ids):
        raise SystemExit(f"duplicate ids {sorted({i for i in ids if ids.count(i) > 1})[:5]}")
    for c in cells:
        if c["predicted_text"] in ("–", "-"):
            raise SystemExit(f"{c['id']}: a '–' entry is not a cell")

    per_row = {}
    for c in row_cells:
        per_row[c["row"]] = per_row.get(c["row"], 0) + 1
    want_rows = {"PC-1": 19, "PC-2": 19, "PC-3": 19, "PC-4": 25, "PC-5": 22, "PC-6": 22}
    if per_row != want_rows:
        raise SystemExit(f"row counts {per_row} != {want_rows}")
    d_cells = cells[len(row_cells):]
    if len(row_cells) != 126 or len(d_cells) != 33:
        raise SystemExit(f"counts {len(row_cells)}, {len(d_cells)}")

    # ------------------------------------------------------------------------------------------- aggregates
    def pg(pid):
        lines = B.sec_lines(text, "## 9. Aggregate predictions", "## 10. Bases")
        hits = [ln for ln in lines if ln.startswith(f"| {pid} |")]
        if len(hits) != 1:
            raise SystemExit(f"{pid}: {len(hits)} lines")
        return quote(hits[0])

    vac = quote("An aggregate is void when its scope holds nothing to check: PG-2 when no new certificate was written; "
                "PG-3a, PG-3b and PG-5 when no main label at hi exists on the draws or stages they name; PG-4 and PG-6 "
                "when no main label exists in stages A–C; PG-7 when no fill-twin row was built. A vacuous truth is not "
                "a hit.")
    notrun = quote("An aggregate is void when a stage in its scope did not run.")
    one_cell = quote("**Aggregates (PG-*)** are one cell each.")
    with_c = quote("Then PG-2 to PG-7, which go with stage C.")
    with open(os.path.join(HERE, "cells-stageA.json"), encoding="utf-8") as fh:
        ca = json.load(fh)
    with open(os.path.join(HERE, "cells-stageB.json"), encoding="utf-8") as fh:
        cb = json.load(fh)
    scope = dict(
        A={k: dict(draw_id=v["draw_id"], name=k, settings_run=["narrow", "wide"]) for k, v in ca["draws"].items()},
        B={k: dict(draw_id=v["draw_id"], name=v["name"], settings_run=v["settings_run"]) for k, v in cb["draws"].items()},
        C={k: dict(draw_id=DRAW_ID[k], name=DRAW_NAME[k], settings_run=["wide"]) for k in KEYS})
    all_abc = [["A", k] for k in scope["A"]] + [["B", k] for k in scope["B"]] + [["C", k] for k in scope["C"]]
    aggregates = [
        dict(id="PG-2", frozen_text=pg("PG-2"), confidence=0.95, scope=all_abc,
             quantity="every certificate written by a stage A-C run passes the run's own end-of-run --verify (the "
                      "record's top-level 'verify' list)"),
        dict(id="PG-3a", frozen_text=pg("PG-3a"), confidence=0.85,
             scope=[["B", "k10022-clean"], ["B", "k12006"], ["C", "k10046-clean"], ["C", "k13006"], ["C", "k13014"]],
             quantity="no main label at hi (flat labels map, main/<m>:hi) reads interior on these draws, every setting "
                      "run"),
        dict(id="PG-3b", frozen_text=pg("PG-3b"), confidence=0.85,
             scope=[["B", "k12000"], ["C", "k13016"], ["C", "k13024"], ["C", "k13064"]],
             quantity="no world whose answer names a counted fault is interior at hi with KL within a margin (KL <= ln "
                      "10), in any labelled reading's threshold record, on these draws",
             by_construction=quote("(A world answering \"no fault\" cannot be: by construction, not scored)")),
        dict(id="PG-4", frozen_text=pg("PG-4"), confidence=0.65, scope=all_abc,
             quantity="the number of main labels (flat labels map, main/<m>:<b>, every draw, setting, margin and "
                      "bracket of stages A-C) that read 'undecided', any reason, is at most 3"),
        dict(id="PG-5", frozen_text=pg("PG-5"), confidence=0.6, scope=all_abc,
             quantity="no main label at hi reads near_threshold in stages A-C"),
        dict(id="PG-6", frozen_text=pg("PG-6"), confidence=0.75, scope=all_abc,
             quantity="no main label (hi or lo) reads gold_near_threshold in stages A-C"),
        dict(id="PG-7", frozen_text=pg("PG-7"), confidence=0.6, scope=all_abc,
             target=["B", "k10002-M1_2", "wide", "power_0.10"],
             quantity="the set of (draw, setting, margin) where main's class recomputed from the listed rows differs "
                      "with and without the rows of source fill_twin equals exactly {k10002 M1@2, wide, power 0.10}",
             fill_twin_not_on_stage_c=("design 5.5 step 4: the fill twin is built only when w* is not documented "
                                       "(the labeller builds none when it finds w* in W_D); section 8 has w* "
                                       "documented on every stage-C draw, so no stage-C fill-twin row is expected. "
                                       "Any that is built still enters the comparison")),
    ]
    for a_ in aggregates:
        a_["void_rules"] = [vac, notrun]
        a_["one_cell"] = one_cell
        a_["goes_with_stage_C"] = with_c
    by_construction = [quote(ln) for ln in (
        "| `unforced` = main, and `primary` = pp-c, where nothing was forced | the same rows |",
        "| KL_o = 0 where w* is documented | w* is a row at KL 0 (design Default 27) |",
        "| po = Ab on documented gold-none draws | w* at KL 0 drops every single |",
        "| on documented single-fault golds, pp-c and pp-f drop every pair witness | w* at KL 0 is a single |",
        "| a reading that only removes rows (`unforced`, `primary`, pp, po) is never NI where main is not | no witness "
        "is added |",
        "| a label interior at hi is interior at lo | design §6.1 (N3) |",
        "| on k12000, k13016, k13024 and k13064, no world answering \"no fault\" is interior at hi | the gold's fault "
        "lies within τ_hi of its minimum, so the gold-side flip gives \"no fault\" (N1) |")]

    sec2 = A.section(text, "## 2. Scoring rule (fixed before any run)", "## 3. Defect checklist")
    sec3 = A.section(text, "## 3. Defect checklist (yes or no per item, per cell)", "## 4. Abbreviations")
    checklist = []
    for ln in sec3.splitlines():
        ln = ln.strip()
        mt = re.match(r"^(\d+)\. \*\*", ln)
        if mt:
            checklist.append(dict(item=int(mt.group(1)), frozen_text=quote(ln)))
    if [c["item"] for c in checklist] != list(range(1, 16)):
        raise SystemExit("checklist items")

    run_list = quote("| C | k10046 `clean.pkl` (`…/pilot-m1m1b-20261007/draws/k10046/`); k13006, k13014, k13016, k13024 "
                     "and k13064 (`D:/worldparts-data/avmin/calib/draws/`) |")
    gold_text = {"k10046-clean": "gold none", "k13006": "gold none", "k13014": "gold none",
                 "k13016": "gold low level 0.715", "k13024": "gold trim 6.044 on P1", "k13064": "gold trim 5.388 on P1"}
    single_fault_gold = {"k13016", "k13024", "k13064"}
    gold_none = {"k10046-clean", "k13006", "k13014"}
    near_gold = {"k13016", "k13024", "k13064"}
    draws = {}
    for i, (key, did, name, path, s1a, rid) in enumerate(DRAWS):
        draws[key] = dict(stage="C", draw_id=did, name=name, path=path, run_list_index=N_B_DRAWS + i, row=rid,
                          settings_run=["wide"], settings_void_S1=[], w_star_documented=True, sentence=True,
                          forced_expected=True, stage1_also_expected=s1a, gold_text=gold_text[key],
                          frozen_draw_text=B.columns_of(row_line(rid))[1],
                          gold_none=key in gold_none, single_fault_gold=key in single_fault_gold,
                          gold_near_minimum=key in near_gold,
                          ten_oh_eight=dict(main_narrow=None, main_wide=None, gp_narrow=None, gp_wide=None,
                                            frozen_text="no 10-08 labeller record of this draw (section 5's 10-08 "
                                                        "table lists stage A and B draws only); checklist item 14 "
                                                        "has no 10-08 class to compare"))
    launch = dict(
        rule=("each stage-C draw runs alone (one process, idle priority), wide only, with the options below and "
              "--draw-id set to the id listed here; the scorer finds each record by draw.id and stops when one is "
              "missing"),
        common_options=["--setting wide", "--budget 15", "--sub-minimum on", "--generator-policy-refits 1",
                        "--label '<... predictions frozen e1c1ff2 ...>'"],
        budget_frozen=quote("HEAD trains without a worn pump in stage B, and every stage-C draw, get 15-minute "
                            "budgets;"),
        refits_addendum_1=addendum("**Stage B and stage C** run with `--generator-policy-refits 1`."),
        design_stage_c=None,
        per_draw=[dict(key=k, draw_id=DRAW_ID[k], draw=draws[k]["path"], stage1_also=draws[k]["stage1_also_expected"],
                       stage1_also_source=(f"design v3 §8.1 stage C: {DRAW_NAME[k]} forced "
                                           f"{draws[k]['stage1_also_expected']}"))
                  for k in KEYS],
        stage1_also_source_rule=("--stage1-also-source as stage B passed it (its record: 'design v3 §8.1 stage B: "
                                 "k10022 clean forced pipe_scaling'); recorded, not checked by the scorer"),
        left_to_the_queue=("--version-src, --out and the code package are not part of this rule: the queue sets "
                           "them and the results record them, as addendum 3 did for stage B"))
    with open(A.DESIGN, encoding="utf-8") as fh:
        design = fh.read()
    i = design.index("**Stage C (ask first),** wide only")
    launch["design_stage_c"] = design[i:design.index("**Throughout:**", i)].rstrip()

    out = dict(
        schema="submin-cells/1",
        stage="C",
        built_by="build_cells_stageC.py",
        frozen_file="opsbench/pilots/LABELLER-SUBMIN-PREDICTIONS-2026-10-13.md",
        frozen_source=src,
        frozen_commit=FREEZE_COMMIT,
        frozen_blob=FROZEN_BLOB,
        frozen_sha256=hashlib.sha256(raw).hexdigest(),
        section_head=sec8_head,
        freeze_record=dict(speedups_in_force=["S1", "S4", "S8"],
                           frozen_text=quote("speed-ups in force (design §9): **S1, S4 and S8**, the design's "
                                             "recommendation, which the owner took on 2026-10-13. So:")),
        speedup_voids=dict(S4_S8=dict(frozen_text=quote("S4 and S8 void no cell; the confidences below were set knowing "
                                                        "they may be taken."))),
        margins=dict(keys=MARGINS, kl={"power_0.10": 0.0660, "ln3": 1.0986, "ln10": 2.3026},
                     labeller_thresholds={"power_0.10": 0.0659942, "ln3": 1.0986123, "ln10": 2.3025851},
                     frozen_text=quote("**Margins:** power 0.10 (KL 0.0660), ln 3 (1.0986), ln 10 (2.3026).")),
        abbreviations=dict(classes=CLS, labels=LAB, readings=READING),
        confidence_bands=[dict(name="<= 0.6", lo=None, hi=0.6), dict(name="0.65-0.75", lo=0.65, hi=0.75),
                          dict(name=">= 0.8", lo=0.8, hi=None)],
        run_list=run_list,
        draws=draws,
        launch=launch,
        tau_table=A.tau_table(),
        cells=cells,
        cell_count=dict(total_transcribed=len(cells), rows=len(row_cells), per_row=per_row,
                        defaults=dict(P0_2=18, P0_4=15), p0_6="set by the run (candidates listed under p0_6)",
                        aggregates=[a_["id"] for a_ in aggregates]),
        defaults=defaults,
        defaults_without_stage_C_cells=no_stage_c,
        p0_6=p0_6,
        aggregates=aggregates,
        aggregate_scope=scope,
        aggregate_scope_sources=dict(A="cells-stageA.json draws (D1, both settings)",
                                     B="cells-stageB.json draws (settings_run: wide only on the six M1 draws, S1)"),
        by_construction_not_scored=by_construction,
        scoring_rule_frozen_text=sec2,
        checklist=checklist,
        inspection_draw=dict(
            frozen_text=quote("**The draw:** Python's `random.Random(s).sample(hits, k)` (the standard library's "
                              "Mersenne Twister), in the run's interpreter. s = int(the first 8 hex digits of the "
                              "freeze commit, 16); k is the stage's number of such misses."),
            frozen_order=quote("**The order of `hits`:** the stage's scored hits in this file's order. First the row "
                               "cells, by ID (PB-1 to PB-17, PC-1 to PC-6), each row's columns left to right. Then the "
                               "default cells: P0-1 to P0-5 in §5's expansion order (draws as listed there, narrow "
                               "before wide), then P0-6 by reading (`primary`, `unforced`, pp-c), draw in §1's "
                               "run-list order, narrow before wide. Then PG-2 to PG-7, which go with stage C. Within an "
                               "entry, margins go power 0.10, ln 3, ln 10, and brackets hi before lo."),
            frozen_which=quote("**Stages B and C,** each stage apart: it is applied to every miss at confidence ≥ 0.85, "
                               "and to the same number of hits drawn at random (all of the stage's hits if there are "
                               "fewer)."),
            seed=int(FREEZE_COMMIT[:8], 16), seed_hex=FREEZE_COMMIT[:8],
            order_key=("row cells: (PC, row number, column, entry, reading within a two-reading entry (pp-c before "
                       "pp-f), setting, margin, bracket); defaults P0-2 and P0-4: (P0 number, expansion index, margin), "
                       "the stage-C indices following stage B's in P0-2's and P0-4's expansion lists; P0-6: (reading "
                       "primary, unforced, pp-c; draw run-list index; margin; bracket); aggregates PG-2 to PG-7 last")),
    )
    with open(OUT, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(out, fh, indent=1, ensure_ascii=False)
        fh.write("\n")
    print(f"wrote {OUT} (frozen text from {src})")
    print(f"  rows PC-1..PC-6: {len(row_cells)} cells {per_row}")
    print(f"  defaults: P0-2 {defaults[0]['stage_C_cells']} cells, P0-4 {defaults[1]['stage_C_cells']} cells; P0-1, "
          f"P0-3, P0-5: none on stage C; P0-6 set by the run ({len(cand)} draw-settings x 3 readings x 3 margins x 2 "
          "brackets candidate positions)")
    print(f"  aggregates scored with stage C: {[a_['id'] for a_ in aggregates]}")
    return 0


SHORT = dict(B.SHORT)


def cell_id(c):
    rid = c["row"]
    if rid.startswith("PC"):
        k = c["kind"]
        if k == "class":
            return ".".join([rid, SHORT[c["reading"]], c["margin"]])
        if k == "label":
            return ".".join([rid, c["bracket"], c["margin"]])
        if k == "relational":
            return ".".join([rid, f"{SHORT[c['reading']]}_eq_{SHORT[c['reading_b']]}", c["margin"]])
        raise SystemExit(f"kind {k}")
    return ".".join([rid, c["draw"], c["setting"], c["margin"]])


if __name__ == "__main__":
    sys.exit(build())
