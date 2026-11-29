"""H3b reported labeller runs (H3B-WORKPLAN L9): the frozen labeller package, unchanged, on reported k only.

    PY=D:/worldparts-data/mutation/venv-branch/Scripts/python.exe
    PYTHONPATH=<the --version-src root> $PY -B -P <opsbench checkout>/research/labeller_reported.py \\
        --block E4 --klists KLISTS-H3B.json --klists-sha256 <digest> --k <census k> \\
        --draw <draw folder or task.pkl> [--task-sha256 <digest>] --version-src <root> --run <run> [--job <job>] \\
        --avmin-decision <decision.json> \\
        -- --setting documented --sub-minimum on --doc-override dol_band=0.05 --doc-override slip=print --budget 15

``--config CFG --config-sha256 <digest>`` may stand in for ``--klists-sha256`` (research/reported_k.py). Blocks:
E3-sub (SUBSAMPLE-H3A.json), E4 and E2-M1 (KLISTS-H3B.json). ``--avmin-decision`` is E4's, and E4 requires it.
Everything after ``--`` goes to the labeller (the options it may take are listed below).

**What it replaces.** It checks the SHA-256 of every file of the frozen package (D:/worldparts-data/labeller/pkg/
d014493748e7; paper/h3b/LABELLER-H3B-FROZEN.md) and executes exactly the labeller.py bytes it hashed, as the
module ``labeller`` with its own path (so the labeller reads its four rule files from the package). In that module it
replaces three names and nothing else (``REPLACED``):
* ``check_existing_census_k``, the guard that every census k of a pickle passes. That is the k its path names, before
  it is unpickled (``precheck_pickle``), and the pickle's own id after it (``slot_for``, ``load_draw``, and
  ``_verify_inputs`` when the run verifies its certificates). The replacement accepts exactly the run's k, which the
  wrapper has checked against the verified k list of the named block. Where the labeller passes a pickle's SHA-256,
  it accepts only the pickle hashed at the start. It refuses everything else (SystemExit, the labeller's own refusal
  path). Its return value, which the labeller records as ``locator.census_block``, names the block and the k list's
  digest.
* ``check_new_census_k``, the guard of ``--census``: it refuses every k. A reported run draws nothing; it reads a
  pickle.
* ``SCRATCH``, the labeller's output root (``check_out_dir`` and the bundles it renders):
  D:/worldparts-data/labeller/reported/<run>. ``--out`` is set to one job folder under it.

**What it leaves alone.** Everything else is the labeller's own: its argument parsing and checks, the source root and
its pins, the RAM guard, idle priority, every setting, search, class, certificate, verification and record, and how
it decides. The wrapper adds four things around the call, none of which the labeller reads:
* the refusals below;
* a run record, ``labeller_reported.jsonl``;
* the labeller's console output, in ``labeller-output.txt`` (its log.txt has the same lines);
* the process's temporary folder, moved into ``<job>/tmp`` and removed when empty.
For E4 it also passes AV-min's hypothesis as ``--stage1-also``, taken through the hashed extractor
research/avmin_hypothesis.py (work plan E4b; the extractor's SHA-256 is pinned here and recorded).

**Refusals (exit 2), before the labeller is loaded or the job folder is written:**
* the k rule (reported_k): a k-list digest that is not the file's (or a config whose own digest is not given); a
  file without its block's layout or internal digest; a k outside its census block or not in the verified list;
* the draw: no task.pkl; a path that names no census k, or a k other than ``--k`` (the labeller's own id check
  follows after unpickling, through the replaced guard);
* the output: a run or job name that is not one folder name; a job folder that leaves the run root or passes through
  a link; a job that already holds records.jsonl (a finished job is never rerun into its own folder; an unfinished
  one is moved to ``<run>/superseded/`` and nothing is deleted);
* the labeller's options, exact names only, each once (``--doc-override`` repeatable), each followed by its value:
  ``LABELLER_PASSED``. ``LABELLER_REFUSED`` lists each other option with its reason. Among them: ``--census``,
  ``--dev`` and ``--slot``; ``--import-certs`` (an H3b rule, OD3 (B)); ``--doc-override open_rows=...`` (A(a) only);
  ``--stage1-also``, which only the extractor gives; ``--out``, ``--draw`` and ``--version-src``, which the wrapper
  sets;
* E4: no ``--avmin-decision``; a decision.json whose path or bundle names another k; one the extractor cannot read;
  labels without ``--sub-minimum on``. Outside E4: any ``--avmin-decision``;
* the command line itself: every wrapper option once, as its own token. argparse's own refusals also exit 2.

**Exit codes.** 0, the labeller finished. 2, a refusal, or a call the replaced guard refused during the run. 3, a
hash or identity mismatch: a package file or the extractor differs from its pin; ``--task-sha256`` is not the
pickle's; the draw folder's r1/ is not the bundle AV-min read; in a real run, the wrapper's own three files are not
a commit of the opsbench checkout (changed or untracked). After a run, 3 also when the package or the pickle changed
during it, or (E4) when the bundle the labeller rendered differs from the one AV-min read: the labeller's record
stands, and the run record says so. 4, the labeller declined by its own check: the RAM guard, the source root, its
pins, or its argument parser. 1, a crash (a traceback on stderr; the run record has an ``end`` line).

**Output.** The job folder ``D:/worldparts-data/labeller/reported/<run>/<job>`` (job default ``k<k>``, five digits)
holds what the labeller writes there (run.json, log.txt, certs/, records.jsonl), plus ``labeller_reported.jsonl``
and ``labeller-output.txt``. Bundles the labeller renders go under ``<run>/bundles/``. The run record's ``start``
line holds the provenance: the opsbench checkout's commit and dirty state; the package's pinned hashes, checked; the
k list's path, digest and where the expected digest came from; each input file's SHA-256 (task.pkl, the k list, the
config, decision.json); the wrapper's three files' hashes; the extractor's hash, AV-min's worlds and the labels; the
labeller's argv; Python. The ``end`` line holds the exit code, the outcome, every call of the replaced guard, and
whether the package and the pickle are unchanged. The wrapper prints and records no labeller finding (for E4 its
record holds the inputs it passed: AV-min's reason rules, worlds and labels).

**Tests** (tests/test_labeller_reported.py) use the test switch ``main(argv, _test=...)``, a function argument that
is never on a command line. It opens k in dev-e2 (14000-14999) only, from fake k lists written to a temporary
folder, and writes outside D:/worldparts-data. The labeller is replaced by a stub; no draw is opened.
"""

