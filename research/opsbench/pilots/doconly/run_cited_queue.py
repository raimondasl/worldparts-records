"""The cited reading's queue (predictions file, addendum 15).

Steps, each started by the owner in a PowerShell window of their own, so that it survives any session:

  smoke   one short cited_wide run on a development draw that is on no list, then a separate --verify of the
          certificates it wrote. A check of the code end to end; its output is not a result of the cited reading.
  runs    addendum 9 item 7's five runs in its order, each followed by a separate --verify of the certificates it
          wrote, then the 84 rechecks of item 7 in four folders (cited_narrow and cited_wide, on each source root).
  report  addendum 9 item 8's reporting script on the outputs (read-only; writes cited-report.txt and .json).

Every step first checks its inputs and changes nothing if one fails: the interpreter and its libraries, the package's
files, the reporting script, its tests and its notes (their pushed sha256: item 8's script is fixed before any cited
output exists, the smoke's included), item 7's list, every draw's pickle and bundle, every certificate offered or
rechecked, each command against the frozen stage's own run.json, that no output of the step exists yet, and that no
other step is running (a lock file). --dry-run does those checks and prints every command, each verify's included.

One process at a time, at idle priority, BLAS on one thread. Each run and recheck folder is made just before its
command starts, so a command that fails at start (for example below the labeller's --min-ram-gb) leaves an empty
folder, which the report reads as a run that did not start. A step that fails is logged and the queue goes on to the
next (item 7: a run that fails to finish is kept and reported as failed, and rerun only after an ask; a rerun needs a
new dated addendum, since its folder and command are not in this file). The smoke step must have ended cleanly before
the runs step starts, and the runs step must have ended before the report step starts.

A step cut off (for example by a reboot): once no queue step is running, delete the lock file cited.queue.lock, and
start the step again with --resume. Every command with a START, SKIP or PASS line in cited.queue.log is passed over and
never rerun (reported as it stands); the step goes on with the rest.

Usage (from this folder):
  D:/worldparts-data/mutation/venv-branch/Scripts/python.exe -B -P run_cited_queue.py --step smoke [--dry-run]
"""

import argparse
import glob
import hashlib
import json
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__)).replace("\\", "/")
PYTHON = "D:/worldparts-data/mutation/venv-branch/Scripts/python.exe"
LIBS = dict(python="3.12.13", numpy="2.5.3", scipy="1.18.1")  # as recorded in every frozen DB-DD run.json
SCRATCH = "D:/worldparts-data/labeller"
PKG = f"{SCRATCH}/pkg/9dedfe61b2bb"
PKG_FILES = {
    "labeller.py": "9dedfe61b2bbf4534c9d1288d76480abb6d535027950933f41b791dfa1e1368a",
    "labeller_cited.json": "ee9ced11242564a58606a24e293fe05f7ed600150082a3c3a18c02bcd58bb034",
    "labeller_documented.json": "16c2f49f6ec0419ac41737c9fa1f7c773469f5016f937db8c111db5aa0896bab",
    "labeller_families.json": "5c0666fce37fc3319cf0cdc89812047fed94f8c5f4c087fb85b0238202ee0839",
    "labeller_submin.json": "1337f3465a80bce42a755108fefa6beae26ca89c45b391769dfd3efa9f7aa1f3",
    "labeller_allowlist.json": "8b000e4881318b82587d7a4a702e2a3d24d45999d7812c519d73ddf0b08663e6",
}
OPSBENCH_COMMIT = "da67579"  # opsbench master, the merge of PR #33
LABELLER = f"{PKG}/labeller.py"
ITEM7 = f"{HERE}/cited_item7_certs.json"  # a byte copy of opsbench da67579's tests/data/cited_item7_certs.json
ITEM7_SHA256 = "ff355e067813ed1db506e4c13235d6e71ad3ca42f2dd4297ab0988fb4cbe6495"
NOTE = f"{HERE}/../CITED-ROWS-2026-11-09.md"
NOTE_SHA256 = "702e25cda6f824752663e127e768d9ef6e2e3a557b0b5eee76b89004cb61bdd6"
NOTE_COMMIT = "fcc6faebc3e722d8e857ada4ca987cbdef62b940"
BOXES = f"{HERE}/cited-rows-2026-11-09/cited_boxes.json"
BOXES_SHA256 = "42c5c5d7f3ed95daa0836348f5cd38c2a6f5fe4a43918f914f70d48f3bf65840"
REPORT = f"{HERE}/report_cited.py"
# Item 8: the reporting script, its tests and its notes as pushed with addendum 15, written without access to any cited
# output. Set when they were final, before this file was pushed. Every step checks them, so that no cited output, the
# smoke's included, can exist before they are fixed.
REPORT_SHA256 = "447005709a8f05abef1b6558a97d5ec2eb5d1a47c74989e596c8757f4581c671"
TESTS_SHA256 = "0b22e8bcd606d7d01a213143de761919264f6c5c681dbee50cb3344d14fa1712"
NOTES_SHA256 = "6d92660629d4b0d4a2a198dae7b7b9fe47d205404a07bac5c7a7c87ef41cd803"
REPORTING_FILES = ((REPORT, REPORT_SHA256, "the reporting script"),
                   (f"{HERE}/test_report_cited.py", TESTS_SHA256, "its tests"),
                   (f"{HERE}/REPORTING-NOTES-CITED.md", NOTES_SHA256, "its notes"))
