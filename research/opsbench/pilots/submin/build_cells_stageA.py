"""Build cells-stageA.json from the frozen predictions file (read only).

The frozen file: ../LABELLER-SUBMIN-PREDICTIONS-2026-10-13.md, frozen at commit e1c1ff2 (blob 50339280...).
Every quoted text in the output ("frozen_*" fields) is cut from that file at build time, and the build fails if a
quote is not found there verbatim, so a checker can compare each cell with the frozen file.

Stage A is D1 (0bc65c2 dev ops-f3-002 attempt 0): rows PA-1 to PA-20 (63 cells). No default (P0-*) gives a stage-A
cell (each is listed with the frozen text that says why). PG-1 is a stage-A aggregate; PG-2 and PG-4 to PG-7 have
stage A in their scope and are scored with stage C (predictions 2 item 7); PG-3a and PG-3b name stage B and C draws
only.

Usage: python build_cells_stageA.py   (writes cells-stageA.json beside this file)
"""
import hashlib
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
FROZEN = os.path.normpath(os.path.join(HERE, "..", "LABELLER-SUBMIN-PREDICTIONS-2026-10-13.md"))
DESIGN = os.path.normpath(os.path.join(HERE, "..", "LABELLER-SUBMIN-DESIGN-2026-10-13.md"))
OUT = os.path.join(HERE, "cells-stageA.json")

FREEZE_COMMIT = "e1c1ff22c0e40c6fdbca22805709dfa85e7a3887"
FROZEN_BLOB = "503392800c010d7fda5cf8565d76a15b1d58a182"
MARGINS = ["power_0.10", "ln3", "ln10"]  # the record's margin keys, in the frozen order
MARGIN_TEXT = {"power_0.10": "power 0.10", "ln3": "ln 3", "ln10": "ln 10"}
CLS = {"NI": "non_identifiable", "NIt": "non_identifiable(tol_dependent)", "Ab": "absorbed",
       "MC": "misfit_answer_changing", "MP": "misfit_answer_preserving", "PCb": "parsimony_conflict (boundary)"}
LAB = {"I": "interior", "T": "threshold_tie", "N": "near_threshold", "G": "gold_near_threshold", "U": "undecided"}
D1_ID = "0bc65c2/dev/ops-f3-002/a000"


def git_blob_sha1(data):
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def load_frozen():
    with open(FROZEN, "rb") as fh:
        raw = fh.read()
    blob = git_blob_sha1(raw)
    if blob != FROZEN_BLOB:
        raise SystemExit(f"the predictions file is not the frozen blob: {blob} != {FROZEN_BLOB}")
    return raw, raw.decode("utf-8")


def quote(text, s):
    """s, checked to be a verbatim substring of the frozen file."""
    if s not in text:
        raise SystemExit(f"not found verbatim in the frozen file: {s!r}")
    return s


SECTIONS = {"PA": ("## 6. Stage A: D1", "## 7. Stage B"), "P0": ("## 5. Defaults", "## 6. Stage A: D1"),
            "PG": ("## 9. Aggregate predictions", "## 10. Bases")}


def row_line(text, rid):
    """The row's line in its own table (PA rows in 6, P0 in 5, PG in 9; section 11 repeats some ids)."""
    a, b = SECTIONS[rid[:2]]
    sec = text[text.index(a): text.index(b)]
    hits = [ln for ln in sec.splitlines() if ln.startswith(f"| {rid} |")]
    if len(hits) != 1:
        raise SystemExit(f"{rid}: {len(hits)} lines")
    return hits[0]


def columns(line):
    return [c.strip() for c in line.strip().strip("|").split("|")]


def gate_class(setting, reading, m):
    return ["settings", setting, "readings", reading, "cls", m]


