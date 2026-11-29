"""H3a E3 gate runner: the original admission gate on the E3 census draws (PREREG-H3A 6.6, 10.2).

REPORTED RUNS. The original gate's runner (``D:/worldparts-data/avmin/gate/gate_run.py``, outside this repository)
refuses census k outside 13000-13999 and proves each draw is the one AV-min saw. This file runs the same gate code,
from each version's census export, on census k of the E3 block (1000-2999), after the wrapper k rule of PREREG-H3A
3.3.5 (written once in ``reports/opsbench/paper/h3a/build_jobs.py`` ``accepts``):

* **The code.** ``--version-src`` names a census export (``D:/worldparts-data/census/src-<version>``). Its
  ``generators`` are imported by ``census_x.import_version`` (census_x.py loaded by ``census_reported.load_census_x``,
  which checks its SHA-256 and runs the very bytes it hashed); its ``validation`` and ``opsim`` must come from the same
  export, and the export's content hash (``validation.seqval.code_hash_full``: the gate's sources and the library
  versions) must be the one ``CODE_HASH`` records for that version.
* **The draw.** The first clean attempt of ``census_x.template_slot(("F3", "G-ind"), k)`` on the census stream with
  the public seed (``census_x.first_clean``), pickled at once to ``draw/k<k>.pkl``; its SHA-256 is recorded.
* **--stage screen** (PREREG-H3A 6.6.1, owner choice O16's default; the tol stage is not built): the version's own
  screen, ``devset.screen_draw`` (``seqval.f3_screen``) on the draw's checkpoint. Z = the screen accepts.
* **--stage full** (6.6.2): the screen's checkpoint is copied (once the screen's ``DONE.json`` exists), then
  1. *as built*: ``devset.screen_draw``, then ``devset.validate_screened`` (``seqval.validate_draw``, min_n 25,
     n_max 200), R-a under ``validation/diagnosis.py`` ``verdict``: the as-built verdict;
  2. *the regrade*: R-a regraded from the saved realisations under the nested rule, and R-b as built, as
     ``regrade_ra_nested.py`` does (``regrade_ra``; recorded), and the gate's own driver run again on a copy of the
     checkpoint (``checkpoint-corrected/``) with R-a's ``verdict`` patched to the nested rule (as ``gate_run.py
     --ra-rule nested`` does) and a runner that starts no job. If the driver reaches its stop on the saved rows, every
     rule is decided: that is the corrected verdict;
  3. *the continuation* (``--ra-corrected continue``): otherwise the same driver, jobs allowed, continues from that
     checkpoint to a decision or n_max 200. With ``regrade-only`` the corrected verdict is "undecided".
  No job starts once this full-gate job's own CPU, every start counted, reaches ``--cpu-cap-h`` (FULL_CAP_H, O5): a
  verdict not reached by then is "no verdict (cap)". The screen it is seeded from is not counted: its CPU belongs to
  the screen job, and here the screen is replayed from the checkpoint at almost no cost. Both verdicts and the CPU of
  each part are recorded.

Jobs run in this one process (``seqval.LocalRunner``, wrapped as ``gate_run.py`` ``make_runner`` wraps it: each job
timed, and a job's numerical failure re-raised as a pool worker's would be, so that ``scheduler.estimator_error``
classifies it as on the pool), at idle priority with BLAS on one thread. Nothing is written into the export: the
deadband disk cache goes to ``<out>/cache`` (seeded, when absent, from the export's own file of the same code hash,
read only), temporary files to ``<out>/tmp``, and the working directory is ``<out>``.

    PY=D:/worldparts-data/mutation/venv-branch/Scripts/python.exe
    PYTHONPATH=<run commit worktree> $PY -P research/e3_gate_run.py --stage screen --block E3 \
        --version-src D:/worldparts-data/census/src-<version> --klists KLISTS-H3A.json --klists-sha256 <digest> \
        --subsample SUBSAMPLE-H3A.json --subsample-sha256 <digest> \
        --out D:/worldparts-data/census/sealed-h3a/screen/<version>/k0<k> --k <k>
    PYTHONPATH=... $PY -P research/e3_gate_run.py --stage full ... (the same inputs) \
        --seed-from D:/worldparts-data/census/sealed-h3a/screen/<version>/k0<k> --cpu-cap-h 16.0 \
        --ra-corrected continue --out D:/worldparts-data/census/h3a-full/full/<version>/k0<k> --k <k>

The command lines are the ones ``build_jobs.py`` writes (``gate_cmd``); tests/test_e3_gate_run.py checks the k rule
below against ``build_jobs.accepts`` on the same command lines.

**Refusals (exit 2), before anything is imported or drawn:**
* the k rule (PREREG-H3A 3.3.5, 10.2.3; ``k_rule``, check for check as ``build_jobs.accepts`` states it for a gate
  job): ``--klists-sha256`` is not the SHA-256 of ``--klists``, nor ``--subsample-sha256`` of ``--subsample``; a k
  outside 1000-2999; a screen k not in the subsample or output outside ``sealed-h3a/screen/``; a full-gate k not in
  the full-gate list or output outside ``h3a-full/full/`` (O5b default);
* the command line, so that the k rule means what it says: ``--k`` one census k; every option once and as its own
  token; ``--out`` exactly ``<root>/<version>/k<k, 5 digits>`` once ``..`` is resolved (the k rule tests a string
  prefix, as accepts does); a code root whose ``.census-commit`` names neither version; for the full gate,
  ``--seed-from`` the screen output of the same version and k, ``--cpu-cap-h`` FULL_CAP_H and ``--ra-corrected``
  RA_CORRECTED, the frozen owner choices O5 and O15 (PREREG-H3A 10.8.3; the test switch takes any cap in (0, 16] and
  both readings); for the screen, none of the three. argparse's own refusals (an unknown option, ``--stage tol``,
  a block other than E3) also exit 2.
* after the code is imported and before anything is drawn: a k whose template is outside the gate's F3/G-ind frame
  (ambiguous or filtration), as gate_run.py refuses it.

**Exit codes.** 0 for every outcome (accept, reject, no verdict (cap), undecided, no clean draw); 2 a refusal; 3 a
hash or identity mismatch (census_x.py or the registry, the export's code, a saved draw or a seeded checkpoint that is
not this draw); 1 a crash only. Nothing printed names a verdict, label or fit value: standard output gets one line
that is the same for every outcome, standard error a refusal's reasons or an uncaught traceback; everything the gate
code prints goes to ``<out>/console.txt``.

**Output** (``--out``): ``e3_gate_run.jsonl`` (one line at each start and end: hashes, digests, provenance, resume
state; never a verdict), ``run.json`` (the first start), ``draw/`` (``k<k>.pkl``, ``draw.json``), ``checks.json`` (the
identity checks), ``checkpoint/`` (seqval's), ``seed.json`` (the full gate: what the start that opened the
checkpoint found to seed it from), ``gate.log`` and ``console.txt``, ``status.json`` (rewritten after each
job: phase, CPU so far), ``summary.json`` (the result), ``DONE.json`` (written last); for the full gate also
``as_built.json``, ``regrade.json`` and ``checkpoint-corrected/``. ``FAILED.json`` records a refusal after the folder
exists, or a crash.

**Resume (PREREG-H3A 9.5).** A job with ``DONE.json`` does nothing. Otherwise the draw is made again and must equal the
saved pickle; seqval resumes from its checkpoint; a finished as-built part (``as_built.json``) or regrade
(``regrade.json``) is not redone; the cap counts the CPU of every earlier start (``status.json``); ``checks.json``
and ``summary.json`` keep the seeding record of the start that opened the checkpoint (``seed.json``). An earlier
``FAILED.json`` is moved to ``superseded/``. Nothing is deleted.

**Tests** (tests/test_e3_gate_run.py) use development k only, through ``main(argv, _test=...)``: a switch that is not
on the command line, opens no k outside 13000-13499 (dev-avmin) and takes no root under D:/worldparts-data.
"""

