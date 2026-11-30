"""F2 validation: filter clogging calibration and forecast (PREREGISTRATION 4, 6.4; sealed appendix A6).

As F1: every estimator fits its filter model (deposit dynamics over the whole record) to the Asimov data,
where exact 95 % profile intervals of each numeric key are computed; on each realisation the estimator's
converged refit gives the estimate, the oracle computes its own exact profile (warm-started from the Asimov
endpoints; PREREGISTRATION 6.4) and the references re-centre their Asimov profile on their estimate (their
cannot_determine rule depends on the width only). ``fouling_real`` is decided from the estimated clean-bed
rise (>= 5 %), and ``first_to_trigger`` is the filter with the fewest forecast hours. The references'
forecasts are their own forms' quadratic-in-cumulative-load models run forward (PREREGISTRATION 6.5).
Naive: linear extrapolation of the raw dp over the last 6 h, the datasheet clean drop scaled to 15 C and
rated flow, no fouling.
"""

from __future__ import annotations

import os
import time
from concurrent.futures import ProcessPoolExecutor

import numpy as np

from .diagnosis import fit_hypothesis, named
from .engine import NONE, Problem, profile_exact, profile_linear
from .grade import grade_boolean, grade_choice, grade_number
from .keys import boolean_margin, key_statistics
from .keys_f2 import H_MAX, F2Keys, f2_future
from .pipeline import ESTIMATORS, TaskContext
from .spec import BOOLEAN_THRESHOLDS, N_REALISATIONS, PROFILE_90, PROFILE_95, RANGES
from .validate import Report, _chord, _hyp_sigma, _validity, bundle_bytes, refit_summary
from .validate_f1 import realisation_interval


def _ranges(names):
    r = {f"hours_to_trigger_{n}": RANGES["hours_to_trigger"] for n in names}
    r["clean_bed_dp_bar"] = RANGES["clean_bed_dp_bar"]
    r["fouling_rise"] = (-0.5, 2.0)
    return r


def _must(task):
    from .realise import operating_log

    log = operating_log(task)
    must = np.zeros(log.t.size, bool)
    must[-int(round(86400.0 / log.avg)):] = True  # the last day anchors the end state
    return must


def _gradient(keys, theta, space, h_rel=1e-5):
    P = theta.size
    h = h_rel * np.maximum(space.scale, 1e-12)
    h = np.where(theta + h <= space.hi, h, -h)
    Th = np.repeat(theta[None, :], P + 1, axis=0)
    Th[1 + np.arange(P), np.arange(P)] += h
    vals = keys.values(Th, NONE)
    return {k: float(v[0]) for k, v in vals.items()}, {k: (v[1:] - v[0]) / h for k, v in vals.items()}


def _asimov_stage(args):
    task, name, noise = args
    ctx = TaskContext(task, must=_must(task))
    est = ESTIMATORS[name]
    t = time.perf_counter()
    first = ctx.setup_input_noise(est, NONE)  # the oracle's input-noise term (errors in variables)
    model, obs = ctx.prepare(est, None, asimov_noise=noise)
    pr, fit = fit_hypothesis(model, obs, NONE, est.sensor_mode, float(ctx.t_int[0]), task.t_end,
                             warm=None if first is None else named(model.param_space(NONE), first.theta))
    keys = F2Keys(task, model)
    g0, grad = _gradient(keys, fit.theta, pr.space)
    c_hat = 1.0 if name == "oracle" else max(1.0, (fit.chi2 + fit.dof) / fit.dof)
    rng = _ranges(keys.names)
    offsets, endpoints = {}, {}
    for key in keys.KEYS:
        lin = profile_linear(fit, pr.space, grad[key], g0[key], rng[key], PROFILE_95, c_hat)
        if key == "fouling_rise":
            lo, hi = lin
        else:
            (lo, hi), ths = profile_exact(pr, fit, lambda Th, key=key: keys.values(Th, NONE, which=key)[key], g0[key],
                                          rng[key], PROFILE_95, guess=lin, scale_chi2=c_hat, max_evals=10,
                                          return_thetas=True)
            endpoints[key] = ths
        offsets[key] = (lo - g0[key], hi - g0[key])
    return name, dict(theta=fit.theta, J=fit.J, sigma=_hyp_sigma(pr), noise=noise, asimov_chi2=fit.chi2,
                      asimov_keys=g0, offsets=offsets, endpoints=endpoints, c_hat=c_hat,
                      input_var=ctx.input_var.get(name), seconds=time.perf_counter() - t)


