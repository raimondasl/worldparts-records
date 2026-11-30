"""Tests of research/h3b_stage1_loop.py: the stage-1 run loop (build, regrade, run, one at a time).

Development k only, through the builder's test switch: the fixtures of tests/test_h3b_stage1.py (fake k lists of
dev-e2 k, small frames, a data root in a temporary folder, the scope tool with its stubs). The runner and the regrade
are stand-ins (``_procs``): the stand-in runner "runs" each job of the jobs file as its wrapper would leave it (the
scope tool itself, which draws nothing; every other wrapper's run record and outputs written as
tests/test_h3b_stage1.py writes them) and writes the runner's DONE.json; the stand-in regrade writes the regrade
lines. A clock stands in for the time. Nothing is drawn or run. Seconds of CPU.

    PY=D:/worldparts-data/mutation/venv-branch/Scripts/python.exe
    PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 PYTHONPATH=. $PY -B -P -m pytest tests/test_h3b_stage1_loop.py \\
        -q -p no:cacheprovider
"""

from __future__ import annotations

import importlib.util
import json
import os

import pytest
from test_e2_reported import export_template, isolated_imports  # noqa: F401
from test_e4_scope import ES as ES_T  # the scope tool with its stubs (the env fixture sets them)
from test_e4_scope import env  # noqa: F401
from test_h3b_stage1 import ROOT, cfg, e2_finish_draw, e2_finish_screen, record, save, small  # noqa: F401

spec = importlib.util.spec_from_file_location("h3b_stage1_loop_under_test",
                                              os.path.join(ROOT, "research", "h3b_stage1_loop.py"))
LP = importlib.util.module_from_spec(spec)
spec.loader.exec_module(LP)
H, RK = LP.H, LP.RK
NOW = "2026-10-27T12:00:00Z"
DECISIONS = {14003: "ACCEPT", 14010: "REJECT", 14011: "ACCEPT"}  # E4 draws 1-3 at T_fit 1.25


@pytest.fixture
def lp(cfg, monkeypatch, tmp_path):  # noqa: F811
    """The loop's own builder with the small frames of test_h3b_stage1's ``small``; config regrade names, under each
    block, the file its regrade writes."""
    for name, v in (("E4_V1", 3), ("E4_ALL", 4), ("E4_ACCEPTS", 1), ("E2_N_ADMIT", 2), ("E2_SPARE", 0),
                    ("SCOPE_BATCH", {"E4": 5, "E2-M1": 2})):
        monkeypatch.setattr(H, name, v)
    cfg.regrade_outs = {b: f"{cfg.fdata}/avmin/regrade/{base}-t1-tfit/regrade.jsonl" for b, base in H.REGRADE.items()}
    cfg.regrade_out = cfg.regrade_outs["E4"]
    cfg.cfg["regrade"] = {b: [p] for b, p in cfg.regrade_outs.items()}
    save(cfg)
    cfg.loop_out = str(tmp_path / "loop")
    cfg.work = str(tmp_path / "work")
    os.makedirs(cfg.work)
    cfg.sim = Sim(cfg)
    return cfg


