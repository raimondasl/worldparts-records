"""Mechanical classification of an AV-min decision for the H3b calibration (PREDICTIONS-AVMIN-H3B-CALIBRATION.md,
section 5). A new transcription, written beside the frozen one, which is not edited: research repository
opsbench/pilots/predictions-avmin-fresh-2026-10-08/classify_rejects.py (sha256 b0a320cd...ea154e9b, commit 0bcd997).
The predictions file's text is authoritative; this is its transcription. Standard library only.

Reads one decision.json (schema avmin-decision/1; the documented setting primary since H3b, owner decision OD1 (b))
and, with --regrade, the avmin_regrade.py line of that record, and nothing else.

Changes from the frozen transcription (the predictions file, section 5.2, gives the reason for each):
  C1  The reading is the decision's primary reading (decision.json 'primary.reading': documented/ticket in H3b). A
      record without 'primary' (build 5) keeps wide/ticket.
  C2  R3: the witness is the margin's competitor and the gap the margin's delta chi2 (the expected one, OD2 (c);
      'gap_kind' says which). A record without 'margin' keeps the reading's competitor and observed delta chi2.
  C3  R2a: the gap is the gold class's expected delta chi2 where the expected table holds that class, else its
      observed delta chi2 in the reading's class table ('gap_kind').
  C4  A boundary refit ('[present:' or '[sub:' in a world id) counts as a threshold twin ('[twin-') does: the world
      exists only with a fault held on the other side of its minimum.
  C5  R2m: category 'not determinable', tested after the R3 branch and before R2b. Subtypes, in this order:
      'borderline' (an R2m reason with borderline true: W within BORDER_W 0.02 of DET_W 0.2), 'undecided' (an
      interval of an R2m reason decided by its estimate), 'also R2b', 'best world did not converge'. On the R2a and
      R3 branches R2m adds the subtype 'also R2m'.
  C6  R2b: category 'tolerance' as before, with the subtype 'best world did not converge' when the R2b reason says so
      (build 4's F4 fields). Rule (a), the owner's decision of 2026-10-17 (R2 on the primary reading grades the
      lowest world of the best world's class the decide found): an R2b reason that carries the world graded's own
      fields ('graded_converged'; every R2b on a reading with 'graded_world' does, since 565c45f) is read from them,
      subtype 'world graded did not converge'. A record made before the rule keeps the F4 reading.
  C7  MARGIN_DEPENDENT: category 'margin-dependent'. Subtype: 'upper bound' (margin reason 'upper bound') or
      'between power 0.10 and ln 3'; then 'observed fallback' (margin kind 'observed'), 'target did not converge'
      (margin target converged false), and 'boundary competitor' or 'interior competitor' (the competitor read as the
      R3 branch reads its witness: a twin or boundary refit, or a differing fault within 10 % of its minimum).
  C8  BAND_DEPENDENT: category 'band-dependent'. Subtype: why the EN-band rejection is not confirmed at the
      second-answer band (does not survive: there ACCEPT or MARGIN_DEPENDENT; incomplete, with each reason's short
      name; fits stopped; slip-dependent). 'en_band' holds the category and subtype the EN-band reasons would get as
      a REJECT. With a regrade line (C11), why a check is incomplete is read from the line's flags ('band check
      incomplete: ...'), so it holds at the T_fit the line applied.
  C9  ACCEPT: subtype 'censored' or 'uncensored' on H3b records (with 'primary'): decision.json 'censored'; for an
      ACCEPT made by a regrade (C11), the record's censor mark ('censor.censors'), as decide's documented_outcome
      reads it.
  C10 NEEDS_RERUN (a regrade's own outcome): category 'needs rerun'.
  C11 --regrade FILE: a record whose avmin_regrade.py line (matched by its decision_json path) gives another
      decision or other reasons is classified with the regraded decision and reasons: the outcome at the T_fit and
      gold the regrade applied (OD8b). The line's flags are kept beside the record. A line that is not regradable
      (reproduces and regraded both null) is accepted only for an R0, R4, ERROR or OUT_OF_SCOPE record, which is
      classified from its record. A line that does not reproduce its record is refused: that draw is decided again
      and its new record is classified.
  C12 R1: subtype 'largest per-tag chi2/n: <tag> <value>' (descriptive only), on H3b records.
Every other branch is the frozen one, so a build-5 record without R2m gets the frozen transcription's label (the
selftest checks it against the frozen file when that file is present).

    python -I classify_rejects.py <decision.json> [<decision.json> ...] [--regrade <regrade.jsonl>]
    python -I classify_rejects.py --selftest [--frozen <frozen classify_rejects.py>]

Prints one JSON line per file.
"""

from __future__ import annotations

import argparse
import copy
import json
import math
import os
import re
import sys

MARGIN_LN3 = 2.1972246  # the ACCEPT margin, delta chi2 = 2 ln 3 (the frozen file's primary margin)
POWER_010 = 0.1319884  # OD2 (c): R3 within power 0.10
NEAR = 0.10  # "within 10 % of its minimum"
FROZEN_DEFAULT = ("C:/Users/raimo/world-model/reports/opsbench/pilots/predictions-avmin-fresh-2026-10-08/"
                  "classify_rejects.py")

