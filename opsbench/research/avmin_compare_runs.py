"""Compare two sets of AV-min runs draw by draw (development tool; reads decision.json only).

    python research/avmin_compare_runs.py OLD_PREFIX NEW_PREFIX [--out FILE.json]

OLD_PREFIX and NEW_PREFIX name run folders under D:/worldparts-data/avmin/runs as '<prefix>-k<draw>' (for example
b5-fresh2-20261011 and b6m-fresh2-20261013). For every draw both have: the decision and the rules of its reasons, each
graded magnitude's R2m verdict (determinable) and W in each of the four readings, the best world (id, class, chi2,
magnitudes; a continued fit (B) in step 7, or a change before step 7, moves it), the margin stops (counted on the
stage's record, 'magnitude_interval' -> 'worlds', which every build with the stop writes), and the CPU of the whole
decide and of the magnitude-interval stage, also on the draws with no margin stop (a control: there the stage should
cost the same). Prints a summary and writes the per-draw lines (--out).

H3b (review of the H3b build, 2026-10-17): a censored ACCEPT is labelled 'ACCEPT (censored)' in 'decision' (never
evidence that the task is valid), and each line names where each reading came from ('sources'): with the documented
setting primary, the wide and narrow readings are refits of the documented worlds, while in build 5 wide was the search
itself and narrow a refit of it. A reading whose source changed between the two runs is listed in 'source_changed',
and its verdicts are not comparable (a change there comes from the refit method, not from the code under test). Since
2026-10-17 a documented decide runs the wide and narrow readings only with --refit-readings on, so a default run has
none (decision.json 'readings_run'), and its line lists no source for them.

The A6b rerun's go conditions (owner decisions (a) and (B) of 2026-10-17; the A6 note's section 10.1, quoted in
AVMIN.md section 17k): each line says which decision acts in the new run. (a) acts ('acts_a') when the primary reading
graded a world below its best world ('graded_world' 'below' > 0); (B) acts ('acts_B') when 'continued_fits' holds a
continued world with a nonzero gap, the condition's own words (a gap under the LM's 0.02 counts, and is counted apart,
'small_gaps'). The line lists the new run's continued worlds ('continued': id, gap, how it ended, converged, and how
many rounds crossed into another class; None for a record without 'continued_fits'), the worlds not reached, a skipped
stage and the allowance; the band check's graded world and why it is incomplete (condition 1); and the magnitudes
whose profile stopped on the CPU budget ('budget' true), in the interval stage and in the band check (condition 5). The
summary counts the draws where neither, (a) only, (B) only or both act, each with how many kept the decision and reason
rules, lists the draws where neither acts whose decision or reason rules changed (condition 2), and every other change
with the continued and graded worlds behind it (condition 3). A record made before (a) or (B) (no 'graded_world', no
'continued_fits') has nothing graded below and no continued world: the summary says how many there are. A decide that
stopped before its readings ('stopped': OUT_OF_SCOPE, R0, R4 or ERROR, as the decide's finish_readings_run names them)
has no 'graded_world' either, and 'continued_fits' only when the stage had finished: it is counted apart from those,
and condition 5's line lists the new run's ERROR draws next to its R4 draws (an exception inside a continued fit
escapes the decide as an ERROR, before 'continued_fits' is written), with whether the traceback runs through
continue_fits (review of the final review's fixes, 2026-10-18)."""
import argparse
import glob
import json
import os

READINGS = ("documented/ticket", "wide/ticket", "narrow/ticket", "documented/labeller", "wide/labeller",
            "narrow/labeller")  # H3b: the documented readings first (absent in build 5's records)
DET_W = 0.2
CONT_TOL = 0.02  # the LM's chi2 tolerance (continue_fits' stall): a nonzero gap under it is counted apart
RUNS = "D:/worldparts-data/avmin/runs"
SHOW = ("k", "decision", "rules", "acts_a", "acts_B", "best_same", "verdicts_same", "W_changed", "W_crossed",
        "source_changed", "margin", "censored", "band_check", "band_graded", "band_incomplete", "graded", "continued",
        "not_reached", "skipped", "allowance_ran_out", "budget_cut", "stopped")  # a DIFFERENT line's (all: --out)
STOPS, STOP_RULES = ("ERROR", "OUT_OF_SCOPE"), ("R0", "R4")  # a decide that stopped before its readings


