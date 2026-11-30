"""H3a reported census: ``research/census_x.py`` byte for byte on the E3 block of census k (PREREG-H3A 5.2.3, 10.1).

REPORTED RUNS. ``census_x.py`` refuses census k outside its development block (11000-11999). This wrapper checks the
SHA-256 of ``census_x.py`` and ``census_registry.json`` against PREREG-H3A 5.2, executes exactly the bytes it hashed
as the module ``census_x``, and replaces only two things in it: its k guard (``DEV_BLOCK`` becomes the E3 block,
1000-2999, after the wrapper has checked every k against the k lists derived from the drand round, PREREG-H3A 3.3.5)
and its output root (``SCRATCH`` becomes ``sealed-h3a/x`` for ``run``, ``h3a-scope`` for ``draw``). It adds one
command, ``draw --pairing-only`` (the scope pass, 6.5.3). It changes no check, tolerance, pattern or registry entry.

    PY=D:/worldparts-data/mutation/venv-branch/Scripts/python.exe
    PYTHONPATH=<run commit worktree> $PY -P research/census_reported.py run --block E3 \
        --version-src D:/worldparts-data/census/src-<version> --klists KLISTS-H3A.json --klists-sha256 <digest> \
        [--subsample SUBSAMPLE-H3A.json --subsample-sha256 <digest>] --checks all \
        --out D:/worldparts-data/census/sealed-h3a/x/<version>/<job> --cells F3/G-ind --k 1000,1008
    (--subsample only with --cells F3/G-ind: the job x-<version>-F3_G-ind-sub-c01)
    PYTHONPATH=... $PY -P research/census_reported.py draw --pairing-only --block E3 \
        --version-src D:/worldparts-data/census/src-6613304 --klists KLISTS-H3A.json --klists-sha256 <digest> \
        --out D:/worldparts-data/census/h3a-scope/batch-00 --cells F3/G-ind --k <batch 0 of the E3-sub order>

The command lines are the ones ``reports/opsbench/paper/h3a/build_jobs.py`` writes; ``build_jobs.accepts`` is the k
rule below, written once there (tests/test_census_reported.py checks the two agree on the same command lines).

**Refusals (exit 2), before census_x is imported or anything is drawn:**
* the k rule (PREREG-H3A 3.3.5, 10.1.2; ``k_rule``): ``--klists-sha256`` is not the SHA-256 of ``--klists`` (and
  likewise ``--subsample``); a k outside 1000-2999; a ``run`` k that is not in the k list of its own cell and
  template (``e3_x["<cell>|j<k mod n>"]``), or with ``--subsample`` (the job ``x-...-sub``) a k not in the subsample;
  a ``draw`` that is not ``--pairing-only``, not F3/G-ind or has a k not in the E3-sub order; ``run`` output outside
  ``sealed-h3a/x/``, ``draw`` output outside ``h3a-scope/``;
* the command line itself, so that the k rule means what it says: one cell; ``--k`` a comma-separated list of census
  k, none repeated; every option once and as its own token (``build_jobs.accepts`` reads the first ``--k``; argparse
  would take the last); an output path that leaves its root once ``..`` is resolved (the k rule tests a string
  prefix, as accepts does); a code root whose ``.census-commit`` names neither version; ``--attempt``, ``--pairing``
  or ``--realisations`` with ``draw --pairing-only`` (the scope pass takes the first clean attempt and writes only its
  pairing file). An unknown argument is argparse's own refusal, also exit 2.
* rules the k rule of accepts does not state: ``run --subsample`` with a cell other than F3/G-ind (3.3.5: only the
  ``x-...-sub`` job takes subsample k); ``run`` output that is not one folder under ``sealed-h3a/x/<version>/``, the
  version of ``--version-src``; ``run`` with ``--checks`` other than ``all`` or with ``--no-f4-box`` (5.3.1, 5.3.4);
  ``draw --pairing-only`` from an export other than HEAD's (6.5.3).
* after census_x is loaded and before anything is drawn: census_x's own guards (its k guard and scratch guard, on the
  block and root that replaced its own), and a scope pairing file that holds a line that is no scope record of this
  job (checked before anything in the file is moved).

**Exit codes.** 0 for every census outcome (X or not, any census error recorded, no clean draw); 2 a refusal
(including census_x's own guards, which raise SystemExit); 3 a hash or identity mismatch (census_x.py or the
registry; ``import_version``'s check that ``generators`` came from the code root named); 1 a crash only (an uncaught
traceback on stderr).

**Output.** ``run``: census_x's own layout under ``--out`` (``run.json``, ``<F>_<G>/kNNNNN/aNNN/`` with ``task.pkl``,
``r1/``, ``census.json``, plus ``pairing.jsonl`` and ``timing.jsonl``, the per-draw log), census_x's console output
in ``census_x-output.txt``, ``census_reported.jsonl`` (one line at each start and end: the hashes, the k-list and
subsample digests, the resume counts; never a finding), and ``tmp/``: temporary files and the working directory (a
G-epa draw's EPANET project holds the true network). ``draw --pairing-only``: each k is drawn in memory and one line
goes to ``<out>-pairing.jsonl`` with only PAIRING_KEYS (no task, gold, datasheet, fault, fingerprint or bundle; no
``<out>`` folder; temporary files in ``<out>-tmp``, removed at the end when empty). Standard output gets only counts
of k; no finding or count of findings is printed.

**Resume (PREREG-H3A 9.5).** ``run`` keeps every draw whose ``census.json`` is complete and every k that
``timing.jsonl`` records as having no clean draw; a partial draw folder (no complete ``census.json``) is moved to
``<out>/superseded/`` and drawn again; an earlier ``run.json`` is moved there too. A draw redone so has its
``pairing.jsonl`` line twice (census_x writes it before the checks): the lines are identical. ``draw --pairing-only``
keeps the k already in its pairing file. A log whose last line was cut short is moved to ``superseded/`` (for the
scope pass ``<out>-superseded/``) and rewritten with its complete lines. Nothing is deleted or overwritten.

**Tests** (tests/test_census_reported.py) use development k only, through ``main(argv, _test=...)``: a switch that is
not on the command line, opens no k outside 11000-11999 (dev-census) and takes no root under D:/worldparts-data/census.
"""

