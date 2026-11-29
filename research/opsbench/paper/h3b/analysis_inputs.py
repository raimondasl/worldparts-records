"""H3b: the E3 and E4 input files that no frozen tool writes (AMENDMENTS-H3B.md, amendment 2, item 5).

Standard library only. It reads H3a's finished screen and census X jobs, and H3b's E4 walk, and writes files in the
layouts that e3_analyses.py assemble and e4_analysis.py analyse read; it runs nothing. The owner's session runs each
command once, after the stage-1 cut-off (it refuses before it), through after_cutoff.py run. Its files hold results
(screen verdicts, census X findings), so it prints nothing that could show one. On success it prints one fixed line
naming the files it wrote, with no count, digest or size: how many rows a file holds would show how many draws had no
clean draw. On a failure it prints one fixed line, never a k, a verdict or a value, and exits with 2: a refusal names
the check that failed, and an unexpected error, a stop and a bad command line each have a line of their own. Nothing
is written unless every check passes, and a failure or a stop while writing tries to remove what the run wrote.

    e3-screens   SCREENS-<version>.jsonl for each version: one row {"k", "accepted", "rejections", "fitcheck_proxy":
                 null} per E3 draw whose screen gave a verdict, from H3a's screen job's summary.json (e3_gate_run.py
                 --stage screen: result.accepted, result.verdict, result.screen_rejections). A screen whose result is
                 "no clean draw" gives no row, so that draw's z is unknown (PREREG-H3B 7.1 item 5). fitcheck_proxy is
                 null: computing it would mean unpickling the screen's checkpoint, and no E3 analysis or cell reads it.
    e3-census    PAIRING-<version>.jsonl for each version: the census pairing lines of the E3 draws (census_x.py run's
                 pairing.jsonl in each census X job folder), a resumed draw's identical repeated line kept once; and
                 census-view/<version>/F3_G-ind/k<k, five digits>/a<attempt>/census.json, a byte copy of each draw's
                 census.json in the layout xweights.scan_root reads. A k folder that does not exist must have a "no
                 clean draw" line in its job's timing.jsonl, and gets no copy.
        Both E3 commands take:
             --jobs JOBS-H3A.json --jobs-sha256 HEX               H3a's sealed jobs file (subsample and template jobs)
             --repl-jobs JOBS-H3A-REPL.json --repl-jobs-sha256 HEX  the replacement runner's jobs file
             --subsample SUBSAMPLE-H3A.json --subsample-sha256 HEX
             --subsample-ext SUBSAMPLE-EXT.json --subsample-ext-sha256 HEX   the replacements' subsample record
             --replacements REPLACEMENTS-E3.json --replacements-sha256 HEX   {"replacements": [{"k", "replaces"}]}
             --runner-out DIR       the sealed runner's folder, <sealed root>/runner (JOBS-H3A.json's jobs)
             --repl-runner-out DIR  the replacement runner's folder (JOBS-H3A-REPL.json's jobs)
             --out-dir DIR          an existing folder, holding none of the command's outputs
        Every SHA-256 must equal the file's. The E3 draws are the 37 k (the subsample, then the replacements, each in
        its file's order) at both versions of outcomes.VERSIONS. Each draw has exactly one screen job, named
        s-<version>-k<k, five digits>, in JOBS-H3A.json for a subsample k and in JOBS-H3A-REPL.json for a
        replacement, with --stage screen, its --k, --version-src .../src-<version>, its own file's subsample SHA-256
        and --out <sealed root>/screen/<version>/k<k, five digits>. Each lies in exactly one census X job of its
        version (named x-<version>-F3_G-ind-..., with --cells F3/G-ind and --out <sealed root>/x/<version>/<name>).
        Each job used has a runner DONE.json (in the runner folder of its jobs file) that gives the job's name and
        command and says ok, with return code 0.
    e4-frame --walk E4-WALK.json --klists-sha256 HEX --out-dir DIR
                 E4-FRAME.jsonl: one line per row of e4_scope.py walk --json's table (block E4, the k list's SHA-256
                 the value passed, positions 1, 2, ... with no gap), with position, k, status, attempt, archetype,
                 control and drive: the scope tool's row shape that e4_analysis.py --frame reads.
    selftest [--tmp DIR]  fake folders only (development k).

Every option is given once and in full. What is read: in a screen job folder, whether DONE.json exists, and
summary.json (its stage, k and version, and in its result only verdict, accepted and screen_rejections); in a census
X job folder, pairing.jsonl, the listing of each E3 draw's k folder, that folder's census.json (its cell, k and version
are checked; its bytes are copied), and the lines of timing.jsonl that hold "no clean draw"; in a runner folder, the
DONE.json of each job used (name, cmd, ok and returncode only). Nothing else, and nothing of a census X job that holds
no E3 draw.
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
import re
import shutil
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))


def _load(name: str):
    spec = importlib.util.spec_from_file_location(f"h3b_{name}", os.path.join(HERE, f"{name}.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


OC = _load("outcomes")
XW = _load("xweights")  # read_draw's checks, made here first: a census.json that read_draw or indicators refuses
# would stop the scored assemble (every E3 cell void), where a refusal here voids the X cells only

# PREREG-H3B 11.2 item 1, moved earlier by AMENDMENTS-H3B.md amendment 2 item 11
CUT_OFF = dt.datetime(2026, 10, 29, 12, 0, tzinfo=dt.UTC)
CELL, CELL_DIR = "F3/G-ind", "F3_G-ind"  # H3a 6.5.1: the subsample frame; census_x.py's folder name for it
NO_CLEAN = "no clean draw"  # e3_gate_run.py work() and census_x.py cmd_run: a k with no clean task
A_DIR = re.compile(r"^a(\d+)$")  # xweights.py A_DIR: a draw's attempt folder
FRAME_KEYS = ("position", "k", "status", "attempt", "archetype", "control", "drive")
WALK_STATUSES = ("ok", NO_CLEAN)  # e4_scope.py STATUSES
TOOL = "analysis_inputs"
FAILED = f"{TOOL}: failed (an unexpected error; nothing is shown)"
FAILED_AFTER_READ = f"{TOOL}: failed after reading data (an unexpected error; nothing is shown)"
STOPPED = f"{TOOL}: stopped (nothing is shown)"
LEFT = f"{TOOL}: failed, and a file this run wrote may be left in --out-dir (nothing is shown)"
COMMAND_LINE = f"{TOOL}: refused (the command line; nothing was read)"
RETRY = (50, 0.1)  # tries and seconds between them, for a file another process holds open (Windows)
OUTPUTS = {"e3-screens": tuple(f"SCREENS-{v}.jsonl" for v in OC.VERSIONS),
           "e3-census": tuple(f"PAIRING-{v}.jsonl" for v in OC.VERSIONS) + ("census-view",),
           "e4-frame": ("E4-FRAME.jsonl",)}
WROTE = {c: f"{TOOL} {c}: wrote " + ", ".join(names[:-1]) + " and " + names[-1] if len(names) > 1
         else f"{TOOL} {c}: wrote {names[0]}" for c, names in OUTPUTS.items()}
# A refusal is printed as "refused (<check>)" when it comes before anything in a job, runner or walk folder is read
# (the cut-off, the command line, the list files, --out-dir), and as "refused after reading data (<check>)" once
# such a file has been read; likewise an unexpected error, FAILED before and FAILED_AFTER_READ after. after_cutoff.py
# shows the first kind before the scorer has run, never the second: which check fails, or whether an error comes,
# once data has been read could hint at the data (that some draw had no clean draw, for instance).
REFUSED, REFUSED_AFTER_READ = f"{TOOL}: refused (", f"{TOOL}: refused after reading data ("


class Refused(Exception):
    """A failed check. Its message is fixed text: never a k, a verdict or a value."""


class AfterRead(Exception):
    """A Refused raised once a job, runner or walk folder's file has been read; the same fixed text."""


class AfterError(Exception):
    """Any other error raised once a job, runner or walk folder's file has been read; no text."""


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


def _norm(p) -> str:
    return os.path.normpath(str(p)).replace("\\", "/")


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


def _is_k(x) -> bool:
    return type(x) is int


# ------------------------------------------------------------------------------------------------- the lists