def _records(prefix):
    out = {}
    for f in glob.glob(os.path.join(RUNS, f"{prefix}-k*", "new__k*", "decision.json")):
        k = os.path.basename(os.path.dirname(f))[len("new__"):]
        with open(f, encoding="utf-8") as fh:
            out[k] = json.load(fh)
    return out


def _mags(rec, setting="wide/ticket"):
    wt = ((rec.get("readings") or {}).get(setting) or {}).get("magnitude_intervals") or {}
    return {n: e for n, e in (wt.get("magnitudes") or {}).items()}


def _record_stops(rec):
    """Margin-stopped profiles in the stage's record (every world and magnitude it profiled)."""
    out = []
    for w in (rec.get("magnitude_interval") or {}).get("worlds") or []:
        for e in (w.get("magnitudes") or {}).values():
            out.append(bool(e.get("stopped_on_margin")))
    return sum(out), len(out)


def _stage_cpu(rec):
    return ((rec.get("cost") or {}).get("stage_cpu_s") or {}).get("magnitude_interval")


def _decision(rec):
    """The decision, 'ACCEPT (censored)' for an ACCEPT a G row binds (H3b)."""
    d = rec.get("decision")
    return f"{d} (censored)" if d == "ACCEPT" and rec.get("censored") else d


def _graded(rec):
    """Owner decision of 2026-10-17, (a): where the primary reading graded (its 'graded_world': 'at' and 'below'), or
    None for a record made before the rule."""
    gw = ((rec.get("readings") or {}).get((rec.get("primary") or {}).get("reading") or "wide/ticket") or {}).get(
        "graded_world")
    return None if gw is None else dict(at=gw.get("at"), below=gw.get("below"))


def _continued(rec):
    """Owner decision (B) of 2026-10-17: the record's continued worlds ('continued_fits' -> 'worlds': id, gap, how it
    ended, whether its kept fit converged, how many rounds crossed into another class), or None for a record without
    the stage (made before (B), or a wide-primary run)."""
    cf = rec.get("continued_fits")
    if cf is None:
        return None
    return [dict(id=w.get("id"), gap=w.get("gap"), ended=w.get("ended"), converged=w.get("converged"),
                 crossed=len(w.get("crossed") or [])) for w in cf.get("worlds") or []]


def _band_graded(rec):
    """Go condition 1: the world the band check graded (the band's lowest world of the tight best's class it found:
    id, where, how far below the tight best, converged), or None (not run or not needed, its fits incomplete, or a
    record made before the A6 fixes)."""
    g = (rec.get("band_check") or {}).get("graded")
    return None if g is None else dict(id=g.get("id"), at=g.get("at"), below=g.get("below"),
                                       converged=g.get("converged"))


def _band_incomplete(rec):
    """Go condition 1: why the band check reports itself incomplete (its outcome's reasons, or why its fits failed),
    [] when it does not, None when the record holds no such field."""
    bc = rec.get("band_check") or {}
    if bc.get("status") == "incomplete" and not bc.get("incomplete"):
        return [bc.get("why")]
    return bc.get("incomplete")


def _budget_cut(rec):
    """Go condition 5: the magnitudes whose profile stopped on the CPU budget ('budget' true), as 'world setting
    magnitude', in the interval stage's record and in the band check's ('band check: ...')."""
    out = []
    for where, iv in (("", rec.get("magnitude_interval")),
                      ("band check: ", (rec.get("band_check") or {}).get("intervals"))):
        for w in (iv or {}).get("worlds") or []:
            out += [f"{where}{w.get('world')} {w.get('setting')} {n}" for n, e in (w.get("magnitudes") or {}).items()
                    if (e or {}).get("budget")]
    return out


def _stopped(rec):
    """A decide that stopped before its readings (the decide's finish_readings_run: OUT_OF_SCOPE, R0, R4 or ERROR):
    its decision and rules, and for an ERROR its detail and whether its traceback runs through continue_fits (go
    condition 5: a continued fit that raised); None for a decide that reached its readings."""
    rules = [r.get("rule") for r in rec.get("reasons") or []]
    if rec.get("decision") not in STOPS and not set(STOP_RULES) & set(rules):
        return None
    out = dict(decision=rec.get("decision"), rules=rules)
    if rec.get("decision") == "ERROR":
        out.update(error=((rec.get("reasons") or [{}])[0]).get("detail"),
                   in_continue_fits="in continue_fits" in (rec.get("traceback") or ""))
    return out