# Minimum magnitudes as every F3/G-ind ticket's vocabulary table prints them (ticket units); the frozen file's table,
# unchanged (opsim.faults.VOCABULARY m_min at a50ba13 gives the same values). pressure_sensor_fault: 2 x the host
# transmitter's stated accuracy (pt_min).
M_MIN = {
    "worn_pump": 5.0, "pump_running_slow": 3.0, "wrong_impeller_or_trim": 4.0, "blocked_suction_strainer": 0.3,
    "low_suction_level": 0.5, "air_entrainment": 3.0, "throttled_valve": 20.0, "check_valve_passing": 3.0,
    "clogged_filter": 1.3, "pipe_scaling": 8.0, "leak": 2.0, "uv_lamp_degraded": 20.0, "flow_sensor_fault": 1.0,
}
BOUNDARY_MARKS = ("[twin-", "[present:", "[sub:")  # C4

# C8: the band check's 'incomplete' texts (agentview/decide/pipeline.py band_outcome at a50ba13) and short names
INC_FLAG = "band check incomplete: "  # decide.pipeline.documented_flags: one flag per reason a check is incomplete
NOT_REGRADABLE = ("ERROR", "OUT_OF_SCOPE")  # with R0 and R4: records avmin_regrade.py cannot regrade (no readings)
INCOMPLETE_NAMES = (
    ("a failed band refit", "failed band refit (tight best above the T_fit applied)"),
    ("stopped on the CPU budget: the check's search", "band profile cut by the CPU budget"),
    ("are not in the record", "lower band world: a graded magnitude not in the record"),
    ("the expected delta chi2 at the band stopped on the CPU budget", "band margin cut by the CPU budget"),
    ("R3 at the band rests on the tight best's prediction", "R3 at the band with a lower band world of the class"),
)


def names(cls):
    """Answer class (list) -> set of fault names; ['no_fault'] -> empty set."""
    return set() if list(cls or []) == ["no_fault"] else set(cls or [])


def pt_min(d, world_id):
    """2 x stated accuracy of the PT named in the world id, from decision.json sigma (sigma / (sigma/stated))."""
    m = re.search(r"pressure_sensor_fault@(PT-\d+)", world_id or "")
    if not m:
        return None
    s = (d.get("sigma") or {}).get(m.group(1)) or {}
    r = s.get("sigma_over_stated_accuracy")
    if not r or not s.get("sigma"):
        return None
    return 2.0 * s["sigma"] / r


def _num(x):
    if isinstance(x, str):
        try:
            return float(x)
        except ValueError:
            return None
    return x


def near_min(d, world, name):
    m = _num((world.get("mags") or {}).get(name))
    if m is None or (isinstance(m, float) and not math.isfinite(m)):
        return False  # fault not fitted in this world: magnitude 0, far from its minimum
    mm = pt_min(d, world.get("id")) if name == "pressure_sensor_fault" else M_MIN.get(name)
    if mm is None:
        return False  # reverse_rotation (identity) or an unknown minimum
    return abs(abs(m) - mm) <= NEAR * mm


def is_boundary(world):
    wid = (world or {}).get("id") or ""
    return any(mark in wid for mark in BOUNDARY_MARKS)


def narrow_accepts(d):
    n = (d.get("readings") or {}).get("narrow/ticket")
    if not n:
        return None
    return (not n["R1"]["1.5"]) and n["grade"]["correct"] and not n["R3"]["ln3"]


def primary_key(d):
    """C1: decision.json 'primary.reading'; build 5's records (no 'primary') decided on wide/ticket."""
    return (d.get("primary") or {}).get("reading") or "wide/ticket"


def class_row(P, world_id=None, cls=None):
    """The reading's class-table row of a world id (or, failing that, of a class)."""
    rows = P.get("classes") or []
    for r in rows:
        if world_id is not None and r.get("id") == world_id:
            return r
    if cls is not None:
        for r in rows:
            if names(r.get("cls")) == names(cls):
                return r
    return None


def gold_names(d):
    g = d.get("gold") or {}
    return set() if g.get("label") == "no_fault" else set(g.get("faults") or [])


def expected_of(d, cls):
    """C3: the expected delta chi2 entry of a class (decision.json 'expected_dchi2'), or None."""
    for e in (d.get("expected_dchi2") or {}).get("entries") or []:
        if names(e.get("cls")) == names(cls):
            return e
    return None


def witness(d, W, G, gold):
    D = names(W.get("cls")) ^ gold  # the fault names that make W's answer differ from the gold's
    twin = is_boundary(W) or (G is not None and is_boundary(G))
    near = sorted(f for f in D if near_min(d, W, f))
    return dict(id=W.get("id"), cls=W.get("cls"), mags=W.get("mags"), differing=sorted(D), near_min=near,
                twin=twin), bool(twin or near)


