"""Per-fit timings of the estimators on one development draw (compute budget of the validation runs).

    uv run python -m generators profile --task ops-f1-003 --est R2 --out reports/timing/before

For one (task, estimator) it measures, single-process on the draw's attempt (default 0):

* ``eval1_ms`` and ``evalJ_ms``: one forward evaluation with 1 parameter row and with P + 1 rows (a Jacobian);
* ``asimov_fit_s``: the Asimov fit (F1/F2: hypothesis ``none`` with the wear or filter parameters; F3: the
  truth hypothesis and ``none``), with the number of forward evaluations;
* ``asimov_stage_s`` (F1/F2): the whole Asimov stage of ``validate_f1``/``validate_f2`` (fit, gradient, exact 95 %
  profiles of the keys), which the Monte Carlo refits start from;
* ``refit_s``: realisation 1's refit (chord, fresh-Jacobian Levenberg-Marquardt, the cold multi-start) and, for
  the oracle in F1/F2, ``profile_s``, its own per-realisation profile of the numeric keys;
* ``naive_s``: the naive estimator on realisation 1.

The numbers go to ``<out>/<task>_<est>.json``; ``--cprofile N`` adds the N most expensive functions.
"""

from __future__ import annotations

import cProfile
import io
import json
import os
import pstats
import time

import numpy as np


class _Counter:
    """Counts a model's forward evaluations (``predict`` and ``simulate`` calls, and parameter rows)."""

    def __init__(self, model):
        self.calls = 0
        self.rows = 0
        for name in ("predict", "simulate"):
            f = getattr(model, name)

            def wrap(Theta, *a, _f=f, _n=name, **k):
                if _n == "predict":
                    self.calls += 1
                    self.rows += int(np.atleast_2d(Theta).shape[0])
                return _f(Theta, *a, **k)

            setattr(model, name, wrap)

    def take(self):
        c, r = self.calls, self.rows
        self.calls = self.rows = 0
        return c, r


def _timed(fn, *a, **k):
    t = time.perf_counter()
    out = fn(*a, **k)
    return out, time.perf_counter() - t


def _eval_times(model, hyp, space):
    P = len(space)
    th = space.x0[None, :]
    model.predict(th, hyp)  # warm
    t = time.perf_counter()
    for _ in range(3):
        model.predict(th, hyp)
    e1 = (time.perf_counter() - t) / 3
    Th = np.repeat(th, P + 1, axis=0)
    t = time.perf_counter()
    model.predict(Th, hyp)
    eJ = time.perf_counter() - t
    return round(1e3 * e1, 2), round(1e3 * eJ, 2), P


def profile_f12(task, est_name, family, k=1):
    from validation.engine import NONE, Problem
    from validation.pipeline import ESTIMATORS, TaskContext
    from validation.validate import _chord

    if family == "F1":
        from validation import validate_f1 as V
    else:
        from validation import validate_f2 as V
    out = {}
    ctx = TaskContext(task, must=V._must(task))
    est = ESTIMATORS[est_name]
    if est_name == "naive":
        from validation.realise import realisation

        (data, mask), t_r = _timed(realisation, task, k)
        out["realisation_s"] = round(t_r, 3)
        fn = V._naive_f1 if family == "F1" else V._naive_f2
        _, t = _timed(fn, ctx, k, data, mask)
        out["naive_s"] = round(t, 3)
        return out
    noise = None if est_name == "oracle" else ctx.noise_estimate(est, 1)
    # the Asimov fit alone (as the stage does it), with its evaluation count
    model = ctx.model(est)
    if family == "F1":
        model.f1 = {"target": task.f1["target"]}
    cnt = _Counter(model)
    from validation.diagnosis import fit_hypothesis, named

    t = time.perf_counter()
    first = ctx.setup_input_noise(est, NONE)
    out["input_noise_s"] = round(time.perf_counter() - t, 2)
    model, obs = ctx.prepare(est, None, asimov_noise=noise)
    sp = model.param_space(NONE)
    out["eval1_ms"], out["evalJ_ms"], out["n_par"] = _eval_times(model, NONE, sp)
    cnt.take()
    (pr, fit), t = _timed(fit_hypothesis, model, obs, NONE, est.sensor_mode, float(ctx.t_int[0]), task.t_end,
                          warm=None if first is None else named(sp, first.theta))
    out["asimov_fit_s"] = round(t, 2)
    out["asimov_fit_evals"], out["asimov_fit_rows"] = cnt.take()
    out["asimov_chi2"] = float(fit.chi2)
    # the whole Asimov stage (fit, gradient, exact profiles), as the validation runs it
    (name, st), t = _timed(V._asimov_stage, (task, est_name, noise))
    out["asimov_stage_s"] = round(t, 2)
    # realisation k: prepare, refit, keys (and the oracle's own profile)
    V._init(task, {est_name: st})
    W = V._W
    ctx2 = W["ctx"]
    from validation.realise import realisation

    (data, mask), t_r = _timed(realisation, task, k)
    out["realisation_s"] = round(t_r, 3)
    (model2, obs2), t = _timed(ctx2.prepare, est, k, data, mask)
    out["prepare_s"] = round(t, 3)
    cnt2 = _Counter(model2)
    pr2 = Problem(model2, NONE, obs2, est.sensor_mode, float(ctx2.t_int[0]), task.t_end)
    f_c, t = _timed(_chord, pr2, st["theta"], st["J"], st["sigma"], False)
    out["refit_warm_s"] = round(t, 2)
    out["refit_warm_evals"], out["refit_warm_rows"] = cnt2.take()
    f, t = _timed(_chord, pr2, st["theta"], st["J"], st["sigma"], True)
    out["refit_s"] = round(t, 2)
    out["refit_evals"], out["refit_rows"] = cnt2.take()
    out["refit_chi2"] = float(f.chi2)
    out["refit_info"] = {k2: (float(v) if isinstance(v, (int, float, np.floating)) else v)
                         for k2, v in (f.info.get("refit") or {}).items()}
    if est_name == "oracle":
        (_, res), t = _timed(V._realisation, k)
        out["realisation_total_s"] = round(t, 2)
        out["profile_s"] = round(t - out["refit_s"] - out["prepare_s"] - out["realisation_s"], 2)
    return out


