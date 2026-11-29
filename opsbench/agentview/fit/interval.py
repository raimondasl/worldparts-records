"""Build 5, part b (AVMIN.md sections 9.7, 10.3 and 17i): can the agent's view pin down each magnitude of the answer?

For the best world of each wide reading, every magnitude the answer names gets its 95 % profile interval from AV-min's
own model, and W, the interval's width over the ticket's plausible range. The rules (decide.pipeline.rules) then give
R2m, "magnitude not determinable from the agent's view", when a graded magnitude has W > DET_W, before R2b is checked.
This stage runs at step 7, after the full-resolution pass and before the gold is read; it adds no world to the search
(its refits are not in search.fits, the class tables or the readings).

The interval is the original gate's, read from the agent's view. The gate's own definition (worldparts-opsbench
validation code, read for this build): engine.profile_magnitude and profile_exact (an exact profile: the magnitude
pinned at each trial value, every other parameter refitted), at spec.PROFILE_95 = 3.841 (the chi2(1) 95 % quantile),
without reduced-chi2 scaling in its screen, inside the magnitude's parameter bounds [m_min, m_max]; W = (hi - lo) /
(U - L) with [L, U] the plausible range; the task is rejected when W > spec.DET_W = 0.2 (validate.py, the screen's
"magnitude_W"). AV-min uses the same level, scaling, bounds, W and threshold. What differs, because AV-min sees only the
bundle:
* the data: the observed record (AV-min has no noise-free data), so the reference is the lowest chi2 seen, the best
  world's or a lower profile point's; the gate's reference is its best fit, so a reference that is not a converged
  fit of the world with the fault free is refitted so before the search stops (the reference fit), and W_inner (the
  points inside) settles 'not determinable' only against a converged reference (review of build 5);
* the model: AV-min's own (its nuisance boxes, its estimated sigma, its projected biases), not the oracle's;
* the parameter: the fault's natural parameter is pinned (a sensor fault's projected coefficient, the UV block's lamp
  factor) and each end is read in ticket units in its own refitted world. For trim, running slow, throttle, strainer,
  air, pipe scaling and the sensor faults the ticket magnitude depends on that parameter alone, so this is the profile
  of the ticket magnitude itself; for worn pump, leak, check valve and clogged filter it also depends on the refitted
  nuisances, so the result is the magnitude's range along the natural parameter's profile;
* the other faults of the world stay on their side of their minimum (the answer's class), as the gate's bounds keep
  every magnitude in [m_min, m_max].
"""

from __future__ import annotations

import time

import numpy as np

from ..errors import BudgetExceeded
from .censor import point_rows
from .classes import UV, boundary_bounds, class_table, world_answer
from .lm import CONV_DCHI2, lm
from .search import UV_FAULT

DET_W = 0.20  # the gate's DET_W: determinable when the 95 % interval spans at most 0.2 of the plausible range (H3)
MARGIN_W = 0.05  # owner decision 2026-10-13 (research PR #82): a profile stops once W's estimate is this far from DET_W
BORDER_W = 0.02  # owner decision B (2026-10-11): |W - DET_W| <= this is labelled borderline (reported apart; the
# rule still applies; H3 freezes the band)
LEVEL = 3.841458820694124  # the gate's PROFILE_95: the chi2(1) 95 % quantile
SIDE_EVALS = 6  # constrained refits a side at most (the gate allows 12 evaluations a side)
MIN_SIDE_EVALS = 1  # refits a side at least before the search may stop on W's bounds, unless the side has ended
UV_SIDE_EVALS = 20  # the UV block's refits cost a fraction of a second: no early stop there
REFIT_JAC = 4  # Jacobians per round of a constrained refit (as the full-resolution pass)
REFIT_ROUNDS = 6  # rounds a constrained refit at most: it stops inside the level, converged or stalled
MAG_ROUNDS = 30  # rounds a magnitude's profile at most (all its refits): then its open ends stay open
REF_FITS = 2  # reference fits (the fault free, from the lowest point seen) a magnitude at most
FAR_RATE = 2.0  # a refit stops as 'far' when it lies more than FAR_LEVELS levels above the level and its last
FAR_LEVELS = 100.0  # round's decrease, kept up for FAR_RATE times the rounds left, cannot bring it there (speed-up B's
#                     extrapolation); a far point certifies nothing. LM progress is bursty here: on k13104 the refit
#                     at trim 8.47 fell by 0.7 in its third round in one run, by 16 in another (from another start),
#                     so the rate alone is no test
ROOT_TOL = 0.02  # a side ends at a point with |sqrt(dchi2) - sqrt(LEVEL)| < ROOT_TOL sqrt(LEVEL) (the gate's)
END_TOL = 0.01  # ... or when its bracket is narrower than this times the box (W to about 0.01 a side)
FIRST_FRAC = 0.05  # the first step from the reference point: this times the box
STEP_FRAC = 0.1  # an outward step from the outermost point inside is at most this times the box (a continuation)
HUG = 0.1  # a regula falsi point within this fraction of the bracket from its inside end, below a wall, is bisected
WALL = 5.0  # a wall: the bracket's outside end lies more than (WALL - 1)^2 levels above the reference (sqrt-space)
SETTINGS = ("wide",)  # the readings whose best worlds are profiled by default (decide --magnitude-interval on)
LOGGED_LEVEL = "low_suction_level"
INTERVAL_RULE = (
    "R2m (build 5, part b): for the best world of each profiled reading (decide --magnitude-interval on: the wide "
    "readings; both: the narrow ones too, reported only), every magnitude its answer names (not reverse rotation) "
    "gets its 95 % profile interval from AV-min's own model, as the gate defines it. The fault's parameter is pinned "
    "at each trial value inside its present side [m_min, m_max], and every other parameter is refitted: the "
    "nuisances, the world's other faults on their own side of their minimum, the biases by projection. The interval "
    "holds the values whose refitted chi2 lies within 3.841 (the chi2(1) 95 % quantile, no reduced-chi2 scaling) of "
    "the lowest chi2 seen. A refit starts from the outermost point inside on its side, its other parameters moved "
    "along the line through the two outermost points inside (a continuation), and runs in rounds of 4 Jacobians "
    "until it lies inside the level, converges, stalls (a round lowers its lowest chi2 by less than 0.02) or is far "
    "(more than 100 levels above it, and its last round's decrease, kept up for twice the rounds left, cannot bring "
    "it to the level); at most 6 rounds a refit and 30 a magnitude. A refit that stops short overstates chi2 (on a "
    "flat trim profile one round did by up to 15). On each side: a first step of 0.05 x the box; outwards (the "
    "secant in sqrt(delta chi2), advancing 1.1 to 2 times the distance from the reference, else doubling it, and at "
    "most 0.1 x the box beyond the outermost point inside) until a point lies outside; then regula falsi in "
    "sqrt(delta chi2), bisection when the point would hug the inside end below a wall, or one end was kept twice. A "
    "side ends at a point within 2 % of sqrt(3.841), in a bracket narrower than 0.01 x the box, or at the box's "
    "edge; at most 6 refits a side. W = (hi - lo) / (U - L), [L, U] the ticket's plausible range. A refit's chi2 is "
    "an upper bound, and so is the reference, the lowest chi2 seen: a point read as inside lies inside the true "
    "interval only when the reference is the minimum. The reference is certified when it "
    "is a converged fit of the world with the fault free (the best world, or the reference fit: before the search "
    "stops with an uncertified reference, the world is refitted with the fault free inside its present side, from "
    "the lowest point seen, in rounds until it converges or stalls; once a reference point, at most 2 a magnitude). "
    "The search stops early, after at least 1 refit a side, once W's bounds settle the rule: the points inside "
    "already span more than 0.2 against a certified reference, or both sides are bracketed within 0.2 by points "
    "outside whose refits converged (a refit that stalled or was far may still lie inside; a point outside stays "
    "outside when the reference falls). It also stops when the points inside span more than 0.2 against a reference "
    "its reference fit could not certify (going on could not settle the rule: the outer bound is wider). Otherwise, "
    "and then, the estimate from both ends decides, and the interval is flagged undecided. A magnitude is not "
    "determinable when W > 0.2 (the gate's DET_W). R2m fires when the best world's "
    "names match the gold's and a graded magnitude is not determinable. It is checked before R2b, and such a "
    "magnitude is not graded against the tol. The UV lamp is profiled inside the UV block; a low level read from "
    "the logged source level is bounded by its input-bias box, not profiled.")


