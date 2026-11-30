"""H3b E4d: the E4 analysis, AV-min's false-rejection rate on clean HEAD draws (work plan E4d; PREREG-H3B 8.4; the
boundary rule is the draft E4-BOUNDARY-RULE-DRAFT.md, work plan E4c, owner decision OD23).

Standard library only. It reads an E4 frame file, AV-min harness rows, avmin_regrade.py's regrade lines and labeller
records, and writes only its --out file. It runs nothing. outcomes.py (beside it) gives the readings, AV-min's decision
at T_fit 1.25, plant_type and cp(); klists_h3b.py gives the E4 block's bounds and nothing else.

Inputs:
    --frame FRAME.jsonl     one row per k of the E4 order, as the E4 scope tool writes it (work plan E4a; assumed to
                            be SCOPE-H3A's row shape: k, status, archetype, control, drive per unit, attempt). Without
                            --klists the file's own row order is the order (development).
    --klists KLISTS-H3B.json --klists-sha256 HEX
                            the E4 order (lists.E4["F3/G-ind"]). The file's SHA-256 must equal the value passed in, and
                            every listed k must lie in the E4 block. The frame is then walked in the list's order.
                            Without it, a frame k below 10000 is refused before any record is read.
    --avmin RESULTS.jsonl   AV-min harness rows (one row per k; research/avmin_harness.py results.jsonl, in the job
                            folder avmin_reported.py wrote it to, beside the rows' decision.json folders). Repeatable.
    --avmin-regrade FILE    avmin_regrade.py's regrade.jsonl over those jobs (--t-fit 1.25 --no-gate-lookup; the
                            stage-1 jobs builder names it). Repeatable; the files' names are not read. Rule 9.
    --avmin-own-t-fit       development only: keep an AV-min row that has no regrade line, at the decide's own T_fit
                            (as e2_analysis.py collect --avmin-own-t-fit).
    --labeller RECORDS.jsonl  labeller records (labeller-record/1; k from draw.id). Repeatable.
    --prefix 60             v1 reports draws 1-60 (REPLAN-2026-10-19 item 4); 61-100 are stage 2.
    --y-setting / --y-dev   development only: read Y from another labeller setting, without the A(a) check.

Output (--out JSON, and a summary on stdout): the walk; per draw its plant type, AV-min outcome and labeller row; and
the tables below. Every rate carries cp(), the exact two-sided 95 % interval of paper/canon_numbers.py.

The rules (E4-BOUNDARY-RULE-DRAFT.md; drafts until the H3b freeze):
1. The walk. Rows are taken in the E4 order. A row with status "no clean draw", an unsupported plant (a drive train
   or a vfd_flow train) or a plant type the precondition did not keep (OD29: only "station, every pump on a drive"
   and "DOL train, valve_flow") is skipped and listed; any other status stops the walk (as H3a 6.5.4). Plant types
   come from the frame's plant fields only. The first --prefix kept rows are draws 1 to prefix; no draw is replaced.
2. The denominator n: the draws whose AV-min outcome is ACCEPT, REJECT, BAND_DEPENDENT or MARGIN_DEPENDENT. ERROR,
   NEEDS_RERUN, OUT_OF_SCOPE and NO_RECORD draws stay in the prefix, are listed and leave n; bounds count them as
   rejections and as acceptances (as H3a 5.9.1 does for census errors). A draw with no row yet is pending, and so is
   a draw whose decision at T_fit 1.25 is not known (rule 9: awaiting the regrade, or held).
3. The raw rate (primary): REJECT / n, no labeller input. BAND_DEPENDENT and MARGIN_DEPENDENT are each their own row;
   a pooled bound counting them as rejections is labelled as pooling.
4. Gold tolerance (OD22): the rate as graded (the gate's tol where a full gate gives one, else the A5.1 floor, R2b
   provisional), with the floor everywhere (the record's floor_reading on gate-tol draws), and without R2b-only
   rejections.
5. Relabelling (OD23). Each REJECT is one of: justified (the labeller's Y row is interior), boundary (the labeller's
   row is a boundary case, or AV-min's reasons are all boundary reasons: twin tie, borderline R2m), not justified
   (the rest: not Y, or void), or pending (no labeller record). The relabelled rate removes the justified rejections
   only: (REJECT - justified) / n; pending ones are counted both ways. The boundary rejections are a third row, never
   pooled with the justified ones; the bound that counts them as justified is labelled as pooling. The row "AV-min's
   world" (TODO-28) is the same rule with the labeller's row read at the main label (outcomes.Y_AVMIN_READING),
   which keeps AV-min's forced worlds; it is reported apart and changes no other row.
6. The labeller on acceptances: the first 10 ACCEPTs in order within the prefix (work plan E4b). Their Y rows are
   AV-min's misses and are reported apart; they never enter the rejection rows.
7. By plant type and by reason (each rule of a REJECT's reasons; a REJECT with two rules counts under both, and the
   count of REJECTs with that rule alone is given beside).
8. Progress (for the slip rule, OD27): an item is finished when its AV-min row exists and, if it needs the labeller
   (a REJECT, or one of the 10 ACCEPTs), its labeller record exists. The finished count and the longest finished
   prefix are given.
9. T_fit (PREREG-H3B 6.4 and 6.7): every AV-min decision is read at T_fit 1.25 from avmin_regrade.py's line for the
   row's decision.json (outcomes.at_t_fit, the rule e2_analysis.py's collect uses): a line at 1.25 that reproduces its
   record gives the decision, its reasons, its tol source and floor reading; a record with no readings keeps its own
   decision; OUT_OF_SCOPE stands as written. A row with no line is awaiting the regrade, and a line at another T_fit,
   or one that does not reproduce its record, holds the row: either way the draw is pending (rule 2), never counted
   with the decide's own decision, and listed (avmin_left_out). Each draw's t_fit_source says how it was read.

Subcommands:
    analyse --frame F [--klists K --klists-sha256 H] --avmin R [...] [--avmin-regrade G ...] [--labeller L ...]
            [--prefix 60] [--out OUT]
    selftest [--no-dev]     fake inputs; then, when present, the development records of the fresh block (b6m and
                            A6b, k13062-13121; A6b's regrade at T_fit 1.5) and of the AV-min calibration (A8, with its
                            regrade at T_fit 1.25)
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def _load(name: str):
    spec = importlib.util.spec_from_file_location(f"h3b_{name}", os.path.join(HERE, f"{name}.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


OC = _load("outcomes")

PREFIX = 60  # REPLAN-2026-10-19 item 4: v1 reports draws 1-60
N_ACCEPT_LABELLED = 10  # work plan E4b: the first 10 ACCEPTs in drand order within draws 1-60
E4_LIST = ("E4", "F3/G-ind")  # KLISTS-H3B.json lists[purpose][stratum]
DECIDED = ("ACCEPT", "REJECT", "BAND_DEPENDENT", "MARGIN_DEPENDENT")
RULES = ("R0", "R1", "R2a", "R2b", "R2m", "R3", "R4")
STATUS_SKIP = ("no clean draw",)


# ------------------------------------------------------------------------------------------------------ inputs


def e4_block():
    """(lo, hi) of the E4 block, from klists_h3b's frozen H3a source."""
    kh = _load("klists_h3b")
    b = kh.block(kh.E4_BLOCK)
    return b["lo"], b["hi"]


