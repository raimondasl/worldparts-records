"""The A11 precondition diagnostics runner (research/avmin_diagnostics.py): fast stand-ins, no simulation and no real
bundle. The line format, and which diagnostics apply, are checked against precondition_read.py's own code: the copy
whose sha256 is READER_SHA256 (the reader this runner was checked against; updated with each dated revision of the
predictions file). AVMIN_PRECONDITION_READ names it (a path that is missing, or a reader with another sha256, fails
the tests); without it, a copy of that sha256 in the research repository beside this checkout is used, and the tests
that need it are skipped, and say so, when there is none (they fail instead when AVMIN_REQUIRE_READER is set). The
rest checks the expectations copied here (section 4.5)."""

from __future__ import annotations

import copy
import dataclasses
import glob
import hashlib
import importlib.util
import inspect
import json
import os
import sys
import types

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
spec = importlib.util.spec_from_file_location("avmin_diagnostics_under_test",
                                              os.path.join(ROOT, "research", "avmin_diagnostics.py"))
D = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = D
spec.loader.exec_module(D)
H = D.H

FROZEN = dict(CONT_ROUNDS=6, CONT_BUDGET_S=1200.0, BAND_ROUNDS=4, BAND_STEPS=4, BAND_BUDGET_S=900.0, rounds_max=6)


# precondition_read.py as this runner was checked against it (final-B, the owner's session's reading of decision 1,
# 2026-10-18: every unconverged graded profile point is certified_reference's, graded_points; the rerun file's lines
# carry 'commit'; since ebaaee27...): update with each dated revision of the predictions file, whose 'Files' list
# gives the same sha256
READER_SHA256 = "d0165a4f0bd245d5fdc728022324e5e021319283801eeed76ea28fb04dc6e6fe"


def _sha256(path):
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def _reader_path():
    """AVMIN_PRECONDITION_READ (which must exist), else a copy of READER_SHA256 in the research repository, or None."""
    p = os.environ.get("AVMIN_PRECONDITION_READ")
    if p:
        assert os.path.isfile(p), f"AVMIN_PRECONDITION_READ={p}: no such file"
        return p
    hits = sorted(glob.glob(os.path.join(os.path.dirname(os.path.dirname(ROOT)), "reports", "opsbench", "pilots",
                                         "predictions-avmin-h3b-calibration*", "precondition_read.py")))
    hits = [h for h in hits if _sha256(h) == READER_SHA256]
    return hits[-1] if hits else None


def _reader():
    """precondition_read.py of READER_SHA256, or a skip (reported as skipped, never as passed; a failure when
    AVMIN_REQUIRE_READER is set)."""
    p = _reader_path()
    if p is None:
        msg = f"precondition_read.py of sha256 {READER_SHA256[:12]} not found (set AVMIN_PRECONDITION_READ to its path)"
        if os.environ.get("AVMIN_REQUIRE_READER"):
            pytest.fail(msg)
        pytest.skip(msg)
    assert _sha256(p) == READER_SHA256, (f"{p}: sha256 {_sha256(p)}, not the reader this runner was checked against "
                                         f"({READER_SHA256}): update READER_SHA256 with the predictions file's dated "
                                         "revision")
    s = importlib.util.spec_from_file_location("precondition_read_under_test", p)
    m = importlib.util.module_from_spec(s)
    # no __pycache__ beside the reader (its folder is the predictions file's; python -I does not stop the write)
    dont_write, sys.dont_write_bytecode = sys.dont_write_bytecode, True
    try:
        s.loader.exec_module(m)
    finally:
        sys.dont_write_bytecode = dont_write
    return m


def _frozen_values():
    from agentview.decide import band, pipeline
    from agentview.fit import expected

    return dict(CONT_ROUNDS=pipeline.CONT_ROUNDS, CONT_BUDGET_S=pipeline.CONT_BUDGET_S, BAND_ROUNDS=band.BAND_ROUNDS,
                BAND_STEPS=band.BAND_STEPS, BAND_BUDGET_S=band.BAND_BUDGET_S,
                rounds_max=inspect.signature(expected.expected_one).parameters["rounds_max"].default)


def _frozen_functions():
    from agentview.decide import pipeline
    from agentview.fit import interval

    return pipeline.continue_fits, interval.hyd_interval, interval.profile_1d


# --------------------------------------------------------------------------------------------- the overrides


def test_continued_fit_overrides_are_set_and_restored():
    assert _frozen_values() == FROZEN
    with D.overridden(D.continued_fit_overrides()) as rec:
        assert _frozen_values() == dict(FROZEN, BAND_ROUNDS=D.ROUNDS_UNCAPPED, BAND_STEPS=D.ROUNDS_UNCAPPED)
        assert {r["name"]: r["frozen"] for r in rec} == {"agentview.decide.band.BAND_ROUNDS": 4,
                                                         "agentview.decide.band.BAND_STEPS": 4}
    assert _frozen_values() == FROZEN
    with D.overridden(D.continued_fit_overrides(margin_dependent=True)) as rec:
        assert _frozen_values() == dict(FROZEN, BAND_ROUNDS=D.ROUNDS_UNCAPPED, BAND_STEPS=D.ROUNDS_UNCAPPED,
                                        rounds_max=D.ROUNDS_UNCAPPED)
        assert rec[-1]["name"] == "agentview.fit.expected.expected_one(rounds_max=)" and rec[-1]["frozen"] == 6
        assert all(r["why"] for r in rec)
    assert _frozen_values() == FROZEN
    with pytest.raises(RuntimeError), D.overridden(D.continued_fit_overrides(margin_dependent=True)):
        raise RuntimeError("inside")
    assert _frozen_values() == FROZEN
    from agentview.fit import expected

    # the other defaults of expected_one are untouched
    sig = inspect.signature(expected.expected_one).parameters
    assert (sig["max_jac"].default, sig["rounds"].default, sig["setting"].default) == (4, 2, None)


def test_the_overridden_constants_are_read_at_call_time():
    """continue_fits, the band refits and expected_one read the overridden values when called (stand-in searches)."""
    from agentview.decide import band, pipeline

    class Fit(types.SimpleNamespace):
        pass

    def search_of(chi0):
        n = {"i": 0}

        def fit(hyp, mode=None, setting=None, start=None, max_jac=None, fault_bounds=None, sensor_bounds=None,
                constraint=None, J0=None):
            n["i"] += 1
            return Fit(chi2=chi0 - n["i"], stop="budget", converged=False, projected={}, p={}, J=None, njac=4, nsim=1,
                       id="w")

        return types.SimpleNamespace(budget=100.0, cpu=lambda: 0.0, stage_cpu={}, log=lambda *a: None, fit=fit,
                                     check_budget=lambda stage: None, _off_record=lambda h: None)

    def world():
        return Fit(id="w", converged=False, stop="budget", chi2=50.0, njac=4, bounds=({}, {}), hyp=None, mode="full",
                   constraint="free", p={}, J=None, projected={})

    s = search_of(50.0)
    out, rec = pipeline.continue_fits(s, [world()], "documented")
    assert (rec["rounds_max"], len(rec["worlds"][0]["rounds"]), rec["worlds"][0]["ended"]) == (6, 6, "rounds")
    small = [D.Override("agentview.decide.pipeline", "CONT_ROUNDS", 3, "test"),
             D.Override("agentview.decide.pipeline", "CONT_BUDGET_S", 77.0, "test")]
    with D.overridden(small):
        s = search_of(50.0)
        out, rec = pipeline.continue_fits(s, [world()], "documented")
    assert (rec["rounds_max"], rec["allowance_cpu_s"], len(rec["worlds"][0]["rounds"])) == (3, 77.0, 3)
    assert s.budget == pytest.approx(100.0, abs=1.0)  # given back: the later stages keep their budget
    rounds = []
    band._band_start(search_of(80.0), Fit(hyp=None, constraint="free"), {}, "own", "full", {}, {}, rounds)
    assert len(rounds) == 4
    with D.overridden([D.Override("agentview.decide.band", "BAND_ROUNDS", 7, "test")]):
        rounds = []
        band._band_start(search_of(80.0), Fit(hyp=None, constraint="free"), {}, "own", "full", {}, {}, rounds)
    assert len(rounds) == 7 and band.BAND_ROUNDS == 4


def test_a_default_argument_override_keeps_the_other_defaults():
    m = types.ModuleType("fake_mod_diag")

    def f(a, b=1, c=2, *, d=3):
        return a, b, c, d

    m.f = f
    sys.modules["fake_mod_diag"] = m
    try:
        with D.overridden([D.Override("fake_mod_diag", "f", 20, "t", param="c"),
                           D.Override("fake_mod_diag", "f", 30, "t", param="d")]):
            assert f(0) == (0, 1, 20, 30)
        assert f(0) == (0, 1, 2, 3)
    finally:
        del sys.modules["fake_mod_diag"]


# ------------------------------------------------------------------------ continued_fit's account (K9)


class _Fit(types.SimpleNamespace):
    pass


def _clock_search(budget=2700.0, t0=100.0, per_fit=5.0, converge_after=None):
    """A stand-in search on a CPU clock of its own: each fit costs ``per_fit`` CPU-s; world w converges on its
    converge_after[w]-th continued round."""
    from agentview.errors import BudgetExceeded

    clock = dict(t=t0)
    n = {}

    def fit(hyp, mode=None, setting=None, start=None, max_jac=None, fault_bounds=None, sensor_bounds=None,
            constraint=None, J0=None):
        clock["t"] += per_fit
        n[hyp] = n.get(hyp, 0) + 1
        conv = n[hyp] >= (converge_after or {}).get(hyp, 10 ** 9)
        return _Fit(id=hyp, chi2=100.0 - n[hyp], stop="converged" if conv else "budget", converged=conv, projected={},
                    p={}, J=None, njac=4, nsim=1)

    s = types.SimpleNamespace(budget=budget, stage_cpu={}, log=lambda *a: None, fit=fit, clock=clock, n=n)
    s.cpu = lambda: clock["t"]

    def check_budget(stage):
        if s.cpu() > s.budget:
            raise BudgetExceeded(f"CPU budget {s.budget:.0f} s exceeded during {stage}")

    s.check_budget = check_budget
    return s


def _cworld(wid):
    return _Fit(id=wid, converged=False, stop="budget", chi2=100.0, njac=4, bounds=({}, {}), hyp=wid, mode="full",
                constraint="free", p={}, J=None, projected={})


def test_continued_fit_is_one_account_from_the_end_of_the_replay():
    """The cap is one CPU account that starts where the replay ends: the frozen continuation, a world at a time, stops
    at its end (not at the decide's budget plus an allowance), and the later stages and the band check draw on it."""
    from agentview.decide import band, pipeline

    frozen = _frozen_functions()
    s = _clock_search(budget=2700.0, t0=100.0, per_fit=5.0)
    ext = D.ContinuedFit(["B"], cap=60.0)
    with ext.installed():
        assert pipeline.continue_fits == ext.continue_fits
        out, rec = pipeline.continue_fits(s, [_cworld("C1"), _cworld("B"), _cworld("C2")], "documented")
        assert band.BAND_BUDGET_S == 0.0 and pipeline.CONT_ROUNDS == 6  # the band check draws on the account
        assert s.budget == 160.0  # the stages after the continuation: what is left of the account
    assert _frozen_values() == FROZEN and _frozen_functions() == frozen
    w = {x["id"]: x for x in rec["worlds"]}
    # C1, not a world the outcome rests on, keeps its frozen 6 rounds; B goes on until the account ends at 160
    assert (len(w["C1"]["rounds"]), w["C1"]["ended"], w["C1"]["named"], w["C1"]["rounds_max"]) == (6, "rounds", False,
                                                                                                     6)
    assert (w["B"]["ended"], w["B"]["named"], w["B"]["rounds_max"]) == ("allowance", True, D.ROUNDS_UNCAPPED)
    assert s.clock["t"] <= 160.0 + 5.0 and len(w["B"]["rounds"]) == 7  # 130 -> 165: the account's end, one fit over
    assert rec["not_reached"] == ["C2"] and rec["allowance_ran_out"] is True
    assert (rec["rounds_max"], rec["rounds_max_named"], rec["named"]) == (6, D.ROUNDS_UNCAPPED, ["B"])
    acct = ext.account
    assert (acct["start_cpu_s"], acct["end_cpu_s"], acct["cap_cpu_s"], acct["decide_budget_cpu_s"]) == (100.0, 160.0,
                                                                                                         60.0, 2700.0)
    assert [c["id"] for c in acct["calls"]] == ["C1", "B"] and rec["account"]["end_cpu_s"] == 160.0
    # a world that converges ends there; the account is not used up
    s = _clock_search(converge_after=dict(B=3))
    ext = D.ContinuedFit(["B"], cap=2700.0)
    with ext.installed():
        _, rec = pipeline.continue_fits(s, [_cworld("B"), _cworld("C1")], "documented")
    w = {x["id"]: x for x in rec["worlds"]}
    assert (w["B"]["ended"], len(w["B"]["rounds"]), w["C1"]["ended"], rec["not_reached"]) == ("converged", 3, "rounds",
                                                                                              [])
    # no budget-stopped world: the frozen record of an empty stage, and the account all the same
    s = _clock_search()
    ext = D.ContinuedFit([], cap=2700.0)
    with ext.installed():
        _, rec = pipeline.continue_fits(s, [_Fit(id="A", converged=True, stop="converged")], "documented")
    assert rec["worlds"] == [] and s.budget == 2800.0 and ext.account["calls"] == []


# ----------------------------------------------------------------------------------- draws, caps and refusals


@pytest.mark.parametrize("item_id,dev,ok", [
    ("cal/k13502", False, True), ("cal/k13999", False, True), ("cal/k13499", False, False),
    ("cal/k14000", False, False), ("cal/k9999", False, False), ("new/k13104", False, False),
    ("cal/k13502", True, False), ("new/k13062", True, True), ("new/k13121", True, True),
    ("new/k13122", True, False), ("new/k13061", True, False), ("new/k13600", True, False), ("k13502", False, False),
    ("dev/k13104", True, False)])
def test_draws_outside_the_allowed_blocks_are_refused(item_id, dev, ok):
    if ok:
        assert D.check_id(item_id, dev) == int(item_id.split("k")[-1])
    else:
        with pytest.raises(D.Refused):
            D.check_id(item_id, dev)


def test_names_caps_and_the_doubled_rerun():
    assert D.check_name("dev-a6", dev=True) == "dev-a6"
    for name, dev in (("a6", True), ("dev-a6", False), ("a b", False), ("../x", False)):
        with pytest.raises(D.Refused):
            D.check_name(name, dev)
    assert [D.cap_s(d, 1) for d in D.DIAGNOSTICS] == [2700.0, 900.0, 2700.0]
    assert [D.cap_s(d, 2) for d in D.DIAGNOSTICS] == [5400.0, 1800.0, 5400.0]
    for bad in (("continued_fit", 3), ("continued_fit", 0), ("other", 1)):
        with pytest.raises(D.Refused):
            D.cap_s(*bad)


def test_the_calibration_options_and_budget_are_read_from_the_record():
    row = dict(command="py.exe -P -m agentview decide D:/t/b --gold D:/t/g/gold.json --scope F3/G-ind --out D:/t/out "
                       "--magnitude-interval on --t-fit 1.5 --pairs auto --budget-cpu-s 2700 --short-singles off")
    assert D.calibration_options(row) == (["--magnitude-interval", "on", "--short-singles", "off"], "F3/G-ind")
    assert D.calibration_options(dict(command="py -m agentview decide b --gold g --scope F3/G-ind --out o")) == (
        [], "F3/G-ind")
    with pytest.raises(D.Refused):
        D.calibration_options(dict(command=None))
    assert D.record_budget(dict(budget_cpu_s=3000.0), row) == 3000.0
    assert D.record_budget({}, row) == 2700.0 and D.record_budget({}, dict(command="x --budget-cpu-s 1800")) == 1800.0
    assert D.record_budget({}, dict(command="x")) == 2700.0


def test_outputs_stay_inside_the_data_root(tmp_path, monkeypatch):
    data = str(tmp_path / "avmin").replace("\\", "/")
    monkeypatch.setattr(H, "DATA", data)
    assert D.under_data(data + "/jobs/x.json").endswith("/avmin/jobs/x.json")
    assert D.under_data(data) == data
    for bad in (data + "-old/x.json", str(tmp_path / "x.json"), data + "/../x.json"):
        with pytest.raises(D.Refused):
            D.under_data(bad)


# ------------------------------------------------------------------------------------------ status rules


def _cf(*worlds, not_reached=(), allowance=False):
    return dict(worlds=list(worlds), not_reached=list(not_reached), allowance_ran_out=allowance)


def _rec(decision="REJECT", reasons=("R2b",), best=None, cf=None, band=None, exp=None, margin=None, graded=None,
         intervals=None):
    best = best or dict(id="trim@P1", converged=True, stop="converged", chi2=100.0)
    rec = dict(decision=decision, reasons=[dict(rule=r, detail="x") for r in reasons], best=best,
               primary=dict(setting="documented", reading="documented/ticket", rules="h3b: x"),
               readings={"documented/ticket": dict(graded_world=graded or dict(id=best["id"], below=0.0))},
               band_check=band or dict(status="not run"), margin=margin or dict(verdict="clear", unresolved=[]),
               magnitude_interval=dict(on=True, worlds=intervals or []))
    if cf is not None:
        rec["continued_fits"] = cf
    if exp is not None:
        rec["expected_dchi2"] = exp
    return rec


def _st(new, base=None, **kw):
    return D.status_of(D.continued_reading(new, base, **kw))


def _counted(new, base=None, **kw):
    return sorted((w["role"], w["id"], w["end"]) for w in D.continued_reading(new, base, **kw) if w["counts"])


BW = dict(id="trim@P1", converged=False, stop="budget", chi2=99.0)


def test_continued_fit_status_rests_on_the_outcomes_worlds_only():
    conv = dict(id="trim@P1", ended="converged", rounds=[{}], chi2=1.0, source_chi2=2.0, converged=True)
    # the best world converged, and no other continued world is read as unconverged (an entry without 'converged'):
    # done, whatever that world did (listed for information only)
    other = dict(id="c1", ended="allowance", rounds=[{}])
    rec = _rec(best=dict(BW, converged=True), cf=_cf(conv, other))
    assert _st(rec, base=_rec(best=BW)) == "done"
    info = [w for w in D.continued_reading(rec, _rec(best=BW)) if not w["counts"]]
    assert {(w["id"], w["end"]) for w in info} >= {("c1", "capped")}
    assert _counted(rec, _rec(best=BW)) == [("the best world", "trim@P1", "converged")]
    # the reader's definition: every continued fit that did not converge and every world not reached counts (the
    # re-decide's own outcome rests on them, as the class table and the margin read them)
    rec = _rec(best=dict(BW, converged=True), cf=_cf(conv, dict(other, converged=False), not_reached=["c2"]))
    assert _st(rec, base=_rec(best=BW)) == "unresolved"
    assert _counted(rec, _rec(best=BW)) == [(D.R_CONTINUED, "c1", "capped"), (D.R_NOT_REACHED, "c2", "capped"),
                                            ("the best world", "trim@P1", "converged")]
    # the best world that the account stopped, did not reach, or that stopped on its round cap: unresolved
    unconv = dict(conv, converged=False)
    for cf in (_cf(dict(unconv, ended="allowance")), _cf(not_reached=["trim@P1"]), _cf(dict(unconv, ended="rounds"))):
        assert _st(_rec(best=BW, cf=cf)) == "unresolved"
    # K5: a stall finishes; K5a (owner decision 1 of 2026-10-17): 'no decrease at a fresh Jacobian' finishes
    assert _st(_rec(best=BW, cf=_cf(dict(unconv, ended="stalled")))) == "done"
    assert _st(_rec(best=BW, cf=_cf(dict(unconv, ended=D.NO_DECREASE)))) == "done"
    assert _st(_rec(best=dict(BW, stop=D.NO_DECREASE), cf=_cf())) == "done"
    # a best world the frozen code does not continue, a threshold twin: K5a, finished (unmoved)
    twin = dict(id="trim@P1[twin-sub:trim]", converged=False, stop="twin", chi2=99.0)
    assert _st(_rec(best=twin, cf=_cf())) == "done"
    assert _counted(_rec(best=twin, cf=_cf())) == [("the best world", twin["id"], D.UNMOVED)]
    # a UV world's id is its hydraulic fit's for the continuation
    assert D.hyd_id("trim@P1+uv_lamp_degraded[free]") == "trim@P1" and D.hyd_id("uv_lamp_degraded[sub]") == "none"
    uv = dict(BW, id="trim@P1+uv_lamp_degraded[free]")
    assert _st(_rec(best=uv, cf=_cf(dict(unconv, ended="allowance")))) == "unresolved"
    # an R2b REJECT does not rest on the margin: an EN-band entry whose refit was not used, or one the round cap
    # stopped, is listed and does not count
    ent = dict(id="c", kind="upper bound", dchi2=1.0, rounds=6, note="refit not used: it left the class")
    rec = _rec(best=dict(BW, converged=True), cf=_cf(conv), exp=dict(entries=[ent, dict(ent, id="d", note="x")]))
    assert _st(rec, base=_rec(best=BW)) == "done"