def _sources(rec):
    """Where each setting's readings came from: the primary setting's search, or a refit of its worlds."""
    prim = (rec.get("primary") or {}).get("setting") or "wide"
    out = {}
    for s in ("documented", "wide", "narrow"):
        if any(k.startswith(f"{s}/") for k in rec.get("readings") or {}):
            out[s] = "search" if s == prim else f"refit from {prim}"
    return out


def compare(old, new):
    lines = []
    for k in sorted(set(old) & set(new)):
        a, b = old[k], new[k]
        ra = [x.get("rule") for x in a.get("reasons") or []]
        rb = [x.get("rule") for x in b.get("reasons") or []]
        verdicts, W = {}, {}
        for r in READINGS:
            ma, mb = _mags(a, r), _mags(b, r)
            for n in sorted(set(ma) | set(mb)):
                verdicts[f"{r}:{n}"] = (ma.get(n, {}).get("determinable"), mb.get(n, {}).get("determinable"))
                W[f"{r}:{n}"] = (ma.get(n, {}).get("W"), mb.get(n, {}).get("W"))
        stops, profiles = _record_stops(b)
        ba, bb = a.get("best") or {}, b.get("best") or {}
        sa, sb = _sources(a), _sources(b)
        cf, cont = b.get("continued_fits") or {}, _continued(b)
        gaps = [abs(w["gap"]) for w in cont or [] if (w["gap"] or 0) != 0]
        lines.append(dict(
            k=k, decision=(_decision(a), _decision(b)), rules=(ra, rb), sources=(sa, sb),
            source_changed=sorted(s for s in set(sa) & set(sb) if sa[s] != sb[s]),
            primary=(((a.get("primary") or {}).get("reading") or "wide/ticket"),
                     ((b.get("primary") or {}).get("reading") or "wide/ticket")),
            margin=((a.get("margin") or {}).get("verdict"), (b.get("margin") or {}).get("verdict")),
            band_check=((a.get("band_check") or {}).get("status"), (b.get("band_check") or {}).get("status")),
            censored=(a.get("censored"), b.get("censored")),
            decision_same=_decision(a) == _decision(b) and ra == rb,
            verdicts=verdicts, verdicts_same=all(x == y for x, y in verdicts.values()), W=W,
            best_same=(ba.get("id"), ba.get("cls"), ba.get("chi2"), ba.get("mags"))
            == (bb.get("id"), bb.get("cls"), bb.get("chi2"), bb.get("mags")),
            # owner decision of 2026-10-17, (a): the world the primary reading graded on each side (where it is not
            # the best world, a decision can change with the best world the same)
            graded=tuple(_graded(x) for x in (a, b)),
            # the A6b rerun's go conditions 2 and 3: which decision acts in the new run, (a) (a world graded below the
            # best world) or (B) (a continued world with a nonzero gap), and the new run's continued fits
            acts_a=((_graded(b) or {}).get("below") or 0) > 0, acts_B=bool(gaps),
            small_gaps=sum(1 for g in gaps if g < CONT_TOL), continued=cont, not_reached=cf.get("not_reached"),
            skipped=cf.get("skipped"), allowance_ran_out=cf.get("allowance_ran_out"), continued_cpu=cf.get("cpu_s"),
            # go conditions 1 and 5: the band check's graded world and why it is incomplete, and the magnitudes cut on
            # the CPU budget
            band_graded=tuple(_band_graded(x) for x in (a, b)),
            band_incomplete=tuple(_band_incomplete(x) for x in (a, b)),
            budget_cut=tuple(_budget_cut(x) for x in (a, b)),
            stopped=_stopped(b),  # the new run's decide stopped before its readings (condition 5's ERROR and R4)
            margin_stops=stops, profiles=profiles,
            W_changed=sum(1 for x, y in W.values() if x != y),
            W_crossed=sum(1 for x, y in W.values() if None not in (x, y) and (x <= DET_W) != (y <= DET_W)),
            cpu=((a.get("cost") or {}).get("cpu_s"), (b.get("cost") or {}).get("cpu_s")),
            stage_cpu=(_stage_cpu(a), _stage_cpu(b))))
    return lines