def read_lists(a) -> dict:
    """The five list files, checked against the values passed and against each other (nothing else is read)."""
    jobs = _sha_json(a.jobs, a.jobs_sha256, "jobs")
    rjobs = _sha_json(a.repl_jobs, a.repl_jobs_sha256, "replacement jobs")
    sub = _sha_json(a.subsample, a.subsample_sha256, "subsample")
    ext = _sha_json(a.subsample_ext, a.subsample_ext_sha256, "replacement subsample")
    reps = _sha_json(a.replacements, a.replacements_sha256, "replacements")
    if not isinstance(sub, dict) or sub.get("status") != "ok" or not isinstance(sub.get("sub"), list) \
            or not sub["sub"] or not all(_is_k(k) for k in sub["sub"]) or len(set(sub["sub"])) != len(sub["sub"]):
        raise Refused("the subsample file is not a complete record")
    mismatch = Refused("the replacement subsample or replacements file does not match the subsample and the "
                       "replacements")
    rl = reps.get("replacements") if isinstance(reps, dict) else None
    if not isinstance(rl, list) or not rl or not all(isinstance(r, dict) and _is_k(r.get("k")) and
                                                      _is_k(r.get("replaces")) for r in rl):
        raise mismatch
    rk = [r["k"] for r in rl]
    if len(set(rk)) != len(rk) or set(rk) & set(sub["sub"]) or any(r["replaces"] not in sub["sub"] for r in rl):
        raise mismatch
    ext_from = ext.get("extends") if isinstance(ext, dict) else None
    if not isinstance(ext, dict) or ext.get("status") != "ok" or ext.get("sub") != rk or not isinstance(ext_from, dict) \
            or str(ext_from.get("subsample_sha256")).lower() != str(a.subsample_sha256).lower() \
            or str(ext_from.get("replacements_sha256")).lower() != str(a.replacements_sha256).lower():
        raise mismatch
    return dict(jobs=jobs, rjobs=rjobs, sub=list(sub["sub"]), rep=rk)


def check_out_dir(out_dir: str, names) -> None:
    if not os.path.isdir(out_dir):
        raise Refused("--out-dir is not an existing folder")
    if any(os.path.exists(os.path.join(out_dir, n + t)) for n in names for t in ("", ".tmp")):
        raise Refused("an output exists already: nothing is overwritten")


# -------------------------------------------------------------------------------------------------- the jobs


def _version(cmd: list):
    src = os.path.basename(os.path.normpath(str(_opt(cmd, "--version-src"))))
    v = src[4:] if src.startswith("src-") else None
    if v not in OC.VERSIONS:
        raise Refused("a job's version is not one of the two E3 versions")
    return v


def _job(j) -> tuple:
    if not isinstance(j, dict) or not isinstance(j.get("name"), str) or not isinstance(j.get("cmd"), list):
        raise Refused("a job is not a name and a command")
    return j["name"], j["cmd"]


def screen_jobs(jobs: list, own: list, other: list, sub_sha: str, root: str, runner: str) -> dict:
    """{(version, k): job} of one jobs file's screen jobs of its own E3 k (the subsample, or the replacements)."""
    if not isinstance(jobs, list):
        raise Refused("a jobs file is not a list")
    out = {}
    for j in jobs:
        name, cmd = _job(j)
        if not name.startswith("s-"):
            continue
        if _opt(cmd, "--stage") != "screen":
            raise Refused("a screen job is not a --stage screen job")
        v = _version(cmd)
        try:
            k = int(_opt(cmd, "--k"))
        except ValueError:
            raise Refused("a job's --k is not a number") from None
        if name != f"s-{v}-k{k:05d}":
            raise Refused("a screen job's name does not match its version and k")
        if k in other:
            raise Refused("a screen job of an E3 k is in the other jobs file")
        if k not in own:
            continue
        if str(_opt(cmd, "--subsample-sha256")).lower() != str(sub_sha).lower():
            raise Refused("a screen job's --subsample-sha256 is not its jobs file's subsample")
        if _norm(_opt(cmd, "--out")) != f"{root}/screen/{v}/k{k:05d}":
            raise Refused("a screen job's --out is not <sealed root>/screen/<version>/k<k>")
        if (v, k) in out:
            raise Refused("two screen jobs for one version and k")
        out[(v, k)] = dict(name=name, cmd=cmd, v=v, k=k, out=_opt(cmd, "--out"), runner=runner)
    if set(out) != {(v, k) for v in OC.VERSIONS for k in own}:
        raise Refused("the screen jobs do not hold every E3 k of their file at both versions")
    return out


def census_jobs(jobs: list, want: set, sub_sha: str, root: str, runner: str) -> list:
    """The census X jobs of cell F3/G-ind of one jobs file that hold an E3 k, each with its E3 k in its --k order."""
    out = []
    for j in jobs:
        name, cmd = _job(j)
        if not name.startswith("x-") or _opt(cmd, "--cells") != CELL:
            continue
        v = _version(cmd)
        if not name.startswith(f"x-{v}-{CELL_DIR}-"):
            raise Refused("a census X job's name does not match its version and cell")
        if _norm(_opt(cmd, "--out")) != f"{root}/x/{v}/{name}":
            raise Refused("a census X job's --out is not <sealed root>/x/<version>/<job>")
        try:
            ks = [int(x) for x in str(_opt(cmd, "--k")).split(",")]
        except ValueError:
            raise Refused("a job's --k is not a list of numbers") from None
        if len(set(ks)) != len(ks):
            raise Refused("a census X job lists a k twice")
        if "--subsample-sha256" in cmd and str(_opt(cmd, "--subsample-sha256")).lower() != str(sub_sha).lower():
            raise Refused("a census X job's --subsample-sha256 is not its jobs file's subsample")
        mine = [k for k in ks if k in want]
        if mine:
            out.append(dict(name=name, cmd=cmd, v=v, ks=mine, out=_opt(cmd, "--out"), runner=runner))
    return out


def check_runner(job: dict) -> None:
    done = _read_json(os.path.join(job["runner"], job["name"], "DONE.json"), "runner DONE.json")
    if done.get("name") != job["name"]:
        raise Refused("a job's runner DONE.json names another job")
    if done.get("cmd") != job["cmd"]:
        raise Refused("a job's runner DONE.json is not for that job's command")
    if done.get("ok") is not True or type(done.get("returncode")) is not int or done["returncode"] != 0:
        raise Refused("a job's runner DONE.json does not say ok with return code 0")


def e3_jobs(a, lst: dict) -> dict:
    """The screen jobs and the census X jobs of the 74 E3 draws, checked against the two jobs files (lists only)."""
    root = _norm(os.path.dirname(_norm(a.runner_out)))  # the sealed root: <root>/runner, <root>/screen, <root>/x
    sub, rep = lst["sub"], lst["rep"]
    want = set(sub) | set(rep)
    scr = screen_jobs(lst["jobs"], sub, rep, a.subsample_sha256, root, a.runner_out)
    scr.update(screen_jobs(lst["rjobs"], rep, sub, a.subsample_ext_sha256, root, a.repl_runner_out))
    xs = (census_jobs(lst["jobs"], want, a.subsample_sha256, root, a.runner_out)
          + census_jobs(lst["rjobs"], want, a.subsample_ext_sha256, root, a.repl_runner_out))
    held = [(x["v"], k) for x in xs for k in x["ks"]]
    if len(set(held)) != len(held) or set(held) != {(v, k) for v in OC.VERSIONS for k in want}:
        raise Refused("the census X jobs do not hold every E3 k at both versions exactly once")
    return dict(screens=scr, census=xs, order=list(sub) + list(rep))


# --------------------------------------------------------------------------------------------- the E3 files


def screen_row(job: dict):
    if not os.path.isfile(os.path.join(job["out"], "DONE.json")):
        raise Refused("a job folder has no DONE.json")
    s = _read_json(os.path.join(job["out"], "summary.json"), "summary.json")
    if s.get("stage") != "screen" or s.get("k") != job["k"] or s.get("version") != job["v"]:
        raise Refused("a job's summary.json is not that job's screen (stage, k or version)")
    r = s.get("result")
    if not isinstance(r, dict):
        raise Refused("a job's summary.json has no result")
    if r.get("verdict") == NO_CLEAN and "accepted" not in r:
        return None
    if type(r.get("accepted")) is not bool or r.get("verdict") != ("accept" if r["accepted"] else "reject") \
            or not isinstance(r.get("screen_rejections"), list):
        raise Refused("a screen result is not an accept or a reject with its rejections")
    return {"k": job["k"], "accepted": r["accepted"], "rejections": r["screen_rejections"], "fitcheck_proxy": None}


def build_screens(jobs: dict) -> dict:
    """{file name: bytes}."""
    for job in jobs["screens"].values():
        check_runner(job)
    out = {}
    for v in OC.VERSIONS:
        rows = [screen_row(jobs["screens"][(v, k)]) for k in jobs["order"]]
        out[f"SCREENS-{v}.jsonl"] = "".join(json.dumps(r, sort_keys=True) + "\n" for r in rows
                                            if r is not None).encode("utf-8")
    return out