def test_band_check_and_margin_status_rules():
    r = lambda start, *xs: [dict(start=start, chi2=c, stop=s, converged=cv, stalled=st, projected=None)  # noqa: E731
                            for c, s, cv, st in xs]
    stalled = dict(id="t", rounds=r("own", (5.0, "budget", False, False), (4.99, "budget", False, True)))
    second = dict(id="t", rounds=r("own", (5.0, D.NO_DECREASE, False, False)) + r("centre", (4.0, "converged", True,
                                                                                               False)))
    capped = dict(id="t", rounds=r("own", *[(5.0 - i, "budget", False, False) for i in range(4)]))
    tb = dict(id="t", converged=False, stop="budget")
    band = dict(status="done", fits_status="done", refits=[stalled], best=tb)
    assert _st(_rec(band=band)) == "done"
    assert _st(_rec(band=dict(band, refits=[second]))) == "done"
    assert _st(_rec(band=dict(band, refits=[capped]))) == "unresolved"
    # another band refit, not the tight best, that the round cap stopped: counted when the record says it did not
    # converge (the reader's definition), listed only otherwise
    assert _st(_rec(band=dict(band, refits=[stalled, dict(capped, id="u")]))) == "done"
    assert _st(_rec(band=dict(band, refits=[stalled, dict(capped, id="u", converged=False)]))) == "unresolved"
    inc = dict(status="incomplete", fits_status="incomplete", refits=[], why="CPU budget 3600 s exceeded during band "
                                                                             "check")
    assert _st(_rec(decision="BAND_DEPENDENT", band=inc)) == "unresolved"
    assert _st(_rec(decision="BAND_DEPENDENT", band=dict(inc, why="after 4 steps 1 class-best world(s)"))) == \
        "unresolved"
    assert _st(_rec(decision="BAND_DEPENDENT", band=dict(inc, why="ValueError: x"))) == "failed"
    # R1 (the owner's session's reading of decision 1, 2026-10-18): the band world graded, a profile point at the band,
    # is certified_reference's at the second-answer band setting, whatever its profile's own stop: continued_fit reads
    # the tight best only. In a re-decide, the record's own point unchanged (the same id and chi2) is listed; a new
    # one waits for certified_reference inside the account (CR_PENDING: not finished without it)
    pts = [dict(at="best"), dict(at="lo", ended="inside", converged=False), dict(at="reference fit", ended="stalled")]
    iv = dict(worlds=[dict(world="t", setting="tight", magnitudes={"trim": dict(points=pts)})])
    for i in (1, 2):
        b = dict(band, intervals=iv, graded=dict(id=f"t:trim:{i}", below=1.0, converged=False, chi2=3.0))
        rec = _rec(band=b)
        assert D.resting_on(rec) == [(D.R_TIGHT, "t")]
        assert D.cr_targets(rec, "REJECT", rec["reasons"]) == [("t", "tight", "trim")]
        assert _st(rec, base=rec) == "done"  # the record's own point, unchanged: listed
        moved = _rec(band=dict(b, graded=dict(b["graded"], chi2=2.5)))
        (w,) = [x for x in D.continued_reading(moved, rec) if x["role"] == D.R_REDECIDE_POINT]
        assert (w["end"], w["counts"], w["kind"], w["setting"], w["index"]) == (D.CR_PENDING, True, D.G_BAND, "tight",
                                                                                 i)
        assert _st(moved, rec) == "failed"
    # option (a): the world R2b graded, a profile point at the EN band, is certified_reference's (owner decision 1 of
    # 2026-10-17): continued_fit does not read it
    ivp = [dict(world="trim@P1", setting="documented", magnitudes={"trim": dict(points=pts)})]
    for i in (1, 2):
        g = dict(id=f"trim@P1:trim:{i}", below=2.0, converged=False)
        r2b = _rec(graded=g, intervals=ivp)
        assert D.resting_on(r2b) == [] and D.cr_targets(r2b, "REJECT", r2b["reasons"]) == [
            ("trim@P1", "documented", "trim")]
    # R1: a MARGIN_DEPENDENT's R2 graded point is certified_reference's too (at 69bab8b it was continued_fit's, and
    # could not finish)
    for i in (1, 2):
        g = dict(id=f"trim@P1:trim:{i}", below=2.0, converged=False)
        md = _rec(decision="MARGIN_DEPENDENT", reasons=(), graded=g, intervals=ivp)
        assert D.resting_on(md) == [] and D.cr_targets(md, "MARGIN_DEPENDENT", []) == [("trim@P1", "documented",
                                                                                         "trim")]
        assert [(p["kind"], p["index"]) for p in D.graded_points(md)] == [(D.G_R2, i)]
    # a world of the record's outcome that the re-decide's no longer rests on: not needed (here an ACCEPT, no band
    # check), and a re-decide whose band check rests on another tight best
    base = _rec(best=BW, band=dict(band, refits=[capped]))
    acc = _rec(decision="ACCEPT", reasons=(), best=dict(BW, converged=True))
    assert _counted(acc, base) == [("the band check's tight best", "t", "not needed"),
                                   ("the best world", "trim@P1", "converged")]
    assert _st(acc, base) == "done"
    new = _rec(best=dict(BW, converged=True), band=dict(band, best=dict(tb, id="u"), refits=[dict(stalled, id="u")]))
    assert ("the band check's tight best", "t", "not needed") in _counted(new, base) and _st(new, base) == "done"


def test_margin_dependent_status_rules():
    ub = dict(id="c", kind="upper bound", dchi2=1.0, rounds=3, note="refit, round 3 (budget)")
    md = dict(decision="MARGIN_DEPENDENT", reasons=(), best=dict(BW, converged=True))

    def m(e):
        return dict(verdict="margin-dependent", competitor=dict(id="c", kind=e["kind"]), unresolved=["c"],
                    target=dict(id="trim@P1", converged=True))

    def rec(e):
        return _rec(exp=dict(entries=[e]), margin=m(e), **md)

    # not counted twice as unresolved; it stopped on a stop other than its budget: K5a, unmoved
    assert _counted(rec(ub)) == [("the margin's competitor", "c", D.UNMOVED)]
    assert D.status_of(D.continued_reading(rec(ub))) == "done"
    assert _st(rec(dict(ub, rounds=D.ROUNDS_UNCAPPED))) == "unresolved"
    assert _st(rec(dict(ub, note="refit not used: it left the class"))) == "done"  # K5a: unmoved
    assert _st(rec(dict(ub, kind="observed", note="CPU budget: x"))) == "unresolved"
    assert _st(rec(dict(ub, kind="observed", note="ValueError: x"))) == "failed"
    # the re-decide's entry resolved, or beyond ln 10, or an upper bound at or below power 0.10: done
    base = rec(ub)
    for e in (dict(ub, kind="converged"), dict(ub, dchi2=9.0), dict(ub, dchi2=0.05)):
        assert _st(_rec(exp=dict(entries=[e]), **dict(md, decision="REJECT", reasons=("R3",))), base) == "done"
    # a margin-dependent outcome of the re-decide where the record's was a REJECT: its rounds were not raised
    base = _rec(best=BW, cf=_cf(dict(id="trim@P1", ended="converged", rounds=[{}])))
    new = rec(dict(ub, rounds=6))
    assert _st(new, base, base_outcome=("REJECT", base["reasons"])) == "failed"
    assert _st(new, base, base_outcome=("MARGIN_DEPENDENT", []), exp_raised=True) == "done"
    # the margin's target that did not converge: a full-pass world
    tgt = _rec(decision="MARGIN_DEPENDENT", reasons=(), best=BW, margin=dict(verdict="margin-dependent",
                                                                             target=dict(BW), unresolved=[]),
               cf=_cf(dict(id="trim@P1", ended="allowance", rounds=[{}])))
    assert _counted(tgt) == [("the margin's target", "trim@P1", "capped")]


def test_budget_cuts_of_the_later_stages_are_capped():
    """A magnitude interval, an expected table or the band check the CPU budget cut: the account ran out before the
    stages after the continuation finished (unresolved, so attempt 2 runs with the cap doubled)."""
    conv = _cf(dict(id="trim@P1", ended="converged", rounds=[{}]))
    new = _rec(decision="ACCEPT", reasons=(), best=dict(BW, converged=True), cf=conv)
    base = _rec(best=BW, reasons=("R2m",))
    assert _st(new, base) == "done"
    cut = dict(world="trim@P1", setting="documented", magnitudes={"trim": dict(kind="error", budget=True,
                                                                               error="BudgetExceeded: CPU budget")})
    new_cut = copy.deepcopy(new)
    new_cut["magnitude_interval"]["worlds"] = [cut]
    assert _st(new_cut, base) == "unresolved"
    assert ("magnitude interval (EN 50160 band)", "trim@P1:trim@documented", "capped") in _counted(new_cut, base)
    new_exp = dict(copy.deepcopy(new), expected_dchi2=dict(budget=True, entries=[]))
    assert _st(new_exp, base) == "unresolved"
    failed_iv = copy.deepcopy(new)  # an interval a failure (not the budget) left without points: graded as build 4
    failed_iv["magnitude_interval"]["worlds"] = [dict(cut, magnitudes={"trim": dict(kind="error", error="ValueError")})]
    assert _st(failed_iv, base) == "done"
    assert [w["id"] for w in D.stage_cuts(_rec(band=dict(status="incomplete", fits_status="incomplete",
                                                         why="CPU budget 3600 s exceeded during band check")))] == [
        "band check (fits)"]


def test_the_decide_status_and_pairs_all():
    assert D.decide_status(None)[0] == "failed"
    assert D.decide_status(dict(decision="ERROR", reasons=[dict(rule="ERROR", detail="x")]))[0] == "failed"
    assert D.decide_status(dict(decision="REJECT", reasons=[dict(rule="R4", detail="x")]))[0] == "unresolved"
    assert D.decide_status(dict(decision="REJECT", reasons=[dict(rule="R0", detail="x")]))[0] == "failed"
    assert D.decide_status(dict(decision="ACCEPT", reasons=[]))[0] is None
    base = _rec()
    base.update(pairs_option="auto", budget_cpu_s=2700.0, gold=dict(label="no_fault", faults=[]))
    row = dict(command="py -m agentview decide b --gold g --scope F3/G-ind --out o --short-singles on")
    seen = []
    cut = dict(decision="ACCEPT", reasons=[], best=dict(id="x", converged=True),
               magnitude_interval=dict(worlds=[dict(world="x", setting="documented",
                                                    magnitudes={"trim": dict(kind="error", budget=True)})]))
    for attempt, rec, want in ((1, dict(decision="ACCEPT", reasons=[], best=dict(id="x", converged=True)), "done"),
                               (2, dict(decision="REJECT", reasons=[dict(rule="R4", detail="b")]), "unresolved"),
                               (1, dict(decision="ERROR", reasons=[dict(rule="ERROR", detail="e")]), "failed"),
                               (1, None, "failed"), (1, cut, "unresolved")):
        def run_avmin(item, out, extra, rec=rec):
            seen.append(list(extra))
            return rec, 1.0, "cmd", 0

        res = D.run_diagnostic("pairs_all", attempt, base, row, "r1", "out", 1.25, "tag", run_avmin=run_avmin)
        assert res["status"] == want
    assert seen[0] == ["--short-singles", "on", "--pairs", "all", "--t-fit", "1.25", "--budget-cpu-s", "2700.0"]
    assert seen[1][-1] == "5400.0"
    assert "cut a later stage" in res["note"]


# ---------------------------------------------------------------------------------------------- the replay


def _replay_base():
    hyp = [dict(id="none", mode="full", setting="documented", stop="converged", converged=True, njac=3, chi2=200.0),
           dict(id="w", mode="full", setting="documented", stop="budget", converged=False, njac=4, chi2=120.0)]
    rnd = dict(id="w", mode="full", setting="documented", stop="budget", converged=False, njac=4, chi2=110.0)
    twin = dict(id="w[twin]", mode="full", setting="documented", stop="twin", converged=False, njac=0, chi2=115.0)
    base = dict(bundle_sha256={"a": "1"}, settings=["documented"], speedups={}, pairs_option="auto",
                magnitude_interval=dict(on=True), gold=dict(label="no_fault", faults=[], magnitudes={}),
                hypotheses=hyp + [rnd, twin],
                continued_fits=dict(worlds=[dict(id="w", ended="rounds", rounds=[dict(round=1, chi2=110.0,
                                                                                       stop="budget")])]))
    return base, hyp, rnd, twin


def test_the_replay_check():
    base, hyp, rnd, twin = _replay_base()
    new = copy.deepcopy(base)
    assert D.replay_check(base, new) == []
    rnd2 = dict(rnd, chi2=105.0, stop="converged", converged=True)
    new["hypotheses"] = hyp + [rnd, rnd2, twin]
    new["continued_fits"]["worlds"][0].update(ended="converged", rounds=[dict(round=1, chi2=110.0, stop="budget"),
                                                                          dict(round=2, chi2=105.0, stop="converged")])
    assert D.replay_check(base, new, go_on={"w"}) == []
    assert D.replay_check(base, new, go_on=True) == []
    assert D.replay_check(base, new)  # a world not continued by the diagnostic must end as the record's
    assert D.replay_check(base, new, go_on={"other"})
    bad = copy.deepcopy(new)
    bad["hypotheses"][1]["chi2"] = 120.5
    assert any("fit 1" in d for d in D.replay_check(base, bad, go_on={"w"}))
    bad = copy.deepcopy(new)
    bad["continued_fits"]["worlds"][0]["rounds"][0]["chi2"] = 111.0
    assert D.replay_check(base, bad, go_on={"w"})
    bad = copy.deepcopy(new)
    bad["gold"]["label"] = "identified"
    assert D.replay_check(base, bad, go_on={"w"})
    # a record the continuation stopped on convergence: the re-decide must end it the same way
    base2 = copy.deepcopy(base)
    base2["continued_fits"]["worlds"][0]["ended"] = "converged"
    assert D.replay_check(base2, new, go_on={"w"})
    bad = copy.deepcopy(new)
    del bad["continued_fits"]["worlds"][0]
    assert any("not continued" in d for d in D.replay_check(base, bad, go_on={"w"}))


def test_the_replay_check_counts_the_records_trailing_twins():
    """An A6 record has no continuation: its twins follow the full pass, and the re-decide's continuation rounds come
    before its twins. The fits compared are the record's before its twins."""
    base, hyp, rnd, twin = _replay_base()
    a6 = dict(base, hypotheses=hyp + [twin])
    del a6["continued_fits"]
    new = dict(copy.deepcopy(a6), hypotheses=hyp + [rnd, dict(rnd, chi2=105.0), twin],
               continued_fits=dict(worlds=[dict(id="w", ended="converged", rounds=[{}, {}])]))
    assert D.replay_check(a6, new, go_on={"w"}) == []
    two = dict(a6, hypotheses=hyp + [twin, dict(twin, id="none[twin]")])
    new2 = dict(new, hypotheses=hyp + [rnd, twin, dict(twin, id="none[twin]")])
    assert D.replay_check(two, new2, go_on={"w"}) == []
    assert D.replay_check(a6, dict(new, hypotheses=[hyp[0], rnd, twin]), go_on={"w"})  # fit 1 differs


def test_the_replay_check_leaves_a_cpu_stop_to_the_status_rules():
    """Points 6 and 15 of the review: a continuation that ended on its allowance (CPU time, or the cap's account), in
    the record or in the re-decide, is compared only as far as both go and noted, not reported as a replay failure."""
    base, hyp, rnd, twin = _replay_base()
    rounds = [dict(round=i + 1, chi2=110.0 - i, stop="budget") for i in range(6)]
    base["continued_fits"] = dict(worlds=[dict(id="b", ended="rounds", rounds=rounds),
                                          dict(id="w", ended="converged", rounds=rounds)])
    base["hypotheses"] = hyp + [dict(rnd, id="b")] * 6 + [rnd] * 6 + [twin]
    # continued_fit: b (the outcome's world) goes on and uses up the account, w gets 2 rounds, or is not reached
    new = copy.deepcopy(base)
    new["continued_fits"] = dict(worlds=[dict(id="b", ended="converged", rounds=rounds + rounds[:3]),
                                         dict(id="w", ended="allowance", rounds=rounds[:2])], allowance_ran_out=True)
    notes = []
    assert D.replay_check(base, new, go_on={"b"}, notes=notes) == [] and "cpu-dependent" in notes[0]
    new["continued_fits"]["worlds"].pop()
    new["continued_fits"]["not_reached"] = ["w"]
    notes = []
    assert D.replay_check(base, new, go_on={"b"}, notes=notes) == [] and "allowance ran out before it" in notes[0]
    # certified_reference (the frozen continuation): a record world that ended on its allowance, one round apart
    base3 = copy.deepcopy(base)
    base3["continued_fits"]["worlds"][0]["ended"] = "allowance"
    new3 = copy.deepcopy(base3)
    new3["continued_fits"]["worlds"][0]["rounds"] = rounds[:5]
    notes = []
    assert D.replay_check(base3, new3, notes=notes) == [] and notes
    # but a chi2 that differs in a round both have is a replay failure all the same
    new3["continued_fits"]["worlds"][0]["rounds"] = [dict(rounds[0], chi2=99.0)] + rounds[1:5]
    assert D.replay_check(base3, new3)


# --------------------------------------------------------------------------- certified_reference's extension


@dataclasses.dataclass
class FakeHyd:
    setting: str
    mags: dict
    hyp: object
    names: list
    p: dict
    chi2: float
    J: object
    converged: bool
    stop: str


@dataclasses.dataclass
class FakeCand:
    id: str
    hyd: FakeHyd


def _interval_stand_in(ref_steps, start_chi2=100.0, second_certified=None, lookup=None):
    """A stand-in fit.interval: hyd_interval looks profile_1d up at call time, as the real one does (on ``lookup``, a
    module, when given: the real fit.interval in an end-to-end test); its reference fit falls by ``ref_steps`` a call
    and resolves when the list ends (None: it never falls). ``second_certified``: the ref_certified of a profile from a
    converged reference (default: certified). Its points: 0 the best world, 1 a held point (converged), 2 the frozen
    reference fit (unconverged unless the steps end there)."""
    mod = types.SimpleNamespace(calls=[], profiles=[], budgets=[])
    steps = list(ref_steps)

    def hyd_interval(search, cand, fi, settle=True, margin=True):
        hf = cand.hyd
        mod.profiles.append(hf.chi2)
        mod.budgets.append(search.budget)

        def solve(c, st, thr=None, prev=None):
            if c is not None:
                return st["chi"] + 1.0, dict(st), dict(mag=0.5, converged=True, resolved=True, ended="converged")
            mod.calls.append(st["chi"])
            if not steps:
                return st["chi"], dict(st), dict(converged=False, resolved=False, stop=D.NO_DECREASE)
            d = steps.pop(0)
            new = dict(st, chi=st["chi"] - (d or 0.0))
            done = not steps and d is not None
            return new["chi"], new, dict(mag=0.42, mags={"trim": 0.42, "leak": 3.0}, answer=["trim"], converged=done,
                                         resolved=done, stop="converged" if done else "budget",
                                         ended="converged" if done else "stalled", rounds=2)

        state0 = dict(chi=hf.chi2, p=dict(hf.p), J=None, names=list(hf.names))
        r = (lookup or mod).profile_1d(solve, 0.5, hf.chi2, state0, (0.0, 1.0), mag0=hf.mags.get(fi.id),
                                       ref_fit=lambda st: solve(None, st))
        cert = bool(hf.converged) if not hf.converged or second_certified is None else second_certified
        return dict(kind="exact" if hf.converged else "undecided", ref_certified=cert, W=0.21,
                    ref_at="best", points=[dict(at="best", chi2=hf.chi2)] + r)

    def profile_1d(solve, g0, chi0, state0, box, **kw):
        out = [solve(0.4, state0, chi0 + 3.84)]
        out.append(kw["ref_fit"](state0))  # the frozen reference fit: one call, which stalls
        return [dict(chi2=c) for c, _, _ in out]

    mod.hyd_interval, mod.profile_1d = hyd_interval, profile_1d
    return mod


