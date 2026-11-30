"""H3b (owner decision OD1 (b), 2026-10-17): the band check of a rejection (AVMIN.md section 17k).

AV-min fits once, in the documented setting at the EN 50160 band (one constant DOL frequency offset within +-0.5 Hz)
with the IEC slip (each running motor's slip factor 0.8-1.2, 0.7-1.3 below 1 kW). That is the reading for absence
claims, so an ACCEPT is decided there (DOCONLY-DESIGN-2026-10-15 section 2.1, cautious per claim; Decisions B1 (a) and
B2 (i)). A rejection (R2: the best world grades wrong; R3: another class fits as well) claims that a second answer
exists, which needs the second-answer band: the grid code's +-0.05 Hz with the slip at print (setting 'tight').

The check (band_check), after the gold, only for an R2 or R3 rejection without R1:
* the worlds behind the rejection (behind_rejection): the primary reading's best world (R2 and R3), the world R3's
  delta chi2 rests on (OD2's nearest class by the expected delta chi2: the competitor refitted to the best world's
  noise-free prediction, fit.expected, whose delta f and slip factors the entry records), for R2m, the profile
  points inside the not-determinable interval, and, for R2b, the world R2 graded when it is not the best world (a
  lower point of its own profile; owner decision of 2026-10-17, (a): decide.pipeline.graded_world);
* the trigger (band_need, BAND_TRIGGER): a world behind the rejection that lies off the second-answer band, by its
  delta f (|delta f| > 0.05 Hz) or, under the default trigger 'df+slip', by a slip factor off print (more than
  KS_TOL from 1). Review of the H3b build (2026-10-17): on a lone DOL motor delta f and k_s trade almost exactly
  (design Default 29), so a world inside +-0.05 Hz with k_s 1.2 has the speed of one outside it at print, and B2 (i)
  asks a rejection's fits to keep the printed slip (design section 6 items 3-4). Under OD1's literal trigger 'df'
  (|delta f| alone) such a world is not refitted, and a rejection that rests on it is 'slip-dependent': not confirmed
  at the second-answer band, so band-dependent (design section 2.1: a label backed only by worlds with k_s off 1 is
  reported as slip-dependent);
* when nothing triggers, the check is not needed: the rejection stands;
* otherwise the tight table: the primary reading's class table with every class-best world within EXP_WINDOW of the
  table's best that is not yet a world of the second-answer band refitted inside it (refit_tight: from its own point,
  delta f clipped and the slip at print, BAND_JAC Jacobians a round until it converges, stops for another reason,
  stalls or has had BAND_ROUNDS rounds; A6 fixes: after an ISO 9906 2B projection the next round fits in the whole
  band box from the projected point, and a start that ends on an unconverged stop other than its budget is followed
  by a second start, the band box's centre, as F3 gave the narrow refits), repeated while the tight table's best, or a
  class within the window of it, is still a documented world (at most BAND_STEPS times; a table still holding one is
  incomplete). Then its R2 and its R3 (OD2's margin rule on the expected delta chi2 of the tight best against the
  other classes of the tight table, each refitted inside the band: fit.expected with setting 'tight'). R2 grades the
  lowest band world of the tight best's class that the check found: the tight best, or a lower point of its own
  magnitude profile at the band, profiled when its names match the gold's (lowest_band_world; A6 fixes, D1: the
  build's premise, 'the tight best is then the band's best', failed on k13104 and k13088, where a refit stopped above
  band worlds the profile then found);
* the rejection survives when the band still gives R2 or R3. If it does not, the outcome is band-dependent (reported
  apart, neither an ACCEPT nor a REJECT). A check stopped by the CPU budget, or by any failure, is incomplete, and the
  outcome is then band-dependent too (the rejection is not confirmed at the second-answer band). So is a check whose
  fits finished but which cannot confirm the rejection (decide.pipeline.band_outcome, A6 fixes): a tight best world
  with chi2_nu above T_fit (a failed refit), a lower band world whose recorded magnitudes cannot settle R2, or an R3
  that rests on a tight best below which the check found a band world of its class. Review of the A6 fixes
  (2026-10-17): the budget's stop inside the profile at the band, or inside the expected delta chi2 at the band when
  the margin decides, makes the check incomplete too (those stages catch it, so the fits record 'done'); and a
  profile point records every magnitude of its world, so a lower band world is graded on all of them.
Its refits are not worlds of the search (not in 'hypotheses' or the class tables); they are in 'band_check'. The gold
is read only to decide whether a check is needed and to grade the tight best: the tight table itself is gold-blind,
so the regrade tool can regrade a check it finds in the record. This is a departure from P10 (AVMIN.md: the gold is
read after every fit is done): the band check's fits come after the gold, and whether they run depends on it.
"""

