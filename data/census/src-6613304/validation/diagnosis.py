"""F3 diagnosis: hypotheses, the Asimov screen, truth labels, resolving measurements and the Monte Carlo
verdicts of every estimator (PREREGISTRATION 6.3, 6.5; sealed appendix A6).

Hypotheses
----------
* ``none``; every candidate fault on every target that can host it (pump faults on the pumps that ran
  during the record; ``pump_running_slow`` on the VFD pumps; ``check_valve_passing`` on the pumps on
  standby at the reference point; sensor faults on every logged pressure transmitter or flowmeter);
* pairs of component-disjoint faults, both at or above m_min, only for double-fault draws (the parsimony
  order makes pairs candidates only when every single fault and none are excluded).

A hypothesis' magnitude is fitted in [m_min, max]; ``reverse_rotation`` has no magnitude.

Labels are by fault name, as answers are: the consistent set's names decide ``no_fault``, ``identified``
or ``ambiguous``. A draw whose consistent set holds one fault name on two targets is rejected
("target-ambiguous"), since its magnitude truth would not be defined; so is a draw whose consistent set
holds ``none`` together with faults ("none-ambiguous": the truth fault is not separable from none on this
plant), and a truth pair that repeats a fault name.
"""

from __future__ import annotations

import itertools
from dataclasses import dataclass, field

import numpy as np

from .engine import NONE, SENSOR_FAULTS, Hyp, Problem
from .spec import ASIMOV_CONSISTENT, ASIMOV_EXCLUDED, MC_CONSISTENT, R2_DAIC, RA_DCHI2, RB_DAIC

PUMP_TARGETED = ("worn_pump", "pump_running_slow", "wrong_impeller_or_trim", "reverse_rotation",
                 "blocked_suction_strainer", "air_entrainment", "check_valve_passing")


def component(fault: str, target) -> str:
    """The physical component a fault acts on (pairs must be component-disjoint)."""
    if fault in ("worn_pump", "wrong_impeller_or_trim", "reverse_rotation", "air_entrainment"):
        return f"pump:{target}"
    if fault == "pump_running_slow":
        return f"drive:{target}"
    if fault == "blocked_suction_strainer":
        return f"strainer:{target}"
    if fault == "check_valve_passing":
        return f"check:{target}"
    if fault == "low_suction_level":
        return "source"
    if fault == "throttled_valve":
        return "valve"
    if fault in ("pipe_scaling", "leak"):
        return f"main:{fault}"
    if fault == "clogged_filter":
        return f"filter:{target}"
    if fault == "uv_lamp_degraded":
        return "uv"
    if fault in SENSOR_FAULTS:
        return f"sensor:{target}"
    return fault


def truth_hyp(task) -> Hyp:
    out = []
    for f in task.faults:
        if f.name == "none":
            continue
        tgt = f.target
        if f.name in ("throttled_valve", "pipe_scaling", "leak", "low_suction_level", "uv_lamp_degraded"):
            tgt = None
        out.append((f.name, tgt))
    return Hyp(tuple(out))