def _cr_case(steps, cap=100.0, budget_error=False, second_certified=None, starts=None, error=None):
    mod = _interval_stand_in(steps, second_certified=second_certified)
    fi = types.SimpleNamespace(id="trim@P1", name="trim")
    leak = types.SimpleNamespace(id="leak@L", name="leak")
    hyd = FakeHyd(setting="documented", mags={"trim@P1": 0.3, "leak@L": 2.0},
                  hyp=types.SimpleNamespace(faults=[fi, leak]), names=["f:trim"], p={"f:trim": 0.7}, chi2=100.0,
                  J=None, converged=False, stop="budget")
    cand = FakeCand(id="trim@P1", hyd=hyd)
    search = types.SimpleNamespace(budget=50.0, cpu=lambda: 10.0)
    ext = D.CertifiedReference([("trim@P1", "documented", "trim")], cap, module=mod, starts=starts)
    if budget_error or error is not None:
        from agentview.errors import BudgetExceeded

        def boom(*a, **kw):
            raise error if error is not None else BudgetExceeded("CPU budget 150 s exceeded during magnitude intervals")

        orig = mod.profile_1d

        def profile_1d(solve, g0, chi0, state0, box, **kw):
            out = orig(solve, g0, chi0, state0, box, **kw)
            if ext._capture is not None:
                ext._capture["ref_fit"] = boom  # the continuation's next call meets the budget
            return out

        mod.profile_1d = profile_1d
    orig_h = mod.hyd_interval
    with ext.installed():
        assert mod.hyd_interval != orig_h
        if error is not None:  # the extension records the failure and lets the decide handle the exception
            with pytest.raises(type(error)):
                mod.hyd_interval(search, cand, fi)
            e, other = None, {}
        else:
            e = mod.hyd_interval(search, cand, fi)
            other = mod.hyd_interval(search, FakeCand(id="other", hyd=hyd), fi)  # not a target: the frozen function
    assert mod.hyd_interval is orig_h  # removed after the decide
    assert "certified_reference" not in other
    assert search.budget == pytest.approx(50.0, abs=1.0)  # the CPU used is given back
    return e, ext.results[0], mod


def test_certified_reference_continues_the_reference_fit_to_convergence():
    e, res, mod = _cr_case([0.01, 0.05, 0.5])
    # the frozen profile (its reference fit stalls after 0.01), then the continuation from its lowest point, two calls,
    # then the frozen profile again from the certified reference
    assert res["end"] == "converged" and len(res["calls"]) == 2
    assert mod.profiles[:2] == [100.0, pytest.approx(100.0 - 0.01 - 0.05 - 0.5)]  # then the non-target, frozen
    assert e["ref_certified"] is True and e["certified_reference"]["end"] == "converged"
    p0 = e["points"][0]
    assert p0["at"] == "reference fit" and p0["free"] and p0["certified_reference"] and p0["mags"]["leak"] == 3.0
    assert e["ref_at"] == "reference fit"
    assert res["before"]["ref_certified"] is False and res["after"]["ref_certified"] is True
    assert "after_certified" not in res


def test_certified_reference_is_one_account_of_its_cap():
    """K9: the profile from the certified reference runs on the cap's account from the end of the frozen profile
    (search.cpu() + cap), not on the decide's leftover budget plus the cap."""
    _, res, mod = _cr_case([0.01, 0.05, 0.5], cap=100.0)
    assert mod.budgets[:2] == [50.0, 110.0]  # the frozen profile at the decide's budget; the second at 10 + 100
    assert res["account"] == dict(cap_cpu_s=100.0, start_cpu_s=10.0, end_cpu_s=110.0, decide_budget_cpu_s=50.0)


def test_certified_reference_status_on_its_cap_on_a_stop_and_after():
    _, res, _ = _cr_case([0.01] * 50, cap=0.0)
    assert res["end"] == "capped" and D.status_of([res]) == "unresolved"
    # the reference fit cannot fall (no decrease from where it started): R2, K5a inside certified_reference: unmoved,
    # finished, the frozen profile stands (at 69bab8b: failed)
    e, res, _ = _cr_case([], cap=100.0)
    assert res["end"] == D.UNMOVED and D.status_of([res]) == "done" and res["fell"] == 0.0
    assert "K5a inside certified_reference" in res["why"] and "earlier calls" not in res["why"]
    assert e["ref_certified"] is False and e["certified_reference"] is res  # the frozen profile, unchanged
    _, res, _ = _cr_case([0.01] * 3, budget_error=True)
    assert res["end"] == "capped"
    # the profile from the certified reference ends on an uncertified reference again: noted (an owner question)
    _, res, _ = _cr_case([0.01, 0.05, 0.5], second_certified=False)
    assert res["end"] == "converged" and res["after_certified"] is False
    assert "after: reference not certified" in res["why"] and D.status_of([res]) == "done"


def test_certified_reference_targets_follow_the_reader():
    iv = dict(world="w", magnitudes={"trim": dict(kind="undecided", ref_certified=True),
                                     "leak": dict(kind="bounded", ref_certified=False),
                                     "air": dict(kind="exact", ref_certified=True)})
    rec = _rec(reasons=())
    rec["readings"]["documented/ticket"]["magnitude_intervals"] = iv
    r2m = [dict(rule="R2m", intervals={"trim": {}})]
    assert D.cr_targets(rec, "REJECT", r2m) == [("w", "documented", "trim")]
    r2m_none = [dict(rule="R2m")]
    assert sorted(D.cr_targets(rec, "REJECT", r2m_none)) == [("w", "documented", "leak"), ("w", "documented", "trim")]
    rec["band_check"] = dict(status="done", tight_reasons=[dict(rule="R2m")],
                             intervals_reading=dict(world="t", magnitudes={"trim": dict(kind="undecided")}))
    assert ("t", "tight", "trim") in D.cr_targets(rec, "BAND_DEPENDENT", [dict(rule="R2b")])
    assert D.cr_targets(rec, "MARGIN_DEPENDENT", []) == []


def _applicability_cases():
    """Records on which continued_fit's resting_on, cr_targets and pairs_all's rule must agree with the reader, world
    for world: one of each kind of world precondition_read.continued_fit_worlds names (its roles), and of each magnitude
    certified_reference_targets names (owner decision 1 of 2026-10-17 among them)."""
    ub = dict(id="c", kind="upper bound", dchi2=1.0)
    nr = dict(id="c1", converged=False, ended="stalled", rounds=[{}], gap=0.0)
    out = [("REJECT", ("R2b",), _rec(best=BW)), ("REJECT", ("R2b",), _rec()),
           ("BAND_DEPENDENT", ("R2b",), _rec(band=dict(status="done", best=dict(id="t", converged=False)))),
           ("BAND_DEPENDENT", ("R2b",), _rec(band=dict(status="incomplete", fits_status="incomplete", why="x"))),
           ("REJECT", ("R2b",), _rec(band=dict(status="done", best=dict(id="t", converged=True),
                                               graded=dict(id="t:trim:1", converged=False)))),
           ("REJECT", ("R2b",), _rec(graded=dict(id="trim@P1:trim:1", below=2.0, converged=False))),
           ("MARGIN_DEPENDENT", (), _rec(decision="MARGIN_DEPENDENT", reasons=(), best=BW)),
           ("MARGIN_DEPENDENT", (), _rec(decision="MARGIN_DEPENDENT", reasons=(),
                                         margin=dict(competitor=ub, unresolved=["c"], target=dict(converged=True)))),
           ("MARGIN_DEPENDENT", (), _rec(decision="MARGIN_DEPENDENT", reasons=(),
                                         margin=dict(competitor=dict(ub, kind="expected"), unresolved=["d"]))),
           ("MARGIN_DEPENDENT", (), _rec(decision="MARGIN_DEPENDENT", reasons=())),
           ("REJECT", ("R2m",), _rec(reasons=("R2m",))),
           # the review's worlds: other continued class-best worlds and worlds not reached, a skipped stage
           ("REJECT", ("R2b",), _rec(best=dict(BW, converged=True), cf=_cf(nr, dict(nr, id="c2", converged=True),
                                                                         not_reached=["c3"]))),
           ("REJECT", ("R2b",), _rec(best=BW, cf=dict(_cf(), skipped="the decide's CPU budget was already spent"))),
           ("REJECT", ("R2b",), _rec(best=dict(BW, id="trim@P1+uv_lamp_degraded[free]"),
                                     cf=_cf(dict(nr, id="trim@P1")))),
           # a MARGIN_DEPENDENT's graded point, a twin competitor, an upper-bound competitor among its unresolved
           ("MARGIN_DEPENDENT", (), _rec(decision="MARGIN_DEPENDENT", reasons=(),
                                         graded=dict(id="trim@P1:trim:1", below=2.0, converged=False))),
           ("MARGIN_DEPENDENT", (), _rec(decision="MARGIN_DEPENDENT", reasons=(),
                                         margin=dict(competitor=dict(id="c[twin-sub:leak]", kind="expected"),
                                                     unresolved=["e"]))),
           ("MARGIN_DEPENDENT", (), _rec(decision="MARGIN_DEPENDENT", reasons=(),
                                         margin=dict(competitor=ub, unresolved=["c", "e"],
                                                     target=dict(id="trim@P1", converged=False)))),
           # other band refits, the band margin, a UV tight best named once
           ("REJECT", ("R2b",), _rec(band=dict(status="done", fits_status="done",
                                               best=dict(id="t+uv_lamp_degraded[sub]", converged=False),
                                               refits=[dict(id="t", converged=False), dict(id="u", converged=False),
                                                       dict(id="v", converged=True)],
                                               margin=dict(competitor=dict(id="u", kind="upper bound"),
                                                           unresolved=["u", "w"])))),
           # owner decision 1: an R2b graded at an unconverged profile point, with an unconverged best world too, and
           # an R2b read from its reason's fields alone (no graded_world)
           ("REJECT", ("R2b",), _rec(best=BW, graded=dict(id="trim@P1:worn:3", below=0.5, converged=False))),
           ("BAND_DEPENDENT", ("R2b",), _rec(graded=dict(id="trim@P1", below=0.5, converged=False))),
           ("REJECT", ("R2b",), _rec(graded=dict(id="trim@P1:trim:2", below=0.5, converged=True))),
           # R1 (the owner's session's reading of decision 1, 2026-10-18): a MARGIN_DEPENDENT's R2 graded point beside
           # an unconverged target; the band world graded at a profile point beside an R2b's (two targets); the band
           # check grading its unconverged tight best itself (the tight best's, continued_fit); a band world graded
           # that converged
           ("MARGIN_DEPENDENT", (), _rec(decision="MARGIN_DEPENDENT", reasons=(), best=BW,
                                         graded=dict(id="trim@P1:trim:3", below=1.0, converged=False, chi2=98.0),
                                         margin=dict(target=dict(BW), unresolved=[]))),
           ("REJECT", ("R2b",), _rec(graded=dict(id="trim@P1:worn:1", below=1.0, converged=False, chi2=99.0),
                                     band=dict(status="done", fits_status="done", best=dict(id="t", converged=True),
                                               graded=dict(id="t:trim:5", of="t", below=0.3, converged=False,
                                                           chi2=4.0)))),
           ("BAND_DEPENDENT", ("R2m",), _rec(reasons=("R2m",), band=dict(
               status="incomplete", fits_status="done", best=dict(id="t", converged=False, stop="budget"),
               graded=dict(id="t", of="t", below=0.0, converged=False)))),
           ("REJECT", ("R3",), _rec(reasons=("R3",), band=dict(status="done", fits_status="done",
                                                                best=dict(id="t", converged=True),
                                                                graded=dict(id="t:trim:2", below=0.4,
                                                                            converged=True))))]
    iv = dict(world="trim@P1", magnitudes={"trim": dict(kind="undecided", ref_certified=False)})
    out[10][2]["readings"]["documented/ticket"]["magnitude_intervals"] = iv
    for _, _, rec in out[:3]:
        rec.update(pair_rule=dict(fit_pairs=True), pairs_option="auto", screened=[dict(hyp="p")])
    fields = _rec()
    fields["readings"]["documented/ticket"].pop("graded_world")
    fields["reasons"] = [dict(rule="R2b", detail="x", graded_converged=False, graded_below=1.0,
                              graded_world_id="trim@P1:trim:4")]
    out.append(("REJECT", ("R2b",), fields))
    fields2 = copy.deepcopy(fields)  # the reason's fields alone, with no graded_world_id: magnitude None
    fields2["reasons"][0].pop("graded_world_id")
    out.append(("REJECT", ("R2b",), fields2))
    return out


def _reasons_of(rec, rules):
    return rec["reasons"] if rec["reasons"] and isinstance(rec["reasons"][0], dict) and len(rec["reasons"][0]) > 2 \
        else [dict(rule=r, detail="x") for r in rules]


GP_KEYS = ("kind", "id", "world", "setting", "magnitude", "index", "chi2", "at", "stop")


def _gp(points):
    return [tuple(p.get(k) for k in GP_KEYS) for p in points]


def test_which_diagnostics_apply_matches_the_reader():
    """The reader is the definition (owner's review, 2026-10-17): resting_on gives precondition_read's
    continued_fit_worlds, world for world and role for role, cr_targets its certified_reference_targets, and
    graded_points its graded_points (the owner's session's reading of decision 1, 2026-10-18, R1)."""
    R = _reader()
    assert D.ROLES == R.ROLES and D.R_CONTINUED == R.R_CONTINUED and D.R_TWIN == R.R_TWIN
    assert D.GRADED_KINDS == R.GRADED_KINDS and D.R1_READING == R.R1_READING
    for dec, rules, rec in _applicability_cases():
        reasons = _reasons_of(rec, rules)
        app = R.applicable(rec, dec, reasons)
        assert D.resting_on(rec, dec, reasons) == R.continued_fit_worlds(rec, dec, reasons)[1], (dec, rules, app)
        assert D.cr_targets(rec, dec, reasons) == R.certified_reference_targets(rec, dec, reasons)[1], (dec, app)
        assert _gp(D.graded_points(rec, dec, reasons)) == _gp(R.graded_points(rec, dec, reasons)), (dec, app)
        assert bool(D.resting_on(rec, dec, reasons)) == ("continued_fit" in app), (dec, rules, app)
        assert bool(D.cr_targets(rec, dec, reasons)) == ("certified_reference" in app), (dec, rules, app)
        assert (D.not_applicable("pairs_all", rec, dec, reasons) == "") == ("pairs_all" in app), (dec, rules, app)
    cases = {i: (dec, _reasons_of(rec, rules), rec) for i, (dec, rules, rec) in enumerate(_applicability_cases())}
    assert len(cases) == 27
    # owner decision 1: the R2b's unconverged graded point is certified_reference's, on its magnitude, not
    # continued_fit's; the best world beside it is still continued_fit's
    dec, reasons, rec = cases[18]
    assert D.resting_on(rec, dec, reasons) == [(D.R_BEST, "trim@P1")]
    assert D.cr_targets(rec, dec, reasons) == [("trim@P1", "documented", "worn")]
    assert D.cr_starts(rec, dec, reasons) == {("trim@P1", "documented", "worn"): dict(
        point=3, chi2=None, id="trim@P1:worn:3", at=None, kind=D.G_R2B)}
    dec, reasons, rec = cases[19]  # an id that names no profile point: magnitude None, no start
    assert D.cr_targets(rec, dec, reasons) == [(None, "documented", None)] and D.cr_starts(rec, dec, reasons) == {}
    # R1: a MARGIN_DEPENDENT's R2 graded point (its unconverged target beside it is continued_fit's); the band world
    # graded at a profile point, at the second-answer band setting, beside an R2b's point; an R2b read from its
    # reason's fields alone; the band check grading its tight best itself (continued_fit's tight best, no target)
    dec, reasons, rec = cases[4]
    assert D.resting_on(rec, dec, reasons) == [] and D.cr_targets(rec, dec, reasons) == [("t", "tight", "trim")]
    dec, reasons, rec = cases[14]
    assert D.resting_on(rec, dec, reasons) == [] and D.cr_targets(rec, dec, reasons) == [
        ("trim@P1", "documented", "trim")]
    dec, reasons, rec = cases[21]
    assert D.resting_on(rec, dec, reasons) == [(D.R_TARGET, "trim@P1")]
    assert D.cr_starts(rec, dec, reasons) == {("trim@P1", "documented", "trim"): dict(
        point=3, chi2=98.0, id="trim@P1:trim:3", at=None, kind=D.G_R2)}
    dec, reasons, rec = cases[22]
    assert D.resting_on(rec, dec, reasons) == [] and D.cr_starts(rec, dec, reasons) == {
        ("trim@P1", "documented", "worn"): dict(point=1, chi2=99.0, id="trim@P1:worn:1", at=None, kind=D.G_R2B),
        ("t", "tight", "trim"): dict(point=5, chi2=4.0, id="t:trim:5", at=None, kind=D.G_BAND)}
    dec, reasons, rec = cases[23]
    assert D.resting_on(rec, dec, reasons) == [(D.R_TIGHT, "t")] and D.cr_targets(rec, dec, reasons) == []
    dec, reasons, rec = cases[24]
    assert D.resting_on(rec, dec, reasons) == [] and D.cr_targets(rec, dec, reasons) == []
    dec, reasons, rec = cases[25]
    assert D.resting_on(rec, dec, reasons) == [] and D.cr_starts(rec, dec, reasons) == {
        ("trim@P1", "documented", "trim"): dict(point=4, chi2=None, id="trim@P1:trim:4", at=None,
                                                kind=D.G_R2B_REASON)}
    dec, reasons, rec = cases[26]
    assert D.cr_targets(rec, dec, reasons) == [("trim@P1", "documented", None)]


def _random_record(rnd):
    """A record with a random mix of every field the reader's and the runner's rules read."""
    ch = rnd.choice
    dec = ch(["REJECT", "BAND_DEPENDENT", "MARGIN_DEPENDENT", "ACCEPT"])
    best = dict(id=ch(["b", "b+uv_lamp_degraded[free]", "b[twin-sub:leak]"]), converged=rnd.random() < 0.5,
                stop=ch(["budget", D.NO_DECREASE, "twin"]))
    rules = rnd.sample(["R2b", "R2m", "R1", "R3"], rnd.randint(0, 2))
    reasons = []
    for r in rules:
        x = dict(rule=r, detail="x")
        if r == "R2b" and rnd.random() < 0.4:
            x.update(graded_converged=rnd.random() < 0.5, graded_below=ch([0.0, 2.0]),
                     graded_world_id=ch(["b:trim:3", "b", None, "b+uv_lamp_degraded[free]:worn:0"]),
                     graded_stop=ch(["budget", None]))
        if r == "R2m":
            x["intervals"] = {"trim": {}}
        reasons.append(x)
    rd = {}
    if rnd.random() < 0.5:
        rd["graded_world"] = dict(id=ch(["b:trim:2", "b", "b:worn:1", None]), at="x", below=ch([0.0, 1.0]),
                                  converged=rnd.random() < 0.4, stop="budget", of=ch(["b", None]),
                                  chi2=ch([None, 97.0]))
    if rnd.random() < 0.5:
        rd["magnitude_intervals"] = dict(world="b", magnitudes={"trim": dict(kind=ch(["undecided", "bounded"]),
                                                                             ref_certified=rnd.random() < 0.5)})
    rec = dict(decision=dec, reasons=reasons, best=best, primary=dict(reading="documented/ticket"),
               readings={"documented/ticket": rd})
    if rnd.random() < 0.6:
        rec["continued_fits"] = dict(
            worlds=[dict(id=i, converged=rnd.random() < 0.4, ended=ch(["stalled", "crossed", "rounds"]),
                         rounds=[{}] * rnd.randint(0, 3), gap=ch([None, -0.5])) for i in rnd.sample(["b", "c", "d"],
                                                                                                 rnd.randint(0, 3))],
            not_reached=rnd.sample(["e", "f"], rnd.randint(0, 1)), skipped=ch([None, None, "spent"]))
    if rnd.random() < 0.6:
        rec["band_check"] = dict(
            status=ch(["done", "incomplete", "not run"]), fits_status=ch(["done", "incomplete"]), why="w",
            best=ch([{}, dict(id="t", converged=False, stop="budget"), dict(id="t+uv_lamp_degraded[sub]",
                                                                             converged=True)]),
            graded=ch([{}, dict(id="t:trim:1", converged=False), dict(id="t", converged=False),
                       dict(id="t+uv_lamp_degraded[sub]:trim:3", of="t+uv_lamp_degraded[sub]", at="y", below=0.2,
                            converged=rnd.random() < 0.3, stop="budget", chi2=ch([None, 4.5])),
                       dict(id="t:x", of="t", converged=False, below=0.1)]),
            refits=[dict(id=i, converged=rnd.random() < 0.5, stop="budget") for i in rnd.sample(["t", "u"],
                                                                                              rnd.randint(0, 2))],
            margin=ch([{}, dict(competitor=dict(id="u", kind=ch(["upper bound", "expected"])),
                                unresolved=rnd.sample(["u", "w"], rnd.randint(0, 2)))]),
            tight_reasons=ch([[], [dict(rule="R2m")]]),
            intervals_reading=dict(world="t", magnitudes={"trim": dict(kind="undecided")}))
    if rnd.random() < 0.6:
        m = dict(verdict="margin-dependent",
                 competitor=ch([{}, dict(id="c", kind="upper bound"), dict(id="c[twin-sub:x]", kind="expected"),
                                dict(id="c", kind="expected", stop="twin")]),
                 unresolved=rnd.sample(["c", "e"], rnd.randint(0, 2)))
        tg = ch([None, dict(id="b", converged=False), dict(id="b+uv_lamp_degraded[sub]", converged=True)])
        if tg is not None:
            m["target"] = tg
        rec["margin"] = m
    return rec, dec, reasons


