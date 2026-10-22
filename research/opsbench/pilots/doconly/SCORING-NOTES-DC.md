# Scoring notes: documented-only stage DC

**Written 2026-10-15, before any stage-DC output existed.**
- No DC run had been made, so the writer had no DC output to see.
- **What the writer read:**
  - the frozen predictions (`../LABELLER-DOCONLY-PREDICTIONS-2026-10-15.md`, frozen c9cb216, with addenda 1–6): §1 (the DC rows), §2, §3, §6, §7 and §9;
  - the design (`../DOCONLY-DESIGN-2026-10-15.md`): §2.4 (A(b), A(c)), §3.5 (records, certificates, imports, code change 8), §4.3, and Defaults 13, 26 and 27;
  - stage DB's scorer, cells and notes, and stage DA's scorer; stage DB's results file and the DA and DB score files;
  - the labeller that runs DC, the frozen package `D:/worldparts-data/labeller/pkg/e42b29f80a85/` (`labeller.py`, `labeller_documented.json`), and LABELLER.md §7.14–7.16;
  - opsim's `hydraulics.py` at `src-d877b26`, for how a pipe_scaling fault sets roughness.
- **Records read for their format only** (none is a DC output):
  - the stage-DB record of D1 (A(a)) and its certificates;
  - the smoke records `doconly-smoke-20261015-b-exact` and `-b-widest` and their certificates (old code, k12003, not findings);
  - the stage-B and stage-C records, for the label keys of a HEAD train and station (scored and public);
  - stage DA's step-0 `recheck.jsonl`, for the expected import lists (which certificates each draw has, and their step-0 membership, already in the DA results).
- **The files:**
  - the scorer is `score_doconly_dc.py`;
  - its cells are `cells-DC.json`, transcribed from the predictions §1 and §7;
  - it loads `score_doconly_db.py` by file path, and that file loads `score_doconly.py`. Neither file is changed. The DC scorer uses these DB helpers: `get`, `has`, `shown`, `num`, `void`, `row_of`, `tally`, `fmt_tally`, `fmt_verify`, `load_record`, `read_run_json`, `argv_values`, `overrides_match`, `written_certificates`, `verify_index`, `cert_index`, `backers`, `backer_flags`, `load_defects`, `apply_defects`, `cc10`, `step0_entries`, `run_folder_of` and `import_facts`.
  - It sets `sys.dont_write_bytecode`, so it writes no `__pycache__` beside the frozen scorers. It writes nothing but `--json-out`.
- **Self-test:** `python -I score_doconly_dc.py --self-test` passes 94 of 94 checks. It also passes from the built-in skeleton (no smoke record) and from the A(b) smoke record. (It passed 78 of 78 before the checks of the last section were applied.)

## Inputs

```
python -I score_doconly_dc.py --cells cells-DC.json
    --run k10022=<run folder> --run k13064=<run folder> --run d1=<run folder>
    --verify-json <separate --verify stdout> [...]
    --step0 D:/worldparts-data/labeller/runs/doconly-20261015-DA-step0-head D:/worldparts-data/labeller/runs/doconly-20261015-DA-step0-0bc
    --da-score D:/worldparts-data/labeller/runs/doconly-20261015-DA-score.json
    --db-score D:/worldparts-data/labeller/runs/doconly-20261015-DB-score.json
    [--defects FILE] [--stage-not-run d1] [--json-out FILE]
```

