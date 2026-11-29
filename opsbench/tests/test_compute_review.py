"""Review of the compute stage (sealed appendix A6.12, 2026-09-26): one test or more per finding.

1. No per-realisation pruning; the skip rule decides per realisation with the information it keeps.
2. The oracle interpolates a measured input across at most 2 minutes (none at 5- and 15-minute exports).
3. The transmitter-range rule of the screens.
4. (text only)
5. Torn attempt-log lines, atomic truth/screen/full files, rows appended after a torn fragment.
6. The code hash covers seqval.py and the library versions; the deadband cache is named by its code.
7. Only the numerical failures of a job reject a draw.

The slow tests run the real engine on acceptance and development draws."""

from __future__ import annotations

import json
import os
import pickle
from types import SimpleNamespace

import numpy as np
import pytest

# ------------------------------------------------------------------------------------------ 1. skip rule


def _obs(sig):
    return SimpleNamespace(sigma=np.asarray(sig, float))


def test_retained_information_weights_each_bin_by_the_realisations_sigma():
    from validation.validate import retained_information

    layout = [("A", 3), ("B", 2)]
    tmpl = {"A": _obs([1.0, 1.0, 1.0]), "B": _obs([2.0, 2.0])}
    r = np.array([3.0, 4.0, 0.0, 1.0, 1.0, 2.0])  # rows of A, B, then one penalty row
    # the Asimov data themselves keep everything
    assert retained_information(r, layout, tmpl, tmpl) == pytest.approx(1.0)
    # the realisation lost A's second bin and doubled the sigma of B's first: 9 + 0 + 0 + 0.25 + 1, penalty 4
    real = {"A": _obs([1.0, np.inf, 1.0]), "B": _obs([4.0, 2.0])}
    assert retained_information(r, layout, tmpl, real) == pytest.approx((9 + 0.25 + 1 + 4) / (9 + 16 + 2 + 4))
    # a tag the realisation lacks keeps nothing (the penalty row still counts)
    assert retained_information(r, layout, tmpl, {"B": _obs([2.0, 2.0])}) == pytest.approx((2 + 4) / 31)
    # a reference: the share of the difference to the best fit, whose form error sits in every row
    r0 = np.array([1.0, 1.0, 1.0, 1.0, 1.0, 1.0])
    d = r ** 2 - r0 ** 2  # 8, 15, -1, 0, 0, 3: the second bin of A holds most of the Delta chi2
    assert retained_information(r, layout, tmpl, real, r0) == pytest.approx((8 - 1 + 0 + 0 + 3) / d.sum())


def test_a_skip_candidate_is_refitted_where_a_realisation_keeps_too_little_of_it(monkeypatch):
    import validation.validate as V

    assert V._skip_set({"t": 0.0, "near": 300.0, "far": 5000.0}, {"t": 10, "near": 10, "far": 10}, False) == {
        "far": 5000.0}
    layout = [("A", 2)]
    monkeypatch.setattr(V, "row_layout", lambda *a: layout)
    tmpl = {"A": _obs([1.0, 1.0])}
    st = {"skip": {"far": 5000.0}, "skip_r": {"far": np.array([60.0, 40.0])}}  # 72 % of D in the first bin
    got = V.skip_on_realisation(st, None, tmpl, tmpl, "oracle", 0.0, 1.0)
    assert got["far"][0] and got["far"][1] == pytest.approx(1.0)
    lost = {"A": _obs([np.inf, 1.0])}  # the realisation lost the informative bin: 5000 x 0.31 = 1538 > 1000
    got = V.skip_on_realisation(st, None, lost, tmpl, "oracle", 0.0, 1.0)
    assert got["far"][0] and got["far"][1] == pytest.approx(1600 / 5200)
    worse = {"A": _obs([np.inf, 2.0])}  # and the other one is noisier: 5000 x 0.077 = 385 < 1000, refitted
    got = V.skip_on_realisation(st, None, worse, tmpl, "oracle", 0.0, 1.0)
    assert not got["far"][0] and got["far"][1] == pytest.approx(400 / 5200)
    # without the Asimov residuals the candidate is always refitted
    assert V.skip_on_realisation({"skip": {"far": 5000.0}}, None, tmpl, tmpl, "oracle", 0.0, 1.0) == {
        "far": (False, pytest.approx(float("nan"), nan_ok=True))}


