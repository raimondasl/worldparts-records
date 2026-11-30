"""Freeze-0b (sealed appendix A6.15): R2 on realisations 1 to 3, realisation 1 at the screen, the slot order, the
redraw limit per cell, the status display, the public-updates listing, the row verification and checkpoint migration,
and the regeneration check. Every test runs on synthetic draws and fake jobs (no model is evaluated)."""

from __future__ import annotations

import hashlib
import json
import os
import pickle
import shutil
import threading
from dataclasses import dataclass, field
from types import SimpleNamespace

import pytest

from validation.sequential import PASS

STATION = ("R-a", "R-b", "R2")


# ------------------------------------------------------------------------------------------ R2 on r1..r3


def _pass(e, k):
    """Synthetic pass flags: the oracle fails realisation 1 (so r1..r3 are 2, 3, 4); R-a and R-b both fail 3 and
    each fails one realisation more; R2 fails 3; the naive estimator always fails."""
    if e == "oracle":
        return k != 1
    if e == "R-a":
        return k not in (3, 60)
    if e == "R-b":
        return k not in (3, 61)
    if e == "R2":
        return k != 3
    return False


def _job(path, k, ests):
    out = {e: {"pass": _pass(e, k)} for e in ests}
    out["_seconds"] = {}
    return out


def _agg(rep, upto, names, tol_ok):
    rep.realisations = {k: {e: upto[k][e]["pass"] for e in list(names) + ["naive"] if e in upto[k]}
                        for k in sorted(upto)}
    flags = {"label": [True for k in sorted(upto) if "oracle" in upto[k]]}
    for e in names:
        flags[e] = [upto[k][e]["pass"] for k in sorted(upto) if e in upto[k]] if tol_ok else None
    flags["naive"] = [not upto[k]["naive"]["pass"] for k in sorted(upto) if "naive" in upto[k]] if tol_ok else None
    return flags


class _Runner:
    def __init__(self):
        self.jobs = []

    def map(self, jobs, prio=None, on_result=None):
        from validation.seqval import job_guarded

        out = []
        for i, (fn, args) in enumerate(jobs):
            a = args[1:] if fn is job_guarded else args  # (fn_job, path, k, ests) for R2 on r1..r3
            self.jobs.append((a[1], tuple(a[2])))
            r = fn(*args)
            if on_result:
                on_result(i, r)
            out.append(r)
        return out

    def call(self, fn, *args, prio=None):
        return self.map([(fn, args)])[0]


def _validate(ck, refs=STATION, family="F3", job=_job, start_r2=None):
    """What validation.seqval.validate_f12 does around the rule: the sequential loop, then, for an accepted draw,
    R2 on r1..r3 (``_r2_first_three``)."""
    from validation.seqval import _r2_first_three, _sequential
    from validation.validate import Report

    task = SimpleNamespace(task_id="syn", family=family, stratum="single")
    rep = Report(task_id="syn", family=family, stratum="single")
    rt, started = _Runner(), []
    start = start_r2 or (lambda: started.append(1))
    plan, results, last, n = _sequential(rt, ck, task, rep, refs=refs, oracle_rates=("label",), aggregate=_agg,
                                         fn_job=job, start_r2=start, prio=0, log=lambda *a: None, tag="syn")
    assert plan.rules()["reference_pass"] == PASS and "R2" not in plan.started
    _r2_first_three(rt, ck, task, last, results, n, refs=refs, started=plan.started, aggregate=_agg, fn_job=job,
                    start_r2=start, prio=0, log=lambda *a: None, tag="syn")
    return last, rt, started, n


def test_first_oracle_passing_and_where_r2_must_run():
    from validation.seqval import first_oracle_passing, r2_first_needed

    reals = {1: {"oracle": False}, 2: {"oracle": True, "R-a": False, "R-b": False},
             3: {"oracle": True, "R-a": True, "R-b": False}, 4: {"oracle": True, "R-a": False},
             5: {"oracle": True, "R-a": False, "R-b": False}}
    assert first_oracle_passing(reals) == [2, 3, 4]
    # 2: both fail; 3: R-a passes; 4: R-b has no result there, which counts as not passing; 5 is not r1..r3
    assert r2_first_needed(reals, STATION) == [2, 4]
    assert r2_first_needed(reals, ("R-a", "R-b")) == []  # filtration and train: R2 does not apply
    reals[2]["R2"] = False  # a result, whatever it is, is enough
    assert r2_first_needed(reals, STATION) == [4]


def test_r2_runs_on_r1_to_r3_where_r_a_and_r_b_both_fail_and_only_adds_rows(tmp_path):
    """F3: R2 is needed on r2 (realisation 3); its consistent set is task level, so it evaluates every realisation
    1..n of the stop (review of 2026-09-26, finding 1), and only realisation 3's pass is recorded."""
    from generators.truthfile import truth_document
    from validation.seqval import Checkpoint

    ck = Checkpoint(str(tmp_path / "ck"))
    rep, rt, started, n = _validate(ck)
    assert rep.info["r2_first_three"] == {"realisations": [2, 3, 4], "ran": [3], "passes": {3: False},
                                          "evaluated": list(range(1, n + 1)), "consistent": None}
    assert started == [1] and ("R2" not in rep.realisations[2]) and rep.realisations[3]["R2"] is False
    assert [j for j in rt.jobs if "R2" in j[1]] == [(k, ("R2",)) for k in range(1, n + 1)]
    rows = ck.rows()
    assert [(r["k"], r["est"]) for r in rows if r["est"] == "R2"] == [(k, "R2") for k in range(1, n + 1)]
    assert all(r["est"] == "R2" for r in rows[-n:])
    before = open(ck.file(ck.ROWS), encoding="utf-8").read()
    # truth.json: R2 is null on r1 and r3 (R-a passes there) and a result on r2, where R-a and R-b both fail
    task = SimpleNamespace(family="F3", archetype="station", task_id="syn")
    rep.truth = dict(label="no_fault", faults=[], magnitudes={}, resolving=[])
    doc, ks = truth_document(task, rep)
    assert ks == [2, 3, 4] and doc["r2_applies"] is True
    assert [doc["realisations"][r]["reference_pass"]["R2"] for r in ("r1", "r2", "r3")] == [None, False, None]
    for r in doc["realisations"].values():  # the public grader's rule (INTERFACE.md, reference_pass)
        rp = r["reference_pass"]
        assert not (rp["R-a"] is False and rp["R-b"] is False and rp["R2"] is None)
    # a resumed validation replays every row, decides the same, and runs nothing: no row is added or changed
    rep2, rt2, started2, n2 = _validate(ck)
    assert n2 == n and rt2.jobs == [] and rep2.info["r2_first_three"] == rep.info["r2_first_three"]
    assert rep2.realisations == rep.realisations
    assert open(ck.file(ck.ROWS), encoding="utf-8").read() == before


def test_r2_rows_after_the_stop_leave_the_existing_rows_untouched(tmp_path):
    """The rows a validation wrote before the change are a prefix of the rows after it."""
    from validation.seqval import Checkpoint, _sequential
    from validation.validate import Report

    ck = Checkpoint(str(tmp_path / "ck"))
    task = SimpleNamespace(task_id="syn", family="F3", stratum="single")
    _sequential(_Runner(), ck, task, Report(task_id="syn", family="F3", stratum="single"), refs=STATION,
                oracle_rates=("label",), aggregate=_agg, fn_job=_job, start_r2=lambda: None, prio=0,
                log=lambda *a: None, tag="syn")
    old = open(ck.file(ck.ROWS), encoding="utf-8").read()
    _, _, _, n = _validate(ck)
    new = open(ck.file(ck.ROWS), encoding="utf-8").read()
    added = new[len(old):].splitlines()
    assert new.startswith(old) and len(added) == n and all('"est": "R2"' in ln for ln in added)


def test_f1_r2_runs_only_where_needed(tmp_path):
    """F1 grades each realisation on its own against the oracle's tolerances: R2 runs on realisation 3 only."""
    from validation.seqval import Checkpoint

    ck = Checkpoint(str(tmp_path / "ck"))
    rep, rt, started, n = _validate(ck, family="F1")
    assert rep.info["r2_first_three"] == {"realisations": [2, 3, 4], "ran": [3], "passes": {3: False},
                                          "evaluated": [3]}
    assert [j for j in rt.jobs if "R2" in j[1]] == [(3, ("R2",))]
    assert [(r["k"], r["est"]) for r in ck.rows() if r["est"] == "R2"] == [(3, "R2")]


def test_no_r2_on_filtration_plants_and_r2_applies_false(tmp_path):
    from generators.truthfile import r2_applies
    from validation.seqval import Checkpoint

    rep, rt, started, _ = _validate(Checkpoint(str(tmp_path / "ck")), refs=("R-a", "R-b"))
    assert rep.info["r2_first_three"]["ran"] == [] and started == [] and not any("R2" in j[1] for j in rt.jobs)
    assert r2_applies(SimpleNamespace(archetype="filtration")) is False
    assert r2_applies(SimpleNamespace(archetype="train")) is False
    assert r2_applies(SimpleNamespace(archetype="station")) is True


# ------------------------------------------------------------------------------------------ content hash


def test_the_content_hash_and_its_manifest():
    import validation.seqval as S
    from generators.freeze import content_manifest

    full = S.code_hash_full()
    assert len(full) == 64 and S.code_hash() == full[:16]
    files = dict(S.content_files())
    assert "validation/seqval.py" in files and "generators/draws.py" in files
    for tool in ("generators/freeze.py", "generators/regen.py", "generators/devset.py", "generators/truthfile.py"):
        assert tool not in files and tool in S._NOT_HASHED
    with open(os.path.join(S._ROOT, "validation", "seqval.py"), "rb") as fh:
        assert files["validation/seqval.py"] == hashlib.sha256(fh.read().replace(b"\r\n", b"\n")).hexdigest()
    text = content_manifest().splitlines()
    assert text[0] == f"# content hash {full} (validation.seqval.code_hash = {full[:16]})"
    assert len(text) == 3 + len(files) and text[3].endswith("  opsim/__init__.py")