_W = {}


def _init(task, state):
    _W.clear()
    ctx = TaskContext(task, must=_must(task))
    _W.update(ctx=ctx, state=state, keys={})
    for name, st in state.items():
        est = ESTIMATORS[name]
        if st.get("input_var") is not None:
            ctx.input_var[name] = st["input_var"]
        model, _ = ctx.prepare(est, None, asimov_noise=st.get("noise"))
        _W["keys"][name] = F2Keys(task, model)


def _realisation(k):
    return k, f2_realisation(_W["ctx"], _W["state"], _W["keys"], k)


def f2_realisation(ctx, state, keys_by_est, k, ests=None):
    """Realisation k for every estimator of ``state`` (``ests``: only these, and 'naive')."""
    from .realise import realisation

    task = ctx.task
    tick = time.perf_counter()
    data, mask = realisation(task, k)
    secs = {"data": time.perf_counter() - tick}
    out = {}
    for name, st in state.items():
        if ests is not None and name not in ests:
            continue
        tick = time.perf_counter()
        est = ESTIMATORS[name]
        model, obs = ctx.prepare(est, k, data, mask)
        pr = Problem(model, NONE, obs, est.sensor_mode, float(ctx.t_int[0]), task.t_end)
        f = _chord(pr, st["theta"], st["J"], st["sigma"])
        keys = keys_by_est[name]
        vals = keys.values(f.theta[None, :], NONE)
        rng = _ranges(keys.names)
        s90 = np.sqrt(PROFILE_90 / PROFILE_95)
        res = dict(chi2=f.chi2, dof=f.dof, refit=f.info.get("refit"))
        for key, v in vals.items():
            g = float(v[0])
            L, U = rng[key]
            if name == "oracle" and key != "fouling_rise":
                # the oracle's own per-realisation profile (6.4), warm-started from the Asimov endpoints
                def gfun(Th, key=key, keys=keys):
                    return keys.values(Th, NONE, which=key)[key]

                lo, hi = realisation_interval(pr, f, gfun, g, key, st, key_range=rng[key])
                dlo, dhi = lo - g, hi - g
            else:
                dlo, dhi = st["offsets"][key]
            res[key] = (g, max(g + dlo, L), min(g + dhi, U), max(g + s90 * dlo, L), min(g + s90 * dhi, U))
        out[name] = res
        secs[name] = time.perf_counter() - tick
    if ests is None or "naive" in ests:
        tick = time.perf_counter()
        out["naive"] = _naive_f2(ctx, k, data, mask)
        secs["naive"] = time.perf_counter() - tick
    out["_seconds"] = secs
    return out


def _naive_f2(ctx, k, data, mask):
    from .doc import document_filtration

    task = ctx.task
    smp = ctx.samples(ESTIMATORS["naive"], k, data, mask)
    doc = document_filtration(task)
    fut = f2_future(task)
    per_h = int(round(3600.0 / ctx.log.avg))
    out = {}
    for f in doc["filters"]:
        spec = next(s for s in task.sensors if s.signal == f"{f['name']}.dp")
        dp = smp.dense(spec.tag)
        idx = np.flatnonzero(np.isfinite(dp))[-6 * per_h:]
        if idx.size >= 2:
            slope = np.polyfit(idx.astype(float), dp[idx], 1)[0] * per_h  # bar per hour
            h = (fut["trigger"] - dp[idx[-1]]) / slope if slope > 0 else H_MAX
        else:
            h = H_MAX
        out[f"hours_to_trigger_{f['name']}"] = float(np.clip(h, 0.0, H_MAX))
    tf = next(f for f in doc["filters"] if f["name"] == task.f2["target"])
    out["clean_bed_dp_bar"] = tf["dp_rated"] / 1e5  # the datasheet value at face value
    out["fouling_real"] = False
    hrs = {f["name"]: out[f"hours_to_trigger_{f['name']}"] for f in doc["filters"]}
    out["first_to_trigger"] = min(hrs, key=hrs.get)
    return out