class Sim:
    """The stand-in runner and regrade. ``fail``: job names whose run fails (their record ends with exit 1);
    ``code``: the runner's exit code; ``on_run``: called at each runner start."""

    def __init__(self, e):
        self.e, self.fail, self.code, self.on_run = e, set(), None, None
        self.runs, self.regrades, self.running = [], [], False

    def runner(self, argv, run_env, should_stop, cwd=None):
        assert not self.running, "two runners at once"
        assert argv[:4] == ["PY", "-B", "-P", f"{ROOT}/research/courtesy_run.py"] and run_env == {"PYTHONPATH": ROOT}
        jobs_file, out = argv[4], argv[5]
        self.runs.append(argv)
        if self.on_run:
            self.on_run(self)
        if self.code is not None:
            return self.code, False
        self.running = True
        with open(os.path.join(os.path.dirname(jobs_file), "stage1-jobs.meta.json"), encoding="utf-8") as fh:
            meta = {j["name"]: j for s in json.load(fh)["steps"] for j in s["jobs"]}
        with open(jobs_file, encoding="utf-8") as fh:
            jobs = json.load(fh)
        failed = 0
        for job in jobs:
            ok = job["name"] not in self.fail
            self.run_job(job, meta[job["name"]], ok)
            failed += not ok
            os.makedirs(os.path.join(out, job["name"]), exist_ok=True)
            with open(os.path.join(out, job["name"], "DONE.json"), "w", encoding="utf-8") as fh:
                json.dump(dict(name=job["name"], ok=ok, returncode=0 if ok else 1, cpu_s=1.0), fh)
        self.running = False
        return (1 if failed else 0), False

    def run_job(self, job, m, ok):
        kind, jd, k = m["kind"], m["job_dir"], m["k"]
        if not ok:
            record(f"{jd}/{H.WRAPPERS[kind][2]}", exit=1)
        elif kind in ("scope", "draw"):
            assert ES_T.main(job["cmd"][4:], _test=self.e.test) == RK.EXIT_OK
        elif kind == "e2draw":
            e2_finish_draw(dict(meta=m), k, applied=(m["op"],))
        elif kind == "screen":
            e2_finish_screen(dict(cmd=job["cmd"], meta=m), accepted=m["op"] != "M1b")
        elif kind == "avmin":  # the results row with its item id, as avmin_reported.py writes it
            record(f"{jd}/avmin_reported.jsonl")
            item = f"{m['block']}/k{k:05d}" + (f"/{m['variant']}" if m.get("variant") else "")
            with open(f"{jd}/results.jsonl", "w", encoding="utf-8") as fh:
                fh.write(json.dumps(dict(id=item, k=k, decision="ACCEPT")) + "\n")
        else:  # labeller, census
            record(f"{jd}/{H.WRAPPERS[kind][2]}")

    def regrade(self, argv, run_env, out_txt):
        """avmin_regrade.py's output, found as its find_items finds the jobs: each ``--runs <run>/k*`` folder's
        results row, and the item folder its id names."""
        assert not self.running, "a regrade while a runner runs"
        self.regrades.append(argv)
        name = argv[argv.index("--name") + 1]
        out = f"{self.e.fdata}/avmin/regrade/{name}/regrade.jsonl"
        os.makedirs(os.path.dirname(out), exist_ok=True)
        with open(out, "w", encoding="utf-8") as fh:
            for root in [argv[i + 1][:-2] for i, x in enumerate(argv) if x == "--runs"]:
                for job in sorted(os.listdir(root)) if os.path.isdir(root) else []:
                    if not job.startswith("k") or not os.path.isfile(f"{root}/{job}/results.jsonl"):
                        continue
                    with open(f"{root}/{job}/results.jsonl", encoding="utf-8") as rf:
                        row = json.loads(rf.readline())
                    dj = f"{root}/{job}/{row['id'].replace('/', '__')}/decision.json"
                    fh.write(json.dumps(dict(decision_json=dj, t_fit=dict(record=1.5, applied=1.25), reproduces=True,
                                             record=dict(decision="ACCEPT"),
                                             regraded=dict(decision=DECISIONS.get(row["k"], "ACCEPT")))) + "\n")
        return 0


def loop(e, *extra, now=NOW):
    return LP.main(["--config", e.cfg_path, "--out", e.loop_out, "--work", e.work] + list(extra), _test=e.test,
                   _procs=e.sim, _now=lambda: H.utc(now))


def events(e):
    with open(os.path.join(e.loop_out, LP.LOG_NAME), encoding="utf-8") as fh:
        return [json.loads(x) for x in fh if x.strip()]


# ---------------------------------------------------------------------------------------------- the waves