# ------------------------------------------------------------------------------------------ the slot flow (fakes)


@dataclass
class FakeTask:
    task_id: str
    attempt: int
    family: str = "F3"
    archetype: str = "station"
    stratum: str | None = None
    seed: int = 0
    faults: list = field(default_factory=list)


class FakeRT:
    """The runner interface of generators.scheduler.Runtime, in the calling thread; it records each call's priority."""

    def __init__(self):
        self.calls = []

    def call(self, fn, *args, prio=None):
        self.calls.append((getattr(fn, "__name__", "?"), prio))
        return fn(*args)

    def map(self, jobs, prio=None, on_result=None):
        out = []
        for i, (fn, args) in enumerate(jobs):
            out.append(self.call(fn, *args, prio=prio))
            if on_result:
                on_result(i, out[-1])
        return out


@pytest.fixture
def fakes(monkeypatch):
    """Fake draws, screens, bundle writes and validations. ``plan[(task_id, attempt)]`` gives the screen's
    rejections ('screen'), the validation's verdict ('valid'), and the realisations the oracle fails ('fail')."""
    import generators.devset as D
    import generators.options as O
    import generators.scheduler as Sch
    from validation.validate import Report

    plan = {}
    trace = []
    lock = threading.Lock()

    def fake_draw(path, slot, set_seed, stream, attempt):
        with open(os.path.join(path, "task.pkl"), "wb") as fh:
            pickle.dump(FakeTask(slot.task_id, attempt), fh)
        return dict(status="ok", faults=[])

    def fake_screen(rt, ck, task, prio, log=print, tag=None):
        with lock:
            trace.append(("screen", task.task_id, task.attempt, prio))
        rej = plan.get((task.task_id, task.attempt), {}).get("screen", [])
        return [tuple(r) for r in rej], {"fake": task.attempt}

    def fake_write(rt, ck_path, slot, set_name, bundles_root, name, k, options, prio):
        task = Sch.load_task(ck_path)
        tmp = os.path.join(bundles_root, ".tmp", set_name, slot.task_id, name)
        if os.path.isdir(tmp):
            shutil.rmtree(tmp)
        os.makedirs(os.path.join(tmp, "data"))
        with open(os.path.join(tmp, "task.json"), "w", encoding="utf-8", newline="\n") as fh:
            json.dump({"task_id": slot.task_id}, fh)  # task.json does not depend on the realisation
        with open(os.path.join(tmp, "data", "historian.csv"), "w", encoding="utf-8", newline="\n") as fh:
            fh.write(f"{slot.task_id} attempt {task.attempt} realisation {k}\n")
        return D.dir_bytes(tmp), D.realisation_digest(tmp), tmp

    def fake_validate(rt, ck, task, prio, log=print, tag=None, n_max=200):
        with lock:
            trace.append(("validate", task.task_id, task.attempt, prio))
        p = plan.get((task.task_id, task.attempt), {})
        rep = Report(task_id=task.task_id, family="F3", stratum=None)
        fail = set(p.get("fail", ()))
        rep.realisations = {k: {"oracle": k not in fail, "R-a": True, "R-b": True, "naive": False}
                            for k in range(1, 76)}
        rep.truth = dict(label="no_fault", faults=[], magnitudes={}, resolving=[])
        rep.info["sequential"] = {"n": 75}
        ok = p.get("valid", True)
        rep.accepted = ok
        rej = [] if ok else [("reference_pass", "R-a,R-b", "fake")]
        rep.rejections = rej
        return rep, "validation", rej, ok

    monkeypatch.setattr(Sch, "job_draw", fake_draw)
    monkeypatch.setattr(D, "screen_draw", fake_screen)
    monkeypatch.setattr(D, "write_realisation", fake_write)
    monkeypatch.setattr(D, "validate_screened", fake_validate)
    monkeypatch.setattr(D, "f3_options", lambda task: None)
    monkeypatch.setattr(O, "f3_options", lambda task: None)
    return SimpleNamespace(plan=plan, trace=trace)


def _roots(tmp_path):
    return str(tmp_path / "bundles"), str(tmp_path / "truth"), str(tmp_path / "work")


def _log_of(work, task_id):
    from generators.devset import _read_log

    return _read_log(os.path.join(work, "dev", f"{task_id}.attempts.jsonl"))


def _hist(bundles, task_id, r, where="dev"):
    with open(os.path.join(bundles, where, task_id, r, "data", "historian.csv"), encoding="utf-8") as fh:
        return fh.read().strip()


def test_realisation_1_is_written_at_the_screen_and_stays_when_the_oracle_passes_it(tmp_path, fakes):
    import generators.devset as D
    from generators.cells import slot_table
    from generators.truthfile import read_json
    from validation.seqval import code_hash, code_hash_full

    bundles, truth, work = _roots(tmp_path)
    slot = next(s for s in slot_table("dev") if s.task_id == "ops-f1-001")
    fakes.plan[("ops-f1-001", 0)] = {"screen": [("boolean_margin", "oracle", "fake")]}
    run = D.SlotRun(slot, 0, 20260924, "dev", bundles, truth, work)
    st = run.to_screened(FakeRT(), log=lambda *a: None)
    assert st["attempt"] == 1  # attempt 0 was rejected by its screen, logged with its rule
    recs = _log_of(work, "ops-f1-001")
    assert recs[0]["status"] == "rejected" and recs[0]["stage"] == "screen"
    assert recs[0]["rejections"][0][0] == "boolean_margin"
    assert os.listdir(os.path.join(bundles, "dev", "ops-f1-001")) == ["r1"]  # r1 only, before any validation
    assert _hist(bundles, "ops-f1-001", "r1") == "ops-f1-001 attempt 1 realisation 1"
    r1_digest = D.realisation_digest(os.path.join(bundles, "dev", "ops-f1-001", "r1"))
    ev = [r for r in _log_of(work, "ops-f1-001") if r.get("event")]
    assert [e["event"] for e in ev] == ["screen_passed", "r1_written"] and ev[1]["digest"] == r1_digest
    assert run.to_screened(FakeRT(), log=lambda *a: None)["attempt"] == 1  # idempotent: nothing is written again
    assert len([r for r in _log_of(work, "ops-f1-001") if r.get("event") == "r1_written"]) == 1
    assert run.validate(FakeRT(), st, log=lambda *a: None) is True
    assert D.realisation_digest(os.path.join(bundles, "dev", "ops-f1-001", "r1")) == r1_digest  # r1 stays
    assert [_hist(bundles, "ops-f1-001", r)[-1] for r in ("r1", "r2", "r3")] == ["1", "2", "3"]
    meta = read_json(os.path.join(truth, "dev", "ops-f1-001.meta.json"))
    assert meta["realisation_index"] == {"r1": 1, "r2": 2, "r3": 3} and meta["r1_moved_from"] is None
    assert meta["content_hash"] == code_hash() and meta["content_hash_full"] == code_hash_full()
    assert meta["attempt"] == 1 and meta["screen"] == {"fake": 1}
    doc = read_json(os.path.join(truth, "dev", "ops-f1-001.truth.json"))
    assert doc["r2_applies"] is True and list(doc["realisations"]) == ["r1", "r2", "r3"]
    assert run.run(FakeRT(), log=lambda *a: None) is True  # done: nothing more


def test_r1_moves_when_the_oracle_fails_realisation_1(tmp_path, fakes):
    import generators.devset as D
    from generators.cells import slot_table
    from generators.truthfile import read_json

    bundles, truth, work = _roots(tmp_path)
    slot = next(s for s in slot_table("dev") if s.task_id == "ops-f3-002")
    fakes.plan[("ops-f3-002", 0)] = {"fail": (1, 3)}
    assert D.SlotRun(slot, 8, 20260924, "dev", bundles, truth, work).run(FakeRT(), log=lambda *a: None) is True
    assert [_hist(bundles, "ops-f3-002", r) for r in ("r1", "r2", "r3")] == [
        f"ops-f3-002 attempt 0 realisation {k}" for k in (2, 4, 5)]
    kept = os.path.join(bundles, "dev-moved", "ops-f3-002-a0-r1")
    assert _hist(bundles, "ops-f3-002-a0-r1", "", where="dev-moved").endswith("realisation 1")  # never deleted
    ev = [r for r in _log_of(work, "ops-f3-002") if r.get("event") == "r1_moved"]
    assert len(ev) == 1 and ev[0]["from"] == 1 and ev[0]["to"] == 2
    assert ev[0]["old_digest"] == D.realisation_digest(kept)
    meta = read_json(os.path.join(truth, "dev", "ops-f3-002.meta.json"))
    assert meta["realisation_index"] == {"r1": 2, "r2": 4, "r3": 5} and meta["r1_moved_from"] == 1


def test_a_rejected_task_moves_to_dev_rejected_and_its_replacement_keeps_the_id(tmp_path, fakes):
    import generators.devset as D
    from generators.cells import slot_table

    bundles, truth, work = _roots(tmp_path)
    slot = next(s for s in slot_table("dev") if s.task_id == "ops-f2-001")
    fakes.plan[("ops-f2-001", 0)] = {"valid": False}
    assert D.SlotRun(slot, 4, 20260924, "dev", bundles, truth, work).run(FakeRT(), log=lambda *a: None) is True
    assert _hist(bundles, "ops-f2-001-a0", "r1", where="dev-rejected") == "ops-f2-001 attempt 0 realisation 1"
    assert _hist(bundles, "ops-f2-001", "r1") == "ops-f2-001 attempt 1 realisation 1"
    recs = _log_of(work, "ops-f2-001")
    assert [(r.get("attempt"), r.get("status") or r["event"]) for r in recs] == [
        (0, "screen_passed"), (0, "r1_written"), (0, "rejected"), (0, "bundle_rejected"), (1, "screen_passed"),
        (1, "r1_written"), (1, "later_written"), (1, "accepted")]
    assert recs[2]["stage"] == "validation" and recs[2]["rejections"][0][0] == "reference_pass"
    assert recs[3]["to"] == "dev-rejected/ops-f2-001-a0"