# ------------------------------------------------------------------------------------------- the 1-D profile search


def _secant_root(a, b, fa, fb):
    """The root of f between points a (f < 0, inside) and b (f > 0, outside), by the secant."""
    if fb == fa:
        return 0.5 * (a["c"] + b["c"])
    return float(a["c"] - fa * (b["c"] - a["c"]) / (fb - fa))


def _interp_mag(a, b, c):
    ma, mb = a.get("mag"), b.get("mag")
    if ma is None or mb is None:
        return None
    if b["c"] == a["c"]:
        return ma
    return float(ma + (mb - ma) * (c - a["c"]) / (b["c"] - a["c"]))


def profile_1d(solve, g0, chi0, state0, box, guess=(None, None), level=LEVEL, evals=SIDE_EVALS, mag0=None,
               refit_best=False, settled=None, min_evals=MIN_SIDE_EVALS, exhausted=None, ref_fit=None,
               estimate_stop=None):
    """The interval of a pinned parameter c over which the refitted chi2 stays within ``level`` of the lowest chi2
    seen: the gate's exact profile (validation engine.profile_exact), searched in sqrt(delta chi2), with safeguards
    for the profiles AV-min meets (flat while the nuisances absorb the parameter, then a wall).

    solve(c, state, thr, prev) -> (chi2, state, extra): the refit at c, warm-started from ``state`` (the state of
    the outermost point inside on that side; ``prev``, the state of the point inside before it, or None, lets the refit
    extrapolate the path of the other parameters); thr is the level's chi2 now (ref + level), below which the refit
    may stop.
    extra holds the point's own fields: 'mag' (the magnitude in ticket units) and 'resolved' (False for a refit that
    did not converge: its chi2 is an upper bound, and it may lie inside; default True).
    g0, chi0, state0, mag0: the best world's value, chi2, state and magnitude; box: the bounds of c; guess: the first
    step's length on each side, or None (FIRST_FRAC of the box); evals: refits a side at most; refit_best: refit at g0
    first (a best world that did not converge: the refit gives the reference a consistent start; the best world's own
    point is then not resolved).

    Each side, against the lowest chi2 seen (the reference falls when a refit finds a lower one, and every side is
    read again): a first step, then outwards (the secant through the two outermost points inside, advancing at least
    0.1 and at most 2 times the distance from the reference, else doubling it; at most STEP_FRAC of the box beyond the
    outermost point inside, so each refit starts near its optimum: a continuation) until a point lies outside, then
    regula falsi in f(c) = sqrt(chi2(c) - ref) - sqrt(level), bisection when the point would lie within HUG of the
    bracket from its inside end while the outside end is a wall (f > (WALL - 1) sqrt(level)), or
    when one end was kept twice in a row. A side ends at a point within ROOT_TOL ('root'), in a bracket narrower than
    END_TOL of the box ('bracket'), or at the box's edge with the profile still inside ('edge'); otherwise it is
    'open' when the search stops (its refits ran out, or ``settled``). The side with no point outside goes first, then
    the wider bracket.

    settled(inner, outer) -> 'inner', 'outer' or None (optional): the search stops once it returns 'outer' (the
    outer bound settles the rule), or 'inner' (the inner bound does) with a certified reference, every side having
    ended or had min_evals refits. inner: the range of the magnitudes of the points inside; outer: the range out to
    each side's first point outside, its root or its edge (None while a side has none, or while one of those points is
    not resolved: then it may lie inside). exhausted() -> bool (optional): the search stops once it returns True (the
    caller's refit budget).

    The reference. A point's chi2 is an upper bound (its refit may have stopped short), and so is the reference, the
    lowest chi2 seen; when the true minimum lies lower, points read as inside may lie outside, so the inner bound holds
    only against a certified reference: a resolved point and, when ref_fit is given, a fit with the parameter free
    (the best world's own point, when it converged, or a reference fit's). ref_fit(state) -> (chi2, state, extra)
    (optional): the world refitted with c free from the state of the lowest point seen; extra holds 'c' (where it
    ended), 'mag', 'resolved' (it converged) and 'free' (True). Before the search stops on the inner bound, or ends
    while the outer bound does not settle the rule, an uncertified reference gets a reference fit: once a reference
    point (never from a reference fit's own point), at most REF_FITS in all. If the inner bound still holds against a
    reference that is still not certified, the search stops all the same (ref_certified False: the caller's estimate
    decides): W_outer >= W_inner, so going on could not settle the rule. A point outside stays outside when the
    reference falls, so the outer bound needs none. Without ref_fit (the UV block, whose refits are exact), a resolved
    reference is certified.

    estimate_stop(mag_lo, mag_hi) -> bool (optional; the margin stop, owner decision 2026-10-13): once every side
    has ended or had min_evals refits and every side has a point outside, a root or an edge, the search also stops
    when this returns True for the outer range (out to those points, certified or not). Once bracketed, a side's
    later refits lie inside its bracket, so the interval the full search would estimate lies within this range
    (a falling reference only narrows it): a stop on the outer range below the line cannot change the verdict the
    estimate would give. Recorded as stopped_on_margin, with the range (margin_outer).

    Returns dict(lo, hi, mag_lo, mag_hi, inner_mag, outer_mag, outer_certified, ref_certified, ends, points, ref,
    lowered, evals, stopped_on_margin, margin_outer)."""
    lo_b, hi_b = float(min(box[0], g0)), float(max(box[1], g0))
    span = hi_b - lo_b if hi_b > lo_b else max(abs(float(g0)), 1.0)
    root = float(np.sqrt(level))
    pts = [dict(c=float(g0), chi2=float(chi0), at="best", state=state0, mag=mag0, resolved=not refit_best,
                free=True)]
    n = {"lo": 0, "hi": 0}
    keep = {"lo": [0, 0], "hi": [0, 0]}  # rounds in a row the inside (a) and the outside (b) end were kept
    tried = set()  # the reference points that had a reference fit
    if refit_best:
        chi2, st, extra = solve(float(g0), state0, float(chi0) + level, None)
        pts.append(dict(extra or {}, c=float(g0), chi2=float(chi2), at="best refit", state=st))
        n["best"] = 1

    def certified(p):
        return bool(p.get("resolved", True)) and (ref_fit is None or bool(p.get("free", False)))

    def try_ref(rp):
        """The reference fit from an uncertified reference point rp; True when it was made."""
        if (ref_fit is None or certified(rp) or id(rp) in tried or rp.get("at") == "reference fit"
                or n.get("ref", 0) >= REF_FITS or (exhausted is not None and exhausted())):
            return False
        tried.add(id(rp))
        chi2, stt, extra = ref_fit(rp["state"])
        extra = dict(extra or {})
        pts.append(dict(extra, c=float(extra.get("c", rp["c"])), chi2=float(chi2), at="reference fit", state=stt))
        n["ref"] = n.get("ref", 0) + 1
        return True

    def f(p, ref):
        return float(np.sqrt(max(p["chi2"] - ref, 0.0))) - root

    def rank(p):  # the lowest chi2 first; of equal ones, a certified point (a reference fit that ended where it began)
        return p["chi2"], not certified(p)

    def sides():
        rp = min(pts, key=rank)
        ref = rp["chi2"]
        low = {}  # one point per value: the lowest chi2 there (the best world's own point and its refit share g0)
        for p in pts:
            if p["c"] not in low or rank(p) < rank(low[p["c"]]):
                low[p["c"]] = p
        out = {}
        for name, sgn in (("lo", -1.0), ("hi", 1.0)):
            lim = lo_b if sgn < 0 else hi_b
            seq = sorted((p for p in low.values() if (p["c"] - rp["c"]) * sgn > 0),
                         key=lambda p: (p["c"] - rp["c"]) * sgn)
            a, prev, b = rp, None, None
            for p in seq:
                if p["chi2"] > ref + level:
                    b = p
                    break
                prev, a = a, p
            rootp = next((p for p in (b, a) if p is not None and p is not rp and abs(f(p, ref)) < ROOT_TOL * root),
                         None)
            done = None
            if rootp is not None:
                done = "root"
            elif b is None and abs(a["c"] - lim) <= 1e-12 * max(1.0, abs(lim)):
                done = "edge"
            elif b is not None and abs(b["c"] - a["c"]) <= END_TOL * span:
                done = "bracket"
            out[name] = dict(sgn=sgn, lim=lim, rp=rp, ref=ref, a=a, prev=prev, b=b, done=done, root=rootp)
        return out

    def bounds(st):
        """(inner, outer, certified): certified when every outer point is resolved (an edge point is inside)."""
        ref = st["lo"]["ref"]
        inner = [p["mag"] for p in pts if p["chi2"] <= ref + level and p.get("mag") is not None]
        outer, cert = [], True
        for x in st.values():
            q = x["root"] if x["done"] == "root" else (x["a"] if x["done"] == "edge" else x["b"])
            outer.append(None if q is None else q.get("mag"))
            if q is not None and x["done"] != "edge" and not q.get("resolved", True):
                cert = False
        inner_r = [min(inner), max(inner)] if inner else None
        if inner_r is None or any(m is None for m in outer):
            return inner_r, None, False
        return inner_r, [min(outer + inner), max(outer + inner)], cert

    def ends_of(st):
        """Each side's end (root, edge, bracket or open, with its estimate) and the estimate's magnitudes."""
        ends = {}
        for s, x in st.items():
            a, b = x["a"], x["b"]
            if x["done"] == "root":
                e = dict(c=x["root"]["c"], kind="root", mag=x["root"].get("mag"))
            elif x["done"] == "edge":
                e = dict(c=a["c"], kind="edge", mag=a.get("mag"))
            elif b is not None:
                c = _secant_root(a, b, f(a, x["ref"]), f(b, x["ref"]))
                if not min(a["c"], b["c"]) <= c <= max(a["c"], b["c"]):
                    c = 0.5 * (a["c"] + b["c"])
                e = dict(c=c, kind="bracket" if x["done"] == "bracket" else "open", inner=a["c"], outer=b["c"],
                         mag=_interp_mag(a, b, c))
            else:
                e = dict(c=a["c"], kind="open", inner=a["c"], outer=None, mag=a.get("mag"))
            e["ref"] = x["ref"]
            ends[s] = e
        ref = st["lo"]["ref"]
        mags = [p["mag"] for p in pts if p["chi2"] <= ref + level and p.get("mag") is not None]
        mags += [e["mag"] for e in ends.values() if e.get("mag") is not None]
        return ends, mags

    stopped_on_margin = False
    while True:
        st = sides()
        rp = st["lo"]["rp"]
        todo = [s for s in ("lo", "hi") if st[s]["done"] is None and n[s] < evals]
        verdict = None
        if settled is not None:
            inner, outer, cert = bounds(st)
            verdict = settled(inner, outer if cert else None) if inner is not None else None
        if not todo or (exhausted is not None and exhausted()):
            if verdict != "outer" and try_ref(rp):
                continue  # the sides are read again against the reference fit
            break
        if all(st[s]["done"] is not None or n[s] >= min_evals for s in st):
            if verdict == "outer" or (verdict == "inner" and certified(rp)):
                break
            if verdict == "inner":
                if try_ref(rp):
                    continue
                if n.get("ref", 0):
                    # a reference fit was made and the reference is still not certified: W_outer >= W_inner > the
                    # threshold, so going on cannot settle the rule; the estimate decides (an undecided interval)
                    break
            # an inner bound with no reference fit to be had (its rounds ran out) settles nothing: the search goes on
        if estimate_stop is not None and all(st[k]["done"] is not None or n[k] >= min_evals for k in st):
            _, outer_e, _ = bounds(st)  # the margin stop (owner decision 2026-10-13): the outer range, certified or not
            if outer_e is not None and estimate_stop(outer_e[0], outer_e[1]):
                stopped_on_margin = outer_e
                break
        s = min(todo, key=lambda k: (st[k]["b"] is not None, -abs(st[k]["b"]["c"] - st[k]["a"]["c"])
                                      if st[k]["b"] is not None else 0.0, n[k]))
        x = st[s]
        sgn, lim, rp, ref, a, prev, b = (x[k] for k in ("sgn", "lim", "rp", "ref", "a", "prev", "b"))
        if b is None:  # outwards
            if prev is None:
                g = guess[0 if sgn < 0 else 1]
                step = g if (g is not None and np.isfinite(g) and g > 0) else FIRST_FRAC * span
                c = a["c"] + sgn * max(step, 1e-3 * span)
            else:
                d = a["c"] - rp["c"]
                c = rp["c"] + 2.0 * d
                fa, fp = f(a, ref), f(prev, ref)
                slope = (fa - fp) / (a["c"] - prev["c"]) if a["c"] != prev["c"] else 0.0
                if slope * sgn > 0:
                    cs = a["c"] - fa / slope
                    if 1.1 * abs(d) <= abs(cs - rp["c"]) <= 2.0 * abs(d):
                        c = cs
                    elif abs(cs - rp["c"]) < 1.1 * abs(d):
                        c = rp["c"] + 1.1 * d
                if abs(c - a["c"]) > STEP_FRAC * span:
                    c = a["c"] + sgn * STEP_FRAC * span
            c = float(np.clip(c, min(rp["c"], lim), max(rp["c"], lim)))
        else:  # regula falsi inside the bracket [a, b]
            fb = f(b, ref)
            c = _secant_root(a, b, f(a, ref), fb)
            t = (c - a["c"]) / (b["c"] - a["c"])
            if max(keep[s]) >= 2 or not (0.0 < t < 1.0) or (t < HUG and fb > (WALL - 1.0) * root):
                c = 0.5 * (a["c"] + b["c"])
        chi2, stt, extra = solve(c, a["state"], ref + level, None if prev is None else prev["state"])
        n[s] += 1
        p = dict(extra or {}, c=float(c), chi2=float(chi2), at=s, state=stt)
        pts.append(p)
        if b is not None:
            keep[s] = [0, keep[s][1] + 1] if p["chi2"] <= ref + level else [keep[s][0] + 1, 0]

    st = sides()
    ends, mags = ends_of(st)
    ref = st["lo"]["ref"]
    inner, outer, cert = bounds(st)
    points = []
    for p in pts:
        q = {k: v for k, v in p.items() if k != "state"}
        q["inside"] = bool(p["chi2"] <= ref + level)
        q["dchi2"] = p["chi2"] - ref
        points.append(q)
    rp = st["lo"]["rp"]
    return dict(lo=ends["lo"]["c"], hi=ends["hi"]["c"], mag_lo=min(mags) if mags else None,
                mag_hi=max(mags) if mags else None, inner_mag=inner, outer_mag=outer, outer_certified=cert,
                ref_certified=certified(rp), ref_at=rp.get("at"), ends=ends, points=points,
                ref=ref, lowered=float(chi0) - ref, evals=dict(n), stopped_on_margin=bool(stopped_on_margin),
                margin_outer=stopped_on_margin or None)


