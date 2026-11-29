"""AV-min harness (AVMIN.md section 14). DEVELOPMENT ONLY; nothing here is a reported result.

The harness MAY import generators and validation (AV-min itself may not). It
* renders bundles for draws that exist only as task pickles (run 1's pilot draws) with the generator's own writer
  (``generators.bundle.write_bundle`` with ``ticket_options``) at this worktree's commit, never the generators command
  line, into D:/worldparts-data/avmin/bundles/<run>/<id>/{r1/, gold.json, scope.json, provenance.json};
* supplies the gold as the admission gate has it (dev bundles: the truth file's keys.diagnosis; pickled draws: the
  drawn faults with the vocabulary's tolerance floor, labelled harness_tol_floor; since build 5, when the original
  gate has been run on the same draw (D:/worldparts-data/avmin/gate/<run>/, finished, identity checked), the gate's
  own tol, labelled tol_source "gate", with the run recorded: with_gate_tol, --gate-run, --no-gate-tol);
* runs AV-min as a subprocess on a copy of r1 (task.json removed) in a neutral temp folder, with the gold in a sibling
  folder and an empty working directory, BLAS at one thread and idle priority, one at a time (two with --workers 2);
* records results to D:/worldparts-data/avmin/runs/<name>/results.jsonl and writes summary.md.

Seed rules (PREREG-H3A 3.1 and 3.3.6, narrowed for H3b): census k below 10000 are refused; new development draws only
from k 13122-13499 (13000-13121 are drawn already and are read again, never drawn); k 13500-13999 is the AV-min
calibration's block, for the calibration only (avmin_calibrate --calibration-from); never the test stream.
Writes only under D:/worldparts-data/avmin/.

Usage (PY=D:/worldparts-data/mutation/venv-branch/Scripts/python.exe; PYTHONPATH=<worktree>):
    $PY -P research/avmin_harness.py checks --name <run>             # every check listed in AVMIN.md section 17
    $PY -P research/avmin_harness.py run --name <run> --items D1,dev,run1   [--workers 1]
                                         [--gate-run <gate run> ...] [--no-gate-tol]
    $PY -P research/avmin_harness.py report --name <run>
"""

from __future__ import annotations

import os

for _v in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import argparse  # noqa: E402
import hashlib  # noqa: E402
import json  # noqa: E402
import pickle  # noqa: E402
import re  # noqa: E402
import shutil  # noqa: E402
import subprocess  # noqa: E402
import sys  # noqa: E402
import time  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = "D:/worldparts-data/avmin"
PY = sys.executable
CELL = ("F3", "G-ind")
PILOT = "D:/worldparts-data/mutation/pilot-m1m1b-20261007"
PILOT_COMMIT = "f100427"
DEV = os.path.join(os.path.dirname(ROOT), "opsbench-bundles", "dev")
D1 = os.path.join(os.path.dirname(ROOT), "opsbench-bundles", "dev_superseded", "fix-2a", "ops-f3-002-a0")
TRUTH = os.path.join(os.path.dirname(ROOT), "worldparts-opsbench", "truth", "dev")
LABELLER_RUNS = ("D:/worldparts-data/labeller/runs/dev-20261008-review",
                 "D:/worldparts-data/labeller/runs/dev-20261008-review-B")
NEW_K = (13122, 13499)  # new development draws (H3a 3.3.6: 13000-13121 hold the fresh blocks, all drawn)
CAL_K = (13500, 13999)  # the AV-min calibration block: the calibration only, and nothing else on it (H3a 3.1, O11)
CAL_FOLDER = "avmin-cal"  # the calibration's draws (<DATA>/avmin-cal/draws) and bundles (<DATA>/bundles/avmin-cal)
RUN1_PKL = re.compile(r"(clean|M1b?_[0-9.]+)\.pkl")  # run 1's pickles, <PILOT>/draws/k<k>/<name>.pkl
IDLE =0x00000040  # IDLE_PRIORITY_CLASS
FORBIDDEN_WRITE = ("opsbench-bundles", os.path.join("worldparts-opsbench", "sealed"),
                   os.path.join("worldparts-opsbench", "truth"), os.path.join("worldparts-opsbench", "work"))


class SeedRefused(Exception):
    pass


def check_k(k, new=False, calibration=False):
    """Development seeds only (PREREG-H3A 3.1 and 3.3.6, narrowed for H3b): never census k < 10000; the calibration
    block 13500-13999 for the calibration only (``calibration``), and the calibration only on it, also to read a draw
    again; a new draw (``new``: a draw is made, not a pickle read again) only from 13122-13499, or from 13500-13999 for
    the calibration."""
    k = int(k)
    if k < 10000:
        raise SeedRefused(f"census k {k} < 10000 is never used")
    in_cal = CAL_K[0] <= k <= CAL_K[1]
    if calibration and not in_cal:
        raise SeedRefused(f"the AV-min calibration uses k {CAL_K[0]}-{CAL_K[1]} only (got {k})")
    if in_cal and not calibration:
        raise SeedRefused(f"k {k} is in the AV-min calibration block {CAL_K[0]}-{CAL_K[1]}: the calibration only")
    if new and not calibration and not (NEW_K[0] <= k <= NEW_K[1]):
        raise SeedRefused(f"new development draws only from k {NEW_K[0]}-{NEW_K[1]} (got {k})")
    return k


def _norm(p):
    return os.path.abspath(p).replace("\\", "/").lower()


def check_pickle(pkl, k, calibration=False):
    """The pickle a k label is rendered from (review of the H3b guards): check_k on the label, then the path. The file
    is k<k>.pkl, or run 1's <PILOT>/draws/k<k>/{clean,M1_<dose>,M1b_<dose>}.pkl; a calibration draw comes from
    <DATA>/avmin-cal and nothing else does. render_pickle checks the task's id against the label once it is loaded."""
    k = check_k(k, calibration=calibration)
    p, name = _norm(pkl), os.path.basename(pkl)
    run1 = os.path.dirname(p) == _norm(os.path.join(PILOT, "draws", f"k{k}")) and RUN1_PKL.fullmatch(name)
    if name != f"k{k}.pkl" and not run1:
        raise SeedRefused(f"k{k}: {pkl} is not k{k}.pkl (nor run 1's pickle of k{k})")
    under_cal = p.startswith(_norm(os.path.join(DATA, CAL_FOLDER)) + "/")
    if under_cal != bool(calibration):
        raise SeedRefused(f"k{k}: {pkl}: " + ("a calibration draw is rendered for the calibration only" if under_cal
                                               else f"the calibration renders its own draws only ({CAL_FOLDER})"))
    return k


def check_out(path):
    p = os.path.abspath(path).replace("\\", "/")
    if not p.lower().startswith(DATA.lower()):
        raise RuntimeError(f"the harness writes only under {DATA}: {p}")
    for f in FORBIDDEN_WRITE:
        if f.replace("\\", "/") in p:
            raise RuntimeError(f"never write into {f}")
    return p


def git_head():
    try:
        return subprocess.run(["git", "-C", ROOT, "rev-parse", "--short", "HEAD"], capture_output=True, text=True,
                              check=True).stdout.strip()
    except Exception:  # noqa: BLE001
        return "unknown"


def sha_tree(folder):
    h = hashlib.sha256()
    for root, _, files in sorted(os.walk(folder)):
        for f in sorted(files):
            p = os.path.join(root, f)
            h.update(os.path.relpath(p, folder).replace("\\", "/").encode())
            with open(p, "rb") as fh:
                h.update(fh.read())
    return h.hexdigest()


