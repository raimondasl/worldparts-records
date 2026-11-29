"""H3b E4a: the E4 frame, its order and prefix rule, and the pairing-only scope tool (H3B-WORKPLAN E4a).

    PY=D:/worldparts-data/mutation/venv-branch/Scripts/python.exe
    PYTHONDONTWRITEBYTECODE=1 $PY -B -P <opsbench checkout>/research/e4_scope.py scope \\
        --block E4 --klists KLISTS-H3B.json --klists-sha256 <digest> --positions 1-60 --run e4-scope-s1
    ... e4_scope.py draw --block E4 --klists KLISTS-H3B.json --klists-sha256 <digest> --k <census k> \\
        --scope-run e4-scope-s1 --run e4-draws-s1
    ... e4_scope.py walk --block E4 --klists KLISTS-H3B.json --klists-sha256 <digest> --scope-run e4-scope-s1 \\
        [--json FILE]

``--config CFG --config-sha256 <digest>`` may stand in for ``--klists-sha256`` (research/reported_k.py). Blocks: E4,
and E2-M1 for E2's walk (scope and walk only; E2's draws are research/e2_reported.py's).

**The E4 frame** (work plan E4a; OD29, owner, 2026-10-19; re-plan item 4):
* the cell F3/G-ind at HEAD (the export of 6613304, PREREG-H3A 5.1), each k's first clean attempt on the census stream;
* the E4 order: ``lists.E4["F3/G-ind"]`` of KLISTS-H3B.json, the 500 k of the E4 block with k mod 8 in {0, 2, 3, 6}
  (klists_h3b.py E4_STRATA), sorted by H3a's rank key. The order is the file's; this tool never reorders it;
* an **E4 draw** is a k of the order whose draw is clean and supported, and whose plant type is one OD29 keeps:
  "station, every pump on a drive" or "DOL train, valve_flow". The type is ``plant_type`` below, read from the SCOPE-H3A
  fields only (archetype, control, drive per unit), exactly as the precondition reader types the calibration draws
  (pilots/predictions-avmin-h3b-calibration-2026-10-17/precondition_read.py, plant_type);
* a k with no clean draw, an unsupported k (a train on a drive, or a vfd_flow train) and a k of an excluded type are
  listed with the reason and skipped. Nothing else decides: no fault type, no template, no AV-min or labeller result.

**The prefix rule.** E4 draws are numbered 1, 2, ... in the order. v1 (stage 1) reports draws 1-60; stage 2 continues
the same order with draws 61-100. A draw is never replaced or skipped once numbered: a draw whose AV-min outcome
fails stays in the prefix (the E4 boundary rule, choice 4). The walk reads only the contiguous scoped prefix of the
order (positions 1, 2, ... with no gap): a position scoped past a gap is not used until the gap is scoped. So which k
are E4 draws follows from plant fields alone, and is fixed before any of them is drawn as a task.

**E2's walk** (block E2-M1, work plan E2a; the frame ``lists.E2.M1``, the 250 train k with k mod 8 in {2, 6}): a
**candidate** is a clean, direct-on-line train ("DOL train, fixed" or "DOL train, valve_flow"). OWNER-1, approved
2026-10-19: OD29 binds AV-min's own measurements only, so E2's frame keeps both controls (AVMIN-H3B-FROZEN 6.2 and
8.6). Admission by the clean twin's screen (OD19) is the jobs builder's (research/h3b_stage1.py).

**scope** (pairing-only, as H3a's scope pass, research/census_reported.py ``draw_pairing_only``): for each position
of ``--positions A-B`` (1-based, inclusive, at most 120), the k at that position of the order is drawn in memory
(census_x's own ``template_slot``, ``first_clean`` and ``pairing_record``; first clean attempt, at most 10) and one
line is appended to ``<job>/scope.jsonl``: SCOPE-H3A's fields (cell, k, attempt, status, archetype, control, drive,
version, n_redraws), with the position, the block, the k list's SHA-256 and the type. No task is kept, nothing is
rendered, nothing else is written. census_x.py runs from the bytes pinned by PREREG-H3A 5.2 (research/e2_census.py's
loader).

**draw** (E4 only): the task of one E4 draw, pickled for AV-min and the labeller (research/avmin_reported.py and
labeller_reported.py ``--draw``). The k must be an E4 draw of the walk over ``--scope-run``'s finished jobs, with a
draw number of at most 100. It is drawn again (the same census_x functions) and must give the scope line's attempt
and plant fields, and the slot's task id, or nothing is kept (exit 3). The job folder ``<run>/k<k>`` (five digits)
then holds task.pkl, draw.json (the draw number, position, type, the scope line and task.pkl's SHA-256) and the run
record. Nothing is rendered: AV-min renders from the pickle with the frozen commit's writer.

**walk**: the frame table from the scope lines alone (no draw): each scoped position, its k, status, type, whether
it is an E4 draw (or an E2 candidate) and why not, and the draw numbers. ``--json`` writes it to a file.

**Output root.** E4: D:/worldparts-data/avmin/reported/<run>/<job>; E2-M1: D:/worldparts-data/mutation/reported/
<run>/<job> (research/reported_k.py). scope's job default ``p<A>-<B>`` (three digits each), draw's ``k<k>``. A run or
scope job name names no census k; a run holds one block and one k list.

**Refusals (exit 2), before anything is loaded or written:** reported_k's k rule (a k-list digest that is not the
file's; a file without its layout or internal digest; a k outside its census block or not in the verified list); a
block other than E4 or E2-M1 (draw: E4 only); a k of the order outside the frame's residues; positions outside the
list or more than 120; positions that another job of the run holds (each position is scoped once in a run); a run of
another block or k list (its ``scope_run.json`` pin); draw: a k the walk does not number (not scoped yet, past a gap,
no clean draw, unsupported, an excluded type), a draw number above 100, a ``--run`` equal to ``--scope-run``, a scope
line that does not hold (its k is not the order's at its position, another list's digest, a field missing); a run or
job name that is not one folder name or names a census k, a job that leaves its root or passes through a link; a
finished job (an ``end`` line with exit 0; an unfinished one is moved to ``<run>/superseded/``, nothing deleted); the
command line itself (every option once, as its own token).

**The HEAD export, read-only**, as research/e2_reported.py checks and fences it: its ``.census-commit``, the commit's
tree, every blob; generators, opsim and validation import from it; every write under it in this process is refused
during the draws; the blob check runs again after them.

**Exit codes.** 0, the job finished. 2, a refusal. 3, an identity or hash mismatch: the export or its imports,
census_x.py or its registry, in a real run this tool's own files not a commit (reported_k.wrapper_identity_errors);
draw: another attempt, other plant fields or another task id than the scope line's. 1, a crash (a traceback; the
run record has an ``end`` line).

**Tests** (tests/test_e4_scope.py) use ``main(argv, _test=...)``, a function argument never on a command line: fake
k lists of dev-e2 k (14000-14999), a data root outside D:/worldparts-data, the stand-in export of
tests/test_e2_reported.py, and a stub in place of ``draw_k`` and ``import_code``. Nothing is drawn.
"""