def test_resting_on_and_cr_targets_match_the_reader_on_random_records():
    import random

    R = _reader()
    rnd = random.Random(20261017)
    kinds = set()
    for _ in range(3000):
        rec, dec, reasons = _random_record(rnd)
        assert D.resting_on(rec, dec, reasons) == R.continued_fit_worlds(rec, dec, reasons)[1], rec
        assert D.cr_targets(rec, dec, reasons) == R.certified_reference_targets(rec, dec, reasons)[1], rec
        gp = D.graded_points(rec, dec, reasons)
        assert _gp(gp) == _gp(R.graded_points(rec, dec, reasons)), rec
        kinds |= {p["kind"] for p in gp}
        # R1: no graded profile point is continued_fit's
        assert not {r for r, _ in D.resting_on(rec, dec, reasons)} & {"the world R2b graded", "the world R2 graded",
                                                                       "the band world graded"}, rec
    assert kinds == set(D.GRADED_KINDS)  # every kind of graded point was drawn


# --------------------------------------------------------------------- owner decisions 1 and 3a of 2026-10-17


def test_k5a_ends_finish_and_failures_and_caps_do_not():
    """Owner decision 1 of 2026-10-17 (K5a): a world stuck ('no decrease at a fresh Jacobian'), a crossing, a converged
    round not kept, a threshold twin, an expected delta chi2 refit whose result was not used, and an expected refit that
    stopped on such a stop finish (unmoved: done). Failures and caps do not."""
    def cont(ended, **kw):
        return _rec(best=BW, cf=_cf(dict(id="trim@P1", ended=ended, rounds=[{}], converged=False, **kw)))

    for ended in (D.NO_DECREASE, "crossed", "converged, not kept (above the lowest round)"):
        assert _counted(cont(ended)) == [(D.R_CONTINUED, "trim@P1", D.UNMOVED)] and _st(cont(ended)) == "done"
    for best in (dict(BW, stop=D.NO_DECREASE), dict(BW, id="trim@P1[twin-sub:x]", stop="twin")):
        assert _counted(_rec(best=best, cf=_cf())) == [("the best world", best["id"], D.UNMOVED)]
    tw = _rec(decision="MARGIN_DEPENDENT", reasons=(), margin=dict(competitor=dict(id="c[twin-sub:x]",
                                                                                 kind="expected"), unresolved=[]))
    assert _counted(tw) == [(D.R_TWIN, "c[twin-sub:x]", D.UNMOVED)] and _st(tw) == "done"

    def md(e, band=False):
        mm = dict(verdict="margin-dependent", competitor=dict(id="c", kind=e["kind"]), unresolved=["c"])
        if band:  # the band margin's competitor, under a REJECT
            return _rec(band=dict(status="done", fits_status="done", best=dict(id="t", converged=True), margin=mm,
                                  expected_dchi2=dict(entries=[e])))
        return _rec(decision="MARGIN_DEPENDENT", reasons=(), exp=dict(entries=[e]), margin=mm)

    ub = dict(id="c", kind="upper bound", dchi2=1.0, rounds=3, note="refit, round 3 (no decrease)")
    for band in (False, True):
        for e in (dict(ub, note="refit not used: it left the class (['leak'])"), ub):
            assert {w[2] for w in _counted(md(e, band))} == {D.UNMOVED} and _st(md(e, band)) == "done"
        # failures: an exception left the entry observed; caps: its raised round cap, the CPU budget
        assert _st(md(dict(ub, kind="observed", note="ValueError: x"), band)) == "failed"
        assert _st(md(dict(ub, rounds=D.ROUNDS_UNCAPPED), band)) == "unresolved"
        assert _st(md(dict(ub, kind="observed", note="CPU budget: x"), band)) == "unresolved"
    # the band margin's entries go on with expected_one's rounds raised (an outcome that rests on one)
    assert D.expected_raised("REJECT", D.resting_on(md(ub, True))) and not D.expected_raised("REJECT", [])
    # a band refit stuck on 'no decrease' finishes
    stuck = dict(id="u", converged=False, rounds=[dict(start="own", chi2=5.0, stop=D.NO_DECREASE, converged=False,
                                                       stalled=False, projected=None)])
    b = _rec(band=dict(status="done", fits_status="done", best=dict(id="t", converged=True), refits=[stuck]))
    assert _counted(b) == [(D.R_BAND_REFIT, "u", D.UNMOVED)] and _st(b) == "done"
    # failures do not finish: the band check's fits failed, an end this runner does not know, a world the re-decide
    # does not have
    assert _st(_rec(decision="BAND_DEPENDENT", band=dict(status="incomplete", fits_status="incomplete",
                                                         why="ValueError: x"))) == "failed"
    assert _st(cont("something else")) == "failed"
    assert _st(_rec(best=dict(BW, converged=True)), base=_rec(best=BW, cf=_cf(dict(id="c9", ended="stalled",
                                                                                  converged=False)))) == "failed"
    assert D.status_of([dict(end="odd", counts=True)]) == "failed" and D.status_of([dict(end="odd", counts=False)]) \
        == "done"
    # caps do not finish: the account, a round cap, a world not reached, a stage the CPU budget cut
    for ended in ("allowance", "rounds"):
        assert _st(cont(ended)) == "unresolved"
    assert _st(_rec(best=BW, cf=_cf(not_reached=["trim@P1"]))) == "unresolved"
    cut = _rec(best=dict(BW, converged=True))
    cut["magnitude_interval"]["worlds"] = [dict(world="trim@P1", setting="documented", magnitudes={
        "trim": dict(kind="error", budget=True, error="BudgetExceeded")})]
    assert _st(cut, base=_rec(best=BW)) == "unresolved"
    # a skipped continuation: its worlds, continued in the re-decide, count together
    skipped = _rec(best=BW, cf=dict(_cf(), skipped="the decide's CPU budget was already spent"))
    assert D.resting_on(skipped)[0] == (D.R_SKIPPED, None)
    done = _rec(best=dict(BW, converged=True), cf=_cf(dict(id="trim@P1", ended="converged", converged=True,
                                                           rounds=[{}])))
    assert _st(done, base=skipped) == "done"
    assert _st(_rec(best=BW, cf=_cf(dict(id="trim@P1", ended="allowance", converged=False, rounds=[{}]))),
               base=skipped) == "unresolved"
    assert _st(skipped, base=skipped) == "failed"  # the re-decide skipped it too: the account never reached it


def test_continued_fit_goes_on_where_the_record_skipped_and_records_a_world_the_account_did_not_reach():
    """Owner decision 3a: one account from the end of the replay. A decide whose budget was spent when its
    continuation began (the record's 'skipped') goes on in the account; a world the account cannot reach after a round
    overran it is recorded as not reached (the frozen function would have skipped it, unrecorded)."""
    from agentview.decide import pipeline

    s = _clock_search(budget=50.0, t0=100.0, per_fit=5.0, converge_after=dict(B=2))  # the budget spent at 100
    ext = D.ContinuedFit([], cap=60.0, all_named=True)
    with ext.installed():
        _, rec = pipeline.continue_fits(s, [_cworld("B"), _cworld("C")], "documented")
    w = {x["id"]: x for x in rec["worlds"]}
    assert rec.get("skipped") is None and (w["B"]["ended"], w["C"]["ended"]) == ("converged", "allowance")
    assert w["B"]["named"] and w["C"]["named"] and w["C"]["rounds_max"] == D.ROUNDS_UNCAPPED and s.budget == 160.0
    assert ext.overrides()[0]["all_named"] is True and rec["all_named"] is True
    # B converges on a round that overruns the account's end (112): C is not reached, and recorded so
    s = _clock_search(budget=2700.0, t0=100.0, per_fit=5.0, converge_after=dict(B=3))
    ext = D.ContinuedFit(["B", "C"], cap=12.0)
    with ext.installed():
        _, rec = pipeline.continue_fits(s, [_cworld("B"), _cworld("C")], "documented")
    assert [x["id"] for x in rec["worlds"]] == ["B"] and rec["worlds"][0]["ended"] == "converged"
    assert rec["not_reached"] == ["C"] and rec["allowance_ran_out"] is True
    assert D.status_of(D.continued_reading(dict(_rec(best=dict(BW, id="C")), continued_fits=rec),
                                           base=_rec(best=dict(BW, id="C")))) == "unresolved"


def test_continued_fit_continues_every_world_the_outcome_rests_on(tmp_path):
    """run_diagnostic names every full-pass world of resting_on (CONT_ROUNDS raised for each), every budget-stopped
    world when the record's continuation was skipped or the record has none (made before (B)), and raises
    expected_one's rounds on an outcome that rests on an expected delta chi2 entry (a MARGIN_DEPENDENT, or the band
    margin's)."""
    from agentview.decide import pipeline
    from agentview.fit import expected

    row = dict(command="py -m agentview decide b --gold g --scope F3/G-ind --out o")
    nr = dict(id="c1", converged=False, ended="stalled", rounds=[{}], gap=0.0)
    ub = dict(id="u", kind="upper bound", dchi2=1.0, rounds=6, note="refit, round 6 (budget)")
    cases = [
        (_rec(best=BW, cf=_cf(nr, not_reached=["c2"])), {"c1", "c2", "trim@P1"}, False, False),
        (_rec(best=BW, cf=dict(_cf(), skipped="the decide's CPU budget was already spent")), {"trim@P1"}, True, False),
        (_rec(band=dict(status="done", fits_status="done", best=dict(id="t", converged=True),
                        margin=dict(competitor=ub, unresolved=["u"]), expected_dchi2=dict(entries=[ub])), cf=_cf()),
         set(), False, True),
        (_rec(decision="MARGIN_DEPENDENT", reasons=(), best=BW, margin=dict(target=dict(BW), unresolved=[]),
              cf=_cf()), {"trim@P1"}, False, True),
        (_rec(best=BW), {"trim@P1"}, True, False)]  # a record made before (B), without continued_fits
    for base, named, all_named, raised in cases:
        base.update(gold=dict(label="no_fault", faults=[]), budget_cpu_s=2700.0, fit_check=dict(T_fit=1.25),
                    t_fit=dict(applied=1.25))
        seen = {}

        def decide_fn(r1, gold, out, argv, tag, scope, base=base, seen=seen):
            ext = pipeline.continue_fits.__self__
            seen.update(named=set(ext.named), all_named=ext.all_named,
                        rounds_max=inspect.signature(expected.expected_one).parameters["rounds_max"].default)
            pipeline.continue_fits(_clock_search(), [], "documented")
            return copy.deepcopy(base), "stand-in"

        res = D.run_diagnostic("continued_fit", 1, base, row, "r1", str(tmp_path / "o"), 1.25, "tag",
                               decide_fn=decide_fn)
        assert (seen["named"], seen["all_named"]) == (named, all_named), base
        assert seen["rounds_max"] == (D.ROUNDS_UNCAPPED if raised else 6), base
        assert res["replay"] == [] and res["status"] in D.STATUSES
    assert _frozen_values() == FROZEN


def test_an_r2b_graded_at_an_unconverged_point_gets_certified_reference_on_its_magnitude():
    """Owner decision 1 of 2026-10-17: the reference fit starts from the R2b's graded profile point (the record's
    point of that index, checked by its chi2), goes on to convergence, then the frozen profile search from the
    certified reference; a point that does not replay, or that converged, ends otherwise."""
    start = dict(point=2, chi2=99.99, id="trim@P1:trim:2", at="trim's profile point 2")
    key = ("trim@P1", "documented", "trim")
    # the frozen reference fit (point 2) falls 0.01 and stalls; from point 2 the continuation falls 0.05, then 0.5
    e, res, mod = _cr_case([0.01, 0.05, 0.5], starts={key: start})
    assert res["end"] == "converged" and res["start"].startswith("the world R2b graded, trim@P1:trim:2")
    assert res["chi2_record"] == pytest.approx(99.99) and len(res["calls"]) == 2
    assert mod.profiles[:2] == [100.0, pytest.approx(99.44)] and e["points"][0]["at"] == "reference fit"
    assert D.status_of([res]) == "done"
    # the R2m rule's start would be the lowest point seen: here the same point; a point that does not replay
    _, res, _ = _cr_case([0.01, 0.05, 0.5], starts={key: dict(start, chi2=50.0)})
    assert res["end"] == "not continued" and "did not replay" in res["why"] and D.status_of([res]) == "failed"
    _, res, _ = _cr_case([0.01, 0.05, 0.5], starts={key: dict(start, point=7)})
    assert res["end"] == "not continued" and D.status_of([res]) == "failed"
    # the graded point converged in the re-decide (the held point 1): nothing to continue
    _, res, _ = _cr_case([0.01, 0.05, 0.5], starts={key: dict(start, point=1, chi2=101.0)})
    assert res["end"] == "converged" and res["calls"] == []
    # R2 (the owner's session's reading of decision 1, 2026-10-18): a reference fit from the point that stops with no
    # decrease from where it started is unmoved (K5a inside certified_reference): done, noted; the cap: unresolved
    _, res, _ = _cr_case([0.01, None], starts={key: start})
    assert res["end"] == D.UNMOVED and D.status_of([res]) == "done" and len(res["calls"]) == 1
    # owner decision of 2026-10-18 (STALL_RULE; from the review of d76cec5 until then: failed): one that fell first
    # and then stuck (no decrease) or stalled (a call falling by less than CONV_DCHI2) keeps its lowest reference, not
    # converged; the frozen profile runs from it, its first point that fit; done, noted, whether or not the profile
    # from it certifies; the same from a profile's lowest point
    for st in ({key: start}, None):
        for steps, n in (([0.01, 0.2, None], 2), ([0.01, 0.2, 0.01, 0.3], 2)):
            e, res, mod = _cr_case(steps, starts=st)
            assert res["end"] == "stalled" and len(res["calls"]) == n and D.status_of([res]) == "done"
            low = 99.99 - 0.2 - (0.01 if steps[2] else 0.0)
            assert res["fell"] == pytest.approx(0.2 + (0.01 if steps[2] else 0.0)) and res["chi2"] == pytest.approx(low)
            assert mod.profiles[:2] == [100.0, pytest.approx(low)] and D.STALL_RULE in res["why"]
            p0 = e["points"][0]
            assert p0["at"] == "reference fit (stalled)" and p0["stalled_reference"] and not p0["certified_reference"]
            assert e["certified_reference"] is res and res["after_certified"] is False  # the stand-in: not certified
            assert "after: the frozen profile ran from the stalled reference" in res["why"]
            assert D._certified(res)  # a point graded again after it is R3's
    # a fall below CONV_DCHI2 in all (one call of 0.01 and then none) is unmoved (R2): the frozen profile stands
    e, res, mod = _cr_case([0.01, 0.01, None], starts={key: start})
    assert res["end"] == D.UNMOVED and res["fell"] == pytest.approx(0.01) and D.status_of([res]) == "done"
    assert len(mod.profiles) == 2 and e["ref_certified"] is False and not D._certified(res)  # no second profile
    # still falling by CONV_DCHI2 or more a call when the cap stops it: unresolved
    _, res, _ = _cr_case([0.01] + [0.05] * 50, cap=0.0, starts={key: start})
    assert res["end"] == "capped" and D.status_of([res]) == "unresolved"
    _, res, _ = _cr_case([0.01] * 50, cap=0.0, starts={key: start})
    assert res["end"] == "capped" and D.status_of([res]) == "unresolved"
    # owner decision 3b: the profile from the certified reference ends on an uncertified reference again: done, noted
    _, res, _ = _cr_case([0.01, 0.05, 0.5], second_certified=False, starts={key: start})
    assert res["end"] == "converged" and res["after_certified"] is False and D.status_of([res]) == "done"
    assert "owner decision 3b" in res["why"]


def test_certified_reference_on_an_r2b_graded_point_end_to_end(tmp_path, monkeypatch):
    """run_diagnostic: the record's R2b graded point is the target (not continued_fit's), its reference fit starts from
    it, R2 grades again at the lowest world found (graded_after), and decision 3b's note; a graded id that names no
    profile point is failed."""
    from agentview.fit import interval

    row = dict(command="py -m agentview decide b --gold g --scope F3/G-ind --out o")
    fi = types.SimpleNamespace(id="trim@P1", name="trim")
    hyd = FakeHyd(setting="documented", mags={"trim@P1": 0.3}, hyp=types.SimpleNamespace(faults=[fi]),
                  names=["f:trim"], p={"f:trim": 0.7}, chi2=100.0, J=None, converged=False, stop="budget")

    def base_of(gid="trim@P1:trim:2"):
        b = _rec(best=dict(id="trim@P1", converged=True, stop="converged", chi2=100.0),
                 graded=dict(id=gid, below=0.01, converged=False, chi2=99.99, stop="budget", at="point 2"))
        b.update(gold=dict(label="identified", faults=["trim"]), budget_cpu_s=2700.0, fit_check=dict(T_fit=1.25),
                 t_fit=dict(applied=1.25))
        return b

    def run(second_certified, base, band=None):
        mod = _interval_stand_in([0.01, 0.05, 0.5], second_certified=second_certified, lookup=interval)
        monkeypatch.setattr(interval, "hyd_interval", mod.hyd_interval)
        monkeypatch.setattr(interval, "profile_1d", mod.profile_1d)

        def decide_fn(r1, gold, out, argv, tag, scope):
            e = interval.hyd_interval(types.SimpleNamespace(budget=50.0, cpu=lambda: 10.0),
                                      FakeCand(id="trim@P1", hyd=hyd), fi)
            rec = copy.deepcopy(base)
            p0 = e["points"][0]
            ok = e.get("ref_certified") is not False
            rec["readings"]["documented/ticket"]["graded_world"] = dict(
                id="trim@P1:trim:0" if ok else "trim@P1:trim:3", below=100.0 - p0["chi2"] + (0 if ok else 0.1),
                converged=ok, chi2=p0["chi2"])
            rec.update(decision="ACCEPT" if ok else "REJECT", reasons=[] if ok else rec["reasons"])
            if band is not None:  # the band check grades a point of its own (a REJECT [R2b] that the band confirms)
                rec.update(decision="REJECT", reasons=base["reasons"], band_check=band)
            return rec, "stand-in"

        return D.run_diagnostic("certified_reference", 1, base, row, "r1", str(tmp_path / "o"), 1.25, "tag",
                                decide_fn=decide_fn)

    base = base_of()
    assert D.not_applicable("continued_fit", base, "REJECT", base["reasons"]) != ""
    assert D.not_applicable("certified_reference", base, "REJECT", base["reasons"]) == ""
    res = run(None, base)
    (w,) = res["worlds"]
    assert res["status"] == "done" and w["end"] == "converged" and w["graded_after"]["converged"] is True
    assert "trim@P1:trim@documented" in res["overrides"][-1]["starts"]
    res = run(False, base)  # decision 3b: the profile from the certified reference is uncertified again
    (w,) = [x for x in res["worlds"] if x["role"] == "certified_reference"]
    assert res["status"] == "done" and w["after_certified"] is False and w["r3"] is True
    assert "after: reference not certified" in res["note"] and "unconverged profile point again (R3)" in res["note"]
    # the point R2 grades after the certified reference: listed (R3), not counted
    (pt,) = [x for x in res["worlds"] if x["role"] == D.R_REDECIDE_POINT]
    assert (pt["id"], pt["end"], pt["counts"]) == ("trim@P1:trim:3", D.LISTED, False) and "R3" in pt["why"]
    res = run(None, base_of("trim@P1"))  # names no profile point: no magnitude to certify
    (w,) = [x for x in res["worlds"] if x["role"] == "certified_reference"]
    assert res["status"] == "failed" and w["end"] == "not continued" and "names no profile point" in w["why"]
    # review of d76cec5: a new unconverged graded point at a setting where no reference was certified (here the band
    # check's, after the reference at the primary setting certified) is not R3: not finished, failed
    band = dict(status="done", fits_status="done", best=dict(id="t", converged=True),
                graded=dict(id="t:trim:3", of="t", below=0.2, converged=False, chi2=50.0, stop="budget"))
    res = run(None, base, band=band)
    (w,) = [x for x in res["worlds"] if x["role"] == "certified_reference"]
    (pt,) = [x for x in res["worlds"] if x["role"] == D.R_REDECIDE_POINT]
    assert w["end"] == "converged" and (pt["id"], pt["setting"], pt["end"], pt["counts"]) == (
        "t:trim:3", "tight", "not continued", True)
    assert "no certified reference of this decide covers" in pt["why"] and res["status"] == "failed"


