"""Courtesy runner: a queue of command-line jobs, each a whole process tree, run under the courtesy rule of
``generators.scheduler``, so that the PC stays the owner's while they use it.

    PY=D:/worldparts-data/mutation/venv-branch/Scripts/python.exe
    PYTHONPATH=<this worktree> $PY -P research/courtesy_run.py JOBS.json OUT --workers 4 --active-workers 1
    ... --dry-run          # check the jobs file and show what would run; starts nothing

**Jobs file.** A JSON list of ``{"name": ..., "cmd": [argv], "cwd": folder, "env": {extra variables}}`` (cwd and
env optional; without cwd a job starts in the runner's folder, and without PYTHONPATH in env it inherits the
runner's). A name is a folder name (letters, digits, ".", "_" and "-"), unique ignoring case. Jobs start in file order.

**Output.** Each job writes into OUT/<name>/:
* stdout.txt and stderr.txt (appended; one header line per attempt) and attempts.jsonl (one line per start);
* DONE.json once it has finished: the exit code, the CPU seconds of its whole process tree, wall seconds and the
  seconds it spent frozen. A job with DONE.json is finished and is skipped when the runner starts again, so a
  stopped run resumes where it stopped. ``--retry-failed`` runs the failed ones (exit code not 0) again.
* A job that was running when the runner stopped has no DONE.json, so it runs again from its start.
OUT/COURTESY_RUN.json holds the latest state (mode, idle_s, limit, running, frozen, pending, done, failed, time),
rewritten every few seconds; OUT/courtesy_run.log is the log.

**Courtesy rule.** The limit comes from ``generators.scheduler.Courtesy.read`` (reused, not copied): ``idle_seconds``
for the owner's input, ``--active-workers`` jobs (default ``DEFAULT_ACTIVE_WORKERS``, 1) while the owner uses the PC
and ``--workers`` once there has been no input for ``--away-after`` seconds (default ``DEFAULT_AWAY_AFTER``, 600);
``<work>/WORKERS`` caps the limit and ``<work>/PAUSE`` makes it 0. ``--work`` defaults to the scheduler's work folder
of this checkout (``generators.scheduler.WORK``).
* When the limit drops below the number of running jobs, the jobs started last are frozen, each as a whole process
  tree (a venv's python.exe is a launcher that starts the interpreter, so a job that runs Python which runs Python
  is four processes and a console host). The job's root is suspended first, so it starts nothing new. Then every
  descendant is suspended: the descendants are found in a Windows Toolhelp32 snapshot (parent links, used only when
  the child was created after its parent, since an exited parent's PID may have passed to an unrelated process),
  together with every process in the job's own job object (which also holds descendants whose parent has exited).
  Each process is suspended with the scheduler's
  ``_Freezer`` (ntdll NtSuspendProcess, never twice; the handle is held while the process is frozen, so its PID
  cannot pass to another process). A frozen tree is looked at again at every poll, so a process started during the
  freeze is caught. The console host of a job's hidden console (conhost.exe) runs no job code and is left alone.
* When the limit rises, frozen jobs are thawed first, earliest started first. No new job starts while any job is
  frozen.
* Jobs start at idle priority (IDLE_PRIORITY_CLASS) with the BLAS thread variables at 1, in a hidden console of their
  own, so Ctrl-C in the runner's console reaches the runner only. Each starts suspended and is put into a job object
  of its own before it runs: the job object's accounting gives the CPU time of the whole tree, and when the job's
  root exits, any process it left behind is ended (and counted in DONE.json), so the limit stays true.
* The runner puts itself into a kill-on-close job object (``scheduler.kill_on_close_job``), so no job outlives it,
  however it ends (Ctrl-C, taskkill, a closed window). As in the scheduler, nothing is frozen without that job object,
  because a frozen job would outlive a killed runner. The limit then holds back new jobs only, and the log says so.
* On exit (the end, an error, Ctrl-C or Ctrl-Break, SIGTERM) every frozen process is resumed (also from an atexit
  hook), and jobs still running are ended. They have no DONE.json and run again at the next start.
* One runner per output folder and per work folder at a time (``scheduler.acquire_pool_lock`` on each), so two
  runners never run the same jobs, and the work folder's caps hold for the machine.
"""

from __future__ import annotations

import argparse
import atexit
import functools
import json
import os
import re
import signal
import subprocess
import sys
import time
import traceback

from generators.scheduler import (
    _THREAD_VARS,
    DEFAULT_ACTIVE_WORKERS,
    DEFAULT_AWAY_AFTER,
    DEFAULT_WORKERS,
    IDLE_PRIORITY,
    MAX_WORKERS,
    POLL_S,
    PROCESS_SUSPEND_RESUME,
    WORK,
    Courtesy,
    PoolBusy,
    _Freezer,
    _win_procs,
    acquire_pool_lock,
    idle_priority,
    idle_seconds,
    kill_on_close_job,
    release_pool_lock,
)