from __future__ import annotations

import os

for _v in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):  # before numpy is imported
    os.environ.setdefault(_v, "1")

import sys  # noqa: E402

sys.dont_write_bytecode = True  # no __pycache__ in the export this process imports

import argparse  # noqa: E402
import importlib.util  # noqa: E402
import json  # noqa: E402
import pickle  # noqa: E402
import re  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)


def _load_e2_census():
    spec = importlib.util.spec_from_file_location("e2_census", os.path.join(HERE, "e2_census.py"))
    mod = importlib.util.module_from_spec(spec)
    sys.modules["e2_census"] = mod
    spec.loader.exec_module(mod)
    return mod


EC = _load_e2_census()  # census_x's pinned loader (PREREG-H3A 5.2)
E2R = EC.E2R  # the export's check, imports and fence
RK = EC.RK  # k lists, output root, provenance (one module object, so its exceptions are caught here)

CELL = "F3/G-ind"
CELL_N = 8  # F3/G-ind has 8 templates: a census k's template is k mod 8
BLOCKS = ("E4", "E2-M1")
AREA = {"E4": "avmin", "E2-M1": "mutation"}
RESIDUES = {"E4": (0, 2, 3, 6), "E2-M1": (2, 6)}  # klists_h3b.py E4_STRATA and E2_STRATA["M1"]
# precondition_read.py TYPES (sha256 d0165a4f...): the five supported plant types, in its order
TYPES = ("station, every pump on a drive", "station, mixed", "station, every pump DOL", "DOL train, fixed",
         "DOL train, valve_flow")