def profile_f3(task, est_name, k=1):
    from validation.diagnosis import fit_hypothesis, multistart_fit, truth_hyp
    from validation.engine import NONE, Problem
    from validation.pipeline import ESTIMATORS, ORACLE, TaskContext
    from validation.realise import realisation
    from validation.validate import _chord, _hyp_sigma, _naive_answer

    out = {}
    ctx = TaskContext(task)
    th = truth_hyp(task)
    est = ESTIMATORS[est_name]
    t = time.perf_counter()
    ctx.setup_input_noise(ORACLE, th)
    out["input_noise_s"] = round(time.perf_counter() - t, 2)
    if est_name == "naive":
        from opsim.faults import VOCABULARY
        from validation.diagnosis import single_hypotheses

        model = ctx.model(est)
        hyps = [NONE] + sorted(single_hypotheses(task, model), key=lambda h: list(VOCABULARY).index(h.faults[0][0]))
        (data, mask), t_r = _timed(realisation, task, k)
        (model, obs), t = _timed(ctx.prepare, est, k, data, mask)
        (h, mags), t = _timed(_naive_answer, ctx, est, obs, model, hyps)
        out.update(naive_s=round(t, 2), naive_hyps=len(hyps), naive_answer=h.label)
        return out
    noise = None if est_name == "oracle" else ctx.noise_estimate(est, 1)
    model, obs = ctx.prepare(est, None, asimov_noise=noise)
    cnt = _Counter(model)
    t0, t_end = float(ctx.t_int[0]), task.t_end
    for label, hyp in (("truth", th), ("none", NONE)):
        sp = model.param_space(hyp)
        out[f"{label}_eval1_ms"], out[f"{label}_evalJ_ms"], out[f"{label}_n_par"] = _eval_times(model, hyp, sp)
        cnt.take()
        (pr, fit), t = _timed(fit_hypothesis, model, obs, hyp, est.sensor_mode, t0, t_end)
        out[f"{label}_asimov_fit_s"] = round(t, 2)
        out[f"{label}_asimov_fit_evals"], out[f"{label}_asimov_fit_rows"] = cnt.take()
        out[f"{label}_asimov_chi2"] = float(fit.chi2)
        # realisation k's refit from this Asimov optimum, as validate._realisation does it (warm, then cold)
        data, mask = realisation(task, k)
        m2, o2 = ctx.prepare(est, k, data, mask)
        pr2 = Problem(m2, hyp, o2, est.sensor_mode, t0, t_end)
        f, t = _timed(_chord, pr2, fit.theta, fit.J, _hyp_sigma(pr), False)
        out[f"{label}_refit_warm_s"] = round(t, 2)
        out[f"{label}_refit_warm_evals"], _ = cnt.take()
        c, t = _timed(multistart_fit, pr2, None, 6, 60, True)
        out[f"{label}_refit_cold_s"] = round(t, 2)
        out[f"{label}_refit_cold_evals"], _ = cnt.take()
        ctx.prepare(est, None, asimov_noise=noise)
    return out


def run(task_id, est_name, out_dir, attempt=0, cprofile=0, set_name="dev"):
    from .cells import PUBLIC_SEED, slot_table
    from .draws import draw_task

    slot = next(s for s in slot_table(set_name, PUBLIC_SEED) if s.task_id == task_id)
    T0 = time.perf_counter()
    task, t_draw = _timed(draw_task, slot, PUBLIC_SEED, set_name, attempt)
    prof = cProfile.Profile() if cprofile else None
    if prof:
        prof.enable()
    if task.family == "F3":
        if est_name == "R2" and task.archetype != "station":
            res = {"skipped": "R2 applies to the station only"}
        else:
            res = profile_f3(task, est_name)
    else:
        if est_name == "R2" and task.archetype != "station":
            res = {"skipped": "R2 applies to the station only"}
        else:
            res = profile_f12(task, est_name, task.family)
    if prof:
        prof.disable()
        s = io.StringIO()
        pstats.Stats(prof, stream=s).sort_stats("cumulative").print_stats(cprofile)
        res["cprofile_cumulative"] = s.getvalue().splitlines()[:cprofile + 12]
        s = io.StringIO()
        pstats.Stats(prof, stream=s).sort_stats("tottime").print_stats(cprofile)
        res["cprofile_tottime"] = s.getvalue().splitlines()[:cprofile + 12]
    res = dict(task=task_id, estimator=est_name, attempt=attempt, generator=task.generator, archetype=task.archetype,
               draw_s=round(t_draw, 2), total_s=round(time.perf_counter() - T0, 2), **res)
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, f"{task_id}_{est_name}.json")
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(res, fh, indent=1, default=float)
    return res


__all__ = ["run", "profile_f12", "profile_f3"]