from __future__ import annotations

import os

for _v in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):  # before census_x imports numpy
    os.environ.setdefault(_v, "1")

import sys  # noqa: E402

sys.dont_write_bytecode = True  # no __pycache__ in the census export this process imports (as e3_gate_run.py)

import argparse  # noqa: E402
import contextlib  # noqa: E402
import datetime as dt  # noqa: E402
import hashlib  # noqa: E402
import importlib.util  # noqa: E402
import json  # noqa: E402
import tempfile  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
CENSUS_X = os.path.join(HERE, "census_x.py")
REGISTRY = os.path.join(HERE, "census_registry.json")
# PREREG-H3A 5.2: the census code of record (opsbench PR #16, merge 6b0ec50), SHA-256 of `git show 6b0ec50:<path>`
CENSUS_X_SHA256 = "94b5cfced224bbdef2d34b1b6cc1bc8d583b39893d899fef459f94ea6fe56035"
REGISTRY_SHA256 = "71449114dfd2e7f7f70f4d9142010f7533bfafc14d53ace70d58fcb96a13688b"

BLOCKS = {"E3": (1000, 2999)}  # PREREG-H3A 3.1: the one reported block this wrapper opens (h3a/klists.py E3_BLOCK)
TEST_BLOCK = (11000, 11999)  # dev-census: the only k the test switch can open
X_ROOT = "D:/worldparts-data/census/sealed-h3a/x"  # run output (PREREG-H3A 7.1; build_jobs CFG sealed + "/x/")
SCOPE_ROOT = "D:/worldparts-data/census/h3a-scope"  # draw --pairing-only output (6.5.3; build_jobs CFG scope_out)
# test-set slots per cell (generators/cells.py COUNTS["test"]; h3a/klists.py CELL_N): template j = k mod n
CELL_N = {"F1/G-ind": 5, "F1/G-epa": 5, "F2/G-ind": 8, "F3/G-ind": 8, "F3/G-epa": 8, "F4/G-ind": 4, "F4/G-epa": 4}
SUB_CELL = "F3/G-ind"  # the scope pass and the paired subsample (h3a/klists.py SUB_CELL)
VERSIONS = ("0bc65c2", "6613304")  # the two census exports (PREREG-H3A 5.1)
HEAD = "6613304"  # the scope pass runs at HEAD only (PREREG-H3A 6.5.3; build_jobs HEAD)
# the only fields a scope record holds (PREREG-H3A 6.5.3, 10.1.2): what plant a k drew, and nothing of its task
PAIRING_KEYS = ("cell", "k", "attempt", "status", "archetype", "control", "drive", "version", "n_redraws")
EXIT_REFUSED = 2
EXIT_HASH = 3