def interval_kind(r):
    """'exact' when both ends were solved (a root, a bracket narrower than END_TOL of the box, or the box's edge),
    else 'open' (refined by the entry into 'bounded' or 'undecided': fit.interval._finish_entry)."""
    return "exact" if all(e["kind"] in ("root", "bracket", "edge") for e in r["ends"].values()) else "open"


# ------------------------------------------------------------------------------------------- one magnitude


def plausible_range(search, setting, name, host=None):
    """[L, U]: the ticket's plausible range of a fault's magnitude (a pressure sensor fault: -6 to 6 x the host's
    stated accuracy)."""
    row = search.ctx.ticket.vocab[name]
    if row.rel_range_x_acc is not None:
        acc = search.ctx.world[setting].obs_by[host].acc
        return [float(row.rel_range_x_acc[0] * acc), float(row.rel_range_x_acc[1] * acc)]
    return [float(row.lo), float(row.hi)]


def w_settled(L, U):
    """profile_1d's early stop for W against DET_W: 'inner' when the points inside already span more than DET_W of
    [L, U] (not determinable, whatever the open ends, once the reference is certified), 'outer' when both sides are
    bracketed within DET_W (determinable), else None."""
    def settled(inner, outer):
        if (inner[1] - inner[0]) / (U - L) > DET_W:
            return "inner"
        return "outer" if outer is not None and (outer[1] - outer[0]) / (U - L) <= DET_W else None
    return settled


