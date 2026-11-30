"""Cell acceptance rates (PREREGISTRATION 6.5): the Asimov screen on 200 public-seed draws per cell, and full
validation on a random subsample of at least 20 screen-passing draws with at least 50 realisations each.

The k-th draw of a cell uses the test set's slot template k mod n of that cell (``draws.accept_slot``), so
the rate is measured on the test distribution of strata, groups and scenarios, with the public seed and the
``accept`` stream (distinct from the development draws). Results are written per draw
(``<work>/accept/<cell>/screen_<k>.json`` and ``full_<k>.json``), so a run can be resumed; ``summarise``
turns them into reports/acceptance.md.
"""

from __future__ import annotations

import json
import os
import time
import traceback
from concurrent.futures import ProcessPoolExecutor, as_completed

import numpy as np

from .cells import PUBLIC_SEED
from .draws import Redraw, accept_slot, draw_task
from .screen import full_validation_retry, jsonable, screen
from .truthfile import atomic_write, read_json


def _write(path, rec):
    atomic_write(path, json.dumps(rec, indent=1))


def cell_dir(work, cell):
    return os.path.join(work, "accept", f"{cell[0]}_{cell[1]}")


def _screen_job(args):
    cell, k, work = args
    path = os.path.join(cell_dir(work, cell), f"screen_{k:03d}.json")
    rec = read_json(path)
    if rec is not None:
        return k, rec
    slot = accept_slot(cell, k)
    rec = dict(k=k, cell=list(cell), stratum=slot.stratum, group=slot.group, archetype=slot.archetype,
               extra=slot.extra)
    T0 = time.perf_counter()
    try:
        task = draw_task(slot, PUBLIC_SEED, "accept", 0)
        rec["faults"] = [dict(name=f.name, target=f.target, magnitude=f.magnitude) for f in task.faults]
        rej, info = screen(task)
        rec.update(passed=not rej, rejections=rej, info=info)
    except Redraw as e:
        rec.update(passed=False, rejections=[("plant", "generator", str(e))])
    except Exception as e:
        rec.update(passed=False, rejections=[("error", "generator", repr(e))], trace=traceback.format_exc())
    rec["seconds"] = time.perf_counter() - T0
    rec = jsonable(rec)
    _write(path, rec)
    return k, rec


def run_screens(cell, work, n=200, workers=11, log=print, k0=0, reverse=False):
    """Legacy (own process pool; the CLI uses ``accept_units`` on the shared scheduler). Screens of draws k0..n-1
    (resumable: a saved screen is not redone). ``reverse``: from n-1 down, so that a second serial process can
    work a range from its far end while the first works it from k0."""
    os.makedirs(cell_dir(work, cell), exist_ok=True)
    out = {}
    ks = range(n - 1, k0 - 1, -1) if reverse else range(k0, n)
    jobs = [(tuple(cell), k, work) for k in ks]
    if workers <= 1:
        for j in jobs:
            k, r = _screen_job(j)
            out[k] = r
        return out
    with ProcessPoolExecutor(max_workers=workers) as ex:
        futs = [ex.submit(_screen_job, j) for j in jobs]
        for i, f in enumerate(as_completed(futs)):
            k, r = f.result()
            out[k] = r
            if (i + 1) % 10 == 0:
                log(f"[{cell}] screens {i + 1}/{n}: passed {sum(v['passed'] for v in out.values())}")
    return out


def subsample(screens, n_sub=20, seed=PUBLIC_SEED):
    passing = sorted(k for k, r in screens.items() if r["passed"])
    rng = np.random.default_rng([int(seed), 6512])
    if len(passing) <= n_sub:
        return passing
    return sorted(rng.choice(passing, size=n_sub, replace=False).tolist())


def _full_job(args):
    cell, work, k, n_real = args
    return k, run_full(cell, work, [k], n_real=n_real, processes=1, log=lambda *a: None)[k]