def test_no_pruning_constants_remain():
    import validation.validate as V

    for name in ("PRUNE_DCHI2", "PRUNE_REFERENCES", "PRUNE_NAIVE", "f3_realisation_hypotheses"):
        assert not hasattr(V, name), name


def test_asimov_residuals_follow_the_row_layout():
    """The skip state's residuals are the Asimov fit's rows in ``row_layout`` order, plus the penalty: their squares
    sum to the fit's chi2, and the Asimov data keep all of it."""
    from validation.diagnosis import fit_hypothesis, single_hypotheses
    from validation.engine import NONE
    from validation.fixtures import station_task
    from validation.pipeline import ORACLE, TaskContext
    from validation.validate import oracle_state, retained_information, row_layout

    task = station_task(41, [], n_units=1, n_duty=1, days=0.5, stratum="no_fault",
                        candidates=["none", "throttled_valve", "flow_sensor_fault"],
                        sensor_kw=dict(suction=True, flow2=True))
    ctx = TaskContext(task)
    model, obs = ctx.prepare(ORACLE, None)
    t0 = float(ctx.t_int[0])
    fits = {}
    for h in [NONE] + single_hypotheses(task, model)[:2]:
        pr, f = fit_hypothesis(model, obs, h, "oracle", t0, task.t_end)
        fits[h] = (f, np.concatenate([t.obs.sigma for t in pr.terms]))
    layout = row_layout(model, obs, "oracle", t0, task.t_end)
    for f, _ in fits.values():
        assert sum(m for _, m in layout) <= f.r.size
        assert float(np.sum(f.r ** 2)) == pytest.approx(f.chi2, rel=1e-9, abs=1e-9)
        assert retained_information(f.r, layout, obs, obs) == pytest.approx(1.0)
    st = oracle_state(fits)
    assert set(st["skip_r"]) == set(st["skip"])  # every candidate carries its residuals
    if st["skip"]:
        assert st["skip_r0"] is not None and float(np.sum(st["skip_r0"] ** 2)) < 1.0  # the truth's, about 0


# ------------------------------------------------------------------------------------------ 2. input gaps


def test_the_oracle_interpolates_an_input_across_two_minutes_at_most():
    from validation.bins import MAX_INPUT_GAP, input_gap, inputs_at

    assert input_gap(60) == 2 and input_gap(300) == 0 and input_gap(900) == 0
    assert input_gap(900, oracle=False) == MAX_INPUT_GAP == 2
    k = np.array([0, 1, 2, 4, 5, 8, 9])  # one missing interval (3), two (6, 7)
    smp = SimpleNamespace(idx={"L": k}, val={"L": k.astype(float) * 0.1})
    pos = np.arange(10)
    ok2 = np.ones(10, bool)
    v = inputs_at(smp, "L", pos, valid=ok2, max_gap=2)
    assert ok2.all() and v[3] == pytest.approx(0.3)
    ok0 = np.ones(10, bool)
    inputs_at(smp, "L", pos, valid=ok0, max_gap=0)
    assert list(np.flatnonzero(~ok0)) == [3, 6, 7]


def test_station_inputs_drop_every_gap_for_the_oracle_at_15_minutes_only():
    from validation.models.base import station_inputs

    k = np.array([0, 1, 2, 4, 5, 6])
    smp = SimpleNamespace(idx={"LT": k}, val={"LT": np.ones(k.size)})
    tag = SimpleNamespace(tag="LT", z_mount=0.0)
    idx = np.arange(7)
    log = SimpleNamespace(avg=900, on=np.ones((1, 7), bool), f=np.full((1, 7), 50.0), x_valve=np.ones(7))
    task = SimpleNamespace(t_end=7 * 900.0)
    stated = {"T": 12.0, "H_res": 30.0}
    for mode, avg, dropped in (("oracle", 900, [3]), ("reference", 900, []), ("oracle", 60, [])):
        model = SimpleNamespace(sensor_mode=mode, temp_tag=None, level_tag=tag, res_tag=None, task=task)
        log.avg = avg
        _, valid = station_inputs(model, smp, log, idx, idx * float(avg), stated)
        assert list(np.flatnonzero(~valid)) == dropped, (mode, avg)


