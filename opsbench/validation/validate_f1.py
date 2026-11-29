"""F1 validation: pump wear calibration keys (PREREGISTRATION 4, 6.4; sealed appendix A6).

Every estimator fits the wear trajectory (deficit linear in time from d0 to d1) with its own forms and
nuisance; on each realisation it reports the four keys: point estimates from its converged refit
(``validate._chord``), 95 % and 90 % profile-likelihood intervals (see ``validate_f1``), the
cannot_determine rule, and the deterioration decision. The oracle's spread gives SD, W, determinability and
the tolerances (``keys.key_statistics``); every estimator is then graded, and the report gives the coverage
of the truth by the oracle's intervals.
"""

from __future__ import annotations

import os
import time
from concurrent.futures import ProcessPoolExecutor

import numpy as np

from .diagnosis import fit_hypothesis, named
from .engine import NONE, Problem, profile_exact, profile_linear
from .grade import grade_boolean, grade_number
from .keys import F1Keys, boolean_margin, interval_answer, key_statistics
from .pipeline import ESTIMATORS, TaskContext
from .spec import BOOLEAN_THRESHOLDS, N_REALISATIONS, PROFILE_90, PROFILE_95, RANGES
from .validate import Report, _chord, _hyp_sigma, _validity, bundle_bytes, refit_summary

NUMERIC = ("head_deficit_bep_pp", "wire_to_water_efficiency_pct", "extra_energy_mwh_per_yr")
KEY_RANGES = {k: RANGES[k] for k in NUMERIC}
KEY_RANGES["rise"] = (-30.0, 30.0)


def _must(task):
    ctx_log = None
    from .realise import operating_log

    ctx_log = operating_log(task)
    i = [u.name for u in task.plant.units].index(task.f1["target"])
    run = np.flatnonzero(ctx_log.on[i])
    must = np.zeros(ctx_log.t.size, bool)
    per_day = int(round(86400.0 / ctx_log.avg))
    must[run[-per_day:]] = True
    must[run[:per_day]] = True  # the first day too: the start of the wear trajectory
    return must


def _gradient(keys, theta, samples, h_rel=1e-5):
    P = theta.size
    sp = keys.model.param_space(NONE)
    h = h_rel * np.maximum(sp.scale, 1e-12)
    up = theta + h <= sp.hi
    h = np.where(up, h, -h)
    Th = np.repeat(theta[None, :], P + 1, axis=0)
    Th[1 + np.arange(P), np.arange(P)] += h
    vals = keys.values(Th, NONE, samples)
    g0 = {k: float(v[0]) for k, v in vals.items()}
    grad = {k: (v[1:] - v[0]) / h for k, v in vals.items()}
    return g0, grad


_W = {}


def _init(task, state):
    _W.clear()
    ctx = TaskContext(task, must=_must(task))
    _W.update(ctx=ctx, state=state, keys={})
    for name, st in state.items():
        est = ESTIMATORS[name]
        model = ctx.model(est)
        model.f1 = {"target": task.f1["target"]}
        if st.get("input_var") is not None:
            ctx.input_var[name] = st["input_var"]
        ctx.prepare(est, None, asimov_noise=st.get("noise"))
        _W["keys"][name] = F1Keys(ctx, model, task.f1["target"])


PROFILE_EVALS = 8  # constrained fits per side of a realisation's profile (warm-started from the Asimov endpoints)


def realisation_interval(pr, f, g, g0, key, st, key_range=None):
    """The oracle's 95 % profile-likelihood interval on one realisation (PREREGISTRATION 6.4; review finding 6):
    the exact profile of the realisation's own chi2 about its converged estimate, each side started at the
    Asimov endpoint moved by the realisation's shift (the first trial value and the first constrained fit's
    parameters), then the secant of ``engine.profile_exact``."""
    dlo, dhi = st["offsets"][key]
    shift = f.theta - st["theta"]
    xs = [None if x is None else np.clip(np.asarray(x) + shift, pr.space.lo, pr.space.hi)
          for x in st.get("endpoints", {}).get(key, (None, None))]
    return profile_exact(pr, f, g, g0, key_range or KEY_RANGES[key], PROFILE_95, guess=(g0 + dlo, g0 + dhi),
                         x_starts=xs, max_evals=PROFILE_EVALS)


def _realisation(k):
    return k, f1_realisation(_W["ctx"], _W["state"], _W["keys"], k)