IS_WIN = os.name == "nt"
STATE_FILE = "COURTESY_RUN.json"
LOG_FILE = "courtesy_run.log"
DONE_FILE = "DONE.json"
ATTEMPTS_FILE = "attempts.jsonl"
RESERVED = {STATE_FILE.lower(), LOG_FILE.lower(), "pool.lock", "pool.json"}
NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,119}$")
JOB_KEYS = {"name", "cmd", "cwd", "env"}
CONSOLE_HOST = "conhost.exe"
TH32CS_SNAPPROCESS = 0x00000002
CREATE_SUSPENDED = 0x00000004
CREATE_NEW_PROCESS_GROUP = 0x00000200
CREATE_NO_WINDOW = 0x08000000
PROCESS_TERMINATE = 0x0001
PROCESS_SET_QUOTA = 0x0100
PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
JOB_ACCOUNTING = 1  # JobObjectBasicAccountingInformation
JOB_PID_LIST = 3  # JobObjectBasicProcessIdList
MAX_JOB_PIDS = 1024


def _now():
    return time.strftime("%Y-%m-%d %H:%M:%S")


def _write_json(path, obj, tries=40):
    """Write a JSON file whole or not at all (a reader never sees half of it). The rename is tried again for a
    while: on Windows it fails while another process (a reader, a virus scanner) has either file open."""
    tmp = f"{path}.{os.getpid()}.tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(obj, fh, indent=1, default=str)
    for i in range(tries):
        try:
            os.replace(tmp, path)
            return
        except PermissionError:
            if i == tries - 1:
                try:
                    os.remove(tmp)
                except OSError:
                    pass
                raise
            time.sleep(0.05)


# ------------------------------------------------------------------------------------------ Windows processes


@functools.cache
def _win():
    """(ctypes, kernel32 with the signatures used here, PROCESSENTRY32W, the accounting and PID-list structures)."""
    import ctypes
    from ctypes import wintypes as w

    class PROCESSENTRY32W(ctypes.Structure):
        _fields_ = [("dwSize", w.DWORD), ("cntUsage", w.DWORD), ("th32ProcessID", w.DWORD),
                    ("th32DefaultHeapID", ctypes.c_size_t), ("th32ModuleID", w.DWORD), ("cntThreads", w.DWORD),
                    ("th32ParentProcessID", w.DWORD), ("pcPriClassBase", ctypes.c_long), ("dwFlags", w.DWORD),
                    ("szExeFile", ctypes.c_wchar * 260)]

    class ACCOUNTING(ctypes.Structure):  # JOBOBJECT_BASIC_ACCOUNTING_INFORMATION
        _fields_ = [("TotalUserTime", ctypes.c_longlong), ("TotalKernelTime", ctypes.c_longlong),
                    ("ThisPeriodTotalUserTime", ctypes.c_longlong), ("ThisPeriodTotalKernelTime", ctypes.c_longlong),
                    ("TotalPageFaultCount", w.DWORD), ("TotalProcesses", w.DWORD), ("ActiveProcesses", w.DWORD),
                    ("TotalTerminatedProcesses", w.DWORD)]

    class PIDLIST(ctypes.Structure):  # JOBOBJECT_BASIC_PROCESS_ID_LIST
        _fields_ = [("NumberOfAssignedProcesses", w.DWORD), ("NumberOfProcessIdsInList", w.DWORD),
                    ("ProcessIdList", ctypes.c_size_t * MAX_JOB_PIDS)]

    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    ptr = ctypes.c_void_p
    for name, args, res in (
            ("CreateToolhelp32Snapshot", [w.DWORD, w.DWORD], w.HANDLE),
            ("Process32FirstW", [w.HANDLE, ctypes.POINTER(PROCESSENTRY32W)], w.BOOL),
            ("Process32NextW", [w.HANDLE, ctypes.POINTER(PROCESSENTRY32W)], w.BOOL),
            ("OpenProcess", [w.DWORD, w.BOOL, w.DWORD], w.HANDLE),
            ("CloseHandle", [w.HANDLE], w.BOOL),
            ("GetProcessTimes", [w.HANDLE, ptr, ptr, ptr, ptr], w.BOOL),
            ("CreateJobObjectW", [ptr, w.LPCWSTR], w.HANDLE),
            ("AssignProcessToJobObject", [w.HANDLE, w.HANDLE], w.BOOL),
            ("QueryInformationJobObject", [w.HANDLE, ctypes.c_int, ptr, w.DWORD, ptr], w.BOOL),
            ("TerminateJobObject", [w.HANDLE, w.UINT], w.BOOL)):
        f = getattr(k32, name)
        f.argtypes, f.restype = args, res
    return ctypes, k32, PROCESSENTRY32W, ACCOUNTING, PIDLIST


def process_table():
    """{pid: (parent pid, exe name)} of every process, from a Toolhelp32 snapshot ({} off Windows or on failure)."""
    if not IS_WIN:
        return {}
    ctypes, k32, entry, _, _ = _win()
    snap = k32.CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0)
    if not snap or snap == ctypes.c_void_p(-1).value:
        return {}
    out = {}
    try:
        e = entry()
        e.dwSize = ctypes.sizeof(entry)
        ok = k32.Process32FirstW(snap, ctypes.byref(e))
        while ok:
            out[int(e.th32ProcessID)] = (int(e.th32ParentProcessID), e.szExeFile)
            ok = k32.Process32NextW(snap, ctypes.byref(e))
    finally:
        k32.CloseHandle(snap)
    return out


