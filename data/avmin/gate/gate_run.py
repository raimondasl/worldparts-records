"""The original admission gate on AV-min's census draws (DEVELOPMENT ONLY; not a reported result).

Runs the admission gate of worldparts-opsbench, unchanged and imported from the pinned worktree on PYTHONPATH
(validation.seqval, the F3 path of generators.devset: ``screen_draw`` then ``validate_screened``), on census F3/G-ind
draws k 13000-13999. The draw is made exactly as research/avmin_calibrate.py ``draw_new`` makes it for AV-min:
``generators.mutation.census_slot(("F3", "G-ind"), k)`` and ``generators.draws.draw_task(slot, PUBLIC_SEED, "census",
attempt)`` for attempt 0..9 until no Redraw, pickled at once. Never the generators command line, never the test
stream, never census k < 10000 (avmin_harness.check_k).

Every stage first proves it has the task AV-min saw (``identity checks``): the fresh pickle's sha256 equals AV-min's
truth pickle (D:/worldparts-data/avmin/calib/draws/k<k>.pkl); r1 rendered with the harness's own writer
(avmin_harness.render_pickle) has, file by file, the sha256 that AV-min's decision.json recorded as it read its
bundle (``bundle_sha256``); the gold equals AV-min's. Any mismatch stops the run (exit 3) before any fit.

Stages (--stage):
  verify  the identity checks and the screen's first stage only (seqval.job_f3_setup: the oracle's input-noise term
          and the truth hypothesis' Asimov fit), plus --verify-fits single fits for timing (not saved). Cheap.
  tol     the identity checks, the Asimov screen (seqval.f3_screen: setup, every single's Asimov fit, the labels,
          the identified truth's exact 95 % magnitude profile and the W rule; the same checkpoint files the full
          gate reads), then the oracle's Monte Carlo on realisations 1..--n-tol (default N_TOL = 50, the
          pre-registered minimum for SD), then validate.f3_aggregate with the oracle only: tol = max(3 SD, floor)
          with the key rules of keys.key_statistics (W, range rule, tolerance-information rule). A screen rejection
          ends the stage: the gate would not admit the draw, so it has no tolerance.
  full    the identity checks and the full gate of the development and test sets: devset.screen_draw, then
          devset.validate_screened (seqval.validate_draw, min_n 25, n_max 200: references' Asimov fits, R-a, R-b,
          R2 lazily, naive, the validity rules, R2 on r1..r3 of an accepted draw). With --seed-from <tol run> that
          run's checkpoint is copied first (after waiting for its DONE.json), so the screen and the oracle's rows
          1..n_tol are replayed, not recomputed (seqval's resume design); a replay check then recomputes
          realisation 1 as one job of every estimator the gate started and compares it with the stored rows.

Jobs run in this one process (seqval.LocalRunner, wrapped so that a job's numerical failure is classified as a
pool worker's would be: scheduler.estimator_error), at idle priority with BLAS on one thread. Nothing is written
into the worktree: the deadband disk cache goes to D:/worldparts-data/avmin/gate/_cache (seeded, when absent, by
copying the same-hash file of the main checkout; the hash covers the code and numpy), temporary files to <run>/tmp,
and the working directory is <run>.

Outputs, all under D:/worldparts-data/avmin/gate/<run>/:
  run.json        argv, stage, code (worktree, git commit, dirty files, seqval content hash, libraries), seeds
  draw/           k<k>.pkl and draw.json (slot, attempt, redraws, seeds, faults, pickle sha256)
  bundle/         r1 rendered by avmin_harness.render_pickle, gold.json, scope.json, provenance.json
  checks.json     the identity checks
  checkpoint/     the seqval checkpoint (task.pkl, meta.json, f3_*.pkl, asimov_*.pkl, realisations.jsonl, ...)
  gate.log        the log; status.json the latest state (rewritten after every job)
  summary.json    the result, with CPU per job kind; summary.md a short reading
  DONE.json       written last on success; FAILED.json on an unexpected error

Usage (PY=D:/worldparts-data/mutation/venv-branch/Scripts/python.exe; PYTHONPATH=<pinned worktree>; cwd any):
  $PY -P gate_run.py --stage verify --k 13104 --run verify-20261010-k13104
  $PY -P gate_run.py --stage tol    --k 13104 --run tol-20261010-k13104
  $PY -P gate_run.py --stage full   --k 13104 --run full-20261010-k13104 --seed-from tol-20261010-k13104
"""

from __future__ import annotations

import os

for _v in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):  # before numpy is imported
    os.environ.setdefault(_v, "1")
os.environ.setdefault("PYTHONDONTWRITEBYTECODE", "1")

import argparse  # noqa: E402
import hashlib  # noqa: E402
import json  # noqa: E402
import math  # noqa: E402
import pickle  # noqa: E402
import shutil  # noqa: E402
import subprocess  # noqa: E402
import sys  # noqa: E402

sys.dont_write_bytecode = True
import tempfile  # noqa: E402
import time  # noqa: E402
import traceback  # noqa: E402

GATE = "D:/worldparts-data/avmin/gate"
AVMIN = "D:/worldparts-data/avmin"
CACHE = os.path.join(GATE, "_cache")
MAIN_CACHE = "C:/Users/raimo/world-model/worldparts-opsbench/validation/_cache"  # read only (cache seed)
EXPECT_ROOT = "C:/Users/raimo/world-model/_work/avmin-fresh2-run"
IDLE = 0x00000040  # IDLE_PRIORITY_CLASS
NEW_K = (13000, 13999)