def read_klists(path: str, want_sha256: str, block=None) -> tuple:
    """The E4 order of a KLISTS-H3B.json, after its SHA-256 equals the value passed in and every k lies in the E4
    block (block is for the self-test only). Refusals name counts, never a k."""
    if not want_sha256:
        raise ValueError("--klists needs --klists-sha256")
    with open(path, "rb") as fh:
        raw = fh.read()
    got = hashlib.sha256(raw).hexdigest()
    if got != str(want_sha256).lower():
        raise ValueError(f"{path}: SHA-256 {got} is not --klists-sha256 {want_sha256}")
    ks = (json.loads(raw).get("lists") or {}).get(E4_LIST[0], {}).get(E4_LIST[1])
    if not isinstance(ks, list) or not ks:
        raise ValueError(f"{path}: no lists.{E4_LIST[0]}[{E4_LIST[1]!r}]")
    lo, hi = e4_block() if block is None else block
    bad = sum(1 for k in ks if type(k) is not int or not lo <= k <= hi)
    if bad or len(set(ks)) != len(ks):
        raise ValueError(f"{path}: {bad} listed k outside the E4 block, or a k listed twice")
    return ks, {"path": os.path.abspath(path), "sha256": got}


def order_frame(frame: list, order=None, dev_k_min: int = OC.DEV_K_MIN) -> list:
    """The frame rows in the E4 order. With an order, a frame row whose k is not listed is refused, and the rows
    follow the list until the first listed k the frame lacks (the walk cannot pass a k it has not scoped). Without
    one, the file's order, and a k below dev_k_min is refused."""
    by = {}
    for r in frame:
        k = int(r["k"])
        if k in by:
            raise ValueError(f"frame: a k appears twice ({sum(1 for x in frame if int(x['k']) == k)} rows)")
        by[k] = r
    if order is None:
        low = sum(1 for k in by if k < dev_k_min)
        if low:
            raise ValueError(f"{low} frame k below {dev_k_min}: reported k need --klists and --klists-sha256")
        return list(frame)
    pos = {k: i for i, k in enumerate(order)}
    stray = sum(1 for k in by if k not in pos)
    if stray:
        raise ValueError(f"frame: {stray} k not in the E4 list")
    out = []
    for k in order:
        if k not in by:
            break
        out.append(by[k])
    return out


def index_rows(rows: list, key, what: str) -> dict:
    out = {}
    for r in rows:
        k = key(r)
        if k is None:
            raise ValueError(f"{what}: a row names no k")
        if k in out:
            raise ValueError(f"{what}: two rows for one k")
        out[k] = r
    return out


# ------------------------------------------------------------------------------------------------------- the walk


def walk(frame_rows: list, prefix: int = PREFIX, kept=OC.KEPT_TYPES) -> dict:
    draws, skipped, beyond = [], [], 0
    for pos, r in enumerate(frame_rows, 1):
        st = r.get("status", "ok")
        k = int(r["k"])
        if st in STATUS_SKIP:
            skipped.append({"pos": pos, "k": k, "why": st})
            continue
        if st != "ok":
            raise ValueError(f"frame position {pos}: status {st!r} stops the walk (an error, never a skip)")
        t = OC.plant_type(r)
        if t is None:
            skipped.append({"pos": pos, "k": k, "why": "unsupported (a drive train or a vfd_flow train)"})
            continue
        if t not in kept:
            skipped.append({"pos": pos, "k": k, "why": f"type not kept: {t}"})
            continue
        if len(draws) >= prefix:
            beyond += 1
            continue
        draws.append({"i": len(draws) + 1, "pos": pos, "k": k, "type": t,
                      "plant": {x: r.get(x) for x in ("archetype", "control", "drive")}})
    return {"draws": draws, "skipped": skipped, "kept_beyond_prefix": beyond, "complete": len(draws) == prefix}


# --------------------------------------------------------------------------------------------------- the tables


def _count(ws: list, decision_of) -> dict:
    c = {d: 0 for d in OC.W_DECISIONS}
    for w in ws:
        c[decision_of(w)] += 1
    return c


