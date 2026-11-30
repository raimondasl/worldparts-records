"""Command line: ``uv run python -m generators <command>``.

    dev            generate the development set (resumable): every open slot's screen and realisation 1 first,
                   then the full validations in slot order (PREREGISTRATION 8; sealed appendix A6.15)
    test --seed S  generate the test set from the beacon seed S (after freeze-1)
    accept-screen  Asimov screens of 200 acceptance draws of a cell
    accept-full    full validation of a random subsample of screen-passing draws of a cell
    run            any of the above together on one pool (development first)
    status         progress per slot, from the files (no process needs to be watched)
    public-updates what the public repository must commit (realisation-1 bundles, truth files, hashes)
    regen-check    the freeze-0b regeneration check of the freeze-0a tasks, in a scratch folder; with --install it
                   then replaces the freeze-0a truth and meta files that differ (the old ones kept)
    rewrite-texts  rewrite task.md and task.json of the existing bundles from their draws with the current writers
                   (and an accepted task's truth.json key names and meta.json datasheet answers); no validation, no
                   pool; every other bundle file must be byte-identical (sealed appendix A6.17)
    supersede      reopen an accepted task whose draw or truth a logged fix changed (bundles, truth, meta and
                   checkpoint set aside; the next 'dev' run validates the attempt again; sealed appendix A6.18)
    record-screen-order  log when each accepted task's draw passed the screen, where no event records it
    verify-rows    recompute checkpointed realisation rows with the current code and compare them bit for bit
    migrate-checkpoints  restamp verified checkpoints with the current content hash ('migrated' record)
    profile        per-fit timings of one estimator on one draw
    report-accept  write reports/acceptance.md
    report-dev     write reports/dev-validity.md and reports/bundles-dev.sha256

Every generation command runs on one pool of worker processes (``generators.scheduler``: ``--workers``, default
3, the most PREREGISTRATION 8 allows validation while the Stage 0 sessions run; more only with ``--no-sessions``,
and at most 6 without ``--allow-more``; idle priority, no nested pools) in courtesy mode: while the owner uses the
PC ``--active-workers`` run (default 1) and the others are frozen; after ``--away-after`` seconds without keyboard
or mouse input (default 600) all run. Only one command's pool runs at a time: a second one refuses to start while
another holds the work folder's pool lock (``work/POOL.lock``). It validates with the sequential rule of
PREREGISTRATION 6.5 (``validation.seqval``) and checkpoints its progress under ``work/checkpoints``: run the same
command again to resume after a stop. ``work/PAUSE`` freezes every worker, ``work/WORKERS`` caps the running ones,
and ``work/COURTESY.json`` (shown by ``status``) holds the mode.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
import warnings

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUNDLES = os.environ.get("WPBENCH_OPS_BUNDLES", os.path.join(os.path.dirname(HERE), "opsbench-bundles"))
TRUTH = os.environ.get("WPBENCH_OPS_TRUTH", os.path.join(HERE, "truth"))
WORK = os.path.join(HERE, "work")
REPORTS = os.path.join(HERE, "reports")


def guard_worktree(args):
    """A linked git worktree (its ``.git`` is a file) placed beside the main checkout resolves the default bundle
    pool ``../opsbench-bundles`` to the main checkout's real pool. Refuse any command that may write there unless
    ``WPBENCH_OPS_BUNDLES`` names the pool explicitly (``status`` and dry runs only read). The main checkout, whose
    ``.git`` is a folder, is not affected."""
    if not os.path.isfile(os.path.join(HERE, ".git")) or "WPBENCH_OPS_BUNDLES" in os.environ:
        return
    if args.cmd == "status" or getattr(args, "dry_run", False):
        return
    raise SystemExit(f"{HERE} is a linked git worktree: its default bundle pool {BUNDLES} is the main checkout's. "
                     "Set WPBENCH_OPS_BUNDLES to the pool this command may write.")


def _cell(s):
    fam, gen = s.split("/")
    return (fam, gen)


def detach_stdin():
    """Windows: clear this process's standard-input handle before any process pool is made (a mitigation of
    a suspected cause, not a proven one). Pool workers in this project's long runs sometimes failed at their
    first ``call_queue.get`` with WinError 6 (the handle is invalid) on the queue's semaphore. A spawned worker
    receives the parent's standard-handle values without the handles (multiprocessing does not inherit them); if
    the parent's stdin value equals the handle just duplicated into the worker for that semaphore, the worker
    can take it for its stdin, and ``multiprocessing.util._close_stdin`` closes it at start-up. With no stdin
    handle the workers start with ``sys.stdin = None``. A stress test of 150 small pools did not fail with or
    without this, so the actual safeguard is ``screen.full_validation_retry``."""
    if os.name == "nt":
        import ctypes

        ctypes.windll.kernel32.SetStdHandle(-10, None)  # STD_INPUT_HANDLE
        sys.stdin = None


def _pool_args(sp):
    sp.add_argument("--workers", type=int, default=None,
                    help="worker processes of the one shared pool (default 3: PREREGISTRATION 8 allows validation 3 "
                         "while the Stage 0 sessions run; more only with --no-sessions, at most 6 without "
                         "--allow-more); all run while the owner is away, work/WORKERS caps them live")
    sp.add_argument("--no-sessions", action="store_true",
                    help="no Stage 0 session runs while this command runs: allows more than 3 workers (at most 6)")
    sp.add_argument("--allow-more", action="store_true",
                    help="allow more than 6 workers (the PC has 6 physical cores; it froze under 10)")
    sp.add_argument("--active-workers", type=int, default=None,
                    help="workers that run while the owner uses the PC (default 1; the others are frozen)")
    sp.add_argument("--away-after", type=float, default=None,
                    help="seconds without keyboard or mouse input after which every worker runs (default 600)")
    sp.add_argument("--max-active", type=int, default=None, help="driver units open at once (default 2 x workers)")
    sp.add_argument("--n-max", type=int, default=200, help="realisation cap of the sequential rule (200)")


def pool_workers(args, log):
    """The pool's worker count: ``--workers``, default ``SESSION_WORKERS`` (3). More than 3 only with
    ``--no-sessions``: validation runs beside the Stage 0 sessions with at most 3 worker processes (PREREGISTRATION 8,
    FREEZES.md; review of 2026-09-26, finding 3). ``Runtime`` caps it at 6 without ``--allow-more``."""
    from .scheduler import SESSION_WORKERS

    workers = args.workers or SESSION_WORKERS
    if workers > SESSION_WORKERS and not getattr(args, "no_sessions", False):
        log(f"{workers} workers asked; capped at {SESSION_WORKERS}: validation beside the Stage 0 sessions uses at "
            f"most {SESSION_WORKERS} worker processes (PREREGISTRATION 8); --no-sessions allows more when none runs.")
        workers = SESSION_WORKERS
    return workers


def _runtime(args, log, what):
    """The one pool of a command, in courtesy mode (``generators.scheduler.Runtime``); it holds the work folder's
    pool lock, so no other command's pool runs beside it."""
    from .scheduler import DEFAULT_ACTIVE_WORKERS, DEFAULT_AWAY_AFTER, Runtime

    active = DEFAULT_ACTIVE_WORKERS if args.active_workers is None else args.active_workers
    away = DEFAULT_AWAY_AFTER if args.away_after is None else args.away_after
    rt = Runtime(workers=pool_workers(args, log), log=log, work=WORK, active_workers=active, away_after=away,
                 allow_more=args.allow_more, what=f"generators {args.cmd}: {what}")
    workers = rt.workers
    pause = "freezes every worker" if rt.courtesy.freeze else "no new jobs; freezing is off"
    log(f"{time.strftime('%Y-%m-%d %H:%M')} {what} on {workers} workers (idle priority; courtesy: "
        f"{rt.courtesy.active_workers} running while the PC is in use, all {workers} after {away / 60:g} min "
        f"without input); pause ({pause}): create {os.path.join(WORK, 'PAUSE')}; fewer workers: "
        f"write a number to {os.path.join(WORK, 'WORKERS')}; state: {os.path.join(WORK, 'COURTESY.json')}")
    return rt