def creation_time(pid):
    """A process's creation time (FILETIME ticks), or None when it cannot be opened (gone, or not ours)."""
    if not IS_WIN:
        return None
    ctypes, k32, _, _, _ = _win()
    h = k32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, int(pid))
    if not h:
        return None
    try:
        t = [ctypes.c_ulonglong() for _ in range(4)]
        if not k32.GetProcessTimes(h, *(ctypes.byref(x) for x in t)):
            return None
        return int(t[0].value)
    finally:
        k32.CloseHandle(h)


def descendants(root, table=None):
    """The live descendants of ``root`` (breadth first) by the parent links of a Toolhelp32 snapshot. A link counts
    only when the child was created after its parent: a parent that has exited may have its PID reused by an unrelated
    process, which then appears to have the dead parent's children."""
    table = process_table() if table is None else table
    kids = {}
    for pid, (ppid, _) in table.items():
        if pid != ppid:
            kids.setdefault(ppid, []).append(pid)
    born = {}

    def birth(p):
        if p not in born:
            born[p] = creation_time(p)
        return born[p]

    out, todo, seen = [], [int(root)], {int(root)}
    while todo:
        p = todo.pop(0)
        for c in sorted(kids.get(p, ())):
            if c in seen:
                continue
            tp, tc = birth(p), birth(c)
            if tp is None or tc is None or tc < tp:
                continue
            seen.add(c)
            out.append(c)
            todo.append(c)
    return out


class JobObject:
    """A job's own Windows job object. Every process of the job's tree is in it (a child inherits it), so its
    accounting gives the CPU time of the whole tree, exited processes included, and its list holds every live process
    of the tree, even one whose parent has exited. It is nested in the runner's kill-on-close job object."""

    def __init__(self):
        ctypes, k32, _, _, _ = _win()
        self.h = k32.CreateJobObjectW(None, None)
        if not self.h:
            raise OSError(ctypes.get_last_error(), "CreateJobObject failed")

    def assign(self, hproc) -> bool:
        _, k32, _, _, _ = _win()
        return bool(k32.AssignProcessToJobObject(self.h, hproc))

    def accounting(self):
        """(CPU seconds of every process the job object has held, processes it has held, processes alive) or None."""
        ctypes, k32, _, acc, _ = _win()
        a = acc()
        if not self.h or not k32.QueryInformationJobObject(self.h, JOB_ACCOUNTING, ctypes.byref(a), ctypes.sizeof(a),
                                                           None):
            return None
        return (a.TotalUserTime + a.TotalKernelTime) / 1e7, int(a.TotalProcesses), int(a.ActiveProcesses)

    def pids(self):
        ctypes, k32, _, _, pidlist = _win()
        b = pidlist()
        # FALSE with ERROR_MORE_DATA when more than MAX_JOB_PIDS live: the first MAX_JOB_PIDS are still listed
        if not self.h:
            return []
        k32.QueryInformationJobObject(self.h, JOB_PID_LIST, ctypes.byref(b), ctypes.sizeof(b), None)
        return [int(b.ProcessIdList[i]) for i in range(min(int(b.NumberOfProcessIdsInList), MAX_JOB_PIDS))]

    def terminate(self, code=1):
        _, k32, _, _, _ = _win()
        return bool(self.h and k32.TerminateJobObject(self.h, code))

    def close(self):
        if self.h:
            _, k32, _, _, _ = _win()
            k32.CloseHandle(self.h)
            self.h = None


# ------------------------------------------------------------------------------------------------- jobs file


def load_jobs(path):
    """The jobs of a jobs file, checked: [{name, cmd, cwd, env}] (ValueError naming the first problem)."""
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    return check_jobs(data)


def check_jobs(data):
    if not isinstance(data, list) or not data:
        raise ValueError("the jobs file must hold a non-empty JSON list of {name, cmd, cwd, env}")
    out, seen = [], set()
    for i, j in enumerate(data):
        where = f"job {i + 1}"
        if not isinstance(j, dict):
            raise ValueError(f"{where}: not an object")
        extra = set(j) - JOB_KEYS
        if extra:
            raise ValueError(f"{where}: unknown keys {sorted(extra)} (allowed: {sorted(JOB_KEYS)})")
        name = j.get("name")
        if not isinstance(name, str) or not NAME_RE.match(name) or name.lower() in RESERVED or name in (".", ".."):
            raise ValueError(f"{where}: name {name!r} is not a folder name of letters, digits, '.', '_' and '-'")
        if name.lower() in seen:
            raise ValueError(f"{where}: name {name!r} repeats (names are unique ignoring case: they are folders)")
        seen.add(name.lower())
        cmd = j.get("cmd")
        if not isinstance(cmd, list) or not cmd or not all(isinstance(a, str) and a for a in cmd):
            raise ValueError(f"{name}: cmd must be a non-empty list of non-empty strings (an argv)")
        cwd = j.get("cwd")
        if cwd is not None and (not isinstance(cwd, str) or not os.path.isdir(cwd)):
            raise ValueError(f"{name}: cwd {cwd!r} is not an existing folder")
        env = j.get("env") or {}
        if not isinstance(env, dict) or not all(isinstance(k, str) and k and isinstance(v, str)
                                                for k, v in env.items()):
            raise ValueError(f"{name}: env must map variable names to strings")
        out.append(dict(name=name, cmd=list(cmd), cwd=cwd, env=dict(env)))
    return out