def _no_clean(job: dict) -> set:
    """The k that the job's timing.jsonl records with no clean draw (only lines holding that string are parsed)."""
    p = os.path.join(job["out"], "timing.jsonl")
    ks = set()
    if not os.path.isfile(p):
        return ks
    with open(p, encoding="utf-8") as fh:
        for ln in fh:
            if NO_CLEAN not in ln:
                continue
            try:
                r = json.loads(ln)
            except ValueError:
                raise Refused("a census X job's timing line is not JSON") from None
            if isinstance(r, dict) and r.get("status") == NO_CLEAN and r.get("cell") == CELL and _is_k(r.get("k")):
                ks.add(r["k"])
    return ks


def _pairing(job: dict) -> dict:
    """{k: raw line} of the job's pairing lines of its E3 k; a repeated line must be identical."""
    p = os.path.join(job["out"], "pairing.jsonl")
    lines = {}
    if not os.path.isfile(p):
        return lines
    with open(p, encoding="utf-8", newline="") as fh:
        for ln in fh:
            if not ln.strip():
                continue
            try:
                r = json.loads(ln)
            except ValueError:
                raise Refused("a census X job's pairing line is not JSON") from None
            if not isinstance(r, dict) or r.get("cell") != CELL or r.get("k") not in job["ks"]:
                continue
            if r.get("status") != "ok" or not str(r.get("version", "")).startswith(job["v"]):
                raise Refused("a pairing line of an E3 draw is not ok, or names another version")
            text = ln.rstrip("\r\n")
            if r["k"] in lines and json.loads(lines[r["k"]]) != r:
                raise Refused("two different pairing lines for one E3 draw")
            lines.setdefault(r["k"], text)
    return lines


def build_census(jobs: dict) -> tuple:
    """({file name: bytes}, [(view path relative to census-view, census.json bytes)])."""
    for job in jobs["census"]:
        check_runner(job)
    pairs, copies = {v: {} for v in OC.VERSIONS}, []
    for job in jobs["census"]:
        v = job["v"]
        lines = _pairing(job)
        no_clean = None
        for k in job["ks"]:
            kd = os.path.join(job["out"], CELL_DIR, f"k{k:05d}")
            if not os.path.isdir(kd):
                if no_clean is None:
                    no_clean = _no_clean(job)
                if k not in no_clean:
                    raise Refused("an E3 draw has neither a k folder nor a no-clean-draw line")
                continue
            ads = [x for x in sorted(os.listdir(kd)) if A_DIR.match(x)]
            if len(ads) != 1:
                raise Refused("a k folder does not hold exactly one attempt folder")
            try:  # decoded as xweights.read_draw reads it: UTF-8, strictly (no byte-order mark)
                with open(os.path.join(kd, ads[0], "census.json"), "rb") as fh:
                    raw = fh.read()
                rec = json.loads(raw.decode("utf-8"))
            except Exception:  # noqa: BLE001 - any failure to read it is the same refusal
                raise Refused("a draw's census.json is missing or not JSON") from None
            try:
                same = isinstance(rec, dict) and rec.get("cell") == CELL and int(rec.get("k", -1)) == k \
                    and str(rec.get("version", "")).startswith(v)
            except Exception:  # noqa: BLE001
                same = False
            if not same:
                raise Refused("a census.json is not that draw's (cell, k or version)")
            try:
                XW.indicators(rec)
            except Exception:  # noqa: BLE001 - whatever indicators raises would stop the assemble
                raise Refused("a census.json's summary does not match its findings") from None
            copies.append((f"{v}/{CELL_DIR}/k{k:05d}/{ads[0]}/census.json", raw))
        for k, text in lines.items():
            pairs[v][k] = text
    files = {f"PAIRING-{v}.jsonl": "".join(pairs[v][k] + "\n" for k in jobs["order"]
                                           if k in pairs[v]).encode("utf-8") for v in OC.VERSIONS}
    return files, copies


# ------------------------------------------------------------------------------------------------ the E4 frame


def build_frame(a) -> dict:
    try:
        with open(a.walk, encoding="utf-8") as fh:
            w = json.load(fh)
    except (OSError, ValueError):
        raise Refused("the walk file is missing or not JSON") from None
    if not isinstance(w, dict) or w.get("block") != "E4" or str(w.get("klist_sha256")).lower() != \
            str(a.klists_sha256).lower():
        raise Refused("the walk file is not the E4 walk of this k list")
    rows = w.get("rows")
    if not isinstance(rows, list) or not rows:
        raise Refused("the walk file has no rows")
    seen, out = set(), []
    for i, r in enumerate(rows, 1):
        if not isinstance(r, dict) or r.get("position") != i or not _is_k(r.get("k")) or r["k"] in seen \
                or r.get("status") not in WALK_STATUSES or any(x not in r for x in FRAME_KEYS):
            raise Refused("a walk row is not the next position's, with its k, status and plant fields")
        seen.add(r["k"])
        out.append(json.dumps({x: r[x] for x in FRAME_KEYS}, sort_keys=True) + "\n")
    return {"E4-FRAME.jsonl": "".join(out).encode("utf-8")}


# --------------------------------------------------------------------------------------------------- writing


def _remove(p: str) -> None:
    if os.path.isdir(p):
        for i in range(RETRY[0]):
            shutil.rmtree(p, ignore_errors=True)
            if not os.path.exists(p):
                return
            time.sleep(RETRY[1])
    elif os.path.exists(p):
        _retry(os.remove, p)


def write_files(out_dir: str, names: tuple, files: dict, copies=None) -> None:
    """Each file as <name>.tmp (created by this run only), then renamed; the census view as census-view.tmp, each copy
    hashed back, then renamed. On any failure or stop, what this run wrote is removed, or Left is raised."""
    made = []  # every path this run created, removed again if the run does not finish
    try:
        if copies is not None:
            vt = os.path.join(out_dir, "census-view.tmp")
            os.mkdir(vt)
            made.append(vt)
            for rel, raw in copies:
                p = os.path.join(vt, *rel.split("/"))
                os.makedirs(os.path.dirname(p))
                with open(p, "xb") as fh:
                    fh.write(raw)
                with open(p, "rb") as fh:
                    if hashlib.sha256(fh.read()).digest() != hashlib.sha256(raw).digest():
                        raise Refused("a copy of a census.json does not hash back to its source")
        for n, data in files.items():
            with open(os.path.join(out_dir, n + ".tmp"), "xb") as fh:  # x: only a file this run creates
                made.append(os.path.join(out_dir, n + ".tmp"))
                fh.write(data)
        for n in list(files) + (["census-view"] if copies is not None else []):
            src, dst = os.path.join(out_dir, n + ".tmp"), os.path.join(out_dir, n)
            _retry(os.rename, src, dst)  # check_out_dir: no file of that name existed
            made[made.index(src)] = dst
    except BaseException:
        try:
            for p in made:
                with contextlib.suppress(OSError):
                    _remove(p)
        finally:  # a second stop or another error in the clean-up still comes here; no such name existed before
            if any(os.path.exists(os.path.join(out_dir, n + t)) for n in names for t in ("", ".tmp")):
                raise Left() from None
        raise


def run(cmd: str, a, now: dt.datetime) -> str:
    if now < CUT_OFF:
        raise Refused("it is before the cut-off, 2026-10-29T12:00:00Z")
    names = OUTPUTS[cmd]
    if cmd != "e4-frame":
        lst = read_lists(a)
        check_out_dir(a.out_dir, names)
        jobs = e3_jobs(a, lst)  # the jobs files only: nothing in a job or runner folder is read before this line
    else:
        check_out_dir(a.out_dir, names)
    try:
        if cmd == "e4-frame":
            write_files(a.out_dir, names, build_frame(a))
        elif cmd == "e3-screens":
            write_files(a.out_dir, names, build_screens(jobs))
        else:
            files, copies = build_census(jobs)
            write_files(a.out_dir, names, files, copies)
    except Refused as e:
        raise AfterRead(str(e)) from None
    except Left:
        raise
    except Exception:  # noqa: BLE001 - an error once data has been read: its own line, with no text
        raise AfterError() from None
    return WROTE[cmd]


# ----------------------------------------------------------------------------------------------------- selftest

