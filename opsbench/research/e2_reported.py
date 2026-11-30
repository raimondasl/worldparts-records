"""H3b reported E2 draws (H3B-WORKPLAN E2c): research/mutation_draw.py, unchanged, on reported k, from the HEAD export.

    PY=D:/worldparts-data/mutation/venv-branch/Scripts/python.exe
    PYTHONDONTWRITEBYTECODE=1 $PY -B -P <opsbench checkout>/research/e2_reported.py \\
        --block E2-M1 --klists KLISTS-H3B.json --klists-sha256 <digest> --k <census k> --op M1:2 --run <run> \\
        [--job <job>] [--version-src D:/worldparts-data/census/src-6613304]

``--config CFG --config-sha256 <digest>`` may stand in for ``--klists-sha256`` (research/reported_k.py). One job is one
census k at one operator and dose: its clean twin and its mutated draw. A run holds one operator and dose (its
``e2_run.json`` pins them, with the block, the k list and the export, at its first job); name runs by them, for
example ``e2-m1-2hz-c01``.

**What it replaces.** ``mutation_draw.py`` has no k guard: it draws any census k it is given, under
D:/worldparts-data/mutation. This runner checks the HEAD export (below), executes exactly the export's
``research/mutation_draw.py`` bytes whose SHA-256 is pinned (the same bytes at 6613304 and at this checkout's HEAD) as
the module ``mutation_draw``, with the export first on sys.path, and replaces two names in it, nothing else
(``REPLACED``):
* ``parse_ks``, where mutation_draw reads its census k: it returns exactly the run's k (checked against the verified
  E2-M1 list by reported_k, and so inside the E2 block 4000-4999) and refuses any other text (SystemExit, the tool's
  own refusal path);
* ``SCRATCH``, its output root: the job folder, D:/worldparts-data/mutation/reported/<run>/<job>, so that its own
  ``check_out`` takes ``--out <job>/draw`` and nothing else, and refuses an existing folder.
Everything else is mutation_draw's own: the census stream, the first clean attempt (``--max-attempts`` 10), the twin,
the operator applied by ``draw_task``, the bundles (r1/), task.pkl, draw.json, datasheet.json, mutation.json (the
record, the operators not applicable or infeasible, the twin difference, the effect size), SHA256SUMS, run.json and
run.jsonl, idle priority and BLAS at one thread. The runner passes ``--cell F3/G-ind --k <k> --op <op> --realisations
1`` and nothing else.

**The HEAD export, read-only.** ``--version-src`` (default D:/worldparts-data/census/src-6613304, PREREG-H3A 5.1) must
be the export of 6613304: its ``.census-commit`` names the full commit, the commit's tree is the pinned one, and every
blob of ``git ls-tree -r 6613304`` (in this checkout's object database) has the export's bytes, hashed without filters
(census_export.sh's check, here in Python). ``generators``, ``opsim`` and ``validation`` must import from it. During
the call a Python audit hook refuses every write under the export in this process (an open for writing, a rename,
removal, mkdir, ...): the export is read only. The blob check runs again after the call.

**Refusals (exit 2), before anything is loaded or written:** reported_k's k rule (a k-list digest that is not the
file's; a file without its layout or internal digest; a k outside the E2 block or not in the verified E2-M1 list); an
operator other than M1 or M1b (M8 is stage 2, REPLAN item 1), a dose outside OD18's {0.5, 1, 2} Hz, an option other than
M1's ``ref=follows`` or M1b's ``form=affinity`` (the E2a frame's options, also their defaults), an operator or k given
twice; a run name that names a census k as reported_k.ks_named_by_path reads a path (a folder ``k<digits>``, or
``ops-fN-c<k>``: each draw path must name its own k only, L9); a job name that names another k; a run or job that is not
one folder name, leaves its root or passes through a link; a job of another operator, dose, block, k list or export than
its run's ``e2_run.json``; a finished job (an ``end`` line with exit 0; an unfinished one is moved to
``<run>/superseded/``, nothing is deleted); the command line itself (every option once, as its own token). During the
call, exit 2 when the replaced guard refused a call or the export fence refused a write.

**Exit codes.** 0, mutation_draw finished (whatever the draw: no clean draw, an operator not applicable or infeasible:
mutation.json and run.jsonl record it). 2, a refusal. 3, a hash or identity mismatch: the export, its imports,
mutation_draw.py's SHA-256, or in a real run the runner's own files not a commit (reported_k.wrapper_identity_errors);
after the call, the export changed. 4, mutation_draw declined by its own check (its SystemExit). 1, a crash.

**Output.** The job folder ``D:/worldparts-data/mutation/reported/<run>/<job>`` (job default ``k<k>``, five digits)
holds ``e2_reported.jsonl`` (the run record: a ``start`` line with the provenance, an ``end`` line with the outcome),
``mutation_draw-output.txt`` (its console output) and ``draw/``, mutation_draw's ``--out``:
``draw/F3_G-ind/k<k>/a<attempt>/{clean,mut}/``, which names the census k in every draw path (L9 and avmin_reported.py
read ``.../mut`` or ``.../clean`` as ``--draw``). The ``end`` line lists each draw folder with its task.pkl's and
SHA256SUMS's SHA-256, the operators applied, and the keys of the infeasible and not-applicable records.

**Development switch (the real runs refuse it).** ``--development`` replaces ``--block`` and the k list: a dev-e2 k
(14000-14999) only, written under D:/worldparts-data/mutation/dev-e2/<run>/<job> (LABELLER.md 7.17: dev-e2 draws are
mutation_draw's). Everything else is the same, the export included.

**Tests** (tests/test_e2_reported.py) use ``main(argv, _test=...)``, a function argument never on a command line: fake
k lists of dev-e2 k, a data root outside D:/worldparts-data, a stand-in export built from a temporary git repository,
and a stub in place of mutation_draw's ``main``.
"""