class HashMismatch(Exception):
    pass


def sha_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def read_bytes(path: str) -> bytes:
    with open(path, "rb") as fh:
        return fh.read()


def _norm(p):
    return os.path.normcase(os.path.abspath(p)).replace("\\", "/").rstrip("/")


def _utc():
    return dt.datetime.now(dt.UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def _err(msg):
    print(msg, file=sys.stderr, flush=True)


def hash_errors() -> list:
    """PREREG-H3A 10.1.1: census_x.py and the registry beside this file must be the census code of record."""
    errs = []
    for path, want in ((CENSUS_X, CENSUS_X_SHA256), (REGISTRY, REGISTRY_SHA256)):
        try:
            got = sha_bytes(read_bytes(path))
        except OSError as e:
            got = f"unreadable ({e.__class__.__name__})"
        if got != want:
            errs.append(f"{os.path.basename(path)}: SHA-256 {got}, PREREG-H3A 5.2 says {want}")
    return errs


def settings(test=None) -> dict:
    """The block and the roots: E3 and the sealed roots, or (tests only) a development block and the test's roots."""
    if test is None:
        return dict(test=False, block=BLOCKS["E3"], x_root=X_ROOT, scope_root=SCOPE_ROOT)
    lo, hi = (int(x) for x in test["block"])
    if not TEST_BLOCK[0] <= lo <= hi <= TEST_BLOCK[1]:
        raise ValueError(f"the test switch opens development k {TEST_BLOCK[0]}-{TEST_BLOCK[1]} only, not {lo}-{hi}")
    roots = [str(test["x_root"]).rstrip("/\\"), str(test["scope_root"]).rstrip("/\\")]
    if any(_norm(r).startswith(_norm("D:/worldparts-data/census") + "/") for r in roots):
        raise ValueError("the test switch writes nowhere under D:/worldparts-data/census")
    return dict(test=True, block=(lo, hi), x_root=roots[0], scope_root=roots[1])


# ------------------------------------------------------------------------------------------- the command line


def parser():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter,
                                 allow_abbrev=False)
    sp = ap.add_subparsers(dest="cmd", required=True)
    for nm in ("run", "draw"):
        p = sp.add_parser(nm, allow_abbrev=False)
        p.add_argument("--block", required=True, choices=sorted(BLOCKS))
        p.add_argument("--version-src", required=True)
        p.add_argument("--klists", required=True)
        p.add_argument("--klists-sha256", required=True)
        p.add_argument("--subsample", default=None)
        p.add_argument("--subsample-sha256", default=None)
        p.add_argument("--out", required=True)
        p.add_argument("--cells", required=True)
        p.add_argument("--k", required=True)
        if nm == "run":  # census_x run's own arguments
            p.add_argument("--checks", default="all")
            p.add_argument("--no-f4-box", action="store_true")
        else:  # census_x draw's own arguments; the scope pass refuses the three (other_refusals)
            p.add_argument("--pairing-only", action="store_true")
            p.add_argument("--attempt", type=int, default=None)
            p.add_argument("--realisations", default=None)
            p.add_argument("--pairing", default=None)
    return ap