def w_margin(L, U, margin=MARGIN_W):
    """profile_1d's margin stop (owner decision 2026-10-13, research PR #82): True once the outer range (out to each
    side's first point outside, its root or its edge, certified or not) spans less than DET_W - ``margin`` of the
    plausible range. The interval the full search would estimate lies within that range, so the verdict
    (determinable) is the one the full search's estimate would give; the stop spares the refits that would only
    have narrowed it. Not-determinable intervals already stop early (w_settled's inner bound). An early estimate
    is not used: with outer refits that stop short it errs narrow (development, 2026-10-13)."""
    def stop(lo, hi):
        return bool((hi - lo) / (U - L) < DET_W - margin)
    return stop


def _finish_entry(entry, r, L, U):
    """W and whether the magnitude is determinable, from a profile. W is the estimate from both ends; W_inner (the
    points inside) and W_outer (out to each side's first point outside, its root or its edge; null while a side has
    none) bound it. W_outer bounds the interval only when the refits of its points converged ('outer_certified'): a
    refit that stopped short or stalled may lie inside. W_inner bounds it only against a certified reference
    ('ref_certified': a converged fit with the fault free; profile_1d): against a reference that may lie above the
    true minimum, a point read as inside may lie outside. Determinable when W_outer <= DET_W and certified; not when
    W_inner > DET_W against a certified reference; else by the estimate. Kind: 'exact' (both ends solved, the outer
    bound and the reference certified), 'bounded' (W's bounds settle the rule) or 'undecided' (decided by the
    estimate, and flagged)."""
    ref_ok = bool(r.get("ref_certified", True))
    entry.update(lo=r["mag_lo"], hi=r["mag_hi"], natural=[r["lo"], r["hi"]], ref_chi2=r["ref"], lowered=r["lowered"],
                 ref_certified=ref_ok, ref_at=r.get("ref_at"),
                 ends={k: {kk: vv for kk, vv in e.items() if kk != "mag"} for k, e in r["ends"].items()},
                 evals=r["evals"], points=r["points"], stopped_on_margin=bool(r.get("stopped_on_margin")),
                 margin_outer=r.get("margin_outer"),
                 refits_converged=all(p.get("converged", True)
                                                                            for p in r["points"][1:]))
    if r["mag_lo"] is None or r["mag_hi"] is None or r["inner_mag"] is None:
        entry.update(W=None, W_inner=None, W_outer=None, determinable=None, kind="error",
                     error="no magnitude at the interval's ends")
        return entry
    W = (r["mag_hi"] - r["mag_lo"]) / (U - L)
    wi = (r["inner_mag"][1] - r["inner_mag"][0]) / (U - L)
    wo = None if r["outer_mag"] is None else (r["outer_mag"][1] - r["outer_mag"][0]) / (U - L)
    cert = bool(r.get("outer_certified")) and wo is not None
    by_bounds = True
    if cert and wo <= DET_W:
        det = True
    elif ref_ok and wi > DET_W:
        det = False
    else:
        det, by_bounds = bool(W <= DET_W), False
    kind = interval_kind(r)
    if kind != "exact" or not cert or not ref_ok:
        kind = "bounded" if by_bounds else "undecided"
    entry.update(W=float(W), W_inner=float(wi), W_outer=None if wo is None else float(wo), outer_certified=cert,
                 determinable=det, kind=kind)
    return entry


