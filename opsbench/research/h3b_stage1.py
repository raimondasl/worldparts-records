"""H3b stage 1 (H3B-WORKPLAN S1; H3a 1.2 item 7): the stage-1/stage-2 split, the order table, the slip rule, the
jobs builder with its cost model, and the counter.

    PY=D:/worldparts-data/mutation/venv-branch/Scripts/python.exe
    $PY -B -P <opsbench checkout>/research/h3b_stage1.py plan [--t-r-prime 2026-10-26T12:00:00Z] [--json FILE]
    $PY -B -P <opsbench checkout>/research/h3b_stage1.py template           # an example config, printed
    $PY -B -P <opsbench checkout>/research/h3b_stage1.py jobs --config STAGE1.json --out <folder>
    $PY -B -P <opsbench checkout>/research/h3b_stage1.py count --config STAGE1.json [--runner-out <folder> ...]
        [--at 2026-11-02T11:00:00Z] [--json FILE]

Standard library only. It runs nothing: it reads k lists, run records and a few input files, and writes jobs files
for research/courtesy_run.py, which runs them.

**The split and the order** (OD26 as revised by the approved re-plan of 2026-10-19, with E2 before E4: OWNER-17,
approved 2026-10-19 evening, so that criterion C3, which reads E2, is known earlier). Stage 1, in this order:

    step  block                          what runs
    S1.1  E3 Y                           the labeller on the 46 E3 draws (23 subsample k at both versions)
    S1.2  E3 O21 replacements            the labeller at HEAD on the replacement k (their census X and screens are
                                         H3a's code, run by the operator; costed here, not built)
    S1.3  E2 at 2 and 1 Hz               scope pass, M1 and M1b draws, the screen of each candidate's clean twin
                                         (admission), then on each admitted draw the screens of the mutated draws,
                                         and AV-min, labeller and the diff baseline on each mutated draw and once on
                                         each clean twin
    S1.4  E4 draws 1-60                  scope pass, draws, AV-min, the labeller on every REJECT and on the first
                                         10 ACCEPTs (E4b)
    S1.5  E3 W at HEAD                   AV-min on the HEAD draws of the kept types (subsample and replacements)

Stage 2, a separate list: S2.1 E2f, the generator-space baseline, at the start of stage 2 (re-plan item 2; no code
yet); S2.2 E4 draws 61-100 (item 4); S2.3 E3 W at 0bc65c2 (item 5; no runner path in v1); S2.4 E2's third dose,
0.5 Hz (item 3); S2.5 M8 (item 1; no M8 labeller package, and the wrappers refuse E2-M8). The work plan's cut order
puts M8 first and E2f second, so they are the first to drop from stage 2 too.

**The slip rule** (OD27, approved 2026-10-19): at Nov 2 11:00Z, the cut-off moves to Nov 9 11:00Z if fewer than 60 E4
items have finished, or fewer than 2 E2 doses have every job finished. An E4 item has finished when its AV-min job has,
its decision at T_fit 1.25 is known, and every labeller job it queued has finished (a REJECT queues one; an ACCEPT
queues one when it is among the first 10 ACCEPTs of draws 1-60). An E2 dose has every job finished when the six
admitted draws are known and, for each, both operators' draws at that dose, the screen, AV-min, the labeller and the
diff baseline on each applicable mutated draw, and the same four on the clean twin have; AV-min's job counts once its
decision at T_fit 1.25 is known, as E4's, and an infeasible unit (below) is not applicable. Labeller counts depend a
little on results (OD27 says so).

**The window.** T_R' (default Mon Oct 26 12:00Z) to the cut-off. The work plan's rates (section 3): 11 / 20 / 35 CPU-h
a day (low / middle / high), so 77 / 139 / 244 CPU-h for T_R' Oct 26 12:00Z.

**The cost model** (``UNITS``, ``STAGE1``, ``STAGE2``): CPU-s per unit, each with its source; counts per block with
low / central / high values, each with its reason. ``plan`` prints the table, the cumulative central CPU-h and when
each step ends at each rate. Every scenario takes all its units and counts at that level.

**The jobs builder** (``jobs``). Every job calls one wrapper: research/labeller_reported.py, avmin_reported.py,
e2_reported.py, e2_census.py, e2_screen.py (E2d) or e4_scope.py (E4a). Every k it puts in a job is checked against its
verified k list first (reported_k: the file's SHA-256 and layout, then the list): E3 k against SUBSAMPLE-H3A.json (or
its extension file, named by its own digest), E4 and E2 k against KLISTS-H3B.json. A job is built only when its
inputs exist, so the builder runs in waves: run ``jobs``, start the courtesy runner on the stage-1 file; when it ends,
run ``jobs`` again and start the runner again (it skips every job with a DONE.json). research/h3b_stage1_loop.py runs
these waves, with the regrades between them, until stage 1 has nothing left to run or the cut-off passes. The cheap
jobs (scope passes, E4 draws, E2 draws and the diff baseline: seconds each) go first in the file, so a second wave can
follow within minutes; the costly ones follow in the order above. Stable job names: a rebuilt file names a job the
same way.
* E4: scope batches of 60 positions of the E4 order until the scoped prefix holds draw 60 (stage 2: 100); a draw job
  per E4 draw of the walk; an AV-min job per finished draw; a labeller job per item the queue rule names. The queue
  reads each AV-min decision at T_fit 1.25 from E4's regrade (below); a held decision holds the item. The labeller
  gets AV-min's decision.json (E4b's --stage1-also, through the hashed extractor). An ACCEPT whose rank among ACCEPTs
  depends on an undecided earlier draw waits.
* E2: a scope batch of 30 positions of the E2-M1 order; the candidates are the DOL trains in order. Draws (four jobs a
  candidate: M1 and M1b at 2 and 1 Hz) for the first 6 + 2 candidates not rejected. Admission (OD19): the clean twin's
  screen, a research/e2_screen.py job on each drawn candidate's clean twin (run ``e2-screen-clean``), whose verdict
  line (``screen.jsonl`` in its job folder) the builder reads once the job has finished; or with ``e2_admission``
  "none" every clean candidate, the clean twin's screen then a measurement of the admitted draws only. Config
  ``e2_screens`` (JSON lines of the same form) adds verdicts by hand, for development; a job's own line comes after
  them and wins. Downstream jobs only for draws certainly among the first 6 admitted: the screens of the mutated draws
  of the operators in ``E2_SCREEN_OPS`` (runs ``e2-screen-<op>-<dose>``), then AV-min, the labeller and the diff
  baseline; in the jobs file the screens come before AV-min and the labeller. The clean twin of each draw is the one of
  the M1 at 2 Hz run; the builder checks that every run drew the same clean pickle.
  **Infeasible units.** A mutated draw is an E2 unit only when its draw record (e2_reported.py's end line) applied the
  operator, names the mutated pickle's SHA-256 (the pickle exists), and lists nothing of mutation.json as infeasible
  or not applicable (mutation_draw files its feasibility notes, a saturated valve, as infeasible): the rule of the E2
  analysis's collect step (paper/h3b/e2_analysis.py, research repo), read from the record (the operator's entry there
  is always marked applied: generators.mutation writes no other). Any other mutated draw is listed in its candidate's
  item (``infeasible``: operator, dose, why) and gets no screen, AV-min, labeller or diff baseline, and its dose's
  completeness leaves it out (OD27: each applicable mutated draw). A record that applied the operator and lists
  nothing infeasible, yet names no pickle, is listed so too, with a warning.
* E3: from the config's E3 draws manifest (``h3b-e3-draws/1``, written by whoever holds the census draws after the
  unsealing of H3a 7.7): each entry names k, version (head or 0bc65c2), its list (sub or ext), role (sub or
  replacement), the draw folder (task.pkl and r1/; its path must name its k), task.pkl's SHA-256 and the SCOPE-H3A
  plant fields. The builder opens none of the draws. S1.5's items: each HEAD draw, with its state (``finished``: its
  AV-min job has finished and its decision at T_fit 1.25 is known; otherwise why not; a type not kept runs no AV-min).
* **AV-min at T_fit 1.25** (PREREG-H3B 6.4: every reported AV-min decision is graded at T_fit 1.25). AV-min's jobs run
  the decide at its default 1.5; the builder reads each finished job's decision from the regrade of its block's AV-min
  runs, ``avmin_regrade.py --t-fit 1.25 --no-gate-lookup`` (the calibration's pipeline: a regrade to a lower T_fit
  equals a decide at it), one regrade a block (``REGRADE``): E4, the run ``e4-avmin`` (draws 1-100); E2, the runs
  ``e2-avmin-clean`` and ``e2-avmin-<op>-<dose>`` of both operators at every dose, 0.5 Hz included, so that stages 1
  and 2 share one file; E3W, the run ``e3w-head``. Each ``--runs`` is ``<run>/k*``: avmin_regrade finds a job's row in
  its results.jsonl and its decision.json in the item folder the row's id names, ``<block>__k<k>[__<variant>]``, as
  avmin_reported.py writes them (E4, E3-sub and E2-M1 alike). Config ``regrade`` names each block's regrade files
  (``{"E4": [...], "E2": [...], "E3W": [...]}``). A step whose finished AV-min jobs await the regrade prints its
  command and holds it in the meta (``regrade_cmd``: block, argv, env, the file it writes and whether config
  ``regrade`` names that file; ``awaiting_regrade``: the items); research/h3b_stage1_loop.py runs it. The line of the
  job's decision.json (its path only) gives the decision: a line at another T_fit, or one that does not reproduce its
  record, holds the job; a record without readings keeps its own decision; an OUT_OF_SCOPE results row stands as
  written. Until its decision is known, an AV-min job counts as unfinished (E4's items, E2's doses, E3 W's items).
* Labeller settings for every reported labeller job: documented, A(a), ``--sub-minimum on``, dol_band 0.05 Hz, slip at
  print, budget 15 CPU-min for trains and 20 for stations (OD25). AV-min: every decide default (the runner allows no
  option); T_fit 1.25 by the regrade of its block.
* Outputs in ``--out``: stage1-jobs.json and stage2-jobs.json (the runner's lists: the jobs not yet finished), and
  beside each a .meta.json: every job with its step, block, k, item, wrapper record, state and central cost; the
  waiting items and why; the inputs' SHA-256; the regrade commands. The two lists share no job. The meta holds no
  AV-min decision of E2 or E3 W (whether it is known only); E4's items hold theirs, which the queue reads.

**The counter** (``count``). The same build, read at ``--at`` (default now): a job counts as finished only when its
record's ``end`` line (exit 0) is at or before ``--at``, so the slip rule can be read at Nov 2 11:00Z after the fact.
Per step: jobs built, finished, failed, started, and waiting items; the CPU of finished jobs from the runner's
DONE.json files (``--runner-out``) against the model; the E4 items and E2 doses of OD27, and the slip rule's verdict
(before Nov 2 11:00Z, what it would say then).

**Failed jobs.** A job whose record ends with another exit than 0 stays in the list. The runner skips it (it has a
DONE.json) until it is started with ``--retry-failed``, after the failure is read. A finished job is never listed
again, and the wrappers refuse to rerun one into its own folder.

**Owner decisions this file follows.** All taken: OD25 (budgets and readings), OD29 (the kept types), the re-plan's
items 1-5 (2026-10-19), k13531 (no fix, no rerun), and on 2026-10-19 (evening) the 26 OWNER answers of PREREG-H3B,
as recommended: OD18 (doses), OD19 (admission by the clean twin's screen; ``e2_admission`` "none" is its
alternative), OD22 (the floor tol, regrades later), OD26 as the re-plan revises it with E2 before E4 (the order),
OD27 (the slip rule), and the points below. Criterion C3 reads cell E2-1 (the owner, 2026-10-19).
* (1) OD29 binds AV-min's own measurements only (E4, E3 W, AV-min's reading in E2): E3 Y and E2's
  frame, screen and labeller keep all five types. So the E2 candidates are DOL trains of both controls, and E3 Y runs
  on every manifest draw.
* (2) No full-gate run (gate_run.py) in v1; the screen stands in. No such job is built.
* (3) A later change to AV-min includes opsim/. AV-min's jobs run at the frozen commit, which
  avmin_reported.py checks (the agentview, opsim, generators and validation trees).
* (4) E4b: the labeller gets AV-min's best world (when an R2 rule fired) and the margin competitor
  as --stage1-also, gold-blind, sensor-fault worlds skipped. The jobs pass ``--avmin-decision``; the hashed extractor
  does the rest.
* (5) The E4 boundary rule as drafted: a labeller job on each REJECT and on the first 10 ACCEPTs
  only; BAND_DEPENDENT, MARGIN_DEPENDENT and failed outcomes get none.
* (6) OD20: the screen alone stands in for the original gate (the fit-check proxy rides on each
  screen's verdict line). Every M1 screen runs (``E2_SCREEN_OPS``: M1b, then M1; 12 jobs, about 1.5 CPU-h): C3
  reads cell E2-1, the cross count of Y interior and the screen accepting on M1, which needs them.
* Open (AVMIN-H3B-FROZEN 8.5): the O21 replacements get Y at HEAD (``REPLACEMENT_Y``), for W against Y.

**What it reads, and never reads.** The k-list files, the manifest, the screens file and the regrade files named in
the config; under D:/worldparts-data/<area>/reported/ the run records (``*.jsonl``) of the runs it builds, the scope
lines, AV-min's results.jsonl rows, E2's run records and the screens' verdict lines (``screen.jsonl``); the runner's
DONE.json files. Never a draw, a bundle, a labeller record, an AV-min decision.json or a screen's summary or checkpoint
(their paths only), never a closed folder of H3a 7.1.

**Refusals (exit 2):** a config of another schema, an unknown key, a campaign tag that is not a short name or names a
census k; a k-list digest that is not the file's (reported_k); a manifest entry of a k not in its list, a version or
list or role not named above, a draw path that does not name its k, a pair (k, version) twice, plant fields missing;
``--out`` that is a file. A scope run whose lines do not hold stops its block: nothing of it is built, and the
waiting list says why (an error is never a skip). **Exit 3:** none. **Tests** (tests/test_h3b_stage1.py):
``main(argv, _test=...)``, fake k lists of dev-e2 k (14000-14999), a data root outside D:/worldparts-data, and run
records written by the tests; no wrapper runs, nothing is drawn.
"""