def read_done(out, name):
    """A job's DONE.json, or None when it has not finished."""
    try:
        with open(os.path.join(out, name, DONE_FILE), encoding="utf-8") as fh:
            rec = json.load(fh)
        return rec if isinstance(rec, dict) else None
    except (OSError, ValueError):
        return None


def plan(jobs, out, retry_failed=False):
    """(names done, names failed, jobs to run) from the DONE.json files under ``out``."""
    done, failed, todo = [], [], []
    for j in jobs:
        rec = read_done(out, j["name"])
        if rec is None or (retry_failed and not rec.get("ok")):
            todo.append(j)
        elif rec.get("ok"):
            done.append(j["name"])
        else:
            failed.append(j["name"])
    return done, failed, todo


# ------------------------------------------------------------------------------------------------- the runner


class Job:
    """A job of the jobs file and, while it runs, its process (``proc``), job object and frozen processes."""

    def __init__(self, spec):
        self.name, self.cmd, self.cwd, self.env = spec["name"], spec["cmd"], spec["cwd"], spec["env"]
        self.proc = self.jobobj = None
        self.files = ()
        self.attempt = 0
        self.started = ""
        self.t0 = 0.0
        self.frozen = False
        self.frozen_pids = []  # in the order they were suspended (the root first)
        self.frozen_since = 0.0
        self.frozen_s = 0.0
        self.cpu = self.n_procs = None  # from the job object when the job ends

    @property
    def pid(self):
        return self.proc.pid if self.proc is not None else None


