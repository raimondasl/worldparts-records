"""The expected delta chi2 at the best fit (H3b work plan A3; owner decision OD2 (c); AVMIN.md sections 9.6 and 17k).

The observed delta chi2 between the best world w and a world of another class is one realisation of the noise: its SD
is about 2 sqrt(delta chi2), so near the power-0.10 margin (0.132) it is noise (DOCONLY-DESIGN-2026-10-15 section 6
item 7). The expected delta chi2 puts w's noise-free prediction in place of the record and fits the other class to it:

    D(w, c) = min over the worlds w' of class c of  sum over rows ((mu_w - mu_w') / sigma)^2  =  2 KL(P_w || P_w')

with mu the predicted readings (the model, its projected biases and sensor-fault columns) and sigma the noise SD AV-min
estimated per row from the data, the same in both worlds. For independent Gaussian rows with a common variance,
KL(N(a, s^2) || N(b, s^2)) = (a - b)^2 / (2 s^2) per row, so D is twice the KL divergence: the labeller's own metric
in data units (families.json margins: delta chi2 = 2 KL). It is gold-blind: the gold is not read.

How it is computed (expected_table, at step 7 after the full-resolution pass, before the gold):
* the target: the best world's noise-free prediction on the full-resolution rows of each tag, mu_w = y - r sigma at its
  point (r the projected residual), and for a train the UV block's (UVBlock.noise_free) when the two worlds' UV fits
  differ;
* every other class of the reading whose observed delta chi2 lies within EXP_WINDOW of the best (the ln 3 margin plus
  four noise SDs at that margin, 2 sqrt(ln 3) each);
* its class-best world is evaluated against the target (its own point, the biases re-projected: 'unrefit'), then
  refitted to it (the Search's bounded LM, EXP_JAC Jacobians a round, EXP_ROUNDS rounds, from its own point and
  Jacobian), every fault held on its own side of its minimum so the refit stays in its class; an as-built pump that
  leaves ISO 9906 2B is projected onto it and refitted inside the shrunk box, as in every fit. A refit that has not
  converged after EXP_ROUNDS rounds goes on, up to EXP_ROUNDS_MAX rounds, while its D lies between the power-0.10
  margin and EXP_RESOLVE (ln 10): there an upper bound cannot show an ACCEPT's margin (review of the H3b build,
  2026-10-17). The lower of the refit and the own point is D. A refit that leaves the class, or stays outside ISO 9906
  2B, is not used;
* the setting the competitor is refitted in: its own (the primary reading), or one the caller names (the band check:
  'tight', the second-answer band, so the competitor is refitted inside +-0.05 Hz with the slip at print);
* kind: 'converged' (a converged refit: a local minimum of the refit from the competitor's own point, so D is an upper
  bound on the class's minimum, as every fit's chi2 is, and no longer one the LM can lower), 'upper bound' (the refit
  stopped on its budget, or was not used: D can still fall), 'observed' (no expected value: an error, or the decide's
  CPU budget ran out; the observed delta chi2 stands in and the record is flagged, OD2's fallback);
* the world D rests on (the refit's point, or the competitor's own point when that is lower or the refit is not used)
  is recorded: its setting, DOL frequency offset and slip factors (refit_df, refit_ks: the band check reads them) and
  the rows whose box it presses on (refit_rows: the censor mark reads them).
Without refitting, the value at the competitor's own point is only an upper bound on D: the competitor has fitted the
record's noise along the directions the best world's fit does not share (its fault's, and wherever its own fit stopped
short). So every class in the window is refitted. On development draw k13102 (smoke, 2026-10-17) the pipe-scaling
class was 3.03 at its own point and 2.62 refitted (observed 2.36).
"""

from __future__ import annotations

import time

import numpy as np

from ..errors import BudgetExceeded
from .lm import FitResult, lm
from .problem import Problem
from .search import MARGIN, UV_FAULT

