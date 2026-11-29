"""One CPU budget for every generation run (development and test sets, acceptance screens and full validations),
in courtesy mode: the PC stays the owner's while they use it.

A single ``Runtime`` owns one pool of worker processes (``--workers``, default 6 and at most 6 without
``--allow-more``: the PC has 6 physical cores) and a priority queue of jobs. Units of work (a development slot, an
acceptance draw) run as light driver threads in the main process (``generators.devset``, ``generators.accept``,
``validation.seqval``); every model evaluation is a job on the pool, so there are no nested pools and never more
than ``workers`` worker processes. Jobs are dispatched in priority order (development before acceptance, earlier
units first).

**Courtesy mode** (sealed/APPENDIX.md A6.13; the PC froze on 2026-09-26 under 10 CPU-heavy workers and had to be
restarted):

* while the owner uses the PC, ``--active-workers`` workers run (default 1);
* after ``--away-after`` seconds without keyboard or mouse input (default 600), all ``--workers`` run;
* when input resumes, the running workers beyond the limit are frozen (suspended) within about 2 seconds, and
  thawed when the owner is away again.

A throttle thread polls every 2 s. The idle time comes from user32 ``GetLastInputInfo`` and kernel32
``GetTickCount`` (the 32-bit wrap handled); a failed call counts as the owner being active. The limit is
``active_workers`` while the owner is active and ``workers`` when away, and at most the number in ``work/WORKERS``.
``work/PAUSE`` makes it 0 and freezes every worker at once. (Before courtesy mode, PAUSE let running jobs finish;
now the PC is freed at once and the frozen jobs go on where they stopped when PAUSE is removed.)

* Only a worker inside a job is frozen (ntdll ``NtSuspendProcess``). An idle worker uses no CPU. It may also hold
  the read lock of the pool's call queue while it waits for a job, and frozen it would starve the running ones.
  Under a limit of 0 every started worker is frozen, because nothing runs then.
* The workers in a job beyond the limit are frozen highest PID first, so a stable set keeps running.
* Work-conserving: a frozen worker holding a job is thawed (``NtResumeProcess``, lowest PIDs first) only for a
  running slot that no waiting job will fill, that is when fewer than ``limit`` workers are in a running job and the
  runtime has no job queued or on its way to a worker that is free. The runtime's own count of queued and in-flight
  jobs decides this, not the workers' flags alone: between two jobs a worker's flag reads 0 while its next job is
  on the way, and a thaw then would run one worker too many and put the queued jobs behind the held one.
* The frozen PIDs are tracked, and a process is never suspended twice (Windows suspend counts nest).
* Every frozen worker is thawed before a broken pool is shut down and replaced, on shutdown, on Ctrl-C and at exit,
  so no process is left frozen. The exit hook is a ``threading`` exit hook, which runs before concurrent.futures
  waits for its pools' jobs (a frozen job never finishes, so an ``atexit`` hook would never be reached). Without
  ``shutdown()``, jobs still in flight at exit are dropped and their workers ended, so the exit neither hangs nor
  runs the held jobs at full width; the run resumes from its checkpoints.
* A replaced pool's workers are ended after the thaw. CPython ends them itself for a pool it found broken, but a
  ``WinError 6`` on one future leaves the pool whole, and its other jobs would run to the end outside the
  throttle. Their jobs fail as infrastructure errors and run again on the new pool.
* Workers the pool starts after a tick are handled at the next tick.
* Jobs held by frozen workers do not starve the running ones. Jobs are dispatched while in flight < limit + frozen
  workers holding a job, and a queued job waits in the pool's call queue for a running worker.

The mode changes only WHEN a job runs, never which job runs, its arguments or its result. Every change of mode or
limit is logged ("10:41 owner active: 1 worker running, 5 frozen", "10:52 away 10 min: 6 workers"). The heartbeat
shows the mode and the CPU time spent inside jobs (measured in the workers, so a frozen job adds none), and
``work/COURTESY.json`` holds the latest state (mode, idle_s, limit, running, frozen, time), which
``python -m generators status`` shows.

The main process and its workers run at idle priority (Windows IDLE_PRIORITY_CLASS), and BLAS libraries are held to
one thread per worker.

**One pool at a time.** A ``Runtime`` takes the work folder's pool lock (``work/POOL.lock``, a file lock the system
drops with the process; ``work/POOL.json`` names the holder) before it starts a worker, and a second command refuses to
start (``PoolBusy``) while another holds it. So the caps hold for the machine, not per command: the courtesy limits,
``work/WORKERS``, and PREREGISTRATION 8's at most 3 worker processes while the Stage 0 sessions run
(``SESSION_WORKERS``, the command line's default; review of 2026-09-26, findings 3 and 9).

Every process of a run belongs to a Windows job object that is closed with the main process, so stopping the
main process (Ctrl-C, ``taskkill``, a closed terminal) stops every worker, frozen or not: none is left orphaned. A
worker that is not frozen also exits by itself when the process that started it is gone, but a frozen one runs no
code at all. So workers are frozen only under the job object: without it (it could not be made), courtesy mode
holds back new jobs only, jobs already running finish, and the run says so at start. A pool that breaks (a worker
lost, ``WinError 6`` on a queue handle) is replaced and its jobs run again; that is never logged as a rejection.
"""

from __future__ import annotations

import atexit
import functools
import heapq
import itertools
import json
import os
import sys
import threading
import time
import traceback
import weakref
from concurrent.futures import Future, ProcessPoolExecutor
from concurrent.futures.process import BrokenProcessPool

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORK = os.path.join(HERE, "work")
DEFAULT_WORKERS = 6
MAX_WORKERS = 6  # the PC's physical cores (i5-10400); more only with allow_more (--allow-more)
# PREREGISTRATION 8: while the Stage 0 sessions run, validation uses at most 3 worker processes at idle priority
# (FREEZES.md's session setting); the command line's default, more only with --no-sessions
SESSION_WORKERS = 3
POOL_LOCK = "POOL.lock"  # one pool per work folder at a time (``acquire_pool_lock``)
POOL_OWNER = "POOL.json"  # who holds it: pid, command, since when
DEFAULT_ACTIVE_WORKERS = 1
DEFAULT_AWAY_AFTER = 600.0
POLL_S = 2.0
IDLE_PRIORITY = 0x00000040  # IDLE_PRIORITY_CLASS
PROCESS_SUSPEND_RESUME = 0x0800
SYNCHRONIZE = 0x00100000
STATE_FILE = "COURTESY.json"
_STRIDE = 3  # a worker's slot in its pool's shared array: [pid, in a job, CPU microseconds spent in jobs]
_THREAD_VARS = ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS",
                "VECLIB_MAXIMUM_THREADS")


