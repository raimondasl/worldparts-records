"""Courtesy mode of the scheduler (sealed/APPENDIX.md A6.13): fast unit tests with an injected idle time and
injected suspend and resume functions, and two real Windows tests (3 workers on a CPU-busy dummy job; an exit
without shutdown under PAUSE, on sleeping jobs)."""

import argparse
import json
import os
import subprocess
import sys
import threading
import time
from concurrent.futures import Future
from concurrent.futures.process import BrokenProcessPool

import pytest

import generators.scheduler as S

PIDS = [101, 102, 103, 104, 105, 106]


class Idle:
    """An injected idle time: a number of seconds, None (unknown) or an exception to raise."""

    def __init__(self, v=0.0):
        self.v = v

    def __call__(self):
        if isinstance(self.v, BaseException):
            raise self.v
        return self.v


class Procs:
    """Injected suspend and resume: records every call and fails on a second suspend of a frozen PID."""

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


def courtesy(tmp_path, workers=6, active=1, away=600.0, idle=0.0):
    procs, idle_fn, logs = Procs(), Idle(idle), []
    c = S.Courtesy(workers, active, away, work=str(tmp_path), log=logs.append, idle_fn=idle_fn,
                   suspend_fn=procs.suspend, resume_fn=procs.resume, settle_s=0.0)
    return c, procs, idle_fn, logs


def busy(pids, idle=()):
    return lambda: {p: p not in idle for p in pids}


def key(st):
    return st["mode"], st["limit"], st["running"], st["frozen"], st["held"]


# ------------------------------------------------------------------------------------------ the rule


def test_owner_active_freezes_all_but_the_lowest_pid_and_away_thaws_them(tmp_path):
    c, procs, idle, logs = courtesy(tmp_path)
    st = c.tick(0, PIDS, busy(PIDS))
    assert key(st) == ("active", 1, 1, 5, 5) and procs.suspended == {102, 103, 104, 105, 106}
    assert logs[-1].endswith("owner active: 1 worker running, 5 frozen")
    idle.v = 700.0
    st = c.tick(0, PIDS, busy(PIDS))
    assert key(st) == ("away", 6, 6, 0, 0) and procs.suspended == set()
    assert logs[-1].endswith("away 11 min: 6 workers")
    idle.v = 3.0
    st = c.tick(0, PIDS, busy(PIDS))
    assert procs.suspended == {102, 103, 104, 105, 106}  # the same stable set
    n_calls, n_logs = len(procs.calls), len(logs)
    for _ in range(5):  # nothing changes: no second suspend (Procs would fail), no new line
        assert key(c.tick(0, PIDS, busy(PIDS))) == ("active", 1, 1, 5, 5)
    assert len(procs.calls) == n_calls and len(logs) == n_logs


def test_the_limit_follows_away_after_and_the_workers_file(tmp_path):
    c, procs, idle, logs = courtesy(tmp_path, away=600.0)
    idle.v = 599.9
    assert c.read() == ("active", 599.9, 1)
    idle.v = 600.0
    assert c.read() == ("away", 600.0, 6)
    (tmp_path / "WORKERS").write_text("3")
    st = c.tick(0, PIDS, busy(PIDS))
    assert key(st) == ("away", 3, 3, 3, 3) and procs.suspended == {104, 105, 106}
    assert "work/WORKERS caps it at 3" in logs[-1]
    idle.v = 0.0
    assert c.read()[2] == 1  # min(active_workers, WORKERS)
    (tmp_path / "WORKERS").write_text("0")
    assert c.read()[2] == 0
    (tmp_path / "WORKERS").write_text("many")
    assert c.read()[2] == 1  # unreadable: ignored
    c2, *_ = courtesy(tmp_path, workers=4, active=9)
    assert c2.active_workers == 4


def test_pause_freezes_every_worker_and_its_removal_thaws_the_idle_ones(tmp_path):
    c, procs, idle, logs = courtesy(tmp_path)
    flags = busy(PIDS, idle={104, 105, 106})
    (tmp_path / "PAUSE").write_text("")
    st = c.tick(0, PIDS, flags)
    assert key(st) == ("paused", 0, 0, 6, 3) and procs.suspended == set(PIDS)
    assert "paused" in logs[-1] and "6 frozen" in logs[-1]
    os.remove(tmp_path / "PAUSE")
    st = c.tick(0, PIDS, flags)
    # idle workers go on (they may hold the call queue's lock); of the three in a job, the lowest runs
    assert procs.suspended == {102, 103} and key(st) == ("active", 1, 1, 2, 2)
    idle.v = 1e4
    assert key(c.tick(0, PIDS, flags)) == ("away", 6, 3, 0, 0) and procs.suspended == set()


def test_idle_workers_are_never_frozen_while_the_limit_is_above_zero(tmp_path):
    c, procs, idle, logs = courtesy(tmp_path)
    st = c.tick(0, PIDS, busy(PIDS, idle={101, 102, 103}))
    assert procs.suspended == {105, 106} and key(st) == ("active", 1, 1, 2, 2) and st["idle_workers"] == 3