def class_side_bounds(search, cand, fi):
    """The bounds of the profile's refits: the world's own (its constraint), with each other fault of the world on its
    side of its minimum as the answer's class has it (counted: [m_min, max]; not counted: [0, m_min)). The profiled
    fault's own entry is dropped: it is pinned."""
    hf = cand.hyd
    fb, sb = dict(hf.bounds[0]), dict(hf.bounds[1])
    for fo in hf.hyp.faults:
        if fo == fi or fo.name == "reverse_rotation":
            continue
        bb = boundary_bounds(search, hf, fo, "present" if fo.name in cand.names else "sub", hf.setting)
        if bb is not None:
            fb.update(bb[0])
            sb.update(bb[1])
    fb.pop(fi.pname(), None)
    sb.pop(fi.id, None)
    return fb, sb


def _map_J(J, names_from, names_to):
    """A Jacobian's columns for another problem's free parameters (by name; None when one is missing). The LM takes it
    only when its shape fits the new problem."""
    if J is None or not set(names_to) <= set(names_from):
        return None
    return J[:, [names_from.index(nm) for nm in names_to]]


def hyd_interval(search, cand, fi, evals=SIDE_EVALS, settle=True, margin=True):
    """The 95 % profile interval of fault fi of candidate ``cand``'s hydraulic world, in ticket units, with W. The
    fault's natural parameter (a sensor fault's projected coefficient) is pinned at each trial value inside its present
    side; the refits go through the search's own fit (Search._fit_done: an as-built pump that leaves ISO 9906 2B is
    projected and refitted, as in every fit) but are not kept as worlds. The reference fit (profile_1d's ref_fit) is
    the same fit with the parameter free inside its present side. settle: stop once W's bounds settle the rule
    (decide's way; off, both ends are solved within the refit caps). The decide's CPU budget running out here gives
    no interval (kind 'error', budget True), not R4: the full-resolution pass has finished, and the magnitude is graded
    as in build 4 (review of build 5)."""
    c0 = time.process_time()
    hf = cand.hyd
    setting = hf.setting
    row = search.ctx.ticket.vocab[fi.name]
    L, U = plausible_range(search, setting, fi.name, fi.host)
    value = hf.mags.get(fi.id)
    entry = dict(fault=fi.id, world=cand.id, setting=setting, value=value, plausible=[L, U], best_chi2=hf.chi2,
                 best_stop=hf.stop)
    left = dict(rounds=MAG_ROUNDS, nsim=0)
    try:
        own = boundary_bounds(search, hf, fi, "present", setting)
        if own is None:
            raise ValueError(f"{fi.id}: no present-side box")
        fb, sb = class_side_bounds(search, cand, fi)
        if fi.is_sensor:
            a, z = own[1][fi.id]
            entry["box"] = [float(a), float(z)]
            g0 = float(value)
        else:
            a, z = own[0][fi.pname()]
            entry["box"] = [float(row.m_min), float(row.hi)]
            g0 = float(hf.p[fi.pname()])
        entry["box_natural"] = [float(min(a, z)), float(max(a, z))]

        def bounds_of(c):
            """(fixed, fault bounds, sensor bounds) of the refit at c; c None: the reference fit (c free inside its
            present side)."""
            if c is None:
                if fi.is_sensor:
                    return None, fb, {**sb, fi.id: own[1][fi.id]}
                return None, {**fb, fi.pname(): own[0][fi.pname()]}, sb
            if fi.is_sensor:
                return None, fb, {**sb, fi.id: (c, c)}
            return {fi.pname(): c}, fb, sb

        def solve(c, st, thr=None, prev=None):
            """The refit at c in rounds of REFIT_JAC Jacobians, each from the last round's point and Jacobian (also
            when that round fitted worse, as F2's rounds), until it lies inside the level (thr), converges, stalls (a
            round lowers its lowest chi2 by less than the LM's CONV_DCHI2), is far (from its second round: more than
            FAR_LEVELS levels above thr, and its last round's decrease, kept up for FAR_RATE times the rounds left,
            cannot bring it to thr) or has had
            REFIT_ROUNDS rounds; its point is the lowest chi2 of its rounds, resolved when its converged round lies
            within CONV_DCHI2 of it (not when a round converged higher: it says nothing of the lowest). The
            first round starts from the point inside (st), its other parameters moved along the line through the point
            before it (prev), to c: the profile's path, extrapolated. c None: the reference fit, c free (no thr)."""
            t0 = time.process_time()
            fixed, fb2, sb2 = bounds_of(c)
            p0 = dict(st["p"])
            if c is not None and prev is not None and prev["c"] != st["c"]:
                u = (c - st["c"]) / (st["c"] - prev["c"])
                for nm, v in st["p"].items():
                    if nm in prev["p"] and not nm.startswith("f:"):
                        p0[nm] = v + (v - prev["p"][nm]) * u
            cur = dict(p=p0, J=st.get("J"), names=st.get("names") or [])
            best_h, chis, why, njac, ns = None, [], "round cap", 0, 0
            for _ in range(REFIT_ROUNDS):
                search.check_budget("magnitude intervals")
                left["rounds"] -= 1
                start = dict(cur["p"])
                if fixed:
                    start.update(fixed)
                pr, x0 = search._problem(hf.hyp, hf.mode, setting, start, fb2, sb2, None, fixed=fixed)
                res = lm(pr, x0, pr.lo, pr.hi, pr.typ, max_jac=REFIT_JAC,
                         J0=_map_J(cur["J"], cur["names"], list(pr.names)))
                h = search._fit_done(pr, res, hf.hyp, hf.mode, setting, "profile", fb2, sb2, None, append=False,
                                     fixed=fixed)
                left["nsim"] += h.nsim
                njac, ns = njac + h.njac, ns + h.nsim
                low = None if best_h is None else best_h.chi2
                if best_h is None or h.chi2 < best_h.chi2:
                    best_h = h
                if h.converged:
                    why = "converged"
                elif thr is not None and best_h.chi2 <= thr:
                    why = "inside"
                elif low is not None and low - best_h.chi2 < CONV_DCHI2:
                    why = "stalled"
                elif (low is not None and thr is not None and REFIT_ROUNDS - len(chis) - 1 > 0
                      and best_h.chi2 - thr > FAR_LEVELS * LEVEL
                      and best_h.chi2 - thr > FAR_RATE * (REFIT_ROUNDS - len(chis) - 1) * (low - best_h.chi2)):
                    why = "far"
                chis.append(h.chi2)
                if why != "round cap" or left["rounds"] <= 0:
                    break
                cur = dict(p=h.p, J=h.J, names=list(h.names))
            # the point is the lowest round: resolved only when a round converged within CONV_DCHI2 of it (a later
            # round can converge higher, as the 2B projection can raise a round's chi2: k13104's refit at trim 7.64)
            cc = c
            if cc is None:
                cc = float(best_h.mags.get(fi.id) if fi.is_sensor else best_h.p[fi.pname()])
            # resolved: the converged round (the last, when any) lies within the LM's own tolerance of the lowest
            resolved = bool(h.converged and h.chi2 <= best_h.chi2 + CONV_DCHI2)
            extra = dict(mag=best_h.mags.get(fi.id), stop=best_h.stop, converged=best_h.converged, ended=why,
                         resolved=resolved, rounds=len(chis), round_chi2=chis, njac=njac, nsim=ns,
                         cpu_s=time.process_time() - t0)
            if "df" in best_h.p:  # H3b (decide.band): a point outside the second-answer band calls for the check
                extra["df"] = float(best_h.p["df"])
            ks = {k: float(v) for k, v in best_h.p.items() if k.startswith("ks@")}
            if ks:  # H3b review: so does a point with a slip factor off print (decide.band.BAND_TRIGGER)
                extra["ks"] = ks
            # review of the A6 fixes (2026-10-17): every magnitude of the point's world and its answer names, as the
            # candidates' (fit.classes.world_answer), so the band check grades every magnitude at the lowest band
            # world of the class it found, and knows that world's class (decide.band.lowest_band_world)
            extra["answer"], extra["mags"] = world_answer(search, setting, best_h)
            # owner decision of 2026-10-17, (a): the primary reading's R2 grades the lowest world of the best world's
            # class the decide found, which can be such a point; the censor reads the boxes it presses on
            extra["rows"] = point_rows(search, setting, best_h.p)
            if c is None:
                extra.update(c=cc, free=True)
            return best_h.chi2, dict(c=cc, p=best_h.p, J=best_h.J, names=list(best_h.names)), extra

        state0 = dict(c=g0, p=dict(hf.p), J=hf.J, names=list(hf.names))
        r = profile_1d(solve, g0, hf.chi2, state0, (min(a, z), max(a, z)), evals=evals, mag0=value,
                       refit_best=not hf.converged, settled=w_settled(L, U) if settle else None,
                       exhausted=lambda: left["rounds"] <= 0, ref_fit=lambda st: solve(None, st),
                       estimate_stop=w_margin(L, U) if (settle and margin) else None)
        entry["rounds"] = MAG_ROUNDS - left["rounds"]
        _finish_entry(entry, r, L, U)
    except BudgetExceeded as e:  # the full pass has finished: no interval, graded as in build 4 (not R4), flagged
        entry.update(lo=None, hi=None, W=None, determinable=None, kind="error", budget=True,
                     error=f"{type(e).__name__}: {e}", rounds=MAG_ROUNDS - left["rounds"])
    except Exception as e:  # noqa: BLE001 - no interval: the magnitude is graded as in build 4, and flagged
        entry.update(lo=None, hi=None, W=None, determinable=None, kind="error", error=f"{type(e).__name__}: {e}")
    entry["nsim"] = left["nsim"]
    entry["cpu_s"] = time.process_time() - c0
    return entry


