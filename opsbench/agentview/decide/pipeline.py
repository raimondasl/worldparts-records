"""The decision procedure (AVMIN.md section 10.1). The gold is opened once, at step 8, after every fit of the search is
done. Since H3b (owner decision OD1 (b)) one exception: the band check of an R2 or R3 rejection (decide.band) fits
after the gold, and whether it runs, and whether its best world is profiled, depend on the gold (a departure from
P10, AVMIN.md section 17k); its fits are not worlds of the search, and its tight table is gold-blind."""

from __future__ import annotations

import hashlib
import json
import os
import time
import traceback

import numpy as np

from .. import SCHEMA, __version__
from ..errors import BudgetExceeded, NotRepresentable, OutOfScope
from ..fit.classes import boundary_refits, class_table, in_reading, make_cands, threshold_twins, within_parsimony
from ..fit.interval import DET_W, borderline, interval_flags, interval_settings, interval_stage
from ..fit.search import MARGIN, NARROW_FAR, T_FIT, Search
from ..speedups import resolve as resolve_speedups
from .grade import grade, read_gold

T_FIT_READINGS = (1.25, 1.5, 2.0, 3.0, float("inf"))
SETTING_ORDER = ("documented", "wide", "narrow")  # the readings' settings, in the record's order
# H3b (OD1 (b)): the documented setting primary. Since 2026-10-17 (owner decision) it runs alone by default: the wide
# and narrow readings are secondary, refitted from the documented worlds, and run only with decide --refit-readings on
# (REFIT_SETTINGS: a stage-2 sensitivity run). decide --setting both is build 5's run (wide primary, narrow refitted).
DEFAULT_SETTINGS = ("documented",)
REFIT_SETTINGS = ("documented", "wide", "narrow")
# owner decision OD8b (2026-10-17): R1's T_fit is a setting applied when decisions are graded, not a code constant.
# decide applies it (decide --t-fit; default the search's constant fit.search.T_FIT) and records the statistic and the
# value (decision.json 't_fit' and 'fit_check'); research/avmin_regrade.py --t-fit re-applies R1, and every rule after
# it, from the record with no refit, so the calibration sets T_fit with no code and no agentview_hash change. The
# search's own T_FIT (its stop target, the F2 single rule and the parsimony rule) stays the constant.
T_FIT_RULE = ("R1 (owner decision OD8b, 2026-10-17): the primary reading's best world's pooled chi2_nu > T_fit. T_fit "
              "is a grading setting (decide --t-fit, default fit.search.T_FIT); research/avmin_regrade.py --t-fit "
              "re-applies R1 and every rule after it (the band check's need, the outcome, the flags) from the record, "
              "with no refit. The search's own T_FIT (stop target, F2 single rule, parsimony) is the constant "
              f"{T_FIT}, whatever T_fit R1 applies")
RULES_H3B = ("h3b: the documented setting primary (OD1 (b)); R3 at power 0.10 and ACCEPT beyond ln 3 on the expected "
             "delta chi2, margin-dependent between (OD2 (c)); a rejection checked at the second-answer band "
             "(band-dependent when it does not survive); an ACCEPT that a G row binds is censored")
OUTCOMES = ("ACCEPT", "REJECT", "MARGIN_DEPENDENT", "BAND_DEPENDENT")  # with OUT_OF_SCOPE and ERROR
# the regrade tool's own outcome (research/avmin_regrade.py): a regraded rejection needs a band check the record does
# not hold, so its outcome is unknown until a rerun; decide never gives it
NEEDS_RERUN = "NEEDS_RERUN"
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# owner decision (B) of 2026-10-17 (known issue 2 of the A6 note: best worlds that stopped on their budget): with the
# documented setting primary, every world of the full pass that stopped on its Jacobian budget goes on, in the decide
CONT_JAC = 4  # Jacobians a round (as the full pass's refit, the narrow refits and the band refits)
CONT_ROUNDS = 6  # rounds a world at most
CONT_BUDGET_S = 1200.0  # CPU-s the continued fits may use from the stage's start (checked before each round); the
# later stages keep their budget
CONT_RULE = (
    "continued fits (owner decision (B) of 2026-10-17; known issue 2 of RESULTS-AVMIN-H3B-A6: best worlds that "
    "stopped on their budget): with the documented setting primary, each world of the full-resolution pass (the best "
    "world and every class-best world within ln 10 + S of it, both readings) whose fit stopped on its Jacobian budget "
    f"goes on in rounds of {CONT_JAC} Jacobians, at most {CONT_ROUNDS} rounds, each from the last round's point and "
    "Jacobian in the world's own box, as the main search's later fits go on (a round whose as-built left ISO 9906 2B "
    "is projected and refitted inside the shrunk box by Search.fit, as every fit; the next round starts from that "
    "refit's point). The full pass's own refit of the world, when it fitted worse and was set aside, is round 1. A "
    "world ends when a round converges, stops for another reason than its budget, stalls (changes the chi2 by less "
    "than the LM's 0.02) or crosses into another class (a magnitude across its minimum: recorded and flagged, not "
    f"kept), after its rounds, or when the stage's CPU allowance ({CONT_BUDGET_S:.0f} CPU-s from the stage's start, "
    "checked before each round) runs out; the worlds not reached then stay as the full pass left them. The lowest "
    "round of the world's own class takes its place, and a converged round within the LM's 0.02 of the lowest is kept "
    "in its stead. The later stages keep the CPU budget they had. Before the gold, as every fit; never R4. Skipped "
    "when the decide's budget is already spent. A wide-primary run (decide --setting both, build 5's) has no "
    "continued fits")