def single_hypotheses(task, model) -> list:
    """Every single-fault hypothesis of the task's candidate list, with its targets."""
    out = []
    obs_tags = set(model.observable())
    arch = task.archetype
    for name in task.candidates:
        if name == "none":
            continue
        if name in SENSOR_FAULTS:
            kind = "pressure" if name == "pressure_sensor_fault" else "flow"
            for s in task.sensors:
                if s.kind == kind and s.tag in obs_tags:
                    out.append(Hyp(((name, s.tag),)))
            continue
        if arch == "station" and name in PUMP_TARGETED:
            st = task.plant
            on = np.asarray(task.drivers.on, bool)
            ref_on = np.asarray(task.ref_drivers.on, bool).reshape(len(st.units), -1)[:, 0]
            for i, u in enumerate(st.units):
                if name == "check_valve_passing":
                    if not ref_on[i]:
                        out.append(Hyp(((name, u.name),)))
                    continue
                if not np.any(on[i]):
                    continue  # a pump that never ran cannot show a pump fault in the record
                if name == "pump_running_slow" and u.drive is None:
                    continue
                out.append(Hyp(((name, u.name),)))
            continue
        if name in PUMP_TARGETED:
            unit = task.plant.feed_unit if arch == "filtration" else task.plant.unit
            if unit is None or (name == "pump_running_slow" and unit.drive is None) or name == "check_valve_passing":
                continue
            out.append(Hyp(((name, unit.name),)))
            continue
        if name == "clogged_filter":
            filters = task.plant.filters if arch == "filtration" else (task.plant.filt,)
            for fl in filters:
                out.append(Hyp(((name, fl.name),)))
            continue
        out.append(Hyp(((name, None),)))
    return out


def pair_hypotheses(singles) -> list:
    """Component-disjoint pairs of single faults with two different fault names. A pair of one fault on two
    targets (worn_pump@P1 + worn_pump@P2) is left out: the answer format keys magnitudes by fault name, so
    such a pair could neither be answered nor graded (A6.4: an unrestricted truth pair never repeats a
    name)."""
    out = []
    for a, b in itertools.combinations(singles, 2):
        (fa, ta), (fb, tb) = a.faults[0], b.faults[0]
        if component(fa, ta) == component(fb, tb) or fa == fb:
            continue
        if fa in ("reverse_rotation", "air_entrainment") or fb in ("reverse_rotation", "air_entrainment"):
            continue  # distractors are candidates, never part of a truth pair
        out.append(Hyp((a.faults[0], b.faults[0])))
    return out


# ---------------------------------------------------------------------------------------- fitting


def fit_hypothesis(model, obs, hyp, sensor_mode, t0, t_end, warm=None, pre_iter=6, max_iter=40):
    """Fit one hypothesis with several starts: the prior centre and, for each fault magnitude, starts at
    its lower end, geometric middle and upper end (nuisance at ``warm`` if given, else the centre). Each
    start runs ``pre_iter`` iterations; the best continues to convergence."""
    pr = Problem(model, hyp, obs, sensor_mode, t0, t_end)
    return pr, multistart_fit(pr, warm=warm, pre_iter=pre_iter, max_iter=max_iter)


def magnitude_starts(space, warm=None) -> list:
    """Starting points of a multi-start fit: the nuisance at ``warm`` (by name) or the prior centre, and every
    combination of each fault magnitude at the lower end, the geometric middle and the upper end of its range."""
    base = space.x0.copy()
    if warm is not None:
        for nm, v in warm.items():
            if nm in space.names and space.params[space.index(nm)].kind == "nuisance":
                base[space.index(nm)] = v
    fidx = [j for j, p in enumerate(space.params) if p.kind == "fault"]
    if not fidx:
        return [base]
    grids = []
    for j in fidx:
        p = space.params[j]
        lo, hi = p.lo, p.hi
        mid = np.sqrt(lo * hi) if lo > 0 else 0.5 * (lo + hi)
        grids.append([lo + 0.02 * (hi - lo), mid, hi - 0.02 * (hi - lo)])
    starts = []
    for combo in itertools.product(*grids):
        s = base.copy()
        for j, v in zip(fidx, combo, strict=True):
            s[j] = v
        starts.append(s)
    return starts


def multistart_fit(pr, warm=None, pre_iter=6, max_iter=40, converge=False):
    """The Asimov screen's fit: ``pre_iter`` iterations from every ``magnitude_starts`` point, then the best
    continues (to the Gauss-Newton test with ``converge``). Also the cold start of a Monte Carlo refit."""
    best = None
    for s in magnitude_starts(pr.space, warm):
        try:
            th, chi2, J, r = pr.lm(s, max_iter=pre_iter)
        except Exception:
            continue
        if best is None or chi2 < best[1]:
            best = (th, chi2)
    if best is None:
        return pr.fit(max_iter=max_iter, converge=converge)
    return pr.fit(x0=best[0], max_iter=max_iter, converge=converge)