# ----------------------------------------------------------------------------------- the review of 229a6b0


def _profile(world, name, ended, n=4, setting="documented"):
    pts = [dict(at="best")] + [dict(at="lo", ended="inside", converged=False) for _ in range(n - 2)]
    return [dict(world=world, setting=setting, magnitudes={name: dict(points=pts + [dict(at="lo", ended=ended,
                                                                                          converged=False)])})]


def test_the_re_decides_own_graded_points_wait_for_certified_reference_inside_the_account():
    """R1 (the owner's session's reading of decision 1, 2026-10-18), departure 12: a graded profile point of the
    re-decide's own outcome that did not converge and is new (an R2b's, a MARGIN_DEPENDENT's R2, the band world graded)
    is counted with the end CR_PENDING: continued_fit does not finish it by itself, certified_reference inside its
    account does (run_diagnostic's second re-decide). The record's own point unchanged (the same id and chi2) is
    certified_reference's world: listed, not counted. At 69bab8b such an R2b point was 'not continued' (failed)."""
    # the record: a REJECT [R2b] graded at its unconverged best world itself (below 0): continued_fit on the best world
    base = _rec(best=BW, cf=_cf(dict(id="trim@P1", ended="rounds", converged=False, rounds=[{}] * 6)))
    assert D.resting_on(base) == [(D.R_CONTINUED, "trim@P1")] and D.cr_targets(base, "REJECT", base["reasons"]) == []
    # the re-decide: the best world converged, and its recomputed profile found a lower unconverged point R2b grades
    pt = dict(id="trim@P1:worn_pump:3", below=2.0, converged=False, chi2=97.0, stop="budget", at="worn_pump's point 3")
    new = _rec(best=dict(BW, converged=True, stop="converged"), graded=pt, intervals=_profile("trim@P1", "worn_pump",
                                                                                             "inside"),
               cf=_cf(dict(id="trim@P1", ended="converged", converged=True, rounds=[{}] * 8)))
    assert D.resting_on(new) == []  # the reader's: certified_reference's
    ws = D.continued_reading(new, base)
    (w,) = [x for x in ws if x["role"] == D.R_REDECIDE_POINT]
    assert (w["id"], w["end"], w["counts"], w["ended"], w["kind"]) == (pt["id"], D.CR_PENDING, True, "inside", D.G_R2B)
    assert (w["world"], w["setting"], w["magnitude"], w["index"], w["chi2"]) == ("trim@P1", "documented", "worn_pump",
                                                                                3, 97.0)
    assert "departure 12" in w["why"] and D.status_of(ws) == "failed"  # not finished without certified_reference
    # the re-decide's graded point converged, or not below its best world: done
    for g in (dict(pt, converged=True), dict(pt, below=0.0)):
        assert D.status_of(D.continued_reading(_rec(best=new["best"], graded=g, cf=new["continued_fits"]), base)) == \
            "done"
    # an ACCEPT that R2 passed at that new unconverged point: the same rule, its world R2 graded (review of 60315e8:
    # R1 applied to the re-decide's own outcome, departure 12; at 60315e8 done); at a converged point, or at one not
    # below its best world, done
    acc = _rec(decision="ACCEPT", reasons=(), best=new["best"], graded=pt, cf=new["continued_fits"])
    assert [(x["kind"], x["end"]) for x in D.continued_reading(acc, base) if x["role"] == D.R_REDECIDE_POINT] == [
        (D.G_R2, D.CR_PENDING)]
    assert D.status_of(D.continued_reading(acc, base)) == "failed"
    for g in (dict(pt, converged=True), dict(pt, below=0.0)):
        acc = _rec(decision="ACCEPT", reasons=(), best=new["best"], graded=g, cf=new["continued_fits"])
        assert D.status_of(D.continued_reading(acc, base)) == "done"
    # a MARGIN_DEPENDENT re-decide's R2 graded point, and a re-decide's band world graded: the same rule (R1)
    md = _rec(decision="MARGIN_DEPENDENT", reasons=(), best=new["best"], graded=pt, cf=new["continued_fits"])
    assert [(x["kind"], x["end"]) for x in D.continued_reading(md, base) if x["role"] == D.R_REDECIDE_POINT] == [
        (D.G_R2, D.CR_PENDING)]
    band = dict(status="done", fits_status="done", best=dict(id="t", converged=True),
                graded=dict(id="t:trim:2", of="t", below=0.3, converged=False, chi2=4.0))
    bw = _rec(best=new["best"], cf=new["continued_fits"], band=band)
    assert [(x["kind"], x["setting"], x["end"]) for x in D.continued_reading(bw, base)
            if x["role"] == D.R_REDECIDE_POINT] == [(D.G_BAND, "tight", D.CR_PENDING)]
    # a new point whose id names no profile point: not continued (failed), certified_reference has no magnitude
    (w,) = [x for x in D.continued_reading(_rec(best=new["best"], graded=dict(pt, id="trim@P1"),
                                                cf=new["continued_fits"]), base) if x["role"] == D.R_REDECIDE_POINT]
    assert (w["end"], w["counts"]) == ("not continued", True)
    # the record's own R2b graded point (certified_reference's target), unchanged in the re-decide (the same id and
    # chi2): listed; the same id at another chi2 (a recomputed profile), or without a chi2: new, counted
    stuck = dict(BW, stop=D.NO_DECREASE)
    base2 = _rec(best=stuck, cf=_cf(), graded=pt, intervals=_profile("trim@P1", "worn_pump", "inside"))
    assert D.resting_on(base2) == [(D.R_BEST, "trim@P1")]
    assert D.cr_targets(base2, "REJECT", base2["reasons"]) == [("trim@P1", "documented", "worn_pump")]
    ws = D.continued_reading(copy.deepcopy(base2), base2)
    (w,) = [x for x in ws if x["role"] == D.R_REDECIDE_POINT]
    assert (w["end"], w["counts"]) == (D.LISTED, False) and "certified_reference's world" in w["why"]
    assert D.status_of(ws) == "done"
    moved = _rec(best=stuck, cf=_cf(), graded=dict(pt, chi2=96.5), intervals=_profile("trim@P1", "worn_pump", "inside"))
    assert D.status_of(D.continued_reading(moved, base2)) == "failed"
    assert D.status_of(D.continued_reading(_rec(best=stuck, cf=_cf(), graded=dict(pt, chi2=None)), base2)) == "failed"
    # after certified_reference (the second re-decide's reading, review of d76cec5): a point at a target whose
    # reference certified is listed (R3); at one whose reference fit was unmoved (R2), listed as unmoved (the frozen
    # profile stands), not as R3; at a setting with no certified reference, not finished (failed); the record's own
    # point unchanged, listed as certified_reference's world
    key = ("trim@P1", "documented", "worn_pump")

    def cr_of(end, after=True):
        cr = D.CertifiedReference([key], None, starts={key: dict(point=3, chi2=97.0, id=pt["id"])})
        cr.results = [dict(dict(id="trim@P1:worn_pump@documented", world=key[0], setting=key[1], magnitude=key[2],
                                end=end), **(dict(after={}) if after else {}))]
        return cr

    none = "no certified reference"
    for cr, end, text, status in ((cr_of("converged"), D.LISTED, "R3", "done"),
                                  (cr_of(D.UNMOVED, after=False), D.LISTED, "unmoved (R2)", "done"),
                                  (cr_of("converged", after=False), "not continued", none, "failed"),
                                  (D.CertifiedReference([], None), "not continued", none, "failed")):
        ws = D.continued_reading(moved, base2, cr=cr)
        (w,) = [x for x in ws if x["role"] == D.R_REDECIDE_POINT]
        assert w["end"] == end and text in (w["why"] + str(w.get("listed_as"))) and D.status_of(ws) == status
        assert ("R3" in w["why"]) == (text == "R3")
    ws = D.continued_reading(copy.deepcopy(base2), base2, cr=cr_of(D.UNMOVED, after=False))
    (w,) = [x for x in ws if x["role"] == D.R_REDECIDE_POINT]
    assert (w["end"], w["why"]) == (D.LISTED, D.OWN_POINT) and D.status_of(ws) == "done"


def _second_case(tmp_path, monkeypatch, steps=(0.01, 0.05, 0.5), second_certified=None, profile_second=True,
                 other_end=D.NO_DECREASE, band_point=False, two=False, hook=None, accept=False):
    """continued_fit on a REJECT [R2b] whose record rests on its stuck best world only (graded at the best world
    itself), and whose re-decide's recomputed profile grades a new unconverged point (trim@P1:trim:2, the stand-in
    profile's frozen reference fit, chi2 99.99), or with ``band_point`` grades the band world there at the second-answer
    band: certified_reference runs on it inside the account in a second re-decide (R1, departure 12). ``other_end``:
    the best world's stop ('budget' with a continuation that ended on its allowance: the line does not finish on its
    other worlds). ``profile_second``: whether the second re-decide profiles the point at all. ``two``: the first
    re-decide grades both, the primary point and a band point t:trim:2 (two targets; the second re-decide profiles the
    primary one). ``hook``: applied to the second re-decide's record last. ``accept``: the first re-decide is an ACCEPT
    that R2 passed at the primary point (review of 60315e8: its world R2 graded, departure 12)."""
    from agentview.decide import pipeline
    from agentview.fit import interval

    setting = "tight" if band_point else "documented"
    wid = "t" if band_point else "trim@P1"
    row = dict(command="py -m agentview decide b --gold g --scope F3/G-ind --out o")
    fi = types.SimpleNamespace(id="trim@P1", name="trim")
    hyd = FakeHyd(setting=setting, mags={"trim@P1": 0.3}, hyp=types.SimpleNamespace(faults=[fi]), names=["f:trim"],
                  p={"f:trim": 0.7}, chi2=100.0, J=None, converged=False, stop="budget")
    best = dict(BW, stop=other_end)
    cf = _cf() if other_end == D.NO_DECREASE else _cf(dict(id="trim@P1", ended="rounds", converged=False,
                                                             rounds=[{}] * 6))
    base = _rec(best=best, cf=cf)
    if band_point:
        base["band_check"] = dict(status="done", fits_status="done", best=dict(id="t", converged=True),
                                  graded=dict(id="t", of="t", below=0.0, converged=True))
    base.update(gold=dict(label="identified", faults=["trim"]), budget_cpu_s=2700.0, fit_check=dict(T_fit=1.25),
                t_fit=dict(applied=1.25))
    pt = dict(id=f"{wid}:trim:2", of=wid, below=0.01, converged=False, chi2=99.99, stop="budget", at="trim's point 2")
    first = copy.deepcopy(base)
    if other_end != D.NO_DECREASE:  # the first re-decide's continuation ended on its allowance: capped
        first["continued_fits"] = _cf(dict(id="trim@P1", ended="allowance", converged=False, rounds=[{}] * 9))
    if band_point:
        first["band_check"]["graded"] = pt
    else:
        first["readings"]["documented/ticket"]["graded_world"] = pt
    if accept:
        first.update(decision="ACCEPT", reasons=[])
    if two:
        first["band_check"] = dict(status="done", fits_status="done", best=dict(id="t", converged=True),
                                   graded=dict(pt, id="t:trim:2", of="t"))
    mod = _interval_stand_in(list(steps), second_certified=second_certified, lookup=interval)
    monkeypatch.setattr(interval, "hyd_interval", mod.hyd_interval)
    monkeypatch.setattr(interval, "profile_1d", mod.profile_1d)
    calls = []

    def decide_fn(r1, gold, out, argv, tag, scope):
        calls.append(dict(tag=tag, out=out, installed=pipeline.continue_fits.__qualname__,
                          hyd_interval=interval.hyd_interval.__qualname__))
        pipeline.continue_fits(_clock_search(), [], "documented")
        rec = copy.deepcopy(first)
        if len(calls) == 2 and profile_second:
            e = interval.hyd_interval(types.SimpleNamespace(budget=50.0, cpu=lambda: 10.0),
                                      FakeCand(id=wid, hyd=hyd), fi)
            calls[-1].update(certified=e.get("certified_reference"), budget_after=mod.budgets)
            p0 = e["points"][0]
            ok = e.get("ref_certified") is not False and (e.get("certified_reference") or {}).get("end") == "converged"
            g = dict(id=f"{wid}:trim:0", of=wid, below=100.0 - p0["chi2"], converged=ok, chi2=p0["chi2"],
                     stop="converged" if ok else "budget")
            if not ok:  # the same point, graded again
                g = dict(pt)
            if band_point:
                rec["band_check"]["graded"] = g
            else:
                rec["readings"]["documented/ticket"]["graded_world"] = g
            if ok and not band_point:
                rec.update(decision="ACCEPT", reasons=[])
        if len(calls) == 2 and hook is not None:
            hook(rec)
        return rec, "stand-in"

    res = D.run_diagnostic("continued_fit", 1, base, row, "r1", str(tmp_path / "o"), 1.25, "tag", decide_fn=decide_fn)
    return res, calls


def test_continued_fit_runs_certified_reference_on_the_re_decides_new_graded_point_inside_its_account(tmp_path,
                                                                                                     monkeypatch):
    """R1, departure 12: the re-decide's own R2b graded at a new unconverged profile point gets certified_reference
    inside continued_fit's account: a second re-decide with the same continuation and certified_reference's extension
    on that point, drawing on the account (not 900 CPU-s of its own, nothing given back); the line's outcome and record
    are the second re-decide's."""
    res, calls = _second_case(tmp_path, monkeypatch)
    assert len(calls) == 2 and calls[1]["tag"] == "tag|certified_reference"
    assert calls[0]["installed"] == calls[1]["installed"] == "ContinuedFit.continue_fits"
    assert calls[0]["hyd_interval"] != "CertifiedReference.hyd_interval"
    assert calls[1]["hyd_interval"] == "CertifiedReference.hyd_interval"
    assert calls[1]["out"].replace("\\", "/").endswith("/o/certified_reference")
    cr = calls[1]["certified"]
    assert cr["end"] == "converged" and cr["inside"].startswith("continued_fit's account")
    assert cr["account"]["shared"].startswith("continued_fit's account") and cr["account"]["cap_cpu_s"] is None
    assert cr["account"]["end_cpu_s"] == 100.0 + 2700.0  # the ContinuedFit's: its continuation began at 100
    assert calls[1]["budget_after"][1] == 2800.0  # the profile from the certified reference: on the account's end
    assert res["status"] == "done" and res["rec"]["decision"] == "ACCEPT" and res["replay"] == []
    assert res["record_path"].endswith("/o/certified_reference/decision.json")
    assert res["first_record"].endswith("/o/decision.json") and res["second_redecide"]["targets"] == [
        "trim@P1:trim@documented"]
    ws = {(w["role"], w["id"]): w for w in res["worlds"]}
    assert ws[("certified_reference", "trim@P1:trim@documented")]["end"] == "converged"
    first = ws[(D.R_REDECIDE_POINT, "trim@P1:trim:2")]
    assert (first["end"], first["counts"], first["first_redecide"]) == (D.LISTED, False, True)
    assert ws[(D.R_BEST, "trim@P1")]["end"] == D.UNMOVED
    assert "a second re-decide ran certified_reference inside the account on 1 new graded point" in res["note"]
    assert "(both re-decides)" in res["note"]
    assert any("continued_fit's second re-decide" in o["name"] for o in res["overrides"])
    assert _frozen_values() == FROZEN and _frozen_functions()[0].__qualname__ == "continue_fits"


def test_the_second_re_decides_ends(tmp_path, monkeypatch):
    """The second re-decide (R1, departure 12): R2 (a stuck reference fit is unmoved: done, noted, the point graded
    again listed); R3 (a certified reference after which the profile is uncertified again, or the point graded again:
    done, noted); a point it does not profile (failed); and no second re-decide when the line does not finish on its
    other worlds (the points listed, not run)."""
    res, calls = _second_case(tmp_path / "a", monkeypatch, steps=(0.01, None))
    assert len(calls) == 2 and res["status"] == "done" and res["rec"]["decision"] == "REJECT"
    (cr,) = [w for w in res["worlds"] if w["role"] == "certified_reference"]
    assert cr["end"] == D.UNMOVED and "unmoved (K5a inside certified_reference, R2)" in res["note"]
    again = [w for w in res["worlds"] if w["role"] == D.R_REDECIDE_POINT and not w.get("first_redecide")]
    assert [(w["end"], w["counts"]) for w in again] == [(D.LISTED, False)]
    assert "unmoved (R2)" in again[0]["listed_as"] and "R3" not in again[0]["why"]  # review of d76cec5
    # STALL_RULE (owner decision of 2026-10-18): a reference fit that fell and then stuck keeps its lowest reference,
    # the frozen profile runs from it, and the point graded again after it is R3's: done, noted
    res, calls = _second_case(tmp_path / "s", monkeypatch, steps=(0.01, 0.2, None))
    assert res["status"] == "done"
    (cr,) = [w for w in res["worlds"] if w["role"] == "certified_reference"]
    assert cr["end"] == "stalled" and D.STALL_RULE in cr["why"] and "after" in cr
    res, calls = _second_case(tmp_path / "b", monkeypatch, second_certified=False)
    (cr,) = [w for w in res["worlds"] if w["role"] == "certified_reference"]
    assert res["status"] == "done" and cr["end"] == "converged" and cr["after_certified"] is False
    assert "after: reference not certified" in res["note"]
    res, calls = _second_case(tmp_path / "c", monkeypatch, profile_second=False)
    (cr,) = [w for w in res["worlds"] if w["role"] == "certified_reference"]
    assert res["status"] == "failed" and cr["end"] == "not continued" and "second re-decide" in cr["why"]
    res, calls = _second_case(tmp_path / "d", monkeypatch, other_end="budget")
    assert len(calls) == 1 and res["status"] == "unresolved" and "second_redecide" not in res
    (w,) = [x for x in res["worlds"] if x["role"] == D.R_REDECIDE_POINT]
    assert (w["end"], w["counts"]) == ("not run", False) and "not counted: trim@P1:trim:2 (not run" in res["note"]
    # the re-decide's band world graded at a new unconverged point: the same, at the second-answer band setting
    res, calls = _second_case(tmp_path / "e", monkeypatch, band_point=True)
    (cr,) = [w for w in res["worlds"] if w["role"] == "certified_reference"]
    assert len(calls) == 2 and res["status"] == "done" and (cr["setting"], cr["end"]) == ("tight", "converged")
    assert res["second_redecide"]["targets"] == ["t:trim@tight"] and cr["start"].startswith("the band world graded")


def test_the_note_names_the_re_decides_graded_point(tmp_path):
    """run_diagnostic's note: the record's own graded point, unchanged in the re-decide, as not counted
    (certified_reference's world); a new point's second re-decide that profiled nothing as failed."""
    from agentview.decide import pipeline

    row = dict(command="py -m agentview decide b --gold g --scope F3/G-ind --out o")
    pt = dict(id="trim@P1:worn_pump:3", below=2.0, converged=False, chi2=97.0, stop="budget")
    stuck = dict(BW, stop=D.NO_DECREASE)
    for graded, want, text in ((pt, "done", "not counted: trim@P1:worn_pump:3 (the world R2b graded: "
                                            "certified_reference's world)"),
                               (dict(pt, chi2=96.0), "failed", "not profiled in the second re-decide")):
        base = _rec(best=stuck, cf=_cf(), graded=pt, intervals=_profile("trim@P1", "worn_pump", "inside"))
        base.update(gold=dict(label="identified", faults=["worn_pump"]), budget_cpu_s=2700.0,
                    fit_check=dict(T_fit=1.25), t_fit=dict(applied=1.25))
        new = copy.deepcopy(base)
        new["readings"]["documented/ticket"]["graded_world"] = graded

        def decide_fn(r1, gold, out, argv, tag, scope, new=new):
            pipeline.continue_fits(_clock_search(), [], "documented")
            return copy.deepcopy(new), "stand-in"

        res = D.run_diagnostic("continued_fit", 1, base, row, "r1", str(tmp_path / "o"), 1.25, "tag",
                               decide_fn=decide_fn)
        assert res["status"] == want and text in res["note"], res["note"]