def parse(argv):
    """argparse, after two refusals that keep the parsed command line equal to what build_jobs.accepts reads: every
    option once (accepts reads the first ``--k``, argparse the last) and as its own token (no ``--opt=value``)."""
    opts = [t for t in argv if t.startswith("--")]
    bad = sorted({t for t in opts if "=" in t} | {t for t in opts if opts.count(t) > 1})
    if bad:
        raise ValueError(f"options must be given once each and as separate tokens: {bad}")
    return parser().parse_args(argv)


def parse_k(text):
    """``--k`` exactly as build_jobs.accepts reads it: comma-separated integers (no ranges)."""
    try:
        return [int(x) for x in str(text).split(",")]
    except ValueError:
        return None


def load_inputs(a):
    """(k lists, subsample or None, their SHA-256, errors): the files' own bytes, hashed and parsed."""
    errs, kl, sub, kl_sha, sub_sha = [], None, None, None, None
    try:
        b = read_bytes(a.klists)
        kl_sha, kl = sha_bytes(b), json.loads(b)
        if not isinstance(kl.get("e3_x"), dict) or not isinstance(kl.get("e3_sub_order"), list):
            errs.append("--klists holds no e3_x and e3_sub_order")
            kl = None
    except (OSError, ValueError, AttributeError) as e:  # AttributeError: JSON that is not an object
        errs.append(f"--klists unreadable ({e.__class__.__name__})")
        kl = None
    if a.subsample is not None:
        try:
            b = read_bytes(a.subsample)
            sub_sha, sub = sha_bytes(b), json.loads(b)
            if not isinstance(sub.get("sub"), list):
                errs.append("--subsample holds no sub list")
                sub = None
        except (OSError, ValueError, AttributeError) as e:
            errs.append(f"--subsample unreadable ({e.__class__.__name__})")
            sub = None
    return kl, sub, kl_sha, sub_sha, errs


def k_rule(a, ks, kl, sub, kl_sha, sub_sha, st) -> list:
    """The wrapper k rule of PREREG-H3A 3.3.5 and 10.1.2 exactly as build_jobs.accepts states it for a census job
    (same checks, same order, the output root as a string prefix): digests match their files; every k in the block;
    a ``run`` k in its own cell and template's list (with --subsample: in the subsample); a ``draw`` pairing-only,
    F3/G-ind, k in the E3-sub order; the output under its root. The digests are checked against the files here,
    against the run log's values in accepts: the same check when the file is the one the jobs file names."""
    errs = []
    if a.klists_sha256 != kl_sha:
        errs.append("k-list digest: --klists-sha256 is not the SHA-256 of --klists")
    if a.subsample is not None and a.subsample_sha256 != sub_sha:
        errs.append("subsample digest: --subsample-sha256 is not the SHA-256 of --subsample")
    lo, hi = st["block"]
    if not all(lo <= k <= hi for k in ks):
        errs.append(f"k outside {lo}-{hi}")
    if a.cmd == "draw":
        if not a.pairing_only or not set(ks) <= set(kl["e3_sub_order"]) or a.cells != SUB_CELL:
            errs.append("scope draw: pairing-only, F3/G-ind, k in the E3-sub order")
        if not a.out.startswith(st["scope_root"] + "/"):
            errs.append(f"scope output root: --out must be under {st['scope_root']}/")
    else:
        if a.subsample is not None:
            good = sub is not None and set(ks) <= set(sub["sub"])
        else:
            good = a.cells in CELL_N and all(k in kl["e3_x"].get(f"{a.cells}|j{k % CELL_N[a.cells]}", []) for k in ks)
        if not good:
            errs.append(f"census run: a k outside {a.cells}'s own lists")
        if not a.out.startswith(st["x_root"] + "/"):
            errs.append(f"census output root: --out must be under {st['x_root']}/")
    return errs