def test_a_bundle_move_cut_by_a_kill_is_finished_by_the_next_attempt(tmp_path, fakes):
    """The attempt is logged rejected but its bundle is still in dev/: the next attempt moves it out first."""
    import generators.devset as D
    from generators.cells import slot_table

    bundles, truth, work = _roots(tmp_path)
    slot = next(s for s in slot_table("dev") if s.task_id == "ops-f2-003")
    run = D.SlotRun(slot, 6, 20260924, "dev", bundles, truth, work)
    st = run.to_screened(FakeRT(), log=lambda *a: None)
    D._log(run.lpath, dict(run.base_record(0), status="rejected", stage="validation", rejections=[["x", "y", "z"]]))
    st = run.to_screened(FakeRT(), log=lambda *a: None)
    assert st["attempt"] == 1 and _hist(bundles, "ops-f2-003", "r1").endswith("attempt 1 realisation 1")
    assert _hist(bundles, "ops-f2-003-a0", "r1", where="dev-rejected").endswith("attempt 0 realisation 1")


def test_the_redraw_limit_counts_every_draw_of_the_cell(tmp_path, fakes):
    import generators.devset as D
    from generators.cells import slot_table

    bundles, truth, work = _roots(tmp_path)
    slots = [s for s in slot_table("dev") if s.cell == ("F1", "G-ind")]
    for a in range(3):
        fakes.plan[(slots[0].task_id, a)] = {"screen": [("plant", "generator", "fake")]}
    budget = D.CellBudget(slot_table("dev"), work, truth, limit=3)
    first = D.SlotRun(slots[0], 0, 20260924, "dev", bundles, truth, work, budget=budget)
    assert first.run(FakeRT(), log=lambda *a: None) is False  # its three draws were all rejected
    lines = []
    second = D.SlotRun(slots[1], 1, 20260924, "dev", bundles, truth, work, budget=budget)
    assert second.run(FakeRT(), log=lines.append) is False  # the cell's 100 (here 3) draws are used up
    assert any("NOT FILLED" in ln for ln in lines)
    ev = [r for r in _log_of(work, slots[1].task_id) if r.get("event") == "unfilled"]
    assert ev and ev[0]["draws"] == 3 and ev[0]["limit"] == 3 and ev[0]["cell"] == "F1/G-ind"
    # draws made before a run count: a new budget reads them from the files
    assert D.CellBudget(slot_table("dev"), work, truth, limit=3).used(("F1", "G-ind")) == 3
    st = D.slot_state(slots[1], work, truth, bundles)
    assert st["state"] == "unfilled" and "UNFILLED" in D.status_line(st)
    assert D.status_line(D.slot_state(slots[0], work, truth, bundles)).count("(plant)") == 3


def test_screens_of_all_slots_come_before_any_full_validation_and_validations_follow_slot_order(tmp_path, fakes):
    import generators.devset as D
    from generators.cells import CELLS
    from generators.scheduler import run_units

    bundles, truth, work = _roots(tmp_path)
    only = ["ops-f1-001", "ops-f1-002", "ops-f3-002", "ops-f3-004"]
    fakes.plan[("ops-f1-002", 0)] = {"valid": False}
    fakes.plan[("ops-f3-004", 0)] = {"screen": [("asimov", "oracle", "fake")]}
    units = D.set_units("dev", 20260924, bundles, truth, work, only=only)
    assert sorted(u.name for u in units if u.name.endswith(" screen")) == [f"{t} screen" for t in sorted(only)]
    assert all(u.after is not None for u in units if not u.name.endswith(" screen"))
    assert not any(u.limited for u in units)
    run_units(FakeRT(), units, max_active=1, log=lambda *a: None)
    assert all(u.error is None and u.result is True for u in units), [(u.name, u.error) for u in units]
    first_val = next(i for i, t in enumerate(fakes.trace) if t[0] == "validate")
    firsts = {(t[1], t[2]) for t in fakes.trace[:first_val] if t[0] == "screen"}
    assert {("ops-f1-001", 0), ("ops-f1-002", 0), ("ops-f3-002", 0), ("ops-f3-004", 1)} <= firsts
    # every screen job has the screen class, every validation job the slot order: cells in table order, then the time
    # its draw passed the screen
    for kind, _, _, prio in fakes.trace:
        assert prio[:2] == ((0, 0) if kind == "screen" else (0, 1))
    val = {(t[1], t[2]): t[3] for t in fakes.trace if t[0] == "validate"}
    assert val[("ops-f1-001", 0)][2] == CELLS.index(("F1", "G-ind")) < val[("ops-f3-002", 0)][2]
    passed = {}
    for tid in only:
        for r in _log_of(work, tid):
            if r.get("event") == "screen_passed":
                passed[(tid, r["attempt"])] = r["at"]
    for key, prio in val.items():
        assert prio[3] == passed[key]
    # the re-screen after a rejection keeps the screen class, and its replacement validates after it
    assert ("screen", "ops-f1-002", 1) in {(t[0], t[1], t[2]) for t in fakes.trace}
    assert ("validate", "ops-f1-002", 1) in {(t[0], t[1], t[2]) for t in fakes.trace}


def test_status_lines(tmp_path, fakes):
    import generators.devset as D
    from generators.cells import slot_table

    bundles, truth, work = _roots(tmp_path)
    slot = next(s for s in slot_table("dev") if s.task_id == "ops-f1-004")
    run = D.SlotRun(slot, 3, 20260924, "dev", bundles, truth, work)
    assert D.status_line(D.slot_state(slot, work, truth, bundles)).endswith("a0 not started")
    fakes.plan[("ops-f1-004", 0)] = {"valid": False}
    st = run.to_screened(FakeRT(), log=lambda *a: None)
    assert D.status_line(D.slot_state(slot, work, truth, bundles)).endswith("a0 r1 written")
    with open(os.path.join(st["ck"].path, "realisations.jsonl"), "w", encoding="utf-8") as fh:
        for k in (1, 2):
            for e in ("oracle", "R-a"):
                fh.write(json.dumps(dict(k=k, est=e, res={}, s=1.0)) + "\n")
    line = D.status_line(D.slot_state(slot, work, truth, bundles))
    assert "a0 validating (n 2: oracle 2, R-a 2); r1 written" in line
    run.validate(FakeRT(), st, log=lambda *a: None)
    run.to_screened(FakeRT(), log=lambda *a: None)
    line = D.status_line(D.slot_state(slot, work, truth, bundles))
    assert "rejected a0 (reference_pass) -> a1 r1 written" in line
    run.run(FakeRT(), log=lambda *a: None)
    assert "rejected a0 (reference_pass) -> accepted a1 (n 75; r1-r3 = realisations 1, 2, 3)" in D.status_line(
        D.slot_state(slot, work, truth, bundles))


# ------------------------------------------------------------------------------------------ public updates


def _manifest_of(bundles, set_name, task_id, rdir, name="r1"):
    out = {}
    for root, _, files in os.walk(rdir):
        for f in files:
            p = os.path.join(root, f)
            rel = os.path.relpath(p, rdir).replace(os.sep, "/")
            with open(p, "rb") as fh:
                out[f"{set_name}/{task_id}/{name}/{rel}"] = hashlib.sha256(fh.read()).hexdigest()
    return out


def test_public_updates_lists_new_unchanged_moved_and_replaced_bundles_and_truths(tmp_path, fakes):
    import generators.devset as D
    from generators.cells import slot_table
    from generators.freeze import manifest_digest, public_updates
    from validation.seqval import code_hash

    bundles, truth, work = _roots(tmp_path)
    table = {s.task_id: (i, s) for i, s in enumerate(slot_table("dev"))}

    def run(tid):
        i, s = table[tid]
        return D.SlotRun(s, i, 20260924, "dev", bundles, truth, work)

    # three slots screened and r1 written ("committed" below), then validated
    for tid in ("ops-f1-002", "ops-f3-002", "ops-f2-002"):
        run(tid).to_screened(FakeRT(), log=lambda *a: None)
    committed = {}
    for tid in ("ops-f1-002", "ops-f3-002", "ops-f2-002"):
        committed.update(_manifest_of(bundles, "dev", tid, os.path.join(bundles, "dev", tid, "r1")))
    fakes.plan[("ops-f1-002", 0)] = {"valid": False}  # rejected: replaced by attempt 1
    fakes.plan[("ops-f3-002", 0)] = {"fail": (1,)}  # r1 moves
    for tid in ("ops-f1-002", "ops-f3-002", "ops-f2-002", "ops-f1-001"):
        assert run(tid).run(FakeRT(), log=lambda *a: None) is True
    public = tmp_path / "public"
    public.mkdir()
    committed_sha = {"dev/ops-f2-002.truth.json": "0" * 64}
    (public / "bundles-dev.sha256").write_text("".join(f"{h}  {p}\n" for p, h in sorted(committed.items())))
    (public / "truth-dev.sha256").write_text("".join(f"{h}  {p}\n" for p, h in committed_sha.items()))
    text, files = public_updates("dev", work, truth, bundles, public_dir=str(public), root=str(tmp_path))
    assert "**new:** ops-f1-001" in text
    assert "**moved:** ops-f3-002 (from realisation 1 to realisation 2" in text
    assert "**replaced:** ops-f1-002 (attempt 0's r1 (rejected), moved to dev-rejected/ops-f1-002-a0)" in text
    assert "**unchanged:** ops-f2-002" in text
    assert manifest_digest(committed, "dev", "ops-f2-002", 1) == D.realisation_digest(
        os.path.join(bundles, "dev", "ops-f2-002", "r1"))
    lines = files["truth-dev.sha256"].splitlines()
    assert [ln.split("  ")[1] for ln in lines] == [f"dev/{t}.truth.json" for t in
                                                   ("ops-f1-001", "ops-f1-002", "ops-f2-002", "ops-f3-002")]
    for ln in lines:
        h, p = ln.split("  ")
        with open(os.path.join(truth, p), "rb") as fh:
            assert hashlib.sha256(fh.read()).hexdigest() == h
    assert f"content hash `{code_hash()}`" in text and "CHANGED since committed" in text  # ops-f2-002's listed sha
    assert "Realisations 2 and 3 to record:** ops-f1-001/r2 (new)" in text
    assert files["private-content.sha256"].startswith("# content hash ")
    # the slot order: cells in table order (F1/G-ind, F2/G-ind, F3/G-ind), within a cell the screen order
    order = [ln.split(" | ")[1] for ln in text.splitlines() if ln.startswith("| ") and " | ops-" in ln[:20]]
    assert order.index("ops-f1-002") < order.index("ops-f2-002") < order.index("ops-f3-002")