RUNS = f"{SCRATCH}/runs"
QUEUE_LOG = f"{RUNS}/cited.queue.log"
LOCK = f"{RUNS}/cited.queue.lock"
ROOT_0BC = "D:/worldparts-data/census/src-0bc65c2"
ROOT_HEAD = "D:/worldparts-data/census/src-d877b26"
MAX_CMDLINE = 32000  # Windows' limit is 32,767 characters
REPORT_OUTPUTS = (f"{RUNS}/cited-report.txt", f"{RUNS}/cited-report.json", f"{RUNS}/cited-report.stdout.log")

LABEL = ("cited reading (addendum 9 item 7; run setup: addendum 15); code research/cited/labeller.py 5309095 "
         f"(opsbench master {OPSBENCH_COMMIT}); pkg 9dedfe61b2bb; mapping note {NOTE_COMMIT[:7]}; predictions frozen "
         "c9cb216, addenda 9 (5d999ca) and 14 (fcc6fae)")

# Item 7's five runs, in its order. 'args' is the frozen stage's command with --out, --label and --import-certs left
# out (they are added below) and open_rows=cited_wide added, or in place of widest. 'frozen' is that stage's run,
# whose run.json the command is checked against.
RUN_SPECS = (
    dict(name="D1", key="d1", item7="D1", folder="cited-D1", root=ROOT_0BC, stage="DB",
         frozen="doconly-20261015-DB", frozen_open_rows=None,
         args=["--draw", "D:/worldparts-data/census/controls-final/0bc65c2/dev/ops-f3-002/a000",
               "--version-src", ROOT_0BC, "--setting", "documented", "--budget", "30", "--sub-minimum", "on",
               "--doc-override", "dol_band=0.05", "--doc-override", "slip=print",
               "--doc-override", "open_rows=cited_wide",
               "--band", "documented:wrong_impeller_or_trim:0:9:0.25",
               "--band", "documented:air_entrainment:0:6:0.25"]),
    dict(name="D3", key="d3", item7="D3", folder="cited-D3", root=ROOT_0BC, stage="DD",
         frozen="doconly-20261016-DD-D3", frozen_open_rows=None,
         args=["--draw", "D:/worldparts-data/census/controls-final/0bc65c2/dev/ops-f3-002/a003",
               "--version-src", ROOT_0BC, "--setting", "documented", "--budget", "30", "--sub-minimum", "on",
               "--doc-override", "dol_band=0.05", "--doc-override", "slip=print",
               "--doc-override", "open_rows=cited_wide"]),
    dict(name="D3-H1", key="d3h1", item7="D3-H1", folder="cited-D3H1", root=ROOT_0BC, stage="DD",
         frozen="doconly-20261016-DD-D3H1", frozen_open_rows=None,
         args=["--draw", "D:/worldparts-data/h1/witness/D3/data/task_a60.pkl", "--slot", "dev:ops-f3-002",
               "--draw-id", "0bc65c2/dev/ops-f3-002/a060-h1", "--version-src", ROOT_0BC,
               "--setting", "documented", "--budget", "30", "--sub-minimum", "on",
               "--doc-override", "dol_band=0.5", "--doc-override", "slip=iec",
               "--doc-override", "open_rows=cited_wide"]),
    dict(name="k10022 clean", key="k10022", item7="k10022-clean", folder="cited-k10022", root=ROOT_HEAD, stage="DC",
         frozen="doconly-20261015-DC-k10022", frozen_open_rows="widest",
         args=["--draw", "D:/worldparts-data/mutation/pilot-m1m1b-20261007/draws/k10022/clean.pkl",
               "--draw-id", "head/pilot/k10022/clean", "--version-src", ROOT_HEAD,
               "--setting", "documented", "--budget", "15", "--sub-minimum", "on",
               "--doc-override", "open_rows=cited_wide", "--doc-override", "dol_band=0.5",
               "--doc-override", "slip=iec", "--stage1-also", "pipe_scaling",
               "--stage1-also-source", "design 4.3 stage DC: k10022 clean forced pipe_scaling"]),
    dict(name="k13064", key="k13064", item7="k13064", folder="cited-k13064", root=ROOT_HEAD, stage="DC",
         frozen="doconly-20261015-DC-k13064", frozen_open_rows="widest",
         args=["--draw", "D:/worldparts-data/avmin/calib/draws/k13064.pkl", "--draw-id", "head/avmin-calib/k13064",
               "--version-src", ROOT_HEAD, "--setting", "documented", "--budget", "15", "--sub-minimum", "on",
               "--doc-override", "open_rows=cited_wide", "--doc-override", "dol_band=0.5",
               "--doc-override", "slip=iec"]),
)
NAMES = {s["item7"]: s["name"] for s in RUN_SPECS}  # item 7's draw keys -> the names the labels use