KEPT = (TYPES[0], TYPES[4])  # OD29 (owner, 2026-10-19): the types E4 (and E3 W, AV-min's E2 reading) keep
DOL_TRAINS = (TYPES[3], TYPES[4])  # E2's frame: both controls
E4_V1 = 60  # draws 1-60 in stage 1 (re-plan item 4)
E4_ALL = 100  # draws 61-100 in stage 2
MAX_ATTEMPTS = 10  # census_x.first_clean's default, as the scope pass and mutation_draw
MAX_POSITIONS = 120
PAIRING_KEYS = ("cell", "k", "attempt", "status", "archetype", "control", "drive", "version", "n_redraws")
SCHEMA = "h3b-scope/1"
RECORD_NAME = "e4_scope.jsonl"
SCOPE_NAME = "scope.jsonl"
DRAW_NAME = "draw.json"
RUN_PIN = "scope_run.json"
STATUSES = ("ok", "no clean draw")
OWN_FILES = ("research/e4_scope.py", "research/e2_census.py", "research/e2_reported.py", "research/reported_k.py")


def _err(msg):
    print(msg, file=sys.stderr, flush=True)


def settings(test=None) -> dict:
    """research/e2_reported.py's settings: the blocks, the data root, the export and the identity rule. ``test``
    (tests only): dict(block=[lo, hi] inside 14000-14999, data_root=<outside D:/worldparts-data>,
    export=dict(src, commit, tree, repo))."""
    return E2R.settings(test)


# ------------------------------------------------------------------------------------------ the frame and walk


def plant_type(p):
    """One of TYPES from SCOPE-H3A's plant fields (archetype, control, drive per unit), as precondition_read.py's
    plant_type; None for a train on a drive or a vfd_flow train (unsupported: R0 in AV-min's build). ValueError for
    an archetype that is neither a station nor a train (no in-scope F3/G-ind template has one)."""
    arch, ctl, drive = p.get("archetype"), p.get("control"), list(p.get("drive") or [])
    if arch == "station":
        if drive and all(drive):
            return TYPES[0]
        if any(drive):
            return TYPES[1]
        return TYPES[2]
    if arch == "train":
        if any(drive) or ctl == "vfd_flow":
            return None
        return TYPES[3] if ctl == "fixed" else (TYPES[4] if ctl == "valve_flow" else None)
    raise ValueError(f"k{p.get('k')}: archetype {arch!r} is neither a station nor a train")


def unsupported_why(p) -> str:
    if any(p.get("drive") or []):
        return "unsupported: a train on a drive"
    return f"unsupported: a {p.get('control')} train"


def eligible(line, block) -> tuple:
    """(whether the scope line is an E4 draw, or an E2 candidate, of its block; its type or None; why not)."""
    if line.get("status") != "ok":
        return False, None, "no clean draw"
    t = plant_type(line)
    if t is None:
        return False, None, unsupported_why(line)
    if block == "E4":
        return (True, t, "") if t in KEPT else (False, t, f"excluded type: {t} (OD29)")
    return (True, t, "") if t in DOL_TRAINS else (False, t, f"not a DOL train: {t}")


def check_line(line, block, kl) -> dict:
    """A scope line, checked: its schema, block and k list; its k is the order's at its position; SCOPE-H3A's fields
    are there. RK.Refused otherwise (the walk stops: an error is never a skip)."""
    if not isinstance(line, dict) or line.get("schema") != SCHEMA:
        raise RK.Refused(f"a scope line is not {SCHEMA}: {line!r}"[:300])
    missing = [x for x in PAIRING_KEYS + ("position", "block", "klist_sha256") if x not in line]
    if missing:
        raise RK.Refused(f"a scope line lacks {missing}: {line!r}"[:300])
    pos = line["position"]
    if line["block"] != block or line["klist_sha256"] != kl["sha256"]:
        raise RK.Refused(f"a scope line of block {line['block']} and list {str(line['klist_sha256'])[:12]}, not "
                         f"{block} and {kl['sha256'][:12]}")
    if not isinstance(pos, int) or isinstance(pos, bool) or not 1 <= pos <= kl["n"] or kl["ks"][pos - 1] != line["k"]:
        raise RK.Refused(f"a scope line's k {line.get('k')} is not the order's at position {pos}")
    if line["status"] not in STATUSES or line["cell"] != CELL:
        raise RK.Refused(f"a scope line of status {line['status']!r} and cell {line['cell']!r}")
    return line


