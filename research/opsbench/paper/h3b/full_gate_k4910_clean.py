"""H3b amendment 5: the full original check on the clean twin of k4910's M1 2 Hz draw, added after the results.

e3_gate_run.py's main refuses k outside 1000-2999, draws its own task and writes only under H3a's roots, so this
wrapper runs the same gate functions on the saved draw. It edits no frozen file, replaces no name in one, and never
calls ``main``, ``check``, ``k_rule``, ``in_scope_slot`` or ``draw``. It is modelled on research/e2_screen.py.

    D:/worldparts-data/mutation/venv-branch/Scripts/python.exe -B -P full_gate_k4910_clean.py \\
        --out D:/worldparts-data/h3b-stage1/amendment-5/full-gate-k04910-clean

The owner starts it in a PowerShell window of his own. Without --development it takes only that --out. The same line
resumes after a restart. One process, BLAS on one thread, idle priority. Nothing printed names a verdict.

**Steps.**
1. The frozen opsbench worktree is at its commit and clean, and the pinned files have their SHA-256.
2. research/e2_screen.py is loaded by path from the bytes hashed, then its ``load_screen_code`` and ``import_code``.
3. The draw has its SHA-256, the screen job's two copies of it too, and the screen's line says accepted.
4. The screen's ``draw/`` and ``checkpoint/`` are copied into ``--out``, and ``seed.json`` is written in
   ``prepare_checkpoint``'s form. ``prepare_checkpoint``'s own seeding waits for a DONE.json e2_screen never writes.
5. Inside the export fence and ``g.quiet``, in the order of e3_gate_run's ``work``: ``Log``, ``redirect_writes``,
   ``idle_priority``, ``Account`` (from status.json if present, so the cap counts every start),
   ``prepare_checkpoint`` (no seed), then ``g.stage_full`` with a cap of 16 CPU-hours (FULL_CAP_H) and
   ra_corrected "continue".
6. summary.json in e3_gate_run's form (no k-list fields, because this job has no k list), then DONE.json.

**Resume.** A job with DONE.json does nothing. Otherwise every check runs again, nothing already copied is copied
again, seqval resumes from its checkpoint, a finished as_built.json or regrade.json is not redone, and the cap counts
the CPU of every earlier start. An earlier FAILED.json is moved to ``superseded/``. Nothing is deleted.

**Output** (``--out``): ``draw/`` (``k4910.pkl``, ``draw.json``), ``checkpoint/``, ``seed.json``, ``as_built.json``,
``regrade.json``, ``checkpoint-corrected/``, ``summary.json``, ``DONE.json``, ``status.json``, ``gate.log``,
``console.txt``, ``cache/``, ``tmp/``, and ``full_gate_k4910_clean.jsonl`` (a start and an end line per start: hashes and
provenance, never a verdict). FAILED.json records a refusal after the folder exists, or a crash.

**Exit codes.** 0 for every verdict, the cap included; 2 a refusal; 3 a hash or identity mismatch (summary.json stands
if the export or a source pickle changed during the run, and no DONE.json is written); 1 a crash.

**Development switch (amendment 4, item 12).**
    ... full_gate_k4910_clean.py --development --k <k> --draw <pickle> --seed-from <folder> --cap-h <h> --out <folder>
    ... full_gate_k4910_clean.py --development --selftest
It takes its k and input paths from the command line, refuses any k below 10000, still checks the frozen pins, and
writes only under SELFTESTS. The cap may be any value above 0 and at most 16. A seed with no ``screen.jsonl`` (a copy
of a saved full-gate run, which has no such line) is taken, and the start line records that; a real run refuses it.
--selftest uses fake folders only, runs no gate code and writes only under SELFTESTS.
"""

from __future__ import annotations

import os

for _v in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):  # before numpy; forced, whatever the shell has
    os.environ[_v] = "1"

import sys  # noqa: E402

sys.dont_write_bytecode = True  # no __pycache__ in the export this process imports

import argparse  # noqa: E402
import contextlib  # noqa: E402
import datetime as dt  # noqa: E402
import hashlib  # noqa: E402
import importlib.util  # noqa: E402
import io  # noqa: E402
import json  # noqa: E402
import math  # noqa: E402
import re  # noqa: E402
import shutil  # noqa: E402
import subprocess  # noqa: E402
import time  # noqa: E402
import traceback  # noqa: E402
from types import SimpleNamespace  # noqa: E402