from __future__ import annotations

import argparse
import datetime as dt
import importlib.util
import json
import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)


def _load_e4_scope():
    spec = importlib.util.spec_from_file_location("e4_scope", os.path.join(HERE, "e4_scope.py"))
    mod = importlib.util.module_from_spec(spec)
    sys.modules["e4_scope"] = mod
    spec.loader.exec_module(mod)
    return mod


ES = _load_e4_scope()  # the E4 frame, the walk and the plant types (E4a)
RK = ES.RK  # k lists, output root, run records

# ================================================================================ the rules (recommended values)
T_R_PRIME = "2026-10-26T12:00:00Z"  # H3b PR by Sun Oct 25 20:00 EDT (work plan section 3); config may give another
CUTOFF = "2026-11-02T11:00:00Z"  # OD27
CUTOFF_SLIP = "2026-11-09T11:00:00Z"
RATES = dict(low=11.0, middle=20.0, high=35.0)  # CPU-h a day (work plan section 3)
T_FIT = 1.25  # AV-min's calibrated T_fit (A8; AVMIN-H3B-FROZEN 2.7)
E4_V1, E4_ALL = ES.E4_V1, ES.E4_ALL  # draws 1-60 in stage 1, 61-100 in stage 2 (re-plan item 4)
E4_ACCEPTS = 10  # E4b: the labeller on the first 10 ACCEPTs in order within draws 1-60
E2_N_ADMIT = 6  # OD19: walk the order until 6 admitted DOL trains
E2_SPARE = 2  # draws for 2 candidates beyond the 6 not rejected (the pilot admitted 6 of 8)
E2_OPS = ("M1", "M1b")
E2_DOSES = (2.0, 1.0)  # OD18 with re-plan item 3: 2 and 1 Hz in stage 1
E2_DOSE_S2 = 0.5  # the third dose, stage 2
E2_REF = ("M1", 2.0)  # the run whose clean twin is E2's (one run per k)
E2_SCREEN_OPS = ("M1b", "M1")  # the operators whose mutated draws are screened; M1's are required for C3 (E2-1)
SCREEN_LINE = "screen.jsonl"  # research/e2_screen.py's verdict line, in its job folder
REGRADE = {"E4": "e4-avmin", "E2": "e2-avmin", "E3W": "e3w-head"}  # config regrade's blocks: their regrades' names
JOB_STATES = ("done", "failed", "started", "absent")  # record_state's
SCOPE_BATCH = {"E4": 60, "E2-M1": 30}
KEPT_SHARE = (5 + 6) / 38  # A8: kept-type draws among the in-scope slots walked (5 all-drive stations, 6 valve_flow)
DOL_SHARE = 11 / 19  # A8: DOL trains among the train slots walked (11 of 19)
LABELLER_SETTING = ("--setting", "documented", "--sub-minimum", "on", "--doc-override", "dol_band=0.05",
                    "--doc-override", "slip=print")  # documented A(a), as the L12 smokes (LABELLER-H3B-FROZEN)
BUDGET = {"station": "20", "train": "15"}  # OD25, CPU-min
VERSIONS = ("head", "0bc65c2")
REPLACEMENT_Y = ("head",)  # replacements get Y at HEAD for W against Y (AVMIN-H3B-FROZEN 8.5 (a); open)
CONFIG_SCHEMA = "h3b-stage1-config/1"
MANIFEST_SCHEMA = "h3b-e3-draws/1"
META_SCHEMA = "h3b-stage1-jobs/1"
CONFIG_KEYS = {"schema", "campaign", "python", "checkout", "klists_h3b", "subsample", "subsample_ext", "exports",
               "e3_draws", "e2_screens", "e2_admission", "regrade", "t_r_prime", "note"}
NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,119}$")  # courtesy_run's job name
PREP = ("scope", "draw", "e2draw", "census")  # cheap kinds: first in a jobs file
WRAPPERS = {  # kind -> (script, area or None (the block's), record file)
    "labeller": ("labeller_reported.py", "labeller", "labeller_reported.jsonl"),
    "avmin": ("avmin_reported.py", "avmin", "avmin_reported.jsonl"),
    "e2draw": ("e2_reported.py", "mutation", "e2_reported.jsonl"),
    "census": ("e2_census.py", "mutation", "e2_census.jsonl"),
    "screen": ("e2_screen.py", "mutation", "e2_screen.jsonl"),
    "scope": ("e4_scope.py", None, "e4_scope.jsonl"),
    "draw": ("e4_scope.py", "avmin", "e4_scope.jsonl"),
}

# ============================================================================================== the cost model
# CPU-s per unit: low, central, high, and the source
UNITS = {
    "avmin": (518, 590, 1141,
              "A8 calibration at 46a5e82 (RESULTS-AVMIN-H3B-A8-2026-10-19.md, section 6; its calibration.md): the "
              "job took 17,754 CPU-s for 30 counted draws, 590 a draw with drawing and rendering; low: the decides' "
              "median, 518; high: the mean of the dearest kept type, DOL train valve_flow, 1,141 (6 draws). The kept "
              "types' own mix (5 all-drive stations at 289, 6 valve_flow trains at 1,141) is 754; DOL trains alone, "
              "961: both inside the range"),
    "lab_train": (1628, 1773, 1954,
                  "L12 smokes (paper/h3b/LABELLER-H3B-FROZEN.md): the three train runs at OD25's 15 CPU-min took "
                  "1,628, 1,736 and 1,954 CPU-s (min, mean, max). The budget bounds the search, not the run"),
    "lab_station": (814, 1128, 1365,
                    "L12 smokes: the three station runs at OD25's 20 CPU-min took 814, 1,206 and 1,365 CPU-s"),
    "e2draw": (10, 30, 60,
               "assumed, not measured: an F3/G-ind draw with all checks has a median of 0.8 s "
               "(pilots/RUN2-CENSUS-2026-10-07.md); a job adds the interpreter's start, two export blob checks and "
               "two bundle writes"),
    "census": (10, 30, 60, "as e2draw: census_x's check on an F3/G-ind draw (0.8 s median, RUN2-CENSUS) plus start "
                           "and the export checks"),
    "scope_k": (1, 2, 4,
                "A8: the calibration job's CPU beyond its decides, 82 CPU-s (17,754 - 17,672) for 38 slots drawn and "
                "30 bundles rendered"),
    "job": (5, 10, 20, "assumed: one interpreter start with numpy, scipy and the generator imports"),
    "draw_job": (6, 12, 24, "a job's start plus one draw (job + scope_k)"),
    "screen": (405, 434, 1440,
               "the M1/M1b pilot's records (D:/worldparts-data/mutation/pilot-m1m1b-20261007, pilot.log; "
               "pilots/PILOT-M1M1B-2026-10-07.md): 72 screens of F3 DOL trains (8 clean twins, 48 M1b and 16 M1 "
               "draws) took 8.68 CPU-h of job CPU, 434 s a screen; low: the 8 clean twins, run one at a time first, "
               "0.90 CPU-h, 405 s; high: the 0.4 CPU-h a draw the plans assumed before the pilot. Wall time a "
               "screen: median 454 s, at most 3,521 s (courtesy freezes included)"),
    "screen_job": (415, 444, 1460, "an E2 screen job (research/e2_screen.py): a screen plus a job's start "
                                   "(screen + job): the interpreter, two export blob checks, the code hash"),
    "hour": (3600, 3600, 3600, "a block costed in CPU-h by the work plan"),
}
_MIX_SUP = (19 / 30, 11 / 30)  # A8's counted draws: 19 stations, 11 DOL trains
_MIX_KEPT = (5 / 11, 6 / 11)  # A8's kept types: 5 all-drive stations, 6 valve_flow trains
UNITS["lab_supported"] = tuple(round(_MIX_SUP[0] * s + _MIX_SUP[1] * t) for s, t in zip(
    UNITS["lab_station"][:3], UNITS["lab_train"][:3], strict=True)) + (
    "the L12 units mixed as A8's supported draws: 19 stations to 11 DOL trains (the subsample's own types are in "
    "SCOPE-H3A.jsonl, which this file does not read)",)