def walk(lines, order, block) -> dict:
    """The frame table over the contiguous scoped prefix of ``order`` (positions 1, 2, ... with no gap). ``lines``:
    checked scope lines (check_line); one position given twice with other fields stops the walk (RK.Refused). Each
    row: position, k, status, type, eligible, why, and ``draw``, the E4 draw (or E2 candidate) number."""
    by_pos = {}
    for ln in lines:
        p = ln["position"]
        if p in by_pos and by_pos[p] != ln:
            raise RK.Refused(f"position {p} was scoped twice with other fields")
        by_pos[p] = ln
    rows, draws, pos = [], [], 1
    while pos in by_pos:
        ln = by_pos[pos]
        if order[pos - 1] != ln["k"]:
            raise RK.Refused(f"the scope line of position {pos} names k {ln['k']}, not the order's")
        ok, t, why = eligible(ln, block)
        row = dict(position=pos, k=ln["k"], status=ln["status"], attempt=ln["attempt"], type=t, eligible=ok, why=why,
                   draw=None, archetype=ln["archetype"], control=ln["control"], drive=ln["drive"])
        if ok:
            draws.append(ln["k"])
            row["draw"] = len(draws)
        rows.append(row)
        pos += 1
    return dict(block=block, n_list=len(order), scoped=pos - 1, past_gap=sorted(p for p in by_pos if p > pos),
                rows=rows, draws=draws, n_draws=len(draws))


def read_run(root, block, kl) -> dict:
    """The jobs of a scope run (every folder under ``root`` but superseded/), each with its command, positions and
    state from its run record, and the checked scope lines of its finished scope jobs. Reads only under ``root``."""
    jobs, lines = [], []
    if os.path.isdir(root):
        for name in sorted(os.listdir(root)):
            d = os.path.join(root, name)
            if name == "superseded" or not os.path.isdir(d):
                continue
            recs = [x for x in RK.RunRecord(os.path.join(d, RECORD_NAME)).lines() if x]
            start = next((x for x in recs if x.get("event") == "start"), None)
            end = next((x for x in reversed(recs) if x.get("event") == "end"), None)
            done = end is not None and end.get("exit") == RK.EXIT_OK
            job = dict(job=name, path=RK.norm(d), command=(start or {}).get("command"),
                       positions=(start or {}).get("positions"), done=done,
                       state="done" if done else ("failed" if end else ("started" if start else "empty")),
                       exit=None if end is None else end.get("exit"))
            jobs.append(job)
            if done and job["command"] == "scope":
                for ln in RK.RunRecord(os.path.join(d, SCOPE_NAME)).lines():
                    lines.append(check_line(ln, block, kl))
    return dict(root=RK.norm(root), jobs=jobs, lines=lines)


# ------------------------------------------------------------------------------------------- the command line


def parser():
    ap = argparse.ArgumentParser(prog="e4_scope.py", description=__doc__, allow_abbrev=False,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=("scope", "draw", "walk"))
    ap.add_argument("--block", required=True)
    ap.add_argument("--klists", required=True)
    ap.add_argument("--klists-sha256", default=None)
    ap.add_argument("--config", default=None)
    ap.add_argument("--config-sha256", default=None)
    ap.add_argument("--positions", default=None, help="scope: A-B, positions of the order (1-based, inclusive)")
    ap.add_argument("--k", default=None, help="draw: one census k, an E4 draw of the walk")
    ap.add_argument("--scope-run", default=None, help="draw, walk: the scope run whose lines the walk reads")
    ap.add_argument("--run", default=None, help="scope, draw: the run this job writes into")
    ap.add_argument("--job", default=None)
    ap.add_argument("--version-src", default=None, help="the HEAD export (the default; no other root is accepted)")
    ap.add_argument("--json", default=None, help="walk: write the table to this file (a new file)")
    return ap


def parse(argv):
    opts = [t for t in argv if t.startswith("--")]
    bad = sorted({t for t in opts if "=" in t} | {t for t in opts if opts.count(t) > 1})
    if bad:
        raise RK.Refused(f"options must be given once each and as separate tokens: {bad}")
    a = parser().parse_args(argv)
    need = dict(scope=("positions", "run"), draw=("k", "scope_run", "run"), walk=("scope_run",))[a.command]
    unused = dict(scope=("k", "scope_run", "json"), draw=("positions", "json"), walk=("positions", "k", "run", "job",
                                                                                      "version_src"))[a.command]
    missing = [o for o in need if getattr(a, o) is None]
    extra = [o for o in unused if getattr(a, o) is not None]
    if missing or extra:
        raise RK.Refused(f"{a.command}: needs {['--' + o.replace('_', '-') for o in missing]}, takes no "
                         f"{['--' + o.replace('_', '-') for o in extra]}")
    if a.block not in BLOCKS or (a.command == "draw" and a.block != "E4"):
        raise RK.Refused(f"--block {a.block}: {'E4' if a.command == 'draw' else ' or '.join(BLOCKS)} (E2's draws "
                         "are research/e2_reported.py's; E3's are H3a's)")
    return a


