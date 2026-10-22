# Scoring notes: documented-only stage DD

**Written 2026-10-16, before any stage-DD output existed.**
- No DD run had been made. `D:/worldparts-data/labeller/runs/` held no `doconly-*-DD*` folder when these files were written, so the writer saw no DD output.
- **PD-11 and PD-12 are not blind** (predictions §5). The predictions' writer had seen the 2026-10-14 smoke runs of D3 and D3-H1. Both cells are still scored, and every total is also given without them (§2 item 11).
- **What the writer read:**
  - the frozen predictions (`../LABELLER-DOCONLY-PREDICTIONS-2026-10-15.md`, frozen c9cb216, with addenda 1–7): §1 (the DD rows), §2, §3, §5, §6, §7, §8 and §9;
  - the design (`../DOCONLY-DESIGN-2026-10-15.md`): §1 (the two senses of "leak"), §4.4, §4.6 and §5;
  - the sub-minimum checklist (`../LABELLER-SUBMIN-PREDICTIONS-2026-10-13.md` §3), for the item numbers;
  - stage DC's scorer, cells and notes, and stage DB's scorer and cells;
  - the labeller that runs DD, the frozen package `D:/worldparts-data/labeller/pkg/e42b29f80a85/` (`labeller.py`, `labeller_documented.json`, `labeller_families.json`).
- **Records read for their format only.** None is a DD output.
  - The stage-DB and DC records (documented setting), for the record layout and the `leak` block.
  - The 10-08 record `dev-20261008-review/records.jsonl` (the D3 and D3-H1 lines). From these lines the writer took:
    - the draws' pickle hashes and bundle hashes (transcribed into `cells-DD.json`);
    - the `leak` / `V_full` layout;
    - the D3 and D3-H1 command lines in `run.json` (`--slot dev:ops-f3-002`, `--draw-id …a060-h1`).
  - The smoke record `submin-smoke-20261014-d3h1-r2` (the `leak` / `V_full` layout).
  - The smoke record `doconly-smoke-20261015-c` (k12010), the self-test's base structure.
  - Stage DA's step-0 `recheck.jsonl` (`doconly-20261015-DA-step0-0bc`), for the expected import lists: which 10-08 certificates D3 and D3-H1 have, and their step-0 membership at 0.5 and 0.05 Hz.
  - D3's four 10-08 certificates (roles, frequency, faults, `backs`), to identify the CC-7 witness.
- **Seen in passing, stated in full.**
  - The layout prints of the 10-08 D3-H1 line and of the `d3h1-r2` smoke line showed the lengths of their `V_full.survivors` lists. Those are earlier results, not DD output.
  - A check of the `leak_classes` recomputation (below) printed only "agrees" or "differs" per record, never a class.
  - The DA, DB and DC score files were read for the tally: DA 8/9, DB 5/6 and DC 3/5, as already reported.