def single_thread_blas():
    """One BLAS/OpenMP thread per process (set before numpy loads in the workers; they inherit it)."""
    for v in _THREAD_VARS:
        os.environ[v] = "1"


def idle_priority():
    """This process at the lowest priority class: Windows IDLE_PRIORITY_CLASS, nice 19 elsewhere."""
    if os.name != "nt":
        try:
            os.nice(19 - os.nice(0))
        except OSError:
            pass
        return
    import ctypes
    from ctypes import wintypes

    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    k32.GetCurrentProcess.restype = wintypes.HANDLE  # a pseudo-handle (-1): truncated to 32 bits without this
    k32.SetPriorityClass.argtypes = [wintypes.HANDLE, wintypes.DWORD]
    if not k32.SetPriorityClass(k32.GetCurrentProcess(), IDLE_PRIORITY):
        raise OSError(ctypes.get_last_error(), "SetPriorityClass failed")


def priority_class():
    """This process's Windows priority class (0x40: idle), or None elsewhere."""
    if os.name != "nt":
        return None
    import ctypes
    from ctypes import wintypes

    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    k32.GetCurrentProcess.restype = wintypes.HANDLE
    k32.GetPriorityClass.argtypes = [wintypes.HANDLE]
    return int(k32.GetPriorityClass(k32.GetCurrentProcess()))


def in_kill_job():
    """Whether this process is in a job object (the run's kill-on-close job)."""
    if os.name != "nt":
        return None
    import ctypes
    from ctypes import wintypes

    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    k32.GetCurrentProcess.restype = wintypes.HANDLE
    k32.IsProcessInJob.argtypes = [wintypes.HANDLE, wintypes.HANDLE, ctypes.POINTER(wintypes.BOOL)]
    res = wintypes.BOOL()
    k32.IsProcessInJob(k32.GetCurrentProcess(), None, ctypes.byref(res))
    return bool(res.value)


def kill_on_close_job():
    """Put this process (and so every process it starts afterwards) in a Windows job object that kills all of
    them when this process ends. Returns the job handle (kept open for the life of the process) or None."""
    if os.name != "nt":
        return None
    import ctypes
    from ctypes import wintypes

    k32 = ctypes.WinDLL("kernel32", use_last_error=True)

    class IO_COUNTERS(ctypes.Structure):
        _fields_ = [(n, ctypes.c_ulonglong) for n in ("ReadOperationCount", "WriteOperationCount",
                                                       "OtherOperationCount", "ReadTransferCount",
                                                       "WriteTransferCount", "OtherTransferCount")]

    class BASIC(ctypes.Structure):
        _fields_ = [("PerProcessUserTimeLimit", ctypes.c_longlong), ("PerJobUserTimeLimit", ctypes.c_longlong),
                    ("LimitFlags", wintypes.DWORD), ("MinimumWorkingSetSize", ctypes.c_size_t),
                    ("MaximumWorkingSetSize", ctypes.c_size_t), ("ActiveProcessLimit", wintypes.DWORD),
                    ("Affinity", ctypes.c_size_t), ("PriorityClass", wintypes.DWORD),
                    ("SchedulingClass", wintypes.DWORD)]

    class EXTENDED(ctypes.Structure):
        _fields_ = [("BasicLimitInformation", BASIC), ("IoInfo", IO_COUNTERS),
                    ("ProcessMemoryLimit", ctypes.c_size_t), ("JobMemoryLimit", ctypes.c_size_t),
                    ("PeakProcessMemoryUsed", ctypes.c_size_t), ("PeakJobMemoryUsed", ctypes.c_size_t)]

    JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE = 0x00002000
    JobObjectExtendedLimitInformation = 9
    k32.CreateJobObjectW.restype = wintypes.HANDLE
    h = k32.CreateJobObjectW(None, None)
    if not h:
        return None
    info = EXTENDED()
    info.BasicLimitInformation.LimitFlags = JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
    ok = k32.SetInformationJobObject(wintypes.HANDLE(h), JobObjectExtendedLimitInformation, ctypes.byref(info),
                                     ctypes.sizeof(info))
    if not ok:
        return None
    k32.GetCurrentProcess.restype = wintypes.HANDLE
    if not k32.AssignProcessToJobObject(wintypes.HANDLE(h), wintypes.HANDLE(k32.GetCurrentProcess())):
        return None
    return h


# ------------------------------------------------------------------------------------------ owner's idle time


def idle_ms_from_ticks(now_tick, last_input_tick) -> int:
    """Milliseconds from the last input to now, both 32-bit millisecond tick counts: GetTickCount wraps every 49.7
    days, and the difference modulo 2**32 is right across a wrap."""
    return (int(now_tick) - int(last_input_tick)) & 0xFFFFFFFF


@functools.cache
def _win_input():
    import ctypes
    from ctypes import wintypes

    class LASTINPUTINFO(ctypes.Structure):
        _fields_ = [("cbSize", wintypes.UINT), ("dwTime", wintypes.DWORD)]

    u32 = ctypes.WinDLL("user32", use_last_error=True)
    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    u32.GetLastInputInfo.argtypes = [ctypes.POINTER(LASTINPUTINFO)]
    u32.GetLastInputInfo.restype = wintypes.BOOL
    k32.GetTickCount.restype = wintypes.DWORD
    k32.ProcessIdToSessionId.argtypes = [wintypes.DWORD, ctypes.POINTER(wintypes.DWORD)]
    return ctypes, LASTINPUTINFO, u32, k32


def input_ticks():
    """(GetTickCount(), the tick of this session's last keyboard or mouse input), or None when it cannot be known:
    not Windows, a failed call, or session 0 (a service), whose input is not the owner's."""
    if os.name != "nt":
        return None
    ctypes, LASTINPUTINFO, u32, k32 = _win_input()
    sid = ctypes.c_ulong()
    if not k32.ProcessIdToSessionId(os.getpid(), ctypes.byref(sid)) or sid.value == 0:
        return None
    li = LASTINPUTINFO()
    li.cbSize = ctypes.sizeof(li)
    if not u32.GetLastInputInfo(ctypes.byref(li)):
        return None
    return int(k32.GetTickCount()), int(li.dwTime)  # the input first: a tick read before it could precede it