def census_commit(src):
    try:
        with open(os.path.join(src, ".census-commit"), encoding="ascii") as fh:
            return fh.read().strip()
    except (OSError, UnicodeDecodeError):
        return None


def other_refusals(a, ks, st) -> list:
    """Refusals beyond the k rule, on what the command line must be for the k rule to mean what it says. Four of
    them are rules the k rule of build_jobs.accepts does not state (PREREG-H3A 3.3.3, 3.3.5, 5.3, 6.5.3): a run with
    --subsample is the F3/G-ind subsample job; a run's output is one job folder of its own version; a scope draw
    runs at HEAD; and the reported procedure is ``run --checks all`` with the F4 box on."""
    errs = []
    root = st["x_root"] if a.cmd == "run" else st["scope_root"]
    under = _norm(a.out).startswith(_norm(root) + "/")
    if not under:  # the k rule's prefix test, after resolving ``..``
        errs.append(f"--out leaves {root}/ once normalised")
    if a.cells not in CELL_N:
        errs.append(f"--cells: one cell of {sorted(CELL_N)}, not {a.cells!r}")
    if len(set(ks)) != len(ks):
        errs.append("--k: a census k is repeated")
    commit = census_commit(a.version_src)
    version = commit[:7] if commit and commit[:7] in VERSIONS else None
    if version is None:
        errs.append(f"--version-src: its .census-commit names neither {' nor '.join(VERSIONS)} (a census export)")
    if a.cmd == "run":
        if a.subsample is not None and a.cells != SUB_CELL:  # 3.3.5: the x-sub exception is F3/G-ind's only
            errs.append(f"--subsample: the census X job on subsample k is {SUB_CELL} only, not {a.cells}")
        rel = _norm(a.out)[len(_norm(root)) + 1:].split("/")
        if under and version is not None and not (len(rel) == 2 and rel[0] == version and rel[1]):
            errs.append(f"--out must be {root}/{version}/<job> (one folder under the export's version) once "
                        "normalised")
        if a.checks != "all":
            errs.append("--checks all: the reported procedure runs every check (PREREG-H3A 5.3.1)")
        if a.no_f4_box:
            errs.append("--no-f4-box: the reported F4 flip scan has its box on (PREREG-H3A 5.3.4)")
    else:
        if version is not None and version != HEAD:
            errs.append(f"draw --pairing-only: the scope pass runs at HEAD ({HEAD}) only, not {version}")
        if a.attempt is not None or a.pairing is not None or a.realisations is not None:
            errs.append("draw --pairing-only draws the first clean attempt and writes only <out>-pairing.jsonl: "
                        "no --attempt, --pairing or --realisations")
    return errs


def check(argv, test=None):
    """(parsed arguments, context, refusals); nothing is imported or drawn. argparse's own refusals raise
    SystemExit(2), and a repeated or ``=`` option raises ValueError."""
    st = settings(test)
    a = parse(argv)
    ks = parse_k(a.k)
    if ks is None:
        return a, None, ["--k: comma-separated census k"]
    kl, sub, kl_sha, sub_sha, errs = load_inputs(a)
    if kl is not None and (a.subsample is None or sub is not None):
        errs += k_rule(a, ks, kl, sub, kl_sha, sub_sha, st)
    errs += other_refusals(a, ks, st)
    ctx = dict(st=st, ks=ks, klists_sha256=kl_sha, subsample_sha256=sub_sha, commit=census_commit(a.version_src))
    return a, ctx, errs


def k_rule_errors(argv, test=None) -> list:
    """The k rule alone on a command line (tests: compared with build_jobs.accepts on the same jobs)."""
    st = settings(test)
    a = parse(argv)
    ks = parse_k(a.k)
    if ks is None:
        return ["--k: comma-separated census k"]
    kl, sub, kl_sha, sub_sha, errs = load_inputs(a)
    if errs:
        return errs
    return k_rule(a, ks, kl, sub, kl_sha, sub_sha, st)


# ---------------------------------------------------------------------------------------------------- census_x


