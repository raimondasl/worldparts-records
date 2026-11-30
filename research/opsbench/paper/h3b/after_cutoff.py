"""H3b: the runs after the stage-1 cut-off, in order, with their checks (AMENDMENTS-H3B.md, amendment 2).

Standard library only. It composes every command line from committed records and the code's naming rules, finds the
inputs that depend on results itself (E2's optional runs, E4's AV-min and labeller files), runs the steps in order
with each step's stdout and stderr in files, and writes only fixed lines. It analyses nothing: the steps are the
frozen counter, analyses and scorer, amendment 1's full_verdicts.py and this amendment's analysis_inputs.py. Every
path and hash below is a constant, with its source.

    plan [--out FILE]   the steps as the committed plan file AFTER-CUTOFF-PLAN.txt gives them, byte for byte (on
                        stdout too): for each step, its working folder, environment, argv, stdout and stderr files,
                        and when it runs. It reads only committed list files (SUBSAMPLE-H3A.json,
                        SCOPE-H3A-REPL-b02.jsonl, REPLACEMENTS-E3.json), and nothing under D:/. Inputs whose existence
                        depends on results appear in it only as patterns, never as found paths.
    check [--research DIR]  the checks of amendment 2 item 3, except the time: the checkouts, the SHA-256 of every
                        script a step runs and of every fixed input, the paths that must exist (by full path, and the
                        E4 AV-min job folders' count), the analysis folder (created if missing; none of the outputs in
                        it), each tool's start with its step's environment (--help), the plan file, and that the
                        driver's end marker does not exist. It prints "after_cutoff check: pass", or
                        "after_cutoff check: fail (<checks>)" with the checks named in fixed words: never a value, a
                        size or a path it found. --research (before the merge only): the checkout whose scripts and
                        plan file are checked, in place of research main.
    run                 refuses before the cut-off, once its log exists, or when a check fails (the end marker's
                        among them); runs the self-tests (into a folder of their own, outside the analysis folder);
                        then opens its log and runs the steps of amendment 2 item 4 in order. Each step is one
                        process, started without a shell, with stdin the null device, from research main, with
                        stdout and stderr in new files. The console gets two lines, one at the start and one at the
                        end. Every other line is appended to D:/worldparts-data/h3b-stage1/after-cutoff-lines.txt:
                        for each step "<step>: started" and then "<step>: exit <code>", or "<step>: not run
                        (<reason>)"; for full_verdicts.py and analysis_inputs.py also the line the script printed
                        when that line cannot depend on the data (its success line, a refusal before it read any job,
                        runner or walk folder, a bad command line, a stop, or analysis_inputs.py's unexpected error
                        before reading data), otherwise a fixed line in its place; and the slip rule's line. No line
                        names a path or a number of paths that it found, or anything read from a file in the analysis
                        folder other than the slip rule's counts. Once a run that opened its log ends in a way the
                        driver sees, it creates the end marker D:/worldparts-data/h3b-stage1/after-cutoff-ended.txt.
    selftest [--tmp DIR]  fake folders and stand-in scripts only (development k): the plan, each check, and run's
                        lines, files, stop rules and scorer flags for each pattern of failures.

Exit codes: 0 when check passes, or when run has reached the scorer's step (whatever the steps' exits); 2 on a
refusal, a failed check, a stop, or an error of the driver itself (one fixed line, nothing retried or resumed).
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
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def _load(name: str, folder: str = HERE):
    spec = importlib.util.spec_from_file_location(f"h3b_{name}", os.path.join(folder, f"{name}.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


OC = _load("outcomes")

# ------------------------------------------------------------------------------------- the constants (item 2)

# PREREG-H3B 11.2 item 1, moved earlier by AMENDMENTS-H3B.md amendment 2 item 11
CUT_OFF = dt.datetime(2026, 10, 29, 12, 0, tzinfo=dt.UTC)
AT = CUT_OFF.strftime("%Y-%m-%dT%H:%M:%SZ")  # the counter's --at: the cut-off in its form (h3b_stage1.py 338-346)
E2_MUT_TAGS = ("m1-2hz", "m1b-2hz", "m1-1hz", "m1b-1hz")  # h3b_stage1.py (bd96ffa) E2_OPS, E2_DOSES, dose_label
E4_N = 60  # E4 draws 1-60, each with one AV-min job (PREREG-H3B 8.1; H3B-RUNLOG.md, 2026-10-27, build b006)
DATA = "D:/worldparts-data"


def real() -> dict:
    """The real paths and pins. A test passes its own dict of the same keys."""
    R = "C:/Users/raimo/world-model/reports/opsbench/paper/h3b"  # research main (amendment 1 item 2)
    H = "C:/Users/raimo/world-model/_work/h3a-run/opsbench/paper/h3a"  # H3a's list files (H3a amendment 2)
    return dict(
        py="D:/worldparts-data/mutation/venv-branch/Scripts/python.exe",  # the predictions file, section 1
        R=R, H=H, h_branch="claude/h3a-run",  # H: H3a amendment 2; its branch: amendment 1 item 2
        OB="C:/Users/raimo/world-model/_work/opsbench-h3b",  # OPSBENCH-H3B-COMMIT.txt; H3B-RUNLOG.md line 176
        ob_commit="bd96ffa3c1cff1ff00f3c04ad89d1b5726400c8d",  # OPSBENCH-H3B-COMMIT.txt
        A=f"{DATA}/h3b-stage1/analysis",  # amendment 1 item 2
        T=f"{DATA}/h3b-stage1/analysis-selftests",  # the self-tests' folders, outside the analysis folder
        lines=f"{DATA}/h3b-stage1/after-cutoff-lines.txt",  # run's printed lines, outside the analysis folder
        ended=f"{DATA}/h3b-stage1/after-cutoff-ended.txt",  # made when a run that opened its log has ended
        M=f"{DATA}/mutation/reported", V=f"{DATA}/avmin/reported", L=f"{DATA}/labeller/reported",  # reported_k.py
        G=f"{DATA}/avmin/regrade",  # h3b_stage1.py regrade_argv: <data>/avmin/regrade/<run>-tfit/regrade.jsonl
        C=f"{DATA}/census",  # H3a's census folders (amendment 1 item 2: census/h3a-full; H3a amendment 2)
        config=f"{DATA}/h3b-stage1/STAGE1-s1.json", runner=f"{DATA}/h3b-stage1/s1/runner",  # H3B-RUNLOG.md, 2026-10-27
        first_job="e3y-head-k02448",  # stage 1's first job (H3B-RUNLOG.md, 2026-10-25)
        # the committed copy and its file SHA-256 (H3B-RUNLOG.md, 2026-10-26, 00:02Z)
        kl=f"{R}/KLISTS-H3B.json", klsha="a19a8e57852f2f7695e444e8ab436393ea08841341bb15e42d72b6adbbbb4e6b",
        sub=(2448, 1126, 1306, 1152, 2163, 2982, 2027, 1854, 1891, 2760, 1054, 1702, 2147, 2824, 2542, 2683, 1072,
             2976, 2512, 1182, 2155, 2896, 2474),  # SUBSAMPLE-H3A.json sub, in order
        rep=(1430, 1515, 1587, 2038, 2686, 1784, 2040, 2086, 2118, 2678, 2098, 2456, 2944, 1424),  # REPLACEMENTS-E3
        kept9=(1306, 2982, 2027, 1854, 1891, 2760, 1054, 1182, 2155),  # WALK-E3.md rows 3, 6-11, 20 and 21
        e4_n=E4_N,
        pins_r={  # research main
            # FREEZE-H3B.sha256's lines; the analysis scripts' are also the cells file's pins
            "score_h3b.py": "20cc4846a896329e00b763e62cdb6c7254943d0f1cddbaf074c694ca82c91067",
            "cells-h3b-stage1.json": "34320ab00a24efc3682381cc78375ad2240fb4dd99ae115f91091833551d95b3",
            "outcomes.py": "f561bc90f7d8ff9c8385616be88b774db0a8aa802183c0f74a376eb04d93f9f7",
            "e2_analysis.py": "5fa88bfe317b9a184bdf00ff1bf347dda0e5b00d9dce3d3cdbbb669192d3891d",
            "e3_analyses.py": "d374f09ae2bff40d8b208defbece15b9cf581bb8a77f6c97ed63151aca9db927",
            "e4_analysis.py": "8ce4709cad4d8bb56231d5ef6f4fa5ae7d3e05d6552b15a777e561d4367585cf",
            "e2_zones.py": "d40fb82016722c33ec9e6988f2fd35d349c75aac7eae4a03096e7ed015ed2ac9",
            "xweights.py": "560e94de0eab5b7c55b285db1aa2a431e69aa7197fb8c282d4e19e30245f8175",
            "klists_h3b.py": "e051b8ff4f710c4326dea5e766fd45e39b1d47e55c62f419ccc31be84c5a19e7",
            # klists_h3b.py line 53, H3A_KLISTS_SHA256 (FREEZE-H3A.sha256's line paper/h3a/klists.py)
            "../h3a/klists.py": "7ca044a68494c11eb1ea990a75eac2900fccaf0cb723067e242d699198cdc7fc",
            # amendment 1 item 2 and amendment 2 item 5, each with its cut-off moved by amendment 2 item 11
            "full_verdicts.py": "55c101330d521752c3caa549792761a9159ca88eeb6a8620877d243d224b8657",
            "analysis_inputs.py": "66f4b8814b5d443813594a074289249a52d30ae039a996676ab9b0f7e5fa179d",
            # H3B-RUNLOG.md, 2026-10-26, 00:02Z: the file SHA-256 (not the digest 1ff47b43...)
            "KLISTS-H3B.json": "a19a8e57852f2f7695e444e8ab436393ea08841341bb15e42d72b6adbbbb4e6b",
            # H3B-RUNLOG.md, 2026-10-26, 13:16:41Z: the config's committed copy
            "stage1/STAGE1-s1.json": "7e837bec6e23d48f0bad1349826fa552f40bc771c39abb3a59d8df0ee49f8404",
            # FREEZE-H3B.sha256's lines paper/h3b/walk-e3/...
            "walk-e3/REPLACEMENTS-E3.json": "320626e6d364fc8207f372395fa16b23432244fcec1b21ab44378196c4bc89a7",
            "walk-e3/SUBSAMPLE-EXT.json": "5db18cf2dd9ea561268835c00e347791498902d601ceb75767e20e6222f0e031",
        },
        pins_ob={  # the frozen opsbench worktree: FREEZE-H3B.sha256's opsbench lines
            "research/h3b_stage1.py": "a3c10f22a3161d9e97b8318437ec1ea9aa066e9a302d6edb395ce88eb8a0771f",
            "research/e4_scope.py": "ce67a5d5cf7209b58691492e0e95eecebb3a597fbe33351a51fd5e2ab4d2160c",
            "research/e2_census.py": "ed00c8283c2416006b63bddb5a1d483ed09f220256dba9e7021e791b16376b75",
            "research/e2_reported.py": "47fce11451995ba424b6a677ab825debb77bbf4e6eb25be443221b188d82c8de",
            "research/reported_k.py": "5cce062b3368f482ee2078be82312054b744e054544bc2fb6d8b557526bd0ba2",
            "research/e2_screen.py": "81f39ab1e062745531e745b3ae6ea7344030d24342db826a180ac252d0b89828",
        },
        fixed={  # inputs outside research main, each at its logged SHA-256
            # H3B-RUNLOG.md, 2026-10-26, 13:16:41Z: the stage-1 config
            f"{DATA}/h3b-stage1/STAGE1-s1.json": "7e837bec6e23d48f0bad1349826fa552f40bc771c39abb3a59d8df0ee49f8404",
            # H3B-RUNLOG.md, 2026-10-26, 00:02Z: the working copy, byte-identical to the committed one
            f"{DATA}/h3b-stage1/klists/KLISTS-H3B.json":
                "a19a8e57852f2f7695e444e8ab436393ea08841341bb15e42d72b6adbbbb4e6b",
            # the config's subsample path (STAGE1-s1.json, subsample.path), the hand-over copy; FREEZE-H3B.sha256's
            # line h3a-lists:SUBSAMPLE-H3A.json
            f"{DATA}/h3b-handoff/from-operator/SUBSAMPLE-H3A.json":
                "ed0d702a6a46b9b8cf04dcfbf719337a31e9784ad82e0417651151dcbdd68549",
            # H3B-RUNLOG.md, 2026-10-26, the writer's second run: SUBSAMPLE-EXT.json and the manifest
            f"{DATA}/avmin/reported/e3-draws-s1-rep/SUBSAMPLE-EXT.json":
                "5db18cf2dd9ea561268835c00e347791498902d601ceb75767e20e6222f0e031",
            f"{DATA}/avmin/reported/e3-draws-s1-rep/e3-draws-manifest.json":
                "bdde728ff1abac2a93adf234772a807778a70d59c02b3f8c176c2dc7c33012f9",
            # H3B-RUNLOG.md, 2026-10-27, "The last build's inputs": the three regrade files
            f"{DATA}/avmin/regrade/e4-avmin-s1-tfit/regrade.jsonl":
                "e5bc165c510f77e67f7664ef510d618542c348d0d556a3d06d0af10f402229ce",
            f"{DATA}/avmin/regrade/e2-avmin-s1-tfit/regrade.jsonl":
                "5ed2fee765e8298070b2b20121ee5658c4aaa2eace7131763ff1b16acfb4d92f",
            f"{DATA}/avmin/regrade/e3w-head-s1-tfit/regrade.jsonl":
                "11b4ab1041dc2299f0b2dbadba603d0f07eb9e8ebd9487cb20b07208657806e6",
            # FREEZE-H3B.sha256's line h3a-lists:SUBSAMPLE-H3A.json
            f"{H}/SUBSAMPLE-H3A.json": "ed0d702a6a46b9b8cf04dcfbf719337a31e9784ad82e0417651151dcbdd68549",
            # FREEZE-H3B.sha256's line paper/h3b/walk-e3/SUBSAMPLE-EXT.json (the walk's copy; the same bytes)
            f"{H}/SUBSAMPLE-EXT.json": "5db18cf2dd9ea561268835c00e347791498902d601ceb75767e20e6222f0e031",
            # FREEZE-H3B.sha256's line h3a-lists:SCOPE-H3A-REPL-b02.jsonl; AMENDMENTS-H3A.md, the addendum
            f"{H}/SCOPE-H3A-REPL-b02.jsonl": "59c7bea9a583538f0d30b59250c6f77eb049e958d34ef521468c895cc26dc382",
            # FREEZE-H3B.sha256's line h3a-lists:JOBS-H3A.json; PREREG-H3B.md section 3's table
            f"{H}/JOBS-H3A.json": "8f7181658e030cc01ec520ee88ba7664469b828dfc0009771b73e2904100f2ea",
            # AMENDMENTS-H3A.md, the addendum: JOBS-H3A-REPL.json as committed and pushed
            f"{H}/JOBS-H3A-REPL.json": "eea446591139386481f88e038cd23b7c3cd333ddd9db5c444a1b1146ae5288c9",
            # FREEZE-H3B.sha256's line h3a-lists:JOBS-H3A-FULL.json; amendment 1 item 2
            f"{H}/JOBS-H3A-FULL.json": "f650d4bc520fde500c29b054d121c3dcfb793624f80339ac1b95f0e9d69b6ed7",
        })


# The lines of full_verdicts.py (amendment 1) and analysis_inputs.py that run may show before the scorer: their
# success lines, their refusals before they read any job or runner folder, a bad command line, a stop, and
# analysis_inputs.py's unexpected error before reading data. Any other line (a refusal or an error after reading data,
# or a file left) is shown only as SHOWN_NOT: which check fails, or whether an error comes, once data has been read
# could hint at the data.
FV_OK = "full_verdicts: wrote FULL-0bc65c2.jsonl and FULL-6613304.jsonl, 5 lines each"
# full_verdicts.py's refusals before it reads a job or runner folder: write() up to build(), _sha_json, and read_jobs
# with _opt, which read the jobs and subsample files only (full_verdicts.py lines 95-106, 120-160, 202-214)
FV_PRE_READ = frozenset(
    [f"it is before the cut-off, {AT}",
     *(f"the {w} file {x}" for w in ("jobs", "subsample") for x in (
         "cannot be read", "is not JSON")), *(f"the {w} file's SHA-256 is not the value passed" for w in (
             "jobs", "subsample")),
     "the subsample file is not a complete record, or a full-gate k is outside it",
     "--out-dir is not an existing folder", "an output file exists already: nothing is overwritten",
     "the jobs file is not a list, or the subsample's full-gate k are empty or repeated",
     "a job is not a name and a command", "a job is not a full-gate job",
     "a job's --subsample-sha256 is not the value passed", "a job's --k is not a number",
     "a job's version is not one of the two E3 versions", "a job's name does not match its version and k",
     "a job's k is not a full-gate k", "two jobs for one version and k", "a job's --out is not an absolute path",
     "the jobs do not hold every full-gate k at both versions",
     *(f"a job's command does not give {f} once" for f in ("--stage", "--subsample-sha256", "--version-src", "--k",
                                                           "--out"))])
AI_OK = {"e3-screens": "analysis_inputs e3-screens: wrote SCREENS-0bc65c2.jsonl and SCREENS-6613304.jsonl",
         "e3-census": "analysis_inputs e3-census: wrote PAIRING-0bc65c2.jsonl, PAIRING-6613304.jsonl and census-view",
         "e4-frame": "analysis_inputs e4-frame: wrote E4-FRAME.jsonl"}
FIXED_FAIL = {t: (f"{t}: failed (an unexpected error; nothing is shown)", f"{t}: stopped (nothing is shown)",
                  f"{t}: failed, and a file this run wrote may be left in --out-dir (nothing is shown)",
                  f"{t}: refused (the command line; nothing was read)") for t in ("full_verdicts", "analysis_inputs")}
# shown before the scorer: a stop and a bad command line; full_verdicts.py's error may come after reading, so not it
SHOWN_FAIL = {"full_verdicts": FIXED_FAIL["full_verdicts"][1::2],
              "analysis_inputs": (FIXED_FAIL["analysis_inputs"][0],) + FIXED_FAIL["analysis_inputs"][1::2]}
SHOWN_NOT = "a line that is not shown before the scorer (it was printed after reading data)"
LOG = "after-cutoff.jsonl"


class Stop(Exception):
    """run stops: its message is a fixed line."""


# ------------------------------------------------------------------------------------------------- the steps


def _env_text(add: dict) -> str:
    """The step's environment: the driver's own, with PYTHONPATH removed and these variables set."""
    pp = f"PYTHONPATH={add['PYTHONPATH']}" if "PYTHONPATH" in add else "PYTHONPATH removed"
    return "the driver's environment, with " + "; ".join([pp] + [f"{k}={v}" for k, v in add.items()
                                                              if k != "PYTHONPATH"])



def _sha(path: str):
    try:
        with open(path, "rb") as fh:
            return hashlib.sha256(fh.read()).hexdigest()
    except OSError:
        return None


def steps(P: dict) -> list:
    """The steps of amendment 2 item 4, in order. A step's argv holds strings and three kinds of placeholder:
    ("tags", [tokens with {T}]) for each optional E2 tag whose runs exist; ("files", flag, folder, name) for each
    k<5 digits> job folder of a run, in name order; ("if", condition, [tokens]) when an earlier step went well."""
    py, R, OB, A, M, V, L, G, C, H = (P[x] for x in ("py", "R", "OB", "A", "M", "V", "L", "G", "C", "H"))
    PYF = [py, "-B", "-P"]
    base = {"PYTHONDONTWRITEBYTECODE": "1", "PYTHONIOENCODING": "utf-8"}
    kl, klsha = P["kl"], P["klsha"]
    lists = ["--jobs", f"{H}/JOBS-H3A.json", "--jobs-sha256", P["fixed"][f"{H}/JOBS-H3A.json"],
             "--repl-jobs", f"{H}/JOBS-H3A-REPL.json", "--repl-jobs-sha256", P["fixed"][f"{H}/JOBS-H3A-REPL.json"],
             "--subsample", f"{H}/SUBSAMPLE-H3A.json", "--subsample-sha256", P["fixed"][f"{H}/SUBSAMPLE-H3A.json"],
             "--subsample-ext", f"{H}/SUBSAMPLE-EXT.json", "--subsample-ext-sha256",
             P["fixed"][f"{H}/SUBSAMPLE-EXT.json"], "--replacements", f"{R}/walk-e3/REPLACEMENTS-E3.json",
             "--replacements-sha256", P["pins_r"]["walk-e3/REPLACEMENTS-E3.json"],
             "--runner-out", f"{C}/sealed-h3a/runner", "--repl-runner-out", f"{C}/h3a-repl/runner", "--out-dir", A]
    lab = ([f"{L}/e3y-0bc65c2-s1/k{k:05d}/records.jsonl" for k in P["sub"]]
           + [f"{L}/e3y-head-s1/k{k:05d}/records.jsonl" for k in list(P["sub"]) + list(P["rep"])])
    avm = [f"{V}/e3w-head-s1/k{k:05d}/results.jsonl" for k in list(P["kept9"]) + list(P["rep"])]

    def step(sid, block, argv, out, err=None, env=None, capture=None, needs=(), runs=None):
        return dict(id=sid, block=block, argv=argv, out=out, err=err or out[:-4] + ".err", env=dict(base, **(env or {})),
                    capture=capture, needs=list(needs), runs=runs)

    tst = "{S}"  # the self-tests' folder: <T>/<the run's start, UTC>
    out = [
        step("selftest-score", "self-tests", PYF + ["score_h3b.py", "selftest", "--tmp", f"{tst}/score"],
             f"{tst}/selftest-score.out", capture="selftest"),
        step("selftest-full-verdicts", "self-tests", PYF + ["full_verdicts.py", "selftest", "--tmp", f"{tst}/fv"],
             f"{tst}/selftest-full-verdicts.out", capture="selftest"),
        step("selftest-analysis-inputs", "self-tests", PYF + ["analysis_inputs.py", "selftest", "--tmp",
                                                              f"{tst}/ai"],
             f"{tst}/selftest-analysis-inputs.out", capture="selftest"),
        step("count", "the counter", PYF + [f"{OB}/research/h3b_stage1.py", "count", "--config", P["config"],
                                            "--runner-out", P["runner"], "--at", AT, "--json", f"{A}/CPU.json"],
             f"{A}/count.out", env={"PYTHONPATH": OB}),
        step("e2-screens", "E2", PYF + [f"{OB}/research/e2_screen.py", "collect", "--run", "e2-screen-{T}-s1"],
             f"{A}/e2-screens-{{T}}.out", runs="each"),
        step("e2-collect", "E2", PYF + [
            "e2_analysis.py", "collect",
            *[t for tag in E2_MUT_TAGS for t in ("--e2-run", f"{M}/e2-{tag}-s1")],
            "--screen-run", f"{M}/e2-screen-clean-s1", ("tags", ["--screen-run", f"{M}/e2-screen-{{T}}-s1"]),
            "--scope-run", f"{M}/e2-scope-s1",
            "--avmin-run", f"{V}/e2-avmin-clean-s1", ("tags", ["--avmin-run", f"{V}/e2-avmin-{{T}}-s1"]),
            "--avmin-regrade", f"{G}/e2-avmin-s1-tfit/regrade.jsonl",
            "--labeller-run", f"{L}/e2-lab-clean-s1", ("tags", ["--labeller-run", f"{L}/e2-lab-{{T}}-s1"]),
            "--census-run", f"{M}/e2-diff-clean-s1", ("tags", ["--census-run", f"{M}/e2-diff-{{T}}-s1"]),
            "--out", f"{A}/e2-collect"], f"{A}/e2-collect.out", needs=["e2-screens"]),
        step("e2", "E2", PYF + ["e2_analysis.py", "analyse", "--run", f"{A}/e2-collect",
                                "--scope", f"{A}/e2-collect/scope.jsonl", "--avmin", f"{A}/e2-collect/avmin.jsonl",
                                "--labeller", f"{A}/e2-collect/labeller.jsonl",
                                "--census", f"{A}/e2-collect/census.jsonl", "--doses", "1,2", "--klists", kl,
                                "--klists-sha256", klsha, "--out", f"{A}/E2.json"], f"{A}/e2.out",
             needs=["e2-collect"]),
        step("full-verdicts", "E3", PYF + [
            "full_verdicts.py", "write", "--jobs", f"{H}/JOBS-H3A-FULL.json", "--jobs-sha256",
            P["fixed"][f"{H}/JOBS-H3A-FULL.json"], "--subsample", f"{H}/SUBSAMPLE-H3A.json", "--subsample-sha256",
            P["fixed"][f"{H}/SUBSAMPLE-H3A.json"], "--runner-out", f"{C}/h3a-full/runner", "--out-dir", A],
             f"{A}/full_verdicts.out", capture="full_verdicts"),
        step("e3-screens", "E3", PYF + ["analysis_inputs.py", "e3-screens"] + lists, f"{A}/e3-screens.out",
             capture="analysis_inputs"),
        step("e3-census", "E3", PYF + ["analysis_inputs.py", "e3-census"] + lists, f"{A}/e3-census.out",
             capture="analysis_inputs"),
        step("assemble", "E3", PYF + [
            "e3_analyses.py", "assemble", "--subsample", f"{H}/SUBSAMPLE-H3A.json", "--subsample-sha256",
            P["fixed"][f"{H}/SUBSAMPLE-H3A.json"], "--scope", f"{H}/SCOPE-H3A-REPL-b02.jsonl",
            "--replacements", f"{R}/walk-e3/REPLACEMENTS-E3.json",
            ("if", "e3-census", ["--pairing", f"0bc65c2={A}/PAIRING-0bc65c2.jsonl",
                                 "--pairing", f"6613304={A}/PAIRING-6613304.jsonl",
                                 "--census-root", f"{A}/census-view"]),
            ("if", "e3-screens", ["--screens", f"0bc65c2={A}/SCREENS-0bc65c2.jsonl",
                                  "--screens", f"6613304={A}/SCREENS-6613304.jsonl"]),
            ("if", "full-verdicts", ["--full", f"0bc65c2={A}/FULL-0bc65c2.jsonl",
                                     "--full", f"6613304={A}/FULL-6613304.jsonl"]),
            *[t for p in lab for t in ("--labeller", p)], *[t for p in avm for t in ("--avmin", f"6613304={p}")],
            "--avmin-regrade", f"{G}/e3w-head-s1-tfit/regrade.jsonl", "--out", f"{A}/E3-DRAWS.jsonl"],
             f"{A}/assemble.out"),
        step("analyse", "E3", PYF + ["e3_analyses.py", "analyse", "--draws", f"{A}/E3-DRAWS.jsonl", "--out",
                                     f"{A}/E3.json"], f"{A}/analyse.out", needs=["assemble"]),
        step("e4-walk", "E4", PYF + [f"{OB}/research/e4_scope.py", "walk", "--block", "E4", "--klists", kl,
                                     "--klists-sha256", klsha, "--scope-run", "e4-scope-s1", "--json",
                                     f"{A}/E4-WALK.json"], f"{A}/e4-walk.out"),
        step("e4-frame", "E4", PYF + ["analysis_inputs.py", "e4-frame", "--walk", f"{A}/E4-WALK.json",
                                      "--klists-sha256", klsha, "--out-dir", A], f"{A}/e4-frame.out",
             capture="analysis_inputs", needs=["e4-walk"]),
        step("e4", "E4", PYF + ["e4_analysis.py", "analyse", "--frame", f"{A}/E4-FRAME.jsonl", "--klists", kl,
                                "--klists-sha256", klsha, ("files", "--avmin", f"{V}/e4-avmin-s1", "results.jsonl"),
                                "--avmin-regrade", f"{G}/e4-avmin-s1-tfit/regrade.jsonl",
                                ("files", "--labeller", f"{L}/e4-lab-s1", "records.jsonl"), "--prefix", str(E4_N),
                                "--out", f"{A}/E4.json"], f"{A}/e4.out", needs=["e4-frame"]),
        step("score", "the scorer", PYF + [
            "score_h3b.py", "score", ("if", "e2", ["--e2", f"{A}/E2.json"]),
            ("if", "e3", ["--e3-draws", f"{A}/E3-DRAWS.jsonl", "--e3", f"{A}/E3.json"]),
            ("if", "e4", ["--e4", f"{A}/E4.json"]), ("if", "cpu", ["--cpu", f"{A}/CPU.json"]),
            "--klists-sha256", klsha, "--json-out", f"{A}/SCORE-H3B-STAGE1.json"], f"{A}/score.out"),
    ]
    return out


# The conditions of the ("if", ...) placeholders, and what each needs.
CONDITIONS = {
    "e3-census": "analysis_inputs.py e3-census exited 0 with its success line",
    "e3-screens": "analysis_inputs.py e3-screens exited 0 with its success line",
    "full-verdicts": "full_verdicts.py exited 0 with its success line (amendment 1 item 3)",
    "e2": "e2-screens, e2-collect and e2 each exited 0",
    "e3": "assemble and analyse each exited 0 (amendment 1 item 3)",
    "e4": "e4-walk, e4-frame and e4 each exited 0",
    "cpu": "count exited 0 and the slip rule read CPU.json in the counter's form, with the cut-off kept",
}
OUTPUT_NAMES = ("CPU.json", "count.out", "count.err", *(f"e2-screens-{t}.{x}" for t in ("clean",) + E2_MUT_TAGS
                                                         for x in ("out", "err")),
                "e2-collect", "e2-collect.out", "e2-collect.err", "E2.json", "e2.out", "e2.err",
                "FULL-0bc65c2.jsonl", "FULL-6613304.jsonl", "FULL-0bc65c2.jsonl.tmp", "FULL-6613304.jsonl.tmp",
                "full_verdicts.out", "full_verdicts.err", "SCREENS-0bc65c2.jsonl", "SCREENS-6613304.jsonl",
                "SCREENS-0bc65c2.jsonl.tmp", "SCREENS-6613304.jsonl.tmp", "e3-screens.out", "e3-screens.err",
                "PAIRING-0bc65c2.jsonl", "PAIRING-6613304.jsonl", "PAIRING-0bc65c2.jsonl.tmp",
                "PAIRING-6613304.jsonl.tmp", "census-view", "census-view.tmp", "e3-census.out", "e3-census.err",
                "E3-DRAWS.jsonl", "assemble.out", "assemble.err", "E3.json", "analyse.out", "analyse.err",
                "E4-WALK.json", "e4-walk.out", "e4-walk.err", "E4-FRAME.jsonl", "E4-FRAME.jsonl.tmp",
                "e4-frame.out", "e4-frame.err", "E4.json", "e4.out", "e4.err", "SCORE-H3B-STAGE1.json",
                "score.out", "score.err", LOG)


def plan_text(P: dict) -> str:
    """The plan, deterministically, from the constants and the committed list files only."""
    lists = committed_lists(P)
    if (lists["sub"], lists["rep"], lists["kept9"]) != (list(P["sub"]), list(P["rep"]), list(P["kept9"])):
        raise Stop("after_cutoff plan: the committed list files do not give the subsample, the replacements and "
                   "the kept k of the constants")
    lines = ["H3b after the cut-off: the plan of after_cutoff.py run (AMENDMENTS-H3B.md, amendment 2, item 4).",
             "Every step runs as one process, without a shell, with stdin the null device, from the working folder "
             "below.", f"PY = {P['py']}", f"Working folder: {P['R']}",
             f"The self-tests' folder {{S}} = {P['T']}/<the run's start, UTC, as YYYYMMDDTHHMMSSZ>",
             "Placeholders: [for each tag T ...] stands for the tokens once for each of "
             + ", ".join(E2_MUT_TAGS) + f", in that order, whose run {P['M']}/e2-screen-T-s1 exists (amendment 2, "
             "check 5: each tag's four runs exist together or not at all); [each file ...] stands for the flag and "
             "the file once for each job folder named k and five digits, in name order; [if ...] stands for the "
             "tokens when the condition holds.", ""]
    for s in steps(P):
        lines.append(f"step {s['id']} ({s['block']})")
        if s["runs"] == "each":
            lines.append("  runs: once for T = clean, then once for each tag T of " + ", ".join(E2_MUT_TAGS)
                         + f" whose run {P['M']}/e2-screen-T-s1 exists, in that order; the step stops at the first "
                         "run that exits nonzero")
        needs = ", ".join(s["needs"]) + " (exited 0, with its success line if it prints one)" if s["needs"] else "nothing"
        lines.append(f"  needs: {needs}")
        lines.append(f"  env: {_env_text(s['env'])}")
        lines.append("  argv:")
        for t in s["argv"]:
            if isinstance(t, str):
                lines.append(f"    {t}")
            elif t[0] == "tags":
                lines.append(f"    [for each tag T ...: {' '.join(t[1]).replace('{T}', 'T')}]")
            elif t[0] == "files":
                lines.append(f"    [each file {t[1]} {t[2]}/k<5 digits>/{t[3]}]")
            else:
                lines.append(f"    [if {CONDITIONS[t[1]]}: {' '.join(t[2])}]")
        lines.append(f"  stdout: {s['out']}")
        lines.append(f"  stderr: {s['err']}")
        lines.append("")
    lines.append("step slip (the slip rule, PREREG-H3B 11.2), inside the driver, after step count: it parses CPU.json "
                 "whole and uses only at, slip.e4_finished, slip.e4_needed, slip.e2_doses_complete, "
                 "slip.e2_doses_needed and slip.moves; nothing else is printed or logged.")
    return "\n".join(lines) + "\n"


def committed_lists(P: dict) -> dict:
    """SUB, REP and KEPT9 from the committed list files (KEPT9: the subsample k of a kept plant type, by
    outcomes.plant_type of the scope file's fields, in subsample order)."""
    with open(f"{P['H']}/SUBSAMPLE-H3A.json", encoding="utf-8") as fh:
        sub = [int(k) for k in json.load(fh)["sub"]]
    with open(f"{P['R']}/walk-e3/REPLACEMENTS-E3.json", encoding="utf-8") as fh:
        rep = [int(r["k"]) for r in json.load(fh)["replacements"]]
    types = {}
    for r in OC.read_jsonl(f"{P['H']}/SCOPE-H3A-REPL-b02.jsonl"):
        if r.get("cell", "F3/G-ind") == "F3/G-ind" and r.get("status") == "ok":
            types[int(r["k"])] = OC.plant_type(r)
    return dict(sub=sub, rep=rep, kept9=[k for k in sub if types.get(k) in OC.KEPT_TYPES])


# ------------------------------------------------------------------------------------------------- the checks


def _git(repo: str, *args):
    try:
        r = subprocess.run(["git", "-C", repo, *args], capture_output=True, text=True, timeout=120,
                           env=dict(os.environ, GIT_OPTIONAL_LOCKS="0"), stdin=subprocess.DEVNULL)
    except (OSError, subprocess.SubprocessError):
        return None
    return r.stdout if r.returncode == 0 else None


def _isdir(p: str) -> bool:
    return os.path.isdir(p)


def _isfile(p: str) -> bool:
    return os.path.isfile(p)


def tags_present(P: dict) -> list:
    """The optional E2 tags whose screen run exists, in E2_MUT_TAGS order."""
    return [t for t in E2_MUT_TAGS if _isdir(f"{P['M']}/e2-screen-{t}-s1")]


def job_files(folder: str, name: str):
    """[folder/k<5 digits>/name] for each job folder named k and five digits, in name order; None when a folder
    lacks the file. Nothing in a folder is opened."""
    out = []
    for n in sorted(os.listdir(folder)):
        if re.fullmatch(r"k\d{5}", n) and _isdir(f"{folder}/{n}"):
            if not _isfile(f"{folder}/{n}/{name}"):
                return None
            out.append(f"{folder}/{n}/{name}")
    return out


def checks(P: dict, research: str = None, now: dt.datetime = None) -> list:
    """The failed checks' fixed names (empty: every check passed). research: the checkout whose scripts and plan file
    are checked (research main unless given)."""
    research = research or P["R"]
    bad = []

    def need(cond, name):
        if not cond:
            bad.append(name)

    if now is not None:
        need(now >= CUT_OFF, "the time is before the cut-off")
    # 2. the checkouts
    need(_git(P["OB"], "rev-parse", "HEAD") == P["ob_commit"] + "\n", "the opsbench worktree is not at its commit")
    need(_git(P["OB"], "status", "--porcelain", "--untracked-files=all") == "", "the opsbench worktree is not clean")
    need(_git(P["H"], "rev-parse", "--abbrev-ref", "HEAD") == P["h_branch"] + "\n",
         "the H3a run worktree is not on its branch")
    need(_git(research, "rev-parse", "HEAD") is not None, "the research checkout is not a git checkout")
    # 3. the code, and 4. the fixed inputs
    need(all(_sha(os.path.join(research, *f.split("/"))) == h for f, h in P["pins_r"].items()),
         "a research file differs from its pin")
    need(all(_sha(os.path.join(P["OB"], *f.split("/"))) == h for f, h in P["pins_ob"].items()),
         "an opsbench file differs from its pin")
    need(all(_sha(p) == h for p, h in P["fixed"].items()), "a fixed input differs from its logged SHA-256")
    # 5. the paths that must exist: code or a record names each one, and its existence follows from code or from facts
    # already logged; of the mutated E2 tags' runs only "together or not at all" is used
    A, M, V, L, C = P["A"], P["M"], P["V"], P["L"], P["C"]
    need(_isdir(P["runner"]) and _isfile(f"{P['runner']}/{P['first_job']}/DONE.json"),
         "the counter's runner folder or its first job's record is missing")
    need(all(_isdir(p) for p in [f"{M}/e2-{t}-s1" for t in E2_MUT_TAGS] + [
        f"{M}/e2-scope-s1", f"{M}/e2-screen-clean-s1", f"{V}/e2-avmin-clean-s1", f"{L}/e2-lab-clean-s1",
        f"{M}/e2-diff-clean-s1"]), "an E2 run that must exist is missing")
    need(all(len({_isdir(p) for p in (f"{M}/e2-screen-{t}-s1", f"{V}/e2-avmin-{t}-s1", f"{L}/e2-lab-{t}-s1",
                                      f"{M}/e2-diff-{t}-s1")}) == 1 for t in E2_MUT_TAGS),
         "an E2 tag's four runs do not exist together")
    need(all(_isfile(f"{L}/e3y-0bc65c2-s1/k{k:05d}/records.jsonl") for k in P["sub"])
         and all(_isfile(f"{L}/e3y-head-s1/k{k:05d}/records.jsonl") for k in list(P["sub"]) + list(P["rep"]))
         and all(_isfile(f"{V}/e3w-head-s1/k{k:05d}/results.jsonl") for k in list(P["kept9"]) + list(P["rep"])),
         "an E3 labeller or AV-min file is missing")
    e4 = job_files(f"{V}/e4-avmin-s1", "results.jsonl") if _isdir(f"{V}/e4-avmin-s1") else None
    need(_isdir(f"{V}/e4-scope-s1") and _isdir(f"{L}/e4-lab-s1") and e4 is not None and len(e4) == P["e4_n"],
         "an E4 run is missing, or E4's AV-min jobs are not its draws' number")
    need(_isdir(f"{C}/sealed-h3a/runner") and _isdir(f"{C}/h3a-repl/runner"), "an H3a runner folder is missing")
    # 6. the analysis folder: created if missing; none of the outputs exists, by full path only
    if not _isdir(A):
        try:
            os.makedirs(A)
        except OSError:
            pass
    need(_isdir(A), "the analysis folder cannot be made")
    need(not any(os.path.exists(f"{A}/{n}") for n in OUTPUT_NAMES), "an output exists in the analysis folder")
    # 7. each tool starts, with its step's environment (--help only; its output is not kept)
    for argv, env in help_runs(P, research):
        try:
            r = subprocess.run(argv, cwd=research, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                               stderr=subprocess.DEVNULL, timeout=600)
            ok = r.returncode == 0
        except (OSError, subprocess.SubprocessError):
            ok = False
        if not ok:
            bad.append("a tool does not start with its step's environment")
            break
    # 8. the plan file
    try:
        with open(os.path.join(research, "AFTER-CUTOFF-PLAN.txt"), encoding="utf-8", newline="") as fh:
            same = fh.read() == plan_text(P)
    except Exception:  # noqa: BLE001 - a list file that changed shape, or an unknown plant: not the plan
        same = False
    need(same, "the plan file is not the plan")
    need(not os.path.exists(P["ended"]), "the driver's end marker exists")
    return bad


def step_env(add: dict) -> dict:
    env = {k: v for k, v in os.environ.items() if k.upper() != "PYTHONPATH"}
    env.update(add)
    return env


def help_runs(P: dict, research: str) -> list:
    """(argv, env) of each script's --help (it loads the script and its modules, and reads no data), with the
    environment of its first step."""
    out, seen = [], set()
    for s in steps(P):
        argv = [t for t in s["argv"] if isinstance(t, str)]
        if argv[3] in seen:
            continue
        seen.add(argv[3])
        out.append((argv[:4] + ["--help"], step_env(s["env"])))
    return out


# ---------------------------------------------------------------------------------------------------- the run


def expand(argv: list, P: dict, cond: dict, T: str = None, S: str = None) -> list:
    """The step's argv for this run: placeholders filled from the folders that exist and the conditions. T: the E2
    tag of a run of e2-screens; S: the self-tests' folder."""
    out = []
    for t in argv:
        if isinstance(t, str):
            out.append(t.replace("{T}", T) if T is not None else t.replace("{S}", S) if S is not None else t)
        elif t[0] == "tags":
            for tag in tags_present(P):
                out += [x.replace("{T}", tag) for x in t[1]]
        elif t[0] == "files":
            files = job_files(t[2], t[3]) if _isdir(t[2]) else None
            if not files:
                raise Stop("missing")
            for f in files:
                out += [t[1], f]
        elif cond.get(t[1]):
            out += list(t[2])
    return out


def _line(text: bytes):
    """The one line a tool printed, or None for anything else."""
    try:
        s = text.decode("utf-8")
    except UnicodeDecodeError:
        return None
    lines = s.splitlines()
    return lines[0] if len(lines) == 1 and s.endswith("\n") else None


def shown(capture: str, sid: str, line):
    """The tool's line as run may print it, or SHOWN_NOT."""
    if line is None:
        return SHOWN_NOT
    if capture == "full_verdicts":
        ok = (line == FV_OK or line in SHOWN_FAIL["full_verdicts"] or line.startswith("full_verdicts: refused (")
              and line.endswith(")") and line[len("full_verdicts: refused ("):-1] in FV_PRE_READ)
    else:
        ok = (line == AI_OK.get(sid) or line in SHOWN_FAIL["analysis_inputs"]
              or line.startswith("analysis_inputs: refused (") and not line.startswith(
                  "analysis_inputs: refused after reading data ("))
    return line if ok else SHOWN_NOT


def read_slip(path: str):
    """(e4_finished, e4_needed, e2_doses_complete, e2_doses_needed, moves) from CPU.json, or None when the file is
    not in the counter's form. Only at and these five fields are used."""
    try:
        with open(path, encoding="utf-8") as fh:
            c = json.load(fh)
        s = c["slip"]
        v = tuple(s[k] for k in ("e4_finished", "e4_needed", "e2_doses_complete", "e2_doses_needed", "moves"))
    except (OSError, ValueError, KeyError, TypeError):
        return None
    if not (all(type(x) is int for x in v[:4]) and type(v[4]) is bool and c.get("at") == AT
            and (v[1], v[3]) == (E4_N, 2) and v[4] == (v[0] < v[1] or v[2] < v[3])):
        return None
    return v


class Runner:
    def __init__(self, P: dict, now: dt.datetime, say):
        self.P, self.now, self.say = P, now, say
        self.T = f"{P['T']}/{now.strftime('%Y%m%dT%H%M%SZ')}"
        self.log_path = f"{P['A']}/{LOG}"
        self.log = None
        self.res = {}  # step id -> (exit code, line or None)

    def write_log(self, rec: dict) -> None:
        if self.log is None:
            return
        rec = dict(rec, time_utc=dt.datetime.now(dt.UTC).strftime("%Y-%m-%dT%H:%M:%SZ"))
        self.log.write(json.dumps(rec, sort_keys=True) + "\n")
        self.log.flush()
        os.fsync(self.log.fileno())

    def one(self, s: dict, argv: list, out: str, err: str) -> tuple:
        """Runs one process; (exit code, the one line it printed when its stdout is captured)."""
        self.write_log({"event": "start", "step": s["id"], "argv": argv, "cwd": self.P["R"], "env": s["env"],
                        "stdout": out, "stderr": err})
        line = None
        with open(err, "xb") as fe:
            if s["capture"]:
                p = subprocess.run(argv, cwd=self.P["R"], env=step_env(s["env"]), stdin=subprocess.DEVNULL,
                                   stdout=subprocess.PIPE, stderr=fe)
                with open(out, "xb") as fo:
                    fo.write(p.stdout)
                line = _line(p.stdout)
            else:
                with open(out, "xb") as fo:
                    p = subprocess.run(argv, cwd=self.P["R"], env=step_env(s["env"]), stdin=subprocess.DEVNULL,
                                       stdout=fo, stderr=fe)
        self.write_log({"event": "end", "step": s["id"], "exit": p.returncode})
        return p.returncode, line

    def good(self, sid: str) -> bool:
        """The step exited 0, and printed its success line if it is full_verdicts.py or analysis_inputs.py."""
        code, line = self.res.get(sid, (None, None))
        want = FV_OK if sid == "full-verdicts" else AI_OK.get(sid)
        return code == 0 and (want is None or line == want)

    def step(self, s: dict, cond: dict) -> None:
        sid = s["id"]
        if not all(self.good(n) for n in s["needs"]):
            self.say(f"{sid}: not run (a step it needs did not go well)")
            self.write_log({"event": "not run", "step": sid})
            self.res[sid] = (None, None)
            return
        S = self.T if s["block"] == "self-tests" else None
        if s["runs"] == "each":
            self.say(f"{sid}: started")
            code = 0
            for tag in ["clean"] + tags_present(self.P):
                code, _ = self.one(s, expand(s["argv"], self.P, cond, tag), s["out"].replace("{T}", tag),
                                   s["err"].replace("{T}", tag))
                if code != 0:
                    break
            self.say(f"{sid}: exit {code}" if code == 0 else f"{sid}: a run exited nonzero (which is not shown); "
                     "the step's later runs did not run")
            self.res[sid] = (code, None)
            return
        try:
            argv = expand(s["argv"], self.P, cond, S=S)
        except Stop:
            self.say(f"{sid}: not run (an input file of a job folder is missing)")
            self.write_log({"event": "not run", "step": sid, "why": "an input file of a job folder is missing"})
            self.res[sid] = (None, None)
            return
        self.say(f"{sid}: started")
        out, err = (x.replace("{S}", S) if S else x for x in (s["out"], s["err"]))
        code, line = self.one(s, argv, out, err)
        self.say(f"{sid}: exit {code}")
        if s["capture"] in ("full_verdicts", "analysis_inputs"):
            self.say(f"{sid}: {shown(s['capture'], sid, line)}")
        self.res[sid] = (code, line)

    def run(self) -> int:
        P = self.P
        all_steps = steps(P)
        by = {s["id"]: s for s in all_steps}
        os.makedirs(self.T)
        for s in all_steps[:3]:  # the self-tests: nothing has read a result yet
            self.step(s, {})
            if self.res[s["id"]][0] != 0:
                raise Stop("after_cutoff run: stopped (a self-test did not exit 0; nothing has read a result, and "
                           "nothing more runs)")
        self.log = open(self.log_path, "x", encoding="utf-8", newline="\n")  # from here on, run runs once
        self.write_log({"event": "run", "research_head": (_git(P["R"], "rev-parse", "HEAD") or "").strip(),
                        "driver_sha256": _sha(os.path.abspath(__file__)), "plan_sha256":
                            hashlib.sha256(plan_text(P).encode("utf-8")).hexdigest()})
        cond = {}
        self.step(by["count"], cond)
        stays = f"the cut-off stays at {AT}"
        if self.res["count"][0] == 0:
            v = read_slip(f"{P['A']}/CPU.json")
            self.write_log({"event": "slip", "read": v})
            if v is None:
                self.say(f"slip rule: CPU.json is not in the counter's form; {stays} (H3B-RUNLOG, "
                         "2026-10-27T08:45:54Z); the scorer runs without --cpu")
            else:
                head = (f"slip rule (PREREG-H3B 11.2): E4 items finished {v[0]} of {v[1]}; E2 doses with every job "
                        f"finished {v[2]} of {v[3]}; ")
                if v[4]:
                    self.say(head + "the cut-off moves to 2026-11-09T11:00:00Z: nothing more runs")
                    raise Stop("after_cutoff run: stopped (the slip rule moves the cut-off; a dated amendment fixes "
                               "the runs at the new cut-off)")
                self.say(head + stays)
                cond["cpu"] = True
        else:
            self.say(f"slip rule: no counter output; {stays} (H3B-RUNLOG, 2026-10-27T08:45:54Z); the scorer runs "
                     "without --cpu")
        for sid in ("e2-screens", "e2-collect", "e2"):
            self.step(by[sid], cond)
        cond["e2"] = all(self.good(x) for x in ("e2-screens", "e2-collect", "e2"))
        for sid in ("full-verdicts", "e3-screens", "e3-census"):
            self.step(by[sid], cond)
        for sid in ("full-verdicts", "e3-screens", "e3-census"):
            cond[sid] = self.good(sid)
        for sid in ("assemble", "analyse"):
            self.step(by[sid], cond)
        cond["e3"] = all(self.good(x) for x in ("assemble", "analyse"))
        for sid in ("e4-walk", "e4-frame", "e4"):
            self.step(by[sid], cond)
        cond["e4"] = all(self.good(x) for x in ("e4-walk", "e4-frame", "e4"))
        self.step(by["score"], cond)
        given = ", ".join(f"--{c}: {'given' if cond.get(c) else 'not given'}" for c in ("e2", "e3", "e4", "cpu"))
        self.write_log({"event": "done", "conditions": cond})
        self.say(f"after_cutoff run: done; the scorer's inputs: {given.replace('--e3:', '--e3-draws and --e3:')}")
        return 0


def lines_file(path: str):
    """say() for run: each line appended to the lines file, flushed and synced to disk, so that the lines up to a stop
    survive a hard stop too. Nothing goes to the console."""
    fh = open(path, "a", encoding="utf-8", newline="\n")

    def say(s: str) -> None:
        fh.write(s + "\n")
        fh.flush()
        os.fsync(fh.fileno())
    return fh, say


def run(P: dict, now: dt.datetime, say=None) -> int:
    """run, with every line going to the lines file (and to say as well, when one is given: the self-test)."""
    fh, file_say = lines_file(P["lines"])
    out = file_say if say is None else (lambda s: (file_say(s), say(s)))
    try:
        return _run(P, now, out)
    finally:
        with contextlib.suppress(OSError):
            fh.close()


def _run(P: dict, now: dt.datetime, say) -> int:
    say(f"after_cutoff run: a run starts, {now.strftime('%Y-%m-%dT%H:%M:%SZ')}")
    if now < CUT_OFF:
        say(f"after_cutoff run: refused (it is before the cut-off, {AT})")
        return 2
    if os.path.exists(f"{P['A']}/{LOG}"):
        say("after_cutoff run: refused (its log exists: run runs once)")
        return 2
    try:
        bad = checks(P, None, now)
    except KeyboardInterrupt:
        say("after_cutoff run: stopped (a stop during the checks; nothing ran)")
        return 2
    except Exception:  # noqa: BLE001 - no message: one could name a path
        say("after_cutoff run: refused (an error of the check itself; nothing ran)")
        return 2
    if bad:
        say(f"after_cutoff run: refused (a check failed: {'; '.join(bad)})")
        return 2
    r = Runner(P, now, say)

    def end(why: str, line: str) -> int:
        # neither a failed log write nor a failed line may hide the run's end
        with contextlib.suppress(Exception):
            r.write_log({"event": "stopped", "why": why})
        with contextlib.suppress(Exception):
            say(line)
        return 2
    before = "nothing has read a result; a later run may be made under a dated amendment"
    try:
        return r.run()
    except Stop as e:
        return end(str(e), str(e))
    except KeyboardInterrupt:
        return end("a stop", "after_cutoff run: stopped (a stop; nothing that ran is repeated)" if r.log is not None
                   else f"after_cutoff run: stopped before its log (a stop; {before})")
    except Exception:  # noqa: BLE001 - its own error: no message, since one could name a path it found
        return end("an error of the driver",
                   "after_cutoff run: failed (an error of the driver itself; nothing that ran is repeated)"
                   if r.log is not None else
                   f"after_cutoff run: failed before its log (an error of the driver itself; {before})")
    finally:
        if r.log is not None:
            with contextlib.suppress(OSError):
                r.log.close()
            with contextlib.suppress(OSError), open(P["ended"], "x", encoding="utf-8", newline="\n") as fe:
                fe.write("ended\n")



# ----------------------------------------------------------------------------------------------------- selftest

_STUB = r'''import json, os, sys
root = os.environ["AFTER_CUTOFF_STUB"]
tool = os.path.basename(sys.argv[0]) + " " + (sys.argv[1] if len(sys.argv) > 1 else "")
with open(os.path.join(root, "calls.jsonl"), "a", encoding="utf-8") as fh:
    fh.write(json.dumps({"tool": tool, "argv": sys.argv[1:], "cwd": os.getcwd(),
                         "pythonpath": os.environ.get("PYTHONPATH"), "io": os.environ.get("PYTHONIOENCODING"),
                         "nobyte": os.environ.get("PYTHONDONTWRITEBYTECODE")}) + "\n")
if "--help" in sys.argv:
    print("usage: k01306 REJECT 0.42")
    sys.exit(0)
with open(os.path.join(root, "STUB.json"), encoding="utf-8") as fh:
    beh = json.load(fh).get(tool, {})
for token, code in beh.get("exit_if", {}).items():  # an exit of its own for a run whose argv holds the token
    if token in sys.argv:
        beh = dict(beh, exit=code)
for p, text in beh.get("write", {}).items():
    with open(p, "x", encoding="utf-8") as fh:
        fh.write(text)
for d in beh.get("mkdir", []):
    os.makedirs(d)
sys.stdout.write(beh.get("stdout", "result-like: k01306 REJECT, 17 of 23 accepted\n"))
sys.stderr.write("stderr: k02448 ACCEPT\n")
sys.exit(beh.get("exit", 0))
'''


def selftest(tmp=None) -> int:
    import shutil
    import tempfile

    def rmtree(p, quiet=False):
        def onexc(fn, path, exc):  # git's object files are read-only on Windows
            os.chmod(path, 0o666)
            fn(path)
        try:
            shutil.rmtree(p, onexc=onexc)
        except OSError:
            if not quiet:
                raise

    base = os.path.abspath(tmp) if tmp else tempfile.mkdtemp(prefix="after-cutoff-selftest-")
    d = os.path.join(base, "ac").replace("\\", "/")
    if os.path.exists(d):
        rmtree(d)
    fails = []
    AFTER, BEFORE = CUT_OFF + dt.timedelta(hours=2), CUT_OFF - dt.timedelta(seconds=1)
    AI = _load("analysis_inputs")

    def check(cond, what):
        if not cond:
            fails.append(what)

    def wt(path, text=""):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
        return path

    def git_repo(path, branch):
        os.makedirs(path, exist_ok=True)
        g = ["git", "-c", "user.name=selftest", "-c", "user.email=selftest@invalid", "-C", path]
        subprocess.run(g + ["init", "-q", "-b", branch], check=True, capture_output=True)
        subprocess.run(g + ["add", "-A"], check=True, capture_output=True)
        subprocess.run(g + ["commit", "-q", "-m", "fake"], check=True, capture_output=True)
        return subprocess.run(g + ["rev-parse", "HEAD"], check=True, capture_output=True, text=True).stdout.strip()

    sub, rep = (11006, 11000, 11003, 11002), (11024, 11016)
    kept = (11000, 11002)  # stations on drives and valve_flow trains: the kept types

    def make(root, tags=("m1-2hz", "m1b-1hz"), e4_n=3):
        """A fake world: research, opsbench and H3a checkouts with stand-in tools, and data folders."""
        if os.path.exists(root):
            rmtree(root)
        root = root.replace("\\", "/")
        R, OB, Hrepo, DT = f"{root}/research/h3b", f"{root}/opsbench", f"{root}/h3a-run", f"{root}/data"
        H = f"{Hrepo}/opsbench/paper/h3a"
        pins_r = {}
        for f in ("score_h3b.py", "full_verdicts.py", "analysis_inputs.py", "e2_analysis.py", "e3_analyses.py",
                  "e4_analysis.py"):
            pins_r[f] = None
            wt(f"{R}/{f}", _STUB)
        for f in ("cells-h3b-stage1.json", "outcomes.py", "e2_zones.py", "xweights.py", "klists_h3b.py",
                  "../h3a/klists.py", "KLISTS-H3B.json", "stage1/STAGE1-s1.json"):
            pins_r[f] = None
            wt(os.path.join(R, *f.split("/")), f"fake {f}\n")
        wt(f"{R}/walk-e3/REPLACEMENTS-E3.json", json.dumps({"replacements": [{"k": k, "replaces": s} for k, s in
                                                                            zip(rep, (11003, 11006))]}))
        wt(f"{R}/walk-e3/SUBSAMPLE-EXT.json", json.dumps({"status": "ok", "sub": list(rep)}))
        pins_r["walk-e3/REPLACEMENTS-E3.json"] = pins_r["walk-e3/SUBSAMPLE-EXT.json"] = None
        for f in ("h3b_stage1.py", "e4_scope.py", "e2_screen.py"):
            wt(f"{OB}/research/{f}", _STUB)
        for f in ("e2_census.py", "e2_reported.py", "reported_k.py"):
            wt(f"{OB}/research/{f}", f"fake {f}\n")
        plants = {11006: ("train", "fixed", [False]), 11000: ("station", None, [True]),
                  11003: ("station", None, [True, False]), 11002: ("train", "valve_flow", [False]),
                  11024: ("station", None, [True]), 11016: ("train", "valve_flow", [False])}
        wt(f"{H}/SUBSAMPLE-H3A.json", json.dumps({"status": "ok", "sub": list(sub), "full_gate_k": list(sub[:2])}))
        wt(f"{H}/SUBSAMPLE-EXT.json", json.dumps({"status": "ok", "sub": list(rep)}))
        wt(f"{H}/SCOPE-H3A-REPL-b02.jsonl", "".join(json.dumps({"cell": "F3/G-ind", "k": k, "status": "ok",
                                                                "attempt": 0, "archetype": a, "control": c,
                                                                "drive": dr}) + "\n"
                                                    for k, (a, c, dr) in plants.items()))
        for f in ("JOBS-H3A.json", "JOBS-H3A-REPL.json", "JOBS-H3A-FULL.json"):
            wt(f"{H}/{f}", "[]")
        ob_commit = git_repo(OB, "main")
        git_repo(Hrepo, "claude/h3a-run")
        git_repo(f"{root}/research", "main")
        A = f"{DT}/h3b-stage1/analysis"
        M, V, L, G, C = (f"{DT}/{x}" for x in ("mutation/reported", "avmin/reported", "labeller/reported",
                                              "avmin/regrade", "census"))
        fixed = {}
        for p in (f"{DT}/h3b-stage1/STAGE1-s1.json", f"{DT}/h3b-stage1/klists/KLISTS-H3B.json",
                  f"{DT}/h3b-handoff/from-operator/SUBSAMPLE-H3A.json", f"{V}/e3-draws-s1-rep/SUBSAMPLE-EXT.json",
                  f"{V}/e3-draws-s1-rep/e3-draws-manifest.json", f"{G}/e4-avmin-s1-tfit/regrade.jsonl",
                  f"{G}/e2-avmin-s1-tfit/regrade.jsonl", f"{G}/e3w-head-s1-tfit/regrade.jsonl"):
            wt(p, f"fake {os.path.basename(p)}\n")
            fixed[p] = None
        for f in ("SUBSAMPLE-H3A.json", "SUBSAMPLE-EXT.json", "SCOPE-H3A-REPL-b02.jsonl", "JOBS-H3A.json",
                  "JOBS-H3A-REPL.json", "JOBS-H3A-FULL.json"):
            fixed[f"{H}/{f}"] = None
        P = dict(py=sys.executable.replace("\\", "/"), R=R, H=H, h_branch="claude/h3a-run", OB=OB,
                 ob_commit=ob_commit, A=A, T=f"{DT}/h3b-stage1/analysis-selftests", M=M, V=V, L=L, G=G, C=C,
                 lines=f"{DT}/h3b-stage1/after-cutoff-lines.txt", ended=f"{DT}/h3b-stage1/after-cutoff-ended.txt",
                 config=f"{DT}/h3b-stage1/STAGE1-s1.json", runner=f"{DT}/h3b-stage1/s1/runner",
                 first_job="e3y-head-k11006", kl=f"{R}/KLISTS-H3B.json", klsha="b" * 64, sub=sub, rep=rep,
                 kept9=kept, e4_n=e4_n, pins_r=pins_r,
                 pins_ob={f"research/{f}": None for f in ("h3b_stage1.py", "e4_scope.py", "e2_census.py",
                                                          "e2_reported.py", "reported_k.py", "e2_screen.py")},
                 fixed=fixed)
        wt(f"{P['runner']}/{P['first_job']}/DONE.json", "{}")
        for t in E2_MUT_TAGS:
            os.makedirs(f"{M}/e2-{t}-s1")
        for p in (f"{M}/e2-scope-s1", f"{M}/e2-screen-clean-s1", f"{V}/e2-avmin-clean-s1", f"{L}/e2-lab-clean-s1",
                  f"{M}/e2-diff-clean-s1", f"{V}/e4-scope-s1", f"{C}/sealed-h3a/runner", f"{C}/h3a-repl/runner"):
            os.makedirs(p)
        for t in tags:
            for p in (f"{M}/e2-screen-{t}-s1", f"{V}/e2-avmin-{t}-s1", f"{L}/e2-lab-{t}-s1", f"{M}/e2-diff-{t}-s1"):
                os.makedirs(p)
        for k in sub:
            wt(f"{L}/e3y-0bc65c2-s1/k{k:05d}/records.jsonl", "{}\n")
        for k in sub + rep:
            wt(f"{L}/e3y-head-s1/k{k:05d}/records.jsonl", "{}\n")
        for k in kept + rep:
            wt(f"{V}/e3w-head-s1/k{k:05d}/results.jsonl", "{}\n")
        e4k = [12000 + 8 * i for i in range(e4_n)]
        for k in e4k:
            wt(f"{V}/e4-avmin-s1/k{k:05d}/results.jsonl", "{}\n")
        for k in e4k[::2]:
            wt(f"{L}/e4-lab-s1/k{k:05d}/records.jsonl", "{}\n")
        os.makedirs(f"{L}/e4-lab-s1/bundles")
        # the pins, now that the files exist
        P["pins_r"] = {f: _sha(os.path.join(R, *f.split("/"))) for f in pins_r}
        P["pins_ob"] = {f: _sha(f"{OB}/{f}") for f in P["pins_ob"]}
        P["fixed"] = {p: _sha(p) for p in fixed}
        wt(f"{R}/AFTER-CUTOFF-PLAN.txt", plan_text(P))
        subprocess.run(["git", "-c", "user.name=selftest", "-c", "user.email=selftest@invalid", "-C",
                        f"{root}/research", "add", "-A"], check=True, capture_output=True)
        subprocess.run(["git", "-c", "user.name=selftest", "-c", "user.email=selftest@invalid", "-C",
                        f"{root}/research", "commit", "-q", "-m", "plan"], check=True, capture_output=True)
        return P, root, e4k

    def stub(root, beh):
        wt(f"{root}/STUB.json", json.dumps(beh))

    def calls(root):
        p = f"{root}/calls.jsonl"
        if not os.path.exists(p):
            return []
        with open(p, encoding="utf-8") as fh:
            return [json.loads(x) for x in fh if x.strip()]

    def cpu(P, moves=False, e4=60, e2=2, at=AT):
        return {"h3b_stage1.py count": {"write": {f"{P['A']}/CPU.json": json.dumps(
            {"at": at, "slip": {"e4_finished": e4, "e4_needed": 60, "e2_doses_complete": e2, "e2_doses_needed": 2,
                                "moves": moves, "verdict": "k01306", "doses": {"2": {"missing": ["k01306"]}}},
             "e4_items": [{"k": 1306, "decision": "REJECT"}], "steps": []})}}}

    def good(P):
        A = P["A"]
        return {"score_h3b.py selftest": {"stdout": "selftest OK\n"},
                "full_verdicts.py selftest": {"stdout": "OK\n"}, "analysis_inputs.py selftest": {"stdout": "OK\n"},
                **cpu(P), "full_verdicts.py write": {"stdout": FV_OK + "\n"},
                "analysis_inputs.py e3-screens": {"stdout": AI_OK["e3-screens"] + "\n"},
                "analysis_inputs.py e3-census": {"stdout": AI_OK["e3-census"] + "\n"},
                "analysis_inputs.py e4-frame": {"stdout": AI_OK["e4-frame"] + "\n"},
                "e2_analysis.py collect": {"mkdir": [f"{A}/e2-collect"]}}

    def go(P, root, beh, now=AFTER):
        """run, with its lines also kept here: (exit code, the lines after the first)."""
        stub(root, beh)
        buf = io.StringIO()
        os.environ["AFTER_CUTOFF_STUB"] = root
        try:
            rc = run(P, now, lambda s: buf.write(s + "\n"))
        finally:
            del os.environ["AFTER_CUTOFF_STUB"]
        first, _, rest = buf.getvalue().partition("\n")
        check(first == f"after_cutoff run: a run starts, {now.strftime('%Y-%m-%dT%H:%M:%SZ')}", "run: its first line")
        with open(P["lines"], encoding="utf-8") as fh:
            check(fh.read().endswith(buf.getvalue()), "run: the lines file holds every line, as printed")
        return rc, rest

    def scorer_flags(root):
        c = [x for x in calls(root) if x["tool"] == "score_h3b.py score"]
        if len(c) != 1:
            return None
        return [t for t in c[0]["argv"] if t.startswith("--")]

    STEPS = ["selftest-score", "selftest-full-verdicts", "selftest-analysis-inputs", "count", "e2-screens",
             "e2-collect", "e2", "full-verdicts", "e3-screens", "e3-census", "assemble", "analyse", "e4-walk",
             "e4-frame", "e4", "score"]

    def expected(lines_for):
        out = []
        for sid in STEPS:
            out += lines_for(sid)
        return out

    # 1. the plan: deterministic, from the committed files, with patterns for what depends on results
    P, root, e4k = make(f"{d}/w-plan")
    t1 = plan_text(P)
    check(t1 == plan_text(P), "plan: the same text twice")
    check("[for each tag T ...: --screen-run " in t1 and "[each file --labeller " in t1 and "[if " in t1,
          "plan: the placeholders")
    check("e2-screen-m1-2hz" not in t1 and "k12000" not in t1, "plan: nothing found in a folder")
    bad_p = dict(P, kept9=(11000,))
    try:
        plan_text(bad_p)
        check(False, "plan: refuses constants that are not the committed lists")
    except Stop:
        pass

    # 2. check: passes on the fake world; each check's failure is named
    with contextlib.redirect_stdout(io.StringIO()):
        os.environ["AFTER_CUTOFF_STUB"] = root
        stub(root, {})
        try:
            check(checks(P) == [], f"check: passes on the fake world ({checks(P)})")
            fails_of = [
                ("the opsbench worktree is not at its commit", lambda Q: dict(Q, ob_commit="0" * 40)),
                ("the opsbench worktree is not clean", lambda Q: (wt(f"{Q['OB']}/research/x.txt", "x"), Q)[1]),
                ("the H3a run worktree is not on its branch", lambda Q: dict(Q, h_branch="main")),
                ("a research file differs from its pin", lambda Q: dict(Q, pins_r=dict(Q["pins_r"], **{
                    "e3_analyses.py": "0" * 64}))),
                ("an opsbench file differs from its pin", lambda Q: dict(Q, pins_ob=dict(Q["pins_ob"], **{
                    "research/e2_screen.py": "0" * 64}))),
                ("a fixed input differs from its logged SHA-256",
                 lambda Q: dict(Q, fixed=dict(Q["fixed"], **{Q["config"]: "0" * 64}))),
                ("the counter's runner folder or its first job's record is missing",
                 lambda Q: dict(Q, first_job="e3y-head-k99999")),
                ("an E2 run that must exist is missing", lambda Q: dict(Q, M=Q["M"] + "-no")),
                ("an E2 tag's four runs do not exist together",
                 lambda Q: (os.rmdir(f"{Q['L']}/e2-lab-m1b-1hz-s1"), Q)[1]),
                ("an E3 labeller or AV-min file is missing", lambda Q: dict(Q, kept9=(11000, 11003))),
                ("an E4 run is missing, or E4's AV-min jobs are not its draws' number", lambda Q: dict(Q, e4_n=4)),
                ("an H3a runner folder is missing", lambda Q: dict(Q, C=Q["C"] + "-no")),
                ("an output exists in the analysis folder", lambda Q: (wt(f"{Q['A']}/E4.json", "{}"), Q)[1]),
                ("a tool does not start with its step's environment", lambda Q: dict(Q, py=Q["py"] + "-no")),
                ("the plan file is not the plan",
                 lambda Q: (wt(f"{Q['R']}/AFTER-CUTOFF-PLAN.txt", plan_text(Q) + "x"), Q)[1]),
                ("the driver's end marker exists", lambda Q: (wt(Q["ended"], "ended\n"), Q)[1]),
                ("the analysis folder cannot be made",
                 lambda Q: (wt(f"{Q['A']}-file", "x"), dict(Q, A=f"{Q['A']}-file/analysis"))[1]),
            ]
            for i, (name, edit) in enumerate(fails_of):
                Pi, rooti, _ = make(f"{d}/w-check{i:02d}")
                os.environ["AFTER_CUTOFF_STUB"] = rooti
                stub(rooti, {})
                got = checks(edit(Pi))
                check(name in got, f"check {i}: {name} is named ({got})")
            Pi, rooti, _ = make(f"{d}/w-check-git")
            os.environ["AFTER_CUTOFF_STUB"] = rooti
            stub(rooti, {})
            os.makedirs(f"{rooti}/not-git")
            got = checks(Pi, research=f"{rooti}/not-git")
            check("the research checkout is not a git checkout" in got, f"check: a research folder outside git ({got})")
        finally:
            os.environ.pop("AFTER_CUTOFF_STUB", None)
    P, root, e4k = make(f"{d}/w-check-time")
    check(checks(P, now=BEFORE)[:1] == ["the time is before the cut-off"], "check: the time, for run")

    # 3. run, every step well: the fixed lines only; each file in its place; the scorer with every input
    P, root, e4k = make(f"{d}/w-good")
    rc, out = go(P, root, good(P))
    two = ("full-verdicts", "e3-screens", "e3-census", "e4-frame")
    line_of = {"full-verdicts": FV_OK, "e3-screens": AI_OK["e3-screens"], "e3-census": AI_OK["e3-census"],
               "e4-frame": AI_OK["e4-frame"]}
    want = expected(lambda s: [f"{s}: started", f"{s}: exit 0"] + ([f"{s}: {line_of[s]}"] if s in two else [])
                    + (["slip rule (PREREG-H3B 11.2): E4 items finished 60 of 60; E2 doses with every job finished 2 of "
                        f"2; the cut-off stays at {AT}"] if s == "count" else []))
    want.append("after_cutoff run: done; the scorer's inputs: --e2: given, --e3-draws and --e3: given, --e4: given, "
                "--cpu: given")
    check(rc == 0 and out.splitlines() == want, f"good: exit 0 and the fixed lines ({rc}; {out[-300:]!r})")
    check(os.path.isfile(P["ended"]), "good: the end marker is made")
    check("k01306" not in out and "k02448" not in out and "result-like" not in out and "12000" not in out,
          "good: nothing the steps printed")
    check(scorer_flags(root) == ["--e2", "--e3-draws", "--e3", "--e4", "--cpu", "--klists-sha256", "--json-out"],
          "good: the scorer with every input")
    cl = calls(root)
    e2s = [x for x in cl if x["tool"] == "e2_screen.py collect"]
    check([x["argv"][2] for x in e2s] == ["e2-screen-clean-s1", "e2-screen-m1-2hz-s1", "e2-screen-m1b-1hz-s1"],
          "good: e2-screens on clean and the tags whose runs exist, in order")
    col = next((x["argv"] for x in cl if x["tool"] == "e2_analysis.py collect"), [])
    check([col[i + 1] for i, t in enumerate(col) if t == "--avmin-run"] == [
        f"{P['V']}/e2-avmin-{t}-s1" for t in ("clean", "m1-2hz", "m1b-1hz")], "good: e2-collect's optional runs")
    e4c = next((x["argv"] for x in cl if x["tool"] == "e4_analysis.py analyse"), [])
    check([e4c[i + 1] for i, t in enumerate(e4c) if t == "--avmin"] == [
        f"{P['V']}/e4-avmin-s1/k{k:05d}/results.jsonl" for k in e4k] and
          [e4c[i + 1] for i, t in enumerate(e4c) if t == "--labeller"] == [
        f"{P['L']}/e4-lab-s1/k{k:05d}/records.jsonl" for k in e4k[::2]], "good: E4's files found by pattern")
    asm = next((x["argv"] for x in cl if x["tool"] == "e3_analyses.py assemble"), [])
    check(asm.count("--labeller") == 2 * len(sub) + len(rep) and asm.count("--avmin") == len(kept) + len(rep)
          and asm.count("--pairing") == 2 and asm.count("--screens") == 2 and asm.count("--full") == 2
          and "--census-root" in asm, "good: the assemble's inputs")
    check(all(x["cwd"].replace("\\", "/") == P["R"] and x["io"] == "utf-8" and x["nobyte"] == "1" for x in cl)
          and all(x["pythonpath"] == (P["OB"] if x["tool"] == "h3b_stage1.py count" else None) for x in cl

                  if "--help" not in x["argv"]), "good: each step's working folder and environment")
    A = P["A"]
    check(all(os.path.isfile(f"{A}/{n}") for n in ("count.out", "count.err", "e2-screens-clean.out", "e2.out",
                                                   "full_verdicts.out", "e3-census.err", "assemble.out", "e4.err",
                                                   "score.out", "score.err", LOG)), "good: every stdout and stderr")
    with open(f"{A}/full_verdicts.out", encoding="utf-8") as fh:
        check(fh.read() == FV_OK + "\n", "good: a captured stdout is written whole")
    for n, text in (("count.out", "result-like: k01306 REJECT, 17 of 23 accepted\n"),
                    ("score.err", "stderr: k02448 ACCEPT\n"), ("e3-census.err", "stderr: k02448 ACCEPT\n")):
        with open(f"{A}/{n}", encoding="utf-8") as fh:
            check(fh.read() == text, f"good: {n} holds what the step printed")

    with open(f"{A}/{LOG}", encoding="utf-8") as fh:
        log = [json.loads(x) for x in fh]
    check(log[0]["event"] == "run" and log[-1]["event"] == "done" and
          [x["step"] for x in log if x["event"] == "end"][:2] == ["count", "e2-screens"], "good: the log")
    check(not any(x.get("step", "").startswith("selftest") for x in log), "good: the self-tests run before the log")
    rc2, out2 = go(P, root, good(P))
    check((rc2, out2) == (2, "after_cutoff run: refused (its log exists: run runs once)\n"), "good: run runs once")

    # 4. failures, and what the later steps and the scorer get
    def failing(name, edit_beh, want_lines, want_flags, tags=("m1-2hz", "m1b-1hz"), absent=()):
        Pf, rootf, _ = make(f"{d}/w-{name}", tags=tags)
        beh = good(Pf)
        edit_beh(beh, Pf)
        rc, out = go(Pf, rootf, beh)
        lines = out.splitlines()
        check(all(x in lines for x in want_lines), f"{name}: the lines ({[x for x in want_lines if x not in lines]})")
        check(all(not any(x.startswith(a) for x in lines) for a in absent), f"{name}: no line for {absent}")
        check(scorer_flags(rootf) == want_flags, f"{name}: the scorer's flags ({scorer_flags(rootf)})")
        check("k01306" not in out and "result-like" not in out, f"{name}: nothing the steps printed")
        return rc, lines, Pf

    def log_end(Pq):
        """(the log's last event, whether the end marker exists)"""
        with open(f"{Pq['A']}/{LOG}", encoding="utf-8") as fh:
            return [json.loads(x) for x in fh][-1]["event"], os.path.isfile(Pq["ended"])

    ALL = ["--e2", "--e3-draws", "--e3", "--e4", "--cpu", "--klists-sha256", "--json-out"]

    def without(*fl):
        return [x for x in ALL if x not in fl]

    def set_b(key, **kw):
        return lambda b, Pf: b.__setitem__(key, dict(b.get(key, {}), **kw))

    failing("count-fails", set_b("h3b_stage1.py count", exit=1, write={}),
            ["count: exit 1", f"slip rule: no counter output; the cut-off stays at {AT} (H3B-RUNLOG, "
             "2026-10-27T08:45:54Z); the scorer runs without --cpu"], without("--cpu"))
    failing("cpu-form", lambda b, Pf: b.update(cpu(Pf, at="2026-11-01T00:00:00Z")),
            [f"slip rule: CPU.json is not in the counter's form; the cut-off stays at {AT} (H3B-RUNLOG, "
             "2026-10-27T08:45:54Z); the scorer runs without --cpu"], without("--cpu"))
    failing("cpu-moves-wrong", lambda b, Pf: b.update(cpu(Pf, e4=59)),
            [f"slip rule: CPU.json is not in the counter's form; the cut-off stays at {AT} "
             "(H3B-RUNLOG, 2026-10-27T08:45:54Z); the scorer runs without --cpu"], without("--cpu"))
    rc, lines, Pf = failing("slip-moves", lambda b, Pf: b.update(cpu(Pf, moves=True, e4=59)),
                        ["slip rule (PREREG-H3B 11.2): E4 items finished 59 of 60; E2 doses with every job finished 2 "
                         "of 2; the cut-off moves to 2026-11-09T11:00:00Z: nothing more runs",
                         "after_cutoff run: stopped (the slip rule moves the cut-off; a dated amendment fixes the runs "
                         "at the new cut-off)"], None, absent=("e2-screens",))
    check(rc == 2, "slip-moves: exit 2")
    check(log_end(Pf) == ("stopped", True), "slip-moves: the log's last event, and the end marker")
    failing("e2-screen-fails", set_b("e2_screen.py collect", exit=3),
            ["e2-screens: a run exited nonzero (which is not shown); the step's later runs did not run",
             "e2-collect: not run (a step it needs did not go well)", "e2: not run (a step it needs did not go well)"],
            without("--e2"))
    failing("e2-screen-fails-first", set_b("e2_screen.py collect", exit_if={"e2-screen-clean-s1": 3}),
            ["e2-screens: a run exited nonzero (which is not shown); the step's later runs did not run"],
            without("--e2"))
    check([x["argv"][2] for x in calls(f"{d}/w-e2-screen-fails-first") if x["tool"] == "e2_screen.py collect"
           and "--help" not in x["argv"]] == ["e2-screen-clean-s1"], "e2-screen-fails-first: the later runs did not run")
    failing("e2-screen-fails-last", set_b("e2_screen.py collect", exit_if={"e2-screen-m1b-1hz-s1": 3}),
            ["e2-screens: a run exited nonzero (which is not shown); the step's later runs did not run",
             "e2-collect: not run (a step it needs did not go well)"], without("--e2"))
    failing("e2-collect-fails", set_b("e2_analysis.py collect", exit=2, mkdir=[]),
            ["e2-collect: exit 2", "e2: not run (a step it needs did not go well)"], without("--e2"))
    failing("e2-fails", set_b("e2_analysis.py analyse", exit=1), ["e2: exit 1"], without("--e2"), tags=())
    failing("fv-refuses-after-read", set_b("full_verdicts.py write", exit=2,
                                           stdout="full_verdicts: refused (a job's verdict is outside the known set)\n"),
            ["full-verdicts: exit 2", f"full-verdicts: {SHOWN_NOT}"], ALL)
    failing("fv-refuses-before-read", set_b("full_verdicts.py write", exit=2,
                                            stdout="full_verdicts: refused (a job's --k is not a number)\n"),
            ["full-verdicts: exit 2", "full-verdicts: full_verdicts: refused (a job's --k is not a number)"], ALL)
    failing("e3-screens-after-read", set_b("analysis_inputs.py e3-screens", exit=2, stdout=(
        "analysis_inputs: refused after reading data (an E3 draw has neither a k folder nor a no-clean-draw line)\n")),
            ["e3-screens: exit 2", f"e3-screens: {SHOWN_NOT}"], ALL)
    failing("e3-census-pre-read", set_b("analysis_inputs.py e3-census", exit=2, stdout=(
        "analysis_inputs: refused (the jobs file's SHA-256 is not the value passed)\n")),
            ["e3-census: exit 2", "e3-census: analysis_inputs: refused (the jobs file's SHA-256 is not the value "
             "passed)"], ALL)
    failing("e3-census-odd-line", set_b("analysis_inputs.py e3-census", stdout="analysis_inputs: 74 rows\n"),
            ["e3-census: exit 0", f"e3-census: {SHOWN_NOT}"], ALL)
    failing("assemble-fails", set_b("e3_analyses.py assemble", exit=1),
            ["assemble: exit 1", "analyse: not run (a step it needs did not go well)"], without("--e3-draws", "--e3"))
    failing("analyse-fails", set_b("e3_analyses.py analyse", exit=1), ["analyse: exit 1"],
            without("--e3-draws", "--e3"))
    failing("e4-walk-fails", set_b("e4_scope.py walk", exit=2),
            ["e4-walk: exit 2", "e4-frame: not run (a step it needs did not go well)",
             "e4: not run (a step it needs did not go well)"], without("--e4"))
    failing("e4-frame-odd", set_b("analysis_inputs.py e4-frame", stdout="analysis_inputs e4-frame: wrote 60 rows\n"),
            ["e4-frame: exit 0", f"e4-frame: {SHOWN_NOT}", "e4: not run (a step it needs did not go well)"],
            without("--e4"))
    failing("e4-fails", set_b("e4_analysis.py analyse", exit=1), ["e4: exit 1"], without("--e4"))
    failing("score-fails", set_b("score_h3b.py score", exit=2), ["score: exit 2"], ALL)
    # what the assemble gets when the E3 input steps fail
    for name, key, gone, edit in (
            ("asm-no-full", "full_verdicts.py write", "--full", dict(exit=2)),
            ("asm-no-screens", "analysis_inputs.py e3-screens", "--screens", dict(exit=2)),
            ("asm-no-census", "analysis_inputs.py e3-census", "--pairing", dict(exit=2)),
            ("asm-full-odd", "full_verdicts.py write", "--full", dict(stdout=FV_OK + "!\n")),
            ("asm-screens-odd", "analysis_inputs.py e3-screens", "--screens", dict(stdout=AI_OK["e3-census"] + "\n")),
            ("asm-census-odd", "analysis_inputs.py e3-census", "--pairing", dict(stdout=AI_OK["e3-census"] + "\n\n"))):
        Pf, rootf, _ = make(f"{d}/w-{name}")
        beh = good(Pf)
        beh[key] = dict(beh[key], **edit)

        go(Pf, rootf, beh)
        asm = next((x["argv"] for x in calls(rootf) if x["tool"] == "e3_analyses.py assemble"), [])
        others = {"--full", "--screens", "--pairing"} - {gone}
        check(gone not in asm and all(o in asm for o in others) and ("--census-root" in asm) == (gone != "--pairing"),
              f"{name}: the assemble without {gone} only")
    # an E4 labeller job folder without its file: e4 does not run
    Pf, rootf, e4kf = make(f"{d}/w-e4-missing")
    os.makedirs(f"{Pf['L']}/e4-lab-s1/k{e4kf[1]:05d}")
    rc, out = go(Pf, rootf, good(Pf))
    check("e4: not run (an input file of a job folder is missing)" in out.splitlines() and
          "e4: started" not in out.splitlines() and scorer_flags(rootf) == without("--e4"),
          "e4-missing: e4 not run (and not started), the scorer without --e4")

    # a stop or an error of the driver itself after its log is open: a fixed line, the log's last event, the end
    # marker; nothing that ran is repeated
    real_one = Runner.one

    def one_raising(sid, exc):
        def one(self, s, *a, **kw):
            if s["id"] == sid:
                raise exc
            return real_one(self, s, *a, **kw)
        return one
    for name, sid, exc, line in (
            ("stop-after-log", "e2-collect", KeyboardInterrupt(),
             "after_cutoff run: stopped (a stop; nothing that ran is repeated)"),
            ("error-after-log", "e2-collect", RuntimeError("a path that must not be printed"),
             "after_cutoff run: failed (an error of the driver itself; nothing that ran is repeated)")):
        Pf, rootf, _ = make(f"{d}/w-{name}")
        Runner.one = one_raising(sid, exc)
        try:
            rc, out = go(Pf, rootf, good(Pf))
        finally:
            Runner.one = real_one
        check(rc == 2 and out.splitlines()[-1] == line and "must not" not in out, f"{name}: the fixed line, exit 2")
        check(log_end(Pf) == ("stopped", True), f"{name}: the log's last event, and the end marker")
        check(go(Pf, rootf, good(Pf)) == (2, "after_cutoff run: refused (its log exists: run runs once)\n"),
              f"{name}: nothing is repeated")
    # lines that cannot be written after the log is open (from e2's first line on, as on a full disk): the run still
    # ends, with the end marker
    Pf, rootf, _ = make(f"{d}/w-say-fails")
    stub(rootf, good(Pf))
    os.environ["AFTER_CUTOFF_STUB"] = rootf
    full = []

    def say_fails(s):
        if full or s.startswith("e2: "):
            full.append(s)
            raise OSError("a path that must not be printed")

    try:
        rc = run(Pf, AFTER, say_fails)
    finally:
        del os.environ["AFTER_CUTOFF_STUB"]
    with open(Pf["lines"], encoding="utf-8") as fh:
        got = fh.read()
    check(rc == 2 and got.splitlines()[-1] == "after_cutoff run: failed (an error of the driver itself; nothing that "
          "ran is repeated)" and "must not" not in got and log_end(Pf) == ("stopped", True),
          "say-fails: exit 2, the fixed line in the lines file, and the end marker")

    # 5. refusals and stops before the log
    Pf, rootf, _ = make(f"{d}/w-check-raises")  # an error inside the checks: a fixed line, nothing run
    real_checks = globals()["checks"]

    def raising(*a, **kw):
        raise TypeError("a path that must not be printed")
    globals()["checks"] = raising
    try:
        rc, out = go(Pf, rootf, good(Pf))
    finally:
        globals()["checks"] = real_checks
    check((rc, out) == (2, "after_cutoff run: refused (an error of the check itself; nothing ran)\n")
          and not os.path.exists(Pf["ended"]), "check-raises: the fixed line, and no end marker")
    Pf, rootf, _ = make(f"{d}/w-check-stop")  # a stop during the checks

    def stopping(*a, **kw):
        raise KeyboardInterrupt
    globals()["checks"] = stopping
    try:
        rc, out = go(Pf, rootf, good(Pf))
    finally:
        globals()["checks"] = real_checks
    check((rc, out) == (2, "after_cutoff run: stopped (a stop during the checks; nothing ran)\n")
          and not os.path.exists(Pf["ended"]), "check-stop: the fixed line, and no end marker")
    # a stop or an error during the self-tests, before the log: its own line, no log, no end marker; a later run
    for name, exc, line in (
            ("stop-before-log", KeyboardInterrupt(), "after_cutoff run: stopped before its log (a stop; nothing has "
             "read a result; a later run may be made under a dated amendment)"),
            ("error-before-log", RuntimeError("a path that must not be printed"), "after_cutoff run: failed before "
             "its log (an error of the driver itself; nothing has read a result; a later run may be made under a "
             "dated amendment)")):
        Pf, rootf, _ = make(f"{d}/w-{name}")
        Runner.one = one_raising("selftest-full-verdicts", exc)
        try:
            rc, out = go(Pf, rootf, good(Pf))
        finally:
            Runner.one = real_one
        check(rc == 2 and out.splitlines()[-1] == line and not os.path.exists(f"{Pf['A']}/{LOG}")
              and not os.path.exists(Pf["ended"]), f"{name}: its own line, no log and no end marker")
        check(go(Pf, rootf, good(Pf), AFTER + dt.timedelta(minutes=1))[0] == 0, f"{name}: a later run may run")
    # the console: an error or a stop outside the lines gives one fixed line and the end line, never a message
    for exc, line in ((OSError("a path that must not be printed"), "after_cutoff run: failed (an error of the "
                       "driver itself, outside its lines)"),
                      (KeyboardInterrupt(), "after_cutoff run: stopped (a stop of the driver itself, outside its "
                       "lines)")):
        def run_raising(*a, _e=exc):
            raise _e
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = console_run(dict(lines="L"), AFTER, run_raising)
        check(rc == 2 and buf.getvalue() == f"{line}\nafter_cutoff run: ended, exit 2; its lines are in L\n",
              f"console: {line}")
    # check's console line: pass, the failed checks, or a fixed line for a stop or an error of the check itself
    for name, fake, line in (
            ("pass", lambda *a, **kw: [], "after_cutoff check: pass"),
            ("fail", lambda *a, **kw: ["the plan file is not the plan"],
             "after_cutoff check: fail (the plan file is not the plan)"),
            ("stop", stopping, "after_cutoff check: fail (a stop)"),
            ("error", raising, "after_cutoff check: fail (an error of the check itself)")):
        buf = io.StringIO()
        globals()["checks"] = fake
        try:
            with contextlib.redirect_stdout(buf):
                rc = check_main({}, None)
        finally:
            globals()["checks"] = real_checks
        check((rc, buf.getvalue()) == (0 if name == "pass" else 2, line + "\n"), f"check's line: {name}")
    # plan on a Windows-like stdout: the committed bytes, not CRLF

    raw = io.BytesIO()
    w = io.TextIOWrapper(raw, encoding="utf-8", newline="\r\n")
    plan_out("a\nb\n", None, w)
    check(raw.getvalue() == b"a\nb\n", "plan: stdout gets the plan's bytes")
    Pf, rootf, _ = make(f"{d}/w-before")
    check(go(Pf, rootf, good(Pf), BEFORE) == (2, f"after_cutoff run: refused (it is before the cut-off, {AT})\n"),
          "before: refused")
    check(calls(rootf) == [], "before: nothing ran")
    Pf, rootf, _ = make(f"{d}/w-output")
    wt(f"{Pf['A']}/E2.json", "{}")
    rc, out = go(Pf, rootf, good(Pf))
    check((rc, out) == (2, "after_cutoff run: refused (a check failed: an output exists in the analysis folder)\n"),
          "output: refused")
    check(all("--help" in x["argv"] for x in calls(rootf)), "output: no step ran, only the start checks")
    Pf, rootf, _ = make(f"{d}/w-selftest")
    beh = good(Pf)
    beh["full_verdicts.py selftest"] = {"exit": 1}
    rc, out = go(Pf, rootf, beh)
    check(rc == 2 and out.splitlines()[-1] == "after_cutoff run: stopped (a self-test did not exit 0; nothing has "
                                              "read a result, and nothing more runs)", "selftest-fails: stopped")
    check(not os.path.exists(f"{Pf['A']}/{LOG}") and not any(x["tool"] == "h3b_stage1.py count" and "--help" not in
                                                            x["argv"] for x in calls(rootf)),
          "selftest-fails: no log and no counter")
    rc, out = go(Pf, rootf, good(Pf), AFTER + dt.timedelta(minutes=1))
    check(rc == 0, "selftest-fails: a later run may run, since nothing read a result")

    # 6. the lines the driver may show, and the tools' own lines
    check(AI_OK == AI.WROTE and FIXED_FAIL["analysis_inputs"] == (AI.FAILED, AI.STOPPED, AI.LEFT, AI.COMMAND_LINE)
          and (AI.REFUSED, AI.REFUSED_AFTER_READ) == ("analysis_inputs: refused (",
                                                      "analysis_inputs: refused after reading data ("),
          "the analysis_inputs lines are the script's own")
    FV = _load("full_verdicts")
    check(FV.CUT_OFF == CUT_OFF and AI.CUT_OFF == CUT_OFF
          and re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ", AT) is not None
          and dt.datetime.strptime(AT, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.UTC) == CUT_OFF,
          "one cut-off: the driver's, the counter's --at (in its form), full_verdicts' and analysis_inputs'")
    check(FIXED_FAIL["full_verdicts"] == (FV.FAILED, FV.STOPPED, FV.LEFT, FV.COMMAND_LINE),
          "the full_verdicts lines are the script's own")
    # FV_PRE_READ is exactly full_verdicts.py's refusals in the functions that run before it reads a job or runner
    # folder; none of its other refusals is in it (its code, read by ast)
    import ast
    with open(os.path.join(HERE, "full_verdicts.py"), encoding="utf-8") as fh:
        tree = ast.parse(fh.read())
    fv_pre_fns, fv_after_fns = {"write", "_sha_json", "read_jobs", "_opt"}, {"check_job", "verdict_line", "_read_json"}
    fv_templates = []
    for fn in tree.body:
        if isinstance(fn, ast.FunctionDef) and fn.name != "selftest":
            for node in ast.walk(fn):
                if isinstance(node, ast.Call) and getattr(node.func, "id", None) == "Refused" and node.args:
                    a0 = node.args[0]
                    rx = (re.escape(a0.value) if isinstance(a0, ast.Constant) else
                          "".join(re.escape(p.value) if isinstance(p, ast.Constant) else ".+" for p in a0.values))
                    fv_templates.append((fn.name, rx))
    check({f for f, _ in fv_templates} <= fv_pre_fns | fv_after_fns, "full_verdicts: every refusing function placed")
    check(all(any(re.fullmatch(rx, m) for m in FV_PRE_READ) for f, rx in fv_templates if f in fv_pre_fns)
          and all(any(re.fullmatch(rx, m) for f, rx in fv_templates if f in fv_pre_fns) for m in FV_PRE_READ)
          and not any(re.fullmatch(rx, m) for f, rx in fv_templates if f in fv_after_fns for m in FV_PRE_READ),
          "FV_PRE_READ is full_verdicts.py's refusals before reading data, and only those")
    fv_after = [m for m in ("a job's runner DONE.json names another job", "a job folder has no DONE.json",
                            "a job's result has no verdicts and is not a no-clean-draw result",
                            "a job's verdict is outside the known set", "a job's summary.json is missing or not JSON")]
    check(all(shown("full_verdicts", "full-verdicts", f"full_verdicts: refused ({m})") == SHOWN_NOT for m in fv_after)
          and all(shown("full_verdicts", "full-verdicts", f"full_verdicts: refused ({m})") != SHOWN_NOT
                  for m in FV_PRE_READ)
          and [shown("full_verdicts", "full-verdicts", x) == x for x in (FV_OK,) + FIXED_FAIL["full_verdicts"]]
          == [True, False, True, False, True], "full_verdicts: which of its lines run shows")
    check([shown("analysis_inputs", "e3-census", x) == x for x in (
        AI_OK["e3-census"], AI.FAILED, AI.STOPPED, AI.LEFT, AI.COMMAND_LINE, AI.FAILED_AFTER_READ,
        f"{AI.REFUSED}the jobs file cannot be read)", f"{AI.REFUSED_AFTER_READ}a job folder has no DONE.json)",
        AI_OK["e3-screens"])] == [True, True, True, False, True, False, True, False, False],
          "analysis_inputs: which of its lines run shows")



    if not tmp:
        rmtree(base, quiet=True)
    if fails:
        print(f"after_cutoff selftest: FAIL ({len(fails)})")

        for f in fails:
            print("  -", f)
        return 1
    print("after_cutoff selftest: OK (the plan; each of the checks; run's lines, files, environment, stop rules and "
          "scorer flags for each pattern of failures; the driver's own stops and errors, before and after its "
          "log; refusals before the log; stand-in tools on fake folders, development k only)")
    return 0


# ---------------------------------------------------------------------------------------------------------- CLI


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter,
                                 allow_abbrev=False)
    sp = ap.add_subparsers(dest="cmd", required=True)
    a = sp.add_parser("plan", allow_abbrev=False)
    a.add_argument("--out", default=None)
    a = sp.add_parser("check", allow_abbrev=False)
    a.add_argument("--research", default=None)
    sp.add_parser("run", allow_abbrev=False)
    a = sp.add_parser("selftest", allow_abbrev=False)
    a.add_argument("--tmp", default=None)
    a = ap.parse_args(argv)
    if a.cmd == "selftest":
        return selftest(a.tmp)
    P = real()
    if a.cmd == "plan":
        try:
            text = plan_text(P)
        except Stop as e:
            print(str(e))
            return 2
        plan_out(text, a.out, sys.stdout)
        return 0
    if a.cmd == "check":
        return check_main(P, a.research and os.path.abspath(a.research).replace("\\", "/"))
    print(f"after_cutoff run: started; its lines go to {P['lines']}, which is read once it has ended", flush=True)
    return console_run(P, dt.datetime.now(dt.UTC), run)


