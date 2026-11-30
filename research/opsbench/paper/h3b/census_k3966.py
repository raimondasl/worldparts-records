"""H3b amendment 4, item 3 (D43): census_x.py's ``check``, unedited, on the saved draw of k3966, after the results.

    PY=D:/worldparts-data/mutation/venv-branch/Scripts/python.exe
    cd <research main>/opsbench/paper/h3b; unset PYTHONPATH; export PYTHONDONTWRITEBYTECODE=1
    $PY -B -P census_k3966.py --out D:/worldparts-data/h3b-stage1/amendment-4/census-k03966

Modelled on the frozen research/e2_census.py, which accepts only k 4000-4999 (census_x.py only 11000-11999,
census_reported.py only 1000-2999). Every input is a constant. It draws nothing: it runs census_x's ``check`` on a copy
of the saved pickle, never ``run`` or ``first_clean``. No frozen file is edited.

The steps (amendment 4, item 3): 1, the opsbench worktree is at its commit and clean, and every frozen file has its
pin. 2, e2_census.py is loaded by path. 3, the k list, RK.check_k on block E4, the pickle's SHA-256, draw.json's
fields, and each r1 file against the labeller record's draw.bundle_sha256. 4, the pickle and r1 are copied to
<out>/draw/F3_G-ind/k3966/a000 and the copy rehashed. 5, exactly two names are set on the loaded census_x, DEV_BLOCK
and SCRATCH. 6, census_x's own ``check`` runs inside the export fence, with its console output in census_x-output.txt.
7, the export and the source pickle are rechecked. 8, the frozen xweights.indicators reads census.json; the result,
summary.X_inputs, summary.declared and summary.errors go to reading.json and on one printed line. 9, the end line
and one printed line.

Exit codes as e2_census.py: 0, census_x wrote census.json (whatever it found). 2, a refusal. 3, a hash or identity
mismatch. 1, a crash.

Output, in --out, a folder that must not exist: draw/F3_G-ind/k3966/a000/census.json, census_k3966.jsonl (start and
end lines, hashes only), census_x-output.txt, reading.json.

**Development switch** (item 12). Without ``--development`` the script takes only ``--out``, and that must be the
constant OUT. With it, ``--k`` and ``--draw`` come from the command line, k below 10000 is refused, the pins of the
frozen code are still checked, step 3's k list, draw.json fields and record are replaced by the draw's own SHA256SUMS,
and --out must lie under SELFTESTS.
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
import importlib.util  # noqa: E402
import json  # noqa: E402
import shutil  # noqa: E402
import subprocess  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__)).replace("\\", "/")
OB = "C:/Users/raimo/world-model/_work/opsbench-h3b"  # amendment 2, item 2
OB_COMMIT = "bd96ffa3c1cff1ff00f3c04ad89d1b5726400c8d"
E2_CENSUS = f"{OB}/research/e2_census.py"
XWEIGHTS = f"{HERE}/xweights.py"
XWEIGHTS_SHA256 = "560e94de0eab5b7c55b285db1aa2a431e69aa7197fb8c282d4e19e30245f8175"  # FREEZE-H3B.sha256 line 5
PINS = {
    f"{OB}/research/census_x.py": "94b5cfced224bbdef2d34b1b6cc1bc8d583b39893d899fef459f94ea6fe56035",
    f"{OB}/research/census_registry.json": "71449114dfd2e7f7f70f4d9142010f7533bfafc14d53ace70d58fcb96a13688b",
    E2_CENSUS: "ed00c8283c2416006b63bddb5a1d483ed09f220256dba9e7021e791b16376b75",
    f"{OB}/research/e2_reported.py": "47fce11451995ba424b6a677ab825debb77bbf4e6eb25be443221b188d82c8de",
    f"{OB}/research/reported_k.py": "5cce062b3368f482ee2078be82312054b744e054544bc2fb6d8b557526bd0ba2",
    XWEIGHTS: XWEIGHTS_SHA256,
    # xweights.py loads this file at its import, and refuses another: checked here so that it cannot stop step 8
    os.path.normpath(f"{HERE}/../h3a/klists.py").replace("\\", "/"):
        "7ca044a68494c11eb1ea990a75eac2900fccaf0cb723067e242d699198cdc7fc",
}

K = 3966
CELL = "F3/G-ind"
ATTEMPT = "a000"
TASK_PKL = "D:/worldparts-data/avmin/reported/e4-draws-s1/k03966/task.pkl"
TASK_SHA256 = "7a6cd407ff83fff5f8381ced98e564d5068ad38477b32500f1d7e96ad3e87246"
DRAW_JSON = "D:/worldparts-data/avmin/reported/e4-draws-s1/k03966/draw.json"
R1 = "D:/worldparts-data/avmin/reported/e4-avmin-s1/k03966/bundle/r1"
RECORD = "D:/worldparts-data/labeller/reported/e4-lab-s1/k03966/records.jsonl"
RECORD_ID = "6613304/reported/e4-draws-s1/k03966"
KLISTS = "D:/worldparts-data/h3b-stage1/klists/KLISTS-H3B.json"
KLISTS_SHA256 = "a19a8e57852f2f7695e444e8ab436393ea08841341bb15e42d72b6adbbbb4e6b"
OUT = "D:/worldparts-data/h3b-stage1/amendment-4/census-k03966"
SELFTESTS = "D:/worldparts-data/h3b-stage1/amendment-4-selftests"
EXPORT_COMMIT = "6613304b25cc7ddd1023aece932069157ad4f946"
EXPECT_DRAW = dict(block="E4", k=K, draw=5, position=24, type="DOL train, valve_flow", task_id="ops-f3-c3966",
                   task_sha256=TASK_SHA256, version=EXPORT_COMMIT,
                   scope_line=dict(schema="h3b-scope/1", block="E4", position=24, klist_sha256=KLISTS_SHA256, cell=CELL,
                                   k=K, attempt=0, status="ok", archetype="train", control="valve_flow", drive=[False],
                                   version=EXPORT_COMMIT, n_redraws=0, type="DOL train, valve_flow", eligible=True,
                                   why=""))
RECORD_NAME = "census_k3966.jsonl"
OUTPUT_NAME = "census_x-output.txt"
READING_NAME = "reading.json"
EXIT_HASH = 3

EC = E2R = RK = None  # research/e2_census.py and the two modules it loads, set in main once their pins hold


def _err(msg):
    print(msg, file=sys.stderr, flush=True)


def frozen_errors() -> list:
    """Step 1: the opsbench worktree is at its commit and clean, and every frozen file has its pin."""
    errs = []
    env = dict(os.environ, GIT_OPTIONAL_LOCKS="0")

    def git(*args):
        r = subprocess.run(["git", "-C", OB, *args], capture_output=True, text=True, timeout=120, env=env)
        return r.stdout if r.returncode == 0 else None

    try:
        head, status = git("rev-parse", "HEAD"), git("status", "--porcelain", "--untracked-files=all")
    except (OSError, subprocess.SubprocessError) as e:
        return [f"{OB}: git failed ({type(e).__name__})"]
    if head is None or head.strip() != OB_COMMIT:
        errs.append(f"{OB} is at {head and head.strip()}, not {OB_COMMIT}")
    if status is None or status.strip():
        errs.append(f"{OB} is not clean: {status!r}")
    for path, want in PINS.items():
        try:
            with open(path, "rb") as fh:
                got = hashlib.sha256(fh.read()).hexdigest()
        except OSError as e:
            got = f"unreadable ({type(e).__name__})"
        if got != want:
            errs.append(f"{path}: SHA-256 {got}, pinned {want}")
    return errs


def load_frozen():
    """Step 2: e2_census.py by path, and through it E2R and RK."""
    global EC, E2R, RK
    spec = importlib.util.spec_from_file_location("e2_census", E2_CENSUS)
    EC = importlib.util.module_from_spec(spec)
    sys.modules["e2_census"] = EC
    spec.loader.exec_module(EC)
    E2R, RK = EC.E2R, EC.RK


def parser():
    ap = argparse.ArgumentParser(prog="census_k3966.py", description=__doc__, allow_abbrev=False,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", required=True)
    ap.add_argument("--development", action="store_true", help="a development k and draw (amendment 4, item 12)")
    ap.add_argument("--k", default=None, help="only with --development")
    ap.add_argument("--draw", default=None, help="only with --development")
    return ap


def parse(argv):
    opts = [t for t in argv if t.startswith("--")]
    bad = sorted({t for t in opts if "=" in t} | {t for t in opts if opts.count(t) > 1})
    if bad:
        raise RK.Refused(f"options must be given once each and as separate tokens: {bad}")
    a = parser().parse_args(argv)
    given = [o for o in ("k", "draw") if getattr(a, o) is not None]
    if a.development and len(given) != 2:
        raise RK.Refused("--development takes --k and --draw")
    if not a.development and given:
        raise RK.Refused(f"without --development the script takes only --out (given: {given})")
    return a


def out_folder(a) -> str:
    out = os.path.abspath(a.out).replace("\\", "/").rstrip("/")
    if a.development:
        RK.check_under(out, SELFTESTS, links_below=SELFTESTS)
    elif RK.norm(out) != RK.norm(OUT):
        raise RK.Refused(f"--out must be {OUT}")
    if os.path.lexists(out):
        raise RK.Refused(f"--out {out} exists")
    return out


def tree_hashes(root) -> dict:
    """{path relative to root, with forward slashes: SHA-256} of every file under root."""
    out = {}
    for dp, dns, fns in os.walk(root):
        dns.sort()
        for fn in sorted(fns):
            p = os.path.join(dp, fn)
            out[os.path.relpath(p, root).replace(os.sep, "/")] = RK.sha256_file(p)
    return out


def real_inputs(st) -> dict:
    """Step 3 of a real run, everything but the r1 files: the k list, the k, the pickle, draw.json, the record."""
    kl = RK.load_klist(KLISTS, "E4", KLISTS_SHA256, st)
    RK.check_k(K, kl)
    got = RK.sha256_file(TASK_PKL)
    if got != TASK_SHA256:
        raise RK.HashMismatch(f"{TASK_PKL}: SHA-256 {got}, pinned {TASK_SHA256}")
    with open(DRAW_JSON, encoding="utf-8") as fh:
        d = json.load(fh)
    if d != EXPECT_DRAW:
        raise RK.HashMismatch(f"{DRAW_JSON}: its fields are not the expected ones: "
                              f"{sorted(x for x in EXPECT_DRAW if d.get(x) != EXPECT_DRAW[x])}")
    with open(RECORD, encoding="utf-8") as fh:
        recs = [json.loads(ln) for ln in fh if ln.strip()]
    if len(recs) != 1:
        raise RK.HashMismatch(f"{RECORD}: {len(recs)} records, not one")
    dr = recs[0]["draw"]
    if dr.get("id") != RECORD_ID or dr.get("task_sha256") != TASK_SHA256:
        raise RK.HashMismatch(f"{RECORD}: the record is of {dr.get('id')} ({dr.get('task_sha256')})")
    return dict(k=K, pk=TASK_PKL, r1=R1, want=dr["bundle_sha256"], task_sha256=TASK_SHA256,
                inputs=[TASK_PKL, DRAW_JSON, RECORD, KLISTS],
                klist=dict(path=kl["path"], sha256=kl["sha256"], block=kl["block"], n=kl["n"], digest=kl["digest"]))


def development_inputs(a) -> dict:
    """Step 3 of a development run: the draw folder's own SHA256SUMS replaces the k list, draw.json and the record."""
    k = RK.parse_k(a.k)
    if k < 10000:
        raise RK.Refused(f"--development: a development k (10000 or above), not {k}")
    p = os.path.abspath(a.draw).replace("\\", "/").rstrip("/")
    named = RK.ks_named_by_path(p)
    if not named or set(named) != {k}:
        raise RK.Refused(f"--draw {a.draw}: its path must name k {k} and no other (it names {named})")
    sums_path = os.path.join(p, "SHA256SUMS")
    if not os.path.isfile(sums_path):
        raise RK.Refused(f"--draw {a.draw}: no SHA256SUMS")
    with open(sums_path, encoding="ascii") as fh:
        sums = {rel: sha for sha, rel in (ln.split(None, 1) for ln in fh.read().splitlines() if ln.strip())}
    errs = RK.pinned_errors(p, {n: sums.get(n) for n in ("task.pkl", "draw.json")})
    if errs:
        raise RK.HashMismatch("; ".join(errs))
    return dict(k=k, pk=os.path.join(p, "task.pkl"), r1=os.path.join(p, "r1"), task_sha256=sums["task.pkl"],
                want={rel[3:]: sha for rel, sha in sums.items() if rel.startswith("r1/")},
                inputs=[os.path.join(p, "task.pkl"), os.path.join(p, "draw.json"), sums_path], klist=None)