def parse_positions(text, n) -> tuple:
    m = re.fullmatch(r"([0-9]{1,4})-([0-9]{1,4})", str(text))
    if not m:
        raise RK.Refused(f"--positions {text!r}: A-B, positions of the order (1-based, inclusive)")
    lo, hi = int(m.group(1)), int(m.group(2))
    if not 1 <= lo <= hi <= n:
        raise RK.Refused(f"--positions {text}: inside 1-{n}, the length of the order")
    if hi - lo + 1 > MAX_POSITIONS:
        raise RK.Refused(f"--positions {text}: at most {MAX_POSITIONS} positions a job")
    return lo, hi


def no_k_named(name, what) -> str:
    RK.check_name(name, what)
    if RK.ks_named_by_path(name):
        raise RK.Refused(f"--{what} {name}: it names a census k (k<digits>); only a draw's own folder names its k")
    return name


def common(a, st) -> dict:
    """The k list (verified), its frame check, the run root and the export: the refusals every command shares."""
    expected, expected_from = RK.expected_digest(a.block, a.klists_sha256, a.config, a.config_sha256)
    kl = RK.load_klist(a.klists, a.block, expected, st)
    off = [k for k in kl["ks"] if k % CELL_N not in RESIDUES[a.block]]
    if off:
        raise RK.Refused(f"k list {a.klists}, block {a.block}: {len(off)} k outside the frame's templates "
                         f"(k mod {CELL_N} in {RESIDUES[a.block]})")
    ex = dict(st["export"])
    if a.version_src is not None and RK.norm(a.version_src) != RK.norm(ex["src"]):
        raise RK.Refused(f"--version-src {a.version_src}: the scope and the draws are HEAD's, {ex['src']} only")
    return dict(kl=kl, expected_from=expected_from, area=AREA[a.block], export=ex)


def finished(rr) -> bool:
    return any(x and x.get("event") == "end" and x.get("exit") == RK.EXIT_OK for x in rr.lines())


def check_scope(a, st) -> dict:
    c = common(a, st)
    kl = c["kl"]
    lo, hi = parse_positions(a.positions, kl["n"])
    job = a.job if a.job is not None else f"p{lo:03d}-{hi:03d}"
    no_k_named(a.run, "run")
    no_k_named(job, "job")
    root, out = RK.job_dir(c["area"], a.run, job, st)
    run = read_run(root, a.block, kl) if os.path.isdir(root) else dict(jobs=[], lines=[])
    for j in run["jobs"]:
        if j["job"] == job:
            continue
        p = j.get("positions")
        if j["command"] != "scope" or not (isinstance(p, list) and len(p) == 2):
            raise RK.Refused(f"{j['path']} is not a scope job of this tool: a scope run holds scope jobs only")
        if p[0] <= hi and lo <= p[1]:
            raise RK.Refused(f"--positions {lo}-{hi} overlap job {j['job']} ({p[0]}-{p[1]}): each position is scoped "
                             "once in a run")
    if finished(RK.RunRecord(os.path.join(out, RECORD_NAME))):
        raise RK.Refused(f"{out} is a finished job (exit 0): it is never rerun into its own folder")
    pin = dict(block=a.block, klist_sha256=kl["sha256"], export=RK.norm(c["export"]["src"]),
               export_commit=c["export"]["commit"], tool="e4_scope scope")
    return dict(c, command="scope", positions=(lo, hi), ks=[kl["ks"][p - 1] for p in range(lo, hi + 1)], job=job,
                root=root, out=out, pin=pin, inputs=[a.klists] + ([a.config] if a.config else []))