def run_full(cell, work, ks, n_real=50, processes=None, log=print, workers=None):
    """Legacy (fixed n_real, own process pools; the CLI uses ``accept_units``). Full validation of draws ks.
    F4's validation is single-process, so its draws run in parallel over ``workers`` processes; the other
    families parallelise inside a draw (``processes``)."""
    out = {}
    if workers and workers > 1 and cell[0] == "F4":
        todo = [k for k in ks if read_json(os.path.join(cell_dir(work, cell), f"full_{k:03d}.json")) is None]
        with ProcessPoolExecutor(max_workers=workers) as ex:
            for k, r in ex.map(_full_job, [(tuple(cell), work, k, n_real) for k in todo]):
                log(f"[{cell}] full {k}: accepted {r['accepted']} {r['rejections'][:3]} ({r['seconds']:.0f} s)")
        workers = None
    for k in ks:
        path = os.path.join(cell_dir(work, cell), f"full_{k:03d}.json")
        got = read_json(path)
        if got is not None:
            out[k] = got
            continue
        slot = accept_slot(cell, k)
        T0 = time.perf_counter()
        try:
            task = draw_task(slot, PUBLIC_SEED, "accept", 0)
            rep, rej, ok = full_validation_retry(task, n_real, processes=processes, log=log)
            rec = dict(k=k, accepted=ok, rejections=rej)
            if task.family != "F4":
                rec.update(rates=rep.rates, chi2_red=rep.info.get("chi2_red_median"), timing=rep.timing,
                           label=rep.truth.get("label"))
            else:
                rec.update(passes=rep.passes, truth=rep.truth)
        except Exception as e:
            rec = dict(k=k, accepted=False, rejections=[("error", "validation", repr(e))],
                       trace=traceback.format_exc())
        rec["seconds"] = time.perf_counter() - T0
        rec = jsonable(rec)
        _write(path, rec)
        out[k] = rec
        log(f"[{cell}] full {k}: accepted {rec['accepted']} {rec['rejections'][:3]} ({rec['seconds']:.0f} s)")
    return out


def load(work, cell):
    """The saved screens and full validations of a cell ({k: record}); an unreadable file (torn by a kill before
    the writes were atomic) counts as missing, so its draw is screened or validated again."""
    d = cell_dir(work, cell)
    screens, full = {}, {}
    if os.path.isdir(d):
        for fn in sorted(os.listdir(d)):
            if not (fn.endswith(".json") and fn.startswith(("screen_", "full_"))):
                continue
            r = read_json(os.path.join(d, fn))
            if r is None:
                continue
            (screens if fn.startswith("screen_") else full)[int(r["k"])] = r
    return screens, full


# --------------------------------------------------------------------- the shared pool (generators.scheduler)


def _accept_checkpoint(work, cell, k, log):
    from validation.seqval import open_checkpoint

    return open_checkpoint(os.path.join(work, "checkpoints", "accept", f"{cell[0]}_{cell[1]}", f"k{k:03d}"), log)


def _draw_into(rt, ck, cell, k, prio):
    """The k-th acceptance draw of a cell in checkpoint ``ck`` ({'status', ...} of ``scheduler.job_draw``)."""
    from .scheduler import job_draw

    if ck.has("draw.json"):
        return ck.load_json("draw.json")
    slot = accept_slot(cell, k)
    dr = rt.call(job_draw, ck.path, slot, PUBLIC_SEED, "accept", 0, prio=prio)
    ck.save_json("draw.json", dr)
    return dr


def screen_draw(rt, cell, k, work, prio, log=print):
    """The Asimov screen of acceptance draw k (``screen_<k>.json``, the fields of ``_screen_job``), its jobs on
    the shared pool; F3's screen is ``validation.seqval.f3_screen``, whose stages the full validation reuses."""
    path = os.path.join(cell_dir(work, cell), f"screen_{k:03d}.json")
    rec = read_json(path)
    if rec is not None:
        return rec
    from validation.seqval import f3_screen, job_screen_f12

    from .scheduler import job_screen_f4, load_task

    slot = accept_slot(cell, k)
    rec = dict(k=k, cell=list(cell), stratum=slot.stratum, group=slot.group, archetype=slot.archetype,
               extra=slot.extra)
    T0 = time.perf_counter()
    ck = _accept_checkpoint(work, cell, k, log)
    try:
        dr = _draw_into(rt, ck, cell, k, prio)
        if dr["status"] == "redraw":
            rec.update(passed=False, rejections=[("plant", "generator", dr["detail"])])
        elif dr["status"] == "error":
            rec.update(passed=False, rejections=[("error", "generator", dr["detail"])], trace=dr.get("trace"))
        else:
            task = load_task(ck.path)
            rec["faults"] = [dict(name=f.name, target=f.target, magnitude=f.magnitude) for f in task.faults]
            if task.family == "F3":
                info, rej, _ = f3_screen(rt, ck, task, prio=prio, log=log, tag=f"{cell[0]}/{cell[1]} k{k}")
            elif task.family == "F4":
                rej, info = rt.call(job_screen_f4, ck.path, prio=prio)
            else:
                rej, info = rt.call(job_screen_f12, ck.path, prio=prio)
            rec.update(passed=not rej, rejections=rej, info=info)
            if task.family in RANGE_FAMILIES:
                rec["range_checked"] = True  # these screens include the transmitter-range rule
    except Exception as e:
        from .scheduler import estimator_error

        if not estimator_error(e):  # the pool or the driver's own code: stop the unit (resumable), log no result
            raise
        rec.update(passed=False, rejections=[("error", "generator", repr(e))], trace=traceback.format_exc())
    rec["seconds"] = time.perf_counter() - T0
    rec = jsonable(rec)
    os.makedirs(cell_dir(work, cell), exist_ok=True)
    _write(path, rec)
    log(f"[{cell[0]}/{cell[1]} k{k}] screen {'passed' if rec['passed'] else 'rejected'} {rec['rejections'][:2]} "
        f"({rec['seconds']:.0f} s)")
    return rec