def test_certified_reference_on_the_band_world_graded(tmp_path, monkeypatch):
    """R1: the band world graded at a profile point is certified_reference's at the second-answer band setting: its
    reference fit starts from that point of the band check's profile, and R3: the band check grading an unconverged
    point again after the certified reference is done, noted."""
    from agentview.fit import interval

    row = dict(command="py -m agentview decide b --gold g --scope F3/G-ind --out o")
    fi = types.SimpleNamespace(id="trim@P1", name="trim")
    hyd = FakeHyd(setting="tight", mags={"trim@P1": 0.3}, hyp=types.SimpleNamespace(faults=[fi]), names=["f:trim"],
                  p={"f:trim": 0.7}, chi2=100.0, J=None, converged=False, stop="budget")
    g = dict(id="t:trim:2", of="t", below=0.01, converged=False, chi2=99.99, stop="budget", at="trim's point 2")
    base = _rec(band=dict(status="done", fits_status="done", best=dict(id="t", converged=True), graded=g))
    base.update(gold=dict(label="identified", faults=["trim"]), budget_cpu_s=2700.0, fit_check=dict(T_fit=1.25),
                t_fit=dict(applied=1.25))
    assert D.resting_on(base) == [] and D.cr_targets(base, "REJECT", base["reasons"]) == [("t", "tight", "trim")]
    assert D.not_applicable("continued_fit", base, "REJECT", base["reasons"]) != ""
    mod = _interval_stand_in([0.01, 0.05, 0.5], lookup=interval)
    monkeypatch.setattr(interval, "hyd_interval", mod.hyd_interval)
    monkeypatch.setattr(interval, "profile_1d", mod.profile_1d)

    def decide_fn(r1, gold, out, argv, tag, scope):
        e = interval.hyd_interval(types.SimpleNamespace(budget=50.0, cpu=lambda: 10.0), FakeCand(id="t", hyd=hyd), fi)
        rec = copy.deepcopy(base)
        # the band check grades another unconverged point of the profile from the certified reference
        rec["band_check"]["graded"] = dict(g, id="t:trim:1", chi2=e["points"][0]["chi2"] - 0.1, below=0.6)
        return rec, "stand-in"

    res = D.run_diagnostic("certified_reference", 1, base, row, "r1", str(tmp_path / "o"), 1.25, "tag",
                           decide_fn=decide_fn)
    (w,) = [x for x in res["worlds"] if x["role"] == "certified_reference"]
    (pt,) = [x for x in res["worlds"] if x["role"] == D.R_REDECIDE_POINT]
    assert (pt["id"], pt["setting"], pt["end"], pt["counts"]) == ("t:trim:1", "tight", D.LISTED, False)
    assert (w["setting"], w["end"], w["start"]) == ("tight", "converged", "the band world graded, t:trim:2 (owner "
                                                    "decision 1 of 2026-10-17; the owner's session's reading of "
                                                    "decision 1, 2026-10-18)")
    assert w["graded_after"]["id"] == "t:trim:1" and "the band check grades an unconverged profile point again" in \
        res["note"]
    assert res["status"] == "done" and "R3" in w["why"]


# ----------------------------------------------------------------------------------- the review of d76cec5


def test_a_new_graded_point_no_certified_reference_covers_does_not_finish(tmp_path, monkeypatch):
    """Review of d76cec5 (R1, R3): in the second re-decide, R3 lists a point graded again after a reference certified
    at its setting only. Here the reference at the primary setting certifies, and the band check then grades a new
    unconverged band point that no certified reference covers: not finished (failed), for the owner."""
    def band_point(rec):
        rec.update(decision="REJECT", reasons=[dict(rule="R2b", detail="x")],
                   band_check=dict(status="done", fits_status="done", best=dict(id="t", converged=True),
                                   graded=dict(id="t:trim:3", of="t", below=0.2, converged=False, chi2=50.0,
                                               stop="budget")))

    res, calls = _second_case(tmp_path, monkeypatch, hook=band_point)
    assert len(calls) == 2
    (cr,) = [w for w in res["worlds"] if w["role"] == "certified_reference"]
    assert cr["end"] == "converged" and cr["setting"] == "documented"
    (w,) = [x for x in res["worlds"] if x["role"] == D.R_REDECIDE_POINT and not x.get("first_redecide")]
    assert (w["id"], w["setting"], w["end"], w["counts"]) == ("t:trim:3", "tight", "not continued", True)
    assert "no certified reference of this decide covers" in w["why"] and res["status"] == "failed"


def test_an_unprofiled_band_target_by_why_the_band_check_did_not_profile_it(tmp_path, monkeypatch):
    """Review of d76cec5 (departure 8): a second-answer band target that the re-decide did not profile is not needed
    only when the band check no longer rests on it (it did not run, is not needed or slip-dependent, or rests on
    another tight best), also in continued_fit's second re-decide; capped when the CPU budget stopped its fits; failed
    otherwise. An EN-band target not profiled is failed."""
    tg = ("t", "tight", "trim")
    for bc, end in ((dict(status="not run"), "not needed"), (dict(status="not needed"), "not needed"),
                    (dict(status="slip-dependent"), "not needed"),
                    (dict(status="done", fits_status="done", best=dict(id="u")), "not needed"),
                    (dict(status="incomplete", fits_status="incomplete", why="CPU budget 150 s exceeded"), "capped"),
                    (dict(status="incomplete", fits_status="incomplete", why="after 4 steps ..."), "not continued"),
                    (dict(status="done", fits_status="done", best=dict(id="t")), "not continued")):
        for inside in (False, True):
            assert D._unprofiled_end(dict(band_check=bc), tg, inside)[0] == end, (bc, inside)
    assert D._unprofiled_end({}, ("w", "documented", "trim"))[0] == "not continued"
    assert "second re-decide" in D._unprofiled_end({}, ("w", "documented", "trim"), inside=True)[1]
    assert D._unprofiled_end({}, ("w", "tight", None))[0] == "not continued"
    # the second re-decide: the first graded a primary point and a band point; the reference at the primary setting
    # certifies and the decision is ACCEPT, so no band check runs: the band target is not needed, and the line done
    res, calls = _second_case(tmp_path / "a", monkeypatch, two=True,
                              hook=lambda rec: rec.update(band_check=dict(status="not run")))
    assert len(calls) == 2 and sorted(res["second_redecide"]["targets"]) == ["t:trim@tight", "trim@P1:trim@documented"]
    ws = {w["id"]: w for w in res["worlds"] if w["role"] == "certified_reference"}
    assert ws["trim@P1:trim@documented"]["end"] == "converged" and ws["t:trim@tight"]["end"] == "not needed"
    assert res["status"] == "done" and res["rec"]["decision"] == "ACCEPT"

    # its band check's fits stopped on the CPU budget instead (a BAND_DEPENDENT): capped, unresolved
    def cut(rec):
        rec.update(decision="BAND_DEPENDENT", reasons=[dict(rule="R2b", detail="x")],
                   band_check=dict(status="incomplete", fits_status="incomplete", refits=[],
                                   why="CPU budget 150 s exceeded during the band check"))

    res, calls = _second_case(tmp_path / "b", monkeypatch, two=True, hook=cut)
    ws = {w["id"]: w for w in res["worlds"] if w["role"] == "certified_reference"}
    assert ws["t:trim@tight"]["end"] == "capped" and res["status"] == "unresolved"


def test_certified_reference_reads_the_re_decides_band_check_and_new_budget_cuts(tmp_path, monkeypatch):
    """Review of d76cec5: certified_reference on a BAND_DEPENDENT whose band world graded is its target. When the
    re-decide's band check is cut by the CPU budget before its profile, the target is capped (not 'not needed': the
    band check still rests on it), and the cut, which the record does not have, counts too: unresolved, not done. A
    budget cut the record has, repeated, is listed, not counted (R5)."""
    row = dict(command="py -m agentview decide b --gold g --scope F3/G-ind --out o")
    g = dict(id="t:trim:5", of="t", below=0.3, converged=False, chi2=40.0, stop="budget", at="trim's point 5")
    base = _rec(decision="BAND_DEPENDENT", band=dict(status="incomplete", fits_status="done",
                                                     best=dict(id="t", converged=True), graded=g))
    base.update(gold=dict(label="identified", faults=["trim"]), budget_cpu_s=2700.0, fit_check=dict(T_fit=1.25),
                t_fit=dict(applied=1.25))
    assert D.cr_targets(base, "BAND_DEPENDENT", base["reasons"]) == [("t", "tight", "trim")]

    def decide_fn(r1, gold, out, argv, tag, scope):
        rec = copy.deepcopy(base)
        rec["band_check"] = dict(status="incomplete", fits_status="incomplete", refits=[],
                                 why="CPU budget 2,700 s exceeded during the band check's refits")
        return rec, "stand-in"

    res = D.run_diagnostic("certified_reference", 1, base, row, "r1", str(tmp_path / "o"), 1.25, "tag",
                           decide_fn=decide_fn)
    ws = {w["id"]: w for w in res["worlds"]}
    assert ws["t:trim@tight"]["end"] == "capped" and "CPU budget" in ws["t:trim@tight"]["why"]
    assert ws["band check (fits)"]["counts"] is True and ws["band check (fits)"]["end"] == "capped"
    assert res["status"] == "unresolved"
    # _new_cuts: a cut the record has too is listed (R5); a new one counts; a target's own profile is its world's
    ext = types.SimpleNamespace(results=[dict(id="w:trim@documented")])
    exp_cut = dict(expected_dchi2=dict(budget=True))
    iv_cut = dict(magnitude_interval=dict(worlds=[dict(world="w", setting="documented",
                                                       magnitudes={"trim": dict(budget=True, error="x")})]))
    out = D._new_cuts(dict(exp_cut, **iv_cut), exp_cut, ext)
    assert [(w["id"], w["counts"]) for w in out] == [("expected delta chi2 (EN 50160 band)", False)]
    out = D._new_cuts(exp_cut, {}, ext)
    assert [(w["id"], w["counts"], w["end"]) for w in out] == [("expected delta chi2 (EN 50160 band)", True, "capped")]


def test_certified_reference_notes_r3_on_every_target_and_survives_an_exception():
    """Review of d76cec5: R3's graded_after and note on every certified target (an R2m's, from the lowest point, too),
    not on an unmoved one; an exception inside the reference fit's continuation leaves the world 'not continued' with
    its cause (the decide's own handling follows), and a world with no end is failed, never a KeyError."""
    e, res, _ = _cr_case([0.01, 0.05, 0.5])  # an R2m target: from the profile's lowest point
    assert D._certified(res)
    key = ("trim@P1", "documented", "trim")
    ext = types.SimpleNamespace(results=[res], targets={key}, starts={})
    gw = dict(id="trim@P1:trim:3", below=0.2, converged=False, chi2=99.0, stop="budget")
    rec = _rec(graded=gw)
    ws = D._cr_worlds(ext, rec, base=_rec())
    (w,) = [x for x in ws if x["role"] == "certified_reference"]
    assert w["r3"] is True and "R3" in w["why"] and w["graded_after"]["id"] == gw["id"]
    (pt,) = [x for x in ws if x["role"] == D.R_REDECIDE_POINT]
    assert (pt["end"], pt["counts"]) == (D.LISTED, False) and "R3" in pt["why"] and D.status_of(ws) == "done"
    _, res, _ = _cr_case([])  # unmoved (R2): nothing certified, no R3
    ws = D._cr_worlds(types.SimpleNamespace(results=[res], targets={key}, starts={}), rec, base=_rec())
    (w,) = [x for x in ws if x["role"] == "certified_reference"]
    (pt,) = [x for x in ws if x["role"] == D.R_REDECIDE_POINT]
    assert not w.get("r3") and "R3" not in w["why"] and pt["end"] == D.LISTED and "unmoved (R2)" in pt["why"]
    # an exception in the continuation: recorded, then raised
    _, res, _ = _cr_case([0.01] * 3, error=ValueError("a refit failed"))
    assert res["end"] == "not continued" and "raised ValueError: a refit failed" in res["why"]
    assert D.status_of([res]) == "failed" and D.status_of([dict(id="x", role="r")]) == "failed"


def test_a_rerun_line_carries_its_commit(tmp_path, monkeypatch):
    """R4: the rerun file's lines carry 'commit' (the commit the redecided draw's decide ran at): load_base refuses a
    line without a git commit name, and the line's base names it."""
    item, k, run, rec = _setup_run(tmp_path, monkeypatch)
    _stub_decide.base = rec
    rr_dir = tmp_path / "rerun" / item.replace("/", "__")
    rr_dir.mkdir(parents=True)
    _write_record(tmp_path / "rerun", item, rec)
    rr = tmp_path / "rerun.jsonl"
    line = dict(id=item, decision_json=str(rr_dir / "decision.json"), t_fit=1.25, version="0.1.0",
                agentview_hash=rec["agentview_hash"])
    for bad in ({}, dict(commit=None), dict(commit="0.1.0"), dict(commit="unknown")):
        rr.write_text(json.dumps(dict(line, **bad)) + "\n", encoding="utf-8")
        with pytest.raises(D.Refused, match="commit"):
            D.load_base(str(run), item, str(rr), 1.25)
    rr.write_text(json.dumps(dict(line, commit="1a2b3c4")) + "\n", encoding="utf-8")
    row, base, path, rl = D.load_base(str(run), item, str(rr), 1.25)
    assert path == str(rr_dir / "decision.json") and rl["commit"] == "1a2b3c4"
    assert D.load_base(str(run), item)[3] is None
    argv = _args(item, run)
    argv.rerun_outcomes = str(rr)
    assert D.cmd_run(argv, decide_fn=_stub_decide()) == 0
    (ln,) = _lines()
    assert ln["base"]["rerun_commit"] == "1a2b3c4" and os.path.normcase(ln["base"]["record"]) == os.path.normcase(
        os.path.abspath(path).replace("\\", "/"))


def test_a_best_world_or_target_the_re_decide_replaced_is_not_needed():
    """A best world (or margin's target) of the record's outcome that is neither the re-decide's best world nor its
    target, by id or by hydraulic fit, is not needed (the re-decide's own worlds count), also on a UV train, whose
    candidate ids carry '+uv_lamp_degraded[...]' while 'hypotheses' rows carry the hydraulic ids."""
    uv = "trim@P1+uv_lamp_degraded[free]"
    hyps = [dict(id="trim@P1", mode="full", setting="documented", stop=D.NO_DECREASE, converged=False, chi2=99.0),
            dict(id="worn@P2", mode="full", setting="documented", stop="budget", converged=False, chi2=99.5)]
    base = _rec(best=dict(id=uv, converged=False, stop=D.NO_DECREASE, chi2=99.0),
                cf=_cf(dict(id="worn@P2", ended="rounds", converged=False, rounds=[{}] * 6)))
    base["hypotheses"] = hyps
    assert D.resting_on(base) == [(D.R_CONTINUED, "worn@P2"), (D.R_BEST, uv)]
    # the continued world worn@P2 goes on uncapped and becomes the best world; the decision is unchanged
    new = _rec(best=dict(id="worn@P2+uv_lamp_degraded[free]", converged=True, stop="converged", chi2=90.0),
               cf=_cf(dict(id="worn@P2", ended="converged", converged=True, rounds=[{}] * 9)))
    new["hypotheses"] = hyps
    assert _counted(new, base) == [(D.R_CONTINUED, "worn@P2", "converged"), (D.R_BEST, uv, "not needed")]
    assert _st(new, base) == "done"
    # the same hydraulic world, another UV option, still the best world: matched by its hydraulic fit (K5a: unmoved)
    same = _rec(best=dict(id="trim@P1+uv_lamp_degraded[present]", converged=False, stop=D.NO_DECREASE, chi2=98.9),
                cf=_cf(dict(id="worn@P2", ended="converged", converged=True, rounds=[{}] * 9)))
    assert (D.R_BEST, uv, D.UNMOVED) in _counted(same, base) and _st(same, base) == "done"
    # without the UV fault: the same
    plain = _rec(best=dict(id="trim@P1", converged=False, stop=D.NO_DECREASE), cf=base["continued_fits"])
    assert (D.R_BEST, "trim@P1", "not needed") in _counted(dict(new, best=dict(new["best"], id="worn@P2")), plain)
    # a MARGIN_DEPENDENT's target that the re-decide's margin replaced: not needed
    tg = dict(id="trim@P1+uv_lamp_degraded[sub]", converged=False, stop=D.NO_DECREASE)
    md = _rec(decision="MARGIN_DEPENDENT", reasons=(), best=tg, margin=dict(verdict="margin-dependent", target=tg,
                                                                            unresolved=[]),
              cf=_cf(dict(id="worn@P2", ended="rounds", converged=False, rounds=[{}] * 6)))
    assert D.resting_on(md) == [(D.R_CONTINUED, "worn@P2"), (D.R_TARGET, tg["id"])]
    tg2 = dict(id="worn@P2+uv_lamp_degraded[sub]", converged=True, stop="converged")
    md2 = _rec(decision="MARGIN_DEPENDENT", reasons=(), best=tg2, margin=dict(verdict="margin-dependent", target=tg2,
                                                                              unresolved=[]),
               cf=_cf(dict(id="worn@P2", ended="converged", converged=True, rounds=[{}] * 9)))
    assert (D.R_TARGET, tg["id"], "not needed") in _counted(md2, md) and _st(md2, md) == "done"
    # a world of the record's continuation that the re-decide's does not have is still not continued (failed)
    assert _st(dict(new, continued_fits=_cf()), base) == "failed"


def test_attempt_2_runs_at_attempt_1s_commit_and_t_fit(tmp_path, monkeypatch):
    """The rerun is attempt 1's procedure with the cap doubled: a calibration attempt 2 is refused when attempt 1's
    line names another commit or T_fit (before any folder is made)."""
    item, k, run, rec = _setup_run(tmp_path, monkeypatch)
    _stub_decide.base = rec
    lines_path = os.path.join(D.out_root("h3b-a11-test"), D.LINES)
    os.makedirs(os.path.dirname(lines_path), exist_ok=True)
    first = dict(id=item, diagnostic="continued_fit", attempt=1, status="failed", outcome=None, t_fit=1.25,
                 version="0.1.0", agentview_hash=rec["agentview_hash"], commit="0000000")
    D.append_line(lines_path, first)
    with pytest.raises(D.Refused, match="attempt 1 ran at commit"):
        D.cmd_run(_args(item, run, attempt=2), decide_fn=_stub_decide())
    assert not os.path.isdir(D.line_folder("h3b-a11-test", item, "continued_fit", 2))
    with open(lines_path, "w", encoding="utf-8") as fh:
        fh.write(json.dumps(dict(first, commit=H.git_head(), t_fit=1.5)) + "\n")
    with pytest.raises(D.Refused, match="attempt 1 ran at commit"):
        D.cmd_run(_args(item, run, attempt=2), decide_fn=_stub_decide())
    with open(lines_path, "w", encoding="utf-8") as fh:
        fh.write(json.dumps(dict(first, commit=H.git_head())) + "\n")
    assert D.cmd_run(_args(item, run, attempt=2), decide_fn=_stub_decide()) == 0
    assert [x["attempt"] for x in _lines()] == [1, 2]
    assert D.same_commit("229a6b0", "229a6b0e9b87") and not D.same_commit("0000000", "229a6b0")


def test_the_dirty_check_covers_opsim():
    """A calibration run refuses uncommitted changes in the runner's files and in opsim/, which the decide imports and
    agentview_hash does not cover (agentview/ itself: avmin_harness.code_provenance)."""
    seen = {}

    def run(cmd, **kw):
        seen["cmd"] = list(cmd)
        return types.SimpleNamespace(stdout=" M opsim/pump.py\n M research/avmin_harness.py\n")

    assert D.runner_changes(run) == "opsim/pump.py, research/avmin_harness.py"
    assert seen["cmd"][:5] == ["git", "-C", H.ROOT, "status", "--porcelain"]
    assert set(seen["cmd"][6:]) == set(D.RUNNER_FILES) | {"opsim"}

    def broken(cmd, **kw):
        raise OSError("no git")

    assert D.runner_changes(broken) == "unknown"
    # agentview imports opsim and no other package of this repository
    pkgs = set()
    for p in glob.glob(os.path.join(ROOT, "agentview", "**", "*.py"), recursive=True):
        with open(p, encoding="utf-8") as fh:
            for ln in fh:
                s = ln.strip()
                if s.startswith(("from ", "import ")):
                    pkgs.add(s.split()[1].split(".")[0])
    local = {d for d in os.listdir(ROOT) if os.path.isdir(os.path.join(ROOT, d, "")) and glob.glob(
        os.path.join(ROOT, d, "*.py"))}
    assert pkgs & local <= {"agentview", "opsim"}, pkgs & local