_CHILD = ("import builtins, importlib.util, os, sys, datetime as dt\n"
          "path, now, fault, args = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4:]\n"
          "spec = importlib.util.spec_from_file_location('ai', path)\n"
          "ai = importlib.util.module_from_spec(spec)\n"
          "spec.loader.exec_module(ai)\n"
          "kind, _, how = fault.partition(':')\n"
          "if kind == 'rename':  # how the rename fails, at which call, and whether every remove is held\n"
          "    exc, at, held = how.split(',')\n"
          "    exc = {'held': PermissionError, 'error': OSError, 'stop': KeyboardInterrupt}[exc]\n"
          "    ai.RETRY, real_rename, real_remove, real_rmtree, calls = (3, 0.0), os.rename, os.remove, "
          "ai.shutil.rmtree, []\n"
          "    def rename(src, dst):\n"
          "        calls.append(src)\n"
          "        if len(calls) == int(at):\n"
          "            raise exc()\n"
          "        real_rename(src, dst)\n"
          "    def remove(p):\n"
          "        if held == '1':\n"
          "            raise PermissionError()\n"
          "        real_remove(p)\n"
          "    def rmtree(p, ignore_errors=False):\n"
          "        if held != '1':\n"
          "            real_rmtree(p, ignore_errors=ignore_errors)\n"
          "    os.rename, os.remove, ai.shutil.rmtree = rename, remove, rmtree\n"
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
          "elif kind == 'corrupt':  # reading back a census view copy gives other bytes\n"
          "    import io\n"
          "    real_open = builtins.open\n"
          "    def corrupt_open(p, mode='r', *a, **kw):\n"
          "        if mode == 'rb' and 'census-view.tmp' in str(p).replace(chr(92), '/'):\n"
          "            return io.BytesIO(b'other')\n"
          "        return real_open(p, mode, *a, **kw)\n"
          "    builtins.open = corrupt_open\n"
          "sys.exit(ai.main(args, _now=dt.datetime.fromisoformat(now)))\n")


