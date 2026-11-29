"""The Asimov screen of a draw (PREREGISTRATION 6.3 and 6.5) and its full validation.

* F3: the oracle's Asimov screen (gray zone, label against stratum, truth consistency, target- and
  none-ambiguous sets, repeated pair names), the resolving options of an ambiguous label (at least one
  resolves and at least two do not) and the exact profile of an identified truth's magnitudes (W > 0.2 is
  rejected): every rule decidable on the noise-free data.
* F1, F2 and F3 first: the transmitter range (``validation.realise.transmitter_range``): a draw with a noise-free
  reading within 3 scan SDs of its transmitter's 4-20 mA clip at a steady evaluation sample is rejected (rule
  ``transmitter_range``, estimator ``generator``); the oracle's model does not clip.
* F1 and F2: the oracle's Asimov fit with linearised 95 % profiles of the numeric keys. The linearised profile
  is wider than the exact one along flat directions, so it rejects only what the exact profile cannot rescue: an
  ``estimate`` key with a linearised W >= 0.5, and the boolean margin (the true rise at least one floor tolerance
  from its threshold: 1 pp for the head-deficit rise, 0.03 for the clean-bed rise). The gray band, W > 0.2 on an
  ``estimate`` key and the rules that need the Monte Carlo spread (tolerances, the tolerance-information rule,
  the decision rates) are left to the full validation's exact profiles.
* F4: the Fisher labels (gray bands, a unique best sensor, the second point); the full validation adds the
  200-draw Monte Carlo, the references and the naive estimator (``validation.f4.validate_f4``).

Every rejection is logged as (rule, estimator, detail).
"""

from __future__ import annotations

import time

import numpy as np

from validation.spec import DET_W, NONDET_W


def screen_f3(task, pool=None):
    from validation.diagnosis import asimov_screen, resolves, truth_hyp
    from validation.pipeline import ORACLE, TaskContext
    from validation.realise import transmitter_range
    from validation.validate import magnitude_profiles, magnitude_range

    T0 = time.perf_counter()
    ctx = TaskContext(task)
    rng = transmitter_range(task, ctx.bins.eval_idx)
    if rng:
        return [("transmitter_range", "generator", "; ".join(rng))], dict(range=rng)
    ctx.setup_input_noise(ORACLE, truth_hyp(task))
    scr = asimov_screen(ctx, ORACLE, stratum=task.stratum, pool=pool)
    rej = [("asimov", "oracle", r) for r in scr.reasons]
    out = dict(label=scr.label, faults=list(scr.faults), consistent=[h.label for h in scr.consistent],
               dchi2={h.label: round(float(v), 3) for h, v in sorted(scr.dchi2.items(), key=lambda kv: kv[1])[:8]})
    if not rej and scr.label == "ambiguous":
        res = {o.name: bool(resolves(ctx, ORACLE, scr, o)) for o in task.resolving}
        out["resolving"] = res
        n_yes = sum(res.values())
        if n_yes < 1 or len(res) - n_yes < 2:
            rej.append(("resolving", "oracle", f"{n_yes} of {len(res)} options resolve (need >= 1 and >= 2 not)"))
    if not rej and scr.label == "identified":
        pr_t, f_t = scr.fits[scr.truth]
        prof = magnitude_profiles(ctx.model(ORACLE), pr_t, f_t, scr.truth)
        out["magnitude_profiles"] = {f: [round(float(x), 5) for x in v] for f, v in prof.items()}
        for f, (_, lo, hi) in prof.items():
            L, U = magnitude_range(task, f)
            W = (hi - lo) / (U - L)
            if W > DET_W:
                rej.append(("magnitude_W", "oracle", f"{f}: W = {W:.3f} > {DET_W}"))
    out["seconds"] = round(time.perf_counter() - T0, 1)
    return rej, out


def _w_rules(key, W, kind):
    """The screen's W rule on the linearised profile, which is wider than the exact one along flat directions
    (A6.5): only a width that the exact profile cannot bring below the bands rejects, W >= 0.5 on an ``estimate``
    key (it can only be graded as determinable). The gray band and W > 0.2 are decided by the full validation's
    exact profiles."""
    if kind == "estimate" and W >= NONDET_W:
        return f"{key}: estimate key with a linearised W = {W:.3f} >= {NONDET_W}"
    return None