from __future__ import annotations

import os

for _v in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):  # before numpy is imported
    os.environ.setdefault(_v, "1")

import sys  # noqa: E402

sys.dont_write_bytecode = True  # no __pycache__ beside the package or the code root this process imports

import argparse  # noqa: E402
import contextlib  # noqa: E402
import importlib.util  # noqa: E402
import json  # noqa: E402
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

# the frozen package (paper/h3b/LABELLER-H3B-FROZEN.md, pushed 2026-10-17 before any calibration output existed)
PKG_DIR = "D:/worldparts-data/labeller/pkg/d014493748e7"
PKG_SHA256 = {
    "labeller.py": "d014493748e7419e8d9d841882897dfac945d182b3b981545a4ee9a1d4db7d98",
    "labeller_families.json": "5c0666fce37fc3319cf0cdc89812047fed94f8c5f4c087fb85b0238202ee0839",
    "labeller_submin.json": "1337f3465a80bce42a755108fefa6beae26ca89c45b391769dfd3efa9f7aa1f3",
    "labeller_documented.json": "16c2f49f6ec0419ac41737c9fa1f7c773469f5016f937db8c111db5aa0896bab",
    "labeller_allowlist.json": "8b000e4881318b82587d7a4a702e2a3d24d45999d7812c519d73ddf0b08663e6",
    "COMMIT": "3ebda5ef710cb9db7b0d7b2428a4245f7acc881b778c1c447de25a55cf1ca8d9",
}
# E4b's extractor: AV-min's competing worlds as --stage1-also labels (research/avmin_hypothesis.py)
EXTRACTOR = os.path.join(HERE, "avmin_hypothesis.py")
EXTRACTOR_SHA256 = "5ed88390053cad3bbb2c0f69481fc6b839ba84dab0f24bd7534ad9d9527dc513"
OWN_FILES = ("research/labeller_reported.py", "research/reported_k.py", "research/avmin_hypothesis.py")
AREA = "labeller"
BLOCKS = ("E3-sub", "E4", "E2-M1")  # E2-M8 needs its own labeller package (M8 anchoring; LABELLER-H3B-FROZEN)
REPLACED = ("SCRATCH", "check_new_census_k", "check_existing_census_k")
RECORD_NAME = "labeller_reported.jsonl"
OUTPUT_NAME = "labeller-output.txt"
EXIT_DECLINED = 4
# the labeller options a reported run passes on: name -> allowed values (a tuple), a type, or None (any text)
LABELLER_PASSED = {"--setting": ("narrow", "wide", "documented", "both", "all"), "--sub-minimum": ("off", "on"),
                   "--doc-override": None, "--budget": float, "--label": None, "--min-ram-gb": float,
                   "--generator-policy-refits": int}
