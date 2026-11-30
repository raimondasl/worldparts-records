"""Regrade AV-min's saved decisions against another magnitude tolerance, without rerunning AV-min (AVMIN.md sections
14 and 17i; build 5, part a). DEVELOPMENT ONLY; nothing here is a reported result.

AV-min opens the gold once, at step 8, after every fit; the fits, the class tables and every reading's best world are
gold-blind (AVMIN.md section 13, test 5). So the rules can be re-applied to a saved decision.json under another gold
tol: every reading's grade (agentview.decide.grade.grade, the same function decide uses), then the reasons (R1 and R3
kept as recorded, since they do not read the gold; R2 regraded, with build 4's F4 fields), the decision, the flags and
the unlogged-input reading, as decide.pipeline.rules writes them. Given the record's own gold, the regrade must
reproduce the record exactly; each line says whether it does ('reproduces', and 'reproduce_diff' when not).

The new tol of a draw comes, in this order, from
* --tol K:FAULT=TOL (explicit values; tol source 'explicit');
* a gate run named with --gate-run (for its own draw) or, unless --no-gate-lookup, found by the harness's lookup
  (avmin_harness.with_gate_tol: a finished gate run of the same draw, checked against decision.json's bundle_sha256
  and gold); tol source 'gate';
* otherwise the record's own gold (tol source 'record': the line only checks the reproduction).

T_fit (owner decision OD8b, 2026-10-17): R1's threshold is a grading setting. --t-fit T re-applies R1 at T to every
record from its recorded statistic (decision.json 'fit_check': the pooled chi2_nu of the primary reading's best world),
with no refit, and then every rule after it as decide does: the reasons, whether the band check is needed (decide's
needs_band_check; a regraded rejection whose check the record does not hold gives NEEDS_RERUN, as under a new gold),
the outcome, the flags, the unlogged-input reading and 'fit_check' itself; on a line with a gate tol, the floor
reading too (avmin_harness.floor_reading at the same T_fit). Without --t-fit each record is regraded at its own T_fit
('fit_check' T_fit; build 5's records: 1.5), and the regrade at a record's own T_fit and gold reproduces the record
byte for byte. A regrade to a lower T_fit is a decide at it byte for byte (R1 rejects, so no band check is needed); to
a higher one it is a decide at it in the decision, reasons, flags and detail, and its band check is decide's but for
cpu_s (0.0: the regrade fits nothing) when none is needed, else NEEDS_RERUN. The calibration sets T_fit this way, with
no code and no agentview_hash change.

Output: one JSON line per draw, printed and written to D:/worldparts-data/avmin/regrade/<name>/regrade.jsonl, and a
short summary.md beside it. Writes only under D:/worldparts-data/avmin/.

    $PY -P research/avmin_regrade.py --name <name> --runs "D:/worldparts-data/avmin/runs/b4-fresh2-20261010-k*"
        [--gate-run full-20261010-k13104 ...] [--no-gate-lookup] [--tol 13104:wrong_impeller_or_trim=2.42 ...]
        [--t-fit 1.25]
"""

from __future__ import annotations

import os

for _v in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import argparse  # noqa: E402
import glob  # noqa: E402
import json  # noqa: E402
import re  # noqa: E402
import sys  # noqa: E402
import time  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import avmin_harness as H  # noqa: E402

READINGS_ORDER = ("narrow/ticket", "narrow/labeller")  # the flags of narrow readings, in rules()'s order
R2B_FLAG = "R2b from a best world that did not converge"
GOLD_FREE_RULES = ("R1", "R3")  # reasons that do not read the gold


def _num(x):
    """A number as decision.json writes it (a non-finite float is a string)."""
    if isinstance(x, str):
        try:
            return float(x)
        except ValueError:
            return x
    return x


def _mags(m):
    return {k: _num(v) for k, v in (m or {}).items()}


def is_documented(rec):
    """Whether a record was decided by H3b's rules (the documented setting primary: decision.json 'primary')."""
    return str(((rec or {}).get("primary") or {}).get("rules", "")).startswith("h3b")


def record_t_fit(rec):
    """The T_fit a record's R1 applied (decision.json 'fit_check' T_fit, else 't_fit' applied; a record with neither
    applied the search's constant T_FIT)."""
    from agentview.fit.search import T_FIT

    t = ((rec or {}).get("fit_check") or {}).get("T_fit")
    if t is None:
        t = ((rec or {}).get("t_fit") or {}).get("applied")
    return T_FIT if t is None else float(_num(t))