def test_supersede_reopens_an_accepted_task_and_the_next_run_validates_it_again(tmp_path, fakes, monkeypatch):
    """A logged fix changes an accepted draw (sealed appendix A6.18): ``supersede_task`` sets its bundles, truth, meta
    and checkpoint aside and logs why; the next run screens, writes and validates the same attempt again with the
    current code, and public-updates lists the committed r1 as replaced."""
    import generators.devset as D
    from generators.cells import slot_table
    from generators.freeze import public_updates
    from generators.regen import supersede_task

    bundles, truth, work = _roots(tmp_path)
    i, slot = next((i, s) for i, s in enumerate(slot_table("dev")) if s.task_id == "ops-f3-002")

    def run():
        return D.SlotRun(slot, i, 20260924, "dev", bundles, truth, work).run(FakeRT(), log=lambda *a: None)

    assert run() is True
    r1 = os.path.join(bundles, "dev", "ops-f3-002", "r1")
    old = D.realisation_digest(r1)
    committed = _manifest_of(bundles, "dev", "ops-f3-002", r1)
    ck = os.path.join(work, "checkpoints", "dev", "ops-f3-002", "a000")
    assert os.path.isdir(ck)
    with pytest.raises(ValueError, match="not accepted"):
        supersede_task("dev", "ops-f1-001", bundles_root=bundles, truth_root=truth, work_root=work, why="x", tag="t")
    dry = supersede_task("dev", "ops-f3-002", bundles_root=bundles, truth_root=truth, work_root=work,
                         why="D1", tag="fix-x", dry_run=True)
    assert dry["old_r1"] == old and os.path.isdir(r1) and os.path.exists(os.path.join(truth, "dev",
                                                                                       "ops-f3-002.truth.json"))
    rec = supersede_task("dev", "ops-f3-002", bundles_root=bundles, truth_root=truth, work_root=work,
                         why="D1: a direct-on-line pump ran at 48 Hz", tag="fix-x")
    assert rec["attempt"] == 0 and rec["old_r1"] == old
    assert not os.path.exists(os.path.join(bundles, "dev", "ops-f3-002"))
    assert D.realisation_digest(os.path.join(bundles, "dev_superseded", "fix-x", "ops-f3-002-a0", "r1")) == old
    for f in ("truth", "meta"):
        assert not os.path.exists(os.path.join(truth, "dev", f"ops-f3-002.{f}.json"))
        assert os.path.exists(os.path.join(truth, "dev_superseded", "fix-x", f"ops-f3-002.{f}.json"))
    assert not os.path.isdir(ck) and os.path.isdir(ck + ".stale-fix-x")
    log = _log_of(work, "ops-f3-002")
    assert log[-2]["status"] == "superseded" and log[-2]["attempt"] == 0
    assert log[-1]["event"] == "bundle_superseded" and log[-1]["old_digest"] == old
    assert D.bundle_owner(log) is None and 0 not in D.closed_attempts(log)
    assert D.slot_state(slot, work, truth, bundles)["state"] != "accepted"

    # the fixed code writes another r1 for the same attempt
    write = D.write_realisation

    def fixed_write(*a, **k):
        n, dg, tmp = write(*a, **k)
        with open(os.path.join(tmp, "data", "historian.csv"), "a", encoding="utf-8", newline="\n") as fh:
            fh.write("fixed\n")
        return D.dir_bytes(tmp), D.realisation_digest(tmp), tmp

    monkeypatch.setattr(D, "write_realisation", fixed_write)
    fakes.trace.clear()
    assert run() is True
    assert [t[:3] for t in fakes.trace] == [("screen", "ops-f3-002", 0), ("validate", "ops-f3-002", 0)]
    new = D.realisation_digest(r1)
    assert new != old and _hist(bundles, "ops-f3-002", "r1").endswith("fixed")
    assert os.path.exists(os.path.join(truth, "dev", "ops-f3-002.truth.json"))
    public = tmp_path / "public"
    public.mkdir()
    (public / "bundles-dev.sha256").write_text("".join(f"{h}  {p}\n" for p, h in sorted(committed.items())))
    (public / "truth-dev.sha256").write_text("")
    text, _ = public_updates("dev", work, truth, bundles, public_dir=str(public), root=str(tmp_path))
    assert ("**replaced:** ops-f3-002 (attempt 0's r1, superseded by a logged fix (D1: a direct-on-line pump ran at "
            "48 Hz), moved to dev_superseded/fix-x/ops-f3-002-a0)") in text


# ------------------------------------------------------------------------------------------ rows and migration


def _fake_real(path, k, ests):
    out = {e: {"chi2": 1.0 / (k + len(e)), "keys": [k, float("inf")], "e": e} for e in ests}
    out["_seconds"] = {e: 1.0 for e in ests}
    return out


def _checkpoint(tmp_path, name, code="aaaaaaaaaaaaaaaa", family="F1"):
    from validation.seqval import Checkpoint

    ck = Checkpoint(str(tmp_path / "work" / "checkpoints" / "dev" / name / "a000"))
    ck.save_json("meta.json", dict(code=code, created="2026-09-26 07:52:40"))
    with open(ck.file("task.pkl"), "wb") as fh:
        pickle.dump(FakeTask(name, 0, family=family), fh)
    for k in (2, 1, 3):
        res = _fake_real(ck.path, k, ["oracle", "R-a", "naive"])
        res.pop("_seconds")
        ck.append_rows([dict(k=k, est=e, res=r, s=9.0) for e, r in res.items()])
    return ck


def test_verify_rows_recomputes_a_job_bit_for_bit_and_finds_a_difference(tmp_path, monkeypatch):
    import validation.seqval as S
    from generators.freeze import job_groups, verify_rows

    monkeypatch.setattr(S, "job_f12_real", _fake_real)
    monkeypatch.setattr(S, "job_f3_real", _fake_real)
    a = _checkpoint(tmp_path, "ops-f1-001")
    b = _checkpoint(tmp_path, "ops-f3-004", family="F3")
    assert job_groups(a.rows(), 1) == ["oracle", "R-a", "naive"]
    rec = verify_rows(FakeRT(), [a.path, b.path], k=1, work_root=str(tmp_path / "work"), log=lambda *x: None)
    assert rec["all_identical"] and rec["rows"] == 6 and rec["frm"] == "aaaaaaaaaaaaaaaa" and rec["to"] == S.code_hash()
    assert rec["checks"][0]["checkpoint"] == "checkpoints/dev/ops-f1-001/a000"
    # a stored row that differs in the last bit is found
    rows = a.rows()
    rows[4]["res"]["chi2"] = rows[4]["res"]["chi2"] * (1 + 2 ** -52)
    with open(a.file(a.ROWS), "w", encoding="utf-8") as fh:
        fh.write("".join(json.dumps(r) + "\n" for r in rows))
    rec = verify_rows(FakeRT(), [a.path], k=1, log=lambda *x: None)
    assert not rec["all_identical"] and rec["checks"][0]["identical"] == {"oracle": True, "R-a": False,
                                                                          "naive": True}
    assert rec["checks"][0]["differences"]["R-a"].startswith(".chi2: recomputed")


def test_migrate_restamps_the_verified_code_only_and_refuses_otherwise(tmp_path):
    from generators.freeze import checkpoint_dirs, migrate
    from validation.seqval import code_hash, open_checkpoint

    work = str(tmp_path / "work")
    a = _checkpoint(tmp_path, "ops-f1-001")
    b = _checkpoint(tmp_path, "ops-f1-002", code="bbbbbbbbbbbbbbbb")
    os.makedirs(os.path.join(work, "checkpoints", "dev", "ops-f1-001", "a000.stale-x"))
    with open(os.path.join(work, "checkpoints", "dev", "ops-f1-001", "a000.stale-x", "meta.json"), "w") as fh:
        json.dump(dict(code="aaaaaaaaaaaaaaaa"), fh)
    assert [os.path.basename(os.path.dirname(d)) for d in checkpoint_dirs(work)] == ["ops-f1-001", "ops-f1-002"]
    ver = dict(frm="aaaaaaaaaaaaaaaa", to=code_hash(), all_identical=True, rows=6, date="d", file="f",
               checks=[dict(checkpoint="checkpoints/dev/ops-f1-001/a000", k=1, estimators=["oracle"])])
    with pytest.raises(ValueError):
        migrate(work, dict(ver, all_identical=False), "why")
    with pytest.raises(ValueError):
        migrate(work, dict(ver, to="cccccccccccccccc"), "why")
    rows_before = open(a.file(a.ROWS), encoding="utf-8").read()
    assert migrate(work, ver, "R2 on r1-r3 adds rows; no job changed") == ["checkpoints/dev/ops-f1-001/a000"]
    meta = json.load(open(a.file("meta.json"), encoding="utf-8"))
    assert meta["code"] == code_hash() and meta["created"] == "2026-09-26 07:52:40"
    m = meta["migrated"][-1]
    assert (m["frm"], m["to"], m["why"]) == ("aaaaaaaaaaaaaaaa", code_hash(), "R2 on r1-r3 adds rows; no job changed")
    assert m["verification"]["identical"] and m["verification"]["checked"] == [
        "checkpoints/dev/ops-f1-001/a000 k=1 (oracle)"]
    assert json.load(open(b.file("meta.json"), encoding="utf-8"))["code"] == "bbbbbbbbbbbbbbbb"
    # the migrated checkpoint is reused as it is: no row is recomputed
    ck = open_checkpoint(a.path, log=lambda *x: None)
    assert ck.path == a.path and open(a.file(a.ROWS), encoding="utf-8").read() == rows_before


# ------------------------------------------------------------------------------------------ regeneration check


