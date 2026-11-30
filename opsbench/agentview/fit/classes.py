"""Candidate worlds, answer classes, boundary refits, the full-resolution pass and the narrow refits
(AVMIN.md sections 8 'Answer classes' and 9.5-9.6). The gold is never read here."""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from ..model.faults import Hyp
from .search import MARGIN, UV_FAULT, HFit, max_fitted, n_fitted, world_id

UV = "uv_lamp_degraded"


@dataclass
class Cand:
    hyd: HFit
    uv: str  # none | free | present | sub ('' for stations)
    chi2: float  # total, full-resolution estimate
    n: int
    k: int
    names: tuple  # answer class: fault names counted (at or above the minimum magnitude)
    mags: dict  # name -> magnitude
    n_faults: int  # faults in the world (fitted, counted or not, plus a counted low level read from the logged level)
    n_fit: int  # fitted faults only: the pair rule's count (search.n_fitted)
    labeller_ok: bool  # every fitted fault at or above its minimum (the labeller's [m_min, m_max] reading)
    setting: str = "wide"
    full: bool = False
    detail: dict = field(default_factory=dict)

    @property
    def nu(self):
        return self.chi2 / max(self.n - self.k, 1)

    @property
    def cls(self):
        return ("no_fault",) if not self.names else tuple(sorted(self.names))

    @property
    def id(self):
        return world_id(self.hyd, self.uv)


def m_min_of(vocab, name, host_acc=None):
    v = vocab[name]
    if name == "pressure_sensor_fault":
        return v.rel_min_x_acc * host_acc
    return v.m_min


def counted(vocab, world, fi_name, host, m):
    """Does a fitted fault count (at or above its minimum magnitude, the ticket's rule)?"""
    if fi_name == "reverse_rotation":
        return True
    if m is None or not np.isfinite(m):
        return False
    acc = world.obs_by[host].acc if fi_name == "pressure_sensor_fault" else None
    mm = m_min_of(vocab, fi_name, acc)
    return abs(m) >= mm - 1e-9


def derived_low_level(world, hf, vocab):
    """Trains (and stations with a logged sump level): the mean logged source level, with its fitted bias, below the
    minimum operating level is a feature of every world (the level is a driver, not a fitted fault)."""
    if "low_suction_level" not in vocab:
        return None
    lt = getattr(world, "lt1", None)
    if lt is None or "b_lt_src" not in hf.p:
        return None
    zbar = float(np.mean(lt + hf.p["b_lt_src"]))
    return world.b.doc.z_min_op - zbar


def world_answer(search, setting, hf):
    """The answer names and magnitudes of hydraulic world hf as make_cands gives its candidates', before the UV block
    (which the UV lamp's candidates add apart): (names, mags). names: the counted fitted faults and a counted low level
    read from the logged source level, sorted; mags: every fitted fault's magnitude by name, counted or not, and that
    low level's. Review of the A6 fixes (2026-10-17): a magnitude profile's point records them (fit.interval
    hyd_interval), so the band check grades every magnitude at the lowest band world of the class it found, and knows
    that world's class (decide.band.lowest_band_world)."""
    ctx = search.ctx
    vocab = ctx.ticket.vocab
    world = ctx.world[setting]
    names, mags = [], {}
    for fi in hf.hyp.faults:
        m = hf.mags.get(fi.id)
        mags[fi.name] = m
        if counted(vocab, world, fi.name, fi.host, m):
            names.append(fi.name)
    low = derived_low_level(world, hf, vocab) if "low_suction_level" in set(ctx.ticket.allowed) else None
    if low is not None and low >= vocab["low_suction_level"].m_min - 1e-9:
        names.append("low_suction_level")
        mags["low_suction_level"] = low
    return sorted(set(names)), mags