- **The files:**
  - the scorer is `score_doconly_dd.py`;
  - its cells are `cells-DD.json`, transcribed from the predictions §1, §6 and §7 and the design §4.4;
  - it loads `score_doconly_dc.py` by file path. That file loads `score_doconly_db.py`, which loads `score_doconly.py`. None of these files is changed.
  - **Helpers used from the DC scorer:** `load_run` (with its `setup_checks`), `eval_cell` (PD-11's label cell), `combine`, `parse_runs`, `norm_argv`, `_last`, `_fmt_path`, `_new_inputs`, `_default`, and, in the self-test, `_base`, `_synth`, `_ni`, `_lab`, `_cert` and `_write_run`.
  - **Helpers used from the DB scorer:** `get`, `has`, `shown`, `num`, `void`, `row_of`, `tally`, `fmt_tally`, `fmt_verify`, `read_jsonl_strict`, `sha256_file`, `written_certificates`, `verify_index`, `cert_index`, `cc10`, `isolation_failed`, `step0_entries`, `run_folder_of`, `allowed_import`, `import_facts`, `load_defects` and `apply_defects`.
  - It sets `sys.dont_write_bytecode` and writes nothing but `--json-out`.
- **Self-test:** `python -I score_doconly_dd.py --self-test` passes 119 of 119 checks in about 5 s. It also passes from the built-in skeleton (118 of 118; the real `V_full` format test is skipped) and from the `doconly-smoke-20261015-b-widest` record (119 of 119). The count rose from 106 with the checks before the run (last section).

## Inputs

```
python -I score_doconly_dd.py --cells cells-DD.json
    --run d3=<D3 run folder> --run d3h1=<D3-H1 run folder>
    --verify-json <separate --verify stdout> [...]
    --step0 D:/worldparts-data/labeller/runs/doconly-20261015-DA-step0-0bc
    --da-score D:/worldparts-data/labeller/runs/doconly-20261015-DA-score.json
    --db-score D:/worldparts-data/labeller/runs/doconly-20261015-DB-score.json
    --dc-score D:/worldparts-data/labeller/runs/doconly-20261015-DC-score.json
    [--defects FILE] [--stage-not-run d3|d3h1|DD] [--json-out FILE]
```

- **`--run NAME=FOLDER`:** one record folder per run, since §1 makes each run its own folder.
  - The scorer reads `records.jsonl` (the line whose `draw.id` is the run's), `run.json` (the last launch's argv) and every `*.json` under `certs/`.
  - A path to `records.jsonl` is accepted too.
- **`--verify-json`:** the stdout of `labeller.py --verify <every certificate a DD run wrote>`, run in a separate process from the frozen package with `--verify-root src-0bc65c2`. Several files are merged.
- **`--step0`:** stage DA's step-0 folder at src-0bc65c2. It gives item 17's step-0 membership and the expected import lists.
  - The task's input list does not name it. It is optional because item 17 needs it.
  - Without it, the transcribed lists are used and the omission is listed.
- **`--da-score`, `--db-score`, `--dc-score`:** the score JSON of each earlier stage, for the whole-study tally.
- **`--stage-not-run NAME`:** `d3`, `d3h1`, or `DD` for both. The named run's cells are void, "stage not run".
  - When `--run NAME=FOLDER` is given too, the record is not read, but every certificate under `FOLDER/certs` is still checked by CC-10, since a stopped run may have written certificates (DC judgment 19).
  - An unknown name is refused.
- **Missing inputs** are listed under "Inputs missing or noted", with the run's name. These are: a `--run` not given, a record file missing, no line of the draw, and any of `--verify-json`, `--step0` or the score files not given. Nothing is dropped silently.

## The runs (cells-DD.json `runs`; predictions §1, the two DD rows)

| Run | Draw id (the line is found by it, else by the frozen draw path) | Draw path | Overrides (hard) | Budget (hard) | `--stage1-also`, `--band` (hard) | `band_role` / `open_rows` (soft) | Pickle hash (hard) | Bundle, `--slot` (soft) |
|---|---|---|---|---|---|---|---|---|
| `d3` | `0bc65c2/dev/ops-f3-002/a003` | `…/controls-final/0bc65c2/dev/ops-f3-002/a003` (locator `…/a003/task.pkl`) | dol_band 0.05, slip print | 30 | none, none | second answers / A(a) | `ea79412d…` | the 10-08 bundle; no `--slot` |
| `d3h1` | `0bc65c2/dev/ops-f3-002/a060-h1` | `D:/worldparts-data/h1/witness/D3/data/task_a60.pkl` | dol_band 0.5, slip iec | 30 | none, none | absence / A(a) | `fed74f46…` | the 10-08 bundle; `--slot dev:ops-f3-002` |

- **`band_role`** comes from the labeller's `band_role()` (L184): 0.05 Hz with print slip is the documented file's "second answers" reading, and 0.5 Hz with IEC slip is its "absence" reading.
- **`open_rows`** is "A(a)" when it is not overridden (`documented_fam`, L221).
- **The pickle hashes** were read from the 10-08 record and checked against the files on disk on 2026-10-16; they are equal.
- **The bundle hashes** are the 10-08 record's `draw.bundle_sha256`. They are equal in the D1 lines of 10-08, DB and DC, and in the D3 and D3-H1 smoke lines, so the render is stable.

## What each cell reads (predictions §2, §7 and §9)

All paths are keys into the run's record line. `S` stands for `settings.documented`.

| Cell | Run | Conf. | Kind | Read | Hit when |
|---|---|---|---|---|---|
| PD-11 | d3 | 0.1 | interior label (DC's label cell) | the gate `S.readings.primary.cls["power_0.10"]`; the label `S.labels["primary/power_0.10:hi"]` (fallback `S.threshold.readings.primary.labels["power_0.10:hi"].label`); its reason `S.threshold.readings.primary.labels["power_0.10:hi"].reason`; `S.documented.label_dependence["primary/power_0.10:hi"]` printed beside it | the label is `interior` |
| PD-12 | d3h1 | 0.75 | class over three margins (one cell, §9) | `S.class[m]` for m in power_0.10, ln3, ln10. Printed beside it: `S.class_V_int`, `S.readings.main.cls`, `S.class_leak_within_1e9`, `S.class_unverified`, `S.leak` (with `V_full`), and the class backers | `S.class[m]` is exactly `rescued_by_leak` at all three margins |
| PD-13 | none (§8 counts it apart) | 0.8 | — | nothing | never: void, "not in the run set" |

### PD-12: "the record's class", and how the leak step and V_full set it

These steps are read from the code of the frozen package `e42b29f80a85/labeller.py`.

1. **The field.** "The record's class" is `settings.documented.class`, a dict over power_0.10, ln3 and ln10. `decide` writes it at L6397 (`rec["class"] = final`), and `main` stores `decide`'s result as `out_rec["settings"]["documented"]` (L7804).
2. **Its start.** With the sub-minimum switch on, `c = dict(call["main"])` (L6275).
   - `c["cls"]` is main's class on V_int, after the threshold step, its extra pass and any bands (`submin_after_search`, L5074–5124).
   - The same dict is written as `class_V_int` (L6342), and as `readings.main.cls` through `submin_records` (L5141–5147).
   - `final = dict(c["cls"])` (L6381).
3. **The leak step** (decide step 8, L6376–6396).
   - On a train, `leak_probe` (L5350) perturbs each grouped hidden factor and each fault magnitude by +5 % and re-renders the declared files. It also compares the bundle's `plant.inp` masked fields (SRC, CW, the V1 setting, junction heads) with the documented render.
   - `leak_present` is true when an entry of `changed` exists or a masked field differs (L5392).
   - **Failures.** If the base render fails, `leak_probe` returns only `{error, leak_present: false}` (L5357–5360): no leak step runs and `S.class` stays main's V_int class. If one probe fails, it is appended to `changed` as `{probe, error}` with no file (L5378–5380). That entry alone makes `leak_present` true, so V_full can run although no file moved and no masked field differs.
4. **V_full** runs only when `leak_present` is true and some V_int margin starts with `non_identifiable` (L6383).
   - **The witnesses:** at most five usable rows, robust or tol-dependent, with KL at or below the largest margin (ln 10), lowest KL first.
   - **`v_full`** (L5401–5504) first checks each witness as found. A survivor needs the leaked fields byte-equal, a kind (robust or tol-dependent) and documented membership.
   - It then polishes and refits up to `vfull_candidates` candidates with the leaked fields as a residual block. A refit row survives on the same three conditions.
   - **A refit that raises** is kept as a check row `{hyp, error}` and skipped with `continue` (L5498–5500). That candidate can never survive.
   - **What is recorded:** `S.leak.V_full` holds `bundle_fields`, `checks`, `candidates` and `survivors`.
   - **The `gap` of a check row.** An "as found" row's `gap` holds only the fields whose strings differ (L5418 compares the strings). A refit row's `gap` holds every numeric leaked field, zero or not.
5. **`leak_classes`** (L6710–6722) sets each margin m with threshold μ as follows. A V_int class that does not start with `non_identifiable` is unchanged. Otherwise the class is:
   - `non_identifiable` if a robust survivor has KL ≤ μ;
   - else `non_identifiable(tol_dependent)` if a tol-dependent survivor has KL ≤ μ;
   - else `rescued_by_leak`.

   `class_leak_within_1e9` repeats this with survivors equal to within 10⁻⁹ rather than byte-equal (L6390–6393), over the refit rows only: "as found" rows carry no `equal_within_1e9`, so an as-found survivor never counts there, and the two classes can differ when the only survivor was found as is. It is printed as a fact.
6. **No leak step.** When the leak is absent, `S.class` is main's V_int class. When the leak is present but no V_int margin is NI, `S.class` is also main's V_int class, and the record carries `S.leak.leak_without_invalidity: true` (L6395). In either case PD-12 is a miss unless the record says otherwise.
   - **Exception, the probe failed outright** (`S.leak.error` set, judgment 16). `S.class` is then main's V_int class only because no leak step ran. At a margin whose class is NI, the class after the leak step was not computed, so that margin is "not computed" (§2 item 9). A margin with another class is computed as usual, since the leak step never changes it.
7. **Afterwards:**
   - A failed isolation audit turns every margin `void`, and the original is kept in `class_unverified` (L6399–6403). This is a hard setup defect here.
   - In `main`, every certificate is verified before the record is written (L7809–7825). One that fails turns `void` the margins it backs (`void_margins`, L7575–7588), keeping `class_unverified`. A `rescued_by_leak` margin is voided by a failing best-disjoint or best-tol-dependent certificate whose `backs` names it. A w-hat certificate voids only misfit classes, whatever its `backs`, and a best-overlapping one only absorbed margins.

**The `leak_classes` cross-check.** The scorer recomputes step 5 from the record's own `class_V_int` and `V_full.survivors`, with the margin thresholds of `labeller_families.json` (0.0659942, 1.0986123 and 2.3025851). It compares the result with `S.class`, reading `class_unverified` where a margin is `void`.
- A difference is flagged as checklist item 6 (run order: the class scored is the final class). It never changes the outcome.
- **On real records** (format only) the recomputation agrees with every documented record of DB and DC, with the 10-08 lines of D1, D3, D3-H1 and k12000 (narrow and wide), with stages A and B, and with the D3 and D3-H1 smoke lines. The leak step ran in six of these.

**Facts printed beside PD-12:**
- `leak_present`, a probe error, the files the probes moved (or "no file moved"), the probes that failed, and the bundle's masked fields that differ from the documented render;
- whether V_full ran, with the number of witnesses checked as found, candidates and survivors, and the survivors' kinds;
- each V_full check row: hypothesis, source, kind, membership, whether the leaked fields are byte-equal, and the names of the fields that differ. For an "as found" row these are every key of its `gap`, since `gap` holds only fields whose bytes differ. For a refit row they are the fields with a non-zero gap. A row not byte-equal with no field named says why: an as-found row lacks a leaked field; a refit row differs in formatting or in a non-numeric field. A row with an error is printed with its error;
- `class_leak_within_1e9`;
- the recomputation and whether it agrees;
- `class_unverified` and the in-process void list.

No KL is printed. The JSON keeps every number.

**Leak-step failure flags** (judgment 17), on the run and on PD-12: each probe kept in `changed` with an error; `leak_present` resting only on failed probes (no file moved and no masked field differs); and each V_full check row with an error (that candidate's rescue untested). They cite checklist item 6 and say to list a defect in `--defects` if confirmed (§2 item 9). They void nothing by themselves. In the printed report, a cell flag that repeats a leak-step flag of its run is printed once, as a line pointing to the flags above.

**The class backers** follow `void_margins` (judgment 18). The backers of a margin are the certificates whose failure would turn the recorded class there `void`; for a `void` margin the class read is `class_unverified`. For `rescued_by_leak` these are best-disjoint and best-tol-dependent certificates whose `backs` names the margin. Each is printed with its separate-verify result. A backer that failed or is missing is flagged, and so is a `rescued_by_leak` margin with no backer (checklist item 1). Neither changes the outcome. Other certificates with a class role whose `backs` names the margin (a w-hat, for instance) are printed apart as "also backs", with their verify result and no flag; CC-10 still checks them.

### The outcome of each case (§2 items 3, 5, 6 and 9)

| Case | PD-11 (interior label) | PD-12 (class, three margins) |
|---|---|---|
| The label is `interior` | hit | — |
| Another label, or `undecided` for a reason other than `budget` | miss | — |
| Primary's class at power 0.10 is not exactly `non_identifiable` (NIt included), so there is no hi label (item 3's departure) | miss | — |
| `undecided`, reason `budget` | void (budget) | — |
| `undecided` with no recorded reason, the class missing, or the class NI with no label | void (not computed) | — |
| A `void` label or class | void (defect) | — |
| `rescued_by_leak` at all three margins | — | hit |
| Any margin with another computed class (`non_identifiable`, `non_identifiable(tol_dependent)`, `absorbed`, `misfit_*`), whatever the other margins say | — | miss |
| No other class, but a margin `void` | — | void (defect) |
| No other class, but a margin missing or `out_of_scope` | — | void (not computed) |
| The leak probe failed outright (`S.leak.error`), and no margin has a class outside the NI family (NI or NIt: main's V_int class, kept because no leak step ran) | — | void (not computed): the class after the leak step was not computed at those margins |
| The leak probe failed outright, and a margin has a class outside the NI family (absorbed, misfit) | — | miss (that class is computed; the leak step never changes it) |
| A single probe failed, `leak_present` rests only on failed probes, or a V_full refit failed | — | scored as recorded, flagged on the cell (judgment 17) |
| The budget exhausted | (only through a budget label) | a fact, never a void (a class cell reads no label) |
| A setup defect of the run (below) | void (defect) | void (defect) |
| No record, a run not given, or `--stage-not-run` | void (stage not run) | the same |
| Only `records.partial.json`, or no line of the draw (neither its draw id nor its draw path) | void (run failed to finish) | the same |
| Listed in `--defects` (checklist §3) | void (defect), the underlying outcome kept | the same |

### D3's outcome in design §4.4's words

This line is keyed to PD-11's label, `primary` at hi at power 0.10, which is the reading of D3's claim ("a second answer like D1's", design §4.4) at D1's cautious reading (design §4.2: power 0.10, with ln 3 and ln 10 beside it). It is reported after PD-11:
- **The label is interior:** the label as a fact, "primary at hi is interior at power 0.10 at the grid-code band". The design gives words only for a negative, and the claim rule is not applied to D3 (judgment 12). Below it, one line each, the claim rule's conditions from the label's `label_dependence`, as facts: `fails_claim_2b` (the claim's 2B line, addendum 5), `iso_reading_dependent` (the 2B reading, the claim rule as frozen) and `slip_dependent`.
- **The label is not interior** (another label; no label because primary's class is not NI; an `undecided`, the budget included): "no second answer found at the grid-code band (bounded by the search)", verbatim from the design, followed by the reading it was read at ("primary at hi, power 0.10, the claim's margin") and the reason. For a budget `undecided`, the line adds that PD-11 is void (budget).
- **Beside either line:** primary's hi labels at ln 3 and ln 10 that are interior are named on the same line ("beside it, primary at hi is interior at ln3, ln10"). They are read as PD-11 reads its label (DC's `margin_state`).
- **Not reported,** with the reason: the run was not run or failed to finish; a setup defect; a `void` or missing label or class; or a checklist defect listed for PD-11.

D3's primary hi label and reason at each margin, and `label_dependence` for each (checklist item 20), are printed as facts. The labeller records `label_dependence` for interior labels only, so a missing one is printed as "none recorded".

## Setup checks of each run

**DC's checks, run unchanged on the DD rows** (`setup_checks`, DC judgment 8).

The record decides each quantity it carries. Run.json's last launch, read as argparse reads it, decides only what the record lacks.

**Hard checks.** A failure voids the run's cells as a defect.
- `S` exists.
- `documented.overrides` and `S.documented.overrides` both equal the frozen overrides, with no other key.
- `sub_minimum.on` is true.
- The isolation audit is not false, at top level or in `S`.
- The record's `bounded_by` budget is 30 CPU-min (the command line decides only when the record has none).
- `sub_minimum.stage1_also` is empty.
- The record has no `S.band` fault. The DD rows name no band and no `--stage1-also`.

**DD's own checks** (`dd_setup_checks`):
- **Hard:** `draw.task_sha256` must equal the frozen draw's pickle hash. A different hash means another draw at the frozen path, and the labeller matches imports by this hash.
- **Soft:** `draw.bundle_sha256` against the 10-08 record's bundle of the draw; any file that differs is named.
- **Soft:** `--slot` on the last command line. For D3-H1 it should be `dev:ops-f3-002`, or absent, in which case `slot_for` takes the slot from the task id. For D3 it should be absent or `dev:ops-f3-002`. The bundle check settles which observations were labelled.

**Soft checks** (DC's, flagged for the checklist; they void nothing):
- the label names c9cb216;
- `band_role` and `open_rows` as in the table;
- the last launch's `--setting`, `--sub-minimum` and `--doc-override`, and no run.json at all;
- the draw locator;
- a draw id other than the frozen one (the line is then matched by the frozen draw path);
- `labeller.source.version` is 0bc65c2;
- the code sha256 matches the package e42b29f80a85;
- an `out_of_scope` or `void` class;
- earlier launches in run.json;
- a record file that also holds other draws' lines, or two runs given one folder.

**The draw id is a soft check** (judgment 6). A run launched without `--draw-id` gets the labeller's own id (`_draw_id`, L814). D3's folder gives `0bc65c2/dev/ops-f3-002/a003`, the frozen id. D3-H1's pickle gives `0bc65c2/data/task_a60`.

## Construction checks (pass or fail, never hits)

| Check | Reads | Passes when |
|---|---|---|
| CC-7 | the D3 run's `S.readings.main.cls`, `S.class`, the isolation audit, and `S.documented.imports` | main's class is exactly `non_identifiable` at power_0.10, ln3 and ln10; the isolation audit did not fail; and `S.class` is not `void` at any margin |
| CC-10 | per run, the union of `S.certificates` and every `*.json` under `<run>/certs/` (record and disk), against `--verify-json` (DB's `cc10`) | every certificate of every run that ran appears in the separate verify output, and every appearance has `ok` true |

- **CC-7:**
  - It is "not evaluated" when the D3 run did not run, or when its overrides are not at the grid-code band (`dol_band` 0.05). The setup defect is then reported with the run.
  - **Printed beside it:** the import status of its 50 Hz narrow 10-08 witness. That is `dev-20261008-review/certs/0bc65c2_dev_ops-f3-002_a003/narrow-best-disjoint-H17-s1.json`: roles best-disjoint and w-hat, f_dol 50.0 Hz, pipe_scaling 28.9 with a 4.07 % TP1 trim, backing all three margins.
  - **Flagged, not failed:** the witness not given or not imported (judgment 3), and `S.class` differing from main's class because the leak step rewrote it (judgment 2). The leak step ran on D3 in both earlier runs (10-08 and smoke), so this flag may well appear.
- **CC-10:**
  - Each run's part is DB's check. Without `--verify-json` it fails. A run that wrote nothing passes with a flag. The record's list and the disk are compared both ways.
  - The parts combine like this: fail if an evaluated run fails; pass if every evaluated run passes; "not evaluated" if none was evaluated. Runs not evaluated are listed apart.
  - A run with no record line but certificates on disk is judged on the disk.

**A failure is a defect** (§2 item 10): it is reported, and the stage stops until the owner is asked. The report carries this line under the checks.

## Item 17 facts (the imports), per run

These come from DB's `import_facts`, given the run's draw id, the source folder (`dev-20261008-review`) and its step-0 band. They are facts for the checklist, never pass or fail.

**Facts per import:**
- the file and sha256 (named, and equal to the file now), the status and the reason;
- the run folder, and whether that source is allowed;
- step-0 membership at the run's band, with both step-0 memberships (0.5 and 0.05 Hz) printed on each import's line;
- `forced`, `source` and `sides` against the source certificate. A 10-08 certificate records no `sides`, so that comparison is `None`.

**Flags:**
- an imported row whose step-0 entry is not a member at the run's band, or that step 0 does not hold (item 17: "was a member at step 0");
- a refusal of a step-0 member;
- any refusal on D3-H1;
- on D3, a refusal whose reason does not start "not a member";
- a source that is not allowed (a band-refit, trade or smoke certificate, or another folder);
- a sha256 mismatch, or an imported row without its sha256;
- `forced`, `source` or `sides` unequal to the source certificate's;
- an entry of another status;
- a `--import-certs` path with no entry;
- the given list against the expected list (below).

**Expected lists** (cells-DD.json, transcribed before the run; with `--step0` they are derived from step 0, and a difference from the transcription is flagged):
- **D3** (step-0 band 0.05 Hz; the run's overrides are exactly step 0's reading at 0.05 Hz with k_s = 1). The expected list is the two narrow certificates, `narrow-best-disjoint-H17-s1` and `narrow-best-tol-dependent-H06-s0`. The alternative reading is all four own 10-08 certificates (judgment 9). The two wide ones (50.20 and 49.50 Hz) are not members at 0.05 Hz, so their refusal "not a member" is noted, not flagged.
- **D3-H1** (step-0 band 0.5 Hz): all six own 10-08 certificates (`narrow-` and `wide-` `best-disjoint-H02-s0`, `best-tol-dependent-H04-s0` and `w-hat-H05-s0`). Step 0 found all six members at 0.5 and at 0.05 Hz.

## Report (§2 item 11)

- **Per run:**
  - the record, setup defects and flags;
  - the classes (main, primary, `class_V_int`, the record's class);
  - primary's hi labels with reasons and `label_dependence`;
  - the budget;
  - the leak-step facts and flags;
  - the cells, with flags and backers;
  - for D3, its §4.4 outcome;
  - the import facts and the CC-10 part.
- **Then:** PD-13, the construction checks, the tally, and missing inputs.
- **The tally** gives hits over scored cells per confidence band (≤ 0.6, 0.65–0.75, ≥ 0.8; every band printed, 0/0 included), the Brier score, and the void cells with their reasons. It is reported for:
  - DD, its 2 cells (§8 "DD: 2"), and DD without PD-11 and PD-12 (nothing is scored; Brier "n/a");
  - PD-13 on its own line, void, "not in the run set";
  - DA, DB and DC from their score files, each also without PD-11 and PD-12;
  - **the whole study**, `total_DA_DB_DC_DD` (23 cells, with PD-13 among its voids), and the same without PD-11 and PD-12 (21 cells).

  When a score file is missing, its stage is left out, the total's key names the stages it holds, and the file is listed as missing.
- **The earlier stages' cells** are checked against the frozen ids and confidences. A missing cell is void, "not in the score file". An extra cell or another confidence is flagged.
- **PD-13** is counted once, from `cells-DD.json`. The DC score file also holds PD-13; it is not taken from there, and a status other than void there is flagged.
- **On the real DA, DB and DC score files** this gives DA 8/9 (Brier 0.2942), DB 5/6 (Brier 0.3442) and DC 3/5 (Brier 0.1530). With both DD cells void, the whole study is 16/20 (Brier 0.2739), with three voids (PD-11, PD-12 and PD-13).
- **Addendum 5's rule for lines.** The printed report states in or out only. It prints no KL, no margin and no closeness word. The data (`--json-out`) keeps every number.

## Judgment calls in reading the frozen text

1. **PD-12 is one class cell over three margins** (§9: "PD-8's first cell, PD-9 and PD-12: one cell each over all three margins"; item 6: "hits when the run gives that class"). A hit needs `rescued_by_leak` at all three.
   - Any margin with another computed class makes the conjunction false, so the cell is a miss whatever the other margins hold, a void margin included. This mirrors item 5's "a miss if any margin is interior".
   - With no such margin, a void, missing or `out_of_scope` margin voids the cell (item 9: a defect, or a quantity not computed). The category is the first that applies of defect and not computed.
   - `out_of_scope` is not a class the search gave. `decide` returns it before any search, with a `reason`, so it counts as not computed rather than as a miss.
2. **"Main class" (CC-7) is `S.readings.main.cls`; "main's final class (the record's `class`)" (PD-12) is `S.class`.** The frozen text separates the two words itself: PD-12 names "the record's `class`", and §2 item 2 defines a run's class as the class "after the threshold step, its extra pass and the frozen bands".
   - CC-7 follows from the import of a V_int witness, which says nothing about V_full.
   - DB read CC-5 the same way (DB judgment 1; DC judgment 1).
   - On D3 the leak step may rewrite `S.class`. The leak step ran on D3 at 10-08 and in the smoke run. CC-7 then still reads main's class, and the difference is flagged.
3. **CC-7's parenthesis** ("its 50 Hz narrow 10-08 witness is imported") names the expected cause, as CC-5's does (DB judgment 9). Its import status is printed and, when the witness is not imported, flagged under CC-7 and under item 17. It never fails the check.
   - The witness is D3's 10-08 narrow best-disjoint certificate. It is design §4.4's "28.9 + 4.07 % narrow", at 50.0 Hz, and the only 10-08 D3 certificate at 50 Hz that backs the class.
4. **PD-11 is DC's label cell, unchanged.** The gate is primary's class at power 0.10 and must be exactly NI. NIt or any other class gives no hi label and is a miss (item 3's first departure). Item 5's budget void reads the label's reason, which must be exactly `budget`. The label is scored as recorded, whatever its `label_dependence`.
   - DC's `margin_state` voids an `undecided` with no recorded reason as "not computed", where §2 item 5's "otherwise `undecided` counts as not interior" would make it a miss. The difference cannot arise from a real DD record: the frozen labeller always records a reason for `undecided` (`family_label` L3736–3760, whose fallback is `budget`; `reading_label` L3771; L4381–4383). The branch is kept for a record that lost the reason, where the budget test cannot be made.
5. **No budget void for PD-12** (item 5 voids the cells that read a budget label; a class cell reads no label; DC judgment 7). An exhausted budget is printed as a fact.
6. **The draw id is a soft check**, as in DC (judgment 18 there). The task lists "draw id" among the setup checks; it is checked, and a different id is flagged, not voided:
   - §1 names the draws by path;
   - the id names only the certificate and bundle folders;
   - the labeller matches imports by w*'s pickle hash.

   What would make a run another draw is checked instead: the pickle hash (hard) and the bundle (soft, named file by file).
7. **The pickle hash is hard, the bundle soft.** A different pickle at the frozen path is another draw, and every import would be refused. A different bundle with the same pickle can come only from another slot or another source root. Both are visible in the checks that print it, and the person applying the checklist lists a defect if one is confirmed.
8. **`--stage1-also` and `--band`:** the DD rows name neither, so the record must carry neither. This is a hard check, from DC's code with empty frozen lists.
9. **D3's imports, two readings,** as addendum 7 read D1's row in DC:
   - **The members only:** the run is given only the two certificates that step 0 found members at 0.05 Hz.
   - **Everything offered:** all four of D3's own 10-08 certificates are offered, and the labeller refuses the two wide ones as not members (Default 13: "the labeller refuses non-members").

   Either list is accepted without a flag. The one given is noted. A list equal to neither is flagged against both. Because D3's overrides equal step 0's reading at 0.05 Hz exactly, the labeller's decision on each file is expected to equal step 0's, and any disagreement is flagged. The flags come from the code itself (`import_facts_run`: an import that step 0 found not a member, and a refusal of a step-0 member); there is no switch for it in `cells-DD.json`.
10. **D3-H1's imports:** all six are step-0 members at 0.5 Hz with k_s = 1, and IEC slip only adds worlds (k_s = 1 lies in the IEC box; the band is moot on a drive-fed train). So all six are expected, and any refusal is flagged.
11. **Trade, band-refit and smoke certificates** are not allowed sources. The frozen DD rows name "its 10-08 certificates" only, and addendum 7 says the same in general. D3's wide H17 certificate has a step-0 trade under the DA step-0 folder; importing it is flagged.
12. **D3's §4.4 outcome is keyed to PD-11's label,** the reading of D3's claim, at D1's cautious reading (design §4.2: the `primary` label at hi and power 0.10, with ln 3 and ln 10 beside it).
    - A budget `undecided` still gets the design's negative words: the run found no interior second answer, and the search was bounded by its budget. The line then says that PD-11 is void (budget).
    - A void or missing label, or a setup or checklist defect, gives no statement.
    - The negative line keeps the design's words verbatim and names the reading it was read at. Interior hi labels at ln 3 or ln 10 are named on the same line, so the line cannot be read as "no interior world at any margin".
    - The design gives no words for a positive. D3's claim is "a second answer like D1's", and D1's claim rule (Default 24, with addendum 5's 2B line) needs more than an interior label. The claim rule is not applied to D3: no frozen text applies it there, and §7 reports it from DB. So the positive line states the label as a fact ("primary at hi is interior at power 0.10 at the grid-code band"), never "a second answer found", and the rule's conditions are printed beside it, one line each, as facts.
13. **The `leak_classes` recomputation and the class backers are checklist facts** (items 6 and 1). They flag and never change an outcome (DB judgment 15).
14. **PD-13** is listed as void, "not in the run set", and tallied on its own line. It is kept once in the whole-study total, read from `cells-DD.json`, not from the DC score file.
15. **`--step0` is an added optional input.** The task's input list does not name it, but item 17 needs step-0 membership. Without it, the transcribed lists stand in and the omission is listed.
16. **A leak probe that fails outright voids PD-12's NI margins as "not computed"** (§2 item 9: "a quantity was not computed"). The labeller then records `S.leak = {error, leak_present: false}`, runs no V_full step, and writes main's V_int class as `S.class` (L5357–5360, L6380–6397). PD-12 asks whether the leak step rescues the class; that class was never computed, and `leak_present: false` here is a default after an exception, not a measurement. Scoring the V_int NI as a miss would score the fallback.
    - The void is per margin: only a margin whose recorded class is in the NI family is "not computed". A margin with another class (absorbed, misfit) is computed, because the leak step never changes it, so the cell is a miss by item 6's conjunction, as for any other class.
    - The flag naming the failure is on the run and on the cell.
17. **Failures inside the leak step that leave a class standing are flags, not voids.** A single probe that raised (kept in `changed` with no file, L5378–5380), `leak_present` resting only on such failures (L5392), and a V_full refit that raised (kept as `{hyp, error}` and skipped, L5498–5500) can each change what V_full tested. The class the record gives is still computed, so the cell is scored as recorded. The flags sit on the run and on PD-12, cite checklist item 6 (the class scored is the final class), and say to list a defect in `--defects` if confirmed, which voids the cell under §2 item 9.
18. **The class backers follow `void_margins`.** A certificate is printed as a backer of a margin only when its failure would void the recorded class there (L7583–7588). A w-hat certificate's `backs` lists every margin within its KL (L6466), but it voids only misfit classes, so it is printed as "also backs" beside a `rescued_by_leak` margin and never flagged as behind that class. CC-10 checks every certificate either way.

## Self-test (`--self-test`; 119 checks, all pass)

**How it is built.**
- Synthetic records are built from the structure of `doconly-smoke-20261015-c/records.jsonl`, or a built-in skeleton. The injected fields are each run's draw id, locator, pickle and bundle hashes, overrides, budget line, classes, labels, `class_V_int`, the leak block with `V_full`, imports and certificates.
- The import sources are synthetic certificates in a temporary folder named `dev-20261008-review/certs/<draw>/`, with a synthetic step-0 `recheck.jsonl`. D3's narrow certificates are members at 0.05 Hz and the wide ones are not; D3-H1's six are members at both bands. A trade certificate sits under a DA step-0 folder.
- Each run gets its own folder with `run.json` (D3-H1's argv carries `--slot dev:ops-f3-002`) and a verify file. The temporary folder is removed afterwards.

**What it checks:**
- **Format (not scores):** the unmodified smoke structure scores end to end for each run. The real `V_full` block of the 10-08 D3-H1 line (10 check rows) is read end to end.
- **Hits:** PD-11, PD-12, CC-7 and CC-10. PD-13 is void. There are no setup, import or leak flags (the all-hit V_full block has no error row). Backers, `label_dependence`, the witness's import status and the V_full lines are printed. The positive §4.4 line states the label as a fact, with the three claim-rule conditions one line each. There are no closeness words and no KL in the report. The DD tally is 2/2, and nothing is scored without PD-11 and PD-12.
- **PD-11 and D3's outcome:**
  - misses: another label (with the §4.4 negative words), class MP with no label, class NIt, and `undecided` for another reason;
  - voids: budget (the §4.4 words, with the budget named), a void label (no statement), the class missing, `undecided` with no reason, and `--defects` (the underlying hit kept; no statement);
  - an interior label whose claim-rule conditions are all out: still a hit, the label stated as a fact, the three conditions printed `True`, no "second answer found";
  - threshold tie at power 0.10 with ln 3 and ln 10 interior: the design's words verbatim, the reading named, "beside it, primary at hi is interior at ln3, ln10" on the same line;
  - not interior anywhere: no "beside it" clause and no claim-rule lines.
- **PD-12:**
  - misses: a robust survivor (NI ×3), a tol-dependent survivor (NIt at ln10 only), no leak (NI, "no leak step" printed), absorbed on V_int (leak without invalidity), another class beside a void margin, and a failed probe with V_int absorbed at power 0.10;
  - voids: a void margin (defect), a missing margin, `out_of_scope`, defect ahead of not computed, and the leak probe failed outright with V_int NI ×3 (not computed; the flag on the cell and the run; the report points the cell to the leak-step flag);
  - an exhausted budget is a fact.
- **Leak-step and backer flags:**
  - `rescued_by_leak` recorded against a robust survivor (three flags, the cell still a hit);
  - no V_full block; no leak block; no `class_V_int`; a probe error;
  - a V_full refit that failed (flagged on the run and on PD-12, the cell still a hit, the error row printed);
  - a single probe that failed with no file moved and no masked field differing (both the probe flag and "rests only on failed probes"); a failed probe beside one that moved a file (the probe flag only);
  - `readings.main.cls` unequal to `class_V_int`;
  - a backer failing the verify (CC-10 fails); no backer;
  - a failing w-hat backing every margin is "also backs", not flagged behind `rescued_by_leak` (CC-10 fails); a failing best-tol-dependent is flagged; a void margin's backers are read from `class_unverified`.
- **V_full rows:** an "as found" row names every `gap` field even when the float gap is 0; a refit row with no non-zero gap says so; an "as found" row not byte-equal with an empty `gap` says a leaked field is missing.
- **Setup defects**, each voiding the run's cells:
  - D3 at 0.5 Hz (CC-7 not evaluated; no §4.4 statement);
  - D3 at IEC slip; D3-H1 at print slip;
  - an extra `open_rows`;
  - the switch off; a failed isolation audit;
  - budget 15;
  - a `--band`; a `--stage1-also`;
  - another pickle hash.
- **Soft flags**, with the cells scored:
  - no `--draw-id` (the line matched by path);
  - another bundle; no bundle;
  - another `--slot`; no `--slot`;
  - the label; the code sha;
  - no run.json.
- **Runs:**
  - `--stage-not-run d3` (CC-7 not evaluated, CC-10 judged on D3-H1);
  - `--stage-not-run DD` (both checks not evaluated);
  - an unknown name refused;
  - a stopped D3-H1 with its folder (CC-10 fails on an unverified certificate);
  - a run not given;
  - only `records.partial.json`;
  - no line of the draw (a truncated line listed);
  - one folder for both runs.
- **Item 17:**
  - D3 given all four with the wide ones refused (accepted, noted);
  - a member refused; a non-member imported (and a list matching neither reading);
  - a refusal on D3-H1;
  - a trade import;
  - a sha256 mismatch and a `forced` mismatch;
  - a missing sha256 and another status;
  - the alternative list without `--step0`;
  - the witness not given (CC-7 passes, flagged); the witness refused;
  - the transcribed lists without `--step0`.
- **CC-7 and CC-10:**
  - CC-7 fails on NIt, a void class and a failed isolation audit, and passes with a flag when the leak step rewrites D3's class;
  - CC-10 fails on a failed verify, a missing backer (PD-11 flagged), a record and disk difference listed both ways, and no `--verify-json`.
- **Tallies:**
  - DD per band and Brier;
  - the whole study, 22 scored of 23, with PD-13 void, and 20 scored without PD-11 and PD-12;
  - the whole-study Brier;
  - PD-13 not counted twice;
  - every band printed;
  - in the prior files: a missing cell, PD-13 not void, an extra cell and another confidence, all flagged; a missing file and a file with no cells list, listed;
  - no prior files; only `--dc-score`.
- **The command line:** exit 0, the report printed, and `--json-out` written.
- **Transcription:**
  - every `frozen_text` (cells, runs, checks) is a verbatim substring of the predictions file;
  - design §4.4's words are a verbatim substring of the design file;
  - the DD ids and confidences are as frozen (PD-11 0.1, PD-12 0.75, PD-13 0.8);
  - the study has 23 cells;
  - each expected import list lies in its source folder.

## Checks on real formats (not scores)

- **The 10-08 folder given as both runs** (`--run d3=…/dev-20261008-review --run d3h1=…/dev-20261008-review`, with the DA step-0 folder and the three score files):
  - The D3 and D3-H1 lines are found by draw id (lines 2 and 4).
  - Each run has one hard defect, "no settings.documented block", so both cells are void (defect) and CC-7 is not evaluated.
  - The other draws' lines and the shared folder are flagged.
  - Step 0's derived lists equal the transcribed ones: 2 for D3, or 4 under the alternative reading, and 6 for D3-H1.
  - The tallies reproduce DA 8/9, DB 5/6 and DC 3/5.
- **`leak_facts` on the DB and DC records and the k12010 smoke record:** the leak block is read, `leak_present` is false, the recomputation agrees, and there is no flag.
- **The `leak_classes` recomputation on earlier records** agrees with the record's class in all 24 setting blocks checked: 10-08 (D1, D3, D3-H1, k12000), stages A and B, and the D3 and D3-H1 smoke runs. The leak step ran in six of them: D3 and D3-H1 narrow and wide at 10-08, and both smoke runs. Only "agrees" was printed.

## Checks before the run

Eleven points were raised on the scorer after it was written. Each was checked against the frozen text and the code of the frozen package `e42b29f80a85/labeller.py`. These changes, too, were made on 2026-10-16 before any stage-DD output existed: `D:/worldparts-data/labeller/runs/` held no DD folder, judged by the folder names alone. Only `score_doconly_dd.py`, `cells-DD.json` and this file changed. The self-test passes 119 of 119 afterwards. The real-format check on the 10-08 folder runs to exit 0 with the same tally (16/20, Brier 0.2739).

| Point | Decision | What changed |
|---|---|---|
| DD-1 (a) and P1: the leak probe fails outright | **Applied.** The code bears it out: `leak_probe` returns `{error, leak_present: false}` (L5357–5360), no V_full runs, and `S.class` is main's V_int class (L6381–6397). The class after the leak step was not computed, so §2 item 9 applies. | `eval_final_class`: a margin in the NI family with `S.leak.error` set is "not computed"; with no margin of another class, PD-12 is void (not computed). The failure flag is on the cell too. Judgment 16, outcome table, PD-12 step 6. Self-test: the void case and the miss case (absorbed at power 0.10). |
| DD-1 (b): a single probe that raises | **Applied.** L5378–5380 keep it in `changed` with no file; L5392 then makes `leak_present` true from it alone. | `leak_error_flags`: a flag for each such entry, and one more when `leak_present` rests only on failed probes (no file moved, no masked field differs). On the run and on PD-12. The report prints the probes that failed and "no file moved". Judgment 17. Two self-test cases. |
| DD-1 (c) and P2: a V_full refit that raises | **Applied.** L5498–5500 keep `{hyp, error}` and `continue`, so the candidate never survives. | A flag for each error row, on the run and on PD-12 ("its rescue is untested"). The error row is gone from the all-hit V_full block, and a separate case expects the flag. Judgment 17. |
| DD-1 and P2's citation, "checklist items 6 and 9" | **Applied in part.** Checklist item 6 (run order: the class scored is the final class) fits. Checklist item 9 is the budget item, so the flags cite §2 item 9 (a quantity not computed) instead, through `--defects`. | The flag wording. |
| DD-2 and P3: the positive §4.4 line | **Applied.** Design §4.4 gives words only for a negative; D3's claim is "a second answer like D1's", whose rule (Default 24, with addendum 5's 2B line) needs more than an interior label, and §7 reports that rule from DB only. | The positive line states the label as a fact, "primary at hi is interior at power 0.10 at the grid-code band". The three conditions are printed below it, one line each: `fails_claim_2b`, `iso_reading_dependent` (the rule as frozen, as addendum 5 asks) and `slip_dependent`. Judgment 12 says the rule is not applied to D3. Self-test: the all-hit wording, and a case with all three conditions out. |
| DD-2 (second part) and P4: the negative line keyed to power 0.10 alone | **Applied.** The design's words have no margin, and design §4.2 reads D1 at power 0.10 with ln 3 and ln 10 beside it. | The design's words are kept verbatim, followed by "(read at primary at hi, power 0.10, the claim's margin)", and any interior hi label at ln 3 or ln 10 is named on the same line. Judgment 12. Two self-test cases. |
| DD-3: class backers | **Applied.** `void_margins` (L7583–7588) voids `rescued_by_leak` only through best-disjoint or best-tol-dependent certificates with the margin in `backs`. W-hat voids misfit classes only, and best-overlapping absorbed margins only. | `voids_margin` mirrors `void_margins`. `class_backers` returns the backers and, apart, "also backs" (printed with the verify result, no flag). A void margin's backers are read from `class_unverified`. The docstring is corrected, and step 7 names best-tol-dependent. Judgment 18. Three self-test cases. |
| DD-4: `decision_follows_step0` unused | **Applied (key dropped).** No code reads it; `import_facts_run` flags both disagreements itself. | The key is removed from both runs in `cells-DD.json`, and judgment 9 says where the flags come from. |
| DD-5: `fields_differing` and the field's path | **Applied.** For an "as found" row, L5418 builds `gap` by string comparison, so every key's bytes differ. A refit row's `gap` holds every numeric field. | "As found" rows list every `gap` key; refit rows keep the non-zero filter. A row not byte-equal with no field named says why. Step 6 gives `S.leak.leak_without_invalidity` (L6395). Two self-test cases. |
| P5: `class_leak_within_1e9` | **Applied (notes only).** L6390–6392 read `equal_within_1e9`, which only refit rows carry. | Step 5 says "over the refit rows only". The scorer prints the value as a fact and is unchanged. |
| P6: `undecided` with no reason | **Applied (notes only).** Every `undecided` in the frozen labeller carries a reason (L3736–3771, fallback `budget` at L3760; L4381–4383). | Judgment 4 says why DC's "not computed" branch cannot arise from a real DD record. No code change, since DC's scorer is reused unchanged. |

No point was rejected.