from __future__ import annotations

import time

from ..errors import BudgetExceeded
from ..fit.classes import UV, class_table, make_cands, within_parsimony
from ..fit.expected import EXP_WINDOW, expected_table
from ..fit.lm import CONV_DCHI2
from ..fit.search import T_FIT
from ..model.nuisance import TIGHT, setting_family

BAND_JAC = 4  # Jacobians per refit round (as the narrow refits)
BAND_ROUNDS = 4  # rounds a refit at most
BAND_STEPS = 4  # times the tight table may call for more refits
BAND_BUDGET_S = 900.0  # CPU-s the check may use beyond the decide's budget (it runs after step 7)
KS_TOL = 0.01  # a slip factor further than this from 1 is 'off print'
TRIGGERS = ("df+slip", "df")  # df+slip: delta f or a slip factor off the band (B2 (i)); df: OD1's literal trigger
BAND_TRIGGER = "df+slip"  # review of the H3b build (2026-10-17); an owner choice (AVMIN.md section 17k)
BAND_RULE = (
    "band check (H3b, OD1 (b)): an R2 or R3 rejection (no R1) of the documented reading, fitted at the EN 50160 band "
    "with the IEC slip, is checked at the second-answer band (the grid code's +-0.05 Hz, slip at print) when a world "
    "behind it (the best world; the world R3's expected delta chi2 rests on; R2m's profile points inside its "
    "interval; for R2b, the world R2 graded when it is a lower point of the best world's profile) lies off that band: "
    f"|delta f| > 0.05 Hz, or (trigger 'df+slip', the default) a slip factor more than {KS_TOL} from 1. Under the "
    "trigger 'df' (|delta f| alone) a rejection resting on a world with a slip factor off print is slip-dependent: "
    "not confirmed at the band, band-dependent. The tight table is the reading's class table "
    f"with every class-best world within {EXP_WINDOW:.2f} of its best that is not a world of the band refitted inside "
    f"it ({BAND_JAC} Jacobians a round, at most {BAND_ROUNDS} rounds a start; after an ISO 9906 2B projection the next "
    "round fits in the whole band box from the projected point; a start that ends unconverged on a stop other than "
    "its budget is followed by a second start at the band box's centre), repeated while its best or a class near it "
    f"is still a documented world (at most {BAND_STEPS} times, else incomplete); its R2 (the lowest band world of the "
    "tight best's class the check found, its own profile points included, graded, with its intervals at that band "
    "when its names match the gold's) and its R3 (OD2's rule on the expected delta chi2, each competitor refitted "
    "inside the band) decide whether the rejection survives. If it does not, the outcome is band-dependent, reported "
    "apart; so it is when the check runs out of CPU (in its refits, its profile at the band, or the expected delta "
    "chi2 at the band when the margin decides) or fails, or cannot confirm the rejection: a tight best with "
    "chi2_nu above T_fit (a failed refit), a lower band world whose recorded magnitudes cannot settle R2, or an R3 "
    "resting on a tight best below which the check found a band world of its class (incomplete).")


class _Incomplete(Exception):
    """The tight table could not be completed (recorded as status 'incomplete')."""


def band_half_width():
    """The second-answer band's half-width, Hz (families.json documented.bands.second_answers)."""
    return float(setting_family(TIGHT)["dol_df_hz"][1])


def off_band(p, half=None):
    """Whether a world's DOL frequency offset lies outside the second-answer band (|delta f| > 0.05 Hz)."""
    half = band_half_width() if half is None else half
    df = p.get("df")
    return df is not None and abs(float(df)) > half + 1e-12


def off_print(p):
    """The slip factors of a world that lie more than KS_TOL from 1 (k_s at print is 1)."""
    return {k: float(v) for k, v in p.items() if k.startswith("ks@") and abs(float(v) - 1.0) > KS_TOL}


def _num(x):
    if isinstance(x, str):
        try:
            return float(x)
        except ValueError:
            return None
    return x


