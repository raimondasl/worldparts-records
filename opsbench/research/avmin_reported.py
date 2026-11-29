"""H3b reported AV-min runs (H3B-WORKPLAN A14 and A16): AV-min's frozen decide, unchanged, on reported k only, at HEAD.

    PY=D:/worldparts-data/mutation/venv-branch/Scripts/python.exe
    PYTHONDONTWRITEBYTECODE=1 $PY -B -P <opsbench checkout>/research/avmin_reported.py \\
        --block E4 --klists KLISTS-H3B.json --klists-sha256 <digest> --k <census k> \\
        --draw <draw folder: task.pkl, r1/> [--task-sha256 <digest>] --run <run> [--job <job>]

``--config CFG --config-sha256 <digest>`` may stand in for ``--klists-sha256`` (research/reported_k.py). Blocks: E3-sub
(SUBSAMPLE-H3A.json; the HEAD draws of the pairs only), E4 and E2-M1 (KLISTS-H3B.json). AV-min runs at HEAD only in v1
(REPLAN-2026-10-19 item 5): a draw of 0bc65c2 and its rendering path are stage 2, and E2-M8 is stage 2 (item 1).

**What it replaces.** ``research/avmin_harness.py`` refuses every census k below 10000 (``check_k``), takes pickles
only as ``k<k>.pkl`` or run 1's names (``check_pickle``), writes under D:/worldparts-data/avmin (``DATA``) and, in its
development comparisons, reads labeller development folders (``LABELLER_RUNS``, ``labeller_classes``, ``compare``).
This runner checks the harness's SHA-256 (the bytes of the frozen commit 46a5e82), executes exactly those bytes as the
module ``avmin_harness`` and replaces seven names in it, nothing else (``REPLACED``):
* ``check_k`` and ``check_pickle``, the harness's k guards: they accept exactly the run's k (checked against the
  verified k list of its block by reported_k) and the one pickle hashed at the start, unchanged since; they refuse a
  new draw and the calibration (SeedRefused, the harness's own refusal);
* ``DATA``: the run root, D:/worldparts-data/avmin/reported/<run>. The harness's own ``check_out`` then confines every
  write to it: the render (``<job>/bundle``) and the neutral copy AV-min reads (``<run>/tmp/<hash>``: no k, no item
  name, as the harness has it);
* A16: ``LABELLER_RUNS`` becomes empty, and ``labeller_classes`` and ``compare`` (the harness's comparisons with the
  labeller and run 1's screens) refuse; the runner never calls them. ``gate_root`` refuses too: a reported decide reads
  no gate run (below).

Everything else is the harness's own, as the calibration ran it (avmin_calibrate.py; PREDICTIONS-AVMIN-H3B-CALIBRATION
section 2.1): ``render_pickle`` with the generator's own writer at this checkout (the gold from the pickle,
``gold_from_task``, at the A5.1 floor tol), ``apply_gate_tol`` with the gate tol off (the calibration's
``--no-gate-tol``: R2b is provisional; a gate tol comes later through avmin_regrade.py, OD22's 10-12 rule),
``run_avmin`` (the decide as a subprocess at idle priority, BLAS at one thread, on a neutral copy of r1 without
task.json) and ``summarize``. **Decide options: none.** Every decide default holds, as in the calibration: the
documented reading alone, the magnitude intervals and their stops on, budget 2,700 CPU-s, and no ``--t-fit``.

**T_fit.** The runner records the decide's own R1 at 1.5 and leaves T_fit to ``avmin_regrade.py --t-fit``, which is
the calibration's own pipeline (section 3.1: the decide at the default 1.5, then "avmin_regrade.py --t-fit <T_fit>
re-applies R1, and every rule after it, from each record, with no refit ... over every later AV-min run's records in
H3b"). A regrade to a T_fit at or below 1.5 (the calibration's 1.25) equals a decide at it byte for byte. Each job
folder holds the harness's results row (``results.jsonl``), so ``avmin_regrade.py --runs
"D:/worldparts-data/avmin/reported/<run>/k*" --t-fit <T_fit> --no-gate-lookup`` reads the jobs unchanged.

**Identity (exit 3).** Before anything is written: ``--task-sha256`` when given; the harness file's SHA-256
(``HARNESS_SHA256``); the git trees of agentview/, opsim/, generators/ and validation/ at HEAD equal the frozen
commit's (``CODE_TREES``), with no uncommitted or untracked change there or in the harness; ``agentview_hash`` of the
working tree equals the frozen one (``AGENTVIEW_HASH``); agentview, generators, opsim and validation import from this
checkout; in a real run, the runner's own files are a commit (reported_k.wrapper_identity_errors). After the render,
before the decide: the render equals the draw folder's r1/ (every file AV-min reads; render_check). After the decide:
the decision's ``agentview_hash``, the pickle and the harness file.

**Refusals (exit 2), before the harness is loaded or the job folder is written:** reported_k's k rule (a k-list
digest that is not the file's; a file without its block's layout or internal digest; a k outside its census block or
not in the verified list); a draw with no task.pkl, or whose path names no census k or another k; E3-sub: a draw
without r1/ (the version cannot be checked) or a path naming 0bc65c2; E2-M1: a draw that is not a mutation tree's
``clean`` or ``mut`` folder, or a ``mut`` without its ``clean`` twin; a run name holding ``k<digits>`` (the neutral
copy AV-min reads lies under the run root and carries no item name); a job name that names no k or another k than
``--k``; a run or job that is not one folder name, leaves the run root or passes through a link;
a job that already holds results.jsonl (a finished job is never rerun into its own folder; an unfinished one is moved
to ``<run>/superseded/``); the command line itself (every option once, as its own token). During the run, exit 2 also
when a replaced guard refused a call or the labeller fence (A16) refused a read.

**A16: no reported AV-min decision reads labeller output.** Besides the replaced names, the runner arms a fence for
the whole call: a Python audit hook that refuses (and records) every open, listing or glob of a path under
D:/worldparts-data/labeller in this process. The decide subprocess is AV-min itself, which reads only its neutral
bundle copy and the gold it is handed (its command line is recorded; tests/test_avmin_reported.py checks that it names
no labeller path and that agentview/ names no data root).

**Exit codes.** 0, a record was written (any decision, OUT_OF_SCOPE included). 2, a refusal. 3, a hash or identity
mismatch. 4, the decide wrote no decision.json (no results row: the job can be rerun; its stdout.txt says why). 1, a
crash (a traceback; the run record has an ``end`` line).

**Output.** The job folder ``D:/worldparts-data/avmin/reported/<run>/<job>``: job default ``k<k>`` (five digits) and,
for E2-M1, ``k<k>.<clean|mut>``, so the folder names its census k as reported_k.ks_named_by_path reads it (L9 reads a
decision.json's path that way). It holds ``avmin_reported.jsonl`` (the run record: a ``start`` line with the
provenance, an ``end`` line with the outcome; never a finding), ``bundle/`` (render_pickle's r1/, gold.json,
scope.json, provenance.json), ``results.jsonl`` (the harness's summarize row, plus the block, k and job) and the item
folder ``<block>__k<k>[__<variant>]/`` (decision.json, decision.md, avmin.log, stdout.txt, run_provenance.json). The
runner prints one line per job, with no decision in it.

**Development switch (the real runs refuse it).** ``--development`` replaces ``--block`` and the k list: a development
k (13000-13121, the fresh blocks already drawn, or dev-e2 14000-14999), never a census k, written under the harness's
development runs, D:/worldparts-data/avmin/runs/<run>/<job>. ``--expect-decision <decision.json>`` (development only)
compares the new decision.json with an earlier one, both as written (``reproduction``, ``decision_diff``), and writes
``reproduction.json`` in the job folder: every differing value, sorted into paths, timing (clock and memory readings)
and the rest. Nothing else changes.

**Tests** (tests/test_avmin_reported.py) use ``main(argv, _test=...)``, a function argument never on a command line:
fake k lists of dev-e2 k in a temporary folder, a data root outside D:/worldparts-data, and a stub in place of the
decide subprocess.
"""