def test_json_differences_and_directory_comparison(tmp_path):
    from generators.regen import compare_dirs, json_differences

    old = {"a": 1, "b": {"c": [1.0, 2.0], "seconds": 3.0}, "d": None}
    new = {"a": 1.0, "b": {"c": [1.0, 2.0000000000000004], "seconds": 4.0}, "e": True}
    got = {x["field"]: (x["old"], x["new"], x["volatile"]) for x in json_differences(old, new)}
    assert got == {"a": (1, 1.0, False), "b.c[1]": (2.0, 2.0000000000000004, False), "b.seconds": (3.0, 4.0, True),
                   "d": (None, "absent", False), "e": ("absent", True, False)}
    assert json_differences(old, json.loads(json.dumps(old))) == []
    for d, text in (("x", "same"), ("y", "same")):
        os.makedirs(tmp_path / d / "data")
        (tmp_path / d / "data" / "h.csv").write_text(text)
    assert compare_dirs(str(tmp_path / "x"), str(tmp_path / "y"))["identical"]
    (tmp_path / "y" / "data" / "h.csv").write_text("other")
    (tmp_path / "y" / "extra.md").write_text("e")
    c = compare_dirs(str(tmp_path / "x"), str(tmp_path / "y"))
    assert not c["identical"] and c["changed"] == ["data/h.csv"] and c["extra"] == ["extra.md"]


def test_regen_check_rewrites_into_a_scratch_folder_and_lists_the_differences(tmp_path, fakes, monkeypatch):
    """ops-f4-003 (no checkpoint: drawn and validated again) and ops-f1-003 (a copy of its checkpoint, which carries
    another content hash: its bundles are written from a new draw and it is not validated)."""
    import generators.devset as D
    from generators.regen import FREEZE_0A, estimate, regen_check

    bundles, truth, work = _roots(tmp_path)
    # the files on disk, as the generation wrote them
    for tid, attempt in (("ops-f4-003", 3), ("ops-f1-003", 0)):
        fakes.plan[(tid, attempt)] = {}
        for j, k in enumerate((1, 2, 3)):
            d = os.path.join(bundles, "dev", tid, f"r{j + 1}")
            os.makedirs(os.path.join(d, "data"))
            with open(os.path.join(d, "task.json"), "w", encoding="utf-8", newline="\n") as fh:
                json.dump({"task_id": tid}, fh)
            with open(os.path.join(d, "data", "historian.csv"), "w", encoding="utf-8", newline="\n") as fh:
                fh.write(f"{tid} attempt {attempt} realisation {k if j < 2 else 9}\n")  # r3 will differ
        os.makedirs(os.path.join(truth, "dev"), exist_ok=True)
        with open(os.path.join(truth, "dev", f"{tid}.meta.json"), "w", encoding="utf-8") as fh:
            json.dump(dict(task_id=tid, attempt=attempt, realisation_index={"r1": 1, "r2": 2, "r3": 3},
                           seconds=12.0, n_real=75), fh)
        with open(os.path.join(truth, "dev", f"{tid}.truth.json"), "w", encoding="utf-8") as fh:
            json.dump({"task_id": tid, "keys": {"diagnosis": {"kind": "diagnosis", "label": "no_fault", "faults": [],
                                                             "magnitudes": {}}},
                       "realisations": {}}, fh)
    ck = os.path.join(work, "checkpoints", "dev", "ops-f1-003", "a000")
    os.makedirs(ck)
    with open(os.path.join(ck, "meta.json"), "w") as fh:
        json.dump(dict(code="0123456789abcdef"), fh)
    est = estimate(FREEZE_0A, truth, work)
    assert est["ops-f4-003"][0] == pytest.approx(132.0) and "0123456789abcdef" in est["ops-f1-003"][1]
    out = str(tmp_path / "scratch")
    report, text = regen_check(FakeRT(), ("ops-f4-003", "ops-f1-003"), out_root=out, truth_root=truth, work_root=work,
                               bundles_root=bundles, log=lambda *a: None)
    f4, f1 = report["results"]
    assert f4["bundles"]["r1"]["identical"] and f4["bundles"]["r2"]["identical"]
    assert not f4["bundles"]["r3"]["identical"] and f4["bundles"]["r3"]["changed"] == ["data/historian.csv"]
    fields = {x["field"]: x for x in f4["truth"]}
    assert fields["r2_applies"]["old"] == "absent" and fields["r2_applies"]["new"] is True
    meta = {x["field"]: x for x in f4["meta"]}
    assert meta["seconds"]["volatile"] and not meta["content_hash"]["volatile"]
    assert meta["content_hash"]["old"] == "absent"
    assert os.path.exists(os.path.join(out, "truth", "dev", "ops-f4-003.truth.json"))
    assert "truth" not in f1 and any("carries content hash 0123456789abcdef" in n for n in f1["notes"])
    assert f1["bundles"]["r1"]["identical"] and not f1["bundles"]["r3"]["identical"]
    assert "**r3: DIFFERS**" in text and "r1: byte-identical" in text
    assert json.load(open(os.path.join(out, "regen-report.json"), encoding="utf-8"))["tasks"] == [
        "ops-f4-003", "ops-f1-003"]
    # nothing outside the scratch folder was written
    assert sorted(os.listdir(os.path.join(truth, "dev"))) == sorted(
        f"{t}.{k}.json" for t in ("ops-f4-003", "ops-f1-003") for k in ("meta", "truth"))
    assert os.listdir(ck) == ["meta.json"]
    assert D.realisation_digest(os.path.join(bundles, "dev", "ops-f4-003", "r3")) == f4["bundles"]["r3"]["old_digest"]


# ------------------------------------------------------------------------------------------ review of 2026-09-26
# (sealed appendix A6.16): each finding's reproduction, now passing


def _remote(e):
    """An exception as it comes back from a worker (``scheduler.estimator_error`` reads the remote traceback)."""
    from concurrent.futures.process import _RemoteTraceback

    e.__cause__ = _RemoteTraceback("tb")
    return e


def _raise(e):
    raise e


def _f3_no_fault_case(tmp_path, name, ra_rb_fail, n=75):
    """The review's case (finding 1): a no-fault F3 truth; R2's own fit on realisation 1 has worn_pump 1 AIC unit
    from none, the other realisations are typical; R-a and R-b both fail the realisations ``ra_rb_fail``."""
    from validation.engine import NONE, Hyp
    from validation.seqval import Checkpoint, _r2_first_three
    from validation.validate import F3Setup, Report, f3_aggregate

    worn = Hyp((("worn_pump", "P-1"),))
    task = SimpleNamespace(faults=[], task_id="syn", family="F3", stratum="no_fault")
    setup = F3Setup(label="no_fault", faults=(), truth_label="none", pairs_fitted=False, hyps=[NONE, worn], prof={},
                    resolving=[], oracle_choice=None, ref_choice={}, n_par={"R2": {"none": 0, "worn_pump@P-1": 1}})

    def row(chi_none, chi_worn):
        return {"none": {"chi2": chi_none, "dof": 100, "mags": {}},
                "worn_pump@P-1": {"chi2": chi_worn, "dof": 100, "mags": {"worn_pump": 1.0}}}

    def job(path, k, ests):
        out = {e: (row(100.0, 99.0) if k == 1 else row(100.0, 110.0)) for e in ests}
        out["_seconds"] = {}
        return out

    def agg(r, upto, names, tol_ok):
        return f3_aggregate(task, r, setup, upto, list(names) + ["naive"], tol_ok=tol_ok)

    results = {k: {"oracle": row(100.0, 120.0)} for k in range(1, n + 1)}
    rep = Report(task_id="syn", family="F3", stratum="no_fault")
    rep.realisations = {k: {"oracle": True, "R-a": k not in ra_rb_fail, "R-b": k not in ra_rb_fail}
                        for k in range(1, n + 1)}
    rt = _Runner()
    _r2_first_three(rt, Checkpoint(str(tmp_path / name)), task, rep, results, n, refs=STATION,
                    started=("oracle", "R-a", "R-b"), aggregate=agg, fn_job=job, start_r2=lambda: None, prio=0,
                    log=lambda *a: None, tag="syn")
    return rep, rt


def test_f3_r2_pass_on_r1_does_not_depend_on_the_other_realisations_of_r1_to_r3(tmp_path):
    """Finding 1: R2's pass on r1 was False when R-a or R-b passed r2 and r3 (a consistent set over r1 alone) and
    True when they failed all three. R2 now evaluates realisations 1..n for its consistent set in both cases."""
    one, rt1 = _f3_no_fault_case(tmp_path, "a", {1})
    three, _ = _f3_no_fault_case(tmp_path, "b", {1, 2, 3})
    assert one.info["r2_first_three"]["ran"] == [1] and three.info["r2_first_three"]["ran"] == [1, 2, 3]
    assert one.realisations[1]["R2"] is True and three.realisations[1]["R2"] is True
    for rep in (one, three):
        info = rep.info["r2_first_three"]
        assert info["evaluated"] == list(range(1, 76)) and info["consistent"] == ["none"]
    assert len([j for j in rt1.jobs if j[1] == ("R2",)]) == 75


def test_a_numerical_failure_of_r2_on_r1_to_r3_is_a_result_and_never_a_rejection(tmp_path):
    """Finding 2: R2 raising a ConvergenceError on realisation 3 (needed there) leaves the draw accepted: R2 does not
    pass realisation 3, the error is recorded, and a resumed validation runs nothing again."""
    from opsim.roots import ConvergenceError
    from validation.seqval import R2_FIRST_ERRORS, Checkpoint

    def job(path, k, ests):
        if "R2" in ests and k == 3:
            raise ConvergenceError("EPANET did not converge on realisation 3")
        return _job(path, k, ests)

    ck = Checkpoint(str(tmp_path / "ck"))
    rep, rt, _, n = _validate(ck, job=job)
    info = rep.info["r2_first_three"]
    assert rep.realisations[3]["R2"] is False and info["passes"] == {3: False}
    assert info["errors"] == {"asimov": None,
                              "realisations": {3: "ConvergenceError('EPANET did not converge on realisation 3')"}}
    assert 3 not in info["evaluated"] and len(info["evaluated"]) == n - 1
    assert ck.has(R2_FIRST_ERRORS)
    rep2, rt2, _, _ = _validate(ck, job=job)  # resumed: the failure is read back, no job runs
    assert rt2.jobs == [] and rep2.info["r2_first_three"] == info and rep2.realisations[3]["R2"] is False