def r2m_subtype(d, rules, reasons):
    """C5: 'borderline', 'undecided', 'also R2b', 'best world did not converge'; None when none applies."""
    r2m = [r for r in reasons if r.get("rule") == "R2m"]
    parts = []
    if any(r.get("borderline") for r in r2m):
        parts.append("borderline")
    if any((iv or {}).get("kind") == "undecided" for r in r2m for iv in (r.get("intervals") or {}).values()):
        parts.append("undecided")
    if "R2b" in rules:
        parts.append("also R2b")
    if any(r.get("best_converged") is False for r in r2m):
        parts.append("best world did not converge")
    return "; ".join(parts) or None


def _fits_stopped(bc):
    """The band check's fits did not finish (decide.band: status and fits_status 'incomplete', with 'why')."""
    fs = bc.get("fits_status")
    if fs is not None:
        return fs != "done"
    return bc.get("status") == "incomplete" and not bc.get("incomplete")


def _short_names(why):
    short = []
    for w in why:
        hit = next((s for k, s in INCOMPLETE_NAMES if k in str(w)), "other")
        if hit not in short:
            short.append(hit)
    return "incomplete: " + "; ".join(short)


def band_subtype(d):
    """C8: why a BAND_DEPENDENT record's rejection is not confirmed at the second-answer band. With a regrade line
    (C11, 'regraded_flags'), why the check is incomplete is read from the line's flags, at the T_fit it applied."""
    bc = d.get("band_check") or {}
    st = bc.get("status")
    if st == "slip-dependent":
        return "slip-dependent (trigger df)"
    if _fits_stopped(bc):  # the fits stopped: the same at any T_fit
        txt = str(bc.get("why") or "")
        kind = "CPU budget" if "budget" in txt.lower() else ("steps" if "step" in txt.lower() else "failure")
        return f"fits stopped: {kind}"
    flags = d.get("regraded_flags")
    if flags is not None:
        inc = [str(f)[len(INC_FLAG):] for f in flags if str(f).startswith(INC_FLAG)]
        if inc:
            return _short_names(inc)
        if bc.get("survives") is False:
            return f"does not survive: there {bc.get('tight_outcome')}"
        # the record's check was incomplete at its own T_fit only (a failed band refit that the regrade's T_fit
        # removes); the line does not carry the tight outcome
        return "does not survive: there ACCEPT or MARGIN_DEPENDENT (not named in the regrade line)"
    if bc.get("survives") is False:
        return f"does not survive: there {bc.get('tight_outcome')}"
    if st == "incomplete" and bc.get("incomplete"):
        return _short_names(bc["incomplete"])
    return f"other (band check status {st})"