def test_a_worker_leaving_its_job_as_it_is_frozen_is_thawed_at_once(tmp_path):
    c, procs, idle, logs = courtesy(tmp_path)
    reads = iter([{p: True for p in PIDS}, {p: p != 106 for p in PIDS}])
    st = c.tick(0, PIDS, lambda: next(reads))
    assert procs.suspended == {102, 103, 104, 105} and ("r", 106) in procs.calls
    assert key(st) == ("active", 1, 1, 4, 4)


def test_frozen_jobs_go_on_one_by_one_when_the_running_worker_runs_dry(tmp_path):
    c, procs, idle, logs = courtesy(tmp_path, workers=3)
    pids = [101, 102, 103]
    c.tick(0, pids, busy(pids), pending=lambda: 3)
    assert procs.suspended == {102, 103}
    # 101 is between two jobs (its flag reads 0) while its next job is on the way (in flight: 2 held + 1) or
    # still queued (5 more): no thaw, the queue has not run dry (review finding 1)
    for pending in (3, 8):
        st = c.tick(0, pids, busy(pids, idle={101}), pending=lambda n=pending: n)
        assert procs.suspended == {102, 103} and key(st) == ("active", 1, 0, 2, 2), pending
    c.tick(0, pids, busy(pids, idle={101}), pending=lambda: 2)  # only the held jobs: the lowest one goes on
    assert procs.suspended == {103}
    c.tick(0, pids, busy(pids, idle={101}), pending=lambda: 2)  # 102 runs: nothing changes
    assert procs.suspended == {103}
    c.tick(0, pids, busy(pids, idle={101, 102}), pending=lambda: 1)
    assert procs.suspended == set()


def test_after_pause_a_held_job_goes_on_when_no_free_worker_can_take_the_queue(tmp_path):
    """Every worker frozen in a job (PAUSE removed): jobs still queued cannot reach a worker, so the lowest held
    job goes on even though the queue is not empty (otherwise nothing would ever run)."""
    c, procs, idle, logs = courtesy(tmp_path, workers=3)
    pids = [101, 102, 103]
    (tmp_path / "PAUSE").write_text("")
    c.tick(0, pids, busy(pids), pending=lambda: 9)
    assert procs.suspended == {101, 102, 103}
    os.remove(tmp_path / "PAUSE")
    st = c.tick(0, pids, busy(pids), pending=lambda: 9)
    assert procs.suspended == {102, 103} and key(st) == ("active", 1, 1, 2, 2)
    # an idle frozen worker is thawed and takes the queue instead of a held job
    c2, procs2, *_ = courtesy(tmp_path, workers=3)
    (tmp_path / "PAUSE").write_text("")
    c2.tick(0, pids, busy(pids, idle={103}), pending=lambda: 9)
    os.remove(tmp_path / "PAUSE")
    c2.tick(0, pids, busy(pids, idle={103}), pending=lambda: 9)
    assert procs2.suspended == {101, 102}


def test_gone_workers_are_released_and_new_ones_handled_at_the_next_tick(tmp_path):
    c, procs, idle, logs = courtesy(tmp_path)
    c.tick(0, PIDS, busy(PIDS))
    st = c.tick(0, [101, 102, 103], busy([101, 102, 103]))  # 104-106 gone with their jobs
    assert c.frozen == {102, 103} and st["frozen"] == 2
    assert {("r", 104), ("r", 105), ("r", 106)} <= set(procs.calls)
    starting = {101: True, 102: True, 103: True}  # 107 has not started: left alone
    st = c.tick(0, [101, 102, 103, 107], lambda: dict(starting))
    assert 107 not in procs.suspended and st["starting"] == 1
    st = c.tick(0, [101, 102, 103, 107], lambda: {**starting, 107: True})
    assert 107 in procs.suspended and st["frozen"] == 3


def test_wrap_around_of_the_tick_count(tmp_path):
    assert S.idle_ms_from_ticks(5, 2**32 - 995) == 1000
    assert S.idle_seconds(ticks=lambda: (5, 2**32 - 995)) == 1.0
    assert S.idle_seconds(ticks=lambda: (1600, 1000)) == 0.6
    assert S.idle_seconds(ticks=lambda: (2**32 - 1, 2**32 - 1)) == 0.0


def test_a_failed_idle_call_counts_as_the_owner_being_active(tmp_path):
    assert S.idle_seconds(ticks=lambda: None) is None

    def boom():
        raise OSError("no user32")

    assert S.idle_seconds(ticks=boom) is None
    for v in (None, OSError("x"), float("nan"), -5.0):
        c, procs, idle, logs = courtesy(tmp_path, idle=v)
        st = c.tick(0, PIDS, busy(PIDS))
        assert key(st) == ("active", 1, 1, 5, 5) and st["idle_s"] is None, v
        assert "owner active (input time unknown)" in logs[-1]


