"""Task validation (PREREGISTRATION 6.2-6.5): the oracle's Asimov screen and Monte Carlo, the reference
and naive estimators on the same realisations, tolerances, and the validity verdict with its rejection
log. Realisations are processed in parallel (one process per core by default).
"""

from __future__ import annotations

import os
import time
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass, field

import numpy as np

from .diagnosis import (
    Screen,
    asimov_screen,
    fit_hypothesis,
    label_of,
    magnitudes,
    multistart_fit,
    named,
    resolves,
    truth_hyp,
    verdict,
)
from .engine import NONE, SENSOR_FAULTS, Problem
from .grade import grade_diagnosis
from .keys import key_statistics
from .pipeline import ESTIMATORS, ORACLE, TaskContext
from .spec import (
    CHI2_RED_BAND,
    DET_W,
    MAGNITUDE_RANGE,
    MC_COLD_MARGIN,
    MC_MAX_ITER,
    N_REALISATIONS,
    NAIVE_FAIL,
    ORACLE_PASS,
    REFERENCE_PASS,
    floor_for,
)


@dataclass
class Report:
    task_id: str
    family: str
    stratum: str | None
    accepted: bool = False
    rejections: list = field(default_factory=list)  # (rule, estimator, detail)
    truth: dict = field(default_factory=dict)
    rates: dict = field(default_factory=dict)
    realisations: dict = field(default_factory=dict)
    timing: dict = field(default_factory=dict)
    info: dict = field(default_factory=dict)

    def reject(self, rule, estimator, detail=""):
        self.rejections.append((rule, estimator, detail))


# --------------------------------------------------------------------------------- per-realisation work

_W = {}


def _init_worker(task, state):
    _W.clear()
    _W["ctx"] = TaskContext(task)
    _W["state"] = state
    ctx = _W["ctx"]
    ctx.input_var.update(state.get("input_var", {}))
    for name, st in state["asimov"].items():
        est = ESTIMATORS[name]
        ctx.prepare(est, None, asimov_noise=st.get("noise"))


def _hyp_sigma(pr):
    return np.concatenate([t.obs.sigma for t in pr.terms]) if pr.terms else np.zeros(0)


def _chord(pr, theta, J, sig_a, cold=True):
    """A realisation's refit (review finding 5). First the chord from the Asimov optimum (the Asimov Jacobian
    with rows rescaled by the realisation's sigma, adaptive damping), then Levenberg-Marquardt with fresh
    Jacobians to the Gauss-Newton convergence test (``engine.lm_solve``, at most ``MC_MAX_ITER`` iterations).
    With ``cold``, a second fit starts from the prior centre (the Asimov screen's multi-start over each fault
    magnitude's lower end, middle and upper end, ``diagnosis.multistart_fit``) and runs to the same test; the
    lower chi2 is kept. A fixed number of polish iterations from the noise-free optimum used to stop early
    along shallow valleys and keep that optimum's position (anchored estimates, chi2 up to 2.5 too high).
    Along a flat-bottomed, curved valley (a small pump fault against the as-built box) no local method meets
    the test in 60 iterations; there the refit is within a few tenths of chi2 of the profile minimum and its
    estimate can sit anywhere on the floor (A6.9 finding 5), which the tolerance-information rule of
    ``keys.key_statistics`` makes harmless for grading. ``info['refit']`` records the convergence."""
    sig = _hyp_sigma(pr)
    n = sig.size
    Jr = J.copy()
    with np.errstate(divide="ignore", invalid="ignore"):
        ratio = np.where(np.isfinite(sig) & np.isfinite(sig_a[:n]) & (sig > 0), sig_a[:n] / sig, 0.0)
    Jr[:n] = J[:n] * ratio[:, None]
    f = pr.chord_fit(theta, Jr)
    if not len(pr.space):
        f.info["refit"] = dict(converged=True, start="asimov", cold_gain=0.0)
        return f
    g = pr.fit(x0=f.theta, max_iter=MC_MAX_ITER, converge=True)
    best, start = (g, "asimov") if g.ok and g.chi2 <= f.chi2 else (f, "chord")
    cold_gain = np.nan
    if cold:
        c = multistart_fit(pr, max_iter=MC_MAX_ITER, converge=True)
        if c.ok:
            cold_gain = float(best.chi2 - c.chi2)
            if c.chi2 < best.chi2:
                best, start = c, "cold"
    best.info["refit"] = dict(converged=bool(best.info.get("converged", False)), start=start, cold_gain=cold_gain,
                              pred_gn=float(best.info.get("pred_gn", np.nan)))
    return best


def _naive_answer(ctx, est, obs, model, hyps):
    """Naive estimator: hypotheses in vocabulary order; one 'fits' when every bin residual is within the
    stated accuracy with datasheet values at face value: no nuisance and no sensor bias (its sensor mode
    'naive' profiles none; only a sensor-fault hypothesis' own magnitude is fitted)."""
    from .engine import sensor_model

    best = None
    for h in hyps:
        pr = Problem(model, h, obs, est.sensor_mode, 0.0, ctx.task.t_end)
        try:
            fit = pr.fit(max_iter=5) if len(pr.space) else pr.fit()
        except Exception:
            continue
        pred = model.predict(fit.theta[None, :], h) if len(pr.space) else model.predict(np.zeros((1, 0)), h)
        worst = 0.0
        for t in pr.terms:
            o = t.obs
            p = np.asarray((o.A @ pred[o.tag].T).T)[0]
            acc = sensor_model(o.spec, "reference").bound
            acc_units = acc * np.abs(p) if t.sm.kind == "gain" else acc
            ok = np.isfinite(o.sigma)
            if np.any(ok):
                worst = max(worst, float(np.max(np.abs(o.y - p)[ok] / np.maximum(acc_units, 1e-12)[ok]
                                             if np.ndim(acc_units) else np.abs(o.y - p)[ok] / max(acc_units, 1e-12))))
        if worst <= 1.0:
            return h, magnitudes(pr, fit, h)
        if best is None or worst < best[0]:
            best = (worst, h, magnitudes(pr, fit, h))
    return (best[1], best[2]) if best else (NONE, {})


