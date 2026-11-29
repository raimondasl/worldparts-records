"""H3b stage 1: the run loop (research/h3b_stage1.py's waves, open point 4). Build, regrade, run, one thing at a time.

    PY=D:/worldparts-data/mutation/venv-branch/Scripts/python.exe
    PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=<checkout> $PY -B -P <checkout>/research/h3b_stage1_loop.py \\
        --config STAGE1.json --out D:/worldparts-data/h3b-stage1/<campaign> \\
        [--workers 3] [--active-workers 1] [--work <checkout>/work] [--other-work <another runner's work folder>] \
        [--stop-at-cutoff] [--retry-failed] [--dry-run]

Standard library only, and the builder (h3b_stage1.py, beside this file, run in this process). The jobs builder runs
in waves: a job is built only once its inputs exist. This loop repeats the waves until stage 1 has nothing left to
run or the cut-off passes. Each wave, in this order, and never two of these at once:

1. **PAUSE, and the other runners.** If ``<work>/PAUSE`` exists, the loop stops (exit 4) before it starts anything.
   While a runner runs, PAUSE is the runner's own control: it freezes its jobs, and the loop waits for the runner.
   For each ``--other-work`` folder (another runner's, such as H3a's spill runner), the loop starts nothing while a
   runner holds that folder's pool lock (``POOL.lock``, probed without waiting; ``POOL.json`` is never read) and its
   PAUSE does not exist (exit 3): two runners never run at once on this PC.
2. **The cut-off.** At or after the cut-off the loop stops (exit 6); see below.
3. **Build.** h3b_stage1's ``jobs`` into ``<out>/builds/b<NNN>/`` (stage1-jobs.json and stage1-jobs.meta.json).
4. **Regrade.** When the build lists items whose AV-min jobs have finished and await the regrade at T_fit 1.25
   (PREREG-H3B 6.4: every reported AV-min decision; each step's ``awaiting_regrade`` and ``regrade_cmd``: E2's in
   S1.3, E4's in S1.4, E3 W's in S1.5), the loop runs each of those commands, one after another in step order
   (research/avmin_regrade.py ``--t-fit 1.25 --no-gate-lookup`` on the block's AV-min runs), with their output in
   ``<out>/builds/b<NNN>/regrade-output.txt``, counts (step 6), and builds again. It refuses (exit 2) a regrade whose
   file config ``regrade`` does not name under its block (the builder would never read it), and stops (exit 5) when a
   regrade exits with another code than 0 or the same items still wait after the regrades.
5. **Run.** The jobs of stage1-jobs.json, less those the runner has already run and failed (a DONE.json with ``ok``
   false; ``--retry-failed`` runs them again, in the first wave only, once a person has read why they failed), go to
   ``<out>/builds/b<NNN>/run-jobs.json``. None left: the loop stops, exit 0 when none failed (stage 1's jobs are done,
   or the rest waits on an input the build names, such as the E3 manifest after the unsealing) and exit 5 when failed
   jobs remain. Otherwise research/courtesy_run.py runs them into ``<out>/runner`` (one folder for every wave, so its
   DONE.json files are the counter's ``--runner-out``), with ``--workers``, ``--active-workers`` and ``--work``, at idle
   priority, and the loop waits for it. Runner exit 3 (another runner holds the work folder or the output folder):
   exit 3. Runner exit 2: exit 2. Otherwise the next wave.
6. **Count.** After each runner and each regrade, h3b_stage1's counter (``--runner-out <out>/runner``) into
   ``<out>/count-latest.json`` and ``.md``. A wave after which the list to run and the finished jobs are what they
   were stops the loop (exit 5).

**The cut-off and the slip rule** (OD27, approved 2026-10-19). Before Mon Nov 2 11:00Z the cut-off is that time. From
then on the loop reads the counter as at the cut-off (``count --at``, finished-job counts only, never results): if the
slip rule moves the cut-off, the loop runs on to Mon Nov 9 11:00Z; otherwise it stops. ``--stop-at-cutoff`` stops at
Nov 2 whatever the counter says, so that the owner's session reads the counter and starts the loop again. A runner that
runs at the cut-off is stopped (Ctrl-Break: the runner resumes its frozen jobs and ends the running ones; their records
have no end line, and the wrappers set such a job aside when it runs again). A job that ends after the cut-off would
not count for stage 1 anyway (11.2).

**One loop, one runner.** The loop runs the runner and the regrades as child processes, one at a time, and waits for
each. It holds ``<out>/LOOP.lock`` (a file lock the system drops when the process ends), so a second loop on the same
folder exits 3; the runner's own locks keep a second runner off its work and output folders, and ``--other-work``
keeps the loop from starting beside another runner that is not paused. Once a wave has started, pausing one runner for
another is the owner's session's (their PAUSE files).

**Refusals (exit 2):** the builder's (its config and k lists, h3b_stage1.py); ``--out`` under
D:/worldparts-data/census (H3a's area) or a file; ``--workers`` or ``--active-workers`` outside 1-6; a regrade whose
file config ``regrade`` does not name; the runner's exit 2.

**Exit codes.** 0, stage 1 has nothing left to run now (``--dry-run``: the plan printed). 2, a refusal. 3, another
loop or runner holds the folder, or another runner (``--other-work``) runs unpaused. 4, PAUSE. 5, it needs a
person: failed jobs, a regrade that does not reach its items, or a wave without progress. 6, the cut-off has passed. 1,
a crash.

**Log.** ``<out>/stage1_loop.jsonl``, one line per event (start, build, regrade, runner start and end, count, slip,
stop and its reason), each with its UTC time; a short line of each on standard output.

**Tests** (tests/test_h3b_stage1_loop.py): ``main(argv, _test=..., _procs=..., _now=...)``, the builder's test switch
(dev-e2 k, a data root outside D:/worldparts-data), stub processes in place of the runner and the regrade (the stub
runner writes the wrappers' records as tests/test_h3b_stage1.py does, and the scope tool runs with its stubs), and a
clock. Nothing is drawn or run.
"""