RANGE_FAMILIES = ("F1", "F2", "F3")  # the families whose validity uses the data (F4's labels do not)


def job_range_accept(cell, k):
    """Acceptance draw k of a cell, drawn in the worker (no checkpoint: most rechecked draws are not validated, and
    an F1 G-epa draw pickles to about 10 MB), and the transmitter-range rule at its evaluation samples."""
    from validation.realise import transmitter_range
    from validation.seqval import task_context

    task = draw_task(accept_slot(tuple(cell), k), PUBLIC_SEED, "accept", 0)
    return transmitter_range(task, task_context(task).bins.eval_idx)


def range_recheck(rt, cell, k, work, prio, log=print):
    """The transmitter-range rule (``validation.realise.transmitter_range``, added to the screens on 2026-09-26) on
    a screen that passed before the rule existed: the draw is made again on the pool (``job_range_accept``) and
    ``screen_<k>.json`` records the result (``range_checked``; a draw the rule rejects is then a failed screen, rule
    ``transmitter_range``). Other screens are returned unchanged. A stopped run resumes with the screens not yet
    rechecked."""
    path = os.path.join(cell_dir(work, cell), f"screen_{k:03d}.json")
    rec = read_json(path)
    if rec is None or not rec.get("passed") or rec.get("range_checked") or cell[0] not in RANGE_FAMILIES:
        return rec
    viol = rt.call(job_range_accept, tuple(cell), k, prio=prio)
    rec["range_checked"] = True
    if viol:
        rec.update(passed=False, rejections=[("transmitter_range", "generator", "; ".join(viol))], range=viol,
                   note="passed the screen before the transmitter-range rule existed; rejected by it on recheck")
    _write(path, jsonable(rec))
    log(f"[{cell[0]}/{cell[1]} k{k}] transmitter range: {'rejected ' + str(viol)[:200] if viol else 'inside'}")
    return rec


def full_draw(rt, cell, k, work, prio, log=print, n_max=200, min_n=50):
    """Full validation of acceptance draw k (``full_<k>.json``): the sequential validation of the development
    and test sets, with no decision before ``min_n`` = 50 realisations (PREREGISTRATION 6.5: at least 50 each);
    F4 its 200-draw Monte Carlo."""
    path = os.path.join(cell_dir(work, cell), f"full_{k:03d}.json")
    rec = read_json(path)
    if rec is not None:
        return rec
    from validation.seqval import validate_draw

    from .scheduler import estimator_error, job_f4_validate, load_task

    T0 = time.perf_counter()
    ck = _accept_checkpoint(work, cell, k, log)
    try:
        dr = _draw_into(rt, ck, cell, k, prio)
        if dr["status"] != "ok":
            raise RuntimeError(f"acceptance draw {k} of {cell} did not draw: {dr['detail']}")
        task = load_task(ck.path)
        if task.family == "F4":
            rep, rej, ok = rt.call(job_f4_validate, ck.path, prio=prio)
            rec = dict(k=k, accepted=ok, rejections=rej, passes=rep.passes, truth=rep.truth)
        else:
            rep, stage = validate_draw(rt, ck, task, prio=prio, log=log, min_n=min_n, n_max=n_max,
                                       tag=f"{cell[0]}/{cell[1]} k{k}")
            seq = rep.info.get("sequential", {})
            rec = dict(k=k, accepted=bool(rep.accepted), rejections=[tuple(r) for r in rep.rejections],
                       rates=rep.rates, chi2_red=rep.info.get("chi2_red_median"), timing=rep.timing,
                       label=rep.truth.get("label"), stage=stage, n_real=seq.get("n"), rules=seq.get("rules"),
                       sequential_rates=seq.get("rates"))
    except Exception as e:
        if not estimator_error(e):  # the pool or the driver's own code: stop the unit (resumable), log no result
            raise
        rec = dict(k=k, accepted=False, rejections=[("error", "validation", repr(e))], trace=traceback.format_exc())
    rec["seconds"] = time.perf_counter() - T0
    rec = jsonable(rec)
    _write(path, rec)
    log(f"[{cell[0]}/{cell[1]} k{k}] full: accepted {rec['accepted']} {rec['rejections'][:3]} ({rec['seconds']:.0f} s)")
    return rec