def validate_f2(task, n_real=N_REALISATIONS, estimators=("oracle", "R-a", "R-b", "naive"), processes=None,
                log=print) -> Report:
    rep = Report(task_id=task.task_id, family="F2", stratum=None)
    T0 = time.perf_counter()
    ctx = TaskContext(task, must=_must(task))
    rep.info["bins"] = ctx.bins.usage()
    nproc = processes if processes is not None else max(1, (os.cpu_count() or 2) - 1)
    jobs = [(task, n, None if n == "oracle" else ctx.noise_estimate(ESTIMATORS[n], 1)) for n in estimators
            if n != "naive"]
    t = time.perf_counter()
    if nproc > 1:
        with ProcessPoolExecutor(max_workers=min(nproc, len(jobs))) as ex:
            state = dict(ex.map(_asimov_stage, jobs))
    else:
        state = dict(_asimov_stage(j) for j in jobs)
    rep.timing["asimov_s"] = time.perf_counter() - t
    for name, st in state.items():
        log(f"[{task.task_id}] {name} Asimov chi2 {st['asimov_chi2']:.3f} ({st['seconds']:.0f} s); " +
            ", ".join(f"{k} {v:.3f}" for k, v in st["asimov_keys"].items()))
    t = time.perf_counter()
    results = {}
    ks = list(range(1, n_real + 1))
    if nproc <= 1:
        _init(task, state)
        for k in ks:
            results[k] = _realisation(k)[1]
    else:
        with ProcessPoolExecutor(max_workers=nproc, initializer=_init, initargs=(task, state)) as ex:
            for k, out in ex.map(_realisation, ks, chunksize=max(1, n_real // (4 * nproc))):
                results[k] = out
    rep.timing["mc_s"] = time.perf_counter() - t
    f2_aggregate(task, rep, list(state), results)
    rep.info["refits"] = refit_summary(results, list(state))
    rep.info["bundle_bytes"] = bundle_bytes(task)
    _validity(rep, estimators, task.archetype)
    rep.timing["total_s"] = time.perf_counter() - T0
    log(f"[{task.task_id}] F2 rates {rep.rates}; chi2_red {rep.info['chi2_red_median']:.3f}; accepted "
        f"{rep.accepted}; {rep.timing['total_s']:.1f} s")
    return rep


def f2_aggregate(task, rep: Report, names, results: dict, tol_ok=True, fixed_rules=True) -> dict:
    """Key statistics, tolerances, grades and the two decisions (``fouling_real``, ``first_to_trigger``) of an F2
    validation from the realisations evaluated so far (as ``validate_f1.f1_aggregate``). Returns the sequential
    rates' event flags: 'oracle', each reference, 'naive' (failures), 'fouling' and 'first_to_trigger' (the
    oracle decided them right)."""
    truth = task.truth
    fnames = [fl.name for fl in task.plant.filters]
    numeric = [f"hours_to_trigger_{n}" for n in fnames] + ["clean_bed_dp_bar"]
    rng = _ranges(fnames)
    thr = BOOLEAN_THRESHOLDS["fouling_real"]
    ks_of = {n: sorted(k for k in results if n in results[k]) for n in list(names) + ["naive"]}
    ko = ks_of["oracle"]

    def oracle_answers(r):
        hrs = {n: r[f"hours_to_trigger_{n}"][0] for n in fnames}
        return bool(r["fouling_rise"][0] >= thr), min(hrs, key=hrs.get)

    dec = [oracle_answers(results[k]["oracle"]) for k in ko]
    flags = {"fouling": [d[0] == bool(truth["fouling_real"]) for d in dec],
             "first_to_trigger": [d[1] == truth["first_to_trigger"] for d in dec]}
    red = [results[k]["oracle"]["chi2"] / max(results[k]["oracle"]["dof"], 1) for k in ko]
    rep.info["chi2_red_median"] = float(np.median(red)) if red else None
    if not tol_ok:
        flags.update({n: None for n in names})
        flags["naive"] = None
        return flags
    orc = [results[k]["oracle"] for k in ko]
    stats, tkeys = {}, {}
    coverage = {}
    for key in numeric:
        est_vals = [r[key][0] for r in orc]
        widths = [r[key][2] - r[key][1] for r in orc]
        # the F2 numbers are estimates (no cannot_determine answer): W > 0.2 rejects them (review finding 10)
        st = key_statistics(key, truth[key], est_vals, widths, kind="estimate")
        stats[key] = st
        if st["reject"]:
            rep.reject("key", "oracle", f"{key}: {st['reject']}")
        tkeys[key] = dict(value=truth[key], tol=st["tol"], determinable=True, range=rng[key])
        tv = truth[key]
        coverage[key] = dict(cov95=float(np.mean([r[key][1] <= tv <= r[key][2] for r in orc])),
                             cov90=float(np.mean([r[key][3] <= tv <= r[key][4] for r in orc])))
    rep.info["coverage"] = coverage
    rise = [r["fouling_rise"][0] for r in orc]
    tol_rise = max(3.0 * float(np.std(rise, ddof=1)), 0.03)
    if not boolean_margin("fouling_real", truth["fouling_rise"], tol_rise):
        rep.reject("boolean_margin", "oracle", f"fouling: |rise - 5 %| < tol {tol_rise:.3f}")
    rep.truth = dict(keys=tkeys, fouling_real=truth["fouling_real"], first_to_trigger=truth["first_to_trigger"],
                     stats=stats, tol_rise=tol_rise)
    passes, per_key = {}, {}
    for name in list(names) + ["naive"]:
        pk = {key: [] for key in numeric + ["fouling_real", "first_to_trigger"]}
        ok_all = {}
        for k in ks_of[name]:
            r = results[k]
            ok = True
            if name == "naive":
                ans = r["naive"]
            else:
                ans = {}
                for key in numeric:
                    g, lo95, hi95, lo90, hi90 = r[name][key]
                    # F2 keys are estimates: the point and its 90 % interval (a kept key is determinable)
                    ans[key] = {"value": float(np.clip(g, *rng[key])), "lo90": lo90, "hi90": hi90}
                ans["fouling_real"] = bool(r[name]["fouling_rise"][0] >= thr)
                hrs = {n: r[name][f"hours_to_trigger_{n}"][0] for n in fnames}
                ans["first_to_trigger"] = min(hrs, key=hrs.get)
            for key in numeric:
                p = grade_number(ans[key], tkeys[key])
                pk[key].append(p)
                ok &= p
            p = grade_boolean(ans["fouling_real"], dict(value=truth["fouling_real"]))
            pk["fouling_real"].append(p)
            ok &= p
            p = grade_choice(ans["first_to_trigger"], dict(value=truth["first_to_trigger"]))
            pk["first_to_trigger"].append(p)
            ok &= p
            ok_all[k] = ok
        passes[name] = ok_all
        per_key[name] = {key: float(np.mean(v)) if v else None for key, v in pk.items()}
        rep.rates[name] = float(np.mean(list(ok_all.values()))) if ok_all else None
        flags[name] = [ok_all[k] for k in ks_of[name]]
    flags["naive"] = [not v for v in flags["naive"]]
    if fixed_rules:
        for key in ("fouling_real", "first_to_trigger"):
            if per_key["oracle"][key] < 0.95:
                rep.reject("decision", "oracle", f"{key} right in {per_key['oracle'][key]:.2f} of realisations")
    rep.info["per_key"] = per_key
    rep.realisations = {k: {name: passes[name][k] for name in passes if k in passes[name]} for k in sorted(results)}
    return flags