def idle_seconds(ticks=None):
    """Seconds since the owner's last keyboard or mouse input in this session, or None when unknown (the owner
    then counts as active). ``ticks`` replaces ``input_ticks`` (tests)."""
    try:
        t = (ticks or input_ticks)()
    except Exception:  # noqa: BLE001 (a failed call means "active")
        return None
    if t is None:
        return None
    return idle_ms_from_ticks(*t) / 1000.0


# ------------------------------------------------------------------------------------------ freezing processes


@functools.cache
def _win_procs():
    import ctypes
    from ctypes import wintypes

    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    nt = ctypes.WinDLL("ntdll")
    k32.OpenProcess.restype = wintypes.HANDLE
    k32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    k32.CloseHandle.argtypes = [wintypes.HANDLE]
    k32.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
    k32.WaitForSingleObject.restype = wintypes.DWORD
    for f in (nt.NtSuspendProcess, nt.NtResumeProcess):
        f.argtypes = [wintypes.HANDLE]
        f.restype = ctypes.c_long  # NTSTATUS, 0 on success
    return k32, nt


class _Freezer:
    """Suspends and resumes processes by PID. A frozen process's handle stays open until it is thawed, so its PID
    cannot pass to another process meanwhile; a process is never suspended twice (suspend counts nest on Windows,
    and a process suspended twice needs two resumes)."""

    def __init__(self):
        self._held = {}
        self._lock = threading.Lock()

    def suspend(self, pid) -> bool:
        with self._lock:
            if pid in self._held:
                return True
            if os.name != "nt":
                import signal

                try:
                    os.kill(pid, signal.SIGSTOP)
                except OSError:
                    return False
                self._held[pid] = pid
                return True
            k32, nt = _win_procs()
            h = k32.OpenProcess(PROCESS_SUSPEND_RESUME | SYNCHRONIZE, False, pid)
            if not h:
                return False
            if nt.NtSuspendProcess(h) != 0:
                k32.CloseHandle(h)
                return False
            self._held[pid] = h
            return True

    def resume(self, pid) -> bool:
        """Thaw a process this freezer froze. True also when it was not frozen here or has exited meanwhile;
        False only when a live process could not be resumed (the caller tries again)."""
        with self._lock:
            h = self._held.get(pid)
            if h is None:
                return True
            if os.name != "nt":
                import signal

                try:
                    os.kill(pid, signal.SIGCONT)
                except ProcessLookupError:
                    pass
                except OSError:
                    return False
                del self._held[pid]
                return True
            k32, nt = _win_procs()
            if nt.NtResumeProcess(h) != 0 and k32.WaitForSingleObject(h, 0) != 0:  # 0: it has exited
                return False
            k32.CloseHandle(h)
            del self._held[pid]
            return True

    def frozen(self):
        with self._lock:
            return sorted(self._held)

    def resume_all(self):
        for pid in self.frozen():
            self.resume(pid)


_FREEZER = _Freezer()
atexit.register(_FREEZER.resume_all)  # the last net: nothing this process froze stays frozen after it


def _plural(n, word):
    return f"{n} {word}" + ("" if n == 1 else "s")