from __future__ import annotations

import os

for _v in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):  # before numpy is imported
    os.environ.setdefault(_v, "1")

import sys  # noqa: E402

sys.dont_write_bytecode = True  # no __pycache__ in the export this process imports

import argparse  # noqa: E402
import contextlib  # noqa: E402
import hashlib  # noqa: E402
import importlib  # noqa: E402
import importlib.util  # noqa: E402
import json  # noqa: E402
import subprocess  # noqa: E402
import tempfile  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)


def _load_reported_k():
    spec = importlib.util.spec_from_file_location("reported_k", os.path.join(HERE, "reported_k.py"))
    mod = importlib.util.module_from_spec(spec)
    sys.modules["reported_k"] = mod
    spec.loader.exec_module(mod)
    return mod


RK = _load_reported_k()

# the HEAD export (PREREG-H3A 5.1): git -c core.autocrlf=false archive 6613304
EXPORT = "D:/worldparts-data/census/src-6613304"
EXPORT_COMMIT = "6613304b25cc7ddd1023aece932069157ad4f946"
EXPORT_TREE = "f2503db15d2fd18a46396df40a3de0de2cdf291e"  # git rev-parse 6613304^{tree}
MUTATION_DRAW_REL = "research/mutation_draw.py"
MUTATION_DRAW_SHA256 = "dd504c776f2d6e177390eb767194273f7af345c450cba641f3d6a3f9ba74429a"  # at 6613304 and HEAD
OWN_FILES = ("research/e2_reported.py", "research/reported_k.py")
AREA = "mutation"
BLOCKS = ("E2-M1",)  # E2-M8 is stage 2 (REPLAN item 1)
DEV_E2 = RK.TEST_BLOCK  # 14000-14999
DEV_ROOT = "mutation/dev-e2"  # under the data root
CELL = "F3/G-ind"
OPS = {"M1": ("ref", "follows"), "M1b": ("form", "affinity")}  # the E2a frame's options (each the default)
DOSES = (0.5, 1.0, 2.0)  # OD18; v1 runs 1 and 2 Hz (REPLAN item 3 moves the third dose to stage 2)
REPLACED = ("SCRATCH", "parse_ks")
RECORD_NAME = "e2_reported.jsonl"
OUTPUT_NAME = "mutation_draw-output.txt"
RUN_PIN = "e2_run.json"
EXIT_DECLINED = 4
CODE_PACKAGES = ("generators", "opsim", "validation")