def build():
    raw, text = load_frozen()
    cells = []

    def add_row(rid, entries):
        """entries: one dict per ';' entry of the row, in order: kind, quantity, reading, per-cell specs."""
        line = row_line(text, rid)
        cols = columns(line)
        _id, setting, item, pred, conf = cols
        pred_parts = [p.strip() for p in pred.split(";")]
        conf_parts = [c.strip() for c in conf.split(";")]
        if len(pred_parts) != len(entries) or len(conf_parts) not in (1, len(entries)):
            raise SystemExit(f"{rid}: entries {len(entries)} against prediction {pred_parts} / confidence {conf_parts}")
        item_parts = [p.strip() for p in item.split(";")] if len(entries) > 1 else [item]
        for k, e in enumerate(entries):
            ptxt = pred_parts[k]
            ctxt = conf_parts[k] if len(conf_parts) > 1 else conf_parts[0]
            if ptxt != e["expect_pred_text"]:
                raise SystemExit(f"{rid} entry {k + 1}: frozen prediction {ptxt!r} != {e['expect_pred_text']!r}")
            if ctxt != e["expect_conf_text"]:
                raise SystemExit(f"{rid} entry {k + 1}: frozen confidence {ctxt!r} != {e['expect_conf_text']!r}")
            confs = [float(x) for x in ctxt.split("/")]
            for j, spec in enumerate(e["cells"]):
                c = dict(spec)
                c.update(row=rid, stage="A", draw="D1", setting=setting, entry=k + 1,
                         confidence=confs[j] if len(confs) > 1 else confs[0],
                         frozen_text=quote(text, line), frozen_item=quote(text, item),
                         frozen_prediction=quote(text, pred), frozen_confidence=quote(text, conf),
                         frozen_entry_item=item_parts[k] if len(item_parts) == len(entries) else item,
                         frozen_entry_prediction=ptxt, frozen_entry_confidence=ctxt)
                for key in ("setting",):
                    if spec.get(key) not in (None, setting):
                        raise SystemExit(f"{rid}: setting mismatch")
                c["setting"] = setting
                cells.append(c)

    def per_margin(kind, quantity, reading, setting, predicted_codes, path_fn, extra=None, bracket=None, family=None):
        out = []
        for j, m in enumerate(MARGINS):
            code = predicted_codes[j]
            if kind == "class":
                pred = dict(op="eq", value=CLS[code])
            else:
                pred = dict(op="eq", value=LAB[code])
            c = dict(id=None, kind=kind, quantity=quantity, reading=reading, margin=m, bracket=bracket, family=family,
                     predicted=pred, predicted_text=code, tolerance=None, record=path_fn(m))
            if extra:
                c.update(extra(m))
            out.append(c)
        return out

    def cls_cells(setting, reading, quantity, codes, path=None):
        def pf(m):
            if path is not None:
                return dict(value=path(m))
            return dict(value=gate_class(setting, reading, m))
        return per_margin("class", quantity, reading, setting, codes, pf)

    def label_cells(setting, reading, quantity, codes, bracket):
        def pf(m):
            return dict(value=["settings", setting, "labels", f"{reading}/{m}:{bracket}"],
                        reason=["settings", setting, "threshold", "readings", reading, "labels", f"{m}:{bracket}",
                                "reason"],
                        gate_class=gate_class(setting, reading, m),
                        gate_rule=("class is non_identifiable" if bracket == "hi"
                                   else "class is non_identifiable or non_identifiable(tol_dependent)"))
        return per_margin("label", quantity, reading, setting, codes, pf, bracket=bracket)

    def fam_cell(setting, fam, fam_text, bracket, m="ln3"):
        return dict(id=None, kind="family_label", quantity=f"family label ({fam_text} family) of reading main",
                    reading="main", margin=m, bracket=bracket, family=fam, predicted=dict(op="eq", value=LAB["I"]),
                    predicted_text="I", tolerance=None,
                    record=dict(value=["settings", setting, "threshold", "readings", "main", "labels", f"{m}:{bracket}",
                                       "families", fam, 0],
                                value_alt=["settings", setting, "families", fam, "labels", f"main/{m}:{bracket}"],
                                reason=["settings", setting, "threshold", "readings", "main", "labels",
                                        f"{m}:{bracket}", "families", fam, 1],
                                within=["settings", setting, "threshold", "readings", "main", "labels",
                                        f"{m}:{bracket}", "within"],
                                gate_class=gate_class(setting, "main", m),
                                gate_rule=("class is non_identifiable" if bracket == "hi"
                                           else "class is non_identifiable or non_identifiable(tol_dependent)")
                                + "; and the family is in the cell's 'within' list (a row of the family disjoint "
                                  "from the gold at this bracket with KL within the margin, predictions 2 item 3)"))

    def klo_cell(setting, reading, op, value, ptext, quantity):
        return dict(id=None, kind="number", quantity=quantity, reading=reading, margin=None, bracket=None, family=None,
                    predicted=dict(op=op, value=value), predicted_text=ptext, tolerance=None,
                    record=dict(value=["settings", setting, "readings", reading, "kl_overlapping"],
                                facts=["settings", setting, "readings", reading, "best_overlapping"]))

    def band_cell(setting, fault, direction, pred, ptext, tol):
        return dict(id=None, kind="band_edge", quantity=f"{fault} band edge at ln 3, going {direction}",
                    reading="main", margin="ln3", bracket=None, family=None, predicted=pred, predicted_text=ptext,
                    tolerance=tol,
                    record=dict(band=["settings", setting, "band"], band_fault=fault,
                                value=["edges", "ln3", f"edge_{direction}"],
                                rule="predictions 2 item 3 'A band edge': the last grid point before the first point "
                                     "that is not a member or has KL > ln 3, walking outward from the profiled "
                                     "world's magnitude; the grid end when no point fails (labeller band_edges)"))

    S = "narrow"
    add_row("PA-1", [dict(expect_pred_text="NI ×3", expect_conf_text="0.95",
                          cells=cls_cells(S, "main", "main class", ["NI"] * 3))])
    add_row("PA-2", [dict(expect_pred_text="≤ 1·10⁻⁵", expect_conf_text="0.85",
                          cells=[klo_cell(S, "main", "le", 1e-5, "≤ 1·10⁻⁵",
                                          "KL_o of main (the best overlapping row's KL; w* not documented)")])])
    add_row("PA-3", [dict(expect_pred_text="T ×3", expect_conf_text="0.8",
                          cells=label_cells(S, "main", "main label at hi", ["T"] * 3, "hi"))])
    add_row("PA-4", [dict(expect_pred_text="I ×3", expect_conf_text="0.9",
                          cells=label_cells(S, "main", "main label at lo", ["I"] * 3, "lo"))])
    add_row("PA-5", [dict(expect_pred_text="NI ×3", expect_conf_text="0.9",
                          cells=cls_cells(S, "classic", "classic class", ["NI"] * 3)),
                     dict(expect_pred_text="> 2.30", expect_conf_text="0.9",
                          cells=[klo_cell(S, "classic", "gt", 2.30, "> 2.30", "classic KL_o")])])
    add_row("PA-6", [dict(expect_pred_text="NI ×3", expect_conf_text="0.9",
                          cells=cls_cells(S, "mag_margin", "mag_margin class", ["NI"] * 3)),
                     dict(expect_pred_text="MP ×3", expect_conf_text="0.85",
                          cells=cls_cells(S, "generator_policy", "generator_policy class", ["MP"] * 3))])
    cf = lambda s, part: (lambda m: ["settings", s, "readings", "parsimony_counterfactual", part, "cls", m])  # noqa: E731
    add_row("PA-7", [dict(expect_pred_text="Ab ×3", expect_conf_text="0.8",
                          cells=cls_cells(S, "parsimony_counterfactual.counted", "cf counted outcome", ["Ab"] * 3,
                                          path=cf(S, "counted"))),
                     dict(expect_pred_text="NI ×3", expect_conf_text="0.75",
                          cells=cls_cells(S, "parsimony_counterfactual.fitted", "cf fitted outcome", ["NI"] * 3,
                                          path=cf(S, "fitted")))])
    add_row("PA-8", [dict(expect_pred_text="5.75 ± 0.25", expect_conf_text="0.75",
                          cells=[band_cell(S, "wrong_impeller_or_trim", "up",
                                           dict(op="in", lo=5.5, hi=6.0, closed=True), "5.75 ± 0.25", "± 0.25")]),
                     dict(expect_pred_text="2.5 ± 1.0", expect_conf_text="0.5",
                          cells=[band_cell(S, "wrong_impeller_or_trim", "down",
                                           dict(op="in", lo=1.5, hi=3.5, closed=True), "2.5 ± 1.0", "± 1.0")])])
    W = "wide"
    add_row("PA-9", [dict(expect_pred_text="NI ×3", expect_conf_text="0.95",
                          cells=cls_cells(W, "main", "main class", ["NI"] * 3))])
    add_row("PA-10", [dict(expect_pred_text="≤ 1·10⁻⁵", expect_conf_text="0.8",
                           cells=[klo_cell(W, "main", "le", 1e-5, "≤ 1·10⁻⁵",
                                           "KL_o of main (the best overlapping row's KL; w* not documented)")])])
    pa11 = label_cells(W, "main", "main label at hi", ["I"] * 3, "hi")
    pa11[0]["claim_rule_cell"] = True
    pa11[0]["note"] = ("the claim-rule cell (predictions 6, 'PA-11 and the claim rule'): primary = main on D1 by "
                       "construction, so main's label is scored and primary's is printed beside it")
    add_row("PA-11", [dict(expect_pred_text="I / I / I", expect_conf_text="0.5 / 0.65 / 0.7", cells=pa11)])
    add_row("PA-12", [dict(expect_pred_text="I ×3", expect_conf_text="0.9",
                           cells=label_cells(W, "main", "main label at lo", ["I"] * 3, "lo"))])
    add_row("PA-13", [dict(expect_pred_text="I", expect_conf_text="0.5",
                           cells=[fam_cell(W, "wrong_impeller_or_trim", "trim", "hi")]),
                      dict(expect_pred_text="I", expect_conf_text="0.55",
                           cells=[fam_cell(W, "air_entrainment", "air", "hi")])])
    add_row("PA-14", [dict(expect_pred_text="I", expect_conf_text="0.9",
                           cells=[fam_cell(W, "wrong_impeller_or_trim", "trim", "lo")]),
                      dict(expect_pred_text="I", expect_conf_text="0.9",
                           cells=[fam_cell(W, "air_entrainment", "air", "lo")])])
    add_row("PA-15", [dict(expect_pred_text="> 2.30", expect_conf_text="0.75", cells=[dict(
        id=None, kind="twin_kl",
        quantity="KL of the air family's twin T- (air moved to 3 % - eps) in reading main: interior_twin.K_int when "
                 "the air family is interior at hi, else the threshold twin's K_twin",
        reading="main", margin=None, bracket=None, family="air_entrainment", predicted=dict(op="gt", value=2.30),
        predicted_text="> 2.30", tolerance=None,
        record=dict(value=["settings", W, "threshold", "readings", "main", "families", "air_entrainment", "twin"],
                    field="K_twin", bracket_order=["hi", "lo"], require_S=["air_entrainment"],
                    interior_twin=["settings", W, "threshold", "readings", "main", "families", "air_entrainment",
                                   "interior_twin"],
                    interior_field="K_int",
                    interior_condition="the air_entrainment family's label of reading main is interior at hi at some "
                                       "margin (S6's condition; S6 is not in force)",
                    rule="when the air family's main label at hi is interior at some margin: interior_twin.K_int (KL "
                         "of T_int-), S_int required to be exactly {air_entrainment} (interior_twin.S indexes "
                         "interior_twin.world.sides; the interior-twin certificate names them too); otherwise the "
                         "threshold twin's K_twin, the hi twin, else the lo twin (one pair serves both brackets when "
                         "S is the same), S required to be exactly {air_entrainment}. Void only when the chosen "
                         "quantity was not computed (no such twin, its S other than {air_entrainment}, or its KL "
                         "missing). Both values are printed, with certified, twin_member and twin_overlaps"))])])
    add_row("PA-16", [dict(expect_pred_text="NI ×3", expect_conf_text="0.9",
                           cells=cls_cells(W, "classic", "classic class", ["NI"] * 3)),
                      dict(expect_pred_text="> 2.30", expect_conf_text="0.75",
                           cells=[klo_cell(W, "classic", "gt", 2.30, "> 2.30", "classic KL_o")])])
    add_row("PA-17", [dict(expect_pred_text="NI ×3", expect_conf_text="0.9",
                           cells=cls_cells(W, "mag_margin", "mag_margin class", ["NI"] * 3)),
                      dict(expect_pred_text="MP ×3", expect_conf_text="0.85",
                           cells=cls_cells(W, "generator_policy", "generator_policy class", ["MP"] * 3))])
    add_row("PA-18", [dict(expect_pred_text="Ab ×3", expect_conf_text="0.8",
                           cells=cls_cells(W, "parsimony_counterfactual.counted", "cf counted outcome", ["Ab"] * 3,
                                           path=cf(W, "counted"))),
                      dict(expect_pred_text="NI ×3", expect_conf_text="0.7",
                           cells=cls_cells(W, "parsimony_counterfactual.fitted", "cf fitted outcome", ["NI"] * 3,
                                           path=cf(W, "fitted")))])
    add_row("PA-19", [dict(expect_pred_text="6.75 ± 0.5", expect_conf_text="0.55",
                           cells=[band_cell(W, "wrong_impeller_or_trim", "up",
                                            dict(op="in", lo=6.25, hi=7.25, closed=True), "6.75 ± 0.5", "± 0.5")]),
                      dict(expect_pred_text="1.5 ± 1.0", expect_conf_text="0.45",
                           cells=[band_cell(W, "wrong_impeller_or_trim", "down",
                                            dict(op="in", lo=0.5, hi=2.5, closed=True), "1.5 ± 1.0", "± 1.0")])])
    add_row("PA-20", [dict(expect_pred_text="≥ 3.25", expect_conf_text="0.65",
                           cells=[band_cell(W, "air_entrainment", "down", dict(op="ge", value=3.25), "≥ 3.25", None)]),
                      dict(expect_pred_text="≥ 4.25", expect_conf_text="0.55",
                           cells=[band_cell(W, "air_entrainment", "up", dict(op="ge", value=4.25), "≥ 4.25", None)])])

    # ids and order
    for n, c in enumerate(cells):
        part = f".{c['entry']}" if len(columns(row_line(text, c["row"]))[3].split(";")) > 1 else ""
        c["id"] = f"{c['row']}{part}" + (f".{c['margin']}" if c["kind"] in ("class", "label") else "")
        c["order"] = n + 1
    ids = [c["id"] for c in cells]
    if len(set(ids)) != len(ids):
        raise SystemExit("duplicate ids")
    narrow = sum(c["setting"] == "narrow" for c in cells)
    wide = sum(c["setting"] == "wide" for c in cells)
    count_line = quote(text, "PA-1 to PA-20 hold 63 cells (28 narrow, 35 wide; each \"×3\" and \"/\" entry counts "
                             "three). Label cells are void where the class is not NI.")
    if (len(cells), narrow, wide) != (63, 28, 35):
        raise SystemExit(f"cell count {len(cells)} ({narrow} narrow, {wide} wide) != 63 (28, 35)")
    for c in cells:
        if c["predicted_text"] in ("–", "-"):
            raise SystemExit(f"{c['id']}: a '–' entry is not a cell")

    # defaults: none gives a stage-A cell
    def exp_rows(pid):
        a, b = SECTIONS["P0"]
        sec = text[text.index(a): text.index(b)]
        return [ln for ln in sec.splitlines() if ln.startswith(f"| {pid} |")]

    defaults = []
    for pid, whys in (
            ("P0-1", ["D1, k10022 clean wide and k12000 have row cells (PA-5, PA-16, PB-14, PB-16, PB-17)"]),
            ("P0-2", ["D1 has row cells (PA-6, PA-17)"]),
            ("P0-3", ["k10022 M1@2 and M1@3, k10042 M1@2 and M1@3, both settings; k10002 M1@3, wide; k12006 and "
                      "k12000, both settings. k10002 M1@2 wide has a row cell (PB-10)",
                      "| PA-6 | narrow | mm; gp | NI ×3; MP ×3 | 0.9; 0.85 |",
                      "| PA-17 | wide | mm; gp | NI ×3; MP ×3 | 0.9; 0.85 |"]),
            ("P0-4", ["pp-f = pp-c on HEAD tickets", "on D1: `primary` = `unforced` = main; no pp or po class"]),
            ("P0-5", ["po = pp-c on HEAD tickets", "on D1: `primary` = `unforced` = main; no pp or po class"]),
            ("P0-6", ["on D1 no cell counts"])):
        rows = exp_rows(pid)
        if len(rows) != 2:
            raise SystemExit(f"{pid}: {len(rows)} lines")
        defaults.append(dict(id=pid, frozen_text=quote(text, rows[0]), frozen_expansion_row=quote(text, rows[1]),
                             stage_A_cells=0, why_none_on_D1=[quote(text, q) for q in whys]))

    # aggregates with stage A in their scope
    def pg(pid):
        return quote(text, row_line(text, pid))

    appendix_b = appendix_b_certs()
    aggregates = [
        dict(id="PG-1", frozen_text=pg("PG-1"), confidence=0.95, stage="A", scope_stages=["A"],
             scored_with="A",
             quantity="the 49 old certificates (design Appendix B) re-verified, the 34 of d877b26 with --verify-root",
             predicted=dict(op="all_pass", n=49),
             record=dict(source="the stdout of the two --verify processes of stage A step 2 (design 8.1), given to "
                                "the scorer with --pg1; each result object has 'cert' and 'ok'",
                         expected_certificates=appendix_b),
             void_rules=["no --pg1 output supplied: pending (not scored)",
                         "fewer than the 49 listed certificates found and none failed: void (not computed)"],
             frozen_rule=quote(text, "**Off switch.** The 49 old certificates re-verified (PG-1) before the D1 run.")),
        dict(id="PG-2", frozen_text=pg("PG-2"), confidence=0.95, scope_stages=["A", "B", "C"], scored_with="C",
             quantity="every new certificate passes --verify at the end of its run",
             record=dict(value=["verify"], note="top-level 'verify' list of each run's record: every entry ok"),
             void_rules=[quote(text, "PG-2 when no new certificate was written"),
                         quote(text, "An aggregate is void when a stage in its scope did not run.")]),
        dict(id="PG-4", frozen_text=pg("PG-4"), confidence=0.65, scope_stages=["A", "B", "C"], scored_with="C",
             quantity="number of undecided main label cells over stages A-C",
             predicted=dict(op="le", value=3),
             record=dict(value=["settings", "<setting>", "labels", "main/<margin>:<bracket>"],
                         note="counted over the record's main labels (every margin and bracket with a label); the "
                              "count over predicted main label cells only is printed beside it"),
             void_rules=[quote(text, "PG-4 and PG-6 when no main label exists in stages A–C"),
                         quote(text, "An aggregate is void when a stage in its scope did not run.")]),
        dict(id="PG-5", frozen_text=pg("PG-5"), confidence=0.6, scope_stages=["A", "B", "C"], scored_with="C",
             quantity="main labels at hi that are near_threshold in stages A-C", predicted=dict(op="eq", value=0),
             record=dict(value=["settings", "<setting>", "labels", "main/<margin>:hi"]),
             void_rules=[quote(text, "PG-3a, PG-3b and PG-5 when no main label at hi exists on the draws or stages "
                                     "they name"),
                         quote(text, "An aggregate is void when a stage in its scope did not run.")]),
        dict(id="PG-6", frozen_text=pg("PG-6"), confidence=0.75, scope_stages=["A", "B", "C"], scored_with="C",
             quantity="main labels that are gold_near_threshold in stages A-C", predicted=dict(op="eq", value=0),
             record=dict(value=["settings", "<setting>", "labels", "main/<margin>:<bracket>"]),
             void_rules=[quote(text, "PG-4 and PG-6 when no main label exists in stages A–C"),
                         quote(text, "An aggregate is void when a stage in its scope did not run.")]),
        dict(id="PG-7", frozen_text=pg("PG-7"), confidence=0.6, scope_stages=["A", "B", "C"], scored_with="C",
             quantity="main classes changed by the fill-twin rows (recomputed from the record without the rows of "
                      "source fill_twin)",
             predicted=dict(op="only", value=[["k10002 M1@2", "wide", "power_0.10"]]),
             record=dict(value=["settings", "<setting>", "hypotheses"],
                         note="classes_of recomputed on the record's hypotheses rows (member, grade-consistent), with "
                              "and without source == fill_twin; the recomputation with every row must reproduce "
                              "readings.main.cls, and is exact only when the listed rows reach past ln 10"),
             void_rules=[quote(text, "PG-7 when no fill-twin row was built"),
                         quote(text, "An aggregate is void when a stage in its scope did not run.")]),
    ]
    not_transcribed = [
        dict(id="PG-3a", frozen_text=pg("PG-3a"), why="names k10022 clean, k12006, k10046, k13006 and k13014 only "
                                                       "(stages B and C)"),
        dict(id="PG-3b", frozen_text=pg("PG-3b"), why="names k12000, k13016, k13024 and k13064 only (stages B and C)"),
    ]

    by_construction = [quote(text, ln) for ln in (
        "| `unforced` = main, and `primary` = pp-c, where nothing was forced | the same rows |",
        "| on D1: `primary` = `unforced` = main; no pp or po class | no sentence, nothing forced |",
        "| a reading that only removes rows (`unforced`, `primary`, pp, po) is never NI where main is not | no witness "
        "is added |",
        "| a label interior at hi is interior at lo | design §6.1 (N3) |")]

    sec2 = section(text, "## 2. Scoring rule (fixed before any run)", "## 3. Defect checklist")
    sec3 = section(text, "## 3. Defect checklist (yes or no per item, per cell)", "## 4. Abbreviations")
    checklist = []
    for ln in sec3.splitlines():
        ln = ln.strip()
        mt = re.match(r"^(\d+)\. \*\*", ln)
        if mt:
            checklist.append(dict(item=int(mt.group(1)), frozen_text=quote(text, ln)))
    if [c["item"] for c in checklist] != list(range(1, 16)):
        raise SystemExit(f"checklist items {[c['item'] for c in checklist]}")

    out = dict(
        schema="submin-cells/1",
        built_by="build_cells_stageA.py",
        frozen_file="opsbench/pilots/LABELLER-SUBMIN-PREDICTIONS-2026-10-13.md",
        frozen_commit=FREEZE_COMMIT,
        frozen_blob=FROZEN_BLOB,
        frozen_sha256=hashlib.sha256(raw).hexdigest(),
        freeze_record=dict(speedups_in_force=["S1", "S4", "S8"],
                           frozen_text=quote(text, "speed-ups in force (design §9): **S1, S4 and S8**, the design's "
                                                   "recommendation, which the owner took on 2026-10-13. So:")),
        speedup_voids=dict(
            S1=dict(frozen_text=quote(text, "S1 voids the narrow M1 cells (PB-1, PB-3, PB-5, PB-7, PB-9, PB-11), and "
                                            "the default cells on those six settings."), stage_A_cells=[]),
            S5=dict(frozen_text=quote(text, "S5 voids PA-20."), cells=["PA-20.1", "PA-20.2"]),
            S6=dict(frozen_text=quote(text, "S6 voids PA-15 when the air family is interior at hi."),
                    cells=["PA-15"], condition="the air_entrainment family's label of reading main is interior at hi "
                                               "at some margin"),
            S4_S8=dict(frozen_text=quote(text, "S4 and S8 void no cell; the confidences below were set knowing they "
                                               "may be taken."))),
        margins=dict(keys=MARGINS, kl={"power_0.10": 0.0660, "ln3": 1.0986, "ln10": 2.3026},
                     labeller_thresholds={"power_0.10": 0.0659942, "ln3": 1.0986123, "ln10": 2.3025851},
                     labeller_thresholds_source="research/labeller_families.json margins.thresholds (the values "
                                                "the record's classes use)",
                     frozen_text=quote(text, "**Margins:** power 0.10 (KL 0.0660), ln 3 (1.0986), ln 10 (2.3026).")),
        abbreviations=dict(classes=CLS, labels=LAB,
                           frozen_classes=quote(text, "**Classes:** NI non_identifiable; NIt "
                                                      "non_identifiable(tol_dependent); Ab absorbed; MC "
                                                      "misfit_answer_changing; MP misfit_answer_preserving; PCb "
                                                      "parsimony_conflict (boundary)."),
                           frozen_labels=quote(text, "**Labels:** I interior; T threshold tie; N near-threshold; G "
                                                     "gold near threshold; U undecided; \"–\" no label, because the "
                                                     "class is not NI (not a cell, §2 item 1).")),
        confidence_bands=[dict(name="<= 0.6", lo=None, hi=0.6), dict(name="0.65-0.75", lo=0.65, hi=0.75),
                          dict(name=">= 0.8", lo=0.8, hi=None)],
        draws=dict(D1=dict(stage="A", draw_id=D1_ID,
                           path="D:/worldparts-data/census/controls-final/0bc65c2/dev/ops-f3-002/a000",
                           w_star_documented=False, sentence=False, forced=False,
                           ten_oh_eight=dict(main_narrow="NI ×3", main_wide="NI ×3", gp_narrow="MP ×3",
                                             gp_wide="MP ×3",
                                             frozen_text=quote(text, "| D1 | NI ×3 | NI ×3 | MP ×3 | MP ×3 |")),
                           frozen_text=quote(text, "Gold {throttled_valve 37.1}; w* not documented; no parsimony "
                                                   "sentence; nothing forced. Bands: narrow trim 0–8, wide trim 0–9, "
                                                   "wide air 0–6, step 0.25."))),
        record_choices=dict(
            main_class=("settings.<setting>.readings.main.cls: the class after the threshold step, its extra pass and "
                        "the band (design 5.5 step 10; predictions 2 item 2). settings.<setting>.class is the class "
                        "after the leak step (V_full, step 11) and is printed as a fact, not scored. "
                        "A failing certificate voids readings.<r>.cls (labeller void_record)."),
            labels="settings.<setting>.labels['<reading>/<margin>:<bracket>'] (the flat map, voided by a failing "
                   "certificate), with the reason from threshold.readings.<reading>.labels['<margin>:<bracket>']",
            undecided_budget="a label 'undecided' with reason 'budget' is void (predictions 2 item 5: the budget ran "
                             "out); any other 'undecided' is scored",
            void_in_record="a class or label 'void' in the record (failed certificate) is void",
            kl_inf="KL_o 'inf' (no overlapping row in the reading) is taken as computed and compared; flagged",
            intervals="'x ± d' is the closed interval [x - d, x + d] (comparison tolerance 1e-9); the grid points "
                      "fall on the ends",
            gt_230="'> 2.30' is the literal bound 2.30 (strict), not ln 10 = 2.3026",
            edge_none="a band edge of None (the start point fails at ln 3) is void (not computed); flagged",
            family_keys="'trim' and 'air' are the labeller's family strings wrong_impeller_or_trim and "
                        "air_entrainment (family_of: the names in which the row's answer and the gold's differ); "
                        "every family's label is printed",
            pa15_twin="PA-15 'KL of the air family's twin (air moved to 3 % - eps)': S6 is not in force, so when the "
                      "air family's main label at hi is interior at some margin the cell scores interior_twin.K_int "
                      "(S_int exactly {air_entrainment}); otherwise the threshold twin's K_twin (hi, else lo; S "
                      "exactly {air_entrainment}); void only when the chosen quantity was not computed",
            defects="predictions 2 item 7: a defect found voids the cells it affects; score_submin.py --defects "
                    "FILE (cell id, checklist item, note) voids each listed cell as 'defect found (item n)', lists "
                    "it apart and recomputes the counts and the Brier score"),
        tau_table=tau_table(),
        cells=cells,
        cell_count=dict(total=len(cells), narrow=narrow, wide=wide, frozen_text=count_line),
        defaults=defaults,
        aggregates=aggregates,
        aggregates_not_in_stage_A=not_transcribed,
        by_construction_not_scored=by_construction,
        scoring_rule_frozen_text=sec2,
        checklist=checklist,
        inspection_draw=dict(
            frozen_text=quote(text, "**The draw:** Python's `random.Random(s).sample(hits, k)` (the standard "
                                    "library's Mersenne Twister), in the run's interpreter. s = int(the first 8 hex "
                                    "digits of the freeze commit, 16); k is the stage's number of such misses."),
            seed=int(FREEZE_COMMIT[:8], 16), seed_hex=FREEZE_COMMIT[:8]),
    )
    with open(OUT, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(out, fh, indent=1, ensure_ascii=False)
        fh.write("\n")
    print(f"wrote {OUT}: {len(cells)} cells ({narrow} narrow, {wide} wide), {len(defaults)} defaults (0 stage-A "
          f"cells), {len(aggregates)} aggregates with stage A in scope")
    return 0


def section(text, start, end):
    i = text.index(start)
    j = text.index(end, i)
    return text[i:j].rstrip()


def tau_table():
    """Design 5.2's table, quoted verbatim (the row lines), with the numbers the scorer prints beside the flip facts."""
    with open(DESIGN, encoding="utf-8") as fh:
        d = fh.read()
    rows = [ln for ln in d.splitlines() if ln.startswith("| ") and ln.count("|") == 8]
    head = "| Fault | Ticket range [L, U] | m_min | Sub box |"
    i = next(k for k, ln in enumerate(rows) if ln.startswith(head))
    table = rows[i + 1: i + 1 + 15]  # the separator line starts with "|-" and is not in rows
    if not (table[0].startswith("| worn_pump |") and table[-1].startswith("| reverse_rotation |")):
        raise SystemExit("design 5.2 table not found as expected")
    nums = {
        "worn_pump": dict(L=0, U=30, m_min=5, tau_lo=1, tau_hi=5.25, sub_cap=5),
        "pump_running_slow": dict(L=0, U=15, m_min=3, tau_lo=1, tau_hi=2.625, sub_cap=None),
        "wrong_impeller_or_trim": dict(L=0, U=15, m_min=4, tau_lo=1, tau_hi=2.625, sub_cap=None),
        "blocked_suction_strainer": dict(L=0, U=3, m_min=0.3, tau_lo=0.1, tau_hi=0.525, sub_cap=0.3),
        "low_suction_level": dict(L=0, U=3, m_min=0.5, tau_lo=0.1, tau_hi=0.525, sub_cap=0.5),
        "air_entrainment": dict(L=0, U=6, m_min=3, tau_lo=0.5, tau_hi=1.05, sub_cap=None),
        "throttled_valve": dict(L=0, U=80, m_min=20, tau_lo=5, tau_hi=14, sub_cap=None),
        "check_valve_passing": dict(L=0, U=20, m_min=3, tau_lo=0.6, tau_hi=3.5, sub_cap=3),
        "clogged_filter": dict(L=1, U=3, m_min=1.3, tau_lo="max(0.039, 0.01 bar / rated drop)", tau_hi=0.35,
                               sub_cap="1.3 - r0"),
        "pipe_scaling": dict(L=1, U=50, m_min=8, tau_lo=1.6, tau_hi=8.575, sub_cap="8 - L_eff"),
        "leak": dict(L=0, U=20, m_min=2, tau_lo=0.4, tau_hi=3.5, sub_cap=2),
        "uv_lamp_degraded": dict(L=0, U=60, m_min=20, tau_lo=3, tau_hi=10.5, sub_cap="20 - a0"),
        "pressure_sensor_fault": dict(L="-6 acc", U="6 acc", m_min="2 acc", tau_lo="0.5 acc", tau_hi="2.1 acc",
                                      sub_cap="2 acc"),
        "flow_sensor_fault": dict(L=-3, U=3, m_min=1, tau_lo=0.25, tau_hi=1.05, sub_cap=1),
    }
    for v in nums.values():
        if isinstance(v["L"], (int, float)) and isinstance(v["U"], (int, float)):
            v["eps"] = 1e-6 * (v["U"] - v["L"])
    return dict(source="design 5.2 (LABELLER-SUBMIN-DESIGN-2026-10-13.md), tau = tol_bracket at m_min",
                design_rows=table, numbers=nums)


def appendix_b_certs():
    """Design Appendix B: the 49 certificate names (folder/name.json)."""
    with open(DESIGN, encoding="utf-8") as fh:
        d = fh.read()
    sec = d[d.index("## Appendix B."):]
    out = []
    for ln in sec.splitlines():
        if not ln.startswith("| `"):
            continue
        cols = [c.strip() for c in ln.strip().strip("|").split("|")]
        folder = cols[-2].split()[0].strip("`")
        names = [n.strip().strip("`") for n in cols[-1].split(",")]
        for n in names:
            out.append(f"{folder}/{n}.json")
    if len(out) != 49:
        raise SystemExit(f"Appendix B: {len(out)} certificates, not 49")
    return out


if __name__ == "__main__":
    sys.exit(build())