def _norm(p):
    return os.path.normcase(os.path.abspath(p)).replace("\\", "/")


def idle_priority():
    if os.name == "nt":
        import ctypes

        try:
            ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), IDLE)
        except Exception:  # noqa: BLE001
            pass


def sha256_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def jdump(path, obj):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(_plain(obj), fh, indent=1, default=str)
    os.replace(tmp, path)


def _plain(x):
    """JSON form: numpy scalars and arrays to Python, tuples to lists, non-finite floats as strings."""
    try:
        import numpy as np
    except Exception:  # noqa: BLE001
        np = None
    if isinstance(x, dict):
        return {str(k): _plain(v) for k, v in x.items()}
    if isinstance(x, (list, tuple, set)):
        return [_plain(v) for v in x]
    if np is not None:
        if isinstance(x, np.ndarray):
            return [_plain(v) for v in x.tolist()]
        if isinstance(x, np.bool_):
            return bool(x)
        if isinstance(x, np.integer):
            return int(x)
        if isinstance(x, np.floating):
            x = float(x)
    if isinstance(x, float) and not math.isfinite(x):
        return repr(x)
    if hasattr(x, "label") and hasattr(x, "faults"):  # a Hyp
        return x.label
    return x


class Log:
    def __init__(self, path):
        self.path = path

    def __call__(self, *parts):
        msg = " ".join(str(p) for p in parts)
        line = f"{time.strftime('%Y-%m-%d %H:%M:%S')} [cpu {time.process_time():.0f}s] {msg}"
        print(line, flush=True)
        with open(self.path, "a", encoding="utf-8", newline="\n") as fh:
            fh.write(line + "\n")


# ------------------------------------------------------------------------------------------------ the runner


def make_runner(status):
    """seqval.LocalRunner (jobs in this process, in order), with each job timed (process CPU and wall, per job kind)
    and a job's numerical failure (scheduler.draw_failures) re-raised with a _RemoteTraceback cause, as a pool
    worker's is, so that scheduler.estimator_error classifies it as on the pool: a rejection 'error' of the draw, or
    R2's own result in seqval._r2_first_three. Any other exception stops the run (as on the pool)."""
    from concurrent.futures.process import _RemoteTraceback

    from generators.scheduler import draw_failures
    from validation.seqval import LocalRunner

    fails = draw_failures()

    def kind(fn, args):
        name = getattr(fn, "__name__", str(fn))
        try:
            if name == "job_f3_fit":
                return f"job_f3_fit[{args[1]}]"
            if name == "job_f3_real":
                return f"job_f3_real[{'+'.join(args[2])}]"
            if name == "job_f3_ref_truth":
                return f"job_f3_ref_truth[{args[1]}]"
            if name == "job_guarded":
                return f"job_guarded[{args[0].__name__}:{'+'.join(args[3])}]"
        except Exception:  # noqa: BLE001
            pass
        return name

    class TimedRunner(LocalRunner):
        def __init__(self):
            self.jobs = {}

        def _run(self, fn, args):
            key = kind(fn, args)
            c0, w0 = time.process_time(), time.perf_counter()
            try:
                return fn(*args)
            except fails as e:
                e.__cause__ = _RemoteTraceback(traceback.format_exc())
                raise
            finally:
                rec = self.jobs.setdefault(key, dict(n=0, cpu_s=0.0, wall_s=0.0))
                rec["n"] += 1
                rec["cpu_s"] += time.process_time() - c0
                rec["wall_s"] += time.perf_counter() - w0
                status(last_job=key, jobs=self.jobs)

        def map(self, jobs, prio=None, on_result=None):
            out = []
            for i, (fn, args) in enumerate(jobs):
                r = self._run(fn, args)
                if on_result is not None:
                    on_result(i, r)
                out.append(r)
            return out

        def call(self, fn, *args, prio=None):
            return self._run(fn, args)

    return TimedRunner()


# ------------------------------------------------------------------------------------------------ setup


def provenance(root):
    env = dict(os.environ, GIT_OPTIONAL_LOCKS="0")

    def git(*a):
        try:
            return subprocess.run(["git", "-C", root, *a], capture_output=True, text=True, check=True,
                                  env=env).stdout.strip()
        except Exception as e:  # noqa: BLE001
            return f"unavailable: {e!r}"

    from validation.seqval import code_hash_full, library_versions

    return dict(worktree=root, commit=git("rev-parse", "HEAD"), commit_short=git("rev-parse", "--short", "HEAD"),
                dirty=git("status", "--porcelain", "--untracked-files=no"),
                seqval_code_hash_full=code_hash_full(), libraries=library_versions(), python=sys.executable,
                python_version=sys.version, env={k: os.environ.get(k) for k in (
                    "PYTHONPATH", "OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS",
                    "PYTHONDONTWRITEBYTECODE", "GIT_OPTIONAL_LOCKS")})


def redirect_writes(run_dir, log):
    """Keep every write out of the worktree: the deadband disk cache to GATE/_cache (seeded from the main checkout's
    file of the same code hash when absent), temporary files to <run>/tmp, the working directory to <run>."""
    import validation.bins as bins

    bins._DB_CACHE_DIR = CACHE
    bins.deadband_cache_path.cache_clear()
    path = bins.deadband_cache_path()
    os.makedirs(CACHE, exist_ok=True)
    seeded = None
    src = os.path.join(MAIN_CACHE, os.path.basename(path))
    if not os.path.exists(path) and os.path.exists(src):
        try:
            with open(src, encoding="utf-8") as fh:
                json.load(fh)  # a readable copy only
            shutil.copyfile(src, path + ".seed.tmp")
            os.replace(path + ".seed.tmp", path)
            seeded = src
        except (OSError, ValueError) as e:
            log(f"deadband cache not seeded ({e!r}); curves are computed as needed")
    tmp = os.path.join(run_dir, "tmp")
    os.makedirs(tmp, exist_ok=True)
    tempfile.tempdir = tmp
    os.environ["TMP"] = os.environ["TEMP"] = tmp
    os.chdir(run_dir)
    return dict(deadband_cache=path, deadband_seeded_from=seeded, tempdir=tmp, cwd=run_dir)


