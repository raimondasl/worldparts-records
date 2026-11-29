"""H3b E2 diff baseline (H3B-WORKPLAN E2e): census_x.py's ``check``, byte for byte, on E2's draws, from the HEAD export.

    PY=D:/worldparts-data/mutation/venv-branch/Scripts/python.exe
    PYTHONDONTWRITEBYTECODE=1 $PY -B -P <opsbench checkout>/research/e2_census.py \\
        --block E2-M1 --klists KLISTS-H3B.json --klists-sha256 <digest> --k <census k> \\
        --draw <an E2 job's draw/F3_G-ind/k<k>/a<attempt>/{clean,mut}> [--task-sha256 <digest>] --run <run> \\
        [--job <job>]

``--config CFG --config-sha256 <digest>`` may stand in for ``--klists-sha256`` (research/reported_k.py). The baseline
asks whether the census's documents-against-simulator checks (the registry of every simulator input against its
agent-visible source, plant.inp, the gold rules, d2, the leak check, the self-test) flag an E2 draw: the planted
defect of a mutated draw, and its clean twin as the control. One job is one draw folder that research/e2_reported.py
wrote; a run reads the draws of one E2 run (one operator and dose).

**What it replaces.** ``census_x.py`` refuses census k outside its development block (11000-11999), and the H3a-frozen
census wrapper (research/census_reported.py) opens only the E3 block 1000-2999 and draws its own tasks. This wrapper,
new and separate from both (neither is edited), checks the SHA-256 of ``census_x.py`` and ``census_registry.json``
against PREREG-H3A 5.2, executes exactly the bytes it hashed as the module ``census_x``, and replaces two names in it,
nothing else (``REPLACED``):
* ``DEV_BLOCK``, census_x's k guard (``check_ks``): exactly the run's k, ``(k, k)``, checked first against the verified
  E2-M1 list by reported_k (and so inside the E2 block 4000-4999);
* ``SCRATCH``, census_x's output root (``under_scratch``): the job folder,
  D:/worldparts-data/mutation/reported/<run>/<job>.
It copies the draw's task.pkl and r1/ into ``<job>/draw/F3_G-ind/k<k>/a<attempt>/<clean|mut>`` (census_x writes its
census.json into the draw folder it checks; E2's own draw folders are never written) and calls census_x's own
``check`` command on the copy: ``check --version-src <the HEAD export> --draw <copy> --cell F3/G-ind --k <k> --checks
all`` (every check, the F4 box on, as PREREG-H3A 5.3.1 has the reported procedure). Everything else is census_x's own:
the slot from the constant templates, the planted-defect record stripped from what the checks see
(``strip_record``), the leak check's seed (``check`` takes attempt 0 for it), census.json, idle priority.

**The HEAD export, read-only**, as research/e2_reported.py checks and fences it (the same functions): its
``.census-commit``, the commit's tree, every blob; generators, opsim and validation import from it; every write under
it in this process is refused during the call; the blob check runs again after it.

**Refusals (exit 2), before anything is loaded or written:** reported_k's k rule; a draw that is not an E2 draw folder
(``.../<job>/draw/F3_G-ind/k<k>/a<attempt>/<clean|mut>`` with task.pkl and r1/) whose path names this k and no other;
a draw whose E2 run (its ``e2_run.json``) is of another block, k list or export, or is missing; a run name that names
a census k; a job name that names another k; a run or job that is not one folder name, leaves its root or passes
through a link; a job of another E2 run than its run's ``e2_census_run.json``; a finished job (an ``end`` line with exit
0; an unfinished one is moved to ``<run>/superseded/``); the command line itself (every option once, as its own token).
During the call, exit 2 when the export fence refused a write or census_x's own guards refused (its SystemExit).

**Exit codes.** 0, census_x wrote census.json (whatever it found). 2, a refusal. 3, a hash or identity mismatch:
census_x.py or the registry, the export or its imports, ``--task-sha256``, the copy of the pickle, in a real run the
runner's own files not a commit; after the call, the export or the source pickle changed. 1, a crash.

**Output.** The job folder (job default ``k<k>.<clean|mut>``, so it names its census k) holds ``e2_census.jsonl`` (the
run record: provenance at ``start``; at ``end`` the outcome and census.json's SHA-256, never a finding),
``census_x-output.txt`` (census_x's console output, which prints its summary: it is not echoed) and ``draw/`` with the
copy and its census.json.

**Development switch (the real runs refuse it).** ``--development`` replaces ``--block`` and the k list: a dev-e2 k
(14000-14999), a draw of an E2 development run, written under D:/worldparts-data/mutation/dev-e2/<run>/<job>.

**Tests** (tests/test_e2_census.py) use ``main(argv, _test=...)``: fake k lists of dev-e2 k, a data root outside
D:/worldparts-data, the stand-in export of tests/test_e2_reported.py and a stub in place of census_x's ``main``.
"""