def _with_runtime(args, log, what, fn):
    """``fn(rt)`` on a command's pool; Ctrl-C stops everything at once (checkpoints keep the progress)."""
    rt = _runtime(args, log, what)
    try:
        return fn(rt)
    except KeyboardInterrupt:
        rt.thaw_all()  # os._exit skips atexit: no worker may stay frozen
        log("interrupted; the job object stops every worker with this process")
        os._exit(130)
    finally:
        rt.shutdown()


def _run(units, args, log, rt=None):
    """Run scheduler units on one pool; Ctrl-C stops everything at once (checkpoints keep the progress)."""
    from .scheduler import run_units

    def go(rt):
        run_units(rt, units, max_active=args.max_active or 2 * rt.workers, log=log)

    _with_runtime(args, log, f"{len(units)} units", go)
    bad = [u for u in units if u.error is not None]
    log(f"{time.strftime('%Y-%m-%d %H:%M')} done: {len(units) - len(bad)} of {len(units)} units finished"
        + (f"; stopped: {[u.name for u in bad]} (run the same command again to resume)" if bad else ""))
    return 1 if bad else 0


def _cells(values):
    out = []
    for v in values or []:
        for c in v.split(","):
            c = c.strip()
            if c:
                out.append(_cell(c))
    return out


def main(argv=None):
    detach_stdin()
    warnings.filterwarnings("ignore", category=RuntimeWarning)
    p = argparse.ArgumentParser(prog="generators")
    sub = p.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("dev", help="generate the development set (resumable): screens and realisation 1 of every "
                                   "open slot first, then the full validations in slot order")
    d.add_argument("--only", nargs="*")
    d.add_argument("--max-draws", type=int, default=100, help="redraw limit per cell (PREREGISTRATION 8: 100)")
    _pool_args(d)
    t = sub.add_parser("test", help="generate the test set from the beacon seed (after freeze-1)")
    t.add_argument("--seed", required=True)
    t.add_argument("--max-draws", type=int, default=100, help="redraw limit per cell (PREREGISTRATION 6.5: 100)")
    _pool_args(t)
    a = sub.add_parser("accept-screen", help="Asimov screens of a cell's 200 acceptance draws (resumable)")
    a.add_argument("--cell", required=True, action="append", help="F3/G-ind; repeat or comma-separate")
    a.add_argument("--n", type=int, default=200)
    _pool_args(a)
    f = sub.add_parser("accept-full", help="full validation of a cell's subsample of screen-passing draws")
    f.add_argument("--cell", required=True, action="append", help="F1/G-ind; repeat or comma-separate")
    f.add_argument("--n-sub", type=int, default=20)
    f.add_argument("--n", type=int, default=200)
    _pool_args(f)
    r = sub.add_parser("run", help="everything on one pool: the development set first, then acceptance work")
    r.add_argument("--dev", action="store_true", help="the development set (highest priority)")
    r.add_argument("--only", nargs="*", help="development slots only these")
    r.add_argument("--accept-screen", action="append", default=[], help="cells whose missing screens to run")
    r.add_argument("--accept-full", action="append", default=[], help="cells whose subsample to validate")
    r.add_argument("--n-sub", type=int, default=20)
    r.add_argument("--n", type=int, default=200)
    _pool_args(r)
    sub.add_parser("status", help="progress of the development set and the acceptance runs, from the files")
    pu = sub.add_parser("public-updates", help="what the public repository must commit, from the files on disk")
    pu.add_argument("--set", default="dev")
    pu.add_argument("--public", default=None, help="the public benchmarks/operations folder (read only)")
    pu.add_argument("--write", default=None, help="also write the listing, truth-<set>.sha256 and "
                                                  "private-content.sha256 into this folder")
    rc = sub.add_parser("regen-check", help="freeze-0b regeneration check of the freeze-0a tasks (scratch folder)")
    rc.add_argument("--tasks", nargs="*", default=None, help="default: ops-f1-003 ops-f4-001 ops-f4-002 ops-f4-003")
    rc.add_argument("--out", default=None, help="scratch folder (default work/regen/<date>)")
    rc.add_argument("--bundles-only", action="store_true", help="write and compare the bundles only (no validation)")
    rc.add_argument("--recompute", action="store_true",
                    help="validate a task whose checkpoint carries another content hash from scratch (costly)")
    rc.add_argument("--estimate", action="store_true", help="print the estimated cost and stop")
    rc.add_argument("--install", action="store_true",
                    help="after a full check with every bundle byte-identical and no rejection, replace each "
                         "differing truth and meta file (the old one kept in truth/<set>_superseded/freeze-0a/) and "
                         "print each difference with its cause for FREEZES.md; records the freeze-0a tasks' screen "
                         "order first (record-screen-order)")
    _pool_args(rc)
    rw = sub.add_parser("rewrite-texts",
                        help="rewrite task.md and task.json of the existing bundles from their draws with the current "
                             "writers, and an accepted task's truth.json key names and meta.json datasheet answers "
                             "(no validation, no pool; data files must stay byte-identical)")
    rw.add_argument("--set", default="dev")
    rw.add_argument("--only", nargs="*", help="these task ids only")
    rw.add_argument("--bundles", default=None, help=f"bundle folder (default {BUNDLES})")
    rw.add_argument("--truth", default=None, help=f"truth folder (default {TRUTH})")
    rw.add_argument("--work", default=None,
                    help=f"work folder whose attempt logs name the bundles and whose pool lock is held "
                         f"(default {WORK})")
    rw.add_argument("--checkpoints", default=None,
                    help="checkpoint folder the draws are read from, read only (default <work>/checkpoints)")
    rw.add_argument("--draw-missing", action="store_true",
                    help="draw a task that has no checkpoint again in this process (the F4 tasks of freeze-0a)")
    rw.add_argument("--dry-run", action="store_true", help="list what would change; write nothing")
    rw.add_argument("--out", default=None, help="report folder (default <work>/rewrite/<date>)")
    sp = sub.add_parser("supersede",
                        help="reopen an accepted task whose draw or truth a logged fix changed: its bundles, truth, "
                             "meta and checkpoint are set aside and the next 'dev' run validates the attempt again")
    sp.add_argument("--set", default="dev")
    sp.add_argument("--task", required=True)
    sp.add_argument("--why", required=True, help="the logged fix (FREEZES.md, sealed appendix)")
    sp.add_argument("--tag", required=True, help="folder name of the superseded files, e.g. fix-2a")
    sp.add_argument("--dry-run", action="store_true", help="print what would move; move nothing")
    so = sub.add_parser("record-screen-order",
                        help="log a screen_passed event for each accepted task that has none (the freeze-0a tasks), "
                             "so the slot order never depends on a file's modification time")
    so.add_argument("--set", default="dev")
    vr = sub.add_parser("verify-rows", help="recompute checkpointed rows with the current code, bit for bit")
    vr.add_argument("--checkpoints", nargs="+", required=True,
                    help="checkpoint directories relative to work/ (checkpoints/dev/ops-f1-001/a001)")
    vr.add_argument("--k", type=int, default=1, help="the realisation to recompute (1)")
    vr.add_argument("--out", default=None, help="verification file (default work/freeze/verify-rows-<date>.json)")
    _pool_args(vr)
    mc = sub.add_parser("migrate-checkpoints", help="restamp verified checkpoints with the current content hash")
    mc.add_argument("--verification", required=True, help="a verify-rows file with every row identical")
    mc.add_argument("--why", required=True)
    mc.add_argument("--dry-run", action="store_true")
    pf = sub.add_parser("profile", help="per-fit timings of one estimator on one draw (generators.profiling)")
    pf.add_argument("--task", required=True)
    pf.add_argument("--est", required=True)
    pf.add_argument("--attempt", type=int, default=0)
    pf.add_argument("--out", default=os.path.join(REPORTS, "timing"))
    pf.add_argument("--cprofile", type=int, default=0)
    sub.add_parser("report-accept")
    sub.add_parser("report-dev")
    args = p.parse_args(argv)
    guard_worktree(args)

    def log(*a):
        print(*a, flush=True)

    from .scheduler import PoolBusy

    try:
        return _main(args, log)
    except PoolBusy as e:  # another command's pool runs on the work folder: nothing was started
        log(f"{time.strftime('%Y-%m-%d %H:%M')} not started: {e}")
        return 2