def draw(k, out_dir, H, log):
    """The census draw exactly as avmin_calibrate.draw_new makes it (attempts recorded)."""
    import dataclasses

    from generators.cells import PUBLIC_SEED, realisation_seed
    from generators.draws import Redraw, draw_task
    from generators.mutation import census_slot

    H.check_k(k, new=True)
    slot = census_slot(H.CELL, k)
    if slot.stratum == "ambiguous" or slot.archetype == "filtration":
        raise SystemExit(f"k{k}: slot out of AV-min's scope (stratum {slot.stratum}, archetype {slot.archetype})")
    os.makedirs(out_dir, exist_ok=True)
    pkl = os.path.join(out_dir, f"k{k}.pkl")
    redraws = []
    t0, c0 = time.perf_counter(), time.process_time()
    for att in range(10):  # draw_new's max_attempts
        try:
            task = draw_task(slot, PUBLIC_SEED, "census", att)
            break
        except Redraw as e:
            redraws.append(dict(attempt=att, reason=str(e)))
            continue
    else:
        raise SystemExit(f"k{k}: no draw within 10 attempts")
    with open(pkl + ".tmp", "wb") as fh:  # as draw_new: pickled at once, before anything touches the task
        pickle.dump(task, fh, protocol=pickle.HIGHEST_PROTOCOL)
    os.replace(pkl + ".tmp", pkl)
    secs = dict(wall_s=time.perf_counter() - t0, cpu_s=time.process_time() - c0)
    info = dict(k=k, cell=list(H.CELL), slot=dataclasses.asdict(slot) if dataclasses.is_dataclass(slot) else vars(slot),
                set_seed=PUBLIC_SEED, stream="census", attempt=att, redraws=redraws,
                draw_seed_key=[PUBLIC_SEED, "census", list(slot.cell) if hasattr(slot, "cell") else list(H.CELL),
                               slot.cell_slot, att],
                realisation_seed=realisation_seed(PUBLIC_SEED, "census", slot.cell, slot.cell_slot, att),
                task_seed=int(task.seed), realisation_rng="numpy default_rng([task.seed, 7919, k]) for realisation k",
                task_id=task.task_id, generator=task.generator, archetype=task.archetype, stratum=task.stratum,
                faults=[dict(name=f.name, target=f.target, magnitude=f.magnitude, mode=f.mode, sign=f.sign,
                             t_start=f.t_start, beta=f.beta) for f in task.faults],
                pickle=pkl, pickle_sha256=sha256_file(pkl), seconds=secs)
    jdump(os.path.join(out_dir, "draw.json"), info)
    log(f"k{k}: drawn at attempt {att} ({len(redraws)} redraws), {task.task_id}, faults "
        f"{[(f['name'], f['target'], round(f['magnitude'], 4)) for f in info['faults']]}, "
        f"pickle {info['pickle_sha256'][:16]} ({secs['cpu_s']:.1f} CPU-s)")
    return task, pkl, info


def identity_checks(k, pkl, run_dir, avmin_run, H, log):
    """Is this the task AV-min saw? (module docstring)."""
    t0, c0 = time.perf_counter(), time.process_time()
    out = dict(k=k)
    av_pkl = os.path.join(AVMIN, "calib", "draws", f"k{k}.pkl")
    mine = sha256_file(pkl)
    out["pickle"] = dict(fresh=mine, avmin=sha256_file(av_pkl) if os.path.exists(av_pkl) else None, avmin_path=av_pkl)
    prov_p = os.path.join(AVMIN, "bundles", "calib", f"k{k}", "provenance.json")
    if os.path.exists(prov_p):
        with open(prov_p, encoding="utf-8") as fh:
            out["pickle"]["avmin_bundle_provenance"] = json.load(fh).get("pickle_sha256")
    out["pickle"]["equal"] = (out["pickle"]["avmin"] == mine and out["pickle"].get("avmin_bundle_provenance", mine) == mine)
    info = H.render_pickle(pkl, k, os.path.join(run_dir, "bundle"), check_determinism=False)
    r1 = os.path.join(run_dir, "bundle", "r1")
    dec_p = os.path.join(AVMIN, "runs", f"{avmin_run}-k{k}", f"new__k{k}", "decision.json")
    with open(dec_p, encoding="utf-8") as fh:
        dec = json.load(fh)
    seen = dec.get("bundle_sha256") or {}
    files = {}
    for rel, h in sorted(seen.items()):
        p = os.path.join(r1, rel)
        files[rel] = dict(avmin=h, fresh=sha256_file(p) if os.path.exists(p) else None)
        files[rel]["equal"] = files[rel]["fresh"] == h
    rendered = sorted(os.path.relpath(os.path.join(d, f), r1).replace("\\", "/") for d, _, fs in os.walk(r1) for f in fs)
    out["bundle"] = dict(decision=dec_p, files=files, n_compared=len(files),
                         equal=bool(files) and all(v["equal"] for v in files.values()),
                         not_hashed_by_avmin=[f for f in rendered if f not in seen])
    gold_fresh, gold_av = info["gold"], dec.get("gold")
    out["gold"] = dict(fresh=gold_fresh, avmin=gold_av, equal=gold_fresh == gold_av)
    with open(pkl, "rb") as fh:
        task = pickle.load(fh)
    out["truth_magnitudes"] = {f.name: dict(target=f.target, magnitude=float(f.magnitude),
                                            gold_value=(gold_av or {}).get("magnitudes", {}).get(f.name, {}).get("value"))
                               for f in task.faults}
    best = ((dec.get("readings") or {}).get("wide/ticket") or {}).get("best") or {}
    nbest = ((dec.get("readings") or {}).get("narrow/ticket") or {}).get("best") or {}
    out["avmin"] = dict(decision=dec.get("decision"), reasons=dec.get("reasons"), wide_best=best.get("id"),
                        wide_mags=best.get("mags"), wide_stop=best.get("stop"), narrow_best=nbest.get("id"),
                        narrow_mags=nbest.get("mags"))
    out["ok"] = bool(out["pickle"]["equal"] and out["bundle"]["equal"] and out["gold"]["equal"])
    out["seconds"] = dict(wall_s=time.perf_counter() - t0, cpu_s=time.process_time() - c0)
    jdump(os.path.join(run_dir, "checks.json"), out)
    log(f"identity checks: pickle {out['pickle']['equal']}, bundle {out['bundle']['equal']} "
        f"({out['bundle']['n_compared']} files AV-min hashed), gold {out['gold']['equal']}; truth "
        f"{ {n: round(v['magnitude'], 4) for n, v in out['truth_magnitudes'].items()} }; AV-min {out['avmin']['decision']} "
        f"{[r.get('rule') for r in out['avmin']['reasons'] or []]} wide {out['avmin']['wide_mags']} "
        f"({out['seconds']['cpu_s']:.1f} CPU-s)")
    return out


