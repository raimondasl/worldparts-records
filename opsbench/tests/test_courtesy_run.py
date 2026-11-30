"""The courtesy runner (research/courtesy_run.py): an injected idle time and injected suspend and resume functions on
real short jobs, each a parent process that starts a child (with the venv's python.exe each is itself a launcher and
the interpreter, so a job is a tree of four processes); one test freezes a real tree."""

from __future__ import annotations

import importlib.util
import json
import os
import signal
import sys
import time

import pytest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
spec = importlib.util.spec_from_file_location("courtesy_run_under_test", os.path.join(HERE, "research",
                                                                                       "courtesy_run.py"))
R = importlib.util.module_from_spec(spec)
spec.loader.exec_module(R)

WIN = pytest.mark.skipif(os.name != "nt", reason="Windows process trees, job objects and priority classes")

# parent: writes its pid and environment, runs a child, exits with the given code; child: writes its pid, burns CPU
# for a while, then appends a byte to <name>.tick every 20 ms until <name>.release exists (at most 60 s)
DUMMY = r'''
import json, os, subprocess, sys, time
mode, d, name = sys.argv[1], sys.argv[2], sys.argv[3]
def path(ext):
    return os.path.join(d, f"{name}.{ext}")
def put(ext, text):
    with open(path(ext) + ".tmp", "w") as fh:
        fh.write(text)
    os.replace(path(ext) + ".tmp", path(ext))
if mode == "parent":
    info = {v: os.environ.get(v) for v in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS", "EXTRA")}
    if os.name == "nt":
        import ctypes
        k32 = ctypes.WinDLL("kernel32")
        k32.GetCurrentProcess.restype = ctypes.c_void_p
        k32.GetPriorityClass.argtypes = [ctypes.c_void_p]
        info["priority"] = k32.GetPriorityClass(k32.GetCurrentProcess())
    put("info", json.dumps(info))
    put("parent", str(os.getpid()))
    subprocess.run([sys.executable, __file__, "child", d, name, sys.argv[5]])
    print("parent done", name)
    sys.exit(int(sys.argv[4]))
put("child", str(os.getpid()))
t = time.process_time()
while time.process_time() - t < float(sys.argv[4]):
    pass
t0 = time.time()
while not os.path.exists(path("release")) and time.time() - t0 < 60:
    with open(path("tick"), "ab") as fh:
        fh.write(b".")
    time.sleep(0.02)
'''


class Idle:
    def __init__(self, v):
        self.v = v

    def __call__(self):
        return self.v


class Procs:
    """Injected suspend and resume: records the calls and fails on a second suspend of a suspended PID."""

    def __init__(self):
        self.suspended, self.calls = set(), []

    def suspend(self, pid):
        assert pid not in self.suspended, f"{pid} suspended twice"
        self.suspended.add(pid)
        self.calls.append(("s", pid))
        return True

    def resume(self, pid):
        self.suspended.discard(pid)
        self.calls.append(("r", pid))
        return True


AWAY, ACTIVE = 1e6, 0.0


@pytest.fixture
def env(tmp_path):
    d = tmp_path / "jobs"
    d.mkdir()
    (d / "dummy.py").write_text(DUMMY)
    (tmp_path / "work").mkdir()
    made = []

    def job(name, rc=0, burn=0.0, release=False):
        if release:
            (d / f"{name}.release").write_text("")
        return dict(name=name, cmd=[sys.executable, str(d / "dummy.py"), "parent", str(d), name, str(rc), str(burn)],
                    cwd=str(tmp_path), env={"EXTRA": "x", "OPENBLAS_NUM_THREADS": "8"})

    def runner(jobs, workers=2, active=1, idle=AWAY, fake=True, **kw):
        procs, idle_fn, logs = Procs(), Idle(idle), []
        if fake:
            kw.update(suspend_fn=procs.suspend, resume_fn=procs.resume)
        r = R.Runner(jobs, str(tmp_path / "out"), workers=workers, active_workers=active, away_after=600.0,
                     work=str(tmp_path / "work"), poll_s=0.05, state_s=0.0, heartbeat_s=1e9, log=logs.append,
                     idle_fn=idle_fn, process_guards=False, **kw)
        made.append(r)
        return r, procs, idle_fn, logs

    yield d, job, runner
    for r in made:
        r.close()
    for f in d.glob("*.tick"):
        (d / (f.stem + ".release")).write_text("")