def _err(msg):
    print(msg, file=sys.stderr, flush=True)


def settings(test=None) -> dict:
    """reported_k's settings plus this runner's: the development root, the export and whether the runner's own files
    must be a commit. ``test`` (tests only): dict(block=[lo, hi] inside 14000-14999, data_root=<outside
    D:/worldparts-data>, export=dict(src=<folder>, commit=<full id>, tree=<tree id>, repo=<git repository>))."""
    st = RK.settings(None if test is None else dict(block=test["block"], data_root=test["data_root"]))
    st["dev_root"] = f"{st['data_root']}/{DEV_ROOT}"
    ex = (test or {}).get("export") or {}
    st["export"] = dict(src=ex.get("src", EXPORT), commit=ex.get("commit", EXPORT_COMMIT),
                        tree=ex.get("tree", EXPORT_TREE), repo=ex.get("repo", REPO))
    st["identity"] = test is None
    return st


# ------------------------------------------------------------------------------------------------ the export


def _git(repo, *args, text=True):
    env = dict(os.environ, GIT_OPTIONAL_LOCKS="0")
    try:
        r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=text, timeout=120, env=env)
    except (OSError, subprocess.SubprocessError):
        return None
    return r.stdout if r.returncode == 0 else None


def blob_id(data: bytes) -> str:
    """git hash-object --no-filters of these bytes."""
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def export_check(ex) -> dict:
    """The export against its commit: .census-commit, the commit's tree, and every blob of ``git ls-tree -r`` hashed
    from the export's bytes without filters. Returns dict(errors=[...], n=<blobs checked>, differ, missing)."""
    src, commit = ex["src"], ex["commit"]
    errs, differ, missing = [], [], []
    try:
        with open(os.path.join(src, ".census-commit"), encoding="ascii") as fh:
            named = fh.read().strip()
    except (OSError, UnicodeDecodeError):
        named = None
    if named != commit:
        errs.append(f"{src}/.census-commit names {named!r}, not {commit}")
    tree = (_git(ex["repo"], "rev-parse", f"{commit}^{{tree}}") or "").strip()
    if tree != ex["tree"]:
        errs.append(f"commit {commit} has tree {tree or '(unreadable)'}, not the pinned {ex['tree']}")
    ls = _git(ex["repo"], "ls-tree", "-r", "-z", commit, text=False)
    if ls is None:
        return dict(errors=errs + [f"git ls-tree -r {commit} unreadable in {ex['repo']}"], n=0, differ=[], missing=[])
    n = 0
    for ent in ls.split(b"\0"):
        if not ent:
            continue
        meta, path = ent.split(b"\t", 1)
        mode, kind, want = meta.decode().split()
        if kind != "blob" or mode == "120000":
            continue
        rel = path.decode("utf-8")
        n += 1
        try:
            with open(os.path.join(src, rel), "rb") as fh:
                got = blob_id(fh.read())
        except OSError:
            missing.append(rel)
            continue
        if got != want:
            differ.append(rel)
    if missing or differ:
        errs.append(f"the export differs from {commit[:7]}: {len(differ)} blobs differ {differ[:10]}, {len(missing)} "
                    f"missing {missing[:10]}")
    if n == 0:
        errs.append(f"no blob of {commit[:7]} checked")
    return dict(errors=errs, n=n, differ=differ, missing=missing)


def import_errors(src) -> list:
    """generators, opsim and validation import from the export (first on sys.path)."""
    src_n = RK.norm(src)
    errs = []
    for name in CODE_PACKAGES:
        mod = sys.modules.get(name)
        if mod is not None and not RK.norm(os.path.dirname(getattr(mod, "__file__", "") or "")).startswith(
                src_n + "/"):
            errs.append(f"{name} is already imported from {getattr(mod, '__file__', None)}, not from {src_n}")
    if errs:
        return errs
    sys.path[:] = [src] + [p for p in sys.path if not p or RK.norm(p) != src_n]
    for name in CODE_PACKAGES:
        try:
            mod = importlib.import_module(name)
        except ImportError as e:
            errs.append(f"{name}: not importable from the export ({e})")
            continue
        got = RK.norm(os.path.dirname(getattr(mod, "__file__", "") or ""))
        if not got.startswith(src_n + "/"):
            errs.append(f"{name} imported from {got}, not from {src_n}")
    return errs