def plan_of(a, st) -> dict:
    """Every refusal before anything is written."""
    out = out_folder(a)
    plan = development_inputs(a) if a.development else real_inputs(st)
    k, r1, want = plan["k"], plan["r1"], plan["want"]
    if not want:
        raise RK.HashMismatch(f"{r1}: no file hashes to compare it with")
    got = tree_hashes(r1)
    if got != want:
        raise RK.HashMismatch(f"{r1} differs from its recorded hashes: "
                              f"{sorted(x for x in set(got) | set(want) if got.get(x) != want.get(x))}")
    with open(os.path.join(r1, "task.json"), encoding="utf-8") as fh:
        tj = json.load(fh)
    if tj.get("task_id") != f"ops-f3-c{k:04d}" or tj.get("cell") != CELL:
        raise RK.HashMismatch(f"{r1}/task.json is of {tj.get('task_id')}, {tj.get('cell')}, not k {k}, {CELL}")
    copy = f"{out}/draw/F3_G-ind/k{k}/{ATTEMPT}"
    ex = st["export"]
    return dict(plan, out=out, copy=copy, export=ex, development=bool(a.development),
                census_argv=["check", "--version-src", ex["src"], "--draw", copy, "--cell", CELL, "--k", str(k),
                             "--checks", "all"])