def test_release_thaws_everything_and_a_tick_of_the_old_pool_does_nothing(tmp_path):
    c, procs, idle, logs = courtesy(tmp_path)
    c.tick(0, PIDS, busy(PIDS))
    assert c.release_all(gen=1) == [102, 103, 104, 105, 106] and procs.suspended == set()
    n = len(procs.calls)
    c.tick(0, PIDS, busy(PIDS))  # the old pool: nothing
    assert len(procs.calls) == n
    new = [201, 202, 203]
    c.tick(1, new, busy(new))
    assert procs.suspended == {202, 203}
    c.release_all(close=True)
    c.tick(1, new, busy(new))
    assert procs.suspended == set() and c.closed


# ------------------------------------------------------------------------------------------ the runtime


class World:
    """Fake worker processes: each pool gets its own PIDs, which take jobs from the call queue in order; a frozen
    PID does nothing."""

    def __init__(self, *pid_sets):
        self.pid_sets = list(pid_sets)
        self.suspended, self.events, self.pools = set(), [], []
        self.lock = threading.RLock()

    def suspend(self, pid):
        with self.lock:
            assert pid not in self.suspended, f"{pid} suspended twice"
            self.suspended.add(pid)
            self.events.append(("suspend", pid))
        return True

    def resume(self, pid):
        with self.lock:
            self.suspended.discard(pid)
            self.events.append(("resume", pid))
            for p in self.pools:
                p.assign()
        return True


class FakeProc:
    """A fake worker process. ``terminate`` ends it, and, as CPython's manager thread does for a pool that lost a
    worker, then fails every job still in its pool with BrokenProcessPool (in another thread)."""

    def __init__(self, pool, pid):
        self.pool, self.pid, self.alive = pool, pid, True

    def is_alive(self):
        return self.alive

    def terminate(self):
        with self.pool.world.lock:
            if not self.alive:
                return
            self.alive = False
            self.pool.world.events.append(("terminate", self.pid))
        threading.Thread(target=self.pool.break_, daemon=True).start()


class FakePool:
    def __init__(self, world):
        self.world, self.pids = world, world.pid_sets.pop(0)
        self.queue, self.job, self.submitted, self.down = [], {}, 0, False
        self.hold = False  # a submitted job stays on its way to a worker (the gap between two jobs)
        self.poison = None  # the next submitted job fails with this, as a call-queue feeder error does
        self.broken, self.cpu = False, 0.0
        self._processes = {p: FakeProc(self, p) for p in self.pids}
        world.pools.append(self)
        world.events.append(("make", id(self)))

    def assign(self):
        with self.world.lock:
            if self.hold or self.broken:
                return
            for pid in self.pids:
                if self.queue and pid not in self.job and pid not in self.world.suspended:
                    self.job[pid] = self.queue.pop(0)

    def submit(self, fn, *args):
        f = Future()
        with self.world.lock:
            if self.broken:
                raise BrokenProcessPool("the fake pool is broken")
            if self.poison is not None:  # never reaches a worker; the pool itself stays whole
                exc, self.poison = self.poison, None
                threading.Timer(0.01, f.set_exception, (exc,)).start()
                return f
            self.queue.append((f, fn, args))
            self.submitted += 1
            self.assign()
        return f

    def finish(self, pid, cpu=0.0):
        """The job on ``pid`` returns; ``cpu``: the CPU seconds it used (what the worker adds to its slot)."""
        with self.world.lock:
            assert pid not in self.world.suspended
            f, fn, args = self.job.pop(pid)
            self.cpu += cpu
            self.assign()
        f.set_result(fn(*args))

    def break_(self):
        with self.world.lock:
            items = [self.job.pop(p) for p in list(self.job)] + self.queue
            self.queue, self.broken = [], True
        for f, _fn, _args in items:
            f.set_exception(BrokenProcessPool("a worker process was terminated"))

    def flags(self):
        with self.world.lock:
            return {p: p in self.job for p in self.pids if self._processes[p].alive}

    def shutdown(self, wait=True, cancel_futures=False):
        self.down = True
        self.world.events.append(("shutdown", id(self)))


class FakeRuntime(S.Runtime):
    world = None

    def _make_pool(self):
        pool = FakePool(self.world)
        return pool, pool

    @staticmethod
    def _pool_pids(ex):
        return [p for p in ex.pids if ex._processes[p].alive]

    @staticmethod
    def _flags(slots):
        return slots.flags()

    @staticmethod
    def _cpu_s(slots):
        return slots.cpu


def fake_runtime(tmp_path, world, idle, logs, workers=3, **kw):
    cls = type("FR", (FakeRuntime,), {"world": world})
    return cls(workers=workers, work=str(tmp_path), log=logs.append, idle_fn=idle, suspend_fn=world.suspend,
               resume_fn=world.resume, poll_s=3600.0, **kw)  # the test ticks by hand


def wait_for(cond, timeout=5.0):
    t = time.monotonic() + timeout
    while not cond():
        assert time.monotonic() < t, "timed out"
        time.sleep(0.01)