def behind_rejection(best, margin, reasons, intervals_rec, primary, graded=None):
    """The worlds behind a rejection, as records [dict(role, id, cls, df, ks)] (pure: the regrade tool reads them from
    a record): ``best``, the primary reading's best world as decision.json writes it (cand_json: its nuisance holds
    delta f and the slip factors), for any R2 or R3; for R2b, the world R2 graded when it is not ``best`` (``graded``:
    the reading's 'graded_world', decide.pipeline.graded_world; owner decision of 2026-10-17, (a)); for R3, the world
    its delta chi2 rests on (``margin``'s competitor: refit_df and refit_ks, the refit to the best world's prediction,
    fit.expected; its class-best world's df where an older record has no refit fields); for R2m, the profile points
    inside its not-determinable intervals (``intervals_rec``: the magnitude stage's record)."""
    rules = {r["rule"] for r in reasons}
    nu = best.get("nuisance") or {}
    out = [dict(role="best world", id=best.get("id"), cls=list(best.get("cls") or []), df=_num(nu.get("df")),
                ks={k: float(_num(v)) for k, v in nu.items() if k.startswith("ks@")})]
    if "R2b" in rules and graded and (_num(graded.get("below")) or 0.0) > 0.0:
        out.append(dict(role=f"R2b: the world graded, {graded.get('at')}", id=graded.get("id"),
                        cls=list(best.get("cls") or []), df=_num(graded.get("df")),
                        ks={k: float(_num(v)) for k, v in (graded.get("ks") or {}).items()}))
    c = (margin or {}).get("competitor")
    if "R3" in rules and c:
        out.append(dict(role="R3: the world its delta chi2 rests on (" + str(c.get("refit_source")
                                                                             or "its class-best world") + ")",
                        id=c.get("id"), cls=list(c.get("cls") or []), setting=c.get("refit_setting"),
                        df=_num(c["refit_df"] if "refit_df" in c else c.get("df")),
                        ks={k: float(_num(v)) for k, v in (c.get("refit_ks") or {}).items()}))
    if "R2m" in rules and intervals_rec:
        for wrec in intervals_rec.get("worlds") or []:
            if wrec.get("world") != best.get("id") or wrec.get("setting") != primary:
                continue
            for name, e in (wrec.get("magnitudes") or {}).items():
                if e.get("determinable") is not False:
                    continue
                for i, p in enumerate(e.get("points") or []):
                    if p.get("inside"):
                        out.append(dict(role=f"R2m: a profile point inside {name}'s interval",
                                        id=f"{best.get('id')}:{name}:{i}", cls=list(best.get("cls") or []),
                                        df=_num(p.get("df")),
                                        ks={k: float(_num(v)) for k, v in (p.get("ks") or {}).items()}))
    return out


def band_need(worlds, half=None, trigger=None):
    """Whether the worlds behind a rejection (behind_rejection) call for the band check (pure): the ids of those off
    the band by delta f (off_band) and by a slip factor (off_print); needed under the trigger ('df+slip' by default,
    BAND_TRIGGER; 'df', OD1's literal one); slip_dependent: under 'df', a rejection whose worlds lie inside the band by
    delta f but off print (not refitted, so not confirmed at the band)."""
    half = band_half_width() if half is None else half
    trigger = trigger or BAND_TRIGGER
    if trigger not in TRIGGERS:
        raise ValueError(f"band trigger {trigger!r}: one of {TRIGGERS}")
    ob = [w["id"] for w in worlds if w.get("df") is not None and abs(float(w["df"])) > half + 1e-12]
    op = [w["id"] for w in worlds if any(abs(float(v) - 1.0) > KS_TOL for v in (w.get("ks") or {}).values())]
    needed = bool(ob) or (trigger == "df+slip" and bool(op))
    return dict(trigger=trigger, off_band=ob, off_print=op, needed=needed,
                slip_dependent=trigger == "df" and not ob and bool(op))


def band_unneeded(behind, need, half):
    """decision.json 'band_check' of a rejection whose worlds call for no check (band_need's 'needed' false), before
    its cpu_s and outcome (pure): status 'not needed', or 'slip-dependent' (trigger 'df' only), the worlds behind it
    and the trigger's reading of them. band_check writes it; so does the regrade tool where a regraded rejection
    needs no check (review of the follow-up, 2026-10-17: the regrade wrote a record of its own, without 'rule')."""
    rec = dict(rule=BAND_RULE, band_hz=half, trigger=need["trigger"], behind=behind, need=need)
    if need["slip_dependent"]:
        rec.update(status="slip-dependent",
                   why=f"the worlds behind the rejection lie inside +-{half} Hz, but {need['off_print']} with a slip "
                       "factor off print: under the trigger 'df' they are not refitted, so the rejection is not "
                       "confirmed at the second-answer band (slip at print)")
    else:
        rec["status"] = "not needed"
    rec["slip_dependent"] = need["off_print"]
    return rec