@pytest.mark.slow
def test_the_oracles_chi2_on_a_15_minute_f1_draw():
    """ops-f1-003 attempt 0 (F1, G-epa, 15-min exports): the truth fit's reduced chi2 on realisations 1-4 lies in
    [0.9, 1.1] (1.18, 1.31, 1.35 and 1.55 when the sump and reservoir levels and the temperature were interpolated
    across 15-30 minute gaps; over realisations 1-12 the median was 1.36, and the median rule rejected the draw at
    1.324 after 75 realisations)."""
    from generators.cells import PUBLIC_SEED, slot_table
    from generators.draws import draw_task
    from validation.diagnosis import fit_hypothesis
    from validation.engine import NONE, Problem
    from validation.pipeline import ORACLE, TaskContext
    from validation.realise import realisation
    from validation.validate import _chord, _hyp_sigma
    from validation.validate_f1 import _must

    slot = next(s for s in slot_table("dev", PUBLIC_SEED) if s.task_id == "ops-f1-003")
    task = draw_task(slot, PUBLIC_SEED, "dev", 0)
    assert task.hist.avg_s == 900
    ctx = TaskContext(task, must=_must(task))
    ctx.model(ORACLE).f1 = {"target": task.f1["target"]}
    ctx.setup_input_noise(ORACLE, NONE)
    model, obs = ctx.prepare(ORACLE, None)
    t0 = float(ctx.t_int[0])
    pr, fit = fit_hypothesis(model, obs, NONE, "oracle", t0, task.t_end)
    sig_a = _hyp_sigma(pr)
    red = []
    for k in range(1, 5):
        data, mask = realisation(task, k)
        m, o = ctx.prepare(ORACLE, k, data, mask)
        f = _chord(Problem(m, NONE, o, "oracle", t0, task.t_end), fit.theta, fit.J, sig_a, cold=False)
        red.append(f.chi2 / f.dof)
    assert all(0.9 <= r <= 1.1 for r in red), red


# ------------------------------------------------------------------------------------------ 3. transmitter range


def test_clip_bias_matches_a_simulated_clip():
    from validation.realise import clip_bias

    rng = np.random.default_rng(3)
    for a, s in ((0.0, 1.0), (2.5, 1.0), (4.0, 0.5), (10.0, 0.0)):
        x = np.clip(a + s * rng.standard_normal(2_000_000), -1.0, 3.0)
        assert float(clip_bias(np.array([a]), np.array([s]), -1.0, 3.0)[0]) == pytest.approx(x.mean() - a, abs=3e-3)
    assert float(clip_bias(np.array([0.0]), np.array([0.1]), -1.0, 3.0)[0]) == pytest.approx(0.0, abs=1e-12)


def _range_task(values, span, kind="flow"):
    from opsim.sensors import SensorSpec

    spec = SensorSpec(tag="FT", kind=kind, signal="Q1", span=span)
    real = SimpleNamespace(sigma_1min=lambda v: 0.0015 * np.abs(np.asarray(v, float)))
    v = np.asarray(values, float)
    return SimpleNamespace(sensors=(spec,), sensor_reals={"FT": real},
                           _exports=dict(t=np.arange(v.size) * 60.0, avg=60, true={"FT": v}, asimov={"FT": v}))


def test_the_range_rule_rejects_clipped_readings_and_keeps_readings_inside():
    from validation.realise import transmitter_range

    inside = np.full(600, 700.0)
    assert transmitter_range(_range_task(inside, (0.0, 800.0))) == []
    over = inside.copy()
    over[:100] = 900.0  # beyond the clip at 825 on a 0-800 span (F3/G-epa acceptance draw 54)
    got = transmitter_range(_range_task(over, (0.0, 800.0)))
    assert len(got) == 1 and got[0].startswith("FT (Q1, span 0-800)")
    # only the evaluation samples count: the same readings outside the steady bins do not reject
    assert transmitter_range(_range_task(over, (0.0, 800.0)), idx=np.arange(100, 600)) == []


@pytest.mark.parametrize("cell,k,rejected", [(("F3", "G-epa"), 54, True), (("F3", "G-epa"), 14, False)])
def test_the_range_rule_on_acceptance_draws(cell, k, rejected):
    """F3/G-epa 54 (flows clipped at 825 m3/h for 18 % of the record; the truth fit's median reduced chi2 was 505)
    is rejected; F3/G-epa 14 (no reading near a clip) passes."""
    from generators.cells import PUBLIC_SEED
    from generators.draws import accept_slot, draw_task
    from validation.pipeline import TaskContext
    from validation.realise import transmitter_range

    task = draw_task(accept_slot(cell, k), PUBLIC_SEED, "accept", 0)
    got = transmitter_range(task, TaskContext(task).bins.eval_idx)
    assert bool(got) == rejected, got