def test_the_loop_runs_stage_one_to_its_end(lp):
    assert loop(lp) == LP.EXIT_OK
    ev = events(lp)
    stop = ev[-1]
    assert stop["event"] == "stop" and stop["exit"] == 0 and "S1.1: no E3 draws manifest yet" in stop["why"]
    kinds = [x["event"] for x in ev]
    assert kinds[0] == "start" and kinds.count("runner") == len(lp.sim.runs) >= 4
    # every stage-1 AV-min decision at T_fit 1.25 (PREREG-H3B 6.4): E4's regrade, then E2's (its AV-min jobs run once
    # the admitted draws are known); E3 W waits for its manifest
    assert [x["block"] for x in ev if x["event"] == "regrade"] == ["E4", "E2"]
    assert [x["argv"][x["argv"].index("--name") + 1] for x in ev if x["event"] == "regrade"] == [
        "e4-avmin-t1-tfit", "e2-avmin-t1-tfit"]
    # one thing at a time: every runner and regrade began after the one before it ended
    starts = [x["event"] for x in ev if x["event"] in ("runner", "runner end", "regrade", "regrade end")]
    assert len(starts) % 2 == 0 and all(a == b + " end" for a, b in zip(starts[1::2], starts[::2], strict=True))
    # each block's regrade came after every AV-min job of the block had run, and E4's before any labeller job of E4
    regraded = set()
    for x in ev:
        if x["event"] == "regrade":
            regraded.add(x["block"])
        elif x["event"] == "runner":
            names = [j["name"] for j in json.load(open(x["argv"][4], encoding="utf-8"))]
            assert "E4" in regraded or not any(n.startswith("e4-lab-") for n in names)
            assert "E4" not in regraded or not any(n.startswith("e4-avmin-") for n in names)
            assert "E2" not in regraded or not any(n.startswith("e2-avmin-") for n in names)
    assert regraded == {"E4", "E2"}
    # the counter, as the loop left it (it counts after each regrade too): every E4 item and both E2 doses finished
    c = json.load(open(os.path.join(lp.loop_out, "count-latest.json"), encoding="utf-8"))
    assert c["slip"]["e4_finished"] == 3 and c["slip"]["e2_doses_complete"] == 2 and not c["slip"]["moves"]
    s14 = next(s for s in c["steps"] if s["step"] == "S1.3")
    assert s14["done"] == s14["built"] and s14["failed"] == 0
    # the screens ran before AV-min and the labeller on E2 in each wave that held both
    for a in lp.sim.runs:
        names = [j["name"] for j in json.load(open(a[4], encoding="utf-8"))]
        scr = [i for i, n in enumerate(names) if n.startswith("e2-screen-")]
        rest = [i for i, n in enumerate(names) if n.startswith(("e2-avmin-", "e2-lab-"))]
        if scr and rest:
            assert max(scr) < min(rest)
    assert any("--workers" in a and a[a.index("--workers") + 1] == "3" for a in lp.sim.runs)
    assert all(a[a.index("--work") + 1] == lp.work for a in lp.sim.runs)
    # started again: nothing to run, nothing started
    n = len(lp.sim.runs)
    assert loop(lp) == LP.EXIT_OK and len(lp.sim.runs) == n


def test_pause_starts_nothing(lp):
    open(os.path.join(lp.work, "PAUSE"), "w").close()
    assert loop(lp) == LP.EXIT_PAUSED
    assert not os.path.exists(os.path.join(lp.loop_out, "builds")) and lp.sim.runs == []
    assert "PAUSE exists" in events(lp)[-1]["why"]


def test_pause_between_waves(lp):
    def pause(sim):
        open(os.path.join(lp.work, "PAUSE"), "w").close()

    lp.sim.on_run = pause  # PAUSE appears while the first runner runs
    assert loop(lp) == LP.EXIT_PAUSED and len(lp.sim.runs) == 1
    os.remove(os.path.join(lp.work, "PAUSE"))
    lp.sim.on_run = None
    assert loop(lp) == LP.EXIT_OK  # started again, it goes on where it stopped