class Courtesy:
    """The courtesy rule of the module docstring, apart from the pool. ``tick(gen, pids, flags, pending)`` reads the
    owner's idle time and the control files, freezes and thaws pool ``gen``'s live worker processes ``pids`` and
    returns the state. ``flags()`` gives {pid: in a job} for the workers that have started; a worker missing from it
    is still starting and is left alone. ``pending()`` gives the jobs the runtime has queued or in flight (None:
    only those in the workers). ``idle_fn``, ``suspend_fn`` and ``resume_fn`` replace the system calls (tests);
    ``freeze=False`` freezes nothing (the limit then holds back new jobs only)."""

    def __init__(self, workers, active_workers=DEFAULT_ACTIVE_WORKERS, away_after=DEFAULT_AWAY_AFTER, work=WORK,
                 log=print, idle_fn=None, suspend_fn=None, resume_fn=None, settle_s=0.05, freeze=True):
        self.workers = int(workers)
        self.active_workers = max(0, min(self.workers, int(active_workers)))
        self.away_after = float(away_after)
        self.pause_file = os.path.join(work, "PAUSE")
        self.workers_file = os.path.join(work, "WORKERS")
        self.log = log
        self.idle_fn = idle_fn or idle_seconds
        self.suspend_fn = suspend_fn or _FREEZER.suspend
        self.resume_fn = resume_fn or _FREEZER.resume
        self.settle_s = settle_s
        self.freeze = bool(freeze)
        self.frozen = set()
        self.gen = 0
        self.closed = False
        self._lock = threading.Lock()
        self._shown = None
        self._warned = set()
        self.state = self._count("active", None, self.active_workers, set(), {})

    # ------------------------------------------------------------------------------------ the limit
    def read(self):
        """(mode, idle seconds or None, limit): mode 'active', 'away' or 'paused'."""
        try:
            idle = self.idle_fn()
            idle = None if idle is None or not idle >= 0 else float(idle)
        except Exception:  # noqa: BLE001 (a failed call means "active")
            idle = None
        away = idle is not None and idle >= self.away_after
        limit = self.workers if away else self.active_workers
        try:
            with open(self.workers_file, encoding="utf-8") as fh:
                limit = min(limit, max(0, int(fh.read().strip())))
        except (OSError, ValueError):
            pass
        if os.path.exists(self.pause_file):
            return "paused", idle, 0
        return ("away" if away else "active"), idle, limit

    # ------------------------------------------------------------------------------------ one poll
    def tick(self, gen, pids, flags, pending=None):
        mode, idle, limit = self.read()
        # read before the flags: a job that finishes in between then counts as waiting (a thaw waits a poll), never
        # the other way round (a waiting job missed, and a thaw too many)
        n_pending = None if pending is None else pending()
        with self._lock:
            if self.closed:
                return dict(self.state)
            if gen != self.gen:  # the pool was replaced during this poll: its limit holds all the same
                return dict(self.state, mode=mode, idle_s=None if idle is None else round(idle, 1), limit=limit)
            live = set(pids)
            for pid in sorted(self.frozen - live):  # gone with its pool: release what is held for it
                self._thaw(pid)
            busy = flags()
            freeze, thaw = self._plan(limit, live, busy, n_pending)
            for pid in thaw:
                self._thaw(pid)
            newly = [pid for pid in freeze if self._freeze(pid)]
            if newly and limit > 0:
                # a worker that left its job between the read and the stop may be waiting on the call queue
                # (holding its read lock): it goes on at once
                time.sleep(self.settle_s)
                busy = flags()
                for pid in newly:
                    if not busy.get(pid):
                        self._thaw(pid)
            self.state = self._count(mode, idle, limit, live, busy)
            state = dict(self.state)
        self._announce(state)
        return state

    def _plan(self, limit, live, busy, pending=None):
        """(PIDs to freeze, PIDs to thaw). ``pending``: the jobs queued or in flight in the runtime (None: only the
        ones in the workers)."""
        frozen = self.frozen & live
        if not self.freeze:
            return [], sorted(frozen)
        if limit == 0:  # nothing runs: every started worker is frozen, in a job or not
            return sorted(p for p in live - frozen if p in busy), []
        thaw = sorted(p for p in frozen if not busy.get(p))  # idle and frozen: it may hold the call queue's lock
        running = sorted(p for p in live - frozen if busy.get(p))
        held = sorted(p for p in frozen if busy.get(p))
        if len(running) > limit:
            return running[limit:], thaw  # the highest PIDs stop, the lowest keep running
        # work-conserving, but only for a running slot that no waiting job will fill. A waiting job (queued in the
        # runtime, or dispatched and not yet started: between two jobs a worker's flag reads 0) goes to a free
        # worker (started or starting, not in a job; the idle frozen ones are thawed above); the dispatcher sends
        # jobs while fewer than the limit run or are on their way.
        free = sum(1 for p in live if not busy.get(p))
        waiting = 0 if pending is None else max(0, pending - len(running) - len(held))
        n = limit - len(running) - min(free, waiting)
        return [], thaw + held[: max(0, n)]  # the lowest frozen PIDs go on first

    def _freeze(self, pid):
        if pid in self.frozen:
            return False  # never twice
        try:
            ok = bool(self.suspend_fn(pid))
        except Exception:  # noqa: BLE001
            ok = False
        if ok:
            self.frozen.add(pid)
        elif ("freeze", pid) not in self._warned:
            self._warned.add(("freeze", pid))
            self.log(f"{time.strftime('%H:%M')} warning: could not freeze worker {pid}; it keeps running")
        return ok

    def _thaw(self, pid):
        try:
            ok = bool(self.resume_fn(pid))
        except Exception:  # noqa: BLE001
            ok = False
        if ok:
            self.frozen.discard(pid)
        elif ("thaw", pid) not in self._warned:
            self._warned.add(("thaw", pid))
            self.log(f"{time.strftime('%H:%M')} warning: could not thaw worker {pid}; trying again")
        return ok

    def _count(self, mode, idle, limit, live, busy):
        frozen = self.frozen & live
        return dict(mode=mode, idle_s=None if idle is None else round(idle, 1), limit=limit,
                    running=sum(1 for p in live - frozen if busy.get(p)), frozen=len(frozen),
                    held=sum(1 for p in frozen if busy.get(p)),
                    idle_workers=sum(1 for p in live - frozen if p in busy and not busy[p]),
                    starting=sum(1 for p in live if p not in busy),
                    time=time.strftime("%Y-%m-%d %H:%M:%S"), t=time.time())

    def _announce(self, st):
        key = (st["mode"], st["limit"], st["idle_s"] is None)
        if key == self._shown:
            return
        self._shown = key
        hm = time.strftime("%H:%M")
        cap = st["limit"] < (self.workers if st["mode"] == "away" else self.active_workers)
        note = f" (work/WORKERS caps it at {st['limit']})" if cap and st["mode"] != "paused" else ""
        off = " (freezing is off: jobs already running finish)"
        if st["mode"] == "paused":
            msg = (f"{hm} paused ({self.pause_file} exists): no worker runs, {st['frozen']} frozen until it is removed"
                   if self.freeze else f"{hm} paused ({self.pause_file} exists): no new job until it is removed{off}")
        elif st["mode"] == "away":
            msg = f"{hm} away {int(st['idle_s'] // 60)} min: {_plural(st['limit'], 'worker')}{note}"
        else:
            who = "owner active" if st["idle_s"] is not None else "owner active (input time unknown)"
            msg = (f"{hm} {who}: {_plural(st['limit'], 'worker')} running, {st['frozen']} frozen{note}" if self.freeze
                   else f"{hm} {who}: new jobs for {_plural(st['limit'], 'worker')}{note}{off}")
        self.log(msg)

    # ------------------------------------------------------------------------------------ thaw everything
    def release_all(self, gen=None, close=False):
        """Thaw every frozen worker (a pool about to be replaced or shut down, the exit). ``gen``: the pool
        generation from now on (a tick of an older pool does nothing); ``close``: nothing is frozen again."""
        with self._lock:
            if gen is not None:
                self.gen = gen
            if close:
                self.closed = True
            pids = sorted(self.frozen)
            for pid in pids:
                self._thaw(pid)
            self.state = dict(self.state, frozen=len(self.frozen), held=0 if not self.frozen else self.state["held"])
        return pids


# ------------------------------------------------------------------------------------------ workers

_SLOTS = None  # this worker's view of its pool's [pid, in a job, CPU microseconds in jobs] slots
_SLOT = None


def _watch_parent(ppid):
    """Exit this worker when the process that started it is gone (a second guard after the job object)."""
    if os.name != "nt":
        while True:
            time.sleep(10)
            if os.getppid() != ppid:
                os._exit(3)
    import ctypes
    from ctypes import wintypes

    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    k32.OpenProcess.restype = wintypes.HANDLE
    k32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    k32.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
    h = k32.OpenProcess(SYNCHRONIZE, False, ppid)
    if not h:
        return
    while True:
        if k32.WaitForSingleObject(h, 10000) == 0:  # signalled: the parent exited
            os._exit(3)


def _claim_slot(slots, lock):
    """This worker's slot in its pool's shared array: reserved under the lock, published after it (so a worker the
    main process can see never holds the lock)."""
    global _SLOTS, _SLOT
    i = None
    with lock:
        for j in range(0, len(slots), _STRIDE):
            if slots[j] == 0:
                slots[j] = -1
                i = j
                break
    if i is None:
        return None
    slots[i + 1] = 0
    slots[i + 2] = 0
    slots[i] = os.getpid()
    _SLOTS, _SLOT = slots, i
    return i