def _realisation(k):
    return k, f3_realisation(_W["ctx"], _W["state"], k)


def f3_realisation(ctx, state, k, ests=None):
    """Every estimator's refits of realisation k (``ests``: only these, e.g. R2 catching up or the estimators
    whose rates are still open): {estimator: {hypothesis label: fit summary}}, and the naive estimator's
    answer. ``state['asimov'][name]['fits']`` holds every screened hypothesis; a hypothesis far from the best on
    the Asimov data is skipped on this realisation only if it stays far with the information the realisation
    keeps (``skip_on_realisation``)."""
    task = ctx.task
    from .realise import realisation

    tick = time.perf_counter()
    data, mask = realisation(task, k)
    secs = {"data": time.perf_counter() - tick}
    out = {}
    t0, t_end = float(ctx.t_int[0]), task.t_end
    for name, st in state["asimov"].items():
        if ests is not None and name not in ests:
            continue
        tick = time.perf_counter()
        est = ESTIMATORS[name]
        model, obs = ctx.prepare(est, k, data, mask)
        res = {}
        kept = skip_on_realisation(st, model, obs, ctx._templates.get(name), est.sensor_mode, t0, t_end)
        probs = {}
        for label, (h, theta, J, sig_a) in st["fits"].items():
            if label in kept and kept[label][0]:
                res[label] = dict(chi2=np.inf, dof=1, mags={}, level=h.level, skipped=True,
                                  retained=round(kept[label][1], 4))
                continue
            pr = Problem(model, h, obs, est.sensor_mode, t0, t_end)
            probs[label] = pr
            try:
                f = _chord(pr, theta, J, sig_a, cold=False)
                res[label] = dict(chi2=f.chi2, dof=f.dof, mags=magnitudes(pr, f, h), level=h.level,
                                  refit=f.info["refit"])
                if label in kept:  # an Asimov skip candidate this realisation keeps too little of to skip
                    res[label]["retained"] = round(kept[label][1], 4)
            except Exception as e:  # a failed refit counts as a very poor fit
                res[label] = dict(chi2=np.inf, dof=1, mags={}, level=h.level, error=repr(e))
        # cold refits from the prior centre (finding 5) for every hypothesis that can enter a verdict: within
        # MC_COLD_MARGIN (times the reduced chi-square the estimator scales by) of the best warm refit
        fin = [v for v in res.values() if np.isfinite(v["chi2"])]
        if fin:
            best = min(fin, key=lambda v: v["chi2"])
            c_hat = 1.0 if name == "oracle" else max(1.0, best["chi2"] / max(best["dof"], 1))
            for label, pr in probs.items():
                v = res[label]
                if not np.isfinite(v["chi2"]) or v["chi2"] > best["chi2"] + MC_COLD_MARGIN * c_hat:
                    continue
                try:
                    c = multistart_fit(pr, max_iter=MC_MAX_ITER, converge=True)
                except Exception:
                    continue
                v["refit"] = dict(v["refit"], cold_gain=float(v["chi2"] - c.chi2) if c.ok else np.nan)
                if c.ok and c.chi2 < v["chi2"]:
                    v.update(chi2=c.chi2, dof=c.dof, mags=magnitudes(pr, c, pr.hyp),
                             refit=dict(v["refit"], start="cold", converged=bool(c.info.get("converged", False))))
        out[name] = res
        secs[name] = time.perf_counter() - tick
    if "naive" in state and (ests is None or "naive" in ests):
        tick = time.perf_counter()
        est = ESTIMATORS["naive"]
        model, obs = ctx.prepare(est, k, data, mask)
        h, mags = _naive_answer(ctx, est, obs, model, state["naive"]["order"])
        out["naive"] = dict(hyp=h.label, names=h.names, mags=mags)
        secs["naive"] = time.perf_counter() - tick
    out["_seconds"] = secs
    return out


# ------------------------------------------------------------------------------------------ helpers


SKIP_DCHI2 = 1000.0


def _skip_set(chi2: dict, dof: dict, scaled: bool) -> dict:
    """The skip candidates: {label: D}, D the hypothesis' Asimov Delta chi2 from the best fit (divided, for the
    references, by the reduced chi-square they will see on a realisation), for every D > SKIP_DCHI2. A candidate
    is skipped on a realisation only when the Asimov Delta chi2 of the information that realisation keeps,
    retained x D, still exceeds SKIP_DCHI2 (``skip_on_realisation``).

    Why per realisation (review of 2026-09-26, finding 1). The realisations lose 9-59 % of the Asimov bins to
    artefacts and cleaning (removed frozen runs of an input tag drop every sample they cover), sometimes the
    informative ones, so a hypothesis' Delta chi2 on a realisation fell to 0.16 of its Asimov value (F3/G-epa 14,
    check_valve_passing at D = 309.5: 49 on one of 100 realisations), far below the D + 2 sqrt(D) z of a noise
    excursion alone; and the retained fraction of a sensor fault's D, local in time, fell to 0.05 (D = 3,860
    retaining 182). The retained Asimov Delta chi2 explains the realisations: their Delta chi2 was 0.51-1.47 times
    retained x D (median 0.92-1.03) on the 300 realisation fits of F3/G-epa 14 and F3/G-ind 62. A skipped
    hypothesis therefore keeps about 500 or more against the admission threshold of 10."""
    best = min(chi2, key=chi2.get)
    c_hat = 1.0
    if scaled:
        c_hat = max(1.0, (chi2[best] + dof[best]) / max(dof[best], 1))
    return {h: float((c - chi2[best]) / c_hat) for h, c in chi2.items() if (c - chi2[best]) / c_hat > SKIP_DCHI2}