def named(space, theta):
    return {n: float(v) for n, v in zip(space.names, theta, strict=True)}


def magnitudes(pr: Problem, fit, hyp: Hyp) -> dict:
    """Fitted magnitude of each fault of a hypothesis, in its vocabulary unit (sensor faults: signed;
    % of reading for flowmeters, bar for pressure transmitters)."""
    out = {}
    names = pr.space.names
    for name, tgt in hyp.faults:
        if name in SENSOR_FAULTS:
            info = fit.info.get(tgt, {}).get("fault")
            if info and info[0] is not None:
                t0, mode, c, _ = info[0]
                spec = pr.model.specs[tgt]
                out[name] = c * 100.0 if spec.fault_is_gain() else c
            continue
        key = f"{name}@{tgt}" if tgt else name
        if key in names:
            out[name] = float(fit.theta[names.index(key)])
    return out


# ------------------------------------------------------------------------------------ labels


def label_of(hyps) -> tuple:
    """(label, sorted fault names) of a consistent set."""
    hyps = list(hyps)
    if not hyps:
        return "none_consistent", ()
    if len(hyps) == 1 and hyps[0] == NONE:
        return "no_fault", ()
    names = set()
    for h in hyps:
        names.update(h.names)
    if len(hyps) == 1:
        return "identified", tuple(sorted(hyps[0].names))
    # several hypotheses: identified only if they name the same faults (targets differ)
    sets = {tuple(sorted(h.names)) for h in hyps}
    if len(sets) == 1 and NONE not in hyps:
        return "target_ambiguous", sets.pop()
    return "ambiguous", tuple(sorted(names | ({"none"} if NONE in hyps else set())))


@dataclass
class Screen:
    fits: dict  # Hyp -> (Problem, FitResult)
    truth: Hyp
    dchi2: dict  # Hyp -> Delta chi2 vs the truth hypothesis
    consistent: list
    excluded: list
    gray: list
    label: str
    faults: tuple
    reasons: list = field(default_factory=list)
    pairs_fitted: bool = False


_SW = {}


def _screen_init(task, est_name, asimov_noise=None, input_var=None):
    from .pipeline import ESTIMATORS, TaskContext

    _SW.clear()
    ctx = TaskContext(task)
    est = ESTIMATORS[est_name]
    if input_var is not None:
        ctx.input_var[est_name] = input_var
    model, obs = ctx.prepare(est, None, asimov_noise=asimov_noise)
    _SW.update(ctx=ctx, est=est, model=model, obs=obs, noise=asimov_noise)


def _screen_fit(args):
    h, warm, pre_iter = args
    ctx, est = _SW["ctx"], _SW["est"]
    # every fit starts from the model's state after prepare (R2 reopens its EPANET project there), so a fit does not
    # depend on which hypotheses this worker fitted before (validation.seqval's jobs do the same)
    model, obs = ctx.prepare(est, None, asimov_noise=_SW["noise"])
    _, fit = fit_hypothesis(model, obs, h, est.sensor_mode, float(ctx.t_int[0]), ctx.task.t_end, warm=warm,
                            pre_iter=pre_iter)
    return h, fit


def fit_many(ctx, est, hyps, warm, pool=None, pre_iter=None):
    """Asimov fits of many hypotheses (in a process pool when given). Returns {Hyp: (Problem, FitResult)}."""
    model, obs = ctx.model(est), ctx._templates[est.name]
    t0, t_end = float(ctx.t_int[0]), ctx.task.t_end
    jobs = [(h, warm, pre_iter or (4 if h.level == 2 else 6)) for h in hyps]
    out = {}
    if pool is None:
        for h, w, pi in jobs:
            out[h] = fit_hypothesis(model, obs, h, est.sensor_mode, t0, t_end, warm=w, pre_iter=pi)
        return out
    for h, fit in pool.map(_screen_fit, jobs):
        out[h] = (Problem(model, h, obs, est.sensor_mode, t0, t_end), fit)
    return out