def _same(a, b):
    from agentview.decide.pipeline import _jsonable

    return json.dumps(_jsonable(a), sort_keys=True) == json.dumps(_jsonable(b), sort_keys=True)


def _regraded_readings(rec, gold):
    """Every reading of an H3b record regraded under ``gold``: at its best world, then, on a reading that carries
    'graded_world' (owner decision of 2026-10-17, (a): the readings of the primary setting), at the world the record
    graded (decide.pipeline.apply_graded: gold-blind, so the record's choice holds under any gold). A record made
    before the rule has no 'graded_world' and is graded at its best world, as its decide did."""
    from agentview.decide.grade import grade
    from agentview.decide.pipeline import apply_graded, undetermined_of

    out = json.loads(json.dumps(rec.get("readings") or {}))
    for entry in out.values():
        if entry.get("graded") is False:  # build 4 (F3): not graded, whatever the gold
            continue
        b = entry["best"]
        und = undetermined_of(entry.get("magnitude_intervals"))
        entry["grade"] = grade(tuple(b["cls"]), _mags(b.get("mags")), gold, undetermined=und)
        entry.pop("best_world_grade", None)
        if entry.get("graded_world") is not None:
            apply_graded(entry, gold)
    return out


def band_from_record(rec, gold, reasons, prim, margin, t_fit=None):
    """The band check a regraded rejection needs, from the record. The need is recomputed from the regraded reasons
    (decide.band.behind_rejection and band_need, decide's own pure functions, on the record's best world, the world
    R3's delta chi2 rests on and R2m's profile points; review of the H3b build, 2026-10-17: a recorded check was
    reused whatever worlds stood behind the regraded rejection):
    * no world behind it lies off the second-answer band: 'not needed', the rejection stands;
    * under the trigger 'df', worlds inside the band by delta f but off print: 'slip-dependent' (band-dependent);
      either way the record's own check is kept when it holds that status for the same worlds (so a regrade at the
      record's own gold and T_fit gives its band check byte for byte); otherwise it is decide's own record of these
      worlds (decide.band.band_unneeded) with cpu_s 0.0, since the regrade fits nothing (review of the follow-up,
      2026-10-17: it was a record of the regrade's own, without decide's 'rule'). So a regrade to a higher T_fit
      gives decide's band check but for its cpu_s;
    * otherwise a check the record holds is regraded under the gold (decide.pipeline.band_outcome: the tight table is
      gold-blind). When the regraded tight best's names match the gold but the record holds no intervals at the band
      (the decide profiled it only when its names matched the record's gold), R2m at the band cannot be read:
      needs_rerun. A check the record does not hold is 'not in the record': needs_rerun. Its 'why' names the cause:
      R1 at the record's T_fit, when the record's reasons hold R1 (the rejection rests on R2 or R3 alone at a higher
      T_fit, OD8b), else the record's gold. Either way the outcome is NEEDS_RERUN, never a REJECT.
    ``t_fit``: R1's T_fit (the record's own when None); band_outcome reads it too (A6 fixes, 2026-10-17: a tight best
    world with chi2_nu above it is a failed band refit, and the check incomplete). A check recorded before the A6 fixes
    has no 'primary_chi2_nu': the primary reading's chi2_nu stands in (review of the A6 fixes: the reason printed
    '-'). Such a record is not reproduced by this regrade where it holds a band check (the A6 fixes changed the
    band check's flags and outcome_detail, and their grade can change its outcome): compare runs record against
    record."""
    from agentview.decide.band import band_half_width, band_need, band_unneeded, behind_rejection
    from agentview.decide.pipeline import band_outcome

    t = record_t_fit(rec) if t_fit is None else float(t_fit)

    half = band_half_width()
    psetting = (rec.get("primary") or {}).get("setting")
    behind = behind_rejection(prim.get("best") or {}, margin, reasons, rec.get("magnitude_interval"), psetting,
                              prim.get("graded_world"))
    old = rec.get("band_check") or {}
    need = band_need(behind, half, old.get("trigger"))
    if not need["needed"]:
        st = "slip-dependent" if need["slip_dependent"] else "not needed"
        if old.get("status") == st and _same(old.get("behind"), behind) and _same(old.get("need"), need):
            bc = json.loads(json.dumps(old))  # the decide's own record of these worlds
        else:
            bc = band_unneeded(behind, need, half)
            bc["cpu_s"] = 0.0  # the regrade fits nothing
        bc.update(band_outcome(bc, gold, t))
        return bc
    bc = json.loads(json.dumps(old))
    if bc.get("status") in ("done", "incomplete"):
        if "primary_chi2_nu" not in bc:  # a record made before the A6 fixes: the primary reading's own (review)
            bc["primary_chi2_nu"] = prim.get("chi2_nu")
        bc.update(band_outcome(bc, gold, t))
        b = bc.get("best") or {}
        names = tuple(sorted(c for c in b.get("cls") or [] if c != "no_fault"))
        if (bc.get("status") == "done" and gold.get("label") == "identified"
                and names == tuple(sorted(gold.get("faults") or ())) and not bc.get("best_profiled")):
            bc.update(needs_rerun=True, why="regrade: the tight best's names match the gold, but the record holds no "
                                            "magnitude intervals at the band (R2m there cannot be read): a rerun is "
                                            "needed")
        return bc
    if any(r.get("rule") == "R1" for r in rec.get("reasons") or []):
        cause = f"R1 fired at the record's T_fit {record_t_fit(rec)}"
    else:
        cause = "not needed for the record's gold"
    return dict(status="not in the record", band_hz=half, survives=None, trigger=need["trigger"], behind=behind,
                need=need, off_band=need["off_band"], off_print=need["off_print"],
                why=f"the decide did not run the check ({cause}): a rerun is needed")