UNITS["lab_kept"] = tuple(round(_MIX_KEPT[0] * s + _MIX_KEPT[1] * t) for s, t in zip(
    UNITS["lab_station"][:3], UNITS["lab_train"][:3], strict=True)) + (
    "the L12 units mixed as A8's kept types: 5 all-drive stations to 6 valve_flow trains",)

# each block: (step, name, [(what, (low, central, high) count, unit, why the count)])
_E4_POS = round(E4_V1 / KEPT_SHARE)
STAGE1 = [
    ("S1.1", "E3 Y", [
        ("labeller on the E3 draws", (46, 46, 46), "lab_supported", "23 subsample k at both versions")]),
    ("S1.2", "E3 O21 replacements", [
        ("labeller at HEAD on the replacement k", (0, 15, 23), "lab_kept",
         "23 less the kept-type k (A8's kept share of supported draws, 11 of 30, gives 8); low: no replacement; "
         "high: all 23 (pending: AVMIN-H3B-FROZEN 8.5)"),
        ("screens at both versions (H3a's code; the operator's)", (0, 30, 46), "screen", "two a replacement k"),
        ("census X at both versions (H3a's code; the operator's)", (0, 30, 46), "census", "two a replacement k")]),
    ("S1.3", "E2 at 2 and 1 Hz", [
        ("scope pass, positions of the E2-M1 order", (10, 14, 24), "scope_k",
         "8 candidates / (11/19), A8's DOL share of train slots"),
        ("scope job", (1, 1, 1), "job", "one batch of 30 positions"),
        ("draws: M1 and M1b at 2 and 1 Hz", (24, 32, 48), "e2draw", "four a candidate; 6, 8 or 12 candidates"),
        ("screens of the candidates' clean twins (admission, OD19)", (6, 8, 12), "screen_job",
         "a clean twin a candidate drawn: 6, 8 (the pilot admitted 6 of 8) or 12"),
        ("screens of M1b's mutated draws", (12, 12, 12), "screen_job", "2 doses on 6 admitted draws"),
        ("screens of M1's mutated draws", (12, 12, 12), "screen_job",
         "2 doses on 6 admitted draws; required: criterion C3 reads cell E2-1 (Y interior and the screen accepts)"),
        ("AV-min: 4 mutated draws and the clean twin a draw", (30, 30, 30), "avmin", "6 admitted draws"),
        ("labeller: the same draws (trains)", (30, 30, 30), "lab_train", "6 admitted draws"),
        ("diff baseline (census_x check): the same draws", (30, 30, 30), "census", "6 admitted draws")]),
    ("S1.4", "E4 draws 1-60", [
        ("scope pass, positions of the order", (150, _E4_POS, 300), "scope_k",
         f"60 / (11/38), A8's kept share of in-scope slots: {_E4_POS}"),
        ("scope jobs", (3, 4, 5), "job", "batches of 60 positions"),
        ("draws (pickles)", (60, 60, 60), "draw_job", "one job a draw"),
        ("AV-min", (60, 60, 60), "avmin", "draws 1-60"),
        ("labeller on each REJECT (trains)", (0, 6, 15), "lab_train",
         "A8's kept types: 1 REJECT in 11 (k13538, a valve_flow train); high 25 %"),
        ("labeller on the first 10 ACCEPTs", (10, 10, 10), "lab_kept", "E4b")]),
    ("S1.5", "E3 W at HEAD", [
        ("AV-min on the HEAD draws of the kept types", (8, 23, 23), "avmin",
         "kept-type subsample k plus replacements back to 23; low: no replacement")]),
]
STAGE2 = [
    ("S2.1", "E2f generator-space baseline", [
        ("the baseline's runs (no code yet)", (4, 5.5, 7), "hour", "work plan cut table: 4-7 CPU-h")]),
    ("S2.2", "E4 draws 61-100", [
        ("scope pass, positions", (90, round(40 / KEPT_SHARE), 200), "scope_k", "40 / (11/38)"),
        ("draws", (40, 40, 40), "draw_job", "one job a draw"),
        ("AV-min", (40, 40, 40), "avmin", "draws 61-100"),
        ("labeller on each REJECT", (0, 4, 10), "lab_train", "as stage 1; no ACCEPT is labelled past draw 60")]),
    ("S2.3", "E3 W at 0bc65c2", [
        ("AV-min at 0bc65c2 (no runner path in v1)", (8, 23, 23), "avmin", "the same k as W at HEAD")]),
    ("S2.4", "E2 third dose, 0.5 Hz", [
        ("draws", (12, 12, 12), "e2draw", "M1 and M1b on 6 draws"),
        ("screens of M1b's mutated draws", (6, 6, 6), "screen_job", "6 draws"),
        ("screens of M1's mutated draws", (0, 6, 6), "screen_job", "6 draws; low: skipped (E2d)"),
        ("AV-min", (12, 12, 12), "avmin", "12 mutated draws"),
        ("labeller", (12, 12, 12), "lab_train", "12 mutated draws"),
        ("diff baseline", (12, 12, 12), "census", "12 mutated draws")]),
    ("S2.5", "M8", [
        ("M8 (no frame, package or wrapper)", (11.2, 16.6, 30.3), "hour", "work plan section 3, the designs map")]),
]
SCENARIOS = ("low", "central", "high")


def block_cost(lines) -> dict:
    """{scenario: CPU-h} of one block: every count and unit at that scenario's level."""
    out = {}
    for i, s in enumerate(SCENARIOS):
        out[s] = sum(cnt[i] * UNITS[u][i] for _, cnt, u, _ in lines) / 3600.0
    return out