def test_old_passing_screens_are_rechecked_before_the_subsample(tmp_path, monkeypatch):
    import generators.accept as A

    cell = ("F3", "G-epa")
    d = A.cell_dir(str(tmp_path), cell)
    os.makedirs(d)
    for k in range(4):
        A._write(os.path.join(d, f"screen_{k:03d}.json"), dict(k=k, passed=k != 3, rejections=[]))
    calls = []

    def fake_recheck(rt, c, k, work, prio, log=print):
        calls.append(k)
        rec = A.read_json(os.path.join(d, f"screen_{k:03d}.json"))
        rec.update(range_checked=True, passed=k != 1, rejections=[] if k != 1 else [("transmitter_range", "g", "x")])
        A._write(os.path.join(d, f"screen_{k:03d}.json"), rec)
        return rec

    ran = []
    monkeypatch.setattr(A, "range_recheck", fake_recheck)
    monkeypatch.setattr(A, "full_draw", lambda rt, c, k, work, prio, log=print: ran.append(k))
    units = A.accept_units(str(tmp_path), full_cells=[cell], n=4, n_sub=20, log=lambda *a: None)
    assert len(units) == 1
    units[0].fn(None, (1, 0), lambda *a: None)
    assert sorted(calls) == [0, 1, 2] and sorted(ran) == [0, 2]


def test_range_recheck_records_the_rule_in_the_screen(tmp_path, monkeypatch):
    import generators.accept as A

    cell = ("F3", "G-epa")
    d = A.cell_dir(str(tmp_path), cell)
    os.makedirs(d)
    for k in (54, 14, 7):
        A._write(os.path.join(d, f"screen_{k:03d}.json"), dict(k=k, passed=k != 7, rejections=[]))

    class RT:
        def call(self, fn, *args, prio=None):
            assert fn is A.job_range_accept
            return ["FT-101 (Q1, span 0-800): chi2 1.68e+06"] if args[1] == 54 else []

    for k in (54, 14, 7):
        A.range_recheck(RT(), cell, k, str(tmp_path), (1, 0, k), log=lambda *a: None)
    r54, r14, r7 = (A.read_json(os.path.join(d, f"screen_{k:03d}.json")) for k in (54, 14, 7))
    assert not r54["passed"] and r54["rejections"][0][0] == "transmitter_range" and r54["range_checked"]
    assert r14["passed"] and r14["range_checked"] and "range_checked" not in r7


# ------------------------------------------------------------------------------------------ 5. resume robustness


def test_a_torn_attempt_log_line_is_skipped_and_the_next_record_starts_a_new_line(tmp_path):
    from generators.devset import _log, _read_log, closed_attempts

    p = str(tmp_path / "ops-f4-003.attempts.jsonl")
    _log(p, dict(task_id="ops-f4-003", attempt=3, status="rejected"))
    with open(p, "a", encoding="utf-8") as fh:
        fh.write('{"task_id": "ops-f4-003", "attempt": 4, "status": "rej')  # a kill during the write
    assert [r["attempt"] for r in _read_log(p)] == [3]
    _log(p, dict(task_id="ops-f4-003", attempt=5, status="rejected"))
    assert [r["attempt"] for r in _read_log(p)] == [3, 5]
    assert closed_attempts(_read_log(p)) == {3, 5}
    # a later 'superseded' record reopens an attempt; an accepted one is not closed
    _log(p, dict(task_id="ops-f4-003", attempt=3, status="superseded", note="fixed code"))
    _log(p, dict(task_id="ops-f4-003", attempt=6, status="accepted"))
    assert closed_attempts(_read_log(p)) == {5}


def test_truth_screen_and_full_files_are_written_atomically(tmp_path):
    from generators.truthfile import dump, read_json

    p = str(tmp_path / "t.truth.json")
    dump(p, {"a": 1})
    with pytest.raises(TypeError):
        dump(p, {"a": object()})  # fails while serialising: the old file stays whole
    assert read_json(p) == {"a": 1}
    assert not [f for f in os.listdir(tmp_path) if f != "t.truth.json"]
    with open(p, "w", encoding="utf-8") as fh:
        fh.write('{"a": ')  # a torn file from before the writes were atomic reads as missing
    assert read_json(p) is None