def check_draw(a, st) -> dict:
    c = common(a, st)
    kl = c["kl"]
    k = RK.check_k(RK.parse_k(a.k), kl)
    no_k_named(a.run, "run")
    no_k_named(a.scope_run, "scope-run")
    if a.run == a.scope_run:
        raise RK.Refused("--run: the draws go into a run of their own, not the scope run")
    job = a.job if a.job is not None else f"k{k:05d}"
    if RK.ks_named_by_path(job) != [k]:
        raise RK.Refused(f"--job {job}: a draw's job folder names its census k {k} (k<k>)")
    sroot = RK.run_root(c["area"], a.scope_run, st)
    srun = read_run(sroot, a.block, kl)
    w = walk(srun["lines"], kl["ks"], a.block)
    row = next((r for r in w["rows"] if r["k"] == k), None)
    if row is None:
        raise RK.Refused(f"census k {k} is not in the scoped prefix of the E4 order (scoped: positions 1-"
                         f"{w['scoped']}): the walk has not reached it")
    if not row["eligible"]:
        raise RK.Refused(f"census k {k} (position {row['position']}) is not an E4 draw: {row['why']}")
    if row["draw"] > E4_ALL:
        raise RK.Refused(f"census k {k} is E4 draw {row['draw']}: the frame holds draws 1-{E4_ALL}")
    line = next(ln for ln in srun["lines"] if ln["position"] == row["position"])
    root, out = RK.job_dir(c["area"], a.run, job, st)
    if finished(RK.RunRecord(os.path.join(out, RECORD_NAME))):
        raise RK.Refused(f"{out} is a finished job (exit 0): it is never rerun into its own folder")
    pin = dict(block=a.block, klist_sha256=kl["sha256"], export=RK.norm(c["export"]["src"]),
               export_commit=c["export"]["commit"], tool="e4_scope draw", scope_run=RK.norm(sroot))
    return dict(c, command="draw", k=k, row=row, line=line, scope_root=RK.norm(sroot), job=job, root=root, out=out,
                pin=pin, inputs=[a.klists] + ([a.config] if a.config else []))


# --------------------------------------------------------------------------------------------- the census draws


def import_code(cx, src) -> dict:
    """census_x.import_version (the export first on sys.path, ``generators`` from it, the census stream registered;
    its SystemExit is an identity mismatch), then idle priority (tests replace this one function)."""
    try:
        info = cx.import_version(src)
    except SystemExit as e:
        raise RK.HashMismatch(f"identity: {e.code}") from None
    from generators.scheduler import idle_priority

    idle_priority()
    return info


def draw_k(cx, k) -> tuple:
    """(the task or None, its plant record): census_x's own template_slot, first_clean (first clean attempt, at most
    10) and pairing_record, as the H3a scope pass calls them (tests replace this one function)."""
    from generators.cells import PUBLIC_SEED

    slot = cx.template_slot(tuple(CELL.split("/")), k)
    task, att, redraws = cx.first_clean(slot, PUBLIC_SEED, "census", max_attempts=MAX_ATTEMPTS)
    rec = dict(cell=CELL, k=k, attempt=att, status="no clean draw", archetype=None, control=None, drive=None,
               n_redraws=len(redraws))
    if task is not None:
        p = cx.pairing_record(task, CELL, k, att, redraws)
        rec.update(status="ok", archetype=p["archetype"], control=p["control"], drive=p["drive"])
    return task, rec


def task_id(k) -> str:
    """The slot's task id (census_x.template_slot): ops-f3-c<k, at least four digits>."""
    return f"ops-f3-c{k:04d}"


def ensure_pin(root, pin, job):
    """The run's pin (scope_run.json), written by its first job (an exclusive create), else checked."""
    path = os.path.join(root, RUN_PIN)
    os.makedirs(root, exist_ok=True)
    try:
        with open(path, "x", encoding="utf-8", newline="\n") as fh:
            json.dump(dict(pin, first_job=job, written=RK.utc()), fh, indent=1)
    except FileExistsError:
        try:
            with open(path, encoding="utf-8") as fh:
                have = json.load(fh)
        except (OSError, ValueError):
            raise RK.Refused(f"{path} unreadable: the run's pin is kept as written") from None
        diff = sorted(x for x in pin if not isinstance(have, dict) or have.get(x) != pin[x])
        if diff:
            raise RK.Refused(f"the run is pinned to another {diff} ({path}): one block, k list, export and tool "
                             "per run") from None
    return path