def classify(d):
    dec = d.get("decision")
    reasons = list(d.get("reasons") or [])
    rules = [r["rule"] for r in reasons]
    key = primary_key(d)
    out = dict(decision=dec, reasons=rules, reading=key, category=None, subtype=None, witness=None, gap=None,
               gap_kind=None, en_band=None, narrow_accepts=narrow_accepts(d), dchi2_kind=None)
    if dec == "ACCEPT":
        h3b = "primary" in d  # C9: an H3b record carries the censor mark; build 5's records keep the frozen label
        # an ACCEPT made by a regrade (C11) reads the record's censor mark, as documented_outcome does
        cens = (d.get("censor") or {}).get("censors") if d.get("regraded_from") else d.get("censored")
        out.update(category="accept", subtype=("censored" if cens else "uncensored") if h3b else None)
        return out
    if dec == "OUT_OF_SCOPE":
        out["category"] = "out_of_scope"
        return out
    if dec == "NEEDS_RERUN":  # C10
        out.update(category="needs rerun", subtype="the regrade needs a band check the record does not hold")
        return out
    if dec == "ERROR":
        out.update(category="other", subtype="error")
        return out
    if dec == "BAND_DEPENDENT":  # C8
        sub = copy.deepcopy(d)
        sub["decision"] = "REJECT"
        inner = classify(sub)
        out.update(category="band-dependent", subtype=band_subtype(d),
                   en_band=dict(category=inner["category"], subtype=inner["subtype"]),
                   witness=inner["witness"], gap=inner["gap"], gap_kind=inner["gap_kind"])
        return out
    if "R0" in rules:
        det = " ".join(r.get("detail", "") for r in reasons if r["rule"] == "R0")
        sub = "R0: drive train" if re.search(r"vfd_flow|drive", det) else "R0: other"
        out.update(category="other", subtype=sub)
        return out
    if "R4" in rules:
        out["category"] = "budget"
        return out
    if "R1" in rules:
        pt = ((d.get("fit_check") or {}).get("per_tag") or {}) if "primary" in d else {}  # C12: H3b records
        top = max(pt.items(), key=lambda kv: kv[1]) if pt else None
        out.update(category="fit-check failure",
                   subtype=None if top is None else f"largest per-tag chi2/n: {top[0]} {top[1]:.3f}")  # C12
        return out
    P = (d.get("readings") or {}).get(key) or {}
    out["dchi2_kind"] = P.get("dchi2_kind")
    gold = gold_names(d)
    best = P.get("best") or d.get("best") or {}
    margin = d.get("margin") if "primary" in d else None
    if dec == "MARGIN_DEPENDENT":  # C7
        m = margin or {}
        c = m.get("competitor") or {}
        W = class_row(P, c.get("id"), c.get("cls")) or dict(id=c.get("id"), cls=c.get("cls"), mags={})
        wit, bnd = witness(d, W, best, gold)
        parts = ["upper bound" if m.get("reason") == "upper bound" else "between power 0.10 and ln 3"]
        if m.get("kind") == "observed":
            parts.append("observed fallback")
        if (m.get("target") or {}).get("converged") is False:
            parts.append("target did not converge")
        parts.append("boundary competitor" if bnd else "interior competitor")
        out.update(category="margin-dependent", subtype="; ".join(parts), witness=wit, gap=m.get("dchi2"),
                   gap_kind=m.get("kind"))
        return out
    if "R2a" in rules:
        W = best  # the wrong class wins
        G = class_row(P, cls=list(gold) or ["no_fault"])  # best world of the gold's class, if any reached the full pass
        e = expected_of(d, list(gold) or ["no_fault"]) if margin is not None else None
        if e is not None and _num(e.get("dchi2")) is not None:  # C3
            gap, gap_kind = _num(e["dchi2"]), "expected" if e.get("kind") != "observed" else "observed"
        else:
            gap, gap_kind = (_num(G["dchi2"]), "observed") if G else (math.inf, None)
    elif "R3" in rules:
        if margin is not None and margin.get("competitor"):  # C2
            c = margin["competitor"]
            W = class_row(P, c.get("id"), c.get("cls")) or dict(id=c.get("id"), cls=c.get("cls"), mags={})
            gap, gap_kind = _num(margin.get("dchi2")), margin.get("kind")
        else:
            W, gap, gap_kind = P.get("competitor") or {}, _num(P.get("dchi2")), "observed"
        G = best  # the best grades right; a different class is within the margin
    elif "R2m" in rules:  # C5
        out.update(category="not determinable", subtype=r2m_subtype(d, rules, reasons))
        return out
    elif "R2b" in rules:  # C6
        r2b = [r for r in reasons if r["rule"] == "R2b"]
        if any("graded_converged" in r for r in r2b):  # rule (a): the world graded's own fields
            sub = "world graded did not converge" if any(r.get("graded_converged") is False for r in r2b) else None
        else:
            sub = "best world did not converge" if any(r.get("best_converged") is False for r in r2b) else None
        out.update(category="tolerance", subtype=sub)
        return out
    else:
        out.update(category="other", subtype="no rule matched")
        return out
    wit, bnd = witness(d, W, G, gold)
    out["witness"], out["gap"], out["gap_kind"] = wit, gap, gap_kind
    if bnd:
        out["category"] = "boundary tie" if gap is not None and gap <= MARGIN_LN3 else "other"
        if out["category"] == "other":
            out["subtype"] = "near-minimum win (gap above the margin)"
    else:
        out["category"] = "interior witness"
    if len(gold) == 2 and names(W.get("cls")) < gold and not (d.get("pair_rule") or {}).get("fit_pairs"):
        out["subtype"] = "parsimony collapse (a single passed the fit check; pairs never fitted)"
    if "R2b" in rules:
        out["subtype"] = (out["subtype"] + "; " if out["subtype"] else "") + "also R2b"
    if "R2m" in rules:
        out["subtype"] = (out["subtype"] + "; " if out["subtype"] else "") + "also R2m"
    return out


def _norm(p):
    return os.path.normcase(os.path.normpath(str(p).replace("\\", "/")))


def read_regrade(path):
    """{normalised decision_json path: line} of an avmin_regrade.py regrade.jsonl."""
    out = {}
    with open(path, encoding="utf-8") as fh:
        for x in fh:
            if x.strip():
                ln = json.loads(x)
                out[_norm(ln["decision_json"])] = ln
    return out


def apply_regrade(d, line):
    """C11: the record with the regrade line's flags beside it ('regraded_flags'), and with the regrade's decision
    and reasons when they differ from the record's ('regraded_from'). A not-regradable line (R0, R4, ERROR,
    OUT_OF_SCOPE) leaves the record as it is."""
    if line is None:
        return d
    if line.get("reproduces") is None and line.get("regraded") is None:  # avmin_regrade.regrade_line: no readings
        rec = line.get("record") or {}
        if rec.get("decision") in NOT_REGRADABLE or any(r in (rec.get("reasons") or []) for r in ("R0", "R4")):
            return d
        raise ValueError(f"{line.get('id')}: a not-regradable line for a record that is not R0, R4, ERROR or "
                         "OUT_OF_SCOPE; it is not used")
    if line.get("reproduces") is not True:
        raise ValueError(f"{line.get('id')}: the regrade line does not reproduce its record; it is not used (the "
                         "draw is decided again)")
    rg = line.get("regraded") or {}
    d2 = copy.deepcopy(d)
    d2["regraded_flags"] = list(rg.get("flags") or [])
    if rg.get("decision") == d.get("decision") and [r.get("rule") for r in rg.get("reasons") or []] == [
            r.get("rule") for r in d.get("reasons") or []]:
        return d2
    d2["decision"], d2["reasons"] = rg.get("decision"), rg.get("reasons") or []
    d2["regraded_from"] = dict(decision=d.get("decision"), reasons=[r["rule"] for r in d.get("reasons") or []],
                               t_fit=line.get("t_fit"))
    return d2