from __future__ import annotations

import argparse
import contextlib
import datetime as dt
import importlib.util
import json
import os
import signal
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)


def _load_stage1():
    spec = importlib.util.spec_from_file_location("h3b_stage1", os.path.join(HERE, "h3b_stage1.py"))
    mod = importlib.util.module_from_spec(spec)
    sys.modules["h3b_stage1"] = mod
    spec.loader.exec_module(mod)
    return mod


H = _load_stage1()  # the builder and the counter
RK = H.RK

EXIT_OK, EXIT_REFUSED, EXIT_BUSY, EXIT_PAUSED, EXIT_STUCK, EXIT_CUTOFF = 0, 2, 3, 4, 5, 6
RUNNER_BUSY, RUNNER_REFUSED = 3, 2  # courtesy_run.py's exit codes: PoolBusy, a jobs file it refuses
LOCK_NAME = "LOOP.lock"
LOG_NAME = "stage1_loop.jsonl"
CENSUS_AREA = "D:/worldparts-data/census"  # never written by this loop
POLL_S = 30.0  # seconds between looks at a running runner
STOP_GRACE_S = 120.0  # after Ctrl-Break, the runner's time to resume and end its jobs
MAX_WAVES = 500
BLAS = ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS")
IDLE = getattr(subprocess, "IDLE_PRIORITY_CLASS", 0)
NEW_GROUP = getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)


class Stop(Exception):
    """The loop's end: an exit code and why."""

    def __init__(self, code, why):
        super().__init__(why)
        self.code, self.why = code, why


# --------------------------------------------------------------------------------------------- the processes


def full_env(extra) -> dict:
    env = dict(os.environ)
    env.update({v: "1" for v in BLAS})
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env.update(extra or {})
    return env


def stop_gently(proc):
    """Ctrl-Break to the runner's process group (it resumes its frozen jobs and ends the running ones); where that
    cannot be sent, TerminateProcess (the runner's kill-on-close job object then ends its jobs)."""
    try:
        if os.name == "nt":
            os.kill(proc.pid, signal.CTRL_BREAK_EVENT)
        else:
            proc.send_signal(signal.SIGINT)
    except OSError:
        proc.terminate()


