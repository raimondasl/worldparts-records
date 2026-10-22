"""The H3b precondition, read by plant type (PREDICTIONS-AVMIN-H3B-CALIBRATION.md, section 4; work plan A11, owner
decision OD11 (c)). Standard library only. It reads files and prints; it runs no fit and writes nothing (its selftest
writes a temporary folder made by tempfile.mkdtemp, removed afterwards).

Inputs, all read only:
* the calibration run folder (D:/worldparts-data/avmin/runs/<name>): walk.json (the walk the rules fix: start 13500,
  N 30, complete), results.jsonl (each counted draw's plant fields and harness row) and <id>/decision.json;
* the regrade of those records at the calibrated T_fit (research/avmin_regrade.py --t-fit <T_fit>: regrade.jsonl).
  Each draw's outcome is its regraded decision (OD8b). Every line must apply that T_fit. A line that reproduces its
  record gives the outcome. A line that is not regradable (reproduces and regraded both null) is accepted only for a
  record that is R0, R4, ERROR or OUT_OF_SCOPE, and the record's own decision is the outcome. A line that does not
  reproduce its record is a tool defect: the draw is treated as NEEDS_RERUN;
* the diagnostics' outputs (diagnostics.jsonl, the format of the predictions file, section 4.5): one line per
  (draw, diagnostic, attempt);
* the draws decided again at the T_fit (--rerun-outcomes, section 4.5): one JSON line per draw, {id, decision_json,
  t_fit, version, agentview_hash, commit}, for every NEEDS_RERUN draw and no other. The redecided record replaces the
  old one, for the outcome, the diagnostics that apply and the signatures.

The frozen rule (the predictions file, section 4, is authoritative; this is its transcription):
1. The outcomes read are every counted draw's REJECT, BAND_DEPENDENT and MARGIN_DEPENDENT (OD11 (c)). ACCEPT is not
   read. An R0, R4, ERROR, OUT_OF_SCOPE or NO_RECORD on a counted draw is a new-defect outcome: it fails its plant
   type by its own record.
2. Which diagnostics apply to an outcome follows from its record alone (applicable()), before any diagnostic runs:
   continued_fit, certified_reference, pairs_all. continued_fit applies when a world the outcome rests on has a kept
   fit that did not converge: known issue 2 at the build of owner decisions (a) and (B), AVMIN.md section 17k
   ('Continued fits', 'For the precondition', at 8359d83: keyed on each entry's 'converged'), read from the
   record's continued_fits, best, band_check and margin, with worlds matched by their hydraulic fit
   (revision of 2026-10-17 evening, and its review; the formats read and printed are unchanged, and so is every
   'why' text of a case the first version read). The worlds an outcome rests on, by role, are continued_fit_worlds():
   this reader is their definition, and avmin_diagnostics.resting_on transcribes them (its test checks the two agree).
   Owner decision of 2026-10-17 (about 22:30 EDT), 1 ("hybrid"): an R2b graded at a profile point below the best world
   whose fit did not converge (readings[<primary>].graded_world, below > 0) is certified_reference's, on that point's
   magnitude (certified_reference_targets()), and no longer continued_fit's. The owner's session's reading of
   decision 1, 2026-10-18 (R1, for the owner's dated confirmation): EVERY graded profile point an outcome rests on that
   did not converge is certified_reference's, not continued_fit's (graded_points()): an R2b's graded_world below the
   best world; a MARGIN_DEPENDENT's R2 graded point (graded_world below the best world); the band check's graded band
   world when it is a profile point at the band (not the tight best), at the second-answer band setting; and an R2b
   read from its reason's graded_* fields alone. continued_fit_worlds names none of them.
3. An outcome traces to a known defect when an applicable diagnostic that finished gives another decision (at the
   same gold and T_fit). A changed reason with the same decision does not trace; it is reported.
4. An applicable diagnostic that did not finish on its first attempt is run once more with its cap doubled; if that
   does not finish either, the outcome is not cleared.
5. Per plant type: FAIL (excluded) when any of its outcomes traces or is a new-defect outcome; otherwise NOT READ when
   an applicable diagnostic has no final line yet (the verdict waits; with --final, the final check of Sat Oct 24,
   12:00Z, it is NOT CLEARED); otherwise NOT CLEARED (excluded) when an outcome is not cleared; otherwise PASS (kept).
   A type with no counted draw is NOT TESTED (kept).
Plant types (SCOPE-H3A plant fields only): station, every pump on a drive; station, mixed; station, every pump DOL;
DOL train, fixed; DOL train, valve_flow. The template (k mod 8) and, on stations, whether P1 is on a drive are
reported within each type and decide nothing. Known-issue signatures (issues 1-6 of the work plan, A11) are reported
beside each outcome and decide nothing.

    python -I precondition_read.py --cal <run folder> --regrade <regrade.jsonl> --t-fit <T_fit>
        --diagnostics <diagnostics.jsonl> [--rerun-outcomes <jsonl>] [--final] [--expect-start 13500]
        [--expect-n 30] [--expect-commit <the runner's commit>] [--expect-agentview-hash <hash>]
        [--expect-version <agentview's version, 0.1.0>] [--json]

The frozen commit (found by the review of 2026-10-17, late evening; built with the diagnostics' runner at 229a6b0 and
69bab8b): --expect-commit is checked against each diagnostics line's 'commit' (the commit avmin_diagnostics.py ran
at), and with it each line's agentview_hash must be its record's (the draw's decision.json, or its rerun record).
--expect-version is agentview's __version__ ('0.1.0'), which decision.json and the lines carry as 'version': it names
no commit. --expect-agentview-hash is checked on every record and line. Every line of a diagnostic is checked, not
only the final one (check_attempts: T_fit, version, hash, commit; an attempt 2 only after an attempt 1 that did not
finish), and each line must rest on the record read (check_base: its 'base' outcome is this reading's and its 'base'
record the draw's decision.json or rerun record; with --expect-commit a line without 'base' is refused). The rerun
file's lines carry 'commit' too (the owner's session, 2026-10-18, R4): the commit the redecided draw's decide ran at,
a git commit name (hex, at least 7 characters) on every line, and with --expect-commit that commit (load_rerun), as
the diagnostics lines; they are also checked by 'version' and 'agentview_hash'.
    python -I precondition_read.py --dev-runs "<glob of run folders>" ... (a development reading, such as the
        fresh-block rerun of the regression check: no walk, never a precondition verdict)
    python -I precondition_read.py --selftest

Exit code: 0 when every type has a verdict, 2 when a type is NOT READ, 1 on a refusal.
"""

from __future__ import annotations

import argparse
import glob
import json
import os
import re
import shutil
import sys
import tempfile

TYPES = ("station, every pump on a drive", "station, mixed", "station, every pump DOL", "DOL train, fixed",
         "DOL train, valve_flow")
READ = ("REJECT", "BAND_DEPENDENT", "MARGIN_DEPENDENT")
DIAGNOSTICS = ("continued_fit", "certified_reference", "pairs_all")
EXCLUDED = ("FAIL", "NOT CLEARED")
NEW_DEFECT_RULES = ("R0", "R4")
NEW_DEFECT_DECISIONS = ("ERROR", "NO_RECORD", "OUT_OF_SCOPE")
NOT_REGRADABLE_DECISIONS = ("ERROR", "OUT_OF_SCOPE")  # with R0 and R4: the records avmin_regrade.py cannot regrade
INC_FLAG = "band check incomplete: "  # decide.pipeline.documented_flags: why a band check is incomplete
T_FIT_DEFAULT = 1.5  # the search's T_FIT: R1's threshold of a record that names none


class Refused(Exception):
    pass


# ------------------------------------------------------------------------------------------------ plant types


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


def p1_on_drive(plant):
    """Stations only (reported, decides nothing): whether the first pump is on a drive (OD29's 'P1 on a drive')."""
    drive = list(plant.get("drive") or [])
    return bool(drive and drive[0]) if plant.get("archetype") == "station" else None


# ------------------------------------------------------------------------------------- applicable diagnostics


def _rules(reasons):
    return [r["rule"] if isinstance(r, dict) else r for r in reasons or []]


def _primary(d):
    return ((d.get("readings") or {}).get((d.get("primary") or {}).get("reading") or "documented/ticket")) or {}


def _num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def _uncertain_intervals(iv, names=None):
    """Magnitudes of an interval reading that are undecided or rest on a reference that is not certified."""
    out = []
    for n, e in ((iv or {}).get("magnitudes") or {}).items():
        if names is not None and n not in names:
            continue
        if (e or {}).get("kind") == "undecided" or (e or {}).get("ref_certified") is False:
            out.append(n)
    return out


def _r2m_names(reasons):
    out = set()
    for r in reasons or []:
        if isinstance(r, dict) and r.get("rule") == "R2m":
            for n in (r.get("intervals") or {}):
                out.add(n)
    return out


def screen_left_pairs(d):
    """The pair stage ran under the pair rule (no single passed the fit check), not under --pairs all, and its screen
    left at least one pair unfitted (decision.json 'screened' non-empty)."""
    pr = d.get("pair_rule") or {}
    return pr.get("fit_pairs") is True and d.get("pairs_option", "auto") != "all" and bool(d.get("screened"))


_UV_SUFFIX = re.compile(r"\+?uv_lamp_degraded\[(free|present|sub)\]$")


def _hyd(i):
    """A world's hydraulic fit id (fit.search.world_id without the UV fault; avmin_diagnostics.hyd_id's rule). The
    ids of decision.json's continued_fits and band refits are hydraulic fits'; those of best, the margin's target and
    the band check's best are candidate ids, which carry '+uv_lamp_degraded[...]' on a UV train ('uv_lamp_degraded[...]'
    alone when the hydraulic world is 'none'). None stays None."""
    if i is None:
        return None
    return _UV_SUFFIX.sub("", str(i)) or "none"


def _twin(w):
    """A threshold twin (fit.classes.threshold_twins: stop 'twin', an id with '[twin-'): one evaluation, no fit."""
    return (w or {}).get("stop") == "twin" or "[twin-" in str((w or {}).get("id") or "")


TIGHT = "tight"  # agentview.model.nuisance.TIGHT: the documented setting at the second-answer band

# The roles of the worlds continued_fit's outcome rests on (continued_fit_worlds). avmin_diagnostics.resting_on
# transcribes them, with these names, and reads how each world ended in the re-decide. Since the owner's session's
# reading of decision 1 (2026-10-18, R1) no graded profile point is among them: the roles 'the world R2b graded', 'the
# world R2 graded' and 'the band world graded' are graded_points' kinds, certified_reference's
R_CONTINUED = "a continued fit"  # a continued_fits entry whose kept fit did not converge (id: its hydraulic fit)
R_NOT_REACHED = "a world the continued fits did not reach"
R_SKIPPED = "the continued fits (skipped)"  # every budget-stopped full-pass world (id None: the record lists none)
R_BEST = "the best world"
R_TIGHT = "the band check's tight best"
R_BAND_REFIT = "a band refit"
R_BAND_FITS = "the band check's fits"  # id "band check"
R_BAND_COMP = "the band margin's competitor"
R_BAND_UNRES = "an unresolved expected delta chi2 at the band"
R_TARGET = "the margin's target"
R_COMP = "the margin's competitor"
R_TWIN = "the margin's competitor (a threshold twin)"
R_UNRES = "an unresolved expected delta chi2"
ROLES = (R_CONTINUED, R_NOT_REACHED, R_SKIPPED, R_BEST, R_TIGHT, R_BAND_REFIT, R_BAND_FITS, R_BAND_COMP,
         R_BAND_UNRES, R_TARGET, R_COMP, R_TWIN, R_UNRES)
# The kinds of the graded profile points an outcome rests on (graded_points): certified_reference's targets (owner
# decision 1 of 2026-10-17 for the first; the owner's session's reading of it, 2026-10-18, R1, for the others).
# avmin_diagnostics.graded_points transcribes them, with these names
G_R2B = "the world R2b graded"  # readings[<primary>].graded_world below the best world, under an R2b
G_R2B_REASON = "the world R2b graded (from its reason)"  # the R2b reason's graded_* fields, no graded_world showing it
G_R2 = "the world R2 graded"  # a MARGIN_DEPENDENT's: R2 passed at a profile point below the best world
G_BAND = "the band world graded"  # band_check.graded: a profile point at the band, not the tight best
GRADED_KINDS = (G_R2B, G_R2B_REASON, G_R2, G_BAND)
R1_READING = "the owner's session's reading of decision 1, 2026-10-18"


def continued_unconverged(d):
    """Owner decision (B) of 2026-10-17 (AVMIN.md section 17k, 'Continued fits', 'For the precondition', at 8359d83):
    the worlds of the decide's own continuation (decision.json 'continued_fits') whose kept fit did not converge, as
    [(role, world id, why)]: an entry with 'converged' false, whatever its 'ended' (stalled; the round's own stop, 'no
    decrease at a fresh Jacobian'; crossed; 'converged, not kept (above the lowest round)'; rounds; allowance; a world
    reached with 0 rounds included), a world in 'not_reached', and the whole stage when it was 'skipped' (every
    budget-stopped full-pass world of the draw, which the record does not list: id None). These are the best world and
    every class-best world within ln 10 + S of it, in both readings: the worlds the class table, the margin and R2 read.
    The entries' ids are hydraulic fits' (_hyd). A record made before (B) has no 'continued_fits': none."""
    cf = d.get("continued_fits") or {}
    out = []
    for w in cf.get("worlds") or []:
        if w.get("converged") is False:
            gap = _num(w.get("gap"))
            out.append((R_CONTINUED, w.get("id"),
                        f"the decide's continued fit of {w.get('id')} ended {w.get('ended')!r} after "
                        f"{len(w.get('rounds') or [])} round(s)" + (f" (gap {gap:+.2f})" if gap is not None else "")
                        + ", not converged"))
    for i in cf.get("not_reached") or []:
        out.append((R_NOT_REACHED, i, f"the decide's continued fits did not reach {i} (the allowance ran out)"))
    if cf.get("skipped"):
        out.append((R_SKIPPED, None, f"the decide's continued fits were skipped ({cf.get('skipped')})"))
    return out