def raw_table(ws: list, decision_of, label: str) -> dict:
    """The raw rate under one reading, with its own rows and the pooled bounds."""
    c = _count(ws, decision_of)
    n = sum(c[d] for d in DECIDED)
    listed = sum(c[d] for d in OC.W_LISTED)
    r = c["REJECT"]
    apart = c["BAND_DEPENDENT"] + c["MARGIN_DEPENDENT"]
    return {"reading": label, "counts": c, "n": n, "raw": OC.rate(r, n),
            "pooled_band_and_margin_as_rejections": OC.rate(r + apart, n),
            "listed_outcomes": listed,
            "bounds_listed_as_rejections": OC.rate(r + listed, n + listed) if listed else None,
            "bounds_listed_as_acceptances": OC.rate(r, n + listed) if listed else None}


def relabel(draws: list, n: int) -> dict:
    """Rule 5 on the graded reading."""
    parts = {"justified": [], "boundary": [], "not_justified": [], "pending": []}
    sources = {"labeller boundary label": 0, "twin tie": 0, "borderline R2m": 0}
    for d in draws:
        w = d["w"]
        if w is None or w["decision"] != "REJECT":
            continue
        y = d["y"]
        if y is None:
            parts["pending"].append(d["k"])
        elif y["group"] == "Y":
            parts["justified"].append(d["k"])
        elif y["group"] == "boundary" or w["boundary_only"]:
            parts["boundary"].append(d["k"])
            if y["group"] == "boundary":
                sources["labeller boundary label"] += 1
            for m in w["boundary_marks"] if w["boundary_only"] else ():
                sources[m] += 1
        else:
            parts["not_justified"].append(d["k"])
    r = sum(len(v) for v in parts.values())
    j, b, p = len(parts["justified"]), len(parts["boundary"]), len(parts["pending"])
    return {"rejections": r, "justified": j, "boundary": b, "not_justified": len(parts["not_justified"]),
            "pending": p, "ks": parts, "boundary_sources": sources,
            "relabelled": OC.rate(r - j, n), "relabelled_pending_as_justified": OC.rate(r - j - p, n) if p else None,
            "boundary_row": OC.rate(b, n),
            "pooled_boundary_as_justified": OC.rate(r - j - b, n)}


def by_type(draws: list) -> dict:
    out = {}
    for t in OC.KEPT_TYPES:
        ds = [d for d in draws if d["type"] == t and d["w"] is not None]
        tab = raw_table([d["w"] for d in ds], lambda w: w["decision"], "graded")
        tab["relabel"] = relabel(ds, tab["n"])
        out[t] = tab
    return out


def by_reason(draws: list) -> dict:
    rej = [d["w"] for d in draws if d["w"] is not None and d["w"]["decision"] == "REJECT"]
    rules = sorted({r for w in rej for r in w["rules"]}, key=lambda r: (RULES.index(r) if r in RULES else 99, r))
    out = {r: {"with": sum(1 for w in rej if r in w["rules"]),
               "alone": sum(1 for w in rej if set(w["rules"]) == {r})} for r in rules}
    out["boundary marks"] = {m: sum(1 for w in rej if m in w["boundary_marks"]) for m in ("twin tie", "borderline R2m")}
    out["band or margin dependent, rules kept"] = {
        r: sum(1 for d in draws if d["w"] is not None and d["w"]["decision"] in OC.W_APART and r in d["w"]["rules"])
        for r in RULES}
    return out


def tolerance_table(draws: list) -> dict:
    ws = [d["w"] for d in draws if d["w"] is not None]
    src = {}
    for w in ws:
        src[str(w["tol_source"])] = src.get(str(w["tol_source"]), 0) + 1
    gate = [w for w in ws if w["tol_source"] == "gate"]
    return {"tol_source": src, "provisional_R2b": sum(1 for w in ws if w["provisional_R2b"]),
            "accepted_under_grader_tol": sum(1 for w in ws if w["accepted_under_grader_tol"]),
            "gate_tol_draws": [{"k": w["k"], "graded": w["decision"], "floor": w["floor_decision"],
                                "floor_needs_rerun": w["floor_needs_rerun"]} for w in gate]}


def accepts_labelled(draws: list, n_first: int = N_ACCEPT_LABELLED) -> dict:
    acc = [d for d in draws if d["w"] is not None and d["w"]["decision"] == "ACCEPT"]
    first = acc[:n_first]
    rows = {}
    for d in first:
        g = "pending" if d["y"] is None else d["y"]["group"]
        rows[g] = rows.get(g, 0) + 1
    others = [d["k"] for d in acc[n_first:] if d["y"] is not None]
    return {"first": [{"i": d["i"], "k": d["k"], "y": None if d["y"] is None else d["y"]["row"]} for d in first],
            "groups": rows, "certified_invalid": OC.rate(rows.get("Y", 0), len(first) - rows.get("pending", 0)),
            "labelled_beyond_the_first": others}


def progress(draws: list, n_first: int = N_ACCEPT_LABELLED) -> dict:
    acc = {d["k"] for d in [d for d in draws if d["w"] is not None and d["w"]["decision"] == "ACCEPT"][:n_first]}
    fin = []
    for d in draws:
        need_y = d["w"] is not None and (d["w"]["decision"] == "REJECT" or d["k"] in acc)
        fin.append(d["w"] is not None and (not need_y or d["y"] is not None))
    longest = next((i for i, f in enumerate(fin) if not f), len(fin))
    return {"finished": sum(fin), "longest_finished_prefix": longest, "of": len(draws)}