def run(plan, argv, st) -> int:
    root, out, ex = plan["root"], plan["out"], plan["export"]
    errs = RK.wrapper_identity_errors(REPO, OWN_FILES) if st["identity"] else []
    pre = E2R.export_check(ex)
    errs += pre["errors"]
    if not errs:
        errs += E2R.import_errors(ex["src"])
    if errs:
        _err("identity mismatch: " + "; ".join(errs))
        return RK.EXIT_HASH
    try:
        cx = EC.load_census_x()
    except RK.HashMismatch as e:
        _err(f"hash mismatch: {e}")
        return RK.EXIT_HASH
    try:
        pin_path = ensure_pin(root, plan["pin"], plan["job"])
    except RK.Refused as e:
        _err(f"refused: {e}")
        return RK.EXIT_REFUSED
    moved = None
    if os.path.lexists(out):  # an unfinished start: kept aside, the job starts afresh
        moved = E2R.supersede(out, RK.check_under(f"{root}/superseded/{os.path.basename(out)}", root,
                                                  links_below=os.path.dirname(root)))
    os.makedirs(out)
    rr = RK.RunRecord(os.path.join(out, RECORD_NAME))
    kl = plan["kl"]
    start = dict(wrapper="e4_scope", command=plan["command"], argv=list(argv), test=st["test"], block=kl["block"],
                 klist=dict(path=kl["path"], sha256=kl["sha256"], expected_from=plan["expected_from"],
                            layout=kl["layout"], cell=kl["cell"], census=kl["census"],
                            census_range=list(kl["census_range"]), n=kl["n"], digest=kl["digest"]),
                 run_root=root, job=plan["job"], out=out, superseded=moved,
                 run_pin=dict(path=RK.norm(pin_path), sha256=RK.sha256_file(pin_path)),
                 export=dict(src=RK.norm(ex["src"]), commit=ex["commit"], tree=ex["tree"], blobs_checked=pre["n"]),
                 census_x=dict(file=RK.norm(cx.__file__), sha256=EC.CENSUS_X_SHA256,
                               registry_sha256=EC.REGISTRY_SHA256, functions=["template_slot", "first_clean",
                                                                              "pairing_record"]),
                 inputs=RK.inputs_sha256(plan["inputs"]),
                 wrapper_files={f: RK.sha256_file(os.path.join(REPO, f)) for f in OWN_FILES}, git=RK.git_state(REPO))
    if plan["command"] == "scope":
        start.update(positions=list(plan["positions"]), ks=plan["ks"])
    else:
        start.update(k=plan["k"], draw=plan["row"]["draw"], position=plan["row"]["position"],
                     scope_run=plan["scope_root"], scope_line=plan["line"])
    rr.start(**start)
    hits, end = [], {}
    try:
        with E2R.export_readonly(ex["src"]) as hits, E2R.temp_in(os.path.join(out, "tmp")):
            info = import_code(cx, ex["src"])
            if plan["command"] == "scope":
                code, outcome = scope_job(cx, plan, info, end)
            else:
                code, outcome = draw_job(cx, plan, info, end)
    except E2R.ExportWrite as e:
        code, outcome = RK.EXIT_REFUSED, f"refused: {e}"
    except RK.HashMismatch as e:
        code, outcome = RK.EXIT_HASH, f"hash mismatch: {e}"
    except BaseException as e:
        rr.end(exit=RK.EXIT_CRASH, outcome=f"crash: {type(e).__name__}: {e}", export_writes=hits, **end)
        raise
    if code == RK.EXIT_OK and hits:
        code, outcome = RK.EXIT_REFUSED, "the export fence refused a write that was caught"
    post = E2R.export_check(ex)
    if code == RK.EXIT_OK and post["errors"]:
        code, outcome = RK.EXIT_HASH, "the export changed during the run"
    rr.end(exit=code, outcome=outcome, export_writes=hits, export_unchanged=not post["errors"],
           export_errors=post["errors"], **end)
    print(f"e4_scope {plan['command']}: {kl['block']}, job {out}: exit {code} ({outcome})", flush=True)
    return code


def scope_job(cx, plan, info, end) -> tuple:
    """One line per position, appended as it is drawn (a crash keeps the lines so far; the job is not finished)."""
    kl, (lo, _hi) = plan["kl"], plan["positions"]
    path = os.path.join(plan["out"], SCOPE_NAME)
    n = 0
    for i, k in enumerate(plan["ks"]):
        task, rec = draw_k(cx, k)
        del task
        rec = dict(rec, version=info.get("commit"))
        line = dict(schema=SCHEMA, block=kl["block"], position=lo + i, klist_sha256=kl["sha256"],
                    **{key: rec[key] for key in PAIRING_KEYS})
        ok, t, why = eligible(line, kl["block"])
        line.update(type=t, eligible=ok, why=why)
        with open(path, "a", encoding="utf-8", newline="\n") as fh:
            fh.write(json.dumps(line) + "\n")
        n += 1
        end["lines_written"] = n
    end["scope_sha256"] = RK.sha256_file(path)
    return RK.EXIT_OK, f"{n} positions scoped"