EXP_WINDOW = MARGIN["ln3"] + 4.0 * 2.0 * float(np.sqrt(MARGIN["ln3"]))  # 14.06: ln 3 plus four SDs at that margin
EXP_JAC = 4  # Jacobians per refit round (as the full-resolution pass)
EXP_ROUNDS = 2  # refit rounds of every entry
EXP_ROUNDS_MAX = 6  # rounds at most of an entry the margin needs resolved (D between power 0.10 and EXP_RESOLVE)
EXP_RESOLVE = MARGIN["ln10"]  # an unconverged D at or below this cannot show an ACCEPT (decide.pipeline.margin_verdict)
EXPECTED_RULE = (
    "expected delta chi2 (H3b, OD2 (c)): for every other class of the reading whose observed delta chi2 lies "
    f"within {EXP_WINDOW:.2f} of the best (ln 3 plus four noise SDs at that margin), its class-best world is fitted "
    "to the best world's noise-free prediction (its readings with its projected biases and sensor-fault columns, the "
    "per-row sigma unchanged; the UV block's prediction too when the two worlds' UV fits differ), every fault held on "
    f"its side of its minimum, in rounds of {EXP_JAC} Jacobians, {EXP_ROUNDS} rounds, and up to {EXP_ROUNDS_MAX} "
    f"while it has not converged and its value lies between power 0.10 and ln 10 (an as-built pump outside ISO 9906 2B "
    "projected and refitted in the shrunk box, as in every fit), in the competitor's own setting or the one the caller "
    "names (the band check: the second-answer band). Its chi2 there, the lower of the refit and its own point, is "
    "D = 2 KL between the two worlds' noise-free predictions (Gaussian rows with the same sigma). Kind: converged (a "
    "converged refit: a local minimum from one start, which the LM cannot lower), upper bound (a refit stopped on its "
    "budget, or one not used because it left the class or ISO 9906 2B), observed (no expected value: the observed "
    "delta chi2 stands in, flagged). The world D rests on is recorded: its setting, delta f, slip factors and the "
    "rows it presses on. Classes outside the window are not computed.")


# ----------------------------------------------------------------------------------------------- the definition


def gaussian_kl(mu_a, mu_b, sigma):
    """KL(N(mu_a, diag sigma^2) || N(mu_b, diag sigma^2)): independent Gaussian rows with the same variance in both,
    sum over rows of (mu_a - mu_b)^2 / (2 sigma^2)."""
    a, b, s = (np.asarray(v, float) for v in (mu_a, mu_b, sigma))
    return float(np.sum((a - b) ** 2 / (2.0 * s ** 2)))


def expected_dchi2(mu_a, mu_b, sigma):
    """The expected delta chi2 of world b against data from world a with noise sigma: E[chi2_b - chi2_a] = sum
    ((mu_a - mu_b) / sigma)^2 = 2 KL(N(mu_a, sigma^2) || N(mu_b, sigma^2)). Takes arrays, or dicts of arrays by tag
    (summed over the tags both have)."""
    if isinstance(mu_a, dict):
        return float(sum(expected_dchi2(mu_a[t], mu_b[t], sigma[t]) for t in mu_a if t in mu_b))
    a, b, s = (np.asarray(v, float) for v in (mu_a, mu_b, sigma))
    return float(np.sum(((a - b) / s) ** 2))


class TargetProblem(Problem):
    """A fitting problem whose data are another world's noise-free prediction (``target``: tag -> values on the
    problem's rows of that tag) instead of the logged record. Rows, sigma and segments stay the record's."""

    def __init__(self, world, hyp, vocab, mode, target, **kw):
        super().__init__(world, hyp, vocab, mode, **kw)
        self.target = target

    def data(self, tag):
        g, y, sig, seg = self.world.obs_data(self.mode, tag)
        t = self.target.get(tag)
        if t is None:
            return g, y, sig, seg
        if t.size != g.size:
            raise ValueError(f"{tag}: target on {t.size} rows, the problem's mode has {g.size}")
        return g, t, sig, seg


# ----------------------------------------------------------------------------------------------- one comparison


def _point(pr, hf):
    """hf's free parameters in problem pr's order (fixed ones held by pr), clipped into pr's box."""
    return np.clip(np.array([hf.p.get(n, v) for n, v in zip(pr.names, pr.x0, strict=True)]), pr.lo, pr.hi)


def noise_free(search, hf, mode="full"):
    """World hf's noise-free prediction on the rows of ``mode``: per tag, the readings with the projected biases and
    sensor-fault columns at hf's point (y - r sigma). Returns ({tag: values}, {tag: sigma})."""
    w = search.ctx.world[hf.setting]
    fb, sb = hf.bounds
    pr = Problem(w, hf.hyp, search.ctx.ticket.vocab, mode, fault_bounds=fb, sensor_bounds=sb)
    pr.evaluate(_point(pr, hf), keep=True)
    info = pr.last["info"]
    return ({t: d["y"] - d["r"] * d["sig"] for t, d in info.items()}, {t: d["sig"] for t, d in info.items()})