def load_census_x():
    """census_x from the very bytes whose SHA-256 is checked here (not read again from disk), as module census_x."""
    src = read_bytes(CENSUS_X)
    if sha_bytes(src) != CENSUS_X_SHA256:
        raise HashMismatch(f"census_x.py: SHA-256 {sha_bytes(src)}, PREREG-H3A 5.2 says {CENSUS_X_SHA256}")
    spec = importlib.util.spec_from_file_location("census_x", CENSUS_X)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["census_x"] = mod
    exec(compile(src, CENSUS_X, "exec"), mod.__dict__)
    if _norm(mod.REGISTRY_PATH) != _norm(REGISTRY):
        raise HashMismatch(f"census_x reads its registry from {mod.REGISTRY_PATH}, not {REGISTRY}")
    return mod


def import_code(cx, src):
    """census_x.import_version (the export first on sys.path, ``generators`` from it, the census stream registered).
    Its own SystemExit says the code root is not the one named: an identity mismatch, exit 3 (as e3_gate_run.py).
    cmd_run calls it again, which changes nothing."""
    try:
        return cx.import_version(src)
    except SystemExit as e:
        raise HashMismatch(f"identity: {e.code}") from None


def redirect_temp(tmp):
    """Temporary files and the working directory into ``tmp``, inside the job's closed output (as e3_gate_run.py
    redirect_writes does). A G-epa draw and its leak check open an EPANET project in ``tempfile.mkdtemp()``
    (generators/gepa.py Toolkit: truth.inp, the true network with its fault and condition values), and EPANET keeps
    its own scratch files in TMP: without this they would sit in the user's %TEMP%, outside the sealed folder, while a
    job runs, while it is paused, and for good if it is killed. Called after census_x is loaded (it imports only
    numpy) and before ``generators``, wntr or the EPANET library are."""
    os.makedirs(tmp, exist_ok=True)
    tempfile.tempdir = tmp
    for v in ("TMP", "TEMP", "TMPDIR"):
        os.environ[v] = tmp
    os.chdir(tmp)
    return _norm(tmp)


def _append(path, rec):
    with open(path, "a", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(rec, default=str) + "\n")


def _supersede(src, dst):
    """Move ``src`` to ``dst`` (or ``dst-1``, ``dst-2``, ... if taken); nothing is deleted."""
    cand, i = dst, 0
    while os.path.exists(cand):
        i += 1
        cand = f"{dst}-{i}"
    os.makedirs(os.path.dirname(cand), exist_ok=True)
    os.rename(src, cand)
    return cand


def heal_jsonl(path, sup_dir):
    """A JSON-lines file cut short in its last line (a crash while appending): moved to ``sup_dir`` and rewritten with
    its complete lines, so the next append starts a line of its own. Returns True when it did so."""
    if not os.path.isfile(path):
        return False
    data = read_bytes(path)
    if not data or data.endswith(b"\n"):
        return False
    _supersede(path, os.path.join(sup_dir, os.path.basename(path)))
    with open(path, "wb") as fh:
        fh.write(data[:data.rfind(b"\n") + 1])
    return True


def _json_lines(path):
    out = []
    if os.path.isfile(path):
        with open(path, encoding="utf-8") as fh:
            for ln in fh:
                if ln.strip():
                    try:
                        out.append(json.loads(ln))
                    except ValueError:
                        out.append(None)
    return out


def _complete(d, cell, k):
    """A draw folder census_x finished: its census.json exists, parses and names this cell and k."""
    p = os.path.join(d, "census.json")
    if not os.path.isfile(p):
        return False
    try:
        with open(p, encoding="utf-8") as fh:
            rec = json.load(fh)
    except (OSError, ValueError):
        return False
    return isinstance(rec, dict) and rec.get("cell") == cell and rec.get("k") == k