def _graded_low(d):
    """The primary reading's graded_world (rule (a)) when it lies below the best world, else None."""
    gw = _primary(d).get("graded_world") or {}
    return gw if gw.get("id") is not None and (_num(gw.get("below")) or 0.0) > 0.0 else None


def profile_point(point_id):
    """(world, magnitude, index) of a profile point's id, as decide.band.lowest_world_found gives it
    ('<world>:<magnitude>:<index>'); (None, None, None) when the id does not name one."""
    try:
        own, name, i = str(point_id).rsplit(":", 2)
        return (own, name, int(i)) if own and name else (None, None, None)
    except ValueError:
        return None, None, None


def graded_points(d, decision, reasons):
    """The graded profile points one read outcome rests on that did not converge, from its record alone: a list of
    dict(kind, id, world, setting, magnitude, index, chi2, at, stop, why), in this order:
    * G_R2B (owner decision 1 of 2026-10-17): a REJECT or BAND_DEPENDENT with R2b whose primary reading graded a world
      below the best world that did not converge (graded_world: rule (a)), at the primary setting;
    * G_R2B_REASON (the owner's session's reading of decision 1, 2026-10-18, R1): the same R2b read from its reason's
      graded_* fields alone (graded_converged false, graded_below > 0), when graded_world does not show such a world;
    * G_R2 (R1): a MARGIN_DEPENDENT whose primary reading's R2 passed at such a world (graded_world below the best
      world, not converged), at the primary setting;
    * G_BAND (R1): a REJECT or BAND_DEPENDENT whose band check (done or incomplete) graded a band world that is not
      its tight best (a profile point at the band, below the tight best: decide.band.lowest_band_world) and did not
      converge, at the second-answer band setting (TIGHT).
    world, magnitude and index are the point id's ('<world>:<magnitude>:<index>', profile_point); world falls back to
    the graded record's 'of' (for G_R2B_REASON the best world's id), and magnitude is None when the id names no profile
    point (avmin_diagnostics then cannot run it: failed). chi2 is the graded record's (None from a reason's fields).
    Each is certified_reference's target (certified_reference_targets: a free reference fit from the point to
    convergence, then the frozen profile search from it and decide's rules), never continued_fit's.
    avmin_diagnostics.graded_points is its transcription."""
    rules = _rules(reasons)
    best = d.get("best") or {}
    bc = d.get("band_check") or {}
    setting = (d.get("primary") or {}).get("setting") or "documented"
    rej = decision in ("REJECT", "BAND_DEPENDENT")
    out = []

    def add(kind, pid, of, sett, chi2, at, stop, why):
        own, name, i = profile_point(pid)
        out.append(dict(kind=kind, id=pid, world=own if own is not None else of, setting=sett, magnitude=name,
                        index=i, chi2=_num(chi2), at=at, stop=stop, why=why))

    gw = _graded_low(d)
    low = gw is not None and gw.get("converged") is False
    if rej and "R2b" in rules:
        if low:
            add(G_R2B, gw.get("id"), gw.get("of"), setting, gw.get("chi2"), gw.get("at"), gw.get("stop"),
                f"the world R2b graded, {gw.get('id')} ({gw.get('at')}), a profile point below the best world, did not "
                f"converge (stop {gw.get('stop')!r}): a reference fit from it (owner decision 1 of 2026-10-17)")
        else:
            r = next((r for r in reasons if isinstance(r, dict) and r.get("rule") == "R2b"
                      and r.get("graded_converged") is False and (_num(r.get("graded_below")) or 0.0) > 0.0), None)
            if r is not None:
                add(G_R2B_REASON, r.get("graded_world_id"), best.get("id"), setting, None, None, r.get("graded_stop"),
                    f"the world R2b graded (below the best world) did not converge: a reference fit from it "
                    f"({R1_READING})")
    if decision == "MARGIN_DEPENDENT" and low:
        add(G_R2, gw.get("id"), gw.get("of"), setting, gw.get("chi2"), gw.get("at"), gw.get("stop"),
            f"the world R2 graded, {gw.get('id')} ({gw.get('at')}), a profile point below the best world, did not "
            f"converge (stop {gw.get('stop')!r}; R2 passed there): a reference fit from it ({R1_READING})")
    if rej and bc.get("status") in ("done", "incomplete"):
        tb = bc.get("best") or {}
        g = bc.get("graded") or {}
        if g.get("id") is not None and g.get("converged") is False and g.get("id") != tb.get("id"):
            add(G_BAND, g.get("id"), g.get("of"), TIGHT, g.get("chi2"), g.get("at"), g.get("stop"),
                f"the band world graded, {g.get('id')}, did not converge: a reference fit from it at the second-answer "
                f"band ({R1_READING})")
    return out


def continued_fit_worlds(d, decision, reasons):
    """continued_fit's basis on one read outcome (the predictions file, section 4.3, 'Applies when', and its list A),
    from its record alone: (whys, worlds). ``whys``: the texts applicable() joins (every 'why' text of a case the first
    version read is the first version's, character for character, except the R2b read from its reason's fields, which
    is certified_reference's since 2026-10-18). ``worlds``: [(role, id)], one per world the outcome rests on (the roles
    above; worlds matched by their hydraulic fit where a world is named once; an unresolved entry that is the
    upper-bound competitor itself is the competitor); avmin_diagnostics.resting_on is its transcription.
    Owner decision of 2026-10-17 (about 22:30 EDT), 1, and the owner's session's reading of it (2026-10-18, R1): no
    graded profile point is here (an R2b's, a MARGIN_DEPENDENT's R2, the band world graded, an R2b read from its
    reason's fields): each is certified_reference's (graded_points). A best world, a margin's target or a tight best
    beside such a point that did not converge is still here."""
    best = d.get("best") or {}
    bc = d.get("band_check") or {}
    m = d.get("margin") or {}
    whys, worlds = [], []

    def add(why, role=None, wid=None):
        if why:
            whys.append(why)
        if role is not None and (role, wid) not in worlds:
            worlds.append((role, wid))

    def margin_open(mm, comp_text, unres_text, r_comp, r_unres, r_twin=None):
        """A margin record's open entries: its competitor when that is an upper bound (or, with ``r_twin``, a threshold
        twin), and the entries of its expected delta chi2 table that are upper bounds at or below ln 10
        ('unresolved'; the upper-bound competitor itself is named once, as the competitor)."""
        comp = mm.get("competitor") or {}
        ub = comp.get("kind") == "upper bound"
        if ub:
            add(f"{comp_text} {comp.get('id')} is an upper bound", r_comp, comp.get("id"))
        elif r_twin is not None and _twin(comp):
            add(f"{comp_text} {comp.get('id')} is a threshold twin", r_twin, comp.get("id"))
        if mm.get("unresolved"):
            add(f"{unres_text} {list(mm['unresolved'])} is an upper bound at or below ln 10")
            for u in mm["unresolved"]:
                if not (ub and u == comp.get("id")):
                    add("", r_unres, u)

    rej = decision in ("REJECT", "BAND_DEPENDENT")
    cont = continued_unconverged(d) if decision in READ else []
    named = {_hyd(i) for _, i, _ in cont if i is not None}
    for role, i, w in cont:
        add(w, role, i)
    if rej and best.get("converged") is False and _hyd(best.get("id")) not in named:
        # a best world the decide did not continue: it stopped on 'no decrease at a fresh Jacobian', it is a threshold
        # twin, the continued fits were skipped (their role names no world), or the record was made before (B)
        add(f"the best world {best.get('id')} stopped on {best.get('stop')}", R_BEST, best.get("id"))
    # rule (a): the world the primary reading's R2 graded, below the best world and not converged, and the band world
    # graded at a profile point: certified_reference's (graded_points; owner decision 1 of 2026-10-17 and the owner's
    # session's reading of it, 2026-10-18, R1), not here
    if rej and bc.get("status") in ("done", "incomplete"):
        tb = bc.get("best") or {}
        if tb and tb.get("converged") is False:
            add(f"the band check's tight best {tb.get('id')} stopped on {tb.get('stop')}", R_TIGHT, tb.get("id"))
        for rf in bc.get("refits") or []:
            if isinstance(rf, dict) and rf.get("converged") is False and _hyd(rf.get("id")) != _hyd(tb.get("id")):
                add(f"the band refit of {rf.get('id')} stopped on {rf.get('stop')}", R_BAND_REFIT, rf.get("id"))
        if bc.get("fits_status") == "incomplete" or (bc.get("status") == "incomplete" and "fits_status" not in bc):
            add(f"the band check's fits stopped ({bc.get('why')})", R_BAND_FITS, "band check")
        margin_open(bc.get("margin") or {}, "the band check's margin: competitor",
                    "the band check's margin: expected delta chi2 of", R_BAND_COMP, R_BAND_UNRES)
    if decision == "MARGIN_DEPENDENT":
        tg = m.get("target") or {"converged": best.get("converged"), "id": best.get("id")}
        if tg.get("converged") is False and _hyd(tg.get("id")) not in named:
            add(f"the margin's target {tg.get('id')} did not converge", R_TARGET, tg.get("id"))
        margin_open(m, "the margin's competitor", "the expected delta chi2 of", R_COMP, R_UNRES, R_TWIN)
    return whys, worlds


def certified_reference_targets(d, decision, reasons):
    """certified_reference's basis on one read outcome (section 4.3), from its record alone: (whys, targets), targets
    [(world id, setting, magnitude)]: an R2m at the EN 50160 band on an interval that is undecided or whose reference is
    not certified, and the same at the second-answer band; and the magnitude of every graded profile point the outcome
    rests on that did not converge (graded_points: an R2b's, owner decision of 2026-10-17, about 22:30 EDT, 1; a
    MARGIN_DEPENDENT's R2, the band world graded at the second-answer band setting, and an R2b read from its reason's
    fields, the owner's session's reading of decision 1, 2026-10-18, R1), where a free reference fit from that point
    goes on to convergence, then the frozen profile search from the certified reference and decide's rules, so R2 (or
    the band check) grades again at the lowest world found. A point's magnitude is None when its id does not name one
    (avmin_diagnostics then cannot run it: failed). avmin_diagnostics.cr_targets is its transcription."""
    rules = _rules(reasons)
    bc = d.get("band_check") or {}
    P = _primary(d)
    setting = (d.get("primary") or {}).get("setting") or "documented"
    rej = decision in ("REJECT", "BAND_DEPENDENT")
    whys, out = [], []
    if "R2m" in rules:
        iv = P.get("magnitude_intervals") or {}
        u = _uncertain_intervals(iv, _r2m_names(reasons) or None)
        if u:
            whys.append(f"R2m at the EN 50160 band on {u}")
            out += [(iv.get("world"), setting, n) for n in u]
    if rej and "R2m" in _rules(bc.get("tight_reasons")):
        iv = bc.get("intervals_reading") or {}
        u = _uncertain_intervals(iv)
        if u:
            whys.append(f"R2m at the second-answer band on {u}")
            out += [(iv.get("world"), TIGHT, n) for n in u]
    for p in graded_points(d, decision, reasons):
        whys.append(p["why"])
        out.append((p["world"], p["setting"], p["magnitude"]))
    return whys, out


def applicable(d, decision, reasons):
    """{diagnostic: why} for one read outcome, from its record alone (the predictions file, section 4.3). The 'why'
    texts of every case the first version read are the first version's, character for character (the R2b read from
    its reason's fields keeps the first version's words, now certified_reference's, with the reading named after
    them); the cases added at the build of owner decisions (a) and (B), by owner decision 1 of 2026-10-17 and by the
    owner's session's reading of it (2026-10-18: every unconverged graded profile point is certified_reference's) have
    texts of their own. Nothing parses them (avmin_diagnostics.py records them as 'applies'). The worlds behind each:
    continued_fit_worlds and certified_reference_targets."""
    out = {}
    # continued_fit: a world the outcome rests on has a kept fit that did not converge (known issue 2 at the build of
    # owner decisions (a) and (B): AVMIN.md section 17k, 'Continued fits', 'For the precondition'), read from the
    # record's continued_fits, best, band_check and margin (a graded profile point is certified_reference's since
    # 2026-10-18). Worlds are matched by their hydraulic fit (_hyd), so a UV train's world is named once
    why, _ = continued_fit_worlds(d, decision, reasons)
    if why:
        out["continued_fit"] = "; ".join(why)
    # certified_reference: an R2m on an undecided interval, or on one whose reference is not certified; every graded
    # profile point that did not converge (owner decision 1 of 2026-10-17; the owner's session's reading of it, R1)
    why, _ = certified_reference_targets(d, decision, reasons)
    if why:
        out["certified_reference"] = "; ".join(why)
    # pairs_all: the pair screen left a pair unfitted (any read outcome: a pair it missed can become the best world)
    if decision in READ and screen_left_pairs(d):
        out["pairs_all"] = (f"the pair stage ran under the pair rule and its screen left {len(d['screened'])} "
                            "pair(s) unfitted")
    return out


