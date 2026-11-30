"""H3a: the job lists of the E3 runs, their order and their CPU (PREREG-H3A sections 6 and 9). Standard library only.

    scope  --klists KLISTS.json --batch I --out SCOPE-JOBS-I.json
           the scope pass (not sealed): one pairing-only census job at HEAD on batch I (k 60*I .. 60*I+59) of the
           E3-sub order; it writes only the plant fields of each draw (census_reported.py draw --pairing-only)
    sealed --klists KLISTS.json --beacon B1 --beacon B2 --scope SCOPE-H3A.jsonl --subsample SUBSAMPLE-H3A.json
           --out JOBS-H3A.json --full-out JOBS-H3A-FULL.json --plan PLAN-H3A.json
           first re-derives the k lists from the saved beacons and the subsample from the k lists and the committed
           scope file, and refuses any byte that differs; then writes the sealed jobs in run order (census X on the
           subsample draws the X sample lacks, then screens and census X interleaved), the full-gate jobs file (run
           after the H3b entry is public, owner choice O5b), and the plan with every parameter, digest and CPU
    cost   --klists KLISTS.json [--subsample SUBSAMPLE.json]
           the CPU table, with the O5 alternatives beside it
    selftest [--tmp DIR]

The two runners the commands call (``research/census_reported.py`` and ``research/e3_gate_run.py``) are pre-freeze
builds (PREREG-H3A section 10); their command lines here are the interface those builds must accept, and
``accepts`` is the k rule they must apply. Every parameter is a constant of this file (frozen with it); there are no
options that change a job list.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys

sys.dont_write_bytecode = True  # no __pycache__ beside the frozen scripts
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # klists.py, beside this file (python -I drops it)
import klists as KL  # noqa: E402

VERSIONS = KL.VERSIONS  # paired: the version that admitted D1, then HEAD (draws = 9ee0110)
HEAD = "6613304"
CFG = dict(
    py="D:/worldparts-data/mutation/venv-branch/Scripts/python.exe",
    worktree="C:/Users/raimo/world-model/_work/opsbench-h3a",  # the frozen opsbench checkout, named at the freeze
    census="research/census_reported.py",
    gate="research/e3_gate_run.py",
    src={"0bc65c2": "D:/worldparts-data/census/src-0bc65c2", "6613304": "D:/worldparts-data/census/src-6613304"},
    sealed="D:/worldparts-data/census/sealed-h3a",
    scope_out="D:/worldparts-data/census/h3a-scope",
    full_out="D:/worldparts-data/census/h3a-full",
)
NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,119}$")

# ------------------------------------------------------------------------------------------- frozen parameters
CHUNK_TARGET_S = 1800.0  # a census X chunk: one template's next k worth at most 30 central CPU-minutes (9.3.4)
FULL_CAP_H = 16.0  # owner choice O5: per full-gate job, as-built run plus any corrected-R-a continuation
FULL_AFTER_H3B = True  # owner choice O5b: the full gate is its own jobs file, started only after unsealing (6.6.6)
RA_CORRECTED = "continue"  # owner choice O15: 'continue' to a corrected-R-a decision within the cap (6.6.2), or
# 'regrade-only' (an undecided regrade is reported as "corrected verdict: undecided")
SCREEN_STAGE = "screen"  # owner choice O16: 'screen' (seqval.f3_screen only) or 'tol' (the screen, then the oracle's
# Monte Carlo on N_TOL = 50 realisations of a screen-accepted draw, giving the gate's own tolerance)

# ------------------------------------------------------------------------------------------------- measured costs
# Census X, seconds per draw (draw + write + all checks), one process: every record of run 2's timing samples,
# D:/worldparts-data/census/timing-final/<v>/timing.jsonl (k 11000-11002) and timing-templates/<v>/timing.jsonl
# (k 11003-11007), both versions, census code 5a3a905 (development). Keyed by (cell, template j = k mod n).
# F4/G-ind j2 is bimodal by draw, not by version (k11002 4.3-4.5 s, k11006 565 s). Owner choice O20: six more of its
# development draws were timed at HEAD on 2026-10-16 (PREREG-H3A 10.9.2; the run commit c009b9e's
# census_reported.py, census_x.py 94b5cfce, idle priority; D:/worldparts-data/census/h3a-timing-20261016/k110xx/
# timing.jsonl, s_draw + s_write + timing.total): k11010 498.7, k11014 3.9, k11018 4.0, k11022 512.3, k11026 3.5,
# k11030 8.8 (bimodal, as before: 3 of the 8 draws are slow). Its central is now the mean of the 10 records (8 draws;
# k11002 and k11006 count at both versions).
CENSUS_S = {
    ("F1/G-epa", 0): [17.6, 17.6, 56.3, 59.2], ("F1/G-epa", 1): [18.6, 18.7, 58.3, 59.2],
    ("F1/G-epa", 2): [49.1, 49.3, 63.8, 66.6], ("F1/G-epa", 3): [49.4, 49.5], ("F1/G-epa", 4): [46.7, 46.9],
    ("F1/G-ind", 0): [4.2, 4.2, 7.0, 7.2], ("F1/G-ind", 1): [5.6, 5.6, 6.1, 6.1], ("F1/G-ind", 2): [5.3, 5.3, 5.8, 6.2],
    ("F1/G-ind", 3): [7.0, 7.0], ("F1/G-ind", 4): [5.2, 5.2],
    ("F2/G-ind", 0): [4.0, 4.4], ("F2/G-ind", 1): [3.7, 5.2], ("F2/G-ind", 2): [3.2, 3.3], ("F2/G-ind", 3): [2.6, 2.6],
    ("F2/G-ind", 4): [3.5, 3.5], ("F2/G-ind", 5): [3.1, 3.2], ("F2/G-ind", 6): [4.5, 4.5], ("F2/G-ind", 7): [2.7, 2.8],
    ("F3/G-epa", 0): [2.5, 2.6], ("F3/G-epa", 1): [2.5, 2.6], ("F3/G-epa", 2): [2.4, 2.5], ("F3/G-epa", 3): [1.5, 1.5],
    ("F3/G-epa", 4): [1.5, 1.6], ("F3/G-epa", 5): [1.3, 1.4], ("F3/G-epa", 6): [2.7, 2.7], ("F3/G-epa", 7): [3.1, 3.1],
    ("F3/G-ind", 0): [1.0, 1.2], ("F3/G-ind", 1): [1.5, 1.9], ("F3/G-ind", 2): [2.5, 2.6], ("F3/G-ind", 3): [1.9, 1.9],
    ("F3/G-ind", 4): [0.7, 0.7], ("F3/G-ind", 5): [0.9, 0.9], ("F3/G-ind", 6): [2.1, 2.5], ("F3/G-ind", 7): [1.4, 1.4],
    ("F4/G-epa", 0): [2.9, 3.2, 135.1, 135.4], ("F4/G-epa", 1): [5.7, 5.8, 45.6, 47.9],
    ("F4/G-epa", 2): [320.6, 321.0, 333.2, 383.7], ("F4/G-epa", 3): [232.3, 233.2, 235.6, 235.6],
    ("F4/G-ind", 0): [1.8, 1.8, 2.3, 2.4], ("F4/G-ind", 1): [28.1, 28.3, 32.3, 33.2],
    ("F4/G-ind", 2): [4.3, 4.5, 564.7, 565.6, 498.7, 3.9, 4.0, 512.3, 3.5, 8.8], ("F4/G-ind", 3): [1.5, 1.5, 6.7, 7.3],
}
# The census X chunks (9.3.4) are sized from run 2's records only, as at the build: the run commit c009b9e's
# tests/test_census_reported.py (test_k_rule_matches_build_jobs_accepts) imports this file from its path and asserts
# at least 116 census X jobs before it compares the two k rules. Sized from every record, F4/G-ind j2's central of
# 217.0 s would merge its 7 chunks into 5 (112 jobs) and stop that test. A chunk of 6 of its draws is worth 1,302 s at
# the new central, still at most CHUNK_TARGET_S, so the rule of 9.3.4 holds either way. The CPU table uses CENSUS_S.
CHUNK_S = {key: (v[:4] if key == ("F4/G-ind", 2) else v) for key, v in CENSUS_S.items()}
SCOPE_S = 2.0  # a pairing-only F3/G-ind draw: 0.2-1.0 s to draw, no bundle written
# The original gate's screen, CPU seconds, F3/G-ind, development k: setup + oracle Asimov fits + profiles. At
# HEAD-equivalent code, the AV-min pinned worktree (summary.json of D:/worldparts-data/avmin/gate/*;
# RESULTS-AVMIN-B5-GATE-2026-10-11 and B4). At 0bc65c2, the timing checks of PREREG-H3A 10.9.1 (2026-10-16, the run
# commit c009b9e's e3_gate_run.py --stage screen, idle priority; status.json cpu_parts_s.screen): k13062 324.4 s
# (total 329.6), k13115 4,613.2 s (total 4,618.9).
SCREEN_S = {"single station": [185, 240],  # k13104 (2 pumps), k13112 (3 pumps)
            # k13115 (3 pumps, two faults) at HEAD 4237 and at 0bc65c2 4613: ONE draw, timed at both versions
            "double station": [4237, 4613],
            # k13062, k13114, k13082 at HEAD (the M1/M1b pilot: 8.7 CPU-h / 72 = 435 s); k13062 at 0bc65c2 324
            "train": [324, 435, 493, 324]}


def screen_cost(tp):
    """low = smallest measurement of the type, central = mean, high = twice the largest (PREREG-H3A 9.1)."""
    v = SCREEN_S["train" if "train" in tp else tp]
    return dict(low=min(v), central=sum(v) / len(v), high=2 * max(v))


FULL_S = {  # the whole gate on one draw (screen included), as built, CPU seconds
    # k13112 rejected at the screen 240; k13104 tol 1,164.5 + full 3,299.4 = 4,464 (1.24 CPU-h); twice k13104
    "single station": dict(low=240, central=4464, high=8928),
    # no measured full gate on a double: low k13115 (rejected at the screen); central the development-set double
    # ops-f3-003's 20,155 s (wall time in a multi-worker pool, so a lower bound on its CPU); high the full-gate job
    # runs to its cap after its screen (the cap counts the job's own CPU, not the screen's: full_draw_cost)
    "double station": dict(low=4237, central=20155,
                           high=FULL_CAP_H * 3600 + screen_cost("double station")["central"]),
    "train": dict(low=13028, central=20822, high=28652),  # k13062 3.62 h; mean of k13062, k13082, k13114; k13082
}
FULL_S["no-fault train"] = FULL_S["train"]
# the corrected-R-a continuation (6.6.2) on a no-fault train: k13062's corr run, realisations 26-75, 16,573 s
RA_CONT_S = {"no-fault train": dict(low=0, central=16573, high=2 * 16573)}
# the oracle's Monte Carlo of the tol stage (O16 alternative), per screen-accepted draw: k13104 974 s (50
# realisations); not measured on trains or doubles
ORACLE_MC_S = {"single station": 974}
# the supported frame's expected mix before scoping: j0 and j3 stations, j2 and j6 trains of which about a third are
# direct-on-line (5 of 15 in the fresh block k13062-13121, RESULTS-AVMIN-FRESH2 1.2-1.3), equally j2 and j6
TYPE_SHARE = {"single station": 0.375, "double station": 0.375, "train": 0.125, "no-fault train": 0.125}
CPU_PER_DAY = dict(low=11, middle=20, high=35)  # PLAN-MID-NOVEMBER 1.2, CPU-hours per day after losses
DEV_BEFORE_H3B_H = 18.0  # PLAN week 2: AV-min calibration ~8, M8 pilot ~8, baselines ~2 (H3b's critical path)


def stat(v):
    return dict(low=min(v), central=sum(v) / len(v), high=max(v))


def plant_type(k: int) -> str:
    j = k % 8
    if j == 0:
        return "single station"
    if j == 3:
        return "double station"
    if j == 2:
        return "train"
    if j == 6:
        return "no-fault train"
    raise ValueError(f"k {k} is not in the subsample frame")


def cname(cell: str) -> str:
    return cell.replace("/", "_")


def sha_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


# --------------------------------------------------------------------------------------------------------- jobs


def job(name, cmd, cfg):
    if not NAME_RE.match(name):
        raise ValueError(f"bad job name {name}")
    return dict(name=name, cmd=[str(c) for c in cmd], cwd=cfg["worktree"],
                env={"PYTHONPATH": cfg["worktree"], "PYTHONIOENCODING": "utf-8"})


def census_cmd(cfg, sub, version, out, cell, ks, refs, extra=()):
    return [cfg["py"], "-P", cfg["census"], sub, "--block", "E3", "--version-src", cfg["src"][version],
            "--klists", refs["klists"], "--klists-sha256", refs["klists_sha256"], *extra,
            "--out", out, "--cells", cell, "--k", ",".join(str(k) for k in ks)]


def gate_cmd(cfg, stage, version, k, out, refs, extra=()):
    return [cfg["py"], "-P", cfg["gate"], "--stage", stage, "--block", "E3", "--version-src", cfg["src"][version],
            "--klists", refs["klists"], "--klists-sha256", refs["klists_sha256"],
            "--subsample", refs["subsample"], "--subsample-sha256", refs["subsample_sha256"], *extra,
            "--out", out, "--k", k]


def scope_jobs(kl, batch, cfg, refs):
    n = KL.SCOPE_BATCH_N
    if batch < 0:
        raise ValueError("batch >= 0")
    ks = kl["e3_sub_order"][batch * n:(batch + 1) * n]
    out = f"{cfg['scope_out']}/batch-{batch:02d}"
    return [job(f"scope-b{batch:02d}", census_cmd(cfg, "draw", HEAD, out, KL.SUB_CELL, ks, refs,
                                                   ("--pairing-only",)), cfg)], out + "-pairing.jsonl"


def chunks(ks, cost, target):
    out, cur, c = [], [], 0.0
    for k in ks:
        if cur and c + cost > target:
            out.append(cur)
            cur, c = [], 0.0
        cur.append(k)
        c += cost
    if cur:
        out.append(cur)
    return out


def x_units(kl, cfg, refs):
    """Census X: per template, chunks of its k in list order; units = one chunk at both versions; round-robin."""
    per = []
    for name, ks in sorted(kl["e3_x"].items()):
        cell, j = name.split("|j")
        c = stat(CHUNK_S[(cell, int(j))])["central"]
        per.append([(cell, int(j), i, ch) for i, ch in enumerate(chunks(ks, c, CHUNK_TARGET_S), 1)])
    units = []
    for i in range(max(len(p) for p in per)):
        for p in per:
            if i < len(p):
                cell, j, idx, ks = p[i]
                pair = []
                for v in VERSIONS:
                    nm = f"x-{v}-{cname(cell)}-j{j}-c{idx:02d}"
                    pair.append(job(nm, census_cmd(cfg, "run", v, f"{cfg['sealed']}/x/{v}/{nm}", cell, ks, refs,
                                                   ("--checks", "all")), cfg))
                units.append(dict(block="x", cell=cell, j=j, ks=ks, jobs=pair))
    return units


def check_inputs(kl_bytes, beacons, scope_bytes, sub_bytes):
    """B-M8: the k lists re-derive byte for byte from the saved beacons; the subsample re-computes byte for byte from
    the k lists and the committed scope file (frozen parameters included). Returns (kl, sub) or raises SystemExit."""
    errs = KL.verify_klists(kl_bytes, beacons)
    if errs:
        raise SystemExit("KLISTS refused: " + "; ".join(errs))
    kl = json.loads(kl_bytes)
    try:
        again = KL.subsample_record(kl, sha_bytes(kl_bytes), scope_bytes)
    except ValueError as e:
        raise SystemExit(f"scope refused: {e}")
    if again.get("status") != "ok":
        raise SystemExit("the subsample is not complete: scope the next batch first")
    if KL.file_bytes(again) != sub_bytes:
        raise SystemExit("SUBSAMPLE refused: it is not what the frozen rule gives for these k lists and this scope")
    return kl, again


def sealed_jobs(kl, sub, cfg, refs):
    xset = {k for j in range(8) for k in kl["e3_x"][f"{KL.SUB_CELL}|j{j}"]}
    extra = [k for k in sub["sub"] if k not in xset]
    order = []
    if extra:  # census X on subsample draws the X sample does not hold (for the X-by-Y table only, never weighted)
        pair = []
        for v in VERSIONS:
            nm = f"x-{v}-{cname(KL.SUB_CELL)}-sub-c01"
            pair.append(job(nm, census_cmd(cfg, "run", v, f"{cfg['sealed']}/x/{v}/{nm}", KL.SUB_CELL, extra, refs,
                                           ("--checks", "all", "--subsample", refs["subsample"],
                                            "--subsample-sha256", refs["subsample_sha256"])), cfg))
        order.append(dict(block="x-sub", ks=extra, jobs=pair))
    s_units = []
    for k in sub["sub"]:
        pair = [job(f"s-{v}-k{k:05d}", gate_cmd(cfg, SCREEN_STAGE, v, k, f"{cfg['sealed']}/screen/{v}/k{k:05d}", refs),
                    cfg) for v in VERSIONS]
        s_units.append(dict(block="s", k=k, jobs=pair))
    xu = x_units(kl, cfg, refs)
    i = j = 0
    while i < len(s_units) or j < len(xu):  # interleave: one screen pair, one census X pair, ...
        if i < len(s_units):
            order.append(s_units[i])
            i += 1
        if j < len(xu):
            order.append(xu[j])
            j += 1
    f_units = []
    root = cfg["full_out"] if FULL_AFTER_H3B else cfg["sealed"]
    for k in sub["full_gate_k"]:
        pair = [job(f"f-{v}-k{k:05d}", gate_cmd(cfg, "full", v, k, f"{root}/full/{v}/k{k:05d}", refs,
                                                ("--seed-from", f"{cfg['sealed']}/screen/{v}/k{k:05d}",
                                                 "--cpu-cap-h", FULL_CAP_H, "--ra-corrected", RA_CORRECTED)), cfg)
                for v in VERSIONS]
        f_units.append(dict(block="f", k=k, jobs=pair))
    if not FULL_AFTER_H3B:
        order += f_units
        f_units = []
    jobs = [jb for u in order for jb in u["jobs"]]
    fjobs = [jb for u in f_units for jb in u["jobs"]]
    names = [jb["name"].lower() for jb in jobs + fjobs]
    if len(set(names)) != len(names):
        raise SystemExit("job names repeat")
    for jb in jobs + fjobs:
        errs = accepts(jb, kl, sub, refs, cfg)
        if errs:
            raise SystemExit(f"{jb['name']}: {errs}")
    return jobs, fjobs, order, f_units


def _arg(cmd, opt):
    return cmd[cmd.index(opt) + 1] if opt in cmd else None


def accepts(jb, kl, sub, refs, cfg) -> list:
    """The k rule the wrappers apply (PREREG-H3A 3.3.5, 10.1.2, 10.2.3), on a job's command line: digests match;
    every k in 1000-2999; a census `run` k in that cell's own template list (or, with --subsample, in the subsample);
    a `draw --pairing-only` k in the E3-sub order; a screen k in the subsample; a full-gate k in the full-gate list;
    the output under the right root."""
    cmd, errs = jb["cmd"], []
    if _arg(cmd, "--klists-sha256") != refs["klists_sha256"]:
        errs.append("k-list digest")
    if "--subsample" in cmd and _arg(cmd, "--subsample-sha256") != refs["subsample_sha256"]:
        errs.append("subsample digest")
    ks = [int(x) for x in str(_arg(cmd, "--k")).split(",")]
    if not all(KL.E3_BLOCK[0] <= k <= KL.E3_BLOCK[1] for k in ks):
        errs.append("k outside 1000-2999")
    out = _arg(cmd, "--out") or ""
    if cfg["census"] in cmd:
        cell = _arg(cmd, "--cells")
        if "draw" in cmd:
            if "--pairing-only" not in cmd or not set(ks) <= set(kl["e3_sub_order"]) or cell != KL.SUB_CELL:
                errs.append("scope draw: pairing-only, F3/G-ind, k in the E3-sub order")
            if not out.startswith(cfg["scope_out"] + "/"):
                errs.append("scope output root")
        else:
            if "--subsample" in cmd:
                good = set(ks) <= set(sub["sub"])
            else:
                good = all(k in kl["e3_x"].get(f"{cell}|j{k % KL.CELL_N[cell]}", []) for k in ks)
            if not good:
                errs.append(f"census run: a k outside {cell}'s own lists")
            if not out.startswith(cfg["sealed"] + "/x/"):
                errs.append("census output root")
    else:
        stage = _arg(cmd, "--stage")
        if stage in ("screen", "tol") and not (set(ks) <= set(sub["sub"]) and out.startswith(cfg["sealed"] + "/screen/")):
            errs.append("screen: k in the subsample, output under screen/")
        if stage == "full":
            root = cfg["full_out"] if FULL_AFTER_H3B else cfg["sealed"]
            if not (set(ks) <= set(sub["full_gate_k"]) and out.startswith(root + "/full/")):
                errs.append("full gate: k in the full-gate list, output under its root")
    return errs


# --------------------------------------------------------------------------------------------------------- cost


def _mix_expected(n, exclude=()):
    allowed = {tp: sh for tp, sh in TYPE_SHARE.items() if tp not in exclude}
    tot = sum(allowed.values())
    return {tp: n * sh / tot for tp, sh in allowed.items()}


def full_draw_cost(tp):
    """CPU seconds of one full-gate job: the as-built run after its screen, plus the corrected-R-a continuation on a
    no-fault train (RA_CORRECTED 'continue'), capped at FULL_CAP_H. The cap is the one e3_gate_run.py applies as
    built (PREREG-H3A 6.6.4): the full-gate job's own CPU over every start. The screen it is seeded from is not
    counted: its CPU belongs to the screen job (the screen block), and the seeded replay costs about 0. (Until
    2026-10-16 this function capped screen + as-built + continuation and then took the screen off, which was low by at
    most one screen's central CPU on a job that reaches the cap.)"""
    sc = screen_cost(tp)["central"]
    zero = dict(low=0, central=0, high=0)
    cont = RA_CONT_S.get(tp, zero) if RA_CORRECTED == "continue" else zero
    return {key: min(max(FULL_S[tp][key] - sc, 0.0) + cont[key], FULL_CAP_H * 3600)
            for key in ("low", "central", "high")}


def block_cost(mix, fn):
    out = dict(low=0.0, central=0.0, high=0.0)
    for tp, n in mix.items():
        c = fn(tp)
        for key in out:
            out[key] += 2 * n * c[key] / 3600  # both versions
    return out


FULL_ALTERNATIVES = {  # O5: the expected mix of the 5 full-gate k before the scope pass
    "default: first 5 k that are not double-fault stations": _mix_expected(5, ("double station",)),
    "first 5 k whatever their type": _mix_expected(5),
    "first 5 single-fault stations": {"single station": 5},
    "first 4 single-fault stations and the first train": {"single station": 4, "train": 0.5, "no-fault train": 0.5},
}


def cost_table(kl, sub=None):
    """CPU-hours per block, low / central / high; both versions counted. Before the scope pass the subsample's mix
    is the expected one (TYPE_SHARE); after it, the actual plant types."""
    t = {}
    x = dict(low=0.0, central=0.0, high=0.0)
    for name, ks in kl["e3_x"].items():
        cell, j = name.split("|j")
        s = stat(CENSUS_S[(cell, int(j))])
        for key in x:
            x[key] += 2 * len(ks) * s[key] / 3600
    t["census X (1,000 k x 2 versions)"] = x
    if sub and sub.get("status") == "ok":
        mix_s, mix_f = {}, {}
        for k in sub["sub"]:
            mix_s[plant_type(k)] = mix_s.get(plant_type(k), 0) + 1
        for k in sub["full_gate_k"]:
            mix_f[plant_type(k)] = mix_f.get(plant_type(k), 0) + 1
        xs = {k for j in range(8) for k in kl["e3_x"][f"{KL.SUB_CELL}|j{j}"]}
        n_extra = sum(1 for k in sub["sub"] if k not in xs)
    else:
        mix_s = _mix_expected(KL.SUB_N)
        mix_f = FULL_ALTERNATIVES["default: first 5 k that are not double-fault stations"]
        n_extra = 0
    t["screen (46 draws)"] = block_cost(mix_s, screen_cost)
    if n_extra:
        t["census X on subsample draws outside the X sample"] = {key: 2 * n_extra * 3.0 / 3600 for key in x}
    t["sealed, before H3b: total"] = {key: sum(d[key] for d in t.values()) for key in ("low", "central", "high")}
    t["full gate (10 draws, after their screens)" + (", after H3b" if FULL_AFTER_H3B else "")] = block_cost(
        mix_f, full_draw_cost)
    t["total"] = {key: t["sealed, before H3b: total"][key] + t[[b for b in t if b.startswith("full gate")][0]][key]
                  for key in ("low", "central", "high")}
    return t


def print_cost(h):
    w = max(len(b) for b in h)
    print(f"{'block'.ljust(w)}    low  central    high   (CPU-hours)")
    for b, d in h.items():
        print(f"{b.ljust(w)}  {d['low']:5.1f}  {d['central']:7.1f}  {d['high']:6.1f}")
    pre = h["sealed, before H3b: total"]["central"]
    print(f"sealed blocks before H3b, with {DEV_BEFORE_H3B_H:.0f} CPU-h of H3b-critical development first: "
          + ", ".join(f"{(pre + DEV_BEFORE_H3B_H) / v:.1f} days at {v} CPU-h/day ({c})"
                      for c, v in CPU_PER_DAY.items()))
    print("double-fault station screen: one draw only (k13115), timed at HEAD-equivalent code and at 0bc65c2 "
          f"({' and '.join(f'{v:,} s' for v in SCREEN_S['double station'])})")
    print("O5 alternatives (full gate, CPU-hours low / central / high, before the scope pass):")
    for nm, mix in FULL_ALTERNATIVES.items():
        c = block_cost(mix, full_draw_cost)
        print(f"  {nm}: {c['low']:.1f} / {c['central']:.1f} / {c['high']:.1f}")


# ----------------------------------------------------------------------------------------------------- selftest


def selftest(tmp=None) -> int:
    import tempfile

    fails = []

    def ok(c, m):
        if not c:
            fails.append(m)

    def refuses(fn, why):
        try:
            fn()
            ok(False, f"must refuse: {why}")
        except SystemExit:
            pass

    base = tmp or tempfile.mkdtemp(prefix="build-jobs-selftest-")
    os.makedirs(base, exist_ok=True)
    b = KL._fake_beacon(7, 4321)
    urls = KL._fake_urls(4321)
    raws = [KL.file_bytes(b), KL.file_bytes(dict(b))]
    beacons = [(r, json.loads(r)) for r in raws]
    srcs = [dict(url=u, fetched_utc="2026-10-20T12:00:10Z", sha256=sha_bytes(r)) for u, r in zip(urls, raws)]
    kl = KL.derive(b, 4321, sources=srcs)
    kl_bytes = KL.file_bytes(kl)
    cfg = dict(CFG)
    refs = dict(klists="C:/r/KLISTS-H3A.json", klists_sha256=sha_bytes(kl_bytes), subsample="C:/r/SUBSAMPLE-H3A.json",
                subsample_sha256=None)
    # scope jobs: pairing-only, batch of 60, the k lists and their digest named
    sj, pairing = scope_jobs(kl, 0, cfg, refs)
    cmd = sj[0]["cmd"]
    ok(len(sj) == 1 and "draw" in cmd and "--pairing-only" in cmd and cfg["src"][HEAD] in cmd, "scope: pairing-only")
    ok(_arg(cmd, "--k") == ",".join(map(str, kl["e3_sub_order"][:60])), "scope batch 0 = the first 60 k")
    ok(_arg(scope_jobs(kl, 1, cfg, refs)[0][0]["cmd"], "--k") == ",".join(map(str, kl["e3_sub_order"][60:120])),
       "scope batch 1 = the next 60 k")
    ok(not _arg(cmd, "--out").startswith(cfg["sealed"]) and _arg(cmd, "--klists-sha256") == refs["klists_sha256"],
       "the scope pass is outside the sealed folder and names the k-list digest")
    # a fake scope -> the committed plant-field file -> SUBSAMPLE
    lines = []
    for i, k in enumerate(kl["e3_sub_order"][:60]):
        tp = plant_type(k)
        arch = "train" if "train" in tp else "station"
        lines.append(json.dumps(dict(cell=KL.SUB_CELL, k=k, attempt=0, status="ok", archetype=arch,
                                     control="fixed" if i % 3 else "vfd_flow", drive=[i % 3 == 0]), sort_keys=True))
    pth = os.path.join(base, "batch-00-pairing.jsonl")
    with open(pth, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(lines) + "\n")
    scope_bytes = KL.scope_extract([pth])
    sub = KL.subsample_record(kl, sha_bytes(kl_bytes), scope_bytes)
    ok(sub["status"] == "ok", "fake subsample complete")
    sub_bytes = KL.file_bytes(sub)
    refs["subsample_sha256"] = sha_bytes(sub_bytes)
    kl2, sub2 = check_inputs(kl_bytes, beacons, scope_bytes, sub_bytes)
    ok(kl2 == kl and sub2 == sub, "inputs re-derive byte for byte")
    # refusals (B-M8): a hand-edited k under the old digest, a swapped subsample k, another full-gate rule, no status
    t = json.loads(kl_bytes)
    nm = "F3/G-ind|j2"
    t["e3_x"][nm][0] = next(k for k in KL.eligible("F3/G-ind", 2, *KL.E3_BLOCK) if k not in t["e3_x"][nm])
    refuses(lambda: check_inputs(KL.file_bytes(t), beacons, scope_bytes, sub_bytes), "a hand-edited KLISTS")
    s_bad = json.loads(sub_bytes)
    s_bad["sub"][0] = next(k for k in kl["e3_sub_order"] if k not in s_bad["sub"])
    refuses(lambda: check_inputs(kl_bytes, beacons, scope_bytes, KL.file_bytes(s_bad)), "a hand-swapped SUBSAMPLE k")
    s_bad = json.loads(sub_bytes)
    s_bad["full_exclude_j"] = []
    refuses(lambda: check_inputs(kl_bytes, beacons, scope_bytes, KL.file_bytes(s_bad)), "full_exclude_j = []")
    nost = scope_bytes.replace(b', "status": "ok"', b"", 1)
    ok(nost != scope_bytes, "test setup: a status field was removed")
    refuses(lambda: check_inputs(kl_bytes, beacons, nost, sub_bytes), "a scope record with no status")
    refuses(lambda: check_inputs(kl_bytes, beacons[:1], scope_bytes, sub_bytes), "one beacon file only")
    # the sealed and full-gate jobs
    jobs, fjobs, order, f_units = sealed_jobs(kl, sub, cfg, refs)
    names = [j["name"] for j in jobs + fjobs]
    ok(all(NAME_RE.match(n) for n in names) and len(set(names)) == len(names), "job names valid and unique")
    seen = {v: [] for v in VERSIONS}
    for u in order:
        if u["block"] == "x":
            ok([j["name"].split("-")[1] for j in u["jobs"]] == list(VERSIONS), "X pair: 0bc65c2 then HEAD")
            for jb in u["jobs"]:
                ok([int(x) for x in _arg(jb["cmd"], "--k").split(",")] == u["ks"], "chunk k list")
                seen[jb["name"].split("-")[1]] += [(u["cell"], k) for k in u["ks"]]
            for table in (CHUNK_S, CENSUS_S):  # within the target at the sizing costs and at the cost model's
                c = stat(table[(u["cell"], u["j"])])["central"]
                ok(len(u["ks"]) == 1 or len(u["ks"]) * c <= CHUNK_TARGET_S + 1e-9, "chunk within the CPU target")
    # the run commit's test_k_rule_matches_build_jobs_accepts needs at least 116 census X jobs (CHUNK_S)
    ok(sum(1 for j in jobs if j["name"].startswith("x-")) >= 116, "at least 116 census X jobs, as the run commit tests")
    for v in VERSIONS:
        ok(len(seen[v]) == KL.X_PER_VERSION and len(set(seen[v])) == KL.X_PER_VERSION, f"X draws at {v}")
    ok(set(seen["0bc65c2"]) == {(n.split("|j")[0], k) for n, ks in kl["e3_x"].items() for k in ks},
       "X job lists = the derived lists")
    blocks = [u["block"] for u in order]
    body = [bk for bk in blocks if bk in ("s", "x")]
    ok(body[:6] == ["s", "x", "s", "x", "s", "x"], "screens and census X interleaved")
    ok("f" not in blocks and len(fjobs) == 10, "the full gate is its own jobs file (O5b)")
    ok(sum(1 for j in jobs if j["name"].startswith("s-")) == 46, "46 screens")
    for j in fjobs:
        k = int(_arg(j["cmd"], "--k"))
        v = j["name"].split("-")[1]
        ok(_arg(j["cmd"], "--seed-from") == f"{cfg['sealed']}/screen/{v}/k{k:05d}", "seeded from the screen")
        ok(k in sub["full_gate_k"] and _arg(j["cmd"], "--out").startswith(cfg["full_out"] + "/full/"), "full root")
        ok(_arg(j["cmd"], "--ra-corrected") == RA_CORRECTED and float(_arg(j["cmd"], "--cpu-cap-h")) == FULL_CAP_H,
           "full gate: cap and corrected-R-a rule from the frozen constants")
    for j in jobs:
        out = _arg(j["cmd"], "--out")
        ok(out.startswith(cfg["sealed"] + "/"), f"{j['name']} writes outside the sealed folder")
        ok(_arg(j["cmd"], "--version-src") == cfg["src"][j["name"].split("-")[1]], f"{j['name']}: wrong source")
        ok(_arg(j["cmd"], "--block") == "E3" and _arg(j["cmd"], "--klists-sha256") == refs["klists_sha256"],
           "block and k-list digest named")
    for j in jobs + fjobs + sj:
        ok(accepts(j, kl, sub, refs, cfg) == [], f"{j['name']} accepted by the wrapper rule")
    # the wrapper rule refuses a k of another cell's list, a wrong digest, a screen k outside the subsample
    xj = next(j for j in jobs if j["name"].startswith("x-0bc65c2-F1_G-ind-j0"))
    other = next(k for n2, ks in sorted(kl["e3_x"].items()) if not n2.startswith("F1/G-ind") for k in ks
                 if k % 5 == 0 and k not in kl["e3_x"]["F1/G-ind|j0"])  # in another cell's list only
    bad = dict(xj, cmd=[(str(other) if c == _arg(xj["cmd"], "--k") else c) for c in xj["cmd"]])
    ok(accepts(bad, kl, sub, refs, cfg) != [], "a k from another cell's list is refused")
    bad = dict(xj, cmd=[("0" * 64 if c == refs["klists_sha256"] else c) for c in xj["cmd"]])
    ok(accepts(bad, kl, sub, refs, cfg) != [], "a wrong k-list digest is refused")
    sjob = next(j for j in jobs if j["name"].startswith("s-"))
    notsub = next(k for k in kl["e3_sub_order"] if k not in sub["sub"])
    bad = dict(sjob, cmd=[(str(notsub) if c == _arg(sjob["cmd"], "--k") else c) for c in sjob["cmd"]])
    ok(accepts(bad, kl, sub, refs, cfg) != [], "a screen k outside the subsample is refused")
    # cost: measured values reproduce the record's figures
    h0 = cost_table(kl)
    h1 = cost_table(kl, sub)
    xc = h0["census X (1,000 k x 2 versions)"]["central"]
    ok(15 < xc < 30, f"census X central {xc:.1f} CPU-h")
    ok(h1["total"]["low"] <= h1["total"]["central"] <= h1["total"]["high"], "cost ordering")
    ok(abs((1164.53125 + 3299.40625) / 3600 - 1.24) < 0.005 and FULL_S["single station"]["central"] == 4464,
       "k13104 full gate 4,464 s = 1.24 CPU-h")
    ok(abs(sum([1.24, 3.62, 7.96, 5.78, 1.18]) / 5 - 3.956) < 1e-9, "B5: five full runs average about 4 CPU-h")
    # 10.9.1 (2026-10-16): k13062 at 0bc65c2 joins the trains; k13115 at 0bc65c2 is the double's second timing
    ok(abs(screen_cost("train")["central"] - 394.0) < 0.1, "train screen central 394 s (was 417.3 before 10.9.1)")
    ok(screen_cost("double station") == dict(low=4237, central=4425.0, high=9226),
       "double screen 4,237 / 4,425 / 9,226")
    # 10.9.2 (O20): F4/G-ind j2 has 10 records (8 draws), central 217.03 s (was 284.8, a two-draw mean)
    ok(len(CENSUS_S[("F4/G-ind", 2)]) == 10 and abs(stat(CENSUS_S[("F4/G-ind", 2)])["central"] - 217.03) < 0.01,
       "F4/G-ind j2 census central 217.0 s")
    ok(abs(full_draw_cost("no-fault train")["central"] - (20822 - 394.0 + 16573)) < 1, "no-fault train continues")
    # the cap counts the full-gate job's own CPU, the screen not included (6.6.4, as e3_gate_run.py applies it)
    ok(full_draw_cost("double station")["high"] == FULL_CAP_H * 3600, "a job may use its whole cap after its screen")
    ok(full_draw_cost("no-fault train")["high"] == FULL_CAP_H * 3600, "the cap bounds as-built + continuation")
    ok(all(full_draw_cost(tp)[key] <= FULL_CAP_H * 3600 for tp in FULL_S for key in ("low", "central", "high")),
       "the cap bounds every job")
    if tmp:
        with open(os.path.join(tmp, "jobs.json"), "w", encoding="utf-8", newline="\n") as fh:
            json.dump(jobs, fh, indent=1)
    if fails:
        print(f"build_jobs selftest: FAIL ({len(fails)})")
        for f in fails:
            print("  -", f)
        return 1
    print(f"build_jobs selftest: OK ({len(jobs)} sealed jobs: {sum(1 for j in jobs if j['name'].startswith('x-'))} "
          f"census X, 46 screens; {len(fjobs)} full-gate jobs in their own file; inputs re-derived byte for byte and "
          f"5 tamperings refused; every job passes the wrapper k rule and 3 bad ones fail it; census X central "
          f"{xc:.1f} CPU-h)")
    return 0


def _ref(path):
    data = open(path, "rb").read()
    return os.path.abspath(path).replace("\\", "/"), data


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    for nm in ("scope", "sealed", "cost"):
        a = sp.add_parser(nm)
        a.add_argument("--klists", required=True)
        if nm == "scope":
            a.add_argument("--batch", type=int, required=True)
            a.add_argument("--out", required=True)
        if nm == "cost":
            a.add_argument("--subsample", default=None)
        if nm == "sealed":
            a.add_argument("--beacon", action="append", required=True)
            a.add_argument("--scope", required=True)
            a.add_argument("--subsample", required=True)
            a.add_argument("--out", required=True)
            a.add_argument("--full-out", required=True)
            a.add_argument("--plan", required=True)
    a = sp.add_parser("selftest")
    a.add_argument("--tmp", default=None)
    a = ap.parse_args(argv)
    if a.cmd == "selftest":
        return selftest(a.tmp)
    cfg = dict(CFG)
    kl_path, kl_bytes = _ref(a.klists)
    kl = json.loads(kl_bytes)
    if a.cmd == "cost":
        sub = json.load(open(a.subsample, encoding="utf-8")) if a.subsample else None
        print_cost(cost_table(kl, sub))
        return 0
    for p in [a.out] + ([a.full_out, a.plan] if a.cmd == "sealed" else []):
        if os.path.exists(p):
            raise SystemExit(f"{p} exists: nothing is overwritten")
    refs = dict(klists=kl_path, klists_sha256=sha_bytes(kl_bytes))
    if a.cmd == "scope":
        jobs, pairing = scope_jobs(kl, a.batch, cfg, refs)
        with open(a.out, "wb") as fh:
            fh.write(KL.file_bytes(jobs))
        print(f"{len(jobs)} scope job -> {a.out}; its plant records: {pairing}")
        return 0
    beacons = [(r, json.loads(r)) for r in (open(p, "rb").read() for p in a.beacon)]
    scope_bytes = open(a.scope, "rb").read()
    sub_path, sub_bytes = _ref(a.subsample)
    kl, sub = check_inputs(kl_bytes, beacons, scope_bytes, sub_bytes)
    refs.update(subsample=sub_path, subsample_sha256=sha_bytes(sub_bytes))
    jobs, fjobs, order, f_units = sealed_jobs(kl, sub, cfg, refs)
    jb, fb = KL.file_bytes(jobs), KL.file_bytes(fjobs)
    h = cost_table(kl, sub)
    plan = dict(klists_sha256=refs["klists_sha256"], klists_digest=kl["digest"], round=kl["round"],
                subsample_sha256=refs["subsample_sha256"], scope_sha256=sha_bytes(scope_bytes),
                jobs_sha256=sha_bytes(jb), full_jobs_sha256=sha_bytes(fb), jobs=len(jobs), full_jobs=len(fjobs),
                params=dict(chunk_target_s=CHUNK_TARGET_S, full_cap_h=FULL_CAP_H, full_after_h3b=FULL_AFTER_H3B,
                            ra_corrected=RA_CORRECTED, screen_stage=SCREEN_STAGE, sub_n=KL.SUB_N,
                            full_n_k=KL.FULL_N_K, full_exclude_j=list(KL.FULL_EXCLUDE_J)),
                cost_cpu_h=h,
                order=[dict(block=u["block"], jobs=[j["name"] for j in u["jobs"]]) for u in order + f_units])
    pb = KL.file_bytes(plan)
    for p, data in ((a.out, jb), (a.full_out, fb), (a.plan, pb)):
        with open(p, "wb") as fh:
            fh.write(data)
    print(f"{len(jobs)} sealed jobs -> {a.out} (SHA-256 {sha_bytes(jb)})")
    print(f"{len(fjobs)} full-gate jobs -> {a.full_out} (SHA-256 {sha_bytes(fb)})")
    print(f"plan -> {a.plan} (SHA-256 {sha_bytes(pb)})")
    print_cost(h)
    return 0


if __name__ == "__main__":
    sys.exit(main())