def regrade_documented(rec, gold, t_fit=None):
    """H3b's rules (decide.pipeline.rules_documented) on a record's readings under ``gold``: R1 at ``t_fit`` (OD8b; the
    record's own T_fit when None) from the recorded chi2_nu, and the margin (OD2 (c)), gold-blind and kept; R2 is
    regraded, at the world the record's primary reading graded (its 'graded_world', gold-blind: owner decision of
    2026-10-17, (a); _regraded_readings; a record made before has none, and its best world is graded, as its decide
    did); the band check is regraded from the record (band_from_record) when the reasons need one, and is
    decide's 'not run' when they do not; the outcome, the censor mark, the flags and the fit check are decide's own
    functions."""
    from agentview.decide.pipeline import (
        _jsonable,
        band_not_run,
        documented_flags,
        documented_outcome,
        documented_reasons,
        fit_check_record,
        needs_band_check,
    )

    t = record_t_fit(rec) if t_fit is None else float(t_fit)
    key = rec["primary"]["reading"]
    out = _regraded_readings(rec, gold)
    prim = out[key]
    margin = rec.get("margin") or prim.get("margin") or {}
    reasons = documented_reasons(prim, margin, t)
    band = band_from_record(rec, gold, reasons, prim, margin, t) if needs_band_check(reasons) else band_not_run()
    censor = rec.get("censor")
    oc = documented_outcome(reasons, band, margin, censor)
    flags = documented_flags(out, key, margin, band, oc["decision"], reasons, rec["primary"]["setting"], censor,
                             rec.get("continued_fits"))
    ur = rec.get("unlogged_input_reading")
    if ur is not None:
        ur = dict(ur, decision="REJECT" if ur.get("profiled") else oc["decision"])
    return dict(readings=out, reasons=reasons, decision=oc["decision"], flags=flags, unlogged_input_reading=ur,
                outcome_detail=oc["detail"], censored=oc["censored"], band_check=band,
                fit_check=_jsonable(fit_check_record(prim, key, t)), needs_rerun=oc["decision"] == "NEEDS_RERUN")


