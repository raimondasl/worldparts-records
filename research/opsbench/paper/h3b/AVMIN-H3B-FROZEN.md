# AV-min frozen for H3b (2026-10-19)

**What this is.** AV-min's frozen record for H3b: work plan items A15 (the frozen commit and its hashes), A9 (the section 19 freeze table), A12 (the plant-type exclusions) and A13 (the gold tolerance). It is text and hashes only. No code was changed for it. It is written after the calibration (A8) ran and was read. Its sources:
- the work plan, `paper/H3B-WORKPLAN-2026-10-16.md` (sections 2.1 and 4);
- the approved re-plan, `paper/REPLAN-2026-10-19.md`;
- the calibration's rules, `pilots/PREDICTIONS-AVMIN-H3B-CALIBRATION-2026-10-17.md` ("the predictions file");
- the calibration's results, `pilots/RESULTS-AVMIN-H3B-A8-2026-10-19.md` ("the results note").

Commits and line numbers below are in the opsbench repository, read with `git show` at 46a5e82. Nothing there was checked out or edited.

## 1. In short

- **The frozen commit is opsbench 46a5e82.** It is the calibration commit (PLAN 1.5). Master holds it as the merge 7e1dd8e, which differs only in the labeller's own files.
- **agentview_hash `24a30bce…55db`.** Recomputed here from the commit's bytes. All 30 calibration records carry it.
- **T_fit is 1.25**, calibrated. Every other row of AVMIN.md section 19 is frozen as built (OD9), with DET_W 0.2 kept (OD7 (a)).
- **Two plant types are kept:** "station, every pump on a drive" and "DOL train, valve_flow". Three are excluded (OD29, owner, 2026-10-19).
- **Gold tolerance:** the 10-12 rule. The floor applies, R2b is provisional, and draws are regraded when full gates finish (OD22).
- **k13531's new defect:** no fix and no rerun before the freeze (owner, 2026-10-19).
- **Open points for the owner:** section 8. Two are text errors found while writing this (F2's scope, R3m).

## 2. The frozen commit and its hashes (A15)

### 2.1 The commit

| Item | Value |
|---|---|
| Frozen commit | `46a5e823059ed0756a20a97b8dfcf3aa588406d1` (46a5e82), 2026-10-18 10:27:12 −0400, the head of `claude/avmin-h3b` (pushed) |
| Its tree | `33c1162e57df4d02b7992f2f4d23bcd59a179a05` |
| Its parent | `40ff5bdc0e30b0d7a894790f3c5f55b77fb1a063` |
| On master as | `7e1dd8e2add4bac5841da62c7cb458b321554c4a` (7e1dd8e), the merge of opsbench PR #28 (parents 32e330c and 46a5e82), tree `b804de7a834a04ec391f7e20f915566f46f9d4b6` |
| What 7e1dd8e changes | `LABELLER.md`, `research/labeller.py`, `tests/test_labeller.py` only (`git diff --stat 46a5e82 7e1dd8e`). Every object in the table of 2.2 is the same at both commits |
| The calibration ran at | 46a5e82, from the snapshot worktree `_work\avmin-a6b` with a clean tree (predictions file, section 2.6). All 30 rows of the run's `results.jsonl` say commit `46a5e82`, `agentview_dirty` false |

### 2.2 Git object ids at 46a5e82

`git rev-parse 46a5e82:<path>`. They are equal at 7e1dd8e.

| Path | Kind | Object id |
|---|---|---|
| `agentview/` | tree | `1fc206989f2ade733c1666d87874138d202e5275` |
| `agentview/families.json` | blob | `276122604046848671b18be735064f3c812a3aee` |
| `agentview/decide/grade.py` | blob | `908aadd8b3c2c334f2887c965698d4c0f3b02831` |
| `opsim/` (the forward model AV-min imports) | tree | `dfa43be3b746cbff91bd0d345ca5260cb3943162` |
| `generators/` (the harness renders bundles with it) | tree | `ad7d5f3b660436545cbc5f0b0e53754a59d2b56f` |
| `validation/` | tree | `67b4da4067368cf9feffa12631279912591ea894` |
| `validation/validate.py` (the harness's gold calls `_floor` and `_truth_magnitudes`) | blob | `ae765f6bcfccbd2e187a7e9c83d77c195752d9f0` |
| `research/avmin_harness.py` | blob | `c7c26470ffc58ab6ed0943dd7a479e848aee3ccf` |
| `research/avmin_regrade.py` | blob | `49a461f83df072f6e95bc487014595818028728f` |
| `research/avmin_calibrate.py` | blob | `e1ec9449cebf76599c60706f895f294f0ed9bca4` |
| `research/avmin_tfit_rule.py` | blob | `9148b685cc489e1ce93abc8e621e0789684d2e00` |
| `research/avmin_diagnostics.py` | blob | `3125ef7e8646bc568066f5af28ac1562800da507` |
| `tests/test_avmin.py` | blob | `8f780d18dccf6e584971aa86fc7c4d5744c85212` |
| `tests/test_avmin_diagnostics.py` | blob | `fed9d88fd63e377eb79503026834864b05791d71` |

### 2.3 SHA-256 values

Files in git: `git show 46a5e82:<path> | sha256sum`. The `.gitattributes` rule `* text=auto eol=lf` makes a checkout's bytes the same as these.

| File | Bytes | SHA-256 |
|---|---|---|
| `agentview/families.json` | 13,038 | `d40b581da86912ad8eaaa2e9d41b7f2b2e1d35f8cf8fc8b95a0689b0d4ceb762` |
| `research/avmin_harness.py` | 58,626 | `341c7100ae42b21cfc681a54ae1f4893e89cd5397eb9af36650522c5671b14fb` |
| `research/avmin_regrade.py` | 30,561 | `2b6ce8367410276612d8f87bdba79830787920a923e2bf26511528b8be5ffbd7` |
| `research/avmin_calibrate.py` | 32,922 | `80264fad111e14038b260f497698ecd909ed2c781de969ba68e39a814c475771` |
| `research/avmin_tfit_rule.py` | 13,639 | `86c0cd7a95a0d5c968a088bc48bd5cbcbad7b343cb0bbe537a9b69f3ed394ca1` |
| `research/avmin_diagnostics.py` | 158,159 | `b3df42dcb0bff5be1a5b77fc7bfc40f5d63cb6ba1987e0e426a9224549203ddf` (as in the predictions file, section 2.6) |
| `validation/validate.py` | 42,307 | `a935b82827cb17608861b8b13c41c2eb7b5870a66394025927d592f8bf83767f` |
| `AVMIN.md` | 441,788 | `6488dd63eb037067905cbffadd911a1b4316e5e4aabd3bf0c3b88958ecead38c` |

**Outside git:** `D:\worldparts-data\avmin\gate\gate_run.py`, 42,314 bytes, last modified 2026-10-11 13:32:13 EDT. SHA-256 `41f09d80ad89e2b5ed695c80ace2257805162d84b35ca1ada317488fc8e6b31a` (`sha256sum D:/worldparts-data/avmin/gate/gate_run.py`, 2026-10-19). It equals the value AVMIN.md section 17j recorded. Its own k guard is not narrowed: it still allows 13000-13999 (section 8, point 4).

### 2.4 Archive hashes

Git 2.54.0.windows.1, in the opsbench checkout:

| What | Command | SHA-256 |
|---|---|---|
| **The AV-min-relevant tree** (63 files) | `git archive --format=tar 46a5e82 agentview opsim research/avmin_calibrate.py research/avmin_diagnostics.py research/avmin_harness.py research/avmin_regrade.py research/avmin_tfit_rule.py validation/validate.py \| sha256sum` | `1a7f75d3505db86679a58a90964ac6dfb86dfd92ce28a297e44d1bd653c21e42` |
| agentview/ alone (39 files) | `git archive --format=tar 46a5e82 agentview \| sha256sum` | `5f7384e637683380c9e3dbc7106cf1b29b7feebc210aa619e56a5e24a79a2548` |
| The whole commit | `git archive --format=tar 46a5e82 \| sha256sum` | `d34f19d7481bb9281a1bfa630542f41cd83970f594158696272d0065893dff28` |

- Each was run twice, with the same result.
- A tar from `git archive` holds the commit id and the commit time. So the hash is specific to 46a5e82: the same paths at 7e1dd8e give `7d14b015…f5467`. That the content is the same is shown by the object ids of 2.2.
- The "AV-min-relevant tree" is this record's choice: agentview/ (families.json included), the forward model it imports (opsim/), the five AV-min research tools, and the gate's floor code the harness calls. It is wider than the definition of a later change (2.6). Section 8, point 3 asks the owner to settle that.

### 2.5 agentview_hash

- **Value:** `24a30bce4ebcd6affc9e365a414b2b75eb553d023605629aac46e2a1bdc355db`. It has not changed since 8359d83 (predictions file, section 2.1).
- **How it is computed** (`agentview/decide/pipeline.py:101-112` at 46a5e82):
  - SHA-256 over the folder `agentview/`, walked in sorted order (directories by path, then file names in each), skipping `__pycache__`;
  - for each file ending `.py`, and for `families.json`: first its path relative to `agentview/`, with forward slashes; then its bytes;
  - no separators between entries.
  - decide writes it into every decision.json (`pipeline.py:217`). The harness records it with the commit and whether agentview/ was dirty (`avmin_harness.py:547-555`).
- **It reads the files on disk.** So it shows the working tree, not the commit. With `eol=lf` the two agree.
- **Recomputed here** from `git archive 46a5e82 agentview` (39 files: 38 `.py` and `families.json`), with the script in Appendix A: `24a30bce…55db`. The same at 7e1dd8e.
- **The calibration's records:** all 30 `cal__k*/decision.json` in `D:\worldparts-data\avmin\runs\h3b-a8-calibration-20261018\` carry this value.

### 2.6 What counts as a later change, and what it forces

**A later change** is any change, after 46a5e82, to (work plan A15; predictions file, section 2.1):
1. **anything under `agentview/`**, `agentview/families.json` included. A change there changes agentview_hash.
2. **the harness's gold, tol or grading code.** At 46a5e82 that is:
   - `research/avmin_harness.py:135-461`: the gold (`floor_tol`, `gold_from_task`, `gold_from_truth`), the gate's own tol (`read_gate_run`, `gate_identity`, `gate_runs_for`, `with_gate_tol`), the floor reading (`floor_gold`, `floor_reading`) and `apply_gate_tol`;
   - the two functions of `validation/validate.py` that the gold calls, `_floor` and `_truth_magnitudes` (this record's reading: they are the gold's code);
   - `research/avmin_regrade.py`, which re-applies the rules from a record (`regrade_record`, `regrade_documented`, `band_from_record`);
   - the grading itself, `agentview/decide/grade.py`, is under item 1.

**What it forces.** A later change forces a calibration rerun before any reported AV-min decision uses it (A15; PLAN 1.5):
- at the new commit, under a new run name, with the predictions file's rules unchanged (its predictions are not scored again);
- with the A6-style regression check on the fresh block again;
- with the owner's OK. The A8 run took 4.93 CPU-h, and its diagnostics 7.96 CPU-h (results note, section 6).

**Not a later change, as the work plan defines it:** a new file that changes none of the above (for example the reported-k runner, A14, or a shared k-list module), and the harness's other code (k guards, render, run). The work plan's critic (point 9) notes that this is an owner decision. So is `opsim/` (section 8, point 3).

### 2.7 T_fit is applied by the grading command

- decide's default T_fit is the search's constant, 1.5 (`agentview/__main__.py:47-50`, `pipeline.py:150-156`). T_fit is a grading setting (OD8b): it changes no fit and no agentview_hash.
- **So every reported AV-min decision in H3b is graded at T_fit 1.25.** Either decide runs with `--t-fit 1.25`, or its records are regraded with `research/avmin_regrade.py --t-fit 1.25`.
  - A regrade to a lower T_fit than the record's equals a decide at it (`avmin_regrade.py:18-28`; predictions file, section 3.1).
  - The calibration's own regrade: `$PY -P research/avmin_regrade.py --name h3b-a8-calibration-20261018-tfit --runs D:/worldparts-data/avmin/runs/h3b-a8-calibration-20261018 --t-fit 1.25 --no-gate-lookup`. It reproduced all 29 regradable records (results note, section 3).

### 2.8 How to check

From the opsbench checkout (read only):
- `git rev-parse 46a5e82^{tree}` gives `33c1162e…9a05`.
- `git rev-parse 46a5e82:agentview` gives `1fc20698…c627`; likewise each row of 2.2.
- `git show 46a5e82:agentview/families.json | sha256sum` gives `d40b581d…b762`.
- The archive commands of 2.4.
- `git archive 46a5e82 agentview | python -I -B avhash_from_tar.py` (Appendix A) gives `24a30bce…55db 39`.

## 3. The calibration's main facts (results note)

- **The run:** `h3b-a8-calibration-20261018` at 46a5e82, 2026-10-18 19:14:42 to 00:15:38 EDT, 4.93 CPU-h. The walk is complete: 38 slots in k13502-13576 gave 30 counted draws. The 8 uncounted slots are trains on a drive (R0 in this build).
- **T_fit 1.25.** The rule's grid {1.25, 1.5, 2, 3}, rate 0.05, no floor, cap 3, n = 29 (k13531 has no χ²_ν). No draw lies above 1.25: the largest χ²_ν is 1.191 (k13566), the median 1.008. So R1 fires nowhere (`tfit_rule.json`).
- **Decisions of the 30 counted draws at T_fit 1.25:** ACCEPT 19 (16 censored, 3 not), BAND_DEPENDENT 6, REJECT 3 (all R2m, "not determinable"), MARGIN_DEPENDENT 1, ERROR 1 (k13531).
- **The precondition (A11),** read by plant type (`reading-final.txt`):

| Plant type | Draws | Verdict | Why |
|---|---|---|---|
| station, every pump on a drive | 5 | PASS, kept | no read outcome |
| station, mixed | 8 | FAIL, excluded | k13531 ERROR (new defect); k13552 traced; k13571 not cleared |
| station, every pump DOL | 6 | FAIL, excluded | k13523 traced |
| DOL train, fixed | 5 | NOT CLEARED, excluded | k13534 not cleared (a cap) |
| DOL train, valve_flow | 6 | PASS, kept | k13538's REJECT stands |

- **The two traces** have one pattern: with the band check's fits continued, the band check's own grade becomes a REJECT. So those BAND_DEPENDENT outcomes rested on unconverged band-check fits (known issue 2).
- **Scores:** 23 of 29 scored predictions hit (4.7 misses expected, 6 seen). The verdicts' Brier score is 0.201 (0.227 expected).
- **The diagnostics** took 7.96 CPU-h, under the owner's hard limit of 14. Everything ran before T_R (2026-10-20 12:00Z).
- **The final check** (Sat Oct 24, 12:00Z, `--final`) has nothing left to read. It is still run then, as the rules say.
- **Still to come** (results note, section 7): a dated addition with the rest of section 19's "informed by" statistics (mask counts, censoring rows, expected Δχ² kinds), by Wed Oct 21. They move no value.

## 4. The owner's decision on k13531 (2026-10-19)

- **The defect** (results note, section 4): on k13531, a station with P1 direct on line and P2 on a drive, an LM step proposed a supply frequency at or below zero. `opsim/station.py:128-129` raised `ValueError`. The fit did not treat it as a failed evaluation, so it left the search. decide recorded ERROR (`pipeline.py:230-234`). It is not one of the six known issues. It happened on 1 of 30 counted draws, and on none of A6's and A6b's 20.
- **Decision (owner, 2026-10-19):** no fix and no rerun before the H3b freeze. The defect is listed for AV-min's next version. This is the re-plan's item 6, "No more AV-min engineering", approved about 11:30 EDT, which names "the k13531 crash" among the fixes not made; and the results note's recommendation (section 9, item 3).
- **Why it changes no verdict:** "station, mixed" is excluded by k13552's trace and k13571's "not cleared" as well. A fix would be a later change (2.6): a rerun of about 5 CPU-h, plus the regression check and about 8 CPU-h of diagnostics, and it would move the freeze.

## 5. The section 19 freeze table (A9)

- **Every row** of AVMIN.md section 19 at 46a5e82 (`git show 46a5e82:AVMIN.md`, lines 2771-2833; the rows are lines 2777-2833): 57 rows, in AVMIN.md's order.
- **"Calibrated"** is T_fit alone. **"As built"** means frozen as built at 46a5e82 under OD9. Where an owner decision set the value, it is named.
- **"Where set"** gives file:line at 46a5e82. Paths: `pipeline.py`, `band.py`, `grade.py` are in `agentview/decide/`; `search.py`, `interval.py`, `expected.py`, `classes.py`, `censor.py`, `noise.py`, `lm.py` in `agentview/fit/`; `world.py`, `drivers.py`, `build.py` in `agentview/model/`; `historian.py`, `ticket.py` in `agentview/parse/`; `__main__.py`, `speedups.py`, `families.json` in `agentview/`; `avmin_*.py` in `research/`.
- **"Pred. #"** is the row's number in the predictions file's section 3.3, which lists the same rows in another order.

| # | Row | Value at 46a5e82 | Status | Where set | Pred. # |
|---|---|---|---|---|---|
| 1 | T_fit (pooled χ²_ν) | **1.25** for R1. The search's own `T_FIT` stays 1.5 (stop target, F2's single rule, parsimony) | **Calibrated** (OD8 rule; OD8b) | search.py:21; pipeline.py:24, 31-40, 150-163, 728-735; avmin_regrade.py:18-28; results note section 3 | 1 |
| 2 | Per-tag fit check | Reported only (`fit_check.per_tag`) | As built | pipeline.py:738-745, 1366 | 2 |
| 3 | Parsimony reading | Absolute: "explains the data" = passes the fit check at the search's T_FIT 1.5 | As built | search.py:1136-1155; pipeline.py:274-278 | 3 |
| 4 | Parsimony count with a logged low source level | Fitted faults; the low level read from the logged source level is not counted | As built (owner, 2026-10-10) | search.py:26-28, 101-115; classes.py:160-167 | 4 |
| 5 | Pair screen S, K | S = 25 + 0.1 × the χ² of the best of none and the singles; K = 6 | As built | search.py:22, 819-827 | 5 |
| 6 | Pair screen value (F1) | min(Gauss-Newton prediction, scan); one direction; 7 scan points; ISO 9906 2B penalty excluded; build 3's top K by prediction kept | As built | search.py:23, 47-59, 1181-1329 | 6 |
| 7 | Pairs with no screen gain | Counted like any other pair (the optional item is not built) | As built | search.py:1181-1283 | 7 |
| 8 | F2: passing singles outside stage B's screen | Rounds of 8 Jacobians (`F2_JAC`), at most 4 (`F2_ROUNDS`), a stall at 0.02 (`CONV_DCHI2`); one second start of its own; a boundary refit whatever the distance | As built | search.py:62-75, 884-953; lm.py:19 | 8 |
| 9 | F2's scope | (a) as build 3: F2 acts on passing singles outside stage B's screen only; (b) the boundary refit of a protected single is **made whatever its distance** (not limited to "within ln 10 + S"); (c) no: a protected single that stays far does not enter the full pass | As built. **See section 8, point 1** | search.py:954-957; classes.py:269-279; pipeline.py:424 | 9 |
| 10 | Narrow refits (F3) | `NARROW_JAC` 4, `NARROW_ROUNDS` 4, `NARROW_FAR` ln 10, stall 0.02, second start at the documented centre. Not run by default (`--refit-readings off`) | As built | search.py:77-98, 972-1115; pipeline.py:26-30; __main__.py:43-46 | 10 |
| 11 | The narrow reading's grade | A narrow world is unresolved when not converged and more than ln 10 above its wide world; a reading such a world could change is not graded. Not run by default | As built | search.py:94-98, 1029-1067; pipeline.py:620-637 | 11 |
| 12 | Refit after an ISO 9906 2B projection | Every fit: refitted inside the shrunk box (4 Jacobians). Band refits: the next round in the whole band box from the projected point. Continued fits: as every fit | As built (A6 fixes) | search.py:300-320; band.py:273-307; pipeline.py:497-605 | 12 |
| 13 | Primary margin and Δχ² kind | Per claim on the expected Δχ²: R3 within power 0.10 (0.1319884); ACCEPT only beyond ln 3 (2.1972246); margin-dependent between; the observed Δχ² with a flag where no expected value is computed | As built (OD2 (c)) | search.py:20; pipeline.py:806-898; families.json:4-11 | 13 |
| 14 | The expected Δχ² | `EXP_WINDOW` 14.06; `EXP_JAC` 4; `EXP_ROUNDS` 2; `EXP_ROUNDS_MAX` 6; `EXP_RESOLVE` ln 10 (4.6051702); the target world's stop recorded (D3) | As built | expected.py:54-58; pipeline.py:889-895 | 14 |
| 15 | The band check | Trigger `df+slip`: \|Δf\| > 0.05 Hz or \|k_s − 1\| > 0.01 (`KS_TOL`). Band ±0.05 Hz with the slip at print. `BAND_JAC` 4, `BAND_ROUNDS` 4 a start, `BAND_STEPS` 4; `BAND_BUDGET_S` 900 CPU-s beyond max(2,700, the clock at the check's start); a second start at the band box's centre | As built (trigger: the owner's session, 2026-10-17) | band.py:63-90, 309-344; families.json:72-75 | 15 |
| 16 | The band check's grade | R2 at the band grades the lowest band world of the tight best's class the check found. An incomplete check is BAND_DEPENDENT: fits stopped; the tight best's χ²_ν above T_fit while the documented best's is not; a profile or expected Δχ² at the band cut by the budget; R3 at the band on a tight best above a band world of its class | As built (owner choice (i)) | pipeline.py:1018-1102; band.py:194-265 | 16 |
| 17 | The censor mark | An ACCEPT is censored when a G row binds a world it rests on: every class of the primary table, the margin's expected-Δχ² worlds, and the world R2 grades when it is a profile point below the best. Edge: 1e-6 of the box; the falling curve within 1e-3. f_irr: lower edge J, upper G; leak exponent: lower edge G | As built | censor.py:34-45, 81-148; world.py:392; families.json:52-92 | 17 |
| 18 | The world R2 grades on the primary reading | The lowest world of the best world's class the decide found, its own profile points included; strictly lower by the hydraulic χ², no noise floor. R1 and the margin read the best world | As built (owner (a), 2026-10-17) | pipeline.py:901-938; band.py:194-255 | 56 |
| 19 | Continued fits | Every full-pass world stopped on its Jacobian budget goes on: rounds of 4 Jacobians (`CONT_JAC`), at most 6 (`CONT_ROUNDS`), within 1,200 CPU-s from the stage's start (`CONT_BUDGET_S`); ends on convergence, another stop, a stall (0.02), a crossing (flagged) or its rounds; the lowest round of its class kept; never R4 | As built (owner (B), 2026-10-17) | pipeline.py:49-70, 497-605 | 57 |
| 20 | R3m (2·tol disjointness) | Not a reject reason. **Not built:** no record field; `grade.disjoint` exists but nothing in agentview calls it | As built. **See section 8, point 2** | grade.py:66-74; AVMIN.md section 17i, "Not built" | 18 |
| 21 | Sub-threshold reading | The ticket reading: every fitted world; a fault below its minimum magnitude drops out of the class | As built | classes.py:52-60, 170-192 | 19 |
| 22 | Primary setting | Documented: EN 50160 ±0.5 Hz, IEC slip 0.8-1.2 (0.7-1.3 below 1 kW), β 0.5-2.79, the boxes of families.json; a rejection checked at the second-answer band; wide and narrow not run by default | As built (OD1 (b)) | pipeline.py:26-30; __main__.py:39-46; families.json:52-92 | 20 |
| 23 | W_D assumption rows without a labeller counterpart | AVMIN.md section 7: filter share 0.05-0.5, a_dep 0.1-1.2, b_dep 0-0.31, f_irr 0-0.1, sleeve rate 0-0.05 a day, sleeve0 0-0.1 | As built | families.json:47-50, 82-85 | 21 |
| 24 | σ estimator, floor, deadband, VFD input variance | σ = 1.4826 MAD(second differences)/√6 per tag, floored at 10^−decimals/√12; exact tags max(10^−decimals, 0.001 × span)/√12 | As built | noise.py:20-22, 74-87, 168-175; search.py:487 | 22 |
| 25 | L_meas, L_cmd, event mask, outlier z | 10, 60, ±2 rows, 8 (and `FLOOR_Z` 20) | As built | noise.py:30-34 | 23 |
| 26 | Frozen SC runs ending in a jump (rule 5c) | Minimum run L_meas; jump threshold 2 deadbands; the event mask; offset_db 5; the "pump steps only" assumption stated | As built (owner, 2026-10-10) | noise.py:204-255; search.py:456-486 | 24 |
| 27 | Null-effect margin | 0.1319884 (`NULL_MARGIN`) | As built | search.py:24 | 25 |
| 28 | Natural-parameter margin past the plausible maximum | 1.25 × (worn pump, leak, check valve passing), flagged `out_of_range`, no refit | As built (owner, 2026-10-10) | world.py:439, 966-970; search.py:123-139 | 26 |
| 29 | Repeated autumn hour | Values as assigned; rows a repeated-hour reading could fall on are masked (`fold_rows`) | As built | historian.py:11-23; noise.py:121-126 | 27 |
| 30 | Biases | Profiled (per recalibration segment, by projection) | As built | pipeline.py:298-300; interval.py:72 | 28 |
| 31 | Search budgets | 12 Jacobians a fit by default (AVMIN.md's "max_nfev"), 6 in stage A (`SINGLE_JAC`); 2 starts (one Latin-hypercube second start); 2,700 CPU-s | As built | search.py:29, 227, 278, 868-874; __main__.py:52 | 29 |
| 32 | Speed-up B | `SHORT_JAC` 2; `SHORT_SCREEN` 2 × (ln 10 + S); `SHORT_RATE` 2; no name's best single forced on; on by default | As built | search.py:31-45, 674-740; speedups.py:17 | 30 |
| 33 | Unlogged-input reading | Reported only | As built | pipeline.py:791-801, 1303 | 31 |
| 34 | Harness gold tol for pickled draws | The gate's own tol where a finished gate run of the same draw gives one; else the A5.1 floor, R2b provisional (section 7) | As built | avmin_harness.py:135-171, 173-392, 443-461 | 32 |
| 35 | ACCEPTs that hold only under the gate's tol | Labelled `accepted_under_grader_tol`; the floor reading reported beside | As built (owner, 2026-10-12) | avmin_harness.py:395-441, 619-621 | 33 |
| 36 | Which gate run gives the tol | Finished runs only (`DONE.json`); full before the tol stage; the latest first; the identity checks | As built | avmin_harness.py:178, 216-256, 307-392 | 34 |
| 37 | R2m's threshold, DET_W | 0.2 | As built, not calibrated (OD7 (a)) | interval.py:42 | 35 |
| 38 | The setting R2m decides on | Documented: the primary setting's readings are profiled | As built (OD1 (b)) | interval.py:681-691; pipeline.py:222 | 36 |
| 39 | The interval's level and scaling | Δχ² 3.841 (`LEVEL`); no reduced-χ² scaling | As built | interval.py:46 | 37 |
| 40 | Borderline intervals | `BORDER_W` 0.02: labelled, reported apart; the rule still applies | As built (owner B, 2026-10-11) | interval.py:44, 751-758 | 38 |
| 41 | R2m when the fitted magnitude lands within the tol | Fires | As built | grade.py:49-52, 61 | 39 |
| 42 | R2m only when the names match | Yes | As built | grade.py:40-43 | 40 |
| 43 | The profile search | `FIRST_FRAC` 0.05; `STEP_FRAC` 0.1; `SIDE_EVALS` 6; `MIN_SIDE_EVALS` 1; `UV_SIDE_EVALS` 20; `ROOT_TOL` 0.02; `END_TOL` 0.01; `HUG` 0.1; `WALL` 5 | As built | interval.py:47-49, 59-64 | 41 |
| 44 | The early stop | On | As built | __main__.py:62-64; pipeline.py:225 | 42 |
| 45 | The margin stop | On; `MARGIN_W` 0.05 | As built (owner, 2026-10-13) | interval.py:43, 395; __main__.py:65-67 | 43 |
| 46 | The profile refits | `REFIT_JAC` 4; `REFIT_ROUNDS` 6; `FAR_LEVELS` 100; `FAR_RATE` 2; `MAG_ROUNDS` 30; the continuation start | As built | interval.py:50-58 | 44 |
| 47 | What shows a point lies outside | A converged refit only | As built | interval.py:90-93 | 45 |
| 48 | An undecided interval | Decided by its estimate W, and flagged | As built | interval.py:412-442, 761-777 | 46 |
| 49 | The interval's reference | The lowest χ² seen; `REF_FITS` 2; certified only by a converged fit with the fault free; a stalled reference fit does not certify | As built | interval.py:53, 86-94, 150-168 | 47 |
| 50 | The CPU budget inside the intervals | No R4: magnitudes not profiled are graded as in build 4, flagged. Inside the band check, a profile the budget cut makes the check incomplete | As built | interval.py:474-482, 602; band.py:38-44 | 48 |
| 51 | Ticket magnitudes that depend on refitted nuisances | The magnitude's range along the natural parameter's profile | As built | interval.py:21-25, 474-478 | 49 |
| 52 | A low level read from the logged source level | Not profiled; W bounded by the input-bias box's width over 3 m | As built | interval.py:98-99, 635-650 | 50 |
| 53 | Mask and model constants developed on reported items | offset_db 5, L_cmd 60, L_meas 10, the deadband-hold prediction, the VFD reconstruction; `TWIN_NEAR` 0.10; driver windows 5, 61 and 31 rows | As built | noise.py:30-31, 232; classes.py:316; drivers.py:20-22; search.py:487 | 51 |
| 54 | Budget stops and twins in R2 and R3 | Flagged only (`dchi2_kind`, `best_stop`, `magnitude_kind`), except R2b on the main reading, which grades the world of row 18 | As built | pipeline.py:613-618, 1181-1253, 1348-1362 | 52 |
| 55 | A record-start sensor offset inside the bias box | Counts, as fitted: the fault's own magnitude is compared with its minimum (pressure sensor: 2 × the stated accuracy, at most 6 ×) | As built | classes.py:45-60; ticket.py:150-154 | 53 |
| 56 | Generator-derived wide rows | a_dep 0.1-1.2, b_dep 0-0.31 and the UV window drift 0 to −10 % a month, in the wide setting and, as G rows, in the documented one; c_tss × capture held at 1.5e-3 × 0.91 | As built | families.json:46-48, 81-83, 94-98; build.py:24-25 | 54 |
| 57 | Pair coverage | Only the best variant of each name enters the pair stage | As built | pipeline.py:361-363; search.py:625-667 | 55 |

## 6. The plant-type exclusions (A12)

### 6.1 The five types, by SCOPE-H3A's plant fields

- **The fields** are those of a SCOPE-H3A record (H3a 6.5, item 3): `archetype`, `control` and `drive`, the last a list with one true/false per unit (true: the unit is on a drive).
- **The types** are exactly `plant_type()` of the precondition reader, `pilots/predictions-avmin-h3b-calibration-2026-10-17/precondition_read.py`, lines 105-119 (sha256 `d0165a4f0bd245d5fdc728022324e5e021319283801eeed76ea28fb04dc6e6fe`):

| Type | archetype | control | drive (per unit) | Precondition | In H3b |
|---|---|---|---|---|---|
| station, every pump on a drive | `station` | any | not empty, every unit true | PASS | **kept** |
| station, mixed | `station` | any | at least one true and at least one false | FAIL | **excluded** |
| station, every pump DOL | `station` | any | no unit true (an empty list included) | FAIL | **excluded** |
| DOL train, fixed | `train` | `fixed` | no unit true | NOT CLEARED | **excluded** |
| DOL train, valve_flow | `train` | `valve_flow` | no unit true | PASS | **kept** |

- **Outside AV-min's supported scope** (R0 in this build, never a type): a train with any unit on a drive, and a train whose control is `vfd_flow`. H3a 6.5, item 2 calls the rest "supported".
- **Decided by these fields only.** The template (k mod 8) and, on stations, whether P1 is on a drive are reported within each type and decide nothing. Fault type cannot be excluded (work plan A12).
- **The decision:** OD29, owner, 2026-10-19, about 11:00 EDT: yes (re-plan, "Status"). It takes the precondition's three exclusions (results note, section 9, item 1).

### 6.2 What the exclusions bind

They bind H3b's uses of AV-min's decisions (predictions file, section 4.6; results note, section 9):
- **E4 (false rejection).** The frame takes only supported k of the two kept types, in the E4 order (work plan E4a). v1 reports draws 1-60 (re-plan, item 4). The type of an E4 k comes from E4's own scope tool, by the same fields and the same definitions.
- **E3 W.** W is read only on subsample k of the two kept types. In v1 W runs at HEAD only; W at 0bc65c2 moves to stage 2 (re-plan, item 5).
- **E2, AV-min's sensitivity.** AV-min's E2 reading is made on "DOL train, valve_flow" draws. On "DOL train, fixed" draws AV-min's decisions are reported apart, as an excluded type. The frame (DOL trains, both controls), the screen and the labeller are not changed by OD29. This is this record's reading of OD29 (section 8, point 6).
- **Not bound:** the labeller (Y), census X and the screen (Z). The precondition tests AV-min only.
- **All five types are shown** in the paper with their precondition results, never only the kept two (re-plan).

### 6.3 The O21 replacements (E3d)

**The rule, as H3a fixes it** (H3a 6.5, item 8, and O21):
- H3b may leave subsample k out of the E3 Y and W analyses only by plant type, under the precondition rule, using only the plant fields of `SCOPE-H3A.jsonl` (HEAD's).
- A drop never removes an H3a job. Every sealed job runs, and dropped k stay in the X and Z tables.
- Each dropped k is replaced: the scope continues in the `E3-sub` order by the same batch rule, and each supported k of a kept type is taken until the count is back at 23.
- The replacements are fixed in H3b, before unsealing. Their census X and screens run after the H3b entry, in the stage-1 window, and are reported as post-H3b runs.
- In stage 1 no other k is ever added or removed.

**How H3b applies it** (Sat Oct 24, work plan E3d):
1. Read the 23 subsample k's plant fields from `SCOPE-H3A.jsonl`, and type each by 6.1.
2. Each k of an excluded type is dropped from the analyses that OD29 binds (section 8, point 5).
3. Walk the `E3-sub` order past the last subsample k. Take each supported k of a kept type until the count is 23. Skip and list a k with no clean draw, an unsupported one, or one of an excluded type.
4. If the scoped batches hold too few such k, another scope batch is needed before unsealing. Only the run operator can run it (work plan, critic point 13).

**A rough size, for planning only.** In the calibration, 11 of 38 in-scope slots were of a kept type. At that share, 23 kept-type k need about 80 in-scope k of the order, so more than one batch of 60.

**The named replacements: placeholder, to be filled on Sat Oct 24.**

| Subsample k dropped | Its type | Replacement k | Its type |
|---|---|---|---|
| [Sat Oct 24] | | | |

## 7. The gold tolerance for the 46 E3 draws and for E4 (A13)

**The rule** (OD22; the owner's decision of 2026-10-12; AVMIN.md section 19 rows 34-36 here):
1. **The gold of a census draw** is made by the harness from the pickle (`gold_from_task`, `avmin_harness.py:148-162`): the drawn faults and their magnitudes, each with the gate's A5.1 floor as its tol (`validation.validate._floor`; `tol_source` `harness_tol_floor`). The floor is a lower bound on the gate's own tol, max(3 SD, floor).
2. **So an R2b against the floor is provisional.** Records mark it (`provisional_R2b`, `avmin_harness.py:619-621`), and summaries say "R2b provisional: harness floor tol".
3. **Where a finished full gate of the same draw gives a tol, that tol decides** (`tol_source` `gate`). It is applied by a regrade, never by rerunning AV-min: `avmin_regrade.py --t-fit 1.25 --gate-run <the full gate run> --no-gate-lookup`. Only finished runs count (`DONE.json`), and the gate run must pass the identity checks (bundle files, gold names and values, the pickle when known).
4. **Beside every count under a gate tol, the floor reading is reported.** An ACCEPT that the floor alone would reject is labelled `accepted_under_grader_tol` (the owner's decision of 2026-10-12).
5. **W and E4 are also reported without R2b-only rejections.** This record reads "R2b-only" as a REJECT whose only reason is R2b. A BAND_DEPENDENT outcome stays in its own row in both readings, since outcomes are never pooled (OD23).
6. **Draws are regraded when full gates finish.** The regrade fits nothing. A regraded line that needs a band check its record does not hold (NEEDS_RERUN) is decided again at 46a5e82, as the predictions file's section 2.5, step 2 does for T_fit.

**For E4** (HEAD census draws, stage 1): no full gate runs on them in stage 1. So every E4 gold has the floor, and every E4 R2b is provisional. E4's raw rate is reported with and without R2b-only rejections.

**For the 46 E3 draws** (23 subsample k at both versions):
- each draw keeps the floor unless a full gate of that draw (H3a 6.6) has finished and gives a tol;
- H3a's full-gate outputs can be read only after unsealing (H3a 7.7). How the regrade reads them is for the reported-k runner (A14) to show;
- v1 reads W at HEAD only. At 0bc65c2 (stage 2) the floor is computed by the frozen commit's `validate.py` on the 0bc65c2 task. A14's stage-2 path should say so.

**The calibration** used the floor everywhere: `--no-gate-tol` in the run and `--no-gate-lookup` in the regrade. No R2b REJECT occurred there; two BAND_DEPENDENT outcomes were on R2b (k13520, k13523).

## 8. Open points for the owner

1. **F2's scope, row 9: a wrong line in the predictions file.** Its section 3.3, row 9, reads "(b) made: a protected single's boundary refit only when it ends within ln 10 + S". The code at 46a5e82 makes that boundary refit whatever the distance (`classes.py:269-279`; AVMIN.md section 17h, F2). AVMIN.md's own words are "(b) made". The frozen value is the code's, so nothing changes in any run. *Recommended:* a dated correction note in the predictions file (its section 7, item 11 asks for one), and this table's wording in H3b.
2. **R3m, row 20: "reported only" in section 19, but not built.** No record carries it (AVMIN.md section 17i, "Not built"). *Recommended:* H3b says "not built; not a reject reason".
3. **What a later change covers.** As defined (2.6), it leaves out `opsim/` (the forward model AV-min fits with; k13531's error came from there), the harness's render path (`generators/`) and new runner files. *Recommended:* count a change to `opsim/` as a later change too; the archive hash of 2.4 covers it. A14 must render with the frozen commit's writer, and show it reproduces frozen decisions (work plan A14).
4. **gate_run.py's guard is not narrowed.** It still allows 13000-13999, and the H3b skeleton (line 116) says "narrowed and hashed". AVMIN.md section 17j proposed a rule for the H3b record: a gate run only with `--expect-root` at a worktree whose `check_k` is the narrowed one. *Recommended:* state the guard as not narrowed (as H3a 3.3.6 records), adopt that rule, and plan no `gate_run.py` run in H3b v1.
5. **Which E3 analyses a drop covers, and what O21 then adds.** H3a lets H3b drop k from "the E3 Y and W analyses". The precondition concerns AV-min only. *Options:* (a) drop the k from W only, keep Y on all 23, and replace for W; replacements then need Y too, for the W-against-Y analysis; (b) drop from Y and W, and replace for both. The re-plan's "about 8 draws" for W assumed no replacement. This needs a decision by Sat Oct 24, with its stage-1 CPU (census X, screens, the labeller and AV-min on about 15 replacement k).
6. **E2 under OD29.** This record reads OD29 as binding AV-min's E2 reading only (6.2). The frame keeps fixed DOL trains for the screen and the labeller. Please confirm.
7. **Full gate or tol stage.** OD22 says "a finished full gate". The harness's lookup also takes a tol-stage run when no full run exists. *Recommended:* regrades name the full run with `--gate-run` and pass `--no-gate-lookup` (rule 3 of section 7).
8. **"R2b-only"** as read in section 7, item 5: please confirm.
9. **T_fit's carrier.** decide's default is 1.5. Every reported run must apply 1.25 (2.7). The A14 runner and the jobs builder (S1) should check it.

## 9. How this file was made, and sealing

- **Read-only git** in the opsbench checkout: `git show`, `git ls-tree`, `git rev-parse`, `git diff --stat`, `git log`, `git archive` to stdout piped to `sha256sum` or to the Appendix A script. Nothing was checked out, edited or committed there.
- **Files read:** the work plan, the re-plan, the study plan (E2-E4), the predictions file (sections 2.1, 2.5, 2.6, 3, 4.6, 8), the results note and its result files, the precondition reader, `LABELLER-H3B-FROZEN.md`, and the calibration's own records under `D:\worldparts-data\avmin\runs\h3b-a8-calibration-20261018\` (decision.json hashes and `results.jsonl` code fields).
- **H3a's record:** a search for "O21" in `paper/`, and a read of PREREG-H3A.md lines 605-649 (section 6.5). Line 619 there names one of the closed folders of H3a 7.1. Nothing else of the record was read.
- `gate_run.py` was hashed and listed for its size and date, not opened.
- **No closed folder** of H3a 7.1 was opened, listed or searched, and their parent was not listed. `SCOPE-H3A.jsonl` was not opened. No run, no seal.py subcommand, no process command line, no download.
- **CPU:** seconds (two hash scripts at 1 BLAS thread).
- **Changed on 2026-10-22** for publication, wording only, on the PREREG-H3B branch (`claude/h3b-prereg`): the opening paragraph no longer gives the local path of the opsbench checkout, and the last item of 6.2 cites the re-plan alone. No value, rule, hash or file:line citation in this record changed. Nothing sealed was opened, listed or searched for the change.

## Appendix A: recomputing agentview_hash from git

Usage: `git archive 46a5e82 agentview | python -I -B avhash_from_tar.py`. It prints the hash and the number of files hashed (39). This is the script used, with its docstring cut to one line.

```python
"""agentview_hash (agentview/decide/pipeline.py:101-112 at 46a5e82) from a tar of agentview/ on stdin."""
import hashlib, posixpath, sys, tarfile

tf = tarfile.open(fileobj=sys.stdin.buffer, mode="r|")
files = {}
for m in tf:
    if m.isfile():
        assert m.name.startswith("agentview/"), m.name
        files[m.name[len("agentview/"):]] = tf.extractfile(m).read()
by_dir = {}
for rel in files:
    d, f = posixpath.split(rel)
    if "__pycache__" not in d and (f.endswith(".py") or f == "families.json"):
        by_dir.setdefault(d, []).append(f)
h, n = hashlib.sha256(), 0
for d in sorted(by_dir):  # '' (agentview itself) first, as os.walk's root sorts first
    for f in sorted(by_dir[d]):
        rel = posixpath.join(d, f) if d else f
        h.update(rel.encode())
        h.update(files[rel])
        n += 1
print(h.hexdigest(), n)
```

- The order matches `sorted(os.walk(...))` because agentview/ has one level of subfolders (decide, fit, model, parse), all lower-case.