OB = "C:/Users/raimo/world-model/_work/opsbench-h3b"
OB_COMMIT = "bd96ffa3c1cff1ff00f3c04ad89d1b5726400c8d"
PINS = {"e3_gate_run.py": "f9657e7be6913a3543d4808fcd73d73f8ce0a1444fa1285deb8b639545dd6dc9",
        "census_reported.py": "b425442f2c6607f6f3e8caf582e50c860f5c129d9289e52bfd2892a588759aaa",
        "e2_screen.py": "81f39ab1e062745531e745b3ae6ea7344030d24342db826a180ac252d0b89828"}
SEQVAL_CODE_HASH = "d8cb15a3b28253f55bc6e3b215e668b579defd946b66aff7176890fe2ca46353"
K = 4910
DRAW = "D:/worldparts-data/mutation/reported/e2-m1-2hz-s1/k04910/draw/F3_G-ind/k4910/a000/clean/task.pkl"
DRAW_SHA256 = "d0bec6a1e18f12ed90d207a78cbd548a2e6cfa3519e291c155fb3e64501734ac"
SEED = "D:/worldparts-data/mutation/reported/e2-screen-clean-s1/k04910.clean"
DATA = "D:/worldparts-data/h3b-stage1"
OUT = f"{DATA}/amendment-5/full-gate-k04910-clean"
SELFTESTS = f"{DATA}/amendment-4-selftests"
FULL_CAP_H = 16.0  # e3_gate_run.FULL_CAP_H (H3a's frozen cap; D50)
RA_CORRECTED = "continue"  # e3_gate_run.RA_CORRECTED
DEV_K_MIN = 10000
RECORD_NAME = "full_gate_k4910_clean.jsonl"


class Refused(Exception):
    """Exit 2: before the frozen code is loaded."""


class Pin(Exception):
    """Exit 3: before the frozen code is loaded."""


def _err(msg):
    print(msg, file=sys.stderr, flush=True)


def _norm(p) -> str:  # reported_k.norm
    return os.path.normcase(os.path.abspath(str(p))).replace("\\", "/").rstrip("/")