def test_a_failure_of_r2s_asimov_stage_on_r1_to_r3_is_a_result_and_other_errors_stop_the_unit(tmp_path):
    from opsim.roots import ConvergenceError
    from validation.seqval import Checkpoint

    calls = []

    def asimov_fails():
        calls.append(1)
        raise _remote(ConvergenceError("R2 Asimov fit"))

    ck = Checkpoint(str(tmp_path / "ck"))
    rep, rt, _, _ = _validate(ck, start_r2=asimov_fails)
    info = rep.info["r2_first_three"]
    assert rep.realisations[3]["R2"] is False and info["errors"]["asimov"] == "ConvergenceError('R2 Asimov fit')"
    assert not any("R2" in j[1] for j in rt.jobs) and calls == [1]
    _validate(ck, start_r2=asimov_fails)
    assert calls == [1]  # resumed: the failure is read back, the stage is not run again
    # a code error is not a result: it stops the unit (in R2's Asimov stage and in an R2 job)
    with pytest.raises(ValueError):
        _validate(Checkpoint(str(tmp_path / "ck2")), start_r2=lambda: _raise(_remote(ValueError("x"))))

    def bad_job(path, k, ests):
        if "R2" in ests:
            raise ValueError("a shape bug")
        return _job(path, k, ests)

    with pytest.raises(ValueError):
        _validate(Checkpoint(str(tmp_path / "ck3")), job=bad_job)


@pytest.fixture
def real_validate_screened():
    import generators.devset as D

    return D.validate_screened


def test_an_accepted_draw_stays_accepted_when_r2_fails_on_r1_to_r3(tmp_path, real_validate_screened, fakes,
                                                                   monkeypatch):
    """Finding 2, at the slot: the review's case was logged 'rejected' (rule 'error') and its bundle moved to
    dev-rejected; it is now accepted, with R2 false on the realisation where it failed."""
    import generators.devset as D
    import validation.seqval as S
    from generators.cells import slot_table
    from generators.truthfile import read_json
    from opsim.roots import ConvergenceError
    from validation.validate import Report

    def job(path, k, ests):
        if "R2" in ests:
            raise ConvergenceError(f"EPANET did not converge on realisation {k}")
        return _job(path, k, ests)

    def validate_draw(rt, ck, task, prio=0, log=print, min_n=25, n_max=200, tag=None):
        rep = Report(task_id=task.task_id, family="F3", stratum="single")
        plan, results, last, n = S._sequential(rt, ck, task, rep, refs=STATION, oracle_rates=("label",),
                                               aggregate=_agg, fn_job=job, start_r2=lambda: None, prio=0,
                                               log=lambda *a: None, tag="x")
        last.accepted = all(v == PASS for v in plan.rules().values())
        last.truth = dict(label="no_fault", faults=[], magnitudes={}, resolving=[])
        last.info["sequential"] = {"n": n}
        S._r2_first_three(rt, ck, task, last, results, n, refs=STATION, started=plan.started, aggregate=_agg,
                          fn_job=job, start_r2=lambda: None, prio=0, log=lambda *a: None, tag="x")
        return last, "validation"

    monkeypatch.setattr(S, "validate_draw", validate_draw)
    monkeypatch.setattr(D, "validate_screened", real_validate_screened)
    bundles, truth, work = _roots(tmp_path)
    slot = next(s for s in slot_table("dev") if s.task_id == "ops-f3-002")
    run = D.SlotRun(slot, 8, 20260924, "dev", bundles, truth, work)
    st = run.to_screened(FakeRT(), log=lambda *a: None)
    assert run.validate(FakeRT(), st, log=lambda *a: None) is True
    assert [r["status"] for r in _log_of(work, "ops-f3-002") if r.get("status")] == ["accepted"]
    assert not os.path.exists(os.path.join(bundles, "dev-rejected"))
    doc = read_json(os.path.join(truth, "dev", "ops-f3-002.truth.json"))
    assert doc["realisations"]["r2"]["reference_pass"] == {"R-a": False, "R-b": False, "R2": False}  # realisation 3


def _move_setup(tmp_path, fakes):
    """ops-f3-002 attempt 0 screened with r1 written (the committed r1); its validation will find that the oracle
    fails realisation index 1, so r1 moves to realisation 2 at acceptance."""
    import generators.devset as D
    from generators.cells import slot_table

    bundles, truth, work = _roots(tmp_path)
    slot = next(s for s in slot_table("dev") if s.task_id == "ops-f3-002")
    fakes.plan[("ops-f3-002", 0)] = {"fail": (1,)}
    run = D.SlotRun(slot, 8, 20260924, "dev", bundles, truth, work)
    st = run.to_screened(FakeRT(), log=lambda *a: None)
    r1 = os.path.join(bundles, "dev", "ops-f3-002", "r1")
    committed = _manifest_of(bundles, "dev", "ops-f3-002", r1)
    return slot, run, st, (bundles, truth, work), committed, D.realisation_digest(r1)


def _moved_ok(slot, roots, committed, old_digest):
    import generators.devset as D
    from generators.freeze import r1_change

    bundles, truth, work = roots
    assert _hist(bundles, "ops-f3-002", "r1") == "ops-f3-002 attempt 0 realisation 2"
    kept = os.path.join(bundles, "dev-moved", "ops-f3-002-a0-r1")
    assert D.realisation_digest(kept) == old_digest
    assert os.listdir(os.path.join(bundles, "dev-moved")) == ["ops-f3-002-a0-r1"]
    ev = [r for r in _log_of(work, "ops-f3-002") if r.get("event") in ("r1_moving", "r1_moved")]
    assert [e["event"] for e in ev] == ["r1_moving", "r1_moved"]
    assert ev[1]["old_digest"] == old_digest and ev[1]["kept"] == "dev-moved/ops-f3-002-a0-r1" and ev[1]["to"] == 2
    st = D.slot_state(slot, work, truth, bundles)
    st["records"] = D._read_log(D.log_path(work, slot))
    kind, detail = r1_change("dev", slot, st, committed, bundles)
    assert kind == "moved" and "dev-moved/ops-f3-002-a0-r1" in detail


def test_a_kill_between_moving_the_old_r1_out_and_installing_the_new_one_is_completed(tmp_path, fakes,
                                                                                       monkeypatch):
    """Findings 4 (a) and 8: every resume used to stop with 'written and is gone'; the next run completes the move
    from the logged intent, and the status shows the cut move meanwhile."""
    import generators.devset as D

    slot, run, st, roots, committed, old = _move_setup(tmp_path, fakes)
    bundles, truth, work = roots
    real_install = D.install

    def killed(tmp, final):
        if final.endswith(os.path.join("ops-f3-002", "r1")):
            raise KeyboardInterrupt("killed after the old r1 was moved out")
        return real_install(tmp, final)

    monkeypatch.setattr(D, "install", killed)
    with pytest.raises(KeyboardInterrupt):
        run.validate(FakeRT(), st, log=lambda *a: None)
    monkeypatch.setattr(D, "install", real_install)
    assert os.listdir(os.path.join(bundles, "dev", "ops-f3-002")) == []
    assert "r1 move cut by a stop" in D.status_line(D.slot_state(slot, work, truth, bundles))
    assert D.SlotRun(slot, 8, 20260924, "dev", bundles, truth, work).run(FakeRT(), log=lambda *a: None) is True
    _moved_ok(slot, roots, committed, old)


def test_a_kill_after_installing_the_new_r1_and_before_its_record_is_completed(tmp_path, fakes, monkeypatch):
    """Findings 4 (b) and 11: the resumed run used to log no r1_moved, and public-updates called the r1 CHANGED."""
    import generators.devset as D

    slot, run, st, roots, committed, old = _move_setup(tmp_path, fakes)
    bundles, truth, work = roots
    orig = run.event

    def event(attempt, name, **kw):
        if name == "r1_moved":
            raise KeyboardInterrupt("killed before the event was logged")
        return orig(attempt, name, **kw)

    monkeypatch.setattr(run, "event", event)
    with pytest.raises(KeyboardInterrupt):
        run.validate(FakeRT(), st, log=lambda *a: None)
    assert D.SlotRun(slot, 8, 20260924, "dev", bundles, truth, work).run(FakeRT(), log=lambda *a: None) is True
    _moved_ok(slot, roots, committed, old)


def test_a_kill_between_the_intent_and_the_move_reuses_the_logged_destination(tmp_path, fakes, monkeypatch):
    import generators.devset as D

    slot, run, st, roots, committed, old = _move_setup(tmp_path, fakes)
    bundles, truth, work = roots
    real_rename = D._rename

    def killed(src, dest, tries=10):
        if src.endswith(os.path.join("ops-f3-002", "r1")) and "dev-moved" in dest:
            raise KeyboardInterrupt("killed between the intent and the move")
        return real_rename(src, dest, tries)

    monkeypatch.setattr(D, "_rename", killed)
    with pytest.raises(KeyboardInterrupt):
        run.validate(FakeRT(), st, log=lambda *a: None)
    monkeypatch.setattr(D, "_rename", real_rename)
    assert _hist(bundles, "ops-f3-002", "r1").endswith("realisation 1")  # nothing moved yet
    assert D.SlotRun(slot, 8, 20260924, "dev", bundles, truth, work).run(FakeRT(), log=lambda *a: None) is True
    _moved_ok(slot, roots, committed, old)  # one intent, the logged destination, no "-2"