def analyse(frame_rows: list, avmin_rows: list, lab_records: list, prefix: int = PREFIX, y_setting=None,
            avmin_left=()) -> dict:
    """avmin_rows: AV-min rows at T_fit 1.25 (outcomes.read_avmin's rows); avmin_left: the rows it left out (rule 9)."""
    wk = walk(frame_rows, prefix)
    av = index_rows([OC.w_reading(r) for r in avmin_rows], lambda w: w["k"], "AV-min rows")
    held = {}
    for x in avmin_left:
        if x.get("k") is None:
            raise ValueError("AV-min rows: a row names no k")
        if x["k"] in av or x["k"] in held:
            raise ValueError("AV-min rows: two rows for one k")
        held[x["k"]] = x
    yk, ya = {}, {}
    for rec in lab_records:
        kw = {"setting": y_setting, "check_setting": False} if y_setting else {}
        y = OC.y_reading(rec, **kw)
        if y["k"] is None:
            raise ValueError(f"labeller record {y['id']}: no k in its draw id")
        if y["k"] in yk:
            raise ValueError("labeller records: two records for one k")
        yk[y["k"]] = y
        ya[y["k"]] = OC.y_reading(rec, reading=OC.Y_AVMIN_READING, **kw)  # TODO-28: reported only
    draws = []
    for d in wk["draws"]:
        w, y = av.get(d["k"]), yk.get(d["k"])
        # the row's archetype, and a train's control, must be the frame's (a station row's control is not read)
        if w is not None and w["archetype"] is not None and (w["archetype"] != d["plant"]["archetype"] or (
                d["plant"]["archetype"] == "train" and w["control"] != d["plant"]["control"])):
            raise ValueError(f"draw {d['i']}: the AV-min row's plant ({w['archetype']}, {w['control']}) is not the "
                             f"frame's")
        draws.append(dict(d, w=w, y=y, y_avmin=ya.get(d["k"])))
    ws = [d["w"] for d in draws if d["w"] is not None]
    graded = raw_table(ws, lambda w: w["decision"], "graded (OD22: gate tol where known, else the floor)")
    floor = raw_table(ws, lambda w: w["floor_decision"], "the floor everywhere")
    no_r2b = raw_table(ws, lambda w: "ACCEPT" if w["r2b_only"] else w["decision"],
                       "without R2b-only rejections (counted as acceptances)")
    used = {d["k"] for d in draws}
    return {"prefix": prefix, "walk": {x: wk[x] for x in ("skipped", "kept_beyond_prefix", "complete")},
            "draws": [{"i": d["i"], "k": d["k"], "type": d["type"],
                       "decision": None if d["w"] is None else d["w"]["decision"],
                       "rules": None if d["w"] is None else d["w"]["rules"],
                       "boundary_marks": None if d["w"] is None else d["w"]["boundary_marks"],
                       "y": None if d["y"] is None else d["y"]["row"],
                       "y_avmin_world": None if d["y_avmin"] is None else d["y_avmin"]["row"],
                       "t_fit_source": d["w"]["t_fit_source"] if d["w"] is not None else (
                           held[d["k"]]["why"] if d["k"] in held else None)} for d in draws],
            "pending": [d["k"] for d in draws if d["w"] is None],
            "avmin_left_out": {"awaiting_regrade": sorted(k for k, x in held.items() if x.get("kind") == "awaiting"),
                               "held": [[k, x.get("why")] for k, x in sorted(held.items())
                                        if x.get("kind") != "awaiting"],
                               "outside_the_prefix": sorted(k for k in held if k not in used)},
            "readings": {"graded": graded, "floor": floor, "without_r2b_only": no_r2b},
            "relabel": relabel(draws, graded["n"]),
            "relabel_avmin_world": relabel([dict(d, y=d["y_avmin"]) for d in draws], graded["n"]),
            "by_type": by_type(draws), "by_reason": by_reason(draws),
            "tolerance": tolerance_table(draws), "accepts_labelled": accepts_labelled(draws),
            "progress": progress(draws),
            "records_outside_the_prefix": {"avmin": sorted(k for k in av if k not in used),
                                           "labeller": sorted(k for k in yk if k not in used)}}


def _r(x) -> str:
    if x is None:
        return "-"
    if x["share"] is None:
        return f"{x['k']}/0"
    return f"{x['k']}/{x['n']} = {100 * x['share']:.1f} % [{100 * x['ci95_cp'][0]:.1f}, {100 * x['ci95_cp'][1]:.1f}]"


def summary_text(res: dict) -> str:
    g = res["readings"]["graded"]
    rl = res["relabel"]
    done = "complete" if res["walk"]["complete"] else "short"
    lo = res.get("avmin_left_out") or {}
    aw, hd = set(lo.get("awaiting_regrade") or []), {x[0] for x in lo.get("held") or []}
    out = [(f"E4, draws 1-{res['prefix']}: {len(res['draws'])} draws ({done}), {len(res['pending'])} pending (of "
            f"them, AV-min awaiting the regrade at T_fit 1.25: {sum(1 for k in res['pending'] if k in aw)}, held: "
            f"{sum(1 for k in res['pending'] if k in hd)}); skipped in the walk {len(res['walk']['skipped'])}"),
           (f"  raw rate (primary): {_r(g['raw'])}; BAND_DEPENDENT {g['counts']['BAND_DEPENDENT']}, "
            f"MARGIN_DEPENDENT {g['counts']['MARGIN_DEPENDENT']}, listed {g['listed_outcomes']}"),
           f"  pooled (band and margin as rejections): {_r(g['pooled_band_and_margin_as_rejections'])}",
           (f"  floor everywhere: {_r(res['readings']['floor']['raw'])}; without R2b-only: "
            f"{_r(res['readings']['without_r2b_only']['raw'])}"),
           (f"  relabelled: {_r(rl['relabelled'])} (justified {rl['justified']}, pending {rl['pending']}); "
            f"boundary row: {_r(rl['boundary_row'])}; pooled, boundary as justified: "
            f"{_r(rl['pooled_boundary_as_justified'])}")]
    ra = res.get("relabel_avmin_world")
    if ra:
        out.append(f"  AV-min's world (main label, reported apart): relabelled {_r(ra['relabelled'])} (justified "
                   f"{ra['justified']}); boundary row: {_r(ra['boundary_row'])}")
    for t, tab in res["by_type"].items():
        out.append(f"  {t}: {_r(tab['raw'])}")
    a = res["accepts_labelled"]
    out.append(f"  first {len(a['first'])} ACCEPTs, labeller groups {a['groups']}")
    p = res["progress"]
    out.append(f"  finished items {p['finished']} of {p['of']}; longest finished prefix {p['longest_finished_prefix']}")
    return "\n".join(out)