def wait_for(cond, what, timeout=30.0):
    t = time.monotonic() + timeout
    while time.monotonic() < t:
        v = cond()
        if v:
            return v
        time.sleep(0.02)
    raise AssertionError(f"timed out waiting for {what}")


def pid_file(d, name, role):
    p = d / f"{name}.{role}"
    return int(p.read_text()) if p.exists() else None


def pids(d, name):
    """(parent, child) interpreter pids once both have started."""
    return wait_for(lambda: pid_file(d, name, "child") and (pid_file(d, name, "parent"), pid_file(d, name, "child")),
                    f"{name}'s child")


def assert_tree_frozen(procs, job, must):
    """The job's frozen processes: the ones that must be (its root and the dummy's two interpreters), all of them
    suspended, each one of the job's tree (a Toolhelp32 descendant or a member of its job object), none a console
    host. Returns them."""
    got = set(job.frozen_pids)
    t = R.process_table()
    tree = {job.pid} | set(R.descendants(job.pid, t)) | set(job.jobobj.pids())
    assert job.frozen and job.frozen_pids[0] == job.pid, job.frozen_pids
    assert must <= got <= tree and got <= procs.suspended, (must, got, tree, procs.suspended)
    assert all(t.get(p, (0, ""))[1].lower() != "conhost.exe" for p in got), [t.get(p) for p in got]
    return got


def wait_gone(pids_):
    """Until none of these processes is in the snapshot (an exited process whose handle is still held is not; a PID
    passed on to a new process meanwhile counts as gone)."""
    born = {p: R.creation_time(p) for p in pids_}

    def gone():
        t = R.process_table()
        return all(p not in t or R.creation_time(p) != b for p, b in born.items())

    wait_for(gone, f"processes {sorted(pids_)} to end", timeout=10)


def state(tmp_out):
    with open(os.path.join(tmp_out, R.STATE_FILE), encoding="utf-8") as fh:
        return json.load(fh)


def done(r, name):
    return R.read_done(r.out, name)


def names(jobs):
    return [j.name for j in jobs]


# ------------------------------------------------------------------------------------------ gating and freezing


@WIN
def test_start_gating_tree_freeze_and_thaw(env):
    d, job, runner = env
    r, procs, idle, logs = runner([job("a"), job("b"), job("c")], workers=2, active=1, idle=AWAY)
    r.step()  # away: limit 2
    assert names(r.running) == ["a", "b"] and names(r.pending) == ["c"]
    pids(d, "a")
    bp, bc = pids(d, "b")
    b = r.running[1]
    idle.v = ACTIVE  # the owner is back: limit 1, the job started last freezes, as a whole tree
    r.step()
    tree_b = assert_tree_frozen(procs, b, {b.pid, bp, bc})
    assert procs.suspended == tree_b  # job a is left alone
    st = state(r.out)
    assert (st["mode"], st["limit"], st["running"], st["frozen"], st["pending"]) == ("active", 1, ["a"], ["b"], 1)
    r.step()  # nothing is suspended twice, and no job starts while one is frozen
    assert [c for c in procs.calls if c[0] == "s"] == [("s", p) for p in b.frozen_pids]
    assert names(r.pending) == ["c"]
    (d / "a.release").write_text("")
    wait_for(lambda: r.running[0].proc.poll() is not None, "a's end")
    r.step()  # a finishes; b is thawed before c may start, and then the limit (1) is taken
    assert procs.suspended == set() and {p for s, p in procs.calls if s == "r"} == tree_b
    assert names(r.running) == ["b"] and names(r.pending) == ["c"] and done(r, "a")["ok"]
    idle.v = AWAY
    r.step()
    assert names(r.running) == ["b", "c"]
    for n in ("b", "c"):
        (d / f"{n}.release").write_text("")
    res = r.run()
    assert sorted(res["done"]) == ["a", "b", "c"] and (res["failed"], res["unfinished"], res["stopped"]) == ([], [],
                                                                                                         False)
    rb = done(r, "b")
    assert rb["ok"] and rb["frozen_s"] > 0 and rb["processes"] >= 4 and rb["cpu_s"] is not None
    # BLAS at 1 thread whatever the job's env says, the job's own variables kept, idle priority
    info = json.loads((d / "a.info").read_text())
    assert info == dict(OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1", MKL_NUM_THREADS="1", EXTRA="x",
                        priority=0x40)
    st = state(r.out)
    assert (st["mode"], st["done"], st["failed"], st["running"], st["frozen"]) == ("stopped", 3, [], [], [])