def test_acceptance_files_torn_by_a_kill_count_as_missing(tmp_path):
    import generators.accept as A

    cell = ("F3", "G-ind")
    d = A.cell_dir(str(tmp_path), cell)
    os.makedirs(d)
    A._write(os.path.join(d, "screen_000.json"), dict(k=0, passed=True))
    with open(os.path.join(d, "screen_001.json"), "w", encoding="utf-8") as fh:
        fh.write('{"k": 1, "pass')
    screens, full = A.load(str(tmp_path), cell)
    assert list(screens) == [0] and full == {}


def test_rows_appended_after_a_torn_fragment_are_readable(tmp_path):
    from validation.seqval import Checkpoint

    ck = Checkpoint(str(tmp_path / "c"))
    ck.append_rows([dict(k=1, est="oracle", res={"x": 1})])
    with open(ck.file(ck.ROWS), "a", encoding="utf-8") as fh:
        fh.write('{"k": 2, "est": "ora')
    ck.append_rows([dict(k=2, est="oracle", res={"x": 2}), dict(k=2, est="R-a", res={"x": 3})])
    assert [(r["k"], r["est"]) for r in ck.rows()] == [(1, "oracle"), (2, "oracle"), (2, "R-a")]


# ------------------------------------------------------------------------------------------ 6. code hash


def test_the_code_hash_covers_seqval_and_the_library_versions(monkeypatch):
    import validation.seqval as S

    assert "validation/seqval.py" not in S._NOT_HASHED
    lib = S.library_versions()
    assert set(lib) == {"python", "numpy", "scipy", "pandas", "wntr"} and lib["numpy"] == np.__version__
    h0 = S.code_hash()
    monkeypatch.setattr(S, "library_versions", lambda: dict(lib, numpy="0.0.0"))
    assert S.code_hash() != h0


def test_the_deadband_cache_is_named_by_the_code_that_computes_it(monkeypatch):
    import validation.bins as B

    p0 = B.deadband_cache_path()
    assert os.path.basename(p0).startswith("deadband-") and p0.endswith(".json")
    B.deadband_cache_path.cache_clear()
    monkeypatch.setattr(np, "__version__", "0.0.0")
    try:
        assert B.deadband_cache_path() != p0
    finally:
        B.deadband_cache_path.cache_clear()


# ------------------------------------------------------------------------------------------ 7. estimator errors


def _remote(e):
    from concurrent.futures.process import _RemoteTraceback

    e.__cause__ = _RemoteTraceback("tb")
    return e


def test_only_numerical_failures_in_a_job_reject_a_draw():
    from concurrent.futures.process import BrokenProcessPool

    from generators.scheduler import estimator_error
    from opsim.roots import ConvergenceError
    from validation.spec import EstimatorFailure

    for e in (ConvergenceError("slip"), EstimatorFailure("no onset"), np.linalg.LinAlgError("sing"),
              FloatingPointError("x")):
        assert estimator_error(_remote(e)), e
        e.__cause__ = None
        assert not estimator_error(e), e  # raised by the driver itself: stop the unit
    for e in (ValueError("shape"), IndexError("i"), MemoryError(), RuntimeError("x"), ZeroDivisionError(),
              AssertionError(), KeyError("k"), TypeError("t"), OSError("o")):
        assert not estimator_error(_remote(e)), e
    assert not estimator_error(_remote(BrokenProcessPool("lost")))