# ------------------------------------------------------------------------------------------------------- gold


def floor_tol(task, name):
    """The gate's own A5.1 tolerance floor of a truth fault's magnitude (``validation.validate._floor``: a sensor
    fault's floor is 0.5 x its host's stated accuracy, clogged_filter's max(3 %, 0.01 bar / rated drop)), read in the
    harness only. It is a lower bound on the gate's tol = max(3 SD, floor) (label harness_tol_floor): R2b decisions on
    pickled draws are provisional."""
    from validation.validate import _floor

    return float(_floor(task, name))


def gold_from_task(task):
    from validation.validate import _truth_magnitudes

    if not task.faults:
        return dict(kind="diagnosis", label="no_fault", faults=[], magnitudes={}, source="harness: task.faults empty")
    tm = _truth_magnitudes(task)
    mags = {}
    for f in task.faults:
        v = tm.get(f.name)
        mags[f.name] = dict(value=None if v is None else float(v),
                            tol=floor_tol(task, f.name) if v is not None else None)
    return dict(kind="diagnosis", label="identified", faults=sorted(f.name for f in task.faults), magnitudes=mags,
                tol_source="harness_tol_floor",
                source="harness: task.faults (signed sensor magnitudes); tol = the gate's A5.1 floor "
                       "(validation.validate._floor), a lower bound on the gate's max(3 SD, floor): R2b is provisional")


def gold_from_truth(task_id):
    with open(os.path.join(TRUTH, f"{task_id}.truth.json"), encoding="utf-8") as fh:
        t = json.load(fh)
    g = dict(t["keys"]["diagnosis"])
    g["source"] = f"truth/dev/{task_id}.truth.json keys.diagnosis"
    return g


# ---------------------------------------------------------------------------- the gate's own tol (build 5, part a)
# A pickled draw's gold carries the gate's A5.1 floor (harness_tol_floor), a lower bound on the gate's tol =
# max(3 SD, floor). When the original gate has been run on the same draw (D:/worldparts-data/avmin/gate/<run>/, written
# by gate_run.py), its tol replaces the floor: tol_source "gate", with the run recorded (AVMIN.md section 14, 17i).

GATE_STAGES = ("full", "tol")  # gate stages that give a tol, in order of preference
GATE_NOT_COMPARED = ("task.json", "task.pkl")  # bundle files AV-min never reads
_GATE_CACHE = {}


class GateMismatch(RuntimeError):
    """A gate run named explicitly is not finished, or is not on the draw AV-min sees."""


def gate_root():
    return os.path.join(DATA, "gate")


def file_sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def bundle_sha_of(r1):
    """{relative path: sha256} of a bundle's r1 files, without task.json and task.pkl."""
    out = {}
    for root, _, files in os.walk(r1):
        for f in files:
            rel = os.path.relpath(os.path.join(root, f), r1).replace("\\", "/")
            if rel not in GATE_NOT_COMPARED:
                out[rel] = file_sha(os.path.join(root, f))
    return dict(sorted(out.items()))


def _gate_folder(name_or_path):
    if os.path.isabs(name_or_path) or "/" in name_or_path or "\\" in name_or_path:
        return os.path.abspath(name_or_path)
    return os.path.join(gate_root(), name_or_path)


def read_gate_run(name_or_path):
    """A finished gate run as the harness uses it, or None when it is not finished (no DONE.json, which gate_run.py
    writes last, or no summary.json). The gate's verdict: admitted True / False for the full stage; for the tol stage
    False when its screen or its key rules reject the draw, else None (that stage does not decide admission). tol:
    {fault: the gate's tol} from the gate's answer key (full: result.magnitude_truth; tol stage: result.truth, when
    it had its N_TOL oracle realisations), or None when the gate gave none."""
    folder = _gate_folder(name_or_path)
    if not (os.path.isfile(os.path.join(folder, "DONE.json")) and os.path.isfile(os.path.join(folder, "summary.json"))):
        return None
    with open(os.path.join(folder, "summary.json"), encoding="utf-8") as fh:
        s = json.load(fh)
    res = s.get("result") or {}
    stage = s.get("stage")
    if stage == "full":
        rej = res.get("rejections") or []
        admitted = res.get("accepted")
        admitted = None if admitted is None else bool(admitted)
        key = res.get("magnitude_truth") or None
        n = res.get("n_real")
    elif stage == "tol":
        rej = list(res.get("screen_rejections") or []) + list(res.get("key_rejections") or [])
        admitted = False if rej else None
        key = ((res.get("truth") or {}).get("magnitudes") or None) if res.get("tol_ok") else None
        n = res.get("n_oracle")
    else:
        rej, admitted, key, n = [], None, None, None
    stats = res.get("magnitude_stats") or {}
    checks = s.get("checks") or {}
    pv = s.get("provenance") or {}
    return dict(run=os.path.basename(os.path.normpath(folder)), folder=folder.replace("\\", "/"), stage=stage,
                k=s.get("k"), ended=s.get("ended"), checks_ok=bool(checks.get("ok")),
                pickle_sha256=(s.get("draw") or {}).get("pickle_sha256"),
                gold=(checks.get("gold") or {}).get("fresh"), admitted=admitted, rejections=[list(r) for r in rej],
                verdict=res.get("verdict"), n=n,
                tol={f: d.get("tol") for f, d in key.items()} if key else None,
                values={f: d.get("value") for f, d in key.items()} if key else None,
                floor={f: d.get("floor") for f, d in stats.items()} or None,
                commit=pv.get("commit_short"), seqval_hash=(pv.get("seqval_code_hash_full") or "")[:16] or None)


def gate_bundle_sha(g):
    """{relative path: sha256} of the bundle the gate run rendered (bundle/r1), cached per run folder."""
    done = os.path.join(g["folder"], "DONE.json")
    key = (g["folder"], os.path.getmtime(done) if os.path.isfile(done) else None)
    if key not in _GATE_CACHE:
        r1 = os.path.join(g["folder"], "bundle", "r1")
        _GATE_CACHE[key] = bundle_sha_of(r1) if os.path.isdir(r1) else {}
    return _GATE_CACHE[key]


def graded_magnitudes(gold):
    """The gold's magnitudes that grading compares (agentview.decide.grade: a value, and not reverse_rotation)."""
    return [f for f, m in (gold.get("magnitudes") or {}).items()
            if m.get("value") is not None and f != "reverse_rotation"]


def _same_value(a, b):
    if a is None or b is None:
        return a is None and b is None
    return abs(float(a) - float(b)) <= 1e-9 * max(1.0, abs(float(a)))