def lowest_world_found(best, worlds, setting, label, partial_points=True, profile_of=None):
    """The lowest world of ``best``'s class that a decide's magnitude profiles of it found (pure; the regrade tool
    reads it from a record): ``best`` itself (as decision.json writes a world: cand_json), or a point of its own
    magnitude profile in ``setting`` (``worlds``: a magnitude-interval record's 'worlds', fit.interval.interval_stage)
    with a lower chi2: a refit of the best world's point, a point with the magnitude held, or the reference fit. The
    profile holds the magnitude on its present side and the world's other fitted faults on their class's side
    (fit.interval.class_side_bounds); a low level read from the logged source level is not held, so it can cross its
    minimum at a profile point. The points are compared by the hydraulic world's chi2, as the profile measures it,
    strictly (the UV lamp's profile, in the UV block's chi2, is not read). The UV lamp's magnitude, which the UV block
    fits apart from the hydraulic world (fit.classes.make_cands), is ``best``'s.
    A point records every magnitude of its world and its answer names ('mags', 'answer': fit.classes.world_answer;
    review of the A6 fixes, 2026-10-17), so every magnitude is graded there ('unknown' is empty), and a point whose
    answer is not ``best``'s is not a world of its class and is not taken. A record made before (cb6bfa8 and older)
    gives a point's profiled magnitude only: with ``partial_points`` (the band check's records) such a point is taken
    as a world of the class, and the other magnitudes at it are 'unknown'; without (the primary reading, whose rule no
    older record carries) it is not taken. ``profile_of``: the id of the world whose profile records hold ``best``'s
    hydraulic profiles, when it is another candidate of the same hydraulic world (fit.interval.interval_stage profiles a
    hydraulic world once, under the first reading's best world: a labeller best that differs from the ticket best by
    its UV option only reads the ticket best's records; verification of the rule's review, 2026-10-17); ``best``'s
    own id by default. A point's id names that world.
    Returns dict(id, of (``best``'s id), at (``label`` for ``best``), chi2, below (``best``'s hydraulic chi2 minus
    this one's; 0 for ``best``), mags, unknown, converged, stop, df, ks (where the world lies: its DOL frequency
    offset and slip factors, which decide.band's trigger reads), rows (the boxes a point's world presses on, as
    fit.censor reads them; None for ``best``, whose rows the censor record holds, and for a point recorded before
    2026-10-17's main-reading rule))."""
    b = best or {}
    base = _num(b.get("hyd_chi2", b.get("chi2")))
    mags = {k: _num(v) for k, v in (b.get("mags") or {}).items()}
    nu = b.get("nuisance") or {}
    out = dict(id=b.get("id"), of=b.get("id"), at=label, chi2=base, below=0.0, mags=mags, unknown=[],
               converged=b.get("converged"), stop=b.get("stop"), df=_num(nu.get("df", b.get("df"))),
               ks={k: float(_num(v)) for k, v in nu.items() if k.startswith("ks@")}, rows=None)
    if base is None:
        return out
    keep = {n: v for n, v in mags.items() if n == UV}
    hyd_cls = sorted(n for n in b.get("cls") or [] if n not in (UV, "no_fault"))
    own = profile_of or b.get("id")
    for wrec in worlds or []:
        if wrec.get("world") != own or wrec.get("setting") != setting:
            continue
        for name, e in (wrec.get("magnitudes") or {}).items():
            if name == UV or e.get("fault") == UV:
                continue
            for i, p in enumerate(e.get("points") or []):
                c, m = _num(p.get("chi2")), _num(p.get("mag"))
                if c is None or m is None or not c < out["chi2"]:
                    continue
                if p.get("mags") is not None:  # the point's world, every magnitude (review of the A6 fixes)
                    if sorted(p.get("answer") or []) != hyd_cls:
                        continue  # another class: not a world of best's
                    pm, unknown = dict(keep, **{n: _num(v) for n, v in p["mags"].items()}), []
                elif partial_points:  # an older record: the profiled magnitude only
                    pm = dict(keep, **{name: m})
                    unknown = sorted(n for n in mags if n != name and n not in keep)
                else:
                    continue
                out = dict(id=f"{own}:{name}:{i}", of=b.get("id"),
                           at=f"{name}'s profile point {i} ({p.get('at')}, {m:.4g})", chi2=c, below=base - c, mags=pm,
                           unknown=unknown, converged=bool(p.get("converged")), stop=p.get("stop"),
                           df=_num(p.get("df")), ks={k: float(_num(v)) for k, v in (p.get("ks") or {}).items()},
                           rows=p.get("rows"))
    return out