- **`--run NAME=FOLDER`:** one record folder per run (section 1: each run is its own folder). The scorer reads three things there: `records.jsonl` (the line whose `draw.id` is the run's), `run.json` (its argv) and every `*.json` under `certs/`. A path to `records.jsonl` is accepted too.
- **`--verify-json`:** the stdout of `labeller.py --verify <every certificate a DC run wrote>`, run in a separate process from the frozen package. One file per source root is fine, since they are merged.
- **`--stage-not-run NAME`:** the run was not run or was stopped. The D1 run runs last and may be cut. Its cells are then void, "stage not run". When `--run NAME=FOLDER` is given too, the folder's record is not read, but every certificate under `FOLDER/certs` is checked by CC-10 (and by CC-13 on an A(c) run): a stopped run may have written certificates before it was stopped (judgment 19). Give the separate `--verify` output of those certificates with `--verify-json`.
- **Missing inputs** are listed under "Inputs missing or noted", with the run's name: a `--run` not given, a record file missing, no line of the draw, and `--verify-json`, `--step0`, `--da-score` or `--db-score` not given. The quantities that depend on them are void or "not evaluated", each with its reason. Nothing is dropped silently.

## The runs (cells-DC.json `runs`; predictions §1, the two DC rows)

| Run | Draw id (the line is found by it, else by the frozen draw path) | Overrides (hard) | Budget (hard) | `--stage1-also` (hard) | Bands (hard: faults on the record, grids on the command line) | `band_role` / `open_rows` (soft) | Source (soft) |
|---|---|---|---|---|---|---|---|
| `k10022` | `head/pilot/k10022/clean` | dol_band 0.5, open_rows widest, slip iec | 15 | `pipe_scaling` | none | absence / widest | d877b26 |
| `k13064` | `head/avmin-calib/k13064` | the same | 15 | none | none | absence / widest | d877b26 |
| `d1` | `0bc65c2/dev/ops-f3-002/a000` | dol_band 0.5, open_rows exact, slip print | 30 | none | the DB bands (trim 0–9, air 0–6, step 0.25) | comparison / exact | 0bc65c2 |

- The `band_role` values come from the labeller's `band_role()`. A(c) at 0.5 Hz with IEC slip is the file's absence reading. A(b) at 0.5 Hz with print slip is neither reading, so it is "comparison".
- The record's `open_rows` is the override's word ("widest", "exact"). It is "A(a)" only when not overridden (`documented_fam`).

## What each cell reads (predictions §2 and §7)

All paths are keys into the run's record line. `S` stands for `settings.documented`.

| Cell | Run | Conf. | Kind | Read | Hit when |
|---|---|---|---|---|---|
| PD-8.1 | k10022 | 0.7 | not interior, three margins | for each m in power_0.10, ln3, ln10: the gate `S.readings.primary.cls[m]`; the label `S.labels["primary/<m>:hi"]` (fallback `S.threshold.readings.primary.labels["<m>:hi"].label`); its reason `S.threshold.readings.primary.labels["<m>:hi"].reason` | no margin's label is `interior` |
| PD-8.2 | k10022 | 0.6 | class | `S.readings.main.cls["power_0.10"]`; `S.class["power_0.10"]` printed beside it | the class is `absorbed` (Ab) |
| PD-9 | k13064 | 0.55 | not interior, three margins | as PD-8.1 | no margin's label is `interior` |
| PD-10.1 | d1 | 0.5 | class | `S.readings.main.cls["ln10"]`; `S.class["ln10"]` printed beside it | the class is `non_identifiable` (NI) |
| PD-10.2 | d1 | 0.25 | interior label | the gate `S.readings.primary.cls["power_0.10"]`; the label `S.labels["primary/power_0.10:hi"]` (same fallback); its reason; `S.documented.label_dependence["primary/power_0.10:hi"]` printed beside it | the label is `interior` |
| PD-13 | none (no stage: §8 counts it apart from DC) | 0.8 | — | nothing | never: void, "not in the run set" |

**Printed beside each run:**
- main's, primary's and the record's classes at the three margins;
- primary's hi label and reason at each margin;
- for each label read, the certificates whose `backs_labels` name it, each with its separate-verify result (passed, FAILED, or not in the output). These are facts for checklist item 1.

Flags from the backers (one failed, one missing from the verify output, or none for a recorded label other than `undecided`) never change an outcome (DB judgment 15).

**The outcome of each case** (§2 items 3–6 and 9):

| Case | PD-8.1, PD-9 (not interior, several margins) | PD-10.2 (interior label) | PD-8.2, PD-10.1 (class) |
|---|---|---|---|
| A margin's label is `interior` | miss (any interior margin) | hit | — |
| Another label, or `undecided` for a reason other than `budget` | that margin is not interior | miss | — |
| The reading's class at the margin is not exactly `non_identifiable`, so there is no hi label (item 3's first departure) | that margin is not interior | miss | — |
| Every margin not interior | hit | — | — |
| `undecided` with reason `budget`, no margin interior | void (budget) | void (budget) | — |
| `undecided` with no recorded reason, the class missing, or the class NI with no label recorded, and no margin interior | void (not computed) | void (not computed) | — |
| A `void` label or class in the record (a certificate behind it failed its in-process verification), no margin interior | void (defect) | void (defect) | void (defect) |
| The class equals the predicted class | — | — | hit |
| Another class (NIt is not NI) | — | — | miss |
| The class missing | — | — | void (not computed) |
| A setup defect of the run (below) | void (defect) | void (defect) | void (defect) |
| No record, a run not given, or `--stage-not-run` | void (stage not run) | the same | the same |
| Only `records.partial.json`, or no line of the draw (neither its draw id nor the frozen draw path) | void (run failed to finish) | the same | the same |
| Listed in `--defects` (checklist §3) | void (defect), the underlying outcome kept | the same | the same |

## Setup checks of each run