def asimov_screen(ctx, est, stratum=None, fit_pairs=None, log=print, pool=None) -> Screen:
    """The Asimov screen of PREREGISTRATION 6.3 on the noise-free data, for the truth and every candidate.
    ``pool``: an executor initialised with ``_screen_init`` (hypotheses are then fitted in parallel), with the
    same input-noise term (``ctx.input_var``) as ``ctx``."""
    task = ctx.task
    th = truth_hyp(task)
    first = ctx.setup_input_noise(est, th)  # the oracle's errors-in-variables term, at the truth's Asimov fit
    model, obs = ctx.prepare(est, None)
    t0, t_end = float(ctx.t_int[0]), task.t_end
    fits = {}
    pr, ft = fit_hypothesis(model, obs, th, est.sensor_mode, t0, t_end,
                            warm=None if first is None else named(model.param_space(th), first.theta))
    fits[th] = (pr, ft)
    warm = named(pr.space, ft.theta)
    singles = [NONE] + single_hypotheses(task, model)
    fits.update(fit_many(ctx, est, [h for h in singles if h not in fits], warm, pool))
    chi_t = fits[th][1].chi2
    level01 = [h for h in fits if h.level <= 1]
    d = {h: fits[h][1].chi2 - chi_t for h in fits}
    all_excluded = all(d[h] > ASIMOV_EXCLUDED for h in level01 if h != th)
    do_pairs = fit_pairs if fit_pairs is not None else (stratum == "double" or (th.level == 2 and all_excluded))
    if do_pairs:
        pairs = [h for h in pair_hypotheses([s for s in singles if s != NONE])
                 if h not in fits and Hyp(h.faults[::-1]) not in fits]
        fits.update(fit_many(ctx, est, pairs, warm, pool, pre_iter=4))
        for h in fits:
            d[h] = fits[h][1].chi2 - chi_t
    cons, exc, gray, lab, names, reasons = screen_labels(d, th, stratum, do_pairs, chi_t)
    return Screen(fits=fits, truth=th, dchi2=d, consistent=cons, excluded=exc, gray=gray, label=lab, faults=names,
                  reasons=reasons, pairs_fitted=bool(do_pairs))


def screen_labels(d: dict, th, stratum, do_pairs: bool, chi_t: float = 0.0):
    """The Asimov screen's sets, label and rejection reasons from the Delta chi2 of every fitted hypothesis
    against the truth (``d``, hypothesis -> Delta chi2; the truth hypothesis is among them). Returns
    (consistent, excluded, gray, label, fault names, reasons)."""
    # parsimony: pairs are candidates only when none and every single fault are excluded. The truth pair is
    # already among the fitted hypotheses (fitted first), so it enters the candidates once (review finding 1:
    # it used to be appended a second time, and the doubled set was labelled target-ambiguous).
    cands = [h for h in d if h.level <= 1]
    if all(d[h] > ASIMOV_EXCLUDED for h in cands) and do_pairs:
        cands = [h for h in d if h.level == 2]
    cands = list(dict.fromkeys(cands))
    cons = [h for h in cands if d[h] < ASIMOV_CONSISTENT]
    exc = [h for h in cands if d[h] > ASIMOV_EXCLUDED]
    gray = [h for h in cands if ASIMOV_CONSISTENT <= d[h] <= ASIMOV_EXCLUDED]
    lab, names = label_of(cons)
    reasons = []
    if len(set(th.names)) < th.level:
        reasons.append("truth pair repeats a fault name on two targets (not representable in the answer format)")
    if gray:
        reasons.append("gray: " + ", ".join(f"{h.label} ({d[h]:.2f})" for h in gray))
    if lab == "target_ambiguous":
        reasons.append("target-ambiguous consistent set")
    if lab == "ambiguous" and NONE in cons:
        # a fault truth that the data cannot tell from `none` is below its detectable minimum on this plant
        # (A5.1 sets m_min so that a truth is separable from none); such a set is never a task's truth
        reasons.append("none-ambiguous: the consistent set holds none together with faults")
    if th not in cons:
        reasons.append(f"truth hypothesis not consistent (chi2 {chi_t:.3f})")
    expected = {"no_fault": "no_fault", "single": "identified", "double": "identified", "sensor": "identified",
                "ambiguous": "ambiguous"}.get(stratum)
    if expected is not None and lab != expected:
        reasons.append(f"label {lab} does not match stratum {stratum}")
    return cons, exc, gray, lab, names, reasons