def row_layout(model, tmpl, sensor_mode, t0, t_end) -> list:
    """[(tag, bins)] of a Problem's residual rows on the Asimov template ``tmpl`` (the layout of an Asimov fit's
    residual vector ``FitResult.r``, whose remaining rows are the model's penalty)."""
    pr = Problem(model, NONE, tmpl, sensor_mode, t0, t_end)
    return [(t.obs.tag, int(t.obs.y.size)) for t in pr.terms]


def retained_information(r, layout, tmpl, obs, r0=None) -> float:
    """The share of an Asimov Delta chi2 that a realisation keeps: sum_i d_i (sigma_asimov,i / sigma_real,i)^2 over
    sum_i d_i, with d_i = r_i^2 - r0_i^2 the row's part of the Delta chi2 between the hypothesis' Asimov residuals r
    and the best fit's r0 (rows by ``layout``, per tag and template bin; r0 None: zero, the oracle's truth fit, whose
    Asimov chi2 is about 0), and a bin the realisation lost (infinite sigma) weighted 0. The penalty rows (the
    as-built prior) are kept whole. For a reference the best fit carries its form error in every row, so the share
    of the difference, not of the hypothesis' own chi2, is what the realisation keeps."""
    r = np.asarray(r, float)
    r0 = np.zeros_like(r) if r0 is None else np.asarray(r0, float)
    num = den = 0.0
    i = 0
    for tag, m in layout:
        d = r[i:i + m] ** 2 - r0[i:i + m] ** 2
        i += m
        sa = np.asarray(tmpl[tag].sigma, float)
        o = obs.get(tag)
        sk = np.asarray(o.sigma, float) if o is not None and o.sigma.size == m else np.full(m, np.inf)
        with np.errstate(divide="ignore", invalid="ignore"):
            w = np.where(np.isfinite(sa) & np.isfinite(sk) & (sk > 0), (sa / sk) ** 2, 0.0)
        num += float(np.sum(d * w))
        den += float(np.sum(d))
    pen = float(np.sum(r[i:] ** 2) - np.sum(r0[i:] ** 2))
    num += pen
    den += pen
    return num / den if den > 0 else 1.0


def skip_on_realisation(st, model, obs, tmpl, sensor_mode, t0, t_end) -> dict:
    """{label: (skip, retained)} of an estimator's skip candidates (``st['skip']``, ``_skip_set``) on one
    realisation: skipped when retained x D > SKIP_DCHI2, with ``retained_information`` from the candidate's Asimov
    residuals (``st['skip_r']``). A candidate without residuals, or without the Asimov template, is refitted."""
    cand = st.get("skip") or {}
    if not cand:
        return {}
    rs = st.get("skip_r") or {}
    r0 = st.get("skip_r0")
    layout = row_layout(model, tmpl, sensor_mode, t0, t_end) if tmpl is not None else None
    out = {}
    for label, d in cand.items():
        r = rs.get(label)
        if r is None or layout is None:
            out[label] = (False, float("nan"))
            continue
        f = retained_information(r, layout, tmpl, obs, r0)
        out[label] = (bool(f * d > SKIP_DCHI2), f)
    return out


def _hyp_by_label(hyps):
    return {h.label: h for h in hyps}


def _truth_magnitudes(task):
    out = {}
    for f in task.faults:
        if f.name in SENSOR_FAULTS:
            out[f.name] = float(f.sign * f.magnitude)
        elif f.name != "none":
            out[f.name] = float(f.magnitude)
    return out


def rated_clean_drop_bar(task, target) -> float:
    """The documented clean vessel drop at rated flow and temperature (plant.md) of a task's filter, bar."""
    from .doc import document_filtration, document_train

    if task.archetype == "filtration":
        return next(f["dp_rated"] for f in document_filtration(task)["filters"] if f["name"] == target) / 1e5
    if task.archetype == "train":
        return document_train(task)["filt"]["dp_rated"] / 1e5
    raise KeyError(f"{task.task_id}: no filter")


def _floor_extra(task, name) -> dict:
    """Per-task quantities a truth fault's A5.1 tolerance floor needs: a sensor fault's stated accuracy, and for
    `clogged_filter` the target filter's documented rated clean drop (review finding 4: the floor is
    max(3 %, 0.01 bar / rated drop) in ratio units, and the 0.01-bar term dominates for drops below 0.33 bar)."""
    extra = {}
    if name in SENSOR_FAULTS:
        tgt = next(f.target for f in task.faults if f.name == name)
        extra["accuracy"] = task.tag(tgt).accuracy_units()
    if name == "clogged_filter":
        tgt = next(f.target for f in task.faults if f.name == name)
        extra["rated_dp_bar"] = rated_clean_drop_bar(task, tgt)
    return extra


def _floor(task, name):
    """A5.1 tolerance floor of a truth fault's magnitude (``_floor_extra``)."""
    return floor_for(name, _truth_magnitudes(task).get(name, 0.0), _floor_extra(task, name))