def gate_identity(g, gold, bundle_sha, pickle_sha=None):
    """Why gate run g is not on the draw (empty: it is). The gate's own identity checks must have passed (its
    pickle, bundle and gold against AV-min's census draw); every file of ``bundle_sha`` (the files AV-min read, or the
    item's r1 without task.json) must be in the gate's rendered bundle with the same sha256; the gold's label, names
    and values must be the gate's; and, when known, the pickle's sha256 too."""
    why = []
    if not g.get("checks_ok"):
        why.append("the gate run's own identity checks did not pass")
    if pickle_sha and g.get("pickle_sha256") != pickle_sha:
        why.append(f"pickle sha256 {str(g.get('pickle_sha256'))[:12]} is not {pickle_sha[:12]}")
    if not bundle_sha:
        why.append("no bundle hashes to compare")
    else:
        gb = gate_bundle_sha(g)
        bad = sorted(rel for rel, h in bundle_sha.items() if gb.get(rel) != h)
        if bad:
            why.append(f"bundle files differ or are missing in the gate's render: {bad}")
    gg = g.get("gold") or {}
    if gg.get("label") != gold.get("label") or sorted(gg.get("faults") or []) != sorted(gold.get("faults") or []):
        why.append(f"gold names differ: gate {gg.get('label')} {gg.get('faults')}, "
                   f"draw {gold.get('label')} {gold.get('faults')}")
    else:
        for f in graded_magnitudes(gold):
            gv = ((gg.get("magnitudes") or {}).get(f) or {}).get("value")
            if not _same_value(gv, gold["magnitudes"][f]["value"]):
                why.append(f"gold value of {f} differs: gate {gv}, draw {gold['magnitudes'][f]['value']}")
    return why


def gate_runs_for(k):
    """The finished gate runs of census k whose stage gives a tol: full before tol, the latest first in each."""
    root = gate_root()
    if not os.path.isdir(root):
        return []
    out = []
    for d in sorted(os.listdir(root)):
        if not os.path.isfile(os.path.join(root, d, "DONE.json")):
            continue
        try:
            g = read_gate_run(os.path.join(root, d))
        except (OSError, ValueError):
            continue
        if g and g.get("k") == k and g.get("stage") in GATE_STAGES:
            out.append(g)
    out.sort(key=lambda g: g.get("ended") or "", reverse=True)
    out.sort(key=lambda g: GATE_STAGES.index(g["stage"]))
    return out


def gate_record(g, how):
    """What the gold records of the gate run it used."""
    return dict(run=g["run"], folder=g["folder"], stage=g["stage"], how=how, ended=g["ended"], commit=g["commit"],
                seqval_hash=g["seqval_hash"], admitted=g["admitted"], rejections=g["rejections"],
                verdict=g["verdict"], n=g["n"], tol=g["tol"], floor=g["floor"])


def with_gate_tol(gold, k, bundle_sha, pickle_sha=None, runs=(), lookup=True):
    """The gold with the gate's own tol when a finished gate run of the same draw gives one (tol_source 'gate'),
    else unchanged (the floor, tol_source 'harness_tol_floor'). Returns (gold, info); the gold handed in is not
    changed.

    * ``runs``: gate runs named explicitly (folder names under gate_root(), or paths). Each applies to its own draw
      (its summary's k); one that is not finished, or not this draw (gate_identity), raises GateMismatch.
    * ``lookup``: otherwise the finished runs of this k are taken in order (full before tol, the latest first); the
      first that is this draw is used, the others are listed as skipped with the reason.
    * The run used gives a tol only when its answer key has one for every graded magnitude, with the gold's value.
      If it has none (the gate does not admit the draw at its screen), the floor stays, and the gold records the
      gate's verdict (``gate``, with a note). A no-fault gold only gains the verdict.

    info: mode ('explicit', 'auto' or 'off'), chosen (run name or None), considered (run names), skipped."""
    gold = json.loads(json.dumps(gold))
    info = dict(mode="off", chosen=None, considered=[], skipped=[])
    chosen, how = None, None
    for name in runs or ():
        g = read_gate_run(name)
        if g is None:
            raise GateMismatch(f"gate run {name} is not finished (no DONE.json or summary.json)")
        if g.get("k") != k:
            continue
        why = gate_identity(g, gold, bundle_sha, pickle_sha)
        if why:
            raise GateMismatch(f"gate run {g['run']} is not this draw (k{k}): {'; '.join(why)}")
        chosen, how = g, "explicit"
        info.update(mode="explicit", considered=[g["run"]])
        break
    if chosen is None and lookup:
        cands = gate_runs_for(k)
        info.update(mode="auto", considered=[g["run"] for g in cands])
        for g in cands:
            why = gate_identity(g, gold, bundle_sha, pickle_sha)
            if why:
                info["skipped"].append(dict(run=g["run"], why=why))
                continue
            chosen, how = g, "lookup"
            break
    if chosen is None:
        return gold, info
    info["chosen"] = chosen["run"]
    rec = gate_record(chosen, how)
    graded = graded_magnitudes(gold)
    tol = chosen.get("tol") or {}
    vals = chosen.get("values") or {}
    missing = [f for f in graded if tol.get(f) is None or not _same_value(vals.get(f), gold["magnitudes"][f]["value"])]
    if graded and not missing:
        for f in graded:
            gold["magnitudes"][f]["tol"] = float(tol[f])
        gold["tol_source"] = "gate"
        gold["source"] = (f"harness: task.faults (signed sensor magnitudes); tol = the gate's own tol, "
                          f"max(3 SD, floor), from gate run {chosen['run']} (stage {chosen['stage']}); "
                          f"its A5.1 floor was {chosen.get('floor')}")
    elif graded:
        rec["note"] = (f"no tol from the gate for {missing}: the floor stays (tol_source {gold.get('tol_source')}); "
                       f"gate verdict: {chosen.get('verdict') or chosen.get('rejections')}")
    gold["gate"] = rec
    return gold, info


def floor_gold(gold):
    """The gold with each graded magnitude's tol set back to the gate's A5.1 floor (owner decision 2026-10-12,
    AVMIN.md section 19), or None when the gold's tol is not the gate's or the gate run records no floor for a graded
    magnitude."""
    if gold.get("tol_source") != "gate":
        return None
    floors = (gold.get("gate") or {}).get("floor") or {}
    g = json.loads(json.dumps(gold))
    for f in graded_magnitudes(g):
        if floors.get(f) is None:
            return None
        g["magnitudes"][f]["tol"] = float(floors[f])
    g["tol_source"] = "harness_tol_floor"
    return g


def primary_reading(rec):
    """The reading a decision.json decided on: 'primary' -> 'reading' (H3b: documented/ticket), else build 5's
    wide/ticket."""
    return ((rec or {}).get("primary") or {}).get("reading") or "wide/ticket"


FLOOR_REJECTS = ("REJECT", "BAND_DEPENDENT", "NEEDS_RERUN")  # the floor's outcomes that are not an acceptance


def floor_reading(gold, rec, t_fit=None):
    """Owner decision 2026-10-12: where the gate's tol decides, the decision the floor alone gives is reported beside
    it, and an ACCEPT that the floor alone would reject is labelled accepted_under_grader_tol. The floor decision is
    the regrade tool's (avmin_regrade.regrade_record, decide's own R2 code on the record's readings), with R1 at
    ``t_fit`` (OD8b; None: the record's own T_fit, as a harness row reads its record; review of the follow-up,
    2026-10-17: avmin_regrade.py --t-fit passes its T_fit, so the floor reading of a regraded line is the one a decide
    at that T_fit gives). Empty when the gold's tol is not the gate's; floor_reading None when the record has no
    readings to regrade."""
    fg = floor_gold(gold)
    if fg is None:
        return {}
    import avmin_regrade as RG  # lazy: avmin_regrade imports this module

    rg = RG.regrade_record(rec, fg, t_fit)
    if rg is None:
        return dict(floor_reading=None, accepted_under_grader_tol=False)
    # H3b: under the floor an ACCEPT can become a rejection that needs a band check the record does not hold
    # (NEEDS_RERUN, needs_rerun carried), or one that is band-dependent; neither is an ACCEPT, so the label holds
    return dict(floor_reading=dict(decision=rg["decision"], reasons=rg["reasons"],
                                   needs_rerun=bool(rg.get("needs_rerun"))),
                accepted_under_grader_tol=rec.get("decision") == "ACCEPT" and rg["decision"] in FLOOR_REJECTS)