# The rechecks of item 7: every certificate of item 7's recheck sets, under each option, at 0.5 and 0.05 Hz with
# k_s = 1 (--recheck sets the band and slip itself), with no trade. One folder per option and source root.
RECHECK_SPECS = tuple(
    dict(name=f"recheck-{opt.split('_')[1]}-{tag}", option=opt, root=root, draws=draws,
         folder=f"cited-recheck-{opt.split('_')[1]}-{tag}")
    for opt in ("cited_narrow", "cited_wide")
    for tag, root, draws in (("0bc", ROOT_0BC, ("D1", "D3", "D3-H1")), ("head", ROOT_HEAD, ("k10022-clean", "k13064")))
)

# The smoke run: a development draw made at an attempt on no list (item 7's draws of this slot are attempts 0, 3 and
# 60), at the EN 50160 band with IEC slip, under cited_wide, with a short budget. The labeller writes the draw's
# pickle under fixtures/ and renders its bundle under bundles/, and reuses either if it exists, so neither may exist.
SMOKE = dict(name="smoke", folder="cited-smoke-dev7", root=ROOT_0BC,
             args=["--dev", "ops-f3-002:7", "--version-src", ROOT_0BC, "--setting", "documented", "--budget", "5",
                   "--sub-minimum", "on", "--doc-override", "dol_band=0.5", "--doc-override", "slip=iec",
                   "--doc-override", "open_rows=cited_wide"])
SMOKE_LEFTOVERS = (f"{SCRATCH}/fixtures/*f3-002-7", f"{SCRATCH}/bundles/*_dev_ops-f3-002_a007")


def run_label(i, spec):
    return f"{LABEL}; run {i} of 5: {spec['name']}, as stage {spec['stage']}"


def recheck_label(spec):
    return (f"{LABEL}; recheck under {spec['option']} at 0.5 and 0.05 Hz, k_s = 1, no trade: "
            f"{', '.join(NAMES[k] for k in spec['draws'])}")


SMOKE_LABEL = f"{LABEL}; smoke run: dev ops-f3-002 attempt 7, on no list"


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def norm(p):
    return os.path.normcase(os.path.abspath(p)).replace("\\", "/")


def log_line(text):
    line = f"{time.strftime('%Y-%m-%d %H:%M:%S')} {text}"
    print(line, flush=True)
    with open(QUEUE_LOG, "a", encoding="utf-8", newline="\n") as fh:
        fh.write(line + "\n")


def log_texts():
    """The queue log's lines without their time stamps."""
    if not os.path.isfile(QUEUE_LOG):
        return []
    with open(QUEUE_LOG, encoding="utf-8") as fh:
        return [ln.split(" ", 2)[2] for ln in fh.read().splitlines() if ln.count(" ") >= 2]


