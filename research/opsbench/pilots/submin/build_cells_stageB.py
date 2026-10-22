"""Build cells-stageB.json from the frozen predictions file (read only).

The frozen file: ../LABELLER-SUBMIN-PREDICTIONS-2026-10-13.md, frozen at commit e1c1ff2 (blob 50339280...). When the
working copy is not that blob (for example once dated addenda are appended in section 12), the frozen blob is read from
the repository's object store (git cat-file) and its hash is checked again. Every quoted text in the output
("frozen_*" fields) is cut from that blob at build time, and the build fails if a quote is not found there verbatim, so
a checker can compare each cell with the frozen file.

Stage B (predictions 1, run list): run 1's k10022, k10042 and k10002 at M1_2 and M1_3; k10022 clean; k12006 and k12000.
S1 is in the freeze record, so the six M1 draws run wide only and their narrow cells are void (predictions 2 item 5:
"S1 voids the narrow M1 cells (PB-1, PB-3, PB-5, PB-7, PB-9, PB-11), and the default cells on those six settings.").

What it transcribes:
- rows PB-1 to PB-17 (section 7), every margin, setting, reading and bracket a row gives, the relational cells
  ("= main", "pp-c = main"), "nearest disjoint KL", "the best ln-3 witness is a P1 trim below 4 %", and the po, pp-f,
  mm and classic entries; "-" entries are not cells and "follows from main (by construction)" is not a cell;
- the defaults P0-1 to P0-5 on stage-B draws, from section 5's expansion table exactly (a row cell wins; the counts are
  checked against the table's "Settings; cells" and "narrow M1" columns); P0-6's cells are set by the run, so the file
  holds its rule and its candidate positions, and the scorer instantiates them;
- the aggregates whose scope includes stage B (PG-2 to PG-7): none is scored at stage B (predictions 2 item 7: "Then
  PG-2 to PG-7, which go with stage C."); each is listed with its scope and its stage-B part.

Usage: python build_cells_stageB.py   (writes cells-stageB.json beside this file)
"""
import hashlib
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build_cells_stageA as A  # noqa: E402  (the stage-A builder's helpers: quote, columns, section, tau table)

FROZEN = A.FROZEN
REPO = os.path.normpath(os.path.join(HERE, "..", ".."))
OUT = os.path.join(HERE, "cells-stageB.json")
FREEZE_COMMIT = A.FREEZE_COMMIT
FROZEN_BLOB = A.FROZEN_BLOB
MARGINS = A.MARGINS
CLS = A.CLS
LAB = A.LAB
NI, NIT = CLS["NI"], CLS["NIt"]
READING = {"main": "main", "primary": "primary", "po": "parsimony_order", "pp-f": "parsimony_pairs_fitted",
           "pp-c": "parsimony_pairs", "`classic`": "classic", "classic": "classic", "mm": "mag_margin",
           "gp": "generator_policy", "unforced": "unforced"}

# the stage-B draws, in section 1's run-list order (the 10-08 records' order, -review-B lines 1-8 and -review line 5)
DRAWS = [
    ("k10022-M1_2", "head/pilot/k10022/M1_2", "k10022 M1@2", "D:/worldparts-data/mutation/pilot-m1m1b-20261007/draws/k10022/M1_2.pkl", True),
    ("k10022-M1_3", "head/pilot/k10022/M1_3", "k10022 M1@3", "D:/worldparts-data/mutation/pilot-m1m1b-20261007/draws/k10022/M1_3.pkl", True),
    ("k10042-M1_2", "head/pilot/k10042/M1_2", "k10042 M1@2", "D:/worldparts-data/mutation/pilot-m1m1b-20261007/draws/k10042/M1_2.pkl", True),
    ("k10042-M1_3", "head/pilot/k10042/M1_3", "k10042 M1@3", "D:/worldparts-data/mutation/pilot-m1m1b-20261007/draws/k10042/M1_3.pkl", True),
    ("k10002-M1_2", "head/pilot/k10002/M1_2", "k10002 M1@2", "D:/worldparts-data/mutation/pilot-m1m1b-20261007/draws/k10002/M1_2.pkl", True),
    ("k10002-M1_3", "head/pilot/k10002/M1_3", "k10002 M1@3", "D:/worldparts-data/mutation/pilot-m1m1b-20261007/draws/k10002/M1_3.pkl", True),
    ("k10022-clean", "head/pilot/k10022/clean", "k10022 clean", "D:/worldparts-data/mutation/pilot-m1m1b-20261007/draws/k10022/clean.pkl", False),
    ("k12006", "head/census/F3-G-ind/k12006", "k12006", "D:/worldparts-data/labeller/fixtures/ops-f3-c12006-0", False),
    ("k12000", "head/census/F3-G-ind/k12000", "k12000", "D:/worldparts-data/labeller/fixtures/ops-f3-c12000-0", False),
]
DRAW_INDEX = {d[0]: i for i, d in enumerate(DRAWS)}
DRAW_NAME = {d[0]: d[2] for d in DRAWS}
M1 = {d[0] for d in DRAWS if d[4]}
STAGE_C = ["k10046 clean", "k13006", "k13014", "k13016", "k13024", "k13064"]


def git_blob_sha1(data):
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def load_frozen():
    """The frozen blob: the working copy when it is that blob, else the blob from the object store."""
    with open(FROZEN, "rb") as fh:
        raw = fh.read()
    src = "working copy " + os.path.relpath(FROZEN, REPO).replace("\\", "/")
    if git_blob_sha1(raw) != FROZEN_BLOB:
        raw = subprocess.run(["git", "-C", REPO, "cat-file", "blob", FROZEN_BLOB], check=True,
                             capture_output=True).stdout
        src = f"git object {FROZEN_BLOB} (the working copy differs, e.g. addenda in section 12)"
    if git_blob_sha1(raw) != FROZEN_BLOB:
        raise SystemExit(f"the predictions text is not the frozen blob {FROZEN_BLOB}")
    return raw, raw.decode("utf-8"), src


def quote(text, s):
    return A.quote(text, s)


def sec_lines(text, start, end):
    i = text.index(start)
    j = text.index(end, i)
    return text[i:j].splitlines()