class Runner:
    """The queue, the courtesy limit and the freezing of whole job trees (module docstring). ``step()`` is one poll;
    ``run()`` polls until every job has finished or the runner is stopped. ``idle_fn``, ``suspend_fn`` and
    ``resume_fn`` replace the system calls (tests); ``freeze`` None means: freeze only under the runner's kill-on-close
    job object, or with an injected ``suspend_fn``. ``process_guards`` puts this process into the kill-on-close job
    object, at idle priority, with the signal handlers and the exit hook (off in tests, which call ``close()``)."""

    def __init__(self, jobs, out, workers=DEFAULT_WORKERS, active_workers=DEFAULT_ACTIVE_WORKERS,
                 away_after=DEFAULT_AWAY_AFTER, work=WORK, retry_failed=False, allow_more=False, poll_s=POLL_S,
                 state_s=5.0, heartbeat_s=600.0, log=print, idle_fn=None, suspend_fn=None, resume_fn=None,
                 freeze=None, process_guards=True):
        self.out = os.path.abspath(out)
        self.work = os.path.abspath(work)
        os.makedirs(self.out, exist_ok=True)
        self._print = log
        self._logfh = open(os.path.join(self.out, LOG_FILE), "a", encoding="utf-8", newline="\n")
        self._locks = []
        self._closed = False
        try:
            what = f"courtesy_run {self.out}"
            self._locks.append(acquire_pool_lock(self.out, what))
            if os.path.normcase(self.work) != os.path.normcase(self.out):
                self._locks.append(acquire_pool_lock(self.work, what))
        except BaseException:
            self._release_locks()
            self._logfh.close()
            raise
        workers = int(workers)
        if workers > MAX_WORKERS and not allow_more:
            self.log(f"{workers} workers asked; capped at {MAX_WORKERS}, the PC's physical cores (--allow-more)")
            workers = MAX_WORKERS
        self.workers = max(1, workers)
        self.poll_s, self.state_s, self.heartbeat_s = float(poll_s), float(state_s), float(heartbeat_s)
        self.kill_job = None
        if process_guards:
            self.kill_job = kill_on_close_job()
            try:
                idle_priority()
            except OSError:
                pass
        self.freeze = (self.kill_job is not None or suspend_fn is not None) if freeze is None else bool(freeze)
        freezer = _Freezer()
        self.suspend_fn = suspend_fn or freezer.suspend
        self.resume_fn = resume_fn or freezer.resume
        # the scheduler's rule, read only: (mode, idle seconds, limit) from the idle time, WORKERS and PAUSE
        self.courtesy = Courtesy(self.workers, active_workers, away_after, work=self.work, log=self.log,
                                 idle_fn=idle_fn or idle_seconds, freeze=self.freeze)
        self.done, self.failed, todo = plan(jobs, self.out, retry_failed)
        self.n_jobs = len(jobs)
        self.pending = [Job(s) for s in todo]
        self.running = []
        self.cpu_done_s = 0.0
        self._stop = False
        self._signal = None
        self._warned = set()
        self._shown = None
        self._state = dict(mode="starting", idle_s=None, limit=0)
        self._t_begin = self._t_beat = time.monotonic()
        self._t_state = 0.0
        self.result = None
        if process_guards:
            for s in ("SIGINT", "SIGTERM", "SIGBREAK"):
                if hasattr(signal, s):
                    signal.signal(getattr(signal, s), self._on_signal)
            atexit.register(self.close)
        if not self.freeze:
            self.log("warning: no kill-on-close job object, so no job is frozen (a frozen job would outlive this "
                     "process if it were killed): the courtesy limit holds back new jobs only, and running jobs finish")

    # ------------------------------------------------------------------------------------ log and state
    def log(self, msg):
        line = f"{_now()} {msg}"
        try:
            self._logfh.write(line + "\n")
            self._logfh.flush()
        except (OSError, ValueError):
            pass
        self._print(line)

    def _warn_once(self, key, msg):
        if key not in self._warned:
            self._warned.add(key)
            self.log("warning: " + msg)

    def state(self):
        st = self._state
        return dict(mode=st["mode"], idle_s=None if st["idle_s"] is None else round(st["idle_s"], 1),
                    limit=st["limit"], running=[j.name for j in self.running if not j.frozen],
                    frozen=[j.name for j in self.running if j.frozen], pending=len(self.pending), done=len(self.done),
                    failed=list(self.failed), jobs=self.n_jobs, workers=self.workers,
                    active_workers=self.courtesy.active_workers, away_after=self.courtesy.away_after,
                    freezing=self.freeze, pause_file=self.courtesy.pause_file,
                    workers_file=self.courtesy.workers_file, cpu_h_finished=round(self.cpu_done_s / 3600, 3),
                    pid=os.getpid(), time=_now(), t=time.time())

    def _write_state(self, force=False, tries=5):
        now = time.monotonic()
        if not force and now - self._t_state < self.state_s:
            return
        self._t_state = now
        try:
            _write_json(os.path.join(self.out, STATE_FILE), self.state(), tries=tries)
        except OSError:
            pass  # a reader holding the file open: the next poll writes it

    def _announce(self, mode, idle, limit):
        key = (mode, limit, idle is None)
        if key == self._shown:
            return
        self._shown = key
        nf = sum(j.frozen for j in self.running)
        nr = len(self.running) - nf
        if mode == "paused":
            head = f"paused ({self.courtesy.pause_file} exists)"
        elif mode == "away":
            head = f"away {int(idle // 60)} min"
        else:
            head = "owner active" + ("" if idle is not None else " (input time unknown)")
        self.log(f"{head}: limit {limit}; {nr} running, {nf} frozen, {len(self.pending)} pending")

    def _heartbeat(self):
        now = time.monotonic()
        if now - self._t_beat < self.heartbeat_s:
            return
        self._t_beat = now
        st = self.state()
        self.log(f"heartbeat: {st['done']} done, {len(st['failed'])} failed, {len(st['running'])} running, "
                 f"{len(st['frozen'])} frozen, {st['pending']} pending; {st['mode']} (limit {st['limit']}); "
                 f"CPU of the jobs finished in this session {self.cpu_done_s / 3600:.2f} h; "
                 f"{(now - self._t_begin) / 3600:.2f} h elapsed")

    # ------------------------------------------------------------------------------------ one poll
    def step(self):
        self._reap()
        mode, idle, limit = self.courtesy.read()
        self._state = dict(mode=mode, idle_s=idle, limit=limit)
        if self.freeze and self.running:
            table = process_table()
            for j in self.running:
                if j.frozen:
                    self._freeze(j, table)  # catches a process started while the tree was being frozen
            active = [j for j in self.running if not j.frozen]
            frozen = [j for j in self.running if j.frozen]
            if len(active) > limit:
                for j in reversed(active[limit:]):  # the jobs started last stop; the earliest keep running
                    self._freeze(j, table)
            else:
                for j in frozen[: limit - len(active)]:  # the earliest started go on first
                    self._thaw(j)
        while (self.pending and not self._stop and not any(j.frozen for j in self.running)
               and len(self.running) < limit):
            if not self._start(self.pending.pop(0)):
                break
        self._announce(mode, idle, limit)
        self._write_state()
        self._heartbeat()
        return self.state()

    def run(self):
        self.log(f"start: {self.n_jobs} jobs ({len(self.done)} done, {len(self.failed)} failed, {len(self.pending)} "
                 f"to run); workers {self.workers} when away, {self.courtesy.active_workers} while the owner is "
                 f"active (away after {self.courtesy.away_after:g} s); control files {self.courtesy.pause_file} and "
                 f"{self.courtesy.workers_file}; freezing {'on' if self.freeze else 'off'}")
        errors = set()
        try:
            while not self._stop:
                try:
                    self.step()
                except Exception as e:  # noqa: BLE001 (reported once per kind; the next poll tries again)
                    if repr(e) not in errors:
                        errors.add(repr(e))
                        self.log(f"poll failed: {e!r}\n{traceback.format_exc()}")
                if not self.running and not self.pending:
                    break
                self._sleep(self.poll_s)
        finally:
            if self._signal is not None:
                self.log(f"signal {self._signal}: stopping; frozen jobs are resumed and running jobs ended (they "
                         "run again at the next start)")
            self.close()
        return self.result

    def _sleep(self, s):
        end = time.monotonic() + s
        while not self._stop:
            rem = end - time.monotonic()
            if rem <= 0:
                return
            time.sleep(min(0.25, rem))

    def _on_signal(self, signum, frame):
        """Only a flag: the main loop resumes and ends the jobs (the freezer's lock is not reentrant, so nothing is
        suspended or resumed from inside a handler). A second signal stops at once (the exit hook still resumes)."""
        if self._stop:
            raise KeyboardInterrupt
        self._signal = signum
        self._stop = True

    # ------------------------------------------------------------------------------------ start and finish
    def _prepare(self, job):
        """The job's folder for a new attempt: the attempt number, a failed attempt's DONE.json moved aside
        (--retry-failed) and stdout.txt and stderr.txt open for appending, each with a header line."""
        d = os.path.join(self.out, job.name)
        os.makedirs(d, exist_ok=True)
        try:
            with open(os.path.join(d, ATTEMPTS_FILE), encoding="utf-8") as fh:
                job.attempt = sum(1 for x in fh if x.strip()) + 1
        except FileNotFoundError:
            job.attempt = 1
        prev = read_done(self.out, job.name)
        if prev is not None:
            os.replace(os.path.join(d, DONE_FILE), os.path.join(d, f"DONE.failed-{prev.get('attempt')}.json"))
        job.started, job.t0 = _now(), time.monotonic()
        head = f"=== attempt {job.attempt}, {job.started}, cwd {job.cwd or os.getcwd()}: {job.cmd}\n".encode()
        files = []
        try:
            for f in ("stdout.txt", "stderr.txt"):
                files.append(open(os.path.join(d, f), "ab"))
                files[-1].write(head)
                files[-1].flush()
        except OSError:
            for fh in files:
                fh.close()
            raise
        job.files = tuple(files)

    def _start(self, job):
        """Start a job; False when its folder could not be prepared (a file held open elsewhere): it goes back to
        the front of the queue and is tried at the next poll."""
        try:
            self._prepare(job)
        except OSError as e:
            self._warn_once(("prepare", job.name), f"{job.name}: could not prepare its folder ({e!r}); trying "
                                                   "again at the next poll")
            self.pending.insert(0, job)
            return False
        fo, fe = job.files
        env = dict(os.environ)  # upper-case names on Windows, where names ignore case: the job's are matched to them
        env.update({k.upper() if IS_WIN else k: v for k, v in job.env.items()})
        env.update({v: "1" for v in _THREAD_VARS})
        error = None
        try:
            job.proc, job.jobobj = self._spawn(job, env, fo, fe)
        except (OSError, ValueError) as e:
            error = repr(e)
        try:
            with open(os.path.join(self.out, job.name, ATTEMPTS_FILE), "a", encoding="utf-8", newline="\n") as fh:
                fh.write(json.dumps(dict(attempt=job.attempt, pid=job.pid, started=job.started,
                                         runner_pid=os.getpid(), error=error)) + "\n")
        except OSError as e:
            self.log(f"{job.name}: warning: could not append to {ATTEMPTS_FILE} ({e!r})")
        if error is not None:
            self.log(f"{job.name}: could not start: {error}")
            self._close_files(job)
            self._record(job, None, error=error)
            return True
        self.running.append(job)
        self.log(f"{job.name}: started (pid {job.pid}, attempt {job.attempt})")
        return True

    def _spawn(self, job, env, fo, fe):
        """The job's root process: on Windows at idle priority in a hidden console and a process group of its own,
        created suspended, put into its own job object, then let go (so even its first child is in the job)."""
        kw = dict(cwd=job.cwd, env=env, stdin=subprocess.DEVNULL, stdout=fo, stderr=fe)
        if not IS_WIN:
            return subprocess.Popen(job.cmd, start_new_session=True, **kw), None
        flags = IDLE_PRIORITY | CREATE_SUSPENDED | CREATE_NEW_PROCESS_GROUP | CREATE_NO_WINDOW
        proc = subprocess.Popen(job.cmd, creationflags=flags, **kw)
        ctypes, k32, _, _, _ = _win()
        _, nt = _win_procs()
        jo, h = None, None
        try:
            h = k32.OpenProcess(PROCESS_SET_QUOTA | PROCESS_TERMINATE | PROCESS_SUSPEND_RESUME, False, proc.pid)
            if not h:
                raise OSError(ctypes.get_last_error(), "OpenProcess failed on a new job process")
            try:
                jo = JobObject()
                if not jo.assign(h):
                    raise OSError(ctypes.get_last_error(), "AssignProcessToJobObject failed")
            except OSError as e:
                if jo is not None:
                    jo.close()
                jo = None
                self._warn_once("jobobj", f"no job object of its own for a job ({e!r}): its CPU time is not "
                                          "measured, and processes it leaves behind are not ended with it")
            if nt.NtResumeProcess(h) != 0:
                raise OSError("NtResumeProcess failed on a new job process")
        except BaseException:
            proc.kill()
            proc.wait()
            if jo is not None:
                jo.close()
            raise
        finally:
            if h:
                k32.CloseHandle(h)
        return proc, jo

    def _reap(self):
        for job in list(self.running):
            rc = job.proc.poll()
            if rc is None:
                continue
            self.running.remove(job)
            self._release(job)  # a frozen process that has exited (the freezer closes its handle)
            left = self._end_tree(job)
            if self._stop:
                self.log(f"{job.name}: ended while stopping (exit {rc}); it runs again at the next start")
                continue
            self._record(job, rc, left=left)

    def _end_tree(self, job):
        """End what is left of a job's tree (its root has exited, or the runner stops); returns how many processes were
        left. With a job object, its accounting is read first (CPU of the whole tree)."""
        left = 0
        if job.jobobj is not None:
            members = [p for p in job.jobobj.pids() if p != job.pid]
            if members or job.proc.poll() is None:
                table = process_table()
                # the hidden console's host may outlive the root by a moment: it is ended, never counted
                left = sum(1 for p in members if table.get(p, (0, ""))[1].lower() != CONSOLE_HOST)
                job.jobobj.terminate(1)
            acc = job.jobobj.accounting()
            if acc is not None:
                job.cpu, job.n_procs = acc[0], acc[1]
            job.jobobj.close()
            job.jobobj = None
        elif job.proc is not None:
            for p in descendants(job.pid) if IS_WIN else ():
                left += 1
                try:
                    os.kill(p, signal.SIGTERM)  # TerminateProcess on Windows
                except OSError:
                    pass
            if job.proc.poll() is None:
                if not IS_WIN:
                    try:
                        os.killpg(job.pid, signal.SIGKILL)
                    except OSError:
                        pass
                job.proc.kill()
        if job.proc is not None:
            try:
                job.proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                self._warn_once(("wait", job.name), f"{job.name}: root process {job.pid} did not end")
        self._close_files(job)
        return left

    def _record(self, job, rc, left=0, error=None):
        wall = time.monotonic() - job.t0
        cpu = job.cpu
        rec = dict(name=job.name, ok=rc == 0, returncode=rc, cpu_s=None if cpu is None else round(cpu, 3),
                   cpu_of="the job's whole process tree (its job object)" if cpu is not None else None,
                   processes=job.n_procs, left_running_ended=left, wall_s=round(wall, 3),
                   frozen_s=round(job.frozen_s, 3), unfrozen_wall_s=round(wall - job.frozen_s, 3),
                   started=job.started, ended=_now(), attempt=job.attempt, pid=job.pid, cmd=job.cmd, cwd=job.cwd,
                   env=job.env, runner_pid=os.getpid())
        if error:
            rec["error"] = error
        try:
            _write_json(os.path.join(self.out, job.name, DONE_FILE), rec)
        except OSError as e:
            self.log(f"{job.name}: ERROR: could not write {DONE_FILE} ({e!r}); the job runs again at the next start")
        if rc == 0:
            self.done.append(job.name)
        else:
            self.failed.append(job.name)
        self.cpu_done_s += cpu or 0.0
        extra = f", {left} processes left behind were ended" if left else ""
        cpu_s = "?" if cpu is None else f"{cpu:.0f}"
        self.log(f"{job.name}: {'done' if rc == 0 else 'FAILED'} (exit {rc}), CPU {cpu_s} s, wall {wall:.0f} s, "
                 f"frozen {job.frozen_s:.0f} s{extra}")
        self._write_state(force=True)

    @staticmethod
    def _close_files(job):
        for fh in job.files:
            try:
                fh.close()
            except OSError:
                pass
        job.files = ()

    # ------------------------------------------------------------------------------------ freeze and thaw
    def _tree(self, job, table):
        """The job's live processes, the root first: Toolhelp32 descendants and the members of its job object."""
        if not IS_WIN:
            return [job.pid]
        pids = [job.pid] + descendants(job.pid, table)
        if job.jobobj is not None:
            pids += [p for p in job.jobobj.pids() if p not in pids and p in table]
        return [p for p in pids if p == job.pid or table.get(p, (0, ""))[1].lower() != CONSOLE_HOST]

    def _suspend(self, pid):
        try:
            return bool(self.suspend_fn(pid))
        except Exception:  # noqa: BLE001 (a failure means "not frozen")
            return False

    def _resume(self, pid):
        try:
            return bool(self.resume_fn(pid))
        except Exception:  # noqa: BLE001
            return False

    def _freeze(self, job, table):
        """Suspend the job's root, then every process of its tree not yet suspended (a few passes: a process may
        have started one more meanwhile). A job is frozen once its root is; a root that cannot be suspended leaves
        the job running (warned once; tried again at the next poll)."""
        newly, tried = [], set()
        for _ in range(4):
            new = [p for p in self._tree(job, table) if p not in job.frozen_pids and p not in tried]
            if not new:
                break
            for p in new:
                tried.add(p)
                if self._suspend(p):
                    job.frozen_pids.append(p)
                    newly.append(p)
                elif p == job.pid:
                    self._warn_once(("freeze", job.name), f"{job.name}: could not freeze its root {p}; it keeps "
                                                          "running")
                    self._release(job)
                    return
                elif p in process_table():  # not merely gone meanwhile
                    self._warn_once(("freeze", p), f"{job.name}: could not freeze its process {p}; it keeps running")
            table = process_table()
        if not newly:
            return
        if not job.frozen:
            job.frozen, job.frozen_since = True, time.monotonic()
            self.log(f"{job.name}: frozen (processes {', '.join(map(str, newly))})")
        else:
            self.log(f"{job.name}: also froze {', '.join(map(str, newly))} (started while its tree was frozen)")

    def _release(self, job):
        """Resume every process of the job that is suspended, the root last; the job thaws once all are."""
        for p in list(reversed(job.frozen_pids)):
            if self._resume(p):
                job.frozen_pids.remove(p)
            else:
                self._warn_once(("thaw", p), f"{job.name}: could not resume {p}; trying again")
        if not job.frozen_pids and job.frozen:
            job.frozen = False
            job.frozen_s += time.monotonic() - job.frozen_since
            return True
        return not job.frozen_pids

    def _thaw(self, job):
        if self._release(job):
            self.log(f"{job.name}: thawed")

    def release_all(self):
        """Resume every frozen process of every job (a few tries each)."""
        for _ in range(3):
            for job in self.running:
                if job.frozen_pids:
                    self._release(job)
            if not any(j.frozen_pids for j in self.running):
                return True
        return False

    # ------------------------------------------------------------------------------------ the end
    def close(self):
        """Resume everything frozen, end the jobs still running (no DONE.json: they run again), write the state and
        drop the locks. Safe to call more than once (the exit hook calls it again after an interrupted close)."""
        if self._closed:
            return
        self._stop = True
        self.release_all()
        ended = []
        for job in list(self.running):
            self.log(f"{job.name}: ended by the runner's stop (pid {job.pid}); it runs again at the next start")
            self._end_tree(job)
            self.running.remove(job)
            ended.append(job.name)
        self._state = dict(self._state, mode="stopped")
        self._write_state(force=True, tries=40)
        self._release_locks()
        self.result = dict(done=list(self.done), failed=list(self.failed),
                           unfinished=ended + [j.name for j in self.pending], stopped=self._signal is not None)
        self.log(f"end: {len(self.done)} done, {len(self.failed)} failed{' ' + str(self.failed) if self.failed else ''}"
                 f", {len(self.result['unfinished'])} not finished")
        self._closed = True
        try:
            self._logfh.close()
        except OSError:
            pass

    def _release_locks(self):
        while self._locks:
            release_pool_lock(self._locks.pop())