def wait_for(run, hours, log):
    """Wait for <GATE>/<run>/DONE.json (True) or FAILED.json (False); None after ``hours``."""
    d = os.path.join(GATE, run)
    t_end = time.time() + hours * 3600.0
    said = False
    while time.time() < t_end:
        if os.path.exists(os.path.join(d, "DONE.json")):
            return True
        if os.path.exists(os.path.join(d, "FAILED.json")):
            return False
        if not said:
            log(f"waiting for {run} to finish (its DONE.json), at most {hours} h")
            said = True
        time.sleep(30)
    return None


def checkpoint(run_dir, pkl, draw_info, log, seed_from=None, seed_wait_h=24.0):
    from validation.seqval import open_checkpoint

    ckp = os.path.join(run_dir, "checkpoint")
    seeded = None
    if seed_from and not os.path.isdir(ckp):
        ok = wait_for(seed_from, seed_wait_h, log)
        src = os.path.join(GATE, seed_from, "checkpoint")
        if ok and os.path.isdir(src):
            shutil.copytree(src, ckp, ignore=shutil.ignore_patterns("*.tmp"))
            rows_p = os.path.join(ckp, "realisations.jsonl")
            n_rows = 0
            if os.path.exists(rows_p):
                with open(rows_p, encoding="utf-8") as fh:
                    n_rows = sum(1 for ln in fh if ln.strip())
            seeded = dict(source=src, rows=n_rows)
            log(f"checkpoint seeded from {src} ({seeded['rows']} rows)")
        else:
            log(f"checkpoint NOT seeded: {seed_from} {'failed' if ok is False else 'did not finish in time'}; "
                "the gate computes every stage itself")
    ck = open_checkpoint(ckp, log)
    tp = ck.file("task.pkl")
    mine = sha256_file(pkl)
    if os.path.exists(tp):
        have = sha256_file(tp)
        if have != mine:
            raise RuntimeError(f"{tp} ({have[:16]}) is not this draw ({mine[:16]})")
    else:
        shutil.copyfile(pkl, tp + ".tmp")
        os.replace(tp + ".tmp", tp)
    if not ck.has("draw.json"):  # what scheduler.job_draw records
        ck.save_json("draw.json", dict(status="ok", faults=draw_info["faults"], attempt=draw_info["attempt"]))
    return ck, seeded


# ------------------------------------------------------------------------------------------------ stages


def oracle_estimates(setup, upto):
    """Per realisation: the oracle's verdict label, consistent set and magnitudes (as validate.f3_aggregate reads
    them), for the record."""
    from validation.diagnosis import label_of, verdict

    byl = {h.label: h for h in setup.hyps}
    out = {}
    for k in sorted(upto):
        r = upto[k].get("oracle")
        if r is None:
            continue
        chi2 = {byl[lab]: v["chi2"] for lab, v in r.items()}
        V = verdict(chi2, "oracle", allow_pairs=setup.pairs_fitted)
        lab, fnames = label_of(V)
        mags = {}
        if lab in ("identified", "target_ambiguous") and len(V) >= 1:
            mags = r[min(V, key=lambda h: chi2[h]).label]["mags"]
        truth = r.get(setup.truth_label) or {}
        out[k] = dict(label=lab, consistent=[h.label for h in V], mags=mags,
                      truth_chi2_red=(truth.get("chi2", float("nan")) / max(truth.get("dof", 1), 1)))
    return out