def _main(args, log):
    if args.cmd in ("dev", "test", "accept-screen", "accept-full", "run", "regen-check", "verify-rows"):
        from .devset import run_content_hash

        run_content_hash()  # the code this process runs, fixed before any unit or worker starts
    if args.cmd in ("dev", "test", "accept-screen", "accept-full", "run"):
        from .accept import accept_units
        from .cells import PUBLIC_SEED
        from .devset import set_units

        units = []
        if args.cmd == "dev" or (args.cmd == "run" and args.dev):
            units += set_units("dev", PUBLIC_SEED, BUNDLES, TRUTH, WORK, n_max=args.n_max,
                               only=getattr(args, "only", None), max_draws=getattr(args, "max_draws", 100),
                               prio_class=0)
        if args.cmd == "test":
            units += set_units("test", args.seed, BUNDLES, TRUTH, WORK, n_max=args.n_max,
                               max_draws=args.max_draws, prio_class=0)
        screens = _cells(args.cell) if args.cmd == "accept-screen" else _cells(getattr(args, "accept_screen", []))
        fulls = _cells(args.cell) if args.cmd == "accept-full" else _cells(getattr(args, "accept_full", []))
        if screens or fulls:
            units += accept_units(WORK, screen_cells=screens, full_cells=fulls, n=args.n,
                                  n_sub=getattr(args, "n_sub", 20), log=log)
        if not units:
            log("nothing to run")
            return 0
        return _run(units, args, log)
    if args.cmd == "status":
        from .status import status

        log(status(WORK, TRUTH, bundles_root=BUNDLES))
    elif args.cmd == "public-updates":
        from .freeze import PUBLIC, public_updates

        text, files = public_updates(args.set, WORK, TRUTH, BUNDLES, public_dir=args.public or PUBLIC)
        log(text)
        if args.write:
            os.makedirs(args.write, exist_ok=True)
            files = dict(files, **{"public-updates.md": text + "\n"})
            for name, content in files.items():
                with open(os.path.join(args.write, name), "w", encoding="utf-8", newline="\n") as fh:
                    fh.write(content)
            log(f"written: {', '.join(sorted(files))} in {args.write}")
    elif args.cmd == "rewrite-texts":
        from .regen import rewrite_texts

        bundles, truth, work = args.bundles or BUNDLES, args.truth or TRUTH, args.work or WORK
        same = lambda a, b: os.path.normcase(os.path.abspath(a)) == os.path.normcase(os.path.abspath(b))  # noqa: E731
        if (same(bundles, BUNDLES) or same(truth, TRUTH)) and not same(work, WORK):
            log(f"the real bundles or truth are rewritten only with the real work folder {WORK}: its attempt logs name "
                "the bundles, and its pool lock keeps any generation out while the files change")
            return 2
        rep, text = rewrite_texts(args.set, bundles_root=bundles, truth_root=truth, work_root=work,
                                  checkpoints=args.checkpoints, only=args.only, dry_run=args.dry_run,
                                  draw_missing=args.draw_missing, log=log)
        log(text)
        out = args.out or os.path.join(work, "rewrite", time.strftime("%Y%m%d-%H%M"))
        os.makedirs(out, exist_ok=True)
        with open(os.path.join(out, "rewrite-report.json"), "w", encoding="utf-8", newline="\n") as fh:
            json.dump(rep, fh, indent=1, default=str)
        with open(os.path.join(out, "rewrite-report.md"), "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
        log(f"report: {os.path.join(out, 'rewrite-report.md')}")
        return 1 if any(r["state"] == "refused" for r in rep["results"]) else 0
    elif args.cmd == "supersede":
        from .regen import supersede_task

        rec = supersede_task(args.set, args.task, bundles_root=BUNDLES, truth_root=TRUTH, work_root=WORK, why=args.why,
                             tag=args.tag, dry_run=args.dry_run, log=log)
        log(json.dumps(rec, indent=1))
    elif args.cmd == "record-screen-order":
        from .cells import PUBLIC_SEED
        from .devset import record_screen_order

        done = record_screen_order(args.set, PUBLIC_SEED, WORK, TRUTH, log=log)
        log(f"recorded {len(done)} screen_passed events" + ("" if done else " (every accepted task has one)"))
    elif args.cmd == "regen-check":
        from .regen import FREEZE_0A, estimate, install_check, install_regenerated, regen_check

        tasks = tuple(args.tasks) if args.tasks else FREEZE_0A
        est = estimate(tasks, TRUTH, WORK, recompute=args.recompute, bundles_only=args.bundles_only)
        total = sum(v[0] for v in est.values())
        log(f"regen-check of {', '.join(tasks)}: estimated {total / 3600:.2f} CPU-hours "
            f"({'; '.join(f'{t} {v[0] / 60:.0f} min: {v[1]}' for t, v in est.items())})")
        if args.estimate:
            return 0
        if args.install and args.bundles_only:
            log("--install needs the full check (truth and meta files): drop --bundles-only")
            return 2
        out = args.out or os.path.join(WORK, "regen", time.strftime("%Y%m%d-%H%M"))

        def go(rt):
            if args.install:  # before any file is replaced: the slot order must not follow a modification time
                from .cells import PUBLIC_SEED
                from .devset import record_screen_order

                record_screen_order("dev", PUBLIC_SEED, WORK, TRUTH, log=log)
            rep, text = regen_check(rt, tasks, out_root=out, truth_root=TRUTH, work_root=WORK, bundles_root=BUNDLES,
                                    n_max=args.n_max, bundles_only=args.bundles_only, recompute=args.recompute,
                                    log=log)
            log(text)
            log(f"report: {os.path.join(out, 'regen-report.json')}")
            if args.install:  # inside the pool lock: no generation runs while the files are replaced
                why = install_check(rep)
                if why:
                    log("not installed: " + "; ".join(why))
                    return 1
                rec, listing = install_regenerated(rep, out, TRUTH, log=log)
                log(listing)
                log(f"installed {rec['installed']} files; the listing for FREEZES.md: "
                    f"{os.path.join(out, rec['listing'])}"
                    + (f"; {len(rec['unexplained'])} differences have no known cause" if rec["unexplained"] else ""))
                return 1 if rec["unexplained"] else 0
            return 0

        return _with_runtime(args, log, f"regen-check of {len(tasks)} tasks", go)
    elif args.cmd == "verify-rows":
        from .freeze import verify_rows

        paths = [c if os.path.isabs(c) else os.path.join(WORK, c) for c in args.checkpoints]
        out = args.out or os.path.join(WORK, "freeze", f"verify-rows-{time.strftime('%Y%m%d-%H%M')}.json")

        def go(rt):
            return verify_rows(rt, paths, k=args.k, work_root=WORK, log=log)

        rec = _with_runtime(args, log, f"verify-rows of {len(paths)} checkpoints", go)
        rec["file"] = os.path.relpath(out, HERE).replace(os.sep, "/")
        os.makedirs(os.path.dirname(out), exist_ok=True)
        with open(out, "w", encoding="utf-8", newline="\n") as fh:
            json.dump(rec, fh, indent=1)
        log(f"verify-rows: {rec['rows']} rows, all identical: {rec['all_identical']} ({out})")
        return 0 if rec["all_identical"] else 1
    elif args.cmd == "migrate-checkpoints":
        from .freeze import migrate

        with open(args.verification, encoding="utf-8") as fh:
            ver = json.load(fh)
        done = migrate(WORK, ver, args.why, log=log, dry_run=args.dry_run)
        log(f"migrated {len(done)} checkpoints" + (" (dry run)" if args.dry_run else ""))
    elif args.cmd == "profile":
        from .profiling import run

        res = run(args.task, args.est, args.out, attempt=args.attempt, cprofile=args.cprofile)
        log({k: v for k, v in res.items() if not k.startswith("cprofile")})
    elif args.cmd == "report-accept":
        from .reports import acceptance_md

        notes_path = os.path.join(REPORTS, "acceptance-notes.md")
        notes = open(notes_path, encoding="utf-8").read() if os.path.exists(notes_path) else None
        os.makedirs(REPORTS, exist_ok=True)
        acceptance_md(WORK, os.path.join(REPORTS, "acceptance.md"), notes=notes)
    elif args.cmd == "report-dev":
        from .reports import dev_validity_md, manifest

        os.makedirs(REPORTS, exist_ok=True)
        notes_path = os.path.join(REPORTS, "dev-notes.md")
        notes = open(notes_path, encoding="utf-8").read() if os.path.exists(notes_path) else None
        dev_validity_md(TRUTH, WORK, BUNDLES, os.path.join(REPORTS, "dev-validity.md"), notes=notes)
        n = manifest(BUNDLES, "dev", os.path.join(REPORTS, "bundles-dev.sha256"))
        log(f"manifest: {n} files")
    return 0


if __name__ == "__main__":
    sys.exit(main())