def apply_gate_tol(item, runs=(), lookup=True):
    """Before an AV-min run: an item whose gold the harness made from a pickled draw (gold_from_task) gets the gate's
    tol when a gate run of the same draw has one (with_gate_tol). Golds from a truth file (dev bundles, D1) carry the
    gate's key already and are left alone (gate_lookup mode 'n/a')."""
    g = item.get("gold") or {}
    if item.get("k") is None or not str(g.get("source", "")).startswith("harness:"):
        item["gate_lookup"] = dict(mode="n/a", chosen=None, considered=[], skipped=[],
                                   why="not a pickled census draw with a harness gold")
        return item
    psha = item.get("pickle_sha256") or (item.get("provenance") or {}).get("pickle_sha256")
    if psha is None and item.get("pkl") and os.path.isfile(item["pkl"]):
        psha = file_sha(item["pkl"])
    item["gold"], item["gate_lookup"] = with_gate_tol(g, int(item["k"]), bundle_sha_of(item["r1"]), psha, runs,
                                                      lookup)
    return item


# ------------------------------------------------------------------------------------------------------ render


def render_pickle(pkl, k, out_dir, check_determinism=False, calibration=False):
    """Render r1 of a pickled census draw with the generator's own writer at this worktree's commit. A draw of the
    calibration block is rendered only for the calibration (``calibration``), and the pickle must be the label's
    (check_pickle; its task id is census_slot's for k)."""
    check_pickle(pkl, k, calibration=calibration)  # before anything is imported or read
    from generators.bundle import write_bundle
    from generators.devset import ticket_options
    from generators.mutation import census_slot

    out_dir = check_out(out_dir)
    with open(pkl, "rb") as fh:
        task = pickle.load(fh)
    slot = census_slot(CELL, k)
    if getattr(task, "task_id", None) != slot.task_id:  # before anything is written
        raise SeedRefused(f"k{k}: {pkl} holds task {getattr(task, 'task_id', None)!r}, not {slot.task_id!r}")
    r1 = os.path.join(out_dir, "r1")
    if os.path.isdir(r1):
        shutil.rmtree(r1)
    write_bundle(task, slot, slot.set, r1, 1, options=ticket_options(task))
    det = None
    if check_determinism:
        tmp = check_out(os.path.join(DATA, "tmp", "det-" + hashlib.sha256(pkl.encode()).hexdigest()[:12]))
        if os.path.isdir(tmp):
            shutil.rmtree(tmp)
        write_bundle(task, slot, slot.set, tmp, 1, options=ticket_options(task))
        det = sha_tree(tmp) == sha_tree(r1)
        shutil.rmtree(tmp)
    gold = gold_from_task(task)
    scope = dict(generator=slot.generator, stratum=task.stratum, archetype=task.archetype, cell="/".join(CELL),
                 in_scope=slot.generator == "G-ind" and task.stratum != "ambiguous" and task.archetype != "filtration")
    prov = dict(pickle=pkl, pickle_sha256=hashlib.sha256(open(pkl, "rb").read()).hexdigest(),
                pickle_commit=PILOT_COMMIT, render_commit=git_head(), k=k, rendered=time.strftime("%Y-%m-%d %H:%M:%S"),
                deterministic=det, control=getattr(task.plant, "control", None))
    for name, obj in (("gold.json", gold), ("scope.json", scope), ("provenance.json", prov)):
        with open(os.path.join(out_dir, name), "w", encoding="utf-8", newline="\n") as fh:
            json.dump(obj, fh, indent=1, default=str)
    return dict(gold=gold, scope=scope, prov=prov)


def dev_item(task_id, folder=None, gold_id=None):
    folder = folder or os.path.join(DEV, task_id)
    with open(os.path.join(folder, "r1", "task.json"), encoding="utf-8") as fh:
        tj = json.load(fh)  # the harness reads task.json (AV-min never does)
    gold = gold_from_truth(gold_id or task_id)
    scope = dict(generator=tj["generator"], stratum=tj.get("stratum"), cell=tj.get("cell"),
                 in_scope=tj["generator"] == "G-ind" and tj.get("stratum") != "ambiguous"
                 and gold["label"] != "ambiguous")
    return dict(r1=os.path.join(folder, "r1"), gold=gold, scope=scope)


# ---------------------------------------------------------------------------------------------------------- run


def avmin_gold(gold):
    """The gold AV-min is handed: what the grading reads (label, faults, magnitudes with their tol) and where the tol
    came from (tol_source, source). The gate run's record (gold['gate']: its name and folder, which name the draw, its
    verdict and its screen's rejections, the gate's own answer to R2m's question) stays with the harness, in the
    results.jsonl row and run_provenance.json; the source of a gate tol does not name the run either (review of build
    5). A gold without a gate tol is handed as build 4 handed it."""
    g = {k: v for k, v in gold.items() if k != "gate"}
    if g.get("tol_source") == "gate":
        g["source"] = ("harness: task.faults (signed sensor magnitudes); tol = the original gate's own tol, "
                       "max(3 SD, floor), from a finished gate run of the same draw (recorded by the harness)")
    return g