from __future__ import annotations

import os

for _v in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):  # before numpy is imported
    os.environ.setdefault(_v, "1")

import sys  # noqa: E402

sys.dont_write_bytecode = True  # no __pycache__ in the census export this process imports

import argparse  # noqa: E402
import contextlib  # noqa: E402
import dataclasses  # noqa: E402
import hashlib  # noqa: E402
import importlib.util  # noqa: E402
import json  # noqa: E402
import math  # noqa: E402
import pickle  # noqa: E402
import shutil  # noqa: E402
import tempfile  # noqa: E402
import time  # noqa: E402
import traceback  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))


def _load(name):
    spec = importlib.util.spec_from_file_location(f"e3_gate_{name}", os.path.join(HERE, f"{name}.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# research/census_reported.py beside this file: its hashes of record, census_x loader, k-list reading and helpers
CR = _load("census_reported")

CELL = ("F3", "G-ind")  # the paired subsample's cell (PREREG-H3A 6.5; h3a/klists.py SUB_CELL)
BLOCKS = CR.BLOCKS  # {"E3": (1000, 2999)}: the one reported block this runner opens
TEST_BLOCK = (13000, 13499)  # dev-avmin (PREREG-H3A 3.1): the only k the test switch can open
SEALED = "D:/worldparts-data/census/sealed-h3a"  # PREREG-H3A 7.1 (build_jobs CFG sealed)
SCREEN_ROOT = SEALED + "/screen"  # build_jobs: CFG sealed + "/screen/"
FULL_AFTER_H3B = True  # owner choice O5b (build_jobs FULL_AFTER_H3B): the full gate writes under h3a-full/
FULL_ROOT = "D:/worldparts-data/census/h3a-full/full" if FULL_AFTER_H3B else SEALED + "/full"
SCREEN_STAGE = "screen"  # owner choice O16 (build_jobs SCREEN_STAGE): the screen only; the tol stage is not built
FULL_CAP_H = 16.0  # owner choice O5 (build_jobs FULL_CAP_H): the only --cpu-cap-h (the test switch: any in (0, 16])
RA_MODES = ("continue", "regrade-only")  # 6.6.2: the two readings of the corrected R-a verdict
RA_CORRECTED = "continue"  # owner choice O15 (build_jobs RA_CORRECTED): the only --ra-corrected (the test switch: both)
N_MAX = 200  # devset.validate_screened's n_max (the development and test sets)
SEED_WAIT_S = 24 * 3600.0  # --seed-from: the longest wait for the screen's DONE.json (gate_run.py --seed-wait-h 24)
POLL_S = 30.0
CAP = "no verdict (cap)"
# seqval.code_hash_full of each export (its gate sources, LF line ends, and the library versions) under the
# interpreter of PREREG-H3A 5.1.4 (Python 3.12.13, numpy 2.5.3, scipy 1.18.1, pandas 3.0.6, wntr 1.5.0), computed
# 2026-10-16. 6613304's equals the development gate runs' (D:/worldparts-data/avmin/gate/*/run.json, at bc70aa3).
CODE_HASH = {"0bc65c2": "ed64b3e257623db020ef374f1b776b04a464b7fe2d406f0dbd2bbca90246bf8b",
             "6613304": "d8cb15a3b28253f55bc6e3b215e668b579defd946b66aff7176890fe2ca46353"}
EXIT_REFUSED = CR.EXIT_REFUSED
EXIT_HASH = CR.EXIT_HASH


class Refused(Exception):
    """A refusal found once the code is imported (exit 2)."""


class Mismatch(Exception):
    """A hash or identity mismatch (exit 3): not the code, the draw or the checkpoint this job names."""


class CapReached(BaseException):
    """--cpu-cap-h reached: no further job starts. A BaseException, so no ``except Exception`` of the gate code can
    take it for a model's failure on the draw."""


class NeedsFit(BaseException):
    """The regrade replay needs a job, that is, a fit: the saved realisations do not decide every rule."""


def _utc():
    return CR._utc()


def _err(msg):
    CR._err(msg)


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def _plain(x):
    """JSON form (gate_run.py's): numpy scalars and arrays to Python, tuples to lists, non-finite floats as strings."""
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


def jdump(path, obj):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(_plain(obj), fh, indent=1, default=str)
    os.replace(tmp, path)


def jload(path, default=None):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return default


def settings(test=None) -> dict:
    """The block and the roots: E3 and the sealed roots, or (tests only) a development block and the test's roots."""
    if test is None:
        return dict(test=False, block=BLOCKS["E3"], screen_root=SCREEN_ROOT, full_root=FULL_ROOT,
                    seed_wait_s=SEED_WAIT_S)
    lo, hi = (int(x) for x in test["block"])
    if not TEST_BLOCK[0] <= lo <= hi <= TEST_BLOCK[1]:
        raise ValueError(f"the test switch opens development k {TEST_BLOCK[0]}-{TEST_BLOCK[1]} only, not {lo}-{hi}")
    roots = [str(test["screen_root"]).rstrip("/\\"), str(test["full_root"]).rstrip("/\\")]
    if any(CR._norm(r).startswith(CR._norm("D:/worldparts-data") + "/") for r in roots):
        raise ValueError("the test switch writes nowhere under D:/worldparts-data")
    return dict(test=True, block=(lo, hi), screen_root=roots[0], full_root=roots[1],
                seed_wait_s=float(test.get("seed_wait_s", 0.0)))


# ------------------------------------------------------------------------------------------- the command line


def parser():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter,
                                 allow_abbrev=False)
    ap.add_argument("--stage", required=True, choices=(SCREEN_STAGE, "full"))
    ap.add_argument("--block", required=True, choices=sorted(BLOCKS))
    ap.add_argument("--version-src", required=True)
    ap.add_argument("--klists", required=True)
    ap.add_argument("--klists-sha256", required=True)
    ap.add_argument("--subsample", required=True)
    ap.add_argument("--subsample-sha256", required=True)
    ap.add_argument("--seed-from", default=None)  # the full gate: the screen output it is seeded from
    ap.add_argument("--cpu-cap-h", type=float, default=None)  # the full gate: its CPU cap (O5)
    ap.add_argument("--ra-corrected", choices=RA_MODES, default=None)  # the full gate: O15
    ap.add_argument("--out", required=True)
    ap.add_argument("--k", required=True)
    return ap


def parse(argv):
    """argparse, after the two refusals census_reported.parse makes, so that the parsed command line is what
    build_jobs.accepts reads: every option once (accepts reads the first ``--k``, argparse the last) and as its own
    token (no ``--opt=value``)."""
    opts = [t for t in argv if t.startswith("--")]
    bad = sorted({t for t in opts if "=" in t} | {t for t in opts if opts.count(t) > 1})
    if bad:
        raise ValueError(f"options must be given once each and as separate tokens: {bad}")
    return parser().parse_args(argv)


def k_rule(a, ks, sub, kl_sha, sub_sha, st) -> list:
    """The wrapper k rule of PREREG-H3A 3.3.5 and 10.2.3 exactly as build_jobs.accepts states it for a gate job (same
    checks, same order, the output root as a string prefix): digests match their files; every k in the block; a
    screen k in the subsample and output under screen/; a full-gate k in the full-gate list and output under the full
    gate's root. The digests are checked against the files here, against the run log's values in accepts: the same
    check when the file is the one the jobs file names."""
    errs = []
    if a.klists_sha256 != kl_sha:
        errs.append("k-list digest: --klists-sha256 is not the SHA-256 of --klists")
    if a.subsample is not None and a.subsample_sha256 != sub_sha:
        errs.append("subsample digest: --subsample-sha256 is not the SHA-256 of --subsample")
    lo, hi = st["block"]
    if not all(lo <= k <= hi for k in ks):
        errs.append(f"k outside {lo}-{hi}")
    if a.stage in ("screen", "tol") and not (set(ks) <= set(sub["sub"]) and a.out.startswith(st["screen_root"] + "/")):
        errs.append(f"screen: k in the subsample, output under {st['screen_root']}/")
    if a.stage == "full" and not (set(ks) <= set(sub.get("full_gate_k") or [])
                                  and a.out.startswith(st["full_root"] + "/")):
        errs.append(f"full gate: k in the full-gate list, output under {st['full_root']}/")
    return errs


def version_of(src):
    """(the export's .census-commit, its version if it names one of the two, else None)."""
    commit = CR.census_commit(src)
    return commit, (commit[:7] if commit and commit[:7] in CR.VERSIONS else None)


def other_refusals(a, ks, st, version) -> list:
    """Refusals beyond the k rule, on what the command line must be for the k rule to mean what it says."""
    errs = []
    if len(ks) != 1:
        errs.append("--k: one census k")
    if version is None:
        errs.append(f"--version-src: its .census-commit names neither {' nor '.join(CR.VERSIONS)} (a census export)")
    if len(ks) == 1 and version is not None:
        k = ks[0]
        root = st["full_root"] if a.stage == "full" else st["screen_root"]
        want = f"{root}/{version}/k{k:05d}"
        if CR._norm(a.out) != CR._norm(want):  # the k rule's prefix test, after resolving ``..``, and more
            errs.append(f"--out must be {want} (this stage's root, the export's version and k) once normalised")
        if a.stage == "full" and a.seed_from is not None:
            seed = f"{st['screen_root']}/{version}/k{k:05d}"
            if CR._norm(a.seed_from) != CR._norm(seed):
                errs.append(f"--seed-from must be {seed}, the screen output of this version and k")
    if a.stage == "full":
        if a.seed_from is None or a.cpu_cap_h is None or a.ra_corrected is None:
            errs.append("the full gate needs --seed-from, --cpu-cap-h and --ra-corrected")
        if st["test"]:  # tests only: tiny caps and both readings
            if a.cpu_cap_h is not None and not (math.isfinite(a.cpu_cap_h) and 0 < a.cpu_cap_h <= FULL_CAP_H):
                errs.append(f"--cpu-cap-h: above 0 and at most {FULL_CAP_H} (the test switch)")
        else:  # PREREG-H3A 10.8.3: no option changes a cap or the corrected-R-a rule
            if a.cpu_cap_h is not None and a.cpu_cap_h != FULL_CAP_H:
                errs.append(f"--cpu-cap-h: {FULL_CAP_H}, the cap of owner choice O5 (build_jobs FULL_CAP_H)")
            if a.ra_corrected is not None and a.ra_corrected != RA_CORRECTED:
                errs.append(f"--ra-corrected: {RA_CORRECTED}, owner choice O15 (build_jobs RA_CORRECTED)")
    elif a.seed_from is not None or a.cpu_cap_h is not None or a.ra_corrected is not None:
        errs.append("the screen takes no --seed-from, --cpu-cap-h or --ra-corrected")
    return errs


def check(argv, test=None):
    """(parsed arguments, context, refusals); nothing is imported or drawn. argparse's own refusals raise
    SystemExit(2), and a repeated or ``=`` option raises ValueError."""
    st = settings(test)
    a = parse(argv)
    ks = CR.parse_k(a.k)
    if ks is None:
        return a, None, ["--k: one census k (an integer)"]
    kl, sub, kl_sha, sub_sha, errs = CR.load_inputs(a)  # the files' own bytes, hashed and parsed
    if kl is not None and sub is not None:
        errs += k_rule(a, ks, sub, kl_sha, sub_sha, st)
    commit, version = version_of(a.version_src)
    errs += other_refusals(a, ks, st, version)
    ctx = dict(st=st, k=ks[0], klists_sha256=kl_sha, subsample_sha256=sub_sha, commit=commit, version=version)
    return a, ctx, errs


def k_rule_errors(argv, test=None) -> list:
    """The k rule alone on a command line (tests: compared with build_jobs.accepts on the same jobs)."""
    st = settings(test)
    a = parse(argv)
    ks = CR.parse_k(a.k)
    if ks is None:
        return ["--k: one census k (an integer)"]
    kl, sub, kl_sha, sub_sha, errs = CR.load_inputs(a)
    if errs:
        return errs
    return k_rule(a, ks, sub, kl_sha, sub_sha, st)


# ------------------------------------------------------------------------------------------- the code, the draw


def import_export(cx, src, version):
    """census_x.import_version (the export first on sys.path, ``generators`` from it, the census stream registered),
    then: ``validation`` and ``opsim`` from the same export, and its content hash the one recorded for the version."""
    try:
        info = cx.import_version(src)
    except SystemExit as e:  # census_x's own identity check of the code root
        raise Mismatch(str(e.code)) from None
    import opsim
    import validation
    import validation.seqval as S

    root = CR._norm(info["src"])
    for mod in (validation, opsim):
        got = CR._norm(os.path.dirname(mod.__file__))
        if not got.startswith(root + "/"):
            raise Mismatch(f"{mod.__name__} imported from {got}, not from {root}")
    if info["version"] != version:
        raise Mismatch(f"{src}: version {info['version']}, not {version}")
    h = S.code_hash_full()
    if h != CODE_HASH[version]:
        raise Mismatch(f"the export's content hash (seqval.code_hash_full) is {h}; e3_gate_run.CODE_HASH records "
                       f"{CODE_HASH[version]} for {version}")
    return dict(info, validation=CR._norm(os.path.dirname(validation.__file__)),
                opsim=CR._norm(os.path.dirname(opsim.__file__)), seqval_code_hash_full=h,
                libraries=S.library_versions())


def in_scope_slot(cx, k):
    """The census slot of k; refused when the gate's F3/G-ind frame does not hold it (as gate_run.py draw())."""
    slot = cx.template_slot(CELL, k)
    if slot.stratum == "ambiguous" or slot.archetype == "filtration":
        raise Refused(f"k{k}: slot out of the gate's frame (stratum {slot.stratum}, archetype {slot.archetype})")
    return slot


def redirect_writes(out, src, log):
    """Keep every write out of the export (as gate_run.py redirect_writes): the deadband disk cache to <out>/cache
    (seeded, when absent, from the export's own file of the same code hash: read only, a deterministic function of
    the code), temporary files to <out>/tmp, the working directory to <out>."""
    import validation.bins as bins

    cache = os.path.join(out, "cache")
    bins._DB_CACHE_DIR = cache
    bins.deadband_cache_path.cache_clear()
    path = bins.deadband_cache_path()
    os.makedirs(cache, exist_ok=True)
    seeded = None
    seed = os.path.join(src, "validation", "_cache", os.path.basename(path))
    if not os.path.exists(path) and os.path.exists(seed):
        try:
            with open(seed, encoding="utf-8") as fh:
                json.load(fh)  # a readable copy only
            shutil.copyfile(seed, path + ".seed.tmp")
            os.replace(path + ".seed.tmp", path)
            seeded = dict(source=CR._norm(seed), sha256=sha256_file(path))
        except (OSError, ValueError) as e:
            log(f"deadband cache not seeded ({e!r}); curves are computed as needed")
    tmp = os.path.join(out, "tmp")
    os.makedirs(tmp, exist_ok=True)
    tempfile.tempdir = tmp
    os.environ["TMP"] = os.environ["TEMP"] = os.environ["TMPDIR"] = tmp
    os.chdir(out)
    return dict(deadband_cache=CR._norm(path), deadband_seeded_from=seeded, tempdir=CR._norm(tmp), cwd=CR._norm(out))


def draw(cx, slot, k, out, log):
    """The first clean attempt on the census stream with the public seed, pickled at once (PREREG-H3A 10.2.2).
    Returns (task or None, pickle path, info); a saved pickle of an earlier start must be this draw's."""
    from generators.cells import PUBLIC_SEED, realisation_seed

    t0, c0 = time.perf_counter(), time.process_time()
    task, att, redraws = cx.first_clean(slot, PUBLIC_SEED, "census")
    d = os.path.join(out, "draw")
    os.makedirs(d, exist_ok=True)
    info = dict(k=k, cell=list(CELL), slot=dataclasses.asdict(slot) if dataclasses.is_dataclass(slot) else vars(slot),
                set_seed=PUBLIC_SEED, stream="census", attempt=att, redraws=redraws)
    if task is None:
        info.update(status="no clean draw", seconds=dict(wall_s=time.perf_counter() - t0,
                                                         cpu_s=time.process_time() - c0))
        if not os.path.exists(os.path.join(d, "draw.json")):
            jdump(os.path.join(d, "draw.json"), info)
        log(f"k{k}: no clean draw in {len(redraws)} attempts")
        return None, None, info
    data = pickle.dumps(task, protocol=pickle.HIGHEST_PROTOCOL)  # at once, before anything touches the task
    sha = hashlib.sha256(data).hexdigest()
    pkl = os.path.join(d, f"k{k}.pkl")
    if os.path.exists(pkl):
        have = sha256_file(pkl)
        if have != sha:
            raise Mismatch(f"{pkl} ({have[:16]}) is not this draw ({sha[:16]})")
    else:
        with open(pkl + ".tmp", "wb") as fh:
            fh.write(data)
        os.replace(pkl + ".tmp", pkl)
    info.update(status="ok", realisation_seed=realisation_seed(PUBLIC_SEED, "census", slot.cell, slot.cell_slot, att),
                task_seed=int(task.seed), realisation_rng="numpy default_rng([task.seed, 7919, k]) for realisation k",
                task_id=task.task_id, generator=task.generator, archetype=task.archetype, stratum=task.stratum,
                faults=[dict(name=f.name, target=f.target, magnitude=f.magnitude, mode=f.mode, sign=f.sign,
                             t_start=f.t_start, beta=f.beta) for f in task.faults],
                pickle=CR._norm(pkl), pickle_sha256=sha,
                seconds=dict(wall_s=time.perf_counter() - t0, cpu_s=time.process_time() - c0))
    if not os.path.exists(os.path.join(d, "draw.json")):
        jdump(os.path.join(d, "draw.json"), info)
    log(f"k{k}: drawn at attempt {att} ({len(redraws)} redraws), {task.task_id}, pickle {sha[:16]}")
    return task, pkl, info


def wait_for(folder, wait_s, log):
    """Wait for <folder>/DONE.json (True) or FAILED.json (False); None after ``wait_s`` seconds."""
    t_end = time.time() + wait_s
    said = False
    while True:
        if os.path.exists(os.path.join(folder, "DONE.json")):
            return True
        if os.path.exists(os.path.join(folder, "FAILED.json")):
            return False
        if time.time() >= t_end:
            return None
        if not said:
            log(f"waiting for {folder} to finish (its DONE.json), at most {wait_s / 3600:.1f} h")
            said = True
        time.sleep(min(POLL_S, max(t_end - time.time(), 0.0)))


def prepare_checkpoint(out, pkl, info, seed_from, wait_s, log):
    """The draw's seqval checkpoint (<out>/checkpoint): copied from the screen output ``seed_from`` when given and no
    checkpoint exists yet (once its DONE.json exists; that screen must be of this very draw), else opened as it is.
    What the start that opened it found (seeded, from where, how many rows; or why not) goes to <out>/seed.json.
    A checkpoint of other code, or whose task.pkl is not this draw, is a mismatch (exit 3)."""
    from validation.seqval import code_hash, open_checkpoint

    ckp = os.path.join(out, "checkpoint")
    seeded = None
    if seed_from and not os.path.isdir(ckp):
        ok = wait_for(seed_from, wait_s, log)
        src = os.path.join(seed_from, "checkpoint")
        if ok and os.path.isdir(src):
            sd = jload(os.path.join(seed_from, "draw", "draw.json"), {}) or {}
            tp = os.path.join(src, "task.pkl")
            if sd.get("pickle_sha256") != info["pickle_sha256"] or not os.path.exists(tp) \
                    or sha256_file(tp) != info["pickle_sha256"]:
                raise Mismatch(f"--seed-from {seed_from} is the screen of another draw")
            tmp = ckp + ".seed-tmp"
            if os.path.exists(tmp):  # a copy cut short by a restart
                CR._supersede(tmp, os.path.join(out, "superseded", os.path.basename(tmp)))
            shutil.copytree(src, tmp, ignore=shutil.ignore_patterns("*.tmp"))
            os.replace(tmp, ckp)
            rows = jsonl(os.path.join(ckp, "realisations.jsonl"))
            seeded = dict(source=CR._norm(src), files=sorted(os.listdir(ckp)), rows=len(rows))
            log(f"checkpoint seeded from {src} ({len(seeded['files'])} files, {len(rows)} rows)")
        else:
            log(f"checkpoint NOT seeded: {seed_from} {'failed' if ok is False else 'did not finish in time'}; "
                "the gate computes every stage itself")
            seeded = dict(source=None, reason="failed" if ok is False else "not finished in time")
        jdump(os.path.join(out, "seed.json"), seeded)  # kept for every later start (the checkpoint then exists)
    meta = jload(os.path.join(ckp, "meta.json"), {}) or {}
    if meta.get("code") not in (None, code_hash()):
        raise Mismatch(f"{ckp} was computed under code {meta.get('code')}, this export runs {code_hash()}")
    ck = open_checkpoint(ckp, log)
    tp = ck.file("task.pkl")
    if os.path.exists(tp):
        have = sha256_file(tp)
        if have != info["pickle_sha256"]:
            raise Mismatch(f"{tp} ({have[:16]}) is not this draw ({info['pickle_sha256'][:16]})")
    else:
        shutil.copyfile(pkl, tp + ".tmp")
        os.replace(tp + ".tmp", tp)
    if not ck.has("draw.json"):  # what scheduler.job_draw records
        ck.save_json("draw.json", dict(status="ok", faults=info["faults"], attempt=info["attempt"]))
    return ck, seeded


def jsonl(path):
    """The complete JSON lines of ``path`` (a line torn by a kill is skipped, as seqval's Checkpoint.rows does)."""
    out = []
    if os.path.isfile(path):
        with open(path, encoding="utf-8") as fh:
            for ln in fh:
                if ln.strip():
                    try:
                        out.append(json.loads(ln))
                    except ValueError:
                        continue
    return out


# ------------------------------------------------------------------------------------------- CPU and the runner


class Account:
    """The CPU of this job over every start (``status.json``, rewritten after each job): the cap counts all of it,
    and each part of the full gate (as built, regrade, continuation) its own share."""

    def __init__(self, path, state):
        self.path = path
        self.state = dict(state or {})
        self.before = float(self.state.get("cpu_total_s") or 0.0)
        self.parts = {p: float(v) for p, v in (self.state.get("cpu_parts_s") or {}).items()}
        self.mark = time.process_time()
        self.part = None

    def total(self):
        """Every earlier start's CPU and this process's own, imports included."""
        return self.before + time.process_time()

    def _tick(self):
        now = time.process_time()
        if self.part:
            self.parts[self.part] = self.parts.get(self.part, 0.0) + now - self.mark
        self.mark = now

    def begin(self, part):
        self._tick()
        self.part = part
        self.save()

    def save(self, **kw):
        self._tick()
        self.state.update(kw, time_utc=_utc(), part=self.part, cpu_total_s=round(self.total(), 3),
                          cpu_parts_s={p: round(v, 3) for p, v in self.parts.items()})
        try:
            jdump(self.path, self.state)
        except OSError:
            pass


def job_kind(fn, args):
    """A job's name for the CPU table (gate_run.py's)."""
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


def make_runner(acct, cap_s=None, no_fit=False):
    """seqval.LocalRunner (jobs in this process, in order), as gate_run.py make_runner wraps it: each job timed, and a
    job's numerical failure (scheduler.draw_failures) re-raised with a _RemoteTraceback cause, as a pool worker's is,
    so that scheduler.estimator_error classifies it as on the pool. Here also: no job starts once ``acct`` reaches
    ``cap_s`` CPU seconds (CapReached), and with ``no_fit`` no job starts at all (NeedsFit: the regrade replay)."""
    from concurrent.futures.process import _RemoteTraceback

    from generators.scheduler import draw_failures
    from validation.seqval import LocalRunner

    fails = draw_failures()

    class Runner(LocalRunner):
        def __init__(self):
            self.jobs = {}

        def _run(self, fn, args):
            key = job_kind(fn, args)
            if no_fit:
                raise NeedsFit(key)
            if cap_s is not None and acct.total() >= cap_s:
                raise CapReached(f"{acct.total():.0f} CPU-s of {cap_s:.0f} used before {key}")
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
                acct.save(last_job=key)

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

    return Runner()


# ------------------------------------------------------------------------------------------- the gate


def _report(task, rep):
    from generators.devset import report_summary

    seq = rep.info.get("sequential", {})
    return dict(report=report_summary(task, rep), n_real=seq.get("n"), rules=seq.get("rules"),
                started=seq.get("started"), magnitude_truth=(rep.truth or {}).get("magnitudes"),
                magnitude_stats=rep.info.get("magnitude_stats"))


def stage_screen(rt, ck, task, tag, log):
    """Each version's own screen (PREREG-H3A 6.6.1): ``devset.screen_draw``; a model that cannot evaluate the draw
    rejects it (rule 'error', as devset.to_screened); any other exception stops the job."""
    from generators.devset import screen_draw
    from generators.scheduler import estimator_error

    t0, c0 = time.perf_counter(), time.process_time()
    try:
        rej, sc = screen_draw(rt, ck, task, 0, log, tag)
    except Exception as e:
        if not estimator_error(e):
            raise
        rej, sc = [("error", "screen", repr(e))], None
    return dict(stage="screen", verdict="reject" if rej else "accept", accepted=not rej, screen=sc,
                screen_rejections=[list(r) for r in rej],
                screen_seconds=dict(wall_s=time.perf_counter() - t0, cpu_s=time.process_time() - c0))


def validate(rt, ck, task, tag, log):
    """The full gate as gate_run.py stage_full runs it: ``devset.screen_draw``, then ``devset.validate_screened``
    (min_n 25, n_max 200). A model that cannot evaluate the draw rejects it (rule 'error'); any other exception, and
    CapReached or NeedsFit from the runner, leaves this function."""
    from generators.devset import screen_draw, validate_screened
    from generators.scheduler import estimator_error

    out = {}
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
            rep, stage, rej2, ok = validate_screened(rt, ck, task, 0, log, tag, N_MAX)
            out.update(stage_reached=stage, accepted=bool(ok), rejections=[list(r) for r in rej2], **_report(task, rep))
        except Exception as e:
            if not estimator_error(e):
                raise
            out.update(stage_reached="validation", accepted=False, rejections=[["error", "validation", repr(e)]],
                       trace=traceback.format_exc())
    out["verdict"] = "accept" if out["accepted"] else "reject"
    return out


def verdict_nested(chi2, c_hat, allow_pairs):
    """R-a's consistent set under the nested reading of its rule (validation/spec.py:49, 'a hypothesis is preferred
    over a simpler one only if it improves chi2 by >= 9'), exactly as regrade_ra_nested.py verdict_nested and
    gate_run.py patch_ra_nested: a single is admitted only if it improves on `none` by >= 9 (scaled chi2); admitted
    singles within < 9 of the best admitted single form the set, else `none`; pairs (only where fitted) replace that
    answer only if the best pair improves on its best score by >= 9."""
    from validation.spec import RA_DCHI2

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


_PATCH = {}  # the gate's own verdict() once patch_ra_nested has replaced it


def gate_verdict():
    """``validation.diagnosis.verdict`` as built (also after patch_ra_nested)."""
    if "original" in _PATCH:
        return _PATCH["original"]
    from validation.diagnosis import verdict

    return verdict


def patch_ra_nested(log):
    """The corrected R-a rule at run time (as gate_run.py --ra-rule nested): validation.diagnosis.verdict and the
    name validation.validate imported are replaced by a function that answers R-a under ``verdict_nested`` and every
    other rule with the gate's own verdict(). The gate code on disk is unchanged."""
    if _PATCH:
        return
    import validation.diagnosis as D
    import validation.validate as V

    original = D.verdict

    def verdict(chi2, rule, n_par=None, c_hat=1.0, allow_pairs=True):
        if rule == "R-a":
            return verdict_nested(chi2, c_hat, allow_pairs)
        return original(chi2, rule, n_par=n_par, c_hat=c_hat, allow_pairs=allow_pairs)

    D.verdict = verdict
    V.verdict = verdict
    _PATCH["original"] = original
    log("CORRECTED R-a RULE: R-a uses the nested rule (patched verdict); every other rule is the gate's own")


def regrade_ra(ck_path, truth, pairs_fitted):
    """R-a regraded from a checkpoint's saved realisations under the gate's rule as built ('frozen') and the nested
    rule ('nested'), and R-b as built, exactly as regrade_ra_nested.py grade_run does: the gate's own label_of,
    validate._answer, grade.grade_diagnosis and sequential.decide (Clopper-Pearson against REFERENCE_PASS) at every
    batch boundary (25, 50, ...); chi2 divided by c_hat = max(1, reduced chi2 of the estimator's best fit). No fit.
    ``truth``: the as-built report's truth with the gate's tolerances (None when the gate stopped before)."""
    from validation.diagnosis import label_of
    from validation.grade import grade_diagnosis
    from validation.sequential import decide
    from validation.spec import REFERENCE_PASS
    from validation.validate import _answer, _hyp_by_label

    verdict = gate_verdict()
    out = {"truth": truth, "pairs_fitted": bool(pairs_fitted)}
    if truth is None:
        out["note"] = "no truth with tolerances (the gate stopped before validation)"
        return out
    with open(os.path.join(ck_path, "f3_fits.pkl"), "rb") as fh:
        hyps = list(pickle.load(fh))
    n_par = {}
    for est in ("R-b", "R2"):
        p = os.path.join(ck_path, f"asimov_{est}.pkl")
        if os.path.exists(p):
            with open(p, "rb") as fh:
                n_par[est] = pickle.load(fh).get("n_par", {})
    rows = {}
    for r in jsonl(os.path.join(ck_path, "realisations.jsonl")):
        rows.setdefault(r["k"], {})[r["est"]] = r["res"]
    byl = _hyp_by_label(hyps)

    def npar(est):
        if est not in ("R-b", "R2"):
            return None
        return {byl[lab]: v for lab, v in n_par.get(est, {}).items() if lab in byl}

    for est in ("R-a", "R-b"):
        ks = sorted(k for k in rows if est in rows[k])
        res = {"frozen": [], "nested": []}
        cats = {"frozen": {}, "nested": {}}
        for k in ks:
            r = rows[k][est]
            chi2 = {byl[lab]: v["chi2"] for lab, v in r.items() if lab in byl}
            best = min(r.values(), key=lambda v: v["chi2"])
            c_hat = max(1.0, best["chi2"] / max(best["dof"], 1))
            sets = {"frozen": verdict(chi2, est, n_par=npar(est), c_hat=c_hat, allow_pairs=bool(pairs_fitted))}
            if est == "R-a":
                sets["nested"] = verdict_nested(chi2, c_hat, bool(pairs_fitted))
            for rule, V in sets.items():
                lab, names = label_of(V)
                mags = {}
                if lab in ("identified", "target_ambiguous") and V:
                    mags = r[min(V, key=lambda h: chi2[h]).label]["mags"]
                ok, cat = grade_diagnosis(_answer(lab, names, mags, None), truth)
                res[rule].append(bool(ok))
                cats[rule][cat] = cats[rule].get(cat, 0) + 1
        out[est] = {}
        for rule, flags in res.items():
            if est == "R-b" and rule == "nested":
                continue
            seq = [{"n": n, "pass": sum(flags[:n]), "decision": decide(sum(flags[:n]), n, REFERENCE_PASS) or "open"}
                   for n in range(25, len(flags) + 1, 25)]
            out[est][rule] = {"n": len(flags), "pass": sum(flags), "categories": cats[rule], "sequential": seq}
    return out


def replay_state(e, task):
    """Where the regrade replay needed a job (from the frames of the NeedsFit traceback; nothing is changed). If the
    gate had already made its decision, accepted the draw and only R2 on the bundle's r1-r3 was left (seqval
    _r2_first_three, which changes no decision), the corrected verdict is decided; else the rule state of the
    sequential loop (seqval _sequential: its plan) at its last batch."""
    frames = {f.f_code.co_name: f for f, _ in traceback.walk_tb(e.__traceback__)}
    if "_r2_first_three" in frames:
        rep = frames["_r2_first_three"].f_locals.get("rep")
        if rep is not None and rep.accepted:
            res = dict(stage_reached="validation", accepted=True, rejections=[list(r) for r in rep.rejections],
                       **_report(task, rep), verdict="accept",
                       note="R2 on the bundle's r1-r3 was not run: it changes no decision (seqval _r2_first_three)")
            return dict(decided=True, result=res)
    seq = frames.get("_sequential")
    plan = seq.f_locals.get("plan") if seq is not None else None
    if plan is None:
        return dict(decided=False, at="outside the sequential loop")
    last = plan.history[-1]["n"] if plan.history else None
    return dict(decided=False, at="the sequential realisations", decided_upto_n=last,
                next_batch_n=seq.f_locals.get("n"), rules=plan.rules(),
                rates={r: s.summary() for r, s in plan.rates.items()})


def as_built(rt, ck, task, tag, log):
    try:
        return validate(rt, ck, task, tag, log)
    except CapReached as e:
        log(f"cap reached in the as-built run: {e}")
        return dict(verdict=CAP, cap=str(e))


def corrected(out, task, tag, ab, mode, acct, cap_s, log):
    """The corrected R-a verdict (PREREG-H3A 6.6.2), after the as-built part ``ab``: the regrade (``regrade_ra``
    recorded; the gate's own driver replayed under the nested rule with a runner that starts no job), then, if the
    replay does not reach its stop and ``mode`` is 'continue', the continuation from the same checkpoint within the
    cap. The regrade is saved (regrade.json) and not redone at a restart."""
    if ab["verdict"] == CAP:
        return dict(verdict=CAP, source="the as-built run reached the cap")
    if ab.get("stage_reached") == "screen":
        return dict(verdict=ab["verdict"], source="the screen (R-a does not enter the screen)")
    ckp, ckc = os.path.join(out, "checkpoint"), os.path.join(out, "checkpoint-corrected")
    rg_path = os.path.join(out, "regrade.json")
    rg = jload(rg_path)
    if rg is None:
        acct.begin("regrade")
        truth = ((ab.get("report") or {}).get("truth")) or None
        rg = dict(summary=regrade_ra(ckp, truth, ((ab.get("screen") or {}).get("pairs_fitted"))))
        if not os.path.isdir(ckc):
            tmp = ckc + ".tmp"
            if os.path.exists(tmp):  # a copy cut short by a restart
                CR._supersede(tmp, os.path.join(out, "superseded", os.path.basename(tmp)))
            shutil.copytree(ckp, tmp, ignore=shutil.ignore_patterns("*.tmp"))
            os.replace(tmp, ckc)
        patch_ra_nested(log)
        from validation.seqval import open_checkpoint

        rt = make_runner(acct, no_fit=True)
        try:
            rg.update(decided=True, result=validate(rt, open_checkpoint(ckc, log), task, tag, log))
        except NeedsFit as e:
            rg.update(replay_state(e, task), needs=str(e))
        rg["jobs"] = rt.jobs
        acct.save()
        rg["cpu_s"] = acct.parts.get("regrade", 0.0)
        jdump(rg_path, rg)
        rg = jload(rg_path)
        log(f"regrade: {'decided' if rg['decided'] else 'not every rule decided'}")
    if rg["decided"]:
        return dict(verdict=rg["result"]["verdict"], source="regrade", result=rg["result"])
    if mode == "regrade-only":
        return dict(verdict="undecided", source="regrade-only: the saved realisations do not decide every rule")
    patch_ra_nested(log)
    from validation.seqval import open_checkpoint

    acct.begin("continuation")
    rt = make_runner(acct, cap_s=cap_s)
    try:
        res = validate(rt, open_checkpoint(ckc, log), task, tag, log)
        return dict(verdict=res["verdict"], source="continuation", result=res, jobs=rt.jobs)
    except CapReached as e:
        log(f"cap reached in the continuation: {e}")
        return dict(verdict=CAP, source="continuation", cap=str(e), jobs=rt.jobs)


def stage_full(ck, task, a, out, acct, log, tag):
    """As built, then the corrected R-a verdict, within the cap (PREREG-H3A 6.6.2, 6.6.4, 10.2.5)."""
    cap_s = float(a.cpu_cap_h) * 3600.0
    ab_path = os.path.join(out, "as_built.json")
    ab = jload(ab_path)
    if ab is None:
        acct.begin("as_built")
        rt = make_runner(acct, cap_s=cap_s)
        ab = as_built(rt, ck, task, tag, log)
        ab["jobs"] = rt.jobs
        acct.save()
        ab["cpu_s"] = acct.parts.get("as_built", 0.0)
        jdump(ab_path, ab)
        ab = jload(ab_path)
    log(f"as-built part done ({ab.get('cpu_s', 0.0):.0f} CPU-s)")
    cor = corrected(out, task, tag, ab, a.ra_corrected, acct, cap_s, log)
    acct.begin(None)
    res = {k: v for k, v in ab.items() if k not in ("jobs", "cpu_s")}
    res.update(stage="full", verdicts=dict(as_built=ab["verdict"], corrected=cor["verdict"]), corrected=cor,
               regrade=jload(os.path.join(out, "regrade.json")), cap_h=a.cpu_cap_h, ra_corrected=a.ra_corrected,
               cpu_parts_s=dict(acct.parts), as_built_jobs=ab.get("jobs"))
    return res


# ------------------------------------------------------------------------------------------- the job


class Log:
    """The gate's log: <out>/gate.log only (never the console)."""

    def __init__(self, path):
        self.path = path

    def __call__(self, *parts):
        msg = " ".join(str(p) for p in parts)
        with open(self.path, "a", encoding="utf-8", newline="\n") as fh:
            fh.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')} [cpu {time.process_time():.0f}s] {msg}\n")


@contextlib.contextmanager
def quiet(path):
    """Everything this process writes to standard output and standard error, from Python or from C, goes to ``path``
    while the gate runs; both are restored on the way out, so that an uncaught traceback reaches the real stderr."""
    sys.stdout.flush()
    sys.stderr.flush()
    fh = open(path, "a", encoding="utf-8")
    saved = (os.dup(1), os.dup(2))
    try:
        os.dup2(fh.fileno(), 1)
        os.dup2(fh.fileno(), 2)
        with contextlib.redirect_stdout(fh), contextlib.redirect_stderr(fh):
            yield
    finally:
        with contextlib.suppress(Exception):
            sys.stdout.flush()
            sys.stderr.flush()
        fh.flush()
        os.dup2(saved[0], 1)
        os.dup2(saved[1], 2)
        os.close(saved[0])
        os.close(saved[1])
        fh.close()


def provenance(info, ctx, a, st):
    return dict(export=info["src"], commit=info["commit"], version=info["version"], generators=info["code"],
                validation=info["validation"], opsim=info["opsim"],
                seqval_code_hash_full=info["seqval_code_hash_full"], libraries=info["libraries"],
                python=sys.executable, python_version=sys.version, census_x_sha256=CR.CENSUS_X_SHA256,
                registry_sha256=CR.REGISTRY_SHA256, wrapper_sha256=sha256_file(os.path.abspath(__file__)),
                census_reported_sha256=sha256_file(os.path.join(HERE, "census_reported.py")),
                klists=CR._norm(a.klists), klists_sha256=ctx["klists_sha256"], subsample=CR._norm(a.subsample),
                subsample_sha256=ctx["subsample_sha256"], test=st["test"], block=list(st["block"]),
                env={v: os.environ.get(v) for v in ("PYTHONPATH", "OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS",
                                                    "MKL_NUM_THREADS", "PYTHONDONTWRITEBYTECODE", "PYTHONHASHSEED")})


def work(cx, a, ctx, info, slot, out, acct, log, argv):
    """The job, once the code is imported and the output folder is open; returns the summary."""
    st, k = ctx["st"], ctx["k"]
    T0, started = time.perf_counter(), _utc()
    redirect = redirect_writes(out, info["src"], log)
    from generators.scheduler import idle_priority

    try:
        idle_priority()
    except OSError as e:
        log(f"idle priority not set ({e!r})")
    prov = provenance(info, ctx, a, st)
    if not os.path.exists(os.path.join(out, "run.json")):
        jdump(os.path.join(out, "run.json"), dict(argv=argv, args=vars(a), started_utc=started, provenance=prov,
                                                  redirect=redirect))
    log(f"=== {a.stage} k{k} at {info['version']} ({info['src']}); seqval hash {prov['seqval_code_hash_full'][:16]}; "
        f"deadband cache {redirect['deadband_cache']} (seeded from {redirect['deadband_seeded_from']})")
    acct.save(phase="draw")
    task, pkl, dinfo = draw(cx, slot, k, out, log)
    checks = dict(census_x_sha256=CR.CENSUS_X_SHA256, export_commit=info["commit"], generators=info["code"],
                  validation=info["validation"], opsim=info["opsim"],
                  code_hash=dict(got=info["seqval_code_hash_full"], recorded=CODE_HASH[info["version"]]),
                  pickle_sha256=dinfo.get("pickle_sha256"), ok=True)
    if task is None:
        jdump(os.path.join(out, "checks.json"), checks)
        result = dict(stage=a.stage, verdict="no clean draw", redraws=dinfo["redraws"])
    else:
        acct.save(phase="checkpoint")
        ck, _ = prepare_checkpoint(out, pkl, dinfo, a.seed_from if a.stage == "full" else None, st["seed_wait_s"],
                                   log)
        checks["seeded"] = jload(os.path.join(out, "seed.json"))  # the first start's record (None for a screen)
        jdump(os.path.join(out, "checks.json"), checks)
        tag = f"{task.task_id} k{k} {info['version']}"
        if a.stage == "full":
            result = stage_full(ck, task, a, out, acct, log, tag)
        else:
            acct.begin("screen")
            result = stage_screen(make_runner(acct), ck, task, tag, log)
            acct.begin(None)
    acct.save(phase="done")
    meta = jload(os.path.join(out, "checkpoint", "meta.json"), {}) or {}
    return dict(run=os.path.basename(out), stage=a.stage, k=k, version=info["version"], provenance=prov, draw=dinfo,
                checks=checks, result=result, cpu_s=acct.total(), cpu_parts_s=dict(acct.parts),
                wall_s=time.perf_counter() - T0, started_utc=started, ended_utc=_utc(),
                checkpoint=CR._norm(os.path.join(out, "checkpoint")), code_hash_checkpoint=meta.get("code"))


def run(cx, a, ctx, argv):
    st, k = ctx["st"], ctx["k"]
    try:  # the code, before anything is written
        info = import_export(cx, a.version_src, ctx["version"])
        slot = in_scope_slot(cx, k)
    except Mismatch as e:
        _err(f"identity mismatch: {e}")
        return EXIT_HASH
    except Refused as e:
        _err(f"refused: {e}")
        return EXIT_REFUSED
    out = os.path.abspath(a.out)
    os.makedirs(out, exist_ok=True)
    events = os.path.join(out, "e3_gate_run.jsonl")
    sup = os.path.join(out, "superseded")
    CR.heal_jsonl(events, sup)
    line = f"e3_gate_run --stage {a.stage} k{k} ({ctx['version']}): finished"
    if os.path.exists(os.path.join(out, "DONE.json")):
        CR._append(events, dict(event="start", time_utc=_utc(), argv=argv, done_before=True))
        CR._append(events, dict(event="end", time_utc=_utc()))
        print(line, flush=True)
        return 0
    if os.path.exists(os.path.join(out, "FAILED.json")):  # an earlier start that failed: kept aside
        CR._supersede(os.path.join(out, "FAILED.json"), os.path.join(sup, "FAILED.json"))
    prior = jload(os.path.join(out, "status.json"), {}) or {}
    acct = Account(os.path.join(out, "status.json"), dict(prior, pid=os.getpid()))
    log = Log(os.path.join(out, "gate.log"))
    resume = dict(checkpoint=os.path.isdir(os.path.join(out, "checkpoint")),
                  as_built=os.path.exists(os.path.join(out, "as_built.json")),
                  regrade=os.path.exists(os.path.join(out, "regrade.json")), cpu_before_s=prior.get("cpu_total_s"))
    CR._append(events, dict(event="start", time_utc=_utc(), argv=argv, test=st["test"], block=list(st["block"]),
                            version=ctx["version"], export=info["src"],
                            seqval_code_hash_full=info["seqval_code_hash_full"], census_x_sha256=CR.CENSUS_X_SHA256,
                            klists_sha256=ctx["klists_sha256"], subsample_sha256=ctx["subsample_sha256"],
                            resume=resume))
    cwd = os.getcwd()
    try:
        with quiet(os.path.join(out, "console.txt")):
            summary = work(cx, a, ctx, info, slot, out, acct, log, argv)
    except (Mismatch, Refused) as e:
        code = EXIT_HASH if isinstance(e, Mismatch) else EXIT_REFUSED
        log(f"stopped ({code}): {e}")
        jdump(os.path.join(out, "FAILED.json"), dict(exit=code, reason=str(e), time_utc=_utc()))
        CR._append(events, dict(event="end", time_utc=_utc(), exit=code))
        _err(f"{'identity mismatch' if code == EXIT_HASH else 'refused'}: {e}")
        return code
    except BaseException as e:
        log(f"ERROR {e!r}\n{traceback.format_exc()}")
        jdump(os.path.join(out, "FAILED.json"), dict(exit=1, error=repr(e), trace=traceback.format_exc(),
                                                     time_utc=_utc()))
        raise
    finally:
        os.chdir(cwd)
    jdump(os.path.join(out, "summary.json"), summary)
    jdump(os.path.join(out, "DONE.json"), dict(ended_utc=summary["ended_utc"], cpu_s=summary["cpu_s"],
                                               wall_s=summary["wall_s"]))
    log(f"=== done: {summary['cpu_s']:.0f} CPU-s in all starts")
    CR._append(events, dict(event="end", time_utc=_utc(), exit=0))
    print(line, flush=True)
    return 0


def main(argv=None, _test=None):
    """``_test`` (tests only; not on the command line): dict(block=[lo, hi] inside 13000-13499, screen_root=...,
    full_root=..., seed_wait_s=...) in place of the E3 block, the sealed roots and the 24-hour wait."""
    argv = sys.argv[1:] if argv is None else [str(x) for x in argv]
    settings(_test)  # a test switch outside its limits raises here, before anything else
    bad = CR.hash_errors()
    if bad:
        _err("hash mismatch: " + "; ".join(bad))
        return EXIT_HASH
    try:
        a, ctx, errs = check(argv, _test)
    except SystemExit as e:  # argparse: a refusal (2), or --help (0)
        return EXIT_REFUSED if e.code else 0
    except ValueError as e:  # an option repeated or given as --opt=value
        errs = [str(e)]
    if errs:
        _err("refused: " + "; ".join(errs))
        return EXIT_REFUSED
    try:
        cx = CR.load_census_x()
    except CR.HashMismatch as e:
        _err(f"hash mismatch: {e}")
        return EXIT_HASH
    return run(cx, a, ctx, argv)


if __name__ == "__main__":
    sys.exit(main())