def avmin_vs_tol(checks, magnitude_truth):
    """AV-min's wide (primary) and narrow fitted magnitudes against the gate's tol: does each R2b miss survive?"""
    out = {}
    for f, d in (magnitude_truth or {}).items():
        tol, gold = d.get("tol"), d.get("value")
        row = dict(gold=gold, gate_tol=tol, floor_tol=((checks.get("gold") or {}).get("avmin") or {}).get(
            "magnitudes", {}).get(f, {}).get("tol"))
        for which in ("wide", "narrow"):
            v = ((checks.get("avmin") or {}).get(f"{which}_mags") or {}).get(f)
            if v is None or gold is None or tol is None:
                continue
            miss = abs(float(v) - float(gold))
            row[which] = dict(fitted=v, miss=miss, within_gate_tol=miss <= tol, r2b_survives=miss > tol)
        out[f] = row
    return out


def stage_verify(rt, ck, task, args, log):
    from validation.seqval import _ensure, job_f3_fit, job_f3_setup

    t0, c0 = time.perf_counter(), time.process_time()
    setup = _ensure(ck, "f3_setup.pkl", lambda: rt.call(job_f3_setup, ck.path, prio=0))
    sec_setup = dict(wall_s=time.perf_counter() - t0, cpu_s=time.process_time() - c0)
    out = dict(stage="verify", setup_seconds=sec_setup, transmitter_range=setup.get("range"), bins=setup.get("bins"))
    if not setup.get("range"):
        th, ft = setup["truth"], setup["truth_fit"]
        singles = [h for h in setup["singles"] if h != th]
        out.update(truth=th.label, truth_chi2=float(ft.chi2), truth_dof=int(ft.dof), n_singles=len(setup["singles"]),
                   singles=[h.label for h in setup["singles"]], stratum=task.stratum,
                   pairs_expected=task.stratum == "double")
        fits = []
        want = [x for x in (args.verify_hyps or "").split(",") if x]
        pick = [h for h in singles if h.label in want] if want else singles[: max(0, args.verify_fits)]
        for h in pick:
            c1, w1 = time.process_time(), time.perf_counter()
            f, _ = job_f3_fit(ck.path, "oracle", h, setup["warm"], None)  # timing only; not saved
            fits.append(dict(hyp=h.label, chi2_minus_truth=float(f.chi2 - ft.chi2), cpu_s=time.process_time() - c1,
                             wall_s=time.perf_counter() - w1))
            log(f"timing fit {h.label}: dchi2 {fits[-1]['chi2_minus_truth']:.1f}, {fits[-1]['cpu_s']:.1f} CPU-s")
        out["timing_fits"] = fits
    log(f"setup: range {setup.get('range')}; truth {out.get('truth')} chi2 {out.get('truth_chi2')} "
        f"(dof {out.get('truth_dof')}); {out.get('n_singles')} hypotheses (none + singles) for the screen "
        f"({sec_setup['cpu_s']:.1f} CPU-s)")
    return out


def stage_tol(rt, ck, task, args, log, checks):
    from validation.seqval import N_TOL, StageLog, _missing, _run_realisations, f3_screen, job_f3_real
    from validation.validate import F3Setup, Report, f3_aggregate, naive_order, oracle_state, refit_summary

    from generators.scheduler import estimator_error

    tag = f"{task.task_id} k{args.k}"
    out = dict(stage="tol", n_tol=args.n_tol)
    t0, c0 = time.perf_counter(), time.process_time()
    try:
        scr, rej, s = f3_screen(rt, ck, task, prio=0, log=log, tag=tag)
    except Exception as e:  # as devset.to_screened: a model that cannot evaluate the draw rejects it
        if not estimator_error(e):
            raise
        scr, rej, s = dict(error=repr(e)), [("error", "screen", repr(e))], None
    out["screen"] = scr
    out["screen_rejections"] = [list(r) for r in rej]
    out["screen_seconds"] = dict(wall_s=time.perf_counter() - t0, cpu_s=time.process_time() - c0)
    if rej:
        out["verdict"] = "screen rejects: the gate would not admit this draw, so it has no tolerance"
        log(f"screen rejects {rej}")
        return out
    fits = s["fits"]
    hyps = list(fits)
    if not ck.has("asimov_oracle.pkl"):  # as seqval.validate_f3_seq
        ck.save("asimov_oracle.pkl", oracle_state({h: fits[h] for h in hyps}))
    if not ck.has("f3_state.pkl"):
        ck.save("f3_state.pkl", {"naive_order": naive_order(hyps), "hyps": [h.label for h in hyps]})
    st_o = ck.load("asimov_oracle.pkl")
    out["skip_candidates"] = sorted(st_o.get("skip", {}))
    results = {}
    for r in ck.rows():
        results.setdefault(int(r["k"]), {})[r["est"]] = r["res"]
    stage = StageLog()
    t1, c1 = time.perf_counter(), time.process_time()
    need = _missing(results, range(1, args.n_tol + 1), ["oracle"])
    log(f"oracle Monte Carlo: realisations 1..{args.n_tol}, {len(need)} to run ({len(hyps)} screened hypotheses, "
        f"{len(out['skip_candidates'])} skip candidates)")
    for k in sorted(need):
        c2 = time.process_time()
        _run_realisations(rt, ck, job_f3_real, {k: ["oracle"]}, results, 0, stage)
        r = results[k]["oracle"]
        fin = {lab: v["chi2"] for lab, v in r.items() if isinstance(v.get("chi2"), (int, float)) and math.isfinite(v["chi2"])}
        best = min(fin, key=fin.get) if fin else None
        log(f"realisation {k}: best {best} {r.get(best, {}).get('mags') if best else ''}; "
            f"{time.process_time() - c2:.1f} CPU-s")
    out["mc_seconds"] = dict(wall_s=time.perf_counter() - t1, cpu_s=time.process_time() - c1)
    upto = {k: v for k, v in results.items() if k <= args.n_tol}
    res_ok = scr.get("resolving", {}) or {}
    setup = F3Setup(label=s["label"], faults=tuple(s["faults"]), truth_label=s["truth"].label,
                    pairs_fitted=bool(s["pairs_fitted"]), hyps=list(fits),
                    prof=ck.load("f3_profiles.pkl") if s["label"] == "identified" else {},
                    resolving=[k for k, v in res_ok.items() if v],
                    oracle_choice=next((k for k, v in res_ok.items() if v), None), ref_choice={}, n_par={})
    rep = Report(task_id=task.task_id, family="F3", stratum=task.stratum)
    n_or = sum(1 for v in upto.values() if "oracle" in v)
    f3_aggregate(task, rep, setup, upto, ["oracle"], tol_ok=n_or >= N_TOL)
    out.update(n_oracle=n_or, tol_ok=n_or >= N_TOL, label=s["label"], faults=list(s["faults"]),
               magnitude_profiles=scr.get("magnitude_profiles"), magnitude_stats=rep.info.get("magnitude_stats"),
               truth=rep.truth, key_rejections=[list(r) for r in rep.rejections],
               oracle_pass_rate=rep.rates.get("oracle"), label_reproduced=rep.info.get("label_reproduced"),
               chi2_red_median=rep.info.get("chi2_red_median"), refits=refit_summary(upto, ["oracle"]),
               oracle_per_realisation=oracle_estimates(setup, upto),
               note=("oracle only, on realisations 1..n_tol: the gate's tol and key rules at n_tol; the oracle "
                     "pass rate, label rate and chi2 median are read-outs, not the gate's sequential decisions "
                     "(those need the full gate)"))
    out["avmin_vs_gate_tol"] = avmin_vs_tol(checks, (rep.truth or {}).get("magnitudes"))
    if rep.rejections:
        out["verdict"] = f"key rules reject the draw at n = {n_or}: {rep.rejections}"
    elif n_or >= N_TOL and (rep.truth or {}).get("magnitudes"):
        out["verdict"] = "tolerance computed: " + "; ".join(
            f"{f} tol {d['tol']:.4g} (floor {rep.info['magnitude_stats'][f]['floor']:.4g}, 3 SD "
            f"{3 * rep.info['magnitude_stats'][f]['sd']:.4g})" for f, d in rep.truth["magnitudes"].items())
    else:
        out["verdict"] = f"no tolerance: label {s['label']}, {n_or} oracle realisations"
    log(out["verdict"])
    for f, d in out["avmin_vs_gate_tol"].items():
        log(f"AV-min vs gate tol, {f}: {d}")
    return out