def regrade_record(rec, gold, t_fit=None):
    """The outcome rules() gives for this record's readings under ``gold`` and R1 at ``t_fit`` (OD8b; None: the
    record's own T_fit): dict(readings, reasons, decision, flags, unlogged_input_reading, fit_check), or None when the
    record has no readings to regrade (R0, R4, ERROR, OUT_OF_SCOPE) or the gold is out of scope. Mirrors
    agentview.decide.pipeline.rules after the class tables (build 4), with its own R2 reasons (r2_reasons) and interval
    flags (build 5, part b: R2m from the record's magnitude intervals). A record decided by H3b's rules (the documented
    setting primary) is regraded by regrade_documented. A build 5 record keeps its recorded R1 unless ``t_fit`` is
    given; then R1 is decide's r1_reasons at that value (at 1.5, its own, the recorded reason)."""
    from agentview.decide.grade import grade
    from agentview.decide.pipeline import OUTCOMES

    if t_fit is not None and float(t_fit) == record_t_fit(rec):
        t_fit = None  # the record's own T_fit: the regrade is the one without --t-fit, byte for byte
    if is_documented(rec):
        if rec.get("decision") not in OUTCOMES or rec["primary"].get("reading") not in (rec.get("readings") or {}):
            return None
        if gold.get("label") == "ambiguous":
            return None
        g = json.loads(json.dumps(gold))
        g.setdefault("magnitudes", {})
        return regrade_documented(rec, g, t_fit)
    from agentview.decide.pipeline import _jsonable, fit_check_record, r1_reasons, r2_reasons, undetermined_of
    from agentview.fit.interval import interval_flags
    from agentview.fit.search import MARGIN

    readings = rec.get("readings") or {}
    if rec.get("decision") not in ("ACCEPT", "REJECT") or "wide/ticket" not in readings:
        return None
    if gold.get("label") == "ambiguous":
        return None
    gold = json.loads(json.dumps(gold))
    gold.setdefault("magnitudes", {})
    out = json.loads(json.dumps(readings))
    for entry in out.values():
        if entry.get("graded") is False:  # build 4 (F3): not graded, whatever the gold
            continue
        b = entry["best"]
        # build 5 (b): a reading with magnitude intervals is graded with them (R2m before R2b); W does not read the gold
        und = undetermined_of(entry.get("magnitude_intervals"))
        entry["grade"] = grade(tuple(b["cls"]), _mags(b.get("mags")), gold, undetermined=und)
    prim = out["wide/ticket"]
    b4 = "magnitude_kind" in prim  # build 4 (F4) fields; an older record has none
    old = rec.get("reasons") or []
    t = record_t_fit(rec) if t_fit is None else float(t_fit)
    # OD8b: R1 at a given T_fit is decide's own rule on the recorded chi2_nu; without one, as recorded (build 5's code)
    reasons = [r for r in old if r.get("rule") == "R1"] if t_fit is None else r1_reasons(prim, t)
    reasons += r2_reasons(prim)  # decide's own code: R2a, R2m (build 5), R2b with F4's fields where the record has them
    reasons += [r for r in old if r.get("rule") == "R3"]
    decision = "REJECT" if reasons else "ACCEPT"
    flags = []
    kind = prim.get("dchi2_kind")
    if kind != "exact":
        flags.append(f"delta chi2 to the nearest other class is {kind}")
    dchi = _num(prim.get("dchi2"))
    near = prim.get("competitor") is not None and dchi is not None and dchi <= MARGIN["ln10"]
    if decision == "ACCEPT" and near and kind != "exact":
        flags.append("ACCEPT with the nearest other class within ln 10 and not converged: a hidden R3 is possible")
    if b4 and any(r["rule"] == "R2b" for r in reasons) and prim["magnitude_kind"] != "exact":
        flags.append(f"{R2B_FLAG} ({prim['magnitude_kind']}): its magnitudes are where that fit stopped")
    flags += interval_flags((prim.get("magnitude_intervals") or {}).get("magnitudes"))  # build 5 (b)
    for key in READINGS_ORDER:
        nr = out.get(key)
        if nr is not None and nr.get("graded") is False:
            flags.append(f"{key} reading not graded: " + ", ".join(
                f"{u['id']} stopped {_num(u['gap']):.1f} above its wide world" for u in nr["unresolved"])
                + " without converging, and could change it (F3)")
    ur = rec.get("unlogged_input_reading")
    if ur is not None:
        ur = dict(ur, decision="REJECT" if ur.get("profiled") else decision)
    fc = rec.get("fit_check") if t_fit is None else _jsonable(fit_check_record(prim, "wide/ticket", t))
    return dict(readings=out, reasons=reasons, decision=decision, flags=flags, unlogged_input_reading=ur, fit_check=fc)