def run_census(cx, a, ctx, argv):
    """census_x ``run`` on the k this job has not finished; its console output goes into the output folder, its
    temporary files into <out>/tmp.

    A draw that crashed during its checks left a folder with no census.json: it is moved to superseded/ and drawn
    again, and census_x appends that k's pairing.jsonl line a second time (it writes the line before the checks).
    The two lines are identical, and census_x pairs draws by (cell, k). A draw that crashed after its census.json was
    written and before its timing.jsonl line is kept as complete, with no timing line."""
    st, out, cell = ctx["st"], a.out, a.cells
    fg = cell.replace("/", "_")
    sup = os.path.join(out, "superseded")
    if not cx.under_scratch(out):  # census_x's own guard, on the root that replaced its scratch root
        raise SystemExit(f"--out must be under {cx.SCRATCH}")
    os.makedirs(out, exist_ok=True)
    tmp = redirect_temp(os.path.join(out, "tmp"))
    import_code(cx, a.version_src)
    healed = [f for f in ("timing.jsonl", "pairing.jsonl") if heal_jsonl(os.path.join(out, f), sup)]
    no_clean = {r.get("k") for r in _json_lines(os.path.join(out, "timing.jsonl"))
                if isinstance(r, dict) and r.get("cell") == cell and r.get("status") == "no clean draw"}
    prev, todo, moved = [], [], 0
    for k in ctx["ks"]:
        kd = os.path.join(out, fg, f"k{k:05d}")
        complete = False
        if os.path.isdir(kd):
            for name in sorted(os.listdir(kd)):
                if _complete(os.path.join(kd, name), cell, k):
                    complete = True
                else:  # PREREG-H3A 9.5.2: a partial draw folder is kept aside and the draw redone
                    _supersede(os.path.join(kd, name), os.path.join(sup, fg, f"k{k:05d}", name))
                    moved += 1
        (prev if complete or k in no_clean else todo).append(k)
    log = os.path.join(out, "census_reported.jsonl")
    _append(log, dict(event="start", time_utc=_utc(), argv=list(argv), test=st["test"], block=list(st["block"]),
                      x_root=st["x_root"], klists=os.path.abspath(a.klists), klists_sha256=ctx["klists_sha256"],
                      subsample=os.path.abspath(a.subsample) if a.subsample else None,
                      subsample_sha256=ctx["subsample_sha256"], census_x_sha256=CENSUS_X_SHA256,
                      registry_sha256=REGISTRY_SHA256, wrapper_sha256=sha_bytes(read_bytes(os.path.abspath(__file__))),
                      version_commit=ctx["commit"], k=len(ctx["ks"]), complete_before=len(prev),
                      superseded_folders=moved, healed_logs=healed, to_run=len(todo), tempdir=tmp))
    if todo:
        if os.path.exists(os.path.join(out, "run.json")):  # census_x rewrites run.json at every start
            _supersede(os.path.join(out, "run.json"), os.path.join(sup, "run.json"))
        ns = argparse.Namespace(version_src=a.version_src, out=out, cells=cell, k=",".join(str(k) for k in todo),
                                checks=a.checks, no_f4_box=a.no_f4_box)
        with open(os.path.join(out, "census_x-output.txt"), "a", encoding="utf-8") as fh, \
                contextlib.redirect_stdout(fh), contextlib.redirect_stderr(fh):
            cx.cmd_run(ns)
    _append(log, dict(event="end", time_utc=_utc(), ran=len(todo)))
    print(f"census_reported run: {len(ctx['ks'])} k; {len(prev)} complete from an earlier start, {moved} partial "
          f"draw folder(s) moved to superseded/, {len(todo)} run now", flush=True)
    return 0


def _scope_line(r, cell, ks, commit):
    return isinstance(r, dict) and set(r) == set(PAIRING_KEYS) and r["cell"] == cell and r["k"] in ks \
        and r["version"] == commit