def classify_file(path, regrade=None):
    with open(path, encoding="utf-8") as fh:
        d = json.load(fh)
    line = (regrade or {}).get(_norm(path))
    d = apply_regrade(d, line)
    out = dict(file=str(path).replace("\\", "/"), **classify(d))
    if d.get("regraded_from"):
        out["regraded_from"] = d["regraded_from"]
    return out


# ------------------------------------------------------------------------------------------------------- selftest


def _P(best, classes, competitor=None, dchi2=None):
    return dict(best=best, classes=classes, competitor=competitor, dchi2=dchi2, dchi2_kind="exact",
                R1={"1.5": False}, grade=dict(correct=False), R3={"ln3": False})


def _w(wid, cls, mags=None, dchi2=0.0):
    return dict(id=wid, cls=cls, mags=mags or {}, dchi2=dchi2)


def _h3b(decision, reasons, P, gold, margin=None, band=None, censored=False, expected=None, **kw):
    d = dict(decision=decision, reasons=reasons, gold=gold, censored=censored,
             primary=dict(setting="documented", reading="documented/ticket", rules="h3b"),
             readings={"documented/ticket": P}, margin=margin or dict(verdict="clear", dchi2=None, kind="none",
                                                                       competitor=None, reason="nearest"),
             band_check=band or dict(status="not run"), expected_dchi2=dict(entries=expected or []),
             pair_rule=dict(fit_pairs=False), fit_check=dict(chi2_nu=1.0, T_fit=1.5, per_tag={"PT-101": 1.0}))
    d.update(kw)
    return d