def handled(name, texts):
    """Was the command started, skipped or passed over before (a START, SKIP or PASS line in the log)?"""
    return any(t == f"{w} {name}" or t.startswith(f"{w} {name} (") for t in texts for w in ("START", "SKIP", "PASS"))


def child_env(root):
    env = dict(os.environ)
    env["PYTHONPATH"] = root
    for k in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
        env[k] = "1"
    return env


def read_objects(path):
    """Concatenated JSON objects (a run.json)."""
    with open(path, encoding="utf-8") as fh:
        text = fh.read()
    dec, pos, out = json.JSONDecoder(), 0, []
    while True:
        while pos < len(text) and text[pos].isspace():
            pos += 1
        if pos >= len(text):
            return out
        obj, pos = dec.raw_decode(text, pos)
        out.append(obj)


def command_form(argv):
    """A command (without the program) as {option: [values of each use, in order]}, read as argparse reads it ('--opt
    v1 v2' and '--opt=v'). The order of different options does not matter; the order of a repeated option does (the
    labeller keeps the --band specs in order), except for --doc-override, a set."""
    form, cur = {}, None
    for tok in argv:
        if tok.startswith("--"):
            k, eq, v = tok.partition("=")
            cur = [v] if eq else []
            form.setdefault(k, []).append(cur)
        elif cur is None:
            raise ValueError(f"a value before any option: {tok!r}")
        else:
            cur.append(tok)
    out = {k: [tuple(v) for v in vs] for k, vs in form.items()}
    if "--doc-override" in out:
        out["--doc-override"] = sorted(out["--doc-override"])
    return out


def frozen_command(folder):
    """The frozen run's command (without the program, --out, --label and --import-certs), its import list, its
    run.json object, and the number of commands its run.json holds."""
    objs = [o for o in read_objects(f"{RUNS}/{folder}/run.json") if isinstance(o, dict) and "argv" in o]
    if not objs:
        return {}, [], {"argv": [""]}, 0
    form = command_form(objs[-1]["argv"][1:])
    imports = list(form["--import-certs"][-1]) if form.get("--import-certs") else []
    rest = {k: v for k, v in form.items() if k not in ("--out", "--label", "--import-certs")}
    return rest, imports, objs[-1], len(objs)


def frozen_record(folder):
    """The frozen run's record lines."""
    with open(f"{RUNS}/{folder}/records.jsonl", encoding="utf-8") as fh:
        return [json.loads(ln) for ln in fh if ln.strip()]


def item7():
    if sha256_file(ITEM7) != ITEM7_SHA256:
        raise SystemExit(f"item 7's list {ITEM7}: sha256 is not {ITEM7_SHA256}")
    with open(ITEM7, encoding="utf-8") as fh:
        d = json.load(fh)
    if d.get("schema") != "cited-item7-certs/1" or norm(d.get("runs", "")) != norm(RUNS):
        raise SystemExit("item 7's list: unexpected schema or runs root")
    return d


def verify_argv(certs, root):
    return [PYTHON, "-B", "-P", LABELLER, "--verify"] + list(certs) + ["--verify-root", root]


def stderr_path(verify_path):
    return verify_path[:-len(".json")] + ".stderr.log"


def check_bundle(rec, name, problems):
    """The draw's bundle as the frozen record read it: the same files, with the same sha256 (the report compares the
    cited record's draw.bundle_sha256 with the frozen record's)."""
    bd, want = (rec.get("draw") or {}).get("bundle_dir"), (rec.get("draw") or {}).get("bundle_sha256") or {}
    have = {}
    for dp, _dn, fns in os.walk(bd or ""):
        for fn in fns:
            p = os.path.join(dp, fn)
            have[os.path.relpath(p, bd).replace(os.sep, "/")] = p
    if not bd or not want or set(have) != set(want) or any(sha256_file(have[r]) != s for r, s in want.items()):
        problems.append(f"{name}: the bundle {bd} is not the frozen record's (its files or their sha256 differ)")