def test_a_rejected_bundle_whose_move_was_cut_leaves_the_set_at_the_next_run(tmp_path, fakes, monkeypatch):
    """Finding 10: a cut move out of dev/ (a kill, or a PermissionError after 10 tries) left the rejected r1 in dev/
    through the next draws and screens, and for good once the cell's draws were used up; public-updates called it
    'unchanged'. It now moves out before anything else, and the listing and status name it meanwhile."""
    import generators.devset as D
    from generators.cells import slot_table
    from generators.freeze import r1_change

    bundles, truth, work = _roots(tmp_path)
    slot = next(s for s in slot_table("dev") if s.task_id == "ops-f2-003")
    run = D.SlotRun(slot, 6, 20260924, "dev", bundles, truth, work, budget=D.CellBudget([slot], work, truth, limit=1))
    st = run.to_screened(FakeRT(), log=lambda *a: None)
    r1 = os.path.join(bundles, "dev", "ops-f2-003", "r1")
    committed = _manifest_of(bundles, "dev", "ops-f2-003", r1)
    fakes.plan[("ops-f2-003", 0)] = {"valid": False}

    def locked(src, dest, tries=10):
        raise PermissionError("the harness has a file open")

    real_rename = D._rename
    monkeypatch.setattr(D, "_rename", locked)
    with pytest.raises(PermissionError):
        run.validate(FakeRT(), st, log=lambda *a: None)
    monkeypatch.setattr(D, "_rename", real_rename)
    state = D.slot_state(slot, work, truth, bundles)
    assert state["stale_bundle"] == 0 and "still in the set" in D.status_line(state)
    state["records"] = D._read_log(D.log_path(work, slot))
    assert r1_change("dev", slot, state, committed, bundles)[0] == "rejected"
    run2 = D.SlotRun(slot, 6, 20260924, "dev", bundles, truth, work, budget=D.CellBudget([slot], work, truth, limit=1))
    assert run2.run(FakeRT(), log=lambda *a: None) is False  # unfilled: the cell's one draw is used up
    assert not os.path.exists(os.path.join(bundles, "dev", "ops-f2-003"))
    assert _hist(bundles, "ops-f2-003-a0", "r1", where="dev-rejected") == "ops-f2-003 attempt 0 realisation 1"
    state = D.slot_state(slot, work, truth, bundles)
    assert state["state"] == "unfilled" and "stale_bundle" not in state


def test_a_rejected_bundle_is_out_of_the_set_before_the_next_attempts_are_screened(tmp_path, fakes):
    import generators.devset as D
    from generators.cells import slot_table

    bundles, truth, work = _roots(tmp_path)
    slot = next(s for s in slot_table("dev") if s.task_id == "ops-f2-003")
    run = D.SlotRun(slot, 6, 20260924, "dev", bundles, truth, work)
    run.to_screened(FakeRT(), log=lambda *a: None)
    D._log(run.lpath, dict(run.base_record(0), status="rejected", stage="validation", rejections=[["x", "y", "z"]]))
    for a in range(1, 4):
        fakes.plan[("ops-f2-003", a)] = {"screen": [("key", "oracle", "fake")]}
    seen = []
    real = D.screen_draw

    def watch(rt, ck, task, prio, log=print, tag=None):
        seen.append((task.attempt, os.path.isdir(os.path.join(bundles, "dev", "ops-f2-003", "r1"))))
        return real(rt, ck, task, prio, log, tag)

    D.screen_draw = watch
    try:
        st = run.to_screened(FakeRT(), log=lambda *a: None)
    finally:
        D.screen_draw = real
    assert seen == [(1, False), (2, False), (3, False), (4, False)] and st["attempt"] == 4


def test_meta_json_names_the_code_the_process_runs_and_a_changed_code_stops_the_unit(tmp_path, fakes, monkeypatch):
    """Finding 5: meta.json's content hash was read from the working tree at write time. The process's hash is fixed
    when it starts; a truth is written only while the disk and the checkpoint carry that hash."""
    import generators.devset as D
    import validation.seqval as S
    from generators.cells import slot_table
    from generators.truthfile import read_json

    bundles, truth, work = _roots(tmp_path)
    slot = next(s for s in slot_table("dev") if s.task_id == "ops-f1-004")
    run = D.SlotRun(slot, 3, 20260924, "dev", bundles, truth, work)
    run_hash = D.run_content_hash()
    st = run.to_screened(FakeRT(), log=lambda *a: None)
    real = S.code_hash_full
    monkeypatch.setattr(S, "code_hash_full", lambda: "f" * 64)  # a covered file changed on disk during the run
    with pytest.raises(RuntimeError, match="not the code this process started with"):
        run.validate(FakeRT(), st, log=lambda *a: None)
    assert not os.path.exists(os.path.join(truth, "dev", "ops-f1-004.truth.json"))
    assert not [r for r in _log_of(work, "ops-f1-004") if r.get("status")]  # stopped, not rejected
    monkeypatch.setattr(S, "code_hash_full", real)
    meta_path = os.path.join(st["ck"].path, "meta.json")
    ck_meta = read_json(meta_path)
    with open(meta_path, "w", encoding="utf-8") as fh:
        json.dump(dict(ck_meta, code="0123456789abcdef"), fh)
    with pytest.raises(RuntimeError, match="checkpoint was computed under 0123456789abcdef"):
        run.validate(FakeRT(), st, log=lambda *a: None)
    with open(meta_path, "w", encoding="utf-8") as fh:
        json.dump(ck_meta, fh)
    assert run.validate(FakeRT(), st, log=lambda *a: None) is True
    meta = read_json(os.path.join(truth, "dev", "ops-f1-004.meta.json"))
    assert meta["content_hash_full"] == run_hash and meta["content_hash"] == run_hash[:16]


def _freeze0a_files(tmp_path, fakes, tasks=(("ops-f4-003", 3, 1000.0), ("ops-f4-002", 1, 4600.0))):
    """Bundles, truth and meta files as the generator stage wrote them for F4 tasks (no checkpoint, no screen
    event): each r1..r3 byte-identical to what the fakes write, meta.json written at the given time."""
    bundles, truth, work = _roots(tmp_path)
    os.makedirs(os.path.join(truth, "dev"), exist_ok=True)
    for tid, attempt, when in tasks:
        fakes.plan[(tid, attempt)] = {}
        for k in (1, 2, 3):
            d = os.path.join(bundles, "dev", tid, f"r{k}")
            os.makedirs(os.path.join(d, "data"))
            with open(os.path.join(d, "task.json"), "w", encoding="utf-8", newline="\n") as fh:
                json.dump({"task_id": tid}, fh)
            with open(os.path.join(d, "data", "historian.csv"), "w", encoding="utf-8", newline="\n") as fh:
                fh.write(f"{tid} attempt {attempt} realisation {k}\n")
        mp = os.path.join(truth, "dev", f"{tid}.meta.json")
        with open(mp, "w", encoding="utf-8") as fh:
            json.dump(dict(task_id=tid, attempt=attempt, realisation_index={"r1": 1, "r2": 2, "r3": 3},
                           seconds=100.0), fh)
        reals = {f"r{j}": {"oracle_pass": True, "reference_pass": {"R-a": True, "R-b": True, "R2": None},
                           "naive_pass": False} for j in (1, 2, 3)}
        with open(os.path.join(truth, "dev", f"{tid}.truth.json"), "w", encoding="utf-8") as fh:
            json.dump({"task_id": tid, "keys": {"diagnosis": {"kind": "diagnosis", "label": "no_fault",
                                                             "faults": [], "magnitudes": {}}},
                       "realisations": reals}, fh)
        os.utime(mp, (when, when))
    return bundles, truth, work


def test_the_screen_order_of_tasks_accepted_before_the_events_is_recorded_once_and_stays(tmp_path, fakes):
    """Finding 7: public-updates took the F4 tasks' order from meta.json's modification time, which the freeze's
    replacement of the file changes. record-screen-order fixes it once; a meta.json's time is never read again."""
    import generators.devset as D
    from generators.cells import slot_table
    from generators.freeze import ordered_slots, passed_at

    bundles, truth, work = _freeze0a_files(tmp_path, fakes)
    slots = slot_table("dev")
    states = {s.task_id: D.slot_state(s, work, truth, bundles) for s in slots}
    f4 = {s.task_id: s for s in slots if s.task_id in ("ops-f4-002", "ops-f4-003")}
    assert all(passed_at(s, states[t], work, truth) is None for t, s in f4.items())  # never the file's time
    done = D.record_screen_order("dev", 20260924, work, truth, log=lambda *a: None)
    assert {(e["task_id"], e["attempt"], e["at"]) for e in done} == {("ops-f4-003", 3, 900.0),
                                                                      ("ops-f4-002", 1, 4500.0)}
    assert all("minus the attempt's 100 s" in e["source"] for e in done)
    assert D.record_screen_order("dev", 20260924, work, truth, log=lambda *a: None) == []  # idempotent

    def order():
        st = {s.task_id: D.slot_state(s, work, truth, bundles) for s in slots}
        return [s.task_id for s, _ in ordered_slots(slots, st, work, truth) if s.task_id in f4]

    assert order() == ["ops-f4-003", "ops-f4-002"]
    os.utime(os.path.join(truth, "dev", "ops-f4-003.meta.json"))  # the file replaced by the freeze
    assert order() == ["ops-f4-003", "ops-f4-002"]