def differences(rec, rg):
    """Where a regrade differs from a record (empty: the record is reproduced)."""
    if rg is None:
        return ["not regradable"]
    diff = []
    for k in ("decision", "reasons", "flags", "unlogged_input_reading"):
        if json.dumps(rec.get(k), sort_keys=True) != json.dumps(rg.get(k), sort_keys=True):
            diff.append(k)
    if is_documented(rec):  # H3b: the outcome's own fields
        for k in ("outcome_detail", "censored"):
            if json.dumps(rec.get(k), sort_keys=True) != json.dumps(rg.get(k), sort_keys=True):
                diff.append(k)
        for k in ("survives", "tight_outcome"):
            if (rec.get("band_check") or {}).get(k) != (rg.get("band_check") or {}).get(k):
                diff.append(f"band_check.{k}")
    rd = rec.get("readings") or {}
    for key in sorted(set(rd) | set(rg["readings"])):
        a = (rd.get(key) or {}).get("grade")
        b = (rg["readings"].get(key) or {}).get("grade")
        if json.dumps(a, sort_keys=True) != json.dumps(b, sort_keys=True):
            diff.append(f"readings.{key}.grade")
    return diff


def parse_tols(items):
    """['13104:wrong_impeller_or_trim=2.42', ...] -> {13104: {'wrong_impeller_or_trim': 2.42}}."""
    out = {}
    for s in items or ():
        m = re.fullmatch(r"k?(\d+):([\w@-]+)=([0-9.eE+-]+)", s.strip())
        if not m:
            raise SystemExit(f"--tol {s!r}: expected K:FAULT=TOL, e.g. 13104:wrong_impeller_or_trim=2.42")
        out.setdefault(int(m.group(1)), {})[m.group(2)] = float(m.group(3))
    return out


def new_gold(rec, k, tols, gate_runs, lookup):
    """(gold, tol dict) for draw k: explicit --tol values, else a gate run's tol (named or looked up), else the
    record's gold."""
    gold = json.loads(json.dumps(rec.get("gold") or {}))
    if k in tols:
        for f, t in tols[k].items():
            if f not in gold.get("magnitudes", {}):
                raise SystemExit(f"--tol k{k}: {f} is not a magnitude of the gold {sorted(gold.get('magnitudes', {}))}")
            gold["magnitudes"][f]["tol"] = t
        gold["tol_source"] = "explicit"
        return gold, dict(source="explicit", values=tols[k])
    g2, info = H.with_gate_tol(gold, k, rec.get("bundle_sha256") or {}, None, gate_runs, lookup)
    if g2.get("tol_source") == "gate" and (g2.get("gate") or {}).get("tol"):
        return g2, dict(source="gate", gate=g2["gate"], lookup=info)
    return g2, dict(source="record", gate=g2.get("gate"), lookup=info)


def misses(rec, gold_old, gold_new):
    """The primary reading's miss on each graded gold magnitude, against both tols (the grading rule: |m - v| <= tol,
    as agentview.decide.grade, with its 1e-12), at the world it graded: its best world, or (owner decision of
    2026-10-17, (a)) the lower world of the best world's class the record's 'graded_world' names, with 'world' saying
    which; since build 5 (b) also its W and whether it is determinable from the agent's view (null: no interval in the
    record)."""
    prim = (rec.get("readings") or {}).get(H.primary_reading(rec)) or {}
    best = prim.get("best") or {}
    ivm = (prim.get("magnitude_intervals") or {}).get("magnitudes") or {}
    gw = prim.get("graded_world") or {}
    lower = isinstance(_num(gw.get("below")), (int, float)) and _num(gw.get("below")) > 0.0
    mags = _mags(gw.get("mags") if lower else best.get("mags"))
    world = gw.get("id") if lower else best.get("id")
    out = {}
    for f in H.graded_magnitudes(gold_new):
        v = gold_new["magnitudes"][f]["value"]
        t_old = ((gold_old.get("magnitudes") or {}).get(f) or {}).get("tol")
        t_new = gold_new["magnitudes"][f]["tol"]
        m = mags.get(f)
        miss = None if m is None else abs(m - v)
        out[f] = dict(world=world, fitted=m, gold=v, miss=miss, tol_record=t_old, tol_new=t_new,
                      within_record=None if miss is None or t_old is None else miss <= t_old + 1e-12,
                      within_new=None if miss is None else miss <= t_new + 1e-12,
                      W=(ivm.get(f) or {}).get("W"), determinable=(ivm.get(f) or {}).get("determinable"))
    return out


def _rules(reasons):
    return [r.get("rule") for r in reasons or []]


