"""H3b: the full gate's verdict files, which e3_analyses.py assemble reads with --full (AMENDMENTS-H3B.md, amendment 1,
item 2; PREREG-H3B 7.4 items 3 and 7).

Standard library only. It reads H3a's full-gate job folders and writes two files; it runs nothing. The owner's session
runs it once, after the stage-1 cut-off (it refuses before it) and before the scored assemble (the predictions file,
section 1). Its files hold the full gate's verdicts, so it prints nothing that could show one. On success it prints
only the two files' names and their line count, which is always the number of full-gate k. It prints no digest and no
size: a file is one of at most 17^5 strings, so its SHA-256 would show the verdicts, and its size depends on them. On a
failure it prints one fixed line, never a k, a verdict or a value, and exits with 2: a refusal names the check that
failed, and an unexpected error, a stop or a bad command line has a line of its own. Nothing is written unless every
check passes, and a failure or a stop while writing tries to remove what the run wrote.

    write    --jobs JOBS-H3A-FULL.json --jobs-sha256 HEX
                       the full gate's jobs file (H3a amendment 2, item 3); its SHA-256 must equal the value passed.
                       Each job is named f-<version>-k<k, five digits>, and its command gives --stage full,
                       --version-src .../src-<version>, --subsample-sha256 (the value passed below), --out (the job
                       folder, an absolute path) and --k, each once.
             --subsample SUBSAMPLE-H3A.json --subsample-sha256 HEX
                       klists.py subsample's record; its SHA-256 must equal the value passed. Its 'full_gate_k' are the
                       k: the jobs must hold each of them exactly once at each version of outcomes.VERSIONS, and no
                       other job.
             --runner-out DIR  the runner's folder: each job's <name>/DONE.json must give the job's name and command
                       and say ok, with return code 0.
             --out-dir DIR     an existing folder; FULL-<version>.jsonl is written there for each version, and
                       neither file may exist before.
                       Every option is given once and in full.
    selftest [--tmp DIR]  fake folders only (development k).

Each job folder must hold e3_gate_run.py's DONE.json and summary.json, with the summary's 'stage' 'full' and its 'k'
and 'version' those of the job. A line is {"k", "as_built", "corrected"}, the two verdicts as e3_gate_run.py wrote
them in result.verdicts: accept, reject, "no verdict (cap)" (which e3_analyses._full_verdict reads as cap) or
undecided. A job whose result is "no clean draw" has no verdicts: both are null, and its line adds "status":
"no clean draw" (e3_analyses reads only k and the two verdicts, so analysis 7 shows such a draw as pending, and
analysis 3 still counts it among the full-gate draws). Any other result stops the script. The lines of a file are in
full_gate_k order.
"""

from __future__ import annotations

import argparse
import contextlib
import datetime as dt
import hashlib
import importlib.util
import io
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))