def check_main(P: dict, research) -> int:
    """check's one line: pass, or fail with the failed checks named; a stop or an error of the check gives a fixed
    line, never a message."""
    try:
        bad = checks(P, research)
    except KeyboardInterrupt:
        print("after_cutoff check: fail (a stop)")
        return 2
    except Exception:  # noqa: BLE001 - no message: one could name a path
        print("after_cutoff check: fail (an error of the check itself)")
        return 2
    print("after_cutoff check: pass" if not bad else f"after_cutoff check: fail ({'; '.join(bad)})")
    return 0 if not bad else 2


def plan_out(text: str, out, stdout) -> None:
    """The plan into a new file, or onto stdout as bytes: a text-mode stdout on Windows would end each line in CRLF."""
    if out:
        with open(out, "x", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
    else:
        stdout.flush()
        stdout.buffer.write(text.encode("utf-8"))
        stdout.buffer.flush()


def console_run(P: dict, now: dt.datetime, run_fn) -> int:

    """run's end on the console: one fixed line for an error or a stop that run did not end itself (the lines file
    could not be opened or written, say), never a traceback or a message; and always the end line."""
    rc = 2
    try:
        rc = run_fn(P, now)
    except KeyboardInterrupt:
        print("after_cutoff run: stopped (a stop of the driver itself, outside its lines)", flush=True)
    except Exception:  # noqa: BLE001 - no message: one could name a path
        print("after_cutoff run: failed (an error of the driver itself, outside its lines)", flush=True)
    print(f"after_cutoff run: ended, exit {rc}; its lines are in {P['lines']}", flush=True)
    return rc


if __name__ == "__main__":
    sys.exit(main())