def class_bounds(search, cand, setting=None):
    """Bounds that hold every fault of the candidate's hydraulic world on its side of its minimum (counted:
    [m_min, max]; not counted: [0, m_min)), on top of the world's own bounds: a refit inside them stays in the class.
    ``setting``: the world the refit runs in (the candidate's own by default)."""
    from .classes import boundary_bounds

    hf = cand.hyd
    setting = setting or hf.setting
    fb, sb = dict(hf.bounds[0]), dict(hf.bounds[1])
    for fo in hf.hyp.faults:
        if fo.name == "reverse_rotation":
            continue
        bb = boundary_bounds(search, hf, fo, "present" if fo.name in cand.names else "sub", setting)
        if bb is not None:
            for k, (a, z) in bb[0].items():
                lo0, hi0 = fb.get(k, (a, z))
                fb[k] = (max(a, lo0), min(z, hi0)) if max(a, lo0) <= min(z, hi0) else (a, z)
            sb.update(bb[1])
    return fb, sb


def _ks(p):
    """A world's slip factors (the documented setting's leaf; none at the second-answer band or in wide)."""
    return {k: float(v) for k, v in p.items() if k.startswith("ks@")}


def _rows(w, p):
    """The rows whose box a world at p presses on (BaseWorld.binding_rows), as the record keeps them."""
    if not hasattr(w, "binding_rows"):
        return []
    keys = ("param", "row", "side", "value", "basis")
    return [{k: r.get(k) for k in keys} for r in w.binding_rows(p)]


def _uv_box(ub, voc, uv, fit=None):
    """The lamp-factor box that keeps a UV fit on its side of the minimum: 'present' [m_min, max], 'sub' [0, m_min);
    'free' (its class holds uv_lamp_degraded when its magnitude is at least m_min) the side its own magnitude is on,
    inside the free fit's own box (review of the H3b build, 2026-10-17: a free fit was refitted in the whole box, so it
    could leave its class)."""
    if uv == "present":
        return ub.lamp_k_box(voc.m_min, voc.hi)
    if uv == "sub":
        return ub.lamp_k_box(0.0, voc.m_min - 1e-6)
    if uv == "free" and fit is not None:
        if float(fit["magnitude"]) >= voc.m_min - 1e-9:
            return ub.lamp_k_box(voc.m_min)
        return ub.lamp_k_box(0.0, voc.m_min - 1e-6)
    return None


def uv_part(search, best, comp, setting=None):
    """The UV block's share of D: 0 when both worlds use the same UV fit; else the competitor's UV fit refitted to
    the best one's noise-free AIT-201 prediction (its own point and the block's starts; the block's fits cost
    milliseconds), its lamp factor held on its own side of the minimum. The UV block is the same in the documented
    setting and at its second-answer band (the band is the DOL frequency's); ``setting`` (the competitor's by default)
    names the block. Returns its share, the value at the competitor's own UV point, and the rows the UV fit D rests on
    presses on."""
    if best.uv == comp.uv or not search.uv:
        return dict(dchi2=0.0, unrefit=0.0, same=True, rows=[])
    setting = setting or comp.hyd.setting
    ub = search.ctx.uv[setting]
    fits = search.uv[setting]
    target = ub.noise_free(fits[best.uv])
    fc = fits[comp.uv]
    names = list(fc["x"])
    with_k = comp.uv in UV_FAULT
    x = np.array([fc["x"][n] for n in names])
    r0, _, _ = ub.residual(x, with_k, y=target)
    unrefit = float(r0 @ r0)
    voc = search.ctx.ticket.vocab.get("uv_lamp_degraded")
    chi2, xr = ub.fit_to(target, with_k, _uv_box(ub, voc, comp.uv, fc) if with_k else None, x0=fc["x"])
    if with_k and voc is not None and "f:uv_lamp_degraded" in xr:  # the class after the refit: a refit that left
        # its side of the minimum (the box should prevent it) is not used
        m = ub.magnitude(xr["f:uv_lamp_degraded"])
        if (m >= voc.m_min - 1e-9) != (float(fc["magnitude"]) >= voc.m_min - 1e-9):
            chi2 = np.inf
    use = xr if chi2 < unrefit else dict(fc["x"])
    rows = [dict({k: r.get(k) for k in ("param", "row", "side", "value", "basis")}, block="uv")
            for r in ub.binding_rows(dict(x=use))]
    return dict(dchi2=float(min(chi2, unrefit)), unrefit=unrefit, same=False, rows=rows)