def lowest_band_world(rec):
    """A6 fixes (D1, 2026-10-17): the lowest band world of the tight best's class that a band check record shows
    (pure; band_outcome grades it, and the regrade tool reads it from a record): lowest_world_found on the tight best
    ('best') and its own magnitude profile at the band ('intervals'), points of an older record included. In A6
    (703108f) the profile's reference fit lay 2.99 below k13088's tight best (trim 6.344 against 4.377) and 7,273.6
    below k13104's."""
    return lowest_world_found(rec.get("best"), (rec.get("intervals") or {}).get("worlds"), TIGHT, "the tight best")


OWN_START = "its own point"  # refit_tight's first start
CENTRE_START = "the band box's centre"  # its second start (F3's, Search.narrow_centre)
FROM_PROJECTION = "the whole band box from the ISO 9906 2B projection"
FROM_LAST = "the last round's point and Jacobian"


def _band_start(search, hf, start, label, mode, fb, sb, rounds):
    """One start of a band refit (refit_tight): rounds of BAND_JAC Jacobians inside the band, at most BAND_ROUNDS. The
    first from ``start``. After a round whose as-built left ISO 9906 2B (Search._fit_done projected it and refitted it
    inside the shrunk box: HFit.projected), the next fits in the whole band box from the projected point, with a fresh
    Jacobian (A6 fixes, 2026-10-17: AVMIN.md section 19's not-built row, built for the band refits; on k13104 the
    shrunk box held the band refit at 17,284 against a band world at 10,011, and a fit in the whole narrow box from
    the projected point had reached 10,012.5 in build 4's test). After any other round that stopped on its budget,
    the next goes on from its point and Jacobian. A start ends when a round that was not projected converges or stops
    for another reason than its budget, when a round stalls (changes the chi2 by less than the LM's 0.02), or after
    BAND_ROUNDS rounds. Every round is appended to ``rounds``; the fits are taken out of search.fits. Returns (the
    round with the lowest chi2, the last round, the lowest round's number in ``rounds``)."""
    kept = cur = None
    kept_n = 0
    for _ in range(BAND_ROUNDS):
        search.check_budget("band check")
        if cur is None:
            st, J0, frm = start, None, label
        elif cur.projected:
            st, J0, frm = cur.projected["point"], None, FROM_PROJECTION
        else:
            st, J0, frm = cur.p, cur.J, FROM_LAST
        h = search.fit(hf.hyp, mode=mode, setting=TIGHT, start=st, max_jac=BAND_JAC, fault_bounds=fb,
                       sensor_bounds=sb, constraint=hf.constraint, J0=J0)
        search._off_record(h)
        stalled = cur is not None and abs(h.chi2 - cur.chi2) < CONV_DCHI2
        rounds.append(dict(round=len(rounds) + 1, chi2=h.chi2, stop=h.stop, converged=h.converged, njac=h.njac,
                           nsim=h.nsim, start=label, came_from=frm, projected=list(h.projected.get("pumps") or [])
                           or None, stalled=stalled))
        if kept is None or h.chi2 < kept.chi2:
            kept, kept_n = h, len(rounds)
        cur = h
        if stalled or (not h.projected and (h.converged or h.stop != "budget")):
            break
    return kept, cur, kept_n