# --------------------------------------------------------------------------------- known-issue signatures


ISSUES = {1: "under-fit of trims and worn pumps", 2: "budget-stopped best worlds", 3: "undecided R2m near 0.2",
          4: "FC-001 on valve-flow trains", 5: "rule 5c and the ST-410 gain bias",
          6: "narrow-refit and band-refit failures"}


def signatures(d, decision, reasons, plant, flags=None):
    """The known issues whose mark an outcome's record carries (reported only; never a verdict). ``flags``: the
    outcome's own flags at the calibrated T_fit (its regrade line's, or its rerun record's)."""
    rules = _rules(reasons)
    best = d.get("best") or {}
    bc = d.get("band_check") or {}
    out = []
    for r in reasons or []:
        if isinstance(r, dict) and r.get("rule") == "R2b":
            mm = re.findall(r"(worn_pump|wrong_impeller_or_trim): fitted ([-\d.]+) vs gold ([-\d.]+)",
                            r.get("detail", ""))
            if any(float(a) < float(b) for _, a, b in mm):
                out.append(1)
            if r.get("graded_stop") == "budget":  # rule (a): the world graded stopped on its budget
                out.append(2)
    if best.get("converged") is False and best.get("stop") == "budget":
        out.append(2)
    if "R2m" in rules and any(isinstance(r, dict) and r.get("rule") == "R2m" and (
            r.get("borderline")
            or any((iv or {}).get("kind") == "undecided" for iv in (r.get("intervals") or {}).values()))
            for r in reasons):
        out.append(3)
    pt = (d.get("fit_check") or {}).get("per_tag") or {}
    top = max(pt, key=pt.get) if pt else None
    if "R1" in rules and plant.get("control") == "valve_flow" and top == "FC-001":
        out.append(4)
    if "R1" in rules and plant.get("archetype") == "station" and any(plant.get("drive") or []) and top and (
            top.startswith("ST-") or top.startswith("SC-")):
        out.append(5)
    why = " ".join(str(x) for x in (bc.get("incomplete") or []))
    tb = bc.get("best") or {}
    g = bc.get("graded") or {}
    if decision in ("REJECT", "BAND_DEPENDENT") and (
            any("a failed band refit" in str(f) for f in flags or [])
            or (bc.get("status") in ("done", "incomplete") and (
                "a failed band refit" in why or (_num(g.get("below")) or 0.0) > 0.0
                or (tb.get("converged") is False and tb.get("stop") not in ("budget", "converged", None))))):
        out.append(6)  # a band refit that failed (at the calibrated T_fit too), stopped short on a stop other than
        # its budget, or lay above a band world of its class the check found (A6 note, D1)
    return sorted(set(out))


# ------------------------------------------------------------------------------------------------ the reading


def outcome_of(draw):
    """(decision, reasons, flags, record) at the calibrated T_fit: the regrade line's; the record's own when the line
    is not regradable or absent (a development reading without --regrade); the rerun record's for a NEEDS_RERUN draw
    (a line that says NEEDS_RERUN, or one that does not reproduce its record)."""
    d, line, rr = draw["decision_json"], draw.get("regrade"), draw.get("rerun")
    status = draw.get("regrade_status")
    if line is None or status == "not regradable":
        if rr is not None:
            raise Refused(f"{draw['id']}: a rerun outcome for a draw that needs none")
        return d.get("decision"), d.get("reasons") or [], d.get("flags") or [], d
    rg = line.get("regraded") or {}
    if status == "does not reproduce" or rg.get("decision") == "NEEDS_RERUN":
        if rr is None:
            return "NEEDS_RERUN", rg.get("reasons") or d.get("reasons") or [], [], d
        return rr.get("decision"), rr.get("reasons") or [], rr.get("flags") or [], rr
    if rr is not None:
        raise Refused(f"{draw['id']}: a rerun outcome for a draw that needs none")
    return rg.get("decision"), rg.get("reasons") or [], rg.get("flags") or [], d


_COMMIT_RE = re.compile(r"^[0-9a-f]{7,40}$")


def same_commit(a, b):
    """Whether two git commit names are the same commit: hex, at least 7 characters, one a prefix of the other
    (avmin_diagnostics.py writes the short form, git rev-parse --short)."""
    a, b = str(a or "").strip().lower(), str(b or "").strip().lower()
    return bool(_COMMIT_RE.match(a) and _COMMIT_RE.match(b)) and (a.startswith(b) or b.startswith(a))


def final_lines(diag_lines, did, name):
    ls = [x for x in diag_lines if x.get("id") == did and x.get("diagnostic") == name]
    if not ls:
        return None
    return max(ls, key=lambda x: int(x.get("attempt", 1)))


def check_attempts(draw, name, ls, dec, rules, d, t_fit, expect):
    """Every line of a draw's diagnostic (``ls``), not only the final one (with the runner at 229a6b0 and 69bab8b): each
    applies the T_fit and, when given, the frozen version, agentview_hash and commit (the runner's 'commit', with the
    line's agentview_hash that of ``d``, the record read); each rests on the record read ('base', check_base); the
    attempts are 1 and at most one 2, one line each, and an attempt 2 follows an attempt 1 that did not finish
    (unresolved or failed)."""
    did = draw["id"]
    att = [x.get("attempt", 1) for x in ls]
    if any(isinstance(a, bool) or a not in (1, 2) for a in att) or len(set(att)) != len(att):
        raise Refused(f"{did} {name}: the attempts {att} are not 1 and the one rerun 2, a line each")
    if 2 in att:
        first = next(x for x in ls if x.get("attempt", 1) == 1) if 1 in att else None
        if first is None or first.get("status") not in ("unresolved", "failed"):
            raise Refused(f"{did} {name}: an attempt 2 without an attempt 1 that did not finish (attempt 1: "
                          f"{None if first is None else first.get('status')!r})")
    for ln in ls:
        a = ln.get("attempt", 1)
        if _num(ln.get("t_fit")) != _num(t_fit):
            raise Refused(f"{did} {name} attempt {a}: the diagnostic applied T_fit {ln.get('t_fit')}, not {t_fit}")
        for key in ("version", "agentview_hash"):
            want = (expect or {}).get(key)
            if want is not None and ln.get(key) != want:
                raise Refused(f"{did} {name} attempt {a}: {key} {ln.get(key)!r}, not the frozen {want!r}")
        want = (expect or {}).get("commit")
        if want is not None:  # the commit the runner ran at (its 'commit'), and the record's agentview_hash
            if not same_commit(ln.get("commit"), want):
                raise Refused(f"{did} {name} attempt {a}: commit {ln.get('commit')!r}, not the frozen {want!r}")
            if ln.get("agentview_hash") != d.get("agentview_hash"):
                raise Refused(f"{did} {name} attempt {a}: agentview_hash {ln.get('agentview_hash')!r}, not its "
                              f"record's {d.get('agentview_hash')!r}")
        check_base(draw, name, ln, dec, rules, require=want is not None)


def check_base(draw, name, ln, dec, rules, require=False):
    """The record a line rests on (the runner's 'base': {record, decision, reasons}) is the one this reading reads:
    its outcome is this reading's (the decision and the rules), and its path is the draw's decision.json, or its rerun
    record's (compared as absolute, normalised paths; a draw read from memory, as in the selftest, has no path). A
    line without 'base' is refused when ``require`` (with --expect-commit: the runner's lines)."""
    b = ln.get("base")
    did, a = draw["id"], ln.get("attempt", 1)
    if b is None:
        if require:
            raise Refused(f"{did} {name} attempt {a}: the line names no base record (the runner's 'base')")
        return
    if not isinstance(b, dict) or b.get("decision") != dec or sorted(_rules(b.get("reasons"))) != sorted(rules):
        raise Refused(f"{did} {name} attempt {a}: the line's base outcome {(b or {}).get('decision')} "
                      f"{(b or {}).get('reasons')} is not this reading's {dec} {rules}")
    rp = draw.get("record_path")
    if rp is not None and _norm(os.path.abspath(str(b.get("record")))) != _norm(os.path.abspath(str(rp))):
        raise Refused(f"{did} {name} attempt {a}: the line rests on {b.get('record')}, not this reading's record {rp}")


def read_draw(draw, diag_lines, t_fit, expect=None):
    """One counted draw: its outcome, the diagnostics that apply, their results and whether it traces."""
    plant = draw["plant"]
    dec, reasons, flags, d = outcome_of(draw)
    rules = _rules(reasons)
    row = dict(id=draw["id"], k=draw["k"], template=draw["k"] % 8, type=plant_type(plant), plant=plant,
               p1_drive=p1_on_drive(plant), decision=dec, reasons=rules, read=False, new_defect=False,
               applicable={}, results={}, traced=False, unresolved=False, pending=[], reason_changed=[],
               signatures=[], tool_defect=None, rerun=draw.get("rerun") is not None)
    if draw.get("regrade_status") == "does not reproduce":
        row["tool_defect"] = "the regrade line does not reproduce its record: decided again (NEEDS_RERUN)"
    if dec == "NEEDS_RERUN":
        row.update(read=True, pending=["the draw needs a decide at the calibrated T_fit (NEEDS_RERUN)"])
        return row
    if dec in NEW_DEFECT_DECISIONS or any(r in rules for r in NEW_DEFECT_RULES):
        row.update(read=True, new_defect=True)
        return row
    if dec not in READ:
        return row
    row["read"] = True
    row["applicable"] = applicable(d, dec, reasons)
    row["signatures"] = signatures(d, dec, reasons, plant, flags)
    for name in row["applicable"]:
        ls = [x for x in diag_lines if x.get("id") == draw["id"] and x.get("diagnostic") == name]
        if not ls:
            row["pending"].append(f"{name}: no line")
            continue
        check_attempts(draw, name, ls, dec, rules, d, t_fit, expect)
        ln = final_lines(ls, draw["id"], name)
        st = ln.get("status")
        res = dict(status=st, attempt=int(ln.get("attempt", 1)))
        if st == "done":
            o = ln.get("outcome") or {}
            res.update(decision=o.get("decision"), reasons=_rules(o.get("reasons")))
            if o.get("decision") != dec:
                res["changes"] = True
                row["traced"] = True
            elif sorted(res["reasons"]) != sorted(rules):
                row["reason_changed"].append(name)
        elif st in ("unresolved", "failed"):
            if res["attempt"] >= 2:
                row["unresolved"] = True
            else:
                row["pending"].append(f"{name}: {st} on attempt 1, its rerun with the cap doubled is due")
        else:
            raise Refused(f"{draw['id']} {name}: status {st!r} is not done, unresolved or failed")
        row["results"][name] = res
    others = sorted({x.get("diagnostic") for x in diag_lines if x.get("id") == draw["id"]} - set(row["applicable"]))
    if others:
        row["not_preregistered"] = others  # lines for diagnostics that do not apply: not read
    return row


def verdicts(rows, final=False):
    """The verdict per plant type. ``final``: the final check (Sat Oct 24, 12:00Z): a type still NOT READ is NOT
    CLEARED."""
    out = {}
    for t in TYPES:
        rs = [r for r in rows if r["type"] == t]
        v = dict(n=len(rs), templates=sorted({r["template"] for r in rs}), read=[r["id"] for r in rs if r["read"]],
                 traced=[r["id"] for r in rs if r["traced"]], new_defect=[r["id"] for r in rs if r["new_defect"]],
                 unresolved=[r["id"] for r in rs if r["unresolved"]], pending=[r["id"] for r in rs if r["pending"]],
                 tool_defects=[r["id"] for r in rs if r["tool_defect"]],
                 by_template={str(j): dict(n=sum(1 for r in rs if r["template"] == j),
                                           traced=[r["id"] for r in rs if r["template"] == j and r["traced"]],
                                           new_defect=[r["id"] for r in rs if r["template"] == j and r["new_defect"]])
                              for j in sorted({r["template"] for r in rs})})
        if t.startswith("station"):  # reported only (OD29's 'P1 on a drive'); decides nothing
            v["by_p1_drive"] = {lab: dict(n=sum(1 for r in rs if r["p1_drive"] is val),
                                          traced=[r["id"] for r in rs if r["p1_drive"] is val and r["traced"]])
                                for lab, val in (("P1 on a drive", True), ("P1 direct on line", False))}
        if not rs:
            v["verdict"] = "NOT TESTED"
        elif v["traced"] or v["new_defect"]:
            v["verdict"] = "FAIL"
        elif v["pending"]:
            v["verdict"] = "NOT CLEARED" if final else "NOT READ"
            if final:
                v["not_read_at_final"] = list(v["pending"])
        elif v["unresolved"]:
            v["verdict"] = "NOT CLEARED"
        else:
            v["verdict"] = "PASS"
        v["in_h3b"] = {"FAIL": "excluded", "NOT CLEARED": "excluded", "PASS": "kept", "NOT TESTED": "kept",
                       "NOT READ": "waits"}[v["verdict"]]
        out[t] = v
    return out


# ------------------------------------------------------------------------------------------------- loading


def _jsonl(path):
    with open(path, encoding="utf-8") as fh:
        return [json.loads(x) for x in fh if x.strip()]