def _cases():
    """Fake records, each with the label the predictions file's text gives it."""
    trim = dict(label="identified", faults=["wrong_impeller_or_trim"])
    nofault = dict(label="no_fault", faults=[])
    pair = dict(label="identified", faults=["leak", "worn_pump"])
    r2m = dict(rule="R2m", detail="trim W 0.25", borderline=False,
               intervals={"wrong_impeller_or_trim": dict(W=0.25, kind="bounded")})
    r2m_b = dict(rule="R2m", detail="trim W 0.203", borderline=True, best_converged=False,
                 intervals={"wrong_impeller_or_trim": dict(W=0.203, kind="undecided")})
    r2b = dict(rule="R2b", detail="worn_pump: fitted 13.9 vs gold 16.4 +- 1", best_converged=False)
    r2b_c = dict(rule="R2b", detail="leak off tol", best_converged=True)
    r3 = dict(rule="R3", detail="within power 0.10")
    r2a = dict(rule="R2a", detail="best answer no_fault []")
    best_trim = _w("wrong_impeller_or_trim@P1", ["wrong_impeller_or_trim"], {"wrong_impeller_or_trim": 7.8})
    best_sub = _w("wrong_impeller_or_trim@P1", ["no_fault"], {"wrong_impeller_or_trim": 3.317})
    bnd = _w("wrong_impeller_or_trim@P1[present:wrong_impeller_or_trim]", ["wrong_impeller_or_trim"],
             {"wrong_impeller_or_trim": 4.0}, 3.319)
    m_r3 = dict(verdict="R3", dchi2=6.1e-5, kind="expected", reason="nearest",
                competitor=dict(id=bnd["id"], cls=bnd["cls"], kind="converged"))
    exp_bnd = [dict(cls=bnd["cls"], id=bnd["id"], dchi2=6.1e-5, kind="converged")]
    leak = _w("leak@P1", ["leak"], {"leak": 6.0}, 0.05)
    m_r3_int = dict(verdict="R3", dchi2=0.05, kind="expected", reason="nearest",
                    competitor=dict(id=leak["id"], cls=leak["cls"], kind="converged"))
    tv = _w("throttled_valve+wrong_impeller_or_trim@P1", ["throttled_valve", "wrong_impeller_or_trim"],
            {"throttled_valve": 51.2, "wrong_impeller_or_trim": 10.2}, 4.24)
    best_pt = _w("pipe_scaling+wrong_impeller_or_trim@P1", ["pipe_scaling", "wrong_impeller_or_trim"],
                 {"pipe_scaling": 31.6, "wrong_impeller_or_trim": 10.3})
    m_md = dict(verdict="margin-dependent", dchi2=0.511, kind="expected", reason="nearest",
                competitor=dict(id=tv["id"], cls=tv["cls"], kind="upper bound"),
                target=dict(id=best_pt["id"], converged=False, stop="budget"))
    m_md_ub = dict(m_md, reason="upper bound", dchi2=3.0)
    pt_gold = dict(label="identified", faults=["pipe_scaling", "wrong_impeller_or_trim"])
    bd_no = dict(status="done", fits_status="done", survives=False, tight_outcome="ACCEPT", incomplete=[])
    bd_inc = dict(status="incomplete", fits_status="done", survives=None, incomplete=[
        "the tight best world wrong_impeller_or_trim@P1 has chi2_nu 1.743 > T_fit 1.5, while the documented best "
        "world's is 1.010: a failed band refit"])
    bd_stop = dict(status="incomplete", fits_status="incomplete", survives=None,
                   why="CPU budget exceeded in the band check")
    nf_P = _P(_w("none", ["no_fault"]), [_w("none", ["no_fault"])])
    C = {}
    C["accept censored"] = (_h3b("ACCEPT", [], nf_P, nofault, censored=True), ("accept", "censored"))
    C["accept uncensored"] = (_h3b("ACCEPT", [], nf_P, nofault), ("accept", "uncensored"))
    C["R2m alone"] = (_h3b("REJECT", [r2m], _P(best_trim, [best_trim]), trim), ("not determinable", None))
    C["R2m borderline undecided with R2b"] = (
        _h3b("REJECT", [r2m_b, r2b], _P(best_trim, [best_trim]), trim),
        ("not determinable", "borderline; undecided; also R2b; best world did not converge"))
    C["R2b, best not converged"] = (_h3b("REJECT", [r2b], _P(best_trim, [best_trim]), trim),
                                    ("tolerance", "best world did not converge"))
    C["R2b, converged"] = (_h3b("REJECT", [r2b_c], _P(best_trim, [best_trim]), trim), ("tolerance", None))
    # k13064's pattern: R2a and R3, the best a sub-threshold trim, the gold's class a boundary refit at 4.0 % (C3, C4)
    C["R2a+R3 at the trim minimum (k13064)"] = (
        _h3b("REJECT", [r2a, r3], _P(best_sub, [best_sub, bnd]), trim, margin=m_r3, expected=exp_bnd),
        ("boundary tie", None))
    C["R3, interior competitor, with R2m"] = (
        _h3b("REJECT", [r2m, r3], _P(best_trim, [best_trim, leak]), trim, margin=m_r3_int),
        ("interior witness", "also R2m"))
    C["MD, upper-bound competitor, target unconverged (k13083)"] = (
        _h3b("MARGIN_DEPENDENT", [], _P(best_pt, [best_pt, tv]), pt_gold, margin=m_md),
        ("margin-dependent", "between power 0.10 and ln 3; target did not converge; interior competitor"))
    C["MD on an upper bound"] = (
        _h3b("MARGIN_DEPENDENT", [], _P(best_pt, [best_pt, tv]), pt_gold, margin=m_md_ub),
        ("margin-dependent", "upper bound; target did not converge; interior competitor"))
    C["BD, there ACCEPT (R2m at the EN band)"] = (
        _h3b("BAND_DEPENDENT", [r2m_b], _P(best_trim, [best_trim]), trim, band=bd_no),
        ("band-dependent", "does not survive: there ACCEPT"))
    C["BD, failed band refit (k13104 at 703108f)"] = (
        _h3b("BAND_DEPENDENT", [r2m_b], _P(best_trim, [best_trim]), trim, band=bd_inc),
        ("band-dependent", "incomplete: failed band refit (tight best above the T_fit applied)"))
    C["BD, fits stopped by the budget"] = (
        _h3b("BAND_DEPENDENT", [r2b], _P(best_trim, [best_trim]), trim, band=bd_stop),
        ("band-dependent", "fits stopped: CPU budget"))
    C["R1"] = (_h3b("REJECT", [dict(rule="R1", detail="chi2_nu 1.31 > 1.25")], _P(best_trim, [best_trim]), trim,
                    fit_check=dict(chi2_nu=1.31, T_fit=1.25, per_tag={"FC-001": 2.4, "PT-101": 1.0})),
               ("fit-check failure", "largest per-tag chi2/n: FC-001 2.400"))
    C["R4"] = (_h3b("REJECT", [dict(rule="R4", detail="budget")], _P(best_trim, [best_trim]), trim), ("budget", None))
    C["R0 drive"] = (_h3b("REJECT", [dict(rule="R0", detail="a train Hz command (drive)")], nf_P, nofault),
                     ("other", "R0: drive train"))
    C["ERROR"] = (_h3b("ERROR", [], nf_P, nofault), ("other", "error"))
    C["NEEDS_RERUN"] = (_h3b("NEEDS_RERUN", [r2b], _P(best_trim, [best_trim]), trim),
                        ("needs rerun", "the regrade needs a band check the record does not hold"))
    C["parsimony collapse on a gold pair"] = (
        _h3b("REJECT", [dict(rule="R2a", detail="best answer leak")],
             _P(_w("leak@P1", ["leak"], {"leak": 6.0}), [_w("leak@P1", ["leak"], {"leak": 6.0}),
                                                         _w("leak+worn_pump@P1", ["leak", "worn_pump"], {}, 9.0)]),
             pair), ("interior witness", "parsimony collapse (a single passed the fit check; pairs never fitted)"))
    return C