@WIN
def test_pause_workers_cap_and_stop(env):
    d, job, runner = env
    work = d.parent / "work"
    (work / "WORKERS").write_text("1")
    r, procs, idle, logs = runner([job("a"), job("b")], workers=2, idle=AWAY)
    r.step()  # away, but WORKERS caps the limit at 1
    assert names(r.running) == ["a"] and state(r.out)["limit"] == 1
    ap, ac = pids(d, "a")
    a = r.running[0]
    (work / "PAUSE").write_text("")
    r.step()  # PAUSE: limit 0, every running job frozen
    assert procs.suspended == assert_tree_frozen(procs, a, {a.pid, ap, ac}) and names(r.pending) == ["b"]
    assert (state(r.out)["mode"], state(r.out)["limit"]) == ("paused", 0)
    (work / "PAUSE").unlink()
    (work / "WORKERS").unlink()
    r.step()  # limit 2: a thaws first, then b starts
    assert procs.suspended == set() and names(r.running) == ["a", "b"]
    bp, bc = pids(d, "b")
    b = r.running[1]
    (work / "PAUSE").write_text("")
    r.step()
    tree = assert_tree_frozen(procs, a, {a.pid, ap, ac}) | assert_tree_frozen(procs, b, {b.pid, bp, bc})
    assert procs.suspended == tree  # both trees
    r._on_signal(signal.SIGINT, None)  # Ctrl-C: resume everything frozen, end the running jobs, no DONE.json
    res = r.run()
    assert res["stopped"] and sorted(res["unfinished"]) == ["a", "b"] and procs.suspended == set()
    wait_gone(tree)  # the job objects ended the whole trees
    assert done(r, "a") is None and done(r, "b") is None
    (work / "PAUSE").unlink()
    r2, _, _, _ = runner([job("a"), job("b")], workers=2)
    assert names(r2.pending) == ["a", "b"]  # they run again at the next start


# ------------------------------------------------------------------------------------------ resuming and failures


@WIN
def test_resume_skips_finished_jobs_and_records_failures(env):
    d, job, runner = env
    jobs = [job("ok", burn=0.3, release=True), job("bad", rc=3, release=True), job("ok2", release=True),
            dict(name="missing", cmd=[str(d / "no-such-program.exe")], cwd=None, env={})]
    r, _, _, _ = runner(jobs, workers=3)
    res = r.run()
    assert sorted(res["done"]) == ["ok", "ok2"] and sorted(res["failed"]) == ["bad", "missing"]
    ok, bad, missing = done(r, "ok"), done(r, "bad"), done(r, "missing")
    assert ok["ok"] and ok["returncode"] == 0 and ok["attempt"] == 1
    assert ok["cpu_s"] >= 0.25  # the child's CPU counts: the job object holds the whole tree
    assert not bad["ok"] and bad["returncode"] == 3
    assert missing["returncode"] is None and "error" in missing
    assert "parent done ok" in (d.parent / "out" / "ok" / "stdout.txt").read_text()
    st = state(r.out)
    assert st["done"] == 2 and sorted(st["failed"]) == ["bad", "missing"]
    # a second start skips every finished job
    os.remove(os.path.join(r.out, "ok2", R.DONE_FILE))
    r2, _, _, _ = runner(jobs, workers=3)
    assert names(r2.pending) == ["ok2"]
    r2.run()
    assert done(r2, "ok2")["attempt"] == 2 and done(r2, "ok")["attempt"] == 1
    # --retry-failed runs the failed ones again and keeps the failed record
    r3, _, _, _ = runner(jobs, workers=3, retry_failed=True)
    assert names(r3.pending) == ["bad", "missing"]
    r3.run()
    assert done(r3, "bad")["attempt"] == 2 and os.path.isfile(os.path.join(r3.out, "bad", "DONE.failed-1.json"))
    assert done(r3, "missing")["attempt"] == 2  # a start that failed is an attempt too