def _needs_more(d):
    """Whether an unconverged refit goes on past EXP_ROUNDS: its D lies where an upper bound decides nothing (above
    the power-0.10 margin, at or below EXP_RESOLVE)."""
    return MARGIN["power_0.10"] < d <= EXP_RESOLVE


def expected_one(search, best, comp, target, max_jac=EXP_JAC, rounds=EXP_ROUNDS, setting=None,
                 rounds_max=EXP_ROUNDS_MAX):
    """D(best, comp's class): the competitor's class-best world fitted to the best world's noise-free prediction
    ``target`` (noise_free), in its own setting or in ``setting`` (the band check: 'tight'); its UV block's share added
    (uv_part). Returns the entry (module docstring): the competitor's class-best world's DOL frequency offset and slip
    factors (df, ks), and those of the world D rests on (refit_df, refit_ks; the band check reads them), with the rows
    that world presses on (refit_rows; the censor mark reads them)."""
    from .classes import make_cands

    c0 = time.process_time()
    hf = comp.hyd
    setting = setting or hf.setting
    ent = dict(cls=list(comp.cls), id=comp.id, setting=setting, source_setting=hf.setting,
               dchi2_observed=float(comp.chi2 - best.chi2), njac=0, nsim=0, rounds=0, df=hf.p.get("df"),
               ks=_ks(hf.p))
    uvp = uv_part(search, best, comp, setting)
    ent["uv"] = {k: v for k, v in uvp.items() if k != "rows"}
    w = search.ctx.world[setting]
    if hf is best.hyd:  # the same hydraulic world, another UV fit: the UV block alone differs
        ent.update(hyd=0.0, hyd_unrefit=0.0, dchi2=uvp["dchi2"], unrefit=uvp["unrefit"], kind="converged",
                   converged=True, note="same hydraulic world; the UV block's share only", refit_setting=hf.setting,
                   refit_source="the best world's own hydraulic world", refit_df=hf.p.get("df"), refit_ks=_ks(hf.p),
                   refit_rows=_rows(search.ctx.world[hf.setting], hf.p) + uvp["rows"])
        ent["cpu_s"] = time.process_time() - c0
        return ent
    fb, sb = class_bounds(search, comp, setting)
    pr = TargetProblem(w, hf.hyp, search.ctx.ticket.vocab, "full", target, fault_bounds=fb, sensor_bounds=sb)
    x0 = _point(pr, hf)
    rv = pr.evaluate(x0, keep=True)
    unrefit = float(np.sum(rv[: rv.size - pr.last["pen"].size] ** 2))
    best_val, kind, conv, note = unrefit, "upper bound", False, "its own point (no refit kept)"
    best_p, src = pr.pdict(x0), "the competitor's own point"
    same_setting = setting == hf.setting
    x, J = x0, (hf.J if same_setting and (hf.mode == "full" or w.stride == 1) else None)
    nsim = 0
    for i in range(max(rounds, rounds_max)):
        search.check_budget("expected delta chi2")
        res = lm(pr, x, pr.lo, pr.hi, pr.typ, max_jac=max_jac, J0=J)
        ent["njac"] += res.njac
        ent["rounds"] = i + 1
        h2 = search._finish(pr, res, hf.hyp, "full", setting, hf.constraint)
        bad = [u for u, ok in h2.member.items() if not ok]
        if bad:  # as every fit (Search._fit_done): the as-built projected onto ISO 9906 2B, refitted in the shrunk box
            nb, pt = search._member_box(w, h2, bad, None)
            pr2 = TargetProblem(w, hf.hyp, search.ctx.ticket.vocab, "full", target, fault_bounds=fb,
                                sensor_bounds=sb, nuisance_bounds=nb)
            x2 = np.clip(np.array([pt.get(n, v) for n, v in zip(pr2.names, pr2.x0, strict=True)]), pr2.lo, pr2.hi)
            res2 = lm(pr2, x2, pr2.lo, pr2.hi, pr2.typ, max_jac=max_jac)
            ent["njac"] += res2.njac
            nsim += pr2.nsim
            h2, res = search._finish(pr2, res2, hf.hyp, "full", setting, hf.constraint), res2
            ent["projected"] = ent.get("projected", 0) + 1
        member = all(h2.member.values()) if h2.member else True
        same = [c for c in make_cands(search, setting, [h2], full=True) if c.uv == comp.uv]
        in_class = bool(same) and same[0].cls == comp.cls
        if not member or not in_class:
            note = ("refit not used: " + ("an as-built pump left ISO 9906 2B" if not member else
                                          f"it left the class ({same[0].cls if same else 'no answer'})"))
            break
        if h2.chi2 < best_val:
            best_val, note = h2.chi2, f"refit, round {i + 1} ({res.stop})"
            best_p, src = dict(h2.p), "the refit"
            kind, conv = ("converged", True) if res.converged else ("upper bound", False)
        if res.converged or res.stop != "budget":
            if res.converged and h2.chi2 <= best_val + 1e-9:
                kind, conv = "converged", True
            break
        if i + 1 >= rounds and not _needs_more(best_val + uvp["dchi2"]):
            break
        x, J = (res.x, res.J) if not bad else (_point(pr, h2), None)
    ent.update(hyd=best_val, hyd_unrefit=unrefit, dchi2=best_val + uvp["dchi2"], unrefit=unrefit + uvp["unrefit"],
               kind=kind, converged=conv, note=note, nsim=pr.nsim + nsim, refit_setting=setting, refit_source=src,
               refit_df=best_p.get("df"), refit_ks=_ks(best_p), refit_rows=_rows(w, best_p) + uvp["rows"],
               went_on=ent["rounds"] > rounds, cpu_s=time.process_time() - c0)
    return ent