def _linear_stage(task, family):
    """The oracle's Asimov fit and linearised 95 % profiles of the numeric keys (``engine.profile_linear``): the
    cheap form of the F1 and F2 screens. The exact profiles cost about 500 s per draw and on these keys never
    change a screen decision (W is a few hundredths against the 0.2 and 0.5 bands); the full validation computes
    them."""
    from validation.diagnosis import fit_hypothesis
    from validation.engine import NONE, profile_linear
    from validation.pipeline import ORACLE, TaskContext
    from validation.realise import transmitter_range
    from validation.spec import PROFILE_95

    if family == "F1":
        from validation.keys import F1Keys
        from validation.validate_f1 import KEY_RANGES, NUMERIC, _gradient, _must

        ctx = TaskContext(task, must=_must(task))
        rng = transmitter_range(task, ctx.bins.eval_idx)
        if rng:
            return dict(range=rng)
        model = ctx.model(ORACLE)
        model.f1 = {"target": task.f1["target"]}
        model, obs = ctx.prepare(ORACLE, None)
        pr, fit = fit_hypothesis(model, obs, NONE, "oracle", float(ctx.t_int[0]), task.t_end)
        keys = F1Keys(ctx, model, task.f1["target"])
        g0, grad = _gradient(keys, fit.theta, ctx.asimov_samples)
        ranges = KEY_RANGES
        names = NUMERIC
    else:
        from validation.keys_f2 import F2Keys
        from validation.validate_f2 import _gradient, _must, _ranges

        ctx = TaskContext(task, must=_must(task))
        rng = transmitter_range(task, ctx.bins.eval_idx)
        if rng:
            return dict(range=rng)
        model, obs = ctx.prepare(ORACLE, None)
        pr, fit = fit_hypothesis(model, obs, NONE, "oracle", float(ctx.t_int[0]), task.t_end)
        keys = F2Keys(task, model)
        g0, grad = _gradient(keys, fit.theta, pr.space)
        ranges = _ranges(keys.names)
        names = [k for k in keys.KEYS if k != "fouling_rise"]
    offsets = {}
    for key in names:
        lo, hi = profile_linear(fit, pr.space, grad[key], g0[key], ranges[key], PROFILE_95, 1.0)
        offsets[key] = (lo - g0[key], hi - g0[key])
    return dict(asimov_chi2=fit.chi2, asimov_keys=g0, offsets=offsets, range=[])


def screen_f1(task):
    from validation.validate_f1 import KEY_RANGES, NUMERIC

    T0 = time.perf_counter()
    st = _linear_stage(task, "F1")
    if st["range"]:
        return [("transmitter_range", "generator", "; ".join(st["range"]))], dict(range=st["range"])
    rej = []
    out = dict(asimov_chi2=float(st["asimov_chi2"]), keys={})
    for key in NUMERIC:
        lo, hi = st["offsets"][key]
        L, U = KEY_RANGES[key]
        g = st["asimov_keys"][key]
        W = (min(g + hi, U) - max(g + lo, L)) / (U - L)
        out["keys"][key] = dict(asimov=round(float(g), 4), truth=round(float(task.truth[key]), 4), W=round(float(W), 4),
                                half95=round(float(0.5 * (hi - lo)), 4))
        r = _w_rules(key, W, task.keys[key].kind)
        if r:
            rej.append(("key", "oracle", r))
    if abs(task.truth["rise"] - 2.0) < 1.0:
        rej.append(("boolean_margin", "oracle", f"deterioration: |rise - 2| = {abs(task.truth['rise'] - 2):.2f} < 1"))
    out["seconds"] = round(time.perf_counter() - T0, 1)
    return rej, out


def screen_f2(task):
    from validation.validate_f2 import _ranges

    T0 = time.perf_counter()
    st = _linear_stage(task, "F2")
    if st["range"]:
        return [("transmitter_range", "generator", "; ".join(st["range"]))], dict(range=st["range"])
    names = [fl.name for fl in task.plant.filters]
    rng = _ranges(names)
    rej = []
    out = dict(asimov_chi2=float(st["asimov_chi2"]), keys={})
    for key in [f"hours_to_trigger_{n}" for n in names] + ["clean_bed_dp_bar"]:
        lo, hi = st["offsets"][key]
        L, U = rng[key]
        g = st["asimov_keys"][key]
        W = (min(g + hi, U) - max(g + lo, L)) / (U - L)
        out["keys"][key] = dict(asimov=round(float(g), 4), truth=round(float(task.truth[key]), 4), W=round(float(W), 4))
        r = _w_rules(key, W, "estimate")
        if r:
            rej.append(("key", "oracle", r))
    if abs(task.truth["fouling_rise"] - 0.05) < 0.03:
        rej.append(("boolean_margin", "oracle", f"fouling: |rise - 0.05| = {abs(task.truth['fouling_rise'] - 0.05):.3f}"
                                                " < 0.03"))
    out["seconds"] = round(time.perf_counter() - T0, 1)
    return rej, out