def wait(proc, should_stop, poll_s=POLL_S, grace_s=STOP_GRACE_S, sleep=time.sleep, clock=time.monotonic,
         stop=stop_gently) -> tuple:
    """(exit code, whether the loop stopped it): wait for ``proc``, looking at ``should_stop`` every ``poll_s``
    seconds; when it says so, ``stop`` the process, and kill it if it has not ended ``grace_s`` seconds later."""
    stopped, t_kill = False, None
    while True:
        code = proc.poll()
        if code is not None:
            return code, stopped
        if not stopped and should_stop():
            stopped, t_kill = True, clock() + grace_s
            stop(proc)
        elif stopped and clock() >= t_kill:
            proc.kill()
            return proc.wait(), stopped
        sleep(1.0 if stopped else poll_s)


class Procs:
    """The two kinds of child process the loop starts, one at a time: the courtesy runner and the regrade (tests
    replace this object)."""

    def regrade(self, argv, env, out_txt) -> int:
        with open(out_txt, "a", encoding="utf-8") as fh:
            return subprocess.run(argv, env=full_env(env), cwd=os.path.dirname(out_txt), stdout=fh,
                                  stderr=subprocess.STDOUT, creationflags=IDLE).returncode

    def runner(self, argv, env, should_stop, cwd=None) -> tuple:
        proc = subprocess.Popen(argv, env=full_env(env), cwd=cwd, creationflags=IDLE | NEW_GROUP)
        try:
            return wait(proc, should_stop)
        except BaseException:  # the loop itself is stopped (Ctrl-C): the runner ends its jobs first
            if proc.poll() is None:
                stop_gently(proc)
                try:
                    proc.wait(timeout=STOP_GRACE_S)
                except subprocess.TimeoutExpired:
                    proc.kill()
            raise


# ---------------------------------------------------------------------------------------------------- the loop


def utc_now():
    return dt.datetime.now(dt.UTC)


def read_done(out, name):
    """A job's DONE.json in the runner's output folder (courtesy_run.read_done), or None."""
    try:
        with open(os.path.join(out, name, "DONE.json"), encoding="utf-8") as fh:
            rec = json.load(fh)
        return rec if isinstance(rec, dict) else None
    except (OSError, ValueError):
        return None


def acquire_lock(path):
    """An exclusive lock on ``path`` (a byte-range lock the system drops with the process); Stop(3) when held."""
    fd = os.open(path, os.O_RDWR | os.O_CREAT, 0o644)
    try:
        if os.name == "nt":
            import msvcrt

            os.lseek(fd, 0, os.SEEK_SET)
            msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
        else:
            import fcntl

            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        os.close(fd)
        raise Stop(EXIT_BUSY, f"another loop holds {RK.norm(path)}") from None
    return fd


def lock_held(path) -> bool:
    """Whether another process holds the lock on ``path`` (probed without waiting, released at once; a missing file
    is not held)."""
    if not os.path.isfile(path):
        return False
    try:
        fd = acquire_lock(path)
    except Stop:
        return True
    release_lock(fd)
    return False


def release_lock(fd):
    with contextlib.suppress(OSError):
        if os.name == "nt":
            import msvcrt

            os.lseek(fd, 0, os.SEEK_SET)
            msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)
    with contextlib.suppress(OSError):
        os.close(fd)