def test_dispatch_counts_jobs_held_by_frozen_workers(tmp_path):
    """Away, three jobs run; the owner comes back: two workers freeze with their jobs, and the running one takes
    every next job (in flight < limit + held) until the queue is empty; then the frozen jobs go on one by one.
    Every result is the job's own."""
    world, idle, logs = World([101, 102, 103]), Idle(1e4), []
    rt = fake_runtime(tmp_path, world, idle, logs)
    pool = world.pools[-1]
    try:
        futs = [rt.submit(pow, 2, i) for i in range(8)]
        wait_for(lambda: pool.submitted == 3)
        time.sleep(0.05)
        assert pool.submitted == 3 and sorted(pool.job) == [101, 102, 103]
        idle.v = 0.0
        assert key(rt._tick()) == ("active", 1, 1, 2, 2) and world.suspended == {102, 103}
        time.sleep(0.05)
        assert pool.submitted == 3
        for n in range(4, 9):
            pool.finish(101)
            wait_for(lambda n=n: pool.submitted == n)
            time.sleep(0.05)
            assert pool.submitted == n and sorted(pool.job) == [101, 102, 103]
            assert key(rt._tick()) == ("active", 1, 1, 2, 2)
        pool.finish(101)
        assert key(rt._tick()) == ("active", 1, 1, 1, 1) and world.suspended == {103}
        pool.finish(102)
        assert key(rt._tick()) == ("active", 1, 1, 0, 0) and world.suspended == set()
        pool.finish(103)
        assert [f.result(timeout=5) for f in futs] == [2**i for i in range(8)]
        assert rt.status()["running"] == 0
    finally:
        rt.shutdown()


def test_a_broken_pool_is_replaced_only_after_its_workers_are_thawed(tmp_path):
    world, idle, logs = World([101, 102, 103], [201, 202, 203]), Idle(1e4), []
    rt = fake_runtime(tmp_path, world, idle, logs)
    old = world.pools[-1]
    try:
        for i in range(3):
            rt.submit(pow, 3, i)
        wait_for(lambda: old.submitted == 3)
        idle.v = 0.0
        rt._tick()
        assert world.suspended == {102, 103}
        with rt._cv:
            rt._restart(rt._gen, BrokenProcessPool("a worker was lost"))
        new = world.pools[-1]
        wait_for(lambda: old.down)
        ev = world.events
        made = ev.index(("make", id(new)))
        assert {("resume", 102), ("resume", 103)} <= set(ev[:made]) and world.suspended == set()
        assert ev.index(("shutdown", id(old))) > made
        assert all(ev.index(("terminate", p)) > made for p in (101, 102, 103))  # thawed first, then ended
        assert rt._held == 0 and rt.courtesy.gen == rt._gen == 1
    finally:
        rt.shutdown()


def winerror6():
    e = OSError(None, "The handle is invalid", None, 6)
    if getattr(e, "winerror", None) != 6:  # not Windows: the fourth argument is not winerror there
        e.winerror = 6
    assert S.infrastructure_error(e)
    return e


def finish_all(pool, futs, timeout=5.0):
    t = time.monotonic() + timeout
    while not all(f.done() for f in futs):
        assert time.monotonic() < t, "timed out"
        for p in list(pool.job):
            if p not in pool.world.suspended:
                pool.finish(p)
        time.sleep(0.01)


def test_no_thaw_while_the_running_workers_next_job_is_on_its_way(tmp_path):
    """Review findings 1 and 6: the running worker is between two jobs (its flag reads 0) while its next job is on
    its way and more are queued. A poll then thaws no held job (the limit would be exceeded, and the queued jobs
    would wait behind the held one): they all run first on the running worker, and then the held jobs go on one by
    one."""
    world, idle, logs = World([101, 102, 103]), Idle(1e4), []
    rt = fake_runtime(tmp_path, world, idle, logs)
    pool = world.pools[-1]
    try:
        futs = [rt.submit(pow, 2, i) for i in range(3)]
        wait_for(lambda: pool.submitted == 3)
        idle.v = 0.0
        rt._tick()
        assert world.suspended == {102, 103}
        queued = [rt.submit(pow, 3, i, prio=-1) for i in range(6)]
        for n in range(6):
            pool.hold = True
            pool.finish(101)  # 101's job returns and its next one is dispatched ...
            wait_for(lambda n=n: pool.submitted == 4 + n)
            st = rt._tick()  # ... and the poll lands before that job reaches 101
            assert world.suspended == {102, 103} and key(st) == ("active", 1, 0, 2, 2), n
            pool.hold = False
            pool.assign()
            assert sorted(pool.job) == [101, 102, 103]
            assert key(rt._tick()) == ("active", 1, 1, 2, 2)
        pool.finish(101)  # the queue has run dry: the held jobs go on, the lowest PID first
        assert key(rt._tick()) == ("active", 1, 1, 1, 1) and world.suspended == {103}
        pool.finish(102)
        assert key(rt._tick()) == ("active", 1, 1, 0, 0) and world.suspended == set()
        pool.finish(103)
        assert [f.result(timeout=5) for f in futs] == [1, 2, 4]
        assert [f.result(timeout=5) for f in queued] == [3**i for i in range(6)]
    finally:
        rt.shutdown()