def row_line(text, rid):
    lines = sec_lines(text, "## 7. Stage B", "## 8. Stage C") if rid.startswith("PB") else \
        sec_lines(text, "## 5. Defaults", "## 6. Stage A: D1") if rid.startswith("P0") else \
        sec_lines(text, "## 9. Aggregate predictions", "## 10. Bases")
    hits = [ln for ln in lines if ln.startswith(f"| {rid} |")]
    if rid.startswith("P0"):
        return hits  # the defaults table line and the expansion table line
    if len(hits) != 1:
        raise SystemExit(f"{rid}: {len(hits)} lines")
    return hits[0]


ENTRY = re.compile(r"^(?:(?P<prefix>[^:]+): )?(?P<pred>.+?) \((?P<conf>[0-9.]+(?: / [0-9.]+)*)\)$")


def parse_entry(t):
    mt = ENTRY.match(t)
    if not mt:
        raise SystemExit(f"cannot parse entry {t!r}")
    return mt.group("prefix"), mt.group("pred"), [float(x) for x in mt.group("conf").split(" / ")]


def codes(pred):
    """'NI ×3' -> [NI, NI, NI]; 'T / I / I' -> [T, I, I]; '– / T / T' -> [–, T, T]."""
    if pred.endswith(" ×3"):
        return [pred[:-3]] * 3
    parts = [p.strip() for p in pred.split(" / ")]
    if len(parts) != 3:
        raise SystemExit(f"not three margins: {pred!r}")
    return parts


def per_margin_conf(confs, cds):
    """One confidence for every cell of the entry, or one per margin; a confidence beside '–' entries applies to the
    other entries only (predictions 2 item 1)."""
    if len(confs) == 3:
        return confs
    if len(confs) == 1:
        return [confs[0]] * 3
    raise SystemExit(f"confidences {confs} against {cds}")


def cls_path(s, rd, m):
    return ["settings", s, "readings", rd, "cls", m]