from __future__ import annotations

import os

for _v in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):  # before numpy is imported
    os.environ.setdefault(_v, "1")
os.environ.setdefault("PYTHONDONTWRITEBYTECODE", "1")  # the decide subprocess writes no __pycache__ either

import sys  # noqa: E402

sys.dont_write_bytecode = True

import argparse  # noqa: E402
import contextlib  # noqa: E402
import importlib.util  # noqa: E402
import json  # noqa: E402
import pickle  # noqa: E402
import re  # noqa: E402
import subprocess  # noqa: E402
import tempfile  # noqa: E402
import time  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)


def _load_reported_k():
    spec = importlib.util.spec_from_file_location("reported_k", os.path.join(HERE, "reported_k.py"))
    mod = importlib.util.module_from_spec(spec)
    sys.modules["reported_k"] = mod
    spec.loader.exec_module(mod)
    return mod


RK = _load_reported_k()

# AV-min's frozen commit (PLAN 1.5; the calibration's commit, PREDICTIONS-AVMIN-H3B-CALIBRATION section 2.6)
FROZEN_COMMIT = "46a5e823059ed0756a20a97b8dfcf3aa588406d1"
AGENTVIEW_HASH = "24a30bce4ebcd6affc9e365a414b2b75eb553d023605629aac46e2a1bdc355db"
HARNESS_REL = "research/avmin_harness.py"
HARNESS_SHA256 = "341c7100ae42b21cfc681a54ae1f4893e89cd5397eb9af36650522c5671b14fb"  # git show 46a5e82:<path>
# git rev-parse 46a5e82:<dir>: the decide (agentview, opsim) and the render and gold (generators, validation)
CODE_TREES = {"agentview": "1fc206989f2ade733c1666d87874138d202e5275",
              "opsim": "dfa43be3b746cbff91bd0d345ca5260cb3943162",
              "generators": "ad7d5f3b660436545cbc5f0b0e53754a59d2b56f",
              "validation": "67b4da4067368cf9feffa12631279912591ea894"}