def magnitude_range(task, name):
    """Plausible range [L, U] of an F3 magnitude in its answer unit (A6.2): [0, vocabulary maximum]
    (`clogged_filter` [1, 3], `pipe_scaling` [1, 50]); a sensor fault is signed, [-6, 6] x the tag's stated
    accuracy (its vocabulary maximum)."""
    if name in SENSOR_FAULTS:
        tgt = next(f.target for f in task.faults if f.name == name)
        acc = task.tag(tgt).accuracy_units()
        return (-6.0 * acc, 6.0 * acc)
    return MAGNITUDE_RANGE[name]


def magnitude_profiles(model, pr, fit, hyp) -> dict:
    """Exact 95 % profile interval of every fault magnitude of the hypothesis on its Asimov fit, in answer
    units (``engine.profile_magnitude``; review finding 5). Returns {fault name: (value, lo, hi)}."""
    from .engine import profile_magnitude

    out = {}
    for name, tgt in hyp.faults:
        if name == "reverse_rotation":
            continue
        if name in SENSOR_FAULTS:
            spec = model.specs[tgt]
            m_lo, m_hi = model.sensor_fault_bounds(spec, name)
            g = float(fit.info[tgt]["fault"][0][2])
            kb = (m_lo, m_hi) if g > 0 else (-m_hi, -m_lo)
            v, lo, hi = profile_magnitude(pr, fit, name, kb)
            f = 100.0 if spec.fault_is_gain() else 1.0
            out[name] = (v * f, lo * f, hi * f)
        else:
            key = f"{name}@{tgt}" if tgt else name
            p = pr.space.params[pr.space.index(key)]
            out[name] = profile_magnitude(pr, fit, name, (p.lo, p.hi))
    return out


def n_par_table(model, hyps) -> dict:
    """AIC parameter count of each hypothesis for R-b and R2 (review finding 14): the parameters a hypothesis
    adds to `none`'s (its magnitudes and, under `leak`, the exponent beta), plus two per sensor fault (its
    magnitude and onset, which are profiled inside the variable projection; its mode is a discrete choice)."""
    base = len(model.param_space(NONE))
    return {h: len(model.param_space(h)) - base + 2 * sum(1 for f, _ in h.faults if f in SENSOR_FAULTS)
            for h in hyps}


BUNDLE_MAX_BYTES = 5_000_000  # PREREGISTRATION 6.5: a bundle is at most 5 MB
BUNDLE_OTHER_BYTES = 100_000  # allowance for task.md, plant.md, plant.inp, tables/ and events.csv


def bundle_bytes(task, k: int = 1, bundle_dir=None) -> int:
    """Size of a task's bundle realisation (PREREGISTRATION 5, 6.5). With ``bundle_dir`` (a written
    ``r<k>/`` directory) the files are measured; otherwise the historian export of realisation k is
    written to CSV in memory (the ``data/`` the bundle holds, which dominates) and ``BUNDLE_OTHER_BYTES``
    is added for the other files."""
    if bundle_dir is not None:
        total = 0
        for root, _, files in os.walk(bundle_dir):
            total += sum(os.path.getsize(os.path.join(root, f)) for f in files)
        return int(total)
    from .realise import realisation

    data, _ = realisation(task, k)
    return len(data.to_csv(index=False, lineterminator="\n").encode("utf-8")) + BUNDLE_OTHER_BYTES


def refit_summary(results, names) -> dict:
    """Convergence of the Monte Carlo refits: per estimator, the share of refits that met the Gauss-Newton
    test and the largest chi2 a cold start gained over the warm refit."""
    out = {}
    for name in names:
        conv, gains = [], []
        for out_k in results.values():
            r = out_k.get(name, {})
            items = r.values() if all(isinstance(v, dict) for v in r.values()) else [r]
            for v in items:
                rf = v.get("refit") if isinstance(v, dict) else None
                if rf:
                    conv.append(bool(rf.get("converged", False)))
                    if np.isfinite(rf.get("cold_gain", np.nan)):
                        gains.append(float(rf["cold_gain"]))
        if conv:
            out[name] = dict(converged=float(np.mean(conv)), n=len(conv),
                             max_cold_gain=float(max(gains)) if gains else None)
    return out


def _answer(label, names, mags, resolving_choice):
    """An estimator's diagnosis answer from its consistent set. An ambiguous set that holds `none` lists it
    (`none` is a vocabulary name; the answer is the estimator's consistent set as it stands)."""
    if label == "no_fault":
        return {"verdict": "no_fault", "faults": []}
    if label in ("identified", "target_ambiguous"):
        return {"verdict": "identified", "faults": list(names),
                "magnitudes": {n: {"value": mags.get(n)} for n in names}}
    return {"verdict": "ambiguous", "faults": list(names), "resolving_measurement": resolving_choice}


# ------------------------------------------------------------------------------------------ F3