def f1_realisation(ctx, state, keys_by_est, k, ests=None):
    """Realisation k for every estimator of ``state`` (``ests``: only these, and 'naive'): the converged refit,
    the keys with their 95 % and 90 % intervals, and the naive estimator's answers."""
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
        samples = ctx.samples(est, k, data, mask)
        pr = Problem(model, NONE, obs, est.sensor_mode, float(ctx.t_int[0]), task.t_end)
        f = _chord(pr, st["theta"], st["J"], st["sigma"])
        keys = keys_by_est[name]
        vals = keys.values(f.theta[None, :], NONE, samples)
        res = dict(chi2=f.chi2, dof=f.dof, refit=f.info.get("refit"))
        s90 = np.sqrt(PROFILE_90 / PROFILE_95)
        for key, v in vals.items():
            g = float(v[0])
            L, U = KEY_RANGES[key]
            if name == "oracle" and key in NUMERIC:
                # the oracle's own per-realisation profile (6.4); the 90 % interval scales it by
                # sqrt(2.706 / 3.841), exact for a quadratic profile
                def gfun(Th, key=key, keys=keys, samples=samples):
                    return keys.values(Th, NONE, samples, which=key)[key]

                lo, hi = realisation_interval(pr, f, gfun, g, key, st)
                dlo, dhi = lo - g, hi - g
            else:
                # references (and the linear rise): their Asimov profile re-centred on their converged estimate;
                # a reference's cannot_determine rule depends on the interval's width only
                dlo, dhi = st["offsets"][key]
            res[key] = (g, max(g + dlo, L), min(g + dhi, U), max(g + s90 * dlo, L), min(g + s90 * dhi, U))
        out[name] = res
        secs[name] = time.perf_counter() - tick
    if ests is None or "naive" in ests:
        tick = time.perf_counter()
        out["naive"] = _naive_f1(ctx, k, data, mask)
        secs["naive"] = time.perf_counter() - tick
    out["_seconds"] = secs
    return out


def _naive_f1(ctx, k, data, mask):
    """Datasheet values at face value, no cleaning: pump head from the header pressure and the sump level,
    compared with the catalogue curve at the nameplate full-load speed; efficiency from the measured power
    (or the catalogue BEP efficiency times the motor's full-load efficiency); extra energy as the annual
    energy times the head deficit; deterioration from the first and last days."""
    from .doc import document_station
    from .models.refstation import RefPumpCurve

    task = ctx.task
    est = ESTIMATORS["naive"]
    smp = ctx.samples(est, k, data, mask)
    doc = document_station(task)
    tgt = task.f1["target"]
    ud = next(u for u in doc["units"] if u["name"] == tgt)
    curve = RefPumpCurve(ud["catalogue"], "pchip")
    r = ud["motor"]["n_fl"] / curve.n
    specs = {s.signal: s for s in task.sensors}
    q_tag = specs.get("Q1") or specs.get(f"{tgt}.q")
    p_tag = specs.get("H_hdr") or specs.get(f"{tgt}.H_dis")
    lvl = specs.get("H_src")
    pw = specs.get(f"{tgt}.P_el")
    log = ctx.log
    i = [u["name"] for u in doc["units"]].index(tgt)
    run = np.flatnonzero(log.on[i])
    per_day = int(round(86400.0 / log.avg))
    q = smp.dense(q_tag.tag) / 3600.0
    ph = smp.dense(p_tag.tag) * 1e5 / (998.2 * 9.81) + p_tag.z_mount
    zs = smp.dense(lvl.tag) + lvl.z_mount if lvl is not None else np.full(q.size, doc["stated"]["H_src"])
    H = ph - zs
    Hc = r * r * curve.head(q / r)[0]
    dfc = 100.0 * (Hc - H) / curve.h_bep

    def day_mean(x, idx):
        v = x[idx]
        v = v[np.isfinite(v)]
        return float(np.mean(v)) if v.size else np.nan

    last, first = run[-per_day:], run[:per_day]
    deficit = day_mean(dfc, last)
    if pw is not None:
        pel = smp.dense(pw.tag) * 1e3
        eta = 100.0 * day_mean(998.2 * 9.81 * q * H, last) / day_mean(pel, last)
        e_year = day_mean(pel, run) * np.mean(log.on[i]) * 8760.0 / 1e6
    else:
        eta = float(np.nanmax(ud["catalogue"]["eta"])) * ud["motor"]["eff"][-1]
        e_year = float(np.max(curve.power(np.array([curve.q_bep]))[0])) * np.mean(log.on[i]) * 8760.0 / 1e6
    extra = e_year * max(deficit, 0.0) / 100.0
    return dict(head_deficit_bep_pp=deficit, wire_to_water_efficiency_pct=eta, extra_energy_mwh_per_yr=extra,
                deterioration_real=bool(day_mean(dfc, last) - day_mean(dfc, first) >= 2.0))