# ------------------------------------------------------------------------------------------------- command line


def main(argv=None):
    ap = argparse.ArgumentParser(description="Run a queue of command-line jobs under the courtesy rule (whole "
                                             "process trees frozen while the owner uses the PC); resumable.")
    ap.add_argument("jobs", help="jobs file: a JSON list of {name, cmd (argv list), cwd, env (extra variables)}")
    ap.add_argument("out", help="output folder: <out>/<name>/ per job, COURTESY_RUN.json, courtesy_run.log")
    ap.add_argument("--workers", type=int, default=DEFAULT_WORKERS,
                    help=f"jobs at once while the owner is away (default {DEFAULT_WORKERS}, at most {MAX_WORKERS})")
    ap.add_argument("--active-workers", type=int, default=DEFAULT_ACTIVE_WORKERS,
                    help=f"jobs at once while the owner uses the PC (default {DEFAULT_ACTIVE_WORKERS})")
    ap.add_argument("--away-after", type=float, default=DEFAULT_AWAY_AFTER,
                    help=f"seconds without input before the owner counts as away (default {DEFAULT_AWAY_AFTER:g})")
    ap.add_argument("--work", default=WORK, help=f"folder of the PAUSE and WORKERS control files (default {WORK})")
    ap.add_argument("--retry-failed", action="store_true", help="run the jobs whose exit code was not 0 again")
    ap.add_argument("--allow-more", action="store_true", help=f"allow more than {MAX_WORKERS} workers")
    ap.add_argument("--poll-s", type=float, default=POLL_S, help=f"seconds between polls (default {POLL_S:g})")
    ap.add_argument("--dry-run", action="store_true", help="check the jobs file and show the plan; start nothing")
    a = ap.parse_args(argv)
    try:
        jobs = load_jobs(a.jobs)
    except (OSError, ValueError) as e:
        print(f"jobs file {a.jobs}: {e}", file=sys.stderr)
        return 2
    if a.dry_run:
        out = os.path.abspath(a.out)
        done, failed, todo = plan(jobs, out, a.retry_failed)
        workers = max(1, a.workers if a.allow_more else min(a.workers, MAX_WORKERS))
        c = Courtesy(workers, a.active_workers, a.away_after, work=os.path.abspath(a.work), log=print)
        mode, idle, limit = c.read()
        print(f"{len(jobs)} jobs: {len(done)} done, {len(failed)} failed, {len(todo)} to run (output {out})")
        for j in todo[:3]:
            print(f"  next: {j['name']}: {j['cmd']} (cwd {j['cwd']}, env {j['env']})")
        print(f"now: {mode}, idle {idle if idle is None else round(idle)} s, limit {limit}; control files "
              f"{c.pause_file} and {c.workers_file}")
        return 0
    try:
        r = Runner(jobs, a.out, workers=a.workers, active_workers=a.active_workers, away_after=a.away_after,
                   work=a.work, retry_failed=a.retry_failed, allow_more=a.allow_more, poll_s=a.poll_s)
    except PoolBusy as e:
        print(str(e), file=sys.stderr)
        return 3
    res = r.run()
    if not res or res["stopped"] or res["unfinished"]:
        return 130  # stopped before the end: start it again to resume
    return 1 if res["failed"] else 0


if __name__ == "__main__":
    sys.exit(main())