def preflight(step, resume=False):
    """Every check before anything runs. Returns the commands, in order, as (name, argv, root, stdout, kind, out,
    passed over), and the problems."""
    problems = []
    texts = log_texts() if resume else []
    if norm(sys.executable) != norm(PYTHON):
        problems.append(f"interpreter {sys.executable}, not {PYTHON}")
    import numpy
    import scipy
    got = dict(python=sys.version.split()[0], numpy=numpy.__version__, scipy=scipy.__version__)
    if got != LIBS:
        problems.append(f"libraries {got}, not {LIBS}")
    for name, sha in PKG_FILES.items():
        p = f"{PKG}/{name}"
        if not os.path.isfile(p) or sha256_file(p) != sha:
            problems.append(f"package file {p}: missing or not {sha[:12]}")
    for p, sha in ((NOTE, NOTE_SHA256), (BOXES, BOXES_SHA256)):
        if not os.path.isfile(p) or sha256_file(p) != sha:
            problems.append(f"{p}: missing or not {sha[:12]}")
    # item 8: the reporting script is fixed before any cited output exists, so every step checks it
    for p, sha, what in REPORTING_FILES:
        if sha is None or not os.path.isfile(p) or sha256_file(p) != sha:
            problems.append(f"{what} {p} is not the pushed one (sha256 {sha})")
    with open(f"{PKG}/labeller_cited.json", encoding="utf-8") as fh:
        cited = json.load(fh)
    note_ref = json.dumps(cited)
    if NOTE_COMMIT not in note_ref or NOTE_SHA256 not in note_ref or BOXES_SHA256 not in note_ref:
        problems.append("labeller_cited.json does not name the note's commit, the note's sha256 and the boxes' sha256")
    for root in (ROOT_0BC, ROOT_HEAD):
        if not os.path.isdir(root):
            problems.append(f"source root {root} missing")
    if os.path.exists(LOCK):
        problems.append(f"the lock file {LOCK} exists: another queue step may be running. If none is, delete it and "
                        "start the step again (with --resume if it was cut off)")
    lst = item7()
    cmds = []

    if step == "smoke":
        out = f"{RUNS}/{SMOKE['folder']}"
        cmds.append(("smoke", [PYTHON, "-B", "-P", LABELLER] + SMOKE["args"] +
                     ["--out", out, "--label", SMOKE_LABEL],
                     SMOKE["root"], f"{out}.stdout.log", "run", out))
        cmds.append(("verify-smoke", None, SMOKE["root"], f"{out}-verify.json", "verify", out))
        if not handled("smoke", texts):
            for pat in SMOKE_LEFTOVERS:
                for p in glob.glob(pat):
                    problems.append(f"smoke: {p} exists already (the labeller would reuse it, not draw attempt 7)")

    if step == "runs":
        for i, spec in enumerate(RUN_SPECS, 1):
            draw = lst["draws"][spec["item7"]]
            if sha256_file(draw["pickle"]) != draw["pickle_sha256"]:
                problems.append(f"{spec['name']}: pickle {draw['pickle']} is not {draw['pickle_sha256'][:12]}")
            if draw["source_root"] != spec["root"]:
                problems.append(f"{spec['name']}: source root {spec['root']}, item 7 says {draw['source_root']}")
            shas = {e["path"]: e["sha256"] for e in draw["recheck"]}
            for rel in draw["imports"]:
                p = f"{RUNS}/{rel}"
                if rel not in shas:
                    problems.append(f"{spec['name']}: import {rel} is not in item 7's recheck set")
                elif not os.path.isfile(p) or sha256_file(p) != shas[rel]:
                    problems.append(f"{spec['name']}: import {p} missing or changed")
            # the command, against the frozen stage's run.json (which must hold one command)
            frozen, frozen_imports, first, n_cmd = frozen_command(spec["frozen"])
            if n_cmd != 1:
                problems.append(f"{spec['name']}: the frozen run.json of {spec['frozen']} holds {n_cmd} commands, "
                                "not 1")
            if norm(first["argv"][0]) != norm(f"{SCRATCH}/pkg/e42b29f80a85/labeller.py"):
                problems.append(f"{spec['name']}: the frozen run {spec['frozen']} was not run from e42b29f80a85")
            old_rows = (f"open_rows={spec['frozen_open_rows']}",)
            new_rows = ("open_rows=cited_wide",)
            want = dict(frozen)
            want["--doc-override"] = sorted([g for g in frozen.get("--doc-override", []) if g != old_rows]
                                            + [new_rows])
            ours = command_form(spec["args"])
            if want != ours:
                problems.append(f"{spec['name']}: command differs from {spec['frozen']}'s (open_rows=cited_wide added "
                                f"or in place of widest): frozen {want} ours {ours}")
            if spec["frozen_open_rows"] and old_rows not in frozen.get("--doc-override", []):
                problems.append(f"{spec['name']}: the frozen run has no open_rows={spec['frozen_open_rows']}")
            if ours.get("--doc-override", []).count(new_rows) != 1:
                problems.append(f"{spec['name']}: the command has no open_rows=cited_wide")
            offered = sorted(os.path.relpath(p, RUNS).replace("\\", "/") for p in frozen_imports)
            if draw["imports"][:len(offered)] != offered:
                problems.append(f"{spec['name']}: item 7's import list does not start with the frozen stage's offered "
                                "certificates, sorted by path")
            # the frozen record: one line, the same pickle, the bundle unchanged, and the import list's second part
            # equal to the certificates the stage wrote, sorted by path
            recs = frozen_record(spec["frozen"])
            if len(recs) != 1:
                problems.append(f"{spec['name']}: the frozen records.jsonl of {spec['frozen']} holds {len(recs)} lines")
            if recs:
                rec = recs[-1]
                if (rec.get("draw") or {}).get("task_sha256") != draw["pickle_sha256"]:
                    problems.append(f"{spec['name']}: the frozen record's draw is not item 7's pickle")
                check_bundle(rec, spec["name"], problems)
                part2 = draw["imports"][len(offered):]
                wrote = {norm(p) for p in ((rec.get("settings") or {}).get("documented") or {}).get("certificates")
                         or []}
                if {norm(f"{RUNS}/{r}") for r in part2} != wrote or part2 != sorted(part2):
                    problems.append(f"{spec['name']}: the second part of item 7's import list is not the certificates "
                                    f"{spec['frozen']} wrote, sorted by path")
            out = f"{RUNS}/{spec['folder']}"
            label = run_label(i, spec)
            argv = ([PYTHON, "-B", "-P", LABELLER] + spec["args"] + ["--import-certs"] +
                    [f"{RUNS}/{rel}" for rel in draw["imports"]] + ["--out", out, "--label", label])
            cmds.append((spec["name"], argv, spec["root"], f"{out}.stdout.log", "run", out))
            cmds.append((f"verify-{spec['name']}", None, spec["root"], f"{out}-verify.json", "verify", out))
        for spec in RECHECK_SPECS:
            certs = []
            for k in spec["draws"]:
                draw = lst["draws"][k]
                if draw["source_root"] != spec["root"]:
                    problems.append(f"{spec['name']}: {k}'s source root is {draw['source_root']}")
                for e in draw["recheck"]:
                    p = f"{RUNS}/{e['path']}"
                    if not os.path.isfile(p) or sha256_file(p) != e["sha256"]:
                        problems.append(f"{spec['name']}: certificate {p} missing or changed")
                    certs.append(p)
            out = f"{RUNS}/{spec['folder']}"
            label = recheck_label(spec)
            argv = ([PYTHON, "-B", "-P", LABELLER, "--recheck"] + certs +
                    ["--verify-root", spec["root"], "--doc-override", f"open_rows={spec['option']}",
                     "--recheck-bands", "0.5,0.05", "--trade-to", "none", "--out", out, "--label", label])
            cmds.append((spec["name"], argv, spec["root"], f"{out}.stdout.log", "recheck", out))
        n = sum(len(lst["draws"][k]["recheck"]) for s in RECHECK_SPECS[:2] for k in s["draws"])
        if n != 84:
            problems.append(f"item 7's recheck sets hold {n} certificates, not 84")
        for p in smoke_problems():
            problems.append(f"the smoke step has not ended cleanly: {p} (see cited.queue.log): ask the owner")

    if step == "report":
        cmds.append(("report", report_command(), ROOT_0BC, REPORT_OUTPUTS[2], "report", None))
        if "QUEUE DONE step runs" not in log_texts():
            problems.append("the runs step has not ended (no 'QUEUE DONE step runs' in cited.queue.log)")
        if not handled("report", texts):
            for p in REPORT_OUTPUTS[:2]:  # its stdout log is checked with every command's below
                if os.path.exists(p):
                    problems.append(f"report: {p} exists already (an earlier report is never overwritten)")

    out_cmds = []
    for name, argv, root, stdout, kind, out in cmds:
        passed = handled(name, texts)
        out_cmds.append((name, argv, root, stdout, kind, out, passed))
        if passed:
            continue
        if kind in ("run", "recheck") and os.path.exists(out):
            problems.append(f"{name}: output folder {out} exists already (a rerun needs an ask, a new folder and a new "
                            "dated addendum)")
        made = [stdout] + ([stderr_path(stdout)] if kind == "verify" else [])
        for p in made:
            if os.path.exists(p):
                problems.append(f"{name}: {p} exists already (it is never overwritten)")
        if argv and len(subprocess.list2cmdline(argv)) > MAX_CMDLINE:
            problems.append(f"{name}: command line longer than {MAX_CMDLINE} characters")
    return out_cmds, problems