def _change(x):
    """A line's decision and reason rules, old -> new."""
    return f"{x['decision'][0]} {x['rules'][0]} -> {x['decision'][1]} {x['rules'][1]}"


def _go_conditions(lines):
    """The summary's part for the A6b rerun's go conditions (module docstring): which decision acts, condition 2's
    list, condition 3's changes with the worlds behind them, the band checks (1), and R4, ERROR and the budget's cuts
    (5). A decide that stopped before its readings is counted apart from the records made before (a) or (B)."""
    n, stop = len(lines), [x for x in lines if x["stopped"] is not None]
    pre_b = sum(x["continued"] is None and x["stopped"] is None for x in lines)
    pre_a = sum(x["graded"][1] is None and x["stopped"] is None for x in lines)
    if pre_b or pre_a:
        print(f"new records without 'continued_fits' (made before (B), or wide primary): {pre_b} of {n}; without "
              f"'graded_world' (made before (a)): {pre_a} of {n} (none acts there)")
    if stop:
        print(f"new records whose decide stopped before its readings (OUT_OF_SCOPE, R0, R4 or ERROR: no "
              f"'graded_world', and 'continued_fits' only when the stage had finished; counted apart from those): "
              f"{len(stop)} of {n}: " + "; ".join(f"{x['k']} {x['decision'][1]} {x['rules'][1]}" for x in stop))
    groups = {g: [] for g in ("neither", "(a) only", "(B) only", "both")}
    for x in lines:
        groups[list(groups)[x["acts_a"] + 2 * x["acts_B"]]].append(x)
    print("which owner decision acts in the new run ((a): a world graded below the best world; (B): a continued "
          "world with a nonzero gap): " + "; ".join(f"{g} {len(v)} (decision and rules kept: "
                                                   f"{sum(x['decision_same'] for x in v)})" for g, v in groups.items()))
    cont = [x for x in lines if x["continued"] is not None]
    ws = [w for x in cont for w in x["continued"]]
    nz = [w for w in ws if (w["gap"] or 0) != 0]
    tiny = sorted(x["k"] for x in lines if x["acts_B"] and x["small_gaps"] == sum(
        1 for w in x["continued"] if (w["gap"] or 0) != 0))
    print(f"continued fits (new run): {len(ws)} worlds on {sum(1 for x in cont if x['continued'])} of {len(cont)} "
          f"draws, {sum(x['continued_cpu'] or 0 for x in cont):.0f} CPU-s; kept fit not converged: "
          f"{sum(1 for w in ws if not w['converged'])}; a round crossed: {sum(1 for w in ws if w['crossed'])}")
    print(f"  with a nonzero gap: {len(nz)} on {sum(x['acts_B'] for x in lines)} draws, of the gaps under {CONT_TOL} "
          f"(the LM's tolerance): {sum(x['small_gaps'] for x in lines)} (draws where (B) acts through such gaps only: "
          f"{tiny}); allowance ran out on {[x['k'] for x in cont if x['allowance_ran_out']]}; skipped on "
          f"{[x['k'] for x in cont if x['skipped']]}; worlds not reached: "
          f"{sum(len(x['not_reached'] or []) for x in cont)}")
    c2 = [x for x in groups["neither"] if not x["decision_same"]]
    print(f"go condition 2, draws where neither acts whose decision or reason rules changed: {len(c2)}")
    for x in c2:
        print(f"  {x['k']}: {_change(x)} (best world the same: {x['best_same']})"
              + ("; the decide stopped before its readings (condition 5)" if x["stopped"] is not None else ""))
    c3 = [x for x in lines if (x["acts_a"] or x["acts_B"]) and not x["decision_same"]]
    print(f"go condition 3, the other draws whose decision or reason rules changed: {len(c3)}")
    for x in c3:
        print(f"  {x['k']}: {_change(x)}; graded {json.dumps(x['graded'][1])}; continued {json.dumps(x['continued'])}")
    run = [x for x in lines if x["band_check"][1] in ("done", "incomplete")]
    print(f"go condition 1, band checks run in the new run: {len(run)}; grade a world: "
          f"{sum(x['band_graded'][1] is not None for x in run)}; report themselves incomplete: "
          f"{sum(x['band_check'][1] == 'incomplete' for x in run)}; neither: "
          f"{[x['k'] for x in run if x['band_graded'][1] is None and x['band_check'][1] != 'incomplete']}")
    for x in run:
        print(f"  {x['k']}: {x['band_check'][1]}; graded {json.dumps(x['band_graded'][1])}; incomplete "
              f"{json.dumps(x['band_incomplete'][1])}")
    cut = [x for x in lines if x["budget_cut"][1]]
    err = [x for x in lines if x["decision"][1] == "ERROR"]  # a continued fit that raised ends its decide as one
    print(f"go condition 5: R4 in the new run on {[x['k'] for x in lines if 'R4' in (x['rules'][1] or [])]}; "
          f"ERROR in the new run on {[x['k'] for x in err]} (traceback through continue_fits: "
          f"{[x['k'] for x in err if x['stopped']['in_continue_fits']]}); "
          f"magnitudes cut on the CPU budget ('budget' true) on {len(cut)} draws of the new run, "
          f"{sum(1 for x in lines if x['budget_cut'][0])} of the old")
    for x in cut:
        print(f"  {x['k']}: {x['budget_cut'][1]} (old run: {x['budget_cut'][0]})")
    for x in err:
        print(f"  {x['k']}: ERROR {x['stopped']['error']} (traceback through continue_fits: "
              f"{x['stopped']['in_continue_fits']})")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("old")
    ap.add_argument("new")
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    old, new = _records(a.old), _records(a.new)
    lines = compare(old, new)
    n = len(lines)
    s_old = sum(x["stage_cpu"][0] or 0 for x in lines)
    s_new = sum(x["stage_cpu"][1] or 0 for x in lines)
    c_old = sum(x["cpu"][0] or 0 for x in lines)
    c_new = sum(x["cpu"][1] or 0 for x in lines)
    print(f"draws compared: {n} (old {len(old)}, new {len(new)})")
    print(f"decisions and reason rules the same: {sum(x['decision_same'] for x in lines)} of {n}")
    print(f"R2m verdicts the same: {sum(x['verdicts_same'] for x in lines)} of {n}")
    moved = sorted({s for x in lines for s in x["source_changed"]})
    if moved:
        print(f"readings whose source changed between the runs (not comparable: refit method): {moved}")
    print(f"best world the same (id, class, chi2, magnitudes; a continued fit (B) in step 7, or a change before step "
          f"7, moves it): {sum(x['best_same'] for x in lines)} of {n}")
    lower = [x for x in lines if x["acts_a"]]
    print(f"new run graded below the best world (owner decision (a)): {len(lower)} of {n}; of them with the best world "
          f"the same and the decision changed: {sum(1 for x in lower if x['best_same'] and not x['decision_same'])}")
    print(f"R2m verdicts compared (graded magnitudes x readings): {sum(len(x['verdicts']) for x in lines)}; "
          f"W changed in {sum(x['W_changed'] for x in lines)}, of which on the other side of {DET_W}: "
          f"{sum(x['W_crossed'] for x in lines)}")
    print(f"margin stops: {sum(x['margin_stops'] for x in lines)} of {sum(x['profiles'] for x in lines)} profiles, "
          f"on {sum(1 for x in lines if x['margin_stops'])} of {n} draws")
    if s_old:
        print(f"interval stage CPU: {s_old:.0f} -> {s_new:.0f} s ({100 * (s_new - s_old) / s_old:+.0f} %)")
    ctl = [x for x in lines if not x["margin_stops"]]
    k_old = sum(x["stage_cpu"][0] or 0 for x in ctl)
    k_new = sum(x["stage_cpu"][1] or 0 for x in ctl)
    if k_old:
        print(f"control, the {len(ctl)} draws with no margin stop: interval stage CPU {k_old:.0f} -> {k_new:.0f} s "
              f"({100 * (k_new - k_old) / k_old:+.0f} %)")
    if c_old:
        print(f"decide CPU: {c_old:.0f} -> {c_new:.0f} s ({100 * (c_new - c_old) / c_old:+.0f} %)")
    _go_conditions(lines)
    for x in lines:
        if not (x["decision_same"] and x["verdicts_same"] and x["best_same"]):
            print("DIFFERENT:", json.dumps({kk: x[kk] for kk in SHOW}))
    if a.out:
        with open(a.out, "w", encoding="utf-8") as fh:
            for x in lines:
                fh.write(json.dumps(x) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