# ------------------------------------------------------------------------------------------ a real freeze


@WIN
def test_real_freeze_stops_the_whole_tree(env):
    d, job, runner = env
    r, _, _, _ = runner([job("a")], workers=1, fake=False, freeze=True)
    r.step()
    parent, child = pids(d, "a")
    a = r.running[0]
    assert {parent, child} <= set(R.descendants(a.pid))  # the Toolhelp32 tree alone finds them
    tick = d / "a.tick"
    wait_for(lambda: tick.exists() and tick.stat().st_size > 2, "ticks")
    (d.parent / "work" / "PAUSE").write_text("")
    r.step()
    assert a.frozen and {a.pid, parent, child} <= set(a.frozen_pids)
    time.sleep(0.1)  # a write already in the kernel when the child was stopped lands first
    n = tick.stat().st_size
    time.sleep(0.5)
    assert tick.stat().st_size == n  # the child (a grandchild of the root) is stopped
    (d.parent / "work" / "PAUSE").unlink()
    r.step()
    assert not a.frozen and not a.frozen_pids
    wait_for(lambda: tick.stat().st_size > n, "ticks after the thaw", timeout=10)
    (d / "a.release").write_text("")
    assert r.run()["done"] == ["a"] and done(r, "a")["frozen_s"] >= 0.5


@WIN
def test_json_rename_waits_for_a_reader(tmp_path):
    """A reader (or a virus scanner) holding the file open makes the rename fail on Windows for a moment: the write
    tries again instead of failing (a failed final state write once left 'away' in COURTESY_RUN.json)."""
    import threading

    p = tmp_path / "x.json"
    p.write_text("{}")
    fh = open(p, encoding="utf-8")
    threading.Timer(0.3, fh.close).start()
    R._write_json(str(p), {"a": 1})
    assert json.loads(p.read_text()) == {"a": 1}
    fh2 = open(p, encoding="utf-8")
    try:
        with pytest.raises(PermissionError):
            R._write_json(str(p), {"a": 2}, tries=2)
    finally:
        fh2.close()
    assert json.loads(p.read_text()) == {"a": 1} and not list(tmp_path.glob("*.tmp"))


# ------------------------------------------------------------------------------------------ jobs file and command line


@pytest.mark.parametrize("bad, msg", [
    ({}, "non-empty JSON list"),
    ([{"name": "a", "cmd": ["x"]}, {"name": "A", "cmd": ["x"]}], "repeats"),
    ([{"name": "../a", "cmd": ["x"]}], "not a folder name"),
    ([{"name": "COURTESY_RUN.json", "cmd": ["x"]}], "not a folder name"),
    ([{"name": "a", "cmd": []}], "non-empty list"),
    ([{"name": "a", "cmd": "python x.py"}], "non-empty list"),
    ([{"name": "a", "cmd": ["x"], "cwd": "Z:/no/such/folder"}], "not an existing folder"),
    ([{"name": "a", "cmd": ["x"], "env": {"A": 1}}], "env must map"),
    ([{"name": "a", "cmd": ["x"], "envs": {}}], "unknown keys"),
])
def test_jobs_file_is_checked(bad, msg):
    with pytest.raises(ValueError, match=msg):
        R.check_jobs(bad)


def test_command_line_help_and_dry_run(tmp_path, capsys):
    with pytest.raises(SystemExit) as e:
        R.main(["--help"])
    assert e.value.code == 0
    jf = tmp_path / "jobs.json"
    jf.write_text(json.dumps([dict(name="a", cmd=[sys.executable, "-c", "pass"], cwd=str(tmp_path))]))
    out = tmp_path / "out"
    assert R.main([str(jf), str(out), "--dry-run", "--work", str(tmp_path), "--workers", "4"]) == 0
    text = capsys.readouterr().out
    assert "1 jobs: 0 done, 0 failed, 1 to run" in text and "PAUSE" in text
    assert not out.exists()  # a dry run starts and writes nothing
    jf.write_text("[]")
    assert R.main([str(jf), str(out), "--dry-run"]) == 2