def accept_units(work, screen_cells=(), full_cells=(), n=200, n_sub=20, prio_screen=2, prio_full=1, log=print):
    """Scheduler units: the missing screens of ``screen_cells`` (draws 0..n-1) and the full validations of the
    subsample of ``full_cells``. A cell's full validations wait until its 200 screens exist, because the
    subsample is drawn from every screen-passing draw; screens that passed before the transmitter-range rule
    existed are first rechecked with it (``range_recheck``), so the subsample is drawn from the draws that pass the
    screen as it now stands."""
    import threading

    from .scheduler import Unit

    units = []
    ready = {}
    for ci, cell in enumerate(screen_cells):
        cell = tuple(cell)
        todo = [k for k in range(n) if read_json(os.path.join(cell_dir(work, cell), f"screen_{k:03d}.json")) is None]
        ev = threading.Event()
        ready[cell] = ev
        left = [len(todo)]
        lock = threading.Lock()
        if not todo:
            ev.set()
        for k in todo:
            def fn(rt, prio, log, cell=cell, k=k, ev=ev, left=left, lock=lock):
                try:
                    return screen_draw(rt, cell, k, work, prio, log)
                finally:
                    with lock:
                        left[0] -= 1
                        if left[0] == 0:
                            ev.set()

            units.append(Unit(f"screen {cell[0]}/{cell[1]} k{k}", fn, (prio_screen, ci, k)))
    for ci, cell in enumerate(full_cells):
        cell = tuple(cell)
        ev = ready.get(cell)
        if ev is None:  # the screens must exist already: say so now rather than inside the run
            screens, _ = load(work, cell)
            if len(screens) < n:
                raise RuntimeError(f"{cell}: {len(screens)} of {n} screens; run them first (accept-screen)")

        # one unit per cell: it waits for the screens, rechecks the old passing screens with the transmitter-range
        # rule, draws the subsample and runs its full validations (4 driver threads)
        def after_screens(rt, prio, log, cell=cell, ci=ci):
            from concurrent.futures import ThreadPoolExecutor

            screens, _ = load(work, cell)
            if len(screens) < n:
                raise RuntimeError(f"{cell}: {len(screens)} of {n} screens; run them first (accept-screen)")
            todo = sorted(k for k, r in screens.items() if r.get("passed") and not r.get("range_checked")
                          and cell[0] in RANGE_FAMILIES)
            if todo:
                log(f"[{cell[0]}/{cell[1]}] transmitter-range rule on {len(todo)} screens that passed before it")
                with ThreadPoolExecutor(max_workers=8) as tp:
                    list(tp.map(lambda kk: range_recheck(rt, cell, kk, work, (prio_full, ci, kk), log), todo))
                screens, _ = load(work, cell)
            ks = subsample(screens, n_sub)
            log(f"[{cell[0]}/{cell[1]}] screens done; full validation of the subsample {ks}")

            def one(kk):
                return full_draw(rt, cell, kk, work, (prio_full, ci, kk), log)

            with ThreadPoolExecutor(max_workers=4) as tp:
                return list(tp.map(one, ks))

        units.append(Unit(f"full {cell[0]}/{cell[1]}", after_screens, (prio_full, ci), after=ev))
    return units


__all__ = ["run_screens", "run_full", "subsample", "load", "cell_dir", "screen_draw", "full_draw",
           "accept_units", "range_recheck", "job_range_accept", "RANGE_FAMILIES"]