def _asimov_stage(args):
    """One estimator's Asimov fit, key values and exact 95 % profile offsets (run in a worker)."""
    task, name, noise = args
    ctx = TaskContext(task, must=_must(task))
    est = ESTIMATORS[name]
    model = ctx.model(est)
    model.f1 = {"target": task.f1["target"]}
    t = time.perf_counter()
    first = ctx.setup_input_noise(est, NONE)  # the oracle's input-noise term (errors in variables)
    model, obs = ctx.prepare(est, None, asimov_noise=noise)
    pr, fit = fit_hypothesis(model, obs, NONE, est.sensor_mode, float(ctx.t_int[0]), task.t_end,
                             warm=None if first is None else named(model.param_space(NONE), first.theta))
    keys = F1Keys(ctx, model, task.f1["target"])
    g0, grad = _gradient(keys, fit.theta, ctx.asimov_samples)
    # the reduced chi-square a reference will see on a realisation (form misfit plus noise), checklist item 6
    c_hat = 1.0 if name == "oracle" else max(1.0, (fit.chi2 + fit.dof) / fit.dof)
    offsets, endpoints = {}, {}
    for key in NUMERIC:
        lin = profile_linear(fit, pr.space, grad[key], g0[key], KEY_RANGES[key], PROFILE_95, c_hat)
        (lo, hi), ths = profile_exact(pr, fit, lambda Th, key=key: keys.values(Th, NONE, ctx.asimov_samples,
                                                                                which=key)[key],
                                      g0[key], KEY_RANGES[key], PROFILE_95, guess=lin, scale_chi2=c_hat,
                                      return_thetas=True)
        offsets[key] = (lo - g0[key], hi - g0[key])
        endpoints[key] = ths
    offsets["rise"] = profile_linear(fit, pr.space, grad["rise"], g0["rise"], KEY_RANGES["rise"], PROFILE_95, c_hat)
    offsets["rise"] = (offsets["rise"][0] - g0["rise"], offsets["rise"][1] - g0["rise"])
    return name, dict(theta=fit.theta, J=fit.J, sigma=_hyp_sigma(pr), noise=noise, asimov_chi2=fit.chi2,
                      asimov_keys=g0, offsets=offsets, endpoints=endpoints, c_hat=c_hat,
                      fitted=named(pr.space, fit.theta), input_var=ctx.input_var.get(name),
                      seconds=time.perf_counter() - t)


def validate_f1(task, n_real=N_REALISATIONS, estimators=("oracle", "R-a", "R-b", "R2", "naive"), processes=None,
                log=print) -> Report:
    """The oracle's per-realisation interval is its own exact profile on that realisation (PREREGISTRATION 6.4;
    ``realisation_interval``, warm-started from the Asimov endpoints). The references' interval is their exact
    Asimov profile re-centred on their converged estimate: their only use of it is the cannot_determine rule,
    which depends on its width (re-centring used to be the oracle's interval too, and under-covered; A6.9
    finding 6). The 90 % interval is the 95 % one scaled by sqrt(2.706 / 3.841), exact for a quadratic
    profile."""
    rep = Report(task_id=task.task_id, family="F1", stratum=None)
    T0 = time.perf_counter()
    ctx = TaskContext(task, must=_must(task))
    rep.info["bins"] = ctx.bins.usage()
    nproc = processes if processes is not None else max(1, (os.cpu_count() or 2) - 1)
    jobs = []
    for name in estimators:
        if name == "naive":
            continue
        noise = None if name == "oracle" else ctx.noise_estimate(ESTIMATORS[name], 1)
        jobs.append((task, name, noise))
    t = time.perf_counter()
    if nproc > 1:
        with ProcessPoolExecutor(max_workers=min(nproc, len(jobs))) as ex:
            state = dict(ex.map(_asimov_stage, jobs))
    else:
        state = dict(_asimov_stage(j) for j in jobs)
    rep.timing["asimov_s"] = time.perf_counter() - t
    for name, st in state.items():
        log(f"[{task.task_id}] {name} Asimov chi2 {st['asimov_chi2']:.3f} ({st['seconds']:.0f} s); keys " +
            ", ".join(f"{k} {v:.3f} [{st['asimov_keys'][k] + st['offsets'][k][0]:.3f}, "
                      f"{st['asimov_keys'][k] + st['offsets'][k][1]:.3f}]" for k, v in st["asimov_keys"].items()
                      if k in st["offsets"]))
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
    f1_aggregate(task, rep, list(state), results)
    rep.info["refits"] = refit_summary(results, list(state))
    rep.info["bundle_bytes"] = bundle_bytes(task)
    _validity(rep, estimators, task.archetype)
    rep.timing["total_s"] = time.perf_counter() - T0
    log(f"[{task.task_id}] F1 rates {rep.rates}; per key {rep.info['per_key']}; "
        f"chi2_red {rep.info['chi2_red_median']:.3f}; "
        f"accepted {rep.accepted}; {rep.timing['total_s']:.1f} s")
    return rep