# ----------------------------------------------------------------------------------- the review of 60315e8


def test_a_re_decided_accept_at_a_new_unconverged_point_goes_to_certified_reference(tmp_path, monkeypatch):
    """F1 (departure 12; R1 applied to the re-decide's own outcome, the owner's session's reading for the owner's
    confirmation), the k13075 smoke's pattern: the record is a REJECT [R2b] graded at its budget-stopped best world,
    whose continued fit ended on its round cap; the re-decide continues that world until it stalls, and R2 passes at a
    lower point of its recomputed profile that did not converge (worn_pump's point 3, 12.99 below the best world, ended
    'inside'): an ACCEPT. graded_points stays the reader's (none: an ACCEPT is not a read outcome); _own_points takes
    the ACCEPT's world R2 graded, which waits for certified_reference inside the account (at 60315e8 the line was done,
    and the reader traced it on an uncertified point), runs in the second re-decide, and is read there by R2 and R3."""
    R = _reader()
    a = "leak+worn_pump@P1"
    best = dict(id=a, converged=False, stop="budget", chi2=20720.038631967207)
    base = _rec(best=best, graded=dict(id=a, of=a, below=0.0, converged=False, stop="budget"),
                cf=_cf(dict(id=a, ended="rounds", converged=False, rounds=[{}] * 6)))
    assert D.resting_on(base) == [(D.R_CONTINUED, a)] and D.graded_points(base) == []
    pt = dict(id=f"{a}:worn_pump:3", of=a, at="worn_pump's profile point 3 (hi, 15.64)", chi2=20707.04460022567,
              below=12.994031741538492, converged=False, stop="budget")
    new = _rec(decision="ACCEPT", reasons=(), best=best, graded=pt, intervals=_profile(a, "worn_pump", "inside"),
               cf=_cf(dict(id=a, ended="stalled", converged=False, rounds=[{}] * 9)))
    assert D.graded_points(new) == [] and R.graded_points(new, "ACCEPT", []) == []  # the reader's, unchanged
    assert _gp(D._own_points(new)) == [(D.G_R2, pt["id"], a, "documented", "worn_pump", 3, pt["chi2"], pt["at"],
                                        "budget")]
    ws = D.continued_reading(new, base)
    (w,) = [x for x in ws if x["role"] == D.R_REDECIDE_POINT]
    assert (w["kind"], w["end"], w["counts"], w["ended"], w["index"]) == (D.G_R2, D.CR_PENDING, True, "inside", 3)
    assert [(x["role"], x["end"]) for x in ws if x["counts"] and x is not w] == [(D.R_CONTINUED, "stalled")]
    assert D.status_of(ws) == "failed"  # not done without certified_reference
    # the second re-decide: certified_reference from that point inside the account; R2 grades again at the certified
    # reference (converged): done, the outcome the second re-decide's
    res, calls = _second_case(tmp_path / "a", monkeypatch, accept=True)
    assert len(calls) == 2 and res["status"] == "done" and res["rec"]["decision"] == "ACCEPT"
    (cr,) = [x for x in res["worlds"] if x["role"] == "certified_reference"]
    assert cr["end"] == "converged" and cr["start"].startswith("the world R2 graded, trim@P1:trim:2")
    assert res["second_redecide"]["targets"] == ["trim@P1:trim@documented"]
    # its reference fit unmoved (R2): the frozen profile stands, and the same point graded again is the target's
    res, calls = _second_case(tmp_path / "b", monkeypatch, accept=True, steps=(0.01, None))
    (cr,) = [x for x in res["worlds"] if x["role"] == "certified_reference"]
    again = [x for x in res["worlds"] if x["role"] == D.R_REDECIDE_POINT and not x.get("first_redecide")]
    assert cr["end"] == D.UNMOVED and res["status"] == "done" and res["rec"]["decision"] == "ACCEPT"
    assert [(x["kind"], x["end"], x["counts"]) for x in again] == [(D.G_R2, D.LISTED, False)]
    # the line does not finish on its other worlds: listed, not run, its status theirs
    res, calls = _second_case(tmp_path / "c", monkeypatch, accept=True, other_end="budget")
    (w,) = [x for x in res["worlds"] if x["role"] == D.R_REDECIDE_POINT]
    assert len(calls) == 1 and res["status"] == "unresolved" and (w["end"], w["counts"]) == ("not run", False)
    # certified_reference's own re-decide reads an ACCEPT's point too (_cr_points): after a reference certified at its
    # setting, R3, listed; with none certified there, not finished
    _, res, _ = _cr_case([0.01, 0.05, 0.5])
    key = ("trim@P1", "documented", "trim")
    acc = _rec(decision="ACCEPT", reasons=(), graded=dict(id="trim@P1:trim:3", below=0.2, converged=False, chi2=99.0,
                                                          stop="budget"))
    ws = D._cr_worlds(types.SimpleNamespace(results=[res], targets={key}, starts={}), acc, base=_rec())
    (w,) = [x for x in ws if x["role"] == D.R_REDECIDE_POINT]
    assert (w["kind"], w["end"], w["counts"]) == (D.G_R2, D.LISTED, False) and "R3" in w["why"]
    assert D.status_of(ws) == "done"
    band = dict(res, world="t", setting="tight")
    ws = D._cr_worlds(types.SimpleNamespace(results=[band], targets={("t", "tight", "trim")}, starts={}), acc,
                      base=_rec())
    (w,) = [x for x in ws if x["role"] == D.R_REDECIDE_POINT]
    assert (w["end"], w["counts"]) == ("not continued", True) and D.status_of(ws) == "failed"


def test_the_replay_check_reads_a_set_aside_round_1_as_a_full_pass_fit():
    """F2: a continued world's round 1 that is the full pass's own refit, set aside because it fitted worse
    (decide.pipeline.continue_fits' prior), is among the full pass's fits, not a new fit: every full-pass fit is
    compared, the last one too (at 60315e8 the prefix was one short a set-aside world, and a difference in the last
    full-pass fit was not found). An older record's round 1, a new fit, still follows the full pass."""
    def h(i, chi2, stop="converged", conv=True, mode="full"):
        return dict(id=i, mode=mode, setting="documented", stop=stop, converged=conv, njac=4, chi2=chi2)

    set_aside, last = "the full pass's own refit (set aside: it fitted worse)", "the last round's point and Jacobian"
    base = _replay_base()[0]
    base.update(hypotheses=[h("s1", 100.0, mode="search"), h("A", 60.0, "budget", False), h("B", 50.0), h("C", 55.0),
                            h("A", 49.0, "budget", False), h("A", 48.0)],
                continued_fits=dict(not_reached=[], worlds=[dict(id="A", ended="converged", converged=True, rounds=[
                    dict(round=1, chi2=60.0, stop="budget", came_from=set_aside),
                    dict(round=2, chi2=49.0, stop="budget", came_from=last),
                    dict(round=3, chi2=48.0, stop="converged", came_from=last)])]))
    assert D.replay_check(base, copy.deepcopy(base), go_on={"A"}) == []
    new = copy.deepcopy(base)
    new["hypotheses"][3].update(chi2=70.0, stop="budget", converged=False)  # C, the last full-pass fit, differs
    assert any(d.startswith("fit 3 (C)") for d in D.replay_check(base, new, go_on={"A"}))
    old = copy.deepcopy(base)
    old["continued_fits"]["worlds"][0]["rounds"][0]["came_from"] = last
    old["hypotheses"].insert(4, h("A", 60.0, "budget", False))
    assert D.replay_check(old, copy.deepcopy(old), go_on={"A"}) == []
    new = copy.deepcopy(old)
    new["hypotheses"][3]["chi2"] = 70.0
    assert any(d.startswith("fit 3 (C)") for d in D.replay_check(old, new, go_on={"A"}))


def test_a_frozen_profile_the_budget_cut_is_capped():
    """F3: a certified_reference target whose frozen profile the CPU budget cut (fit.interval.hyd_interval's kind
    'error' with budget True, on BudgetExceeded; inside continued_fit's second re-decide its account) is capped
    (unresolved), stand-alone and inside the account alike, not 'not continued' (failed, as at 60315e8); a frozen
    profile with no interval for another reason is still not continued."""
    key = ("A", "documented", "worn_pump")
    cand = FakeCand(id="A", hyd=types.SimpleNamespace(setting="documented"))
    fi = types.SimpleNamespace(id="worn_pump@P1", name="worn_pump")
    search = types.SimpleNamespace(budget=3100.0, cpu=lambda: 3100.0)
    starts = {key: dict(point=3, chi2=97.0, id="A:worn_pump:3", at="hi", kind=D.G_R2B)}
    for budget, end, status in ((True, "capped", "unresolved"), (False, "not continued", "failed")):
        err = "BudgetExceeded: CPU budget 3100 s exceeded during magnitude intervals" if budget else "ValueError: x"
        mod = types.SimpleNamespace(profile_1d=lambda *a, **kw: None,
                                    hyd_interval=lambda s, c, f, *a, err=err, budget=budget, **kw: dict(
                                        kind="error", budget=budget, error=err))
        for account in (None, types.SimpleNamespace(account=dict(end_cpu_s=3000.0))):
            ext = D.CertifiedReference([key], None if account else 900.0, module=mod, starts=starts, account=account)
            with ext.installed():
                e = mod.hyd_interval(search, cand, fi)
            (res,) = ext.results
            assert (e["kind"], res["end"]) == ("error", end) and err in res["why"], (budget, account)
            ws = D._cr_worlds(ext, _rec(), inside=account is not None, base=_rec())
            assert D.status_of(ws) == status, (budget, account)


def test_a_band_check_cut_before_its_table():
    """F4: a re-decide whose band check the CPU budget cut before its table (status and fits_status incomplete, the
    refits done so far, no tight best: decide.band.band_check on BudgetExceeded) leaves the record's tight best, and a
    band refit it had not reached, capped, not 'not needed' (at 60315e8: 'rests on another tight best', 'no band
    refit of it'); a refit the record has keeps its own end; a band check whose fits failed there leaves them not
    continued."""
    tb = "worn_pump@TP1"
    r = lambda *xs: [dict(start="own", chi2=c, stop="budget", converged=False, stalled=s, projected=None)  # noqa: E731
                     for c, s in xs]
    capped = dict(id=tb, converged=False, stop="budget", rounds=r(*[(5.0 - i, False) for i in range(4)]))
    base = _rec(band=dict(status="done", fits_status="done", best=dict(id=tb, converged=False, stop="budget"),
                          refits=[capped, dict(capped, id="u"), dict(capped, id="v")]))
    assert D.resting_on(base) == [(D.R_TIGHT, tb), (D.R_BAND_REFIT, "u"), (D.R_BAND_REFIT, "v")]
    cut = dict(status="incomplete", fits_status="incomplete", why="CPU budget 2953 s exceeded during band check",
               refits=[dict(id="u", converged=False, stop="budget", rounds=r((5.0, False), (4.99, True)))])
    new = _rec(band=cut)
    assert D._end_in(new, D.R_TIGHT, tb, False)[:2] == ("capped", "the band check's fits stopped before its table: "
                                                                  + cut["why"])
    assert D._end_in(new, D.R_BAND_REFIT, "v", False)[0] == "capped"
    assert D._end_in(new, D.R_BAND_REFIT, "u", False)[0] == "stalled"  # its refit is in the record: its own end
    assert _counted(new, base) == [(D.R_BAND_REFIT, "u", "stalled"), (D.R_BAND_REFIT, "v", "capped"),
                                   (D.R_BAND_FITS, "band check", "capped"), (D.R_TIGHT, tb, "capped")]
    assert _st(new, base) == "unresolved"
    failed = _rec(band=dict(cut, why="ValueError: x"))
    assert D._end_in(failed, D.R_TIGHT, tb, False)[0] == "not continued" and _st(failed, base) == "failed"
    # a band check whose fits finished, resting on another tight best: not needed, as before
    done = _rec(band=dict(status="done", fits_status="done", best=dict(id="u", converged=True), refits=cut["refits"]))
    assert D._end_in(done, D.R_TIGHT, tb, False)[0] == "not needed"
    assert D._end_in(done, D.R_BAND_REFIT, "v", False)[0] == "not needed"


# ------------------------------------------------------------------------------------- a run, end to end


def _setup_run(tmp_path, monkeypatch, dev=False):
    from agentview.decide.pipeline import agentview_hash

    data = tmp_path / "avmin"
    monkeypatch.setattr(H, "DATA", str(data).replace("\\", "/"))
    k = 13104 if dev else 13504
    item = f"new/k{k}" if dev else f"cal/k{k}"
    r1 = data / "bundles" / ("calib" if dev else "avmin-cal") / f"k{k}" / "r1"
    r1.mkdir(parents=True)
    (r1 / "historian.csv").write_bytes(b"t,x\n0,1\n")
    gold = dict(kind="diagnosis", label="identified", faults=["worn_pump"],
                magnitudes={"worn_pump": dict(value=16.4, tol=1.0)}, tol_source="harness_tol_floor",
                source="harness: task.faults")
    run = data / "runs" / ("a6-k13104" if dev else "cal-test")
    rec = _rec(best=dict(id="worn_pump@P1", converged=False, stop="budget", chi2=120.0),
               cf=_cf(dict(id="worn_pump@P1", ended="allowance", source_chi2=130.0, chi2=120.0,
                           rounds=[dict(round=1, chi2=120.0, stop="budget")])))
    rec.update(gold=gold, bundle_sha256={"historian.csv": hashlib.sha256(b"t,x\n0,1\n").hexdigest()},
               agentview_hash=agentview_hash(), version="0.1.0", settings=["documented"], speedups={},
               pairs_option="auto", budget_cpu_s=2700.0, fit_check=dict(T_fit=1.25, per_tag={}),
               t_fit=dict(applied=1.25), screened=[], pair_rule=dict(fit_pairs=False),
               hypotheses=[dict(id="worn_pump@P1", mode="full", setting="documented", stop="budget", converged=False,
                                njac=4, chi2=130.0),
                           dict(id="worn_pump@P1", mode="full", setting="documented", stop="budget", converged=False,
                                njac=4, chi2=120.0)])
    (run / item.replace("/", "__")).mkdir(parents=True)
    _write_record(run, item, rec)
    with open(run / "results.jsonl", "w", encoding="utf-8") as fh:
        fh.write(json.dumps(dict(id=item, k=k, gold=gold, decision="REJECT",
                                 command="py -P -m agentview decide b --gold g --scope F3/G-ind --out o")) + "\n")
    return item, k, run, rec


def _write_record(run, item, rec):
    with open(run / item.replace("/", "__") / "decision.json", "w", encoding="utf-8") as fh:
        json.dump(rec, fh)


def _stub_decide(new_decision="ACCEPT", ended="converged", seen=None, raise_inside=False, continuation=True):
    """A stand-in decide: the record the run reads, continued to convergence or cut. It calls decide's continuation
    (decide.pipeline.continue_fits, as full_pass does) on a stand-in search with no budget-stopped world, so the
    diagnostic's account starts."""
    from agentview.decide import band, pipeline

    def decide_fn(r1, gold, out, argv, tag, scope):
        if continuation:
            pipeline.continue_fits(_clock_search(), [], "documented")
        if seen is not None:
            seen.append(dict(argv=list(argv), installed=pipeline.continue_fits.__qualname__,
                             BAND_ROUNDS=band.BAND_ROUNDS, BAND_BUDGET_S=band.BAND_BUDGET_S, gold=gold, r1=r1))
        if raise_inside:
            raise RuntimeError("the stand-in decide failed")
        rec = copy.deepcopy(_stub_decide.base)
        rec["decision"] = new_decision
        rec["reasons"] = [] if new_decision == "ACCEPT" else rec["reasons"]
        w = rec["continued_fits"]["worlds"][0]
        w["rounds"] = w["rounds"] + [dict(round=2, chi2=110.0, stop="converged")]
        w.update(ended=ended, chi2=110.0, converged=ended == "converged")
        rec["hypotheses"] = rec["hypotheses"] + [dict(rec["hypotheses"][-1], chi2=110.0, stop="converged",
                                                      converged=True)]
        rec["best"] = dict(rec["best"], converged=ended == "converged", chi2=110.0,
                           stop="converged" if ended == "converged" else "budget")
        os.makedirs(out, exist_ok=True)
        with open(os.path.join(out, "decision.json"), "w", encoding="utf-8") as fh:
            json.dump(rec, fh)
        return rec, "python -P -m agentview decide (stand-in)"

    return decide_fn


def _args(item, run, diagnostic="continued_fit", attempt=1, name="h3b-a11-test", dev=False):
    argv = ["run", "--name", name, "--runs", str(run), "--id", item, "--diagnostic", diagnostic, "--attempt",
            str(attempt), "--t-fit", "1.25", "--why", "the best world stopped on budget"]
    return D.build_parser().parse_args(argv + (["--dev"] if dev else []))


def _lines(name="h3b-a11-test"):
    return D.read_lines(os.path.join(D.out_root(name), D.LINES))


def _done_run(tmp_path, monkeypatch):
    item, k, run, rec = _setup_run(tmp_path, monkeypatch)
    _stub_decide.base = rec
    seen = []
    assert D.cmd_run(_args(item, run), decide_fn=_stub_decide(seen=seen)) == 0
    return item, k, run, rec, seen


def test_a_run_writes_a_line(tmp_path, monkeypatch):
    frozen = _frozen_functions()
    item, k, run, rec, seen = _done_run(tmp_path, monkeypatch)
    assert _frozen_values() == FROZEN and _frozen_functions() == frozen  # restored after the run
    assert seen[0]["installed"] == "ContinuedFit.continue_fits" and seen[0]["BAND_ROUNDS"] == D.ROUNDS_UNCAPPED
    assert seen[0]["BAND_BUDGET_S"] == 0.0  # the account started: the band check draws on it
    assert seen[0]["argv"] == ["--t-fit", "1.25", "--budget-cpu-s", "2700.0"]  # the record's budget: it replays
    assert seen[0]["gold"] == rec["gold"] and seen[0]["r1"].replace("\\", "/").endswith(f"avmin-cal/k{k}/r1")
    (line,) = _lines()
    assert D.check_line(line) == []
    assert (line["id"], line["diagnostic"], line["attempt"], line["status"]) == (item, "continued_fit", 1, "done")
    assert line["outcome"]["decision"] == "ACCEPT" and line["t_fit"] == 1.25 and line["version"] == "0.1.0"
    assert line["agentview_hash"] == rec["agentview_hash"] and line["development"] is False
    assert line["replay"]["ok"] and line["base"]["decision"] == "REJECT"
    assert line["account"]["cap_cpu_s"] == 2700.0 and line["cap_cpu_s"] == 2700.0
    names = {o["name"] for o in line["overrides"]}
    assert names >= {"agentview.decide.pipeline.CONT_ROUNDS", "agentview.decide.band.BAND_BUDGET_S",
                     "agentview.decide.band.BAND_ROUNDS", "decide --budget-cpu-s"}
    assert "agentview.fit.expected.expected_one(rounds_max=)" not in names  # a REJECT: the margin's rounds frozen
    why = {o["name"]: o["why"] for o in line["overrides"]}  # review of 60315e8, F6: the frozen allowance's own rule
    assert "1,200 CPU-s from the stage's start" in why["agentview.decide.pipeline.CONT_BUDGET_S"]
    assert line["cpu_s"] == line["runner_cpu_s"]  # the re-decide ran in the runner's process
    assert line["cpu_of"].startswith("the runner process, the re-decide(s) included")
    w = next(x for x in line["worlds"] if x["role"] == "the best world")
    assert (w["end"], w["counts"], w["chi2_record"]) == ("converged", True, 120.0)
    w = next(x for x in line["worlds"] if x["role"] == "continued (full pass)")
    assert (w["end"], w["counts"], w["chi2_record"], w["chi2"]) == ("converged", False, 120.0, 110.0)
    assert os.path.isfile(os.path.join(D.line_folder("h3b-a11-test", item, "continued_fit", 1), "line.json"))
    # a second start of the same job writes nothing more
    assert D.cmd_run(_args(item, run), decide_fn=_stub_decide()) == 0 and len(_lines()) == 1