def make_cands(search, setting="wide", hfits=None, full=False):
    ctx = search.ctx
    vocab = ctx.ticket.vocab
    allowed = set(ctx.ticket.allowed)
    world = ctx.world[setting]
    uvd = search.uv.get(setting) if search.uv else None
    out = []
    for hf in hfits:
        scale = search.scale(hf.mode) if hf.mode == "search" else 1.0
        base_names, mags, lab_ok = [], {}, True
        for fi in hf.hyp.faults:
            m = hf.mags.get(fi.id)
            mags[fi.name] = m
            if counted(vocab, world, fi.name, fi.host, m):
                base_names.append(fi.name)
            else:
                lab_ok = False
        # a low level read from the logged source level (trains; stations that log the wet-well level) is a feature
        # of every world: it names the answer and counts towards the two faults an answer may hold (n_faults), but it
        # is not a fitted fault, so the pair rule does not count it (n_fit; see search.n_fitted for the documents
        # that make it a reading of the logged level)
        low = derived_low_level(world, hf, vocab) if "low_suction_level" in allowed else None
        extra = 0
        if low is not None and low >= vocab["low_suction_level"].m_min - 1e-9:
            base_names.append("low_suction_level")
            mags["low_suction_level"] = low
            extra = 1
        nf = len(hf.hyp.faults) + extra
        opts = [("", None)] if uvd is None else [("none", uvd["none"])]
        if uvd is not None and "free" in uvd:
            if nf == 0:
                opts += [("free", uvd["free"]), ("present", uvd["present"]), ("sub", uvd["sub"])]
            elif nf == 1:
                opts += [("present", uvd["present"]), ("sub", uvd["sub"]), ("free", uvd["free"])]
        for name, u in opts:
            names = list(base_names)
            mg = dict(mags)
            n_faults = nf
            ok = lab_ok
            chi2 = hf.chi2 * scale
            n = int(round(hf.n * scale))
            k = hf.k
            if u is not None:
                chi2 += u["chi2"]
                n += u["n"]
                k += u["p"]
                if name in UV_FAULT:
                    n_faults += 1
                    m = u["magnitude"]
                    mg[UV] = m
                    if abs(m) >= vocab[UV].m_min - 1e-9:
                        names.append(UV)
                    else:
                        ok = False
            if n_faults > 2:  # a third fault is not an answer
                continue
            out.append(Cand(hyd=hf, uv=name, chi2=chi2, n=n, k=k, names=tuple(sorted(set(names))), mags=mg,
                            n_faults=n_faults, n_fit=n_fitted(hf, name), labeller_ok=ok, setting=setting,
                            full=full))
    return out


def within_parsimony(cands, fit_pairs):
    """The pair rule's candidate filter (AVMIN.md section 8, 'Parsimony'): with pairs off, the worlds with at most one
    fitted fault; with pairs on, at most two. It counts fitted faults (Cand.n_fit, search.n_fitted), as
    Search.pair_policy does when it decides whether pairs are fitted, so a world that switched pairs off is never
    dropped here. A low level read from the logged source level is not a fitted fault: one fitted fault plus that
    level is a candidate with pairs off (it still makes a two-fault answer; make_cands drops a world with three)."""
    mx = max_fitted(fit_pairs)
    return [c for c in cands if c.n_fit <= mx]


def in_reading(c, reading="ticket"):
    """Does candidate c enter the reading's class table? The ticket reading takes every fitted world; the labeller
    reading only worlds whose every fitted fault is at or above its minimum, and none."""
    if reading == "labeller" and not (c.labeller_ok or c.n_fit == 0):
        return False
    if reading == "labeller" and c.n_fit == 0 and c.uv not in ("none", ""):
        return False
    return True


def class_table(cands, reading="ticket"):
    """{class: best candidate} under the ticket reading (every fitted world, sub-threshold faults drop out of the
    class) or the labeller reading (only worlds whose every fitted fault is at or above its minimum, and none)."""
    tab = {}
    for c in cands:
        if not in_reading(c, reading):
            continue
        if c.cls not in tab or c.chi2 < tab[c.cls].chi2:
            tab[c.cls] = c
    return tab


# ----------------------------------------------------------------------------------------------- boundary refits