def stage_full(rt, ck, task, args, log, checks, seeded):
    from generators.devset import report_summary, screen_draw, validate_screened
    from generators.scheduler import estimator_error
    from validation.seqval import N_MAX, clear_cache, job_f3_real, roundtrip

    tag = f"{task.task_id} k{args.k}"
    out = dict(stage="full", seeded=seeded, n_max=args.n_max)
    t0, c0 = time.perf_counter(), time.process_time()
    rep = None
    try:
        rej, sc = screen_draw(rt, ck, task, 0, log, tag)
    except Exception as e:
        if not estimator_error(e):
            raise
        rej, sc = [("error", "screen", repr(e))], None
    out["screen"] = sc
    if rej:
        out.update(stage_reached="screen", accepted=False, rejections=[list(r) for r in rej])
    else:
        try:
            rep, stage, rej2, ok = validate_screened(rt, ck, task, 0, log, tag, args.n_max)
            out.update(stage_reached=stage, accepted=bool(ok), rejections=[list(r) for r in rej2],
                       report=report_summary(task, rep))
        except Exception as e:
            if not estimator_error(e):
                raise
            out.update(stage_reached="validation", accepted=False, rejections=[["error", "validation", repr(e)]],
                       trace=traceback.format_exc())
    out["gate_seconds"] = dict(wall_s=time.perf_counter() - t0, cpu_s=time.process_time() - c0)
    if rep is not None:
        seq = rep.info.get("sequential", {})
        out.update(n_real=seq.get("n"), rules=seq.get("rules"), started=seq.get("started"),
                   magnitude_truth=(rep.truth or {}).get("magnitudes"), magnitude_stats=rep.info.get("magnitude_stats"))
        out["avmin_vs_gate_tol"] = avmin_vs_tol(checks, (rep.truth or {}).get("magnitudes"))
        if seeded and seq.get("started"):
            # replay check: realisation 1 as ONE job of every estimator the gate started, against the stored rows
            # (the oracle's from the tol run's oracle-only job, the others from this run)
            c1 = time.process_time()
            ests = [e for e in ("oracle", "R-a", "R-b", "R2") if e in seq["started"]] + ["naive"]
            clear_cache()
            got = roundtrip(job_f3_real(ck.path, 1, ests))
            got.pop("_seconds", None)
            stored = {}
            for r in ck.rows():
                if int(r["k"]) == 1:
                    stored[r["est"]] = r["res"]
            def canon(x):  # NaN-safe equality (refit.cold_gain is NaN on warm refits)
                return json.dumps(x, sort_keys=True)

            cmp = {e: (canon(got.get(e)) == canon(stored.get(e))) if e in stored else None for e in ests}
            out["replay_check"] = dict(realisation=1, estimators=ests, equal=cmp,
                                       all_equal=all(v for v in cmp.values() if v is not None),
                                       cpu_s=time.process_time() - c1)
            log(f"replay check, realisation 1 recomputed as one job {ests}: {cmp}")
    log(f"full gate: stage {out.get('stage_reached')}, accepted {out.get('accepted')}, rejections "
        f"{out.get('rejections')}; n {out.get('n_real')}; tol {out.get('magnitude_truth')}")
    for f, d in (out.get("avmin_vs_gate_tol") or {}).items():
        log(f"AV-min vs gate tol, {f}: {d}")
    return out