def smoke_problems():
    """Why the smoke step has not ended cleanly ([] when it has): the smoke run and its verify both ended with exit
    code 0 (a smoke that wrote no certificate has no verify, so it does not pass), and the smoke's record and
    certificates carry the cited fields. The smoke's output is not a result of the cited reading (addendum 15), so the
    queue may read it."""
    texts = log_texts()
    out = []
    if "END rc=0 smoke" not in texts:
        out.append("the smoke run did not end with exit code 0")
    if "END rc=0 verify-smoke" not in texts:
        out.append("the smoke's verify did not run (no certificate written) or did not end with exit code 0")
    if out:
        return out
    folder = f"{RUNS}/{SMOKE['folder']}"
    try:
        with open(f"{folder}/records.jsonl", encoding="utf-8") as fh:
            recs = [json.loads(ln) for ln in fh if ln.strip()]
    except (OSError, ValueError) as e:
        return [f"the smoke's records.jsonl cannot be read ({type(e).__name__})"]
    if not recs:
        return ["the smoke wrote no record"]
    rec, cited = recs[-1], PKG_FILES["labeller_cited.json"]
    top = rec.get("documented") or {}
    sd = ((rec.get("settings") or {}).get("documented") or {}).get("documented") or {}
    cw = sd.get("cited_worlds")
    for what, ok in (("label", rec.get("label") == SMOKE_LABEL),
                     ("labeller.code_sha256", (rec.get("labeller") or {}).get("code_sha256") == PKG_FILES[
                         "labeller.py"]),
                     ("documented.cited_sha256", top.get("cited_sha256") == cited),
                     ("documented.open_rows", top.get("open_rows") == "cited_wide"),
                     ("settings.documented.documented.cited_sha256", sd.get("cited_sha256") == cited),
                     ("cited_worlds block", isinstance(cw, dict) and isinstance(cw.get("worlds"), list)
                      and cw.get("cited_sha256") == cited)):
        if not ok:
            out.append(f"the smoke record's {what} is not as expected")
    certs = sorted(glob.glob(f"{folder}/certs/**/*.json", recursive=True))
    if not certs:
        out.append("the smoke wrote no certificate")
    for p in certs:
        try:
            with open(p, encoding="utf-8") as fh:
                c = json.load(fh)
        except (OSError, ValueError) as e:
            out.append(f"the smoke certificate {os.path.basename(p)} cannot be read ({type(e).__name__})")
            continue
        if (c.get("hashes") or {}).get("cited_sha256") != cited \
                or ((c.get("documented") or {}).get("cited") or {}).get("option") != "cited_wide":
            out.append(f"the smoke certificate {os.path.basename(p)} lacks the cited file's hash or option")
    return out