def draw_job(cx, plan, info, end) -> tuple:
    """The E4 draw's task, kept only when it is the scope line's draw (attempt, plant fields, task id)."""
    k, line = plan["k"], plan["line"]
    task, rec = draw_k(cx, k)
    want = {x: line[x] for x in ("status", "attempt", "archetype", "control", "drive")}
    got = {x: rec.get(x) for x in want}
    if got != want or info.get("commit") != line.get("version"):
        end["differs"] = dict(scope=dict(want, version=line.get("version")), now=dict(got, version=info.get("commit")))
        return RK.EXIT_HASH, "the draw is not the scope line's (attempt, plant fields or version)"
    if getattr(task, "task_id", None) != task_id(k):
        end["differs"] = dict(task_id=getattr(task, "task_id", None), slot=task_id(k))
        return RK.EXIT_HASH, "the task's id is not its slot's"
    pk = os.path.join(plan["out"], "task.pkl")
    with open(pk + ".tmp", "wb") as fh:
        pickle.dump(task, fh, protocol=pickle.HIGHEST_PROTOCOL)
    os.replace(pk + ".tmp", pk)
    sha = RK.sha256_file(pk)
    row = plan["row"]
    with open(os.path.join(plan["out"], DRAW_NAME), "w", encoding="utf-8", newline="\n") as fh:
        json.dump(dict(block=plan["kl"]["block"], k=k, draw=row["draw"], position=row["position"], type=row["type"],
                       task_id=task_id(k), task_sha256=sha, scope_line=line, version=info.get("commit")), fh,
                  indent=1)
    end.update(task_sha256=sha, draw=row["draw"], type=row["type"])
    return RK.EXIT_OK, f"E4 draw {row['draw']} pickled"


# ------------------------------------------------------------------------------------------------------ walk


def walk_cmd(a, st) -> int:
    c = common(a, st)
    no_k_named(a.scope_run, "scope-run")
    kl = c["kl"]
    srun = read_run(RK.run_root(c["area"], a.scope_run, st), a.block, kl)
    w = walk(srun["lines"], kl["ks"], a.block)
    w.update(klist_sha256=kl["sha256"], scope_run=srun["root"],
             jobs=[{x: j[x] for x in ("job", "positions", "state")} for j in srun["jobs"]])
    what = "E4 draws" if a.block == "E4" else "E2 candidates (DOL trains)"
    print(f"{a.block}: {w['scoped']} of {w['n_list']} positions scoped (no gap); {w['n_draws']} {what}"
          + (f"; positions past a gap, not used yet: {w['past_gap']}" if w["past_gap"] else ""))
    print("| position | k | status | type | draw | why not |")
    print("|---|---|---|---|---|---|")
    for r in w["rows"]:
        print(f"| {r['position']} | {r['k']} | {r['status']} | {r['type'] or '-'} | {r['draw'] or '-'} | "
              f"{r['why'] or '-'} |")
    if a.block == "E4":
        print(f"stage 1 (draws 1-{E4_V1}): {'complete' if w['n_draws'] >= E4_V1 else 'needs more scope'}; "
              f"stage 2 (draws {E4_V1 + 1}-{E4_ALL}): {'complete' if w['n_draws'] >= E4_ALL else 'needs more scope'}")
    if a.json:
        if os.path.exists(a.json):
            raise RK.Refused(f"--json {a.json} exists: nothing is overwritten")
        with open(a.json, "w", encoding="utf-8", newline="\n") as fh:
            json.dump(w, fh, indent=1)
    return RK.EXIT_OK


def main(argv=None, _test=None) -> int:
    """``_test`` (tests only; never on a command line): see ``settings``."""
    argv = sys.argv[1:] if argv is None else [str(x) for x in argv]
    st = settings(_test)  # a test switch outside its limits raises here, before anything else
    try:
        a = parse(argv)
    except SystemExit as e:  # argparse: a refusal (2), or --help (0)
        return RK.EXIT_REFUSED if e.code else 0
    except RK.Refused as e:
        _err(f"refused: {e}")
        return RK.EXIT_REFUSED
    try:
        if a.command == "walk":
            return walk_cmd(a, st)
        plan = check_scope(a, st) if a.command == "scope" else check_draw(a, st)
    except RK.Refused as e:
        _err(f"refused: {e}")
        return RK.EXIT_REFUSED
    except RK.HashMismatch as e:
        _err(f"hash mismatch: {e}")
        return RK.EXIT_HASH
    return run(plan, argv, st)


if __name__ == "__main__":
    sys.exit(main())