OWN_FILES = ("research/avmin_reported.py", "research/reported_k.py")
AREA = "avmin"
BLOCKS = ("E3-sub", "E4", "E2-M1")  # E2-M8 is stage 2 (REPLAN item 1)
DEV_K = ((13000, 13121), (14000, 14999))  # the fresh blocks (drawn, read again) and dev-e2
DEV_RUNS = "avmin/runs"  # the harness's development runs, under the data root
LABELLER_ROOT = "labeller"  # under the data root: the fence's root (A16)
OLD_VERSION = re.compile(r"0bc65c2")
REPLACED = ("DATA", "check_k", "check_pickle", "LABELLER_RUNS", "labeller_classes", "compare", "gate_root")
DECIDE_EXTRA = ()  # every decide default, as the calibration (no --t-fit: R1 at the decide's own 1.5)
RECORD_NAME = "avmin_reported.jsonl"
RESULTS_NAME = "results.jsonl"
REPRO_NAME = "reproduction.json"
EXIT_NO_RECORD = 4
E2_VARIANTS = ("clean", "mut")


def _err(msg):
    print(msg, file=sys.stderr, flush=True)


def settings(test=None) -> dict:
    """reported_k's settings plus this runner's: the development root, the fence's roots and whether the runner's own
    files must be a commit. ``test`` (tests only): dict(block=[lo, hi] inside 14000-14999, data_root=<outside
    D:/worldparts-data>, fence=[extra folders the fence covers], code_identity=<bool, default True>)."""
    st = RK.settings(None if test is None else dict(block=test["block"], data_root=test["data_root"]))
    root = st["data_root"]
    st["dev_root"] = f"{root}/{DEV_RUNS}"
    fence = [f"{root}/{LABELLER_ROOT}"] + ([f"{RK.DATA_ROOT}/{LABELLER_ROOT}"] if test is not None else [])
    st["fence"] = tuple(RK.norm(p) for p in fence + list((test or {}).get("fence", ())))
    st["identity"] = test is None
    st["code_identity"] = True if test is None else bool(test.get("code_identity", True))
    return st


# ------------------------------------------------------------------------------------- A16: the labeller fence


class LabellerFenced(RuntimeError):
    """A read of labeller output inside a reported AV-min call (A16)."""


_FENCE = dict(armed=False, roots=(), hits=[])
_FENCE_EVENTS = ("open", "os.listdir", "os.scandir", "glob.glob", "glob.glob/2", "os.rename", "shutil.copytree",
                 "shutil.copyfile")
_HOOKED = []


def _fence_hook(event, args):
    if not _FENCE["armed"] or event not in _FENCE_EVENTS:
        return
    for a in args[:2] if event in ("os.rename", "shutil.copytree", "shutil.copyfile") else args[:1]:
        if a is None or isinstance(a, int):
            continue
        try:
            p = RK.norm(os.fsdecode(a))
        except (TypeError, ValueError):
            continue
        for r in _FENCE["roots"]:
            if p == r or p.startswith(r + "/"):
                _FENCE["hits"].append(dict(event=event, path=p))
                raise LabellerFenced(f"A16: a reported AV-min call never reads labeller output ({event} {p})")


@contextlib.contextmanager
def fenced(roots):
    """The labeller fence (A16) armed for the call: every open, listing or glob of a path under ``roots`` in this
    process raises LabellerFenced before it happens, and is recorded in the yielded list. The audit hook is installed
    once per process (it cannot be removed) and is inert while not armed."""
    if not _HOOKED:
        sys.addaudithook(_fence_hook)
        _HOOKED.append(True)
    hits = []
    saved = (_FENCE["armed"], _FENCE["roots"], _FENCE["hits"])
    _FENCE.update(armed=True, roots=tuple(roots), hits=hits)
    try:
        yield hits
    finally:
        _FENCE.update(armed=saved[0], roots=saved[1], hits=saved[2])


# -------------------------------------------------------------------------------------------------- identity


def _git(repo, *args):
    env = dict(os.environ, GIT_OPTIONAL_LOCKS="0")
    try:
        r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, timeout=60, env=env)
    except (OSError, subprocess.SubprocessError):
        return None
    return r.stdout if r.returncode == 0 else None


def code_identity_errors(repo) -> list:
    """The code a reported decide depends on is the frozen commit's: the trees of CODE_TREES at HEAD are 46a5e82's,
    with no uncommitted or untracked change there or in the harness, and the harness's bytes are the pinned ones."""
    errs = []
    for d, tree in CODE_TREES.items():
        got = (_git(repo, "rev-parse", f"HEAD:{d}") or "").strip()
        if got != tree:
            errs.append(f"{d}/ at HEAD is tree {got or '(unreadable)'}, not the frozen commit's {tree}")
    st = _git(repo, "status", "--porcelain=v1", "--untracked-files=all", "--", *CODE_TREES, HARNESS_REL)
    if st is None:
        errs.append(f"{repo}: git status unreadable")
    elif st.strip():
        errs.append(f"uncommitted or untracked changes under the frozen code: {st.splitlines()[:20]}")
    got = RK.pinned_errors(os.path.join(repo, "research"), {"avmin_harness.py": HARNESS_SHA256})
    return errs + got