def validate_f3(task, n_real=N_REALISATIONS, estimators=("oracle", "R-a", "R-b", "R2", "naive"), processes=None,
                log=print, check_resolving=True, skip=True) -> Report:
    """Fixed-sample F3 validation: every estimator on realisations 1..n_real, each fitting every screened
    hypothesis except those ``skip_on_realisation`` skips (``skip=False``: none is skipped, for tests). The
    development and test sets use the sequential validation of ``validation.seqval`` (PREREGISTRATION 6.5), which
    shares these stages and ``f3_aggregate``."""
    rep = Report(task_id=task.task_id, family=task.family, stratum=task.stratum)
    T0 = time.perf_counter()
    if task.archetype != "station":
        estimators = tuple(e for e in estimators if e != "R2")  # R2 exists for the station only (A6.8)
    ctx = TaskContext(task)
    rep.info["bins"] = ctx.bins.usage()
    from .realise import transmitter_range

    rng = transmitter_range(task, ctx.bins.eval_idx)
    if rng:
        rep.reject("transmitter_range", "generator", "; ".join(rng))
        rep.timing["total_s"] = time.perf_counter() - T0
        return rep
    # 1. oracle Asimov screen (its noise model first: the input-noise term at the truth's Asimov fit)
    t = time.perf_counter()
    ctx.setup_input_noise(ORACLE, truth_hyp(task))
    nproc = processes if processes is not None else max(1, (os.cpu_count() or 2) - 1)
    if nproc > 1:
        from .diagnosis import _screen_init

        with ProcessPoolExecutor(max_workers=nproc, initializer=_screen_init,
                                 initargs=(task, "oracle", None, ctx.input_var.get("oracle"))) as ex:
            scr: Screen = asimov_screen(ctx, ORACLE, stratum=task.stratum, pool=ex)
    else:
        scr = asimov_screen(ctx, ORACLE, stratum=task.stratum)
    rep.timing["asimov_s"] = time.perf_counter() - t
    rep.info["asimov"] = {h.label: round(scr.dchi2[h], 3) for h in scr.dchi2}
    rep.truth["label"] = scr.label
    rep.truth["faults"] = list(scr.faults)
    for r in scr.reasons:
        rep.reject("asimov", "oracle", r)
    log(f"[{task.task_id}] Asimov: label {scr.label} {scr.faults}; consistent "
        f"{[h.label for h in scr.consistent]}; {len(scr.fits)} hypotheses in {rep.timing['asimov_s']:.1f} s")
    if rep.rejections:
        rep.timing["total_s"] = time.perf_counter() - T0
        return rep
    # 2. resolving measurements (ambiguous)
    res_ok = {}
    if scr.label == "ambiguous" and check_resolving:
        t = time.perf_counter()
        for opt in task.resolving:
            res_ok[opt.name] = resolves(ctx, ORACLE, scr, opt)
        rep.timing["resolving_s"] = time.perf_counter() - t
        n_yes = sum(res_ok.values())
        if n_yes < 1 or len(res_ok) - n_yes < 2:
            rep.reject("resolving", "oracle", f"{n_yes} of {len(res_ok)} options resolve (need >= 1 and >= 2 not)")
            rep.timing["total_s"] = time.perf_counter() - T0
            return rep
    rep.truth["resolving"] = [k for k, v in res_ok.items() if v]
    oracle_choice = next((k for k, v in res_ok.items() if v), None)
    # 3. identified truths: every magnitude's exact 95 % profile on the Asimov data (W and the
    # tolerance-information rule of keys.key_statistics; a magnitude has no cannot_determine answer)
    prof = {}
    if scr.label == "identified":
        t = time.perf_counter()
        pr_t, f_t = scr.fits[scr.truth]
        prof = magnitude_profiles(ctx.model(ORACLE), pr_t, f_t, scr.truth)
        rep.timing["magnitude_profiles_s"] = time.perf_counter() - t
        rep.info["magnitude_profiles"] = {f: tuple(round(float(x), 5) for x in v) for f, v in prof.items()}
        for f, (_, lo, hi) in prof.items():
            L, U = magnitude_range(task, f)
            W = (hi - lo) / (U - L)
            if W > DET_W:
                rep.reject("magnitude_W", "oracle",
                           f"{f}: W = {W:.3f} > {DET_W} (95 % interval [{lo:.4g}, {hi:.4g}])")
        if rep.rejections:
            rep.timing["total_s"] = time.perf_counter() - T0
            return rep
    # 4. every screened hypothesis, for every estimator; the far ones are skipped per realisation (_skip_set)
    hyps = list(scr.fits)
    ref_hyps = hyps
    state = {"asimov": {"oracle": oracle_state({h: (f, _hyp_sigma(p)) for h, (p, f) in scr.fits.items()},
                                               skip=skip)},
             "input_var": dict(ctx.input_var)}
    ref_choice = {}
    n_par = {}
    for name in estimators:
        if name in ("oracle", "naive"):
            continue
        t = time.perf_counter()
        from .diagnosis import _screen_init, fit_many

        est = ESTIMATORS[name]
        noise = ctx.noise_estimate(est, 1)
        model, obs = ctx.prepare(est, None, asimov_noise=noise)
        truth = truth_hyp(task)
        pr_t, f_t = fit_hypothesis(model, obs, truth, est.sensor_mode, float(ctx.t_int[0]), task.t_end)
        warm = named(pr_t.space, f_t.theta)
        others = [h for h in ref_hyps if h != truth]
        if nproc > 1:
            with ProcessPoolExecutor(max_workers=nproc, initializer=_screen_init,
                                     initargs=(task, name, noise)) as ex:
                got = fit_many(ctx, est, others, warm, ex)
        else:
            got = fit_many(ctx, est, others, warm)
        got[truth] = (pr_t, f_t)
        state["asimov"][name] = reference_state({h: (got[h][1], _hyp_sigma(got[h][0])) for h in ref_hyps}, noise,
                                                skip=skip)
        if name in ("R-b", "R2"):
            n_par[name] = n_par_table(ctx.model(est), ref_hyps)
        rep.timing[f"asimov_{name}_s"] = time.perf_counter() - t
        if scr.label == "ambiguous":
            ref_choice[name] = oracle_choice  # resolving analysis per reference: see validity notes
    if "naive" in estimators:
        state["naive"] = {"order": naive_order(hyps)}
    # 5. Monte Carlo
    t = time.perf_counter()
    ks = list(range(1, n_real + 1))
    results = {}
    if nproc <= 1:
        _init_worker(task, state)
        for k in ks:
            results[k] = _realisation(k)[1]
    else:
        with ProcessPoolExecutor(max_workers=nproc, initializer=_init_worker, initargs=(task, state)) as ex:
            for k, out in ex.map(_realisation, ks, chunksize=max(1, n_real // (4 * nproc))):
                results[k] = out
    rep.timing["mc_s"] = time.perf_counter() - t
    rep.info["refits"] = refit_summary(results, list(state["asimov"]))
    # 6. aggregate
    setup = F3Setup(label=scr.label, faults=tuple(scr.faults), truth_label=truth_hyp(task).label,
                    pairs_fitted=bool(scr.pairs_fitted), hyps=list(scr.fits), prof=prof,
                    resolving=list(rep.truth.get("resolving", [])), oracle_choice=oracle_choice, ref_choice=ref_choice,
                    n_par={e: {h.label: v for h, v in d.items()} for e, d in n_par.items()})
    f3_aggregate(task, rep, setup, results, list(state["asimov"]) + (["naive"] if "naive" in estimators else []))
    rep.info["bundle_bytes"] = bundle_bytes(task)
    _validity(rep, estimators, task.archetype)
    rep.timing["total_s"] = time.perf_counter() - T0
    log(f"[{task.task_id}] rates {rep.rates}; chi2_red median {rep.info['chi2_red_median']:.3f}; "
        f"accepted {rep.accepted}; {rep.timing['total_s']:.1f} s")
    return rep


# No per-realisation pruning (review of 2026-09-26, finding 1). The first sequential implementation fitted only
# none, the truth and the hypotheses within Asimov Delta chi2 200 of it on every realisation, on the argument that a
# hypothesis further away needs a noise excursion of more than 6 standard deviations to come within 10 of the best.
# The realisations' Delta chi2 fell to 0.16 of the Asimov value (F3/G-epa 14; see _skip_set), so that margin was
# about 2 sigma, and on the development slots the pruning saved nothing the skip rule does not. Every estimator now
# fits every screened hypothesis, and the skip rule decides per realisation.


def _state(fits: dict, scaled: bool, skip: bool = True) -> dict:
    """Monte Carlo state of one estimator from its Asimov fits {Hyp: (FitResult, sigma)}: the start and Jacobian of
    each refit, the skip candidates {label: D} (``_skip_set``; ``skip=False``: none), their Asimov residuals and the
    best fit's (``retained_information``)."""
    out = {h.label: (h, f.theta, f.J, sig) for h, (f, sig) in fits.items()}
    chis = {h.label: f.chi2 for h, (f, _) in fits.items()}
    dofs = {h.label: f.dof for h, (f, _) in fits.items()}
    cand = _skip_set(chis, dofs, scaled) if skip else {}
    res = {h.label: np.asarray(f.r, float) for h, (f, _) in fits.items() if h.label in cand and f.r is not None}
    best = min(fits, key=lambda h: fits[h][0].chi2)
    r0 = np.asarray(fits[best][0].r, float) if cand and fits[best][0].r is not None else None
    return {"fits": out, "skip": cand, "skip_r": res, "skip_r0": r0}


def oracle_state(fits: dict, skip: bool = True) -> dict:
    """The oracle's Monte Carlo state (``_state``: unscaled Delta chi2)."""
    return _state(fits, False, skip)


def reference_state(fits: dict, noise, skip: bool = True) -> dict:
    """A reference estimator's Monte Carlo state (``_state``, Delta chi2 divided by the reduced chi-square it will
    see on a realisation) and its noise estimate."""
    st = _state(fits, True, skip)
    st["noise"] = noise
    return st


def naive_order(hyps) -> list:
    """The naive estimator's hypotheses: none, then the single faults of ``hyps`` in vocabulary order."""
    from opsim.faults import VOCABULARY

    return [NONE] + sorted([h for h in hyps if h.level == 1], key=lambda h: list(VOCABULARY).index(h.faults[0][0]))


@dataclass
class F3Setup:
    """What the aggregation of an F3 validation needs from its Asimov stages."""

    label: str
    faults: tuple
    truth_label: str
    pairs_fitted: bool
    hyps: list  # every hypothesis a result may name (the screened ones)
    prof: dict  # exact magnitude profiles of an identified truth {fault: (value, lo, hi)}
    resolving: list
    oracle_choice: str | None
    ref_choice: dict
    n_par: dict  # estimator (R-b, R2) -> {hypothesis label: AIC parameter count}


def f3_aggregate(task, rep: Report, setup: F3Setup, results: dict, names, tol_ok=True) -> dict:
    """Verdicts, tolerances and pass flags of an F3 validation from the realisations evaluated so far.
    ``results``: {k: {estimator: result}}; an estimator may have evaluated fewer realisations than the oracle
    (its rate was decided, or R2 started late). ``tol_ok``: enough oracle realisations for the magnitudes' SD
    (PREREGISTRATION 6.5: at least 50); without it an identified truth's pass flags are not computed.

    Fills ``rep`` (truth magnitudes, rates, per-realisation passes, info) and returns the sequential rates'
    event flags {'oracle', 'label', each reference, 'naive' (failures)}: a list over that estimator's
    realisations in index order, or None when not evaluable."""
    byl = _hyp_by_label(setup.hyps)
    truth_mags = _truth_magnitudes(task)
    verdicts = {}
    ks_of = {}
    for name in names:
        if name == "naive":
            continue
        ks = sorted(k for k, out in results.items() if name in out)
        ks_of[name] = ks
        npar = None
        if name in ("R-b", "R2"):
            npar = {byl[lab]: v for lab, v in setup.n_par.get(name, {}).items() if lab in byl}
        vs = {}
        for k in ks:
            r = results[k][name]
            chi2 = {byl[lab]: v["chi2"] for lab, v in r.items()}
            c_hat = 1.0
            if name != "oracle":
                best = min(r.values(), key=lambda v: v["chi2"])
                c_hat = max(1.0, best["chi2"] / max(best["dof"], 1))
            V = verdict(chi2, name, n_par=npar, c_hat=c_hat, allow_pairs=setup.pairs_fitted)
            lab, fnames = label_of(V)
            mags = {}
            if lab in ("identified", "target_ambiguous") and len(V) >= 1:
                bestV = min(V, key=lambda h: chi2[h])
                mags = r[bestV.label]["mags"]
            vs[k] = (lab, fnames, mags, [h.label for h in V])
        verdicts[name] = vs
    if "R2" in verdicts and verdicts["R2"]:
        # R2's consistent set is task level: the hypotheses within 2 AIC of the best in at least 50 % of the
        # realisations (PREREGISTRATION 6.5); its answer is that set on every realisation, with each
        # realisation's own magnitudes
        from collections import Counter

        from .spec import R2_SHARE

        cnt = Counter(lab for v in verdicts["R2"].values() for lab in v[3])
        n_r = max(len(verdicts["R2"]), 1)
        cons = [byl[lab] for lab, c in cnt.items() if c / n_r >= R2_SHARE]
        lab2, names2 = label_of(cons)
        rep.info["R2_consistent"] = [h.label for h in cons]
        vs2 = {}
        for k in verdicts["R2"]:
            mags = {}
            if lab2 in ("identified", "target_ambiguous") and cons:
                r = results[k]["R2"]
                bestV = min(cons, key=lambda h: r[h.label]["chi2"])
                mags = r[bestV.label]["mags"]
            vs2[k] = (lab2, names2, mags, [h.label for h in cons])
        verdicts["R2"] = vs2
    # tolerances from the oracle's magnitude estimates (identified truths): tol = max(3 SD, floor), with W,
    # the range rule and the tolerance-information rule (keys.key_statistics, kind 'estimate')
    tol = {}
    identified = setup.label == "identified"
    graded = tol_ok or not identified
    if identified and tol_ok:
        stats = {}
        for f in setup.faults:
            vals = [v[2].get(f) for v in verdicts["oracle"].values()
                    if v[0] == "identified" and v[2].get(f) is not None]
            v0, lo, hi = setup.prof[f]
            st = key_statistics(f, truth_mags.get(f, 0.0), vals if len(vals) > 1 else [v0, v0], [hi - lo],
                                floor_extra=_floor_extra(task, f), kind="estimate", rng=magnitude_range(task, f),
                                floor_key=f)
            stats[f] = st
            tol[f] = st["tol"]
            if st["reject"]:
                rep.reject("magnitude_key", "oracle", f"{f}: {st['reject']}")
        rep.info["magnitude_stats"] = {f: {k: v for k, v in st.items() if k != "reject"} for f, st in stats.items()}
        rep.truth["magnitudes"] = {f: {"value": truth_mags.get(f), "tol": tol[f]} for f in setup.faults}
    truth_d = dict(label=setup.label, faults=list(setup.faults), magnitudes=rep.truth.get("magnitudes", {}),
                   resolving=list(setup.resolving))
    passes = {}
    if graded:
        for name, vs in verdicts.items():
            choice = setup.oracle_choice if name == "oracle" else setup.ref_choice.get(name)
            passes[name] = {k: grade_diagnosis(_answer(lab, fn, mags, choice), truth_d)[0]
                            for k, (lab, fn, mags, _) in vs.items()}
        if "naive" in names:
            nv = {}
            for k in sorted(results):
                r = results[k].get("naive")
                if r is None:
                    continue
                if not r["names"]:
                    ans = {"verdict": "no_fault", "faults": []}
                else:
                    ans = {"verdict": "identified", "faults": list(r["names"]),
                           "magnitudes": {n: {"value": r["mags"].get(n)} for n in r["names"]}}
                nv[k] = grade_diagnosis(ans, truth_d)[0]
            passes["naive"] = nv
    # truth hypothesis' reduced chi-square (oracle)
    ko = ks_of.get("oracle", [])
    tl = setup.truth_label
    red = [results[k]["oracle"][tl]["chi2"] / max(results[k]["oracle"][tl]["dof"], 1) for k in ko]
    rep.info["chi2_red_median"] = float(np.median(red)) if red else None
    lab_flags = [verdicts["oracle"][k][0] == setup.label for k in ko]
    rep.info["label_reproduced"] = float(np.mean(lab_flags)) if lab_flags else None
    for name, p in passes.items():
        rep.rates[name] = float(np.mean(list(p.values()))) if p else None
    rep.realisations = {k: {name: passes[name][k] for name in passes if k in passes[name]} for k in sorted(results)}
    rep.info["verdicts"] = {name: {k: v[3] for k, v in vs.items()} for name, vs in verdicts.items()}
    rep.info["chi2"] = {name: {k: {lab: (round(float(v["chi2"]), 2), int(v["dof"])) for lab, v in
                                   results[k][name].items()} for k in ks_of[name]} for name in verdicts}
    flags = {"label": lab_flags}
    for name in verdicts:
        flags[name] = [passes[name][k] for k in sorted(passes[name])] if graded else None
    if "naive" in names:
        flags["naive"] = [not v for _, v in sorted(passes["naive"].items())] if graded else None
    return flags


APPLICABLE_REFERENCES = {"station": ("R-a", "R-b", "R2"), "filtration": ("R-a", "R-b"), "train": ("R-a", "R-b")}


def _validity(rep: Report, estimators, archetype: str = "station", decisions=None):
    """The task-validity rules of PREREGISTRATION 6.2 and 6.5, each rejection logged as (rule, estimator,
    detail). The reference rule names its applicable references explicitly (review finding 13): at least
    two of R-a, R-b and R2 on a station, R-a and R-b on filtration and train plants; an applicable reference
    that was not run counts as missing, so a run without references is never accepted. The bundle rule
    (at most 5 MB) uses ``rep.info['bundle_bytes']``; a report without it is rejected as unchecked.

    ``decisions``: the sequential validation's rule decisions (``sequential.Plan.rules``; PREREGISTRATION 6.5,
    "Sequential realisations"), which then replace the fixed-sample point-estimate rules for every rate; the
    details come from ``rep.info['sequential']``. A rule still undecided at the stop is logged as such."""
    lo, hi = CHI2_RED_BAND
    med = rep.info.get("chi2_red_median")
    if med is not None and not (lo <= med <= hi):
        rep.reject("chi2_red", "oracle", f"median reduced chi2 {med:.3f} outside [{lo}, {hi}]")
    applicable = APPLICABLE_REFERENCES[archetype]
    if decisions is not None:
        _sequential_validity(rep, decisions, applicable)
    else:
        if rep.rates.get("oracle", 0.0) < ORACLE_PASS:
            rep.reject("oracle_pass", "oracle", f"{rep.rates.get('oracle', 0.0):.3f} < {ORACLE_PASS}")
        run = [n for n in applicable if n in rep.rates]
        if len(run) < 2:
            rep.reject("reference_missing", ",".join(n for n in applicable if n not in run),
                       f"applicable references {applicable}, run {tuple(run)}: at least two must be run")
        good = [n for n in run if rep.rates[n] >= REFERENCE_PASS]
        if len(good) < 2:
            rep.reject("reference_pass", ",".join(n for n in run if n not in good),
                       "; ".join(f"{n} {rep.rates[n]:.3f}" for n in run))
        if "naive" not in rep.rates:
            rep.reject("naive_missing", "naive", "the naive estimator was not run")
        elif 1.0 - rep.rates["naive"] < NAIVE_FAIL:
            rep.reject("naive_fail", "naive", f"naive fails {1.0 - rep.rates['naive']:.3f} < {NAIVE_FAIL}")
    nb = rep.info.get("bundle_bytes")
    if nb is None:
        rep.reject("bundle_size", "generator", "bundle size not checked")
    elif nb > BUNDLE_MAX_BYTES:
        rep.reject("bundle_size", "generator", f"{nb} bytes > {BUNDLE_MAX_BYTES}")
    rep.accepted = not rep.rejections


SEQ_RULES = {  # sequential rate -> (rejection rule, estimator, what the rate counts)
    "oracle": ("oracle_pass", "oracle", "oracle passes"),
    "label": ("label_reproduced", "oracle", "oracle reproduces the truth label"),
    "deterioration": ("boolean_decision", "oracle", "deterioration decided right"),
    "fouling": ("decision", "oracle", "fouling_real decided right"),
    "first_to_trigger": ("decision", "oracle", "first_to_trigger decided right"),
    "naive": ("naive_fail", "naive", "naive fails"),
}


def _seq_detail(r: dict) -> str:
    if not r or not r.get("n"):
        return "not evaluated"
    return (f"{r['x']}/{r['n']} = {r['x'] / r['n']:.3f}, 95 % CI [{r['ci'][0]:.3f}, {r['ci'][1]:.3f}] against "
            f"{r['threshold']}")


def _sequential_validity(rep: Report, decisions: dict, applicable):
    """Rejections from the sequential rule decisions (``_validity`` with ``decisions``). A draw stopped early by a
    rule decided failed logs that rule (the others were not decided and are not rejections); a rule still
    undecided when nothing failed (never at a regular stop) is logged as undecided, so the draw is not accepted."""
    from .sequential import FAIL, PASS

    rates = rep.info.get("sequential", {}).get("rates", {})
    failed, undecided = [], []
    for name, (rule, est, what) in SEQ_RULES.items():
        if name not in rates:
            continue
        dec = rates[name].get("decision")
        if dec == FAIL:
            failed.append((rule, est, f"{what} {_seq_detail(rates[name])}"))
        elif dec != PASS:
            undecided.append((rule, est, f"undecided at the stop: {what} {_seq_detail(rates[name])}"))
    dec = decisions.get("reference_pass")
    if dec != PASS:
        bad = [n for n in applicable if rates.get(n, {}).get("decision") == FAIL]
        detail = "; ".join(f"{n} {_seq_detail(rates.get(n, {})) if rates.get(n, {}).get('n') else 'not run'}"
                           for n in applicable)
        if dec == FAIL:
            failed.append(("reference_pass", ",".join(bad), detail))
        else:
            undecided.append(("reference_pass", ",".join(applicable), f"undecided at the stop: {detail}"))
    for r in failed or undecided:
        rep.reject(*r)