def utc(text) -> dt.datetime:
    try:
        return dt.datetime.strptime(str(text), "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.UTC)
    except ValueError:
        raise RK.Refused(f"{text!r}: a UTC time as 2026-10-26T12:00:00Z") from None


def iso(t) -> str:
    return t.astimezone(dt.UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def window(t_r_prime=T_R_PRIME, cutoff=CUTOFF) -> dict:
    days = (utc(cutoff) - utc(t_r_prime)).total_seconds() / 86400.0
    return dict(t_r_prime=t_r_prime, cutoff=cutoff, days=days, cpu_h={r: v * days for r, v in RATES.items()})


def plan_table(t_r_prime=T_R_PRIME) -> dict:
    w = window(t_r_prime)
    t0 = utc(t_r_prime)
    rows, cum = [], 0.0
    for stage, blocks in (("stage 1", STAGE1), ("stage 2", STAGE2)):
        if stage == "stage 2":
            cum = 0.0  # stage 2 starts after the cut-off; its own table
        for step, name, lines in blocks:
            c = block_cost(lines)
            cum += c["central"]
            ends = {r: iso(t0 + dt.timedelta(days=cum / v)) for r, v in RATES.items()} if stage == "stage 1" else {}
            rows.append(dict(stage=stage, step=step, block=name, cpu_h=c, cum_central=cum, ends=ends,
                             lines=[dict(what=wh, count=cnt, unit=u, why=why,
                                         cpu_h=[cnt[i] * UNITS[u][i] / 3600.0 for i in range(3)])
                                    for wh, cnt, u, why in lines]))
    tot = {st: {s: sum(r["cpu_h"][s] for r in rows if r["stage"] == st) for s in SCENARIOS}
           for st in ("stage 1", "stage 2")}
    return dict(window=w, rows=rows, totals=tot, units={k: dict(low=v[0], central=v[1], high=v[2], source=v[3])
                                                         for k, v in UNITS.items()})


def plan_md(p) -> str:
    w = p["window"]
    L = ["# H3b stage 1: order and cost (h3b_stage1.py plan)", "",
         f"Window: T_R' {w['t_r_prime']} to the cut-off {w['cutoff']}: {w['days']:.2f} days, "
         + " / ".join(f"{w['cpu_h'][r]:.0f}" for r in RATES) + " CPU-h (low / middle / high, at "
         + " / ".join(f"{v:g}" for v in RATES.values()) + " CPU-h a day). The slip rule moves the cut-off to "
         f"{CUTOFF_SLIP} (OD27).", "",
         "| Step | Block | CPU-h low | central | high | cumulative central | ends (low / middle / high rate) |",
         "|---|---|---|---|---|---|---|"]
    for r in p["rows"]:
        if r["stage"] == "stage 2" and r["step"] == "S2.1":
            t = p["totals"]["stage 1"]
            L += [f"| | **stage 1** | **{t['low']:.1f}** | **{t['central']:.1f}** | **{t['high']:.1f}** | | |",
                  "| | *stage 2 (after the cut-off)* | | | | | |"]
        ends = " / ".join(r["ends"][x][5:16].replace("T", " ") for x in RATES) if r["ends"] else "-"
        L.append(f"| {r['step']} | {r['block']} | {r['cpu_h']['low']:.1f} | {r['cpu_h']['central']:.1f} | "
                 f"{r['cpu_h']['high']:.1f} | {r['cum_central']:.1f} | {ends} |")
    t = p["totals"]["stage 2"]
    L += [f"| | **stage 2** | **{t['low']:.1f}** | **{t['central']:.1f}** | **{t['high']:.1f}** | | |", ""]
    t1 = p["totals"]["stage 1"]
    L += [f"Stage 1 central {t1['central']:.1f} CPU-h against the window's " + " / ".join(
        f"{w['cpu_h'][r]:.0f}" for r in RATES) + ": " + ", ".join(
        f"{w['cpu_h'][r] - t1['central']:+.0f} at the {r} rate" for r in RATES)
          + ". H3a's full gate yields to stage 1 (9.6.2) and takes what is left.", "",
          "## Lines", "", "| Step | What | Count (low / central / high) | Unit | CPU-h (central) | Why the count |",
          "|---|---|---|---|---|---|"]
    for r in p["rows"]:
        for ln in r["lines"]:
            L.append(f"| {r['step']} | {ln['what']} | {' / '.join(f'{x:g}' for x in ln['count'])} | {ln['unit']} | "
                     f"{ln['cpu_h'][1]:.2f} | {ln['why']} |")
    L += ["", "## Units (CPU-s)", "", "| Unit | Low | Central | High | Source |", "|---|---|---|---|---|"]
    for k, v in p["units"].items():
        L.append(f"| {k} | {v['low']:g} | {v['central']:g} | {v['high']:g} | {v['source']} |")
    return "\n".join(L) + "\n"


# ================================================================================================ the config


def refuse(msg):
    raise RK.Refused(msg)


def load_config(path) -> dict:
    try:
        raw = RK.read_bytes(path)
        cfg = json.loads(raw)
    except (OSError, ValueError) as e:
        raise RK.Refused(f"--config {path} unreadable ({e.__class__.__name__})") from None
    if not isinstance(cfg, dict) or cfg.get("schema") != CONFIG_SCHEMA:
        refuse(f"--config {path}: not a {CONFIG_SCHEMA} file")
    extra = set(cfg) - CONFIG_KEYS
    if extra:
        refuse(f"--config: unknown keys {sorted(extra)}")
    camp = cfg.get("campaign")
    if not isinstance(camp, str) or not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,15}", camp) or re.search(r"k\d", camp):
        refuse(f"campaign {camp!r}: a short lower-case name of letters, digits and '-' that names no census k")
    for key in ("python", "checkout"):
        if not isinstance(cfg.get(key), str) or not cfg[key]:
            refuse(f"--config: {key} must name a path")
    ex = cfg.get("exports") or {}
    if not isinstance(ex, dict) or set(ex) - set(VERSIONS) or "head" not in ex:
        refuse(f"exports: {{'head': <the HEAD export>, '0bc65c2': <its export>}}, not {ex!r}")
    if cfg.get("e2_admission", "screen") not in ("screen", "none"):
        refuse("e2_admission: 'screen' (OD19 as recommended) or 'none'")
    for key in ("klists_h3b", "subsample", "subsample_ext"):
        v = cfg.get(key)
        if v is not None and not (isinstance(v, dict) and set(v) == {"path", "sha256"}
                                  and RK.HEX64.fullmatch(str(v["sha256"]))):
            refuse(f"{key}: {{'path': ..., 'sha256': <64 hex digits>}} or null")
    rg = cfg.get("regrade") or {}
    if not isinstance(rg, dict) or set(rg) - set(REGRADE) or not all(
            isinstance(v, list) and all(isinstance(x, str) for x in v) for v in rg.values()):
        refuse("regrade: {'E4': [<regrade.jsonl>, ...], 'E2': [...], 'E3W': [...]} (each block's regrade files)")
    utc(cfg.get("t_r_prime", T_R_PRIME))
    return dict(cfg, _sha256=RK.sha_bytes(raw), _path=RK.norm(path))


def template() -> dict:
    return {"schema": CONFIG_SCHEMA, "campaign": "s1",
            "python": "D:/worldparts-data/mutation/venv-branch/Scripts/python.exe",
            "checkout": "<the opsbench checkout at the H3b freeze commit>",
            "klists_h3b": {"path": "<KLISTS-H3B.json>", "sha256": "<its SHA-256, from the H3b record>"},
            "subsample": {"path": "<SUBSAMPLE-H3A.json>", "sha256": "<its SHA-256, from the H3a record>"},
            "subsample_ext": None,
            "exports": {"head": "D:/worldparts-data/census/src-6613304", "0bc65c2": "<the 0bc65c2 export>"},
            "e3_draws": "<an h3b-e3-draws/1 manifest, or null until the unsealing>",
            "e2_screens": None, "e2_admission": "screen",
            "regrade": {b: [f"D:/worldparts-data/avmin/regrade/{base}-s1-tfit/regrade.jsonl"]
                        for b, base in REGRADE.items()},
            "t_r_prime": T_R_PRIME}


# ============================================================================================ records and runs


def at_or_before(rec, at) -> bool:
    if at is None:
        return True
    t = rec.get("time_utc")
    try:
        return utc(t) <= at
    except RK.Refused:
        return False


def record_state(path, at=None) -> dict:
    """A wrapper run record read at ``at``: state done (an end line with exit 0 at or before ``at``), failed (another
    exit), started (a start line, no end yet), or absent; with the start and end lines."""
    lines = [x for x in RK.RunRecord(path).lines() if isinstance(x, dict)] if os.path.isfile(path) else []
    lines = [x for x in lines if at_or_before(x, at)]
    start = next((x for x in lines if x.get("event") == "start"), None)
    end = next((x for x in reversed(lines) if x.get("event") == "end"), None)
    if end is not None:
        state = "done" if end.get("exit") == RK.EXIT_OK else "failed"
    else:
        state = "started" if start is not None else "absent"
    return dict(state=state, exit=None if end is None else end.get("exit"), start=start, end=end, path=RK.norm(path))


def read_jsonl(path) -> list:
    out = []
    with open(path, encoding="utf-8") as fh:
        for ln in fh:
            if ln.strip():
                out.append(json.loads(ln))
    return out


class Ctx:
    """Everything a build reads: the config, the settings, the verified k lists, the manifest, the screens and the
    regrade lines; and the run names."""

    def __init__(self, cfg, st, at=None):
        self.cfg, self.st, self.at = cfg, st, at
        self.c = cfg["campaign"]
        self.python, self.checkout = cfg["python"], cfg["checkout"]
        self.exports = cfg["exports"]
        self.klists, self.kref = {}, {}
        for key, block, name in (("klists_h3b", "E4", "E4"), ("klists_h3b", "E2-M1", "E2-M1"),
                                 ("subsample", "E3-sub", "sub"), ("subsample_ext", "E3-sub", "ext")):
            v = cfg.get(key)
            if v is None:
                continue
            self.klists[name] = RK.load_klist(v["path"], block, v["sha256"], st)
            self.kref[name] = v
        self.inputs = {k: v["sha256"] for k, v in self.kref.items()}
        self.notes, self.warnings = [], []
        self.manifest = self._manifest(cfg.get("e3_draws"))
        self.screens = self._screens(cfg.get("e2_screens"))
        self._screen_jobs_read = set()
        self.regrade = {b: self._regrade((cfg.get("regrade") or {}).get(b, [])) for b in REGRADE}  # block: lines

    def run(self, base) -> str:
        return f"{base}-{self.c}"

    def root(self, area, base) -> str:
        return RK.run_root(area, self.run(base), self.st)

    def _manifest(self, path):
        if not path:
            return None
        raw = RK.read_bytes(path)
        self.inputs["e3_draws"] = RK.sha_bytes(raw)
        obj = json.loads(raw)
        if not isinstance(obj, dict) or obj.get("schema") != MANIFEST_SCHEMA or not isinstance(obj.get("draws"), list):
            refuse(f"e3_draws {path}: not a {MANIFEST_SCHEMA} file")
        out, seen = [], set()
        for i, e in enumerate(obj["draws"]):
            where = f"e3_draws entry {i + 1}"
            need = ("k", "version", "list", "role", "draw", "task_sha256", "archetype", "control", "drive")
            if not isinstance(e, dict) or any(x not in e for x in need):
                refuse(f"{where}: needs {list(need)}")
            k = RK.parse_k(e["k"])
            if e["version"] not in VERSIONS or e["version"] not in self.exports:
                refuse(f"{where}: version {e['version']!r}, not one of the exports {sorted(self.exports)}")
            if e["list"] not in ("sub", "ext") or e["list"] not in self.klists:
                refuse(f"{where}: list {e['list']!r} is not a verified E3 list (sub, or ext with subsample_ext)")
            RK.check_k(k, self.klists[e["list"]])
            if e["role"] not in ("sub", "replacement"):
                refuse(f"{where}: role {e['role']!r}, not sub or replacement")
            if RK.ks_named_by_path(e["draw"]) != [k]:
                refuse(f"{where}: the draw path must name census k {k} and no other (a k<digits> folder)")
            if not RK.HEX64.fullmatch(str(e["task_sha256"])):
                refuse(f"{where}: task_sha256, 64 hex digits")
            if not isinstance(e["drive"], list) or not all(isinstance(x, bool) for x in e["drive"]):
                refuse(f"{where}: drive, one true/false per unit")
            if (k, e["version"]) in seen:
                refuse(f"{where}: census k {k} at {e['version']} twice")
            seen.add((k, e["version"]))
            t = ES.plant_type(e) if e["archetype"] in ("station", "train") else refuse(
                f"{where}: archetype {e['archetype']!r}")
            out.append(dict(e, k=k, type=t))
        return out

    def _screens(self, path):
        if not path:
            return []
        self.inputs["e2_screens"] = RK.sha256_file(path)
        out = []
        for ln in read_jsonl(path):
            if not isinstance(ln, dict) or not isinstance(ln.get("accepted"), bool) or ln.get("variant") not in (
                    "clean", "mut"):
                refuse(f"e2_screens {path}: each line needs k, variant (clean or mut) and accepted")
            if not at_or_before(ln, self.at) and "time_utc" in ln:
                continue
            out.append(dict(ln, k=RK.parse_k(ln["k"])))
        return out

    def _regrade(self, paths):
        idx = {}
        for p in paths:
            if not os.path.isfile(p):
                self.notes.append(f"regrade file {p} does not exist yet")
                continue
            self.inputs[f"regrade:{RK.norm(p)}"] = RK.sha256_file(p)
            for ln in read_jsonl(p):
                if isinstance(ln, dict) and ln.get("decision_json"):
                    idx[RK.norm(ln["decision_json"])] = ln
        return idx

    def add_screen_line(self, job, variant, op=None, dose=None, task_sha256=None):
        """The verdict line of a finished screen job (research/e2_screen.py ``screen.jsonl``, finished at ``at``):
        checked against the SHA-256 its run record's end line holds and against the job (k, variant, operator, dose,
        pickle), it joins the verdicts after the config's, so the job's own wins. Anything else is a warning."""
        jd = job["meta"]["job_dir"]
        if job["meta"]["state"] != "done" or jd in self._screen_jobs_read:
            return
        self._screen_jobs_read.add(jd)
        k = job["meta"]["k"]
        p = os.path.join(jd, SCREEN_LINE)
        want = ((job["_rec"].get("end") or {}).get("screen_line") or {}).get("sha256")
        try:
            got, lns = RK.sha256_file(p), read_jsonl(p)
        except (OSError, ValueError):
            got, lns = None, []
        if got is None or got != want or len(lns) != 1 or not isinstance(lns[0], dict):
            self.warnings.append(f"screen job {job['name']}: its {SCREEN_LINE} is not the line its record names; "
                                 "no verdict read")
            return
        ln = lns[0]
        same = (isinstance(ln.get("accepted"), bool) and ln.get("variant") == variant and ln.get("k") == k
                and ln.get("task_sha256") == task_sha256
                and (variant == "clean" or (ln.get("op") == op and ln.get("dose") == dose)))
        if not same:
            self.warnings.append(f"screen job {job['name']}: its verdict line names another draw; no verdict read")
            return
        self.screens.append(dict(ln, k=k))

    def screen(self, k, variant, op=None, dose=None, task_sha256=None):
        """The latest screen verdict of a draw (True accepted, False rejected, None none yet)."""
        v = None
        for ln in self.screens:
            if ln["k"] != k or ln["variant"] != variant:
                continue
            if variant == "mut" and (ln.get("op") != op or float(ln.get("dose", -1)) != dose):
                continue
            if task_sha256 and ln.get("task_sha256") not in (None, task_sha256):
                self.warnings.append(f"screen line of k {k} {variant} names another pickle: ignored")
                continue
            v = ln["accepted"]
        return v


# ================================================================================================= the jobs


def dose_label(d) -> str:
    return f"{d:g}".replace(".", "p") + "hz"


def kpad(k) -> str:
    return f"k{k:05d}"


def make_job(ctx, step, kind, name, area, run, job, args, item, cost_key, block, k=None, pythonpath=None,
             extra=None) -> dict:
    """A job of the runner's list with its meta: the wrapper's command, its record and its state at ``ctx.at``."""
    script, _, rec_name = WRAPPERS[kind]
    root = RK.run_root(area, run, ctx.st)
    rec = record_state(f"{root}/{job}/{rec_name}", ctx.at)
    env = {"PYTHONDONTWRITEBYTECODE": "1"}
    if pythonpath:
        env["PYTHONPATH"] = pythonpath
    cost = (UNITS[cost_key][1] if isinstance(cost_key, str) else cost_key)
    return dict(name=name, cmd=[ctx.python, "-B", "-P", f"{ctx.checkout}/research/{script}"] + [str(x) for x in args],
                env=env, meta=dict(step=step, kind=kind, block=block, k=k, item=item, wrapper=script, area=area,
                                   run=run, job=job, job_dir=f"{root}/{job}", record=rec["path"], state=rec["state"],
                                   exit=rec["exit"], cost_s=cost, **(extra or {})), _rec=rec)


def klist_args(ctx, name) -> list:
    v = ctx.kref[name]
    return ["--klists", v["path"], "--klists-sha256", v["sha256"]]


def labeller_job(ctx, step, block, list_name, k, draw, task_sha, version, run_base, name, item, archetype,
                 decision=None) -> dict:
    budget = BUDGET[archetype]
    args = ["--block", block] + klist_args(ctx, list_name) + ["--k", k, "--draw", draw, "--task-sha256", task_sha,
                                                              "--version-src", ctx.exports[version],
                                                              "--run", ctx.run(run_base), "--job", kpad(k)]
    if decision:
        args += ["--avmin-decision", decision]
    args += ["--"] + list(LABELLER_SETTING) + ["--budget", budget]
    return make_job(ctx, step, "labeller", name, "labeller", ctx.run(run_base), kpad(k), args, item,
                    "lab_station" if archetype == "station" else "lab_train", block, k,
                    pythonpath=ctx.exports[version], extra=dict(budget_min=int(budget)))


def avmin_item_dir(block, k, variant=None) -> str:
    """The item folder avmin_reported.py writes in an AV-min job folder: its item id (``<block>/k<k>[/<variant>]``)
    with '/' as '__', where avmin_regrade.py's find_items looks for decision.json."""
    return f"{block}__{kpad(k)}" + (f"__{variant}" if variant else "")


def avmin_job(ctx, step, block, list_name, k, draw, task_sha, run_base, name, item, variant=None) -> dict:
    """An AV-min job (avmin_reported.py), job ``k<k>[.<variant>]``; its meta names the decision.json the job writes
    (``decision_json``, a path the builder never opens: the regrade line's key)."""
    job = kpad(k) + (f".{variant}" if variant else "")
    args = ["--block", block] + klist_args(ctx, list_name) + ["--k", k, "--draw", draw, "--task-sha256", task_sha,
                                                              "--run", ctx.run(run_base), "--job", job]
    dj = f"{ctx.root('avmin', run_base)}/{job}/{avmin_item_dir(block, k, variant)}/decision.json"
    return make_job(ctx, step, "avmin", name, "avmin", ctx.run(run_base), job, args, item, "avmin", block, k,
                    pythonpath=ctx.checkout, extra=dict(variant=variant, decision_json=dj))


def scope_jobs(ctx, step, block, srun, w, need) -> list:
    """Scope batches (fixed position ranges of the order, SCOPE_BATCH long) until the scoped prefix is expected to
    hold ``need`` draws (E4) or candidates (E2), with a margin of a quarter; every batch the run already holds is
    listed too (a failed one runs again)."""
    kl = ctx.klists[block]
    size = SCOPE_BATCH[block]
    share = KEPT_SHARE if block == "E4" else DOL_SHARE
    if w["scoped"] >= size and w["n_draws"]:
        share = w["n_draws"] / w["scoped"]  # the observed share, once a batch's worth is scoped
    if w["n_draws"] >= need:
        upto = w["scoped"]
    else:
        upto = min(kl["n"], w["scoped"] + math.ceil((need - w["n_draws"]) / share * 1.25))
    have = {tuple(j["positions"]) for j in srun["jobs"] if j.get("command") == "scope" and j.get("positions")}
    jobs = []
    base = "e4-scope" if block == "E4" else "e2-scope"
    area = ES.AREA[block]
    for lo in range(1, kl["n"] + 1, size):
        hi = min(kl["n"], lo + size - 1)
        if lo > upto and (lo, hi) not in have:
            break
        job = f"p{lo:03d}-{hi:03d}"
        jobs.append(make_job(ctx, step, "scope", f"{base}-{job}", area, ctx.run(base), job,
                             ["scope", "--block", block] + klist_args(ctx, block) + ["--positions", f"{lo}-{hi}",
                                                                                     "--run", ctx.run(base)],
                             f"{block} positions {lo}-{hi}", UNITS["job"][1] + UNITS["scope_k"][1] * (hi - lo + 1),
                             block))
    return jobs


def read_scope(ctx, block):
    """(the scope run, its walk), or (None, why) when the run's lines do not hold (the walk stops: an error)."""
    kl = ctx.klists[block]
    try:
        srun = ES.read_run(ctx.root(ES.AREA[block], "e4-scope" if block == "E4" else "e2-scope"), block, kl)
        lines = [ln for ln in srun["lines"]]
        if ctx.at is not None:  # the lines of jobs finished by --at only
            done = {j["job"] for j in srun["jobs"] if record_state(
                os.path.join(j["path"], ES.RECORD_NAME), ctx.at)["state"] == "done"}
            keep = set()
            for j in srun["jobs"]:
                if j["job"] in done and j.get("positions"):
                    keep |= set(range(j["positions"][0], j["positions"][1] + 1))
            lines = [ln for ln in lines if ln["position"] in keep]
        return srun, ES.walk(lines, kl["ks"], block)
    except (RK.Refused, ValueError) as e:
        return None, str(e)


# ------------------------------------------------------------------------------------ AV-min at T_fit 1.25


AWAITING = f"awaiting the regrade at T_fit {T_FIT}"
W_STATE = {"absent": "AV-min not finished", "started": "AV-min not finished", "failed": "AV-min failed"}


def avmin_decision(ctx, rblock, avmin) -> tuple:
    """(AV-min's decision at T_fit 1.25 or None, where it came from) of a finished AV-min job of regrade block
    ``rblock`` (E4, E2, E3W): OUT_OF_SCOPE from its results row; otherwise the line of its decision.json in that
    block's regrade files (config regrade). A line at another T_fit, or one that does not reproduce its record, holds
    the job; a record that is not regradable (no readings) keeps its own decision."""
    jd = avmin["meta"]["job_dir"]
    try:
        row = read_jsonl(os.path.join(jd, "results.jsonl"))[0]
    except (OSError, ValueError, IndexError):
        return None, "no results row"
    if row.get("decision") == "OUT_OF_SCOPE":
        return "OUT_OF_SCOPE", "results row (not sent to AV-min)"
    ln = ctx.regrade[rblock].get(RK.norm(avmin["meta"]["decision_json"]))
    if ln is None:
        return None, AWAITING
    if (ln.get("t_fit") or {}).get("applied") != T_FIT:
        return None, f"the regrade line is at T_fit {(ln.get('t_fit') or {}).get('applied')}, not {T_FIT}"
    if ln.get("reproduces") is None:
        return (ln.get("record") or {}).get("decision"), "not regradable: the record's own decision"
    if not ln.get("reproduces"):
        return None, "the regrade does not reproduce the record (held)"
    return (ln.get("regraded") or {}).get("decision"), f"regrade at T_fit {T_FIT}"


def decided_state(ctx, rblock, job, awaiting, label) -> str:
    """A job's state for the completeness checks: its record's (record_state), but a finished AV-min job is "done"
    only once its decision at T_fit 1.25 is known (avmin_decision), and otherwise says why not; one awaiting the
    regrade adds ``label`` to ``awaiting``. The decision itself is not returned."""
    st = job["meta"]["state"]
    if job["meta"]["kind"] != "avmin" or st != "done":
        return st
    dec, src = avmin_decision(ctx, rblock, job)
    if dec is not None:
        return "done"
    if src == AWAITING:
        awaiting.append(label)
    return src


def regrade_runs(rblock) -> list:
    """The AV-min runs (name bases) the regrade of block ``rblock`` reads: E4's one run (draws 1-100); E2's clean twins
    and both operators at every dose (stage 2's 0.5 Hz too: stages 1 and 2 share the file); E3 W's run at HEAD."""
    if rblock == "E2":
        return ["e2-avmin-clean"] + [f"e2-avmin-{op.lower()}-{dose_label(d)}" for d in E2_DOSES + (E2_DOSE_S2,)
                                     for op in E2_OPS]
    return [REGRADE[rblock]]


def regrade_cmd(ctx, rblock="E4") -> dict:
    """The regrade of block ``rblock``'s AV-min runs at T_fit 1.25 (avmin_regrade.py, the calibration's own pipeline):
    its argv (a ``--runs <run>/k*`` per run), env, the file it writes
    (D:/worldparts-data/avmin/regrade/<name>/regrade.jsonl) and whether config ``regrade`` names that file under the
    block (if not, the builder never reads what the regrade writes)."""
    name = f"{ctx.run(REGRADE[rblock])}-tfit"
    argv = [ctx.python, "-B", "-P", f"{ctx.checkout}/research/avmin_regrade.py", "--name", name]
    for base in regrade_runs(rblock):
        argv += ["--runs", f"{ctx.root('avmin', base)}/k*"]
    argv += ["--t-fit", f"{T_FIT:g}", "--no-gate-lookup"]
    out = f"{ctx.st['data_root']}/avmin/regrade/{name}/regrade.jsonl"
    named = {RK.norm(p) for p in (ctx.cfg.get("regrade") or {}).get(rblock, [])}
    return dict(block=rblock, argv=argv, env={"PYTHONPATH": ctx.checkout, "PYTHONDONTWRITEBYTECODE": "1"}, name=name,
                out=out, configured=RK.norm(out) in named)


def attach_regrade(ctx, out, rblock, awaiting):
    """A step's items awaiting the regrade (``awaiting_regrade``) and, when there are any, the regrade's command
    (``regrade_cmd``) and its printed form (``regrade``)."""
    out["awaiting_regrade"] = list(awaiting)
    out["regrade_cmd"] = out["regrade"] = None
    if awaiting:
        rc = regrade_cmd(ctx, rblock)
        out["regrade_cmd"] = rc
        out["regrade"] = " ".join(f'"{x}"' if "*" in x else x for x in rc["argv"])


# --------------------------------------------------------------------------------------------------- E3


def e3_steps(ctx, which) -> dict:
    """S1.1 (Y on the subsample draws), S1.2 (Y at HEAD on the replacements), S1.5 (W at HEAD, kept types: each item's
    state reads AV-min's decision at T_fit 1.25 from E3 W's regrade)."""
    step = dict(y="S1.1", repl="S1.2", w="S1.5")[which]
    out = dict(step=step, jobs=[], items=[], waiting=[], awaiting_regrade=[], regrade=None, regrade_cmd=None)
    awaiting = []
    if "sub" not in ctx.klists:
        out["waiting"].append("SUBSAMPLE-H3A.json not given (config subsample)")
        return out
    if ctx.manifest is None:
        out["waiting"].append("no E3 draws manifest yet (config e3_draws; written after the unsealing, H3a 7.7)")
        return out
    for e in ctx.manifest:
        k, ver = e["k"], e["version"]
        if which == "y" and e["role"] == "sub":
            out["jobs"].append(labeller_job(ctx, step, "E3-sub", e["list"], k, e["draw"], e["task_sha256"], ver,
                                            f"e3y-{ver}", f"e3y-{ver}-{kpad(k)}", f"E3 Y {ver} k{k}", e["archetype"]))
        elif which == "repl" and e["role"] == "replacement" and ver in REPLACEMENT_Y:
            out["jobs"].append(labeller_job(ctx, step, "E3-sub", e["list"], k, e["draw"], e["task_sha256"], ver,
                                            f"e3y-{ver}", f"e3y-{ver}-{kpad(k)}", f"E3 Y {ver} k{k} (replacement)",
                                            e["archetype"]))
        elif which == "w" and ver == "head":
            it = dict(k=k, role=e["role"], type=e["type"], kept=e["type"] in ES.KEPT)
            out["items"].append(it)
            if not it["kept"]:
                it.update(state="not a kept type (OD29): no AV-min", finished=None)
                continue
            aj = avmin_job(ctx, step, "E3-sub", e["list"], k, e["draw"], e["task_sha256"], "e3w-head",
                           f"e3w-head-{kpad(k)}", f"E3 W head k{k} ({e['role']})")
            out["jobs"].append(aj)
            st = decided_state(ctx, "E3W", aj, awaiting, f"E3 W head k{k}")
            it.update(avmin_state=aj["meta"]["state"], finished=st == "done",
                      state="finished" if st == "done" else W_STATE.get(st, st))
    if which == "w":
        counts = {}
        for it in out["items"]:
            if it["kept"] and not it["finished"]:
                counts[it["state"]] = counts.get(it["state"], 0) + 1
        out["waiting"] += [f"E3 W at HEAD: {n} {s}" for s, n in sorted(counts.items())]
        attach_regrade(ctx, out, "E3W", awaiting)
    return out


# --------------------------------------------------------------------------------------------------- E4


def e4_queue(decisions, n_accepts=E4_ACCEPTS, within=E4_V1) -> dict:
    """{draw: True (the labeller runs), False (it does not), None (not yet known)} from [(draw, decision or None)]
    in order. A REJECT queues; an ACCEPT within draws 1-``within`` queues when it is certainly among the first
    ``n_accepts`` ACCEPTs (an undecided earlier draw may be one); other outcomes queue nothing."""
    out, known, unknown = {}, 0, 0
    for d, dec in sorted(decisions):
        if dec is None:
            out[d] = None
            unknown += d <= within
            continue
        if dec == "REJECT":
            out[d] = True
        elif dec == "ACCEPT" and d <= within:
            out[d] = True if known + unknown < n_accepts else (False if known >= n_accepts else None)
            known += 1
        else:
            out[d] = False
    return out


def e4_step(ctx, step, lo, hi) -> dict:
    out = dict(step=step, jobs=[], items=[], waiting=[], awaiting_regrade=[], regrade=None, regrade_cmd=None)
    if "E4" not in ctx.klists:
        out["waiting"].append("KLISTS-H3B.json not given (H3b's round, after T_R')")
        return out
    srun, w = read_scope(ctx, "E4")
    if srun is None:
        out["waiting"].append(f"the E4 scope run does not hold: {w}")
        return out
    out["jobs"] += scope_jobs(ctx, step, "E4", srun, w, hi)
    rows = {r["k"]: r for r in w["rows"] if r["eligible"]}
    first = 1 if lo <= E4_V1 else lo  # the ACCEPT rule reads draws 1-60
    items, decisions = {}, []
    for d in range(first, hi + 1):
        it = dict(draw=d, k=None, state="not scoped yet", decision=None)
        items[d] = it
        if d > len(w["draws"]):
            decisions.append((d, None))
            continue
        k = w["draws"][d - 1]
        r = rows[k]
        it.update(k=k, type=r["type"], position=r["position"], archetype=r["archetype"])
        dj = make_job(ctx, step, "draw", f"e4-draw-{kpad(k)}", "avmin", ctx.run("e4-draws"), kpad(k),
                      ["draw", "--block", "E4"] + klist_args(ctx, "E4") + ["--k", k, "--scope-run",
                                                                            ctx.run("e4-scope"), "--run",
                                                                            ctx.run("e4-draws")],
                      f"E4 draw {d}", "draw_job", "E4", k)
        it["draw_state"] = dj["meta"]["state"]
        if d >= lo:
            out["jobs"].append(dj)
        if dj["meta"]["state"] != "done":
            it["state"] = "draw not finished"
            decisions.append((d, None))
            continue
        task_sha = (dj["_rec"]["end"] or {}).get("task_sha256")
        folder = dj["meta"]["job_dir"]
        if not RK.HEX64.fullmatch(str(task_sha)):
            ctx.warnings.append(f"E4 draw {d} (k{k}): its draw record holds no pickle SHA-256; nothing built on it")
            it["state"] = "draw record without a pickle hash"
            decisions.append((d, None))
            continue
        aj = avmin_job(ctx, step, "E4", "E4", k, folder, task_sha, "e4-avmin", f"e4-avmin-{kpad(k)}", f"E4 draw {d}")
        it["avmin_state"] = aj["meta"]["state"]
        if d >= lo:
            out["jobs"].append(aj)
        if aj["meta"]["state"] != "done":
            it["state"] = "AV-min not finished"
            decisions.append((d, None))
            continue
        dec, src = avmin_decision(ctx, "E4", aj)
        it.update(decision=dec, decision_source=src, state="decided" if dec else src, _avmin=aj, _folder=folder,
                  _task=task_sha)
        decisions.append((d, dec))
    queue = e4_queue(decisions, E4_ACCEPTS, E4_V1)
    for d in range(lo, hi + 1):
        it = items[d]
        it["queued"] = queue.get(d)
        if it.get("decision") and it["queued"]:
            aj = it["_avmin"]
            lj = labeller_job(ctx, step, "E4", "E4", it["k"], it["_folder"], it["_task"], "head", "e4-lab",
                              f"e4-lab-{kpad(it['k'])}", f"E4 draw {d} ({it['decision']})", it["archetype"],
                              decision=aj["meta"]["decision_json"])
            out["jobs"].append(lj)
            it["labeller_state"] = lj["meta"]["state"]
        it["finished"] = bool(it.get("decision")) and it["queued"] is not None and (
            not it["queued"] or it.get("labeller_state") == "done")
        if it["finished"]:
            it["state"] = "finished"
        elif it.get("decision") and it["queued"] is None:
            it["state"] = "waits: its rank among the first 10 ACCEPTs depends on an undecided earlier draw"
        elif it.get("decision"):
            it["state"] = "labeller not finished"
        out["items"].append({x: v for x, v in it.items() if not x.startswith("_")})
    out["walk"] = dict(scoped=w["scoped"], n_draws=w["n_draws"], past_gap=w["past_gap"])
    attach_regrade(ctx, out, "E4", [f"E4 draw {i['draw']} k{i['k']}" for i in out["items"] if i["state"] == AWAITING])
    states = {}
    for i in out["items"]:
        if not i["finished"]:
            states[i["state"]] = states.get(i["state"], 0) + 1
    out["waiting"] += [f"E4 draws {lo}-{hi}: {n} {s}" for s, n in sorted(states.items())]
    return out


# --------------------------------------------------------------------------------------------------- E2


def e2_admission(cands, n=E2_N_ADMIT) -> list:
    """[(k, verdict)] in order (True admitted, False rejected, None not known) -> each with ``chosen``: True when it
    is certainly among the first ``n`` admitted, False when certainly not, None while an earlier verdict is open."""
    out, adm, pend = [], 0, 0
    for k, v in cands:
        if v is True:
            chosen = True if adm + pend < n else (False if adm >= n else None)
            adm += 1
        elif v is None:
            chosen = None if adm < n else False
            pend += 1
        else:
            chosen = False
        out.append(dict(k=k, verdict=v, chosen=chosen))
    return out


DRAW_TAIL = re.compile(r"/a(\d{3})/(clean|mut)$")


def e2_draws_of(job) -> dict:
    """{variant: draw entry} of a finished E2 draw job, from its run record's end line (research/e2_reported.py
    draws_made). Each entry's ``folder`` is rebuilt from the job folder as mutation_draw writes it
    (<job>/draw/F3_G-ind/k<k, four digits>/a<attempt>/<variant>), case kept: the record's own paths are normalised
    (lower case on Windows), and e2_census.py matches the layout's case."""
    out = {}
    k = job["meta"]["k"]
    for ent in ((job["_rec"].get("end") or {}).get("draws") or []):
        m = DRAW_TAIL.search(str((ent or {}).get("path", "")).replace("\\", "/"))
        if not isinstance(ent, dict) or ent.get("variant") not in ("clean", "mut") or m is None:
            continue
        folder = f"{job['meta']['job_dir']}/draw/F3_G-ind/k{k:04d}/a{m.group(1)}/{ent['variant']}"
        out[ent["variant"]] = dict(ent, folder=folder, attempt=int(m.group(1)))
    return out


def e2_unit_why(m, op) -> list:
    """Why the mutated draw of a finished E2 draw job is not an E2 unit (empty: it is one). The E2 analysis's rule
    (paper/h3b/e2_analysis.py, collect: a unit is ok only if the record applied the operator, the pickle exists, and
    mutation.json lists nothing as infeasible or not applicable), read from the run record's draws entry
    (e2_reported.draws_made: the operators of the record's entries, which generators.mutation always marks applied;
    the mutated pickle's SHA-256, None when there is no pickle; the keys of mutation.json's infeasible and
    not_applicable records)."""
    if not m:
        return ["the record lists no mutated draw"]
    why = ([f"infeasible ({x})" for x in m.get("infeasible") or []]
           + [f"not applicable ({x})" for x in m.get("not_applicable") or []])
    if m.get("mutation_json"):
        why.append(f"mutation.json {m['mutation_json']}")
    if op not in (m.get("applied") or []):
        why.append(f"{op} not applied")
    if not RK.HEX64.fullmatch(str(m.get("task.pkl"))):
        why.append("no mutated pickle")
    return why


def e2_draw_job(ctx, step, k, op, dose) -> dict:
    base = f"e2-{op.lower()}-{dose_label(dose)}"
    return make_job(ctx, step, "e2draw", f"e2-draw-{op.lower()}-{dose_label(dose)}-{kpad(k)}", "mutation",
                    ctx.run(base), kpad(k), ["--block", "E2-M1"] + klist_args(ctx, "E2-M1") +
                    ["--k", k, "--op", f"{op}:{dose:g}", "--run", ctx.run(base), "--job", kpad(k)],
                    f"E2 k{k} {op} at {dose:g} Hz", "e2draw", "E2-M1", k, extra=dict(op=op, dose=dose))


def e2_downstream(ctx, step, k, ent, tag, variant) -> list:
    """AV-min, the labeller and the diff baseline on one E2 draw folder (a mutated draw, or the clean twin)."""
    path, sha = ent["folder"], ent.get("task.pkl")
    if not RK.HEX64.fullmatch(str(sha)):
        ctx.warnings.append(f"E2 k{k} {tag}: its draw record holds no pickle SHA-256; nothing built on it")
        return []
    item = f"E2 k{k} {tag}"
    job = f"{kpad(k)}.{variant}"
    return [avmin_job(ctx, step, "E2-M1", "E2-M1", k, path, sha, f"e2-avmin-{tag}", f"e2-avmin-{tag}-{kpad(k)}",
                      item, variant=variant),
            labeller_job(ctx, step, "E2-M1", "E2-M1", k, path, sha, "head", f"e2-lab-{tag}",
                         f"e2-lab-{tag}-{kpad(k)}", item, "train"),
            make_job(ctx, step, "census", f"e2-diff-{tag}-{kpad(k)}", "mutation", ctx.run(f"e2-diff-{tag}"), job,
                     ["--block", "E2-M1"] + klist_args(ctx, "E2-M1") +
                     ["--k", k, "--draw", path, "--task-sha256", sha, "--run", ctx.run(f"e2-diff-{tag}"),
                      "--job", job], item, "census", "E2-M1", k)]


def e2_screen_job(ctx, step, k, ent, tag, variant, op=None, dose=None):
    """The screen (research/e2_screen.py) of one E2 draw folder, run ``e2-screen-<tag>``, job ``k<k>.<variant>``; once
    it has finished, its verdict line joins ``ctx.screens``. None when the draw record holds no pickle hash."""
    path, sha = ent["folder"], ent.get("task.pkl")
    if not RK.HEX64.fullmatch(str(sha)):
        return None  # the caller warns
    run, job = ctx.run(f"e2-screen-{tag}"), f"{kpad(k)}.{variant}"
    j = make_job(ctx, step, "screen", f"e2-screen-{tag}-{kpad(k)}", "mutation", run, job,
                 ["--block", "E2-M1"] + klist_args(ctx, "E2-M1") +
                 ["--k", k, "--draw", path, "--task-sha256", sha, "--run", run, "--job", job],
                 f"E2 k{k} {tag} screen", "screen_job", "E2-M1", k, extra=dict(variant=variant, op=op, dose=dose))
    ctx.add_screen_line(j, variant, op, dose, sha)
    return j


def e2_verdict(ctx, ref, mode):
    """A candidate's admission from its reference draw (M1 at 2 Hz): False when the draw found no clean attempt;
    with mode "screen" the clean twin's screen verdict (None while there is none); with "none" True once drawn."""
    if ref["meta"]["state"] != "done":
        return None
    cl = e2_draws_of(ref).get("clean")
    if cl is None:
        return False
    if mode == "none":
        return True
    return ctx.screen(ref["meta"]["k"], "clean", task_sha256=cl.get("task.pkl"))


def e2_step(ctx, step, doses, clean=True) -> dict:
    """E2 at ``doses``. Stage 1 (``clean``): the candidates' draws, the screens of their clean twins and the admission
    walk; on each admitted draw the screens of the mutated draws (``E2_SCREEN_OPS``), then AV-min, the labeller and the
    diff baseline on the clean twin and on each applicable mutated draw (an E2 unit: e2_unit_why; any other is listed in
    its item's ``infeasible`` and left out of its dose's completeness). Stage 2: the third dose on the admitted draws
    only. In the step's jobs the draws come first, then the screens, then the rest. AV-min's jobs count as done once
    their decisions at T_fit 1.25 are known (E2's regrade)."""
    out = dict(step=step, jobs=[], items=[], waiting=[], doses={}, awaiting_regrade=[], regrade=None, regrade_cmd=None)
    awaiting = []
    if "E2-M1" not in ctx.klists:
        out["waiting"].append("KLISTS-H3B.json not given (H3b's round, after T_R')")
        return out
    srun, w = read_scope(ctx, "E2-M1")
    if srun is None:
        out["waiting"].append(f"the E2 scope run does not hold: {w}")
        return out
    draw_jobs, scr_jobs, down_jobs = [], [], []
    if clean:
        draw_jobs += scope_jobs(ctx, step, "E2-M1", srun, w, E2_N_ADMIT + E2_SPARE)
    mode = ctx.cfg.get("e2_admission", "screen")
    ref = {k: e2_draw_job(ctx, step, k, *E2_REF) for k in w["draws"]}
    cscr = {}  # the clean twins' screens, built before the walk reads their verdicts
    for k in w["draws"]:
        cl = e2_draws_of(ref[k]).get("clean") if ref[k]["meta"]["state"] == "done" else None
        if cl is not None:
            cscr[k] = e2_screen_job(ctx, step, k, cl, "clean", "clean")
            if cscr[k] is None and mode == "screen":
                ctx.warnings.append(f"E2 k{k} clean: its draw record holds no pickle SHA-256; no screen built on it")
    adm = e2_admission([(k, e2_verdict(ctx, ref[k], mode)) for k in w["draws"]], E2_N_ADMIT)
    open_drawn = 0  # candidates drawn and not rejected
    for a in adm:
        k = a["k"]
        it = dict(k=k, verdict=a["verdict"], chosen=a["chosen"], doses={})
        out["items"].append(it)
        if a["verdict"] is False:
            it["state"] = "rejected: " + ("no clean draw" if not e2_draws_of(ref[k]).get("clean") else "its screen")
            if clean:
                draw_jobs.append(ref[k])
                if cscr.get(k):
                    scr_jobs.append(cscr[k])
            continue
        if a["chosen"] is False:
            it["state"] = "not needed: six draws were admitted before it"
            continue
        if clean:
            if open_drawn >= E2_N_ADMIT + E2_SPARE:
                it["state"] = "not drawn yet: beyond the candidates drawn now"
                continue
            open_drawn += 1
        elif a["chosen"] is not True:
            it["state"] = "not admitted (yet)"
            continue
        runs = {(op, d): ref[k] if (op, d) == E2_REF else e2_draw_job(ctx, step, k, op, d)
                for d in doses for op in E2_OPS}
        draw_jobs += list(runs.values())
        if clean and cscr.get(k) and (mode == "screen" or a["chosen"] is True):
            scr_jobs.append(cscr[k])  # admission needs it; with "none", a measurement of the admitted draws
        cleans = {e2_draws_of(j).get("clean", {}).get("task.pkl") for j in runs.values()
                  if j["meta"]["state"] == "done"} - {None}
        if len(cleans) > 1:
            ctx.warnings.append(f"E2 k{k}: its runs drew different clean pickles {sorted(cleans)}")
        if a["chosen"] is not True:
            it["state"] = ("waiting for its screen" if a["verdict"] is None
                           else "admitted; its rank waits for an earlier screen")
            continue
        it["state"] = "admitted"
        if clean:
            rc = e2_draws_of(ref[k]).get("clean")
            if cscr.get(k):
                it.setdefault("clean", {})["screen"] = cscr[k]["meta"]["state"]
            for j in e2_downstream(ctx, step, k, rc, "clean", "clean"):
                down_jobs.append(j)
                it.setdefault("clean", {})[j["meta"]["kind"]] = decided_state(ctx, "E2", j, awaiting,
                                                                              f"E2 k{k} clean twin")
            if not it.get("clean"):
                it["clean"] = dict(jobs="not built: the draw record holds no pickle hash")
        for (op, d), j in runs.items():
            ds = it["doses"].setdefault(f"{d:g}", {})
            if j["meta"]["state"] != "done":
                ds[op] = "draw not finished"
                continue
            m = e2_draws_of(j).get("mut")
            why = e2_unit_why(m, op)
            if why:  # not an E2 unit: nothing built on it, not counted
                if why == ["no mutated pickle"]:
                    ctx.warnings.append(f"E2 k{k} {op} at {d:g} Hz: the record applied {op} and lists nothing "
                                        "infeasible, but names no mutated pickle; listed as infeasible")
                ds[op] = "infeasible (recorded, not counted): " + "; ".join(why)
                it.setdefault("infeasible", []).append(dict(op=op, dose=d, why="; ".join(why)))
                continue
            tag = f"{op.lower()}-{dose_label(d)}"
            st = {}
            if op in E2_SCREEN_OPS:
                sj = e2_screen_job(ctx, step, k, m, tag, "mut", op, d)
                scr_jobs.append(sj)
                st["screen"] = sj["meta"]["state"]
            for dj in e2_downstream(ctx, step, k, m, tag, "mut"):
                down_jobs.append(dj)
                st[dj["meta"]["kind"]] = decided_state(ctx, "E2", dj, awaiting, f"E2 k{k} {op} {d:g} Hz")
            ds[op] = st
    out["jobs"] = draw_jobs + scr_jobs + down_jobs
    chosen = [i for i in out["items"] if i["chosen"] is True]

    def miss(label, kind, v):  # a job state, or why a finished AV-min job does not count yet
        return f"{label} {kind}" + ("" if v in JOB_STATES else f" ({v})")

    for d in doses:
        missing = [] if len(chosen) == E2_N_ADMIT else [f"admission: {len(chosen)} of {E2_N_ADMIT} draws known"]
        for i in chosen:
            if clean:
                missing += [miss(f"k{i['k']} clean twin", kind, v) for kind, v in (i.get("clean") or {}).items()
                            if v != "done"]
            for op in E2_OPS:
                s = i["doses"].get(f"{d:g}", {}).get(op)
                if isinstance(s, dict):
                    missing += [miss(f"k{i['k']} {op} {d:g} Hz", kind, v) for kind, v in s.items() if v != "done"]
                elif s is None or not s.startswith("infeasible"):
                    missing.append(f"k{i['k']} {op} {d:g} Hz: {s or 'nothing yet'}")
        out["doses"][f"{d:g}"] = dict(complete=not missing, missing=missing)
    out["walk"] = dict(scoped=w["scoped"], candidates=w["n_draws"], admission=mode,
                       admitted=[i["k"] for i in chosen], screened_ops=list(E2_SCREEN_OPS),
                       infeasible=sum(len(i.get("infeasible", [])) for i in out["items"]))
    if mode == "screen" and any(i.get("state") == "waiting for its screen" for i in out["items"]):
        out["waiting"].append("screens of clean twins (research/e2_screen.py jobs, run e2-screen-clean)")
    if len(chosen) < E2_N_ADMIT and w["n_draws"] == 0:
        out["waiting"].append("the E2 scope pass")
    held = {}
    for i in out["items"]:
        for u in [i.get("clean") or {}] + [s for dd in i["doses"].values() for s in dd.values() if isinstance(s, dict)]:
            v = u.get("avmin")
            if v is not None and v not in JOB_STATES:
                held[v] = held.get(v, 0) + 1
    out["waiting"] += [f"E2 AV-min jobs: {n} {s}" for s, n in sorted(held.items())]
    attach_regrade(ctx, out, "E2", awaiting)
    return out


# --------------------------------------------------------------------------------------------- the build


def not_buildable(step, name, why) -> dict:
    return dict(step=step, jobs=[], items=[], waiting=[f"not buildable: {why}"])


def build(ctx) -> dict:
    s1 = [e3_steps(ctx, "y"), e3_steps(ctx, "repl"), e2_step(ctx, "S1.3", E2_DOSES, clean=True),
          e4_step(ctx, "S1.4", 1, E4_V1), e3_steps(ctx, "w")]
    s2 = [not_buildable("S2.1", "E2f", "no code yet (re-plan item 2: the start of stage 2)"),
          e4_step(ctx, "S2.2", E4_V1 + 1, E4_ALL),
          not_buildable("S2.3", "E3 W at 0bc65c2", "avmin_reported.py refuses 0bc65c2 (re-plan item 5)"),
          e2_step(ctx, "S2.4", (E2_DOSE_S2,), clean=False),
          not_buildable("S2.5", "M8", "no M8 labeller package; the wrappers refuse E2-M8 (re-plan item 1)")]
    seen = {}
    for stage, steps in (("stage 1", s1), ("stage 2", s2)):
        for s in steps:
            kept = []
            for j in s["jobs"]:
                key = (j["meta"]["area"], j["meta"]["run"], j["meta"]["job"])
                if key in seen:  # a job is in one list only (stage 1's when both build it)
                    if seen[key] != j["name"]:
                        raise RuntimeError(f"two names for one job {key}: {seen[key]}, {j['name']}")
                    continue
                if not NAME_RE.match(j["name"]):
                    raise RuntimeError(f"job name {j['name']!r} is not a courtesy_run name")
                seen[key] = j["name"]
                kept.append(j)
            s["jobs"] = kept
            s["stage"] = stage
    names = [j["name"].lower() for s in s1 + s2 for j in s["jobs"]]
    if len(names) != len(set(names)):
        raise RuntimeError("two jobs share a name")
    return dict(stage1=s1, stage2=s2)


def runner_list(steps) -> list:
    """The runner's list: the jobs not finished; the cheap kinds first, then the rest, each in step order."""
    todo = [j for s in steps for j in s["jobs"] if j["meta"]["state"] != "done"]
    prep = [j for j in todo if j["meta"]["kind"] in PREP]
    rest = [j for j in todo if j["meta"]["kind"] not in PREP]
    return [dict(name=j["name"], cmd=j["cmd"], env=j["env"]) for j in prep + rest]


def meta_of(ctx, steps, stage) -> dict:
    return dict(schema=META_SCHEMA, stage=stage, built=RK.utc(), at=None if ctx.at is None else iso(ctx.at),
                config=dict(path=ctx.cfg["_path"], sha256=ctx.cfg["_sha256"], campaign=ctx.c), inputs=ctx.inputs,
                checkout=ctx.checkout, builder=dict(file=RK.norm(__file__), sha256=RK.sha256_file(__file__)),
                git=RK.git_state(REPO, ["research"]), notes=ctx.notes, warnings=sorted(set(ctx.warnings)),
                steps=[dict(step=s["step"], waiting=s["waiting"], items=s.get("items", []), regrade=s.get("regrade"),
                            regrade_cmd=s.get("regrade_cmd"), awaiting_regrade=s.get("awaiting_regrade", []),
                            walk=s.get("walk"), doses=s.get("doses"),
                            jobs=[dict(name=j["name"], **j["meta"]) for j in s["jobs"]]) for s in steps])


def write_json(path, obj):
    tmp = f"{path}.{os.getpid()}.tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(obj, fh, indent=1, default=str)
    os.replace(tmp, path)


def jobs_cmd(a, st) -> int:
    cfg = load_config(a.config)
    ctx = Ctx(cfg, st)
    if os.path.exists(a.out) and not os.path.isdir(a.out):
        refuse(f"--out {a.out} is a file")
    os.makedirs(a.out, exist_ok=True)
    b = build(ctx)
    for stage, steps in (("stage1", b["stage1"]), ("stage2", b["stage2"])):
        lst = runner_list(steps)
        write_json(os.path.join(a.out, f"{stage}-jobs.json"), lst)
        write_json(os.path.join(a.out, f"{stage}-jobs.meta.json"), meta_of(ctx, steps, stage))
        print(f"{stage}: {len(lst)} jobs to run ({sum(len(s['jobs']) for s in steps)} built, "
              f"{sum(j['meta']['state'] == 'done' for s in steps for j in s['jobs'])} finished)")
        for s in steps:
            for wt in s["waiting"]:
                print(f"  {s['step']} waits: {wt}")
            if s.get("regrade"):
                print(f"  {s['step']} needs the regrade at T_fit {T_FIT} (then run jobs again):\n    {s['regrade']}")
                if not s["regrade_cmd"]["configured"]:
                    print(f"  warning: config regrade does not name {s['regrade_cmd']['out']}, the file this regrade "
                          "writes: the builder would never read it")
    for wn in sorted(set(ctx.warnings)):
        print(f"warning: {wn}")
    if not runner_list(b["stage1"]):
        print("stage 1: nothing to run now (stage1-jobs.json is an empty list; the runner refuses it)")
    return RK.EXIT_OK


# ============================================================================================== the counter


def runner_cpu(outs) -> dict:
    """{job name: DONE.json} from the courtesy runner's output folders (the last one wins)."""
    got = {}
    for o in outs or ():
        if not os.path.isdir(o):
            continue
        for name in os.listdir(o):
            p = os.path.join(o, name, "DONE.json")
            if os.path.isfile(p):
                try:
                    with open(p, encoding="utf-8") as fh:
                        got[name] = json.load(fh)
                except (OSError, ValueError):
                    pass
    return got


def count(ctx, outs) -> dict:
    b = build(ctx)
    done = runner_cpu(outs)
    plan = {step: block_cost(lines) for step, _, lines in STAGE1 + STAGE2}
    steps = []
    for s in b["stage1"] + b["stage2"]:
        js = s["jobs"]
        cpu = sum((done.get(j["name"]) or {}).get("cpu_s") or 0.0 for j in js) / 3600.0
        steps.append(dict(step=s["step"], stage=s["stage"], built=len(js),
                          done=sum(j["meta"]["state"] == "done" for j in js),
                          failed=sum(j["meta"]["state"] == "failed" for j in js),
                          started=sum(j["meta"]["state"] == "started" for j in js),
                          waiting=s["waiting"], cpu_h=cpu, model=plan[s["step"]],
                          model_done_central_h=sum(j["meta"]["cost_s"] for j in js
                                                   if j["meta"]["state"] == "done") / 3600.0))
    e4 = next(s for s in b["stage1"] if s["step"] == "S1.4")
    e2 = next(s for s in b["stage1"] if s["step"] == "S1.3")
    n_e4 = sum(1 for i in e4.get("items", []) if i.get("finished"))
    doses = e2.get("doses") or {}
    n_e2 = sum(1 for d in doses.values() if d["complete"])
    at = ctx.at or dt.datetime.now(dt.UTC)
    move = n_e4 < E4_V1 or n_e2 < len(E2_DOSES)
    if at >= utc(CUTOFF):
        verdict = (f"read at {iso(at)}, at or after {CUTOFF}: the cut-off "
                   + (f"moves to {CUTOFF_SLIP}" if move else f"stays at {CUTOFF}"))
    else:
        verdict = (f"read at {iso(at)}, before {CUTOFF}: if this were the decision time, the cut-off would "
                   + (f"move to {CUTOFF_SLIP}" if move else f"stay at {CUTOFF}"))
    w = window(ctx.cfg.get("t_r_prime", T_R_PRIME))
    elapsed = max(0.0, (at - utc(w["t_r_prime"])).total_seconds() / 86400.0)
    return dict(at=iso(at), window=w, elapsed_days=elapsed, steps=steps,
                slip=dict(rule="OD27", e4_finished=n_e4, e4_needed=E4_V1, e2_doses_complete=n_e2,
                          e2_doses_needed=len(E2_DOSES), doses=doses, moves=move, verdict=verdict),
                e4_items=e4.get("items", []), warnings=sorted(set(ctx.warnings)), notes=ctx.notes)


def count_md(c) -> str:
    w = c["window"]
    L = [f"# H3b stage 1: progress at {c['at']}", "",
         f"T_R' {w['t_r_prime']}; cut-off {w['cutoff']}; {c['elapsed_days']:.2f} of {w['days']:.2f} days elapsed.",
         "", "| Step | Built | Finished | Failed | Started | CPU-h used (runner) | model of finished (central) | "
             "block model low / central / high | waiting |", "|---|---|---|---|---|---|---|---|---|"]
    for s in c["steps"]:
        m = s["model"]
        L.append(f"| {s['step']} | {s['built']} | {s['done']} | {s['failed']} | {s['started']} | {s['cpu_h']:.2f} | "
                 f"{s['model_done_central_h']:.2f} | {m['low']:.1f} / {m['central']:.1f} / {m['high']:.1f} | "
                 f"{'; '.join(s['waiting']) or '-'} |")
    sl = c["slip"]
    L += ["", f"**Slip rule (OD27):** E4 items finished {sl['e4_finished']} of {sl['e4_needed']}; E2 doses with every "
              f"job finished {sl['e2_doses_complete']} of {sl['e2_doses_needed']}.", "", sl["verdict"] + ".", ""]
    for d, v in sl["doses"].items():
        L.append(f"- {d} Hz: {'complete' if v['complete'] else 'missing ' + '; '.join(v['missing'][:12])}"
                 + (" ..." if len(v["missing"]) > 12 else ""))
    for wn in c["warnings"]:
        L.append(f"- warning: {wn}")
    return "\n".join(L) + "\n"


# ============================================================================================ the command line


def main(argv=None, _test=None) -> int:
    """``_test`` (tests only; never on a command line): reported_k's test switch, dict(block=[lo, hi] inside
    14000-14999, data_root=<outside D:/worldparts-data>)."""
    argv = sys.argv[1:] if argv is None else [str(x) for x in argv]
    st = RK.settings(_test)
    ap = argparse.ArgumentParser(prog="h3b_stage1.py", description=__doc__, allow_abbrev=False,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    p = sp.add_parser("plan")
    p.add_argument("--t-r-prime", default=T_R_PRIME)
    p.add_argument("--json", default=None)
    sp.add_parser("template")
    p = sp.add_parser("jobs")
    p.add_argument("--config", required=True)
    p.add_argument("--out", required=True)
    p = sp.add_parser("count")
    p.add_argument("--config", required=True)
    p.add_argument("--runner-out", action="append", default=[])
    p.add_argument("--at", default=None)
    p.add_argument("--json", default=None)
    try:
        a = ap.parse_args(argv)
    except SystemExit as e:
        return RK.EXIT_REFUSED if e.code else 0
    try:
        if a.cmd == "plan":
            pt = plan_table(a.t_r_prime)
            print(plan_md(pt))
            if a.json:
                write_json(a.json, pt)
            return RK.EXIT_OK
        if a.cmd == "template":
            print(json.dumps(template(), indent=1))
            return RK.EXIT_OK
        if a.cmd == "jobs":
            return jobs_cmd(a, st)
        cfg = load_config(a.config)
        ctx = Ctx(cfg, st, at=utc(a.at) if a.at else None)
        c = count(ctx, a.runner_out)
        print(count_md(c))
        if a.json:
            write_json(a.json, c)
        return RK.EXIT_OK
    except RK.Refused as e:
        print(f"refused: {e}", file=sys.stderr, flush=True)
        return RK.EXIT_REFUSED


if __name__ == "__main__":
    sys.exit(main())