def test_another_runner_that_is_not_paused(lp, tmp_path):
    other = tmp_path / "other-work"  # another runner's work folder (H3a's spill runner, say)
    other.mkdir()
    fd = LP.acquire_lock(str(other / "POOL.lock"))  # as its runner holds it (scheduler.acquire_pool_lock)
    try:
        assert loop(lp, "--other-work", str(other)) == LP.EXIT_BUSY and lp.sim.runs == []
        assert "two runners never run at once" in events(lp)[-1]["why"]
        (other / "PAUSE").write_text("")  # paused: this loop may run
        lp.sim.code = 0
        lp.sim.on_run = lambda sim: open(os.path.join(lp.work, "PAUSE"), "w").close()
        assert loop(lp, "--other-work", str(other)) == LP.EXIT_PAUSED and len(lp.sim.runs) == 1
    finally:
        LP.release_lock(fd)
    os.remove(other / "PAUSE")
    os.remove(os.path.join(lp.work, "PAUSE"))
    lp.sim.code = lp.sim.on_run = None
    assert loop(lp, "--other-work", str(other)) == LP.EXIT_OK  # its runner has ended: the lock is free
    assert not LP.lock_held(str(other / "POOL.lock")) and not LP.lock_held(str(tmp_path / "no-such-file"))


def test_failed_jobs_stop_the_loop_until_retried(lp):
    lp.sim.fail = {"e2-draw-m1-2hz-k14026"}
    assert loop(lp) == LP.EXIT_STUCK  # once everything else that could run has run
    assert "1 jobs failed (['e2-draw-m1-2hz-k14026']" in events(lp)[-1]["why"]
    lp.sim.fail = set()
    assert loop(lp, "--retry-failed") == LP.EXIT_OK
    retried = [a for a in lp.sim.runs if "--retry-failed" in a]
    assert len(retried) == 1  # the first wave of the second start only


def test_the_cut_off(lp):
    assert loop(lp, now="2026-11-09T11:00:00Z") == LP.EXIT_CUTOFF  # past the slip date too
    assert lp.sim.runs == [] and not os.path.exists(os.path.join(lp.loop_out, "builds"))
    ev = events(lp)
    assert [x for x in ev if x["event"] == "slip"][0]["moves"] is True  # nothing finished by Nov 2: it moves
    assert loop(lp, "--stop-at-cutoff", now="2026-11-03T00:00:00Z") == LP.EXIT_CUTOFF
    lp.sim.code = 0  # the runner "ends" at once; then PAUSE ends the test
    lp.sim.on_run = lambda sim: open(os.path.join(lp.work, "PAUSE"), "w").close()
    assert loop(lp, now="2026-11-03T00:00:00Z") == LP.EXIT_PAUSED  # Nov 3: the slip rule runs it on to Nov 9
    assert len(lp.sim.runs) == 1


def test_the_runner_stopped_at_the_cut_off(lp):
    clock = ["2026-11-02T10:00:00Z"]

    def stopped(argv, run_env, should_stop, cwd=None):
        lp.sim.runs.append(argv)
        assert not should_stop()
        clock[0] = "2026-11-02T12:00:00Z"  # the cut-off passes while the runner runs
        assert should_stop()
        return 130, True

    lp.sim.runner = stopped
    rc = LP.main(["--config", lp.cfg_path, "--out", lp.loop_out, "--work", lp.work, "--stop-at-cutoff"],
                 _test=lp.test, _procs=lp.sim, _now=lambda: H.utc(clock[0]))
    assert rc == LP.EXIT_CUTOFF and "passed while the runner ran" in events(lp)[-1]["why"]
    assert len(lp.sim.runs) == 1


def test_runner_exit_codes(lp):
    lp.sim.code = 3
    assert loop(lp) == LP.EXIT_BUSY
    lp.sim.code = 2
    assert loop(lp) == LP.EXIT_REFUSED
    lp.sim.code = 0  # it ends and runs nothing: the next wave is the same
    assert loop(lp) == LP.EXIT_STUCK and "without progress" in events(lp)[-1]["why"]