def refit_tight(search, hf, log=None):
    """World hf refitted inside the second-answer band: its own point (delta f clipped into +-0.05 Hz, the slip
    factors dropped: the slip at print), its bounds and constraint, in rounds of BAND_JAC Jacobians (_band_start: from
    the last round's point and Jacobian while a round stops on its budget, from the projected point in the whole band
    box after an ISO 9906 2B projection) until a round converges, stops for another reason than its budget, stalls or
    BAND_ROUNDS rounds. A6 fixes (D1, 2026-10-17): when that start ends on an unconverged stop that is not a budget
    stop (k13088 and k13104: 'no decrease at a fresh Jacobian' after one round), a second start, the band box's centre
    with hf's fault parameters (Search.narrow_centre, F3's second start for the narrow refits), goes on by the same
    rounds. The lowest chi2 of every round is kept. Not a world of the search (taken out of search.fits). Returns
    (HFit, record)."""
    w = search.ctx.world[search.primary]
    fb, sb = hf.bounds
    mode = "full" if w.stride > 1 and hf.mode == "search" else hf.mode
    c0 = time.process_time()
    rounds = []
    kept, cur, kept_n = _band_start(search, hf, hf.p, OWN_START, mode, fb, sb, rounds)
    second = None
    if not cur.converged and cur.stop != "budget":
        second = dict(why=f"its own point's rounds ended on '{cur.stop}' without converging")
        k2, c2, n2 = _band_start(search, hf, search.narrow_centre(hf, TIGHT), CENTRE_START, mode, fb, sb, rounds)
        # its lowest round (chi2, stop and converged of that round) and how its last round ended (review of the A6
        # fixes: the record had paired the lowest round's chi2 with the last round's stop)
        second.update(chi2=k2.chi2, stop=k2.stop, converged=k2.converged, round=n2, last_stop=c2.stop,
                      last_converged=c2.converged)
        if k2.chi2 < kept.chi2:
            kept, kept_n = k2, n2
    rec = dict(id=hf.id, source_chi2=hf.chi2, source_df=hf.p.get("df"), source_ks=off_print(hf.p) or None,
               chi2=kept.chi2, gap=kept.chi2 - hf.chi2, stop=kept.stop, converged=kept.converged, df=kept.p.get("df"),
               kept=f"{rounds[kept_n - 1]['start']}, round {kept_n}",
               second_start=second, rounds=rounds, cpu_s=time.process_time() - c0)
    if log:
        log(f"  band refit {hf.id}: chi2 {hf.chi2:.1f} (df {hf.p.get('df', 0):+.3f}) -> {kept.chi2:.1f} "
            f"(df {kept.p.get('df', 0):+.3f}; {kept.stop}; {len(rounds)} rounds; kept {rec['kept']})")
    return kept, rec


def tight_table(search, cands, tight_of, pairs_ok, reading="ticket"):
    """The primary reading's candidates with each refitted world in place of its documented one (class -> cand)."""
    keep = [c for c in cands if id(c.hyd) not in tight_of]
    new = within_parsimony(make_cands(search, TIGHT, list({id(h): h for h in tight_of.values()}.values()),
                                      full=True), pairs_ok)
    return class_table(keep + new, reading)


def _documented_near(T):
    """The tight table's best and its class-best worlds within EXP_WINDOW of it that are not worlds of the band."""
    bT = min(T.values(), key=lambda c: c.chi2)
    return bT, [c for c in T.values() if c.hyd.setting != TIGHT and c.chi2 - bT.chi2 <= EXP_WINDOW]