def import_errors(repo) -> list:
    """agentview, generators, opsim and validation import from ``repo`` (first on sys.path)."""
    if RK.norm(repo) not in [RK.norm(p) for p in sys.path if p]:
        sys.path.insert(0, repo)
    errs = []
    for name in ("agentview", "generators", "opsim", "validation"):
        try:
            mod = importlib.import_module(name)
        except ImportError as e:
            errs.append(f"{name}: not importable ({e})")
            continue
        got = RK.norm(os.path.dirname(getattr(mod, "__file__", "") or ""))
        if not got.startswith(RK.norm(repo) + "/"):
            errs.append(f"{name} imported from {got}, not from {RK.norm(repo)}")
    return errs


def agentview_hash_now() -> str:
    from agentview.decide.pipeline import agentview_hash

    return agentview_hash()


# ------------------------------------------------------------------------------------------- the command line


def parser():
    ap = argparse.ArgumentParser(prog="avmin_reported.py", description=__doc__, allow_abbrev=False,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--block", default=None, choices=BLOCKS)
    ap.add_argument("--klists", default=None)
    ap.add_argument("--klists-sha256", default=None)
    ap.add_argument("--config", default=None)
    ap.add_argument("--config-sha256", default=None)
    ap.add_argument("--development", action="store_true",
                    help="a development k (13000-13121 or 14000-14999) under the harness's development runs; never "
                         "with --block or a k list")
    ap.add_argument("--expect-decision", default=None,
                    help="development only: an earlier decision.json the new record is compared with")
    ap.add_argument("--k", required=True)
    ap.add_argument("--draw", required=True)
    ap.add_argument("--task-sha256", default=None)
    ap.add_argument("--run", required=True)
    ap.add_argument("--job", default=None)
    return ap


def parse(argv):
    """argparse, after refusing an option given twice or as ``--opt=value`` (argparse would take the last), and the
    rules between the options: a real run names its block and k list; the development switch takes neither."""
    opts = [t for t in argv if t.startswith("--")]
    bad = sorted({t for t in opts if "=" in t} | {t for t in opts if opts.count(t) > 1})
    if bad:
        raise RK.Refused(f"options must be given once each and as separate tokens: {bad}")
    a = parser().parse_args(argv)
    if a.development:
        given = [o for o in ("block", "klists", "klists_sha256", "config", "config_sha256") if getattr(a, o)]
        if given:
            raise RK.Refused(f"--development takes no block or k list (given: {given}); a real run takes no "
                             "--development")
    else:
        if a.block is None or a.klists is None:
            raise RK.Refused("a reported run names --block and --klists (with --klists-sha256, or --config and "
                             "--config-sha256)")
        if a.expect_decision is not None:
            raise RK.Refused("--expect-decision is development only: a reported run reads no earlier record")
    return a


def check_dev_k(k) -> int:
    if not any(lo <= k <= hi for lo, hi in DEV_K):
        raise RK.Refused(f"--development: a development k ({', '.join(f'{lo}-{hi}' for lo, hi in DEV_K)}), not {k}")
    return k


def dev_job_dir(run, job, st) -> tuple:
    root = f"{st['dev_root']}/{RK.check_name(run, 'run')}"
    out = f"{root}/{RK.check_name(job, 'job')}"
    RK.check_under(out, root, depth=1, links_below=st["dev_root"])
    return root, out


def draw_paths(draw) -> dict:
    """The draw as given (absolute), its task.pkl and its r1/ (None when absent): a folder holds both; a file is the
    pickle, and a ``task.pkl``'s own folder may hold r1/."""
    p = os.path.abspath(draw)
    if os.path.isdir(p):
        folder, pk = p, os.path.join(p, "task.pkl")
    else:
        folder, pk = (os.path.dirname(p) if os.path.basename(p) == "task.pkl" else None), p
    if not os.path.isfile(pk):
        raise RK.Refused(f"--draw {draw}: no task.pkl")
    r1 = os.path.join(folder, "r1") if folder and os.path.isdir(os.path.join(folder, "r1")) else None
    return dict(draw=p, folder=folder, pk=pk, r1=r1)


def e2_twin(d) -> tuple:
    """E2-M1: (variant, the clean twin's task.pkl or None). The draw is a mutation tree's ``clean`` or ``mut`` folder
    (research/mutation_draw.py: <...>/k<k>/a<attempt>/{clean,mut}); a ``mut`` takes its twin's gold, as the harness's
    run 1 did (M1 and M1b do not change task.faults)."""
    if d["folder"] is None or os.path.basename(d["folder"]) not in E2_VARIANTS:
        raise RK.Refused(f"--draw {d['draw']}: E2-M1 reads a mutation tree's clean/ or mut/ folder")
    variant = os.path.basename(d["folder"])
    if variant == "clean":
        return variant, None
    twin = os.path.join(os.path.dirname(d["folder"]), "clean", "task.pkl")
    if not os.path.isfile(twin):
        raise RK.Refused(f"--draw {d['draw']}: no clean twin ({twin}); a mutated draw is graded on its twin's gold")
    return variant, twin


def check(a, st) -> dict:
    """Every refusal before anything is written or loaded; returns the run's plan."""
    k = RK.parse_k(a.k)
    if re.search(r"(?i)k\d", a.run):
        raise RK.Refused(f"--run {a.run}: a run name names no k (k<digits>): the neutral copy AV-min reads is under "
                         "it, and carries no item name")
    variant, twin, kl, expected_from = None, None, None, None
    if a.development:
        check_dev_k(k)
        block = "development"
    else:
        block = a.block
        expected, expected_from = RK.expected_digest(block, a.klists_sha256, a.config, a.config_sha256)
        kl = RK.load_klist(a.klists, block, expected, st)
        RK.check_k(k, kl)
    d = draw_paths(a.draw)
    named = RK.ks_named_by_path(d["draw"])
    if not named or set(named) != {k}:
        raise RK.Refused(f"--draw {a.draw}: its path must name census k {k} and no other (it names {named})")
    if not a.development:
        if block == "E3-sub":
            if d["r1"] is None:
                raise RK.Refused(f"--draw {a.draw}: an E3-sub draw carries its census bundle (r1/), which the render "
                                 "must equal (the HEAD version is checked so)")
            if any(OLD_VERSION.search(part) for part in re.split(r"[\\/]", d["draw"])):
                raise RK.Refused(f"--draw {a.draw}: a draw of 0bc65c2; AV-min at 0bc65c2 is stage 2 (REPLAN item 5)")
        if block == "E2-M1":
            variant, twin = e2_twin(d)
            if twin is not None and set(RK.ks_named_by_path(twin)) != {k}:
                raise RK.Refused(f"the clean twin {twin} names another k")
    job = a.job if a.job is not None else f"k{k:05d}" + (f".{variant}" if variant else "")
    if RK.ks_named_by_path(job) != [k]:
        raise RK.Refused(f"--job {job}: a job folder names its census k {k} (k<k>, or k<k>.<variant>)")
    root, out = dev_job_dir(a.run, job, st) if a.development else RK.job_dir(AREA, a.run, job, st)
    task_sha = RK.sha256_file(d["pk"])
    if a.task_sha256 is not None:
        if not RK.HEX64.fullmatch(a.task_sha256):
            raise RK.Refused("--task-sha256: 64 lowercase hex digits")
        if a.task_sha256 != task_sha:
            raise RK.HashMismatch(f"{d['pk']}: SHA-256 {task_sha}, not --task-sha256 {a.task_sha256}")
    if os.path.isfile(os.path.join(out, RESULTS_NAME)):
        raise RK.Refused(f"{out} holds {RESULTS_NAME}: a finished job is never rerun into its own folder")
    expect = None
    if a.expect_decision is not None:
        if not os.path.isfile(a.expect_decision):
            raise RK.Refused(f"--expect-decision {a.expect_decision}: no such file")
        expect = os.path.abspath(a.expect_decision)
    item_id = (f"{block}/k{k:05d}" + (f"/{variant}" if variant else "")) if not a.development else f"dev/k{k:05d}"
    inputs = [d["pk"]] + ([twin] if twin else []) + ([a.klists] if a.klists else []) + \
        ([a.config] if a.config else []) + ([expect] if expect else [])
    return dict(k=k, block=block, kl=kl, expected_from=expected_from, root=root, out=out, job=job, draw=d,
                named=named, task_sha256=task_sha, variant=variant, twin=twin,
                twin_sha256=RK.sha256_file(twin) if twin else None, item_id=item_id, expect=expect, inputs=inputs,
                development=bool(a.development))


# ---------------------------------------------------------------------------------------------- the harness


def make_guards(H, k, pk, task_sha256, calls):
    """The replacements of the harness's check_k and check_pickle: exactly the run's k and its one pickle, unchanged
    since it was hashed; never a new draw or the calibration."""

    def check_k(k_, new=False, calibration=False):
        ent = dict(fn="check_k", k=None, new=bool(new), calibration=bool(calibration), ok=False)
        calls.append(ent)
        try:
            ent["k"] = int(k_)
        except (TypeError, ValueError):
            raise H.SeedRefused(f"reported run: census k {k_!r} is not an integer") from None
        if new or calibration:
            raise H.SeedRefused("reported run: no new draw and no calibration; a reported run reads its pickle")
        if ent["k"] != k:
            raise H.SeedRefused(f"reported run: census k {ent['k']} is not this run's k ({k})")
        ent["ok"] = True
        return k

    def check_pickle(pkl, k_, calibration=False):
        ent = dict(fn="check_pickle", k=k_, pickle=RK.norm(pkl), ok=False)
        calls.append(ent)
        check_k(k_, calibration=calibration)
        if RK.norm(pkl) != RK.norm(pk):
            raise H.SeedRefused(f"reported run: {pkl} is not this run's pickle ({pk})")
        if RK.sha256_file(pkl) != task_sha256:
            raise H.SeedRefused(f"reported run: {pkl} changed since it was hashed at the start")
        ent["ok"] = True
        return k

    return check_k, check_pickle


def _refuse(what):
    def refused(*a, **kw):
        raise RK.Refused(f"A16: {what} is not part of a reported AV-min run")

    refused.__name__ = f"refused_{what}"
    return refused


def prepare_harness(root, k, pk, task_sha256, calls):
    """The frozen harness, executed from the bytes whose SHA-256 is pinned, with the REPLACED names set."""
    H = RK.load_verified_module(os.path.join(REPO, HARNESS_REL), "avmin_harness", HARNESS_SHA256)
    H.check_k, H.check_pickle = make_guards(H, k, pk, task_sha256, calls)
    H.DATA = os.path.abspath(root).replace("\\", "/")  # check_out compares forward-slash paths
    H.LABELLER_RUNS = ()
    H.labeller_classes = _refuse("labeller_classes (labeller development folders)")
    H.compare = _refuse("compare (the labeller's classes and run 1's screens)")
    H.gate_root = _refuse("gate_root (a reported decide reads no gate run; avmin_regrade.py applies a gate tol)")
    return H


def call_decide(H, item, out):
    """The harness's run_avmin on the item, with every decide default (tests replace this one function by a stub
    around the same call)."""
    return H.run_avmin(item, out, DECIDE_EXTRA)


def render_check(H, rendered_r1, draw_r1) -> dict:
    """Every file AV-min reads (the harness's bundle_sha_of: r1 without task.json and task.pkl), rendered here and in
    the draw folder's r1/: the same names and bytes."""
    a, b = H.bundle_sha_of(rendered_r1), H.bundle_sha_of(draw_r1)
    return dict(compared=len(a), only_render=sorted(set(a) - set(b)), only_draw=sorted(set(b) - set(a)),
                differ=sorted(r for r in a if r in b and a[r] != b[r]), match=a == b)


def twin_gold(H, pk, k):
    """The clean twin's gold (E2-M1 mut), as render_pickle makes a gold: the task's id checked against the slot."""
    from generators.mutation import census_slot

    with open(pk, "rb") as fh:
        task = pickle.load(fh)
    slot = census_slot(H.CELL, k)
    if getattr(task, "task_id", None) != slot.task_id:
        raise H.SeedRefused(f"k{k}: the twin {pk} holds task {getattr(task, 'task_id', None)!r}, not {slot.task_id!r}")
    return H.gold_from_task(task)


@contextlib.contextmanager
def temp_in(tmp):
    """The process's temporary folder (and the decide's, through TMP and TEMP) inside the run root for the call;
    restored after, and removed when empty."""
    os.makedirs(tmp, exist_ok=True)
    saved = (tempfile.tempdir, {v: os.environ.get(v) for v in ("TMP", "TEMP", "TMPDIR")})
    tempfile.tempdir = tmp
    for v in saved[1]:
        os.environ[v] = tmp
    try:
        yield tmp
    finally:
        tempfile.tempdir = saved[0]
        for v, x in saved[1].items():
            if x is None:
                os.environ.pop(v, None)
            else:
                os.environ[v] = x
        with contextlib.suppress(OSError):
            os.rmdir(tmp)


def supersede(src, dst) -> str:
    cand, i = dst, 0
    while os.path.lexists(cand):
        i += 1
        cand = f"{dst}-{i}"
    os.makedirs(os.path.dirname(cand), exist_ok=True)
    os.rename(src, cand)
    return RK.norm(cand)


# -------------------------------------------------------------------------------------- reproduction (dev)


PATH_KEYS = ("bundle", "gold_file")
# a CPU or wall clock reading (or a dict of them: stage_cpu_s), or the process's peak memory (cost.peak_rss_mb)
TIMING_KEY = re.compile(r"(^|_)(cpu|wall)_s$|^peak_rss_mb$")
NOT_TIMING = ("budget_cpu_s",)  # a setting, not a reading: it must be equal


def _leaves(o, p=""):
    if isinstance(o, dict):
        for key, v in o.items():
            yield from _leaves(v, f"{p}/{key}")
    elif isinstance(o, list):
        if not o:
            yield p, []
        for i, v in enumerate(o):
            yield from _leaves(v, f"{p}[{i}]")
    else:
        yield p, o


def decision_diff(old, new) -> dict:
    """Every value that differs between two decision.json records (by leaf path), sorted into ``paths`` (the bundle
    and gold files AV-min was handed), ``timing`` (a reading of the clock or of memory, present in both: a value under
    a key ending in cpu_s or wall_s, or peak_rss_mb; not budget_cpu_s, a setting) and ``other``. A reproduction holds
    when ``other`` is empty; ``equal`` lists the top-level keys that are equal in full."""
    a, b = dict(_leaves(old)), dict(_leaves(new))
    out = dict(paths=[], timing=[], other=[])
    for p in sorted(set(a) | set(b)):
        if p in a and p in b and a[p] == b[p] and type(a[p]) is type(b[p]):
            continue
        keys = [s for s in re.sub(r"\[\d+\]", "", p).split("/") if s]
        ent = dict(path=p, old=a.get(p, "(absent)"), new=b.get(p, "(absent)"))
        if p.lstrip("/") in PATH_KEYS:
            out["paths"].append(ent)
        elif (p in a and p in b and any(TIMING_KEY.search(s) for s in keys)
              and not any(s in NOT_TIMING for s in keys)):
            out["timing"].append(ent)
        else:
            out["other"].append(ent)
    out["equal"] = sorted(key for key in set(old) & set(new) if old[key] == new[key])
    out["reproduces"] = not out["other"]
    return out


def reproduction(old_path, new_path) -> dict:
    """decision_diff of two decision.json files as written (the harness adds ``harness_code`` to the record it
    returns, never to the file), with both files named and hashed."""
    with open(old_path, encoding="utf-8") as fh:
        old = json.load(fh)
    with open(new_path, encoding="utf-8") as fh:
        new = json.load(fh)
    return dict(expected=RK.norm(old_path), expected_sha256=RK.sha256_file(old_path), new=RK.norm(new_path),
                new_sha256=RK.sha256_file(new_path), **decision_diff(old, new))


# --------------------------------------------------------------------------------------------------- the run


def run(plan, argv, st) -> int:
    root, out, k = plan["root"], plan["out"], plan["k"]
    d = plan["draw"]
    errs = RK.wrapper_identity_errors(REPO, OWN_FILES) if st["identity"] else []
    if st["code_identity"]:
        errs += code_identity_errors(REPO)
    errs += import_errors(REPO)
    av_hash = agentview_hash_now() if not errs else None
    if av_hash is not None and av_hash != AGENTVIEW_HASH:
        errs.append(f"agentview_hash {av_hash}, not the frozen {AGENTVIEW_HASH}")
    if errs:
        _err("identity mismatch: " + "; ".join(errs))
        return RK.EXIT_HASH
    from generators.scheduler import idle_priority, priority_class

    idle_priority()  # the runner itself (render, gold) at idle priority; the harness starts the decide so too
    git = RK.git_state(REPO)
    moved = None
    if os.path.lexists(out):  # an unfinished start (no results.jsonl): kept aside, the job starts afresh
        moved = supersede(out, RK.check_under(f"{root}/superseded/{os.path.basename(out)}", root,
                                              links_below=os.path.dirname(root)))
    os.makedirs(out)
    rr = RK.RunRecord(os.path.join(out, RECORD_NAME))
    kl = plan["kl"]
    rr.start(wrapper="avmin_reported", argv=list(argv), test=st["test"], development=plan["development"],
             block=plan["block"], k=k, run_root=root, job=plan["job"], out=out, superseded=moved,
             klist=None if kl is None else dict(path=kl["path"], sha256=kl["sha256"],
                                                expected_from=plan["expected_from"], layout=kl["layout"],
                                                cell=kl["cell"], census=kl["census"],
                                                census_range=list(kl["census_range"]), n=kl["n"], digest=kl["digest"]),
             draw=dict(path=RK.norm(d["draw"]), task_pkl=RK.norm(d["pk"]), task_sha256=plan["task_sha256"],
                       r1=None if d["r1"] is None else RK.norm(d["r1"]), ks_named=plan["named"],
                       variant=plan["variant"], twin=None if plan["twin"] is None else RK.norm(plan["twin"]),
                       twin_sha256=plan["twin_sha256"]),
             item_id=plan["item_id"],
             frozen=dict(commit=FROZEN_COMMIT, agentview_hash=AGENTVIEW_HASH, agentview_hash_checked=av_hash,
                         code_trees=CODE_TREES, code_identity_checked=st["code_identity"]),
             harness=dict(file=RK.norm(os.path.join(REPO, HARNESS_REL)), sha256=HARNESS_SHA256,
                          replaced=list(REPLACED), data=root),
             decide=dict(extra=list(DECIDE_EXTRA), t_fit="the decide's own R1 at 1.5; T_fit by avmin_regrade.py "
                         "--t-fit (the calibration's pipeline, section 3.1)", gate_tol="off (floor tol; R2b "
                         "provisional; a gate tol by avmin_regrade.py, OD22)"),
             fence=list(st["fence"]), priority_class=priority_class(), inputs=RK.inputs_sha256(plan["inputs"]),
             wrapper_files={f: RK.sha256_file(os.path.join(REPO, f)) for f in OWN_FILES}, git=git)
    calls, hits, code, outcome = [], [], None, None
    end = dict(results_written=False)
    try:
        with fenced(st["fence"]) as hits, temp_in(os.path.join(root, "tmp", "proc-" + RK.sha_bytes(
                out.encode())[:12])):
            code, outcome = decide_job(plan, st, calls, end)
    except (RK.Refused, LabellerFenced) as e:
        code, outcome = RK.EXIT_REFUSED, f"refused: {e}"
    except RK.HashMismatch as e:
        code, outcome = RK.EXIT_HASH, f"hash mismatch: {e}"
    except BaseException as e:
        if type(e).__name__ == "SeedRefused":
            code, outcome = RK.EXIT_REFUSED, f"refused by the replaced k guard: {e}"
        else:
            rr.end(exit=RK.EXIT_CRASH, outcome=f"crash: {type(e).__name__}: {e}", guard_calls=calls,
                   fence_hits=hits, **end)
            raise
    if code == RK.EXIT_OK and any(not c["ok"] for c in calls):
        code, outcome = RK.EXIT_REFUSED, "the replaced k guard refused a call that was caught"
    if code == RK.EXIT_OK and hits:
        code, outcome = RK.EXIT_REFUSED, "the labeller fence refused a read that was caught"
    task_after = RK.sha256_file(d["pk"]) if os.path.isfile(d["pk"]) else None
    harness_after = RK.pinned_errors(os.path.join(REPO, "research"), {"avmin_harness.py": HARNESS_SHA256})
    if code == RK.EXIT_OK and (task_after != plan["task_sha256"] or harness_after):
        code, outcome = RK.EXIT_HASH, "the pickle or the harness changed during the run (the record stands)"
    rr.end(exit=code, outcome=outcome, guard_calls=calls, fence_hits=hits, task_unchanged=task_after ==
           plan["task_sha256"], harness_unchanged=not harness_after, **end)
    print(f"avmin_reported: {plan['block']} k{k}, job {out}: exit {code}", flush=True)
    return code


def decide_job(plan, st, calls, end) -> tuple:
    """Render, check the render, the gold, the decide, the results row: (exit code, outcome)."""
    root, out, k = plan["root"], plan["out"], plan["k"]
    d = plan["draw"]
    H = prepare_harness(root, k, d["pk"], plan["task_sha256"], calls)
    bdir = os.path.join(out, "bundle")
    info = H.render_pickle(d["pk"], k, bdir, check_determinism=False, calibration=False)
    r1 = os.path.join(bdir, "r1")
    if d["r1"] is not None:
        rc = render_check(H, r1, d["r1"])
        end["render_check"] = rc
        if not rc["match"]:
            raise RK.HashMismatch(f"the render is not the draw's r1/: only render {rc['only_render']}, only draw "
                                  f"{rc['only_draw']}, differ {rc['differ']}")
    else:
        end["render_check"] = None
    gold = info["gold"]
    if plan["twin"] is not None:
        gold = twin_gold(H, plan["twin"], k)
        end["gold_twin_equals_own"] = gold == info["gold"]
    item = dict(id=plan["item_id"], r1=r1, gold=gold, scope=info["scope"], variant=plan["variant"], k=k,
                pkl=d["pk"], pickle_sha256=plan["task_sha256"])
    res_path = os.path.join(out, RESULTS_NAME)
    if not info["scope"].get("in_scope", True):  # as the harness's cmd_run: out of scope, never sent to AV-min
        row = dict(id=item["id"], variant=item["variant"], k=k, gold=gold, scope=info["scope"],
                   decision="OUT_OF_SCOPE", reasons=[dict(rule="SCOPE", detail=f"harness: {info['scope']}")],
                   command="(not sent: out of scope)")
    else:
        H.apply_gate_tol(item, (), False)  # the calibration's --no-gate-tol: the floor tol
        iout = os.path.join(out, item["id"].replace("/", "__"))
        os.makedirs(iout, exist_ok=True)
        rec, wall, cmd, rc_ = call_decide(H, item, iout)
        end.update(decide_returncode=rc_, decide_command=cmd)
        if rec is None:
            return EXIT_NO_RECORD, f"the decide wrote no decision.json (returncode {rc_}; see stdout.txt)"
        if rec.get("agentview_hash") != AGENTVIEW_HASH:
            raise RK.HashMismatch(f"the decision's agentview_hash {rec.get('agentview_hash')} is not the frozen one")
        row = H.summarize(item, rec, wall, cmd)
        row["returncode"] = rc_
        if plan["expect"] is not None:
            rep = reproduction(plan["expect"], os.path.join(iout, "decision.json"))
            with open(os.path.join(out, REPRO_NAME), "w", encoding="utf-8", newline="\n") as fh:
                json.dump(rep, fh, indent=1, default=str)
            end["reproduces"] = rep["reproduces"]
    row.update(reported=dict(block=plan["block"], k=k, job=plan["job"], development=plan["development"],
                             klist_sha256=None if plan["kl"] is None else plan["kl"]["sha256"],
                             task_sha256=plan["task_sha256"], twin_sha256=plan["twin_sha256"],
                             written=time.strftime("%Y-%m-%d %H:%M:%S")))
    with open(res_path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(row, default=str) + "\n")
    end["results_written"] = True
    return RK.EXIT_OK, "a record was written"


def main(argv=None, _test=None) -> int:
    """``_test`` (tests only; never on a command line): see ``settings``."""
    argv = sys.argv[1:] if argv is None else [str(x) for x in argv]
    st = settings(_test)  # a test switch outside its limits raises here, before anything else
    try:
        a = parse(argv)
    except SystemExit as e:  # argparse: a refusal (2), or --help (0)
        return RK.EXIT_REFUSED if e.code else 0
    except RK.Refused as e:
        _err(f"refused: {e}")
        return RK.EXIT_REFUSED
    try:
        plan = check(a, st)
    except RK.Refused as e:
        _err(f"refused: {e}")
        return RK.EXIT_REFUSED
    except RK.HashMismatch as e:
        _err(f"hash mismatch: {e}")
        return RK.EXIT_HASH
    return run(plan, argv, st)


if __name__ == "__main__":
    sys.exit(main())