def describe_change(rec, rg):
    pk = H.primary_reading(rec)
    a, b = rec["readings"][pk]["grade"], rg["readings"][pk]["grade"]
    parts = []
    ka = "correct" if a["correct"] else a["kind"]
    kb = "correct" if b["correct"] else b["kind"]
    if ka != kb:
        parts.append(f"{pk} {ka} -> {kb}")
    if rec["decision"] != rg["decision"]:
        parts.append(f"{rec['decision']} -> {rg['decision']}")
    if _rules(rec.get("reasons")) != _rules(rg["reasons"]):
        parts.append(f"reasons {_rules(rec.get('reasons'))} -> {_rules(rg['reasons'])}")
    if rg.get("needs_rerun"):
        parts.append("the band check this regrade needs is not in the record: a rerun is needed")
    for key in sorted(rg["readings"]):
        if key == pk:
            continue
        x, y = rec["readings"][key]["grade"], rg["readings"][key]["grade"]
        if x != y:
            parts.append(f"{key} {'correct' if x['correct'] else x['kind']} -> "
                         f"{'correct' if y['correct'] else y['kind']}")
    return "; ".join(parts) or "no change"


def regrade_line(path, item_id, k, run, tols, gate_runs, lookup, t_fit=None):
    """One draw's line: the reproduction under the record's own gold and T_fit, then the regrade under the new tol and
    R1 at ``t_fit`` (OD8b; None: the record's own)."""
    with open(path, encoding="utf-8") as fh:
        rec = json.load(fh)
    g0 = rec.get("gold") or {}
    t_rec = record_t_fit(rec)
    line = dict(id=item_id, k=k, run=run, decision_json=path.replace("\\", "/"),
                agentview_hash=rec.get("agentview_hash"), version=rec.get("version"),
                record=dict(decision=rec.get("decision"), reasons=_rules(rec.get("reasons")),
                            tol_source=g0.get("tol_source"),
                            tol={f: m.get("tol") for f, m in (g0.get("magnitudes") or {}).items()}, T_fit=t_rec),
                t_fit=dict(record=t_rec, applied=t_rec if t_fit is None else float(t_fit)))
    same = regrade_record(rec, rec.get("gold") or {})
    if same is None:
        line.update(reproduces=None, regraded=None, changed=False, change="not regradable: no readings "
                    f"(decision {rec.get('decision')}, reasons {_rules(rec.get('reasons'))})")
        return line
    diff = differences(rec, same)
    line["reproduces"] = not diff
    if diff:
        line["reproduce_diff"] = diff
    gold, tol = new_gold(rec, k, tols, gate_runs, lookup)
    tol["per_fault"] = {f: dict(value=m.get("value"), tol=m.get("tol")) for f, m in gold.get("magnitudes", {}).items()}
    line["tol"] = tol
    rg = regrade_record(rec, gold, t_fit)
    line["regraded"] = dict(decision=rg["decision"], reasons=rg["reasons"], flags=rg["flags"],
                            readings={key: dict(best=v["best"].get("id"), correct=v["grade"]["correct"],
                                                kind=v["grade"]["kind"], reason=v["grade"]["reason"],
                                                graded=v.get("graded"))
                                      for key, v in rg["readings"].items()},
                            unlogged_input_reading=(rg.get("unlogged_input_reading") or {}).get("decision"),
                            needs_rerun=rg.get("needs_rerun", False),
                            R1=None if rg.get("fit_check") is None else rg["fit_check"].get("R1"))
    # owner decision 2026-10-12: the floor's decision beside a gate tol's, and the label; R1 in it at the T_fit this
    # line applies (OD8b; review of the follow-up, 2026-10-17: it was the record's own T_fit whatever --t-fit said)
    fr = H.floor_reading(gold, rec, t_fit)
    if fr:
        fr["accepted_under_grader_tol"] = rg["decision"] == "ACCEPT" and (fr.get("floor_reading") or {}).get(
            "decision") in H.FLOOR_REJECTS
        line.update(fr)
    line["changed"] = bool(differences(rec, rg))
    line["change"] = describe_change(rec, rg)
    line["misses"] = misses(rec, rec.get("gold") or {}, gold)
    if not line["reproduces"]:
        line["change"] += " (the record is not reproduced under its own gold: do not trust this regrade)"
    return line


def find_items(patterns):
    """(item id, k, run name, decision.json path) for every row of each run folder's results.jsonl whose
    decision.json exists."""
    out = []
    for pat in patterns:
        for run in sorted(glob.glob(pat)):
            rp = os.path.join(run, "results.jsonl")
            if not os.path.isfile(rp):
                continue
            with open(rp, encoding="utf-8") as fh:
                rows = [json.loads(x) for x in fh if x.strip()]
            for r in rows:
                p = os.path.join(run, r["id"].replace("/", "__"), "decision.json")
                if not os.path.isfile(p):
                    continue
                k = r.get("k")
                if k is None:
                    m = re.search(r"k(\d+)", r["id"])
                    k = int(m.group(1)) if m else None
                out.append((r["id"], k, os.path.basename(os.path.normpath(run)), p))
    return out