def peak_rss_mb():
    """Peak working set of this process (Windows: GetProcessMemoryInfo; elsewhere resource.getrusage)."""
    try:
        if os.name == "nt":
            import ctypes
            from ctypes import wintypes

            class PMC(ctypes.Structure):
                _fields_ = [("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD),
                            ("PeakWorkingSetSize", ctypes.c_size_t), ("WorkingSetSize", ctypes.c_size_t),
                            ("QuotaPeakPagedPoolUsage", ctypes.c_size_t), ("QuotaPagedPoolUsage", ctypes.c_size_t),
                            ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                            ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                            ("PagefileUsage", ctypes.c_size_t), ("PeakPagefileUsage", ctypes.c_size_t)]

            c = PMC()
            c.cb = ctypes.sizeof(PMC)
            k = ctypes.windll.kernel32
            k.GetCurrentProcess.restype = wintypes.HANDLE
            ctypes.windll.psapi.GetProcessMemoryInfo(ctypes.c_void_p(k.GetCurrentProcess()), ctypes.byref(c), c.cb)
            return c.PeakWorkingSetSize / 2 ** 20
        import resource

        return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0
    except Exception:  # noqa: BLE001
        return None


def agentview_hash():
    h = hashlib.sha256()
    for root, _, files in sorted(os.walk(HERE)):
        if "__pycache__" in root:
            continue
        for f in sorted(files):
            if f.endswith(".py") or f == "families.json":
                p = os.path.join(root, f)
                h.update(os.path.relpath(p, HERE).replace("\\", "/").encode())
                with open(p, "rb") as fh:
                    h.update(fh.read())
    return h.hexdigest()


class Recorder:
    def __init__(self, out_dir):
        self.out = out_dir
        os.makedirs(out_dir, exist_ok=True)
        self.path = os.path.join(out_dir, "avmin.log")
        self.fh = open(self.path, "w", encoding="utf-8", newline="\n")

    def __call__(self, msg):
        line = f"{time.strftime('%H:%M:%S')} {msg}"
        print(line, flush=True)
        self.fh.write(line + "\n")
        self.fh.flush()

    def close(self):
        self.fh.close()


def _jsonable(x):
    if isinstance(x, dict):
        return {str(k): _jsonable(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [_jsonable(v) for v in x]
    if isinstance(x, (np.floating,)):
        return float(x)
    if isinstance(x, (np.integer,)):
        return int(x)
    if isinstance(x, np.bool_):
        return bool(x)
    if isinstance(x, np.ndarray):
        return _jsonable(x.tolist())
    if isinstance(x, float) and not np.isfinite(x):
        return str(x)
    return x


def grading_t_fit(t_fit=None):
    """R1's T_fit (owner decision OD8b): the given value, or the search's constant T_FIT when none is given. A
    positive number (inf turns R1 off); anything else is refused."""
    t = T_FIT if t_fit is None else float(t_fit)
    if not t > 0.0:  # also refuses nan
        raise ValueError(f"T_fit {t_fit!r}: a positive number (inf turns R1 off)")
    return t


def t_fit_record(t):
    """decision.json 't_fit': the T_fit R1 applies, the default (the search's constant) and the rule."""
    return dict(applied=t, default=T_FIT, search_T_fit=T_FIT, source="default" if t == T_FIT else "setting",
                rule=T_FIT_RULE)


def readings_run(settings):
    """decision.json 'readings_run' (2026-10-17), as written at the start of a decide: the primary setting; the
    settings asked to be refitted from its worlds and reported ('requested': wide and narrow with decide
    --refit-readings on; narrow in build 5's runs, decide --setting both); those whose refit pass has finished
    ('refitted', set after the full pass; review of the follow-up, 2026-10-17: it was the requested ones, also when the
    decide stopped before them); and the settings not run. finish_readings_run adds 'stopped' at the end. The
    second-answer band ('tight') is fitted only in the band check of a rejection."""
    settings = list(settings)
    out = dict(primary=settings[0], requested=settings[1:], refitted=[],
               not_run=[s for s in SETTING_ORDER if s not in settings])
    if settings[0] == "documented":
        out["option"] = ("decide --refit-readings on: wide and narrow refitted from the documented worlds (a stage-2 "
                         "sensitivity run), reported only" if settings[1:] else
                         "the default: the documented readings alone (wide and narrow need --refit-readings on)")
        out["band_check_setting"] = "tight (fitted only in the band check of a rejection)"
    return out


def finish_readings_run(rec):
    """readings_run's 'stopped', at the end of a decide (pure on the record): when a requested refit pass did not
    finish, because the decide stopped before or inside the full pass (OUT_OF_SCOPE, R0, R4 or ERROR), the decision
    and its rules, the passes not finished, and those begun ('partial': their record, wide_refits or narrow_refits,
    says where each world stood). None of them has a reading in the record."""
    rr = rec.get("readings_run")
    if not rr:
        return
    left = [s for s in rr.get("requested") or [] if s not in (rr.get("refitted") or [])]
    if left:
        rr["stopped"] = dict(decision=rec.get("decision"), rules=[r.get("rule") for r in rec.get("reasons") or []],
                             not_finished=left, partial=[s for s in left if rec.get(f"{s}_refits") is not None],
                             why="the decide stopped before these refit passes finished: no reading of theirs is in "
                                 "the record")


def decide(bundle_dir, gold_path, scope, out_dir, settings=DEFAULT_SETTINGS, pairs="auto", budget_s=2700.0,
           speedups=None, magnitude_interval=True, interval_early_stop=True, interval_margin_stop=True, t_fit=None):
    """magnitude_interval (build 5, part b; decide --magnitude-interval on|off|both, default on): the magnitude
    intervals at step 7 and the rule R2m, on the primary readings (on, or True) or also on the other settings' readings
    that run (both, reported only). Off (or False), the record is build 4's but for the field 'magnitude_interval':
    {'on': false, 'settings': []}. interval_early_stop (decide --interval-early-stop on|off, default on): each profile
    stops once W's bounds settle the rule; off, both ends are searched (for a calibration of DET_W); recorded as
    'early_stop'. interval_margin_stop (decide --interval-margin-stop on|off, default on; owner decision 2026-10-13):
    with the early stop, a profile also stops once W's estimate lies more than MARGIN_W from DET_W; recorded as
    'margin_stop'. settings: the primary setting first (DEFAULT_SETTINGS: documented alone; REFIT_SETTINGS adds the
    wide and narrow refits; ('wide', 'narrow') is build 5's run); recorded as 'settings' and 'readings_run'. t_fit
    (decide --t-fit; owner decision OD8b): R1's threshold, default the search's T_FIT; recorded as 't_fit' and in
    'fit_check'. It changes no fit."""
    t_fit = grading_t_fit(t_fit)
    log = Recorder(out_dir)
    c0 = time.process_time()
    w0 = time.time()
    sp = resolve_speedups(speedups)
    rec = dict(schema=SCHEMA, version=__version__, agentview_hash=agentview_hash(), scope=scope,
               bundle=os.path.abspath(bundle_dir), gold_file=os.path.abspath(gold_path), settings=list(settings),
               readings_run=readings_run(settings), t_fit=t_fit_record(t_fit),
               pairs_option=pairs, budget_cpu_s=budget_s, speedups=sp,
               steps=[], gold_read_at=None)
    iv_settings = [x for x in interval_settings(magnitude_interval, settings[0]) if x in settings]
    rec["magnitude_interval"] = dict(on=bool(iv_settings), settings=iv_settings)
    if iv_settings:
        rec["magnitude_interval"]["early_stop"] = bool(interval_early_stop)
        rec["magnitude_interval"]["margin_stop"] = bool(interval_early_stop and interval_margin_stop)
    try:
        _decide(rec, log, bundle_dir, gold_path, scope, settings, pairs, budget_s, sp, tuple(iv_settings),
                bool(interval_early_stop), bool(interval_margin_stop), t_fit)
    except Exception as e:  # noqa: BLE001 - an unexpected failure is recorded, never an ACCEPT
        rec["decision"] = "ERROR"
        rec["reasons"] = [dict(rule="ERROR", detail=f"{type(e).__name__}: {e}")]
        rec["traceback"] = traceback.format_exc()
        log(rec["traceback"])
    finish_readings_run(rec)
    rec.setdefault("cost", {})
    rec["cost"]["cpu_s"] = time.process_time() - c0
    rec["cost"]["wall_s"] = time.time() - w0
    rec["cost"]["peak_rss_mb"] = peak_rss_mb()
    from .report import write_report

    write_report(rec, out_dir)
    log(f"decision {rec['decision']}: {[r['rule'] for r in rec.get('reasons', [])]} "
        f"({rec['cost']['cpu_s']:.0f} CPU-s)")
    log.close()
    return rec


def _decide(rec, log, bundle_dir, gold_path, scope, settings, pairs, budget_s, speedups=None,
            magnitude_interval=(), interval_early_stop=True, interval_margin_stop=True, t_fit=T_FIT):
    from ..parse.bundle import read_bundle, read_ticket

    def step(i, what):
        rec["steps"].append(dict(step=i, what=what, cpu_s=time.process_time()))
        log(f"step {i}: {what}")

    step(0, "scope")
    if scope != "F3/G-ind":
        rec["decision"], rec["reasons"] = "OUT_OF_SCOPE", [dict(rule="SCOPE", detail=f"scope {scope}: build 1 decides "
                                                                                     "F3/G-ind only")]
        return
    step(1, "parse")
    try:
        files, ticket = read_ticket(bundle_dir)
        b = read_bundle(bundle_dir, files, ticket)
    except OutOfScope as e:
        rec["decision"], rec["reasons"] = "OUT_OF_SCOPE", [dict(rule="SCOPE", detail=e.why)]
        return
    except NotRepresentable as e:
        rec["decision"], rec["reasons"] = "REJECT", [dict(rule="R0", detail=e.what)]
        return
    rec["bundle_sha256"] = dict(b.files.sha256)
    rec["archetype"] = b.archetype
    rec["parsimony"] = dict(present=ticket.parsimony, pairs_allowed=ticket.pairs_allowed,
                            reading="absolute: 'explain the data' = passes the fit check (chi2_nu <= T_fit)"
                            if ticket.parsimony else "no stated parsimony rule: every pair is a candidate")
    if ticket.parsimony:  # OD8b: the fit check here is the search's constant, not the T_fit R1 applies
        rec["parsimony"]["search_T_fit"] = T_FIT
    rec["ticket"] = dict(task_id=ticket.task_id, allowed=ticket.allowed, excluded=ticket.excluded, days=ticket.days,
                         options=ticket.options)
    step(2, "operating log, masks, noise, model")
    from .context import Context

    try:
        ctx = Context(b, settings=tuple(settings), speedups=speedups)
    except NotRepresentable as e:
        rec["decision"], rec["reasons"] = "REJECT", [dict(rule="R0", detail=e.what)]
        return
    rec["control"] = getattr(ctx.world[ctx.primary], "control", "fixed")
    rec["masks"] = ctx.counts
    rec["sigma"] = {t: nz.as_dict() for t, nz in ctx.noise.items()}
    for t, nz in ctx.noise.items():
        ins = b.instrument(t)
        if not nz.exact and np.isfinite(nz.sigma):
            stated = ins.acc_value / 100.0 if nz.relative else float(ins.stated_abs())
            rec["sigma"][t]["sigma_over_stated_accuracy"] = nz.sigma / stated if stated else None
    rec["assumptions"] = list(ctx.assumptions)
    rec["noise_model"] = ("estimated from the data: sigma = 1.4826 MAD(second differences)/sqrt(6) per tag (relative "
                          "for reading-based kinds), floored at 10^-decimals/sqrt(12); exact tags max(10^-decimals, "
                          "0.001 span)/sqrt(12); systematic errors profiled as biases per recalibration segment")
    step(3, "hypotheses")
    step(4, "fit none and singles")
    search = Search(ctx, log=log, budget_s=budget_s, pairs_all=pairs == "all")
    try:
        search.run()
        if pairs == "all" and ticket.pairs_allowed and not search.pair_rule["fit_pairs"]:
            search.pair_rule = dict(fit_pairs=True, reason="--pairs all")
            search.pair_stage(all_pairs=True)
        elif pairs == "all" and search.pair_rule["fit_pairs"]:
            search.pairs = {}
            search.pair_stage(all_pairs=True)
        step(5, f"pair stage: {search.pair_rule['reason']}")
        step(6, "class table and boundary refits")
        cands, S = class_stage(search)
        # A6 fixes (2026-10-17): the label names the refit passes that run (none by default; build 5's run, --setting
        # both, keeps its words)
        refit_passes = [x for x in ("wide", "narrow") if x in settings and x != search.primary]
        step(7, "full-resolution pass" + (f" and {' and '.join(refit_passes)} refits" if refit_passes else ""))
        full = full_pass(search, cands, S, settings)
        if getattr(search, "continuation", None) is not None:  # owner decision (B): the continued fits
            rec["continued_fits"] = _jsonable(search.continuation)
        rr = rec["readings_run"]  # the refit passes that finished (review of the follow-up, 2026-10-17)
        rr["refitted"] = [s for s in rr["requested"] if s in (full.get("refit_status") or {})]
        if search.primary != "wide":  # H3b (OD2 (c)): the expected delta chi2 of the primary reading, gold-blind
            step(7, "expected delta chi2")
            t = time.process_time()
            try:
                full["expected"] = primary_expected(search, full)
            finally:
                search.stage_cpu["expected_dchi2"] = time.process_time() - t
            rec["expected_dchi2"] = _jsonable(full["expected"])
        if magnitude_interval:  # build 5 (b): before the gold is read
            step(7, "magnitude intervals (R2m)")
            t = time.process_time()
            try:
                full["intervals"] = interval_stage(search, full, settings=magnitude_interval,
                                                   settle=interval_early_stop, margin=interval_margin_stop)
            finally:
                search.stage_cpu["magnitude_interval"] = time.process_time() - t
            rec["magnitude_interval"] = _jsonable(full["intervals"])
    except BudgetExceeded as e:
        rec["decision"], rec["reasons"] = "REJECT", [dict(rule="R4", detail=str(e))]
        rec["hypotheses"] = hyp_table(search)
        if search.short_round is not None:
            rec["short_round"] = _jsonable(search.short_round)
        if search.pair_screen is not None:
            rec["pair_screen"] = _jsonable(search.pair_screen)
        if search.passing is not None:
            rec["passing_singles"] = _jsonable(search.passing)
        if getattr(search, "narrow", None) is not None:
            rec["narrow_refits"] = _jsonable(search.narrow)
        if (getattr(search, "refit_records", None) or {}).get("wide") is not None:
            rec["wide_refits"] = _jsonable(search.refit_records["wide"])
        if getattr(search, "continuation", None) is not None:  # owner decision (B), review: kept in an R4 record
            rec["continued_fits"] = _jsonable(search.continuation)
        rec["cost"] = cost_table(search)
        return
    rec["pair_rule"] = search.pair_rule
    rec["pair_coverage"] = "no pairs fitted"
    if search.pair_rule["fit_pairs"]:
        rec["pair_coverage"] = ("each fault name enters the pair stage with its best single variant only (sensor "
                                "faults: the best host x form x onset by projection at the no-fault optimum; pump "
                                "faults: the best host); other variants of a pair are not fitted")
    rec["hypotheses"] = hyp_table(search)
    if search.short_round is not None:  # speed-up B: the short round's screen, rule and decisions (section 17g)
        rec["short_round"] = _jsonable(search.short_round)
    rec["dropped"] = search.dropped
    rec["screened"] = search.screened
    if search.pair_screen is not None:  # build 4 (F1): every pair's screen values, its rank and why it was fitted
        rec["pair_screen"] = _jsonable(search.pair_screen)
    if search.passing is not None:  # build 4 (F2): the passing singles, and those refined outside the screen
        rec["passing_singles"] = _jsonable(search.passing)
    if getattr(search, "narrow", None) is not None:  # build 4 (F3): every narrow refit, its starts, rounds and gap
        rec["narrow_refits"] = _jsonable(search.narrow)
    if (getattr(search, "refit_records", None) or {}).get("wide") is not None:  # H3b: the wide reading's refits
        rec["wide_refits"] = _jsonable(search.refit_records["wide"])
    if search.primary != "wide":  # H3b: gold-blind, before step 8 (an ACCEPT that a G row binds is censored)
        from ..fit.censor import censor_record

        # owner decision of 2026-10-17, (a): the world R2 will grade, gold-blind (graded_world)
        gw = primary_graded_world(full, rec.get("magnitude_interval"), search.primary)
        full["censor"] = censor_record(search, full[search.primary], exp=full.get("expected"), graded=gw)
        rec["censor"] = _jsonable(full["censor"])
    rec["sensor_screen"] = search.sensor_screen
    rec["uv_block"] = _jsonable(search.uv)
    # ---- step 8: the gold, first and only access
    step(8, "read the gold and grade")
    rec["gold_read_at"] = 8
    gold = read_gold(rec["gold_file"])
    rec["gold"] = gold
    if gold["label"] == "ambiguous":
        rec["decision"], rec["reasons"] = "OUT_OF_SCOPE", [dict(rule="SCOPE", detail="ambiguous gold")]
        return
    step(9, "rules")
    rules(rec, search, full, gold, t_fit=t_fit)
    step(10, "leak check (diagnostic)")
    try:
        from ..model.leakcheck import leakcheck

        rec["leakcheck"] = leakcheck(bundle_dir, b)
    except Exception as e:  # noqa: BLE001
        rec["leakcheck"] = dict(error=f"{type(e).__name__}: {e}")
    rec["cost"] = cost_table(search)
    step(11, "write")


def cand_fits(search, pairs_ok):
    out = [search.none] + [h for h in search.singles.values() if h is not None]
    if pairs_ok:
        out += list(search.pairs.values())
    return out


def class_stage(search):
    """Step 6: the candidate worlds (none, the singles and, when the pair rule allows, the pairs) and their boundary
    refits. Returns (candidates, S). The candidate filter counts fitted faults, as the pair rule does
    (fit.classes.within_parsimony): a low level read from the logged source level is not one."""
    pairs_ok = search.pair_rule["fit_pairs"]
    primary = getattr(search, "primary", "wide")
    hyds = cand_fits(search, pairs_ok)
    cands = within_parsimony(make_cands(search, primary, hyds), pairs_ok)
    best = min(cands, key=lambda c: c.chi2)
    S = search.slack()
    keep = search.passing_kept() if hasattr(search, "passing_kept") else []  # F2: passing singles outside the screen
    new = boundary_refits(search, cands, best, S, setting=primary, keep=keep)
    if keep and getattr(search, "passing", None) is not None:
        search.passing["boundary_refits"] = [h.id for h in new if "F2: boundary refit" in h.note]
    cands += within_parsimony(make_cands(search, primary, new), pairs_ok)
    return cands, S


def full_pass(search, cands, S, settings):
    """Re-evaluate at full resolution: the best world and every class-best (both readings) within 4.605 + S of it;
    then, for each secondary setting in ``settings``, refit the same worlds inside its boxes (build 4, F3:
    Search.narrow_pass): narrow, and, with the documented setting primary, wide too. Since 2026-10-17 the secondary
    settings run only when asked for (decide --refit-readings on, REFIT_SETTINGS; build 5's run, --setting both, refits
    narrow from wide): decide's default, DEFAULT_SETTINGS, has none, so no refit pass runs. out['refit_status'][setting]
    (and out['narrow_status'], as before) maps each refitted world, and each threshold twin made from one, to its entry
    in the pass's record (its gap to its primary world and whether it is unresolved); the rules read it. Owner decision
    (B) of 2026-10-17: with the documented setting primary, the worlds whose fit stopped on its budget go on before
    the threshold twins are made (continue_fits; search.continuation holds the record)."""
    primary = getattr(search, "primary", "wide")
    pairs_ok = search.pair_rule["fit_pairs"]
    best = min(cands, key=lambda c: c.chi2)
    lim = best.chi2 + MARGIN["ln10"] + S
    pick = {}
    for reading in ("ticket", "labeller"):
        for c in class_table(cands, reading).values():
            if c.chi2 <= lim:
                pick[id(c.hyd)] = c.hyd
    pick[id(best.hyd)] = best.hyd
    w = search.ctx.world[primary]
    full_h, set_aside = [], {}
    for hf in sorted(pick.values(), key=lambda h: h.chi2):
        search.check_budget("full pass")
        fb, sb = hf.bounds
        if w.stride > 1 and hf.mode == "search":
            h2 = search.fit(hf.hyp, mode="full", start=hf.p, max_jac=4, fault_bounds=fb, sensor_bounds=sb,
                            constraint=hf.constraint)
        elif not hf.converged:
            h2 = search.fit(hf.hyp, mode=hf.mode, start=hf.p, max_jac=4, fault_bounds=fb, sensor_bounds=sb,
                            constraint=hf.constraint, J0=hf.J)
            if h2.chi2 > hf.chi2:
                set_aside[id(hf)] = h2  # owner decision (B): the continuation counts it as its round 1
                h2 = hf
        else:
            h2 = hf
        h2.full = True
        full_h.append(h2)
        search.log(f"  full {h2.id}: chi2 {h2.chi2:.1f} n {h2.n} nu {h2.chi2_nu:.4f} ({h2.stop})")
    if primary != "wide":  # owner decision (B) of 2026-10-17: the budget-stopped worlds go on (CONT_RULE)
        full_h, search.continuation = continue_fits(search, full_h, primary, prior=set_aside)
    twins = threshold_twins(search, full_h, primary)
    for h in twins:
        h.full = True
    out = {primary: within_parsimony(make_cands(search, primary, full_h + twins, full=True), pairs_ok),
           "primary": primary, "refit_status": {}}
    for setting in [x for x in ("wide", "narrow") if x in settings and x != primary]:
        # build 3's refits, and F3 where one ended far above its primary world (Search.narrow_pass)
        nar = search.narrow_pass(full_h) if setting == "narrow" else search.narrow_pass(full_h, setting)
        rec_ = search.narrow if setting == "narrow" else search.refit_records[setting]
        status = {id(h): e for h, e in zip(nar, rec_["worlds"], strict=True)}
        twins = threshold_twins(search, nar, setting)
        for t in twins:  # a twin carries the gap of the world it was made from
            if id(t.twin_of) in status:
                status[id(t)] = status[id(t.twin_of)]
        nar += twins
        out[setting] = within_parsimony(make_cands(search, setting, nar, full=True), pairs_ok)
        out["refit_status"][setting] = status
        if setting == "narrow":
            out["narrow_status"] = status
    out["S"] = S
    out["search_cands"] = cands
    return out


def continue_fits(search, worlds, setting, prior=None):
    """Owner decision (B) of 2026-10-17 (CONT_RULE): the full pass's worlds of ``setting`` that stopped on their
    Jacobian budget go on, in the decide, until a round converges, stops for another reason, stalls or crosses into
    another class, they have had CONT_ROUNDS rounds, or the stage's CPU allowance (CONT_BUDGET_S from the stage's
    start) runs out. Each round goes through Search.fit from the last round's point and Jacobian in the world's own
    box, as the main search's later fits go on (stage B, F2, the full pass's own refit, F3): a round whose as-built left
    ISO 9906 2B is projected and refitted inside the shrunk box by Search._fit_done, and the next round starts from
    that refit's point. ``prior``: {id(world): the full pass's own refit of it, set aside because it fitted worse}:
    the same call, so it is round 1 and is not repeated. A converged round ends the world (also a projected one: its
    refit converged); it is kept when it is lower, or within the LM's CONV_DCHI2 of an unconverged lowest round
    ('ended' says when a converged round was not kept). The lowest round of the world's own class (its answer's
    names, fit.classes.world_answer) takes its place; a round that crosses into another class ends the world, is
    recorded ('crossed') and flagged, and is not kept, so no class loses its only world. Every round is a fit of the
    search (in 'hypotheses'). Skipped (recorded) when the decide's budget is already spent. Returns (the worlds, and
    decision.json's 'continued_fits' record). Never raises BudgetExceeded; the later stages keep the budget they had.
    Reviews of (B) (2026-10-17): the allowance was the decide's remaining budget plus CONT_BUDGET_S; a round that
    converged at the same chi2 was dropped; a projected world restarted from its projection each round and could not
    converge; round 1 repeated a refit the full pass had set aside; a crossing round removed its class; a box kept
    across rounds dropped an earlier pump's box (the main search does not keep one)."""
    from ..fit.classes import world_answer
    from ..fit.lm import CONV_DCHI2

    prior = prior or {}
    rec = dict(rule=CONT_RULE, setting=setting, jacobians_per_round=CONT_JAC, rounds_max=CONT_ROUNDS,
               allowance_cpu_s=CONT_BUDGET_S, worlds=[], allowance_ran_out=False, not_reached=[], skipped=None)
    c0 = time.process_time()
    budget0 = search.budget
    if search.cpu() > budget0:
        rec.update(skipped="the decide's CPU budget was already spent", cpu_s=0.0)
        return list(worlds), rec
    search.budget = search.cpu() + CONT_BUDGET_S
    out, stop_all = [], False

    def names(h):
        try:
            return tuple(world_answer(search, setting, h)[0])
        except Exception:  # noqa: BLE001 - a world whose answer cannot be read keeps its own place
            return None

    def better(n, k):  # n replaces k: lower, or converged within the LM's tolerance of an unconverged k
        return n.chi2 < k.chi2 or (n.converged and not k.converged and n.chi2 <= k.chi2 + CONV_DCHI2)

    try:
        for h in worlds:
            if h.converged or h.stop != "budget":
                out.append(h)
                continue
            if stop_all:
                rec["not_reached"].append(h.id)
                out.append(h)
                continue
            t0 = time.process_time()
            ent = dict(id=h.id, source_chi2=h.chi2, source_stop=h.stop, source_njac=h.njac,
                       source_projected=list((h.projected or {}).get("pumps") or []) or None, rounds=[], crossed=[])
            rec["worlds"].append(ent)
            fb, sb = h.bounds
            own = names(h)
            kept, kept_n, cur, why = h, 0, h, "rounds"
            try:
                for r in range(CONT_ROUNDS):
                    if r == 0 and id(h) in prior:
                        n, frm = prior[id(h)], "the full pass's own refit (set aside: it fitted worse)"
                    else:
                        search.check_budget("continued fits")
                        frm = "the last round's point and Jacobian"
                        n = search.fit(h.hyp, mode=h.mode, setting=setting, start=cur.p, max_jac=CONT_JAC,
                                       fault_bounds=fb, sensor_bounds=sb, constraint=h.constraint, J0=cur.J)
                    stalled = abs(n.chi2 - cur.chi2) < CONV_DCHI2
                    cls_n = names(n)
                    ent["rounds"].append(dict(round=len(ent["rounds"]) + 1, chi2=n.chi2, stop=n.stop,
                                              converged=n.converged, njac=n.njac, nsim=n.nsim, came_from=frm,
                                              projected=list((n.projected or {}).get("pumps") or []) or None,
                                              stalled=stalled, answer=list(cls_n) if cls_n is not None else None))
                    if own is not None and cls_n is not None and cls_n != own:
                        ent["crossed"].append(dict(round=len(ent["rounds"]), answer=list(cls_n), chi2=n.chi2,
                                                   below=kept.chi2 - n.chi2))
                        why = "crossed"
                        break
                    if better(n, kept):
                        kept, kept_n = n, len(ent["rounds"])
                    cur = n
                    if n.converged:
                        why = "converged" if kept is n else "converged, not kept (above the lowest round)"
                        break
                    if stalled:
                        why = "stalled"
                        break
                    if n.stop != "budget":
                        why = n.stop
                        break
            except BudgetExceeded:
                why, stop_all = "allowance", True
                rec["allowance_ran_out"] = True
            kept.full = True
            ent.update(chi2=kept.chi2, gap=kept.chi2 - h.chi2, converged=kept.converged, stop=kept.stop,
                       kept=f"round {kept_n}" if kept_n else "the full pass's fit", ended=why,
                       cpu_s=time.process_time() - t0)
            search.log(f"  continued {h.id}: chi2 {h.chi2:.1f} -> {kept.chi2:.1f} ({len(ent['rounds'])} rounds, "
                       f"{why}; {kept.stop})" + (f"; crossed into {ent['crossed'][0]['answer']}" if ent["crossed"]
                                                  else ""))
            out.append(kept)
    finally:
        spent = time.process_time() - c0
        search.budget = budget0 + spent
        rec["cpu_s"] = spent
        search.stage_cpu["continued_fits"] = search.stage_cpu.get("continued_fits", 0.0) + spent
    return out, rec


def competitor(tab, best):
    others = [c for cls, c in tab.items() if cls != best.cls]
    if not others:
        return None
    return min(others, key=lambda c: c.chi2)


def magnitude_kind(best):
    """Build 4 (F4): whether the best world's magnitudes come from a converged fit ('exact', in dchi2_kind's sense) or
    from a fit that stopped on its budget, after a short round or as a threshold twin ('indeterminate (best stop:
    ...)': the magnitudes are where that fit stopped)."""
    return "exact" if best.hyd.converged else f"indeterminate (best stop: {best.hyd.stop})"


def narrow_unresolved(cands, reading, best, status):
    """Build 4 (F3): the candidates of a narrow reading whose narrow world is unresolved (Search.narrow_pass: not
    converged, and more than NARROW_FAR above its wide world) and could change the reading: lowered by that gap, the
    candidate would come within NARROW_FAR of the reading's best (or below it). A threshold twin carries the gap of
    the world it was made from. Search.narrow_could_matter applies the same test, twins included, before F3 acts, so
    a world F3 left alone is never among these."""
    out, seen = [], set()
    for c in cands:
        st = status.get(id(c.hyd))
        if st is None or not st["unresolved"] or not in_reading(c, reading) or c.id in seen:
            continue
        if c.chi2 - st["gap_total"] <= best.chi2 + NARROW_FAR:
            seen.add(c.id)
            out.append(dict(id=c.id, cls=list(c.cls), chi2=c.chi2, gap=st["gap_total"], wide_chi2=st["wide_chi2"],
                            stop=c.hyd.stop, refit_of=st["id"]))
    return out


def undetermined_of(intervals):
    """Build 5 (b): {name: why} of a reading's magnitudes that are not determinable (W > DET_W), from its
    'magnitude_intervals' record; None when the reading has none (the rule is off, or a reading not profiled)."""
    if intervals is None:
        return None
    return {name: (f"{name}: 95 % profile interval [{e['lo']:.4g}, {e['hi']:.4g}] spans W = {e['W']:.3f} of the "
                   f"plausible range [{e['plausible'][0]:.4g}, {e['plausible'][1]:.4g}] > {DET_W} (not determinable "
                   "from the agent's view)")
            for name, e in intervals["magnitudes"].items() if e.get("determinable") is False}


def primary_of(full):
    """The primary setting of a full pass's output: its 'primary' key (full_pass), else documented when present,
    else wide (build 5's stand-ins)."""
    p = full.get("primary")
    if p:
        return p
    return "documented" if "documented" in full else "wide"


def refit_statuses(full):
    """{setting: status} of the refitted readings (narrow; with the documented setting primary, wide too)."""
    st = dict(full.get("refit_status") or {})
    if "narrow" not in st and full.get("narrow_status") is not None:
        st["narrow"] = full["narrow_status"]
    return st


def build_readings(full, gold, primary):
    """Every reading's class table, best world, grade, competitor and margins (decision.json 'readings'). A refitted
    reading (narrow; wide when the documented setting is primary) is graded only when no unresolved world could
    change it (build 4, F3)."""
    readings = {}
    statuses = refit_statuses(full)
    ivs = (full.get("intervals") or {}).get("readings") or {}  # build 5 (b): absent with the rule off
    for setting in [s for s in SETTING_ORDER if s in full]:
        for reading in ("ticket", "labeller"):
            tab = class_table(full[setting], reading)
            if not tab:
                continue
            best = min(tab.values(), key=lambda c: c.chi2)
            comp = competitor(tab, best)
            iv = ivs.get(f"{setting}/{reading}")
            if iv is not None and iv.get("world") != best.id:
                iv = None  # an interval of another world is not this reading's
            g = grade(best.cls, best.mags, gold, undetermined=undetermined_of(iv))
            dchi = None if comp is None else comp.chi2 - best.chi2
            qdchi = None if dchi is None else dchi / max(1.0, best.nu)
            entry = dict(best=cand_json(best), grade=g, competitor=None if comp is None else cand_json(comp),
                         dchi2=dchi, dchi2_kind=dchi2_kind(best, comp), dchi2_quasi=qdchi, chi2_nu=best.nu,
                         R1={str(t): bool(best.nu > t) for t in T_FIT_READINGS},
                         R3={m: bool(dchi is not None and dchi <= v) for m, v in MARGIN.items()},
                         R3_quasi={m: bool(qdchi is not None and qdchi <= v) for m, v in MARGIN.items()},
                         classes=[dict(cls=list(c.cls), chi2=c.chi2, dchi2=c.chi2 - best.chi2, id=c.id,
                                       mags=_jsonable(c.mags)) for c in sorted(tab.values(), key=lambda c: c.chi2)],
                         magnitude_kind=magnitude_kind(best))
            if iv is not None:  # build 5 (b): the best world's magnitude intervals, as the grade read them
                entry["magnitude_intervals"] = _jsonable(iv)
            status = statuses.get(setting)
            if setting != primary and status is not None:  # build 4 (F3): grade only a resolved refitted reading
                st = status.get(id(best.hyd))
                entry["refit"] = None if st is None else {k: st[k] for k in ("id", "wide_chi2", "gap", "converged",
                                                                             "stop", "acted", "kept", "unresolved")}
                unres = narrow_unresolved(full[setting], reading, best, status)
                entry["unresolved"] = unres
                entry["graded"] = not unres
                if unres:
                    entry["grade"] = dict(correct=None, names_only=None, kind=None,
                                          reason=f"not graded: {len(unres)} {setting} world(s) stopped more than ln 10 "
                                                 f"above their {primary} world without converging and could change "
                                                 f"this reading ({', '.join(u['id'] for u in unres)})")
            readings[f"{setting}/{reading}"] = entry
    return readings


def rules(rec, search, full, gold, t_fit=None):
    """Step 9: the readings, then the rules of the primary setting, R1 at ``t_fit`` (OD8b: a grading setting, default
    the search's T_FIT). With the documented setting primary (H3b): R1, R2 and OD2's margin rule on the documented
    reading, the band check of an R2 or R3 rejection, and the censor mark of an ACCEPT (rules_documented). With the
    wide setting primary (build 5's runs, decide --setting both): build 5's rules, unchanged at the default T_fit
    (rules_wide)."""
    t_fit = grading_t_fit(t_fit)
    primary = primary_of(full)
    readings = build_readings(full, gold, primary)
    rec["readings"] = _jsonable(readings)
    if primary == "wide":
        return rules_wide(rec, search, full, gold, readings, t_fit)
    return rules_documented(rec, search, full, gold, readings, primary, t_fit)


def r1_reasons(prim, t_fit=T_FIT):
    """R1 of a reading (pure; the regrade tool applies it to a record): its best world's pooled chi2_nu above T_fit.
    ``prim`` is a reading as rules() builds it or as decision.json writes it (a non-finite chi2_nu is a string
    there)."""
    nu = _num(prim["chi2_nu"])
    if not (isinstance(nu, (int, float, np.floating)) and nu > t_fit):
        return []
    return [dict(rule="R1", detail=f"best world {prim['best']['id']} chi2_nu {nu:.3f} > {t_fit}")]


def fit_check_record(prim, key, t_fit=T_FIT):
    """decision.json 'fit_check' (pure; shared with the regrade tool): the statistic R1 reads (the pooled chi2_nu of
    the primary reading's best world), the T_fit applied (OD8b), whether R1 fires, the search's own T_FIT, and the
    best world's chi2, n, k and per-tag chi2/n."""
    best = prim["best"]
    return dict(chi2_nu=prim["chi2_nu"], T_fit=t_fit, chi2=best["chi2"], n=best["n"], k=best["k"],
                per_tag=best["per_tag_nu"], statistic="chi2_nu", reading=key, R1=bool(r1_reasons(prim, t_fit)),
                search_T_fit=T_FIT)


def rules_wide(rec, search, full, gold, readings, t_fit=T_FIT):
    """Build 5's rules on the wide reading (KL <= ln 3 on the observed delta chi2), unchanged; R1 at t_fit (OD8b;
    build 5's T_FIT by default)."""
    prim = readings.get("wide/ticket")
    reasons = []
    if prim is None:
        rec["decision"], rec["reasons"] = "REJECT", [dict(rule="R4", detail="no full-resolution candidates")]
        return
    best = prim["best"]
    rec["best"] = best
    rec["fit_check"] = fit_check_record(prim, "wide/ticket", t_fit)
    rec["class_table"] = prim["classes"]
    reasons += r1_reasons(prim, t_fit)
    reasons += r2_reasons(prim)
    if prim["R3"]["ln3"]:
        c = prim["competitor"]
        reasons.append(dict(rule="R3", detail=f"class {c['cls']} ({c['id']}) within delta chi2 "
                                              f"{prim['dchi2']:.3f} <= {MARGIN['ln3']:.4f} of the best class "
                                              f"{best['cls']} ({prim['dchi2_kind']})"))
    rec["reasons"] = reasons
    rec["decision"] = "REJECT" if reasons else "ACCEPT"
    # fits stopped by their budget (or threshold twins) give only an upper bound on their class's chi2 (section 9.3):
    # flagged, never decisive in build 1
    flags = []
    if prim["dchi2_kind"] != "exact":
        flags.append(f"delta chi2 to the nearest other class is {prim['dchi2_kind']}")
    near = prim["competitor"] is not None and prim["dchi2"] <= MARGIN["ln10"]
    if rec["decision"] == "ACCEPT" and near and prim["dchi2_kind"] != "exact":
        flags.append("ACCEPT with the nearest other class within ln 10 and not converged: a hidden R3 is possible")
    if any(r["rule"] == "R2b" for r in reasons) and prim["magnitude_kind"] != "exact":  # build 4 (F4)
        flags.append(f"R2b from a best world that did not converge ({prim['magnitude_kind']}): its magnitudes are "
                     "where that fit stopped")
    flags += interval_flags((prim.get("magnitude_intervals") or {}).get("magnitudes"))  # build 5 (b)
    for key in ("narrow/ticket", "narrow/labeller"):  # build 4 (F3)
        nr = readings.get(key)
        if nr is not None and nr.get("graded") is False:
            flags.append(f"{key} reading not graded: " + ", ".join(
                f"{u['id']} stopped {u['gap']:.1f} above its wide world" for u in nr["unresolved"])
                + " without converging, and could change it (F3)")
    rec["flags"] = flags
    rec["unlogged_input_reading"] = unlogged_input_reading(search, "wide", rec["decision"])


def unlogged_input_reading(search, primary, decision):
    """Study plan section 7, reported only: REJECT whenever an input had to be profiled with no documented range of its
    own (the DOL frequency's offset; frozen drive-command rows)."""
    w = search.ctx.world[primary]
    prof = []
    if any(q.name == "df" and not q.fixed for q in w.nuisance()):
        prof.append("DOL frequency (+-0.5 Hz print precision)" if primary == "wide" else
                    "DOL frequency (one constant offset within EN 50160's +-0.5 Hz)")
    if search.ctx.counts.get("frozen_cmd_rows") or search.ctx.counts.get("frozen_cmd_step_rows"):
        prof.append("frozen drive-frequency command rows")
    return dict(profiled=prof, decision="REJECT" if prof else decision)


# ------------------------------------------------------------------------------------------------ H3b: the rules

MARGIN_RULE = ("per-claim margin (OD2 (c)): R3 when the nearest other class lies within the power-0.10 margin "
               f"(delta chi2 <= {MARGIN['power_0.10']:.4f}); an ACCEPT needs no other class within ln 3 "
               f"({MARGIN['ln3']:.4f}); between the two the outcome is margin-dependent, reported apart. The "
               "nearest class is read on the expected delta chi2 (fit.expected), or on the observed one where no "
               "expected value could be computed (flagged). An expected value that is an upper bound (its refit did "
               "not converge) can only fall, so it cannot show 'no class within ln 3': with one at or below ln 10 "
               f"({MARGIN['ln10']:.4f}) the outcome is margin-dependent, not an ACCEPT (review of the H3b build)")


def _margin_comp(e):
    """The margin record's competitor from an expected-delta-chi2 entry: its class, world, kind, the class-best
    world's delta f, and the world the entry's value rests on (setting, delta f, slip factors; decide.band reads
    them)."""
    return dict(cls=e["cls"], id=e["id"], kind=e["kind"], df=e.get("df"), dchi2_observed=e["dchi2_observed"],
                refit_setting=e.get("refit_setting"), refit_source=e.get("refit_source"),
                refit_df=e.get("refit_df", e.get("df")), refit_ks=e.get("refit_ks") or e.get("ks") or {})


def primary_expected(search, full):
    """The expected delta chi2 of the primary reading (documented/ticket): its best world against every other class
    within the window (fit.expected.expected_table), gold-blind."""
    from ..fit.expected import expected_table

    tab = class_table(full[primary_of(full)], "ticket")
    if not tab:
        return None
    best = min(tab.values(), key=lambda c: c.chi2)
    return expected_table(search, tab, best)


def margin_verdict(exp, prim=None, target=None):
    """OD2 (c) on a reading: 'R3' (the nearest other class within power 0.10), 'margin-dependent' (beyond power
    0.10, within ln 3) or 'clear' (beyond ln 3, or no other class), from the expected delta chi2 record ``exp``
    (fit.expected.expected_table) or, without one, from the reading's observed delta chi2 (OD2's fallback, flagged).
    'clear' also needs every entry at or below ln 10 to be more than an upper bound (a converged refit, or the
    observed fallback, which OD2 allows with its flag): an upper bound can only fall, so it cannot show the ACCEPT's
    margin, and the verdict is then margin-dependent, reason 'upper bound' (review of the H3b build, 2026-10-17; on
    k13102 an upper bound of 3.03 had given an ACCEPT that converged at 2.62). An upper bound at or below power 0.10
    still shows R3 (the true value is lower still). ``target``: the world the expected delta chi2 is measured from
    (its noise-free prediction), as decision.json writes it; the reading's best world when None. A6 fixes (D3,
    2026-10-17): the record keeps that world's stop ('target'), and flags a target that did not converge, as build
    5's 'best stop: budget' did (k13083). Pure: the regrade tool reads it from the record."""
    pw, l3, l10 = MARGIN["power_0.10"], MARGIN["ln3"], MARGIN["ln10"]
    tgt = target if target is not None else (prim or {}).get("best")
    flags, comp, d, kind = [], None, None, "none"
    outside, reason, unresolved = 0, "nearest", []
    ents = []
    if exp is None:
        if prim is not None and prim.get("competitor") is not None:
            c = prim["competitor"]
            d, kind = prim["dchi2"], "observed"
            nu = c.get("nuisance") or {}
            comp = dict(cls=c["cls"], id=c["id"], kind="observed", df=nu.get("df"), dchi2_observed=prim["dchi2"],
                        refit_setting=c.get("setting"), refit_source="the competitor's class-best world (observed)",
                        refit_df=nu.get("df"), refit_ks={k: v for k, v in nu.items() if k.startswith("ks@")})
            flags.append("the expected delta chi2 was not computed: the observed delta chi2 decides the margin "
                         "(OD2's fallback)")
    else:
        ents = exp.get("entries") or []
        outside = len(exp.get("outside_window") or [])
        if ents:
            n = min(ents, key=lambda e: e["dchi2"])
            d = n["dchi2"]
            kind = "observed" if n["kind"] == "observed" else "expected"
            comp = _margin_comp(n)
            obs = [e["id"] for e in ents if e["kind"] == "observed"]
            if obs:
                flags.append(f"the observed delta chi2 stands in for the expected one for {obs} (OD2's fallback: "
                             + "; ".join(e.get("note", "") for e in ents if e["kind"] == "observed") + ")")
    verdict = "clear" if d is None else ("R3" if d <= pw else ("margin-dependent" if d <= l3 else "clear"))
    unresolved = [e for e in ents if e["kind"] == "upper bound" and e["dchi2"] <= l10]
    if verdict == "clear" and unresolved:
        u = min(unresolved, key=lambda e: e["dchi2"])
        verdict, reason, d, kind, comp = "margin-dependent", "upper bound", u["dchi2"], "expected", _margin_comp(u)
        flags.append(f"margin-dependent on an upper bound: the expected delta chi2 of {u['cls']} ({u['id']}), "
                     f"{u['dchi2']:.3f}, did not converge ({u.get('rounds', '?')} refit rounds; {u.get('note')}), so "
                     f"it cannot show that no class lies within ln 3; every class at or below ln 10 must be resolved "
                     "for an ACCEPT")
    elif verdict == "margin-dependent":
        for e in unresolved:
            if e["dchi2"] > pw:
                flags.append(f"the expected delta chi2 of {e['cls']} ({e['id']}), {e['dchi2']:.3f}, is an upper "
                             "bound (its refit did not converge): the class may lie nearer")
    tg = None
    if tgt:  # D3: the target world's stop (build 5's flag 'delta chi2 ... indeterminate (best stop: budget)')
        tg = dict(id=tgt.get("id"), converged=tgt.get("converged"), stop=tgt.get("stop"))
        if comp is not None and tgt.get("converged") is False:
            flags.append(f"the margin's delta chi2 is measured from {tgt.get('id')}, which did not converge (best "
                         f"stop: {tgt.get('stop')}): it is the margin from where that fit stopped, not from its "
                         "optimum")
    return dict(rule=MARGIN_RULE, verdict=verdict, dchi2=d, kind=kind, competitor=comp, reason=reason,
                unresolved=[e["id"] for e in unresolved], margins=dict(reject=pw, accept=l3, resolve=l10),
                outside_window=outside, target=tg, flags=flags)


GRADED_WORLD_RULE = (
    "the world R2 grades (owner decision of 2026-10-17, (a), on RESULTS-AVMIN-H3B-A6 section 9): on each reading of "
    "the primary setting (ticket and labeller), the lowest world of the best world's class that the decide found: the "
    "best world, or a point of its own magnitude profile (step 7: a refit of the best world's point or a point with "
    "the magnitude held, or the reference fit with it free) with a lower hydraulic chi2 whose answer is the best "
    "world's, every magnitude of its world recorded (decide.band.lowest_world_found: the band check's rule since the "
    "A6 fixes, D1). Gold-blind: the profiles run before the gold is read. R1 and the margin read the best world; on "
    "the ticket reading the censor mark reads the world graded too, and so does an R2b's band trigger")


def graded_world(best, interval_rec, setting, profile_of=None):
    """The world a reading of the primary setting grades (GRADED_WORLD_RULE; pure and gold-blind: decide computes it
    before the gold for the censor mark and again in the rules; the regrade tool reads the record's): ``best``, the
    reading's best world as decision.json writes it, or a lower point of its own magnitude profile in
    ``interval_rec`` (decision.json 'magnitude_interval'; none when the rule R2m is off).
    decide.band.lowest_world_found's record, with what the search for a lower world covered (review of the rule,
    2026-10-17): 'profiled', the magnitudes whose profile points were read (the profiles stop by their own rules, so
    'found' means found by them), and 'cut', those whose profile the CPU budget or a failure left without points (the
    search was cut there; R2 grades the lowest world found all the same). Both name hydraulic magnitudes only: the UV
    lamp's profile is never searched for a lower world. ``profile_of``: lowest_world_found's (the labeller reading of a
    UV train; profile_owner). In A6 (703108f), k13075's profile found a world 12.99 below its best world, which had
    stopped on its budget: the worn pump at 15.644, inside the tol, where the best world's 13.926 gave R2b."""
    from ..fit.classes import UV
    from .band import lowest_world_found

    worlds = (interval_rec or {}).get("worlds")
    out = lowest_world_found(best, worlds, setting, "the best world", partial_points=False, profile_of=profile_of)
    own = profile_of or (best or {}).get("id")
    ents = {}
    for wrec in worlds or []:
        if wrec.get("world") == own and wrec.get("setting") == setting:
            ents.update({n: e or {} for n, e in (wrec.get("magnitudes") or {}).items()
                         if n != UV and (e or {}).get("fault") != UV})
    out["profiled"] = sorted(n for n, e in ents.items() if e.get("points"))
    out["cut"] = sorted(n for n, e in ents.items() if not e.get("points") and (e.get("budget") or
                                                                               e.get("kind") == "error"))
    return out


def profile_owner(cands, reading):
    """The id of the world whose step-7 profile records hold the hydraulic profiles of ``reading``'s best world among
    ``cands`` (a primary setting's candidates): the ticket best's when the two best worlds share their hydraulic world
    (a UV option apart: fit.interval.interval_stage profiles a hydraulic world once, ticket first), else its own; None
    without candidates."""
    tt, tr = class_table(cands or [], "ticket"), class_table(cands or [], reading)
    if not tt or not tr:
        return None
    bt, br = min(tt.values(), key=lambda c: c.chi2), min(tr.values(), key=lambda c: c.chi2)
    return bt.id if br.hyd is bt.hyd else br.id


def primary_graded_world(full, interval_rec, primary):
    """Before the gold: the world the primary (ticket) reading's R2 will grade (graded_world of its best world), which
    the censor mark reads (fit.censor.censor_record); None without candidates."""
    tab = class_table(full[primary], "ticket")
    if not tab:
        return None
    return graded_world(cand_json(min(tab.values(), key=lambda c: c.chi2)), interval_rec, primary)


def _below(gw):
    """How far a graded world lies below its reading's best world (0.0 when it is the best world, or none)."""
    b = _num((gw or {}).get("below"))
    return b if isinstance(b, (int, float)) else 0.0


def apply_graded(entry, gold):
    """A reading of the primary setting graded at its 'graded_world' (pure, in place; decide and the regrade tool,
    after the reading is graded at its best world): when that world lies below the best world (GRADED_WORLD_RULE),
    'grade' becomes its grade, with the reading's intervals (R2m before R2b: W does not read the world's
    magnitudes), and the best world's own grade is kept as 'best_world_grade' (the grade the rule before 2026-10-17
    gave; review of the rule). Otherwise the reading is left as it is."""
    gw = entry.get("graded_world")
    if not _below(gw) > 0.0:
        return entry
    entry["best_world_grade"] = entry["grade"]
    entry["grade"] = grade(tuple(entry["best"]["cls"]), {k: _num(v) for k, v in (gw.get("mags") or {}).items()},
                           gold, undetermined=undetermined_of(entry.get("magnitude_intervals")))
    return entry


def documented_reasons(prim, margin, t_fit=T_FIT):
    """R1 at t_fit (r1_reasons; OD8b), R2 (decide's r2_reasons) and R3 (OD2's power-0.10 margin) of the primary
    reading."""
    best = prim["best"]
    reasons = r1_reasons(prim, t_fit)
    reasons += r2_reasons(prim)
    if margin["verdict"] == "R3":
        c = margin["competitor"]
        reasons.append(dict(rule="R3", detail=f"class {c['cls']} ({c['id']}) within {margin['kind']} delta chi2 "
                                              f"{margin['dchi2']:.3f} <= {MARGIN['power_0.10']:.4f} (power 0.10) "
                                              f"of the best class {best['cls']} ({c['kind']})"))
    return reasons


def needs_band_check(reasons):
    """A rejection is checked at the second-answer band when it rests on a second answer (R2 or R3) and nothing else
    rejects the task (R1, R0, R4)."""
    rules_ = {r["rule"] for r in reasons}
    return bool(rules_) and not rules_ & {"R1", "R0", "R4"} and bool(rules_ & {"R2", "R2a", "R2b", "R2m", "R3"})


def band_not_run():
    """decision.json 'band_check' when the reasons call for no check (needs_band_check false): what decide records,
    and what the regrade tool writes when the regraded reasons call for none (pure)."""
    return dict(status="not run", why="no R2 or R3 rejection without R1")


def _num(x):
    if isinstance(x, str):
        try:
            return float(x)
        except ValueError:
            return x
    return x


def band_outcome(rec, gold, t_fit=T_FIT):
    """Whether a rejection survives its band check (decide.band): 'not needed' -> it survives; a check whose fits
    finished ('fits_status' done; older records: 'status' done) -> the tight table's R2 and R3 decide, unless the
    check is incomplete; otherwise (its fits stopped, slip-dependent, not in the record) unknown. Pure: the regrade
    tool applies it to a recorded check, under its gold and T_fit.

    A6 fixes (D1, 2026-10-17; RESULTS-AVMIN-H3B-A6 sections 4.1, 4.3 and 10): the check never grades a tight best world
    that its own record shows is not the band's lowest world of that class.
    * R2 grades the lowest band world of the tight best's class that the check found (decide.band.lowest_band_world:
      the tight best, or a lower point of its own profile at the band), with the intervals at the band. The grade
      reads the magnitudes the record gives at that world (every one since the review; a record made at cb6bfa8 or
      before holds a point's profiled magnitude only). When they reject, the rejection survives whatever the others
      are; when they do not and a graded magnitude is not in the record there, the check is incomplete.
    * R3 at the band rests on the tight best's prediction (its margin record): when the check found a lower band world
      of that class and the survival would rest on R3 alone, the check is incomplete.
    * A tight best world whose chi2_nu is above T_fit while the documented best world's is not is a failed refit: the
      check is incomplete (k13104: 1.743 against 1.010, after an ISO 9906 2B projection).
    Review of the A6 fixes (2026-10-17): a profile point now records every magnitude of its world (so the lower world
    is graded on all of them; decide.band.lowest_band_world), and a CPU-budget stop inside the check's later stages
    makes it incomplete, as the module's rule says of a check the budget stops: a magnitude profile at the band that
    the budget cut (fit.interval.hyd_interval records 'budget'; the search for a lower band world of the class was cut
    with it), or an expected delta chi2 at the band that the budget cut ('budget') when no R2 at the band rejects (the
    margin then decides). Both stages catch the budget's stop, so the fits record 'done'.
    An incomplete check (status 'incomplete', 'incomplete' saying why) leaves the rejection unconfirmed at the
    second-answer band: band-dependent (documented_outcome)."""
    from .band import lowest_band_world

    st = rec.get("status")
    if st == "not needed":
        return dict(survives=True, tight_reasons=None, tight_outcome=None)
    fs = rec.get("fits_status", st)
    if fs != "done" or not rec.get("best"):
        return dict(survives=None, tight_reasons=None, tight_outcome=None)
    b = rec["best"]
    why = []
    nu, pnu = _num(b.get("nu")), _num(rec.get("primary_chi2_nu"))
    if isinstance(nu, (int, float)) and nu > t_fit and not (isinstance(pnu, (int, float)) and pnu > t_fit):
        why.append(f"the tight best world {b['id']} has chi2_nu {nu:.3f} > T_fit {t_fit}, while the documented best "
                   f"world's is {'-' if pnu is None else f'{pnu:.3f}'}: a failed band refit")
    iv = rec.get("intervals_reading")
    if iv is not None and iv.get("world") != b["id"]:
        iv = None
    cut = sorted(n for n, e in ((iv or {}).get("magnitudes") or {}).items() if (e or {}).get("budget"))
    if cut:  # review of the A6 fixes: the check's profile at the band stopped on the CPU budget
        why.append(f"the magnitude profile of {cut} at the tight best {b['id']} stopped on the CPU budget: the "
                   f"check's search for a lower band world of {b['cls']}, and R2m at the band, were cut")
    low = lowest_band_world(rec)
    und = undetermined_of(iv)
    gm = gold.get("magnitudes") or {}
    # a magnitude the record does not give at that world is not graded against its tol; one not determinable at the
    # band is still R2m (its value is not read)
    known = dict(gold, magnitudes={f: v for f, v in gm.items() if f not in low["unknown"] or f in (und or {})})
    g = grade(tuple(b["cls"]), {k: _num(v) for k, v in low["mags"].items()}, known, undetermined=und)
    lb = dict(b, id=low["id"], converged=low["converged"], stop=low["stop"])
    pseudo = dict(best=lb, grade=g, magnitude_intervals=iv,
                  magnitude_kind="exact" if low["converged"] else f"indeterminate (best stop: {low['stop']})")
    reasons = r2_reasons(pseudo)
    graded_unknown = [f for f in low["unknown"] if (gm.get(f) or {}).get("value") is not None
                      and f != "reverse_rotation" and f not in (und or {})]
    if not reasons and graded_unknown:
        why.append(f"the lowest band world of {b['cls']} the check found, {low['at']} ({low['below']:.2f} below the "
                   f"tight best), grades correct on the magnitudes its record gives ({sorted(low['mags'])}), but "
                   f"{graded_unknown} at that world are not in the record")
    m = rec.get("margin") or {}
    if not reasons and (rec.get("expected_dchi2") or {}).get("budget"):  # review of the A6 fixes: the margin decides
        why.append("the expected delta chi2 at the band stopped on the CPU budget, and no R2 at the band rejects: "
                   "the margin there (R3) cannot be read")
    if m.get("verdict") == "R3":
        c = m["competitor"]
        if not reasons and low["below"] > 0.0:
            why.append(f"R3 at the band rests on the tight best's prediction, but the check found a band world of "
                       f"{b['cls']} {low['below']:.2f} below it ({low['at']})")
        reasons.append(dict(rule="R3", detail=f"at the second-answer band: class {c['cls']} ({c['id']}) within "
                                              f"{m['kind']} delta chi2 {m['dchi2']:.3f} <= "
                                              f"{MARGIN['power_0.10']:.4f} of {b['cls']}"))
    graded = dict(low, grade=g)
    if why:
        return dict(status="incomplete", incomplete=why, graded=graded, survives=None, tight_reasons=None,
                    tight_outcome=None, tight_grade=g)
    survives = bool(reasons)
    tight = "REJECT" if survives else ("MARGIN_DEPENDENT" if m.get("verdict") == "margin-dependent" else "ACCEPT")
    return dict(status="done", incomplete=[], graded=graded, survives=survives, tight_reasons=reasons,
                tight_outcome=tight, tight_grade=g)


def documented_outcome(reasons, band, margin, censor):
    """The decision from the primary reading's reasons, its band check, its margin record and its censor record
    (H3b; pure, shared with the regrade tool): ACCEPT (marked censored when a G row binds it), REJECT,
    MARGIN_DEPENDENT (no rule fired, but another class lies between power 0.10 and ln 3, or at an unresolved upper
    bound at or below ln 10) or BAND_DEPENDENT (an R2 or R3 rejection that does not survive the second-answer band,
    whose check did not finish, or, under the trigger 'df', that rests on a world with a slip factor off print). The
    regrade tool alone can also give NEEDS_RERUN: the regraded rejection needs a band check the record does not
    hold."""
    rules_ = {r["rule"] for r in reasons}
    censored = False
    if not reasons:
        if margin["verdict"] == "margin-dependent":
            c = margin["competitor"]
            if margin.get("reason") == "upper bound":
                return dict(decision="MARGIN_DEPENDENT", censored=False,
                            detail=f"no rule fired, but class {c['cls']} ({c['id']}) lies at an expected delta chi2 "
                                   f"of at most {margin['dchi2']:.3f}, an upper bound (its refit did not converge), "
                                   f"at or below ln 10 ({MARGIN['ln10']:.4f}): it cannot show that no class lies "
                                   f"within ln 3 ({MARGIN['ln3']:.4f}): margin-dependent, reported apart")
            return dict(decision="MARGIN_DEPENDENT", censored=False,
                        detail=f"no rule fired, but class {c['cls']} ({c['id']}) lies at {margin['kind']} delta chi2 "
                               f"{margin['dchi2']:.3f}: beyond power 0.10 ({MARGIN['power_0.10']:.4f}), within ln 3 "
                               f"({MARGIN['ln3']:.4f}): margin-dependent, reported apart")
        censored = bool(censor and censor.get("censors"))
        det = "no rule fired"
        if censored:
            det += ("; censored: " + "; ".join(f"{x['world']} on {', '.join(x['g_rows'])}"
                                               for x in censor["binding"])
                    + " (G rows): never counted as evidence that the task is valid")
        return dict(decision="ACCEPT", censored=censored, detail=det)
    if not needs_band_check(reasons):
        return dict(decision="REJECT", censored=False, detail="; ".join(sorted(rules_)))
    st = (band or {}).get("status")
    if st == "not in the record" or (band or {}).get("needs_rerun"):  # the regrade tool's case only
        return dict(decision=NEEDS_RERUN, censored=False,
                    detail=f"{'; '.join(sorted(rules_))} at the EN 50160 band; the band check this rejection needs is "
                           f"not in the record ({(band or {}).get('why', st)}): its outcome is unknown until a rerun")
    s = (band or {}).get("survives")
    if s is True or st in (None, "not run"):
        det = "; ".join(sorted(rules_))
        if st == "done":  # A6 fixes (D2): what the survival rests on, and on which world
            det += " (survives the second-answer band" + _band_there(band) + ")"
        return dict(decision="REJECT", censored=False, detail=det)
    if st == "slip-dependent":
        return dict(decision="BAND_DEPENDENT", censored=False,
                    detail=f"{'; '.join(sorted(rules_))} at the EN 50160 band, resting on "
                           f"{(band.get('need') or {}).get('off_print')} with a slip factor off print inside "
                           f"+-{band.get('band_hz')} Hz; under the trigger 'df' (|delta f| alone) they are not "
                           "refitted, so the rejection is not confirmed at the second-answer band (slip at print): "
                           "slip-dependent, band-dependent, reported apart")
    if s is False:
        return dict(decision="BAND_DEPENDENT", censored=False,
                    detail=f"{'; '.join(sorted(rules_))} at the EN 50160 band, but not at the second-answer band "
                           f"(+-{band.get('band_hz')} Hz, slip at print): there {band.get('tight_outcome')}"
                           f"{_band_there(band, rules=False)}; band-dependent, reported apart")
    if band.get("incomplete"):  # A6 fixes (D1, D2): the fits finished, but the check could not confirm the rejection
        return dict(decision="BAND_DEPENDENT", censored=False,
                    detail=f"{'; '.join(sorted(rules_))} at the EN 50160 band; its band check is incomplete ("
                           + "; ".join(band["incomplete"]) + "): not confirmed at the second-answer band, "
                           "band-dependent")
    return dict(decision="BAND_DEPENDENT", censored=False,
                detail=f"{'; '.join(sorted(rules_))} at the EN 50160 band; its band check did not finish "
                       f"({band.get('why', st)}): not confirmed at the second-answer band, band-dependent")


def _band_there(band, rules=True):
    """decision.md's and outcome_detail's words for a finished band check (A6 fixes, D2): the rules at the band and
    the world graded there (the tight best, or the lower band world of its class the check found)."""
    out = ""
    if rules:
        out += ": there " + ("; ".join(sorted({r["rule"] for r in band.get("tight_reasons") or []})) or "-")
    gw = band.get("graded") or {}
    if gw.get("id") is not None:
        out += f"; graded: {gw['id']}" + (f", {gw['at']}, {gw['below']:.2f} below the tight best"
                                          if (gw.get("below") or 0.0) > 0.0 else "")
    return out


def documented_flags(readings, key, margin, band, decision, reasons, primary, censor, cont=None):
    """The flags of a documented-primary decision (reported, never decisive)."""
    prim = readings[key]
    flags = list(margin.get("flags") or [])
    for w in (cont or {}).get("worlds") or []:  # owner decision (B), review: a continued fit that crossed its class
        for c in w.get("crossed") or []:
            below = _num(c.get("below"))
            flags.append(f"continued fit of {w['id']} crossed into the answer {c['answer']} at chi2 "
                         f"{_num(c['chi2']):.2f} (round {c['round']}"
                         + (f", {below:.2f} below the world kept" if isinstance(below, (int, float)) else "")
                         + "): not kept; the world ends there and its class keeps the lowest world of its own class")
    gw = prim.get("graded_world")
    if any(r["rule"] == "R2b" for r in reasons):
        if _below(gw) > 0.0:  # owner decision of 2026-10-17, (a): F4's flag, of the world graded
            if gw.get("converged") is False:
                flags.append(f"R2b from {gw['at']}, a fit that did not converge (stop: {gw.get('stop')}): its "
                             "magnitudes are where that fit stopped")
        elif prim.get("magnitude_kind", "exact") != "exact":  # build 4 (F4)
            flags.append(f"R2b from a best world that did not converge ({prim['magnitude_kind']}): its magnitudes "
                         "are where that fit stopped")
    if gw is not None and gw.get("cut") and any(r["rule"] == "R2b" for r in reasons):
        flags.append(f"R2b graded the lowest world of {prim['best']['cls']} found before the search was cut: the "
                     f"magnitude profile of {gw['cut']} has no points (CPU budget or failure)")
    if _below(gw) > 0.0:
        flags.append(f"R2 graded the lowest world of {prim['best']['cls']} the decide found, {gw['at']}, "
                     f"{_below(gw):.2f} below the best world {prim['best']['id']} (owner decision of 2026-10-17): "
                     "R1 and the margin read the best world")
    flags += interval_flags((prim.get("magnitude_intervals") or {}).get("magnitudes"))  # build 5 (b)
    for k in ("wide/ticket", "wide/labeller", "narrow/ticket", "narrow/labeller"):  # build 4 (F3)
        nr = readings.get(k)
        if nr is not None and nr.get("graded") is False:
            flags.append(f"{k} reading not graded: " + ", ".join(
                f"{u['id']} stopped {_num(u['gap']):.1f} above its {primary} world" for u in nr["unresolved"])
                + " without converging, and could change it (F3)")
    if band:
        if band.get("slip_dependent") and decision == "REJECT":
            flags.append(f"slip-dependent: the rejection rests on {band['slip_dependent']}, whose slip factor lies "
                         "off print inside the second-answer band")
        if band.get("status") == "slip-dependent":
            flags.append(f"slip-dependent rejection: {band['slip_dependent']} lie inside the second-answer band by "
                         "delta f but with a slip factor off print, and the trigger 'df' does not refit them: "
                         "band-dependent")
        if band.get("status") == "not in the record" or band.get("needs_rerun"):
            flags.append("the band check this rejection needs is not in the record: a rerun is needed")
        # A6 fixes (D2, 2026-10-17): the check's own flags reach the decision's: why it is incomplete, the tight best
        # world's stop, the world graded at the band, and the tight intervals' flags
        if band.get("status") == "incomplete":
            flags += [f"band check incomplete: {w}" for w in (band.get("incomplete") or [band.get("why")])]
        tb = band.get("best") or {}
        if tb and band.get("fits_status", band.get("status")) == "done":
            if tb.get("converged") is False:
                rf = next((r for r in band.get("refits") or [] if r.get("id") == tb.get("id")), {})
                flags.append(f"at the second-answer band: the tight best world {tb.get('id')} did not converge (it "
                             f"stopped on '{tb.get('stop')}'" + (f"; kept from {rf['kept']} of the band refit's "
                                                                 f"{len(rf.get('rounds') or [])} rounds"
                                                                 if rf.get("kept") else "") + ")")
            gw = band.get("graded") or {}
            if (gw.get("below") or 0.0) > 0.0:
                flags.append(f"at the second-answer band: graded the lowest band world of {tb.get('cls')} the check "
                             f"found, {gw.get('at')}, {gw['below']:.2f} below the tight best"
                             + (f" (its record gives {sorted(gw.get('mags') or {})} there, not {gw['unknown']})"
                                if gw.get("unknown") else ""))
            flags += [f"at the second-answer band: {f}"
                      for f in interval_flags((band.get("intervals_reading") or {}).get("magnitudes"))]
        for f in (band.get("margin") or {}).get("flags") or []:  # review of the H3b build: the tight table's margin
            flags.append(f"at the second-answer band: {f}")
    if decision == "ACCEPT" and censor and censor.get("censors"):
        flags.append("censored ACCEPT: " + "; ".join(f"{x['world']} on {', '.join(x['g_rows'])}"
                                                      for x in censor["binding"])
                     + " (G rows bind it): reported apart, never counted as evidence that the task is valid")
    return flags


def rules_documented(rec, search, full, gold, readings, primary, t_fit=T_FIT):
    """H3b (OD1 (b), OD2 (c)) on the documented reading: R1 at t_fit (OD8b: a grading setting, the search's T_FIT by
    default); R2 (R2a, R2m before R2b) as before, graded at the lowest world of the best world's class the decide
    found (owner decision of 2026-10-17, (a): graded_world, recorded as the reading's 'graded_world'); R3 when the
    nearest other class lies within power 0.10 on the expected delta chi2; an R2 or R3 rejection (no R1) checked at
    the second-answer band (decide.band); the outcome by documented_outcome; an ACCEPT marked censored when a G row
    binds it (fit.censor)."""
    key = f"{primary}/ticket"
    prim = readings.get(key)
    if prim is None:
        rec["decision"], rec["reasons"] = "REJECT", [dict(rule="R4", detail="no full-resolution candidates")]
        return
    best = prim["best"]
    rec["primary"] = dict(setting=primary, reading=key, rules=RULES_H3B)
    rec["best"] = best
    rec["fit_check"] = fit_check_record(prim, key, t_fit)
    rec["class_table"] = prim["classes"]
    pj = rec["readings"][key]
    # owner decision of 2026-10-17, (a): R2 grades the lowest world of the best world's class the decide found; the
    # labeller reading of the primary setting by the same rule (review: a world shared by the two readings graded
    # two ways)
    for reading in ("ticket", "labeller"):
        e = rec["readings"].get(f"{primary}/{reading}")
        if e is not None:
            e["graded_world"] = dict(graded_world(e["best"], rec.get("magnitude_interval"), primary,
                                                  profile_owner(full.get(primary), reading)),
                                     rule=GRADED_WORLD_RULE)
            apply_graded(e, gold)
    margin = _jsonable(margin_verdict(full.get("expected"), prim))
    pj["margin"] = margin
    rec["margin"] = margin
    reasons = documented_reasons(pj, margin, t_fit)
    if needs_band_check(reasons):
        from .band import band_check

        search.log("band check: an R2 or R3 rejection is checked at the second-answer band")
        band = band_check(search, full, gold, reasons, margin, log=search.log, t_fit=t_fit,
                          graded=pj["graded_world"])
    else:
        band = band_not_run()
    rec["band_check"] = _jsonable(band)
    censor = rec.get("censor") or _jsonable(full.get("censor"))
    out = documented_outcome(reasons, rec["band_check"], margin, censor)
    rec["reasons"] = reasons
    rec["decision"] = out["decision"]
    rec["outcome_detail"] = out["detail"]
    rec["censored"] = out["censored"]
    rec["flags"] = documented_flags(rec["readings"], key, margin, rec["band_check"], rec["decision"], reasons,
                                    primary, censor, rec.get("continued_fits"))
    rec["unlogged_input_reading"] = unlogged_input_reading(search, primary, rec["decision"])


def r2_reasons(prim):
    """The R2 reasons of the primary reading (decision.json level, so the regrade tool applies the same code). Build 4
    (F4): an R2b reason says whether the best world's fit converged (when the reading carries magnitude_kind; older
    records do not). Build 5 (b): a magnitude not determinable from the agent's view gives R2m, checked before R2b,
    with its interval; a determinable magnitude off tol beside it still gives R2b. Owner decision of 2026-10-17, (a):
    on a reading that carries 'graded_world' (graded_world), an R2b gives the world graded in its fields
    (graded_world_id, graded_below, graded_converged, graded_stop, graded_magnitude_kind: 'exact' when that world's
    fit converged), whichever world it is; F4's fields (best_stop, best_converged, magnitude_kind) still describe the
    best world. When the world graded lies below the best world, the detail names it too."""
    g, best = prim["grade"], prim["best"]
    if g["correct"]:
        return []
    gw = prim.get("graded_world")

    def f4(r):
        if "magnitude_kind" in prim:
            r.update(best_stop=best["stop"], best_converged=best["converged"], magnitude_kind=prim["magnitude_kind"])
        if r["rule"] == "R2b" and gw is not None:
            if _below(gw) > 0.0:
                r["detail"] += (f" (at {gw['at']}, the lowest world of its class the decide found, {_below(gw):.2f} "
                                "below the best world)")
            r.update(graded_world_id=gw.get("id"), graded_below=_below(gw), graded_converged=gw.get("converged"),
                     graded_stop=gw.get("stop"),
                     graded_magnitude_kind="exact" if gw.get("converged") else
                     f"indeterminate (graded stop: {gw.get('stop')})")
        return r

    if g["kind"] == "R2m":
        mags = (prim.get("magnitude_intervals") or {}).get("magnitudes") or {}
        keys = ("fault", "lo", "hi", "W", "kind", "plausible")
        out = [f4(dict(rule="R2m", detail="; ".join(g["undetermined"]),
                       intervals={n: {k: mags.get(n, {}).get(k) for k in keys} for n in g["not_determinable"]},
                       borderline=any(borderline(mags.get(n)) for n in g["not_determinable"])))]  # decision B
        if g["off_tol"]:
            out.append(f4(dict(rule="R2b", detail="; ".join(g["off_tol"]))))
        return out
    r2 = dict(rule=g["kind"] or "R2", detail=g["reason"])
    if r2["rule"] == "R2b":
        f4(r2)
    return [r2]


def dchi2_kind(best, comp):
    """Whether the observed delta chi2 is exact (both worlds converged fits), an upper bound (the competitor stopped
    on its budget or is a threshold twin: its class can only fit better) or indeterminate (the best did not
    converge)."""
    if comp is None:
        return "none"
    b_ok, c_ok = best.hyd.converged, comp.hyd.converged
    if b_ok and c_ok:
        return "exact"
    if b_ok:
        return f"an upper bound (competitor stop: {comp.hyd.stop})"
    if c_ok:
        return f"indeterminate (best stop: {best.hyd.stop})"
    return f"indeterminate (best stop: {best.hyd.stop}; competitor stop: {comp.hyd.stop})"


def cand_json(c):
    hf = c.hyd
    per_tag = {t: hf.tag_chi2[t] / max(hf.tag_n[t], 1) for t in hf.tag_chi2}
    return _jsonable(dict(id=c.id, cls=list(c.cls), chi2=c.chi2, n=c.n, k=c.k, nu=c.nu, mags=c.mags, uv=c.uv,
                          setting=c.setting, hyd_chi2=hf.chi2, hyd_n=hf.n, converged=hf.converged, stop=hf.stop,
                          nuisance={k: v for k, v in hf.p.items() if not k.startswith("f:")},
                          fault_params={k: v for k, v in hf.p.items() if k.startswith("f:")},
                          at_bound=hf.at_bound, out_of_range=hf.out_of_range, member=hf.member,
                          constraint=hf.constraint, note=hf.note, per_tag_nu=per_tag, labeller_ok=c.labeller_ok))


def hyp_table(search):
    out = []
    for hf in search.fits:
        row = dict(id=hf.id, mode=hf.mode, setting=hf.setting, chi2=hf.chi2, n=hf.n, k=hf.k,
                   chi2_total_est=search.total(hf, setting=hf.setting) if hf.setting in search.uv or not
                   search.uv else None, mags=hf.mags, converged=hf.converged, stop=hf.stop,
                   nsim=hf.nsim, njac=hf.njac, cpu_s=hf.cpu, at_bound=hf.at_bound,
                   out_of_range=hf.out_of_range, note=hf.note)
        if hf.short:  # speed-up B: this single's short-round decision (stopped early or continued)
            row["short_round"] = hf.short
        out.append(_jsonable(row))
    return out


def cost_table(search):
    """Cost fields. 'simulations' counts the fits' evaluations (as before). simulations_solved / simulations_reused
    split every residual evaluation's simulation (fits, scans, null-effect tests, twins) into opsim solves and exact
    repeats served from the worlds' memo (model.world.BaseWorld.simulate_memo). Speed-up A: batch_calls counts the
    stacked calls (a Jacobian's columns; since build 4 also a pair's scan points, Search.scan_pair),
    simulations_batched the solves made in stacked calls (part of simulations_solved)."""
    worlds = list(getattr(search.ctx, "world", {}).values())
    solved = sum(w.sim_count["solved"] for w in worlds if hasattr(w, "sim_count"))
    reused = sum(w.sim_count["reused"] for w in worlds if hasattr(w, "sim_count"))
    bc = [w.batch_count for w in worlds if hasattr(w, "batch_count")]
    fallback = {}
    for b in bc:  # review of the H3b build: the cases of stacked calls solved one by one, by the reason
        for why, n in (b.get("fallback") or {}).items():
            fallback[why] = fallback.get(why, 0) + n
    return _jsonable(dict(stage_cpu_s=search.stage_cpu, search_cpu_s=search.cpu(),
                          simulations=int(sum(h.nsim for h in search.fits)), fits=len(search.fits),
                          simulations_solved=int(solved), simulations_reused=int(reused),
                          batch_calls=int(sum(b["calls"] for b in bc)),
                          simulations_batched=int(sum(b["stacked"] for b in bc)), batch_fallback=fallback))


__all__ = ["decide", "agentview_hash", "json"]