# --------------------------------------------------------------------------------- resolving options


def member_data(ctx, est, screen: Screen, a, option):
    """Member A's noise-free data set with the option's instruments added (``resolves``).

    * Logged tags: A's fitted readings at its Asimov optimum, y - r_A sigma (``Problem.fitted_readings``),
      which carry every profiled sensor term of A: the bias of each calibration segment, the UV and
      turbidity drift, and A's own sensor fault. (Rebuilding them from the prediction plus the gain and
      offset entries lost a sensor-fault member's fault and bias, and every drift.)
    * A new instrument the model predicts: A's error-free reading, at the oracle's bin noise; its bias is
      profiled when the members are refitted (stated accuracy for the references, the A3 prior for the oracle).
    * A new instrument that is a model input (a level, a temperature, a UVT analyser): the value that A's
      model uses for that input (for example the sump level that A's `low_suction_level` implies), taken
      from the model's signals; the new model then reads it as a measured input.

    Returns (model with the new instruments and A's inputs, obs)."""
    from dataclasses import replace

    from .bins import bin_input_variance, observe, sigma_bin_oracle
    from .clean import Samples
    from .models.base import tag_reading

    task = ctx.task
    base_obs = ctx._templates[est.name]
    t0, t_end = float(ctx.t_int[0]), task.t_end
    model0 = ctx.model(est)
    model0.set_inputs(ctx.asimov_samples, ctx.log, ctx.bins.eval_idx, ctx.t_int)
    pa, fa = screen.fits[a]
    pr_a = Problem(model0, a, base_obs, est.sensor_mode, t0, t_end)
    fitted = pr_a.fitted_readings(fa.theta)
    task2 = replace(task, sensors=tuple(task.sensors) + tuple(option.sensors))
    model = model0.__class__(task2)
    ev = ctx.bins.eval_idx
    smp = ctx.asimov_samples
    new_inputs = [s for s in option.sensors if s.signal in model.input_signals]
    if new_inputs:
        sig = model0.simulate(fa.theta[None, :], a)
        idx, val = dict(smp.idx), dict(smp.val)
        for s in new_inputs:
            if s.signal not in sig:
                raise NotImplementedError(f"{s.tag}: the model does not expose input {s.signal!r} under {a.label}")
            idx[s.tag] = ev.copy()
            val[s.tag] = tag_reading(s, np.asarray(sig[s.signal])[0], np.asarray(sig["rho"])[0])
        smp = Samples(idx=idx, val=val, n_intervals=smp.n_intervals)
    model.set_inputs(smp, ctx.log, ev, ctx.t_int)
    obs_a = {tag: replace(base_obs[tag], y=y) for tag, y in fitted.items()}
    new_out = [s for s in option.sensors if s not in new_inputs]
    if new_out:
        pred = model.predict(fa.theta[None, :], a)
        dummy = Samples(idx={s.tag: np.arange(ctx.n_int) for s in new_out},
                        val={s.tag: np.zeros(ctx.n_int) for s in new_out}, n_intervals=ctx.n_int)
        new_obs = observe(ctx.bins, dummy, new_out, ctx.t_int, sigma_mode="oracle")
        for s in new_out:
            if s.tag not in pred:
                raise NotImplementedError(f"{s.tag}: the model does not predict {s.signal!r}")
            o = new_obs[s.tag]
            p = np.asarray((o.A @ pred[s.tag].T).T)[0]
            obs_a[s.tag] = replace(o, y=p, sigma=sigma_bin_oracle(s, p, o.n, ctx.bins.avg))
    if est.sigma_mode == "oracle":
        # the oracle's noise of every tag in A's world, with the input-noise term at A's optimum
        from .pipeline import input_noise_variance

        iv = input_noise_variance(ctx, model, a, fa.theta, samples=smp)
        for tag, o in obs_a.items():
            v = iv.get(tag)
            sig = sigma_bin_oracle(o.spec, o.y, o.n, ctx.bins.avg, None if v is None else bin_input_variance(o.A, v))
            obs_a[tag] = replace(o, sigma=np.where(np.isfinite(o.sigma), sig, np.inf))
    return model, obs_a