def test_run_job_returns_the_jobs_own_result_and_adds_its_cpu_time(monkeypatch):
    slots = [os.getpid(), 0, 0]
    monkeypatch.setattr(S, "_SLOTS", slots)
    monkeypatch.setattr(S, "_SLOT", 0)

    def spin(s):
        end = time.process_time() + s
        while time.process_time() < end:
            pass
        return "spun"

    assert S._run_job(spin, 0.05) == "spun" and slots[1] == 0
    assert 0.04e6 <= slots[2] <= 0.5e6, slots
    before = slots[2]
    assert S._run_job(time.sleep, 0.1) is None
    assert slots[2] - before < 0.05e6  # time without CPU (asleep, or frozen) adds none
    with pytest.raises(ZeroDivisionError):
        S._run_job(divmod, 1, 0)
    assert slots[1] == 0


def test_job_cpu_hours_leave_out_the_time_a_job_is_frozen(tmp_path):
    """Review finding 3: the heartbeat's hours are the CPU time the workers spent inside jobs (each worker adds its
    jobs' own CPU time to its slot), not the time from dispatch to result, which counted the time a job was frozen;
    the sum runs over every pool of the run."""
    world, idle, logs = World([101, 102, 103], [201, 202, 203]), Idle(1e4), []
    rt = fake_runtime(tmp_path, world, idle, logs)
    pool = world.pools[-1]
    try:
        futs = [rt.submit(pow, 3, i) for i in range(3)]
        wait_for(lambda: pool.submitted == 3)
        idle.v = 0.0
        rt._tick()
        assert world.suspended == {102, 103}
        time.sleep(0.3)  # two jobs frozen
        idle.v = 1e4
        rt._tick()
        for p, cpu in ((101, 0.5), (102, 0.25), (103, 0.25)):
            pool.finish(p, cpu=cpu)
        assert [f.result(timeout=5) for f in futs] == [1, 3, 9]
        assert rt.job_cpu_s() == pytest.approx(1.0)
        with rt._cv:
            rt._restart(rt._gen, BrokenProcessPool("a worker was lost"))
        world.pools[-1].cpu = 7200.0
        assert rt.job_cpu_s() == pytest.approx(7201.0) and rt.status()["job_cpu_hours"] == 2.0
    finally:
        rt.shutdown()


def test_a_pool_replaced_after_winerror_6_has_its_workers_ended(tmp_path):
    """Review finding 4: WinError 6 on one future (a call-queue feeder error) does not break a CPython pool, so the
    replaced pool's other workers would run their jobs to the end outside the throttle while the state said 0
    running. They are thawed and then ended; their jobs run again on the new pool within the limit, with their own
    results, and without a try counted against them (retries=0 here: only the job that hit WinError 6 fails)."""
    world, idle, logs = World([101, 102, 103], [201, 202, 203]), Idle(1e4), []
    rt = fake_runtime(tmp_path, world, idle, logs, retries=0)
    old = world.pools[-1]
    try:
        futs = [rt.submit(pow, 2, i) for i in range(4)]
        wait_for(lambda: old.submitted == 3)
        idle.v = 0.0
        rt._tick()
        assert world.suspended == {102, 103}
        old.poison = winerror6()
        old.finish(101)  # the 4th job is dispatched, and the feeder fails on it
        wait_for(lambda: len(world.pools) == 2)
        new = world.pools[-1]
        wait_for(lambda: all(("terminate", p) in world.events for p in (101, 102, 103)))
        ev = world.events
        assert world.suspended == set() and not any(pr.alive for pr in old._processes.values())
        assert ev.index(("resume", 102)) < ev.index(("terminate", 102))
        assert ev.index(("resume", 103)) < ev.index(("terminate", 103))
        wait_for(lambda: new.submitted == 1)  # the two interrupted jobs run again, one at a time (limit 1)
        time.sleep(0.05)
        assert new.submitted == 1 and key(rt._tick()) == ("active", 1, 1, 0, 0)
        assert any("the process pool broke (OSError(" in m for m in logs)
        idle.v = 1e4
        rt._tick()
        finish_all(new, futs[:3])
        assert [f.result() for f in futs[:3]] == [1, 2, 4] and new.submitted == 2
        with pytest.raises(OSError):
            futs[3].result(timeout=5)
    finally:
        rt.shutdown()


def test_a_pool_replaced_during_a_poll_gets_the_polls_limit(tmp_path):
    """A pool replaced while a poll is under way: the poll's limit still holds (it is the mode's, not the pool's),
    and the new pool is polled at once. Before, the old limit (here away: 3) held until the next poll."""
    world, logs = World([101, 102, 103], [201, 202, 203]), []

    class RacingIdle(Idle):
        rt, armed = None, False

        def __call__(self):
            if self.armed:  # the poll has started: the pool breaks now
                self.armed = False
                with self.rt._cv:
                    self.rt._restart(self.rt._gen, BrokenProcessPool("a worker was lost"))
            return super().__call__()

    idle = RacingIdle(1e4)
    rt = fake_runtime(tmp_path, world, idle, logs)
    idle.rt = rt
    try:
        assert rt._limit_now == 3
        idle.v, idle.armed = 0.0, True
        st = rt._tick()
        assert rt._gen == 1 and rt._limit_now == 1 and (st["mode"], st["limit"]) == ("active", 1)
        new = world.pools[-1]
        futs = [rt.submit(pow, 2, i) for i in range(3)]
        wait_for(lambda: new.submitted == 1)
        time.sleep(0.05)
        assert new.submitted == 1
        idle.v = 1e4
        rt._tick()
        finish_all(new, futs)
        assert [f.result() for f in futs] == [1, 2, 4]
    finally:
        rt.shutdown()