def screen_f4(task):
    """F4's screen: the oracle's linearised (Fisher) labels, with the gray bands, the unique best sensor and the
    second point, and the references' and the naive estimator's answers graded against them. The full
    validation (``validation.f4.validate_f4``) adds the 200-draw Monte Carlo confirmation of every label."""
    from validation.f4 import (
        DET,
        NONDET,
        F4Problem,
        classify,
        grade_f4,
        half_widths,
        reference_answers,
        truth_theta_f4,
    )

    T0 = time.perf_counter()
    spec = task.f4["spec"]
    names = list(spec.quantities)
    rej = []
    base = F4Problem(task, "oracle", spec, task.sensors, spec.points)
    th = truth_theta_f4(base)
    hw = half_widths(base, th, names)
    det = {}
    for nm in names:
        c = classify(hw[nm][2], spec.X)
        if c is None:
            rej.append(("f4_gray", "oracle", f"{nm}: half-width {hw[nm][2]:.2f} % between 0.5X and 2X"))
        det[nm] = c
    q = spec.target
    per = {}
    for opt in spec.candidates:
        pr = F4Problem(task, "oracle", spec, tuple(task.sensors) + tuple(opt.sensors), spec.points)
        per[opt.name] = half_widths(pr, th, [q])[q][2]
    good = [k for k, v in per.items() if v <= DET * spec.X]
    bad = [k for k, v in per.items() if v >= NONDET * spec.X]
    if len(good) != 1 or len(good) + len(bad) != len(per):
        rej.append(("f4_best_sensor", "oracle", f"{q}: " + ", ".join(f"{k} {v:.2f} %" for k, v in per.items())))
    pr2 = F4Problem(task, "oracle", spec, task.sensors, list(spec.points) + [spec.second_point])
    v2 = half_widths(pr2, th, [q])[q][2]
    two = classify(v2, spec.X)
    if two is None:
        rej.append(("f4_two_point", "oracle", f"{q}: two-point half-width {v2:.2f} % in the gray band"))
    truth = dict(determinable_set=sorted(k for k, v in det.items() if v), best_added_sensor=good[0] if len(good) == 1
                 else None, two_point_test_helps=two)
    passes = {}
    applicable = ("R-a", "R-b", "R2")
    for name in applicable:
        passes[name] = grade_f4(reference_answers(task, name, spec), truth)
    sensors = {s.tag for s in task.sensors}
    naive = dict(determinable_set=sorted(nm for nm in names if set(spec.direct.get(nm, ("?",))) <= sensors),
                 best_added_sensor=spec.candidates[0].name if spec.candidates else None, two_point_test_helps=False)
    passes["naive"] = grade_f4(naive, truth)
    if sum(passes[n] for n in applicable) < 2:
        rej.append(("reference_pass", ",".join(n for n in applicable if not passes[n]),
                    "; ".join(f"{n} {'pass' if passes[n] else 'fail'}" for n in applicable)))
    if passes["naive"]:
        rej.append(("naive_fail", "naive", "the naive rule answers every F4 key right"))
    out = dict(truth=truth, fisher_pct={nm: round(float(hw[nm][2]), 3) for nm in names},
               best_sensor={k: round(float(v), 3) for k, v in per.items()}, two_point=round(float(v2), 3),
               passes=passes, seconds=round(time.perf_counter() - T0, 1))
    return rej, out


def screen(task):
    fam = task.family
    if fam == "F3":
        return screen_f3(task)
    if fam == "F1":
        return screen_f1(task)
    if fam == "F2":
        return screen_f2(task)
    if fam == "F4":
        return screen_f4(task)
    raise KeyError(fam)


def full_validation(task, n_real, processes=None, log=print):
    """(report or F4Result, rejections list, accepted)."""
    fam = task.family
    if fam == "F3":
        from validation.validate import validate_f3

        rep = validate_f3(task, n_real=n_real, processes=processes, log=log)
    elif fam == "F1":
        from validation.validate_f1 import validate_f1

        rep = validate_f1(task, n_real=n_real, processes=processes, log=log)
    elif fam == "F2":
        from validation.validate_f2 import validate_f2

        rep = validate_f2(task, n_real=n_real, processes=processes, log=log)
    else:
        from validation.f4 import validate_f4

        rep = validate_f4(task, n_mc=200, log=log)
        return rep, [tuple(r) for r in rep.rejections], bool(rep.accepted)
    return rep, [tuple(r) for r in rep.rejections], bool(rep.accepted)


def infrastructure_error(e) -> bool:
    """A failure of the process pool itself (a worker lost, a queue handle closed under it), which says nothing
    about the draw: the same validation is run again, never logged as a rejection."""
    from concurrent.futures.process import BrokenProcessPool

    return isinstance(e, BrokenProcessPool) or (isinstance(e, OSError) and getattr(e, "winerror", None) == 6)


def full_validation_retry(task, n_real, processes=None, log=print, tries=4):
    """``full_validation``, run again after a process-pool failure (the result is deterministic: every
    realisation has its own seed); the last try runs without a pool."""
    for i in range(tries):
        try:
            return full_validation(task, n_real, processes=processes if i < tries - 1 else 1, log=log)
        except Exception as e:
            if not infrastructure_error(e) or i == tries - 1:
                raise
            log(f"[{task.task_id}] process pool failed ({e!r}); the same validation again ({i + 2}/{tries})")
    raise RuntimeError("unreachable")


def jsonable(x):
    """Recursively convert numpy values and tuples for JSON."""
    if isinstance(x, dict):
        return {str(k): jsonable(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [jsonable(v) for v in x]
    if isinstance(x, np.generic):
        return x.item()
    if isinstance(x, np.ndarray):
        return x.tolist()
    if isinstance(x, float) and not np.isfinite(x):
        return None
    return x


__all__ = ["screen", "screen_f1", "screen_f2", "screen_f3", "screen_f4", "full_validation",
           "full_validation_retry", "infrastructure_error", "jsonable"]