from __future__ import annotations

import os

for _v in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):  # before numpy is imported
    os.environ.setdefault(_v, "1")

import sys  # noqa: E402

sys.dont_write_bytecode = True  # no __pycache__ in the export this process imports

import argparse  # noqa: E402
import contextlib  # noqa: E402
import importlib.util  # noqa: E402
import json  # noqa: E402
import re  # noqa: E402
import shutil  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)


def _load_e2_reported():
    spec = importlib.util.spec_from_file_location("e2_reported", os.path.join(HERE, "e2_reported.py"))
    mod = importlib.util.module_from_spec(spec)
    sys.modules["e2_reported"] = mod
    spec.loader.exec_module(mod)
    return mod


E2R = _load_e2_reported()  # the export's check, imports and fence; the k lists and output root (reported_k)
RK = E2R.RK

CENSUS_X = os.path.join(HERE, "census_x.py")
REGISTRY = os.path.join(HERE, "census_registry.json")
# PREREG-H3A 5.2: the census code of record (opsbench PR #16, merge 6b0ec50), SHA-256 of `git show 6b0ec50:<path>`
CENSUS_X_SHA256 = "94b5cfced224bbdef2d34b1b6cc1bc8d583b39893d899fef459f94ea6fe56035"
REGISTRY_SHA256 = "71449114dfd2e7f7f70f4d9142010f7533bfafc14d53ace70d58fcb96a13688b"
OWN_FILES = ("research/e2_census.py", "research/e2_reported.py", "research/reported_k.py")
AREA = "mutation"
BLOCKS = E2R.BLOCKS
CELL = E2R.CELL
REPLACED = ("DEV_BLOCK", "SCRATCH")
RECORD_NAME = "e2_census.jsonl"
OUTPUT_NAME = "census_x-output.txt"
RUN_PIN = "e2_census_run.json"
DRAW_RE = re.compile(r"/draw/F3_G-ind/k(\d+)/a(\d{3})/(clean|mut)$")


def _err(msg):
    print(msg, file=sys.stderr, flush=True)


def settings(test=None) -> dict:
    """e2_reported's settings (the blocks, the data root, the development root, the export, the identity rule)."""
    return E2R.settings(test)


# ------------------------------------------------------------------------------------------- the command line