def test_shutdown_thaws_every_worker_before_the_pool_is_shut_down(tmp_path):
    world, idle, logs = World([111, 112, 113]), Idle(1e4), []
    rt = fake_runtime(tmp_path, world, idle, logs)
    pool = world.pools[-1]
    for i in range(3):
        rt.submit(pow, 7, i)
    wait_for(lambda: pool.submitted == 3)
    idle.v = 0.0
    rt._tick()
    assert world.suspended == {112, 113}
    rt.shutdown()
    ev = world.events
    assert world.suspended == set()
    assert max(ev.index(("resume", 112)), ev.index(("resume", 113))) < ev.index(("shutdown", id(pool)))
    rt._tick()
    assert world.suspended == set()  # never frozen again
    rec = json.loads((tmp_path / "COURTESY.json").read_text())
    assert rec["mode"] == "stopped" and rec["frozen"] == 0


def test_exit_without_shutdown_thaws_and_ends_the_workers_so_it_cannot_hang(tmp_path):
    """Review finding 2: at exit concurrent.futures joins its pools' manager threads, which wait for every job in a
    worker, and a frozen job never finishes, so an atexit hook was never reached. The runtime's exit hook is a
    threading exit hook registered after concurrent.futures' own, so it runs first: it thaws every worker and, with
    jobs in flight, ends the workers (their futures fail at once) and starts no new pool. After shutdown() it does
    nothing."""
    import concurrent.futures.process as cfp

    world, idle, logs = World([101, 102, 103]), Idle(1e4), []
    n = len(threading._threading_atexits)
    rt = fake_runtime(tmp_path, world, idle, logs)
    hooks = threading._threading_atexits
    assert len(hooks) == n + 1
    assert [h.func for h in hooks].index(cfp._python_exit) < n  # the hooks run in reverse order
    hook = hooks[n]
    pool = world.pools[-1]
    try:
        futs = [rt.submit(pow, 5, i) for i in range(4)]
        wait_for(lambda: pool.submitted == 3)
        (tmp_path / "PAUSE").write_text("")
        rt._tick()
        assert world.suspended == {101, 102, 103}
        hook()  # what the interpreter runs at exit
        ev = world.events
        assert world.suspended == set()
        assert all(ev.index(("resume", p)) < ev.index(("terminate", p)) for p in (101, 102, 103))
        for f in futs[:3]:
            with pytest.raises(BrokenProcessPool):
                f.result(timeout=5)
        assert len(world.pools) == 1 and any("exit without shutdown: 3 jobs in flight" in m for m in logs)
        rt._tick()
        assert world.suspended == set()
    finally:
        rt.shutdown()
    n_ev = len(world.events)
    hook()
    assert len(world.events) == n_ev


def test_without_the_job_object_no_worker_is_frozen(tmp_path, monkeypatch):
    """Review finding 5: a frozen worker runs no code, not even its parent watch, so if the main process were killed
    without the kill-on-close job object it would stay frozen forever. Without the job object nothing is frozen: the
    limit holds back new jobs only, running jobs finish, and the log, the state file and the status line say so."""
    from generators.status import courtesy_line

    calls = []
    monkeypatch.setattr(S, "kill_on_close_job", lambda: None)
    monkeypatch.setattr(S._FREEZER, "suspend", lambda pid: calls.append(pid) or True)  # never a real process
    world, idle, logs = World([101, 102, 103]), Idle(1e4), []
    cls = type("FR", (FakeRuntime,), {"world": world})
    rt = cls(workers=3, work=str(tmp_path), log=logs.append, idle_fn=idle, poll_s=3600.0)
    pool = world.pools[-1]
    try:
        assert not rt.courtesy.freeze and any("no worker is frozen" in m for m in logs)
        futs = [rt.submit(pow, 2, i) for i in range(5)]
        wait_for(lambda: pool.submitted == 3)
        idle.v = 0.0
        st = rt._tick()
        assert calls == [] and world.suspended == set() and key(st) == ("active", 1, 3, 0, 0)
        assert "new jobs for 1 worker (freezing is off" in logs[-1]
        assert json.loads((tmp_path / "COURTESY.json").read_text())["freezing"] is False
        assert "freezing is off" in courtesy_line(str(tmp_path))
        pool.finish(101)
        pool.finish(102)
        time.sleep(0.05)
        assert pool.submitted == 3  # 1 still runs: no new job
        pool.finish(103)
        wait_for(lambda: pool.submitted == 4)
        time.sleep(0.05)
        assert pool.submitted == 4
        (tmp_path / "PAUSE").write_text("")
        st = rt._tick()
        assert calls == [] and st["mode"] == "paused" and "no new job until it is removed" in logs[-1]
        pool.finish(101)  # the running job finishes; nothing new starts
        time.sleep(0.05)
        assert pool.submitted == 4
        os.remove(tmp_path / "PAUSE")
        rt._tick()
        finish_all(pool, futs)
        assert [f.result() for f in futs] == [1, 2, 4, 8, 16] and calls == []
    finally:
        rt.shutdown()