def test_a_code_error_in_a_job_stops_the_slot_without_a_rejection(tmp_path, monkeypatch):
    """generate_slot: a ValueError from a validation job propagates (the unit stops and resumes on the next run);
    a ConvergenceError is logged as the rejection 'error' and the next attempt is drawn (here until the slot's two
    draws are used up). Since A6.15 each draw is screened and its realisation 1 written before its validation."""
    import generators.devset as D
    import generators.scheduler as Sch
    import validation.seqval as S
    from opsim.roots import ConvergenceError

    slot = SimpleNamespace(set="dev", task_id="ops-f3-099", cell=("F3", "G-epa"), stratum="single", group="x",
                           extra=None)
    task = SimpleNamespace(family="F3")

    def fake_draw(path, *a):
        with open(os.path.join(path, "task.pkl"), "wb") as fh:
            pickle.dump(task, fh)
        return dict(status="ok", faults=[])

    def fake_write(rt, ck_path, slot, set_name, bundles_root, name, k, options, prio):
        tmp = os.path.join(bundles_root, ".tmp", set_name, slot.task_id, name)
        os.makedirs(tmp, exist_ok=True)
        with open(os.path.join(tmp, "task.md"), "w", encoding="utf-8") as fh:
            fh.write(f"{ck_path} {k}")
        return 1, D.realisation_digest(tmp), tmp

    class RT:
        def call(self, fn, *args, prio=None):
            return fn(*args)

    monkeypatch.setattr(Sch, "job_draw", fake_draw)
    monkeypatch.setattr(D, "screen_draw", lambda *a, **k: ([], {}))
    monkeypatch.setattr(D, "write_realisation", fake_write)
    monkeypatch.setattr(D, "f3_options", lambda task: None)
    errors = [ValueError("a shape bug")]

    def fake_validate(*a, **k):
        raise _remote(errors[0])

    monkeypatch.setattr(S, "validate_draw", fake_validate)
    kw = dict(prio=(0,), n_max=50, max_draws=2, log=lambda *a: None)
    root = str(tmp_path)
    with pytest.raises(ValueError):
        D.generate_slot(RT(), slot, 1, "dev", root, root, root, **kw)
    log = os.path.join(root, "dev", "ops-f3-099.attempts.jsonl")
    assert not [r for r in D._read_log(log) if r.get("status")]  # no rejection, only the screen and r1 events
    errors[0] = ConvergenceError("slip")
    assert D.generate_slot(RT(), slot, 1, "dev", root, root, root, **kw) is False
    recs = [r for r in D._read_log(log) if r.get("status")]
    assert [(r["attempt"], r["status"], r["rejections"][0][0]) for r in recs] == [(0, "rejected", "error"),
                                                                                 (1, "rejected", "error")]
    assert sorted(os.listdir(os.path.join(root, "dev-rejected"))) == ["ops-f3-099-a0", "ops-f3-099-a1"]
    assert [r["event"] for r in D._read_log(log) if r.get("event") == "unfilled"] == ["unfilled"]


# ------------------------------------------------------------------------------------------ 1. slow: skip rule


@pytest.mark.slow
def test_the_skip_rule_changes_no_verdict_against_fitting_everything():
    """On realisations of an F3 draw (default: acceptance draw F3/G-epa 14, whose check_valve_passing sits at Asimov
    Delta chi2 309.5 and eight sensor-fault and strainer hypotheses at 1,900-4,900), the oracle with the skip rule and
    the oracle refitting every hypothesis on every realisation give the same verdicts, and every hypothesis the rule
    skipped came no closer than 100 to the best fit in the full run. Report: work/profile/skip_<draw>.json."""
    from generators.cells import PUBLIC_SEED
    from generators.draws import accept_slot, draw_task
    from validation import validate as V

    draw = os.environ.get("SKIP_DRAW", "F3/G-epa:14")
    n_real = int(os.environ.get("SKIP_N", "6"))
    procs = int(os.environ.get("SKIP_PROCS", "6"))
    cell, k = draw.split(":")
    task = draw_task(accept_slot(tuple(cell.split("/")), int(k)), PUBLIC_SEED, "accept", 0)
    full = V.validate_f3(task, n_real=n_real, estimators=("oracle",), processes=procs, log=lambda *a: None, skip=False)
    ruled = V.validate_f3(task, n_real=n_real, estimators=("oracle",), processes=procs, log=lambda *a: None)
    vf = {int(k): v for k, v in full.info["verdicts"]["oracle"].items()}
    vr = {int(k): v for k, v in ruled.info["verdicts"]["oracle"].items()}
    closest = {}
    for kk, per in ruled.info["chi2"]["oracle"].items():
        fper = full.info["chi2"]["oracle"][kk]
        best = min(v[0] for v in fper.values())
        for lab, (c2, _) in per.items():
            if not np.isfinite(c2):  # skipped on this realisation
                closest[lab] = min(closest.get(lab, np.inf), fper[lab][0] - best)
    os.makedirs("work/profile", exist_ok=True)
    with open(f"work/profile/skip_{draw.replace('/', '_').replace(':', '_k')}.json", "w", encoding="utf-8") as fh:
        json.dump(dict(draw=draw, n_real=n_real, asimov=full.info["asimov"], closest_skipped=closest,
                       verdicts_full=vf, verdicts_rule=vr, timing_full=full.timing, timing_rule=ruled.timing), fh,
                  indent=1, default=str)
    assert vf == vr
    assert closest and all(v > 100.0 for v in closest.values()), closest
