"""H3b amendment 4, item 3 (D43): the key check on k3966, added after the results. It runs no simulation.

    PY=D:/worldparts-data/mutation/venv-branch/Scripts/python.exe
    cd <research main>/opsbench/paper/h3b; export PYTHONDONTWRITEBYTECODE=1
    PYTHONPATH=D:/worldparts-data/census/src-6613304 $PY -B -P key_check_k3966.py \\
        --out D:/worldparts-data/h3b-stage1/amendment-4/key-check-k03966

Every input is a constant. The check passes only if all of these agree: task.faults is empty and
validation.validate._truth_magnitudes(task) is {}; the frozen labeller package's gold_of gives no_fault, called as the
labeller calls it for its gold_star; gold.json and the record's gold_star both say no_fault;
validation.grade.grade_diagnosis passes a no_fault answer and fails each single fault of task.json's vocabulary (the
name "none" is not a fault); the record's identity rebuild is 0.0 and its w-hat certificate passed. For a no_fault key
this says little more than that no fault was drawn, because the check shares the generator's key code.

validation.validate and the pickle are read before the labeller is loaded, and its import guard is removed before
the grader runs, so that neither touches the other.

Exit codes: 0, key-check.json is written, whichever way the check came out. 2, a refusal. 3, a hash or identity
mismatch. 1, a crash. --out must not exist, and is created only to write key-check.json.

**Development switch** (item 12). Without ``--development`` the script takes only ``--out``, and that must be the
constant OUT. With it, ``--k``, ``--task-pkl``, ``--task-json``, ``--gold`` and ``--record`` come from the command line,
k below 10000 is refused, the pins of the frozen code are still checked, PYTHONPATH may name another export, and --out
must lie under SELFTESTS.
"""

from __future__ import annotations

import os

for _v in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):  # before numpy is imported
    os.environ.setdefault(_v, "1")

import sys  # noqa: E402

sys.dont_write_bytecode = True  # no __pycache__ in the export this process imports

import argparse  # noqa: E402
import hashlib  # noqa: E402
import importlib.util  # noqa: E402
import json  # noqa: E402
import pickle  # noqa: E402
import subprocess  # noqa: E402

OB = "C:/Users/raimo/world-model/_work/opsbench-h3b"  # amendment 2, item 2
OB_COMMIT = "bd96ffa3c1cff1ff00f3c04ad89d1b5726400c8d"
E2_REPORTED = f"{OB}/research/e2_reported.py"
PKG = "D:/worldparts-data/labeller/pkg/d014493748e7"
LABELLER = f"{PKG}/labeller.py"
LABELLER_SHA256 = "d014493748e7419e8d9d841882897dfac945d182b3b981545a4ee9a1d4db7d98"  # FREEZE-H3B.sha256
PINS = {
    E2_REPORTED: "47fce11451995ba424b6a677ab825debb77bbf4e6eb25be443221b188d82c8de",
    f"{OB}/research/reported_k.py": "5cce062b3368f482ee2078be82312054b744e054544bc2fb6d8b557526bd0ba2",
    LABELLER: LABELLER_SHA256,
    f"{PKG}/labeller_allowlist.json": "8b000e4881318b82587d7a4a702e2a3d24d45999d7812c519d73ddf0b08663e6",  # its import
}

K = 3966
TASK_PKL = "D:/worldparts-data/avmin/reported/e4-draws-s1/k03966/task.pkl"
TASK_SHA256 = "7a6cd407ff83fff5f8381ced98e564d5068ad38477b32500f1d7e96ad3e87246"
BUNDLE = "D:/worldparts-data/avmin/reported/e4-avmin-s1/k03966/bundle"
TASK_JSON = f"{BUNDLE}/r1/task.json"
GOLD = f"{BUNDLE}/gold.json"
RECORD = "D:/worldparts-data/labeller/reported/e4-lab-s1/k03966/records.jsonl"
RECORD_ID = "6613304/reported/e4-draws-s1/k03966"
OUT = "D:/worldparts-data/h3b-stage1/amendment-4/key-check-k03966"
SELFTESTS = "D:/worldparts-data/h3b-stage1/amendment-4-selftests"
OUTPUT_NAME = "key-check.json"
NO_FAULT = "no_fault"
DEV_INPUTS = ("task_pkl", "task_json", "gold", "record")
EXIT_HASH = 3

E2R = RK = None  # research/e2_reported.py and reported_k.py, set in main once their pins hold


def _err(msg):
    print(msg, file=sys.stderr, flush=True)