def resolves(ctx, est, screen: Screen, option) -> bool:
    """Does adding a measurement (at its stated accuracy) separate every pair of consistent-set members
    by an Asimov Delta chi2 above 60? For each ordered pair (A, B), the Asimov data are A's own noise-free
    data with the new instruments added (``member_data``), A and B are refitted to them, and B must be
    worse by more than 60."""
    members = screen.consistent
    if len(members) < 2:
        return True
    t0, t_end = float(ctx.t_int[0]), ctx.task.t_end
    for a in members:
        pa, fa = screen.fits[a]
        model, obs_a = member_data(ctx, est, screen, a, option)
        _, fa2 = fit_hypothesis(model, obs_a, a, est.sensor_mode, t0, t_end, warm=named(pa.space, fa.theta))
        for b in members:
            if b == a:
                continue
            pb, _ = screen.fits[b]
            _, fb2 = fit_hypothesis(model, obs_a, b, est.sensor_mode, t0, t_end,
                                    warm=named(pb.space, screen.fits[b][1].theta))
            if fb2.chi2 - fa2.chi2 <= ASIMOV_EXCLUDED:
                return False
    return True


# --------------------------------------------------------------------------------------- verdicts


def verdict(chi2: dict, rule: str, n_par: dict | None = None, c_hat: float = 1.0, allow_pairs: bool = True):
    """Consistent set of one realisation under an estimator's selection rule, with the parsimony order
    (none and single faults first; pairs only when none of them is admitted).

    * oracle: within Delta chi2 <= 10 of the best candidate (PREREGISTRATION 6.3);
    * R-a: Delta chi2 < 9 (a hypothesis is excluded by a chi2 worse by at least 9);
    * R-b and R2: within 2 AIC units (AIC = chi2 + 2 k, k the number of fault magnitudes);
    chi2 is divided by c_hat (the reduced chi-square of the best fit when above 1, checklist item 6)."""
    hyps = list(chi2)
    if rule in ("R-b", "R2"):
        score = {h: chi2[h] / c_hat + 2.0 * (n_par or {}).get(h, h.level) for h in hyps}
        thr = RB_DAIC if rule == "R-b" else R2_DAIC
        strict = False
    elif rule == "R-a":
        score = {h: chi2[h] / c_hat for h in hyps}
        thr = RA_DCHI2
        strict = True
    else:
        score = {h: chi2[h] / c_hat for h in hyps}
        thr = MC_CONSISTENT
        strict = False
    best = min(score.values())

    def admit(h):
        return (score[h] - best < thr) if strict else (score[h] - best <= thr)

    low = [h for h in hyps if h.level <= 1 and admit(h)]
    if low or not allow_pairs:
        return low
    return [h for h in hyps if h.level == 2 and admit(h)]