def summary_md(name, lines, args):
    tf = getattr(args, "t_fit", None)
    L = [f"# AV-min regrade `{name}` (development; AV-min not rerun)", "",
         f"Made {time.strftime('%Y-%m-%d %H:%M:%S')}; runs {args.runs}; gate runs named {args.gate_run or '-'}; "
         f"lookup {'off' if args.no_gate_lookup else 'on'}; explicit tols {args.tol or '-'}; R1 at T_fit "
         + (f"{tf} (OD8b: re-applied from each record's chi2_nu, no refit)" if tf is not None
            else "each record's own") + ".", "",
         "| draw | record | reproduced | tol (source) | primary reading's miss | regraded | change |",
         "|---|---|---|---|---|---|---|"]
    for ln in lines:
        rec = ln["record"]
        tol = ln.get("tol") or {}
        tsrc = tol.get("source", "-")
        if tsrc == "gate":
            tsrc += f", {tol['gate']['run']}"
        ts = ", ".join(f"{f} {d.get('tol'):.4g}" for f, d in (tol.get("per_fault") or {}).items()
                       if d.get("tol") is not None) or "-"
        ms = ", ".join(f"{f} {d['miss']:.3g} ({d['fitted']:.4g} vs {d['gold']:.4g})"
                       for f, d in (ln.get("misses") or {}).items() if d.get("miss") is not None) or "-"
        rgd = ln.get("regraded") or {}
        L.append(f"| {ln['id']} | {rec['decision']} {rec['reasons']} | {ln.get('reproduces')} | {ts} ({tsrc}) | {ms} | "
                 f"{rgd.get('decision', '-')} {[r['rule'] for r in rgd.get('reasons') or []]} | {ln.get('change')} |")
    n_rep = sum(1 for ln in lines if ln.get("reproduces"))
    n_reg = sum(1 for ln in lines if ln.get("reproduces") is not None)
    L += ["", f"Reproduced under the record's own gold: {n_rep} of {n_reg} regradable records; changed by the new tol"
              f"{'' if tf is None else ' and T_fit'}: {sum(1 for ln in lines if ln.get('changed'))}."]
    return "\n".join(L) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--name", required=True, help="output folder under <data>/regrade")
    ap.add_argument("--runs", action="append", required=True,
                    help="run folder(s) under <data>/runs, a glob allowed (each with results.jsonl); repeatable")
    ap.add_argument("--gate-run", action="append", default=[], metavar="RUN",
                    help="a gate run (folder name under <data>/gate, or a path) whose tol regrades its own draw")
    ap.add_argument("--no-gate-lookup", action="store_true", help="do not look up other gate runs")
    ap.add_argument("--tol", action="append", default=[], metavar="K:FAULT=TOL", help="an explicit tol for draw K")
    ap.add_argument("--t-fit", type=float, default=None, metavar="T",
                    help="owner decision OD8b: re-apply R1 at T_fit T (and every rule after it, as decide does) from "
                         "each record's chi2_nu, with no refit (default: each record's own T_fit)")
    a = ap.parse_args(argv)
    if a.t_fit is not None and not a.t_fit > 0.0:
        ap.error(f"--t-fit {a.t_fit}: a positive number (inf turns R1 off)")
    tols = parse_tols(a.tol)
    outdir = H.check_out(os.path.join(H.DATA, "regrade", a.name))
    os.makedirs(outdir, exist_ok=True)
    lines = []
    for item_id, k, run, p in find_items(a.runs):
        ln = regrade_line(p, item_id, k, run, tols, a.gate_run, not a.no_gate_lookup, a.t_fit)
        lines.append(ln)
        print(json.dumps(ln, default=str), flush=True)
    with open(os.path.join(outdir, "regrade.jsonl"), "w", encoding="utf-8", newline="\n") as fh:
        for ln in lines:
            fh.write(json.dumps(ln, default=str) + "\n")
    with open(os.path.join(outdir, "summary.md"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(summary_md(a.name, lines, a))
    return lines


if __name__ == "__main__":
    main()