def _line_like(rec, applied, regraded=None, reproduces=True):
    """A regrade line with the keys research/avmin_regrade.py regrade_line writes (at a50ba13). ``regraded`` None:
    not regradable (no readings: R0, R4, ERROR, OUT_OF_SCOPE); else (decision, reasons[, flags])."""
    t_rec = (rec.get("fit_check") or {}).get("T_fit") or 1.5
    line = dict(id="cal/k1", k=1, run="cal", decision_json="cal__k1/decision.json",
                agentview_hash=rec.get("agentview_hash"), version=rec.get("version"),
                record=dict(decision=rec.get("decision"), reasons=[r.get("rule") for r in rec.get("reasons") or []],
                            tol_source=None, tol={}, T_fit=t_rec),
                t_fit=dict(record=t_rec, applied=applied))
    if regraded is None:
        line.update(reproduces=None, regraded=None, changed=False, change="not regradable: no readings")
        return line
    line.update(reproduces=reproduces, tol=dict(per_fault={}),
                regraded=dict(decision=regraded[0], reasons=regraded[1],
                              flags=list(regraded[2]) if len(regraded) > 2 else [], readings={},
                              unlogged_input_reading=None, needs_rerun=regraded[0] == "NEEDS_RERUN", R1=None),
                changed=False, change="no change", misses={})
    return line


def _build5(reasons, P, gold):
    """A build-5 shaped record (wide primary, no 'primary' or 'margin'): the frozen file reads it."""
    return dict(decision="REJECT" if reasons else "ACCEPT", reasons=reasons, gold=gold,
                readings={"wide/ticket": P, "narrow/ticket": dict(R1={"1.5": False}, grade=dict(correct=True),
                                                                   R3={"ln3": False})},
                pair_rule=dict(fit_pairs=False))


def _frozen_cases():
    trim = dict(label="identified", faults=["wrong_impeller_or_trim"])
    nofault = dict(label="no_fault", faults=[])
    b = _w("wrong_impeller_or_trim@P1", ["wrong_impeller_or_trim"], {"wrong_impeller_or_trim": 4.05})
    tw = _w("none[twin-sub:wrong_impeller_or_trim]", ["no_fault"], {}, 0.033)
    leak = _w("leak@P1", ["leak"], {"leak": 6.0}, 1.0)
    return {
        "accept": _build5([], _P(b, [b]), trim),
        "R2b": _build5([dict(rule="R2b", detail="x")], _P(b, [b]), trim),
        "R3 twin tie": _build5([dict(rule="R3", detail="x")], _P(b, [b, tw], competitor=tw, dchi2=0.033), trim),
        "R3 interior": _build5([dict(rule="R3", detail="x")], _P(b, [b, leak], competitor=leak, dchi2=1.0), trim),
        "R2a near min": _build5([dict(rule="R2a", detail="x")], _P(b, [b, _w("none", ["no_fault"], {}, 0.5)]),
                                nofault),
        "R1": _build5([dict(rule="R1", detail="x")], _P(b, [b]), trim),
        "R4": _build5([dict(rule="R4", detail="x")], _P(b, [b]), trim),
    }


def _load_frozen(path):
    """The frozen file as a module, compiled in memory: nothing is written beside it (no __pycache__)."""
    import types

    with open(path, encoding="utf-8") as fh:
        src = fh.read()
    mod = types.ModuleType("classify_rejects_frozen")
    mod.__file__ = path
    exec(compile(src, path, "exec"), mod.__dict__)  # noqa: S102 - the frozen transcription, read only
    return mod


