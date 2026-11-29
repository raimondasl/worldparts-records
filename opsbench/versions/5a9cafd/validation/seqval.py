"""Sequential validation of F1, F2 and F3 draws (PREREGISTRATION 6.5, "Sequential realisations"), as stages of
jobs on a shared pool, with checkpoints.

A draw's validation is a *driver* (``validate_draw``) that runs in the scheduler's main process and only
orchestrates: every model evaluation is a *job* (a top-level function of this module) that a worker process
runs. Jobs read the draw from its checkpoint directory; the driver writes every checkpoint file:

    <checkpoint>/task.pkl             the drawn TaskSpec (written by the draw job's caller)
    <checkpoint>/meta.json            the code hash the files were computed with
    <checkpoint>/screen_f12.json      F1/F2 screen result
    <checkpoint>/f3_setup.pkl         F3: the oracle's input-noise term and truth fit
    <checkpoint>/f3_fits.pkl          F3: the oracle's Asimov fit of every screened hypothesis
    <checkpoint>/f3_resolving.json    F3 ambiguous: which options resolve
    <checkpoint>/f3_profiles.pkl      F3 identified: the magnitudes' exact profiles
    <checkpoint>/asimov_<est>.pkl     each estimator's Monte Carlo start (Asimov fits, Jacobians, noise, profiles)
    <checkpoint>/realisations.jsonl   one row per (realisation, estimator), appended as jobs finish

Realisations have their own seeds and every refit starts from the checkpointed Asimov state, so a restarted
validation replays the recorded rows and continues where it stopped with the same decisions an uninterrupted
run makes (rows go through JSON in both cases).

Jobs run through a *runner* with ``map(jobs, prio, on_result)`` and ``call(fn, *args, prio)``: the scheduler's
pool (``generators.scheduler``) or ``LocalRunner`` (in this process, for tests).
"""

from __future__ import annotations

import hashlib
import json
import math
import os
import pickle
import time
from collections import OrderedDict

import numpy as np

from .sequential import BATCH, FAIL, N_MAX, N_TOL, PASS, Plan, batches

CHECKPOINT_VERSION = 3  # bump when the orchestration changes what a checkpointed stage or row holds

# ------------------------------------------------------------------------------------------ checkpoints

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# the code a checkpoint's contents depend on: the simulator, the validation engine and models, the draw, and
# seqval.py itself, which holds the jobs and the stage logic whose outputs are checkpointed (the job functions'
# defaults, the screen's pair selection, each estimator's hypothesis list and skip state); sequential.py and the
# generator's orchestration files decide which rows exist and what is done with them, not what a row holds
_HASHED = ("opsim", "validation", "generators")
_NOT_HASHED = {"validation/sequential.py", "generators/__main__.py",
               "generators/scheduler.py", "generators/accept.py", "generators/devset.py", "generators/reports.py",
               "generators/profiling.py", "generators/bundle.py", "generators/plantdoc.py", "generators/ticket.py",
               "generators/truthfile.py", "generators/status.py"}
# the libraries whose numerics a checkpointed result depends on (a ``uv sync`` must not mix versions in one draw)
_LIBRARIES = ("numpy", "scipy", "pandas", "wntr")


def library_versions() -> dict:
    """{library: installed version} of ``_LIBRARIES``, and the Python version."""
    import sys
    from importlib import metadata

    out = {"python": ".".join(str(v) for v in sys.version_info[:3])}
    for name in _LIBRARIES:
        try:
            out[name] = metadata.version(name)
        except metadata.PackageNotFoundError:
            out[name] = "absent"
    return out


def code_hash() -> str:
    """SHA-256 (16 hex) of the source the checkpointed results depend on (line endings normalised) and of the
    library versions (``library_versions``). The deadband disk cache needs no entry: its file is named by the hash of
    the code that computes it (``bins.deadband_cache_path``), so no curve of other code is ever read."""
    h = hashlib.sha256(f"v{CHECKPOINT_VERSION}".encode())
    h.update(json.dumps(library_versions(), sort_keys=True).encode())
    for top in _HASHED:
        for dirpath, dirnames, files in os.walk(os.path.join(_ROOT, top)):
            dirnames[:] = sorted(d for d in dirnames if not d.startswith((".", "__")) and d != "_cache")
            for fn in sorted(files):
                if not fn.endswith(".py"):
                    continue
                path = os.path.join(dirpath, fn)
                rel = os.path.relpath(path, _ROOT).replace(os.sep, "/")
                if rel in _NOT_HASHED:
                    continue
                with open(path, "rb") as fh:
                    h.update(rel.encode() + b"\0" + fh.read().replace(b"\r\n", b"\n"))
    return h.hexdigest()[:16]