def _worker_init(ppid, slots=None, lock=None):
    import warnings

    try:
        idle_priority()
    except OSError:
        pass
    warnings.filterwarnings("ignore", category=RuntimeWarning)
    threading.Thread(target=_watch_parent, args=(ppid,), daemon=True).start()
    if slots is not None:
        _claim_slot(slots, lock)


def _run_job(fn, *args):
    """A job on a worker: ``fn(*args)`` with this worker marked "in a job" meanwhile (courtesy mode freezes only
    workers in a job), and the job's CPU time added to the worker's slot (a frozen process accrues none). The call,
    its arguments, its result and its exception are ``fn``'s own."""
    s, i = _SLOTS, _SLOT
    if s is None:
        return fn(*args)
    s[i + 1] = 1
    c0 = time.process_time()
    try:
        return fn(*args)
    finally:
        s[i + 2] += int((time.process_time() - c0) * 1e6)  # only this worker writes its slot
        s[i + 1] = 0


def infrastructure_error(e) -> bool:
    """A failure of the pool itself (a worker lost, a queue handle closed under it), which says nothing about the
    draw: the job runs again and it is never logged as a rejection."""
    return isinstance(e, BrokenProcessPool) or (isinstance(e, OSError) and getattr(e, "winerror", None) == 6)


def draw_failures() -> tuple:
    """The exception types that say a model cannot evaluate a draw: opsim's ``ConvergenceError`` (a solver that does
    not converge at the draw's state), ``validation.spec.EstimatorFailure``, numpy's ``LinAlgError`` and a floating
    point error."""
    import numpy as np

    from opsim.roots import ConvergenceError
    from validation.spec import EstimatorFailure

    return (ConvergenceError, EstimatorFailure, np.linalg.LinAlgError, FloatingPointError)


def estimator_error(e) -> bool:
    """An exception raised inside a job on a worker whose type says the model cannot evaluate the draw
    (``draw_failures``), which rejects the draw as the rule ``error``. Every other exception stops the unit instead
    (resumable after a fix), whether the driver raised it or a job: a ValueError or IndexError from a shape bug, a
    MemoryError under a loaded machine, a ZeroDivisionError, an AssertionError. Such an error must not reject a draw,
    because a rejected attempt is never redone and the draws that survive would depend on the bug (review of
    2026-09-26, finding 7; the list of code-bug types it replaces let those through)."""
    from concurrent.futures.process import _RemoteTraceback

    return (not infrastructure_error(e) and isinstance(getattr(e, "__cause__", None), _RemoteTraceback)
            and isinstance(e, draw_failures()))


class PoolBusy(RuntimeError):
    """Another command's pool holds the work folder's pool lock (``acquire_pool_lock``)."""


def _lock_fd(fd, unlock=False):
    """Lock (or unlock) the first byte of an open file, without waiting: the lock belongs to this handle and the
    system drops it when the process ends, however it ends."""
    if os.name == "nt":
        import msvcrt

        os.lseek(fd, 0, os.SEEK_SET)
        msvcrt.locking(fd, msvcrt.LK_UNLCK if unlock else msvcrt.LK_NBLCK, 1)
    else:
        import fcntl

        fcntl.flock(fd, fcntl.LOCK_UN if unlock else (fcntl.LOCK_EX | fcntl.LOCK_NB))