# ----------------------------------------------------------------------------------------------------- selftest

# the fresh block's plant fields (RESULTS-AVMIN-FRESH2-2026-10-10 1.1-1.3, from the bundles' pump_sets.csv): k ->
# (archetype, control, drive per unit); stations have no control
FRESH_PLANTS = {
    13062: ("train", "valve_flow", [False]), 13064: ("station", None, [True, False]),
    13066: ("train", "valve_flow", [True]), 13067: ("station", None, [True]),
    13070: ("train", "valve_flow", [True]), 13072: ("station", None, [True, True, False]),
    13074: ("train", "vfd_flow", [True]), 13075: ("station", None, [True, False]),
    13078: ("train", "vfd_flow", [True]), 13080: ("station", None, [False, True, False]),
    13082: ("train", "valve_flow", [False]), 13083: ("station", None, [False, False, False]),
    13086: ("train", "fixed", [True]), 13088: ("station", None, [True, False]),
    13090: ("train", "fixed", [False]), 13091: ("station", None, [True]),
    13094: ("train", "vfd_flow", [True]), 13096: ("station", None, [False, True]),
    13098: ("train", "vfd_flow", [True]), 13099: ("station", None, [True]),
    13102: ("train", "fixed", [False]), 13104: ("station", None, [False, False]),
    13106: ("train", "valve_flow", [True]), 13107: ("station", None, [False, False, True]),
    13110: ("train", "valve_flow", [True]), 13112: ("station", None, [True, False, True]),
    13114: ("train", "fixed", [False]), 13115: ("station", None, [True, True, True]),
    13118: ("train", "valve_flow", [True]), 13120: ("station", None, [False, True, True])}
RUNS = "D:/worldparts-data/avmin/runs"
DEV_BLOCKS = {"b6m": "b6m-fresh2-20261013-k{k}", "a6b": "h3b-a6b-fresh-20261018-k{k}"}
CALIB = os.path.join(RUNS, "h3b-a8-calibration-20261018")
REGRADES = "D:/worldparts-data/avmin/regrade"
A6B_TFIT15 = os.path.join(REGRADES, "h3b-a6b-tfit15-20261018", "regrade.jsonl")  # A6b's regrade at T_fit 1.5
CALIB_TFIT = os.path.join(REGRADES, "h3b-a8-calibration-20261018-tfit", "regrade.jsonl")  # A8's, at T_fit 1.25


def _frame_row(k, arch, ctl, drive, status="ok"):
    return {"cell": "F3/G-ind", "k": k, "attempt": 0, "status": status, "archetype": arch, "control": ctl,
            "drive": drive}


def _lab(k, row):
    """A fake labeller record (labeller-record/1 shape, the documented A(a) setting) whose Y row is row."""
    v = {"interior": "non_identifiable", "threshold_tie": "non_identifiable", "undecided": "non_identifiable",
         "absorbed": "absorbed", "void": "absorbed", "misfit_answer_changing": "misfit_answer_changing"}[row]
    s = {"documented": {"overrides": dict(OC.Y_OVERRIDES), "open_rows": OC.Y_OPEN_ROWS},
         "class_V_int": {"power_0.10": v}, "class": {"power_0.10": "void" if row == "void" else v},
         "labels": {f"{rd}/power_0.10:hi": row for rd in ("primary", "main")} if v == "non_identifiable" else {}}
    return {"schema": "labeller-record/1", "draw": {"id": f"head/e4/census_f3_g-ind_k{k}_a000", "version": "6613304"},
            "settings": {"documented": s}}