def test_six_workers_at_most_idle_priority_and_the_defaults(tmp_path):
    assert (S.DEFAULT_WORKERS, S.MAX_WORKERS, S.DEFAULT_ACTIVE_WORKERS, S.DEFAULT_AWAY_AFTER) == (6, 6, 1, 600.0)
    logs = []
    rt = fake_runtime(tmp_path, World([1]), Idle(0.0), logs, workers=10)
    assert rt.workers == 6 and rt.courtesy.workers == 6 and any("capped at 6" in m for m in logs)
    if os.name == "nt":
        assert S.priority_class() == S.IDLE_PRIORITY == 0x40
    rt.shutdown()
    rt = fake_runtime(tmp_path, World([1]), Idle(0.0), logs, workers=8, allow_more=True)
    assert rt.workers == 8
    rt.shutdown()
    from generators.__main__ import _pool_args

    p = argparse.ArgumentParser()
    _pool_args(p)
    a = p.parse_args([])
    assert (a.workers, a.allow_more, a.active_workers, a.away_after) == (None, False, None, None)
    a = p.parse_args(["--workers", "8", "--allow-more", "--active-workers", "2", "--away-after", "300"])
    assert (a.workers, a.allow_more, a.active_workers, a.away_after) == (8, True, 2, 300.0)


def test_the_state_file_the_status_line_and_the_heartbeat(tmp_path):
    from generators.status import courtesy_line

    world, idle, logs = World([101, 102, 103]), Idle(0.0), []
    rt = fake_runtime(tmp_path, world, idle, logs)
    try:
        rec = json.loads((tmp_path / "COURTESY.json").read_text())
        assert {"mode", "idle_s", "limit", "running", "frozen", "time"} <= set(rec)
        assert (rec["mode"], rec["limit"], rec["workers"]) == ("active", 1, 3)
        line = courtesy_line(str(tmp_path))
        assert "active" in line and "limit 1 of 3 workers" in line and "not running" not in line
        assert "not running" in courtesy_line(str(tmp_path), now=rec["t"] + 600)
        u = S.Unit("u", lambda rt, prio, log: time.sleep(1.3), (0,))
        S.run_units(rt, [u], log=logs.append, heartbeat_s=0.5)
        assert any("heartbeat" in m and "courtesy active (limit 1, 0 frozen)" in m and "job CPU-hours" in m
                   for m in logs)
    finally:
        rt.shutdown()
    line = courtesy_line(str(tmp_path), now=time.time() + 3600)
    assert "stopped" in line and "not running" not in line


# ------------------------------------------------------------------------------------------ real processes


def _busy(stop, max_s):
    """A CPU-busy dummy job: spins until the file ``stop`` exists (``max_s`` seconds at most); returns its PID."""
    end = time.monotonic() + max_s
    n = 0
    while time.monotonic() < end and not os.path.exists(stop):
        for _ in range(200_000):
            n += 1
    return os.getpid()


def _win():
    import ctypes
    from ctypes import wintypes

    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    k32.OpenProcess.restype = wintypes.HANDLE
    k32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    k32.CloseHandle.argtypes = [wintypes.HANDLE]
    k32.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
    k32.WaitForSingleObject.restype = wintypes.DWORD
    FT = wintypes.FILETIME
    k32.GetProcessTimes.argtypes = [wintypes.HANDLE] + [ctypes.POINTER(FT)] * 4
    return ctypes, k32, FT


def _cpu_s(pid):
    """A process's CPU seconds (kernel + user)."""
    ctypes, k32, FT = _win()
    h = k32.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
    assert h, f"no process {pid}"
    try:
        t = [FT() for _ in range(4)]
        assert k32.GetProcessTimes(h, *(ctypes.byref(x) for x in t))
        return sum((x.dwHighDateTime << 32 | x.dwLowDateTime) / 1e7 for x in t[2:])
    finally:
        k32.CloseHandle(h)


def _alive(pid):
    ctypes, k32, FT = _win()
    h = k32.OpenProcess(0x1000 | 0x00100000, False, pid)
    if not h:
        return False
    try:
        return k32.WaitForSingleObject(h, 0) == 0x102  # WAIT_TIMEOUT: still running
    finally:
        k32.CloseHandle(h)


def _deltas(pids, window):
    a = {p: _cpu_s(p) for p in pids}
    time.sleep(window)
    return {p: _cpu_s(p) - a[p] for p in pids}