class ExportWrite(RuntimeError):
    """A write under the export (read-only) inside a reported E2 call."""


_FENCE = dict(armed=False, root=None, hits=[])
_HOOKED = []
_WRITE_FLAGS = os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_APPEND | os.O_TRUNC
_PATH_EVENTS = {"os.rename": 2, "os.remove": 1, "os.mkdir": 1, "os.rmdir": 1, "os.truncate": 1, "os.chmod": 1,
                "os.utime": 1, "os.symlink": 2, "os.link": 2, "shutil.rmtree": 1, "shutil.move": 2,
                "shutil.copyfile": 2, "shutil.copytree": 2, "shutil.copymode": 2, "shutil.copystat": 2}


def _is_write(event, args) -> list:
    """The paths an audited event would write, or []."""
    if event == "open":
        path, mode, flags = (list(args) + [None, None, None])[:3]
        writes = (isinstance(mode, str) and any(c in mode for c in "wax+")) or (
            isinstance(flags, int) and flags & _WRITE_FLAGS)
        return [path] if writes else []
    n = _PATH_EVENTS.get(event)
    if n is None:
        return []
    if event in ("shutil.copyfile", "shutil.copytree", "shutil.copymode", "shutil.copystat"):
        return list(args[1:2])  # the destination
    return list(args[:n])


def _export_hook(event, args):
    if not _FENCE["armed"]:
        return
    for a in _is_write(event, args):
        if a is None or isinstance(a, int):
            continue
        try:
            p = RK.norm(os.fsdecode(a))
        except (TypeError, ValueError):
            continue
        r = _FENCE["root"]
        if p == r or p.startswith(r + "/"):
            _FENCE["hits"].append(dict(event=event, path=p))
            raise ExportWrite(f"the export is read-only: {event} {p}")


@contextlib.contextmanager
def export_readonly(src):
    """Every write under ``src`` in this process raises ExportWrite before it happens, and is recorded in the yielded
    list. The audit hook is installed once per process (it cannot be removed) and is inert while not armed."""
    if not _HOOKED:
        sys.addaudithook(_export_hook)
        _HOOKED.append(True)
    hits = []
    saved = dict(_FENCE)
    _FENCE.update(armed=True, root=RK.norm(src), hits=hits)
    try:
        yield hits
    finally:
        _FENCE.update(saved)


# ------------------------------------------------------------------------------------------- the command line