def f1_aggregate(task, rep: Report, names, results: dict, tol_ok=True, fixed_rules=True) -> dict:
    """Key statistics, tolerances, grades and the deterioration decision of an F1 validation from the
    realisations evaluated so far (``results``: {k: {estimator: result}}; an estimator may have evaluated fewer
    realisations than the oracle). ``tol_ok``: at least 50 oracle realisations, so that SD and W are defined
    (PREREGISTRATION 6.5); without it only the deterioration decision is evaluated. ``fixed_rules``: also log the
    fixed-sample decision rule (a decision rate below 0.95), which the sequential validation decides itself.

    Returns the sequential rates' event flags: 'oracle', each reference, 'naive' (failures) and 'deterioration'
    (the oracle decided the boolean right), each a list over that estimator's realisations in index order, or
    None when not evaluable."""
    truth = task.truth
    thr = BOOLEAN_THRESHOLDS["deterioration_real"]
    ks_of = {n: sorted(k for k in results if n in results[k]) for n in list(names) + ["naive"]}
    ko = ks_of["oracle"]
    flags = {"deterioration": [bool(results[k]["oracle"]["rise"][0] >= thr) == bool(truth["deterioration_real"])
                               for k in ko]}
    red = [results[k]["oracle"]["chi2"] / max(results[k]["oracle"]["dof"], 1) for k in ko]
    rep.info["chi2_red_median"] = float(np.median(red)) if red else None
    if not tol_ok:
        flags.update({n: None for n in names})
        flags["naive"] = None
        return flags
    orc = [results[k]["oracle"] for k in ko]
    # oracle statistics -> determinability and tolerances
    stats = {}
    coverage = {}
    for key in NUMERIC:
        est_vals = [r[key][0] for r in orc]
        widths = [r[key][2] - r[key][1] for r in orc]
        st = key_statistics(key, truth[key], est_vals, widths, kind=task.keys[key].kind)
        stats[key] = st
        if st["reject"]:
            rep.reject("key", "oracle", f"{key}: {st['reject']}")
        tv = truth[key]
        coverage[key] = dict(cov95=float(np.mean([r[key][1] <= tv <= r[key][2] for r in orc])),
                             cov90=float(np.mean([r[key][3] <= tv <= r[key][4] for r in orc])))
    rep.info["coverage"] = coverage
    rise_vals = [r["rise"][0] for r in orc]
    tol_rise = max(3.0 * float(np.std(rise_vals, ddof=1)), 1.0)
    if not boolean_margin("deterioration_real", truth["rise"], tol_rise):
        rep.reject("boolean_margin", "oracle", f"deterioration: |rise - 2| < tol {tol_rise:.2f}")
    tkeys = {}
    for key in NUMERIC:
        st = stats[key]
        tkeys[key] = dict(value=truth[key], tol=st["tol"], determinable=bool(st["determinable"]), range=st["range"])
    rep.truth = dict(keys=tkeys, deterioration_real=truth["deterioration_real"], stats=stats, tol_rise=tol_rise)
    passes = {}
    per_key = {}
    for name in list(names) + ["naive"]:
        ok_all = {}
        pk = {key: [] for key in NUMERIC + ("deterioration_real",)}
        for k in ks_of[name]:
            r = results[k]
            ok = True
            for key in NUMERIC:
                if name == "naive":
                    ans = r["naive"][key]
                else:
                    g, lo95, hi95, lo90, hi90 = r[name][key]
                    ans = interval_answer("oracle" if name == "oracle" else "reference", g, lo95, hi95, lo90, hi90,
                                          KEY_RANGES[key])
                    if task.keys[key].kind == "estimate" and ans == "cannot_determine":
                        ans = {"value": g, "lo90": lo90, "hi90": hi90}
                p = grade_number(ans, tkeys[key])
                pk[key].append(p)
                ok &= p
            dec = r["naive"]["deterioration_real"] if name == "naive" else bool(r[name]["rise"][0] >= thr)
            p = grade_boolean(dec, dict(value=truth["deterioration_real"]))
            pk["deterioration_real"].append(p)
            ok &= p
            ok_all[k] = ok
        passes[name] = ok_all
        per_key[name] = {key: float(np.mean(v)) if v else None for key, v in pk.items()}
        rep.rates[name] = float(np.mean(list(ok_all.values()))) if ok_all else None
        flags[name] = [ok_all[k] for k in ks_of[name]]
    flags["naive"] = [not v for v in flags["naive"]]
    if fixed_rules and per_key["oracle"]["deterioration_real"] < 0.95:
        share = per_key["oracle"]["deterioration_real"]
        rep.reject("boolean_decision", "oracle", f"deterioration decided right in {share:.2f}")
    rep.info["per_key"] = per_key
    rep.realisations = {k: {name: passes[name][k] for name in passes if k in passes[name]} for k in sorted(results)}
    return flags
