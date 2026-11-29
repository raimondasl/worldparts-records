"""Sequential realisations (PREREGISTRATION 6.5): the Clopper-Pearson rule, its agreement with the fixed-200 rule
on clear cases, early stopping, lazy R2, and checkpoint resume of the sequential driver (``validation.seqval``)
with synthetic estimators. The slow test runs the real engine: resume on a fixture draw. (The per-realisation pruning
and its test are gone: review of 2026-09-26, finding 1; the skip rule's test is in test_compute_review.py.)"""

from __future__ import annotations

import json
import os
from types import SimpleNamespace

import numpy as np
import pytest

from validation.sequential import FAIL, N_MAX, PASS, Plan, batches, clopper_pearson, decide, fixed_rule

STATION = ("R-a", "R-b", "R2")


def test_clopper_pearson_and_the_decision_points():
    lo, hi = clopper_pearson(25, 25)
    assert lo == pytest.approx(0.025 ** (1 / 25), rel=1e-9) and hi == 1.0
    lo, hi = clopper_pearson(0, 25)
    assert lo == 0.0 and hi == pytest.approx(1 - 0.025 ** (1 / 25), rel=1e-9)
    # an all-passing oracle is decided at 75 (0.9520 > 0.95), not at 50 (0.9289)
    assert decide(50, 50, 0.95) is None and decide(75, 75, 0.95) == PASS
    # an all-passing reference is decided at 50 (0.9289 > 0.90); a naive failing 25 of 25 at 25 (0.8628 > 0.70)
    assert decide(25, 25, 0.90) is None and decide(50, 50, 0.90) == PASS and decide(25, 25, 0.70) == PASS
    # 5 oracle failures in 25 decide it failed; at 200 the point estimate decides what is still open
    assert decide(20, 25, 0.95) == FAIL and decide(22, 25, 0.95) is None
    assert decide(190, 200, 0.95, final=True) == PASS and decide(189, 200, 0.95, final=True) == FAIL
    assert batches() == [25, 50, 75, 100, 125, 150, 175, 200]


def _simulate(p, refs=STATION, oracle_rates=("label",), seed=0, n_max=N_MAX, min_n=25, tol_n=50):
    """A draw with true rates ``p`` (oracle and ``oracle_rates``: pass probabilities; references: pass; 'naive':
    failure probability), run through ``Plan`` as the driver does (R2 lazily, decided estimators dropping out,
    tolerance-dependent rates from 50 on). Returns (plan, stop n, realisations evaluated per estimator, flags)."""
    rng = np.random.default_rng(seed)
    draws = {k: rng.random(n_max) < v for k, v in p.items()}
    plan = Plan(refs=refs, oracle_rates=oracle_rates, min_n=min_n, n_max=n_max)
    have = {e: 0 for e in draws}
    n = 0
    for n in batches(n_max):
        for e in plan.running():
            have[e] = n
        final = n >= n_max
        while True:
            flags = {}
            for e in ("oracle",) + tuple(oracle_rates) + tuple(r for r in refs if r in plan.started) + ("naive",):
                src = "oracle" if e in oracle_rates else e
                m = have[src]
                flags[e] = list(draws[e][:m]) if (e in oracle_rates or m >= 0) else None
                if e not in oracle_rates and n < tol_n:
                    flags[e] = None  # needs a tolerance
            plan.update(n, flags, final=final)
            if plan.r2_needed() and not plan.failed():
                plan.start("R2", n)
                have["R2"] = n
                continue
            break
        if plan.failed() or plan.all_passed():
            break
    return plan, n, have, draws


CLEAR = {  # (true rate, decision of the fixed rule) far from each threshold
    "pass": dict(oracle=0.998, label=0.999, **{"R-a": 0.995, "R-b": 0.99, "R2": 0.995}, naive=0.97),
    "oracle_fails": dict(oracle=0.80, label=0.90, **{"R-a": 0.99, "R-b": 0.99, "R2": 0.99}, naive=0.97),
    "refs_fail": dict(oracle=0.998, label=0.999, **{"R-a": 0.60, "R-b": 0.99, "R2": 0.55}, naive=0.97),
    "naive_passes": dict(oracle=0.998, label=0.999, **{"R-a": 0.99, "R-b": 0.99, "R2": 0.99}, naive=0.40),
    "r2_rescues": dict(oracle=0.998, label=0.999, **{"R-a": 0.50, "R-b": 0.995, "R2": 0.995}, naive=0.97),
}