**Which source decides.** The record decides every setup quantity it carries, since the process that wrote the scored line wrote it. The command line decides only what the record lacks. The command line is run.json's **last** launch: the labeller appends one `argv` line (then one `documented` line) per launch, and the last launch pairs with the last record line, the one scored. It is read as the labeller's argparse reads it (`norm_argv`): `--flag=value` is split at the first `=`, and an unambiguous prefix of a long option (`--budg`) is resolved, since `allow_abbrev` is on. Earlier launches are listed as facts, with what differs from the last, under a flag. When run.json holds more launches than the record file holds lines, the flag says that the pairing is by order only (log.txt's `record written` lines settle it).

**Hard checks.** A failure voids every cell of that run as a defect (§2 item 9). They are:
- `S` exists.
- Both `documented.overrides` and `S.documented.overrides` equal the run's frozen overrides, with no other key.
- `sub_minimum.on` is true.
- The isolation audit is not false, at top level or in `S`.
- **The budget.** The record's `S.bounded_by` line `budget <x> CPU-min` (written by `decide` from `--budget`) must equal the frozen value. Only when the record has no such line does the command line's `--budget` decide (the labeller's default 30 when the flag is absent). A command line that differs from the record's line is a flag.
- **`--stage1-also`.** `sub_minimum.stage1_also` must equal the frozen row: `pipe_scaling` for k10022, none for k13064 and D1. Only when the record has no such field does the command line decide. A command line that differs from the record is a flag.
- **The bands.** The record's `S.band` faults (one entry per spec, `run.band(spec)`) must equal the frozen ones: the two DB bands for D1, none for the A(c) runs. A run with no `--band` records no `band` key. The record does not carry the grids (lo, hi, step), so these come from the command line, parsed as `parse_band_specs` does (floats; a spec without a prefix applies to every setting run, `bands_for`). A frozen fault whose grid on the command line differs is a hard defect. A frozen fault missing from the command line, an extra fault, a spec for another setting (inert here) and a malformed spec (the labeller refuses it at start-up) are flags, since the record's faults decide which bands ran.

**Soft checks.** These are flagged for the checklist and void nothing:
- the label names c9cb216;
- `band_role` and `open_rows` as in the table above;
- the last launch's `--setting documented`, `--sub-minimum on` and `--doc-override`s (compared as parsed values); no run.json at all is flagged too;
- the draw locator is the frozen draw's path;
- the record's draw id is not the frozen one (the line was then found by the frozen draw path; judgment 18);
- command-line values that differ from the record's budget, `--stage1-also` or bands, and earlier launches in run.json;
- `labeller.source.version`, and the code sha256 against the package e42b29f80a85 (the DC run-setup addendum names the package);
- a band that was not computed;
- an `out_of_scope` or `void` class;
- stage 1f not fitted for `--stage1-also`;
- a record file that also holds other draws' lines, or two runs given the same folder (each run is its own folder, so CC-10 and CC-13 would mix runs).

**Missing or duplicate records:** as in DB. Several lines of the draw: the last is scored, and this is noted. Unreadable lines are listed.

## Construction checks (pass or fail, never hits)

| Check | Reads | Passes when |
|---|---|---|
| CC-9 | the D1 run's `S.documented.w_star_outside.rows` | all three are listed: the band (a row `check: f_dol_in_band`); the hidden leaves (a row `check: hidden_in_box` with a non-empty `leaves` list); and the shape terms (a row `check: <unit>.in_box` whose `asbuilt` has `s_h` or `s_l` outside the exact box [0, 10⁻⁹], with the code's tolerance 10⁻¹²) |
| CC-10 | per run, the union of `S.certificates` and every `*.json` under `<run>/certs/`, against `--verify-json` (DB's `cc10`) | every certificate of every run that ran appears in the separate verify output, and every appearance has `ok` true |
| CC-13 | per A(c) run, every certificate world written (the same union) and every import with status `imported` (its source certificate file): `world_delta.leaves` | every main-pipe roughness ratio of every such world is below 8 |

**Details of each check:**
- **CC-9:**
  - "Not evaluated" when the D1 run did not run, or when its overrides are not `open_rows=exact` (the setup defect is reported with the run).
  - Fails when `w_star_outside` is not recorded.
  - Printed beside it: the failed checks, the number of leaves listed (roughness and minor loss), the shape terms outside per unit, and whether the slow line is present.
  - Flagged: a band row whose value is not w*'s known 48.0 Hz (design §5), and a listed leaf that lies inside its listed box.
- **CC-10:**
  - Each run's part is DB's check: without `--verify-json` it fails; if a run wrote nothing, it passes with a flag. The record's list and the disk listing are compared both ways.
  - The parts combine as follows: fail if an evaluated run fails; pass if every evaluated run passes; "not evaluated" if no run is. Runs not evaluated (not run, cut, with no folder given or no certificate on disk) are listed apart.
  - A run with no record line but certificates on disk (declared not run with its folder given, or a run that failed to finish) is evaluated on the disk listing (judgment 19).
- **CC-13** (how the ratio is defined, from the labeller code):
  - A hidden leaf `(<pipe>, "r")` is the realised over the stated roughness (`leaf_value`: `roughness / roughness_stated`).
  - The main pipes are `MAIN_PIPES` = pipe1–pipe4 (train) and main1, main2 (station), the scaled pipes of `SCALED_PIPES`. pipe5 and the station outlet, suction and discharge pipes are not main pipes.
  - Under `open_rows=widest`, `leaf_box` gives the main pipes `roughness_ratio_main` [0.1, 7.999999992].
  - A certificate records the leaf as `world_delta.leaves["pipe1.r"]` (or `"main1.r"`), and a record row as `theta.leaves`. The scorer matches `^(pipe[1-4]|main[12])\.r$`.
  - **Out** means the ratio is 8 or more, compared exactly as computed.
  - A world whose ratios cannot be read (an unreadable certificate, no `world_delta`, no main-pipe leaf) fails the check, since the check cannot then hold.
  - A run not under `open_rows=widest` is "not evaluated" (its setup defect is reported).
  - A run with no record line but certificates on disk (judgment 19) is judged on those certificates. Its overrides come from run.json's `documented` line; without one it is judged as the frozen row's, with a flag. Its imports are not known without a record.
  - **Facts, not judged:**
    - a pipe_scaling fault of magnitude m sets the roughness to max(realised, m × stated) (opsim `roughness_at`), so the world's effective ratio max(leaf, m) is listed in the data;
    - member record rows with a main-pipe leaf at 8 or more are flagged (they would point at the cap itself, but they are not certificate worlds).

**A failure is a defect** (§2 item 10): it is reported, and the stage stops until the owner is asked. The printed report carries this line under the checks.

## Item 17 facts (the imports), per run

These are facts for the checklist, never pass or fail. They come from DB's `import_facts`, with each run's draw id, source folders and step-0 band:
- **The import entry:** file, sha256 (named, and equal to the file's sha256 now), status, and reason;
- **Step 0:** membership at the run's step-0 band, and both step-0 memberships (0.5 and 0.05 Hz), both printed on each import's line;
- **Its source folder:** whether it is allowed;
- **`forced`, `source` and `sides`:** against the source certificate (the import's own row `imp<sha12>` and own certificate only; derived rows are listed apart).

**Flags:**
- **A refusal.** Under A(c) every refusal is flagged, whatever the reason: A(c) and IEC slip only add worlds, so a step-0 member at 0.5 Hz is a member. Under A(b) a refusal whose reason starts "not a member" is expected and noted, not flagged; any other reason is flagged.
- **A source not allowed:** a band-refit, trade or smoke certificate, or another folder.
- **A sha256 mismatch.**
- **Expected imports missing from the run, and imports given that were not expected.**
- **A `--import-certs` path with no import entry.**

**Allowed folders and the expected lists** (cells-DC.json, transcribed before the run):
- **k10022 and k13064:**
  - Allowed folders: `dev-20261008-review`, `dev-20261008-review-b`, `submin-20261014-b` and `submin-20261014-c`.
  - Expected: every step-0 certificate of the draw in those folders that was a member at 0.5 Hz. That is 9 for k10022 clean (4 from 10-08 run B, 5 from stage B, two of them forced) and 7 for k13064 (stage C).
- **D1:**
  - Allowed folders: `dev-20261008-review` and `submin-20261014-a`.
  - Expected: the 10 DB imports (members at 0.05 Hz), or, under the alternative reading of the row (judgment 10), all 18 D1 certificates of those folders (members at 0.5 Hz at step 0). A given list equal to either is accepted without a flag, and the one it matches is noted. A list equal to neither is flagged against both.
- With `--step0` the expected list (and D1's alternative list) is derived from step 0, and a difference from the transcribed list is flagged. Without it, the transcribed list is used.

## Report (§2 item 11)

- **Per run:**
  - record, setup defects and flags;
  - classes and labels, then the cells with their flags and backers;
  - the import facts and the CC-10 part.
- **Then:** PD-13 (not in the run set) and the construction checks.
- **The tally:** hits over scored cells per confidence band (≤ 0.6, 0.65–0.75, ≥ 0.8; every band printed, 0/0 included), the Brier score and the void cells with their reasons. It is reported for:
  - DC, its 5 cells (§8: "DC: 5");
  - PD-13 on its own line, void, "not in the run set" (§8 counts it apart: "PD-13: 1, void");
  - DA and DB (from their score files, checked against the frozen ids and confidences: a missing cell is void, "not in the score file"; an extra one or another confidence is flagged);
  - DA + DB + DC, with PD-13 among its voids.
  Each is also given without PD-11 and PD-12. No stage so far holds them, so the two versions are equal; the self-test checks the exclusion.
- **On the real DA and DB score files** this gives DA 8/9 (Brier 0.2942) and DB 5/6 (Brier 0.3442), as reported. With no DC cell scored, DA + DB is 13/15 (Brier 0.3142).
- **Addendum 5's rule for lines.** The printed report states in or out only: CC-13 names the worlds at 8 or more and gives counts otherwise; no margin, no "close to". The data (`--json-out`) keeps every ratio and value.

## Judgment calls in reading the frozen text

1. **Which class** (as DB judgment 1). PD-8.2's "Main class" and PD-10.1's "main class" are read as `S.readings.main.cls`, the reading's class after the threshold step, its extra pass and the bands (§2 item 2). `S.class` is main's class after the leak step. It is printed beside the cell, and a difference is flagged. PD-12, which names "the record's `class`", is not a DC cell.
   - **Why this choice cannot change a DC outcome.** `S.class` starts from main's classes (`c = call["main"]` in `decide`) and departs from them only in three ways:
     - the leak step, which rewrites only classes that start with `non_identifiable` (`leak_classes`);
     - a failed isolation audit, which voids `S.class` and is a hard setup defect here;
     - a certificate that failed its in-process verification, which voids the margins it backs (`void_record`). This is flagged beside the cell, and CC-10 then fails.
   - So PD-8.2 (Ab) reads the same either way: `absorbed` is never rewritten, and an NI that the leak step rewrites is a miss either way.
   - PD-10.1 (NI) could differ only if D1's DC record has a leak line. D1's stage-DB record has none (`leak.leak_present` false, and `S.class` equals `readings.main.cls` at every margin). Any difference in the DC record is flagged beside the cell.
2. **NI means exactly `non_identifiable`** (the sub-minimum abbreviations: NIt is its own class). So NIt is a miss for PD-10.1, flagged. At hi, NIt gives no label, so that margin counts as not interior for PD-8.1 and PD-9, and as a miss for PD-10.2.
3. **Ab means exactly `absorbed`.**
4. **"No `primary` label at hi is interior, at any margin"** reads the reading's label (`S.labels["primary/<m>:hi"]`), not the family labels. A margin whose class is not NI has no label, and it counts as not interior (item 4, "including no label at all").
5. **Several margins.** Item 5 reads, verbatim: "A cell over several margins (PD-8 first cell, PD-9) is a miss if any margin is interior. It is void only if no margin is interior and at least one is `undecided` for the budget."
   - The cell is a miss if any margin is interior, whatever the other margins say (a budget or void label beside it included).
   - With no margin interior, it is void if any margin is undecided for the budget (item 5).
   - With no margin interior, it is also void when a margin's quantity was not computed (the class missing, a label missing, an `undecided` without a recorded reason) or carries a defect (a `void` label or class). These voids come from item 9 ("a quantity was not computed"; "a defect"), not from item 5: a margin that cannot be read cannot be counted as not interior.
   - The category is the first that applies of defect, not computed, budget, and every margin's reason is listed.
6. **The budget void reads the label the cell reads.** The reason must be exactly `budget`. `band_only`, `twin_failed`, `twin_serves_hi_only` and the rest count as not interior.
7. **Class cells have no budget void.** Item 5 voids the cells that read a budget label, and a class cell reads no label.
8. **Setup defects void the run's cells.** The task's list is: overrides, the switch, isolation, budget, `--stage1-also` and bands.
   - The frozen DC rows name `--stage1-also pipe_scaling` for k10022 only, so a forced candidate on k13064 or D1 is a defect. Stage C's k13064 run had one, and the DC row does not.
   - **The record decides, the command line fills in.** DB kept its command-line checks soft; DC makes these checks hard, so they must not fire on a command line that argparse reads the same as the frozen row. The record's own fields (the `bounded_by` budget, `sub_minimum.stage1_also`, the `S.band` faults) decide; run.json's last launch, read as argparse reads it, decides only what the record lacks (the band grids; a field missing from the record), and otherwise is compared as a flag.
   - A missing run.json therefore hides nothing the record carries: only the band grids are then unchecked, which is flagged.
   - Other deviations are soft flags for the person applying §3.
9. **The imports are item 17 facts, not setup checks.** A missing or extra import is flagged, never voiding a cell: the checklist person judges it, and a defect found goes into `--defects`.
10. **The expected imports.**
    - **A(c) runs:** "their own 10-08 and stage B/C certificates that are members under the run's overrides". A(c) and IEC slip only add worlds (every open box contains A(a)'s, the main-pipe cap is above A(a)'s 4, and k_s = 1 lies in the IEC box), so every own certificate that step 0 found a member at 0.5 Hz is expected. CC-2 found all 141 members at 0.5 Hz.
    - **Trade certificates of step 0.** Design §3.5 allows "traded worlds of step 0" as imports. The frozen DC row names only 10-08 and stage B/C certificates, so a trade import is flagged as not allowed. The frozen row wins.
    - **D1:** "imports as in DB but at the run's overrides". The labeller refuses those given that are not members with the exact boxes. Such refusals are expected (design §2.4 (b): the realised plant differs from its design values on every draw). The row has two readings, and the scorer accepts either:
      - **DB's files:** the run is given DB's 10 files (members at 0.05 Hz at step 0), and they are imported at the run's overrides.
      - **DB's rule at the run's overrides:** the D1 certificates from 10-08 and stage A that are members at the run's band. Step 0 has no A(b) membership; its nearest band is 0.5 Hz under A(a), where all 18 D1 certificates are members. Design §3.5 says imports enter "if `--recheck` finds the world a member at the run's band and slip reading". The A(c) and DD rows say "members under/at the run's overrides" in the same way.
      - The DC run-setup addendum will name the list given. Either list given is accepted without a flag, and the one it matches is noted; a list equal to neither is flagged against both. Each import line prints the step-0 membership at 0.5 Hz (the run's band) beside the 0.05 Hz one. These are item-17 facts, so no cell changes either way.
11. **CC-9's three items.**
    - **"The band"** is the `f_dol_in_band` row at the run's band (0.5 Hz; D1's w* runs at 48.0 Hz).
    - **"The hidden leaves"** is the `hidden_in_box` row with its leaves; under exact both roughness (row 6) and minor-loss (row 7) leaves have boxes of width 10⁻⁹.
    - **"The shape terms"** are the row-3 terms that A(b) fixes, `s_h` and `s_l` (s_h = s_l = 0). `f_l` keeps 0.70–1.60 under exact, so it is not one. The `<unit>.in_box` row lists the whole as-built, so the scorer requires `s_h` or `s_l` there to lie outside [0, 10⁻⁹]. An `in_box` row failing only through `f_q` would not list the shape terms.
    - The 48.0 Hz value is flagged if different, not required. The row says "lists the band", not a value.
12. **CC-13 reads the row-6 leaf, not the effective roughness.** The cap guards row 6: "a world without faults whose main pipes are at 8 or more is a counted fault by the documents" (design §2.4, Default 27). A pipe_scaling fault at 8 or more is a counted fault, which is what the cap keeps apart. Under `--stage1-also pipe_scaling`, k10022 clean's forced pipe_scaling worlds carry such faults by design. So their effective ratio max(leaf, m) is listed and never judged.
13. **CC-13's worlds.**
    - "Written or imported": the certificates the run wrote (record and disk) and the imports with status `imported`, read from their source certificate (the labeller's `fit_from_cert` takes the world's leaves from `world_delta` unchanged).
    - Refused imports did not enter the run and are not judged.
    - Record rows are not certificate worlds: a member row at 8 or more is flagged only.
14. **"Not evaluated" for CC-9 and CC-13.** §6 has only pass and fail. "Not evaluated" is kept for a run that did not run, or whose overrides put it outside the check's scope (CC-9: "under A(b)"; CC-13: "under `open_rows=widest`"). The run's setup defect is then reported with it, and its cells are void. CC-10 is evaluated on every run that has a record or certificates on disk.
15. **PD-13** is listed in the DC report as void, "not in the run set", as §7 marks it. It reads no record. §8 counts it apart from DC ("PD-8: 2; PD-9: 1; PD-10: 2 (DC: 5); … PD-13: 1, void"), and its §7 row is "slip refits", not a DC run. So it has no stage in cells-DC.json and is tallied on its own line, outside DC's tally, and kept among the combined total's voids. Hits and Brier are unaffected either way.
16. **Backers flag, they do not void** (DB judgment 15). A failed or missing backer also fails CC-10, which is a defect under §2 item 10. The checklist person lists any cell it affects in `--defects`.
17. **No closeness.** Under addendum 5's rule for lines, CC-13 and CC-9 state in or out only. The DA scorer's KL edge window has no counterpart here, since no DC cell reads a KL.
18. **A line with another draw id.** A run launched without `--draw-id` gets the labeller's own id (`_draw_id`): `d877b26/k10022/clean` for k10022's `clean.pkl`, and `d877b26/draws/k13064` for `k13064.pkl`. D1's id comes out right without the flag, since its locator is a folder holding `task.pkl`.
    - When no line has the frozen id, the last line whose `draw.locator.path` is the frozen draw (the pickle, or `<folder>/task.pkl`) is scored. The id is a soft setup flag, and item 17's facts are collected from that line.
    - Why a flag, not a hard defect:
      - §1 names the draws by path;
      - the id names only the certificate folder and the bundle folder;
      - imports are matched by w*'s pickle hash (`import_rows`), not by the id;
      - the task's list of hard setup checks does not include the id.
    - The checklist person compares the record's `bundle_sha256` with the draw's earlier records, and lists a defect in `--defects` if one is found.
    - A line of neither the frozen id nor the frozen path still voids the cells as "run failed to finish", with the ids found listed.
19. **A stopped run's certificates.** §2 item 9 covers a stage that "was not run or was stopped", and CC-10 asks that "every certificate written" passes `--verify` in a separate process. `decide` writes certificates at step 9, before `main` verifies them and writes `records.jsonl`, so a stopped run can leave unverified certificates on disk.
    - When `--stage-not-run NAME` and `--run NAME=FOLDER` are both given, the cells stay void ("stage not run"). The certificates under `FOLDER/certs` are still listed for CC-10, and for CC-13 on an A(c) run.
    - With no folder given, the run is "not evaluated" for the checks, as before.

## Self-test (`--self-test`; 94 checks, all pass)

**How it is built.** Synthetic records are built from the structure of `doconly-smoke-20261015-b-widest/records.jsonl` (or a built-in skeleton), with fields injected: each run's draw id, frozen overrides, budget line, `--stage1-also`, bands, classes, labels, threshold cells, `w_star_outside`, imports, hypotheses and certificates. Each run gets its own folder with `run.json` (one `argv` line and one `documented` line per launch, as the labeller writes them) and a verify file, in a temporary folder that is removed afterwards.

**What it checks:**
- **Format:** the unmodified smoke structure, with only its id and overrides set, scores end to end for each run. This is not a score.
- **Hits:** every DC cell; CC-9, CC-10 and CC-13 pass; PD-13 is void, "not in the run set"; no setup flag; backers and `label_dependence` are printed; no closeness words appear.
- **Misses:**
  - PD-8.1 interior at one margin;
  - PD-9 interior beside a budget label;
  - PD-8.2 NI instead of Ab;
  - PD-10.1 MC, and NIt (flagged);
  - PD-10.2 with the class MP (no label), and with a threshold tie.
- **Not-interior hits** through an `undecided` for another reason, a near-threshold label and a gold-near-threshold label.
- **Voids:**
  - budget, on a several-margin cell and on PD-10.2;
  - not computed: a class missing, an undecided without a reason, a margin's class missing;
  - defect: a void label, a void class, and `--defects` (with the underlying hit kept).
- **Runs:**
  - the cut D1 (`--stage-not-run d1`, no folder): its cells void, CC-9 not evaluated, CC-10 and CC-13 judged on the others with D1 listed apart, the DC tally over three cells;
  - a stopped D1 with its folder given: cells void, its certificates checked by CC-10 (pass when verified; fail when one is missing from the verify output);
  - a stopped k13064 with its folder given: CC-13 fails on a written world with `main1.r` at 8;
  - runs not given;
  - no `records.jsonl`; only `records.partial.json`; no line of the draw (neither its id nor its path; a truncated line listed); two lines of the draw;
  - a line with the labeller's own draw id but the frozen draw path: scored, the id flagged, item 17's facts collected;
  - one folder for two runs: k13064 scored on its own record, the shared command line's `--stage1-also` flagged.
- **Setup defects:** wrong overrides (open_rows, slip); budget 30 on k13064; k10022 without `--stage1-also`; k13064 with one; D1 without the air band; the switch off; a failed isolation audit; D1's trim grid 0:8:0.25 on the command line; D1 relaunched with the last launch's air step 0.5; k13064 with no budget line in the record and `--budget=30`. Soft flags void nothing.
- **Command lines argparse reads as the frozen row (no defect, cells scored):** `--budget=15`; `--stage1-also=pipe_scaling`; the prefix `--budg 15`; `--band=documented:wrong_impeller_or_trim:0.0:9.0:0.25` with `--band air_entrainment:0:6:0.25` (no prefix); a relaunch whose earlier launch had `--budget 30` and no `--stage1-also` (flagged as a fact); a last command line with `--budget 30` against the record's 15 (flagged: the record decides).
- **Item 17:**
  - an import with its sha256, step-0 membership, forced, source and sides;
  - a refusal under A(c), flagged;
  - a trade import, not allowed;
  - expected imports missing and unexpected;
  - step 0 differing from the transcribed list;
  - a D1 refusal "not a member", noted;
  - D1 given DB's list: no list flag, both step-0 memberships printed;
  - D1 given the alternative reading's list (a certificate that is a member at 0.5 Hz only): accepted and noted;
  - D1 given a list equal to neither: flagged against both;
  - the transcribed list used without `--step0`.
- **CC-13:**
  - fails on a written world at exactly 8;
  - pipe5 at 9.9 ignored (not a main pipe);
  - a pipe_scaling fault at 8.6 passes, with its effective ratio listed;
  - fails on an imported world at 9;
  - fails on an unreadable certificate;
  - a member row at 8.5 is flagged;
  - a run not under widest is not evaluated.
- **CC-9:** fails without the band, without the leaves, with the shape terms inside the box, and without `w_star_outside`.
- **CC-10:** fails on a failed verify; fails on a backer missing from the verify output (PD-10.2 flagged); the record and disk differences are listed both ways; it fails without `--verify-json`.
- **Tallies:**
  - DC counts per band and Brier; DC's 5 cells with no void when all hit, PD-13 on its own line;
  - DA with a missing cell (void) and an extra PD-11 (flagged);
  - DA + DB + DC;
  - without PD-11 and PD-12, with an injected PD-12;
  - no prior score files listed as missing;
  - every band printed, and the §2 item 10 line.
- **Transcription:** every `frozen_text` (cells, runs, checks) is a verbatim substring of the predictions file, and the six DC ids and confidences are as frozen.

## Checks on real formats (not scores)

- **The stage-DB folder given as the D1 run** (`--run d1=…/doconly-20261015-DB`):
  - two setup defects (overrides 0.05 Hz, A(a)), so both D1 cells are void (defect) and CC-9 is not evaluated;
  - the band grids on DB's command line (`0:9:0.25`, `0:6:0.25`) and its budget 30 raise nothing;
  - the 10 imports read with their sha256 and step-0 membership at 0.5 and 0.05 Hz, matching the expected list; step 0's 18 members at 0.5 Hz equal the transcribed alternative list;
  - CC-10's D1 part passes on the DB verify file;
  - DA 8/9 and DB 5/6 reproduce; the DC tally holds 5 cells, and PD-13 is on its own line.
- **The stage-DB folder declared not run** (`--stage-not-run d1 --run d1=…/doconly-20261015-DB`): both cells void (stage not run), and the certificates under its `certs` folder checked by CC-10 (pass on the DB verify file).
- **CC-9 on the A(b) smoke record (k12003, a station at 50 Hz):** it lists the hidden leaves (7 roughness, 11 minor loss) and the shape terms of P1 and P2, and fails only for want of a band row, as it should on a station in band.
- **CC-13 on the A(c) smoke certificates:** the station's `main1.r` and `main2.r` are read, and the check passes.

## Checks before the run

Two reviews of the scorer were checked on 2026-10-15, still before any stage-DC output existed. Their points came as one list in which the ids repeat, so they are named here A-P1 to A-P5 (the first review) and B-P1 to B-P4 (the second), in the order given. Each was checked against the frozen texts and the frozen labeller package `e42b29f80a85`. Changes were made to `score_doconly_dc.py`, `cells-DC.json` and this file only. The DA and DB scorers are unchanged.

| Point | Severity | Decision | What was done, and why |
|---|---|---|---|
| A-P1: the hard budget, `--stage1-also` and band checks read the first argv only, miss `--flag=value`, and compare band strings | gap | applied | Confirmed in the code: `--budget=15` gave no value, so the default 30 was assumed and the cells were voided. `run.json` is appended to on each launch (labeller `open(..., "a")`), and a band `0.0:9.0` did not equal `0:9`. Now the record decides each quantity it carries (the `bounded_by` budget, `sub_minimum.stage1_also`, the `S.band` faults). The command line is the last launch, read as argparse reads it (`=` form, unambiguous prefixes). It decides only what the record lacks (the band grids, compared as parsed floats; a missing record field). Elsewhere it is a flag. Earlier launches are facts. Self-tests cover the `=` form, a prefix, a relaunch, and a command line against the record. (Setup checks; judgment 8.) |
| A-P2: a run declared with `--stage-not-run` is never read, so a stopped run's certificates escape CC-10 | gap | applied | §2 item 9 says "not run or was stopped", and CC-10 says "every certificate written". `decide` writes certificates before `main` verifies them and writes the record. Now, when `--run NAME=FOLDER` is given too, the cells stay void and `FOLDER/certs` is checked by CC-10, and by CC-13 on an A(c) run (overrides taken from run.json's `documented` line). Self-tests: pass, a missing verify, and CC-13 failing on a stopped A(c) run. (Judgment 19.) |
| A-P3: D1's row can also be read as DB's rule at the run's overrides (all 18 certificates, members at 0.5 Hz) | unclear | applied | Both readings fit the text. Design §3.5 says imports enter "if `--recheck` finds the world a member at the run's band and slip reading". Step 0 shows all 18 D1 certificates members at 0.5 Hz. `cells-DC.json` now carries the 18 as `expected_alternative`. A given list equal to either is accepted and noted; one equal to neither is flagged against both. Each import line prints step-0 membership at 0.5 and 0.05 Hz. No cell changes. (Judgment 10.) |
| A-P4: the multi-margin rule was quoted as item 5 with words added | nit | applied | Item 5 is now quoted verbatim in `cells-DC.json`'s note, in the scorer's docstring and in judgment 5. The not-computed and defect voids are cited to item 9. The behaviour is unchanged. |
| A-P5: PD-13 was counted in the DC tally ("void 6") | nit | applied | §8 counts DC as 5 cells and PD-13 apart ("PD-13: 1, void"). PD-13 now has no stage in `cells-DC.json`. It is tallied on its own line, `not_in_run_set`, and kept among the combined total's voids. Hits and Brier are unchanged. (Judgment 15.) |
| B-P1: command lines that argparse reads the same as the frozen row (`=` forms, a band without `documented:`, `0.0:9.0`) raise hard defects | gap | applied | This is the same defect as A-P1, with the same fix. The no-prefix band follows `bands_for` (a spec with no prefix applies to every setting run). A spec for another setting is inert and only flagged. A malformed spec is flagged, since the labeller refuses it at start-up. |
| B-P2: the first command line in run.json is checked, but the last record line is scored | gap | applied | This is the same defect as A-P1. The last launch is read. When run.json holds more launches than the record file holds lines, the flag says that the pairing is by order only (log.txt's `record written` lines settle it). |
| B-P3: a run launched without `--draw-id` voids as "run failed to finish", with no item 17 facts | nit | applied, changed | Confirmed in `_draw_id`: k10022 would get `d877b26/k10022/clean`, and k13064 `d877b26/draws/k13064`. The wrong void reason is fixed. When no line has the frozen id, the last line whose locator path is the frozen draw is scored, and its item 17 facts are collected. The review proposed a hard setup defect for the id; it is a soft flag instead, for four reasons. §1 names the draws by path. The id names only the certificate and bundle folders. Imports are matched by w*'s pickle hash. The task's hard list does not name the id. The checklist can still list a defect in `--defects`. (Judgment 18.) |
| B-P4: judgment 1 did not say why reading `readings.main.cls` cannot change an outcome | nit | applied | A sentence was added: `S.class` departs from main's classes only by the leak step (only `non_identifiable…` classes), a failed isolation audit (a hard defect) or a failed certificate (void, flagged; CC-10 fails). So PD-8.2 reads the same either way. PD-10.1 could differ only through a leak line, which D1's stage-DB record does not have. |

**Result.** `python -I score_doconly_dc.py --self-test` passes 94 of 94 checks. It also passes from the built-in skeleton and from the A(b) smoke record. The format checks on the stage-DB folder (as the D1 run, and declared not run) were rerun, with the results above.