# ----------------------------------------------------------------------------------------------- the table


def _fallback(comp, obs, note):
    """An entry without an expected value: the observed delta chi2 stands in (OD2's fallback); the world it rests on
    is the competitor's class-best world."""
    hf = comp.hyd
    return dict(cls=list(comp.cls), id=comp.id, dchi2_observed=obs, dchi2=obs, kind="observed", converged=False,
                df=hf.p.get("df"), ks=_ks(hf.p), refit_setting=hf.setting,
                refit_source="the competitor's class-best world (observed delta chi2)", refit_df=hf.p.get("df"),
                refit_ks=_ks(hf.p), refit_rows=None, note=note)


def expected_table(search, tab, best, setting=None):
    """The expected delta chi2 of every other class of a reading's class table ``tab`` (class -> candidate) within
    EXP_WINDOW of ``best`` (observed), nearest first; each competitor refitted in its own setting, or in ``setting``
    (the band check: 'tight'). A class whose comparison fails, or that the decide's CPU budget leaves out, gets the
    observed delta chi2 (kind 'observed', with why). Returns decision.json's record: dict(rule, window, best, entries,
    cpu_s)."""
    c0 = time.process_time()
    others = sorted((c for cls, c in tab.items() if cls != best.cls), key=lambda c: c.chi2)
    rec = dict(rule=EXPECTED_RULE, window=EXP_WINDOW, best=best.id, setting=setting or best.hyd.setting, entries=[],
               outside_window=[dict(cls=list(c.cls), id=c.id, dchi2_observed=float(c.chi2 - best.chi2))
                               for c in others if c.chi2 - best.chi2 > EXP_WINDOW])
    inside = [c for c in others if c.chi2 - best.chi2 <= EXP_WINDOW]
    target = None
    budget = False
    for comp in inside:
        obs = float(comp.chi2 - best.chi2)
        if budget:
            rec["entries"].append(_fallback(comp, obs, "the decide's CPU budget ran out before this class"))
            continue
        try:
            if target is None:
                target = noise_free(search, best.hyd)[0]
            rec["entries"].append(expected_one(search, best, comp, target, setting=setting))
        except BudgetExceeded as e:
            budget = True
            rec["entries"].append(_fallback(comp, obs, f"CPU budget: {e}"))
        except Exception as e:  # noqa: BLE001 - no expected value: the observed one stands in, flagged
            rec["entries"].append(_fallback(comp, obs, f"{type(e).__name__}: {e}"))
    rec["entries"].sort(key=lambda e: e["dchi2"])
    rec["budget"] = budget
    rec["cpu_s"] = time.process_time() - c0
    for e in rec["entries"]:
        search.log(f"  expected dchi2 {e['id']}: {e['dchi2']:.3f} (observed {e['dchi2_observed']:.3f}; {e['kind']}"
                   + (f", {e['rounds']} rounds" if e.get("rounds") else "") + ")")
    return rec


__all__ = ["EXP_WINDOW", "EXP_JAC", "EXP_ROUNDS", "EXP_ROUNDS_MAX", "EXP_RESOLVE", "EXPECTED_RULE", "gaussian_kl",
           "expected_dchi2", "TargetProblem", "noise_free", "class_bounds", "uv_part", "expected_one",
           "expected_table", "FitResult"]