def _jsonable(x):
    """JSON form of a result: numpy scalars and arrays to Python, tuples to lists; non-finite floats stay floats
    (JSON's Infinity/NaN tokens), so that chi2 = inf of a skipped hypothesis round-trips."""
    if isinstance(x, dict):
        return {str(k): _jsonable(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [_jsonable(v) for v in x]
    if isinstance(x, np.ndarray):
        return [_jsonable(v) for v in x.tolist()]
    if isinstance(x, (np.bool_, bool)):
        return bool(x)
    if isinstance(x, (np.integer,)):
        return int(x)
    if isinstance(x, (np.floating, float)):
        return float(x)
    return x


def roundtrip(x):
    """``x`` as it reads back from the checkpoint (JSON)."""
    return json.loads(json.dumps(_jsonable(x)))


class Checkpoint:
    """The checkpoint directory of one draw (see the module docstring). Writes are atomic (temporary file and
    rename); the row file is append-only and a torn last line is ignored."""

    ROWS = "realisations.jsonl"

    def __init__(self, path):
        self.path = path
        os.makedirs(path, exist_ok=True)

    def file(self, name):
        return os.path.join(self.path, name)

    def has(self, name):
        return os.path.exists(self.file(name))

    def _atomic(self, name, data: bytes):
        tmp = self.file(name + ".tmp")
        with open(tmp, "wb") as fh:
            fh.write(data)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp, self.file(name))

    def save(self, name, obj):
        self._atomic(name, pickle.dumps(obj, protocol=pickle.HIGHEST_PROTOCOL))

    def load(self, name):
        with open(self.file(name), "rb") as fh:
            return pickle.load(fh)

    def save_json(self, name, obj):
        self._atomic(name, json.dumps(_jsonable(obj), indent=1).encode("utf-8"))

    def load_json(self, name):
        with open(self.file(name), encoding="utf-8") as fh:
            return json.load(fh)

    def rows(self) -> list:
        if not self.has(self.ROWS):
            return []
        out = []
        with open(self.file(self.ROWS), encoding="utf-8") as fh:
            for ln in fh:
                if not ln.strip():
                    continue
                try:
                    out.append(json.loads(ln))
                except json.JSONDecodeError:  # a line torn by a kill: its job is simply run again
                    continue
        return out

    def append_rows(self, rows):
        """Append rows; after a line torn by a kill (no final newline) the first row starts on a new line, so the
        fragment does not swallow it (the fragment itself is skipped by ``rows``)."""
        if not rows:
            return
        text = "".join(json.dumps(_jsonable(r)) + "\n" for r in rows)
        with open(self.file(self.ROWS), "a+b") as fh:
            fh.seek(0, os.SEEK_END)
            if fh.tell() > 0:
                fh.seek(-1, os.SEEK_END)
                if fh.read(1) != b"\n":
                    text = "\n" + text
            fh.write(text.encode("utf-8"))
            fh.flush()
            os.fsync(fh.fileno())


def open_checkpoint(path, log=print) -> Checkpoint:
    """The checkpoint at ``path``; one written by other code (another ``code_hash``) is set aside as
    ``<path>.stale-<hash>`` and a fresh one started, so that no result of changed code is reused."""
    ch = code_hash()
    if os.path.isdir(path):
        meta = os.path.join(path, "meta.json")
        old = None
        if os.path.exists(meta):
            try:
                with open(meta, encoding="utf-8") as fh:
                    old = json.load(fh).get("code")
            except (OSError, json.JSONDecodeError):
                old = None
        if old != ch and os.listdir(path):
            dest = f"{path}.stale-{old or 'unknown'}"
            i = 1
            while os.path.exists(dest):  # never delete an earlier set-aside checkpoint
                i += 1
                dest = f"{path}.stale-{old or 'unknown'}-{i}"
            os.replace(path, dest)
            log(f"checkpoint {path} was written by other code ({old}); set aside as {os.path.basename(dest)}")
    ck = Checkpoint(path)
    if not ck.has("meta.json"):
        ck.save_json("meta.json", dict(code=ch, created=time.strftime("%Y-%m-%d %H:%M:%S")))
    return ck


# ------------------------------------------------------------------------------------------ runners


class LocalRunner:
    """Runs jobs in this process, in order (tests and single-process use)."""

    def map(self, jobs, prio=None, on_result=None):
        out = []
        for i, (fn, args) in enumerate(jobs):
            r = fn(*args)
            if on_result is not None:
                on_result(i, r)
            out.append(r)
        return out

    def call(self, fn, *args, prio=None):
        return fn(*args)


# ------------------------------------------------------------------------------------ worker-side cache

_CACHE: OrderedDict = OrderedDict()
CACHE_SIZE = int(os.environ.get("OPSBENCH_WORKER_CACHE", "4"))


class _Entry:
    """A worker's state for one draw: the task, its context, loaded checkpoint files, prepared estimators."""

    def __init__(self, path):
        self.path = path
        with open(os.path.join(path, "task.pkl"), "rb") as fh:
            self.task = pickle.load(fh)
        self.ctx = None
        self.noise = {}
        self.keys = {}
        self._files = {}

    def load(self, name):
        p = os.path.join(self.path, name)
        st = os.stat(p)
        key = (st.st_mtime_ns, st.st_size)
        c = self._files.get(name)
        if c is None or c[0] != key:
            with open(p, "rb") as fh:
                c = (key, pickle.load(fh))
            self._files[name] = c
        return c[1]

    def has(self, name):
        return os.path.exists(os.path.join(self.path, name))

    def context(self):
        if self.ctx is None:
            self.ctx = task_context(self.task)
        return self.ctx

    def noise_of(self, name):
        """A reference's noise estimate from realisation 1 (``TaskContext.noise_estimate``; the one its Asimov
        stage stored when it exists, which is the same deterministic value)."""
        if name == "oracle":
            return None
        if name not in self.noise:
            fn = f"asimov_{name}.pkl"
            st = self.load(fn) if self.has(fn) else None
            if st is not None and st.get("noise") is not None:
                self.noise[name] = st["noise"]
            else:
                from .pipeline import ESTIMATORS

                self.noise[name] = self.context().noise_estimate(ESTIMATORS[name], 1)
        return self.noise[name]

    def model(self, name):
        from .pipeline import ESTIMATORS

        ctx = self.context()
        m = ctx.model(ESTIMATORS[name])
        if self.task.family == "F1" and getattr(m, "f1", None) is None:
            m.f1 = {"target": self.task.f1["target"]}
        return m

    def asimov(self, name):
        """(model, obs) of an estimator on the Asimov data, the model's inputs set to them (the oracle with its
        input-noise term, a reference with its noise estimate from realisation 1)."""
        from .pipeline import ESTIMATORS

        ctx = self.context()
        if name == "oracle" and "oracle" not in ctx.input_var:
            iv = self.oracle_input_var()
            if iv is not None:
                ctx.input_var["oracle"] = iv
        self.model(name)
        return ctx.prepare(ESTIMATORS[name], None, asimov_noise=self.noise_of(name))

    def oracle_input_var(self):
        if self.task.family == "F3":
            return self.load("f3_setup.pkl")["input_var"] if self.has("f3_setup.pkl") else None
        return self.load("asimov_oracle.pkl").get("input_var") if self.has("asimov_oracle.pkl") else None

    def templated(self, name):
        """Make sure an estimator's Asimov template exists (realisations bin against it)."""
        if name not in self.context()._templates:
            self.asimov(name)


def task_context(task):
    """The ``TaskContext`` of a draw as the jobs build it (F1 and F2 with the bins their keys need)."""
    from .pipeline import TaskContext

    must = None
    if task.family == "F1":
        from .validate_f1 import _must

        must = _must(task)
    elif task.family == "F2":
        from .validate_f2 import _must

        must = _must(task)
    return TaskContext(task, must=must)


def _entry(path) -> _Entry:
    e = _CACHE.get(path)
    if e is None:
        e = _Entry(path)
        _CACHE[path] = e
        while len(_CACHE) > max(1, CACHE_SIZE):
            _CACHE.popitem(last=False)
    else:
        _CACHE.move_to_end(path)
    return e


def clear_cache():
    _CACHE.clear()


# ------------------------------------------------------------------------------------------- jobs


def job_screen_f12(path):
    """The F1/F2 screen (``generators.screen``: the oracle's Asimov fit with linearised profiles)."""
    from generators.screen import screen

    return screen(_entry(path).task)


def job_bundle_bytes(path):
    from .validate import bundle_bytes

    return bundle_bytes(_entry(path).task)


def job_f12_asimov(path, name):
    """One estimator's Asimov stage of F1 or F2 (fit, gradient, exact 95 % profiles): its Monte Carlo start."""
    e = _entry(path)
    task = e.task
    noise = e.noise_of(name)
    if task.family == "F1":
        from .validate_f1 import _asimov_stage
    else:
        from .validate_f2 import _asimov_stage
    _, st = _asimov_stage((task, name, noise))
    return st


def _f12_ready(e, names):
    """States and key objects of the estimators ``names`` for F1/F2 realisations (``validate_f1._init``)."""
    from .pipeline import ESTIMATORS

    ctx = e.context()
    states = {}
    for name in names:
        st = e.load(f"asimov_{name}.pkl")
        states[name] = st
        if name not in e.keys:
            model = e.model(name)
            if st.get("input_var") is not None:
                ctx.input_var[name] = st["input_var"]
            ctx.prepare(ESTIMATORS[name], None, asimov_noise=st.get("noise"))
            if e.task.family == "F1":
                from .keys import F1Keys

                e.keys[name] = F1Keys(ctx, model, e.task.f1["target"])
            else:
                from .keys_f2 import F2Keys

                e.keys[name] = F2Keys(e.task, model)
    return states


def job_f12_real(path, k, ests):
    """Realisation k of an F1/F2 draw for the estimators ``ests`` ('naive' included when listed)."""
    e = _entry(path)
    names = [n for n in ests if n != "naive"]
    states = _f12_ready(e, names)
    if e.task.family == "F1":
        from .validate_f1 import f1_realisation as fn
    else:
        from .validate_f2 import f2_realisation as fn
    return _jsonable(fn(e.context(), states, e.keys, k, ests=list(ests)))


def job_f3_setup(path):
    """The F3 screen's first stage: the oracle's input-noise term at the truth hypothesis' Asimov fit, then the
    truth fit with that noise model (``diagnosis.asimov_screen``), and the single-fault hypotheses."""
    from .diagnosis import fit_hypothesis, named, single_hypotheses, truth_hyp
    from .engine import NONE
    from .pipeline import ORACLE
    from .realise import transmitter_range
    from .validate import _hyp_sigma

    e = _entry(path)
    task = e.task
    ctx = e.context()
    rng = transmitter_range(task, ctx.bins.eval_idx)
    if rng:  # the screen rejects the draw before any fit (rule transmitter_range)
        return dict(range=rng, bins=ctx.bins.usage())
    th = truth_hyp(task)
    ctx.input_var.pop("oracle", None)
    first = ctx.setup_input_noise(ORACLE, th)
    model, obs = ctx.prepare(ORACLE, None)
    pr, ft = fit_hypothesis(model, obs, th, ORACLE.sensor_mode, float(ctx.t_int[0]), task.t_end,
                            warm=None if first is None else named(model.param_space(th), first.theta))
    return dict(input_var=ctx.input_var["oracle"], truth=th, truth_fit=ft, truth_sigma=_hyp_sigma(pr),
                warm=named(pr.space, ft.theta), singles=[NONE] + single_hypotheses(task, model),
                bins=ctx.bins.usage(), range=[])



def job_f3_fit(path, name, hyp, warm, pre_iter=None):
    """One hypothesis' Asimov fit by one estimator (``diagnosis.fit_many``): (FitResult, sigma)."""
    from .diagnosis import fit_hypothesis
    from .pipeline import ESTIMATORS
    from .validate import _hyp_sigma

    e = _entry(path)
    model, obs = e.asimov(name)
    ctx = e.context()
    est = ESTIMATORS[name]
    pi = pre_iter or (4 if hyp.level == 2 else 6)
    pr, fit = fit_hypothesis(model, obs, hyp, est.sensor_mode, float(ctx.t_int[0]), e.task.t_end, warm=warm,
                             pre_iter=pi)
    return fit, _hyp_sigma(pr)


def job_f3_ref_truth(path, name, hyps):
    """A reference's Asimov fit of the truth hypothesis (the warm start of its other fits), its noise estimate,
    and (R-b, R2) the AIC parameter counts of ``hyps``."""
    from .diagnosis import fit_hypothesis, named, truth_hyp
    from .pipeline import ESTIMATORS
    from .validate import _hyp_sigma, n_par_table

    e = _entry(path)
    model, obs = e.asimov(name)
    ctx = e.context()
    est = ESTIMATORS[name]
    th = truth_hyp(e.task)
    pr, fit = fit_hypothesis(model, obs, th, est.sensor_mode, float(ctx.t_int[0]), e.task.t_end)
    npar = {h.label: v for h, v in n_par_table(model, hyps).items()} if name in ("R-b", "R2") else {}
    return dict(fit=fit, sigma=_hyp_sigma(pr), warm=named(pr.space, fit.theta), noise=e.noise_of(name), n_par=npar)


def _screen_from(e, hyps):
    """A ``diagnosis.Screen`` in this worker with the Problems of ``hyps`` rebuilt on the Asimov data."""
    from .diagnosis import Screen, truth_hyp
    from .engine import Problem
    from .pipeline import ORACLE

    fits = e.load("f3_fits.pkl")
    model, obs = e.asimov("oracle")
    ctx = e.context()
    sel = {h: (Problem(model, h, obs, ORACLE.sensor_mode, float(ctx.t_int[0]), e.task.t_end), fits[h][0])
           for h in hyps}
    return Screen(fits=sel, truth=truth_hyp(e.task), dchi2={}, consistent=list(hyps), excluded=[], gray=[],
                  label="ambiguous", faults=())


def job_f3_resolves(path, consistent, option_name):
    """Does the resolving option separate every pair of the consistent set (``diagnosis.resolves``)?"""
    from .diagnosis import resolves
    from .pipeline import ORACLE

    e = _entry(path)
    scr = _screen_from(e, consistent)
    opt = next(o for o in e.task.resolving if o.name == option_name)
    return bool(resolves(e.context(), ORACLE, scr, opt))


def job_f3_profiles(path):
    """Exact 95 % profiles of an identified truth's magnitudes on its Asimov fit (``validate.magnitude_profiles``)."""
    from .diagnosis import truth_hyp
    from .validate import magnitude_profiles

    e = _entry(path)
    th = truth_hyp(e.task)
    scr = _screen_from(e, [th])
    pr_t, f_t = scr.fits[th]
    return magnitude_profiles(e.context().model(_oracle()), pr_t, f_t, th)


def _oracle():
    from .pipeline import ORACLE

    return ORACLE


def job_f3_real(path, k, ests):
    """Realisation k of an F3 draw for the estimators ``ests`` (every screened hypothesis, the far ones skipped per
    realisation by ``validate.skip_on_realisation``; 'naive' when listed)."""
    from .validate import f3_realisation

    e = _entry(path)
    ctx = e.context()
    meta = e.load("f3_state.pkl")
    state = {"asimov": {}, "input_var": {}}
    for name in ests:
        if name == "naive":
            state["naive"] = {"order": meta["naive_order"]}
            continue
        state["asimov"][name] = e.load(f"asimov_{name}.pkl")
        e.templated(name)
    return _jsonable(f3_realisation(ctx, state, k, ests=list(ests)))


# ------------------------------------------------------------------------------------------ drivers


class StageLog:
    """Timing of a driver's stages (wall clock, including the wait for workers)."""

    def __init__(self):
        self.t = {}

    def run(self, key, fn, *a, **k):
        t = time.perf_counter()
        out = fn(*a, **k)
        self.t[key] = self.t.get(key, 0.0) + time.perf_counter() - t
        return out


def _rows_by_k(rows) -> dict:
    out = {}
    for r in rows:
        out.setdefault(int(r["k"]), {})[r["est"]] = r["res"]
    return out


def _fmt_rates(plan: Plan) -> str:
    parts = []
    for st in plan.rates.values():
        if st.n == 0 and st.decision is None:
            continue
        dec = {PASS: "PASS", FAIL: "FAIL", None: "open"}[st.decision]
        parts.append(f"{st.name} {st.x}/{st.n} [{st.interval[0]:.3f},{st.interval[1]:.3f}] {dec}")
    return "; ".join(parts)


def _run_realisations(rt, ck, fn_job, need, results, prio, stage):
    """Run the (k, estimators) jobs of ``need`` ({k: [estimators]}), appending each finished job's rows."""
    jobs, ks = [], []
    for k in sorted(need):
        ests = need[k]
        if ests:
            jobs.append((fn_job, (ck.path, k, list(ests))))
            ks.append(k)
    if not jobs:
        return

    def done(i, res):
        k = ks[i]
        res = dict(res)
        secs = res.pop("_seconds", {})
        rows = [dict(k=k, est=name, res=r, s=round(secs.get(name, 0.0) + (secs.get("data", 0.0) if j == 0 else 0.0), 2))
                for j, (name, r) in enumerate(res.items())]
        ck.append_rows(rows)
        for row in roundtrip(rows):
            results.setdefault(k, {})[row["est"]] = row["res"]

    stage.run("mc_s", rt.map, jobs, prio=prio, on_result=done)


def _missing(results, ks, ests):
    need = {}
    for k in ks:
        have = results.get(k, {})
        miss = [e for e in ests if e not in have]
        if miss:
            need[k] = miss
    return need


def _sequential(rt, ck, task, rep, *, refs, oracle_rates, aggregate, fn_job, start_r2, prio, log, tag,
                min_n=BATCH, n_max=N_MAX):
    """The sequential loop shared by the families. ``aggregate(results, names, tol_ok)`` fills a fresh report and
    returns the rates' event flags; ``start_r2()`` prepares R2's Monte Carlo start when it is needed."""
    from .validate import Report

    results = {}
    for r in ck.rows():  # replayed rows (a resumed validation)
        results.setdefault(int(r["k"]), {})[r["est"]] = r["res"]
    plan = Plan(refs=tuple(refs), oracle_rates=tuple(oracle_rates), n_max=n_max, min_n=min_n)
    stage = StageLog()
    n = 0
    last = None
    for n in batches(n_max):
        t0 = time.perf_counter()
        running = plan.running()
        _run_realisations(rt, ck, fn_job, _missing(results, range(1, n + 1), running), results, prio, stage)
        final = n >= n_max
        while True:
            upto = {k: v for k, v in results.items() if k <= n}
            names = [e for e in ("oracle",) + tuple(refs) if e in plan.started]
            n_or = sum(1 for v in upto.values() if "oracle" in v)
            last = Report(task_id=task.task_id, family=task.family, stratum=task.stratum)
            flags = aggregate(last, upto, names, n_or >= N_TOL)
            plan.update(n, flags, final=final)
            if plan.r2_needed() and not plan.failed():
                log(f"[{tag}] n={n}: {', '.join(r for r in ('R-a', 'R-b') if plan.rates[r].decision == FAIL)} "
                    "failed; R2 starts and catches up")
                stage.run("asimov_R2_s", start_r2)
                plan.start("R2", n)
                _run_realisations(rt, ck, fn_job, _missing(results, range(1, n + 1), ["R2"]), results, prio, stage)
                plan.history.append(dict(n=n, note="R2 started"))
                continue
            break
        log(f"[{tag}] n={n} ({time.perf_counter() - t0:.0f} s): {_fmt_rates(plan)}")
        if plan.failed() or plan.all_passed():
            break
    rep.info["sequential"] = plan.summary()
    rep.info["sequential"]["n"] = n
    rep.timing.update(stage.t)
    return plan, results, last, n


def _finish(rep, last, plan: Plan, estimators, archetype, bundle_bytes):
    """Copy the final aggregation into ``rep`` and apply the validity rules with the sequential decisions."""
    from .validate import _validity

    for k in ("truth", "rates", "realisations"):
        v = getattr(last, k)
        if k == "truth":
            rep.truth.update(v)
        else:
            setattr(rep, k, v)
    for k, v in last.info.items():
        rep.info[k] = v
    for r in last.rejections:  # the non-rate rules at the stop (key statistics, margins, magnitudes)
        rep.reject(*r)
    rep.info["bundle_bytes"] = bundle_bytes
    _validity(rep, estimators, archetype, decisions=plan.rules())
    return rep


def _ensure(ck, name, make, loader="pkl"):
    """A checkpointed stage: load ``name`` or compute it with ``make()`` and save it."""
    if loader == "json":
        if ck.has(name):
            return ck.load_json(name)
        v = make()
        ck.save_json(name, v)
        return ck.load_json(name)
    if ck.has(name):
        return ck.load(name)
    v = make()
    ck.save(name, v)
    return v


def validate_f12(rt, ck: Checkpoint, task, prio=0, log=print, min_n=BATCH, n_max=N_MAX, tag=None):
    """Sequential F1 or F2 validation of the draw in ``ck`` (its screen is run by the caller). Returns the
    report (``validate.Report``)."""
    from .validate import APPLICABLE_REFERENCES, Report, refit_summary

    tag = tag or task.task_id
    fam = task.family
    T0 = time.perf_counter()
    rep = Report(task_id=task.task_id, family=fam, stratum=None)
    refs = APPLICABLE_REFERENCES[task.archetype]
    first = ["oracle"] + [r for r in refs if r != "R2"]
    states = {}
    todo = [n for n in first if not ck.has(f"asimov_{n}.pkl")]
    t = time.perf_counter()
    if todo:
        def saved(i, st):
            ck.save(f"asimov_{todo[i]}.pkl", st)
            log(f"[{tag}] {todo[i]} Asimov chi2 {st['asimov_chi2']:.3f} ({st['seconds']:.0f} s)")

        rt.map([(job_f12_asimov, (ck.path, n)) for n in todo], prio=prio, on_result=saved)
    for n in first:
        states[n] = ck.load(f"asimov_{n}.pkl")
    rep.timing["asimov_s"] = time.perf_counter() - t

    def start_r2():
        if not ck.has("asimov_R2.pkl"):
            st = rt.call(job_f12_asimov, ck.path, "R2", prio=prio)
            ck.save("asimov_R2.pkl", st)
            log(f"[{tag}] R2 Asimov chi2 {st['asimov_chi2']:.3f} ({st['seconds']:.0f} s)")

    if fam == "F1":
        from .validate_f1 import f1_aggregate as agg

        orates = ("deterioration",)
    else:
        from .validate_f2 import f2_aggregate as agg

        orates = ("fouling", "first_to_trigger")

    def aggregate(r, upto, names, tol_ok):
        return agg(task, r, names, upto, tol_ok=tol_ok, fixed_rules=False)

    plan, results, last, n = _sequential(rt, ck, task, rep, refs=refs, oracle_rates=orates, aggregate=aggregate,
                                         fn_job=job_f12_real, start_r2=start_r2, prio=prio, log=log, tag=tag,
                                         min_n=min_n, n_max=n_max)
    upto = {k: v for k, v in results.items() if k <= n}
    names = [e for e in ("oracle",) + tuple(refs) if e in plan.started]
    rep.info["refits"] = refit_summary(upto, names)
    nb = _ensure(ck, "bundle_bytes.json", lambda: {"bytes": rt.call(job_bundle_bytes, ck.path, prio=prio)},
                 loader="json")["bytes"]
    _finish(rep, last, plan, tuple(names) + ("naive",), task.archetype, nb)
    rep.timing["total_s"] = time.perf_counter() - T0
    log(f"[{tag}] {fam} stop at n={n}: rules {plan.rules()}; accepted {rep.accepted}; "
        f"rejections {rep.rejections[:4]}")
    return rep


def f3_screen(rt, ck: Checkpoint, task, prio=0, log=print, tag=None):
    """The F3 Asimov screen as jobs (``diagnosis.asimov_screen`` with its resolving options and magnitude
    profiles, as ``generators.screen.screen_f3``). Returns (screen summary dict, rejections, fits)."""
    from .diagnosis import pair_hypotheses, screen_labels
    from .engine import Hyp
    from .spec import ASIMOV_EXCLUDED, DET_W
    from .validate import magnitude_range

    tag = tag or task.task_id
    T0 = time.perf_counter()
    setup = _ensure(ck, "f3_setup.pkl", lambda: rt.call(job_f3_setup, ck.path, prio=prio))
    if setup.get("range"):  # a reading within 3 scan SDs of its transmitter's clip (review of 2026-09-26)
        rej = [("transmitter_range", "generator", "; ".join(setup["range"]))]
        out = dict(label=None, faults=[], consistent=[], dchi2={}, n_hypotheses=0, pairs_fitted=False,
                   bins=setup["bins"], range=setup["range"], seconds=round(time.perf_counter() - T0, 1))
        log(f"[{tag}] screen: transmitter range {setup['range']}")
        return out, rej, dict(fits={}, dchi2={}, truth=None, consistent=[], label=None, faults=(), pairs_fitted=False)
    th = setup["truth"]
    if ck.has("f3_fits.pkl"):
        fits = ck.load("f3_fits.pkl")
    else:
        fits = {th: (setup["truth_fit"], setup["truth_sigma"])}
        todo = [h for h in setup["singles"] if h not in fits]
        got = rt.map([(job_f3_fit, (ck.path, "oracle", h, setup["warm"], None)) for h in todo], prio=prio)
        fits.update(dict(zip(todo, got, strict=True)))
        chi_t = fits[th][0].chi2
        d = {h: f[0].chi2 - chi_t for h, f in fits.items()}
        level01 = [h for h in fits if h.level <= 1]
        all_excluded = all(d[h] > ASIMOV_EXCLUDED for h in level01 if h != th)
        do_pairs = task.stratum == "double" or (th.level == 2 and all_excluded)
        if do_pairs:
            singles = [s for s in setup["singles"] if s.level == 1]
            pairs = [h for h in pair_hypotheses(singles) if h not in fits and Hyp(h.faults[::-1]) not in fits]
            got = rt.map([(job_f3_fit, (ck.path, "oracle", h, setup["warm"], 4)) for h in pairs], prio=prio)
            fits.update(dict(zip(pairs, got, strict=True)))
        ck.save("f3_fits.pkl", fits)
    chi_t = fits[th][0].chi2
    d = {h: f[0].chi2 - chi_t for h, f in fits.items()}
    level01 = [h for h in fits if h.level <= 1]
    all_excluded = all(d[h] > ASIMOV_EXCLUDED for h in level01 if h != th)
    do_pairs = task.stratum == "double" or (th.level == 2 and all_excluded)
    cons, exc, gray, lab, names, reasons = screen_labels(d, th, task.stratum, do_pairs, chi_t)
    rej = [("asimov", "oracle", r) for r in reasons]
    out = dict(label=lab, faults=list(names), consistent=[h.label for h in cons],
               dchi2={h.label: round(float(v), 3) for h, v in sorted(d.items(), key=lambda kv: kv[1])[:8]},
               n_hypotheses=len(fits), pairs_fitted=bool(do_pairs), bins=setup["bins"])
    log(f"[{tag}] Asimov: label {lab} {tuple(names)}; consistent {[h.label for h in cons]}; {len(fits)} hypotheses "
        f"({time.perf_counter() - T0:.0f} s)")
    if not rej and lab == "ambiguous":
        opts = [o.name for o in task.resolving]
        res = _ensure(ck, "f3_resolving.json", lambda: dict(zip(opts, rt.map(
            [(job_f3_resolves, (ck.path, list(cons), o)) for o in opts], prio=prio), strict=True)), loader="json")
        out["resolving"] = res
        n_yes = sum(res.values())
        if n_yes < 1 or len(res) - n_yes < 2:
            rej.append(("resolving", "oracle", f"{n_yes} of {len(res)} options resolve (need >= 1 and >= 2 not)"))
    if not rej and lab == "identified":
        prof = _ensure(ck, "f3_profiles.pkl", lambda: rt.call(job_f3_profiles, ck.path, prio=prio))
        out["magnitude_profiles"] = {f: [round(float(x), 5) for x in v] for f, v in prof.items()}
        for f, (_, lo, hi) in prof.items():
            L, U = magnitude_range(task, f)
            W = (hi - lo) / (U - L)
            if W > DET_W:
                rej.append(("magnitude_W", "oracle",
                            f"{f}: W = {W:.3f} > {DET_W} (95 % interval [{lo:.4g}, {hi:.4g}])"))
    out["seconds"] = round(time.perf_counter() - T0, 1)
    return out, rej, dict(fits=fits, dchi2=d, truth=th, consistent=cons, label=lab, faults=tuple(names),
                          pairs_fitted=bool(do_pairs))


def validate_f3_seq(rt, ck: Checkpoint, task, prio=0, log=print, min_n=BATCH, n_max=N_MAX, tag=None):
    """Sequential F3 validation of the draw in ``ck``: the screen (``f3_screen``), then the Asimov fits of R-a and
    R-b of every screened hypothesis, then the realisations in batches (every estimator fits every screened
    hypothesis; ``validate.skip_on_realisation`` skips the far ones per realisation). Returns (report, stage) with
    stage 'screen' when the screen rejected the draw."""
    from .validate import (
        APPLICABLE_REFERENCES,
        F3Setup,
        Report,
        f3_aggregate,
        naive_order,
        oracle_state,
        reference_state,
        refit_summary,
    )

    tag = tag or task.task_id
    T0 = time.perf_counter()
    rep = Report(task_id=task.task_id, family="F3", stratum=task.stratum)
    t = time.perf_counter()
    out, rej, s = f3_screen(rt, ck, task, prio=prio, log=log, tag=tag)
    rep.timing["asimov_s"] = time.perf_counter() - t
    rep.info["screen"] = out
    rep.info["bins"] = out.get("bins")
    rep.info["asimov"] = {h.label: round(v, 3) for h, v in s["dchi2"].items()}
    rep.truth["label"] = s["label"]
    rep.truth["faults"] = list(s["faults"])
    if "magnitude_profiles" in out:
        rep.info["magnitude_profiles"] = out["magnitude_profiles"]
    for r in rej:
        rep.reject(*r)
    if rej:
        rep.timing["total_s"] = time.perf_counter() - T0
        return rep, "screen"
    fits = s["fits"]
    res_ok = out.get("resolving", {})
    rep.truth["resolving"] = [k for k, v in res_ok.items() if v]
    oracle_choice = next((k for k, v in res_ok.items() if v), None)
    prof = ck.load("f3_profiles.pkl") if s["label"] == "identified" else {}
    hyps = list(fits)  # every screened hypothesis, for every estimator (no pruning: review of 2026-09-26)
    ref_hyps = hyps
    refs = APPLICABLE_REFERENCES[task.archetype]
    if not ck.has("asimov_oracle.pkl"):
        ck.save("asimov_oracle.pkl", oracle_state({h: fits[h] for h in hyps}))
    if not ck.has("f3_state.pkl"):
        ck.save("f3_state.pkl", {"naive_order": naive_order(hyps), "hyps": [h.label for h in hyps]})
    st_o = ck.load("asimov_oracle.pkl")
    rep.info["skip_candidates"] = {"oracle": sorted(st_o.get("skip", {}))}
    n_par = {}

    def ref_stages(names):
        """The references' Asimov fits of their hypotheses (``ref_hyps``): every truth fit (their warm starts) in one
        round, then every other hypothesis of every reference in a second round."""
        todo = [r for r in names if not ck.has(f"asimov_{r}.pkl")]
        if todo:
            t1 = time.perf_counter()
            trs = rt.map([(job_f3_ref_truth, (ck.path, r, ref_hyps)) for r in todo], prio=prio)
            others = [h for h in ref_hyps if h != s["truth"]]
            jobs = [(job_f3_fit, (ck.path, r, h, tr["warm"], None)) for r, tr in zip(todo, trs, strict=True)
                    for h in others]
            got = rt.map(jobs, prio=prio)
            for i, (r, tr) in enumerate(zip(todo, trs, strict=True)):
                f_all = {s["truth"]: (tr["fit"], tr["sigma"])}
                f_all.update(dict(zip(others, got[i * len(others):(i + 1) * len(others)], strict=True)))
                st = reference_state({h: f_all[h] for h in ref_hyps}, tr["noise"])
                st["n_par"] = tr["n_par"]
                ck.save(f"asimov_{r}.pkl", st)
            log(f"[{tag}] {', '.join(todo)} Asimov fits of {len(ref_hyps)} hypotheses "
                f"({time.perf_counter() - t1:.0f} s)")
        for r in names:
            n_par[r] = ck.load(f"asimov_{r}.pkl").get("n_par", {})

    t = time.perf_counter()
    ref_stages([r for r in refs if r != "R2"])
    rep.timing["asimov_refs_s"] = time.perf_counter() - t
    if "R2" in refs and ck.has("asimov_R2.pkl"):
        n_par["R2"] = ck.load("asimov_R2.pkl").get("n_par", {})
    ref_choice = {r: oracle_choice for r in refs} if s["label"] == "ambiguous" else {}
    setup = F3Setup(label=s["label"], faults=tuple(s["faults"]), truth_label=s["truth"].label,
                    pairs_fitted=bool(s["pairs_fitted"]), hyps=list(fits), prof=prof,
                    resolving=list(rep.truth.get("resolving", [])), oracle_choice=oracle_choice, ref_choice=ref_choice,
                    n_par=n_par)

    def start_r2():
        ref_stages(["R2"])

    def aggregate(r, upto, names, tol_ok):
        return f3_aggregate(task, r, setup, upto, list(names) + ["naive"], tol_ok=tol_ok)

    plan, results, last, n = _sequential(rt, ck, task, rep, refs=refs, oracle_rates=("label",), aggregate=aggregate,
                                         fn_job=job_f3_real, start_r2=start_r2, prio=prio, log=log, tag=tag,
                                         min_n=min_n, n_max=n_max)
    upto = {k: v for k, v in results.items() if k <= n}
    names = [e for e in ("oracle",) + tuple(refs) if e in plan.started]
    rep.info["refits"] = refit_summary(upto, names)
    nb = _ensure(ck, "bundle_bytes.json", lambda: {"bytes": rt.call(job_bundle_bytes, ck.path, prio=prio)},
                 loader="json")["bytes"]
    _finish(rep, last, plan, tuple(names) + ("naive",), task.archetype, nb)
    rep.timing["total_s"] = time.perf_counter() - T0
    log(f"[{tag}] F3 stop at n={n}: rules {plan.rules()}; accepted {rep.accepted}; "
        f"rejections {rep.rejections[:4]}")
    return rep, "validation"


def validate_draw(rt, ck: Checkpoint, task, prio=0, log=print, min_n=BATCH, n_max=N_MAX, tag=None):
    """Sequential validation of an F1, F2 or F3 draw: (report, stage), stage 'screen' for a screen rejection."""
    if task.family == "F3":
        return validate_f3_seq(rt, ck, task, prio=prio, log=log, min_n=min_n, n_max=n_max, tag=tag)
    if task.family in ("F1", "F2"):
        return validate_f12(rt, ck, task, prio=prio, log=log, min_n=min_n, n_max=n_max, tag=tag), "validation"
    raise KeyError(task.family)


__all__ = ["Checkpoint", "open_checkpoint", "code_hash", "LocalRunner", "validate_draw", "validate_f12",
           "validate_f3_seq", "f3_screen", "roundtrip", "clear_cache", "math"]