def _load(name: str):
    spec = importlib.util.spec_from_file_location(f"h3b_{name}", os.path.join(HERE, f"{name}.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


OC = _load("outcomes")

# PREREG-H3B 11.2 item 1, moved earlier by AMENDMENTS-H3B.md amendment 2 item 11
CUT_OFF = dt.datetime(2026, 10, 29, 12, 0, tzinfo=dt.UTC)
VERDICTS = ("accept", "reject", "no verdict (cap)", "undecided")  # e3_gate_run.py (c009b9e): validate, CAP, corrected
NO_CLEAN_DRAW = "no clean draw"  # e3_gate_run.py work(): a draw with no clean task has no verdicts
FAILED = "full_verdicts: failed (an unexpected error; nothing is shown)"
STOPPED = "full_verdicts: stopped (nothing is shown)"
LEFT = "full_verdicts: failed, and a file this run wrote may be left in --out-dir (nothing is shown)"
COMMAND_LINE = "full_verdicts: refused (the command line; nothing was read)"
RETRY = (50, 0.1)  # tries and seconds between them, for a file another process holds open (Windows)


class Refused(Exception):
    """A failed check. Its message is fixed text: never a k, a verdict or a value."""


class Left(Exception):
    """A failure while writing whose clean-up could not remove a file this run wrote."""


def _retry(fn, *args):
    """fn(*args), tried again for a while on PermissionError: on Windows a rename or a remove fails while another
    process (a virus scanner, the indexer) has the file open."""
    tries, wait = RETRY
    for i in range(tries):
        try:
            return fn(*args)
        except PermissionError:
            if i == tries - 1:
                raise
            time.sleep(wait)


def _sha_json(path: str, want: str, what: str):
    try:
        with open(path, "rb") as fh:
            raw = fh.read()
    except OSError:
        raise Refused(f"the {what} file cannot be read") from None
    if hashlib.sha256(raw).hexdigest() != str(want or "").lower():
        raise Refused(f"the {what} file's SHA-256 is not the value passed")
    try:
        return json.loads(raw)
    except ValueError:
        raise Refused(f"the {what} file is not JSON") from None


def _read_json(path: str, what: str):
    try:
        with open(path, encoding="utf-8") as fh:
            obj = json.load(fh)
    except (OSError, ValueError):
        raise Refused(f"a job's {what} is missing or not JSON") from None
    if not isinstance(obj, dict):
        raise Refused(f"a job's {what} is not a JSON object")
    return obj


def _opt(cmd: list, flag: str):
    if cmd.count(flag) != 1 or cmd.index(flag) + 1 >= len(cmd):
        raise Refused(f"a job's command does not give {flag} once")
    return cmd[cmd.index(flag) + 1]


def read_jobs(jobs: list, full_gate_k: list, subsample_sha256: str) -> list:
    """The jobs as (version, k, folder, name, cmd), checked against the full-gate k list."""
    if not isinstance(jobs, list) or not full_gate_k or len(set(full_gate_k)) != len(full_gate_k):
        raise Refused("the jobs file is not a list, or the subsample's full-gate k are empty or repeated")
    out, seen = [], set()
    for j in jobs:
        if not isinstance(j, dict) or not isinstance(j.get("cmd"), list):
            raise Refused("a job is not a name and a command")
        name, cmd = j.get("name"), j["cmd"]
        if _opt(cmd, "--stage") != "full":
            raise Refused("a job is not a full-gate job")
        if str(_opt(cmd, "--subsample-sha256")).lower() != str(subsample_sha256).lower():
            raise Refused("a job's --subsample-sha256 is not the value passed")
        version = os.path.basename(os.path.normpath(_opt(cmd, "--version-src")))
        version = version[4:] if version.startswith("src-") else None
        try:
            k = int(_opt(cmd, "--k"))
        except ValueError:
            raise Refused("a job's --k is not a number") from None
        if version not in OC.VERSIONS:
            raise Refused("a job's version is not one of the two E3 versions")
        if name != f"f-{version}-k{k:05d}":
            raise Refused("a job's name does not match its version and k")
        if k not in full_gate_k:
            raise Refused("a job's k is not a full-gate k")
        if (version, k) in seen:
            raise Refused("two jobs for one version and k")
        folder = _opt(cmd, "--out")
        if not os.path.isabs(folder):
            raise Refused("a job's --out is not an absolute path")
        seen.add((version, k))
        out.append((version, k, folder, name, cmd))
    if seen != {(v, k) for v in OC.VERSIONS for k in full_gate_k}:
        raise Refused("the jobs do not hold every full-gate k at both versions")
    return out


def check_job(version: str, k: int, folder: str, name: str, cmd: list, runner_out: str) -> dict:
    """A job's identity checks; returns its summary. Nothing under the summary's 'result' is read here."""
    done = _read_json(os.path.join(runner_out, name, "DONE.json"), "runner DONE.json")
    if done.get("name") != name:
        raise Refused("a job's runner DONE.json names another job")
    if done.get("cmd") != cmd:
        raise Refused("a job's runner DONE.json is not for that job's command")
    if done.get("ok") is not True or type(done.get("returncode")) is not int or done["returncode"] != 0:
        raise Refused("a job's runner DONE.json does not say ok with return code 0")
    if not os.path.isfile(os.path.join(folder, "DONE.json")):
        raise Refused("a job folder has no DONE.json")
    s = _read_json(os.path.join(folder, "summary.json"), "summary.json")
    if s.get("stage") != "full" or s.get("k") != k or s.get("version") != version:
        raise Refused("a job's summary.json is not that job's full gate (stage, k or version)")
    return s


def verdict_line(k: int, s: dict) -> dict:
    res = s.get("result")
    if not isinstance(res, dict):
        raise Refused("a job's summary.json has no result")
    if "verdicts" not in res:
        if res.get("verdict") != NO_CLEAN_DRAW:
            raise Refused("a job's result has no verdicts and is not a no-clean-draw result")
        return {"k": k, "as_built": None, "corrected": None, "status": NO_CLEAN_DRAW}
    v = res["verdicts"]
    if not isinstance(v, dict) or v.get("as_built") not in VERDICTS or v.get("corrected") not in VERDICTS:
        raise Refused("a job's verdict is outside the known set")
    return {"k": k, "as_built": v["as_built"], "corrected": v["corrected"]}


def build(jobs: list, sub: dict, subsample_sha256: str, runner_out: str) -> dict:
    """{version: [line, ...]} in full_gate_k order."""
    fgk = [int(k) for k in sub.get("full_gate_k") or []]
    rows = {(v, k): verdict_line(k, check_job(v, k, folder, name, cmd, runner_out))
            for v, k, folder, name, cmd in read_jobs(jobs, fgk, subsample_sha256)}
    return {v: [rows[(v, k)] for k in fgk] for v in OC.VERSIONS}


def write(a, now: dt.datetime) -> str:
    if now < CUT_OFF:
        raise Refused("it is before the cut-off, 2026-10-29T12:00:00Z")
    jobs = _sha_json(a.jobs, a.jobs_sha256, "jobs")
    sub = _sha_json(a.subsample, a.subsample_sha256, "subsample")
    if not isinstance(sub, dict) or sub.get("status") != "ok" or not isinstance(sub.get("sub"), list) \
            or any(k not in sub["sub"] for k in sub.get("full_gate_k") or []):
        raise Refused("the subsample file is not a complete record, or a full-gate k is outside it")
    if not os.path.isdir(a.out_dir):
        raise Refused("--out-dir is not an existing folder")
    paths = {v: os.path.join(a.out_dir, f"FULL-{v}.jsonl") for v in OC.VERSIONS}
    if any(os.path.exists(p) or os.path.exists(p + ".tmp") for p in paths.values()):
        raise Refused("an output file exists already: nothing is overwritten")
    lines = build(jobs, sub, a.subsample_sha256, a.runner_out)
    data = {v: "".join(json.dumps(r, sort_keys=True) + "\n" for r in lines[v]).encode("utf-8") for v in OC.VERSIONS}
    made = []  # every file this run created, removed again if the run does not finish
    try:
        for v in OC.VERSIONS:
            with open(paths[v] + ".tmp", "xb") as fh:  # x: only a file this run creates
                made.append(paths[v] + ".tmp")
                fh.write(data[v])
        for v in OC.VERSIONS:
            _retry(os.rename, paths[v] + ".tmp", paths[v])  # the check above: no file of that name exists
            made[made.index(paths[v] + ".tmp")] = paths[v]
    except BaseException:
        try:
            for p in made:
                with contextlib.suppress(OSError):
                    _retry(os.remove, p)
        finally:  # a second stop or another error in the clean-up still comes here; no such name existed before
            if any(os.path.exists(p + t) for p in paths.values() for t in ("", ".tmp")):
                raise Left() from None
        raise
    n = {len(lines[v]) for v in OC.VERSIONS}
    return f"full_verdicts: wrote FULL-{OC.VERSIONS[0]}.jsonl and FULL-{OC.VERSIONS[1]}.jsonl, {n.pop()} lines each"


# ----------------------------------------------------------------------------------------------------- selftest

_CHILD = ("import builtins, importlib.util, os, sys, datetime as dt\n"
          "path, now, fault, args = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4:]\n"
          "spec = importlib.util.spec_from_file_location('fv', path)\n"
          "fv = importlib.util.module_from_spec(spec)\n"
          "spec.loader.exec_module(fv)\n"
          "kind, _, how = fault.partition(':')\n"
          "if kind == 'rename':  # how the rename fails, at which call, and whether every remove is held\n"
          "    exc, at, held = how.split(',')\n"
          "    exc = {'held': PermissionError, 'error': OSError, 'stop': KeyboardInterrupt}[exc]\n"
          "    fv.RETRY, real_rename, real_remove, calls = (3, 0.0), os.rename, os.remove, []\n"
          "    def rename(src, dst):\n"
          "        calls.append(src)\n"
          "        if len(calls) == int(at):\n"
          "            raise exc()\n"
          "        real_rename(src, dst)\n"
          "    def remove(p):\n"
          "        if held == '1':\n"
          "            raise PermissionError()\n"
          "        real_remove(p)\n"
          "    os.rename, os.remove = rename, remove\n"
          "elif kind == 'open':  # the nth open() of a path under a prefix is a stop\n"
          "    prefix, nth = how.rsplit(',', 1)\n"
          "    real_open, seen = builtins.open, []\n"
          "    def stop_open(p, *a, **kw):\n"
          "        if str(p).replace(chr(92), '/').startswith(prefix):\n"
          "            seen.append(p)\n"
          "            if len(seen) == int(nth):\n"
          "                raise KeyboardInterrupt\n"
          "        return real_open(p, *a, **kw)\n"
          "    builtins.open = stop_open\n"
          "sys.exit(fv.main(args, _now=dt.datetime.fromisoformat(now)))\n")


def selftest(tmp=None) -> int:
    import shutil
    import subprocess
    import tempfile

    EA = _load("e3_analyses")
    base = os.path.abspath(tmp) if tmp else tempfile.mkdtemp(prefix="full-verdicts-selftest-")
    d = os.path.join(base, "fv")
    if os.path.exists(d):
        shutil.rmtree(d)
    fails = []
    OLD, NEW = OC.VERSIONS
    AFTER, BEFORE = CUT_OFF + dt.timedelta(hours=1), CUT_OFF - dt.timedelta(seconds=1)

    def check(cond, what):
        if not cond:
            fails.append(what)

    def wj(path, obj):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(obj, fh)
        return path

    def wb(path, raw):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as fh:
            fh.write(raw)
        return path

    def rj(path):
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)

    def sha(path):
        with open(path, "rb") as fh:
            return hashlib.sha256(fh.read()).hexdigest()

    # development k only, shaped like SUBSAMPLE-H3A: neither list is sorted, full_gate_k skips a subsample k, and the
    # jobs below come k by k in reverse full_gate_k order, so full_gate_k order, sorted order and jobs order differ.
    # (The five-digit names are checked on the real jobs only: development k always have five digits.)
    sub_k = [11006, 11000, 11003, 11002, 11008, 11010, 11016]
    fgk = [11006, 11000, 11002, 11008, 11010]
    # by version and k, and different at the two versions, so that a line in the other version's file is seen
    verdicts = {(OLD, 11006): ("accept", "undecided"), (NEW, 11006): ("undecided", "reject"),
                (OLD, 11000): ("accept", "accept"), (NEW, 11000): ("reject", "reject"),
                (OLD, 11002): ("reject", "accept"), (NEW, 11002): ("no verdict (cap)", "accept"),
                (OLD, 11008): None, (NEW, 11008): ("accept", "reject"),  # None: no clean draw, at one version only
                (OLD, 11010): ("no verdict (cap)",) * 2, (NEW, 11010): ("reject", "no verdict (cap)")}
    good_line = "full_verdicts: wrote FULL-0bc65c2.jsonl and FULL-6613304.jsonl, 5 lines each\n"
    both = ["FULL-0bc65c2.jsonl", "FULL-6613304.jsonl"]

    def runner_done(root, v, k):
        return os.path.join(root, "runner", f"f-{v}-k{k:05d}", "DONE.json")

    def make(root, sub_obj=None, jobs_edit=None, folder_edit=None):
        if os.path.exists(root):
            shutil.rmtree(root)
        sp = wj(os.path.join(root, "SUBSAMPLE.json"),
                sub_obj or {"status": "ok", "sub": sub_k, "full_gate_k": fgk})
        ssha = sha(sp)
        jobs = []
        for k in reversed(fgk):
            for v in OC.VERSIONS:
                name, folder = f"f-{v}-k{k:05d}", os.path.join(root, "full", v, f"k{k:05d}")
                cmd = ["python", "-P", "research/e3_gate_run.py", "--stage", "full", "--version-src",
                       f"D:/x/census/src-{v}", "--subsample-sha256", ssha, "--out", folder, "--k", str(k)]
                jobs.append({"name": name, "cmd": cmd})
                wj(runner_done(root, v, k), {"name": name, "ok": True, "returncode": 0, "cmd": cmd})
                wj(os.path.join(folder, "DONE.json"), {"ended_utc": "t"})
                vd = verdicts[(v, k)]
                res = ({"stage": "full", "verdict": NO_CLEAN_DRAW, "redraws": []} if vd is None else
                       {"stage": "full", "verdict": vd[0], "verdicts": {"as_built": vd[0], "corrected": vd[1]}})
                summ = {"stage": "full", "k": k, "version": v, "result": res}
                if folder_edit:
                    folder_edit(root, v, k, folder, summ)
                wj(os.path.join(folder, "summary.json"), summ)
        if jobs_edit:
            jobs = jobs_edit(jobs)
        jp = wj(os.path.join(root, "JOBS.json"), jobs)
        os.makedirs(os.path.join(root, "out"), exist_ok=True)
        return ["write", "--jobs", jp, "--jobs-sha256", sha(jp), "--subsample", sp, "--subsample-sha256", ssha,
                "--runner-out", os.path.join(root, "runner"), "--out-dir", os.path.join(root, "out")]

    def proc(argv, now=AFTER, fault="none"):
        """As a separate process, so that a write to the process's own streams is seen: (exit code, stdout,
        stderr). ``fault`` makes a rename or an open() fail inside it (see _CHILD)."""
        p = subprocess.run([sys.executable, "-I", "-B", "-c", _CHILD, os.path.abspath(__file__), now.isoformat(),
                            fault] + argv, capture_output=True, text=True)
        return p.returncode, p.stdout, p.stderr

    def out_dir_of(argv):
        od = argv[argv.index("--out-dir") + 1]
        return sorted(os.listdir(od)) if os.path.isdir(od) else []

    # 1. the good case, at the cut-off itself: both files, in full_gate_k order, read by e3_analyses as written
    argv = make(os.path.join(d, "good"))
    check(proc(argv, CUT_OFF) == (0, good_line, ""), "good: exit 0 and only the fixed line, with no digest and no size")
    od = argv[-1]
    check(out_dir_of(argv) == both, "good: exactly the two files")
    for v in OC.VERSIONS:
        fp = os.path.join(od, f"FULL-{v}.jsonl")
        if not os.path.isfile(fp):
            check(False, f"good: {v} file written")
            continue
        rows = OC.read_jsonl(fp)
        check([r["k"] for r in rows] == fgk, f"good: {v} lines in full_gate_k order")
        for r in rows:
            vd = verdicts[(v, r["k"])]
            check((r["as_built"], r["corrected"]) == ((None, None) if vd is None else vd),
                  f"good: {v} k{r['k']} that version's verdicts as written, as_built first")
            check(set(r) == ({"k", "as_built", "corrected", "status"} if vd is None else {"k", "as_built", "corrected"})
                  and (r.get("status") == NO_CLEAN_DRAW) == (vd is None), f"good: {v} k{r['k']} keys and status")
            try:
                got = (EA._full_verdict(r["as_built"]), EA._full_verdict(r["corrected"]))
            except ValueError:
                got = "refused"
            check(got == ((None, None) if vd is None else tuple("cap" if "cap" in x else x for x in vd)),
                  f"good: {v} k{r['k']} read by e3_analyses._full_verdict")
    check(proc(argv) == (2, "full_verdicts: refused (an output file exists already: nothing is overwritten)\n", ""),
          "good: a second run overwrites nothing")
    if out_dir_of(argv) == both:  # e3_analyses.assemble takes the files as --full (scope rows for the fake subsample)
        sub = EA.read_subsample(argv[argv.index("--subsample") + 1], argv[argv.index("--subsample-sha256") + 1])
        scope = [{"k": k, "status": "ok", "archetype": "station", "control": None, "drive": None, "attempt": 0}
                 for k in sub_k]
        rows = EA.assemble(sub, scope, full={v: [os.path.join(od, f"FULL-{v}.jsonl")] for v in OC.VERSIONS})
        check(sum(1 for r in rows if r["full"] is not None) == 2 * len(fgk), "good: assemble reads every line")

    # 2. refusals: one fixed line, no k and no verdict, nothing written
    def set_arg(flag, val):
        def edit(a):
            a[a.index(flag) + 1] = val(a[a.index(flag) + 1])
            return a
        return edit

    def raw_file(flag, raw):
        def edit(a):
            p = wb(os.path.join(os.path.dirname(a[a.index("--jobs") + 1]), "raw-" + flag.strip("-")), raw)
            a[a.index(flag) + 1] = p
            a[a.index(flag + "-sha256") + 1] = hashlib.sha256(raw).hexdigest()
            return a
        return edit

    def at(v0, k0, f):
        def edit(root, v, k, folder, summ):
            if (v, k) == (v0, k0):
                f(root, v, k, folder, summ)
        return edit

    def runner(obj):
        return lambda root, v, k, folder, summ: (wj(runner_done(root, v, k), obj) if not isinstance(obj, bytes)
                                                 else wb(runner_done(root, v, k), obj))

    def runner_set(**kw):
        return lambda root, v, k, folder, summ: wj(runner_done(root, v, k), dict(rj(runner_done(root, v, k)), **kw))

    def tmp_left(a):
        wb(os.path.join(a[-1], "FULL-6613304.jsonl.tmp"), b"")
        return a

    def summ_set(key, val):
        return lambda root, v, k, folder, summ: summ.__setitem__(key, val)

    def verdict_set(key, val):
        return lambda root, v, k, folder, summ: summ["result"]["verdicts"].__setitem__(key, val)

    def cmd_edit(i0, f):
        return lambda j: [dict(x, cmd=f(list(x["cmd"]))) if i == i0 else x for i, x in enumerate(j)]

    def swap(flag, val):
        return lambda c: [val if n and c[n - 1] == flag else t for n, t in enumerate(c)]

    def done_of(name, **kw):
        return dict({"name": name, "ok": True, "returncode": 0, "cmd": None}, **kw)

    refusals = [
        ("it is before the cut-off, 2026-10-29T12:00:00Z", {}, None, BEFORE),
        ("the jobs file's SHA-256 is not the value passed", {}, set_arg("--jobs-sha256", lambda x: "0" * 64), AFTER),
        ("the subsample file's SHA-256 is not the value passed", {}, set_arg("--subsample-sha256", lambda x: "0" * 64),
         AFTER),
        ("the jobs file cannot be read", {}, set_arg("--jobs", lambda x: x + ".missing"), AFTER),
        ("the jobs file is not JSON", {}, raw_file("--jobs", b"[{"), AFTER),
        ("the subsample file is not JSON", {}, raw_file("--subsample", b"\xff"), AFTER),
        ("the subsample file is not a complete record, or a full-gate k is outside it", {},
         raw_file("--subsample", b"[]"), AFTER),
        ("--out-dir is not an existing folder", {}, set_arg("--out-dir", lambda x: x + "-missing"), AFTER),
        ("an output file exists already: nothing is overwritten", {}, tmp_left, AFTER),
        ("the subsample file is not a complete record, or a full-gate k is outside it",
         dict(sub_obj={"status": "incomplete", "sub": sub_k, "full_gate_k": fgk}), None, AFTER),
        ("the subsample file is not a complete record, or a full-gate k is outside it",
         dict(sub_obj={"status": "ok", "sub": sub_k[1:], "full_gate_k": fgk}), None, AFTER),
        ("the jobs file is not a list, or the subsample's full-gate k are empty or repeated",
         dict(jobs_edit=lambda j: {"jobs": j}), None, AFTER),
        ("the jobs file is not a list, or the subsample's full-gate k are empty or repeated",
         dict(sub_obj={"status": "ok", "sub": sub_k, "full_gate_k": fgk + fgk[:1]}), None, AFTER),
        ("a job is not a name and a command", dict(jobs_edit=lambda j: j[:2] + [j[2]["cmd"]] + j[3:]), None, AFTER),
        ("a job's k is not a full-gate k", dict(sub_obj={"status": "ok", "sub": sub_k, "full_gate_k": fgk[1:]}), None,
         AFTER),
        ("the jobs do not hold every full-gate k at both versions", dict(jobs_edit=lambda j: j[:-1]), None, AFTER),
        ("two jobs for one version and k", dict(jobs_edit=lambda j: j + j[:1]), None, AFTER),
        ("a job's name does not match its version and k",
         dict(jobs_edit=lambda j: [dict(x, name=x["name"] + "x") if i == 3 else x for i, x in enumerate(j)]), None,
         AFTER),
        ("a job is not a full-gate job", dict(jobs_edit=cmd_edit(0, swap("--stage", "screen"))), None, AFTER),
        ("a job's --subsample-sha256 is not the value passed",
         dict(jobs_edit=cmd_edit(2, swap("--subsample-sha256", "1" * 64))), None, AFTER),
        ("a job's command does not give --subsample-sha256 once",
         dict(jobs_edit=cmd_edit(2, lambda c: c + ["--subsample-sha256", c[c.index("--subsample-sha256") + 1]])),
         None, AFTER),
        ("a job's command does not give --k once", dict(jobs_edit=cmd_edit(1, lambda c: c[:-2])), None, AFTER),
        ("a job's command does not give --k once", dict(jobs_edit=cmd_edit(1, lambda c: c[:-1])), None, AFTER),
        ("a job's --k is not a number", dict(jobs_edit=cmd_edit(5, swap("--k", "x"))), None, AFTER),
        ("a job's version is not one of the two E3 versions",
         dict(jobs_edit=cmd_edit(6, swap("--version-src", "D:/x/census/src-d877b26"))), None, AFTER),
        ("a job's --out is not an absolute path", dict(jobs_edit=cmd_edit(7, swap("--out", "full/k"))), None, AFTER),
        ("a job's runner DONE.json does not say ok with return code 0",
         dict(folder_edit=at(NEW, 11002, runner_set(returncode=1))), None, AFTER),
        ("a job's runner DONE.json does not say ok with return code 0",
         dict(folder_edit=at(OLD, 11008, runner_set(ok=False))), None, AFTER),
        ("a job's runner DONE.json does not say ok with return code 0",
         dict(folder_edit=at(OLD, 11010, runner_set(returncode=False))), None, AFTER),
        ("a job's runner DONE.json names another job",
         dict(folder_edit=at(OLD, 11000, runner(done_of("f-0bc65c2-k11002")))), None, AFTER),
        ("a job's runner DONE.json is not for that job's command",
         dict(folder_edit=at(OLD, 11000, runner(done_of("f-0bc65c2-k11000")))), None, AFTER),
        ("a job's runner DONE.json is missing or not JSON",
         dict(folder_edit=at(NEW, 11010, lambda root, v, k, folder, summ: os.remove(runner_done(root, v, k)))), None,
         AFTER),
        ("a job's runner DONE.json is missing or not JSON", dict(folder_edit=at(NEW, 11006, runner(b"{"))), None,
         AFTER),
        ("a job's runner DONE.json is not a JSON object", dict(folder_edit=at(OLD, 11006, runner([1, 2]))), None,
         AFTER),
        ("a job folder has no DONE.json",
         dict(folder_edit=at(OLD, 11006,
                             lambda root, v, k, folder, summ: os.remove(os.path.join(folder, "DONE.json")))),
         None, AFTER),
        ("a job's summary.json is not that job's full gate (stage, k or version)",
         dict(folder_edit=at(OLD, 11000, summ_set("k", 11002))), None, AFTER),
        ("a job's summary.json is not that job's full gate (stage, k or version)",
         dict(folder_edit=at(NEW, 11010, summ_set("version", OLD))), None, AFTER),
        ("a job's summary.json is not that job's full gate (stage, k or version)",
         dict(folder_edit=at(NEW, 11000, summ_set("stage", "screen"))), None, AFTER),
        ("a job's summary.json has no result", dict(folder_edit=at(NEW, 11006, summ_set("result", "accept"))), None,
         AFTER),
        ("a job's verdict is outside the known set",
         dict(folder_edit=at(NEW, 11006, verdict_set("corrected", "maybe"))), None, AFTER),
        ("a job's verdict is outside the known set",
         dict(folder_edit=at(OLD, 11002, verdict_set("as_built", None))), None, AFTER),
        ("a job's result has no verdicts and is not a no-clean-draw result",
         dict(folder_edit=at(OLD, 11002, lambda root, v, k, folder, summ: summ["result"].pop("verdicts"))), None,
         AFTER),
    ]
    for i, (msg, kw, edit_argv, now) in enumerate(refusals):
        argv = make(os.path.join(d, f"refuse{i:02d}"), **kw)
        if edit_argv:
            argv = edit_argv(argv)
        check(proc(argv, now) == (2, f"full_verdicts: refused ({msg})\n", ""), f"refusal {i}: {msg}")
        check(out_dir_of(argv) == (["FULL-6613304.jsonl.tmp"] if edit_argv is tmp_left else []),
              f"refusal {i}: nothing written")

    # 3. a bad command line, and errors with no fixed check: their own fixed line only
    argv = make(os.path.join(d, "cl"))
    bad = [argv[:-2], argv[:1] + ["-h"] + argv[1:], [("--out" if t == "--out-dir" else t) for t in argv],
           argv + ["--jobs", argv[2]], argv + ["--extra"]]
    for i, a in enumerate(bad):
        check(proc(a) == (2, COMMAND_LINE + "\n", ""), f"command line {i}: the fixed line only")
    check(out_dir_of(argv) == [], "command line: nothing written")
    errors = [
        ("a full-gate k that is not a number", dict(sub_obj={"status": "ok", "sub": sub_k + ["x11000"],
                                                             "full_gate_k": fgk + ["x11000"]})),
        ("a job folder that is not a path", dict(jobs_edit=cmd_edit(4, swap("--out", None)))),
    ]
    for i, (what, kw) in enumerate(errors):
        argv = make(os.path.join(d, f"error{i:02d}"), **kw)
        check(proc(argv) == (2, FAILED + "\n", ""), f"error {i}: {what}: the fixed line only")
        check(out_dir_of(argv) == [], f"error {i}: nothing written")

    # 4. stops while reading, and faults while writing: a held file is retried; a failure or a stop removes what the
    # run wrote, or says that it could not
    faults = [("a stop at the jobs file", lambda a: f"open:{a[2].replace(os.sep, '/')},1", 2, STOPPED, []),
              ("a stop at a runner DONE.json", lambda a: f"open:{a[-3].replace(os.sep, '/')},3", 2, STOPPED, []),
              ("a stop at a summary.json",
               lambda a: f"open:{os.path.join(os.path.dirname(a[2]), 'full').replace(os.sep, '/')},4", 2, STOPPED,
               []),
              ("a rename held once, then free", lambda a: "rename:held,1,0", 0, good_line.strip(), both),
              ("an error at the second rename", lambda a: "rename:error,2,0", 2, FAILED, []),
              ("a stop at the second rename", lambda a: "rename:stop,2,0", 2, STOPPED, []),
              ("an error, with the clean-up held", lambda a: "rename:error,2,1", 2, LEFT,
               ["FULL-0bc65c2.jsonl", "FULL-6613304.jsonl.tmp"])]
    for i, (what, fault, want_rc, want_line, want_left) in enumerate(faults):
        argv = make(os.path.join(d, f"fault{i}"))
        check(proc(argv, AFTER, fault(argv)) == (want_rc, want_line + "\n", ""), f"fault {i} ({what}): the fixed line")
        check(out_dir_of(argv) == want_left, f"fault {i} ({what}): the files left")

    if not tmp:
        shutil.rmtree(base, ignore_errors=True)
    if fails:
        print(f"full_verdicts selftest: FAIL ({len(fails)})")
        for f in fails:
            print("  -", f)
        return 1
    print(f"full_verdicts selftest: OK (the good case, read back by e3_analyses; {len(refusals)} refusals, "
          f"{len(bad)} bad command lines, {len(errors)} unexpected errors and {len(faults)} stops and faults, each run "
          "as a process; fake folders, development k only)")
    return 0


# ---------------------------------------------------------------------------------------------------------- CLI


def main(argv=None, _now=None) -> int:
    """``_now`` (the selftest only; not on the command line): the time the cut-off check reads."""
    args = sys.argv[1:] if argv is None else list(argv)
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter,
                                 allow_abbrev=False)
    sp = ap.add_subparsers(dest="cmd", required=True)
    a = sp.add_parser("write", add_help=False, allow_abbrev=False)
    a.add_argument("--jobs", required=True)
    a.add_argument("--jobs-sha256", required=True)
    a.add_argument("--subsample", required=True)
    a.add_argument("--subsample-sha256", required=True)
    a.add_argument("--runner-out", required=True)
    a.add_argument("--out-dir", required=True)
    a = sp.add_parser("selftest", allow_abbrev=False)
    a.add_argument("--tmp", default=None)
    flags = [t.split("=", 1)[0] for t in args if t.startswith("--")]
    try:
        if len(flags) != len(set(flags)):
            raise SystemExit(2)
        with contextlib.redirect_stderr(io.StringIO()):
            a = ap.parse_args(args)
    except SystemExit as e:
        if e.code in (0, None):
            raise  # the top-level -h
        print(COMMAND_LINE)
        return 2
    if a.cmd == "selftest":
        return selftest(a.tmp)
    try:
        print(write(a, _now or dt.datetime.now(dt.UTC)))
    except Refused as e:
        print(f"full_verdicts: refused ({e})")
        return 2
    except Left:
        print(LEFT)
        return 2
    except KeyboardInterrupt:
        print(STOPPED)
        return 2
    except Exception:  # noqa: BLE001 - any other error: no message, since one could name a k or a value
        print(FAILED)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