def band_check(search, full, gold, reasons, margin, log=None, t_fit=None, graded=None):
    """The check of a rejection at the second-answer band (module docstring). Returns decision.json 'band_check':
    status 'not needed', 'slip-dependent' (trigger 'df' only) or 'done' (or 'incomplete' when the CPU budget ran
    out, the tight table could not be completed or a step failed: 'fits_status' incomplete too; or when its fits
    finished, 'fits_status' done, but band_outcome cannot confirm the rejection at the band: A6 fixes), the worlds
    behind the rejection and the trigger's reading of them, the documented best world's chi2_nu, the refits, the
    tight table, its best, its margin record (measured from the tight best: its 'target') and intervals, and the
    outcome (band_outcome, on the gold and R1's ``t_fit``: the world graded, why the check is incomplete).
    ``graded``: the world the primary reading's R2 graded (decide.pipeline.graded_world), behind an R2b."""
    from ..fit.interval import interval_stage
    from .pipeline import band_outcome, cand_json, margin_verdict

    c0 = time.process_time()
    primary = search.primary
    cands = full[primary]
    half = band_half_width()
    T0 = class_table(cands, "ticket")
    best0 = min(T0.values(), key=lambda c: c.chi2)
    behind = behind_rejection(cand_json(best0), margin, reasons, full.get("intervals"), primary, graded)
    need = band_need(behind, half)
    if not need["needed"]:
        rec = band_unneeded(behind, need, half)
        rec["cpu_s"] = time.process_time() - c0
        rec.update(band_outcome(rec, gold))
        return rec
    rec = dict(rule=BAND_RULE, band_hz=half, trigger=need["trigger"], behind=behind, need=need,
               primary_chi2_nu=best0.nu)  # A6 fixes (D1): a tight best above T_fit, this one not, is a failed refit
    pairs_ok = search.pair_rule["fit_pairs"]
    tight_of, refits = {}, []
    budget0 = search.budget
    search.budget = max(search.budget, search.cpu()) + BAND_BUDGET_S
    try:
        T = T0
        for step in range(BAND_STEPS + 1):
            bT, todo = _documented_near(T)
            if not todo:
                break
            if step == BAND_STEPS:
                raise _Incomplete(f"after {BAND_STEPS} steps {len(todo)} class-best world(s) within "
                                  f"{EXP_WINDOW:.2f} of the tight table's best are not yet worlds of the band "
                                  f"({', '.join(c.id for c in todo)})")
            for hf in {id(c.hyd): c.hyd for c in todo}.values():
                h, r = refit_tight(search, hf, log)
                tight_of[id(hf)] = h
                refits.append(r)
            T = tight_table(search, cands, tight_of, pairs_ok)
        bT = min(T.values(), key=lambda c: c.chi2)
        rec["refits"] = refits
        rec["table"] = [dict(cls=list(c.cls), id=c.id, chi2=c.chi2, dchi2=c.chi2 - bT.chi2, setting=c.hyd.setting,
                             df=c.hyd.p.get("df")) for c in sorted(T.values(), key=lambda c: c.chi2)]
        rec["best"] = cand_json(bT)
        rec["best"]["df"] = bT.hyd.p.get("df")
        rec["expected_dchi2"] = expected_table(search, T, bT, setting=TIGHT)
        rec["margin"] = margin_verdict(rec["expected_dchi2"], None, target=rec["best"])  # D3: the target's stop
        names = () if bT.cls == ("no_fault",) else tuple(sorted(bT.cls))
        if gold.get("label") == "identified" and names == tuple(sorted(gold.get("faults") or ())):
            if bT.hyd.setting != TIGHT:  # not reached since the review (the tight best is a band world): kept
                h, r = refit_tight(search, bT.hyd, log)
                refits.append(dict(r, why="profiled at the band"))
                bT = next(c for c in make_cands(search, TIGHT, [h], full=True) if c.uv == bT.uv)
                rec["best"] = cand_json(bT)
                rec["best"]["df"] = bT.hyd.p.get("df")
            iv = interval_stage(search, {TIGHT: [bT]}, settings=(TIGHT,))
            rec["intervals"] = iv
            rec["intervals_reading"] = (iv.get("readings") or {}).get(f"{TIGHT}/ticket")
            rec["best_profiled"] = bT.id
        rec["status"] = rec["fits_status"] = "done"  # band_outcome reads the verdict from the record (A6 fixes)
        # the worlds the tight outcome rests on (the tight best, the world its R3 rests on): at print by construction
        deciding = behind_rejection(rec["best"], rec["margin"], [dict(rule="R3")], None, TIGHT)
        rec["slip_dependent"] = band_need(deciding, half)["off_print"]
    except BudgetExceeded as e:
        rec.update(status="incomplete", fits_status="incomplete", why=str(e), refits=refits)
    except _Incomplete as e:
        rec.update(status="incomplete", fits_status="incomplete", why=str(e), refits=refits)
    except Exception as e:  # noqa: BLE001 - review of the H3b build: a failure leaves the rejection unconfirmed, recorded
        rec.update(status="incomplete", fits_status="incomplete", why=f"{type(e).__name__}: {e}", refits=refits)
    finally:
        search.budget = budget0
    rec.setdefault("slip_dependent", [])
    rec["cpu_s"] = time.process_time() - c0
    rec.update(band_outcome(rec, gold, T_FIT if t_fit is None else t_fit))
    return rec


__all__ = ["BAND_RULE", "BAND_JAC", "BAND_ROUNDS", "BAND_STEPS", "BAND_BUDGET_S", "KS_TOL", "TRIGGERS",
           "BAND_TRIGGER", "band_half_width", "off_band", "off_print", "behind_rejection", "band_need",
           "band_unneeded", "lowest_world_found", "lowest_band_world", "refit_tight", "tight_table", "band_check"]