def selftest(tmp=None) -> int:
    import subprocess
    import tempfile

    EA = _load("e3_analyses")
    E4A = _load("e4_analysis")
    XW = EA.XW
    base = os.path.abspath(tmp) if tmp else tempfile.mkdtemp(prefix="analysis-inputs-selftest-")
    d = os.path.join(base, "ai")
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
        with open(path, "w", encoding="utf-8", newline="\n") as fh:
            json.dump(obj, fh)
        return path

    def wb(path, raw):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as fh:
            fh.write(raw)
        return path

    def wl(path, rows, mode="w"):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, mode, encoding="utf-8", newline="\n") as fh:
            for r in rows:
                fh.write(json.dumps(r) + "\n")
        return path

    def rj(path):
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)

    def sha(path):
        with open(path, "rb") as fh:
            return hashlib.sha256(fh.read()).hexdigest()

    # development k only. The subsample is not sorted; the replacements come in another order than the k they replace.
    # Census X: the subsample job holds four subsample k and one replacement, a template job holds the other
    # subsample k (among k that are no E3 draw) and the replacement job the other replacement.
    sub_k = [11006, 11000, 11003, 11002, 11008]
    reps = [{"k": 11024, "replaces": 11003}, {"k": 11016, "replaces": 11006}]
    rep_k = [r["k"] for r in reps]
    plants = {11000: ("station", None, [True, True]), 11002: ("train", "valve_flow", [False]),
              11003: ("station", None, [True, False]), 11006: ("train", "fixed", [False]),
              11008: ("station", None, [True]), 11016: ("station", None, [True]),
              11024: ("station", None, [True, True]), 11040: ("train", "fixed", [False])}
    # screens: (version, k) -> accepted, or None for no clean draw; every pattern at least once
    screens = {(OLD, 11006): True, (NEW, 11006): False, (OLD, 11000): False, (NEW, 11000): True,
               (OLD, 11003): None, (NEW, 11003): True, (OLD, 11002): True, (NEW, 11002): True,
               (OLD, 11008): False, (NEW, 11008): None, (OLD, 11024): True, (NEW, 11024): False,
               (OLD, 11016): None, (NEW, 11016): True}
    # census X: (version, k) with no clean draw; X findings; a resumed draw (its pairing line twice)
    no_clean_x = {(OLD, 11003), (NEW, 11016)}
    x_at = {(OLD, 11000), (NEW, 11002), (OLD, 11024)}
    resumed = {(NEW, 11000), (OLD, 11008)}
    attempt = {(OLD, 11002): 1, (NEW, 11024): 2}
    x_jobs = {"sub": [11006, 11000, 11002, 11008, 11024], "j2": [11040, 11003], "rep": [11016]}

    def make(root, edit=None):
        """The fake layout under root; returns the e3 argv (without the command) and the paths."""
        if os.path.exists(root):
            shutil.rmtree(root)
        sealed, repl = os.path.join(root, "sealed"), os.path.join(root, "repl")
        sp = wj(os.path.join(root, "lists", "SUBSAMPLE.json"), {"status": "ok", "sub": sub_k,
                                                                "full_gate_k": sub_k[:3]})
        rp = wj(os.path.join(root, "lists", "REPLACEMENTS.json"), {"replacements": reps})
        ep = wj(os.path.join(root, "lists", "SUBSAMPLE-EXT.json"),
                {"status": "ok", "sub": rep_k, "extends": {"subsample_sha256": sha(sp), "replacements_sha256": sha(rp)}})
        jobs, rjobs = [], []
        for v in OC.VERSIONS:
            for k in sub_k + rep_k:
                mine = k in sub_k
                name, out = f"s-{v}-k{k:05d}", _norm(os.path.join(sealed, "screen", v, f"k{k:05d}"))
                cmd = ["python", "-P", "research/e3_gate_run.py", "--stage", "screen", "--version-src",
                       f"D:/x/census/src-{v}", "--subsample-sha256", sha(sp if mine else ep), "--out", out, "--k",
                       str(k)]
                (jobs if mine else rjobs).append({"name": name, "cmd": cmd})
                wj(os.path.join(sealed if mine else repl, "runner", name, "DONE.json"),
                   {"name": name, "ok": True, "returncode": 0, "cmd": cmd})
                wj(os.path.join(out, "DONE.json"), {"ended_utc": "t"})
                acc = screens[(v, k)]
                res = ({"stage": "screen", "verdict": NO_CLEAN, "redraws": []} if acc is None else
                       {"stage": "screen", "verdict": "accept" if acc else "reject", "accepted": acc,
                        "screen_rejections": [] if acc else [["R1", "screen", "x"]]})
                wj(os.path.join(out, "summary.json"), {"stage": "screen", "k": k, "version": v, "result": res})
            for tag, ks in x_jobs.items():
                name = f"x-{v}-{CELL_DIR}-{tag}-c01"
                out = _norm(os.path.join(sealed, "x", v, name))
                cmd = ["python", "-P", "research/census_reported.py", "run", "--version-src", f"D:/x/census/src-{v}",
                       "--out", out, "--cells", CELL, "--k", ",".join(map(str, ks))]
                if tag != "j2":
                    cmd += ["--subsample-sha256", sha(ep if tag == "rep" else sp)]
                (rjobs if tag == "rep" else jobs).append({"name": name, "cmd": cmd})
                wj(os.path.join(repl if tag == "rep" else sealed, "runner", name, "DONE.json"),
                   {"name": name, "ok": True, "returncode": 0, "cmd": cmd})
                for k in ks:
                    if (v, k) in no_clean_x:
                        wl(os.path.join(out, "timing.jsonl"), [{"cell": CELL, "k": k, "status": NO_CLEAN,
                                                                "redraws": 10}], "a")
                        continue
                    att = attempt.get((v, k), 0)
                    arch, ctl, drv = plants[k]
                    pl = {"cell": CELL, "k": k, "attempt": att, "redraws": att, "archetype": arch, "control": ctl,
                          "drive": drv, "status": "ok", "version": f"{v}deadbeef"}
                    wl(os.path.join(out, "pairing.jsonl"), [pl] * (2 if (v, k) in resumed else 1), "a")
                    rec = XW._rec(CELL, k, f"{v}deadbeef", [("plant_inp", "not_documented_reference")]
                                  if (v, k) in x_at else [])
                    wj(os.path.join(out, CELL_DIR, f"k{k:05d}", f"a{att:03d}", "census.json"), rec)
                    wl(os.path.join(out, "timing.jsonl"), [{"cell": CELL, "k": k, "attempt": att, "X": 0}], "a")
            # two census X jobs that must never be opened: a template job of F3/G-ind that holds no E3 k, and a job
            # of another cell that names E3 k. Neither has a runner record, and none of their files can be read.
            for name, cells, ks in ((f"x-{v}-{CELL_DIR}-j5-c01", CELL, [11048, 11056]),
                                    (f"x-{v}-F1_G-ind-j0-c01", "F1/G-ind", [11000, 11016])):
                out = _norm(os.path.join(sealed, "x", v, name))
                jobs.append({"name": name, "cmd": ["python", "-P", "research/census_reported.py", "run",
                                                   "--version-src", f"D:/x/census/src-{v}", "--out", out, "--cells",
                                                   cells, "--k", ",".join(map(str, ks))]})
                for f in ("pairing.jsonl", "timing.jsonl"):
                    wb(os.path.join(out, f), b"\xff{")
                for k in ks:
                    wb(os.path.join(out, cells.replace("/", "_"), f"k{k:05d}", "a000", "census.json"), b"\xff{")
        if edit:
            edit(root, jobs, rjobs)
        jp = wj(os.path.join(root, "lists", "JOBS.json"), jobs)
        rjp = wj(os.path.join(root, "lists", "JOBS-REPL.json"), rjobs)
        os.makedirs(os.path.join(root, "out"), exist_ok=True)
        return ["--jobs", jp, "--jobs-sha256", sha(jp), "--repl-jobs", rjp, "--repl-jobs-sha256", sha(rjp),
                "--subsample", sp, "--subsample-sha256", sha(sp), "--subsample-ext", ep, "--subsample-ext-sha256",
                sha(ep), "--replacements", rp, "--replacements-sha256", sha(rp), "--runner-out",
                os.path.join(sealed, "runner"), "--repl-runner-out", os.path.join(repl, "runner"), "--out-dir",
                os.path.join(root, "out")]

    def proc(argv, now=AFTER, fault="none"):
        """As a separate process, so that a write to the process's own streams is seen: (exit code, stdout,
        stderr). ``fault`` makes a rename or an open() fail inside it (see _CHILD)."""
        p = subprocess.run([sys.executable, "-I", "-B", "-c", _CHILD, os.path.abspath(__file__), now.isoformat(),
                            fault] + argv, capture_output=True, text=True)
        return p.returncode, p.stdout, p.stderr

    def listing(od):
        out = []
        for dp, dn, fn in os.walk(od):
            out += [_norm(os.path.relpath(os.path.join(dp, x), od)) for x in dn + fn]
        return sorted(out)

    order = sub_k + rep_k
    view_files = sorted({f"census-view/{v}/{CELL_DIR}/k{k:05d}/a{attempt.get((v, k), 0):03d}/census.json"
                         for v in OC.VERSIONS for k in order if (v, k) not in no_clean_x})
    view_all = sorted(set(view_files) | {"census-view"} | {
        p.rsplit("/", n)[0] for p in view_files for n in (1, 2, 3, 4)})

    # 1. the good case, at the cut-off itself: each command's files, read back by e3_analyses as written
    argv = make(os.path.join(d, "good"))
    od = argv[-1]
    check(proc(["e3-screens"] + argv, CUT_OFF) == (0, WROTE["e3-screens"] + "\n", ""),
          "good: e3-screens exit 0 and only its fixed line")
    check(proc(["e3-census"] + argv, CUT_OFF) == (0, WROTE["e3-census"] + "\n", ""),
          "good: e3-census exit 0 and only its fixed line")
    check(listing(od) == sorted(["SCREENS-0bc65c2.jsonl", "SCREENS-6613304.jsonl", "PAIRING-0bc65c2.jsonl",
                                 "PAIRING-6613304.jsonl"] + view_all), "good: exactly the files and the census view")
    for v in OC.VERSIONS:
        try:
            srows = OC.read_jsonl(os.path.join(od, f"SCREENS-{v}.jsonl"))
            prows = OC.read_jsonl(os.path.join(od, f"PAIRING-{v}.jsonl"))
        except OSError:
            check(False, f"good: {v} files written")
            continue
        check([r["k"] for r in srows] == [k for k in order if screens[(v, k)] is not None],
              f"good: {v} screen rows in subsample-then-replacement order, none for no clean draw")
        check(all(set(r) == {"k", "accepted", "rejections", "fitcheck_proxy"} and r["fitcheck_proxy"] is None
                  and r["accepted"] is screens[(v, r["k"])] for r in srows), f"good: {v} screen rows as written")
        check([r["k"] for r in prows] == [k for k in order if (v, k) not in no_clean_x],
              f"good: {v} pairing lines in order, a resumed draw's line once")
        check(all(r["attempt"] == attempt.get((v, r["k"]), 0) and r["version"] == f"{v}deadbeef" for r in prows),
              f"good: {v} pairing lines as written")
    for rel in view_files:
        parts = rel.split("/")
        src = os.path.join(d, "good", "sealed", "x", parts[1], next(
            f"x-{parts[1]}-{CELL_DIR}-{t}-c01" for t, ks in x_jobs.items() if int(parts[3][1:]) in ks), *parts[2:])
        check(os.path.isfile(os.path.join(od, *parts)) and sha(os.path.join(od, *parts)) == sha(src),
              f"good: {rel} a byte copy")
    try:  # e3_analyses.assemble and analyse take the files as written
        sub = EA.read_subsample(argv[argv.index("--subsample") + 1], argv[argv.index("--subsample-sha256") + 1])
        scope = [{"cell": CELL, "k": k, "status": "ok", "attempt": 0, "archetype": a, "control": c, "drive": dr}
                 for k, (a, c, dr) in plants.items()]
        rows = EA.assemble(sub, scope, reps, pairing={v: [os.path.join(od, f"PAIRING-{v}.jsonl")] for v in OC.VERSIONS},
                           census_roots=[os.path.join(od, "census-view")],
                           screens={v: [os.path.join(od, f"SCREENS-{v}.jsonl")] for v in OC.VERSIONS})
        by = {(r["version"], r["k"]): r for r in rows}
        check(len(rows) == 2 * len(order), "good: assemble gives a row per draw")
        check(all((by[(v, k)]["z"] is None) == (screens[(v, k)] is None) and
                  (by[(v, k)]["z"] is None or by[(v, k)]["z"]["z"] == int(screens[(v, k)]))
                  for v in OC.VERSIONS for k in order), "good: assemble reads z from the screen rows")
        check(all((by[(v, k)]["x"] is None) == ((v, k) in no_clean_x) and
                  (by[(v, k)]["x"] is None or by[(v, k)]["x"]["X"] == int((v, k) in x_at))
                  for v in OC.VERSIONS for k in order), "good: assemble reads x from the census view")
        check(all((by[(v, k)]["pair_attempt"] is None) == ((v, k) in no_clean_x) and
                  (by[(v, k)]["x_attempt"] in (None, attempt.get((v, k), 0)))
                  for v in OC.VERSIONS for k in order), "good: assemble reads the pairing lines")
        res = EA.analyse(rows)
        check(res["8_pairing"]["attempt_differs"] != [] and res["8_pairing"]["census_attempt_differs_from_pairing"]
              == [], "good: analysis 8 sees the attempts")
        check(XW.scan_root(os.path.join(od, "census-view")) != [], "good: xweights.scan_root reads the view")
    except Exception as e:  # noqa: BLE001 - the selftest names the failure
        check(False, f"good: e3_analyses reads the files ({type(e).__name__}: {e})")
    check(proc(["e3-screens"] + argv) == (2, f"{TOOL}: refused (an output exists already: nothing is overwritten)\n",
                                          ""), "good: a second e3-screens overwrites nothing")
    check(proc(["e3-census"] + argv) == (2, f"{TOOL}: refused (an output exists already: nothing is overwritten)\n",
                                         ""), "good: a second e3-census overwrites nothing")

    # the E4 frame: a walk table as e4_scope.py walk --json writes it, read back by e4_analysis
    e4_order = [11000, 11002, 11003, 11006, 11008, 11010, 11011, 11016]
    walk_rows = []
    for i, k in enumerate(e4_order[:6], 1):
        st = NO_CLEAN if k == 11003 else "ok"
        arch, ctl, drv = plants.get(k, ("station", None, [True]))
        if st != "ok":
            arch, ctl, drv = None, None, None
        walk_rows.append(dict(position=i, k=k, status=st, attempt=None if st != "ok" else 0, type=None,
                              eligible=st == "ok", why=None, draw=None, archetype=arch, control=ctl, drive=drv))
    kl_sha = "a" * 64
    walk = dict(block="E4", n_list=len(e4_order), scoped=6, past_gap=[], rows=walk_rows, draws=[], n_draws=0,
                klist_sha256=kl_sha, scope_run="x", jobs=[])
    wp = wj(os.path.join(d, "e4", "E4-WALK.json"), walk)
    os.makedirs(os.path.join(d, "e4", "out"))
    fargv = ["e4-frame", "--walk", wp, "--klists-sha256", kl_sha, "--out-dir", os.path.join(d, "e4", "out")]
    check(proc(fargv, CUT_OFF) == (0, WROTE["e4-frame"] + "\n", ""), "e4-frame: exit 0 and only its fixed line")
    try:
        frame = OC.read_jsonl(os.path.join(d, "e4", "out", "E4-FRAME.jsonl"))
        check([sorted(r) for r in frame] == [sorted(FRAME_KEYS)] * 6 and [r["k"] for r in frame] == e4_order[:6],
              "e4-frame: one line per walk row, the frame keys only")
        rows4 = E4A.order_frame(frame, e4_order)
        w4 = E4A.walk(rows4, prefix=3)
        check([x["k"] for x in w4["draws"]] == [11000, 11002, 11008] and w4["complete"]
              and [x["k"] for x in w4["skipped"]] == [11003, 11006], "e4-frame: e4_analysis walks the frame")
    except Exception as e:  # noqa: BLE001
        check(False, f"e4-frame: e4_analysis reads the frame ({type(e).__name__}: {e})")
    check(proc(fargv) == (2, f"{TOOL}: refused (an output exists already: nothing is overwritten)\n", ""),
          "e4-frame: a second run overwrites nothing")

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

    def list_obj(flag, obj):
        return raw_file(flag, json.dumps(obj).encode())

    def tmp_left(name):
        def edit(a):
            wb(os.path.join(a[-1], name), b"")
            return a
        return edit

    def jobs_edit(f):
        return lambda root, jobs, rjobs: f(jobs, rjobs)

    def job_at(name, f, runner_too=False):
        def edit(root, jobs, rjobs):
            for lst, sub_root in ((jobs, "sealed"), (rjobs, "repl")):
                for i, j in enumerate(lst):
                    if j["name"] == name:
                        lst[i] = dict(j, cmd=f(list(j["cmd"])))
                        if runner_too:
                            wj(os.path.join(root, sub_root, "runner", name, "DONE.json"),
                               {"name": name, "ok": True, "returncode": 0, "cmd": lst[i]["cmd"]})
        return edit

    def swap(flag, val):
        return lambda c: [val if n and c[n - 1] == flag else t for n, t in enumerate(c)]

    def runner_set(job, where="sealed", **kw):
        def edit(root, jobs, rjobs):
            p = os.path.join(root, where, "runner", job, "DONE.json")
            wj(p, dict(rj(p), **kw))
        return edit

    def file_edit(rel, f):
        def edit(root, jobs, rjobs):
            f(os.path.join(root, *rel.split("/")))
        return edit

    def summ(rel, **kw):
        return file_edit(rel, lambda p: wj(p, dict(rj(p), **kw)))

    def result(rel, **kw):
        return file_edit(rel, lambda p: wj(p, dict(rj(p), result=dict(rj(p)["result"], **kw))))

    sx = f"sealed/x/{NEW}/x-{NEW}-{CELL_DIR}-sub-c01"
    s_good = sha(argv[argv.index("--subsample") + 1])
    refusals = [
        ("e3-screens", "it is before the cut-off, 2026-10-29T12:00:00Z", None, None, BEFORE),
        ("e3-census", "it is before the cut-off, 2026-10-29T12:00:00Z", None, None, BEFORE),
        ("e3-screens", "the jobs file's SHA-256 is not the value passed", None,
         set_arg("--jobs-sha256", lambda x: "0" * 64), AFTER),
        ("e3-census", "the replacement jobs file cannot be read", None, set_arg("--repl-jobs", lambda x: x + ".no"),
         AFTER),
        ("e3-screens", "the subsample file is not JSON", None, raw_file("--subsample", b"{"), AFTER),
        ("e3-census", "the replacement subsample file's SHA-256 is not the value passed", None,
         set_arg("--subsample-ext-sha256", lambda x: "1" * 64), AFTER),
        ("e3-screens", "the replacements file is not JSON", None, raw_file("--replacements", b"\xff"), AFTER),
        ("e3-screens", "the subsample file is not a complete record", None,
         list_obj("--subsample", {"status": "incomplete", "sub": sub_k}), AFTER),
        ("e3-census", "the subsample file is not a complete record", None,
         list_obj("--subsample", {"status": "ok", "sub": sub_k + sub_k[:1]}), AFTER),
        ("e3-screens", "the replacement subsample or replacements file does not match the subsample and the "
         "replacements", None, list_obj("--replacements", {"replacements": reps + [{"k": 11000, "replaces": 11002}]}),
         AFTER),
        ("e3-census", "the replacement subsample or replacements file does not match the subsample and the "
         "replacements", None, list_obj("--subsample-ext", {"status": "ok", "sub": rep_k[::-1], "extends": {
             "subsample_sha256": s_good, "replacements_sha256": "x"}}), AFTER),
        ("e3-screens", "--out-dir is not an existing folder", None, set_arg("--out-dir", lambda x: x + "-no"), AFTER),
        ("e3-census", "an output exists already: nothing is overwritten", None, tmp_left("census-view.tmp"), AFTER),
        ("e3-screens", "an output exists already: nothing is overwritten", None,
         tmp_left("SCREENS-6613304.jsonl.tmp"), AFTER),
        ("e3-screens", "a jobs file is not a list", None, raw_file("--jobs", b"{}"), AFTER),
        ("e3-census", "the screen jobs do not hold every E3 k of their file at both versions",
         jobs_edit(lambda j, r: j.__setitem__(slice(None), [])), None, AFTER),
        ("e3-screens", "the screen jobs do not hold every E3 k of their file at both versions",
         jobs_edit(lambda j, r: j.pop(0)), None, AFTER),
        ("e3-screens", "a screen job of an E3 k is in the other jobs file",
         jobs_edit(lambda j, r: r.append(j[0])), None, AFTER),
        ("e3-census", "two screen jobs for one version and k", jobs_edit(lambda j, r: j.append(j[0])), None, AFTER),
        ("e3-screens", "a screen job's name does not match its version and k",
         jobs_edit(lambda j, r: j.__setitem__(1, dict(j[1], name=j[1]["name"] + "x"))), None, AFTER),
        ("e3-screens", "a screen job is not a --stage screen job",
         job_at(f"s-{NEW}-k11002", swap("--stage", "full")), None, AFTER),
        ("e3-screens", "a screen job's --subsample-sha256 is not its jobs file's subsample",
         job_at(f"s-{OLD}-k11024", swap("--subsample-sha256", s_good)), None, AFTER),
        ("e3-census", "a screen job's --out is not <sealed root>/screen/<version>/k<k>",
         job_at(f"s-{OLD}-k11008", lambda c: swap("--out", c[c.index("--out") + 1] + "x")(c)), None, AFTER),
        ("e3-screens", "a job's command does not give --k once",
         job_at(f"s-{NEW}-k11006", lambda c: c + ["--k", "11006"]), None, AFTER),
        ("e3-screens", "a job's version is not one of the two E3 versions",
         job_at(f"s-{NEW}-k11000", swap("--version-src", "D:/x/census/src-d877b26")), None, AFTER),
        ("e3-census", "a census X job's --out is not <sealed root>/x/<version>/<job>",
         job_at(f"x-{OLD}-{CELL_DIR}-j2-c01", lambda c: swap("--out", c[c.index("--out") + 1] + "x")(c)), None,
         AFTER),
        ("e3-census", "a census X job's name does not match its version and cell",
         jobs_edit(lambda j, r: r.__setitem__(-1, dict(r[-1], name=r[-1]["name"].replace(NEW, OLD)))), None,
         AFTER),
        ("e3-census", "the census X jobs do not hold every E3 k at both versions exactly once",
         job_at(f"x-{NEW}-{CELL_DIR}-j2-c01", swap("--k", "11040,11003,11000")), None, AFTER),
        ("e3-census", "the census X jobs do not hold every E3 k at both versions exactly once",
         jobs_edit(lambda j, r: r.pop()), None, AFTER),
        ("e3-census", "a census X job's --subsample-sha256 is not its jobs file's subsample",
         job_at(f"x-{OLD}-{CELL_DIR}-rep-c01", swap("--subsample-sha256", s_good)), None, AFTER),
        ("e3-census", "a job's --k is not a list of numbers",
         job_at(f"x-{OLD}-{CELL_DIR}-sub-c01", swap("--k", "11006,x")), None, AFTER),
        ("e3-screens", "a job's runner DONE.json does not say ok with return code 0",
         runner_set(f"s-{OLD}-k11003", returncode=1), None, AFTER),
        ("e3-census", "a job's runner DONE.json does not say ok with return code 0",
         runner_set(f"x-{NEW}-{CELL_DIR}-rep-c01", "repl", ok=False), None, AFTER),
        ("e3-screens", "a job's runner DONE.json is missing or not JSON",
         file_edit(f"repl/runner/s-{NEW}-k11016/DONE.json", os.remove), None, AFTER),
        ("e3-census", "a job's runner DONE.json names another job",
         runner_set(f"x-{OLD}-{CELL_DIR}-j2-c01", name="x"), None, AFTER),
        ("e3-screens", "a job's runner DONE.json is not for that job's command",
         runner_set(f"s-{NEW}-k11008", cmd=["python"]), None, AFTER),
        ("e3-screens", "a job folder has no DONE.json",
         file_edit(f"sealed/screen/{OLD}/k11002/DONE.json", os.remove), None, AFTER),
        ("e3-screens", "a job's summary.json is not that job's screen (stage, k or version)",
         summ(f"sealed/screen/{NEW}/k11000/summary.json", version=OLD), None, AFTER),
        ("e3-screens", "a job's summary.json is missing or not JSON",
         file_edit(f"sealed/screen/{OLD}/k11024/summary.json", os.remove), None, AFTER),
        ("e3-screens", "a job's summary.json has no result",
         summ(f"sealed/screen/{OLD}/k11006/summary.json", result="accept"), None, AFTER),
        ("e3-screens", "a screen result is not an accept or a reject with its rejections",
         result(f"sealed/screen/{NEW}/k11002/summary.json", verdict="reject"), None, AFTER),
        ("e3-screens", "a screen result is not an accept or a reject with its rejections",
         result(f"sealed/screen/{OLD}/k11000/summary.json", accepted=0), None, AFTER),
        ("e3-screens", "a screen result is not an accept or a reject with its rejections",
         result(f"sealed/screen/{OLD}/k11003/summary.json", accepted=None), None, AFTER),
        ("e3-census", "an E3 draw has neither a k folder nor a no-clean-draw line",
         file_edit(f"sealed/x/{OLD}/x-{OLD}-{CELL_DIR}-j2-c01/timing.jsonl", os.remove), None, AFTER),
        ("e3-census", "a k folder does not hold exactly one attempt folder",
         file_edit(f"{sx}/{CELL_DIR}/k11006/a003/census.json", lambda p: wj(p, {})), None, AFTER),
        ("e3-census", "a draw's census.json is missing or not JSON",
         file_edit(f"{sx}/{CELL_DIR}/k11008/a000/census.json", lambda p: wb(p, b"{")), None, AFTER),
        ("e3-census", "a census.json is not that draw's (cell, k or version)",
         file_edit(f"{sx}/{CELL_DIR}/k11002/a000/census.json", lambda p: wj(p, dict(rj(p), k=11000))), None, AFTER),
        ("e3-census", "a census.json is not that draw's (cell, k or version)",
         file_edit(f"{sx}/{CELL_DIR}/k11002/a000/census.json", lambda p: wj(p, dict(rj(p), version=OLD))), None,
         AFTER),
        ("e3-census", "a census.json's summary does not match its findings",
         file_edit(f"{sx}/{CELL_DIR}/k11008/a000/census.json", lambda p: wj(p, dict(rj(p), summary=dict(

             rj(p)["summary"], X=1)))), None, AFTER),
        ("e3-census", "a census.json's summary does not match its findings",
         file_edit(f"{sx}/{CELL_DIR}/k11006/a000/census.json", lambda p: wj(p, {x: y for x, y in rj(p).items()
                                                                               if x != "summary"})), None, AFTER),
        # Infinity, which json writes and reads back as a float: int() of it raises OverflowError
        ("e3-census", "a census.json is not that draw's (cell, k or version)",
         file_edit(f"{sx}/{CELL_DIR}/k11008/a000/census.json", lambda p: wj(p, dict(rj(p), k=1e400))), None, AFTER),
        ("e3-census", "a census.json's summary does not match its findings",
         file_edit(f"{sx}/{CELL_DIR}/k11008/a000/census.json", lambda p: wj(p, dict(rj(p), summary=dict(
             rj(p)["summary"], X=1e400)))), None, AFTER),

        ("e3-census", "two different pairing lines for one E3 draw",
         file_edit(f"{sx}/pairing.jsonl", lambda p: wl(p, [{"cell": CELL, "k": 11000, "attempt": 3, "status": "ok",
                                                             "version": NEW}], "a")), None, AFTER),
        ("e3-census", "a pairing line of an E3 draw is not ok, or names another version",
         file_edit(f"{sx}/pairing.jsonl", lambda p: wl(p, [{"cell": CELL, "k": 11002, "status": "ok",
                                                             "version": OLD}], "a")), None, AFTER),
        ("e3-census", "a census X job's pairing line is not JSON",
         file_edit(f"{sx}/pairing.jsonl", lambda p: wb(p, b"{\n")), None, AFTER),
        ("e3-screens", "a job's runner DONE.json is not a JSON object",
         file_edit(f"sealed/runner/s-{OLD}-k11000/DONE.json", lambda p: wb(p, b"[]")), None, AFTER),
        ("e3-screens", "a job's summary.json is not a JSON object",
         file_edit(f"sealed/screen/{NEW}/k11006/summary.json", lambda p: wb(p, b"[]")), None, AFTER),
        ("e3-census", "a census X job's timing line is not JSON",
         file_edit(f"sealed/x/{OLD}/x-{OLD}-{CELL_DIR}-j2-c01/timing.jsonl",
                   lambda p: wb(p, b'{"cell": "F3/G-ind", "k": 11003, "status": "no clean draw"\n')), None, AFTER),
        ("e3-census", "a draw's census.json is missing or not JSON",
         file_edit(f"{sx}/{CELL_DIR}/k11008/a000/census.json", lambda p: wb(p, b"\xef\xbb\xbf" + open(
             p, "rb").read())), None, AFTER),
        ("e3-census", "a census X job lists a k twice",
         job_at(f"x-{OLD}-{CELL_DIR}-j2-c01", swap("--k", "11040,11003,11040")), None, AFTER),
        ("e3-screens", "a job is not a name and a command", jobs_edit(lambda j, r: j.append(["x"])), None, AFTER),
        ("e3-screens", "a job's --k is not a number", job_at(f"s-{OLD}-k11002", swap("--k", "x")), None, AFTER),
    ]
    # Every refusal of this script, from its code: a regular expression of its text, and whether the function that
    # raises it runs before or after a job, runner or walk folder's file is read.
    import ast
    pre_fns = {"run", "read_lists", "_sha_json", "check_out_dir", "_version", "_job", "screen_jobs", "census_jobs",
               "e3_jobs", "_opt"}
    after_fns = {"build_screens", "screen_row", "check_runner", "_read_json", "_no_clean", "_pairing", "build_census",
                 "build_frame", "write_files"}
    with open(os.path.abspath(__file__), encoding="utf-8") as fh:
        tree = ast.parse(fh.read())
    templates = {}  # regex -> function
    for fn in tree.body:
        if not isinstance(fn, ast.FunctionDef) or fn.name == "selftest":
            continue
        for node in ast.walk(fn):
            if isinstance(node, ast.Call) and getattr(node.func, "id", None) == "Refused" and node.args:
                a0 = node.args[0]
                rx = (re.escape(a0.value) if isinstance(a0, ast.Constant) else
                      "".join(re.escape(p.value) if isinstance(p, ast.Constant) else ".+" for p in a0.values))
                templates[rx] = fn.name
    check(set(templates.values()) <= pre_fns | after_fns and not pre_fns & after_fns,
          "every function that refuses is placed before or after reading data")

    def phase_of(msg):
        fns = {f for rx, f in templates.items() if re.fullmatch(rx, msg)}
        if not fns or (fns & pre_fns and fns & after_fns):
            return None
        return "after" if fns & after_fns else "pre"

    def in_out(a):
        return listing(a[-1]) if os.path.isdir(a[-1]) else []

    for i, (cmd, msg, edit, edit_argv, now) in enumerate(refusals):
        argv = make(os.path.join(d, f"refuse{i:02d}"), edit)
        if edit_argv:
            argv = edit_argv(argv)
        before = in_out(argv)
        ph = phase_of(msg)
        check(ph is not None, f"refusal {i}: {msg} is one of the script's refusals")
        pre = REFUSED_AFTER_READ if ph == "after" else REFUSED
        check(proc([cmd] + argv, now) == (2, f"{pre}{msg})\n", ""), f"refusal {i}: {cmd}: {msg}")
        check(in_out(argv) == before, f"refusal {i}: nothing written")
    walk_refusals = [
        ("it is before the cut-off, 2026-10-29T12:00:00Z", walk, BEFORE),
        ("the walk file is not the E4 walk of this k list", dict(walk, block="E2-M1"), AFTER),
        ("the walk file is not the E4 walk of this k list", dict(walk, klist_sha256="b" * 64), AFTER),
        ("the walk file has no rows", dict(walk, rows=[]), AFTER),
        ("a walk row is not the next position's, with its k, status and plant fields",
         dict(walk, rows=walk_rows[1:]), AFTER),
        ("a walk row is not the next position's, with its k, status and plant fields",
         dict(walk, rows=walk_rows[:2] + [dict(walk_rows[2], k=11000)]), AFTER),
        ("a walk row is not the next position's, with its k, status and plant fields",
         dict(walk, rows=walk_rows[:1] + [dict(walk_rows[1], status="error")]), AFTER),
        ("a walk row is not the next position's, with its k, status and plant fields",
         dict(walk, rows=walk_rows[:1] + [{x: y for x, y in walk_rows[1].items() if x != "drive"}]), AFTER),
        ("the walk file is missing or not JSON", None, AFTER),
    ]
    for i, (msg, wobj, now) in enumerate(walk_refusals):
        wd = os.path.join(d, f"walk{i}")
        os.makedirs(os.path.join(wd, "out"))
        p = wj(os.path.join(wd, "E4-WALK.json"), wobj) if wobj is not None else os.path.join(wd, "none.json")
        pre = REFUSED if phase_of(msg) == "pre" else REFUSED_AFTER_READ
        check(proc(["e4-frame", "--walk", p, "--klists-sha256", kl_sha, "--out-dir", os.path.join(wd, "out")], now)
              == (2, f"{pre}{msg})\n", ""), f"e4-frame refusal {i}: {msg}")
        check(os.listdir(os.path.join(wd, "out")) == [], f"e4-frame refusal {i}: nothing written")
    hash_back = "a copy of a census.json does not hash back to its source"  # run as a fault below
    tested = [m for _, m, _, _, _ in refusals] + [m for m, _, _ in walk_refusals] + [
        hash_back, "an output exists already: nothing is overwritten"]
    untested = [rx for rx in templates if not any(re.fullmatch(rx, m) for m in tested)]
    check(not untested, f"every refusal of the script is run ({untested})")

    # 3. a bad command line, and errors with no fixed check: their own fixed line only
    argv = make(os.path.join(d, "cl"))
    bad = [["e3-screens"] + argv[:-2], ["e3-census", "-h"] + argv, ["e3-screens"] + argv + ["--jobs", argv[1]],
           ["e3-census"] + argv + ["--extra"], ["e3-census"] + [("--out" if t == "--out-dir" else t) for t in argv],
           ["e3-screen"] + argv, ["e4-frame", "--walk", "x", "--klists-sha256", "a", "--out-dir", "y", "--wal", "z"]]
    for i, a in enumerate(bad):
        check(proc(a) == (2, COMMAND_LINE + "\n", ""), f"command line {i}: the fixed line only")
    check(listing(argv[-1]) == [], "command line: nothing written")
    not_utf8 = b'{"status": "no clean draw", "x": "\xff"}\n'
    errors = [("a timing.jsonl that is not UTF-8, after reading data", "e3-census",
               file_edit(f"sealed/x/{OLD}/x-{OLD}-{CELL_DIR}-j2-c01/timing.jsonl", lambda p: wb(p, not_utf8)),
               FAILED_AFTER_READ),
              ("a pairing.jsonl that is not UTF-8, after reading data", "e3-census",
               file_edit(f"{sx}/pairing.jsonl", lambda p: wb(p, not_utf8)), FAILED_AFTER_READ),
              ("a screen job's --k that is no number or string, before reading data", "e3-screens",
               job_at(f"s-{OLD}-k11000", swap("--k", None)), FAILED)]
    for i, (what, cmd, edit, line) in enumerate(errors):
        argv = make(os.path.join(d, f"error{i:02d}"), edit)
        check(proc([cmd] + argv) == (2, line + "\n", ""), f"error {i}: {what}: the fixed line only")
        check(listing(argv[-1]) == [], f"error {i}: nothing written")

    # 4. stops while reading, and faults while writing: a held file is retried; a failure or a stop removes what the
    # run wrote, or says that it could not
    def pfx(a, *rel):
        return _norm(os.path.join(os.path.dirname(os.path.dirname(a[1])), *rel))

    faults = [("e3-screens", "a stop at the jobs file", lambda a: f"open:{_norm(a[1])},1", 2, STOPPED, None),
              ("e3-screens", "a stop at a runner DONE.json", lambda a: f"open:{pfx(a, 'sealed', 'runner')},2", 2,
               STOPPED, None),
              ("e3-screens", "a stop at a summary.json", lambda a: f"open:{pfx(a, 'sealed', 'screen')},3", 2, STOPPED,
               None),
              ("e3-census", "a stop at a census.json", lambda a: f"open:{pfx(a, 'sealed', 'x')},4", 2, STOPPED, None),
              ("e3-census", "a stop while copying", lambda a: f"open:{pfx(a, 'out')},3", 2, STOPPED, None),
              ("e3-screens", "a rename held once, then free", lambda a: "rename:held,1,0", 0, WROTE["e3-screens"],
               ["SCREENS-0bc65c2.jsonl", "SCREENS-6613304.jsonl"]),
              ("e3-census", "a rename held once, then free", lambda a: "rename:held,3,0", 0, WROTE["e3-census"],
               sorted(["PAIRING-0bc65c2.jsonl", "PAIRING-6613304.jsonl"] + view_all)),
              ("e3-screens", "an error at the second rename", lambda a: "rename:error,2,0", 2, FAILED_AFTER_READ,
               None),
              ("e3-census", "a copy that does not hash back", lambda a: "corrupt:", 2,
               f"{REFUSED_AFTER_READ}{hash_back})", None),

              ("e3-census", "a stop at the view's rename", lambda a: "rename:stop,3,0", 2, STOPPED, None),
              ("e3-screens", "an error, with the clean-up held", lambda a: "rename:error,2,1", 2, LEFT,
               ["SCREENS-0bc65c2.jsonl", "SCREENS-6613304.jsonl.tmp"]),
              ("e3-census", "an error at the view's rename, with the clean-up held", lambda a: "rename:error,3,1", 2,
               LEFT, None)]
    for i, (cmd, what, fault, want_rc, want_line, want_left) in enumerate(faults):
        argv = make(os.path.join(d, f"fault{i:02d}"))
        check(proc([cmd] + argv, AFTER, fault(argv)) == (want_rc, want_line + "\n", ""),
              f"fault {i} ({cmd}: {what}): the fixed line")
        got = listing(argv[-1])
        check(got == (want_left or []) if want_left is not None or want_line != LEFT else got != [],
              f"fault {i} ({cmd}: {what}): the files left")
    # e4-frame: a stop while writing removes what it wrote
    wd = os.path.join(d, "walk-fault")
    os.makedirs(os.path.join(wd, "out"))
    p = wj(os.path.join(wd, "E4-WALK.json"), walk)
    check(proc(["e4-frame", "--walk", p, "--klists-sha256", kl_sha, "--out-dir", os.path.join(wd, "out")], AFTER,
               "rename:stop,1,0") == (2, STOPPED + "\n", "") and os.listdir(os.path.join(wd, "out")) == [],
          "e4-frame: a stop at the rename leaves nothing")

    if not tmp:
        shutil.rmtree(base, ignore_errors=True)
    if fails:
        print(f"{TOOL} selftest: FAIL ({len(fails)})")
        for f in fails:
            print("  -", f)
        return 1
    print(f"{TOOL} selftest: OK (e3-screens, e3-census and e4-frame on fake folders, read back by e3_analyses and "
          f"e4_analysis; {len(refusals) + len(walk_refusals)} refusals, {len(bad)} bad command lines, {len(errors)} "
          f"unexpected errors and {len(faults) + 1} stops and faults, each run as a process; development k only)")
    return 0