@pytest.mark.parametrize("case", sorted(CLEAR))
def test_sequential_decision_equals_the_fixed_200_rule_on_clear_cases_and_stops_early(case):
    p = CLEAR[case]
    stops = []
    for seed in range(40):
        plan, n, have, draws = _simulate(p, seed=seed)
        full = {e: list(v) for e, v in draws.items()}
        fixed = fixed_rule(full, STATION, ("label",))
        seq = plan.rules()
        # the draw's verdict is the same; every rule the sequential rule decided agrees with the fixed rule
        assert (not plan.failed()) == all(v == PASS for v in fixed.values()), (case, seed, seq, fixed)
        for rule, d in seq.items():
            if d is not None:
                assert d == fixed[rule], (case, seed, rule, seq, fixed)
        stops.append(n)
        # R2 only when R-a or R-b failed; otherwise it never ran
        if plan.rates["R-a"].decision == PASS and plan.rates["R-b"].decision == PASS:
            assert "R2" not in plan.started and have["R2"] == 0
    assert max(stops) < N_MAX  # every clear case stops before 200
    if case == "pass":
        # mostly at the first batch where an all-passing oracle can be decided; one failure moves it to 125-150
        assert np.median(stops) == 75 and set(stops) <= {75, 100, 125, 150, 175}
    if case in ("oracle_fails", "naive_passes"):
        assert np.mean(stops) <= 50


def test_references_drop_out_once_decided_and_r2_is_null_when_not_needed():
    plan, n, have, _ = _simulate(CLEAR["pass"], seed=3)
    assert n == 75 and have["R-a"] == 50 and have["R-b"] == 50 and have["naive"] <= 50 and have["oracle"] == 75
    assert "R2" not in plan.started
    plan, n, have, _ = _simulate(CLEAR["r2_rescues"], seed=3)
    assert "R2" in plan.started and plan.rates["R2"].decision == PASS and plan.rules()["reference_pass"] == PASS


def test_filtration_needs_both_references():
    p = dict(oracle=0.998, fouling=0.999, first_to_trigger=0.999, **{"R-a": 0.5, "R-b": 0.99}, naive=0.97)
    plan, n, have, _ = _simulate(p, refs=("R-a", "R-b"), oracle_rates=("fouling", "first_to_trigger"), seed=1)
    assert plan.rules()["reference_pass"] == FAIL and n <= 75


def test_borderline_rate_runs_to_200_and_the_point_estimate_decides():
    p = dict(oracle=0.955, label=1.0, **{"R-a": 0.99, "R-b": 0.99, "R2": 0.99}, naive=0.97)
    ns = [_simulate(p, seed=s)[1] for s in range(10)]
    assert max(ns) == N_MAX


# ------------------------------------------------------------------------------ the driver, synthetic


class _Kill(Exception):
    pass


class _Runner:
    """In-process runner that stops (as a killed run would) after ``kill_after`` jobs."""

    def __init__(self, kill_after=None):
        self.kill_after = kill_after
        self.jobs = 0

    def map(self, jobs, prio=None, on_result=None):
        out = []
        for i, (fn, args) in enumerate(jobs):
            if self.kill_after is not None and self.jobs >= self.kill_after:
                raise _Kill()
            self.jobs += 1
            r = fn(*args)
            if on_result:
                on_result(i, r)
            out.append(r)
        return out

    def call(self, fn, *args, prio=None):
        return self.map([(fn, args)])[0]


P_SYN = dict(oracle=0.985, label=0.99, **{"R-a": 0.7, "R-b": 0.99, "R2": 0.99}, naive=0.05)  # pass rates