def draw_pairing_only(cx, a, ctx):
    """The scope pass (PREREG-H3A 6.5.3): each k drawn in memory (first clean attempt); one line of PAIRING_KEYS per
    k appended to <out>-pairing.jsonl; no draw folder, no task, nothing else written. Temporary files and the working
    directory are <out>-tmp, removed at the end when it is empty (F3/G-ind opens no EPANET project); an <out>-tmp
    that something wrote into is kept."""
    cell, ks = a.cells, ctx["ks"]
    base = a.out.rstrip("/\\")
    path = base + "-pairing.jsonl"
    cx.check_ks(ks)  # census_x's own guards, on the block and the root that replaced its own
    if not cx.under_scratch(path):
        raise SystemExit(f"--out must be under {cx.SCRATCH}")
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    data = read_bytes(path) if os.path.isfile(path) else b""
    prev = set()
    for ln in data[:data.rfind(b"\n") + 1].decode("utf-8", errors="replace").splitlines():  # its complete lines
        if not ln.strip():
            continue
        try:
            r = json.loads(ln)
        except ValueError:
            r = None
        if not _scope_line(r, cell, ks, ctx["commit"]):  # checked before anything is moved or written
            raise SystemExit(f"{path} holds a line that is not a scope record of this job: nothing is overwritten")
        prev.add(r["k"])
    heal_jsonl(path, base + "-superseded")
    n_new = 0
    cwd, tmp = os.getcwd(), base + "-tmp"
    try:
        redirect_temp(tmp)
        with open(os.devnull, "w", encoding="utf-8") as null, contextlib.redirect_stdout(null), \
                contextlib.redirect_stderr(null):
            info = import_code(cx, a.version_src)
            from generators.cells import PUBLIC_SEED
            from generators.scheduler import idle_priority

            idle_priority()
            for k in ks:
                if k in prev:
                    continue
                slot = cx.template_slot(tuple(cell.split("/")), k)
                task, att, redraws = cx.first_clean(slot, PUBLIC_SEED, "census")
                rec = dict(cell=cell, k=k, attempt=att, status="no clean draw", archetype=None, control=None,
                           drive=None)
                if task is not None:
                    p = cx.pairing_record(task, cell, k, att, redraws)
                    rec.update(status="ok", archetype=p["archetype"], control=p["control"], drive=p["drive"])
                    del task, p
                rec.update(version=info["commit"], n_redraws=len(redraws))
                _append(path, {key: rec[key] for key in PAIRING_KEYS})
                n_new += 1
    finally:
        os.chdir(cwd)
        with contextlib.suppress(OSError):
            os.rmdir(tmp)  # only if empty
    print(f"census_reported draw --pairing-only: {len(ks)} k; {len(prev)} already in the pairing file, {n_new} drawn "
          f"now", flush=True)
    return 0


# -------------------------------------------------------------------------------------------------------- main


def main(argv=None, _test=None):
    """``_test`` (tests only; not on the command line): dict(block=[lo, hi] inside 11000-11999, x_root=...,
    scope_root=...) in place of the E3 block and the sealed roots."""
    argv = sys.argv[1:] if argv is None else [str(x) for x in argv]
    settings(_test)  # a test switch outside its limits raises here, before anything else
    bad = hash_errors()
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
        cx = load_census_x()
    except HashMismatch as e:
        _err(f"hash mismatch: {e}")
        return EXIT_HASH
    st = ctx["st"]
    cx.DEV_BLOCK = tuple(st["block"])  # its k guard: the E3 block (every k already checked against its own list)
    cx.SCRATCH = st["x_root"] if a.cmd == "run" else st["scope_root"]  # its output root
    for name in ("out", "version_src", "klists", "subsample"):  # the working directory moves into the output
        if getattr(a, name) is not None:
            setattr(a, name, os.path.abspath(getattr(a, name)))
    try:
        if a.cmd == "run":
            return run_census(cx, a, ctx, argv)
        return draw_pairing_only(cx, a, ctx)
    except HashMismatch as e:  # import_version's check of the code root
        _err(f"identity mismatch: {e}")
        return EXIT_HASH
    except SystemExit as e:  # census_x's own guards and this file's resume guard: refusals, never an outcome
        if e.code in (0, None):
            return 0
        _err(f"refused: {e.code}")
        return EXIT_REFUSED


if __name__ == "__main__":
    sys.exit(main())