def run(plan, argv) -> int:
    out, k, ex, copy = plan["out"], plan["k"], plan["export"], plan["copy"]
    pre = E2R.export_check(ex)
    errs = pre["errors"] or E2R.import_errors(ex["src"])
    if errs:
        _err("identity mismatch: " + "; ".join(errs))
        return RK.EXIT_HASH
    try:
        cx = EC.load_census_x()
    except RK.HashMismatch as e:
        _err(f"hash mismatch: {e}")
        return RK.EXIT_HASH
    os.makedirs(out)
    rr = RK.RunRecord(os.path.join(out, RECORD_NAME))
    rr.start(wrapper="census_k3966", argv=list(argv), development=plan["development"], k=k, out=out,
             klist=plan["klist"],
             draw=dict(source=RK.norm(plan["pk"]), r1=RK.norm(plan["r1"]), task_sha256=plan["task_sha256"],
                       r1_files=len(plan["want"]), copy=copy),
             export=dict(src=RK.norm(ex["src"]), commit=ex["commit"], tree=ex["tree"], blobs_checked=pre["n"]),
             imports={n: RK.norm(sys.modules[n].__file__) for n in E2R.CODE_PACKAGES},
             census_x=dict(module="census_x", file=RK.norm(cx.__file__), dev_block=[k, k], scratch=out,
                           argv=plan["census_argv"]),
             inputs=RK.inputs_sha256(plan["inputs"]), frozen_pins=PINS,
             script_sha256=RK.sha256_file(os.path.abspath(__file__)), git=RK.git_state(OB),
             research=RK.git_state(HERE, [os.path.basename(__file__)]))
    try:
        # step 4: the copy, rehashed
        os.makedirs(copy)
        shutil.copy2(plan["pk"], os.path.join(copy, "task.pkl"))
        shutil.copytree(plan["r1"], os.path.join(copy, "r1"))
        if RK.sha256_file(os.path.join(copy, "task.pkl")) != plan["task_sha256"] or \
                tree_hashes(os.path.join(copy, "r1")) != plan["want"]:
            rr.end(exit=RK.EXIT_HASH, outcome="the copy is not the draw hashed at the start")
            return RK.EXIT_HASH
        # step 5: exactly two names
        cx.DEV_BLOCK = (k, k)
        cx.SCRATCH = out
        # step 6: census_x's own check, inside the export fence
        code, outcome, hits = None, None, []
        try:
            with E2R.export_readonly(ex["src"]) as hits, E2R.temp_in(os.path.join(out, "tmp")), \
                    open(os.path.join(out, OUTPUT_NAME), "a", encoding="utf-8") as fh, \
                    contextlib.redirect_stdout(fh), contextlib.redirect_stderr(fh):
                rc = cx.main(plan["census_argv"])
            code, outcome = (RK.EXIT_OK, "census_x check finished") if rc in (0, None) else \
                (RK.EXIT_REFUSED, f"census_x returned {rc}")
        except E2R.ExportWrite as e:
            code, outcome = RK.EXIT_REFUSED, f"refused: {e}"
        except SystemExit as e:
            code, outcome = (RK.EXIT_OK, "census_x check finished") if e.code in (0, None) else \
                (RK.EXIT_REFUSED, f"refused by census_x's own guard: {e.code}")
        if code == RK.EXIT_OK and hits:
            code, outcome = RK.EXIT_REFUSED, "the export fence refused a write that was caught"
        cj = os.path.join(copy, "census.json")
        if code == RK.EXIT_OK and not os.path.isfile(cj):
            code, outcome = RK.EXIT_CRASH, "census_x finished without census.json"
        # step 7: the export and the source pickle, again
        post = E2R.export_check(ex)
        task_after = RK.sha256_file(plan["pk"]) if os.path.isfile(plan["pk"]) else None
        if code == RK.EXIT_OK and (post["errors"] or task_after != plan["task_sha256"]):
            code, outcome = RK.EXIT_HASH, "the export or the source pickle changed during the run (census.json stands)"
        # step 8: the frozen reading of census.json
        reading = None
        if code == RK.EXIT_OK:
            xw = RK.load_verified_module(XWEIGHTS, "xweights", XWEIGHTS_SHA256)
            with open(cj, encoding="utf-8") as fh:
                rec = json.load(fh)
            s = rec["summary"]
            result = dict(k=k, indicators=xw.indicators(rec), X_inputs=s["X_inputs"], declared=s["declared"],
                          errors=s["errors"])
            reading = os.path.join(out, READING_NAME)
            with open(reading, "w", encoding="utf-8", newline="\n") as fh:
                json.dump(result, fh, indent=1, sort_keys=True)
            print("census_k3966 reading: " + json.dumps(result, sort_keys=True, ensure_ascii=True), flush=True)
    except BaseException as e:
        rr.end(exit=RK.EXIT_CRASH, outcome=f"crash: {type(e).__name__}: {e}")
        raise
    # step 9
    rr.end(exit=code, outcome=outcome, export_writes=hits, export_unchanged=not post["errors"],
           export_errors=post["errors"], task_unchanged=task_after == plan["task_sha256"],
           census_json=dict(path=RK.norm(cj), sha256=RK.sha256_file(cj)) if os.path.isfile(cj) else None,
           reading_json=dict(path=RK.norm(reading), sha256=RK.sha256_file(reading)) if reading else None)
    print(f"census_k3966: k{k}, {out}: exit {code}", flush=True)
    return code


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else [str(x) for x in argv]
    errs = frozen_errors()
    if errs:
        _err("identity mismatch: " + "; ".join(errs))
        return EXIT_HASH
    load_frozen()
    try:
        a = parse(argv)
        plan = plan_of(a, EC.settings(None))
    except SystemExit as e:
        return RK.EXIT_REFUSED if e.code else 0
    except RK.Refused as e:
        _err(f"refused: {e}")
        return RK.EXIT_REFUSED
    except RK.HashMismatch as e:
        _err(f"hash mismatch: {e}")
        return RK.EXIT_HASH
    return run(plan, argv)


if __name__ == "__main__":
    sys.exit(main())