class Loop:
    def __init__(self, a, test, procs, now):
        self.a, self.test, self.procs, self.now = a, test, procs, now
        self.st = RK.settings(test)
        self.cfg = H.load_config(a.config)
        self.out = os.path.abspath(a.out)
        self.runner_out = os.path.join(self.out, "runner")
        self.work = a.work or f"{self.cfg['checkout']}/work"
        self.slip = None
        self.n_build = 0

    # ------------------------------------------------------------------------------------------------- record
    def log(self, event, **fields):
        rec = dict(event=event, time_utc=H.iso(self.now()), **fields)
        with open(os.path.join(self.out, LOG_NAME), "a", encoding="utf-8", newline="\n") as fh:
            fh.write(json.dumps(rec, default=str) + "\n")
        short = ", ".join(f"{k} {v}" for k, v in fields.items() if isinstance(v, (str, int, float)) and k != "why")
        print(f"{rec['time_utc']} {event}" + (f": {short}" if short else "") + (
            f" ({fields['why']})" if fields.get("why") else ""), flush=True)

    # -------------------------------------------------------------------------------------------- the rules
    def paused(self) -> bool:
        return os.path.exists(os.path.join(self.work, "PAUSE"))

    def check_pause(self):
        if self.paused():
            raise Stop(EXIT_PAUSED, f"{self.work}/PAUSE exists: nothing is started")
        for w in self.a.other_work:
            if lock_held(os.path.join(w, "POOL.lock")) and not os.path.exists(os.path.join(w, "PAUSE")):
                raise Stop(EXIT_BUSY, f"a runner holds {w}/POOL.lock and {w}/PAUSE does not exist: two runners never "
                                      "run at once")

    def cutoff(self):
        """The cut-off now: Nov 2 11:00Z; from then on, Nov 9 11:00Z if the counter read at Nov 2 11:00Z says the slip
        rule moves it (and the loop was not told to stop at Nov 2)."""
        first = H.utc(H.CUTOFF)
        if self.a.stop_at_cutoff or self.now() < first:
            return first
        if self.slip is None:
            c = self.count(at=H.CUTOFF, name="count-at-cutoff")
            self.slip = bool(c["slip"]["moves"])
            self.log("slip", moves=self.slip, verdict=c["slip"]["verdict"], e4_finished=c["slip"]["e4_finished"],
                     e2_doses_complete=c["slip"]["e2_doses_complete"])
        return H.utc(H.CUTOFF_SLIP) if self.slip else first

    def past_cutoff(self) -> bool:
        return self.now() >= self.cutoff()

    def check_cutoff(self):
        if self.past_cutoff():
            raise Stop(EXIT_CUTOFF, f"the cut-off {H.iso(self.cutoff())} has passed: stage 1 starts nothing more")

    # ------------------------------------------------------------------------------------------- the steps
    def build(self) -> dict:
        self.n_build += 1
        d = os.path.join(self.out, "builds", f"b{self.n_build:03d}")
        code = H.main(["jobs", "--config", self.a.config, "--out", d], _test=self.test)
        if code != RK.EXIT_OK:
            raise Stop(EXIT_REFUSED, f"the builder refused (exit {code}); see its message above")
        with open(os.path.join(d, "stage1-jobs.json"), encoding="utf-8") as fh:
            lst = json.load(fh)
        with open(os.path.join(d, "stage1-jobs.meta.json"), encoding="utf-8") as fh:
            meta = json.load(fh)
        done = sorted(j["name"] for s in meta["steps"] for j in s["jobs"] if j["state"] == "done")
        waiting = [f"{s['step']}: {w}" for s in meta["steps"] for w in s["waiting"]]
        awaiting = sorted(f"{s['step']}: {x}" for s in meta["steps"] for x in s.get("awaiting_regrade") or [])
        cmds = []  # the regrades the build asks for, one a block, in step order
        for s in meta["steps"]:
            rc = s.get("regrade_cmd")
            if rc and rc["name"] not in [c["name"] for c in cmds]:
                cmds.append(rc)
        b = dict(dir=d, list=lst, meta=meta, done=done, waiting=waiting, awaiting=awaiting, regrade=cmds)
        self.log("build", build=f"b{self.n_build:03d}", to_run=len(lst), finished=len(done), awaiting_regrade=len(
            awaiting), regrades=[c.get("block") for c in cmds], waiting=waiting)
        return b

    def runnable(self, lst, retry) -> tuple:
        """(the jobs to give the runner, the failed ones it would skip, the ones it calls finished although their
        record does not say so)."""
        run, failed, odd = [], [], []
        for j in lst:
            rec = read_done(self.runner_out, j["name"])
            if rec is None or (retry and not rec.get("ok")):
                run.append(j)
            elif not rec.get("ok"):
                failed.append(j["name"])
            else:
                odd.append(j["name"])
        return run, failed, odd

    def regrade(self, b, last):
        """Each regrade the build asks for (a block's: E2, E4, E3W), one after another; the items that awaited them."""
        for rc in b["regrade"]:
            if not rc.get("configured"):
                raise Stop(EXIT_REFUSED, f"config regrade does not name {rc.get('out')} under {rc.get('block')}, the "
                                         "file the regrade writes: the builder would never read it")
        if last is not None and last == b["awaiting"]:
            raise Stop(EXIT_STUCK, f"after the regrade {len(last)} items still await it ({last[:5]}...): read "
                                   + ", ".join(rc.get("out") for rc in b["regrade"]))
        for rc in b["regrade"]:
            self.check_pause()
            self.log("regrade", block=rc.get("block"), argv=rc["argv"], out=rc["out"], items=len(b["awaiting"]))
            code = self.procs.regrade(rc["argv"], rc["env"], os.path.join(b["dir"], "regrade-output.txt"))
            self.log("regrade end", block=rc.get("block"), exit=code)
            if code != 0:
                raise Stop(EXIT_STUCK, f"the regrade exited {code} ({rc.get('block')}): see "
                                       f"{RK.norm(b['dir'])}/regrade-output.txt")
        return b["awaiting"]

    def run_runner(self, b, jobs, retry) -> int:
        path = os.path.join(b["dir"], "run-jobs.json")
        H.write_json(path, jobs)
        argv = [self.cfg["python"], "-B", "-P", f"{self.cfg['checkout']}/research/courtesy_run.py", path,
                self.runner_out, "--workers", str(self.a.workers), "--active-workers", str(self.a.active_workers),
                "--work", self.work] + (["--retry-failed"] if retry else [])
        self.check_pause()
        self.log("runner", argv=argv, jobs=len(jobs), first=jobs[0]["name"])
        code, stopped = self.procs.runner(argv, {"PYTHONPATH": self.cfg["checkout"]}, self.past_cutoff, cwd=self.out)
        self.log("runner end", exit=code, stopped_at_cutoff=stopped)
        if stopped:
            raise Stop(EXIT_CUTOFF, f"the cut-off {H.iso(self.cutoff())} passed while the runner ran: it was stopped")
        if code == RUNNER_BUSY:
            raise Stop(EXIT_BUSY, "the runner found another runner on its work or output folder (its exit 3)")
        if code == RUNNER_REFUSED:
            raise Stop(EXIT_REFUSED, f"the runner refused {RK.norm(path)} (its exit 2)")
        return code

    def count(self, at=None, name="count-latest") -> dict:
        ctx = H.Ctx(H.load_config(self.a.config), self.st, at=None if at is None else H.utc(at))
        c = H.count(ctx, [self.runner_out])
        H.write_json(os.path.join(self.out, f"{name}.json"), c)
        with open(os.path.join(self.out, f"{name}.md"), "w", encoding="utf-8", newline="\n") as fh:
            fh.write(H.count_md(c))
        return c

    def count_and_log(self):
        c = self.count()
        self.log("count", e4_finished=c["slip"]["e4_finished"], e2_doses_complete=c["slip"]["e2_doses_complete"])

    # --------------------------------------------------------------------------------------------- the waves
    def run(self):
        retry, last_regrade, before = self.a.retry_failed, None, None
        for _ in range(self.a.max_waves):
            self.check_pause()
            self.check_cutoff()
            b = self.build()
            if self.a.dry_run:
                what = ("the regrade: " + "; ".join(" ".join(rc["argv"]) for rc in b["regrade"]) if b["regrade"] else
                        f"the runner on {len(self.runnable(b['list'], retry)[0])} jobs")
                raise Stop(EXIT_OK, f"dry run: the next step would be {what}")
            if b["regrade"]:
                last_regrade = self.regrade(b, last_regrade)
                self.count_and_log()  # the decisions the counter reads have changed
                continue
            last_regrade = None
            jobs, failed, odd = self.runnable(b["list"], retry)
            if odd:
                raise Stop(EXIT_STUCK, f"the runner calls {len(odd)} jobs finished whose records do not: {odd[:5]}")
            if not jobs:
                if failed:
                    raise Stop(EXIT_STUCK, f"{len(failed)} jobs failed ({failed[:5]}...): read their stderr.txt under "
                                           f"{RK.norm(self.runner_out)}, then start the loop with --retry-failed")
                raise Stop(EXIT_OK, "nothing to run now" + ("; waiting: " + "; ".join(b["waiting"]) if b["waiting"]
                                                            else ": stage 1's jobs are done"))
            now = ([j["name"] for j in jobs], b["done"])
            if now == before:
                raise Stop(EXIT_STUCK, "a wave without progress: the same jobs to run and the same finished jobs")
            self.run_runner(b, jobs, retry)
            retry = False
            self.count_and_log()
            before = now
        raise Stop(EXIT_STUCK, f"{self.a.max_waves} waves without an end")