def summary_md(summary):
    L = [f"# Gate run {summary['run']} (stage {summary['stage']}, k{summary['k']}; development only)", ""]
    pv = summary.get("provenance", {})
    L.append(f"- Code: {pv.get('worktree')} at {pv.get('commit_short')} (dirty: {bool(pv.get('dirty'))}); seqval hash "
             f"{(pv.get('seqval_code_hash_full') or '')[:16]}")
    d = summary.get("draw", {})
    L.append(f"- Draw: {d.get('task_id')} attempt {d.get('attempt')}, task seed {d.get('task_seed')}, faults "
             f"{[(f['name'], f['target'], round(f['magnitude'], 4)) for f in d.get('faults', [])]}")
    c = summary.get("checks", {})
    L.append(f"- Identity with AV-min's task: pickle {c.get('pickle', {}).get('equal')}, bundle "
             f"{c.get('bundle', {}).get('equal')} ({c.get('bundle', {}).get('n_compared')} files), gold "
             f"{c.get('gold', {}).get('equal')}")
    r = summary.get("result", {})
    L.append(f"- Result: {r.get('verdict') or (r.get('stage_reached'), r.get('accepted'), r.get('rejections'))}")
    for f, v in (r.get("avmin_vs_gate_tol") or {}).items():
        L.append(f"- AV-min vs gate tol, {f}: {json.dumps(_plain(v))}")
    L.append(f"- CPU: {summary.get('cpu_s', 0):.0f} s in all; per job kind: "
             + "; ".join(f"{k} n={v['n']} {v['cpu_s']:.0f} s" for k, v in (summary.get('jobs') or {}).items()))
    return "\n".join(L) + "\n"


# ------------------------------------------------------------------------------------------------ main