def uv_interval(ub, fit0, row, evals=UV_SIDE_EVALS, world=""):
    """The UV lamp's interval inside the UV block (fitted apart from the hydraulic block, section 9.1): lamp_k pinned
    at each trial value inside the present side, the block's nuisances refitted (UVBlock.fit with a one-point box)."""
    c0 = time.process_time()
    g0 = float(fit0["x"]["f:" + UV])
    entry = dict(fault=UV, world=world, value=fit0.get("magnitude"), plausible=[float(row.lo), float(row.hi)],
                 box=[float(row.m_min), float(row.hi)], best_chi2=fit0["chi2"], best_stop="converged")
    try:
        a, z = ub.lamp_k_box(row.m_min, row.hi)
        entry["box_natural"] = [float(min(a, z)), float(max(a, z))]

        def solve(k, st, thr=None, prev=None):
            fr = ub.fit(True, (k, k))
            return fr["chi2"], None, dict(mag=float(ub.magnitude(k)), stop="converged", converged=True)

        r = profile_1d(solve, g0, fit0["chi2"], None, (min(a, z), max(a, z)), evals=evals,
                       mag0=fit0.get("magnitude"))
        _finish_entry(entry, r, float(row.lo), float(row.hi))
    except Exception as e:  # noqa: BLE001
        entry.update(lo=None, hi=None, W=None, determinable=None, kind="error", error=f"{type(e).__name__}: {e}")
    entry["cpu_s"] = time.process_time() - c0
    return entry