def test_regen_install_replaces_the_differing_truth_and_meta_files_and_lists_each_cause(tmp_path, fakes):
    """Finding 6: nothing installed the regenerated files. regen-check --install keeps the freeze-0a files in
    truth/dev_superseded/freeze-0a/, replaces them, and lists every difference with its cause; a rerun replaces
    nothing and still lists the differences against the kept files."""
    import generators.devset as D
    from generators.regen import install_check, install_regenerated, regen_check

    bundles, truth, work = _freeze0a_files(tmp_path, fakes, tasks=(("ops-f4-003", 3, 1000.0),))
    D.record_screen_order("dev", 20260924, work, truth, log=lambda *a: None)
    q = lambda *a: None  # noqa: E731
    # the freeze-0a files as the freeze-0a code would have written them: the regeneration without the new fields
    pre = str(tmp_path / "pre")
    regen_check(FakeRT(), ("ops-f4-003",), out_root=pre, truth_root=truth, work_root=work, bundles_root=bundles,
                log=q)
    for kind, drop in (("truth", ("r2_applies",)),
                       ("meta", ("content_hash", "content_hash_full", "r1_moved_from", "screen_passed"))):
        with open(os.path.join(pre, "truth", "dev", f"ops-f4-003.{kind}.json"), encoding="utf-8") as fh:
            doc = json.load(fh)
        for k in drop:
            doc.pop(k)
        if kind == "meta":
            doc["seconds"] = 12.5
        with open(os.path.join(truth, "dev", f"ops-f4-003.{kind}.json"), "w", encoding="utf-8") as fh:
            json.dump(doc, fh)
    with open(os.path.join(truth, "dev", "ops-f4-003.truth.json"), "rb") as fh:
        old_truth = fh.read()
    out = str(tmp_path / "scratch")
    rep, text = regen_check(FakeRT(), ("ops-f4-003",), out_root=out, truth_root=truth, work_root=work,
                            bundles_root=bundles, log=q)
    assert {x["field"] for x in rep["results"][0]["meta"]} == {"content_hash", "content_hash_full", "r1_moved_from",
                                                                "screen_passed", "seconds"}
    assert install_check(rep) == [] and "Install (`regen-check --install`): possible" in text
    with open(os.path.join(out, "truth", "dev", "ops-f4-003.meta.json"), encoding="utf-8") as fh:
        assert json.load(fh)["screen_passed"] == D._fmt_time(900.0)  # from the recorded event
    rec, listing = install_regenerated(rep, out, truth, log=q)
    assert rec["installed"] == 2 and rec["unexplained"] == []
    with open(os.path.join(truth, "dev", "ops-f4-003.truth.json"), encoding="utf-8") as fh:
        assert json.load(fh)["r2_applies"] is True
    with open(os.path.join(truth, "dev_superseded", "freeze-0a", "ops-f4-003.truth.json"), "rb") as fh:
        assert fh.read() == old_truth
    assert "`r2_applies`: \"absent\" -> true. freeze-0b: truth.json's new top-level field" in listing
    assert "`content_hash`: \"absent\" -> " in listing and "meta.json records the content hash" in listing
    assert os.path.exists(os.path.join(out, rec["listing"]))
    # a rerun (the same check again) replaces nothing and lists the differences against the kept files
    rep2, _ = regen_check(FakeRT(), ("ops-f4-003",), out_root=out, truth_root=truth, work_root=work,
                          bundles_root=bundles, log=q)
    rec2, listing2 = install_regenerated(rep2, out, truth, log=q)
    assert rec2["installed"] == 0 and rec2["listing"] != rec["listing"] and "`r2_applies`" in listing2
    assert all(f.get("installed_earlier") for f in rec2["files"])
    assert os.path.exists(os.path.join(out, rec["listing"]))  # the first listing is kept
    assert os.listdir(os.path.join(truth, "dev_superseded", "freeze-0a")) == ["ops-f4-003.meta.json",
                                                                               "ops-f4-003.truth.json"]


def test_regen_install_flags_a_difference_with_no_known_cause(tmp_path, fakes):
    """The synthetic freeze-0a meta.json below lacks most fields (archetype, cell, report, ...): each is listed with
    'cause unknown' for the owner, and the files are still replaced (PREREGISTRATION 7), the old ones kept."""
    from generators.regen import install_regenerated, regen_check

    bundles, truth, work = _freeze0a_files(tmp_path, fakes, tasks=(("ops-f4-003", 3, 1000.0),))
    out = str(tmp_path / "scratch")
    rep, _ = regen_check(FakeRT(), ("ops-f4-003",), out_root=out, truth_root=truth, work_root=work,
                         bundles_root=bundles, log=lambda *a: None)
    rec, listing = install_regenerated(rep, out, truth, log=lambda *a: None)
    assert "ops-f4-003.meta.json: archetype" in rec["unexplained"] and "Cause unknown" in listing
    assert "differences have no known cause" in listing and rec["installed"] == 2


def test_regen_install_is_refused_after_a_bundles_only_check_a_changed_bundle_or_a_rejection(tmp_path, fakes):
    from generators.regen import install_check, install_regenerated, regen_check

    bundles, truth, work = _freeze0a_files(tmp_path, fakes, tasks=(("ops-f4-003", 3, 1000.0),))
    out = str(tmp_path / "scratch")
    q = lambda *a: None  # noqa: E731
    rep, _ = regen_check(FakeRT(), ("ops-f4-003",), out_root=out, truth_root=truth, work_root=work,
                         bundles_root=bundles, bundles_only=True, log=q)
    assert any("bundles-only" in w for w in install_check(rep))
    with pytest.raises(ValueError):
        install_regenerated(rep, out, truth, log=q)
    with open(os.path.join(bundles, "dev", "ops-f4-003", "r3", "data", "historian.csv"), "a") as fh:
        fh.write("changed\n")
    rep, _ = regen_check(FakeRT(), ("ops-f4-003",), out_root=out, truth_root=truth, work_root=work,
                         bundles_root=bundles, log=q)
    assert any("bundles differ" in w for w in install_check(rep))
    fakes.plan[("ops-f4-003", 3)] = {"valid": False}
    rep, _ = regen_check(FakeRT(), ("ops-f4-003",), out_root=str(tmp_path / "s2"), truth_root=truth, work_root=work,
                         bundles_root=bundles, log=q)
    assert any("rejected" in w for w in install_check(rep))
    with open(os.path.join(truth, "dev", "ops-f4-003.truth.json"), encoding="utf-8") as fh:
        assert "r2_applies" not in json.load(fh)  # nothing installed


def test_regen_rewrites_a_scratch_realisation_written_for_another_index(tmp_path, fakes):
    """Finding 12: a --bundles-only run's r1..r3 (realisations 1..3) were reused by the full check with the same
    --out after the realisations changed to 2..4, and compared as identical."""
    from generators.regen import marker_path, regen_check

    bundles, truth, work = _freeze0a_files(tmp_path, fakes, tasks=(("ops-f4-003", 3, 1000.0),))
    out = str(tmp_path / "scratch")
    q = lambda *a: None  # noqa: E731
    regen_check(FakeRT(), ("ops-f4-003",), out_root=out, truth_root=truth, work_root=work, bundles_root=bundles,
                bundles_only=True, log=q)
    tdir = os.path.join(out, "bundles", "dev", "ops-f4-003")
    with open(marker_path(tdir, "r1"), encoding="utf-8") as fh:
        assert json.load(fh)["realisation_index"] == 1
    fakes.plan[("ops-f4-003", 3)] = {"fail": (1,)}  # the oracle now fails index 1: r1..r3 are 2, 3, 4
    rep, _ = regen_check(FakeRT(), ("ops-f4-003",), out_root=out, truth_root=truth, work_root=work,
                         bundles_root=bundles, log=q)
    r = rep["results"][0]
    assert any("now realisations [2, 3, 4]" in n for n in r["notes"])
    assert not r["bundles_identical"] and not r["bundles"]["r1"]["identical"]
    assert _hist(os.path.join(out, "bundles"), "ops-f4-003", "r1") == "ops-f4-003 attempt 3 realisation 2"
    with open(marker_path(tdir, "r3"), encoding="utf-8") as fh:
        assert json.load(fh)["realisation_index"] == 4


def test_generation_commands_default_to_3_workers_and_more_needs_no_sessions(tmp_path):
    """Finding 3: `generators dev` ran 6 workers beside the Stage 0 sessions (PREREGISTRATION 8 allows 3)."""
    import argparse

    from generators.__main__ import _pool_args, pool_workers
    from generators.status import workers_note

    p = argparse.ArgumentParser()
    _pool_args(p)
    logs = []
    assert pool_workers(p.parse_args([]), logs.append) == 3 and logs == []
    assert pool_workers(p.parse_args(["--workers", "6"]), logs.append) == 3 and "capped at 3" in logs[-1]
    assert pool_workers(p.parse_args(["--workers", "2"]), logs.append) == 2
    assert pool_workers(p.parse_args(["--workers", "6", "--no-sessions"]), logs.append) == 6
    work = str(tmp_path)
    assert "work/WORKERS is absent" in workers_note(work)
    (tmp_path / "WORKERS").write_text("6")
    assert "must be 3 or fewer" in workers_note(work)
    (tmp_path / "WORKERS").write_text("3")
    assert workers_note(work) is None


def test_one_pool_at_a_time_per_work_folder(tmp_path, monkeypatch):
    """Finding 9: `dev` and `regen-check` could each run a pool, and the caps held per pool. A Runtime now holds the
    work folder's pool lock; a second one refuses to start; a killed holder's lock is dropped with the process."""
    import subprocess
    import sys

    import generators.scheduler as Sch

    work = str(tmp_path / "work")
    monkeypatch.setattr(Sch.Runtime, "_init", lambda self, *a: None)
    rt = Sch.Runtime(work=work, what="generators dev")
    assert Sch.pool_holder(work)["what"] == "generators dev" and Sch.pool_holder(work)["pid"] == os.getpid()
    with pytest.raises(Sch.PoolBusy, match="generators dev"):
        Sch.Runtime(work=work, what="generators regen-check")
    Sch.release_pool_lock(rt._pool_lock)
    assert Sch.pool_holder(work) is None
    Sch.release_pool_lock(Sch.Runtime(work=work)._pool_lock)
    # a Runtime that fails to start releases the lock
    monkeypatch.setattr(Sch.Runtime, "_init", lambda self, *a: _raise(ValueError("x")))
    with pytest.raises(ValueError):
        Sch.Runtime(work=work)
    assert Sch.pool_holder(work) is None
    # another process holds it; killed, its lock is gone with it
    code = ("import sys, time; from generators.scheduler import acquire_pool_lock; "
            "acquire_pool_lock(sys.argv[1], 'child'); print('held', flush=True); time.sleep(60)")
    child = subprocess.Popen([sys.executable, "-c", code, work], stdout=subprocess.PIPE, text=True,
                             cwd=os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    try:
        assert child.stdout.readline().strip() == "held"
        with pytest.raises(Sch.PoolBusy, match="child"):
            Sch.acquire_pool_lock(work, "parent", tries=1)
    finally:
        child.kill()
        child.wait(timeout=30)
    fd = Sch.acquire_pool_lock(work, "parent", tries=25, wait_s=0.2)
    Sch.release_pool_lock(fd)