def _syn_job(path, k, ests):
    """A realisation of a synthetic draw: each estimator's pass from its own seeded stream."""
    out = {}
    for e in ests:
        rng = np.random.default_rng([k, sorted(P_SYN).index(e)])
        out[e] = {"pass": bool(rng.random() < P_SYN[e]), "value": float(rng.normal())}
    return out


def _syn_aggregate(rep, upto, names, tol_ok):
    flags = {"label": [bool(np.random.default_rng([k, 99]).random() < P_SYN["label"]) for k in sorted(upto)
                       if "oracle" in upto[k]]}
    for e in names:
        flags[e] = [upto[k][e]["pass"] for k in sorted(upto) if e in upto[k]] if tol_ok else None
    flags["naive"] = [not upto[k]["naive"]["pass"] for k in sorted(upto) if "naive" in upto[k]] if tol_ok else None
    rep.rates = {e: float(np.mean([upto[k][e]["pass"] for k in upto if e in upto[k]])) for e in names}
    return flags


def _syn_run(ck, runner):
    from validation.seqval import _sequential
    from validation.validate import Report

    task = SimpleNamespace(task_id="syn", family="F3", stratum="single")
    rep = Report(task_id="syn", family="F3", stratum="single")
    started = []
    plan, results, last, n = _sequential(runner, ck, task, rep, refs=STATION, oracle_rates=("label",),
                                         aggregate=_syn_aggregate, fn_job=_syn_job,
                                         start_r2=lambda: started.append(1), prio=0, log=lambda *a: None, tag="syn")
    return plan, results, n, rep


def test_checkpoint_resume_equals_an_uninterrupted_run(tmp_path):
    from validation.seqval import Checkpoint

    ref_plan, ref_results, ref_n, _ = _syn_run(Checkpoint(str(tmp_path / "whole")), _Runner())
    for kill_after in (0, 7, 30, 61, 90):
        ck = Checkpoint(str(tmp_path / f"cut{kill_after}"))
        try:
            _syn_run(ck, _Runner(kill_after=kill_after))
        except _Kill:
            pass
        rows_before = len(ck.rows())
        # a torn last line (a kill during a write) is ignored and its job runs again
        with open(ck.file(ck.ROWS), "a", encoding="utf-8") as fh:
            fh.write('{"k": 3, "est": "ora')
        plan, results, n, _ = _syn_run(ck, _Runner())
        assert n == ref_n and plan.rules() == ref_plan.rules()
        assert {k: v.summary() for k, v in plan.rates.items()} == {k: v.summary() for k, v in ref_plan.rates.items()}
        assert results == ref_results
        assert len(ck.rows()) >= rows_before
    # the synthetic draw exercises the lazy R2: R-a fails first, R2 catches up
    assert "R2" in ref_plan.started


def test_rows_round_trip_non_finite_values(tmp_path):
    from validation.seqval import Checkpoint, roundtrip

    ck = Checkpoint(str(tmp_path / "c"))
    row = dict(k=1, est="oracle", res={"none": dict(chi2=np.inf, dof=np.int64(3), mags={}, level=0),
                                       "leak": dict(chi2=np.float64(12.5), mags={"leak": 3.25}, level=1)})
    ck.append_rows([row])
    back = ck.rows()[0]
    assert back == roundtrip(row) and back["res"]["none"]["chi2"] == np.inf


# -------------------------------------------------------------------------------- the real engine (slow)