def logged_level_bound(search, cand):
    """A low level read from the logged source level (trains; stations that log the wet-well level) is not fitted:
    every world reads it from the data up to the transmitter's input bias (section 8). Its interval lies inside the
    span of that bias box, so W is at most the box's width over the plausible range ('bound')."""
    hf = cand.hyd
    w = search.ctx.world[hf.setting]
    row = search.ctx.ticket.vocab[LOGGED_LEVEL]
    q = next(q for q in w.nuisance() if q.name == "b_lt_src")
    b = float(hf.p.get("b_lt_src", 0.0))
    v = cand.mags.get(LOGGED_LEVEL)
    W = (q.hi - q.lo) / (row.hi - row.lo)
    return dict(fault=LOGGED_LEVEL + " (read from the logged source level)", world=cand.id, value=v,
                lo=None if v is None else v - (q.hi - b), hi=None if v is None else v + (b - q.lo),
                plausible=[float(row.lo), float(row.hi)], W=float(W), determinable=bool(W <= DET_W), kind="bound",
                note="not profiled: the level is read from the logged source level, up to the transmitter's input "
                     f"bias box [{q.lo:.4g}, {q.hi:.4g}] m", cpu_s=0.0, nsim=0)


# ------------------------------------------------------------------------------------------- the stage

COMPACT = ("fault", "value", "lo", "hi", "W", "W_inner", "W_outer", "outer_certified", "ref_certified", "ref_at",
           "determinable", "kind", "plausible", "box", "natural", "ref_chi2", "best_chi2", "best_stop", "lowered",
           "ends", "evals", "rounds", "refits_converged", "error", "budget", "note", "nsim", "stopped_on_margin",
           "margin_outer")


def compact(entry):
    """A magnitude's entry as each reading carries it (decision.json readings[...]['magnitude_intervals']): the
    interval and W, without the profile points (those are in 'magnitude_interval' -> 'worlds') and without CPU times
    (a reading repeats bit-identically between runs; the CPU is in the world's record and the stage's)."""
    return {k: entry[k] for k in COMPACT if k in entry}


def answer_magnitudes(cand):
    """The magnitudes the candidate's answer names, as the grading reads them: (name, how, fault instance). 'fit': a
    counted fitted fault of the hydraulic world (not reverse rotation, which has no magnitude); 'logged': a low level
    read from the logged source level; 'uv': the UV lamp, when the UV block carries it."""
    hf = cand.hyd
    out = [(fi.name, "fit", fi) for fi in hf.hyp.faults if fi.name in cand.names and fi.name != "reverse_rotation"]
    if LOGGED_LEVEL in cand.names and not hf.hyp.has(LOGGED_LEVEL):
        out.append((LOGGED_LEVEL, "logged", None))
    if UV in cand.names and cand.uv in UV_FAULT:
        out.append((UV, "uv", None))
    return out


def interval_settings(switch, primary="wide"):
    """The settings whose readings are profiled, from decide's switch: on (or True) the primary setting's readings
    (wide in build 5's runs; documented since H3b, OD1 (b)); both: also the narrow readings, and the wide ones when the
    documented setting is primary (reported only, as every refitted reading); off (or False, None) none."""
    if switch in (False, None, "off"):
        return ()
    if switch == "both":
        return (primary, "narrow") if primary == "wide" else (primary, "wide", "narrow")
    if switch in (True, "on"):
        return (primary,)
    return tuple(switch)