def pool_owner(work):
    """The recorded holder of the work folder's pool lock ({pid, what, started, argv}), or None."""
    try:
        with open(os.path.join(work, POOL_OWNER), encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return None


def acquire_pool_lock(work, what="", tries=5, wait_s=0.4):
    """The pool lock of the work folder (``work/POOL.lock``): one worker pool at a time, so that the caps (the
    courtesy limits, ``work/WORKERS``, PREREGISTRATION 8's 3 workers beside the sessions, the machine's 6 cores) hold
    for the machine and not per command, and ``work/COURTESY.json`` has one writer (review of 2026-09-26, finding 9).
    Returns the open file descriptor that holds it (``release_pool_lock``); raises ``PoolBusy`` naming the holder
    when another live process holds it. A killed holder's lock is dropped by the system with its handles, so no
    stale lock outlives a crash; a few short retries cover a ``status`` probing the lock at the same moment."""
    os.makedirs(work, exist_ok=True)
    fd = os.open(os.path.join(work, POOL_LOCK), os.O_RDWR | os.O_CREAT, 0o644)
    for i in range(max(1, tries)):
        try:
            _lock_fd(fd)
            break
        except OSError:
            if i == max(1, tries) - 1:
                os.close(fd)
                who = pool_owner(work) or {}
                raise PoolBusy(f"another command runs a worker pool on {work} (pid {who.get('pid', '?')}, "
                               f"{who.get('what') or '?'}, since {who.get('started', '?')}): one pool at a time, so "
                               "that the worker caps hold for the machine. Stop it (Ctrl-C or taskkill /PID <pid>) "
                               "or wait for it to finish, then run this command again.") from None
            time.sleep(wait_s)
    rec = dict(pid=os.getpid(), what=what, started=time.strftime("%Y-%m-%d %H:%M:%S"), argv=sys.argv[1:])
    path = os.path.join(work, POOL_OWNER)
    tmp = f"{path}.{os.getpid()}.tmp"
    try:
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(rec, fh)
        os.replace(tmp, path)
    except OSError:
        pass  # the record is information only; the lock is the file lock
    return fd


def release_pool_lock(fd):
    if fd is None:
        return
    try:
        _lock_fd(fd, unlock=True)
    except OSError:
        pass
    try:
        os.close(fd)
    except OSError:
        pass


def pool_holder(work):
    """The holder of the work folder's pool lock when a live process holds it ({pid, what, started}), else None.
    It probes the lock (takes and drops it at once)."""
    path = os.path.join(work, POOL_LOCK)
    if not os.path.exists(path):
        return None
    try:
        fd = os.open(path, os.O_RDWR)
    except OSError:
        return None
    try:
        _lock_fd(fd)
    except OSError:
        os.close(fd)
        return pool_owner(work) or {}
    release_pool_lock(fd)
    return None


class _Item:
    __slots__ = ("prio", "seq", "fn", "args", "future", "tries")

    def __init__(self, prio, seq, fn, args):
        self.prio, self.seq, self.fn, self.args = prio, seq, fn, args
        self.future = Future()
        self.tries = 0

    def __lt__(self, other):
        return (self.prio, self.seq) < (other.prio, other.seq)


class Runtime:
    """The pool, the priority queue, the dispatcher and the courtesy throttle (see the module docstring). ``map``
    and ``call`` are the runner interface of ``validation.seqval``; they are safe to use from many driver threads.
    ``idle_fn``, ``suspend_fn``, ``resume_fn`` and ``poll_s`` replace the system calls and the poll (tests)."""

    def __init__(self, workers=DEFAULT_WORKERS, log=print, work=WORK, retries=3,
                 active_workers=DEFAULT_ACTIVE_WORKERS, away_after=DEFAULT_AWAY_AFTER, allow_more=False,
                 poll_s=POLL_S, idle_fn=None, suspend_fn=None, resume_fn=None, what=""):
        # one pool per work folder at a time (``acquire_pool_lock``): raises PoolBusy before anything starts
        self._pool_lock = acquire_pool_lock(work, what)
        try:
            self._init(workers, log, work, retries, active_workers, away_after, allow_more, poll_s, idle_fn,
                       suspend_fn, resume_fn)
        except BaseException:
            release_pool_lock(self._pool_lock)
            self._pool_lock = None
            raise

    def _init(self, workers, log, work, retries, active_workers, away_after, allow_more, poll_s, idle_fn, suspend_fn,
              resume_fn):
        single_thread_blas()
        idle_priority()
        self._job = kill_on_close_job()
        # a frozen worker runs no code, not even its parent watch: only the job object ends it with this process,
        # so without one nothing is frozen (injected suspend functions stand for no real process)
        freeze = self._job is not None or suspend_fn is not None
        if not freeze:
            log("warning: no kill-on-close job object, so no worker is frozen (a frozen worker would outlive this "
                "process if it were killed): the courtesy limit holds back new jobs only, and running jobs finish")
        workers = int(workers)
        if workers > MAX_WORKERS and not allow_more:
            log(f"{workers} workers asked; capped at {MAX_WORKERS}, the PC's physical cores (--allow-more exceeds it)")
            workers = MAX_WORKERS
        self.workers = max(1, workers)
        self.log = log
        self.work = work
        self.retries = retries
        self.poll_s = poll_s
        self.courtesy = Courtesy(self.workers, active_workers, away_after, work=work, log=log, idle_fn=idle_fn,
                                 suspend_fn=suspend_fn, resume_fn=resume_fn, freeze=freeze)
        self._heap = []
        self._seq = itertools.count()
        self._cv = threading.Condition()
        self._inflight = 0
        self._stop = False
        self._shut = False
        self._closed = threading.Event()
        self._gen = 0
        self._ended = set()  # generations of sound pools ended by a restart (see _requeue_after_break)
        self._ex, self._slots = self._make_pool()
        self._all_slots = [self._slots]  # every pool's slots: the CPU time in jobs is summed over them
        self._limit_now, self._held = self.courtesy.active_workers, 0
        self._tick_error = None
        self.done_jobs = 0
        self._tick()  # the first limit, before any job
        self._register_exit()
        self._t = threading.Thread(target=self._dispatch, name="dispatcher", daemon=True)
        self._t.start()
        self._throttle_t = threading.Thread(target=self._throttle, name="courtesy", daemon=True)
        self._throttle_t.start()

    def _register_exit(self):
        """The exit hook (``_at_exit``) as a ``threading`` exit hook. concurrent.futures registers its own there
        when it is imported (before this module's code runs), and those hooks run in reverse order, so this one runs
        first; an ``atexit`` hook runs only after concurrent.futures has joined its pools' manager threads, which
        wait for every job in a worker, and a frozen job never finishes. It holds the runtime weakly and does
        nothing after ``shutdown()``."""
        ref = weakref.ref(self)

        def hook():
            rt = ref()
            if rt is not None:
                rt._at_exit()

        try:
            threading._register_atexit(hook)
        except (AttributeError, RuntimeError):  # not CPython, or the interpreter is already exiting
            atexit.register(hook)

    def _make_pool(self):
        """(executor, the workers' shared slots: [pid, in a job, CPU microseconds in jobs] per worker)."""
        import multiprocessing as mp

        ctx = mp.get_context("spawn")
        slots = ctx.RawArray("q", _STRIDE * self.workers)
        ex = ProcessPoolExecutor(max_workers=self.workers, mp_context=ctx, initializer=_worker_init,
                                 initargs=(os.getpid(), slots, ctx.Lock()))
        return ex, slots

    @staticmethod
    def _end_workers(ex):
        """Terminate a pool's worker processes (what CPython does itself to a pool it finds broken); the pool's
        manager thread then fails its jobs with BrokenProcessPool."""
        for p in list((getattr(ex, "_processes", None) or {}).values()):
            try:
                p.terminate()
            except (OSError, ValueError, AttributeError):
                pass

    @staticmethod
    def _pool_pids(ex):
        """The live worker processes of a pool (``ProcessPoolExecutor._processes``, CPython 3.11-3.13)."""
        out = []
        for pid, p in list((getattr(ex, "_processes", None) or {}).items()):
            try:
                if p.is_alive():
                    out.append(pid)
            except (ValueError, AssertionError, OSError):
                pass
        return sorted(out)

    @staticmethod
    def _flags(slots):
        return {int(slots[i]): bool(slots[i + 1]) for i in range(0, len(slots), _STRIDE) if slots[i] > 0}

    @staticmethod
    def _cpu_s(slots):
        """CPU seconds a pool's workers spent inside jobs."""
        return sum(int(slots[i + 2]) for i in range(0, len(slots), _STRIDE)) / 1e6

    def job_cpu_s(self):
        """CPU seconds spent inside jobs, over every pool of this runtime (measured in the workers: a frozen job adds
        none, nor does an idle worker)."""
        with self._cv:
            pools = list(self._all_slots)
        return sum(self._cpu_s(s) for s in pools)

    # ------------------------------------------------------------------------------------ courtesy
    def _pending(self):
        """Jobs queued or in flight (dispatched and not yet done)."""
        with self._cv:
            return len(self._heap) + self._inflight

    def _tick(self):
        for _ in range(5):
            with self._cv:
                gen, ex, slots = self._gen, self._ex, self._slots
            st = self.courtesy.tick(gen, self._pool_pids(ex), functools.partial(self._flags, slots),
                                    pending=self._pending)
            with self._cv:
                # the limit is the mode's, whatever the pool; the held jobs are the polled pool's
                held = st["held"] if gen == self._gen else self._held
                if (st["limit"], held) != (self._limit_now, self._held):
                    self._limit_now, self._held = st["limit"], held
                    self._cv.notify_all()
                if gen == self._gen or self._stop:
                    break
            # the pool was replaced during this poll: the new one is polled at once
        if not self._shut:  # after shutdown the file keeps 'stopped'
            self._write_state(st)
        return st

    def _throttle(self):
        while not self._closed.wait(self.poll_s):
            try:
                self._tick()
            except Exception as e:  # noqa: BLE001 (reported once per kind; the next poll tries again)
                if repr(e) != self._tick_error:
                    self._tick_error = repr(e)
                    self.log(f"{time.strftime('%H:%M')} courtesy poll failed: {e!r}\n{traceback.format_exc()}")

    def _write_state(self, st):
        rec = dict(mode=st["mode"], idle_s=st["idle_s"], limit=st["limit"], running=st["running"],
                   frozen=st["frozen"], held=st["held"], idle_workers=st["idle_workers"], workers=self.workers,
                   active_workers=self.courtesy.active_workers, away_after=self.courtesy.away_after,
                   freezing=self.courtesy.freeze, pid=os.getpid(), time=st["time"], t=st["t"])
        path = os.path.join(self.work, STATE_FILE)
        tmp = f"{path}.{os.getpid()}.tmp"
        try:
            with open(tmp, "w", encoding="utf-8") as fh:
                json.dump(rec, fh)
            os.replace(tmp, path)
        except OSError:
            pass  # a reader holding the file open: the next poll writes it

    def thaw_all(self):
        """Thaw every frozen worker and freeze none again (shutdown, Ctrl-C, exit)."""
        self._closed.set()
        self.courtesy.release_all(close=True)
        with self._cv:
            self._held = 0
            self._cv.notify_all()

    def _at_exit(self):
        """Interpreter exit without ``shutdown()`` (see ``_register_exit``): nothing is dispatched, restarted or
        frozen any more, every frozen worker is thawed, and when jobs are still in flight the workers are ended, so
        that the exit neither hangs on a frozen job nor runs the held jobs at full width after the throttle has
        stopped. Their futures fail with BrokenProcessPool; an abandoned run resumes from its checkpoints."""
        if self._shut:
            return
        with self._cv:
            self._stop = True
            inflight, ex = self._inflight, self._ex
            self._cv.notify_all()
        self.thaw_all()
        if inflight:
            self.log(f"{time.strftime('%H:%M')} exit without shutdown: {_plural(inflight, 'job')} in flight "
                     "dropped and the workers ended (the run resumes from its checkpoints)")
            self._end_workers(ex)

    # ------------------------------------------------------------------------------------ dispatch
    def _dispatch(self):
        while True:
            with self._cv:
                # jobs held by frozen workers do not count against the running ones
                while not self._stop and (not self._heap or self._inflight >= self._limit_now + self._held):
                    self._cv.wait(timeout=5.0)
                if self._stop:
                    return
                item = heapq.heappop(self._heap)
                self._inflight += 1
                gen, ex = self._gen, self._ex
            try:
                fut = ex.submit(_run_job, item.fn, *item.args)
            except (BrokenProcessPool, RuntimeError) as e:
                self._requeue_after_break(item, gen, e)
                continue
            fut.add_done_callback(lambda f, item=item, gen=gen: self._done(item, f, gen))

    def _requeue_after_break(self, item, gen, e):
        with self._cv:
            self._inflight -= 1
            self._restart(gen, e)
            # a job whose sound pool was ended because another job hit WinError 6 was not at fault: no try counts
            if not (gen in self._ended and isinstance(e, BrokenProcessPool)):
                item.tries += 1
            if self._stop or item.tries > self.retries:  # stopping: no new pool will take it
                item.future.set_exception(e)
            else:
                heapq.heappush(self._heap, item)
            self._cv.notify_all()

    def _restart(self, gen, e):
        """Replace a broken pool once (called with the lock held; never while stopping). Its frozen workers are
        thawed first, and then its workers are ended: CPython ends them itself when it finds a pool broken, but a
        ``WinError 6`` on one future leaves the pool whole, and its other jobs would run to the end outside the
        throttle (the new pool's ticks do not see them). Those jobs fail with BrokenProcessPool and run again."""
        if gen != self._gen or self._stop:
            return
        self.log(f"{time.strftime('%H:%M')} the process pool broke ({e!r}); a new pool takes over and the "
                 "interrupted jobs run again")
        old = self._ex
        if not isinstance(e, BrokenProcessPool):  # CPython holds the pool sound: its other jobs are not at fault
            self._ended.add(gen)
        self._gen += 1
        self.courtesy.release_all(gen=self._gen)
        self._held = 0
        self._ex, self._slots = self._make_pool()
        self._all_slots.append(self._slots)
        self._end_workers(old)
        threading.Thread(target=lambda: old.shutdown(wait=False, cancel_futures=True), daemon=True).start()

    def _done(self, item, f, gen):
        # a job cancelled with a replaced pool never ran: it runs again like one of a broken pool
        exc = BrokenProcessPool("cancelled with a replaced pool") if f.cancelled() else f.exception()
        if exc is not None and infrastructure_error(exc):
            self._requeue_after_break(item, gen, exc)
            return
        with self._cv:
            self._inflight -= 1
            self.done_jobs += 1
            self._cv.notify_all()
        if exc is not None:
            item.future.set_exception(exc)
        else:
            item.future.set_result(f.result())

    # ------------------------------------------------------------------------------- runner interface
    def submit(self, fn, *args, prio=0) -> Future:
        item = _Item(prio if isinstance(prio, tuple) else (prio,), next(self._seq), fn, args)
        with self._cv:
            heapq.heappush(self._heap, item)
            self._cv.notify_all()
        return item.future

    def call(self, fn, *args, prio=0):
        return self.submit(fn, *args, prio=prio).result()

    def map(self, jobs, prio=0, on_result=None):
        """Run ``jobs`` [(fn, args)]; ``on_result(i, result)`` in this thread as each finishes; results in order.
        Every job is waited for before the first exception is raised."""
        futs = [self.submit(fn, *args, prio=prio) for fn, args in jobs]
        index = {id(f): i for i, f in enumerate(futs)}
        out = [None] * len(futs)
        first = None
        from concurrent.futures import as_completed

        for f in as_completed(futs):
            i = index[id(f)]
            exc = f.exception()
            if exc is not None:
                first = first or exc
                continue
            out[i] = f.result()
            if on_result is not None:
                try:
                    on_result(i, out[i])
                except BaseException as e:  # noqa: BLE001 (raised after the other jobs finish)
                    first = first or e
        if first is not None:
            raise first
        return out

    def status(self):
        st = self.courtesy.state
        cpu_h = round(self.job_cpu_s() / 3600.0, 2)
        with self._cv:
            return dict(queued=len(self._heap), running=self._inflight, done=self.done_jobs, job_cpu_hours=cpu_h,
                        courtesy=st["mode"], limit=st["limit"], frozen=st["frozen"])

    def shutdown(self):
        """Thaw every frozen worker, stop dispatching and shut the pool down (it waits for the jobs in the
        workers; a run that ends normally has none)."""
        self._shut = True  # the exit hook has nothing left to do
        self.thaw_all()
        with self._cv:
            self._stop = True
            self._cv.notify_all()
            ex = self._ex
        ex.shutdown(wait=True, cancel_futures=True)
        st = self.courtesy.state
        self._write_state(dict(st, mode="stopped", running=0, frozen=len(self.courtesy.frozen), held=0,
                               idle_workers=0, time=time.strftime("%Y-%m-%d %H:%M:%S"), t=time.time()))
        release_pool_lock(getattr(self, "_pool_lock", None))  # the workers are gone: another command may start
        self._pool_lock = None


# ---------------------------------------------------------------------------------------------- units


class Unit:
    """One unit of work: ``fn(rt, prio, log)`` runs in its own driver thread; ``prio`` orders its jobs.
    ``limited``: the unit counts against ``run_units``' ``max_active`` (a development slot's driver does not: every
    slot's driver must be open for the job priorities to give the slot order of PREREGISTRATION 8)."""

    def __init__(self, name, fn, prio, after=None, limited=True):
        self.name, self.fn, self.prio = name, fn, prio
        self.after = after  # a threading.Event to wait for before starting (e.g. a cell's screens)
        self.limited = limited
        self.result = None
        self.error = None


def run_units(rt: Runtime, units, max_active=None, log=print, heartbeat_s=600.0):
    """Run the units' drivers (at most ``max_active`` limited units at a time), with a heartbeat line every
    ``heartbeat_s``. A unit that raises is reported and left for the next run (its checkpoints keep its progress)."""
    import contextlib

    max_active = max_active or (rt.workers + 4)
    sem = threading.Semaphore(max_active)
    T0 = time.time()
    threads = []

    def body(u: Unit):
        if u.after is not None:
            u.after.wait()
        with sem if u.limited else contextlib.nullcontext():
            t = time.time()
            try:
                u.result = u.fn(rt, u.prio, log)
            except BaseException as e:  # noqa: BLE001 (reported; the unit resumes on the next run)
                u.error = e
                kind = "infrastructure" if infrastructure_error(e) else "error"
                log(f"[{u.name}] stopped by an {kind}: {e!r}\n{traceback.format_exc()}")
            finally:
                log(f"[{u.name}] unit finished in {(time.time() - t) / 60:.1f} min")

    for u in units:
        th = threading.Thread(target=body, args=(u,), name=u.name, daemon=True)
        th.start()
        threads.append(th)
    deadline = time.time() + heartbeat_s
    while any(th.is_alive() for th in threads):
        time.sleep(1.0)
        if time.time() >= deadline:
            deadline += heartbeat_s
            alive = sum(th.is_alive() for th in threads)
            st = rt.status()
            log(f"{time.strftime('%H:%M')} heartbeat: {alive} units open, jobs queued {st['queued']}, "
                f"in flight {st['running']}, done {st['done']} ({st['job_cpu_hours']} job CPU-hours), "
                f"courtesy {st['courtesy']} (limit {st['limit']}, {st['frozen']} frozen), "
                f"{(time.time() - T0) / 3600:.2f} h elapsed")
    return units


def job_draw(path, slot, set_seed, stream, attempt):
    """Draw a slot's attempt and write it to ``<path>/task.pkl``: {'status': 'ok'|'redraw'|'error', ...}."""
    import pickle

    from .draws import Redraw, draw_task

    try:
        task = draw_task(slot, set_seed, stream, attempt)
    except Redraw as e:
        return dict(status="redraw", detail=str(e))
    except Exception as e:  # a draw that cannot be simulated is a generator rejection, logged in full
        return dict(status="error", detail=repr(e), trace=traceback.format_exc())
    tmp = os.path.join(path, "task.pkl.tmp")
    with open(tmp, "wb") as fh:
        pickle.dump(task, fh, protocol=pickle.HIGHEST_PROTOCOL)
    os.replace(tmp, os.path.join(path, "task.pkl"))
    return dict(status="ok", faults=[dict(name=f.name, target=f.target, magnitude=f.magnitude, mode=f.mode,
                                          sign=f.sign, t_start=f.t_start, beta=f.beta) for f in task.faults])


def job_f4_validate(path):
    """F4's full validation (``validation.f4.validate_f4``: 200 Monte Carlo draws, single process)."""
    from validation.seqval import _entry

    from .screen import full_validation

    return full_validation(_entry(path).task, 200)


def job_screen_f4(path):
    from validation.seqval import _entry

    from .screen import screen_f4

    return screen_f4(_entry(path).task)


def load_task(path):
    import pickle

    with open(os.path.join(path, "task.pkl"), "rb") as fh:
        return pickle.load(fh)


__all__ = ["Runtime", "Unit", "run_units", "Courtesy", "idle_seconds", "idle_ms_from_ticks", "input_ticks",
           "priority_class", "idle_priority", "in_kill_job", "job_draw", "job_f4_validate", "estimator_error",
           "job_screen_f4", "load_task", "infrastructure_error", "DEFAULT_WORKERS", "MAX_WORKERS",
           "DEFAULT_ACTIVE_WORKERS", "DEFAULT_AWAY_AFTER", "kill_on_close_job", "sys", "SESSION_WORKERS", "PoolBusy",
           "acquire_pool_lock", "release_pool_lock", "pool_holder", "pool_owner"]