def build():
    raw, text, src = load_frozen()
    cells = []
    s1_text = quote(text, "S1 voids the narrow M1 cells (PB-1, PB-3, PB-5, PB-7, PB-9, PB-11), and the default cells "
                          "on those six settings.")

    # ------------------------------------------------------------------------------------------- rows PB-1..PB-17
    COL7 = ["ID", "Draw, setting", "Main class", "Main labels hi", "Main labels lo", "KL_o", "`primary` class", "Other"]
    COL72 = ["ID", "Draw, setting", "Main class", "Main labels hi", "Main labels lo", "`primary` class", "Other"]
    head71 = quote(text, "| ID | Draw, setting | Main class | Main labels hi | Main labels lo | KL_o | `primary` class "
                         "| Other |")
    head72 = quote(text, "| ID | Draw, setting | Main class | Main labels hi | Main labels lo | `primary` class | "
                         "Other |")
    if columns_of(head71) != COL7 or columns_of(head72) != COL72:
        raise SystemExit("section 7 table headers")
    prim_note = quote(text, "On the M1 draws `primary` = pp-c by construction (nothing forced), so the `primary` "
                            "column is also the pp-c prediction.")

    def add(c):
        cells.append(c)

    def base(rid, draw, setting, col, colname, entry, line, coltext, entrytext, conf, kind, quantity, reading,
             margin, bracket, predicted, ptext, record, extra=None):
        c = dict(id=None, row=rid, stage="B", draw=draw, draw_id=dict((d[0], d[1]) for d in DRAWS)[draw],
                 draw_name=DRAW_NAME[draw], setting=setting, kind=kind, quantity=quantity, reading=reading,
                 margin=margin, bracket=bracket, family=None, predicted=predicted, predicted_text=ptext,
                 tolerance=None, confidence=conf, record=record, column=col, column_name=colname, entry=entry,
                 s1_void=(draw in M1 and setting == "narrow"),
                 frozen_text=quote(text, line), frozen_column=quote(text, coltext),
                 frozen_entry=quote(text, entrytext))
        if c["s1_void"]:
            c["s1_frozen_text"] = s1_text
        if extra:
            c.update(extra)
        return c

    def row(rid, draw, settings, draw_text, cols, table):
        """cols: one list of entry specs per column after 'Draw, setting' (expected text, handler)."""
        line = row_line(text, rid)
        cl = columns_of(line)
        names = COL7 if table == "7.1" else COL72
        if len(cl) != len(names):
            raise SystemExit(f"{rid}: {len(cl)} columns")
        if cl[0] != rid or cl[1] != draw_text:
            raise SystemExit(f"{rid}: frozen {cl[:2]} != {[rid, draw_text]}")
        for ci, spec in enumerate(cols, start=2):
            coltext = cl[ci]
            want = "; ".join(e[0] for e in spec) if spec else None
            if spec is None or spec == []:
                continue
            if coltext != want:
                raise SystemExit(f"{rid} column {names[ci]!r}: frozen {coltext!r} != {want!r}")
            for ei, (etext, handler) in enumerate(spec, start=1):
                if handler is None:
                    continue
                for s in settings:
                    for c in handler(rid, draw, s, ci, names[ci], ei, line, coltext, etext):
                        add(c)

    # handlers --------------------------------------------------------------------------------------------------
    def h_class(reading_key, quantity=None):
        def h(rid, draw, s, ci, cn, ei, line, coltext, etext):
            prefix, pred, confs = parse_entry(etext)
            rd = READING[prefix] if prefix else reading_key
            if prefix and READING[prefix] != rd and reading_key is not None:
                raise SystemExit(f"{rid}: prefix {prefix} against {reading_key}")
            cds = codes(pred)
            cf = per_margin_conf(confs, cds)
            out = []
            for j, m in enumerate(MARGINS):
                if cds[j] in ("–", "-"):
                    continue
                out.append(base(rid, draw, s, ci, cn, ei, line, coltext, etext, cf[j], "class",
                                quantity or f"{rd} class", rd, m, None, dict(op="eq", value=CLS[cds[j]]), cds[j],
                                dict(value=cls_path(s, rd, m))))
            return out
        return h

    def h_label(bracket):
        def h(rid, draw, s, ci, cn, ei, line, coltext, etext):
            _, pred, confs = parse_entry(etext)
            cds = codes(pred)
            cf = per_margin_conf(confs, cds)
            out = []
            for j, m in enumerate(MARGINS):
                if cds[j] in ("–", "-"):
                    continue  # predictions 2 item 1: '–' entries are not cells
                out.append(base(rid, draw, s, ci, cn, ei, line, coltext, etext, cf[j], "label",
                                f"main label at {bracket}", "main", m, bracket, dict(op="eq", value=LAB[cds[j]]),
                                cds[j],
                                dict(value=["settings", s, "labels", f"main/{m}:{bracket}"],
                                     reason=["settings", s, "threshold", "readings", "main", "labels",
                                             f"{m}:{bracket}", "reason"],
                                     gate_class=cls_path(s, "main", m),
                                     gate_rule=("class is non_identifiable" if bracket == "hi" else
                                                "class is non_identifiable or non_identifiable(tol_dependent)"))))
            return out
        return h

    def h_klo(rid, draw, s, ci, cn, ei, line, coltext, etext):
        _, pred, confs = parse_entry(etext)
        op, v = {"≤ 10⁻⁵": ("le", 1e-5), "≤ 0.066": ("le", 0.066), "≤ 0.02": ("le", 0.02),
                 "≤ 0.005": ("le", 0.005), "> 2.30": ("gt", 2.30)}[pred]
        return [base(rid, draw, s, ci, cn, ei, line, coltext, etext, confs[0], "number",
                     "KL_o of main (the best overlapping row's KL; w* not documented)", "main", None, None,
                     dict(op=op, value=v), pred,
                     dict(value=["settings", s, "readings", "main", "kl_overlapping"],
                          facts=["settings", s, "readings", "main", "best_overlapping"],
                          row_key="best_overlapping"))]

    def h_nearest(rid, draw, s, ci, cn, ei, line, coltext, etext):
        _, pred, confs = parse_entry(etext)
        bound = {"nearest disjoint KL > 2.30": 2.30, "nearest disjoint KL > 23.03": 23.03}[pred]
        return [base(rid, draw, s, ci, cn, ei, line, coltext, etext, confs[0], "number",
                     "nearest disjoint KL: KL of main's best disjoint row (readings.main.best_disjoint)", "main",
                     None, None, dict(op="gt", value=bound), pred[len("nearest disjoint KL "):],
                     dict(value=["settings", s, "readings", "main", "best_disjoint", "kl"],
                          facts=["settings", s, "readings", "main", "best_disjoint"],
                          also=["settings", s, "readings", "main", "best_tol_dependent"],
                          row_key="best_disjoint"))]

    def h_rel(reading_a, reading_b, quantity):
        def h(rid, draw, s, ci, cn, ei, line, coltext, etext):
            _, pred, confs = parse_entry(etext)
            cf = per_margin_conf(confs, None)
            return [base(rid, draw, s, ci, cn, ei, line, coltext, etext, cf[j], "relational", quantity, reading_a,
                         m, None, dict(op="equal", a=reading_a, b=reading_b), pred,
                         dict(value_a=cls_path(s, reading_a, m), value_b=cls_path(s, reading_b, m)),
                         extra=dict(reading_b=reading_b))
                    for j, m in enumerate(MARGINS)]
        return h

    def h_witness(rid, draw, s, ci, cn, ei, line, coltext, etext):
        _, pred, confs = parse_entry(etext)
        if pred != "the best ln-3 witness is a P1 trim below 4 %":
            raise SystemExit(pred)
        return [base(rid, draw, s, ci, cn, ei, line, coltext, etext, confs[0], "witness",
                     "main's best ln-3 witness: a world whose only fault is wrong_impeller_or_trim on host P1, on its "
                     "sub side (below 4 %)", "main", "ln3", None,
                     dict(op="world", only=True, fault="wrong_impeller_or_trim", host="P1", side="sub", below=4.0),
                     pred,
                     dict(gate_class=cls_path(s, "main", "ln3"),
                          row_ni=["settings", s, "readings", "main", "best_disjoint"],
                          row_nit=["settings", s, "readings", "main", "best_tol_dependent"],
                          ln3_threshold_key="ln3"))]


    T = lambda t, h=None: (t, h)  # noqa: E731
    P = h_class("primary", "primary class (on HEAD M1 draws also the pp-c prediction: primary = pp-c by "
                           "construction, nothing forced)")
    MAIN = h_class("main", "main class")

    # 7.1 -----------------------------------------------------------------------------------------------------
    m1 = [
        ("PB-1", "k10022-M1_2", "narrow", "k10022 M1@2 narrow (gold none)",
         ["NI ×3 (0.95)", "T ×3 (0.65)", "I ×3 (0.9)", "≤ 10⁻⁵ (0.85)", "NI ×3 (0.9)"], ["po: Ab ×3 (0.85)"]),
        ("PB-2", "k10022-M1_2", "wide", "k10022 M1@2 wide",
         ["NI ×3 (0.95)", "I / I / I (0.5 / 0.6 / 0.65)", "I ×3 (0.9)", "≤ 10⁻⁵ (0.85)", "NI ×3 (0.9)"],
         ["po: Ab ×3 (0.85)"]),
        ("PB-3", "k10022-M1_3", "narrow", "k10022 M1@3 narrow",
         ["NI ×3 (0.95)", "I ×3 (0.75)", "I ×3 (0.95)", "> 2.30 (0.6)", "NI ×3 (0.9)"], ["po: NI ×3 (0.6)"]),
        ("PB-4", "k10022-M1_3", "wide", "k10022 M1@3 wide",
         ["NI ×3 (0.95)", "I ×3 (0.85)", "I ×3 (0.95)", "≤ 0.066 (0.7)", "NI ×3 (0.9)"], ["po: Ab ×3 (0.6)"]),
        ("PB-5", "k10042-M1_2", "narrow", "k10042 M1@2 narrow (gold uv 42.2)",
         ["NI ×3 (0.9)", "T ×3 (0.65)", "I ×3 (0.8)", "≤ 0.02 (0.65)", "Ab ×3 (0.7)"], ["pp-f: NI ×3 (0.7)"]),
        ("PB-6", "k10042-M1_2", "wide", "k10042 M1@2 wide",
         ["NI ×3 (0.95)", "I / I / I (0.5 / 0.55 / 0.6)", "I ×3 (0.85)", "≤ 0.005 (0.6)", "Ab ×3 (0.8)"],
         ["pp-f: NI ×3 (0.7)"]),
        ("PB-7", "k10042-M1_3", "narrow", "k10042 M1@3 narrow",
         ["NI ×3 (0.95)", "I ×3 (0.7)", "I ×3 (0.95)", "> 2.30 (0.6)", "NI ×3 (0.6)"], ["pp-f: NI ×3 (0.8)"]),
        ("PB-8", "k10042-M1_3", "wide", "k10042 M1@3 wide",
         ["NI ×3 (0.95)", "I ×3 (0.8)", "I ×3 (0.95)", "≤ 0.066 (0.65)", "Ab ×3 (0.6)"], ["pp-f: NI ×3 (0.75)"]),
        ("PB-9", "k10002-M1_2", "narrow", "k10002 M1@2 narrow (gold worn 11.9)",
         ["Ab ×3 (0.65)", "–", "–", "≤ 0.066 (0.65)", "Ab ×3 (0.65)"],
         ["`classic`: MC ×3 (0.7)", "mm: Ab ×3 (0.6)"]),
        ("PB-10", "k10002-M1_2", "wide", "k10002 M1@2 wide",
         ["NI ×3 (0.55 / 0.85 / 0.85)", "T / I / I (0.5 / 0.8 / 0.8)", "I ×3 (0.5 / 0.85 / 0.85)",
          "≤ 0.066 (0.6)", "Ab ×3 (0.6)"],
         ["pp-f: NI ×3 (0.5 / 0.7 / 0.7)", "`classic`: MC / NI / NI (0.7 / 0.85 / 0.85)",
          "mm: Ab / NI / NI (0.35 / 0.8 / 0.8)"]),
        ("PB-11", "k10002-M1_3", "narrow", "k10002 M1@3 narrow",
         ["MP ×3 (0.55)", "–", "–", "> 2.30 (0.6)", "MP ×3 (0.55)"],
         ["`classic`: MC ×3 (0.7)", "mm: MP ×3 (0.6)"]),
        ("PB-12", "k10002-M1_3", "wide", "k10002 M1@3 wide",
         ["NI ×3 (0.9)", "I ×3 (0.65)", "I ×3 (0.9)", "≤ 0.066 (0.6)", "Ab ×3 (0.55)"], ["pp-f: NI ×3 (0.7)"]),
    ]
    for rid, draw, s, dtext, five, other in m1:
        cols = [
            [T(five[0], MAIN)],
            [T(five[1], None if five[1] == "–" else h_label("hi"))],
            [T(five[2], None if five[2] == "–" else h_label("lo"))],
            [T(five[3], h_klo)],
            [T(five[4], P)],
            [T(e, h_class(None)) for e in other],
        ]
        row(rid, draw, [s], dtext, cols, "7.1")

    # 7.2 -----------------------------------------------------------------------------------------------------
    row("PB-13", "k10022-clean", ["narrow"], "k10022 clean narrow (gold none; `pipe_scaling` forced)",
        [[T("Ab ×3 (0.85)", MAIN)], [T("–")], [T("–")],
         [T("Ab ×3 (0.9)", h_class("primary", "primary class"))],
         [T("nearest disjoint KL > 2.30 (0.85)", h_nearest)]], "7.2")
    row("PB-14", "k10022-clean", ["wide"], "k10022 clean wide",
        [[T("Ab / NI / NI (0.8 / 0.55 / 0.6)", MAIN)], [T("– / T / T (0.6)", h_label("hi"))],
         [T("– / T / T (0.6)", h_label("lo"))], [T("Ab ×3 (0.7)", h_class("primary", "primary class"))],
         [T("pp-c = main (0.85)", h_rel("parsimony_pairs", "main", "pp-c class = main class (relational)")),
          T("`classic`: Ab ×3 (0.8)", h_class(None)), T("mm: Ab ×3 (0.8)", h_class(None))]], "7.2")
    row("PB-15", "k12006", ["narrow", "wide"], "k12006 narrow and wide (gold none)",
        [[T("Ab ×3 (0.9)", MAIN)], [T("–")], [T("–")],
         [T("follows from main (by construction)", None)],
         [T("nearest disjoint KL > 23.03 (0.85)", h_nearest)]], "7.2")
    row("PB-16", "k12000", ["wide"], "k12000 wide (gold trim 5.229 on P1)",
        [[T("Ab / NI / NI (0.55 / 0.6 / 0.65)", MAIN)], [T("– / T / T (0.65)", h_label("hi"))],
         [T("– / T / T (0.55)", h_label("lo"))],
         [T("= main (0.85)", h_rel("primary", "main", "primary class = main class (relational)"))],
         [T("the best ln-3 witness is a P1 trim below 4 % (0.7)", h_witness),
          T("po: Ab / PCb / PCb (0.55 / 0.6 / 0.6)", h_class(None)), T("`classic`: Ab ×3 (0.75)", h_class(None))]],
        "7.2")
    row("PB-17", "k12000", ["narrow"], "k12000 narrow",
        [[T("Ab ×3 (0.55)", MAIN)], [T("–")], [T("–")], [T("follows from main (by construction)", None)],
         [T("`classic`: Ab ×3 (0.85)", h_class(None)), T("po: Ab ×3 (0.55)", h_class(None))]], "7.2")

    row_cells = list(cells)

    # ------------------------------------------------------------------------------------------- defaults P0-1..5
    p0 = {}
    for pid in ("P0-1", "P0-2", "P0-3", "P0-4", "P0-5", "P0-6"):
        lines = row_line(text, pid)
        if len(lines) != 2:
            raise SystemExit(f"{pid}: {len(lines)} lines")
        p0[pid] = dict(row=quote(text, lines[0]), expansion=quote(text, lines[1]), cols=columns_of(lines[0]),
                       exp_cols=columns_of(lines[1]))
    # the 10-08 classes behind P0-1 and P0-2
    ten = {}
    tl = sec_lines(text, "**The 10-08 classes behind P0-1 and P0-2**", "**How the defaults expand into cells**")
    for d in DRAWS:
        hit = [ln for ln in tl if ln.startswith(f"| {d[2]} |")]
        if len(hit) != 1:
            raise SystemExit(f"10-08 table: {d[2]}")
        cl = columns_of(hit[0])
        ten[d[0]] = dict(main_narrow=cl[1], main_wide=cl[2], gp_narrow=cl[3], gp_wide=cl[4],
                         frozen_text=quote(text, hit[0]))
    ten_source = quote(text, "Source: `D:/worldparts-data/labeller/runs/dev-20261008-review/records.jsonl` (line 1 D1, "
                             "line 5 k12000) and `D:/worldparts-data/labeller/runs/dev-20261008-review-B/records.jsonl` "
                             "(lines 1–8: k10022 M1_2, k10022 M1_3, k10042 M1_2, k10042 M1_3, k10002 M1_2, k10002 M1_3, "
                             "k10022 clean, k12006). P0-1 reads `settings.<setting>.class`; P0-2 reads "
                             "`settings.<setting>.readings.generator_policy.cls`.")

    both = ["narrow", "wide"]
    EXP = {
        # (draw, settings) in section 5's expansion order ("draws as listed there, narrow before wide")
        "P0-1": [("k10022-M1_2", both), ("k10022-M1_3", both), ("k10042-M1_2", both), ("k10042-M1_3", both),
                 ("k10022-clean", ["narrow"]), ("k12006", both)],
        # "every stage-B draw, both settings": the draws in the order of the 10-08 table it reads ("above")
        "P0-2": [(d[0], both) for d in DRAWS],
        "P0-3": [("k10022-M1_2", both), ("k10022-M1_3", both), ("k10042-M1_2", both), ("k10042-M1_3", both),
                 ("k10002-M1_3", ["wide"]), ("k12006", both), ("k12000", both)],
        "P0-4": [("k10022-M1_2", both), ("k10022-M1_3", both), ("k10002-M1_2", ["narrow"]),
                 ("k10002-M1_3", ["narrow"]), ("k10022-clean", both), ("k12006", both), ("k12000", both)],
        "P0-5": [("k10042-M1_2", both), ("k10042-M1_3", both), ("k10002-M1_2", both), ("k10002-M1_3", both),
                 ("k10022-clean", ["narrow"]), ("k12006", both)],
    }
    STAGE_C_SETTINGS = {"P0-1": 0, "P0-2": 6, "P0-3": 0, "P0-4": 5, "P0-5": 0}
    defaults = []
    for pid, lst in EXP.items():
        pr = p0[pid]
        conf_txt = pr["cols"][2]
        conf = {"P0-1": 0.8, "P0-2": 0.85, "P0-3": 0.8, "P0-4": 0.75, "P0-5": 0.75}[pid]
        if not conf_txt.startswith(str(conf)):
            raise SystemExit(f"{pid}: confidence {conf_txt!r}")
        n0 = len(cells)
        k = 0
        for draw, sts in lst:
            for s in sts:
                k += 1
                common = dict(row=pid, stage="B", draw=draw, draw_id=dict((d[0], d[1]) for d in DRAWS)[draw],
                              draw_name=DRAW_NAME[draw], setting=s, family=None, bracket=None, tolerance=None,
                              confidence=conf, expansion_index=k - 1, column=None, entry=None,
                              s1_void=(draw in M1 and s == "narrow"), frozen_text=pr["row"],
                              frozen_expansion_row=pr["expansion"])
                if common["s1_void"]:
                    common["s1_frozen_text"] = s1_text
                for m in MARGINS:
                    c = dict(common, id=None, margin=m)
                    if pid in ("P0-1", "P0-2"):
                        col = ("main_" if pid == "P0-1" else "gp_") + s
                        cds = codes(ten[draw][col])
                        j = MARGINS.index(m)
                        rd = "classic" if pid == "P0-1" else "generator_policy"
                        c.update(kind="class", reading=rd,
                                 quantity=(f"classic class = the 10-08 main class ({ten[draw][col]})" if pid == "P0-1"
                                           else f"generator_policy class = the 10-08 gp class ({ten[draw][col]})"),
                                 predicted=dict(op="eq", value=CLS[cds[j]]), predicted_text=cds[j],
                                 record=dict(value=cls_path(s, rd, m)), frozen_ten_oh_eight=ten[draw]["frozen_text"],
                                 frozen_ten_oh_eight_source=ten_source)
                    else:
                        ra, rb, q = {"P0-3": ("mag_margin", "main", "mm class = main class (relational)"),
                                     "P0-4": ("parsimony_pairs_fitted", "parsimony_pairs",
                                              "pp-f class = pp-c class (relational)"),
                                     "P0-5": ("parsimony_order", "parsimony_pairs",
                                              "po class = pp-c class (relational)")}[pid]
                        c.update(kind="relational", reading=ra, reading_b=rb, quantity=q,
                                 predicted=dict(op="equal", a=ra, b=rb),
                                 predicted_text={"P0-3": "mm = main", "P0-4": "pp-f = pp-c",
                                                 "P0-5": "po = pp-c"}[pid],
                                 record=dict(value_a=cls_path(s, ra, m), value_b=cls_path(s, rb, m)))
                    cells.append(c)
        got = cells[n0:]
        n_set = len(got) // 3
        n_s1 = sum(c["s1_void"] for c in got) // 3
        exp = pr["exp_cols"]
        mt = re.match(r"^(\d+)(?: \+ (\d+))?; (\d+)(?: \+ (\d+))?$", exp[2])
        mt2 = re.match(r"^(\d+); (\d+)$", exp[3])
        if not mt or not mt2:
            raise SystemExit(f"{pid}: expansion counts {exp[2:]}")
        want_set = int(mt.group(1))
        want_c = int(mt.group(3))
        want_stage_c = int(mt.group(2) or 0)
        if (want_set - STAGE_C_SETTINGS[pid], 3 * (want_set - STAGE_C_SETTINGS[pid])) != (n_set, len(got)) and \
                pid != "P0-2":
            raise SystemExit(f"{pid}: {n_set} settings / {len(got)} cells against the table's {exp[2]}")
        if pid == "P0-2" and (want_set, want_c) != (n_set, len(got)):
            raise SystemExit(f"{pid}: {n_set} settings / {len(got)} cells against the table's {exp[2]}")
        if (int(mt2.group(1)), int(mt2.group(2))) != (n_s1, 3 * n_s1):
            raise SystemExit(f"{pid}: {n_s1} narrow M1 settings against the table's {exp[3]}")
        stage_c = (want_stage_c if pid == "P0-2" else STAGE_C_SETTINGS[pid])
        defaults.append(dict(
            id=pid, frozen_text=pr["row"], frozen_expansion_row=pr["expansion"], confidence=conf,
            stage_B_settings=n_set, stage_B_cells=len(got), void_S1_settings=n_s1, void_S1_cells=3 * n_s1,
            scored_at_stage_B_cells=len(got) - 3 * n_s1,
            stage_C_settings_not_transcribed=stage_c, stage_C_cells_not_transcribed=3 * stage_c,
            table_counts=dict(settings_cells=exp[2], narrow_M1=exp[3]),
            expansion_order=[[DRAW_NAME[d], s] for d, sts in lst for s in sts]))

    # ------------------------------------------------------------------------------------------------- P0-6
    p6 = p0["P0-6"]
    cand = []
    for i, d in enumerate(DRAWS):
        for s in (["wide"] if d[0] in M1 else both):
            cand.append(dict(draw=d[0], draw_name=d[2], draw_id=d[1], setting=s, draw_index=i))
    p0_6 = dict(
        id="P0-6", frozen_text=p6["row"], frozen_expansion_row=p6["expansion"], confidence=0.85,
        readings=["primary", "unforced", "parsimony_pairs"],
        rule=("set by the run: one cell per reading (primary, unforced, pp-c), draw, setting, margin and bracket where "
              "that reading's class and main's class are both NI at that margin (hi), or both NI or NI(tol) (lo). "
              "Where nothing was forced, only the pp-c cell counts. A cell hits when the reading's label equals "
              "main's label there; it is void when either label is void, missing or 'undecided' (budget)."),
        forced_rule=("something was forced in a setting when its record holds a forced row (stage 1f): a hypotheses "
                     "row with forced true, or a non-empty stage1f.fits"),
        candidates=cand,
        void_S1=dict(settings=[[DRAW_NAME[d], "narrow"] for d in [x[0] for x in DRAWS] if d in M1],
                     note="P0-6's cells on the six narrow M1 settings are void by S1; their number is not set, "
                          "because the run sets P0-6's cells and these settings were not run",
                     frozen_text=s1_text),
        not_on=quote(text, "Where nothing was forced, `unforced` = main and `primary` = pp-c by construction, so only "
                           "the pp-c cell counts there; on D1 no cell counts."))

    # ------------------------------------------------------------------------------------------- ids and order
    for n, c in enumerate(cells):
        c["id"] = cell_id(c)
        c["order"] = n + 1
    ids = [c["id"] for c in cells]
    if len(set(ids)) != len(ids):
        dup = sorted({i for i in ids if ids.count(i) > 1})
        raise SystemExit(f"duplicate ids {dup[:5]}")
    for c in cells:
        if c["predicted_text"] in ("–", "-"):
            raise SystemExit(f"{c['id']}: a '–' entry is not a cell")

    # ------------------------------------------------------------------------------------------- counts
    def count(lst):
        out = {}
        for c in lst:
            k = f"{c['draw_name']} {c['setting']}"
            o = out.setdefault(k, dict(row_cells=0, default_cells=0, void_S1=0, scored_at_B=0))
            o["row_cells" if c["row"].startswith("PB") else "default_cells"] += 1
            o["void_S1" if c["s1_void"] else "scored_at_B"] += 1
        return out

    rows_scored = sum(1 for c in row_cells if not c["s1_void"])
    rows_void = sum(1 for c in row_cells if c["s1_void"])
    dcells = cells[len(row_cells):]
    d_scored = sum(1 for c in dcells if not c["s1_void"])
    d_void = sum(1 for c in dcells if c["s1_void"])
    per_row = {}
    for c in row_cells:
        per_row.setdefault(c["row"], [0, 0])[1 if c["s1_void"] else 0] += 1

    # the expected row counts, from the frozen rows (each "×3" and "/" entry counts three; '–' entries none)
    want_rows = {"PB-1": 16, "PB-2": 16, "PB-3": 16, "PB-4": 16, "PB-5": 16, "PB-6": 16, "PB-7": 16, "PB-8": 16,
                 "PB-9": 13, "PB-10": 22, "PB-11": 13, "PB-12": 16, "PB-13": 7, "PB-14": 19, "PB-15": 8,
                 "PB-16": 17, "PB-17": 9}
    got_rows = {r: v[0] + v[1] for r, v in per_row.items()}
    if got_rows != want_rows:
        raise SystemExit(f"row counts {got_rows} != {want_rows}")
    if (rows_scored, rows_void, d_scored, d_void) != (162, 90, 129, 66):
        raise SystemExit(f"counts {rows_scored, rows_void, d_scored, d_void}")

    # ------------------------------------------------------------------------------------------- aggregates
    def pg(pid):
        return quote(text, row_line(text, pid))

    vac = quote(text, "An aggregate is void when its scope holds nothing to check: PG-2 when no new certificate was "
                      "written; PG-3a, PG-3b and PG-5 when no main label at hi exists on the draws or stages they "
                      "name; PG-4 and PG-6 when no main label exists in stages A–C; PG-7 when no fill-twin row was "
                      "built. A vacuous truth is not a hit.")
    notrun = quote(text, "An aggregate is void when a stage in its scope did not run.")
    with_c = quote(text, "Then PG-2 to PG-7, which go with stage C.")
    aggregates = [
        dict(id="PG-2", frozen_text=pg("PG-2"), confidence=0.95, scope_stages=["A", "B", "C"], scored_with="C",
             stage_B_part="each stage-B record's top-level 'verify' list: every entry ok"),
        dict(id="PG-3a", frozen_text=pg("PG-3a"), confidence=0.85, scope_stages=["B", "C"], scored_with="C",
             scope_draws_stage_B=["k10022 clean", "k12006"],
             stage_B_part="main labels at hi that are interior, on k10022 clean and k12006 (both settings)"),
        dict(id="PG-3b", frozen_text=pg("PG-3b"), confidence=0.85, scope_stages=["B", "C"], scored_with="C",
             scope_draws_stage_B=["k12000"],
             stage_B_part="worlds interior at hi on k12000 (families' interior worlds and the flip test's rows, every "
                          "labelled reading) whose answer names a counted fault (a 'counted' side); a world answering "
                          "'no fault' is by construction (not scored)",
             by_construction=quote(text, "(A world answering \"no fault\" cannot be: by construction, not scored)")),
        dict(id="PG-4", frozen_text=pg("PG-4"), confidence=0.65, scope_stages=["A", "B", "C"], scored_with="C",
             stage_B_part="undecided main labels in the stage-B records (and among the predicted main label cells)"),
        dict(id="PG-5", frozen_text=pg("PG-5"), confidence=0.6, scope_stages=["A", "B", "C"], scored_with="C",
             stage_B_part="main labels at hi that are near_threshold in the stage-B records"),
        dict(id="PG-6", frozen_text=pg("PG-6"), confidence=0.75, scope_stages=["A", "B", "C"], scored_with="C",
             stage_B_part="main labels that are gold_near_threshold in the stage-B records"),
        dict(id="PG-7", frozen_text=pg("PG-7"), confidence=0.6, scope_stages=["A", "B", "C"], scored_with="C",
             stage_B_part="main classes recomputed from each stage-B setting's listed rows with and without the rows "
                          "of source fill_twin (the prediction names k10002 M1@2 wide, power 0.10)"),
    ]
    for a_ in aggregates:
        a_["void_rules"] = [vac, notrun]
        a_["why_not_at_B"] = with_c
    not_in_scope = [dict(id="PG-1", frozen_text=pg("PG-1"), why="stage A only (scored with stage A)")]

    by_construction = [quote(text, ln) for ln in (
        "| `unforced` = main, and `primary` = pp-c, where nothing was forced | the same rows |",
        "| KL_o = 0 where w* is documented | w* is a row at KL 0 (design Default 27) |",
        "| po = Ab on documented gold-none draws | w* at KL 0 drops every single |",
        "| on documented single-fault golds, pp-c and pp-f drop every pair witness | w* at KL 0 is a single |",
        "| a reading that only removes rows (`unforced`, `primary`, pp, po) is never NI where main is not | no witness "
        "is added |",
        "| a label interior at hi is interior at lo | design §6.1 (N3) |",
        "| on k12000, k13016, k13024 and k13064, no world answering \"no fault\" is interior at hi | the gold's fault "
        "lies within τ_hi of its minimum, so the gold-side flip gives \"no fault\" (N1) |",
        "| on k10002 narrow, the fill twin is not a member | worn pump and trim both act on `pump:TP1`, and narrow "
        "pairs must be component-disjoint |")]

    sec2 = A.section(text, "## 2. Scoring rule (fixed before any run)", "## 3. Defect checklist")
    sec3 = A.section(text, "## 3. Defect checklist (yes or no per item, per cell)", "## 4. Abbreviations")
    checklist = []
    for ln in sec3.splitlines():
        ln = ln.strip()
        mt = re.match(r"^(\d+)\. \*\*", ln)
        if mt:
            checklist.append(dict(item=int(mt.group(1)), frozen_text=quote(text, ln)))
    if [c["item"] for c in checklist] != list(range(1, 16)):
        raise SystemExit("checklist items")

    draws = {}
    for i, (key, did, name, path, is_m1) in enumerate(DRAWS):
        draws[key] = dict(stage="B", draw_id=did, name=name, path=path, run_list_index=i,
                          settings_run=["wide"] if is_m1 else ["narrow", "wide"],
                          settings_void_S1=["narrow"] if is_m1 else [],
                          w_star_documented=not is_m1, sentence=True,
                          forced_expected=(key == "k10022-clean"),
                          ten_oh_eight=dict(ten[key], frozen_source=ten_source))
    run_list = quote(text, "| B | run 1's k10022, k10042 and k10002 at M1_2 and M1_3 "
                           "(`D:/worldparts-data/mutation/pilot-m1m1b-20261007/draws/k<k>/M1_<d>.pkl`); k10022 "
                           "`clean.pkl` (same folder); k12006 and k12000 (`D:/worldparts-data/labeller/fixtures/"
                           "ops-f3-c12006-0`, `…/ops-f3-c12000-0`) |")

    by_draw = count(cells)
    out = dict(
        schema="submin-cells/1",
        stage="B",
        built_by="build_cells_stageB.py",
        frozen_file="opsbench/pilots/LABELLER-SUBMIN-PREDICTIONS-2026-10-13.md",
        frozen_source=src,
        frozen_commit=FREEZE_COMMIT,
        frozen_blob=FROZEN_BLOB,
        frozen_sha256=hashlib.sha256(raw).hexdigest(),
        freeze_record=dict(speedups_in_force=["S1", "S4", "S8"],
                           frozen_text=quote(text, "speed-ups in force (design §9): **S1, S4 and S8**, the design's "
                                                   "recommendation, which the owner took on 2026-10-13. So:"),
                           frozen_S1=quote(text, "run 1's six M1 draws run wide only, and their narrow cells are "
                                                 "void;")),
        speedup_voids=dict(
            S1=dict(frozen_text=s1_text, cells=[c["id"] for c in cells if c["s1_void"]],
                    p0_6_settings=p0_6["void_S1"]["settings"],
                    reason="speed-up S1 of the freeze record: run 1's M1 draws ran wide only, so this narrow "
                           "setting was not run (stage not run for that setting)"),
            S4_S8=dict(frozen_text=quote(text, "S4 and S8 void no cell; the confidences below were set knowing they "
                                               "may be taken."))),
        margins=dict(keys=MARGINS, kl={"power_0.10": 0.0660, "ln3": 1.0986, "ln10": 2.3026},
                     labeller_thresholds={"power_0.10": 0.0659942, "ln3": 1.0986123, "ln10": 2.3025851},
                     frozen_text=quote(text, "**Margins:** power 0.10 (KL 0.0660), ln 3 (1.0986), ln 10 (2.3026).")),
        abbreviations=dict(classes=CLS, labels=LAB, readings=READING,
                           frozen_readings=quote(text, "**Readings:** main; `primary` (design §5.6: `parsimony_pairs` "
                                                       "counted on the unforced rows, on tickets with the sentence; "
                                                       "`unforced` elsewhere); `unforced`; `classic`; pp-c "
                                                       "`parsimony_pairs` counted; pp-f `parsimony_pairs` fitted; po "
                                                       "`parsimony_order` counted; cf `parsimony_counterfactual` (D1 "
                                                       "only); mm `mag_margin`; gp `generator_policy`.")),
        confidence_bands=[dict(name="<= 0.6", lo=None, hi=0.6), dict(name="0.65-0.75", lo=0.65, hi=0.75),
                          dict(name=">= 0.8", lo=0.8, hi=None)],
        run_list=run_list,
        draws=draws,
        primary_column_note=prim_note,
        tau_table=A.tau_table(),
        cells=cells,
        cell_count=dict(
            total_transcribed=len(cells), rows=dict(scored_at_B=rows_scored, void_S1=rows_void),
            defaults_P0_1_to_5=dict(scored_at_B=d_scored, void_S1=d_void),
            scored_at_B=rows_scored + d_scored, void_S1=rows_void + d_void,
            per_row={r: dict(scored_at_B=v[0], void_S1=v[1]) for r, v in per_row.items()},
            per_draw_setting=by_draw,
            p0_6="set by the run (candidates listed under p0_6); on the six narrow M1 settings void by S1, number not "
                 "set"),
        defaults=defaults,
        p0_6=p0_6,
        aggregates=aggregates,
        aggregates_not_in_stage_B_scope=not_in_scope,
        by_construction_not_scored=by_construction,
        scoring_rule_frozen_text=sec2,
        checklist=checklist,
        inspection_draw=dict(
            frozen_text=quote(text, "**The draw:** Python's `random.Random(s).sample(hits, k)` (the standard "
                                    "library's Mersenne Twister), in the run's interpreter. s = int(the first 8 hex "
                                    "digits of the freeze commit, 16); k is the stage's number of such misses."),
            frozen_order=quote(text, "**The order of `hits`:** the stage's scored hits in this file's order. First the "
                                     "row cells, by ID (PB-1 to PB-17, PC-1 to PC-6), each row's columns left to "
                                     "right. Then the default cells: P0-1 to P0-5 in §5's expansion order (draws as "
                                     "listed there, narrow before wide), then P0-6 by reading (`primary`, `unforced`, "
                                     "pp-c), draw in §1's run-list order, narrow before wide. Then PG-2 to PG-7, which "
                                     "go with stage C. Within an entry, margins go power 0.10, ln 3, ln 10, and "
                                     "brackets hi before lo."),
            frozen_which=quote(text, "**Stages B and C,** each stage apart: it is applied to every miss at confidence "
                                     "≥ 0.85, and to the same number of hits drawn at random (all of the stage's hits "
                                     "if there are fewer)."),
            seed=int(FREEZE_COMMIT[:8], 16), seed_hex=FREEZE_COMMIT[:8],
            order_key=("row cells: (PB, row number, column, entry, setting narrow before wide, margin, bracket); "
                       "defaults P0-1..P0-5: (P0 number, expansion index, setting, margin); P0-6: (reading primary, "
                       "unforced, pp-c; draw run-list index; setting; margin; bracket)")),
    )
    with open(OUT, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(out, fh, indent=1, ensure_ascii=False)
        fh.write("\n")
    print(f"wrote {OUT} (frozen text from {src})")
    print(f"  rows PB-1..PB-17: {rows_scored} scored at stage B, {rows_void} void by S1")
    print(f"  defaults P0-1..P0-5: {d_scored} scored at stage B, {d_void} void by S1; P0-6 set by the run "
          f"({len(cand)} draw-settings x 3 readings x 3 margins x 2 brackets candidate positions)")
    for d in defaults:
        print(f"    {d['id']}: {d['stage_B_settings']} settings / {d['stage_B_cells']} cells; S1 void "
              f"{d['void_S1_settings']} / {d['void_S1_cells']}; stage C not transcribed {d['stage_C_cells_not_transcribed']}")
    for k, v in by_draw.items():
        print(f"    {k:22} {v}")
    print(f"  aggregates with stage B in scope (all scored with stage C): {[a_['id'] for a_ in aggregates]}")
    return 0


def columns_of(line):
    return [c.strip() for c in line.strip().strip("|").split("|")]


SHORT = {"main": "main", "primary": "primary", "parsimony_order": "po", "parsimony_pairs_fitted": "ppf",
         "parsimony_pairs": "ppc", "classic": "classic", "mag_margin": "mm", "generator_policy": "gp",
         "unforced": "unforced"}


def cell_id(c):
    rid = c["row"]
    if rid.startswith("PB"):
        parts = [rid]
        if rid == "PB-15":
            parts.append(c["setting"])
        k = c["kind"]
        if k == "class":
            parts.append(SHORT[c["reading"]])
        elif k == "label":
            parts.append(c["bracket"])
        elif k == "number":
            parts.append("klo" if c["record"].get("row_key") == "best_overlapping" else "nearest")
        elif k == "relational":
            parts.append(f"{SHORT[c['reading']]}_eq_{SHORT[c['reading_b']]}")
        elif k == "witness":
            parts.append("witness_ln3")
        if c["margin"] and k in ("class", "label", "relational"):
            parts.append(c["margin"])
        return ".".join(parts)
    return ".".join([rid, c["draw"], c["setting"], c["margin"]])


if __name__ == "__main__":
    sys.exit(build())