@pytest.mark.skipif(os.name != "nt", reason="suspends real Windows processes")
def test_real_workers_freeze_and_thaw_by_their_cpu_time(tmp_path):
    """3 workers on a CPU-busy dummy job (the owner's input time forced through the injected idle function):
    away, all three burn CPU; the owner comes back and two of them (the highest PIDs) stop accumulating CPU within
    5 s while one goes on; away again, all three go on; the jobs return, the job CPU time counted in the workers
    leaves out the frozen time, and shutdown leaves no process."""
    idle, logs = Idle(1e4), []
    stop = str(tmp_path / "STOP")
    rt = S.Runtime(workers=3, active_workers=1, away_after=600, work=str(tmp_path), log=logs.append, idle_fn=idle)
    pids = []
    try:
        futs = [rt.submit(_busy, stop, 40.0) for _ in range(3)]
        t = time.monotonic() + 20
        while True:
            with rt._cv:
                ex, slots = rt._ex, rt._slots
            pids, flags = rt._pool_pids(ex), rt._flags(slots)
            if len(pids) == 3 and all(flags.get(p) for p in pids):
                break
            assert time.monotonic() < t, (pids, flags, logs)
            time.sleep(0.2)
        d = _deltas(pids, 0.5)
        assert all(v > 0.1 for v in d.values()), d
        idle.v = 0.0
        t0 = time.monotonic()
        while True:
            d = _deltas(pids, 0.5)
            stopped = sorted(p for p in pids if d[p] < 0.01)
            if stopped == pids[1:] and d[pids[0]] > 0.1:
                break
            assert time.monotonic() - t0 < 5.0, (d, logs)
        assert rt.status()["courtesy"] == "active" and rt.status()["frozen"] == 2
        idle.v = 1e4
        t0 = time.monotonic()
        while True:
            d = _deltas(pids, 0.5)
            if all(v > 0.1 for v in d.values()):
                break
            assert time.monotonic() - t0 < 5.0, (d, logs)
        open(stop, "w").close()
        assert sorted(f.result(timeout=20) for f in futs) == pids
        # the workers' whole CPU time (start-up included) bounds the job CPU time from above; the time from
        # dispatch to result, counted before, exceeded it by the seconds two of the jobs were frozen
        total, job = sum(_cpu_s(p) for p in pids), rt.job_cpu_s()
        assert 0.6 * total <= job <= total + 0.05, (job, total)
    finally:
        open(stop, "w").close()
        rt.shutdown()
    t = time.monotonic() + 5
    while any(_alive(p) for p in pids):
        assert time.monotonic() < t, [p for p in pids if _alive(p)]
        time.sleep(0.1)
    assert any(m.endswith("owner active: 1 worker running, 2 frozen") for m in logs), logs
    assert sum(" away " in m and m.endswith(": 3 workers") for m in logs) >= 2, logs
    assert S._FREEZER.frozen() == []


_EXIT_CHILD = '''
import os, sys, time
sys.path.insert(0, {repo!r})
import generators.scheduler as S


def main(work):
    rt = S.Runtime(workers=3, active_workers=1, away_after=600, work=work, log=lambda m: print(m, flush=True),
                   idle_fn=lambda: 1e4, poll_s=0.2)
    futs = [rt.submit(time.sleep, 60) for _ in range(3)]
    t = time.monotonic() + 30
    while True:
        fl = rt._flags(rt._slots)
        if len(fl) == 3 and all(fl.values()):
            break
        assert time.monotonic() < t, fl
        time.sleep(0.05)
    open(os.path.join(work, "PAUSE"), "w").close()
    while len(S._FREEZER.frozen()) < 3:
        assert time.monotonic() < t, S._FREEZER.frozen()
        time.sleep(0.05)
    print("WORKERS", *sorted(fl), flush=True)
    print("MAIN RETURNS", time.monotonic(), flush=True)  # without rt.shutdown(), every worker frozen in a job


if __name__ == "__main__":
    main(sys.argv[1])
'''


@pytest.mark.skipif(os.name != "nt", reason="suspends real Windows processes")
def test_real_exit_without_shutdown_under_pause_is_prompt(tmp_path):
    """Review finding 2 on real processes: a child with 3 workers frozen in 60 s sleeps (PAUSE) returns from main
    without shutdown(). It used to hang in concurrent.futures' exit join with every worker frozen; now it exits at
    once, and no worker is left."""
    child = tmp_path / "child.py"
    child.write_text(_EXIT_CHILD.format(repo=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
    work = tmp_path / "work"
    work.mkdir()
    t0 = time.monotonic()
    p = subprocess.run([sys.executable, str(child), str(work)], capture_output=True, text=True, timeout=45,
                       creationflags=S.IDLE_PRIORITY)  # a timeout kills the child; its job object, the workers
    t_end = time.monotonic()
    out = p.stdout + p.stderr
    assert p.returncode == 0 and "MAIN RETURNS" in out, out
    lines = out.splitlines()
    pids = [int(x) for x in next(ln for ln in lines if ln.startswith("WORKERS")).split()[1:]]
    exit_s = t_end - float(next(ln for ln in lines if ln.startswith("MAIN RETURNS")).split()[2])
    assert "exit without shutdown: 3 jobs in flight dropped" in out, out
    t = time.monotonic() + 5
    while any(_alive(q) for q in pids):
        assert time.monotonic() < t, [q for q in pids if _alive(q)]
        time.sleep(0.1)
    assert exit_s < 10 and t_end - t0 < 40, (exit_s, t_end - t0, out)