REPEATABLE = ("--doc-override",)
LABELLER_REFUSED = {
    "--draw": "the wrapper sets it, from its own --draw",
    "--version-src": "the wrapper sets it, from its own --version-src",
    "--out": "the wrapper sets it: one job folder under the run root",
    "--census": "a reported run reads its pickle; it draws nothing",
    "--dev": "a reported run reads its pickle; it draws nothing",
    "--slot": "a census pickle is read as itself",
    "--bundle": "the bundle is the draw folder's r1/ or rendered by the version's own writer under the run root",
    "--draw-id": "the draw's id comes from its path, as the labeller derives it",
    "--verify": "not a run (certificates are verified inside the run)",
    "--verify-root": "not a run",
    "--print-pins": "not a run",
    "--recheck": "the documented setting's tools are not reported runs",
    "--recheck-bands": "the documented setting's tools are not reported runs",
    "--trade-to": "the documented setting's tools are not reported runs",
    "--band-refit": "the documented setting's tools are not reported runs",
    "--beta-refit": "the documented setting's tools are not reported runs",
    "--beta-setting": "the documented setting's tools are not reported runs",
    "--import-certs": "H3b rule (OD3 (B)): no --import-certs",
    "--stage1-also": "only through the hashed extractor (--avmin-decision, E4)",
    "--stage1-also-source": "only through the hashed extractor (--avmin-decision, E4)",
    "--band": "controls only",
}


def _err(msg):
    print(msg, file=sys.stderr, flush=True)


def settings(test=None) -> dict:
    """reported_k's settings plus the package folder and whether the checkout's identity is enforced. ``test``
    (tests only): dict(block=[lo, hi] inside 14000-14999, data_root=<outside D:/worldparts-data>, pkg=<a folder
    whose files must still have the pinned hashes; default the frozen package>)."""
    st = RK.settings(None if test is None else dict(block=test["block"], data_root=test["data_root"]))
    st["pkg"] = PKG_DIR if test is None or not test.get("pkg") else str(test["pkg"])
    st["identity"] = test is None
    return st


# ------------------------------------------------------------------------------------------- the command line