def report_command():
    k = {s["key"]: s for s in RUN_SPECS}
    argv = [PYTHON, "-B", "-P", REPORT, "--note", NOTE, "--boxes", BOXES,
            "--cited-file", f"{PKG}/labeller_cited.json", "--documented-file", f"{PKG}/labeller_documented.json",
            "--families-file", f"{PKG}/labeller_families.json", "--submin-file", f"{PKG}/labeller_submin.json",
            "--item7", ITEM7, "--runs-root", RUNS,
            "--expect", f"code={PKG_FILES['labeller.py']}",
            "--expect", f"families={PKG_FILES['labeller_families.json']}",
            "--expect", f"documented={PKG_FILES['labeller_documented.json']}",
            "--expect", f"cited={PKG_FILES['labeller_cited.json']}", "--expect", f"note={NOTE_SHA256}",
            "--expect", f"boxes={BOXES_SHA256}", "--expect", f"submin={PKG_FILES['labeller_submin.json']}",
            "--expect", f"item7={ITEM7_SHA256}", "--expect", f"note_commit={NOTE_COMMIT}"]
    for i, (key, s) in enumerate(k.items(), 1):
        argv += ["--run", f"{key}={RUNS}/{s['folder']}", "--verify", f"{key}={RUNS}/{s['folder']}-verify.json",
                 "--frozen", f"{key}={RUNS}/{s['frozen']}", "--expect-label", f"{key}={run_label(i, s)}"]
    for s in RECHECK_SPECS:
        argv += ["--recheck", f"{s['option']}={RUNS}/{s['folder']}",
                 "--expect-label", f"{s['folder']}={recheck_label(s)}"]
    argv += ["--frozen-step0", f"{RUNS}/doconly-20261015-DA-step0-0bc", "--frozen-step0",
             f"{RUNS}/doconly-20261015-DA-step0-head",
             "--json-out", REPORT_OUTPUTS[1], "--out", REPORT_OUTPUTS[0]]
    return argv