def _av(k, dec, reasons=(), arch="station", ctl=None, tol="harness_tol_floor", floor=None):
    r = {"id": f"new/k{k}", "k": k, "variant": "clean", "dose": None, "decision": dec, "reasons": list(reasons),
         "archetype": arch, "control": ctl, "tol_source": tol, "provisional_R2b": any(
             isinstance(x, dict) and x.get("rule") == "R2b" for x in reasons) and tol == "harness_tol_floor"}
    if floor:
        r["floor_reading"] = {"decision": floor, "reasons": [], "needs_rerun": floor == "NEEDS_RERUN"}
        r["accepted_under_grader_tol"] = dec == "ACCEPT" and floor != "ACCEPT"
    return r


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
        except (ValueError, OC.Refused):
            pass

    # 1. the walk: skips, kept types, prefix, stop on an unknown status
    st, vf = ("station", None, [True, True]), ("train", "valve_flow", [False])
    fr = [_frame_row(11001, *st), _frame_row(11002, "train", "fixed", [False]), _frame_row(11003, *vf),
          _frame_row(11004, "train", "vfd_flow", [False]), _frame_row(11005, *st, status="no clean draw"),
          _frame_row(11006, "station", None, [True, False]), _frame_row(11007, *vf), _frame_row(11008, *st)]
    w = walk(fr, prefix=3)
    ok([d["k"] for d in w["draws"]] == [11001, 11003, 11007] and w["complete"] and w["kept_beyond_prefix"] == 1,
       f"walk: {[d['k'] for d in w['draws']]}")
    ok([s["k"] for s in w["skipped"]] == [11002, 11004, 11005, 11006], "skipped rows listed")
    refuses(lambda: walk([_frame_row(11001, *st, status="error")]), "an unknown status stops the walk")
    ok(not walk(fr, prefix=60)["complete"], "a short frame is not complete")

    # 2. the tables on fakes: 12 kept draws
    fr = [_frame_row(11000 + i, *(st if i % 2 else vf)) for i in range(1, 13)]
    r2m_b = {"rule": "R2m", "borderline": True}
    tw = {"rule": "R3", "detail": "class ['no_fault'] (wrong_impeller_or_trim@P1[sub:wrong_impeller_or_trim])"}
    sv = {"arch": "train", "ctl": "valve_flow"}
    av = [_av(11001, "REJECT", [{"rule": "R2m", "borderline": False}]),          # justified (labeller interior)
          _av(11002, "REJECT", [{"rule": "R2b"}], **sv),                         # not justified (absorbed); R2b-only
          _av(11003, "REJECT", [r2m_b]),                                         # boundary (AV-min borderline only)
          _av(11004, "REJECT", [{"rule": "R2a"}, tw], **sv),                     # boundary (labeller threshold tie)
          _av(11005, "REJECT", [{"rule": "R3"}]),                                # pending (no labeller record)
          _av(11006, "BAND_DEPENDENT", [{"rule": "R2b"}], **sv),
          _av(11007, "MARGIN_DEPENDENT"),
          _av(11008, "ERROR", **sv),
          _av(11009, "ACCEPT", tol="gate", floor="NEEDS_RERUN"),
          _av(11010, "ACCEPT", **sv), _av(11011, "ACCEPT")]                      # 11012 pending (no AV-min row)
    lab = [_lab(11001, "interior"), _lab(11002, "absorbed"), _lab(11003, "absorbed"), _lab(11004, "threshold_tie"),
           _lab(11009, "interior"), _lab(11010, "void")]
    res = analyse(fr, av, lab, prefix=12)
    g = res["readings"]["graded"]
    ok(g["n"] == 10 and g["counts"]["REJECT"] == 5 and g["raw"]["k"] == 5 and g["listed_outcomes"] == 1,
       f"graded counts {g['counts']} n {g['n']}")
    ok(g["pooled_band_and_margin_as_rejections"]["k"] == 7 and g["bounds_listed_as_rejections"]["k"] == 6
       and g["bounds_listed_as_rejections"]["n"] == 11 and g["bounds_listed_as_acceptances"]["n"] == 11,
       "pooled bounds")
    ok(res["pending"] == [11012], "a draw with no AV-min row is pending")
    rl = res["relabel"]
    ok((rl["justified"], rl["boundary"], rl["not_justified"], rl["pending"]) == (1, 2, 1, 1), f"relabel {rl['ks']}")
    ok(rl["relabelled"]["k"] == 4 and rl["relabelled_pending_as_justified"]["k"] == 3
       and rl["boundary_row"]["k"] == 2 and rl["pooled_boundary_as_justified"]["k"] == 2, "relabelled rows")
    ok(rl["boundary_sources"] == {"labeller boundary label": 1, "twin tie": 0, "borderline R2m": 1},
       f"boundary sources {rl['boundary_sources']}")
    lab_a = lab[:2] + [_lab(11003, "undecided")] + lab[3:]
    lab_a[2]["settings"]["documented"]["labels"] = {"main/power_0.10:hi": "interior"}  # NI only through a 1f row
    ra = analyse(fr, av, lab_a, prefix=12)
    ok(ra["relabel"]["ks"]["justified"] == [11001] and ra["relabel_avmin_world"]["ks"]["justified"] == [11001, 11003]
       and ra["draws"][2]["y"] == "undecided" and ra["draws"][2]["y_avmin_world"] == "interior",
       f"TODO-28: AV-min's world {ra['relabel_avmin_world']['ks']}")
    ok(res["readings"]["floor"]["counts"]["NEEDS_RERUN"] == 1 and res["readings"]["floor"]["n"] == 9,
       "the floor reading: an ACCEPT under the gate tol needs a rerun at the floor")
    ok(res["readings"]["without_r2b_only"]["raw"]["k"] == 4, "without R2b-only rejections")
    br = res["by_reason"]
    ok(br["R2m"] == {"with": 2, "alone": 2} and br["R3"] == {"with": 2, "alone": 1} and br["R2b"]["alone"] == 1,
       f"by reason {br}")
    ok(br["boundary marks"] == {"twin tie": 1, "borderline R2m": 1}, "boundary marks")
    bt = res["by_type"]
    ok(bt[OC.KEPT_TYPES[0]]["raw"]["k"] == 3 and bt[OC.KEPT_TYPES[1]]["raw"]["k"] == 2, "by plant type")
    a = res["accepts_labelled"]
    ok([x["k"] for x in a["first"]] == [11009, 11010, 11011] and a["groups"] == {"Y": 1, "void": 1, "pending": 1},
       f"accepts labelled {a}")
    ok(res["tolerance"]["accepted_under_grader_tol"] == 1 and res["tolerance"]["provisional_R2b"] == 2, "tol table")
    p = res["progress"]
    ok(p == {"finished": 9, "longest_finished_prefix": 4, "of": 12}, f"progress {p}")
    ok(res["draws"][3]["boundary_marks"] == ["twin tie"], "the per-draw table")
    refuses(lambda: analyse(fr, av + av[:1], lab, prefix=12), "two AV-min rows for one k")
    refuses(lambda: analyse(fr, av, lab + lab[:1], prefix=12), "two labeller records for one k")
    bad = [dict(x) for x in av]
    bad[0]["archetype"] = "train"
    refuses(lambda: analyse(fr, bad, lab, prefix=12), "an AV-min row whose plant is not the frame's")

    # 2b. rule 9: the same rows, each in its own job folder, read at T_fit 1.25 from regrade lines. k11010's ACCEPT is a
    #     REJECT at 1.25; k11011's line is at 1.5 and k11007's does not reproduce (held); k11003 has no line
    #     (awaiting); k11008's ERROR has no readings; k11009's line gives the floor reading at 1.25
    base = tmp or tempfile.mkdtemp(prefix="e4-selftest-")
    os.makedirs(base, exist_ok=True)
    paths, lines = [], []
    for r in av:
        jd = os.path.join(base, "e4-regrade", f"k{r['k']}")
        os.makedirs(jd, exist_ok=True)
        paths.append(os.path.join(jd, "results.jsonl"))
        with open(paths[-1], "w", encoding="utf-8") as fh:
            fh.write(json.dumps(r) + "\n")
        if r["k"] == 11003:
            continue
        dec, rs = ("REJECT", [{"rule": "R1"}]) if r["k"] == 11010 else (r["decision"], r["reasons"])
        ln = {"id": r["id"], "k": r["k"], "decision_json": OC.decision_json(jd, r).replace("\\", "/"),
              "t_fit": {"record": 1.5, "applied": 1.5 if r["k"] == 11011 else 1.25},
              "reproduces": None if r["k"] == 11008 else r["k"] != 11007, "tol": {"source": "record"},
              "regraded": {"decision": dec, "reasons": rs}}
        if r["k"] == 11009:
            ln.update(floor_reading={"decision": "REJECT", "reasons": [{"rule": "R2b"}], "needs_rerun": False},
                      accepted_under_grader_tol=True)
        lines.append(ln)
    gp = os.path.join(base, "e4-regrade", "regrade.jsonl")
    with open(gp, "w", encoding="utf-8") as fh:
        fh.writelines(json.dumps(x) + "\n" for x in lines)
    rows9, left9, info9 = OC.read_avmin(paths, [gp])
    r9 = analyse(fr, rows9, lab, prefix=12, avmin_left=left9)
    g9 = r9["readings"]["graded"]
    ok(r9["pending"] == [11003, 11007, 11011, 11012] and r9["avmin_left_out"]["awaiting_regrade"] == [11003]
       and [x[0] for x in r9["avmin_left_out"]["held"]] == [11007, 11011] and "T_fit 1.5" in
       r9["avmin_left_out"]["held"][1][1], f"rule 9: pending and left out {r9['pending']} {r9['avmin_left_out']}")
    ok(g9["counts"]["REJECT"] == 5 and g9["n"] == 7 and g9["listed_outcomes"] == 1
       and [d["decision"] for d in r9["draws"] if d["k"] == 11010] == ["REJECT"],
       f"rule 9: the decisions at T_fit 1.25 are counted, never the decide's own: {g9['counts']}")
    dt = {d["k"]: d["t_fit_source"] for d in r9["draws"]}
    ok(dt[11010] == "regrade at T_fit 1.25" and dt[11003] == OC.AWAITING and dt[11012] is None
       and dt[11008].startswith("not regradable"), f"t_fit_source per draw {dt}")
    ok([x["floor"] for x in r9["tolerance"]["gate_tol_draws"]] == ["REJECT"]
       and r9["tolerance"]["accepted_under_grader_tol"] == 1, "the floor reading at T_fit 1.25 from the line")
    ok(info9["held"] == 2 and info9["awaiting"] == 1 and info9["regrade_lines_matched"] == 10, f"info {info9}")
    own9 = analyse(fr, *OC.read_avmin(paths, [], own_t_fit=True)[:1], lab, prefix=12)
    ok(own9["readings"]["graded"] == g and own9["pending"] == [11012], "own_t_fit (development): the decide's own")
    refuses(lambda: analyse(fr, rows9, lab, prefix=12, avmin_left=left9 + left9[:1]), "a k left out twice")
    refuses(lambda: analyse(fr, av[:3], lab, prefix=12, avmin_left=left9), "a k both read and left out")

    # 3. the order: the k-list file's hash and block; the dev floor without it
    kp = os.path.join(base, "klists.json")
    order = [11007, 11001, 11003, 11012, 11005, 11002, 11004, 11006, 11008, 11009, 11010, 11011]
    with open(kp, "w", encoding="utf-8") as fh:
        json.dump({"lists": {"E4": {"F3/G-ind": order}}}, fh)
    with open(kp, "rb") as fh:
        ksha = hashlib.sha256(fh.read()).hexdigest()
    ks, info = read_klists(kp, ksha, block=(11000, 11999))
    ok(ks == order and info["sha256"] == ksha, "k list read")
    ok([r["k"] for r in order_frame(fr, ks)] == order, "the frame in the list's order")
    ok([r["k"] for r in order_frame(fr[:11], ks)] == [11007, 11001, 11003], "the walk stops at a listed k not scoped")
    refuses(lambda: read_klists(kp, "0" * 64, block=(11000, 11999)), "a k-list file whose SHA-256 differs")
    refuses(lambda: read_klists(kp, None), "--klists without --klists-sha256")
    refuses(lambda: read_klists(kp, ksha), "development k outside the E4 block")
    refuses(lambda: order_frame(fr + [_frame_row(11099, *st)], ks), "a frame k not in the list")
    refuses(lambda: order_frame(fr, dev_k_min=11005), "a frame k below the floor without --klists")
    refuses(lambda: order_frame(fr + fr[:1]), "a k twice in the frame")
    lo, hi = e4_block()
    ok(hi - lo + 1 == 1000 and hi < OC.DEV_K_MIN, "the E4 block from klists_h3b: 1,000 k below the development k")

    # 4. development records (read only): the fresh block at b6m and A6b, and the calibration
    if dev and os.path.isdir(RUNS):
        frame = [_frame_row(k, *v) for k, v in sorted(FRESH_PLANTS.items())]
        # (raw REJECTs, borderline-R2m-only REJECTs, n, k13082's floor outcome: build 5 had no band check, so its
        # floor reading is a plain REJECT; at 46a5e82 the floor's R2b needs a band check the record lacks)
        want = {"b6m": (3, ["13067", "13099"], 6, "REJECT"), "a6b": (2, ["13067"], 6, "NEEDS_RERUN")}
        for name, pat in DEV_BLOCKS.items():
            ps = [p for p in (os.path.join(RUNS, pat.format(k=k), "results.jsonl") for k in sorted(FRESH_PLANTS))
                  if os.path.exists(p)]
            # these records have no regrade at T_fit 1.25: read at the decide's own (development switch)
            rows, left, _ = OC.read_avmin(ps, [], own_t_fit=True)
            if len(rows) != 20 or left:
                print(f"e4 selftest: {name}: {len(rows)} of 20 records found; skipped")
                continue
            res = analyse(frame, rows, [], prefix=PREFIX, avmin_left=left)
            g = res["readings"]["graded"]
            r, bnd, n, fl = want[name]
            ok([d["k"] for d in res["draws"]] == [13062, 13067, 13082, 13091, 13099, 13115], f"{name}: kept draws")
            ok(g["n"] == n and g["raw"]["k"] == r, f"{name}: raw {g['raw']}")
            ok(sorted(str(d["k"]) for d in res["draws"] if d["boundary_marks"] and d["decision"] == "REJECT"
                      and set(d["boundary_marks"]) == {"borderline R2m"}) == bnd, f"{name}: borderline R2m")
            ok(res["tolerance"]["accepted_under_grader_tol"] == 1, f"{name}: k13082 accepted under the gate tol")
            ok([x["floor"] for x in res["tolerance"]["gate_tol_draws"] if x["k"] == 13082] == [fl],
               f"{name}: k13082's floor reading")
            ok(len(res["walk"]["skipped"]) == 24 and not res["walk"]["complete"], f"{name}: the walk")
            print(f"e4 selftest, development {name} (fresh block, kept types): " + summary_text(res).split("\n")[1]
                  .strip())
            if name == "a6b" and os.path.exists(A6B_TFIT15):
                # rule 9 on real lines: A6b's regrade is at T_fit 1.5, so every decision is held, none counted
                rows, left, info = OC.read_avmin(ps, [A6B_TFIT15])
                res = analyse(frame, rows, [], prefix=PREFIX, avmin_left=left)
                ok(not rows and len(left) == 20 and all(x["kind"] == "held" and "T_fit 1.5" in x["why"] for x in left)
                   and res["pending"] == [d["k"] for d in res["draws"]] and res["readings"]["graded"]["n"] == 0
                   and info["regrade_lines_matched"] == 20, f"{name}: a regrade at T_fit 1.5 holds every row")
        cs, cr = os.path.join(CALIB, "slots.jsonl"), os.path.join(CALIB, "results.jsonl")
        if os.path.exists(cs) and os.path.exists(cr) and os.path.exists(CALIB_TFIT):
            rows, left, info = OC.read_avmin([cr], [CALIB_TFIT])  # the calibration's own regrade at T_fit 1.25
            res = analyse(OC.read_jsonl(cs), rows, [], prefix=PREFIX, avmin_left=left)
            g = res["readings"]["graded"]
            ok(not left and info["regrade_lines_matched"] == 30, f"calibration: every row read at T_fit 1.25 {info}")
            ok(len(res["draws"]) == 11 and g["n"] == 11 and g["raw"]["k"] == 1, f"calibration: raw {g['raw']}")
            ok([d["k"] for d in res["draws"] if d["decision"] == "REJECT"] == [13538], "calibration: k13538")
            ok(res["by_type"][OC.KEPT_TYPES[0]]["raw"]["k"] == 0 and res["by_type"][OC.KEPT_TYPES[0]]["n"] == 5,
               "calibration: the all-drive stations, 5 ACCEPT")
            ok({d["t_fit_source"] for d in res["draws"]} == {"regrade at T_fit 1.25"}, "calibration: t_fit_source")
            print("e4 selftest, development A8 calibration (kept types, at T_fit 1.25): "
                  + summary_text(res).split("\n")[1].strip())

    if not tmp:
        shutil.rmtree(base, ignore_errors=True)
    if fails:
        print(f"e4_analysis selftest: FAIL ({len(fails)})")
        for f in fails:
            print("  -", f)
        return 1
    print("e4_analysis selftest: OK (walk, tables, relabelling, AV-min at T_fit 1.25, order and guards"
          + (", development records)" if dev else ")"))
    return 0