def boundary_bounds(search, hf, fi, side, setting="wide"):
    """Natural-parameter (or sensor-coefficient) bounds that put fault fi on one side of its minimum magnitude.
    side: 'present' ([m_min, max]) or 'sub' ([0, m_min)). Returns (fault_bounds, sensor_bounds) or None."""
    ctx = search.ctx
    w = ctx.world[setting]
    voc = ctx.ticket.vocab
    v = voc[fi.name]
    eps = 1e-6
    if fi.is_sensor:
        if fi.name == "pressure_sensor_fault":
            acc = w.obs_by[fi.host].acc
            mm, hi = 2.0 * acc, 6.0 * acc
        else:
            mm, hi = v.m_min, v.hi
        cur = hf.mags.get(fi.id) or 0.0
        sgn = 1.0 if cur >= 0 else -1.0
        if side == "present":
            b = (mm, hi) if sgn > 0 else (-hi, -mm)
        else:
            b = (-(mm - eps), mm - eps)
        return {}, {fi.id: b}
    n = fi.name
    pn = fi.pname()
    mm = v.m_min
    if n in ("wrong_impeller_or_trim", "pump_running_slow", "throttled_valve"):
        lo_nat, hi_nat = 1.0 - v.hi / 100.0, 1.0 - mm / 100.0
        return ({pn: (lo_nat, hi_nat)} if side == "present" else {pn: (hi_nat + eps, 1.0)}), {}
    if n == "blocked_suction_strainer" or n == "pipe_scaling" or n == "low_suction_level":
        base = 1.0 if n == "pipe_scaling" else 0.0
        return ({pn: (mm, v.hi)} if side == "present" else {pn: (base, mm - eps)}), {}
    if n == "air_entrainment":
        return ({pn: (mm / 100.0, v.hi / 100.0)} if side == "present" else {pn: (0.0, mm / 100.0 - eps)}), {}
    if n == "worn_pump":
        from opsim.pump import wear_deficit_pp

        pm = w.pump_models(hf.p)[fi.host]
        cm = w.cat_models[fi.host]
        lo, hi = 0.0, w.wear_bounds(fi.host)
        for _ in range(40):
            mid = 0.5 * (lo + hi)
            if wear_deficit_pp(pm, mid, cm) < mm:
                lo = mid
            else:
                hi = mid
        wmin = 0.5 * (lo + hi)
        return ({pn: (wmin, w.wear_bounds(fi.host))} if side == "present" else {pn: (0.0, wmin - eps)}), {}
    if n in ("leak", "check_valve_passing"):
        cur_m = hf.mags.get(fi.id) or 0.0
        cur_v = hf.p.get(pn, 0.0)
        if cur_m > 1e-6 and cur_v > 0:
            vmin = cur_v * mm / cur_m
        else:
            vmin = mm / 100.0 if n == "leak" else None
        if vmin is None:
            return None
        # the present side spans [minimum, the end of the free range] (the ticket's plausible maximum with AV-min's
        # own 1.25 margin, as mapped by the world: 0.25 for a leak; 1.25 x the conductance of the ticket's maximum
        # for a check valve)
        top = next(q.hi for q in w.fault_params(fi, voc) if q.name == pn)
        return ({pn: (vmin, max(top, vmin * 1.5))} if side == "present" else {pn: (0.0, vmin - eps)}), {}
    if n == "clogged_filter":
        from opsim.faults import clean_bed_ratio

        tr = w._objects(hf.p)
        q_r, t_r = w.rated
        mi = hf.aux.get("M_irr_end", 0.0)
        r1 = clean_bed_ratio(tr.filt, q_r, t_r, mi, 1.0)
        r2 = clean_bed_ratio(tr.filt, q_r, t_r, mi, 2.0)
        slope = r2 - r1
        cmin = 1.0 + (mm - r1) / slope if slope > 0 else 1.0
        return ({pn: (cmin, 7.0)} if side == "present" else {pn: (1.0, max(cmin - eps, 1.0))}), {}
    return None