def parse(argv):
    ap = argparse.ArgumentParser(prog="h3b_stage1_loop.py", description=__doc__, allow_abbrev=False,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--workers", type=int, default=3, help="jobs at once while the owner is away (OD30: 3; 6 while "
                                                           "persistgym pauses)")
    ap.add_argument("--active-workers", type=int, default=1)
    ap.add_argument("--work", default=None, help="the PAUSE and WORKERS folder (default <checkout>/work, the "
                                                 "runner's own default)")
    ap.add_argument("--other-work", action="append", default=[],
                    help="another runner's work folder: start nothing while it runs unpaused (repeatable)")
    ap.add_argument("--stop-at-cutoff", action="store_true")
    ap.add_argument("--retry-failed", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--max-waves", type=int, default=MAX_WAVES)
    a = ap.parse_args(argv)
    if not (1 <= a.workers <= 6 and 1 <= a.active_workers <= 6):
        raise Stop(EXIT_REFUSED, "--workers and --active-workers: 1 to 6 (the PC's cores)")
    o = RK.norm(a.out)
    if o == RK.norm(CENSUS_AREA) or o.startswith(RK.norm(CENSUS_AREA) + "/"):
        raise Stop(EXIT_REFUSED, f"--out {a.out}: never under {CENSUS_AREA}")
    if os.path.exists(a.out) and not os.path.isdir(a.out):
        raise Stop(EXIT_REFUSED, f"--out {a.out} is a file")
    return a


def main(argv=None, _test=None, _procs=None, _now=None) -> int:
    """``_test`` (tests only; never on a command line): the builder's test switch; ``_procs`` stands in for the runner
    and the regrade, ``_now`` for the clock."""
    argv = sys.argv[1:] if argv is None else [str(x) for x in argv]
    fd = loop = None
    try:
        a = parse(argv)
        os.makedirs(a.out, exist_ok=True)
        fd = acquire_lock(os.path.join(a.out, LOCK_NAME))
        loop = Loop(a, _test, _procs or Procs(), _now or utc_now)
        loop.log("start", argv=argv, out=RK.norm(loop.out), work=RK.norm(loop.work), config=loop.cfg["_sha256"],
                 builder=RK.sha256_file(H.__file__), loop=RK.sha256_file(__file__),
                 git=RK.git_state(REPO, ["research"]))
        loop.run()
    except SystemExit as e:  # argparse
        return EXIT_REFUSED if e.code else EXIT_OK
    except RK.Refused as e:
        print(f"refused: {e}", file=sys.stderr, flush=True)
        if loop is not None:
            loop.log("stop", exit=EXIT_REFUSED, why=f"refused: {e}")
        return EXIT_REFUSED
    except Stop as e:
        if loop is not None:
            loop.log("stop", exit=e.code, why=e.why)
        else:
            print(f"stop ({e.code}): {e.why}", file=sys.stderr, flush=True)
        return e.code
    finally:
        if fd is not None:
            release_lock(fd)
    return EXIT_STUCK  # not reached: run() ends with a Stop


if __name__ == "__main__":
    sys.exit(main())