def parser():
    ap = argparse.ArgumentParser(prog="labeller_reported.py", description=__doc__, allow_abbrev=False,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--block", required=True, choices=BLOCKS)
    ap.add_argument("--klists", required=True)
    ap.add_argument("--klists-sha256", default=None)
    ap.add_argument("--config", default=None)
    ap.add_argument("--config-sha256", default=None)
    ap.add_argument("--k", required=True)
    ap.add_argument("--draw", required=True)
    ap.add_argument("--task-sha256", default=None)
    ap.add_argument("--version-src", required=True)
    ap.add_argument("--run", required=True)
    ap.add_argument("--job", default=None)
    ap.add_argument("--avmin-decision", default=None)
    return ap


def split_argv(argv) -> tuple:
    """(the wrapper's tokens, the labeller's tokens): split at the first ``--``."""
    if "--" in argv:
        i = argv.index("--")
        return argv[:i], argv[i + 1:]
    return argv, []


def parse(own):
    """argparse, after refusing an option given twice or as ``--opt=value`` (argparse would take the last)."""
    opts = [t for t in own if t.startswith("--")]
    bad = sorted({t for t in opts if "=" in t} | {t for t in opts if opts.count(t) > 1})
    if bad:
        raise RK.Refused(f"options must be given once each and as separate tokens: {bad}")
    return parser().parse_args(own)


def labeller_options(tokens) -> list:
    """The labeller's tokens, checked: exact names of LABELLER_PASSED, each once (--doc-override repeatable), each
    followed by its value; no open_rows override (A(a) only)."""
    out, seen, i = [], set(), 0
    while i < len(tokens):
        t = tokens[i]
        if t in LABELLER_REFUSED:
            raise RK.Refused(f"labeller option {t}: {LABELLER_REFUSED[t]}")
        if t not in LABELLER_PASSED:
            raise RK.Refused(f"labeller option {t!r}: not one a reported run passes (exact names, each followed by "
                             f"its value: {sorted(LABELLER_PASSED)})")
        if t in seen and t not in REPEATABLE:
            raise RK.Refused(f"labeller option {t} given twice")
        if i + 1 >= len(tokens) or tokens[i + 1].startswith("--"):
            raise RK.Refused(f"labeller option {t} needs a value")
        v, kind = tokens[i + 1], LABELLER_PASSED[t]
        if isinstance(kind, tuple) and v not in kind:
            raise RK.Refused(f"labeller option {t} {v!r}: one of {kind}")
        if kind in (float, int):
            try:
                kind(v)
            except ValueError:
                raise RK.Refused(f"labeller option {t} {v!r}: not a number") from None
        if t == "--doc-override" and v.partition("=")[0].strip() == "open_rows":
            raise RK.Refused("--doc-override open_rows: H3b runs the documented setting's A(a) only (OD3 (B))")
        seen.add(t)
        out += [t, v]
        i += 2
    return out


def draw_paths(draw) -> tuple:
    """(the draw as given, made absolute; its task.pkl; its r1/ folder or None)."""
    p = os.path.abspath(draw)
    if os.path.isdir(p):
        pk = os.path.join(p, "task.pkl")
        r1 = os.path.join(p, "r1") if os.path.isdir(os.path.join(p, "r1")) else None
    else:
        pk, r1 = p, None
    if not os.path.isfile(pk):
        raise RK.Refused(f"--draw {draw}: no task.pkl")
    return p, pk, r1


def bundle_check(avmin_sha, files_sha) -> dict:
    """AV-min's per-file SHA-256 against a bundle's ({rel: sha256} each): the files AV-min read that the bundle
    lacks or holds with other bytes."""
    absent = sorted(r for r in avmin_sha if r not in files_sha)
    differ = sorted(r for r in avmin_sha if r in files_sha and files_sha[r] != avmin_sha[r])
    return dict(compared=len(avmin_sha), absent=absent, differ=differ, match=not (absent or differ))


def folder_sha(folder) -> dict:
    out = {}
    for root, _, names in os.walk(folder):
        for n in names:
            p = os.path.join(root, n)
            out[os.path.relpath(p, folder).replace(os.sep, "/")] = RK.sha256_file(p)
    return out


def load_extractor():
    return RK.load_verified_module(EXTRACTOR, "avmin_hypothesis", EXTRACTOR_SHA256)


def avmin_input(path, k, r1) -> dict:
    """E4: AV-min's decision.json for this draw, through the hashed extractor; the labels and the source text the
    labeller gets via --stage1-also."""
    try:
        raw = RK.read_bytes(path)
        rec = json.loads(raw)
    except (OSError, ValueError) as e:
        raise RK.Refused(f"--avmin-decision {path} unreadable ({e.__class__.__name__})") from None
    if not isinstance(rec, dict):
        raise RK.Refused(f"--avmin-decision {path}: not a JSON object")
    named = RK.ks_named_by_path(path) + RK.ks_named_by_path(rec.get("bundle") or "")
    if any(x != k for x in named):
        raise RK.Refused(f"--avmin-decision {path}: its path or bundle names census k {sorted(set(named))}, not {k}")
    ex = load_extractor()
    try:
        res = ex.extract(rec)
    except ValueError as e:
        raise RK.Refused(f"--avmin-decision {path}: {e}") from None
    sha = RK.sha_bytes(raw)
    avmin_files = rec.get("bundle_sha256") if isinstance(rec.get("bundle_sha256"), dict) else {}
    pre = bundle_check(avmin_files, folder_sha(r1)) if r1 is not None and avmin_files else None
    if pre is not None and not pre["match"]:
        raise RK.HashMismatch(f"the draw's r1/ is not the bundle AV-min read: absent {pre['absent']}, differ "
                              f"{pre['differ']}")
    source = (f"AV-min decision.json sha256 {sha} via research/avmin_hypothesis.py sha256 {EXTRACTOR_SHA256}: "
              + ("; ".join(f"{w['role']} {w['id']}" for w in res["worlds"]) or "no world to force"))
    return dict(path=RK.norm(path), sha256=sha, extractor=RK.norm(EXTRACTOR), extractor_sha256=EXTRACTOR_SHA256,
                k_named=named, worlds=res["worlds"], skipped=res["skipped"], rules=res["rules"],
                reading=res["reading"], labels=res["labels"], source=source, bundle_sha256=avmin_files,
                bundle_check_r1=pre)


def check(a, lab_tokens, st) -> dict:
    """Every refusal before anything is written or loaded; returns the run's plan."""
    k = RK.parse_k(a.k)
    expected, expected_from = RK.expected_digest(a.block, a.klists_sha256, a.config, a.config_sha256)
    kl = RK.load_klist(a.klists, a.block, expected, st)
    RK.check_k(k, kl)
    root, out = RK.job_dir(AREA, a.run, a.job if a.job is not None else f"k{k:05d}", st)
    draw, pk, r1 = draw_paths(a.draw)
    named = RK.ks_named_by_path(draw)
    if not named or set(named) != {k}:
        raise RK.Refused(f"--draw {a.draw}: its path must name census k {k} and no other (it names {named})")
    task_sha = RK.sha256_file(pk)
    if a.task_sha256 is not None:
        if not RK.HEX64.fullmatch(a.task_sha256):
            raise RK.Refused("--task-sha256: 64 lowercase hex digits")
        if a.task_sha256 != task_sha:
            raise RK.HashMismatch(f"{pk}: SHA-256 {task_sha}, not --task-sha256 {a.task_sha256}")
    vsrc = os.path.abspath(a.version_src)
    if not os.path.isdir(vsrc):
        raise RK.Refused(f"--version-src {a.version_src}: no such folder")
    lab = labeller_options(lab_tokens)
    if a.block == "E4" and a.avmin_decision is None:
        raise RK.Refused("block E4: --avmin-decision is required (work plan E4b)")
    if a.block != "E4" and a.avmin_decision is not None:
        raise RK.Refused(f"--avmin-decision is E4's only, not {a.block}'s")
    avmin = None if a.avmin_decision is None else avmin_input(a.avmin_decision, k, r1)
    stage1 = []
    if avmin is not None and avmin["labels"]:
        if ["--sub-minimum", "on"] not in [lab[i:i + 2] for i in range(0, len(lab), 2)]:
            raise RK.Refused("E4: AV-min's labels go in as --stage1-also, which needs --sub-minimum on")
        stage1 = ["--stage1-also", avmin["labels"], "--stage1-also-source", avmin["source"]]
    if os.path.isfile(os.path.join(out, "records.jsonl")):
        raise RK.Refused(f"{out} holds records.jsonl: a finished job is never rerun into its own folder")
    inputs = [pk, a.klists] + ([a.config] if a.config else []) + ([a.avmin_decision] if a.avmin_decision else [])
    return dict(k=k, kl=kl, expected_from=expected_from, root=root, out=out, draw=draw, pk=pk, r1=r1, named=named,
                task_sha256=task_sha, vsrc=vsrc, avmin=avmin, inputs=inputs,
                labeller_argv=["--draw", draw, "--version-src", vsrc, "--out", out] + lab + stage1)


# ------------------------------------------------------------------------------------------------- the run


def supersede(src, dst) -> str:
    """Move ``src`` to ``dst`` (or ``dst-1``, ``dst-2``, ... if taken); nothing is deleted."""
    cand, i = dst, 0
    while os.path.lexists(cand):
        i += 1
        cand = f"{dst}-{i}"
    os.makedirs(os.path.dirname(cand), exist_ok=True)
    os.rename(src, cand)
    return RK.norm(cand)


@contextlib.contextmanager
def temp_in(tmp):
    """The process's temporary folder inside the job folder for the call; restored after, and removed when empty."""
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
            os.rmdir(tmp)  # only if empty


def make_guards(kl, k, task_sha256):
    """(the replacement of check_existing_census_k, of check_new_census_k, the list of their calls)."""
    calls = []
    existing = RK.k_guard(kl, [k], task_sha256=task_sha256, calls=calls)

    def check_new_census_k(k_new):
        calls.append(dict(k=k_new, new=True, ok=False))
        raise SystemExit(f"reported run: no new census draw (census k {k_new}); a reported run reads its pickle")

    return existing, check_new_census_k, calls


def prepare_labeller(pkg, existing, new, root):
    """The frozen labeller.py, executed from the bytes whose SHA-256 is pinned, with the three REPLACED names set."""
    mod = RK.load_verified_module(os.path.join(pkg, "labeller.py"), "labeller", PKG_SHA256["labeller.py"])
    mod.SCRATCH = root
    mod.check_new_census_k = new
    mod.check_existing_census_k = existing
    return mod


def call_labeller(mod, argv):
    """The labeller's own main on the argv the wrapper built (tests replace this one function by a stub)."""
    return mod.main(argv)


def labeller_record(out):
    """The last record of the job's records.jsonl (None when there is none)."""
    p = os.path.join(out, "records.jsonl")
    if not os.path.isfile(p):
        return None
    with open(p, encoding="utf-8") as fh:
        lines = [ln for ln in fh.read().splitlines() if ln.strip()]
    try:
        return json.loads(lines[-1]) if lines else None
    except ValueError:
        return None


def run(plan, argv, st, a) -> int:
    root, out = plan["root"], plan["out"]
    if st["identity"]:
        bad = RK.wrapper_identity_errors(REPO, OWN_FILES)
        if bad:
            _err("identity mismatch: " + "; ".join(bad))
            return RK.EXIT_HASH
    git = RK.git_state(REPO)
    moved = None
    if os.path.lexists(out):  # an unfinished start (no records.jsonl): kept aside, the job starts afresh
        moved = supersede(out, RK.check_under(f"{root}/superseded/{os.path.basename(out)}", root,
                                              links_below=RK.area_root(AREA, st)))
    os.makedirs(out)
    rr = RK.RunRecord(os.path.join(out, RECORD_NAME))
    existing, new, calls = make_guards(plan["kl"], plan["k"], plan["task_sha256"])
    kl = plan["kl"]
    rr.start(wrapper="labeller_reported", argv=list(argv), test=st["test"], block=kl["block"], k=plan["k"],
             klist=dict(path=kl["path"], sha256=kl["sha256"], expected_from=plan["expected_from"], layout=kl["layout"],
                        cell=kl["cell"], census=kl["census"], census_range=list(kl["census_range"]), n=kl["n"],
                        digest=kl["digest"]),
             run=a.run, run_root=root, out=out, superseded=moved,
             draw=dict(path=RK.norm(plan["draw"]), task_pkl=RK.norm(plan["pk"]), task_sha256=plan["task_sha256"],
                       task_sha256_given=a.task_sha256, r1=plan["r1"] is not None, ks_named=plan["named"]),
             version_src=RK.norm(plan["vsrc"]),
             package=dict(dir=RK.norm(st["pkg"]), sha256_checked=dict(PKG_SHA256)),
             labeller=dict(module="labeller", file=RK.norm(os.path.join(st["pkg"], "labeller.py")),
                           replaced=list(REPLACED), scratch=root, argv=plan["labeller_argv"]),
             avmin=plan["avmin"], inputs=RK.inputs_sha256(plan["inputs"]),
             wrapper_files={f: RK.sha256_file(os.path.join(REPO, f)) for f in OWN_FILES}, git=git)
    code, outcome = None, None
    try:
        mod = prepare_labeller(st["pkg"], existing, new, root)
        with open(os.path.join(out, OUTPUT_NAME), "a", encoding="utf-8") as fh, contextlib.redirect_stdout(fh), \
                contextlib.redirect_stderr(fh), temp_in(os.path.join(out, "tmp")):
            rc = call_labeller(mod, plan["labeller_argv"])
        code, outcome = (RK.EXIT_OK, "the labeller finished") if rc in (0, None) else \
            (EXIT_DECLINED, f"the labeller returned {rc}")
    except RK.HashMismatch as e:
        code, outcome = RK.EXIT_HASH, f"hash mismatch: {e}"
    except SystemExit as e:
        if any(not c["ok"] for c in calls):
            code, outcome = RK.EXIT_REFUSED, f"refused by the replaced k guard: {e.code}"
        elif e.code in (0, None):
            code, outcome = RK.EXIT_OK, "the labeller finished"
        else:
            code, outcome = EXIT_DECLINED, f"the labeller declined: {e.code}"
    except BaseException as e:
        rr.end(exit=RK.EXIT_CRASH, outcome=f"crash: {type(e).__name__}: {e}", guard_calls=calls,
               records_written=os.path.isfile(os.path.join(out, "records.jsonl")))
        raise
    if code == RK.EXIT_OK and any(not c["ok"] for c in calls):
        code, outcome = RK.EXIT_REFUSED, "the replaced k guard refused a call that the labeller caught"
    rec = labeller_record(out)
    post = None
    if plan["avmin"] is not None and rec is not None:
        post = bundle_check(plan["avmin"]["bundle_sha256"], ((rec.get("draw") or {}).get("bundle_sha256") or {}))
        if not post["match"] and code == RK.EXIT_OK:
            code, outcome = RK.EXIT_HASH, "the labeller's bundle is not the one AV-min read (its record stands)"
    pkg_after = RK.pinned_errors(st["pkg"], PKG_SHA256)
    task_after = RK.sha256_file(plan["pk"]) if os.path.isfile(plan["pk"]) else None
    if code == RK.EXIT_OK and (pkg_after or task_after != plan["task_sha256"]):
        code, outcome = RK.EXIT_HASH, "the package or the pickle changed during the run (the labeller's record stands)"
    rr.end(exit=code, outcome=outcome, records_written=rec is not None, guard_calls=calls,
           package_unchanged=not pkg_after, package_errors=pkg_after,
           task_unchanged=task_after == plan["task_sha256"], avmin_bundle_check=post)
    print(f"labeller_reported: block {kl['block']}, job {out}: exit {code} ({outcome})", flush=True)
    return code


def main(argv=None, _test=None) -> int:
    """``_test`` (tests only; never on a command line): see ``settings``."""
    argv = sys.argv[1:] if argv is None else [str(x) for x in argv]
    st = settings(_test)  # a test switch outside its limits raises here, before anything else
    own, lab_tokens = split_argv(argv)
    try:
        a = parse(own)
    except SystemExit as e:  # argparse: a refusal (2), or --help (0)
        return RK.EXIT_REFUSED if e.code else 0
    except RK.Refused as e:
        _err(f"refused: {e}")
        return RK.EXIT_REFUSED
    bad = RK.pinned_errors(st["pkg"], PKG_SHA256) + RK.pinned_errors(HERE, {"avmin_hypothesis.py": EXTRACTOR_SHA256})
    if bad:
        _err("hash mismatch: " + "; ".join(bad))
        return RK.EXIT_HASH
    try:
        plan = check(a, lab_tokens, st)
    except RK.Refused as e:
        _err(f"refused: {e}")
        return RK.EXIT_REFUSED
    except RK.HashMismatch as e:
        _err(f"hash mismatch: {e}")
        return RK.EXIT_HASH
    return run(plan, argv, st, a)


if __name__ == "__main__":
    sys.exit(main())