@pytest.mark.slow
def test_resume_of_a_real_validation_equals_an_uninterrupted_run(tmp_path):
    """A fixture draw (1-day station, no fault) validated sequentially on the scheduler's pool with n_max 50: once
    straight through, once stopped after a few realisation jobs and resumed by a new pool (as a restarted run
    would be); reports, decisions and every row agree exactly."""
    import pickle

    from generators.scheduler import Runtime
    from validation.fixtures import station_task
    from validation.seqval import clear_cache, open_checkpoint, validate_draw

    cands = ["none", "worn_pump", "wrong_impeller_or_trim", "blocked_suction_strainer", "throttled_valve",
             "pipe_scaling", "leak", "flow_sensor_fault"]
    task = station_task(41, [], n_units=1, n_duty=1, days=1.0, stratum="no_fault", candidates=cands,
                        sensor_kw=dict(suction=True, flow2=True))
    workers = int(os.environ.get("RESUME_WORKERS", "6"))

    def run(path, cut=None):
        ck = open_checkpoint(str(path))
        if not ck.has("task.pkl"):
            with open(ck.file("task.pkl"), "wb") as fh:
                pickle.dump(task, fh)
        rt = Runtime(workers=workers, work=str(tmp_path))
        runner = rt if cut is None else _CutRuntime(rt, cut)
        try:
            return validate_draw(runner, ck, task, n_max=50, log=lambda *a: None)[0], ck
        finally:
            rt.shutdown()

    whole, ck_w = run(tmp_path / "whole")
    clear_cache()
    with pytest.raises(_Kill):
        run(tmp_path / "cut", cut=9)
    assert 0 < len(open_checkpoint(str(tmp_path / "cut")).rows()) < len(ck_w.rows())
    clear_cache()
    resumed, ck_r = run(tmp_path / "cut")
    assert resumed.accepted == whole.accepted and resumed.rejections == whole.rejections
    assert json.dumps(resumed.rates, sort_keys=True) == json.dumps(whole.rates, sort_keys=True)
    assert resumed.info["sequential"]["rules"] == whole.info["sequential"]["rules"]
    assert resumed.info["sequential"]["rates"] == whole.info["sequential"]["rates"]
    assert resumed.realisations == whole.realisations

    def dump(x):
        return json.dumps(x, sort_keys=True, default=str)

    assert dump(resumed.truth) == dump(whole.truth)
    rw = sorted((r["k"], r["est"], json.dumps(r["res"], sort_keys=True)) for r in ck_w.rows())
    rr = sorted((r["k"], r["est"], json.dumps(r["res"], sort_keys=True)) for r in ck_r.rows())
    assert rw == rr


class _CutRuntime:
    """A runner that lets ``n`` realisation jobs finish (their rows are written) and then stops, as a killed run."""

    def __init__(self, rt, n):
        self.rt, self.n = rt, n

    def call(self, fn, *args, prio=0):
        return self.rt.call(fn, *args, prio=prio)

    def map(self, jobs, prio=0, on_result=None):
        if jobs and jobs[0][0].__name__ == "job_f3_real":
            if self.n <= 0:
                raise _Kill()
            take = jobs[: self.n]
            self.n -= len(take)
            self.rt.map(take, prio=prio, on_result=on_result)
            raise _Kill()
        return self.rt.map(jobs, prio=prio, on_result=on_result)


def test_batched_energy_secant_equals_the_row_loop():
    """F1's energy key on a VFD pump: the oracle's batched secant (one evaluation with a frequency row per parameter
    set) gives exactly the set-by-set loop's values."""
    from validation.engine import NONE
    from validation.fixtures import station_task
    from validation.keys import F1Keys
    from validation.pipeline import ORACLE, TaskContext
    from validation.validate_f1 import _must

    task = station_task(23, [], n_units=1, n_duty=1, vfd=True, days=1.0, family="F1",
                        f1={"target": "P1", "d0": 4.0, "d1": 8.0})
    ctx = TaskContext(task, must=_must(task))
    ctx.model(ORACLE).f1 = {"target": "P1"}
    model, _ = ctx.prepare(ORACLE, None)
    keys = F1Keys(ctx, model, "P1")
    sp = model.param_space(NONE)
    rng = np.random.default_rng(5)
    Th = np.clip(sp.x0[None, :] + (rng.random((7, len(sp))) - 0.5) * 0.05 * sp.scale[None, :], sp.lo, sp.hi)
    out = {}
    cls = type(model)
    try:
        for flag in (False, True):
            cls.per_row_frequency = flag
            model._warm = None
            out[flag] = keys.values(Th, NONE, ctx.asimov_samples, which="extra_energy_mwh_per_yr")
    finally:
        cls.per_row_frequency = True
    assert np.array_equal(out[True]["extra_energy_mwh_per_yr"], out[False]["extra_energy_mwh_per_yr"])