def test_a_regrade_config_and_a_regrade_that_does_not_reach(lp):
    full = dict(lp.cfg["regrade"])
    lp.cfg["regrade"] = dict(full, E4=[str(lp.base / "other.jsonl")])
    save(lp)
    assert loop(lp) == LP.EXIT_REFUSED and "config regrade does not name" in events(lp)[-1]["why"]
    assert lp.sim.regrades == []
    lp.cfg["regrade"] = full
    save(lp)
    sim_regrade = lp.sim.regrade
    lp.sim.regrade = lambda argv, run_env, out_txt: lp.sim.regrades.append(argv) or 0  # writes nothing
    assert loop(lp) == LP.EXIT_STUCK and "still await it" in events(lp)[-1]["why"]
    assert len(lp.sim.regrades) == 1
    lp.sim.regrade = lambda argv, run_env, out_txt: 1
    assert loop(lp) == LP.EXIT_STUCK and "the regrade exited 1 (E4)" in events(lp)[-1]["why"]
    # E4's regrade runs; E2's file is not named under E2: refused once E2's AV-min jobs await theirs
    lp.sim.regrade = sim_regrade
    lp.cfg["regrade"] = {b: v for b, v in full.items() if b != "E2"}
    save(lp)
    assert loop(lp) == LP.EXIT_REFUSED and "under E2" in events(lp)[-1]["why"]
    assert [a[a.index("--name") + 1] for a in lp.sim.regrades[-1:]] == ["e4-avmin-t1-tfit"]
    lp.cfg["regrade"] = full
    save(lp)
    assert loop(lp) == LP.EXIT_OK  # E2's regrade, then nothing left to run
    assert lp.sim.regrades[-1][lp.sim.regrades[-1].index("--name") + 1] == "e2-avmin-t1-tfit"


def test_one_loop_at_a_time(lp):
    os.makedirs(lp.loop_out)
    fd = LP.acquire_lock(os.path.join(lp.loop_out, LP.LOCK_NAME))
    try:
        assert loop(lp) == LP.EXIT_BUSY and lp.sim.runs == []
    finally:
        LP.release_lock(fd)
    assert loop(lp, "--dry-run") == LP.EXIT_OK and lp.sim.runs == []  # dry run: one build, nothing started
    assert "dry run: the next step would be the runner on" in events(lp)[-1]["why"]


def test_refusals(lp, tmp_path):
    for bad in (["--workers", "7"], ["--active-workers", "0"], ["--bogus"]):
        assert loop(lp, *bad) == LP.EXIT_REFUSED
    assert LP.main(["--config", lp.cfg_path, "--out", "D:/worldparts-data/census/x"], _test=lp.test,
                   _procs=lp.sim) == LP.EXIT_REFUSED  # refused before anything is made
    f = tmp_path / "afile"
    f.write_text("x")
    assert LP.main(["--config", lp.cfg_path, "--out", str(f)], _test=lp.test, _procs=lp.sim) == LP.EXIT_REFUSED
    lp.cfg["schema"] = "x"
    save(lp)
    assert loop(lp) == LP.EXIT_REFUSED and lp.sim.runs == []


# ---------------------------------------------------------------------------------------------- the wait


class FakeProc:
    def __init__(self, polls):
        self.polls, self.stopped, self.killed, self.pid = list(polls), 0, False, 1

    def poll(self):
        return self.polls.pop(0) if self.polls else None

    def kill(self):
        self.killed = True

    def wait(self):
        return 137


def test_wait():
    sleeps = []
    p = FakeProc([None, None, 0])
    assert LP.wait(p, lambda: False, sleep=sleeps.append) == (0, False) and sleeps == [LP.POLL_S] * 2
    t = [0.0]
    p = FakeProc([None, None, None, 130])
    stops = []
    assert LP.wait(p, lambda: True, sleep=lambda s: None, clock=lambda: t[0], stop=stops.append) == (130, True)
    assert stops == [p] and not p.killed  # stopped once, ended within the grace
    p = FakeProc([None] * 10)

    def tick(s):
        t[0] += 100.0

    assert LP.wait(p, lambda: True, sleep=tick, clock=lambda: t[0], stop=lambda x: None) == (137, True)
    assert p.killed  # not ended within the grace: killed