# ---------------------------------------------------------------------------------------------------------- CLI


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    a = sp.add_parser("analyse")
    a.add_argument("--frame", required=True)
    a.add_argument("--klists", default=None)
    a.add_argument("--klists-sha256", default=None)
    a.add_argument("--avmin", action="append", required=True)
    a.add_argument("--avmin-regrade", action="append", default=[])
    a.add_argument("--avmin-own-t-fit", action="store_true",
                   help="development only: keep AV-min rows with no regrade line, at the decide's own T_fit")
    a.add_argument("--labeller", action="append", default=[])
    a.add_argument("--prefix", type=int, default=PREFIX)
    a.add_argument("--y-setting", default=None, help="development only: another labeller setting, no A(a) check")
    a.add_argument("--out", default=None)
    a = sp.add_parser("selftest")
    a.add_argument("--no-dev", action="store_true")
    a.add_argument("--tmp", default=None)
    a = ap.parse_args(argv)
    if a.cmd == "selftest":
        return selftest(not a.no_dev, a.tmp)
    frame = OC.read_jsonl(a.frame)
    order, kinfo = None, None
    if a.klists:
        order, kinfo = read_klists(a.klists, a.klists_sha256)
    elif a.klists_sha256:
        raise SystemExit("--klists-sha256 without --klists")
    rows = order_frame(frame, order)
    av, left, tinfo = OC.read_avmin(a.avmin, a.avmin_regrade, a.avmin_own_t_fit)
    res = analyse(rows, av, [r for p in a.labeller for r in OC.read_jsonl(p)], a.prefix, a.y_setting, left)
    res["avmin_t_fit"] = tinfo
    res["inputs"] = {"frame": os.path.abspath(a.frame), "klists": kinfo, "avmin": [os.path.abspath(p) for p in a.avmin],
                     "avmin_regrade": [os.path.abspath(p) for p in a.avmin_regrade],
                     "avmin_own_t_fit": a.avmin_own_t_fit,
                     "labeller": [os.path.abspath(p) for p in a.labeller], "y_setting": a.y_setting or OC.Y_SETTING}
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