def parser():
    ap = argparse.ArgumentParser(prog="e2_census.py", description=__doc__, allow_abbrev=False,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--block", default=None, choices=BLOCKS)
    ap.add_argument("--klists", default=None)
    ap.add_argument("--klists-sha256", default=None)
    ap.add_argument("--config", default=None)
    ap.add_argument("--config-sha256", default=None)
    ap.add_argument("--development", action="store_true",
                    help="a dev-e2 k (14000-14999) of an E2 development run; never with --block or a k list")
    ap.add_argument("--k", required=True)
    ap.add_argument("--draw", required=True)
    ap.add_argument("--task-sha256", default=None)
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


def e2_draw(draw, k) -> dict:
    """An E2 draw folder (research/e2_reported.py's layout) of census k: its variant, attempt, task.pkl, r1/, and its
    E2 run's root and pin (e2_run.json)."""
    p = os.path.abspath(draw).replace("\\", "/").rstrip("/")
    m = DRAW_RE.search(p)
    if m is None:
        raise RK.Refused(f"--draw {draw}: not an E2 draw folder (<job>/draw/F3_G-ind/k<k>/a<attempt>/<clean|mut>)")
    named = RK.ks_named_by_path(p)
    if not named or set(named) != {k} or int(m.group(1)) != k:
        raise RK.Refused(f"--draw {draw}: its path must name census k {k} and no other (it names {named})")
    pk, r1 = os.path.join(p, "task.pkl"), os.path.join(p, "r1")
    if not os.path.isfile(pk) or not os.path.isdir(r1):
        raise RK.Refused(f"--draw {draw}: no task.pkl and r1/")
    job = p[:m.start()]
    e2_root = os.path.dirname(job)
    pin = os.path.join(e2_root, E2R.RUN_PIN)
    try:
        with open(pin, encoding="utf-8") as fh:
            e2_pin = json.load(fh)
    except (OSError, ValueError):
        raise RK.Refused(f"--draw {draw}: its E2 run {e2_root} has no readable {E2R.RUN_PIN}") from None
    return dict(draw=p, variant=m.group(3), attempt=int(m.group(2)), pk=pk, r1=r1, named=named, e2_job=job,
                e2_root=e2_root, e2_pin_path=pin, e2_pin=e2_pin)


def check(a, st) -> dict:
    """Every refusal before anything is written or loaded; returns the run's plan."""
    k = RK.parse_k(a.k)
    kl, expected_from = None, None
    if a.development:
        if not E2R.DEV_E2[0] <= k <= E2R.DEV_E2[1]:
            raise RK.Refused(f"--development: a dev-e2 k ({E2R.DEV_E2[0]}-{E2R.DEV_E2[1]}), not {k}")
        block = "development"
    else:
        block = a.block
        expected, expected_from = RK.expected_digest(block, a.klists_sha256, a.config, a.config_sha256)
        kl = RK.load_klist(a.klists, block, expected, st)
        RK.check_k(k, kl)
    d = e2_draw(a.draw, k)
    ex = st["export"]
    want = dict(block=block, klist_sha256=None if kl is None else kl["sha256"], export=RK.norm(ex["src"]),
                export_commit=ex["commit"], development=bool(a.development))
    diff = sorted(x for x in want if d["e2_pin"].get(x) != want[x])
    if diff:
        raise RK.Refused(f"--draw {a.draw}: its E2 run ({d['e2_pin_path']}) differs in {diff}")
    if RK.ks_named_by_path(a.run):
        raise RK.Refused(f"--run {a.run}: a run name names no census k")
    job = a.job if a.job is not None else f"k{k:05d}.{d['variant']}"
    if RK.ks_named_by_path(job) != [k]:
        raise RK.Refused(f"--job {job}: a job folder names its census k {k} (k<k>.<variant>)")
    if a.development:
        root = f"{st['dev_root']}/{RK.check_name(a.run, 'run')}"
        out = f"{root}/{RK.check_name(job, 'job')}"
        RK.check_under(out, root, depth=1, links_below=st["dev_root"])
    else:
        root, out = RK.job_dir(AREA, a.run, job, st)
    if RK.norm(d["e2_root"]) == RK.norm(root):
        raise RK.Refused(f"--run {a.run}: the census run is not the E2 run it reads")
    task_sha = RK.sha256_file(d["pk"])
    if a.task_sha256 is not None:
        if not RK.HEX64.fullmatch(a.task_sha256):
            raise RK.Refused("--task-sha256: 64 lowercase hex digits")
        if a.task_sha256 != task_sha:
            raise RK.HashMismatch(f"{d['pk']}: SHA-256 {task_sha}, not --task-sha256 {a.task_sha256}")
    rec = RK.RunRecord(os.path.join(out, RECORD_NAME))
    if any(x and x.get("event") == "end" and x.get("exit") == RK.EXIT_OK for x in rec.lines()):
        raise RK.Refused(f"{out} is a finished job (exit 0): it is never rerun into its own folder")
    pin = dict(want, e2_run=RK.norm(d["e2_root"]), e2_op=d["e2_pin"].get("op"), census_x_sha256=CENSUS_X_SHA256,
               registry_sha256=REGISTRY_SHA256)
    pin_path = os.path.join(root, RUN_PIN)
    if os.path.isfile(pin_path):
        E2R.pin_differs(pin_path, pin)
    copy = f"{out}/draw/F3_G-ind/k{k}/a{d['attempt']:03d}/{d['variant']}"
    inputs = [d["pk"], d["e2_pin_path"]] + ([a.klists] if a.klists else []) + ([a.config] if a.config else [])
    return dict(k=k, block=block, kl=kl, expected_from=expected_from, root=root, out=out, job=job, draw=d,
                task_sha256=task_sha, export=ex, pin=pin, pin_path=pin_path, copy=copy, inputs=inputs,
                development=bool(a.development),
                census_argv=["check", "--version-src", ex["src"], "--draw", copy, "--cell", CELL, "--k", str(k),
                             "--checks", "all"])


# ------------------------------------------------------------------------------------------------ census_x


def load_census_x(path=CENSUS_X, registry=REGISTRY):
    """census_x from the bytes whose SHA-256 is checked here, as module census_x; its registry must be the pinned
    one, read from beside it."""
    errs = RK.pinned_errors(os.path.dirname(registry), {os.path.basename(registry): REGISTRY_SHA256})
    if errs:
        raise RK.HashMismatch("; ".join(errs))
    cx = RK.load_verified_module(path, "census_x", CENSUS_X_SHA256)
    if RK.norm(cx.REGISTRY_PATH) != RK.norm(registry):
        raise RK.HashMismatch(f"census_x reads its registry from {cx.REGISTRY_PATH}, not {registry}")
    return cx


def prepare_census_x(k, job):
    cx = load_census_x()
    cx.DEV_BLOCK = (k, k)
    cx.SCRATCH = job
    return cx


def call_census_x(cx, argv):
    """census_x's own main on the argv the wrapper built (tests replace this one function)."""
    return cx.main(argv)


def copy_draw(d, dst) -> dict:
    """task.pkl and r1/ of the E2 draw into ``dst`` (a new folder); the copy's pickle hash."""
    os.makedirs(dst)
    shutil.copy2(d["pk"], os.path.join(dst, "task.pkl"))
    shutil.copytree(d["r1"], os.path.join(dst, "r1"))
    return dict(task_sha256=RK.sha256_file(os.path.join(dst, "task.pkl")))


# ---------------------------------------------------------------------------------------------------- the run


def run(plan, argv, st) -> int:
    root, out, k, ex, d = plan["root"], plan["out"], plan["k"], plan["export"], plan["draw"]
    errs = RK.wrapper_identity_errors(REPO, OWN_FILES) if st["identity"] else []
    pre = E2R.export_check(ex)
    errs += pre["errors"]
    if not errs:
        errs += E2R.import_errors(ex["src"])
    if errs:
        _err("identity mismatch: " + "; ".join(errs))
        return RK.EXIT_HASH
    try:
        cx = prepare_census_x(k, out)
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
    if os.path.lexists(out):
        moved = E2R.supersede(out, RK.check_under(f"{root}/superseded/{os.path.basename(out)}", root,
                                                  links_below=os.path.dirname(root)))
    os.makedirs(out)
    rr = RK.RunRecord(os.path.join(out, RECORD_NAME))
    kl = plan["kl"]
    rr.start(wrapper="e2_census", argv=list(argv), test=st["test"], development=plan["development"],
             block=plan["block"], k=k, run_root=root, job=plan["job"], out=out, superseded=moved,
             klist=None if kl is None else dict(path=kl["path"], sha256=kl["sha256"],
                                                expected_from=plan["expected_from"], layout=kl["layout"],
                                                cell=kl["cell"], census=kl["census"],
                                                census_range=list(kl["census_range"]), n=kl["n"], digest=kl["digest"]),
             draw=dict(path=RK.norm(d["draw"]), variant=d["variant"], attempt=d["attempt"], ks_named=d["named"],
                       task_sha256=plan["task_sha256"], e2_run=RK.norm(d["e2_root"]), e2_pin=d["e2_pin"],
                       copy=plan["copy"]),
             run_pin=dict(path=RK.norm(plan["pin_path"]), sha256=RK.sha256_file(plan["pin_path"])),
             export=dict(src=RK.norm(ex["src"]), commit=ex["commit"], tree=ex["tree"], blobs_checked=pre["n"]),
             imports={n: RK.norm(sys.modules[n].__file__) for n in E2R.CODE_PACKAGES},
             census_x=dict(module="census_x", file=RK.norm(cx.__file__), sha256=CENSUS_X_SHA256,
                           registry=RK.norm(cx.REGISTRY_PATH), registry_sha256=REGISTRY_SHA256,
                           replaced=list(REPLACED), dev_block=list(cx.DEV_BLOCK), scratch=cx.SCRATCH,
                           argv=plan["census_argv"]),
             inputs=RK.inputs_sha256(plan["inputs"]),
             wrapper_files={f: RK.sha256_file(os.path.join(REPO, f)) for f in OWN_FILES}, git=git)
    copied = copy_draw(d, plan["copy"])
    if copied["task_sha256"] != plan["task_sha256"]:
        rr.end(exit=RK.EXIT_HASH, outcome="the copy of the pickle is not the pickle hashed at the start", **copied)
        return RK.EXIT_HASH
    code, outcome, hits = None, None, []
    try:
        with E2R.export_readonly(ex["src"]) as hits, E2R.temp_in(os.path.join(out, "tmp")), \
                open(os.path.join(out, OUTPUT_NAME), "a", encoding="utf-8") as fh, \
                contextlib.redirect_stdout(fh), contextlib.redirect_stderr(fh):
            rc = call_census_x(cx, plan["census_argv"])
        code, outcome = (RK.EXIT_OK, "census_x check finished") if rc in (0, None) else \
            (RK.EXIT_REFUSED, f"census_x returned {rc}")
    except E2R.ExportWrite as e:
        code, outcome = RK.EXIT_REFUSED, f"refused: {e}"
    except SystemExit as e:
        code, outcome = (RK.EXIT_OK, "census_x check finished") if e.code in (0, None) else \
            (RK.EXIT_REFUSED, f"refused by census_x's own guard: {e.code}")
    except BaseException as e:
        rr.end(exit=RK.EXIT_CRASH, outcome=f"crash: {type(e).__name__}: {e}", export_writes=hits)
        raise
    if code == RK.EXIT_OK and hits:
        code, outcome = RK.EXIT_REFUSED, "the export fence refused a write that was caught"
    cj = os.path.join(plan["copy"], "census.json")
    if code == RK.EXIT_OK and not os.path.isfile(cj):
        code, outcome = RK.EXIT_CRASH, "census_x finished without census.json"
    post = E2R.export_check(ex)
    task_after = RK.sha256_file(d["pk"]) if os.path.isfile(d["pk"]) else None
    if code == RK.EXIT_OK and (post["errors"] or task_after != plan["task_sha256"]):
        code, outcome = RK.EXIT_HASH, "the export or the source pickle changed during the run (census.json stands)"
    rr.end(exit=code, outcome=outcome, export_writes=hits, export_unchanged=not post["errors"],
           export_errors=post["errors"], task_unchanged=task_after == plan["task_sha256"],
           census_json=dict(path=RK.norm(cj), sha256=RK.sha256_file(cj)) if os.path.isfile(cj) else None)
    print(f"e2_census: {plan['block']} k{k} {d['variant']}, job {out}: exit {code}", flush=True)
    return code


def ensure_pin(plan):
    try:
        with open(plan["pin_path"], "x", encoding="utf-8", newline="\n") as fh:
            json.dump(dict(plan["pin"], first_job=plan["job"], written=RK.utc()), fh, indent=1)
    except FileExistsError:
        E2R.pin_differs(plan["pin_path"], plan["pin"])


def main(argv=None, _test=None) -> int:
    """``_test`` (tests only; never on a command line): see e2_reported.settings."""
    argv = sys.argv[1:] if argv is None else [str(x) for x in argv]
    st = settings(_test)
    try:
        a = parse(argv)
    except SystemExit as e:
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