def boundary_refits(search, cands, best, S, setting="wide", keep=()):
    """For the best world's hypothesis and every hypothesis whose class lies within ln10 + S of the best: refit each
    fault on the other side of its minimum magnitude. Build 4 (F2): the worlds in ``keep`` (the passing singles that
    lay outside stage B's screen, Search.passing_kept) get theirs whatever their distance from the best; a refit made
    only for that reason says so in its note."""
    done = set()
    new = []
    lim = best.chi2 + MARGIN["ln10"] + S
    keep_ids = {id(h) for h in keep}
    inside = {id(c.hyd) for c in cands if c.chi2 <= lim and c.hyd.constraint == "free"}
    pool = [c for c in cands if (c.chi2 <= lim or id(c.hyd) in keep_ids) and c.hyd.constraint == "free"]
    pool.sort(key=lambda c: c.chi2)
    for c in pool:
        hf = c.hyd
        for fi in hf.hyp.faults:
            if fi.name == "reverse_rotation":
                continue
            m = hf.mags.get(fi.id)
            if m is None:
                continue
            is_counted = counted(search.ctx.ticket.vocab, search.ctx.world[setting], fi.name, fi.host, m)
            side = "sub" if is_counted else "present"
            key = (hf.hyp.id, fi.id, side, hf.mode)
            if key in done:
                continue
            done.add(key)
            bb = boundary_bounds(search, hf, fi, side, setting)
            if bb is None:
                continue
            search.check_budget("boundary refits")
            fb, sb = bb
            start = dict(hf.p)
            for k, (a, z) in fb.items():
                start[k] = min(max(start.get(k, a), a), z)
            h2 = search.fit(hf.hyp, mode=hf.mode, setting=setting, start=start, max_jac=6, fault_bounds=fb,
                            sensor_bounds=sb, constraint=f"{side}:{fi.name}")
            h2.bounds = (fb, sb)
            if id(hf) not in inside:
                h2.note = (h2.note + "; F2: boundary refit of a passing single outside the refinement screen"
                           ).strip("; ")
            new.append(h2)
            search.log(f"  boundary {h2.id}: chi2 {search.total(h2):.1f} mags {h2.mags}")
    return new


# ----------------------------------------------------------------------------------------------- threshold twins

TWIN_NEAR = 0.10  # a fault whose |magnitude| is within 10 % of its minimum (or a constrained refit's own fault)


def threshold_twins(search, hfits, setting="wide", log=None):
    """Threshold twins (AVMIN.md section 9.5a). For every world with a fault at or near its minimum magnitude (a
    boundary refit clamped at the minimum, or a free fit within TWIN_NEAR of it), the same world with that fault
    moved just across the minimum: every other nonlinear parameter unchanged, the linear ones (biases, sensor-fault
    coefficients) re-projected. One evaluation, no refit. By continuity the twin ties the original world when the
    original sits at the minimum, so the class next door is never reported further away than it is. Its chi2 is an
    upper bound on the other class's best (stop 'twin'). ``log``: where the twins are logged (default search.log;
    build 4's F3 check, Search.narrow_could_matter, evaluates them off the record and logs nothing)."""
    log = search.log if log is None else log
    ctx = search.ctx
    vocab = ctx.ticket.vocab
    w = ctx.world[setting]
    out = []
    seen = set()
    for hf in hfits:
        if hf.stop == "twin":
            continue
        for fi in hf.hyp.faults:
            if fi.name == "reverse_rotation":
                continue
            m = hf.mags.get(fi.id)
            if m is None or not np.isfinite(m):
                continue
            acc = w.obs_by[fi.host].acc if fi.name == "pressure_sensor_fault" else None
            mm = m_min_of(vocab, fi.name, acc)
            own = hf.constraint.split(":", 1)[-1] == fi.name and hf.constraint != "free"
            if not (own or abs(abs(m) - mm) <= TWIN_NEAR * mm):
                continue
            side = "sub" if counted(vocab, w, fi.name, fi.host, m) else "present"
            key = (hf.hyp.id, hf.constraint, hf.mode, fi.id, side)
            if key in seen:
                continue
            seen.add(key)
            bb = boundary_bounds(search, hf, fi, side, setting)
            if bb is None:
                continue
            search.check_budget("threshold twins")
            fb0, sb0 = hf.bounds
            fb = {**fb0, **bb[0]}
            sb = {**sb0, **bb[1]}
            try:
                h2 = search.evaluate_at(hf, fault_bounds=fb, sensor_bounds=sb,
                                        constraint=f"twin-{side}:{fi.name}" + ("" if hf.constraint == "free"
                                                                                else f"|{hf.constraint}"),
                                        note=f"threshold twin of {hf.id}: {fi.id} moved to the {side} side")
            except Exception as e:  # noqa: BLE001 - a non-convergent solve: no twin
                log(f"  twin of {hf.id} ({fi.id} {side}) failed: {type(e).__name__}: {e}")
                continue
            h2.twin_of = hf  # build 4 (F3): a narrow twin carries its source's gap to the wide world
            out.append(h2)
            log(f"  twin {h2.id}: chi2 {h2.chi2:.2f} (from {hf.chi2:.2f}) mags {h2.mags}")
    return out


__all__ = ["Cand", "make_cands", "world_answer", "within_parsimony", "in_reading", "class_table", "boundary_refits",
           "threshold_twins", "counted", "Hyp"]