def interval_stage(search, full, settings=SETTINGS, settle=True, margin=True):
    """Step 7 (build 5, b): the magnitude intervals of the best world of each reading of ``settings`` (ticket and
    labeller). A world shared by two readings is profiled once. settle (decide --interval-early-stop on|off, default
    on): each profile stops once W's bounds settle the rule; off, both ends are searched within the refit caps (W is
    then an estimate, not cut just above DET_W: for a calibration of DET_W). Returns decision.json's
    'magnitude_interval' record: the rule, the constants, per reading the best world's id and its compact intervals
    (what the rules read), per world every magnitude's ends and points, the CPU and the simulations. The CPU budget
    running out inside a profile leaves that magnitude without an interval (hyd_interval), so the stage always ends."""
    c0 = time.process_time()
    rec = dict(on=True, rule=INTERVAL_RULE, det_w=DET_W, level=LEVEL, side_evals=SIDE_EVALS,
               uv_side_evals=UV_SIDE_EVALS, refit_jac=REFIT_JAC, root_tol=ROOT_TOL, ref_fits=REF_FITS,
               early_stop=bool(settle), margin_stop=bool(settle and margin), margin_w=MARGIN_W,
               settings=list(settings), readings={}, worlds=[], cpu_s=0.0, nsim=0)
    done = {}
    try:
        for setting in settings:
            cands = full.get(setting)
            if not cands:
                continue
            for reading in ("ticket", "labeller"):
                tab = class_table(cands, reading)
                if not tab:
                    continue
                best = min(tab.values(), key=lambda c: c.chi2)
                mags = {}
                for name, how, fi in answer_magnitudes(best):
                    key = (id(best.hyd), best.uv if how == "uv" else "", name)
                    if key not in done:
                        if how == "fit":
                            e = hyd_interval(search, best, fi, settle=settle, margin=margin)
                        elif how == "uv":
                            e = uv_interval(search.ctx.uv[setting], search.uv[setting][best.uv],
                                            search.ctx.ticket.vocab[UV], world=best.id)
                        else:
                            e = logged_level_bound(search, best)
                        done[key] = e
                        wrec = next((x for x in rec["worlds"] if x["world"] == best.id and x["setting"] == setting),
                                    None)
                        if wrec is None:
                            wrec = dict(world=best.id, setting=setting, readings=[], magnitudes={})
                            rec["worlds"].append(wrec)
                        wrec["magnitudes"][name] = e
                        rec["nsim"] += int(e.get("nsim") or 0)
                        search.log(f"  interval {best.id} {name}: "
                                   + (f"[{e['lo']:.4g}, {e['hi']:.4g}] W {e['W']:.3f} ({e['kind']}; "
                                      f"{e.get('evals')}, {e['cpu_s']:.0f} s)" if e.get("W") is not None
                                      else f"none ({e.get('error')})"))
                    mags[name] = compact(done[key])
                for wrec in rec["worlds"]:
                    if wrec["world"] == best.id and wrec["setting"] == setting:
                        wrec["readings"].append(f"{setting}/{reading}")
                rec["readings"][f"{setting}/{reading}"] = dict(world=best.id, magnitudes=mags)
    finally:
        rec["cpu_s"] = time.process_time() - c0
    return rec


def borderline(e):
    """Owner decision B (2026-10-11): an interval is borderline when its W lies within BORDER_W of DET_W. Never
    decisive: R2m still fires on a borderline W > DET_W; the label only lets results report such cases apart. An
    undecided interval is not borderline by itself (most are undecided, far from the line; near the line the band
    covers it); its flag says it is undecided."""
    if not e or e.get("determinable") is None or e.get("W") is None:
        return False
    return abs(e["W"] - DET_W) <= BORDER_W + 1e-12


def interval_flags(magnitudes):
    """Flags (reported, never decisive) of a reading's intervals: no interval; an undecided interval (W's bounds do not
    settle the rule: an end open with DET_W between them, or a reference that is not certified, so the estimate
    decided); a profile that found a chi2 more than the LM's convergence
    threshold below the best world's (the best world was not at its optimum along that magnitude)."""
    out = []
    for name, e in (magnitudes or {}).items():
        if e.get("determinable") is None:
            out.append(f"{name}: no magnitude interval ({e.get('error') or e.get('kind')}): graded against the tol "
                       "as in build 4")
            continue
        if e.get("kind") == "undecided":
            wo = e.get("W_outer")
            no_ref = e.get("ref_certified") is False  # build 5's wording otherwise (the regrade reproduces records)
            ref_txt = ("; its reference, the lowest chi2 seen, is not a converged fit with the fault free, so the "
                       "points inside bound nothing") if no_ref else ""
            out.append(f"{name}: its magnitude interval is undecided (W {e['W']:.3f}, "
                       f"{'points inside spanning' if no_ref else 'inside at least'} {e.get('W_inner', 0.0):.3f}, "
                       f"outer bound {'none' if wo is None else f'{wo:.3f}'}"
                       f"{'' if e.get('outer_certified') else ', not certified by converged refits'}"
                       f"{ref_txt}): the estimate decided")
        if e.get("stopped_on_margin"):
            out.append(f"{name}: its magnitude profile stopped once its outer range spanned less than "
                       f"{DET_W - MARGIN_W:.2f} of the plausible range (margin stop; W {e['W']:.3f})")
        if (e.get("lowered") or 0.0) > CONV_DCHI2:
            out.append(f"{name}: the magnitude profile found a chi2 {e['lowered']:.2f} below the best world's: the "
                       "best world was not at its optimum along this magnitude")
        if borderline(e):
            out.append(f"{name}: borderline magnitude interval (W {e['W']:.3f}, within {BORDER_W} of {DET_W}): "
                       f"{'not determinable' if e['determinable'] is False else 'determinable'}, reported apart")
    return out


__all__ = ["DET_W", "MARGIN_W", "w_margin", "BORDER_W", "LEVEL", "borderline", "INTERVAL_RULE", "profile_1d",
           "interval_kind",
           "hyd_interval", "uv_interval",
           "logged_level_bound", "interval_stage", "interval_flags", "compact", "answer_magnitudes"]