def _json(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def _norm(p):
    return os.path.normcase(os.path.normpath(str(p).replace("\\", "/")))


def record_t_fit(rec):
    """The T_fit a record's R1 applied (as avmin_regrade.record_t_fit: 'fit_check' T_fit, else 't_fit' applied,
    else the search's T_FIT)."""
    t = ((rec or {}).get("fit_check") or {}).get("T_fit")
    if t is None:
        t = ((rec or {}).get("t_fit") or {}).get("applied")
    return T_FIT_DEFAULT if t is None else _num(t)


def load_rerun(rr, t_fit, d, expect):
    """A redecided draw's record (section 4.5): its line names the record, the T_fit, the version, the agentview_hash
    and the commit; each must be the calibration's (the frozen ones when given, else the old record's) and the record
    must agree. 'version' is agentview's '0.1.0', which names no commit; 'commit' (the owner's session, 2026-10-18,
    R4) is the commit the redecided draw's decide ran at: a git commit name (hex, at least 7 characters) on every line,
    and with --expect-commit that commit (same_commit), as the diagnostics lines' (check_attempts)."""
    for key in ("id", "decision_json", "t_fit", "version", "agentview_hash", "commit"):
        if key not in rr:
            raise Refused(f"{rr.get('id')}: the rerun line has no {key!r}")
    if not _COMMIT_RE.match(str(rr["commit"] or "").strip().lower()):
        raise Refused(f"{rr['id']}: the rerun line's commit {rr['commit']!r} is not a git commit name")
    want = (expect or {}).get("commit")
    if want is not None and not same_commit(rr["commit"], want):
        raise Refused(f"{rr['id']}: the rerun line's commit {rr['commit']!r}, not the frozen {want!r}")
    if _num(rr["t_fit"]) != _num(t_fit):
        raise Refused(f"{rr['id']}: the rerun line's T_fit {rr['t_fit']}, not {t_fit}")
    if not os.path.isfile(rr["decision_json"]):
        raise Refused(f"{rr['id']}: no rerun record at {rr['decision_json']}")
    rec = _json(rr["decision_json"])
    if record_t_fit(rec) != _num(t_fit):
        raise Refused(f"{rr['id']}: the rerun record applied T_fit {record_t_fit(rec)}, not {t_fit}")
    for key in ("version", "agentview_hash"):
        want = (expect or {}).get(key) or d.get(key)
        if rr.get(key) != want or rec.get(key) != want:
            raise Refused(f"{rr['id']}: the rerun's {key} ({rr.get(key)!r}, record {rec.get(key)!r}) is not "
                          f"{want!r}")
    return rec


def load_calibration(cal, regrade_path, t_fit, expect_start, expect_n, rerun_path=None, expect=None):
    """The counted draws of a calibration folder, each with its record, plant fields, regrade line and rerun."""
    walk = _json(os.path.join(cal, "walk.json"))
    if (walk.get("start"), walk.get("n")) != (expect_start, expect_n):
        raise Refused(f"the walk is from k{walk.get('start')} with N = {walk.get('n')}, not k{expect_start}, "
                      f"N = {expect_n}")
    ids = list(walk.get("ids") or [])
    if not walk.get("complete") or len(ids) != expect_n:
        raise Refused(f"the walk is not complete ({len(ids)} of N = {expect_n})")
    rows = {r["id"]: r for r in _jsonl(os.path.join(cal, "results.jsonl"))}
    return _draws(cal, ids, rows, regrade_path, t_fit, rerun_path, expect)


def dev_plant(d, row, bundles):
    """A development reading only: the plant fields of a draw whose results row has none (a run before the
    calibration walk), from its rendered bundle's tables/pump_sets.csv (drive column: VFD or DOL) and decision.json's
    archetype and control. Never used on the calibration."""
    k = row.get("k")
    p = os.path.join(bundles or "", f"k{k}", "r1", "tables", "pump_sets.csv")
    if not (bundles and os.path.isfile(p)):
        raise Refused(f"{row.get('id')}: no plant fields and no pump table at {p}")
    with open(p, encoding="utf-8") as fh:
        head = fh.readline().strip().split(",")
        col = head.index("drive")
        drive = [ln.strip().split(",")[col].upper() == "VFD" for ln in fh if ln.strip()]
    arch = d.get("archetype")
    return dict(archetype=arch, control=d.get("control") if arch == "train" else None, drive=drive,
                source="development: the bundle's pump table")


def _not_regradable_ok(line):
    rec = line.get("record") or {}
    return rec.get("decision") in NOT_REGRADABLE_DECISIONS or any(r in (rec.get("reasons") or [])
                                                                  for r in NEW_DEFECT_RULES)


def _draws(base_of, ids, rows, regrade_path, t_fit, rerun_path, expect, dev=False, bundles=None):
    rg = {}
    if regrade_path:
        for ln in _jsonl(regrade_path):
            rg[_norm(ln["decision_json"])] = ln
    rerun = {r["id"]: r for r in _jsonl(rerun_path)} if rerun_path else {}
    draws = []
    for i in ids:
        if i not in rows:
            raise Refused(f"{i}: no results.jsonl row")
        row = rows[i]
        base = base_of if isinstance(base_of, str) else base_of[i]
        p = os.path.join(base, i.replace("/", "__"), "decision.json")
        k = row.get("k")
        if k is None:
            k = int(re.search(r"k(\d+)", i).group(1))
        plant = row.get("plant")
        if not os.path.isfile(p):
            # a decide that wrote no record: the harness row says NO_RECORD, and avmin_regrade.py writes no line
            if row.get("decision") != "NO_RECORD":
                raise Refused(f"{i}: no decision.json at {p}, and its results row is not NO_RECORD")
            if plant is None:
                raise Refused(f"{i}: a NO_RECORD row without plant fields")
            if i in rerun:
                raise Refused(f"{i}: a rerun outcome for a NO_RECORD draw (a new-defect outcome by its row)")
            draws.append(dict(id=i, k=int(k), plant=plant, decision_json=dict(decision="NO_RECORD", reasons=[]),
                              regrade=None, regrade_status="no record", rerun=None))
            continue
        d = _json(p)
        for key in ("version", "agentview_hash"):
            want = (expect or {}).get(key)
            if want is not None and d.get(key) != want:
                raise Refused(f"{i}: decision.json {key} {d.get(key)!r}, not the frozen {want!r}")
        if plant is None:
            if not dev:
                raise Refused(f"{i}: the results row has no plant fields")
            plant = dev_plant(d, row, bundles)
        line = rg.get(_norm(p))
        status = None
        if regrade_path:
            if line is None:
                raise Refused(f"{i}: no regrade line for {p}")
            if _num((line.get("t_fit") or {}).get("applied")) != _num(t_fit):
                raise Refused(f"{i}: the regrade applied T_fit {(line.get('t_fit') or {}).get('applied')}, not {t_fit}")
            if line.get("reproduces") is None and line.get("regraded") is None:
                if not _not_regradable_ok(line):
                    raise Refused(f"{i}: the regrade line is not regradable, but its record is not R0, R4, ERROR or "
                                  f"OUT_OF_SCOPE ({line.get('record')})")
                status = "not regradable"
            elif line.get("reproduces") is True:
                status = "reproduces"
            else:
                status = "does not reproduce"  # a tool defect: the draw is decided again (NEEDS_RERUN)
        rr = rerun.get(i)
        # record_path: the record the diagnostics' lines must rest on (check_base): the rerun's when there is one
        draws.append(dict(id=i, k=int(k), plant=plant, decision_json=d, regrade=line, regrade_status=status,
                          rerun=None if rr is None else load_rerun(rr, t_fit, d, expect),
                          record_path=p if rr is None else rr["decision_json"]))
    extra = sorted(set(rerun) - set(ids))
    if extra:
        raise Refused(f"rerun outcomes for draws that are not counted: {extra}")
    return draws


def load_dev(pattern, regrade_path, t_fit, rerun_path=None, expect=None, bundles=None):
    """A development reading (the regression check): every results.jsonl row of the globbed run folders."""
    ids, rows, base = [], {}, {}
    for run in sorted(glob.glob(pattern)):
        rp = os.path.join(run, "results.jsonl")
        if not os.path.isfile(rp):
            continue
        for r in _jsonl(rp):
            ids.append(r["id"])
            rows[r["id"]] = r
            base[r["id"]] = run
    if not ids:
        raise Refused(f"no results.jsonl under {pattern}")
    return _draws(base, ids, rows, regrade_path, t_fit, rerun_path, expect, dev=True, bundles=bundles)


def run(draws, diag_lines, t_fit, expect=None, final=False):
    rows = [read_draw(dr, diag_lines, t_fit, expect) for dr in draws]
    for r in rows:
        if r["type"] is None:
            raise Refused(f"{r['id']}: an unsupported plant {r['plant']} among the counted draws")
    return rows, verdicts(rows, final)


def report(rows, vs, t_fit, development=False, final=False):
    L = []
    if development:
        L += ["DEVELOPMENT READING (regression check): not the precondition; no verdict below excludes anything.", ""]
    L += [f"H3b precondition, read by plant type at T_fit {t_fit} (PREDICTIONS-AVMIN-H3B-CALIBRATION.md section 4)"
          + (" - FINAL CHECK: a type still NOT READ is NOT CLEARED" if final else ""), "", "Read outcomes:"]
    for r in rows:
        if not r["read"]:
            continue
        res = "; ".join(f"{n} {v['status']}" + (f" -> {v['decision']} {v['reasons']}" if v.get("decision") else "")
                        + (" CHANGES IT" if v.get("changes") else "") for n, v in r["results"].items())
        mark = ("new-defect outcome" if r["new_defect"] else "TRACES" if r["traced"] else
                "not cleared" if r["unresolved"] else "pending" if r["pending"] else "stands")
        L.append(f"- {r['id']} (j{r['template']}, {r['type']}): {r['decision']} {r['reasons']}; diagnostics "
                 f"{sorted(r['applicable']) or 'none apply'}; {res or '-'}; {mark}"
                 + (f"; reason changed by {r['reason_changed']}" if r["reason_changed"] else "")
                 + (f"; pending: {r['pending']}" if r["pending"] else "")
                 + (f"; known-issue signatures {r['signatures']}" if r["signatures"] else "")
                 + ("; decided again at the T_fit" if r["rerun"] else ""))
    tools = [f"{r['id']}: {r['tool_defect']}" for r in rows if r["tool_defect"]]
    if tools:
        L += ["", "Tool defects (reported):"] + [f"- {x}" for x in tools]
    L += ["", "| plant type | draws | read | traced | new-defect | not cleared | pending | verdict | in H3b |",
          "|---|---|---|---|---|---|---|---|---|"]
    for t, v in vs.items():
        L.append(f"| {t} | {v['n']} | {len(v['read'])} | {len(v['traced'])} | {len(v['new_defect'])} | "
                 f"{len(v['unresolved'])} | {len(v['pending'])} | {v['verdict']} | "
                 f"{'(development)' if development else v['in_h3b']} |")
    L += ["", "Reported only (decides nothing): by template, and on stations by P1's drive"]
    for t, v in vs.items():
        parts = [f"j{j}: {x['n']} (traced {len(x['traced'])}, new-defect {len(x['new_defect'])})"
                 for j, x in v["by_template"].items()]
        parts += [f"{lab}: {x['n']} (traced {len(x['traced'])})" for lab, x in (v.get("by_p1_drive") or {}).items()]
        L.append(f"- {t}: " + ("; ".join(parts) or "-"))
    return "\n".join(L)


# ------------------------------------------------------------------------------------------------- selftest


def _dec(decision, reasons, best_conv=True, band=None, margin=None, fit_pairs=False, intervals=None, per_tag=None,
         archetype="station", screened=None):
    return dict(decision=decision, reasons=reasons, archetype=archetype,
                primary=dict(reading="documented/ticket"), best=dict(id="b", converged=best_conv,
                                                                       stop="converged" if best_conv else "budget"),
                readings={"documented/ticket": dict(magnitude_intervals=dict(magnitudes=intervals or {}))},
                band_check=band or dict(status="not run"), margin=margin or dict(verdict="clear", unresolved=[]),
                pair_rule=dict(fit_pairs=fit_pairs), pairs_option="auto",
                screened=list(screened if screened is not None else ([dict(hyp="p")] if fit_pairs else [])),
                fit_check=dict(per_tag=per_tag or {}, T_fit=1.5), t_fit=dict(applied=1.5),
                version="0.1.0", agentview_hash="hash1")


def _line_like(path, rec, applied, regraded=None, reproduces=True, item_id="cal/k0", k=0):
    """A regrade line with the keys research/avmin_regrade.py regrade_line writes (at a50ba13). ``regraded`` None:
    the record is not regradable (no readings: R0, R4, ERROR, OUT_OF_SCOPE)."""
    t_rec = record_t_fit(rec)
    line = dict(id=item_id, k=k, run="cal", decision_json=str(path).replace("\\", "/"),
                agentview_hash=rec.get("agentview_hash"), version=rec.get("version"),
                record=dict(decision=rec.get("decision"), reasons=_rules(rec.get("reasons")), tol_source=None, tol={},
                            T_fit=t_rec),
                t_fit=dict(record=t_rec, applied=applied))
    if regraded is None:
        line.update(reproduces=None, regraded=None, changed=False, change="not regradable: no readings "
                    f"(decision {rec.get('decision')}, reasons {_rules(rec.get('reasons'))})")
        return line
    line["reproduces"] = reproduces
    if not reproduces:
        line["reproduce_diff"] = ["decision"]
    line["tol"] = dict(per_fault={})
    line["regraded"] = dict(decision=regraded[0], reasons=regraded[1], flags=list(regraded[2]) if len(regraded) > 2
                            else [], readings={}, unlogged_input_reading=None,
                            needs_rerun=regraded[0] == "NEEDS_RERUN", R1=None)
    line.update(changed=False, change="no change", misses={})
    return line


ST_MIX = dict(archetype="station", control=None, drive=[True, False])
ST_DRV = dict(archetype="station", control=None, drive=[True])
ST_DOL = dict(archetype="station", control=None, drive=[False, False])
TR_FIX = dict(archetype="train", control="fixed", drive=[False])
TR_VF = dict(archetype="train", control="valve_flow", drive=[False])


def _selftest_core():
    bad = 0

    def check(name, cond):
        nonlocal bad
        bad += not cond
        print("ok " if cond else "BAD", name)

    check("plant types", [plant_type(p) for p in (ST_DRV, ST_MIX, ST_DOL, TR_FIX, TR_VF)] == list(TYPES)
          and plant_type(dict(archetype="train", control="fixed", drive=[True])) is None
          and plant_type(dict(archetype="train", control="vfd_flow", drive=[True])) is None)
    r2b = dict(rule="R2b", detail="worn_pump: fitted 13.93 vs gold 16.41 +- 1", best_converged=False)
    r2m_u = dict(rule="R2m", borderline=True, intervals={"wrong_impeller_or_trim": dict(W=0.203, kind="undecided")})
    r2m_c = dict(rule="R2m", borderline=False, intervals={"wrong_impeller_or_trim": dict(W=0.3, kind="bounded")})
    iv_u = {"wrong_impeller_or_trim": dict(kind="undecided", ref_certified=False)}
    iv_c = {"wrong_impeller_or_trim": dict(kind="bounded", ref_certified=True)}
    # applicability
    a = applicable(_dec("REJECT", [r2b], best_conv=False), "REJECT", [r2b])
    check("R2b on an unconverged best: continued_fit only", sorted(a) == ["continued_fit"])
    a = applicable(_dec("REJECT", [r2m_c], intervals=iv_c), "REJECT", [r2m_c])
    check("R2m bounded, certified, converged best: no diagnostic applies", a == {})
    a = applicable(_dec("REJECT", [r2m_u], best_conv=False, intervals=iv_u), "REJECT", [r2m_u])
    check("R2m undecided on an unconverged best: continued_fit and certified_reference",
          sorted(a) == ["certified_reference", "continued_fit"])
    md = dict(verdict="margin-dependent", target=dict(id="b", converged=False),
              competitor=dict(id="c", kind="converged"), unresolved=[])
    a = applicable(_dec("MARGIN_DEPENDENT", [], margin=md, fit_pairs=True), "MARGIN_DEPENDENT", [])
    check("MD, unconverged target, screen left a pair: continued_fit and pairs_all",
          sorted(a) == ["continued_fit", "pairs_all"])
    md_u = dict(verdict="margin-dependent", reason="nearest", target=dict(id="b", converged=True),
                competitor=dict(id="c", kind="converged"), unresolved=["e"])
    a = applicable(_dec("MARGIN_DEPENDENT", [], margin=md_u), "MARGIN_DEPENDENT", [])
    check("MD, converged target and nearest, another entry an upper bound: continued_fit", sorted(a) == [
        "continued_fit"])
    a = applicable(_dec("REJECT", [dict(rule="R2a"), dict(rule="R3")], fit_pairs=False), "REJECT", ["R2a", "R3"])
    check("R2a+R3 with pairs off (a single passed): pairs_all does not apply", a == {})
    a = applicable(_dec("REJECT", [dict(rule="R1")], fit_pairs=True, best_conv=False), "REJECT", ["R1"])
    check("R1, screen left a pair, unconverged best: continued_fit and pairs_all",
          sorted(a) == ["continued_fit", "pairs_all"])
    a = applicable(_dec("REJECT", [r2m_c], fit_pairs=True, intervals=iv_c), "REJECT", [r2m_c])
    check("R2m, converged, certified, screen left a pair: pairs_all applies", sorted(a) == ["pairs_all"])
    a = applicable(_dec("REJECT", [r2m_c], fit_pairs=True, intervals=iv_c, screened=[]), "REJECT", [r2m_c])
    check("R2m, every pair fitted (screen left none): no diagnostic applies", a == {})
    band = dict(status="incomplete", fits_status="done", best=dict(id="t", converged=False, stop="no decrease"),
                incomplete=["... a failed band refit"])
    a = applicable(_dec("BAND_DEPENDENT", [r2m_c], band=band, intervals=iv_c), "BAND_DEPENDENT", [r2m_c])
    check("BD on a failed band refit: continued_fit", sorted(a) == ["continued_fit"])
    d_a = _dec("REJECT", [r2b], best_conv=True)
    d_a["readings"]["documented/ticket"]["graded_world"] = dict(id="b:worn_pump:3", of="b", at="a profile point",
                                                                below=3.0, converged=False)
    a = applicable(d_a, "REJECT", [r2b])
    check("rule (a), owner decision 1 of 2026-10-17: an R2b graded on an unconverged lower world: certified_reference "
          "on its magnitude, not continued_fit", sorted(a) == ["certified_reference"]
          and certified_reference_targets(d_a, "REJECT", [r2b])[1] == [("b", "documented", "worn_pump")]
          and continued_fit_worlds(d_a, "REJECT", [r2b]) == ([], []))
    d_a2 = _dec("REJECT", [r2b], best_conv=False)
    d_a2["readings"] = d_a["readings"]
    a = applicable(d_a2, "REJECT", [r2b])
    check("owner decision 1: the same R2b on an unconverged best world: continued_fit for the best world, "
          "certified_reference for the graded point", sorted(a) == ["certified_reference", "continued_fit"]
          and continued_fit_worlds(d_a2, "REJECT", [r2b])[1] == [(R_BEST, "b")]
          and a["continued_fit"] == "the best world b stopped on budget")
    d_a3 = _dec("REJECT", [r2b], best_conv=True)
    d_a3["readings"]["documented/ticket"]["graded_world"] = dict(id="b", of="b", below=3.0, converged=False)
    check("owner decision 1: a graded id that names no profile point: certified_reference applies, its magnitude None "
          "(the runner cannot run it: failed)", certified_reference_targets(d_a3, "REJECT", [r2b])[1] == [
              ("b", "documented", None)] and profile_point("b") == (None, None, None)
          and profile_point("b[twin-sub:leak]:trim:4") == ("b[twin-sub:leak]", "trim", 4))
    d_a4 = _dec("BAND_DEPENDENT", [r2b], best_conv=True)
    d_a4["primary"] = dict(reading="documented/ticket", setting="documented")
    d_a4["readings"]["documented/ticket"]["graded_world"] = dict(id="b:trim:2", below=0.5, converged=False)
    check("owner decision 1: a BAND_DEPENDENT's R2b graded at an unconverged point: certified_reference",
          sorted(applicable(d_a4, "BAND_DEPENDENT", [r2b])) == ["certified_reference"])
    d_a5 = _dec("REJECT", [r2m_c], best_conv=True, intervals=iv_c)
    d_a5["readings"]["documented/ticket"]["graded_world"] = dict(id="b:trim:2", below=0.5, converged=False)
    check("owner decision 1: an unconverged graded point under an R2m (not an R2b): no diagnostic applies",
          applicable(d_a5, "REJECT", [r2m_c]) == {})
    # owner decision (B) (revision of 2026-10-17 evening): the record's continued_fits, read as AVMIN.md section 17k's
    # list of the worlds that rest on known issue 2 at this build

    def cf(*entries, not_reached=(), skipped=None):
        ws = [dict(id=i, source_stop="budget", rounds=[dict(round=n + 1) for n in range(nr)], converged=conv,
                   stop="converged" if conv else "budget", ended=ended, gap=gap)
              for i, ended, nr, conv, gap in entries]
        return dict(worlds=ws, not_reached=list(not_reached), skipped=skipped, allowance_ran_out=bool(not_reached))

    def with_cf(d, c, **kw):
        d = dict(d, continued_fits=c)
        for k, v in kw.items():
            d[k] = v
        return d

    for ended, nr in (("stalled", 1), ("rounds", 6), ("allowance", 0), ("no decrease at a fresh Jacobian", 2),
                      ("crossed", 2), ("converged, not kept (above the lowest round)", 3)):
        d_b = with_cf(_dec("REJECT", [r2b], best_conv=False), cf(("b", ended, nr, False, -0.01)))
        a = applicable(d_b, "REJECT", [r2b])
        check(f"(B): the best world's continued fit ended {ended!r} after {nr} round(s), unconverged: continued_fit "
              "(named once)", sorted(a) == ["continued_fit"] and f"ended {ended!r} after {nr} round(s)" in a[
                  "continued_fit"] and "the best world b stopped" not in a["continued_fit"])
    d_conv = with_cf(_dec("REJECT", [r2m_c], intervals=iv_c), cf(("b", "converged", 2, True, -5.0)))
    check("(B): the best world's continued fit converged, the interval bounded and certified: no diagnostic applies",
          applicable(d_conv, "REJECT", [r2m_c]) == {})
    a = applicable(with_cf(d_conv, cf(("b", "converged", 2, True, -5.0), not_reached=["c"])), "REJECT", [r2m_c])
    check("(B): a world the continued fits did not reach: continued_fit", sorted(a) == ["continued_fit"]
          and "did not reach c" in a["continued_fit"])
    a = applicable(with_cf(d_conv, cf(("b", "converged", 2, True, -5.0), ("c", "stalled", 1, False, 0.0))),
                   "REJECT", [r2m_c])
    check("(B): another class-best world's continued fit stalled (the class table reads it): continued_fit",
          sorted(a) == ["continued_fit"] and "continued fit of c ended 'stalled'" in a["continued_fit"])
    a = applicable(with_cf(d_conv, cf(skipped="the decide's CPU budget was already spent")), "REJECT", [r2m_c])
    check("(B): the continued fits skipped: continued_fit", sorted(a) == ["continued_fit"])
    d_nd = with_cf(_dec("REJECT", [r2m_c], intervals=iv_c), cf())
    d_nd["best"] = dict(id="b", converged=False, stop="no decrease at a fresh Jacobian")
    a = applicable(d_nd, "REJECT", [r2m_c])
    check("(B): a full-pass best world that stopped on 'no decrease' (not continued): continued_fit",
          sorted(a) == ["continued_fit"] and a["continued_fit"] == "the best world b stopped on no decrease at a "
          "fresh Jacobian")
    d_tw = _dec("REJECT", [r2m_c], intervals=iv_c)
    d_tw["best"] = dict(id="b[twin-sub:leak]", converged=False, stop="twin")
    a = applicable(d_tw, "REJECT", [r2m_c])
    check("(B): a threshold twin as the best world: continued_fit", sorted(a) == ["continued_fit"]
          and a["continued_fit"] == "the best world b[twin-sub:leak] stopped on twin")
    d_g = with_cf(_dec("REJECT", [r2b], best_conv=True), cf(("b", "converged", 1, True, -2.0)))
    d_g["readings"]["documented/ticket"]["graded_world"] = dict(id="b:worn_pump:4", at="worn_pump's profile point 4",
                                                                below=2.0, converged=False, stop="budget")
    a = applicable(d_g, "REJECT", [r2b])
    check("(B), (a) and owner decision 1 of 2026-10-17: a converged best world, the R2b graded at an unconverged "
          "profile point below it: certified_reference on the point's magnitude, not continued_fit",
          a == {"certified_reference": "the world R2b graded, b:worn_pump:4 (worn_pump's profile point 4), a profile "
                                       "point below the best world, did not converge (stop 'budget'): a reference "
                                       "fit from it (owner decision 1 of 2026-10-17)"}
          and certified_reference_targets(d_g, "REJECT", [r2b])[1] == [("b", "documented", "worn_pump")])
    d_g2 = dict(d_g, readings={"documented/ticket": dict(d_g["readings"]["documented/ticket"],
                                                          graded_world=dict(id="b:worn_pump:4", below=2.0,
                                                                            converged=True, stop="converged"))})
    check("(B) and (a): the same with the graded point converged: no diagnostic applies",
          applicable(d_g2, "REJECT", [r2b]) == {})
    md_c = dict(verdict="margin-dependent", reason="nearest", target=dict(id="b", converged=True),
                competitor=dict(id="c", kind="expected"), unresolved=[])
    d_md = with_cf(_dec("MARGIN_DEPENDENT", [], margin=md_c), cf(("b", "converged", 1, True, -1.0)))
    check("(B): a MARGIN_DEPENDENT on converged worlds: no diagnostic applies",
          applicable(d_md, "MARGIN_DEPENDENT", []) == {})
    d_md["readings"] = d_g["readings"]
    a = applicable(d_md, "MARGIN_DEPENDENT", [])
    check("R1 (the owner's session's reading of decision 1, 2026-10-18): a MARGIN_DEPENDENT whose R2 passed at an "
          "unconverged profile point: certified_reference on the point's magnitude, not continued_fit",
          sorted(a) == ["certified_reference"] and "the world R2 graded, b:worn_pump:4" in a["certified_reference"]
          and "R2 passed there" in a["certified_reference"] and R1_READING in a["certified_reference"]
          and continued_fit_worlds(d_md, "MARGIN_DEPENDENT", []) == ([], [])
          and certified_reference_targets(d_md, "MARGIN_DEPENDENT", [])[1] == [("b", "documented", "worn_pump")]
          and [(p["kind"], p["index"]) for p in graded_points(d_md, "MARGIN_DEPENDENT", [])] == [(G_R2, 4)])
    d_md2 = dict(d_md, best=dict(id="b", converged=False, stop="budget"),
                 margin=dict(md_c, target=dict(id="b", converged=False)))
    a = applicable(d_md2, "MARGIN_DEPENDENT", [])
    check("R1: the same MARGIN_DEPENDENT on an unconverged target: continued_fit for the target, certified_reference "
          "for the graded point", sorted(a) == ["certified_reference", "continued_fit"]
          and continued_fit_worlds(d_md2, "MARGIN_DEPENDENT", [])[1] == [(R_TARGET, "b")])
    md_tw = dict(md_c, competitor=dict(id="c[twin-sub:leak]", kind="expected"))
    a = applicable(_dec("MARGIN_DEPENDENT", [], margin=md_tw), "MARGIN_DEPENDENT", [])
    check("(B): a MARGIN_DEPENDENT whose competitor is a threshold twin: continued_fit",
          sorted(a) == ["continued_fit"] and "threshold twin" in a["continued_fit"])
    band_r = dict(status="done", fits_status="done", survives=True, best=dict(id="t", converged=True), incomplete=[],
                  refits=[dict(id="t", converged=True, stop="converged"), dict(id="c", converged=False, stop="budget")],
                  margin=dict(verdict="clear", competitor=None, unresolved=[]))
    a = applicable(with_cf(_dec("REJECT", [r2m_c], band=band_r, intervals=iv_c), cf()), "REJECT", [r2m_c])
    check("(B): a band refit that did not converge (another class, the tight best converged): continued_fit",
          sorted(a) == ["continued_fit"] and "the band refit of c" in a["continued_fit"])
    band_r2 = dict(band_r, refits=band_r["refits"][:1])
    check("(B): the same band check with every refit converged: no diagnostic applies",
          applicable(with_cf(_dec("REJECT", [r2m_c], band=band_r2, intervals=iv_c), cf()), "REJECT", [r2m_c]) == {})
    # review of the revision (2026-10-17, late evening): the band margin's upper bounds, a UV train's world named once
    # by its hydraulic fit, and the first version's 'why' texts kept on the records it read
    band_m = dict(band_r2, margin=dict(verdict="margin-dependent", competitor=dict(id="c", kind="upper bound"),
                                       unresolved=["c"]))
    a = applicable(with_cf(_dec("REJECT", [r2m_c], band=band_m, intervals=iv_c), cf()), "REJECT", [r2m_c])
    check("(B): the band check's margin rests on an upper bound: continued_fit",
          sorted(a) == ["continued_fit"] and "the band check's margin: competitor c is an upper bound" in a[
              "continued_fit"] and "the band check's margin: expected delta chi2 of ['c']" in a["continued_fit"])
    d_uv = with_cf(_dec("REJECT", [r2b], best_conv=False), cf(("b", "stalled", 1, False, 0.0)))
    d_uv["best"] = dict(id="b+uv_lamp_degraded[free]", converged=False, stop="budget")
    a = applicable(d_uv, "REJECT", [r2b])
    check("(B): a UV train's best world (candidate id b+uv_lamp_degraded[free]) is its continued fit b: named once",
          a == {"continued_fit": "the decide's continued fit of b ended 'stalled' after 1 round(s) (gap +0.00), "
                                 "not converged"})
    check("_hyd: a UV world's hydraulic fit", (_hyd("b+uv_lamp_degraded[present]"), _hyd("uv_lamp_degraded[sub]"),
                                               _hyd("leak+worn_pump@P1"), _hyd(None))
          == ("b", "none", "leak+worn_pump@P1", None))
    md_uv = dict(verdict="margin-dependent", reason="nearest", competitor=dict(id="c", kind="expected"),
                 target=dict(id="b+uv_lamp_degraded[sub]", converged=False, stop="budget"), unresolved=[])
    a = applicable(with_cf(_dec("MARGIN_DEPENDENT", [], margin=md_uv), cf(("b", "rounds", 6, False, -3.0))),
                   "MARGIN_DEPENDENT", [])
    check("(B): a UV train's margin target is its continued fit: named once",
          sorted(a) == ["continued_fit"] and "the margin's target" not in a["continued_fit"])
    band_uv = dict(band_r2, best=dict(id="t+uv_lamp_degraded[free]", converged=False, stop="budget"),
                   refits=[dict(id="t", converged=False, stop="budget")])
    a = applicable(with_cf(_dec("REJECT", [r2m_c], band=band_uv, intervals=iv_c), cf()), "REJECT", [r2m_c])
    check("(B): a UV train's band refit of its tight best: named once, as the tight best",
          a == {"continued_fit": "the band check's tight best t+uv_lamp_degraded[free] stopped on budget"})
    # the first version's texts, character for character, on records without continued_fits (A6's, at 703108f)
    a = applicable(_dec("REJECT", [r2b], best_conv=False), "REJECT", [r2b])
    check("first version's text: an unconverged best world", a == {"continued_fit": "the best world b stopped on "
                                                                                     "budget"})
    a = applicable(_dec("MARGIN_DEPENDENT", [], margin=md), "MARGIN_DEPENDENT", [])
    check("first version's text: the margin's unconverged target", a == {"continued_fit": "the margin's target b did "
                                                                                          "not converge"})
    md_ub = dict(md_u, competitor=dict(id="c", kind="upper bound"))
    a = applicable(_dec("MARGIN_DEPENDENT", [], margin=md_ub), "MARGIN_DEPENDENT", [])
    check("first version's text: the margin's upper bounds", a == {"continued_fit": (
        "the margin's competitor c is an upper bound; the expected delta chi2 of ['e'] is an upper bound at or below "
        "ln 10")})
    d_r = _dec("REJECT", [dict(r2b, graded_converged=False, graded_below=1.0)], best_conv=True)
    a = applicable(d_r, "REJECT", d_r["reasons"])
    check("first version's words, now certified_reference's (R1): an R2b graded below the best world, from its "
          "reason's fields", a == {"certified_reference": "the world R2b graded (below the best world) did not "
                                                          "converge: a reference fit from it (the owner's session's "
                                                          "reading of decision 1, 2026-10-18)"})
    # the worlds each outcome rests on (continued_fit_worlds; the definition avmin_diagnostics.resting_on transcribes)
    W = continued_fit_worlds
    r_id = [dict(d_r["reasons"][0], graded_world_id="b:trim:1")]
    check("R1: an R2b read from its reason's fields alone (no graded_world) is certified_reference's, on the magnitude "
          "its id names (None when it names none)",
          W(d_r, "REJECT", d_r["reasons"]) == ([], [])
          and certified_reference_targets(d_r, "REJECT", d_r["reasons"])[1] == [("b", "documented", None)]
          and W(dict(d_r, reasons=r_id), "REJECT", r_id) == ([], [])
          and certified_reference_targets(dict(d_r, reasons=r_id), "REJECT", r_id)[1] == [("b", "documented", "trim")]
          and [(p["kind"], p["index"], p["chi2"]) for p in graded_points(dict(d_r, reasons=r_id), "REJECT", r_id)]
          == [(G_R2B_REASON, 1, None)])
    d_r2 = dict(d_r, readings={"documented/ticket": dict(graded_world=dict(id="b:trim:2", below=1.0, converged=False,
                                                                           chi2=97.5))})
    check("R1: graded_world showing the unconverged point wins over the reason's fields (one target, its chi2)",
          [(p["kind"], p["id"], p["chi2"]) for p in graded_points(d_r2, "REJECT", d_r["reasons"])]
          == [(G_R2B, "b:trim:2", 97.5)])
    d_w = with_cf(_dec("REJECT", [r2b], best_conv=False),
                  cf(("b", "crossed", 2, False, -1.0), ("c", "converged, not kept (above the lowest round)", 3, False,
                                                       -0.5), ("d", "converged", 1, True, -2.0), not_reached=["e"]))
    check("worlds: every unconverged continued fit and every world not reached, the best world named once",
          W(d_w, "REJECT", [r2b])[1] == [(R_CONTINUED, "b"), (R_CONTINUED, "c"), (R_NOT_REACHED, "e")])
    d_s = with_cf(_dec("REJECT", [r2b], best_conv=False), cf(skipped="the decide's CPU budget was already spent"))
    check("worlds: a skipped stage (id None), and the best world beside it",
          W(d_s, "REJECT", [r2b])[1] == [(R_SKIPPED, None), (R_BEST, "b")])
    band_w = dict(status="incomplete", fits_status="incomplete", why="CPU budget 3600 s exceeded during band check",
                  best=dict(id="t+uv_lamp_degraded[free]", converged=False, stop="budget"),
                  graded=dict(id="t+uv_lamp_degraded[free]:trim:2", converged=False),
                  refits=[dict(id="t", converged=False, stop="budget"), dict(id="u", converged=False, stop="budget"),
                          dict(id="v", converged=True, stop="converged")],
                  margin=dict(competitor=dict(id="u", kind="upper bound"), unresolved=["u", "w"]))
    d_bw = _dec("BAND_DEPENDENT", [r2m_c], band=band_w)
    check("worlds: the band check's tight best, other refits, fits and margin (its upper-bound competitor named once); "
          "R1: the band world graded at a profile point is certified_reference's, at the second-answer band",
          W(d_bw, "BAND_DEPENDENT", [r2m_c])[1] == [
              (R_TIGHT, "t+uv_lamp_degraded[free]"), (R_BAND_REFIT, "u"), (R_BAND_FITS, "band check"),
              (R_BAND_COMP, "u"), (R_BAND_UNRES, "w")]
          and certified_reference_targets(d_bw, "BAND_DEPENDENT", [r2m_c])[1] == [
              ("t+uv_lamp_degraded[free]", TIGHT, "trim")]
          and "the band world graded, t+uv_lamp_degraded[free]:trim:2, did not converge: a reference fit from it at "
              "the second-answer band" in applicable(d_bw, "BAND_DEPENDENT", [r2m_c])["certified_reference"]
          and [(p["kind"], p["index"]) for p in graded_points(d_bw, "BAND_DEPENDENT", [r2m_c])] == [(G_BAND, 2)])
    band_g1 = dict(band_r2, graded=dict(id="t", converged=True, below=0.0))
    band_g2 = dict(band_r2, graded=dict(id="t:trim:3", of="t", converged=True, below=1.0))
    band_g3 = dict(band_r2, best=dict(id="t", converged=False, stop="budget"),
                   graded=dict(id="t", of="t", converged=False, below=0.0))
    check("R1: the band world graded converged, or the tight best itself graded: no certified_reference; an "
          "unconverged tight best graded is continued_fit's (the tight best)",
          applicable(_dec("REJECT", [r2m_c], band=band_g1, intervals=iv_c), "REJECT", [r2m_c]) == {}
          and applicable(_dec("REJECT", [r2m_c], band=band_g2, intervals=iv_c), "REJECT", [r2m_c]) == {}
          and sorted(applicable(_dec("REJECT", [r2m_c], band=band_g3, intervals=iv_c), "REJECT", [r2m_c]))
          == ["continued_fit"]
          and W(_dec("REJECT", [r2m_c], band=band_g3, intervals=iv_c), "REJECT", [r2m_c])[1] == [(R_TIGHT, "t")])
    d_two = _dec("REJECT", [r2b], band=dict(band_r2, graded=dict(id="t:trim:5", of="t", converged=False, below=0.4,
                                                                   chi2=40.0)))
    d_two["readings"]["documented/ticket"]["graded_world"] = dict(id="b:worn_pump:1", below=2.0, converged=False,
                                                                  chi2=60.0)
    check("R1: an R2b graded at an unconverged point and the band world graded at another: two targets, in order",
          [(p["kind"], p["world"], p["setting"], p["magnitude"], p["index"], p["chi2"])
           for p in graded_points(d_two, "REJECT", [r2b])]
          == [(G_R2B, "b", "documented", "worn_pump", 1, 60.0), (G_BAND, "t", TIGHT, "trim", 5, 40.0)]
          and continued_fit_worlds(d_two, "REJECT", [r2b]) == ([], [])
          and graded_points(d_two, "ACCEPT", []) == [] and graded_points(d_two, "MARGIN_DEPENDENT", [])[0]["kind"]
          == G_R2)
    check("worlds: a MARGIN_DEPENDENT's band check is not read", W(_dec("MARGIN_DEPENDENT", [], band=band_w),
                                                                   "MARGIN_DEPENDENT", [])[1] == [])
    md_w = dict(verdict="margin-dependent", target=dict(id="b", converged=False),
                competitor=dict(id="c", kind="upper bound"), unresolved=["c", "e"])
    check("worlds: the margin's target, its upper-bound competitor (named once) and another unresolved entry",
          W(_dec("MARGIN_DEPENDENT", [], margin=md_w), "MARGIN_DEPENDENT", [])[1] == [
              (R_TARGET, "b"), (R_COMP, "c"), (R_UNRES, "e")])
    check("worlds: a threshold twin competitor", W(_dec("MARGIN_DEPENDENT", [], margin=md_tw), "MARGIN_DEPENDENT",
                                                   [])[1] == [(R_TWIN, "c[twin-sub:leak]")])
    check("worlds: a UV train's best world, named once by its continued fit", W(d_uv, "REJECT", [r2b])[1] == [
        (R_CONTINUED, "b")])
    cases = [(d_a, "REJECT", [r2b]), (d_a2, "REJECT", [r2b]), (d_g, "REJECT", [r2b]), (d_md, "MARGIN_DEPENDENT", []),
             (d_w, "REJECT", [r2b]), (d_s, "REJECT", [r2b]), (d_r, "REJECT", d_r["reasons"]),
             (_dec("BAND_DEPENDENT", [r2m_c], band=band_w), "BAND_DEPENDENT", [r2m_c]),
             (_dec("MARGIN_DEPENDENT", [], margin=md_w), "MARGIN_DEPENDENT", []), (d_conv, "REJECT", [r2m_c]),
             (_dec("MARGIN_DEPENDENT", [], margin=md_ub), "MARGIN_DEPENDENT", [])]
    check("worlds: a why for every world and a world for every why, on each case",
          all(bool(W(*c)[0]) == bool(W(*c)[1]) and all(r in ROLES for r, _ in W(*c)[1])
              and bool(certified_reference_targets(*c)[0]) == bool(certified_reference_targets(*c)[1]) for c in cases))
    check("signatures: issue 1 and 2 on an under-fit R2b", signatures(_dec("REJECT", [r2b], best_conv=False),
                                                                       "REJECT", [r2b], ST_MIX) == [1, 2])
    check("signatures: issue 4 on an FC-001 R1", signatures(_dec("REJECT", [dict(rule="R1")],
                                                                 per_tag={"FC-001": 3.0, "FT-101": 1.0}),
                                                            "REJECT", [dict(rule="R1")], TR_VF) == [4])
    check("signatures: issue 6 on a failed band refit", 6 in signatures(_dec("BAND_DEPENDENT", [r2m_c], band=band),
                                                                       "BAND_DEPENDENT", [r2m_c], ST_DOL))
    surv = dict(status="done", fits_status="done", survives=True, best=dict(id="t", converged=True), incomplete=[])
    fl = [INC_FLAG + "the tight best world t has chi2_nu 1.400 > T_fit 1.25, while the documented best world's is "
          "1.100: a failed band refit"]
    check("signatures: issue 6 from the regrade's flags (a failed band refit at a lower T_fit)",
          6 in signatures(_dec("REJECT", [r2b], band=surv), "BAND_DEPENDENT", [r2b], ST_DRV, fl)
          and 6 not in signatures(_dec("REJECT", [r2b], band=surv), "REJECT", [r2b], ST_DRV, []))

    def draw(i, k, plant, d, rg=None, status="reproduces", rerun=None):
        return dict(id=i, k=k, plant=plant, decision_json=d, regrade=rg, regrade_status=status, rerun=rerun)

    def line(i, name, status="done", decision=None, reasons=(), attempt=1, t=1.25):
        x = dict(id=i, diagnostic=name, status=status, attempt=attempt, t_fit=t, version="0.1.0",
                 agentview_hash="hash1", commit="1a2b3c4")
        if decision:
            x["outcome"] = dict(decision=decision, reasons=list(reasons))
        return x

    def ok_rg(rec, dec, rs, flags=(), applied=1.25):
        return _line_like("x", rec, applied, regraded=(dec, rs, flags))

    recs = dict(k13504=_dec("REJECT", [r2b], best_conv=False), k13507=_dec("ACCEPT", []),
                k13512=_dec("REJECT", [r2m_c], intervals=iv_c), k13515=_dec("MARGIN_DEPENDENT", [], margin=md),
                k13502=_dec("REJECT", [r2b], best_conv=False, archetype="train"),
                k13510=_dec("ACCEPT", [], best_conv=True, archetype="train"))
    draws = [
        draw("cal/k13504", 13504, ST_MIX, recs["k13504"], ok_rg(recs["k13504"], "REJECT", [r2b])),
        draw("cal/k13507", 13507, ST_MIX, recs["k13507"], ok_rg(recs["k13507"], "ACCEPT", [])),
        draw("cal/k13512", 13512, ST_DRV, recs["k13512"], ok_rg(recs["k13512"], "REJECT", [r2m_c])),
        draw("cal/k13515", 13515, ST_DOL, recs["k13515"], ok_rg(recs["k13515"], "MARGIN_DEPENDENT", [])),
        draw("cal/k13502", 13502, TR_FIX, recs["k13502"], ok_rg(recs["k13502"], "REJECT", [r2b])),
        # an ACCEPT at 1.5 that the regrade at 1.25 turns into R1: read at 1.25
        draw("cal/k13510", 13510, TR_VF, recs["k13510"],
             ok_rg(recs["k13510"], "REJECT", [dict(rule="R1", detail="chi2_nu 1.3 > 1.25")])),
    ]
    diags = [
        line("cal/k13504", "continued_fit", decision="ACCEPT"),  # changes it: traces (station, mixed)
        line("cal/k13515", "continued_fit", status="unresolved", attempt=1),
        line("cal/k13515", "continued_fit", status="unresolved", attempt=2),  # not cleared (station, every pump DOL)
        line("cal/k13502", "continued_fit", decision="REJECT", reasons=["R2m"]),  # reason changed: stands
        line("cal/k13512", "pairs_all", decision="ACCEPT"),  # not pre-registered for this outcome: not read
    ]
    rows, vs = run(draws, diags, 1.25)
    check("mixed station FAIL on a traced R2b", vs[TYPES[1]]["verdict"] == "FAIL"
          and vs[TYPES[1]]["traced"] == ["cal/k13504"])
    check("all-drive station PASS (no diagnostic applies; an extra line is not read)",
          vs[TYPES[0]]["verdict"] == "PASS" and next(r for r in rows if r["id"] == "cal/k13512").get(
              "not_preregistered") == ["pairs_all"])
    check("all-DOL station NOT CLEARED after the rerun", vs[TYPES[2]]["verdict"] == "NOT CLEARED")
    check("fixed train PASS on a changed reason", vs[TYPES[3]]["verdict"] == "PASS" and next(
        r for r in rows if r["id"] == "cal/k13502")["reason_changed"] == ["continued_fit"])
    check("valve-flow train: the regrade's R1 is read, no diagnostic applies (converged, pairs off): PASS",
          vs[TYPES[4]]["verdict"] == "PASS"
          and next(r for r in rows if r["id"] == "cal/k13510")["decision"] == "REJECT")
    check("by P1's drive is reported on stations", vs[TYPES[1]]["by_p1_drive"]["P1 on a drive"]["traced"] == [
        "cal/k13504"])
    # a first unresolved attempt leaves the type NOT READ until its rerun; at the final check it is NOT CLEARED
    rows2, vs2 = run(draws, diags[:2], 1.25)
    check("NOT READ while a rerun is due", vs2[TYPES[2]]["verdict"] == "NOT READ"
          and vs2[TYPES[1]]["verdict"] == "FAIL" and vs2[TYPES[3]]["verdict"] == "NOT READ")
    _, vs2f = run(draws, diags[:2], 1.25, final=True)
    check("--final: a type still NOT READ is NOT CLEARED (excluded); FAIL stays FAIL",
          vs2f[TYPES[2]]["verdict"] == "NOT CLEARED" and vs2f[TYPES[3]]["verdict"] == "NOT CLEARED"
          and vs2f[TYPES[1]]["verdict"] == "FAIL")
    # new-defect outcomes fail their type without a diagnostic: R4 and ERROR with not-regradable lines, OUT_OF_SCOPE,
    # and NO_RECORD (no record, no line)
    r4 = _dec("REJECT", [dict(rule="R4", detail="CPU budget 2700 s exceeded")])
    er = dict(decision="ERROR", reasons=[dict(rule="ERROR", detail="ValueError: x")], version="0.1.0",
              agentview_hash="hash1", t_fit=dict(applied=1.5))
    oos = dict(decision="OUT_OF_SCOPE", reasons=[dict(rule="SCOPE", detail="x")], version="0.1.0",
               agentview_hash="hash1", t_fit=dict(applied=1.5))
    rows3, vs3 = run([draw("cal/k13520", 13520, ST_DRV, r4, _line_like("x", r4, 1.25), "not regradable"),
                      draw("cal/k13522", 13522, ST_MIX, er, _line_like("x", er, 1.25), "not regradable"),
                      draw("cal/k13523", 13523, ST_DOL, oos, _line_like("x", oos, 1.25), "not regradable"),
                      draw("cal/k13526", 13526, TR_FIX, dict(decision="NO_RECORD", reasons=[]), None, "no record")],
                     [], 1.25)
    check("R4, ERROR, OUT_OF_SCOPE and NO_RECORD on counted draws fail their types",
          [vs3[t]["verdict"] for t in TYPES] == ["FAIL", "FAIL", "FAIL", "FAIL", "NOT TESTED"]
          and all(r["new_defect"] for r in rows3))
    # refusals: a diagnostic at another T_fit, another version, another commit (the runner's 'commit'), or with another
    # agentview_hash than its record's
    # the runner's lines carry 'base': the record read and its outcome (check_base)
    rp = os.path.abspath(os.path.join("cal", "cal__k13504", "decision.json"))
    ok_line = dict(line("cal/k13504", "continued_fit", decision="ACCEPT"),
                   base=dict(record=rp.replace("\\", "/"), decision="REJECT", reasons=["R2b"]))
    no_base = {k: v for k, v in ok_line.items() if k != "base"}
    fail1 = dict(ok_line, status="failed", outcome=None)
    ok2 = dict(ok_line, attempt=2)
    ex_c = dict(version="0.1.0", agentview_hash="hash1", commit="1a2b3c4d5e6f")
    d0 = draws[0]
    for name, ls, ex, dr in (
            ("another T_fit", [dict(ok_line, t_fit=1.5)], ex_c, d0),
            ("another version", [dict(ok_line, version="zzz")], ex_c, d0),
            ("another commit (the line's 'commit')", [dict(ok_line, commit="9f9f9f9")], ex_c, d0),
            ("a line without a commit", [{k: v for k, v in ok_line.items() if k != "commit"}], ex_c, d0),
            ("a line whose agentview_hash is not its record's", [dict(ok_line, agentview_hash="hash2")],
             dict(commit="1a2b3c4"), d0),
            # every attempt is checked, not only the final one (with the runner at 229a6b0 and 69bab8b)
            ("attempt 1 at another commit beside a frozen attempt 2", [dict(fail1, commit="9f9f9f9"), ok2], ex_c, d0),
            ("attempt 1 at another T_fit beside an attempt 2", [dict(fail1, t_fit=1.5), ok2], {}, d0),
            ("attempt 1 at another version beside an attempt 2", [dict(fail1, version="zzz"), ok2], ex_c, d0),
            ("an attempt 2 without an attempt 1", [ok2], {}, d0),
            ("an attempt 2 after an attempt 1 that finished", [ok_line, ok2], {}, d0),
            ("two lines for one attempt", [fail1, ok_line], {}, d0),
            ("an attempt 3", [fail1, dict(ok_line, attempt=3)], {}, d0),
            # each line rests on the record read
            ("a line whose base decision is not this reading's",
             [dict(ok_line, base=dict(ok_line["base"], decision="BAND_DEPENDENT"))], {}, d0),
            ("a line whose base rules are not this reading's",
             [dict(ok_line, base=dict(ok_line["base"], reasons=["R2m"]))], {}, d0),
            ("with --expect-commit, a line without base", [no_base], ex_c, d0),
            ("a line that rests on another record", [ok_line], {},
             dict(d0, record_path=os.path.join("cal-old", "cal__k13504", "decision.json")))):
        try:
            run([dr], ls, 1.25, expect=ex)
            check(f"refused: {name}", False)
        except Refused:
            check(f"refused: {name}", True)
    rows_c, _ = run([dict(d0, record_path=rp)], [ok_line], 1.25, expect=ex_c)
    check("the commit check: the line's short commit names the frozen commit (a prefix); 'version' names none",
          rows_c[0]["traced"] and same_commit("1a2b3c4", "1A2B3C4D5E6F") and not same_commit("unknown", "unknown")
          and not same_commit("0.1.0", "0.1.0") and not same_commit("1a2b3c4", "1a2b3c5"))
    rows_c, _ = run([dict(d0, record_path=rp.replace("\\", "/"))], [fail1, ok2], 1.25, expect=ex_c)
    check("an attempt 2 after a failed attempt 1, both at the frozen commit and on the record read: attempt 2 is read",
          rows_c[0]["traced"] and rows_c[0]["results"]["continued_fit"]["attempt"] == 2)
    rows_c, _ = run([d0], [no_base], 1.25)
    check("a line without base, without --expect-commit (a hand-made line): read", rows_c[0]["traced"])
    # NEEDS_RERUN without its rerun leaves the type NOT READ; with it, the rerun's own record is read
    nr_rec = _dec("REJECT", [dict(rule="R1", detail="chi2_nu 1.7 > 1.5"), r2b], best_conv=True)
    nr = draw("cal/k13523", 13523, ST_MIX, nr_rec, _line_like("x", nr_rec, 2.0, regraded=("NEEDS_RERUN", [r2b])))
    _, v4 = run([nr], [], 2.0)
    acc = dict(_dec("ACCEPT", []), fit_check=dict(T_fit=2.0, per_tag={}), t_fit=dict(applied=2.0))
    _, v5 = run([dict(nr, rerun=acc)], [], 2.0)
    bd_band = dict(status="incomplete", fits_status="done", best=dict(id="t", converged=False, stop="no decrease"),
                   incomplete=["... a failed band refit"])
    bd = dict(_dec("BAND_DEPENDENT", [r2b], band=bd_band), fit_check=dict(T_fit=2.0, per_tag={}),
              t_fit=dict(applied=2.0))
    rows6, _ = run([dict(nr, rerun=bd)], [], 2.0)
    check("NEEDS_RERUN: NOT READ, then the rerun's ACCEPT is not read (PASS), and a rerun's band check decides "
          "which diagnostics apply", v4[TYPES[1]]["verdict"] == "NOT READ" and v5[TYPES[1]]["verdict"] == "PASS"
          and "the band check's tight best t" in rows6[0]["applicable"].get("continued_fit", ""))
    # a line that does not reproduce its record: a tool defect, treated as NEEDS_RERUN
    nrep = draw("cal/k13504", 13504, ST_MIX, recs["k13504"],
                _line_like("x", recs["k13504"], 1.25, regraded=("ACCEPT", []), reproduces=False),
                "does not reproduce")
    rows7, v7 = run([nrep], [], 1.25)
    check("a line that does not reproduce: NOT READ until decided again, reported as a tool defect",
          v7[TYPES[1]]["verdict"] == "NOT READ" and rows7[0]["tool_defect"] is not None)
    try:
        run([dict(draws[0], rerun=acc)], [], 1.25)
        check("refused: a rerun outcome for a draw that needs none", False)
    except Refused:
        check("refused: a rerun outcome for a draw that needs none", True)
    return bad


def _selftest_files():
    """The file layer: a fake calibration folder in a temporary folder (tempfile.mkdtemp), removed afterwards. Its
    regrade lines are built with the keys avmin_regrade.py writes."""
    bad = 0

    def check(name, cond):
        nonlocal bad
        bad += not cond
        print("ok " if cond else "BAD", "files:", name)

    def refused(f):
        try:
            f()
            return False
        except Refused:
            return True

    tmp = tempfile.mkdtemp(prefix="precondition_selftest_")
    try:
        cal = os.path.join(tmp, "runs", "cal-fake")
        os.makedirs(cal)
        ks = (13502, 13504, 13507, 13510, 13512)
        ids = [f"cal/k{k}" for k in ks]
        with open(os.path.join(cal, "walk.json"), "w", encoding="utf-8") as fh:
            json.dump(dict(start=13500, n=len(ids), complete=True, ids=ids, counted=list(ks)), fh)
        recs = {"cal/k13502": _dec("ACCEPT", [], archetype="train"),
                "cal/k13504": _dec("REJECT", [dict(rule="R2b", detail="x")], best_conv=False),
                "cal/k13507": _dec("REJECT", [dict(rule="R4", detail="CPU budget 2700 s exceeded")]),
                "cal/k13510": _dec("REJECT", [dict(rule="R1", detail="chi2_nu 1.7 > 1.5"),
                                              dict(rule="R2b", detail="x")], archetype="train"),
                "cal/k13512": None}  # NO_RECORD: the decide wrote no decision.json
        plants = {"cal/k13502": TR_FIX, "cal/k13504": ST_MIX, "cal/k13507": ST_DRV, "cal/k13510": TR_VF,
                  "cal/k13512": ST_DOL}
        lines = []
        with open(os.path.join(cal, "results.jsonl"), "w", encoding="utf-8") as fh:
            for i in ids:
                rec = recs[i]
                row = dict(id=i, k=int(i[5:]), plant=plants[i], decision="NO_RECORD" if rec is None else rec[
                    "decision"])
                fh.write(json.dumps(row) + "\n")
                os.makedirs(os.path.join(cal, i.replace("/", "__")))
                if rec is None:
                    continue
                p = os.path.join(cal, i.replace("/", "__"), "decision.json")
                with open(p, "w", encoding="utf-8") as g:
                    json.dump(rec, g)
                if "R4" in _rules(rec["reasons"]):
                    lines.append(_line_like(p, rec, 2.0, item_id=i, k=int(i[5:])))
                elif "R1" in _rules(rec["reasons"]):  # T_fit 2: R1 goes, the R2b needs a band check not in the record
                    lines.append(_line_like(p, rec, 2.0, regraded=("NEEDS_RERUN", [dict(rule="R2b", detail="x")]),
                                            item_id=i, k=int(i[5:])))
                else:
                    lines.append(_line_like(p, rec, 2.0, regraded=(rec["decision"], rec["reasons"]), item_id=i,
                                            k=int(i[5:])))
        rg = os.path.join(tmp, "regrade.jsonl")
        with open(rg, "w", encoding="utf-8") as fh:
            fh.writelines(json.dumps(x) + "\n" for x in lines)
        dg = os.path.join(tmp, "diagnostics.jsonl")
        dline = dict(id="cal/k13504", diagnostic="continued_fit", status="done", attempt=1, t_fit=2.0,
                     version="0.1.0", agentview_hash="hash1", commit="1a2b3c4",
                     outcome=dict(decision="REJECT", reasons=["R2b"]),
                     base=dict(record=os.path.join(cal, "cal__k13504", "decision.json").replace("\\", "/"),
                               decision="REJECT", reasons=["R2b"]))
        with open(dg, "w", encoding="utf-8") as fh:
            fh.write(json.dumps(dline) + "\n")
        ex = dict(version="0.1.0", agentview_hash="hash1", commit="1a2b3c4")
        draws = load_calibration(cal, rg, 2.0, 13500, len(ids), expect=ex)
        rows, vs = run(draws, _jsonl(dg), 2.0, ex)
        check("R4 (not regradable), NO_RECORD (no record, no line), a NEEDS_RERUN without its rerun",
              vs[TYPES[0]]["verdict"] == "FAIL" and vs[TYPES[2]]["verdict"] == "FAIL"
              and vs[TYPES[4]]["verdict"] == "NOT READ" and vs[TYPES[1]]["verdict"] == "PASS"
              and vs[TYPES[3]]["verdict"] == "PASS" and len(rows) == len(ids))
        other = dict(dline, base=dict(dline["base"], record=os.path.join(tmp, "runs", "cal-old", "cal__k13504",
                                                                         "decision.json")))
        check("a line that rests on another calibration folder's record is refused",
              refused(lambda: run(draws, [other], 2.0, ex)))
        # the redecided draw: its record at T_fit 2, at the frozen version and agentview_hash
        rr_dir = os.path.join(tmp, "rerun", "cal__k13510")
        os.makedirs(rr_dir)
        rr_p = os.path.join(rr_dir, "decision.json")
        with open(rr_p, "w", encoding="utf-8") as fh:
            json.dump(dict(_dec("ACCEPT", [], archetype="train"), fit_check=dict(T_fit=2.0, per_tag={}),
                           t_fit=dict(applied=2.0)), fh)
        rro = os.path.join(tmp, "rerun.jsonl")
        rr_line = dict(id="cal/k13510", decision_json=rr_p, t_fit=2.0, version="0.1.0", agentview_hash="hash1",
                       commit="1a2b3c4")
        with open(rro, "w", encoding="utf-8") as fh:
            fh.write(json.dumps(rr_line) + "\n")
        draws = load_calibration(cal, rg, 2.0, 13500, len(ids), rerun_path=rro, expect=ex)
        rows, vs = run(draws, _jsonl(dg), 2.0)
        check("the rerun's record replaces the NEEDS_RERUN draw's", vs[TYPES[4]]["verdict"] == "PASS"
              and next(r for r in rows if r["id"] == "cal/k13510")["decision"] == "ACCEPT")
        bad_rr = os.path.join(tmp, "rerun_bad.jsonl")

        def rerun_with(line, expect):
            with open(bad_rr, "w", encoding="utf-8") as fh:
                fh.write(json.dumps(line) + "\n")
            return lambda: load_calibration(cal, rg, 2.0, 13500, len(ids), rerun_path=bad_rr, expect=expect)

        check("a rerun at another version is refused", refused(rerun_with(dict(rr_line, version="zzz"), ex)))
        # R4 (the owner's session, 2026-10-18): the rerun file's lines carry 'commit', checked as the diagnostics'
        no_commit = {k: v for k, v in rr_line.items() if k != "commit"}
        check("R4: a rerun line without a commit is refused, with --expect-commit and without",
              refused(rerun_with(no_commit, ex)) and refused(rerun_with(no_commit, {})))
        check("R4: a rerun line at another commit is refused (--expect-commit)",
              refused(rerun_with(dict(rr_line, commit="9f9f9f9"), ex)))
        check("R4: a rerun line whose commit is not a git commit name is refused, also without --expect-commit",
              refused(rerun_with(dict(rr_line, commit="0.1.0"), {})) and refused(rerun_with(dict(rr_line, commit=None),
                                                                                             {})))
        ok_draws = [rerun_with(dict(rr_line, commit="1A2B3C4"), dict(ex, commit="1a2b3c4d5e6f"))(),
                    rerun_with(dict(rr_line, commit="9f9f9f9"), {})()]
        check("R4: a rerun line whose short commit names the frozen commit is read; without --expect-commit any "
              "commit name is", all(next(x for x in ds if x["id"] == "cal/k13510")["rerun"]["decision"] == "ACCEPT"
                                    for ds in ok_draws))
        check("another N is refused", refused(lambda: load_calibration(cal, rg, 2.0, 13500, 30)))
        check("a regrade at another T_fit is refused", refused(lambda: load_calibration(cal, rg, 1.25, 13500,
                                                                                         len(ids))))
        # a not-regradable line for a record that is regradable (an ACCEPT) is refused
        bad_lines = [dict(x) for x in lines]
        for x in bad_lines:
            if x["id"] == "cal/k13502":
                x.update(reproduces=None, regraded=None)
        rg2 = os.path.join(tmp, "regrade_bad.jsonl")
        with open(rg2, "w", encoding="utf-8") as fh:
            fh.writelines(json.dumps(x) + "\n" for x in bad_lines)
        check("a not-regradable line on an ACCEPT record is refused",
              refused(lambda: load_calibration(cal, rg2, 2.0, 13500, len(ids))))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return bad


def selftest():
    bad = _selftest_core() + _selftest_files()
    print(f"selftest: {'ok' if not bad else f'{bad} failures'}")
    return bad


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--cal", default=None, help="the calibration run folder")
    ap.add_argument("--dev-runs", default=None, help="a glob of development run folders (the regression check)")
    ap.add_argument("--regrade", default=None, help="regrade.jsonl of avmin_regrade.py --t-fit <T_fit>")
    ap.add_argument("--t-fit", type=float, default=None, help="the calibrated T_fit")
    ap.add_argument("--diagnostics", default=None, help="diagnostics.jsonl")
    ap.add_argument("--rerun-outcomes", default=None,
                    help="one line per NEEDS_RERUN draw: {id, decision_json, t_fit, version, agentview_hash, commit}")
    ap.add_argument("--final", action="store_true", help="the final check (Sat Oct 24, 12:00Z): NOT READ is NOT "
                                                         "CLEARED")
    ap.add_argument("--bundles", default="D:/worldparts-data/avmin/bundles/calib",
                    help="--dev-runs only: where k<k>/r1/tables/pump_sets.csv gives a draw's drives")
    ap.add_argument("--expect-start", type=int, default=13500)
    ap.add_argument("--expect-n", type=int, default=30)
    ap.add_argument("--expect-version", default=None,
                    help="agentview's __version__ ('0.1.0'), in decision.json and the lines' 'version' (not a commit)")
    ap.add_argument("--expect-commit", default=None,
                    help="the frozen commit, which avmin_diagnostics.py and the redecided draws' decides ran at: each "
                         "diagnostics line's 'commit' (and its agentview_hash must be its record's), and each rerun "
                         "line's 'commit'")
    ap.add_argument("--expect-agentview-hash", default=None)
    ap.add_argument("--json", action="store_true", help="print the rows and verdicts as JSON")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return 1 if selftest() else 0
    if (a.cal is None) == (a.dev_runs is None) or a.t_fit is None or a.regrade is None:
        ap.error("give --cal or --dev-runs, with --regrade and --t-fit")
    expect = dict(version=a.expect_version, agentview_hash=a.expect_agentview_hash, commit=a.expect_commit)
    try:
        if a.cal:
            draws = load_calibration(a.cal, a.regrade, a.t_fit, a.expect_start, a.expect_n, a.rerun_outcomes, expect)
        else:
            draws = load_dev(a.dev_runs, a.regrade, a.t_fit, a.rerun_outcomes, expect, a.bundles)
        diag = _jsonl(a.diagnostics) if a.diagnostics else []
        rows, vs = run(draws, diag, a.t_fit, expect, final=a.final)
    except Refused as e:
        print(f"precondition_read: refused: {e}", file=sys.stderr)
        return 1
    if a.json:
        print(json.dumps(dict(development=bool(a.dev_runs), t_fit=a.t_fit, final=a.final, rows=rows, verdicts=vs),
                         indent=1, default=str))
    else:
        print(report(rows, vs, a.t_fit, development=bool(a.dev_runs), final=a.final))
    return 2 if any(v["verdict"] == "NOT READ" for v in vs.values()) else 0


if __name__ == "__main__":
    sys.exit(main())