def neutral_copy(r1, gold, tag):
    """Copy r1 (minus task.json) into a neutrally named folder under tmp, the gold into a sibling folder, and make
    an empty working directory."""
    h = hashlib.sha256((tag + r1).encode()).hexdigest()[:16]
    base = check_out(os.path.join(DATA, "tmp", h))
    if os.path.isdir(base):
        shutil.rmtree(base)
    b = os.path.join(base, "b")
    shutil.copytree(r1, b, ignore=shutil.ignore_patterns("task.json", "task.pkl"))
    os.makedirs(os.path.join(base, "g"))
    os.makedirs(os.path.join(base, "cwd"))
    gp = os.path.join(base, "g", "gold.json")
    with open(gp, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(gold, fh, indent=1)
    return base, b, gp


def code_provenance():
    """The worktree commit, whether agentview/ differs from it, and agentview_hash of the working tree."""
    from agentview.decide.pipeline import agentview_hash

    try:
        dirty = subprocess.run(["git", "-C", ROOT, "status", "--porcelain", "--", "agentview"], capture_output=True,
                               text=True, check=True).stdout.strip()
    except Exception:  # noqa: BLE001
        dirty = "unknown"
    return dict(commit=git_head(), agentview_dirty=bool(dirty), agentview_hash=agentview_hash())


def run_avmin(item, out, extra=(), keep_tmp=False, allow_dirty=False):
    """AV-min on a neutral copy: the bundle, gold and output folders carry no item name (the record is copied to
    ``out`` after the subprocess exits)."""
    prov = code_provenance()
    if prov["agentview_dirty"] and not allow_dirty:
        raise RuntimeError("agentview/ has uncommitted changes: commit before a recorded run (or --allow-dirty)")
    base, b, gp = neutral_copy(item["r1"], avmin_gold(item["gold"]), item["id"])
    o = os.path.join(base, "out")
    env = dict(os.environ)
    env.update(PYTHONPATH=ROOT, OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1", MKL_NUM_THREADS="1")
    cmd = [PY, "-P", "-m", "agentview", "decide", b, "--gold", gp, "--scope", item.get("scope_arg", "F3/G-ind"),
           "--out", o] + list(extra)
    t0 = time.time()
    kw = dict(creationflags=IDLE) if sys.platform == "win32" else {}
    p = subprocess.run(cmd, cwd=os.path.join(base, "cwd"), env=env, capture_output=True, text=True, **kw)
    wall = time.time() - t0
    os.makedirs(out, exist_ok=True)
    if os.path.isdir(o):
        for f in os.listdir(o):
            shutil.copy2(os.path.join(o, f), os.path.join(out, f))
    with open(os.path.join(out, "stdout.txt"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(p.stdout + "\n--- stderr\n" + p.stderr)
    if not keep_tmp:
        shutil.rmtree(base, ignore_errors=True)
    rec = None
    dj = os.path.join(out, "decision.json")
    if os.path.isfile(dj):
        with open(dj, encoding="utf-8") as fh:
            rec = json.load(fh)
        prov["hash_matches_decision"] = rec.get("agentview_hash") == prov["agentview_hash"]
        prov["speedups"] = rec.get("speedups")  # build 3's switches as decide recorded them (None: an older build)
        # build 5: where the gold's tol came from (AV-min's gold does not carry the gate run's record: avmin_gold)
        prov.update(tol_source=item["gold"].get("tol_source"), gate=item["gold"].get("gate"),
                    gate_lookup=item.get("gate_lookup"))
        rec["harness_code"] = prov
        with open(os.path.join(out, "run_provenance.json"), "w", encoding="utf-8", newline="\n") as fh:
            json.dump(prov, fh, indent=1)
    return rec, wall, " ".join(cmd), p.returncode


def summarize(item, rec, wall, cmd):
    out = dict(id=item["id"], variant=item.get("variant"), dose=item.get("dose"), k=item.get("k"),
               gold=item["gold"], scope=item["scope"], command=cmd, wall_s=wall)
    # build 5 (a): where the gold's tol came from, the gate run it came from (or whose verdict it records), and the
    # lookup (apply_gate_tol)
    out.update(tol_source=item["gold"].get("tol_source"), gate=item["gold"].get("gate"),
               gate_lookup=item.get("gate_lookup"))
    if rec is None:
        out["decision"] = "NO_RECORD"
        return out
    mi = rec.get("magnitude_interval")  # build 5 (b): the switch, and W of each magnitude of the decision's best
    pk = primary_reading(rec)
    wt = ((rec.get("readings") or {}).get(pk) or {}).get("magnitude_intervals") or {}
    # W with its bounds and kind: with the early stop, a 'bounded' W sits just above DET_W by construction
    out["magnitude_interval"] = None if mi is None else dict(
        on=mi.get("on"), settings=mi.get("settings"), early_stop=mi.get("early_stop"),
        margin_stop=mi.get("margin_stop"), cpu_s=mi.get("cpu_s"),
        W={n: {k: e.get(k) for k in ("W", "W_inner", "W_outer", "outer_certified", "ref_certified", "lo", "hi",
                                     "determinable", "kind", "stopped_on_margin")}
           for n, e in (wt.get("magnitudes") or {}).items()})
    out.update(code=rec.get("harness_code"), flags=rec.get("flags"), speedups=rec.get("speedups"),
               provisional_R2b=any(r_.get("rule") == "R2b" for r_ in rec.get("reasons") or [])
               and item["gold"].get("tol_source") == "harness_tol_floor")
    # owner decision 2026-10-12: the floor's decision beside the gate tol's, and the label (floor_reading)
    out.update(floor_reading(item["gold"], rec))
    out.update(decision=rec.get("decision"), reasons=rec.get("reasons"), cpu_s=rec.get("cost", {}).get("cpu_s"),
               control=rec.get("control"), archetype=rec.get("archetype"), parsimony=rec.get("parsimony"),
               pair_rule=rec.get("pair_rule"))
    # 2026-10-17: the T_fit R1 applied (OD8b; None: a record without a fit check and from before it) and the readings
    # that ran
    out.update(t_fit=(rec.get("fit_check") or {}).get("T_fit", (rec.get("t_fit") or {}).get("applied")),
               t_fit_source=(rec.get("t_fit") or {}).get("source"), readings_run=rec.get("readings_run"))
    # H3b (OD1 (b), OD2 (c)): the reading decided on, the margin, the band check and the censor mark
    out["primary_reading"] = pk
    if rec.get("primary"):
        m = rec.get("margin") or {}
        bc = rec.get("band_check") or {}
        out.update(outcome_detail=rec.get("outcome_detail"), censored=rec.get("censored"),
                   censor_binding=(rec.get("censor") or {}).get("binding"),
                   margin=dict(verdict=m.get("verdict"), dchi2=m.get("dchi2"), kind=m.get("kind"),
                               reason=m.get("reason"), competitor=m.get("competitor"),
                               competitor_kind=(m.get("competitor") or {}).get("kind")),
                   band_check=dict(status=bc.get("status"), survives=bc.get("survives"),
                                   tight_outcome=bc.get("tight_outcome"), slip_dependent=bc.get("slip_dependent"),
                                   trigger=bc.get("trigger"), off_band=(bc.get("need") or {}).get("off_band"),
                                   off_print=(bc.get("need") or {}).get("off_print"),
                                   refits=len(bc.get("refits") or []), cpu_s=bc.get("cpu_s")))
    b = rec.get("best")
    if b:
        out.update(best=b["id"], best_class=b["cls"], best_mags=b["mags"], chi2_nu=b["nu"],
                   per_tag_nu=b.get("per_tag_nu"))
    gw = ((rec.get("readings") or {}).get(pk) or {}).get("graded_world")
    if gw is not None:  # owner decision of 2026-10-17, (a): the world the primary reading's R2 graded
        out["graded_world"] = {k: gw.get(k) for k in ("id", "at", "below", "mags", "converged", "stop", "profiled",
                                                      "cut")}
    rd = rec.get("readings", {})
    # build 4 (F3): a narrow reading that is not graded has grade.correct None and kind None: 'not graded', not 'ok'
    out["readings"] = {k: dict(best=v["best"]["cls"],
                               grade="not graded" if v.get("graded") is False else (v["grade"]["kind"] or "ok"),
                               graded=v.get("graded"), magnitude_kind=v.get("magnitude_kind"),
                               competitor=(v["competitor"] or {}).get("cls"),
                               competitor_id=(v["competitor"] or {}).get("id"), best_id=v["best"]["id"],
                               dchi2=v["dchi2"], dchi2_kind=v.get("dchi2_kind"), chi2_nu=v["chi2_nu"], R3=v["R3"])
                       for k, v in rd.items()}
    out["unlogged_input_reading"] = rec.get("unlogged_input_reading")
    out["masks"] = {k: v for k, v in (rec.get("masks") or {}).items() if k in ("event_rows", "frozen_driver_rows",
                                                                                 "frozen_cmd_rows", "fold_rows")}
    out["simulations"] = rec.get("cost", {}).get("simulations")
    out["stage_cpu_s"] = rec.get("cost", {}).get("stage_cpu_s")
    return out


# ------------------------------------------------------------------------------------------------------ items


def items_d1():
    t = os.path.join(TRUTH, "ops-f3-002.meta.json")
    with open(t, encoding="utf-8") as fh:
        meta = json.load(fh)
    att = meta.get("attempt")
    it = dev_item("ops-f3-002", folder=D1, gold_id="ops-f3-002")
    it.update(id="D1/ops-f3-002-a0", variant="D1", meta_attempt=att)
    if att != 0:
        it["note"] = f"truth meta attempt {att} (expected 0)"
    return [it]


def items_dev():
    out = []
    for d in sorted(os.listdir(DEV)):
        if not d.startswith("ops-f3-"):
            continue
        it = dev_item(d)
        it.update(id=f"dev/{d}", variant="dev-clean")
        out.append(it)
    return out


RUN1 = [("k10022", "clean", None), ("k10022", "M1", 0.25), ("k10022", "M1", 1), ("k10022", "M1", 2),
        ("k10022", "M1", 3), ("k10042", "clean", None), ("k10042", "M1", 0.25), ("k10042", "M1", 1),
        ("k10042", "M1", 2), ("k10042", "M1", 3),
        ("k10022", "M1b", 0.25), ("k10022", "M1b", 2), ("k10042", "M1b", 0.25), ("k10042", "M1b", 2)]


def items_run1(render=True, which=RUN1):
    out = []
    for kk, var, dose in which:
        k = int(kk[1:])
        check_k(k)
        name = "clean" if var == "clean" else f"{var}_{dose:g}"
        pkl = os.path.join(PILOT, "draws", kk, f"{name}.pkl")
        bdir = os.path.join(DATA, "bundles", "run1", f"{kk}_{name}")
        if render or not os.path.isfile(os.path.join(bdir, "gold.json")):
            info = render_pickle(pkl, k, bdir, check_determinism=(var == "clean"))
        else:
            info = {n[:-5]: json.load(open(os.path.join(bdir, n), encoding="utf-8")) for n in
                    ("gold.json", "scope.json", "provenance.json")}
        if var != "clean":
            # mutants take their clean twin's gold (M1 and M1b do not change task.faults)
            with open(os.path.join(DATA, "bundles", "run1", f"{kk}_clean", "gold.json"), encoding="utf-8") as fh:
                twin = json.load(fh)
            info["gold"] = twin
        out.append(dict(id=f"run1/{kk}/{name}", r1=os.path.join(bdir, "r1"), gold=info["gold"], scope=info["scope"],
                        variant=var, dose=dose, k=k, provenance=info.get("prov") or info.get("provenance")))
    return out


# ------------------------------------------------------------------------------------------------- comparisons


def labeller_classes():
    out = {}
    for d in LABELLER_RUNS:
        p = os.path.join(d, "records.jsonl")
        if not os.path.isfile(p):
            continue
        for line in open(p, encoding="utf-8"):
            r = json.loads(line)
            out[r["draw"]["id"]] = {s: v.get("class") for s, v in r["settings"].items()}
    return out


def run1_screens():
    out = {}
    p = os.path.join(PILOT, "screens.jsonl")
    if os.path.isfile(p):
        for line in open(p, encoding="utf-8"):
            r = json.loads(line)
            m = re.search(r"(k\d+)[\\/]+([\w.]+)\.pkl$", r["path"])
            if m:
                out[f"{m.group(1)}/{m.group(2)}"] = dict(accepted=r.get("accepted"), label=r.get("label"),
                                                         faults=r.get("faults"), fitcheck_proxy=r.get("fitcheck_proxy"),
                                                         rejections=r.get("rejections"))
    return out


def run1_mutations():
    out = {}
    p = os.path.join(PILOT, "mutations.jsonl")
    if os.path.isfile(p):
        for line in open(p, encoding="utf-8"):
            r = json.loads(line)
            e = r.get("entry") or {}
            out[f"k{r['k']}/{r['op']}_{r['dose']:g}"] = {k: e.get(k) for k in (
                "dose_leaves_gate_prior_hz", "dose_fails_2b_hz", "beyond_tolerance", "in_gate_prior_after",
                "passes_iso9906_after", "head_change_pp")}
    return out


def run1_trim_kl():
    out = {}
    p = os.path.join(PILOT, "witness.jsonl")
    if os.path.isfile(p):
        for line in open(p, encoding="utf-8"):
            r = json.loads(line)
            out[f"k{r.get('k')}/M1_{r.get('dose'):g}"] = {k: r.get(k) for k in ("trim_fit", "kl", "np_power",
                                                                                   "in_vocabulary") if k in r}
    return out


PROXY_BAND = (0.8, 1.25)  # PILOT-M1M1B sections 2 and 6.5: the original gate = the acceptance screen + the fit proxy


def original_gate(screen):
    """The original gate's likely decision (PILOT-M1M1B sections 2 and 6.5): the acceptance screen together with the
    fit-check proxy band [0.8, 1.25]; None when the pilot did not screen that pickle."""
    if not screen:
        return None
    px = screen.get("fitcheck_proxy")
    in_band = px is not None and PROXY_BAND[0] <= px <= PROXY_BAND[1]
    if not screen.get("accepted"):
        why = "screen rejects"
    elif not in_band:
        why = f"fit proxy {px:.3g} outside [0.8, 1.25]"
    else:
        why = f"screen accepts, proxy {px:.3g} in band"
    return dict(decision="ACCEPT" if screen.get("accepted") and in_band else "REJECT", why=why)


# items on which some development change was made or validated, so they are not held out (review of build 1);
# excluded from any false-rejection or calibration statistic
DEV_USED = {
    "dev/ops-f3-003": "the VFD command reconstruction and input variance were added because it failed (chi2_nu 2.65)",
    "run1/k10042/": "the export-deadband prediction of FC-001 was tuned on k10042 clean",
    "run1/k10054/": "the frozen-run offset rule (offset_db = 5) was added after it failed (R4)",
    "dev/ops-f3-002": "the threshold twins (section 9.5a) were added after the review found its tie",
    "run1/k10022/": "the threshold twins (section 9.5a) were added after the review found the tie on M1 at 2 Hz",
}


def dev_used(item_id):
    for pat, why in DEV_USED.items():
        if (pat.endswith("/") and item_id.startswith(pat)) or item_id == pat:
            return why
    return None


def compare(rec):
    lab = labeller_classes()
    scr = run1_screens()
    mut = run1_mutations()
    wit = run1_trim_kl()
    key = None
    if rec.get("k") and rec.get("variant"):
        name = "clean" if rec["variant"] == "clean" else f"{rec['variant']}_{rec['dose']:g}"
        key = f"k{rec['k']}/{name}"
        rec["labeller"] = lab.get(f"head/pilot/k{rec['k']}/{name}")
        rec["run1_screen"] = scr.get(key)
        rec["original_gate"] = original_gate(scr.get(key))
        rec["run1_mutation"] = mut.get(key)
        rec["run1_trim_witness"] = wit.get(key)
    rec["development_item"] = dev_used(rec["id"])
    return rec


# ------------------------------------------------------------------------------------------------------ commands


def decide_extra(a):
    """decide's extra options for a run: --pairs all, build 3's speed-up switches, build 5's --magnitude-interval
    and --interval-early-stop, and (2026-10-17) --refit-readings and --t-fit (OD8b) when given (left out, decide's
    defaults apply: the switches on, the documented readings alone, T_fit the search's T_FIT)."""
    extra = []
    if getattr(a, "pairs_all", False):
        extra += ["--pairs", "all"]
    for opt in ("batch_jacobian", "short_singles", "magnitude_interval", "interval_early_stop",
                "interval_margin_stop", "refit_readings"):
        v = getattr(a, opt, None)
        if v is not None:
            extra += ["--" + opt.replace("_", "-"), v]
    t = getattr(a, "t_fit", None)
    if t is not None:
        extra += ["--t-fit", repr(float(t))]
    return extra


def cmd_run(a):
    name = a.name
    outdir = check_out(os.path.join(DATA, "runs", name))
    os.makedirs(outdir, exist_ok=True)
    items = []
    sel = a.items.split(",")
    if "D1" in sel:
        items += items_d1()
    if "dev" in sel:
        items += items_dev()
    if "run1" in sel:
        pool = RUN1 + [(f"k{k}", "clean", None) for k in (10002, 10046, 10050, 10054)]
        which = [w for w in pool if (not a.k or w[0] == a.k) and (a.k or w in RUN1)]
        items += items_run1(render=not a.no_render, which=which)
    for s in sel:
        if s.startswith("only:"):
            ids = set(s[5:].split("+"))
            items = [i for i in items if i["id"] in ids]
    res_path = os.path.join(outdir, "results.jsonl")
    done = set()
    if os.path.isfile(res_path) and not a.redo:
        done = {json.loads(x)["id"] for x in open(res_path, encoding="utf-8") if x.strip()}
    extra = decide_extra(a)
    for it in items:
        if it["id"] in done:
            continue
        print(time.strftime("%H:%M:%S"), "item", it["id"], flush=True)
        if not it["scope"].get("in_scope", True):
            rec = dict(id=it["id"], variant=it.get("variant"), gold=it["gold"], scope=it["scope"],
                       decision="OUT_OF_SCOPE", reasons=[dict(rule="SCOPE", detail=f"harness: {it['scope']}")],
                       command="(not sent: out of scope)")
        else:
            out = os.path.join(outdir, it["id"].replace("/", "__"))
            os.makedirs(out, exist_ok=True)
            apply_gate_tol(it, a.gate_run, not a.no_gate_tol)
            r, wall, cmd, rc = run_avmin(it, out, extra, allow_dirty=a.allow_dirty)
            rec = summarize(it, r, wall, cmd)
            rec["returncode"] = rc
        rec = compare(rec)
        with open(res_path, "a", encoding="utf-8", newline="\n") as fh:
            fh.write(json.dumps(rec, default=str) + "\n")
        print(time.strftime("%H:%M:%S"), it["id"], rec.get("decision"), [r_["rule"] for r_ in rec.get("reasons") or []],
              f"best {rec.get('best_class')} nu {rec.get('chi2_nu')}", f"cpu {rec.get('cpu_s')}", flush=True)
    cmd_report(a)


def _labeller_ln3(lab):
    if not lab:
        return "-"
    return " / ".join(str((lab.get(x) or {}).get("ln3")) for x in ("narrow", "wide"))


def decision_label(r):
    """A results row's decision for a summary: 'ACCEPT (censored)' for an ACCEPT a G row binds (H3b, OD1 (b): never
    evidence that the task is valid), else the decision."""
    d = r.get("decision")
    return f"{d} (censored)" if d == "ACCEPT" and r.get("censored") else str(d)


def margin_cell(r):
    """OD2's margin of a results row (H3b): verdict, D and the competitor's kind; '-' for build 5's rows."""
    m = r.get("margin") or {}
    if not m.get("verdict"):
        return "-"
    d = m.get("dchi2")
    ds = "-" if d is None else f"{float(d):.3g}"
    why = "; unresolved" if m.get("reason") == "upper bound" else ""
    return f"{m['verdict']}, {ds} ({m.get('competitor_kind') or m.get('kind')}{why})"


def band_cell(r):
    """The band check of a results row (H3b): status, and whether the rejection survives; '-' for build 5's rows."""
    b = r.get("band_check") or {}
    if not b.get("status"):
        return "-"
    out = str(b["status"])
    if b.get("survives") is not None:
        out += f", survives {b['survives']}"
    if b.get("tight_outcome"):
        out += f", there {b['tight_outcome']}"
    return out


def cmd_report(a):
    outdir = check_out(os.path.join(DATA, "runs", a.name))
    os.makedirs(outdir, exist_ok=True)
    rp = os.path.join(outdir, "results.jsonl")
    if getattr(a, "merge", ""):
        rows = []
        for src in a.merge.split(","):
            sp = os.path.join(DATA, "runs", src, "results.jsonl")
            rows += [x for x in open(sp, encoding="utf-8") if x.strip()]
        with open(rp, "w", encoding="utf-8", newline="\n") as fh:
            fh.write("".join(x if x.endswith("\n") else x + "\n" for x in rows))
    res = [json.loads(x) for x in open(rp, encoding="utf-8") if x.strip()]
    commits = sorted({(r.get("code") or {}).get("commit", "-") for r in res if r.get("code")})
    hashes = sorted({((r.get("code") or {}).get("agentview_hash") or "-")[:8] for r in res if r.get("code")})
    speedups = sorted({json.dumps(r.get("speedups"), sort_keys=True) for r in res if r.get("code")})
    dirty = any((r.get("code") or {}).get("agentview_dirty") for r in res)
    tfits = sorted({t_fit_label(r) for r in res if r.get("code")})
    rruns = sorted({json.dumps((r.get("readings_run") or {}).get("refitted")) for r in res if r.get("code")})
    n_stop = sum(1 for r in res if (r.get("readings_run") or {}).get("stopped"))
    L = [f"# AV-min harness run `{a.name}` (development; not a reported result)", "",
         f"Code: commits {commits}, agentview_hash {hashes}, agentview dirty in any run: {dirty}; results {len(res)}.",
         f"Speed-ups (decision.json 'speedups'; null: a build before 3): {', '.join(speedups) or '-'}.",
         f"R1 at T_fit (OD8b; None: no fit check): {', '.join(tfits) or '-'}. A calibrated T_fit is applied to these "
         "records by research/avmin_regrade.py --t-fit T, with no refit.",
         f"Refitted readings (null: a record from before 2026-10-17): {', '.join(rruns) or '-'}; requested but not "
         f"finished (readings_run.stopped): {n_stop} rows.",
         "", "Development items (some change was made or validated on them; not held out) are marked †.", "",
         "A censored ACCEPT (a G row binds it; never evidence that the task is valid) is shown 'ACCEPT (censored)'. "
         "'margin' is OD2's verdict on the expected delta chi2 (D, the competitor's kind); 'band' the band check of a "
         "rejection (OD1 (b)). Both '-' in build 5's records.", "",
         "| item | gold | decision | reasons | best world (primary reading) | chi2_nu | "
         "nearest other class, observed dchi2 (kind) | margin: verdict, D (kind) | band check | narrow | flags | "
         "CPU-s |", "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in res:
        g = r.get("gold", {})
        gs = g.get("label", "") + (" " + ", ".join(f"{k} {v.get('value'):.4g} ± {v.get('tol') or 0:.3g}"
                                                   for k, v in g.get("magnitudes", {}).items()
                                                   if v.get("value") is not None)
                                   if g.get("magnitudes") else "")
        gate = r.get("gate") or g.get("gate")
        if g.get("tol_source") == "gate" and gate:
            gs += f" (gate tol, {gate.get('run')})"
        rd = r.get("readings") or {}
        w = rd.get(r.get("primary_reading") or "wide/ticket") or {}
        n = rd.get("narrow/ticket") or {}
        dchi = w.get("dchi2")
        reasons = "; ".join(f"{x['rule']}: {x['detail']}" for x in r.get("reasons") or [])
        if r.get("provisional_R2b"):
            reasons += " (R2b provisional: harness floor tol)"
        if r.get("accepted_under_grader_tol"):
            reasons += " (accepted under the grader's tol; the floor alone: " + "; ".join(
                x["rule"] for x in (r.get("floor_reading") or {}).get("reasons") or []) + ")"
        if gate and gate.get("admitted") is False:
            reasons += f" (the gate does not admit the draw, {gate.get('run')}: " + "; ".join(
                str(x[-1]) for x in gate.get("rejections") or []) + ")"
        dag = " †" if r.get("development_item") else ""
        flags = "; ".join(r.get("flags") or []) or "-"
        dec = decision_label(r)
        mg, bcs = margin_cell(r), band_cell(r)
        if r.get("chi2_nu") is not None:
            L.append(f"| {r['id']}{dag} | {gs} | **{dec}** | {reasons} | {w.get('best_id', '-')} | "
                     f"{r.get('chi2_nu'):.3f} | {w.get('competitor')} `{w.get('competitor_id')}`, "
                     f"{'-' if dchi is None else f'{dchi:.2f}'} ({w.get('dchi2_kind', '-')}) | {mg} | {bcs} | "
                     f"{n.get('best', '-')} {n.get('grade', '')} | {flags} | {r.get('cpu_s') or 0:.0f} |")
        else:
            L.append(f"| {r['id']}{dag} | {gs} | **{dec}** | {reasons} | - | - | - | {mg} | {bcs} | - | - | "
                     f"{r.get('cpu_s') or 0:.0f} |")
    L += ["", "## Run 1 draws: AV-min against the labeller and the original gate", "",
          "Original gate (likely) = run 1's acceptance screen together with its fit-check proxy band [0.8, 1.25] "
          "(PILOT-M1M1B sections 2 and 6.5); '-' where the pilot did not screen that pickle.", "",
          "| item | AV-min | labeller class, ln 3 (narrow / wide) | original gate (likely) | run 1 screen, proxy | "
          "M1b thresholds |", "|---|---|---|---|---|---|"]
    for r in res:
        if not r.get("k") or not str(r.get("id", "")).startswith("run1/"):
            continue
        rs = ", ".join(x["rule"] for x in r.get("reasons") or [])
        sc = r.get("run1_screen")
        px = (sc or {}).get("fitcheck_proxy")
        ss = "-" if not sc else ("A" if sc.get("accepted") else "R") + f", {px if px is not None else float('nan'):.3g}"
        og = r.get("original_gate")
        ogs = "-" if not og else f"{og['decision']} ({og['why']})"
        mu = r.get("run1_mutation") or {}
        ms = "-" if not mu or mu.get("dose_fails_2b_hz") is None else (
            f"leaves prior {mu.get('dose_leaves_gate_prior_hz'):.3g} Hz, fails 2B {mu.get('dose_fails_2b_hz'):.3g} Hz")
        L.append(f"| {r['id']} | {r.get('decision')} {rs} | {_labeller_ln3(r.get('labeller'))} | {ogs} | {ss} | {ms} |")
    with open(os.path.join(outdir, "summary.md"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(L) + "\n")
    print("\n".join(L))


def add_magnitude_interval_option(p):
    """Build 5 (b): decide's --magnitude-interval and --interval-early-stop switches, for run (and avmin_calibrate)."""
    p.add_argument("--magnitude-interval", choices=("on", "off", "both"), default=None,
                   help="build 5 (b): the magnitude intervals and R2m (both: also on the narrow readings), passed to "
                        "decide (default: not passed; decide's default is on)")
    p.add_argument("--interval-early-stop", choices=("on", "off"), default=None,
                   help="build 5 (b): off searches both ends of each magnitude profile, so W is an estimate, not cut "
                        "just above DET_W (for a calibration of DET_W), passed to decide (default: not passed; "
                        "decide's default is on)")
    p.add_argument("--interval-margin-stop", choices=("on", "off"), default=None,
                   help="owner decision 2026-10-13: off restores build 5's profile stop (no margin stop), passed "
                        "to decide (default: not passed; decide's default is on)")


def t_fit_label(row):
    """A results.jsonl row's T_fit as summary.md names it (review of the follow-up, 2026-10-17: a run graded at the
    default says so)."""
    t, src = row.get("t_fit"), row.get("t_fit_source")
    if src == "default":
        return f"{t} (the default: no --t-fit given)"
    if src == "setting":
        return f"{t} (--t-fit)"
    return str(t)


def t_fit_arg(s):
    """--t-fit's value, checked before a run starts (review of the follow-up, 2026-10-17; decide refuses it too): a
    positive number (inf turns R1 off)."""
    t = float(s)
    if not t > 0.0:  # also refuses nan
        raise argparse.ArgumentTypeError(f"{s!r}: a positive number (inf turns R1 off)")
    return t


def add_grading_options(p):
    """2026-10-17: decide's --refit-readings (the wide and narrow readings, refitted from the documented worlds: a
    stage-2 sensitivity run) and --t-fit (owner decision OD8b: R1's threshold, a grading setting), for run (and
    avmin_calibrate)."""
    p.add_argument("--refit-readings", choices=("on", "off"), default=None,
                   help="on: decide also refits the documented worlds inside the wide and narrow boxes and reports "
                        "those readings (a stage-2 sensitivity run), passed to decide (default: not passed; decide's "
                        "default is off)")
    p.add_argument("--t-fit", type=t_fit_arg, default=None, metavar="T",
                   help="owner decision OD8b: R1's T_fit, passed to decide (default: not passed; decide's default is "
                        "the search's T_FIT, 1.5, and summary.md says so); a record is regraded at another T_fit by "
                        "avmin_regrade.py --t-fit")


def add_gate_options(p):
    """Build 5 (a): the gate-tol options of run (and avmin_calibrate)."""
    p.add_argument("--gate-run", action="append", default=[], metavar="RUN",
                   help="a gate run (folder name under <data>/gate, or a path) whose tol grades its own draw; repeat "
                        "for several draws (a run that is not finished or not the draw stops the run)")
    p.add_argument("--no-gate-tol", action="store_true",
                   help="do not look up gate runs: pickled draws keep the floor tol (harness_tol_floor)")


def build_parser():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--name", required=True)
    r.add_argument("--items", default="D1,dev,run1")
    r.add_argument("--no-render", action="store_true")
    r.add_argument("--redo", action="store_true")
    r.add_argument("--pairs-all", action="store_true")
    r.add_argument("--k", default="", help="run 1 draws of one census k only, e.g. k10042")
    r.add_argument("--allow-dirty", action="store_true", help="run with uncommitted agentview changes (flagged)")
    r.add_argument("--batch-jacobian", choices=("on", "off"), default=None,
                   help="speed-up A, passed to decide (default: not passed; decide's default is on)")
    r.add_argument("--short-singles", choices=("on", "off"), default=None,
                   help="speed-up B, passed to decide (default: not passed; decide's default is on)")
    add_magnitude_interval_option(r)
    add_grading_options(r)
    add_gate_options(r)
    rp = sub.add_parser("report")
    rp.add_argument("--name", required=True)
    rp.add_argument("--merge", default="", help="comma-separated run names whose results.jsonl are merged into --name")
    rr = sub.add_parser("render")
    rr.add_argument("--items", default="run1")
    return ap


def main(argv=None):
    a = build_parser().parse_args(argv)
    if a.cmd == "run":
        cmd_run(a)
    elif a.cmd == "report":
        cmd_report(a)
    elif a.cmd == "render":
        for it in items_run1(render=True):
            print(it["id"], it["provenance"].get("deterministic"), it["scope"])


if __name__ == "__main__":
    main()