def _sha(path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


# ------------------------------------------------------------------------------------------- the command line


def parse(argv) -> SimpleNamespace:
    """The plan from the command line. argparse's own refusals raise SystemExit(2)."""
    opts = [t for t in argv if t.startswith("--")]
    bad = sorted({t for t in opts if "=" in t} | {t for t in opts if opts.count(t) > 1})
    if bad:
        raise Refused(f"options must be given once each and as separate tokens: {bad}")
    ap = argparse.ArgumentParser(prog="full_gate_k4910_clean.py", add_help=False, allow_abbrev=False)
    if "--development" not in argv:
        ap.add_argument("--out", required=True)
        a = ap.parse_args(argv)
        if _norm(a.out) != _norm(OUT):
            raise Refused(f"--out must be {OUT}")
        return SimpleNamespace(selftest=False, development=False, k=K, draw=DRAW, seed=SEED, cap_h=FULL_CAP_H,
                               out=os.path.abspath(a.out))
    ap.add_argument("--development", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    for o in ("--k", "--draw", "--seed-from", "--cap-h", "--out"):
        ap.add_argument(o, default=None)
    a = ap.parse_args(argv)
    given = [a.k, a.draw, a.seed_from, a.cap_h, a.out]
    if a.selftest:
        if any(x is not None for x in given):
            raise Refused("--selftest takes nothing else")
        return SimpleNamespace(selftest=True, development=True)
    if any(x is None for x in given):
        raise Refused("--development takes --k, --draw, --seed-from, --cap-h and --out")
    if not re.fullmatch(r"[0-9]{1,6}", a.k) or int(a.k) < DEV_K_MIN:
        raise Refused(f"--development refuses any k below {DEV_K_MIN}: {a.k!r}")
    if not _norm(a.out).startswith(_norm(SELFTESTS) + "/"):
        raise Refused(f"--development writes only under {SELFTESTS}")
    try:
        cap = float(a.cap_h)
    except ValueError:
        raise Refused(f"--cap-h {a.cap_h!r}: a number") from None
    if not (math.isfinite(cap) and 0 < cap <= FULL_CAP_H):
        raise Refused(f"--cap-h: above 0 and at most {FULL_CAP_H}")
    return SimpleNamespace(selftest=False, development=True, k=int(a.k), draw=a.draw, seed=a.seed_from, cap_h=cap,
                           out=os.path.abspath(a.out))


# ------------------------------------------------------------------------------------------- the frozen code


def frozen_errors() -> list:
    """Step 1: the worktree is at its commit and clean, and the pinned files have their SHA-256."""
    env = dict(os.environ, GIT_OPTIONAL_LOCKS="0")

    def git(*args):
        r = subprocess.run(["git", "-C", OB, *args], capture_output=True, text=True, timeout=120, env=env)
        return r.stdout if r.returncode == 0 else None

    errs = []
    head = (git("rev-parse", "HEAD") or "").strip()
    if head != OB_COMMIT:
        errs.append(f"{OB} is at {head or '(unreadable)'}, not {OB_COMMIT}")
    status = git("status", "--porcelain", "--untracked-files=all")
    if status is None or status.strip():
        errs.append(f"{OB} is not clean: {(status or '(unreadable)')[:300]}")
    for name, want in PINS.items():
        path = f"{OB}/research/{name}"
        got = _sha(path) if os.path.isfile(path) else "(missing)"
        if got != want:
            errs.append(f"{path}: SHA-256 {got}, pinned {want}")
    return errs


def load_e2_screen():
    """Step 2: e2_screen from the very bytes whose SHA-256 is checked here."""
    path = f"{OB}/research/e2_screen.py"
    with open(path, "rb") as fh:
        raw = fh.read()
    if hashlib.sha256(raw).hexdigest() != PINS["e2_screen.py"]:
        raise Pin(f"{path}: not the pinned bytes")
    spec = importlib.util.spec_from_file_location("e2_screen", path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["e2_screen"] = mod
    exec(compile(raw, path, "exec"), mod.__dict__)
    return mod


# ----------------------------------------------------------------------------------------------- the checks


def check_out(p, RK) -> None:
    """The output folder lies where it must, through no link."""
    if p.development:
        RK.check_under(p.out, SELFTESTS, links_below=DATA)
    else:
        RK.check_under(p.out, f"{DATA}/amendment-5", depth=1, links_below=DATA)


def development_paths(p, RK) -> None:
    """Before anything is read: a development input names this k and no other, so no real draw can be named."""
    for what, path in (("--draw", p.draw), ("--seed-from", p.seed)):
        named = set(RK.ks_named_by_path(path))
        if named != {p.k}:
            raise RK.Refused(f"{what} {path}: names k {sorted(named)}, not only {p.k}")
        if not os.path.exists(path):
            raise RK.Refused(f"{what} {path}: no such path")


def check_inputs(p, RK) -> dict:
    """Step 3, read-only: the draw, the screen job's two copies of it, its checkpoint's code, and the screen's line."""
    sha = RK.sha256_file(p.draw)
    if not p.development and sha != DRAW_SHA256:
        raise RK.HashMismatch(f"{p.draw}: SHA-256 {sha}, pinned {DRAW_SHA256}")
    seed_pk, seed_task = f"{p.seed}/draw/k{p.k}.pkl", f"{p.seed}/checkpoint/task.pkl"
    for path in (seed_pk, seed_task):
        got = RK.sha256_file(path) if os.path.isfile(path) else "(missing)"
        if got != sha:
            raise RK.HashMismatch(f"{path}: SHA-256 {got}, not the draw's {sha}")
    dj = _read_json(f"{p.seed}/draw/draw.json") or {}
    if dj.get("k") != p.k or dj.get("pickle_sha256") != sha:
        raise RK.HashMismatch(f"{p.seed}/draw/draw.json: k {dj.get('k')}, pickle {dj.get('pickle_sha256')}")
    code = (_read_json(f"{p.seed}/checkpoint/meta.json") or {}).get("code")
    if code != SEQVAL_CODE_HASH[:16]:
        raise RK.HashMismatch(f"{p.seed}/checkpoint/meta.json: code {code}, not {SEQVAL_CODE_HASH[:16]}")
    line_path = f"{p.seed}/screen.jsonl"
    if not os.path.isfile(line_path):
        if not p.development:
            raise RK.Refused(f"{line_path}: no screen line")
        return dict(task_sha256=sha, screen_line=None)
    with open(line_path, encoding="utf-8") as fh:
        lines = [json.loads(x) for x in fh if x.strip()]
    if len(lines) != 1:
        raise RK.Refused(f"{line_path}: {len(lines)} lines, not one")
    ln = lines[0]
    if not (ln.get("accepted") is True and ln.get("k") == p.k and ln.get("task_sha256") == sha
            and ln.get("variant") == "clean"):
        raise RK.Refused(f"{line_path}: not an accepted screen of this clean draw")
    ends = [x for x in RK.RunRecord(f"{p.seed}/e2_screen.jsonl").lines() if x and x.get("event") == "end"]
    line_sha = RK.sha256_file(line_path)
    if not ends or ends[-1].get("exit") != RK.EXIT_OK or (ends[-1].get("screen_line") or {}).get("sha256") != line_sha:
        raise RK.HashMismatch(f"{line_path}: not the line its e2_screen.jsonl records for a finished job")
    return dict(task_sha256=sha, screen_line=dict(path=RK.norm(line_path), sha256=line_sha))


def _read_json(path):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return None


# ------------------------------------------------------------------------------------------------ the seeding


def seed_out(p, g, sha) -> str:
    """Step 4: the screen's draw/ and checkpoint/ in ``--out``, once. seed.json is prepare_checkpoint's record, written
    before the checkpoint appears, so that a start that finds the checkpoint also finds its record. Returns the
    pickle's path in ``--out``."""
    out = p.out
    draw_dst, ckp = os.path.join(out, "draw"), os.path.join(out, "checkpoint")

    def copy_in(src, dst, prepare=None):
        tmp = dst + ".seed-tmp"
        if os.path.exists(tmp):  # a copy cut short by a restart
            g.CR._supersede(tmp, os.path.join(out, "superseded", os.path.basename(tmp)))
        shutil.copytree(src, tmp, ignore=shutil.ignore_patterns("*.tmp"))
        if prepare:
            prepare(tmp)
        os.replace(tmp, dst)

    if not os.path.isdir(draw_dst):
        copy_in(os.path.join(p.seed, "draw"), draw_dst)
    if not os.path.isdir(ckp):
        src = os.path.join(p.seed, "checkpoint")

        def record(tmp):
            g.jdump(os.path.join(out, "seed.json"), dict(source=g.CR._norm(src), files=sorted(os.listdir(tmp)),
                                                         rows=len(g.jsonl(os.path.join(tmp, "realisations.jsonl")))))

        copy_in(src, ckp, record)
    pk = os.path.join(draw_dst, f"k{p.k}.pkl")
    if not os.path.isfile(pk) or g.sha256_file(pk) != sha:
        raise g.Mismatch(f"{pk} is not the draw {sha[:16]}")
    return pk


# ---------------------------------------------------------------------------------------------------- the run


def call_gate(g, p, src, pk, dinfo, task, tag) -> dict:
    """Step 5, inside the fence and g.quiet."""
    out = p.out
    log = g.Log(os.path.join(out, "gate.log"))
    redirect = g.redirect_writes(out, src, log)
    from generators.scheduler import idle_priority

    try:
        idle_priority()
    except OSError as e:
        log(f"idle priority not set ({e!r})")
    prior = g.jload(os.path.join(out, "status.json"), {}) or {}
    acct = g.Account(os.path.join(out, "status.json"), dict(prior, pid=os.getpid()))
    acct.save(phase="checkpoint")
    ck, _ = g.prepare_checkpoint(out, pk, dinfo, None, 0.0, log)
    result = g.stage_full(ck, task, SimpleNamespace(cpu_cap_h=p.cap_h, ra_corrected=RA_CORRECTED), out, acct, log, tag)
    acct.save(phase="done")
    meta = g.jload(os.path.join(out, "checkpoint", "meta.json"), {}) or {}
    log(f"=== done: {acct.total():.0f} CPU-s in all starts")
    return dict(result=result, redirect=redirect, cpu_s=acct.total(), cpu_parts_s=dict(acct.parts),
                code_hash_checkpoint=meta.get("code"))


def provenance(g, info, p) -> dict:
    """e3_gate_run's ``provenance``, without its k-list and subsample fields: this job has neither."""
    return dict(export=info["src"], commit=info["commit"], version=info["version"], generators=info["code"],
                validation=info["validation"], opsim=info["opsim"],
                seqval_code_hash_full=info["seqval_code_hash_full"], libraries=info["libraries"],
                python=sys.executable, python_version=sys.version, census_x_sha256=g.CR.CENSUS_X_SHA256,
                registry_sha256=g.CR.REGISTRY_SHA256, wrapper_sha256=_sha(os.path.abspath(__file__)), pins=dict(PINS),
                opsbench_commit=OB_COMMIT, development=p.development,
                env={v: os.environ.get(v) for v in ("PYTHONPATH", "OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS",
                                                    "MKL_NUM_THREADS", "PYTHONDONTWRITEBYTECODE", "PYTHONHASHSEED")})


def run(p, argv, ES) -> int:
    RK, E2R = ES.RK, ES.E2R
    ex = ES.settings(None)["export"]
    check_out(p, RK)
    if p.development:
        development_paths(p, RK)
    pre = E2R.export_check(ex)
    errs = pre["errors"] or E2R.import_errors(ex["src"])
    if errs:
        raise RK.HashMismatch("; ".join(errs))
    g = ES.load_screen_code()
    info = ES.import_code(g, ex["src"])
    if info["seqval_code_hash_full"] != SEQVAL_CODE_HASH:
        raise RK.HashMismatch(f"the export's content hash is {info['seqval_code_hash_full']}, not {SEQVAL_CODE_HASH}")
    inp = check_inputs(p, RK)
    sha = inp["task_sha256"]
    out = p.out
    os.makedirs(out, exist_ok=True)
    rr = RK.RunRecord(os.path.join(out, RECORD_NAME))
    line = f"full_gate_k4910_clean: k{p.k}, job {RK.norm(out)}: exit"
    if os.path.exists(os.path.join(out, "DONE.json")):
        rr.start(wrapper="full_gate_k4910_clean", argv=list(argv), done_before=True)
        rr.end(exit=0, outcome="already finished")
        print(f"{line} 0", flush=True)
        return 0
    if os.path.exists(os.path.join(out, "FAILED.json")):  # an earlier start that failed: kept aside
        g.CR._supersede(os.path.join(out, "FAILED.json"), os.path.join(out, "superseded", "FAILED.json"))
    prior = g.jload(os.path.join(out, "status.json"), {}) or {}
    prov = provenance(g, info, p)
    started, t0 = RK.utc(), time.perf_counter()
    rr.start(wrapper="full_gate_k4910_clean", argv=list(argv), development=p.development, k=p.k, out=RK.norm(out),
             cap_h=p.cap_h, ra_corrected=RA_CORRECTED, draw=dict(path=RK.norm(p.draw), sha256=sha),
             seed=RK.norm(p.seed), screen_line=inp["screen_line"],
             resume=dict(checkpoint=os.path.isdir(os.path.join(out, "checkpoint")),
                         as_built=os.path.exists(os.path.join(out, "as_built.json")),
                         regrade=os.path.exists(os.path.join(out, "regrade.json")),
                         cpu_before_s=prior.get("cpu_total_s")),
             export=dict(src=RK.norm(ex["src"]), commit=ex["commit"], tree=ex["tree"], blobs_checked=pre["n"]),
             imports={n: RK.norm(sys.modules[n].__file__) for n in E2R.CODE_PACKAGES},
             frozen=dict(file=RK.norm(g.__file__), replaced=[], import_export=info), provenance=prov)
    code, outcome, hits, res, dinfo, seeded = None, None, [], None, None, None
    cwd = os.getcwd()
    try:
        pk = seed_out(p, g, sha)
        data = RK.read_bytes(pk)
        if RK.sha_bytes(data) != sha:
            raise RK.HashMismatch(f"{pk}: not the bytes hashed at the start")
        seeded = g.jload(os.path.join(out, "seed.json"))
        dinfo = dict(g.jload(os.path.join(out, "draw", "draw.json"), {}) or {}, pickle=RK.norm(pk))
        with E2R.export_readonly(ex["src"]) as hits:
            task = ES.load_task(data)
            with g.quiet(os.path.join(out, "console.txt")):
                res = call_gate(g, p, ex["src"], pk, dinfo, task, f"{task.task_id} k{p.k} {info['version']}")
        code, outcome = RK.EXIT_OK, "the full gate finished"
    except E2R.ExportWrite as e:
        code, outcome = RK.EXIT_REFUSED, f"refused: {e}"
    except (g.Mismatch, RK.HashMismatch) as e:
        code, outcome = RK.EXIT_HASH, f"identity mismatch: {e}"
    except (g.Refused, RK.Refused) as e:
        code, outcome = RK.EXIT_REFUSED, f"refused: {e}"
    except BaseException as e:
        trace = traceback.format_exc()
        g.Log(os.path.join(out, "gate.log"))(f"ERROR {e!r}\n{trace}")
        g.jdump(os.path.join(out, "FAILED.json"), dict(exit=1, error=repr(e), trace=trace, time_utc=RK.utc()))
        rr.end(exit=RK.EXIT_CRASH, outcome=f"crash: {type(e).__name__}", export_writes=hits)
        raise
    finally:
        os.chdir(cwd)
    if code == RK.EXIT_OK and hits:
        code, outcome = RK.EXIT_REFUSED, "the export fence refused a write that was caught"
    post = E2R.export_check(ex)
    sources = [p.draw, f"{p.seed}/draw/k{p.k}.pkl", f"{p.seed}/checkpoint/task.pkl"]
    same = all(os.path.isfile(x) and RK.sha256_file(x) == sha for x in sources)
    if code == RK.EXIT_OK and (post["errors"] or not same):
        code, outcome = RK.EXIT_HASH, "the export or a source pickle changed during the run (summary.json stands)"
    summary_rec = None
    if res is not None:
        checks = dict(census_x_sha256=g.CR.CENSUS_X_SHA256, export_commit=info["commit"], generators=info["code"],
                      validation=info["validation"], opsim=info["opsim"],
                      code_hash=dict(got=info["seqval_code_hash_full"], recorded=g.CODE_HASH[info["version"]]),
                      pickle_sha256=sha, ok=True, seeded=seeded)
        ended = RK.utc()
        summary = dict(run=os.path.basename(out), stage="full", k=p.k, version=info["version"], provenance=prov,
                       draw=dinfo, checks=checks, result=res["result"], cpu_s=res["cpu_s"],
                       cpu_parts_s=res["cpu_parts_s"], wall_s=time.perf_counter() - t0, started_utc=started,
                       ended_utc=ended, checkpoint=RK.norm(os.path.join(out, "checkpoint")),
                       code_hash_checkpoint=res["code_hash_checkpoint"], redirect=res["redirect"])
        sp = os.path.join(out, "summary.json")
        g.jdump(sp, summary)
        summary_rec = dict(path=RK.norm(sp), sha256=RK.sha256_file(sp))
    if code == RK.EXIT_OK:
        g.jdump(os.path.join(out, "DONE.json"), dict(ended_utc=summary["ended_utc"], cpu_s=summary["cpu_s"],
                                                     wall_s=summary["wall_s"]))
    else:
        g.jdump(os.path.join(out, "FAILED.json"), dict(exit=code, reason=outcome, time_utc=RK.utc()))
    rr.end(exit=code, outcome=outcome, export_writes=hits, export_unchanged=not post["errors"],
           export_errors=post["errors"], sources_unchanged=same, summary_json=summary_rec,
           cpu_s=None if res is None else res["cpu_s"])
    print(f"{line} {code}", flush=True)
    return code


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else [str(x) for x in argv]
    try:
        p = parse(argv)
        errs = frozen_errors()
        if errs:
            raise Pin("; ".join(errs))
        ES = load_e2_screen()
    except SystemExit as e:  # argparse: a refusal
        return 2 if e.code else 0
    except Refused as e:
        _err(f"refused: {e}")
        return 2
    except Pin as e:
        _err(f"hash mismatch: {e}")
        return 3
    RK = ES.RK
    try:
        return selftest(ES) if p.selftest else run(p, argv, ES)
    except RK.Refused as e:
        _err(f"refused: {e}")
        return RK.EXIT_REFUSED
    except RK.HashMismatch as e:
        _err(f"hash mismatch: {e}")
        return RK.EXIT_HASH


# ----------------------------------------------------------------------------------------------------- selftest


def selftest(ES) -> int:
    """The refusals, the input checks and the seeding, on fake folders. It runs no gate code and no job, and opens no
    real draw: the real plan is only parsed."""
    RK = ES.RK
    base = f"{SELFTESTS}/selftest-full-gate/{dt.datetime.now(dt.UTC).strftime('%Y%m%dT%H%M%S%fZ')}"
    os.makedirs(base)
    fails = []
    k = 14999

    def ok(cond, msg):
        if not cond:
            fails.append(msg)

    def write(path, data):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(data if isinstance(data, str) else json.dumps(data))
        return path

    def refused(argv, why):
        with contextlib.redirect_stderr(io.StringIO()):
            try:
                parse(argv)
                ok(False, f"not refused: {why}")
            except (Refused, SystemExit) as e:
                ok(not isinstance(e, SystemExit) or e.code == 2, f"refused with exit 2: {why}")

    def raises(exc, fn, why):
        try:
            fn()
            ok(False, f"not refused: {why}")
        except exc:
            pass

    # 1. the command line
    plan = parse(["--out", OUT])
    ok((plan.k, plan.draw, plan.seed, plan.cap_h, plan.development) == (K, DRAW, SEED, 16.0, False), "the real plan")
    dev = ["--development", "--k", "14999", "--draw", "x/k14999/t.pkl", "--seed-from", "x/k14999.mut", "--cap-h",
           "0.05"]
    out_ok = f"{SELFTESTS}/x/k14999"
    plan = parse(dev + ["--out", out_ok])
    ok(plan.development and plan.k == 14999 and plan.cap_h == 0.05, "a development plan")
    refused([], "no --out")
    refused(["--out", f"{SELFTESTS}/x"], "a real run's --out is the constant")
    refused(["--out", OUT, "--k", "4910"], "a real run takes only --out")
    refused(["--out", OUT, "--cap-h", "1"], "a real run takes no cap")
    refused(["--out", OUT, "--selftest"], "--selftest needs --development")
    refused(["--ou", OUT], "no abbreviation")
    refused([f"--out={OUT}"], "--opt=value")
    refused(["--out", OUT, "--out", OUT], "an option twice")
    bad_k = list(dev)
    for v in ("9999", "4910", "3966", "x"):
        bad_k[2] = v
        refused(bad_k + ["--out", out_ok], f"k {v}")
    refused(dev + ["--out", OUT], "development writes only under the self-tests' root")
    refused(dev + ["--out", f"{DATA}/amendment-4-selftests2/x"], "a sibling of the root")
    for v in ("0", "-1", "16.01", "nan", "inf", "x"):
        refused(dev[:-1] + [v, "--out", out_ok], f"cap {v}")
    refused(dev[:-2] + ["--out", out_ok], "no cap")
    refused(["--development", "--selftest", "--k", "14999"], "--selftest takes nothing else")

    # 2. where a development input and output may lie
    p = SimpleNamespace(development=True, k=k, draw=f"{base}/k{k}.mut/draw/k{k}.pkl", seed=f"{base}/k{k}.mut",
                        cap_h=1.0, out=f"{base}/out/k{k}")
    p2 = SimpleNamespace(**vars(p))
    p2.seed = SEED
    raises(RK.Refused, lambda: development_paths(p2, RK), "a development seed that names a real k")
    p2 = SimpleNamespace(**vars(p))
    p2.draw = f"{base}/k14000/t.pkl"
    raises(RK.Refused, lambda: development_paths(p2, RK), "a development draw of another k")
    raises(RK.Refused, lambda: check_out(SimpleNamespace(development=False, out=f"{SELFTESTS}/x"), RK), "a real --out")
    check_out(p, RK)

    # 3. the input checks
    data = "task-bytes-not-a-pickle"
    sha = hashlib.sha256(data.encode()).hexdigest()

    def fresh(name="seed"):
        d = f"{base}/{name}/k{k}.mut"
        write(f"{d}/draw/k{k}.pkl", data)
        write(f"{d}/draw/draw.json", dict(k=k, pickle_sha256=sha, faults=[], attempt=0, pickle="elsewhere"))
        write(f"{d}/checkpoint/task.pkl", data)
        write(f"{d}/checkpoint/meta.json", dict(code=SEQVAL_CODE_HASH[:16]))
        write(f"{d}/checkpoint/realisations.jsonl", '{"k": 1}\n{"k": 2}\n')
        write(f"{d}/checkpoint/left-over.tmp", "x")
        line = json.dumps(dict(accepted=True, k=k, task_sha256=sha, variant="clean")) + "\n"
        write(f"{d}/screen.jsonl", line)
        lsha = hashlib.sha256(line.encode()).hexdigest()
        write(f"{d}/e2_screen.jsonl", json.dumps(dict(event="end", exit=0, screen_line=dict(sha256=lsha))) + "\n")
        return SimpleNamespace(development=True, k=k, draw=f"{d}/draw/k{k}.pkl", seed=d, cap_h=1.0,
                               out=f"{base}/out-{name}")

    def mutate(name, what, rel, new, exc=RK.HashMismatch):
        q = fresh(name)
        write(f"{q.seed}/{rel}", new)
        raises(exc, lambda: check_inputs(q, RK), what)

    q = fresh("good")
    ok(check_inputs(q, RK)["task_sha256"] == sha and check_inputs(q, RK)["screen_line"]["sha256"], "the good seed")
    mutate("m1", "a screen copy of another draw", f"draw/k{k}.pkl", "other")
    mutate("m2", "a checkpoint of another draw", "checkpoint/task.pkl", "other")
    mutate("m3", "a checkpoint of other code", "checkpoint/meta.json", dict(code="0" * 16))
    mutate("m4", "draw.json of another draw", "draw/draw.json", dict(k=k, pickle_sha256="0" * 64))
    mutate("m5", "a rejected screen", "screen.jsonl", dict(accepted=False, k=k, task_sha256=sha, variant="clean"),
           RK.Refused)
    mutate("m6", "a planted draw's screen", "screen.jsonl", dict(accepted=True, k=k, task_sha256=sha, variant="mut"),
           RK.Refused)
    mutate("m7", "a line its run record does not name", "screen.jsonl",
           dict(accepted=True, k=k, task_sha256=sha, variant="clean"))
    q = fresh("noline")
    os.remove(f"{q.seed}/screen.jsonl")
    ok(check_inputs(q, RK)["screen_line"] is None, "development: a seed with no screen line is taken and recorded")
    q.development = False
    q.draw = f"{q.seed}/draw/k{k}.pkl"
    raises(RK.HashMismatch, lambda: check_inputs(q, RK), "a real run: the draw's pin")

    # 4. the seeding, its record and a restart
    g = SimpleNamespace(CR=SimpleNamespace(_norm=RK.norm, _supersede=lambda a, b: os.rename(a, _free(b))),
                        jdump=lambda path, o: write(path, o), jsonl=_lines, sha256_file=RK.sha256_file,
                        Mismatch=ValueError)
    q = fresh("seeding")
    os.makedirs(q.out)
    write(f"{q.out}/checkpoint.seed-tmp/torn", "a copy cut short by a restart")
    pk = seed_out(q, g, sha)
    seed = _read_json(f"{q.out}/seed.json")
    ok(pk == os.path.join(q.out, "draw", f"k{k}.pkl") and os.path.isfile(pk), "the draw's copy")
    ok(seed == dict(source=RK.norm(f"{q.seed}/checkpoint"), files=["meta.json", "realisations.jsonl", "task.pkl"],
                    rows=2), f"seed.json in prepare_checkpoint's form: {seed}")
    ok(not os.path.exists(f"{q.out}/checkpoint/left-over.tmp"), "*.tmp is not copied")
    ok(os.path.isfile(f"{q.out}/superseded/checkpoint.seed-tmp/torn"), "a torn copy is kept aside")
    write(f"{q.out}/checkpoint/realisations.jsonl", '{"k": 1}\n{"k": 2}\n{"k": 3}\n')
    seed_out(q, g, sha)
    ok(_read_json(f"{q.out}/seed.json") == seed and len(_lines(f"{q.out}/checkpoint/realisations.jsonl")) == 3,
       "a restart copies nothing again and keeps the first record")
    write(f"{q.out}/draw/k{k}.pkl", "changed")
    raises(ValueError, lambda: seed_out(q, g, sha), "a copied pickle that changed")
    ok(frozen_errors() == [], "the frozen worktree and pins")
    ok(set(PINS) == {"e3_gate_run.py", "census_reported.py", "e2_screen.py"} and FULL_CAP_H == 16.0, "the constants")
    if fails:
        print(f"full_gate_k4910_clean selftest: FAIL ({len(fails)})")
        for f in fails:
            print("  -", f)
        return 1
    print(f"full_gate_k4910_clean selftest: OK (in {base})")
    return 0


def _free(path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    return path


def _lines(path):
    with open(path, encoding="utf-8") as fh:
        return [x for x in fh if x.strip()]


if __name__ == "__main__":
    sys.exit(main())