def selftest(frozen_path=FROZEN_DEFAULT):
    bad = 0
    for name, (d, want) in _cases().items():
        got = classify(copy.deepcopy(d))
        ok = (got["category"], got["subtype"]) == want
        bad += not ok
        print("ok " if ok else "BAD", name, (got["category"], got["subtype"]), "" if ok else f"want {want}")
    # the BAND_DEPENDENT record carries the EN-band rejection's own label (C8)
    bd = classify(copy.deepcopy(_cases()["BD, there ACCEPT (R2m at the EN band)"][0]))
    ok = bd["en_band"] == dict(category="not determinable",
                               subtype="borderline; undecided; best world did not converge")
    bad += not ok
    print("ok " if ok else "BAD", "BD en_band", bd["en_band"])
    # the k13064 gap is the expected one (C3), not the observed 3.319
    t = classify(copy.deepcopy(_cases()["R2a+R3 at the trim minimum (k13064)"][0]))
    ok = t["gap_kind"] == "expected" and t["gap"] == 6.1e-5 and t["witness"]["twin"] is True
    bad += not ok
    print("ok " if ok else "BAD", "k13064 gap", t["gap"], t["gap_kind"])
    # C11: a regrade line at a lower T_fit turns an ACCEPT into R1; a line that does not reproduce is refused
    acc = _cases()["accept uncensored"][0]
    line = _line_like(acc, 1.25, ("REJECT", [dict(rule="R1", detail="chi2_nu 1.3 > 1.25")]))
    got = classify(apply_regrade(copy.deepcopy(acc), line))
    ok = got["category"] == "fit-check failure" and apply_regrade(acc, None) is acc
    try:
        apply_regrade(copy.deepcopy(acc), dict(line, reproduces=False))
        ok = False
    except ValueError:
        pass
    same = _line_like(acc, 1.25, ("ACCEPT", []))
    d_same = apply_regrade(acc, same)
    ok = ok and "regraded_from" not in d_same and d_same["regraded_flags"] == [] and classify(d_same) == classify(acc)
    bad += not ok
    print("ok " if ok else "BAD", "regrade lines (C11)")
    # C11: not-regradable lines (avmin_regrade.regrade_line's shape: reproduces and regraded null) on R4 and ERROR
    # records are classified from the record; on an ACCEPT record such a line is refused
    r4 = _cases()["R4"][0]
    er = _cases()["ERROR"][0]
    ok = (classify(apply_regrade(copy.deepcopy(r4), _line_like(r4, 1.25)))["category"] == "budget"
          and (lambda c: (c["category"], c["subtype"]))(classify(apply_regrade(copy.deepcopy(er), _line_like(
              er, 1.25)))) == ("other", "error"))
    try:
        apply_regrade(copy.deepcopy(acc), _line_like(acc, 1.25))
        ok = False
    except ValueError:
        pass
    bad += not ok
    print("ok " if ok else "BAD", "not-regradable lines (C11)")
    # C9 with C11: an ACCEPT made by a higher T_fit reads the record's censor mark
    r1 = _h3b("REJECT", [dict(rule="R1", detail="chi2_nu 1.7 > 1.5")], _P(_w("none", ["no_fault"]),
                                                                          [_w("none", ["no_fault"])]),
              dict(label="no_fault", faults=[]), censored=False,
              censor=dict(censors=True, binding=[dict(world="none", g_rows=["asbuilt.monotone"])]))
    got = classify(apply_regrade(copy.deepcopy(r1), _line_like(r1, 2.0, ("ACCEPT", []))))
    ok = (got["category"], got["subtype"]) == ("accept", "censored")
    bad += not ok
    print("ok " if ok else "BAD", "an ACCEPT made by a higher T_fit reads the censor mark (C9, C11)", got["subtype"])
    # C8 with C11: a surviving REJECT that a lower T_fit makes BAND_DEPENDENT (a failed band refit) gets the subtype
    # from the line's flags, and its EN-band label
    r2b = dict(rule="R2b", detail="worn_pump: fitted 13.9 vs gold 16.4 +- 1", best_converged=False)
    bw = _w("worn_pump@P1", ["worn_pump"], {"worn_pump": 13.9})
    surv = _h3b("REJECT", [r2b], _P(bw, [bw]), dict(label="identified", faults=["worn_pump"]),
                band=dict(status="done", fits_status="done", survives=True, primary_chi2_nu=1.10,
                          best=dict(id="worn_pump@P1", nu=1.40, converged=True), incomplete=[]))
    fl = [INC_FLAG + "the tight best world worn_pump@P1 has chi2_nu 1.400 > T_fit 1.25, while the documented best "
          "world's is 1.100: a failed band refit"]
    got = classify(apply_regrade(copy.deepcopy(surv), _line_like(surv, 1.25, ("BAND_DEPENDENT", [r2b], fl))))
    ok = (got["category"], got["subtype"]) == ("band-dependent",
                                               "incomplete: failed band refit (tight best above the T_fit applied)") \
        and got["en_band"] == dict(category="tolerance", subtype="best world did not converge")
    bad += not ok
    print("ok " if ok else "BAD", "a BAND_DEPENDENT made by a lower T_fit (C8, C11)", got["subtype"])
    # C6, rule (a): an R2b with the world graded's fields reads them
    r2b_a = dict(r2b, best_converged=True, graded_world_id="worn_pump@P1[profile]", graded_below=12.99,
                 graded_converged=False, graded_stop="budget")
    got = classify(_h3b("REJECT", [r2b_a], _P(bw, [bw]), dict(label="identified", faults=["worn_pump"])))
    ok = (got["category"], got["subtype"]) == ("tolerance", "world graded did not converge")
    bad += not ok
    print("ok " if ok else "BAD", "rule (a): an R2b graded at a lower world reads its fields (C6)", got["subtype"])
    # build-5 shaped records get the frozen file's labels (every branch but R2m is unchanged)
    if frozen_path and os.path.isfile(frozen_path):
        fz = _load_frozen(frozen_path)
        for name, d in _frozen_cases().items():
            a, b = fz.classify(copy.deepcopy(d)), classify(copy.deepcopy(d))
            ok = (a["category"], a["subtype"]) == (b["category"], b["subtype"])
            bad += not ok
            print("ok " if ok else "BAD", "frozen agrees:", name, (a["category"], a["subtype"]),
                  "" if ok else f"new {(b['category'], b['subtype'])}")
    else:
        print("skip: the frozen file is not at", frozen_path)
    print(f"selftest: {'ok' if not bad else f'{bad} failures'}")
    return bad


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("paths", nargs="*", help="decision.json files")
    ap.add_argument("--regrade", default=None, help="an avmin_regrade.py regrade.jsonl (C11)")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--frozen", default=FROZEN_DEFAULT, help="the frozen classify_rejects.py, for the selftest")
    a = ap.parse_args(argv)
    if a.selftest:
        return 1 if selftest(a.frozen) else 0
    rg = read_regrade(a.regrade) if a.regrade else None
    refused = 0
    for p in a.paths:
        try:
            print(json.dumps(classify_file(p, rg), default=str))
        except ValueError as e:  # C11: a line that does not reproduce, or a not-regradable line on another record
            refused += 1
            print(json.dumps(dict(file=str(p).replace("\\", "/"), refused=str(e))))
    return 1 if refused else 0


if __name__ == "__main__":
    sys.exit(main())