def frozen_errors() -> list:
    """The opsbench worktree is at its commit and clean, and every frozen file has its pin."""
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
    global E2R, RK
    spec = importlib.util.spec_from_file_location("e2_reported", E2_REPORTED)
    E2R = importlib.util.module_from_spec(spec)
    sys.modules["e2_reported"] = E2R
    spec.loader.exec_module(E2R)
    RK = E2R.RK


def parser():
    ap = argparse.ArgumentParser(prog="key_check_k3966.py", description=__doc__, allow_abbrev=False,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", required=True)
    ap.add_argument("--development", action="store_true", help="a development k and inputs (amendment 4, item 12)")
    ap.add_argument("--k", default=None, help="only with --development")
    for o in DEV_INPUTS:
        ap.add_argument("--" + o.replace("_", "-"), default=None, help="only with --development")
    return ap


def parse(argv):
    opts = [t for t in argv if t.startswith("--")]
    bad = sorted({t for t in opts if "=" in t} | {t for t in opts if opts.count(t) > 1})
    if bad:
        raise RK.Refused(f"options must be given once each and as separate tokens: {bad}")
    a = parser().parse_args(argv)
    given = [o for o in ("k", *DEV_INPUTS) if getattr(a, o) is not None]
    if a.development and len(given) != 1 + len(DEV_INPUTS):
        raise RK.Refused("--development takes --k, --task-pkl, --task-json, --gold and --record")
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


def inputs_of(a) -> dict:
    if not a.development:
        return dict(k=K, task_pkl=TASK_PKL, task_json=TASK_JSON, gold=GOLD, record=RECORD)
    k = RK.parse_k(a.k)
    if k < 10000:
        raise RK.Refused(f"--development: a development k (10000 or above), not {k}")
    return dict(k=k, **{o: getattr(a, o) for o in DEV_INPUTS})


def export_of(a) -> str:
    """The code root named by PYTHONPATH; a real run's must be the HEAD export, and hold its commit's bytes."""
    src = os.environ.get("PYTHONPATH", "")
    if not src or os.pathsep in src:
        raise RK.Refused("PYTHONPATH must name exactly one code root (the export)")
    if not a.development:
        st = E2R.settings(None)
        if RK.norm(src) != RK.norm(st["export"]["src"]):
            raise RK.Refused(f"PYTHONPATH must be {st['export']['src']}, not {src}")
        errs = E2R.export_check(st["export"])["errors"]
        if errs:
            raise RK.HashMismatch("; ".join(errs))
    errs = E2R.import_errors(src)
    if errs:
        raise RK.HashMismatch("; ".join(errs))
    return src


def read_inputs(inp, src, development) -> dict:
    """The record, gold.json and task.json, each tied to the pickle or the k; nothing is unpickled yet."""
    for name in DEV_INPUTS:
        if not os.path.isfile(inp[name]):
            raise RK.Refused(f"{inp[name]}: not a file")
    task_sha = RK.sha256_file(inp["task_pkl"])
    if not development and task_sha != TASK_SHA256:
        raise RK.HashMismatch(f"{inp['task_pkl']}: SHA-256 {task_sha}, pinned {TASK_SHA256}")
    with open(inp["record"], encoding="utf-8") as fh:
        recs = [json.loads(ln) for ln in fh if ln.strip()]
    if len(recs) != 1:
        raise RK.HashMismatch(f"{inp['record']}: {len(recs)} records, not one")
    rec, dr = recs[0], recs[0]["draw"]
    if dr.get("task_sha256") != task_sha or (not development and dr.get("id") != RECORD_ID):
        raise RK.HashMismatch(f"{inp['record']} is of {dr.get('id')} ({dr.get('task_sha256')}), not {task_sha}")
    if dr["bundle_sha256"].get("task.json") != RK.sha256_file(inp["task_json"]):
        raise RK.HashMismatch(f"{inp['task_json']} is not the task.json the record hashed")
    with open(os.path.join(src, ".census-commit"), encoding="ascii") as fh:
        commit = fh.read().strip()
    if not commit.startswith(str(dr.get("version"))):
        raise RK.HashMismatch(f"the export {src} is at {commit}, the record's draw at {dr.get('version')}")
    with open(inp["task_json"], encoding="utf-8") as fh:
        tj = json.load(fh)
    if tj.get("task_id") != f"ops-f3-c{inp['k']:04d}":
        raise RK.HashMismatch(f"{inp['task_json']} is of {tj.get('task_id')}, not k {inp['k']}")
    with open(inp["gold"], encoding="utf-8") as fh:
        gold = json.load(fh)
    return dict(rec=rec, tj=tj, gold=gold, commit=commit, task_sha256=task_sha)


def key_check(inp, got) -> tuple:
    """(checks {name: bool}, details): the amendment's list, in its order."""
    from validation.grade import grade_diagnosis
    from validation.validate import _truth_magnitudes

    with open(inp["task_pkl"], "rb") as fh:
        task = pickle.load(fh)
    if task.task_id != f"ops-f3-c{inp['k']:04d}":
        raise RK.HashMismatch(f"{inp['task_pkl']} is of {task.task_id}, not k {inp['k']}")
    mags = _truth_magnitudes(task)
    lab = RK.load_verified_module(LABELLER, "labeller", LABELLER_SHA256)
    state = lab.strip_record(task)  # gold_of as the labeller calls it for gold_star (labeller.py lines 6372-6374)
    sensor = next((dict(name=f.name, tag=f.target, mode=f.mode, sign=float(f.sign), t_start=f.t_start,
                        magnitude=float(f.magnitude)) for f in state.faults if f.name in lab.SENSOR_FAULTS), None)
    g = lab.gold_of(state, [f for f in state.faults if f.name not in lab.SENSOR_FAULTS], sensor)
    truth = lab.truth_dict(g, "lo")
    lab.uninstall_guard()
    doc = got["rec"]["settings"]["documented"]
    vocab = got["tj"]["keys"]["diagnosis"]["vocabulary"]
    faults = [n for n in vocab if n != "none"]
    grades = {n: grade_diagnosis(dict(verdict="identified", faults=[n], magnitudes={n: {"value": 1.0}}), truth)
              for n in faults}
    no_fault = grade_diagnosis(dict(verdict=NO_FAULT, faults=[]), truth)
    what = [v for v in got["rec"].get("verify") or [] if "-w-hat-" in os.path.basename(str(v.get("cert", "")))]
    checks = dict(
        task_faults_empty=len(task.faults) == 0,
        truth_magnitudes_empty=mags == {},
        labeller_gold_of_no_fault=g["label"] == NO_FAULT,
        gold_json_no_fault=got["gold"].get("label") == NO_FAULT,
        record_gold_star_no_fault=doc["gold_star"].get("label") == NO_FAULT,
        grader_passes_no_fault=no_fault[0] is True,
        grader_fails_each_single_fault=bool(faults) and all(v[0] is False for v in grades.values()),
        record_identity_rebuild_zero=doc.get("identity_rebuild_max_diff") == 0.0,
        record_w_hat_certificate_passed=bool(what) and all(
            v.get("ok") is True and not v.get("diffs") and v.get("member") is True for v in what))
    details = dict(task_faults=[f.name for f in task.faults], truth_magnitudes=mags, gold_of_label=g["label"],
                   gold_json_label=got["gold"].get("label"), record_gold_star_label=doc["gold_star"].get("label"),
                   grader_no_fault=list(no_fault), grader_single_faults={n: list(v) for n, v in grades.items()},
                   identity_rebuild_max_diff=doc.get("identity_rebuild_max_diff"),
                   w_hat_certificates=[dict(cert=v.get("cert"), ok=v.get("ok"), diffs=v.get("diffs"),
                                            member=v.get("member"), kl=v.get("kl")) for v in what])
    return checks, details


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else [str(x) for x in argv]
    errs = frozen_errors()
    if errs:
        _err("identity mismatch: " + "; ".join(errs))
        return EXIT_HASH
    load_frozen()
    try:
        a = parse(argv)
        out = out_folder(a)
        inp = inputs_of(a)
        src = export_of(a)
        got = read_inputs(inp, src, a.development)
        checks, details = key_check(inp, got)
    except SystemExit as e:
        return RK.EXIT_REFUSED if e.code else 0
    except RK.Refused as e:
        _err(f"refused: {e}")
        return RK.EXIT_REFUSED
    except RK.HashMismatch as e:
        _err(f"hash mismatch: {e}")
        return RK.EXIT_HASH
    passed = all(checks.values())
    result = dict(schema="h3b-amendment4-key-check/1", time_utc=RK.utc(), development=bool(a.development), k=inp["k"],
                  passed=passed, checks=checks, details=details, export=dict(src=RK.norm(src), commit=got["commit"]),
                  inputs=RK.inputs_sha256([inp[n] for n in DEV_INPUTS]), frozen_pins=PINS,
                  script_sha256=RK.sha256_file(os.path.abspath(__file__)), python=RK.python_info(),
                  git=RK.git_state(OB))
    os.makedirs(out)
    path = f"{out}/{OUTPUT_NAME}"
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(result, fh, indent=1, default=str)
    failed = [n for n, v in checks.items() if not v]
    print(f"key_check_k3966: k{inp['k']}, passed {passed}, failed {failed}, {path} sha256 {RK.sha256_file(path)}: "
          "exit 0", flush=True)
    return RK.EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