def run_one(name, argv, root, stdout_path, kind, out):
    log_line(f"START {name}")
    if kind in ("run", "recheck"):
        os.makedirs(out)  # just before the command: a start failure leaves an empty folder (the preflight refused one)
    with open(stdout_path, "x", encoding="utf-8", newline="\n") as fh:
        rc = subprocess.call(argv, stdout=fh, stderr=subprocess.STDOUT, env=child_env(root), cwd=RUNS,
                             creationflags=subprocess.IDLE_PRIORITY_CLASS)
    log_line(f"END rc={rc} {name}")
    return rc


def verify_one(name, out, root, verify_path):
    certs = sorted(p.replace("\\", "/") for p in glob.glob(f"{out}/certs/**/*.json", recursive=True))
    if not certs:
        log_line(f"SKIP {name} (no certificate written)")
        return 0
    log_line(f"START {name} ({len(certs)} certificates)")
    with open(verify_path, "x", encoding="utf-8", newline="\n") as fh, \
            open(stderr_path(verify_path), "x", encoding="utf-8", newline="\n") as err:
        rc = subprocess.call(verify_argv(certs, root), stdout=fh, stderr=err, env=child_env(root), cwd=RUNS,
                             creationflags=subprocess.IDLE_PRIORITY_CLASS)
    log_line(f"END rc={rc} {name}")
    return rc


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--step", required=True, choices=["smoke", "runs", "report"])
    ap.add_argument("--dry-run", action="store_true", help="check every input and print every command; run nothing")
    ap.add_argument("--resume", action="store_true", help="pass over every command with a START, SKIP or PASS line "
                    "in cited.queue.log (a step cut off); never rerun one")
    a = ap.parse_args()
    cmds, problems = preflight(a.step, a.resume)
    for name, argv, root, stdout, kind, out, passed in cmds:
        if kind == "verify":
            shown = verify_argv([f"<every *.json under {out}/certs, sorted>"], root)
            dest = f"> {stdout}  2> {stderr_path(stdout)}"
        else:
            shown, dest = argv, f"> {stdout} (stderr too)"
        print(f"[{name}]" + (" (passed over: started before; --resume)" if passed else "")
              + f" PYTHONPATH={root}\n  " + subprocess.list2cmdline(shown) + f"\n  {dest}")
    if problems:
        print("\nNOT STARTED. Problems:")
        for p in problems:
            print("  - " + p)
        return 2
    if a.dry_run:
        print("\ndry run: every check passed; nothing was run")
        return 0
    try:
        fd = os.open(LOCK, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError:
        print(f"\nNOT STARTED: the lock file {LOCK} exists")
        return 2
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        fh.write(f"pid {os.getpid()}, step {a.step}, started {time.strftime('%Y-%m-%d %H:%M:%S')}\n")
    try:
        log_line(f"QUEUE START step {a.step}" + (" (--resume)" if a.resume else ""))
        for name, argv, root, stdout, kind, out, passed in cmds:
            if passed:
                log_line(f"PASS {name} (started before; --resume never reruns it)")
                continue
            try:
                if kind == "verify":
                    verify_one(name, out, root, stdout)
                else:
                    run_one(name, argv, root, stdout, kind, out)
            except Exception as e:  # noqa: BLE001 - a step that fails is logged, and the queue goes on
                try:
                    log_line(f"END error={type(e).__name__} {name}: {e}")
                except Exception:  # noqa: BLE001
                    pass
        log_line(f"QUEUE DONE step {a.step}")
    finally:
        try:
            os.remove(LOCK)
        except OSError:
            pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