# ---------------------------------------------------------------------------------------------------------- CLI


def main(argv=None, _now=None) -> int:
    """``_now`` (the selftest only; not on the command line): the time the cut-off check reads."""
    args = sys.argv[1:] if argv is None else list(argv)
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter,
                                 allow_abbrev=False)
    sp = ap.add_subparsers(dest="cmd", required=True)
    for c in ("e3-screens", "e3-census"):
        a = sp.add_parser(c, add_help=False, allow_abbrev=False)
        for f in ("jobs", "jobs-sha256", "repl-jobs", "repl-jobs-sha256", "subsample", "subsample-sha256",
                  "subsample-ext", "subsample-ext-sha256", "replacements", "replacements-sha256", "runner-out",
                  "repl-runner-out", "out-dir"):
            a.add_argument(f"--{f}", required=True)
    a = sp.add_parser("e4-frame", add_help=False, allow_abbrev=False)
    for f in ("walk", "klists-sha256", "out-dir"):
        a.add_argument(f"--{f}", required=True)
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
        print(run(a.cmd, a, _now or dt.datetime.now(dt.UTC)))
    except Refused as e:
        print(f"{REFUSED}{e})")
        return 2
    except AfterRead as e:
        print(f"{REFUSED_AFTER_READ}{e})")
        return 2
    except AfterError:
        print(FAILED_AFTER_READ)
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