def test_the_reader_reads_a_done_line(tmp_path, monkeypatch):
    R = _reader()
    item, k, run, rec, _ = _done_run(tmp_path, monkeypatch)
    plant = dict(archetype="station", control=None, drive=[True, False])
    reg = R._line_like("x", rec, 1.25, regraded=("REJECT", rec["reasons"]))
    draw = dict(id=item, k=k, plant=plant, decision_json=rec, regrade=reg, regrade_status="reproduces", rerun=None)
    (line,) = _lines()
    assert line["commit"] == H.git_head() and D.COMMIT_RE.match(line["commit"])
    ex = dict(version="0.1.0", agentview_hash=rec["agentview_hash"], commit=line["commit"])
    rows, vs = R.run([draw], _lines(), 1.25, expect=ex)
    assert "continued_fit" in rows[0]["applicable"]
    assert rows[0]["results"]["continued_fit"] == dict(status="done", attempt=1, decision="ACCEPT", reasons=[],
                                                       changes=True)
    assert rows[0]["traced"] and vs[R.TYPES[1]]["verdict"] == "FAIL"
    # the reader's commit check reads the runner's 'commit' (not 'version', agentview's 0.1.0), and the line's
    # agentview_hash against its record's
    for bad in (dict(ex, commit="0000000"), dict(ex, commit="0.1.0")):
        with pytest.raises(R.Refused, match="commit"):
            R.run([draw], _lines(), 1.25, expect=bad)
    with pytest.raises(R.Refused, match="not its record's"):
        R.run([dict(draw, decision_json=dict(rec, agentview_hash="0" * 64))], _lines(), 1.25,
              expect=dict(commit=line["commit"]))
    # the line rests on the record read (the review of 229a6b0): its base is the draw's decision.json, as an absolute
    # path, and its base outcome the reader's; another calibration folder's record, or another outcome, is refused
    path = os.path.join(str(run), item.replace("/", "__"), "decision.json")
    assert os.path.isabs(line["base"]["record"]) and os.path.normcase(os.path.normpath(line["base"]["record"])) == \
        os.path.normcase(os.path.normpath(path))
    rows, _ = R.run([dict(draw, record_path=path)], _lines(), 1.25, expect=ex)
    assert rows[0]["traced"]
    with pytest.raises(R.Refused, match="rests on"):
        R.run([dict(draw, record_path=os.path.join(str(run) + "-old", "x", "decision.json"))], _lines(), 1.25,
              expect=ex)
    reg2 = R._line_like("x", rec, 1.25, regraded=("BAND_DEPENDENT", rec["reasons"]))
    with pytest.raises(R.Refused, match="base outcome"):
        R.run([dict(draw, regrade=reg2)], _lines(), 1.25, expect=ex)


def _unresolved_runs(tmp_path, monkeypatch):
    item, k, run, rec = _setup_run(tmp_path, monkeypatch)
    _stub_decide.base = rec
    with pytest.raises(D.Refused):  # attempt 2 only after attempt 1 did not finish
        D.cmd_run(_args(item, run, attempt=2), decide_fn=_stub_decide())
    assert D.cmd_run(_args(item, run), decide_fn=_stub_decide(new_decision="REJECT", ended="allowance")) == 0
    seen = []
    assert D.cmd_run(_args(item, run, attempt=2), decide_fn=_stub_decide(new_decision="REJECT", ended="allowance",
                                                                         seen=seen)) == 0
    return item, k, rec, seen


def test_an_unresolved_attempt_and_its_doubled_rerun(tmp_path, monkeypatch):
    item, k, rec, seen = _unresolved_runs(tmp_path, monkeypatch)
    l1, l2 = _lines()
    assert l1["status"] == "unresolved" and D.check_line(l1) == []
    assert "the best world" in l1["note"] and l1["account"]["cap_cpu_s"] == 2700.0
    assert seen[0]["argv"][-1] == "2700.0"  # the search replays at the record's budget; the account is doubled
    assert (l2["attempt"], l2["status"], l2["cap_cpu_s"], l2["account"]["cap_cpu_s"]) == (2, "unresolved", 5400.0,
                                                                                          5400.0)
    assert D.next_attempt(_lines(), item, "continued_fit") is None


def test_the_reader_reads_an_unresolved_rerun(tmp_path, monkeypatch):
    R = _reader()
    item, k, rec, _ = _unresolved_runs(tmp_path, monkeypatch)
    reg = R._line_like("x", rec, 1.25, regraded=("REJECT", rec["reasons"]))
    draw = dict(id=item, k=k, plant=dict(archetype="station", control=None, drive=[False]), decision_json=rec,
                regrade=reg, regrade_status="reproduces", rerun=None)
    rows, vs = R.run([draw], _lines()[:1], 1.25)
    assert rows[0]["pending"] and vs[R.TYPES[2]]["verdict"] == "NOT READ"
    rows, vs = R.run([draw], _lines(), 1.25)
    assert rows[0]["unresolved"] and vs[R.TYPES[2]]["verdict"] == "NOT CLEARED"


def test_a_failing_decide_writes_a_failed_line_and_restores_the_constants(tmp_path, monkeypatch):
    item, k, run, rec = _setup_run(tmp_path, monkeypatch)
    _stub_decide.base = rec
    frozen = _frozen_functions()
    assert D.cmd_run(_args(item, run), decide_fn=_stub_decide(raise_inside=True)) == 0
    (line,) = _lines()
    assert line["status"] == "failed" and "stand-in decide failed" in line["note"] and line["outcome"] is None
    assert D.check_line(line) == [] and _frozen_values() == FROZEN and _frozen_functions() == frozen


def test_a_re_decide_without_a_continuation_is_failed(tmp_path, monkeypatch):
    item, k, run, rec = _setup_run(tmp_path, monkeypatch)
    _stub_decide.base = rec
    assert D.cmd_run(_args(item, run), decide_fn=_stub_decide(continuation=False)) == 0
    (line,) = _lines()
    assert line["status"] == "failed" and "account never started" in line["note"]


def test_a_run_refuses_what_it_must(tmp_path, monkeypatch):
    item, k, run, rec = _setup_run(tmp_path, monkeypatch)
    _stub_decide.base = rec
    for argv_item, kw in (("cal/k13499", {}), ("new/k13104", {}), ("cal/k13504", dict(name="dev-x", dev=True))):
        with pytest.raises(D.Refused):
            D.cmd_run(_args(argv_item, run, **kw), decide_fn=_stub_decide())
    # a gold that is not the results row's (a magnitude, the tol's source)
    for change in (lambda g: g["magnitudes"]["worn_pump"].update(value=17.0), lambda g: g.update(tol_source="gate")):
        bad = copy.deepcopy(rec)
        change(bad["gold"])
        _write_record(run, item, bad)
        with pytest.raises(D.Refused, match="gold"):
            D.cmd_run(_args(item, run), decide_fn=_stub_decide())
    # a record at another agentview_hash (allowed with --dev only, and noted)
    _write_record(run, item, dict(rec, agentview_hash="0" * 64))
    with pytest.raises(D.Refused, match="agentview_hash"):
        D.cmd_run(_args(item, run), decide_fn=_stub_decide())
    # an outcome at T_fit that is not read (an ACCEPT), and a diagnostic that does not apply to it
    _write_record(run, item, dict(rec, decision="ACCEPT", reasons=[]))
    with pytest.raises(D.Refused, match="not a read outcome"):
        D.cmd_run(_args(item, run), decide_fn=_stub_decide())
    _write_record(run, item, rec)
    for diag in ("certified_reference", "pairs_all"):
        with pytest.raises(D.Refused, match="does not apply"):
            D.cmd_run(_args(item, run, diagnostic=diag), decide_fn=_stub_decide())
    conv = copy.deepcopy(rec)
    conv["best"].update(converged=True, stop="converged")
    _write_record(run, item, conv)
    with pytest.raises(D.Refused, match="does not apply"):
        D.cmd_run(_args(item, run), decide_fn=_stub_decide())
    _write_record(run, item, rec)
    # another bundle than the one the record read
    with open(os.path.join(D.bundle_dir(k), "historian.csv"), "wb") as fh:
        fh.write(b"t,x\n0,2\n")
    with pytest.raises(D.Refused, match="not the bundle"):
        D.cmd_run(_args(item, run), decide_fn=_stub_decide())
    assert _lines() == [] and not os.path.isdir(D.out_root("h3b-a11-test"))  # refused before any folder is made


def test_a_development_run_is_labelled(tmp_path, monkeypatch):
    item, k, run, rec = _setup_run(tmp_path, monkeypatch, dev=True)
    _stub_decide.base = rec
    with pytest.raises(D.Refused):  # a development run needs a dev- name
        D.cmd_run(_args(item, run, name="h3b-a11-test", dev=True), decide_fn=_stub_decide())
    _write_record(run, item, dict(rec, agentview_hash="0" * 64))  # A6's records are at an older hash: noted
    assert D.cmd_run(_args(item, run, name="dev-a11", dev=True), decide_fn=_stub_decide()) == 0
    (line,) = _lines("dev-a11")
    assert line["development"] is True and line["note"].startswith("DEVELOPMENT")
    assert "is not this tree's" in line["note"]


def test_a_pairs_all_lines_cpu_counts_its_decides(tmp_path, monkeypatch):
    """Review of 60315e8, F5: pairs_all's decide runs in a subprocess (avmin_harness.run_avmin), which the runner's
    process clock does not see: the line's cpu_s adds the decide's own (decide_cpu_s, the record's cost.cpu_s), cpu_of
    says so, and runner_cpu_s is the runner's alone (at 60315e8 cpu_s was the runner's only, a tiny share of the
    cap)."""
    item, k, run, rec = _setup_run(tmp_path, monkeypatch)
    rec.update(pair_rule=dict(fit_pairs=True), screened=[dict(hyp="leak+worn_pump@P1")])
    _write_record(run, item, rec)
    new = dict(copy.deepcopy(rec), decision="ACCEPT", reasons=[], pairs_option="all", cost=dict(cpu_s=1234.5),
               best=dict(rec["best"], converged=True, stop="converged"))
    seen = []

    def run_avmin(it, out, extra):
        seen.append(list(extra))
        return copy.deepcopy(new), 1.0, "py -P -m agentview decide (stand-in)", 0

    assert D.cmd_run(_args(item, run, diagnostic="pairs_all"), run_avmin=run_avmin) == 0
    (line,) = _lines()
    assert seen and line["status"] == "done" and line["decide_cpu_s"] == 1234.5
    assert line["cpu_s"] == pytest.approx(line["runner_cpu_s"] + 1234.5) and 0.0 <= line["runner_cpu_s"] < 1234.5
    assert "subprocess" in line["cpu_of"] and "decide_cpu_s" in line["cpu_of"]


def test_decide_in_process_runs_agentviews_own_command_on_a_neutral_copy(tmp_path, monkeypatch):
    """decide_in_process: a neutral copy of the bundle (no task.json), the gold beside it, agentview's own command
    line (agentview.__main__.main) in an empty working folder, the outputs copied, the copy removed."""
    import agentview.__main__ as avm

    data = tmp_path / "avmin"
    monkeypatch.setattr(H, "DATA", str(data).replace("\\", "/"))
    r1 = tmp_path / "r1"
    r1.mkdir()
    (r1 / "historian.csv").write_text("t,x\n", encoding="utf-8")
    (r1 / "task.json").write_text("{}", encoding="utf-8")
    seen = {}

    def fake_main(argv):
        seen.update(argv=list(argv), cwd=os.getcwd(), files=sorted(os.listdir(argv[1])))
        with open(argv[argv.index("--gold") + 1], encoding="utf-8") as fh:
            seen["gold"] = json.load(fh)
        o = argv[argv.index("--out") + 1]
        os.makedirs(o, exist_ok=True)
        with open(os.path.join(o, "decision.json"), "w", encoding="utf-8") as fh:
            json.dump(dict(decision="ACCEPT", reasons=[], agentview_hash="h"), fh)
        return 0

    monkeypatch.setattr(avm, "main", fake_main)
    cwd0 = os.getcwd()
    out = tmp_path / "out"
    rec, cmd = D.decide_in_process(str(r1), dict(label="no_fault"), str(out), ["--t-fit", "1.25"], "tag", "F3/G-ind")
    a = seen["argv"]
    assert a[0] == "decide" and a[2] == "--gold" and a[4:6] == ["--scope", "F3/G-ind"] and a[6] == "--out"
    assert a[8:] == ["--t-fit", "1.25"] and seen["files"] == ["historian.csv"]  # task.json is not copied
    assert seen["gold"] == dict(label="no_fault")
    base = os.path.dirname(a[1])  # the neutral copy: <data>/tmp/<hash>/{b, g, cwd, out}
    assert os.path.normcase(seen["cwd"]) == os.path.normcase(os.path.join(base, "cwd"))
    assert os.path.normcase(a[3]) == os.path.normcase(os.path.join(base, "g", "gold.json"))
    assert os.getcwd() == cwd0 and rec["decision"] == "ACCEPT" and cmd.startswith("python -P -m agentview decide")
    assert os.path.isfile(out / "decision.json") and os.path.isfile(out / "run_provenance.json")
    assert not os.path.isdir(base)  # the neutral copy is removed


# ----------------------------------------------------------------------------------------------- the jobs


def test_the_jobs_file(tmp_path, monkeypatch):
    item, k, run, rec = _setup_run(tmp_path, monkeypatch)
    reading = dict(development=False, t_fit=1.25, rows=[
        dict(id=item, decision="REJECT", applicable={"continued_fit": "the best world stopped on budget",
                                                     "pairs_all": "the screen left 3 pair(s) unfitted"}),
        dict(id="cal/k13507", decision="ACCEPT", applicable={})])
    rp = tmp_path / "reading.json"
    rp.write_text(json.dumps(reading), encoding="utf-8")
    argv = ["jobs", "--name", "h3b-a11-test", "--reading", str(rp), "--cal", str(run), "--t-fit", "1.25",
            "--python", "py.exe"]
    assert D.main(argv) == 0
    jobs = D._json(os.path.join(H.DATA, "jobs", "h3b-a11-test.json"))
    from courtesy_run import check_jobs

    assert check_jobs(jobs)
    assert [j["name"] for j in jobs] == ["h3b-a11-test-k13504-continued_fit-a1", "h3b-a11-test-k13504-pairs_all-a1"]
    c = jobs[0]["cmd"]
    assert c[:5] == ["py.exe", "-B", "-P", "research/avmin_diagnostics.py", "run"]
    assert c[c.index("--attempt") + 1] == "1" and c[c.index("--t-fit") + 1] == "1.25"
    assert jobs[0]["cwd"] == H.ROOT.replace("\\", "/") and jobs[0]["env"]["OPENBLAS_NUM_THREADS"] == "1"
    assert jobs[0]["env"]["PYTHONPATH"] == H.ROOT.replace("\\", "/")
    assert D.main(argv) == 1  # the jobs file exists: refused
    # after attempt 1: continued_fit unresolved, pairs_all done -> one attempt-2 job
    root = D.out_root("h3b-a11-test")
    os.makedirs(root, exist_ok=True)
    base = dict(t_fit=1.25, version="0.1.0", agentview_hash="h", commit="abc1234")
    D.append_line(os.path.join(root, D.LINES), dict(base, id=item, diagnostic="continued_fit", attempt=1,
                                                    status="unresolved", outcome=None))
    D.append_line(os.path.join(root, D.LINES), dict(base, id=item, diagnostic="pairs_all", attempt=1, status="done",
                                                    outcome=dict(decision="REJECT", reasons=[])))
    with pytest.raises(D.Refused):  # one line per draw, diagnostic and attempt
        D.append_line(os.path.join(root, D.LINES), dict(base, id=item, diagnostic="pairs_all", attempt=1,
                                                        status="done", outcome=dict(decision="REJECT", reasons=[])))
    assert D.main(argv + ["--jobs-file", os.path.join(H.DATA, "jobs", "h3b-a11-test-a2.json")]) == 0
    jobs2 = D._json(os.path.join(H.DATA, "jobs", "h3b-a11-test-a2.json"))
    assert [j["name"] for j in jobs2] == ["h3b-a11-test-k13504-continued_fit-a2"]
    # a jobs file outside the data root (a prefix without its separator) is refused
    assert D.main(argv + ["--jobs-file", H.DATA + "-old/x.json"]) == 1 and not os.path.exists(H.DATA + "-old")
    # a reading at another T_fit, a development reading without --dev, or a hand list without --dev, is refused
    rp.write_text(json.dumps(dict(reading, t_fit=1.5)), encoding="utf-8")
    assert D.main(argv[:-2] + ["--jobs-file", os.path.join(H.DATA, "jobs", "x.json")]) == 1
    rp.write_text(json.dumps(dict(reading, development=True)), encoding="utf-8")
    assert D.main(argv[:-2] + ["--jobs-file", os.path.join(H.DATA, "jobs", "y.json")]) == 1
    rp.write_text(json.dumps(reading["rows"]), encoding="utf-8")
    assert D.main(argv[:-2] + ["--jobs-file", os.path.join(H.DATA, "jobs", "z.json")]) == 1
    rp.write_text(json.dumps(dict(rows=reading["rows"])), encoding="utf-8")
    assert D.main(argv[:-2] + ["--jobs-file", os.path.join(H.DATA, "jobs", "z.json")]) == 1
    assert not glob.glob(os.path.join(H.DATA, "jobs", "[xyz].json"))


def test_development_jobs_from_a_hand_list_and_the_glob_checks(tmp_path, monkeypatch):
    item, k, run, rec = _setup_run(tmp_path, monkeypatch, dev=True)
    rp = tmp_path / "reading.json"
    rp.write_text(json.dumps([dict(id=item, applicable=["continued_fit"])]), encoding="utf-8")
    runs = str(tmp_path / "avmin" / "runs" / "a6-k1310?")
    argv = ["jobs", "--dev", "--name", "dev-a11", "--reading", str(rp), "--dev-runs", runs, "--t-fit", "1.25",
            "--python", "py.exe"]
    assert D.main(argv) == 0
    (job,) = D._json(os.path.join(H.DATA, "jobs", "dev-a11.json"))
    c = job["cmd"]
    assert c[c.index("--runs") + 1] == str(run).replace("\\", "/") and "--dev" in c
    # the glob: for --dev only; never a calibration folder; never a folder with rows outside the A6 ids; one folder
    with pytest.raises(D.Refused, match="--dev"):
        D.find_run_of(runs, item)
    assert D.find_run_of(runs, item, dev=True) == str(run)
    twin = tmp_path / "avmin" / "runs" / "a6-k13105"
    twin.mkdir()
    (twin / "results.jsonl").write_text(json.dumps(dict(id=item)) + "\n", encoding="utf-8")
    with pytest.raises(D.Refused, match="2 run folders"):
        D.find_run_of(runs, item, dev=True)
    (twin / "results.jsonl").write_text(json.dumps(dict(id="cal/k13600")) + "\n", encoding="utf-8")
    with pytest.raises(D.Refused, match="outside the fresh block"):
        D.find_run_of(runs, item, dev=True)
    (twin / "results.jsonl").unlink()
    (twin / "walk.json").write_text("{}", encoding="utf-8")
    with pytest.raises(D.Refused, match="walk.json"):
        D.find_run_of(runs, item, dev=True)


def test_the_line_format_matches_the_readers_expectations():
    """Section 4.5's keys, as precondition_read.py reads them (read_draw, final_lines): copied here, so the check runs
    without the reader too."""
    ok = dict(id="cal/k13504", diagnostic="certified_reference", attempt=2, status="done", t_fit=1.25,
              version="0.1.0", agentview_hash="h", outcome=dict(decision="REJECT", reasons=[dict(rule="R2m")]),
              commit="837353a")
    assert D.check_line(ok) == []
    for bad in (dict(ok, status="pending"), dict(ok, attempt=3), dict(ok, outcome=None), dict(ok, t_fit="1.25"),
                dict(ok, diagnostic="other"), dict(ok, id="k13504"), dict(ok, version=None),
                dict(ok, outcome=dict(decision="NEEDS_RERUN", reasons=[])), dict(ok, commit=None),
                dict(ok, commit="unknown"), dict(ok, commit="0.1.0")):
        assert D.check_line(bad)
    assert D.check_line(dict(ok, status="unresolved", outcome=None)) == []
    lines = [dict(ok, attempt=1, status="unresolved"), ok]
    assert D.final_line(lines, "cal/k13504", "certified_reference")["attempt"] == 2
    assert D.next_attempt(lines[:1], "cal/k13504", "certified_reference") == 2
    assert D.next_attempt([dict(ok, attempt=1)], "cal/k13504", "certified_reference") is None
    assert D.next_attempt([], "cal/k13504", "certified_reference") == 1