def patch_ra_nested(log):
    """Corrected-gate variant: R-a's consistent set under the nested reading of its rule (validation/spec.py:49,
    'a hypothesis is preferred over a simpler one only if it improves chi2 by >= 9'). Same definition as
    regrade_ra_nested.verdict_nested: a single is admitted only if it improves on `none` by >= 9 (scaled chi2);
    admitted singles within < 9 of the best admitted single form the set, else `none`; pairs (only where fitted)
    replace that answer only if the best pair improves on its best score by >= 9. Every other estimator keeps the
    gate's own verdict(). Patches validation.diagnosis.verdict and validate's imported name."""
    import validation.diagnosis as D
    import validation.validate as V
    from validation.spec import RA_DCHI2

    original = D.verdict

    def nested(chi2, c_hat, allow_pairs):
        score = {h: chi2[h] / c_hat for h in chi2 if math.isfinite(chi2[h])}
        none = [h for h in score if h.level == 0]
        base = score[none[0]] if none else math.inf
        improving = [h for h in score if h.level == 1 and score[h] <= base - RA_DCHI2]
        if improving:
            b1 = min(score[h] for h in improving)
            low, ref = [h for h in improving if score[h] - b1 < RA_DCHI2], b1
        else:
            low, ref = none[:1], base
        if allow_pairs:
            pairs = [h for h in score if h.level == 2]
            if pairs:
                bp = min(score[h] for h in pairs)
                if bp <= ref - RA_DCHI2:
                    return [h for h in pairs if score[h] - bp < RA_DCHI2]
        return low

    def verdict(chi2, rule, n_par=None, c_hat=1.0, allow_pairs=True):
        if rule == "R-a":
            return nested(chi2, c_hat, allow_pairs)
        return original(chi2, rule, n_par=n_par, c_hat=c_hat, allow_pairs=allow_pairs)

    D.verdict = verdict
    V.verdict = verdict
    log("CORRECTED-GATE VARIANT: R-a uses the nested rule (patched verdict); every other rule is the gate's own")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--stage", choices=("verify", "tol", "full"), required=True)
    ap.add_argument("--k", type=int, required=True)
    ap.add_argument("--run", required=True, help="output folder name under " + GATE)
    ap.add_argument("--avmin-run", default="calib-fresh2-20261010", help="AV-min run whose task is reproduced")
    ap.add_argument("--n-tol", type=int, default=None, help="tol stage: oracle realisations (default N_TOL = 50)")
    ap.add_argument("--n-max", type=int, default=200, help="full stage: n_max of the sequential gate (devset: 200)")
    ap.add_argument("--seed-from", default=None, help="full stage: a finished tol run whose checkpoint is reused")
    ap.add_argument("--seed-wait-h", type=float, default=24.0)
    ap.add_argument("--verify-fits", type=int, default=1, help="verify stage: single fits timed (not saved)")
    ap.add_argument("--verify-hyps", default=None, help="verify stage: these hypothesis labels (comma-separated) "
                    "are timed instead of the first --verify-fits")
    ap.add_argument("--expect-root", default=EXPECT_ROOT)
    ap.add_argument("--ra-rule", choices=("frozen", "nested"), default="frozen",
                    help="R-a's selection rule: 'frozen' is the gate as built (excluded at Delta chi2 >= 9 from the "
                         "best); 'nested' is the corrected-gate reading of validation/spec.py:49 (a fault is added "
                         "only if it improves chi2 by >= 9). Applied by patching verdict() at run time; the gate "
                         "code on disk is unchanged (owner decision 2026-10-11: corrected-gate comparison)")
    a = ap.parse_args(argv)
    idle_priority()
    if not (NEW_K[0] <= a.k <= NEW_K[1]):
        print(f"refused: census k {a.k} outside {NEW_K}", file=sys.stderr)
        return 2
    if not a.run.replace("-", "").replace("_", "").replace(".", "").isalnum():
        print(f"refused: run name {a.run!r}", file=sys.stderr)
        return 2
    run_dir = os.path.join(GATE, a.run).replace("\\", "/")
    os.makedirs(run_dir, exist_ok=True)
    if os.path.exists(os.path.join(run_dir, "FAILED.json")):  # a rerun after a failure: keep the old record aside
        os.replace(os.path.join(run_dir, "FAILED.json"), os.path.join(run_dir, f"FAILED-{int(time.time())}.json"))
    log = Log(os.path.join(run_dir, "gate.log"))
    if os.path.exists(os.path.join(run_dir, "DONE.json")):
        log(f"{a.run} is already done (DONE.json); nothing to do")
        return 0
    T0, C0 = time.perf_counter(), time.process_time()
    state = dict(run=a.run, stage=a.stage, k=a.k, started=time.strftime("%Y-%m-%d %H:%M:%S"), pid=os.getpid())

    def status(**kw):
        state.update(kw, time=time.strftime("%Y-%m-%d %H:%M:%S"), cpu_s=round(time.process_time() - C0, 1),
                     wall_s=round(time.perf_counter() - T0, 1))
        try:
            jdump(os.path.join(run_dir, "status.json"), state)
        except OSError:
            pass

    try:
        import validation

        root = os.path.dirname(os.path.dirname(os.path.abspath(validation.__file__)))
        if _norm(root) != _norm(a.expect_root):
            raise SystemExit(f"validation is imported from {root}, not the pinned worktree {a.expect_root}")
        sys.path.insert(0, os.path.join(root, "research"))
        import avmin_harness as H  # noqa: E402

        if a.ra_rule == "nested":
            patch_ra_nested(log)

        if a.n_tol is None:
            from validation.seqval import N_TOL

            a.n_tol = N_TOL
        log(f"=== {a.run}: stage {a.stage}, k{a.k}, pid {os.getpid()}, argv {sys.argv}")
        redirect = redirect_writes(run_dir, log)
        prov = provenance(root)
        if prov["dirty"]:
            log(f"WARNING: the worktree has changes: {prov['dirty']}")
        run_info = dict(argv=sys.argv, args=vars(a), started=state["started"], provenance=prov, redirect=redirect)
        jdump(os.path.join(run_dir, "run.json"), run_info)
        log(f"code {prov['commit_short']} at {root}; seqval hash {prov['seqval_code_hash_full'][:16]}; "
            f"deadband cache {redirect['deadband_cache']} (seeded from {redirect['deadband_seeded_from']})")
        status(phase="draw")
        task, pkl, dinfo = draw(a.k, os.path.join(run_dir, "draw"), H, log)
        status(phase="identity checks")
        checks = identity_checks(a.k, pkl, run_dir, a.avmin_run, H, log)
        if not checks["ok"]:
            log("identity checks FAILED: this is not the task AV-min saw; stopping before any fit")
            jdump(os.path.join(run_dir, "FAILED.json"), dict(reason="identity checks failed", checks=checks))
            return 3
        status(phase="checkpoint")
        ck, seeded = checkpoint(run_dir, pkl, dinfo, log, a.seed_from if a.stage == "full" else None, a.seed_wait_h)
        rt = make_runner(lambda **kw: status(phase=a.stage, **kw))
        status(phase=a.stage)
        if a.stage == "verify":
            result = stage_verify(rt, ck, task, a, log)
        elif a.stage == "tol":
            result = stage_tol(rt, ck, task, a, log, checks)
        else:
            result = stage_full(rt, ck, task, a, log, checks, seeded)
        summary = dict(run=a.run, stage=a.stage, k=a.k, provenance=prov, draw=dinfo, checks=checks, result=result,
                       jobs=rt.jobs, cpu_s=time.process_time() - C0, wall_s=time.perf_counter() - T0,
                       started=state["started"], ended=time.strftime("%Y-%m-%d %H:%M:%S"),
                       checkpoint=ck.path, code_hash_checkpoint=ck.load_json("meta.json").get("code"))
        jdump(os.path.join(run_dir, "summary.json"), summary)
        with open(os.path.join(run_dir, "summary.md"), "w", encoding="utf-8", newline="\n") as fh:
            fh.write(summary_md(summary))
        jdump(os.path.join(run_dir, "DONE.json"), dict(ended=summary["ended"], cpu_s=summary["cpu_s"],
                                                       wall_s=summary["wall_s"]))
        status(phase="done")
        log(f"=== {a.run} done: {summary['cpu_s']:.0f} CPU-s, {summary['wall_s']:.0f} s wall")
        return 0
    except SystemExit as e:
        log(f"stopped: {e}")
        jdump(os.path.join(run_dir, "FAILED.json"), dict(reason=str(e)))
        return 2
    except BaseException as e:  # noqa: BLE001
        log(f"ERROR {e!r}\n{traceback.format_exc()}")
        jdump(os.path.join(run_dir, "FAILED.json"), dict(error=repr(e), trace=traceback.format_exc(),
                                                         ended=time.strftime("%Y-%m-%d %H:%M:%S")))
        return 1


if __name__ == "__main__":
    sys.exit(main())