def parser():
    ap = argparse.ArgumentParser(prog="e2_reported.py", description=__doc__, allow_abbrev=False,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--block", default=None, choices=BLOCKS)
    ap.add_argument("--klists", default=None)
    ap.add_argument("--klists-sha256", default=None)
    ap.add_argument("--config", default=None)
    ap.add_argument("--config-sha256", default=None)
    ap.add_argument("--development", action="store_true",
                    help="a dev-e2 k (14000-14999) under D:/worldparts-data/mutation/dev-e2; never with --block or a "
                         "k list")
    ap.add_argument("--k", required=True)
    ap.add_argument("--op", required=True)
    ap.add_argument("--version-src", default=None)
    ap.add_argument("--run", required=True)
    ap.add_argument("--job", default=None)
    return ap


def parse(argv):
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
    elif a.block is None or a.klists is None:
        raise RK.Refused("a reported run names --block and --klists (with --klists-sha256, or --config and "
                         "--config-sha256)")
    return a


def parse_op(text) -> dict:
    """One E2 operator: ``M1:<dose>`` or ``M1b:<dose>``, a dose of OD18, and at most the frame's option."""
    parts = str(text).split(":")
    op = parts[0]
    if op not in OPS:
        raise RK.Refused(f"--op {text!r}: E2 runs {' or '.join(OPS)} (M8 and the others are not E2's v1 operators)")
    if len(parts) < 2:
        raise RK.Refused(f"--op {text!r}: a dose in Hz ({', '.join(f'{d:g}' for d in DOSES)})")
    try:
        dose = float(parts[1])
    except ValueError:
        raise RK.Refused(f"--op {text!r}: the dose is not a number") from None
    if dose not in DOSES:
        raise RK.Refused(f"--op {text!r}: a dose of OD18 ({', '.join(f'{d:g}' for d in DOSES)} Hz), not {dose:g}")
    opts = {}
    for kv in parts[2:]:
        key, sep, val = kv.partition("=")
        if not sep or (key, val) != OPS[op] or key in opts:
            raise RK.Refused(f"--op {text!r}: {op} takes only {OPS[op][0]}={OPS[op][1]} (the E2a frame)")
        opts[key] = val
    canon = f"{op}:{dose:g}" + "".join(f":{key}={val}" for key, val in opts.items())
    return dict(op=op, dose=dose, opts=opts, text=canon)


def pin_differs(pin_path, pin):
    """Refused when the run's pin (e2_run.json) holds another operator, dose, block, k list or export."""
    try:
        with open(pin_path, encoding="utf-8") as fh:
            have = json.load(fh)
    except (OSError, ValueError):
        raise RK.Refused(f"{pin_path} unreadable: the run's pin is kept as written") from None
    diff = sorted(x for x in pin if not isinstance(have, dict) or have.get(x) != pin[x])
    if diff:
        raise RK.Refused(f"the run is pinned to another {diff} ({pin_path}): one operator, dose, block, k list and "
                         "export per run")


def ensure_pin(plan):
    """The run's pin, written by its first job (an exclusive create), else checked."""
    try:
        with open(plan["pin_path"], "x", encoding="utf-8", newline="\n") as fh:
            json.dump(dict(plan["pin"], first_job=plan["job"], written=RK.utc()), fh, indent=1)
    except FileExistsError:
        pin_differs(plan["pin_path"], plan["pin"])


def check(a, st) -> dict:
    """Every refusal before anything is written or loaded; returns the run's plan."""
    k = RK.parse_k(a.k)
    op = parse_op(a.op)
    kl, expected_from = None, None
    if a.development:
        if not DEV_E2[0] <= k <= DEV_E2[1]:
            raise RK.Refused(f"--development: a dev-e2 k ({DEV_E2[0]}-{DEV_E2[1]}), not {k}")
        block = "development"
    else:
        block = a.block
        expected, expected_from = RK.expected_digest(block, a.klists_sha256, a.config, a.config_sha256)
        kl = RK.load_klist(a.klists, block, expected, st)
        RK.check_k(k, kl)
    if RK.ks_named_by_path(a.run):
        raise RK.Refused(f"--run {a.run}: a run name names no census k (each draw path names its own k only)")
    job = a.job if a.job is not None else f"k{k:05d}"
    if RK.ks_named_by_path(job) != [k]:
        raise RK.Refused(f"--job {job}: a job folder names its census k {k} (k<k>)")
    if a.development:
        root = f"{st['dev_root']}/{RK.check_name(a.run, 'run')}"
        out = f"{root}/{RK.check_name(job, 'job')}"
        RK.check_under(out, root, depth=1, links_below=st["dev_root"])
    else:
        root, out = RK.job_dir(AREA, a.run, job, st)
    ex = dict(st["export"])
    if a.version_src is not None:
        ex["src"] = a.version_src
    if RK.norm(ex["src"]) != RK.norm(st["export"]["src"]):
        raise RK.Refused(f"--version-src {a.version_src}: E2 draws from the HEAD export {st['export']['src']} only")
    if not os.path.isdir(ex["src"]):
        raise RK.Refused(f"--version-src {ex['src']}: no such folder")
    rec = RK.RunRecord(os.path.join(out, RECORD_NAME))
    if any(x and x.get("event") == "end" and x.get("exit") == RK.EXIT_OK for x in rec.lines()):
        raise RK.Refused(f"{out} is a finished job (exit 0): it is never rerun into its own folder")
    pin = dict(block=block, op=op["text"], cell=CELL, klist_sha256=None if kl is None else kl["sha256"],
               export=RK.norm(ex["src"]), export_commit=ex["commit"], development=bool(a.development))
    pin_path = os.path.join(root, RUN_PIN)
    if os.path.isfile(pin_path):
        pin_differs(pin_path, pin)
    inputs = ([a.klists] if a.klists else []) + ([a.config] if a.config else [])
    return dict(k=k, op=op, block=block, kl=kl, expected_from=expected_from, root=root, out=out, job=job, export=ex,
                pin=pin, pin_path=pin_path, inputs=inputs, development=bool(a.development),
                draw_argv=["--out", f"{out}/draw", "--cell", CELL, "--k", str(k), "--op", op["text"],
                           "--realisations", "1"])


# --------------------------------------------------------------------------------------------- mutation_draw


def make_guard(k, calls):
    """The replacement of mutation_draw's parse_ks: exactly the run's k, as the one token it was given."""

    def parse_ks(text):
        ent = dict(text=str(text), ok=False)
        calls.append(ent)
        if str(text) != str(k):
            raise SystemExit(f"reported run: --k {text!r} is not this run's census k ({k})")
        ent["ok"] = True
        return [k]

    return parse_ks


def prepare_mutation_draw(src, root_job, k, calls):
    """The export's mutation_draw.py, executed from the bytes whose SHA-256 is pinned, with the REPLACED names set."""
    mod = RK.load_verified_module(os.path.join(src, MUTATION_DRAW_REL), "mutation_draw", MUTATION_DRAW_SHA256)
    mod.SCRATCH = root_job
    mod.parse_ks = make_guard(k, calls)
    return mod


def call_mutation_draw(mod, argv):
    """mutation_draw's own main on the argv the runner built (it reads sys.argv; tests replace this one function)."""
    saved = list(sys.argv)
    sys.argv = ["mutation_draw.py"] + list(argv)
    try:
        return mod.main()
    finally:
        sys.argv[:] = saved


@contextlib.contextmanager
def temp_in(tmp):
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


def draws_made(out) -> list:
    """Each draw folder under ``<job>/draw`` (``F3_G-ind/k<k>/a<attempt>/<clean|mut>``): its path, the SHA-256 of its
    task.pkl and SHA256SUMS, and for mut/ the operators applied and the keys of what mutation.json records as
    infeasible or not applicable."""
    base = os.path.join(out, "draw")
    found = []
    for r, ds, _ in os.walk(base):
        ds.sort()
        for v in ("clean", "mut"):
            if v in ds:
                d = os.path.join(r, v)
                ent = dict(variant=v, path=RK.norm(d), ks_named=RK.ks_named_by_path(d))
                for f in ("task.pkl", "SHA256SUMS"):
                    p = os.path.join(d, f)
                    ent[f] = RK.sha256_file(p) if os.path.isfile(p) else None
                mj = os.path.join(d, "mutation.json")
                if os.path.isfile(mj):
                    try:
                        with open(mj, encoding="utf-8") as fh:
                            m = json.load(fh)
                        ent.update(applied=sorted(e.get("op") for e in ((m.get("record") or {}).get("ops") or [])),
                                   infeasible=sorted(m.get("infeasible") or {}),
                                   not_applicable=sorted(m.get("not_applicable") or {}))
                    except (OSError, ValueError, AttributeError) as e:
                        ent["mutation_json"] = f"unreadable ({e.__class__.__name__})"
                found.append(ent)
        ds[:] = [x for x in ds if x not in ("clean", "mut")]
    return found


# ---------------------------------------------------------------------------------------------------- the run


def run(plan, argv, st) -> int:
    root, out, k, ex = plan["root"], plan["out"], plan["k"], plan["export"]
    errs = RK.wrapper_identity_errors(REPO, OWN_FILES) if st["identity"] else []
    pre = export_check(ex)
    errs += pre["errors"]
    if not errs:
        errs += import_errors(ex["src"])
    if errs:
        _err("identity mismatch: " + "; ".join(errs))
        return RK.EXIT_HASH
    calls = []
    try:
        mod = prepare_mutation_draw(ex["src"], out, k, calls)
    except RK.HashMismatch as e:
        _err(f"hash mismatch: {e}")
        return RK.EXIT_HASH
    git = RK.git_state(REPO)
    os.makedirs(root, exist_ok=True)
    try:
        ensure_pin(plan)
    except RK.Refused as e:
        _err(f"refused: {e}")
        return RK.EXIT_REFUSED
    moved = None
    if os.path.lexists(out):  # an unfinished start: kept aside, the job starts afresh
        moved = supersede(out, RK.check_under(f"{root}/superseded/{os.path.basename(out)}", root,
                                              links_below=os.path.dirname(root)))
    os.makedirs(out)
    rr = RK.RunRecord(os.path.join(out, RECORD_NAME))
    kl = plan["kl"]
    rr.start(wrapper="e2_reported", argv=list(argv), test=st["test"], development=plan["development"],
             block=plan["block"], k=k, op=plan["op"], run_root=root, job=plan["job"], out=out, superseded=moved,
             klist=None if kl is None else dict(path=kl["path"], sha256=kl["sha256"],
                                                expected_from=plan["expected_from"], layout=kl["layout"],
                                                cell=kl["cell"], census=kl["census"],
                                                census_range=list(kl["census_range"]), n=kl["n"], digest=kl["digest"]),
             run_pin=dict(path=RK.norm(plan["pin_path"]), sha256=RK.sha256_file(plan["pin_path"])),
             export=dict(src=RK.norm(ex["src"]), commit=ex["commit"], tree=ex["tree"], blobs_checked=pre["n"]),
             imports={n: RK.norm(sys.modules[n].__file__) for n in CODE_PACKAGES},
             mutation_draw=dict(module="mutation_draw", file=RK.norm(mod.__file__), sha256=MUTATION_DRAW_SHA256,
                                replaced=list(REPLACED), scratch=out, argv=plan["draw_argv"]),
             inputs=RK.inputs_sha256(plan["inputs"]),
             wrapper_files={f: RK.sha256_file(os.path.join(REPO, f)) for f in OWN_FILES}, git=git)
    code, outcome, hits = None, None, []
    try:
        with export_readonly(ex["src"]) as hits, temp_in(os.path.join(out, "tmp")), \
                open(os.path.join(out, OUTPUT_NAME), "a", encoding="utf-8") as fh, \
                contextlib.redirect_stdout(fh), contextlib.redirect_stderr(fh):
            rc = call_mutation_draw(mod, plan["draw_argv"])
        code, outcome = (RK.EXIT_OK, "mutation_draw finished") if rc in (0, None) else \
            (EXIT_DECLINED, f"mutation_draw returned {rc}")
    except ExportWrite as e:
        code, outcome = RK.EXIT_REFUSED, f"refused: {e}"
    except SystemExit as e:
        if any(not c["ok"] for c in calls):
            code, outcome = RK.EXIT_REFUSED, f"refused by the replaced k guard: {e.code}"
        elif e.code in (0, None):
            code, outcome = RK.EXIT_OK, "mutation_draw finished"
        else:
            code, outcome = EXIT_DECLINED, f"mutation_draw declined: {e.code}"
    except BaseException as e:
        rr.end(exit=RK.EXIT_CRASH, outcome=f"crash: {type(e).__name__}: {e}", guard_calls=calls, export_writes=hits)
        raise
    if code == RK.EXIT_OK and any(not c["ok"] for c in calls):
        code, outcome = RK.EXIT_REFUSED, "the replaced k guard refused a call that was caught"
    if code == RK.EXIT_OK and hits:
        code, outcome = RK.EXIT_REFUSED, "the export fence refused a write that was caught"
    post = export_check(ex)
    if code == RK.EXIT_OK and post["errors"]:
        code, outcome = RK.EXIT_HASH, "the export changed during the run (the draws stand)"
    draws = draws_made(out)
    rr.end(exit=code, outcome=outcome, guard_calls=calls, export_writes=hits, export_unchanged=not post["errors"],
           export_errors=post["errors"], draws=draws)
    print(f"e2_reported: {plan['block']} k{k} {plan['op']['text']}, job {out}: exit {code} ({len(draws)} draw "
          "folders)", flush=True)
    return code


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
    return run(plan, argv, st)


if __name__ == "__main__":
    sys.exit(main())
