# AV-min H3b calibration (A8) and precondition test (A11): results (2026-10-19)

**A pre-registered run.** The rules and predictions are `PREDICTIONS-AVMIN-H3B-CALIBRATION-2026-10-17.md` (PR #112). Its dated note before the run is section 2.6 (PR #114), pushed at 19:14:33 EDT, 9 seconds before the run started. The code is opsbench 46a5e82, AV-min's frozen commit (agentview_hash `24a30bce…`). Every number below comes from the files in `results-avmin-h3b-a8-2026-10-19\` beside this note. This note does not change the predictions file. Anything found wrong in that file goes in a dated correction note (section 7, item 11).

## In short

- **T_fit is 1.25.** No draw lies above it, and the regrade at 1.25 reproduces all 29 regradable records.
- **Decisions of the 30 counted draws, at T_fit:**
  - ACCEPT 19 (16 censored, 3 uncensored);
  - BAND_DEPENDENT 6;
  - REJECT 3 (all R2m: "not determinable");
  - MARGIN_DEPENDENT 1;
  - **ERROR 1** (k13531, a new AV-min defect: section 4).
- **The precondition excludes 3 of the 5 plant types.**

| Plant type | Draws | Verdict | Why |
|---|---|---|---|
| station, every pump on a drive | 5 | **PASS, kept** | no rejection |
| station, mixed | 8 | **FAIL, excluded** | k13531's ERROR (a new defect), k13552 traced, k13571 not cleared |
| station, every pump DOL | 6 | **FAIL, excluded** | k13523 traced |
| DOL train, fixed | 5 | **NOT CLEARED, excluded** | k13534 not cleared (a cap) |
| DOL train, valve_flow | 6 | **PASS, kept** | k13538's REJECT stands |

- **Scores:**
  - 23 of the 29 scored items hit; 6 miss, against 4.7 expected (section 8).
  - The Brier score of the five verdicts is **0.201**. The model expected 0.227, and a forecast of 0.5 everywhere scores 0.250.
  - The predictions about the precondition hit: 3 types excluded (P15, predicted 3.0, 2-4) and 2 outcomes traced (P14, 1-7).
- **CPU:**
  - the calibration took 4.93 CPU-h, under P12's range (5.67-9.12);
  - the diagnostics took 7.96 CPU-h, under the owner's hard limit of 14 and inside the estimate of 7-13.
- **For the owner** (section 9):
  - OD29 takes the exclusions;
  - whether k13531's defect gets a fix and a calibration rerun. Recommended: not now. It changes no verdict: "station, mixed" is excluded by k13552 and k13571 as well.

## 1. What ran

- **The calibration.**
  - Run `h3b-a8-calibration-20261018`, the command of section 2.1 with that name, from the snapshot worktree `_work\avmin-a6b` at 46a5e82.
  - It ran on the courtesy runner, as one job at 1 worker, at idle priority with BLAS at 1 thread.
  - It started 2026-10-18 at 19:14:42 EDT and ended at 00:15:38: 5.0 h wall, and 17,754 CPU-s for the job's process tree (4.93 CPU-h). The decides' own sum (`cost.cpu_s`) is in `calibration.md`.
  - The 9-hour pause line was never reached.
- **The steps of section 2.5:**
  1. The T_fit rule (`tfit_rule.json`).
  2. The regrade at 1.25 (`regrade-tfit-summary.md`).
  3. The classifier (`classify.txt`).
  4. The list of applicable diagnostics (`applicable.txt`, `applicable.json`). It was committed and pushed as 8200451 at 00:18:27, before the first diagnostic started at 00:19:25.
  5. The diagnostics: 16 lines of attempt 1 from 00:19 to 02:31, then 2 lines of attempt 2 (the cap doubled) from 02:32 to 04:10.
  6. The precondition reading (`reading-final.txt`, `reading-final.json`).
- **Timing.** Everything ran before T_R (2026-10-20T12:00Z). H3a's sealed runner was not paused, its control folder was not touched, and by R6 nothing here counts toward amendment 1's cap.
- **The regression check** (section 4.8) is the A6b rerun at 46a5e82 (PR #113), a go.

## 2. The walk

- **Slots:** 38 slots in k13502-13576 gave 30 counted draws. The walk is complete. The generator checks are inside their ranges: slots 37-44, last k 13574-13587.
- **The 8 uncounted slots** are all trains on a drive (R0 in this build): k13502, 13546 and 13550 (vfd_flow); k13514 and 13570 (valve_flow); k13518, 13522 and 13558 (fixed). No k lacked a clean draw.
- **Counted, by type:**
  - stations 19 (range 18-22): every pump on a drive 5, mixed 8, every pump DOL 6;
  - DOL trains 11: fixed 5, valve_flow 6.
  - Each type's count is inside its check range.
- **Templates:** j0 10, j2 5, j3 9, j6 6. `walk.json` and `slots.jsonl` give every slot.

## 3. T_fit and the decisions

- **T_fit:** the rule's grid {1.25, 1.5, 2, 3}, with n = 29. k13531 has no χ²_ν: it is an ERROR, left out by K1.
  - No draw lies above any grid value. The largest χ²_ν is 1.191 (k13566), and the median is 1.008.
  - So T_fit is 1.25, and R1 fires nowhere.
- **The regrade at 1.25** changes no decision or reason. One flag's text changes: k13571's "band check incomplete" now names T_fit 1.25. No draw needs a rerun.
- **Decisions by plant type,** each row on its own and never pooled. The borderline R2m (the classifier's "not determinable") has its own column.

| Plant type | ACCEPT (censored / not) | REJECT R2b | R2m, not determinable | MARGIN_DEPENDENT | BAND_DEPENDENT | ERROR |
|---|---|---|---|---|---|---|
| station, every pump on a drive (5) | 5 (3 / 2) | 0 | 0 | 0 | 0 | 0 |
| station, mixed (8) | 4 (4 / 0) | 0 | 0 | 0 | 3 | 1 |
| station, every pump DOL (6) | 4 (4 / 0) | 0 | 0 | 0 | 2 | 0 |
| DOL train, fixed (5) | 1 (1 / 0) | 0 | 2 | 1 | 1 | 0 |
| DOL train, valve_flow (6) | 5 (4 / 1) | 0 | 1 | 0 | 0 | 0 |
| all (30) | 19 (16 / 3) | 0 | 3 | 1 | 6 | 1 |

- **The BAND_DEPENDENT reasons:** R2m on k13504 and k13552, R2b on k13520 and k13523, R3 on k13534, and R2a on k13571. k13571's band check is incomplete (a failed band refit); the other five are done, and their tight best fails to survive.
- **The classifier** (`classify.txt`):
  - the 3 REJECTs are "not determinable": k13530 "best world did not converge"; k13538 and k13554 "undecided";
  - k13526 is MARGIN_DEPENDENT, "between power 0.10 and …";
  - k13531 is "other / error".
- **The per-draw table** is `per-draw.md`. Its columns: the decision, the classifier's label, how far R2 graded below the best world, the continued fits (gap and how each ended), the band check, the diagnostics and the precondition. Each draw's full record is `D:\worldparts-data\avmin\runs\h3b-a8-calibration-20261018\cal__k<k>\decision.json`.
- **Owner decisions (a) and (B) in the run:**
  - **(a):** R2 graded a world below the best world on 16 draws, 11 of them by 0.01 or more. The largest gaps are k13571 (1,005), k13506 (28.9) and k13504 (2.42).
  - **(B):** the continuation ran on 24 of the 30 draws.
  - The extreme case is k13571. Its best world's continued fit fell 694.8 and ended on its rounds, still unconverged. It is the largest stuck fit seen so far.

## 4. A new defect: k13531 (ERROR)

- **The draw:** a station with two faults (j3), P1 direct on line and P2 on a drive, so "station, mixed".
- **What happened:** the decide stopped 0.45 CPU-s into step 4, "fit none and singles". In the first fits, an LM step proposed a pump supply frequency at or below zero. `opsim/station.py` (`simulate_station`, line 129) raised `ValueError: station: a running pump has a non-positive supply frequency`. The fit (`agentview/fit/problem.py`, `world.simulate`) did not treat that as a failed evaluation. So the exception left the search, and decide recorded ERROR with its traceback.
- **What it is:** not one of the known AV-min defects of section 4.2. Under K2 it is a new-defect outcome, and it fails its plant type with no diagnostic. Section 8, item 3 applies: "A fix and a rerun of the calibration need the owner's OK."
- **How often:** 1 of 30 counted draws (P10 gave no such outcome a probability of 0.74). On A6's and A6b's 20 fresh-block draws it never happened.
- **A fix** would change agentview, for example a parameter bound on the drive frequency, or a failed evaluation in place of an exception. That forces a calibration rerun (A15) and the A6-style regression check again.

## 5. The precondition (A11)

**The list of applicable diagnostics** is `applicable.txt`, committed before any diagnostic ran. 16 lines apply to 9 outcomes:
- continued_fit on all 9;
- certified_reference on 6 (k13520, 13523, 13530, 13538, 13552, 13554);
- pairs_all on k13523 (its pair screen left 43 pairs unfitted).
- **k13504** (BAND_DEPENDENT on R2m, station, every pump DOL) has no applicable diagnostic, so it stands.
- **k13531** is the new-defect outcome.

**Results** (`diagnostics.jsonl`, `reading-final.txt`). All 18 lines name commit 46a5e82. Every continued_fit and certified_reference line replayed its record's search (replay ok, 17 lines); pairs_all runs a decide of its own and has no replay.

| Outcome | Plant type | Diagnostics | Result |
|---|---|---|---|
| k13504 BAND_DEPENDENT (R2m) | station, every pump DOL | none apply | stands |
| k13520 BAND_DEPENDENT (R2b) | station, mixed | continued_fit, certified_reference: both done, BAND_DEPENDENT (R2b) | stands |
| k13523 BAND_DEPENDENT (R2b) | station, every pump DOL | continued_fit done -> **REJECT (R2b)**; certified_reference and pairs_all done, BAND_DEPENDENT | **traces** |
| k13526 MARGIN_DEPENDENT | DOL train, fixed | continued_fit done, MARGIN_DEPENDENT | stands |
| k13530 REJECT (R2m) | DOL train, fixed | both done, REJECT (R2m) | stands |
| k13531 ERROR | station, mixed | none | new defect |
| k13534 BAND_DEPENDENT (R3) | DOL train, fixed | continued_fit unresolved on attempt 1 and on attempt 2 | **not cleared** |
| k13538 REJECT (R2m) | DOL train, valve_flow | both done, REJECT (R2m) | stands |
| k13552 BAND_DEPENDENT (R2m) | station, mixed | continued_fit done -> **REJECT (R2m)**; certified_reference done, BAND_DEPENDENT | **traces** |
| k13554 REJECT (R2m) | DOL train, fixed | both done, REJECT (R2m) | stands |
| k13571 BAND_DEPENDENT (R2a) | station, mixed | continued_fit unresolved on attempt 1 and on attempt 2 | **not cleared** |

- **The two traces** have one pattern.
  - In each, continued_fit's re-decide continues the band check's fits with the round caps raised. With those fits continued, the band check's own grade at the second-answer band becomes a REJECT, so the outcome becomes a REJECT.
  - k13523's tight best stalled. k13552's tight best converged.
  - The development test on A6b's k13088 (section 2.6 of the predictions) showed the same pattern.
  - So these BAND_DEPENDENT outcomes rested on the band check's unconverged fits (known issue 2).
- **The two not cleared** were stopped by a cap, both times inside the band check:
  - **k13534:** attempt 1 used 2,963 CPU-s; the band check's fits stopped on the CPU budget before a band refit of the trim world. Attempt 2 used 5,633 CPU-s with the cap doubled.
  - **k13571:** attempt 1 used 3,200 CPU-s; the band check's fits stopped before its table. Attempt 2 used 5,844 CPU-s.
  - Neither rests on a world the procedure cannot finish (section 4.3), or on a graded point whose certified_reference did not finish (section 4.4).
- **The verdicts** are in "In short". The verdicts reported by template, and on stations by P1's drive, are in `reading-final.txt`: they decide nothing.
- **The final check** (Sat Oct 24, 12:00Z, `--final`) has nothing left to read, since every applicable line is final. It is run then as the rules say.

## 6. CPU (section 7, item 7)

- **The calibration:** 4.93 CPU-h for the job (process tree), 5.0 h wall. Per draw, the decides' `cost.cpu_s` ran from 0.45 CPU-s (k13531) to 1,515 CPU-s, with a median of 518 (`calibration.md`).
- **The diagnostics,** from the lines' `cpu_s` (pairs_all's includes its decide): 7.96 CPU-h.
  - continued_fit: 3.27 on attempt 1, 3.19 on attempt 2;
  - certified_reference: 1.29;
  - pairs_all: 0.21.
  - The 14 CPU-h limit stopped no line.
- **This night's total:** 12.9 CPU-h. None of it counts toward H3a amendment 1's cap: everything ran before T_R.

## 7. The section-19 "informed by" statistics (section 7, item 6)

- `calibration.md` gives χ²_ν per tag kind, σ_est/σ_gen, the class gaps and the margins.
- The band check ran on 9 draws: the 6 BAND_DEPENDENT and the 3 REJECTs (k13530, k13538 and k13554). On the 3 REJECTs it is done, and its tight outcome is REJECT, so they stay REJECT.
- The rest of item 6 follows in a dated addition by Wed Oct 21: mask counts, the censoring rows, and the expected Δχ² kinds.

## 8. Scores (section 6.4)

**Misses (6 of 29; 4.7 expected):**

| # | Prediction | Value (10-90 %) | Observed |
|---|---|---|---|
| P4 | REJECT, with any ERROR | 8.77 (5-12) | 4 (3 REJECT + 1 ERROR) |
| P6 | BAND_DEPENDENT | 1.80 (0-3) | 6 |
| P8b | REJECT records classed "tolerance" (R2b) | 2.25 (1-4) | 0 |
| P10 | No counted draw ends in R0, R4, ERROR, OUT_OF_SCOPE or NO_RECORD | probability 0.74 | false (k13531) |
| P12 | CPU of the job | 7.33 (5.67-9.12) | 4.93 |
| P18 | Read outcomes, station, every pump on a drive | 2.90 (1-5) | 0 |

**Hits (23):**

| # | Value (10-90 %) | Observed |
|---|---|---|
| P1 ACCEPT | 16.00 (12-21) | 19 |
| P2 ACCEPT censored | 11.72 (8-16) | 16 |
| P3 censored share | 0.73 (0.58-0.88) | 0.84 |
| P5 MARGIN_DEPENDENT | 3.43 (1-5) | 1 |
| P7a ACCEPT, stations | 10.60 (7-14) | 13 |
| P7b ACCEPT, DOL trains | 5.40 (3-8) | 6 |
| P8a "not determinable" | 3.39 (1-5) | 3 |
| P8c tie, witness, near-minimum win | 2.09 (0-3) | 0 |
| P9 largest χ²_ν | median 1.20 (1.11-18.8) | 1.191 |
| P11 T_fit = 1.25 | probability 0.83 | true |
| P14 read outcomes that trace | 4.05 (1-7) | 2 |
| P15 plant types excluded | 3.02 (2-4) | 3 |
| P16 no station type excluded | probability 0.044 | false |
| P17 some DOL-train type excluded | probability 0.78 | true |
| P19 traced, every pump on a drive | 0.83 (0-2) | 0 |
| P20 read, station, mixed | 4.60 (2-7) | 4 |
| P21 traced, station, mixed | 1.33 (0-2) | 1 |
| P22 read, station, every pump DOL | 2.26 (1-4) | 2 |
| P23 traced, station, every pump DOL | 0.65 (0-1) | 1 |
| P24 read, DOL train, fixed | 2.71 (1-4) | 4 |
| P25 traced, DOL train, fixed | 0.75 (0-1) | 0 |
| P26 read, DOL train, valve_flow | 1.53 (0-2) | 1 |
| P27 traced, DOL train, valve_flow | 0.49 (0-1) | 0 |

**The verdicts' Brier score: 0.201** (expected 0.227).
- The forecasts of P(excluded) were 0.63, 0.79, 0.55, 0.61 and 0.45, in the order of the table in "In short".
- The outcomes were 0, 1, 1, 1 and 0.

**Reported, not scored:**
- read outcomes not cleared: 2, against 1.02 (0-2);
- R1 at T_fit: 0, against 0.6 (0-1).

**What the misses say:**
- The decide gave BAND_DEPENDENT where the model expected REJECT (P4, P6, P8b): no outcome was a plain R2b REJECT.
- The all-drive stations had no rejection at all (P18).
- The CPU came in below its range, as FRESH2's and A6's did (P12).
- The crash (P10) is the new defect of section 4.

The earlier columns of section 6.5 (the reading, the hybrid, K5 as approved, the draft, K5a, the first version) are not scored. Their values for P14-P17 and the verdicts can be read from the predictions file against the observed values above.

## 9. What changes the plan (predictions section 8)

1. **Station types are excluded** (item 1, the predicted case). OD29 takes the exclusions: "station, mixed", "station, every pump DOL" and "DOL train, fixed". E3 W and E4 then rest on the kept types, with smaller bounds:
   - "station, every pump on a drive", 5 draws;
   - "DOL train, valve_flow", 6 draws.
2. **Both DOL-train types excluded** (item 2): no. "DOL train, valve_flow" is kept, so E2's M1/M1b frame is not lost on that count. Whether E2 needs the fixed trains is for OD29.
3. **A new-defect outcome** (item 3): k13531.
   - A fix and a calibration rerun need the owner's OK.
   - **Recommendation: no fix or rerun before the H3b freeze.** "Station, mixed" is excluded whatever the fix does: k13552's trace and k13571's not-cleared stand on their own, and the decide is deterministic, so a rerun at an agentview that differs only by the fix would very likely give them again.
   - A rerun costs about 5 CPU-h, the regression check and about 8 CPU-h of diagnostics, and it would move the freeze.
   - The defect goes on the list for AV-min's next version.
4. **The cap binds** (item 4): no.
5. **The job's CPU passes 9 CPU-h** (item 5): no. S1's stage-1 table takes AV-min's unit cost from this run, about 590 CPU-s a counted draw.
6. **The diagnostics' hard limit** (item 6): not reached (7.96 of 14 CPU-h). Everything was read by Mon Oct 19.

## 10. Dated addition, 2026-10-20

This adds what section 7 promised by Wed Oct 21, and the owner's decisions since the note. Nothing above is edited.

- **Source.** `item6_stats.py` (read-only, standard library, a few seconds) read the 30 counted draws' `decision.json`, the run's `calibration.json` and the regrade at T_fit 1.25 (`regrade.jsonl`). Its output is `item6-stats.txt`. Both are in the results folder. "txt §n" below is that file's section n.
- **T_fit.** The records were decided at T_fit 1.5. On all 29 regradable records the regrade at 1.25 gives the same decision and reason rules (txt §0); k13531, the ERROR, is not regradable. So the statistics hold at 1.25.
- **Reported only.** Every statistic here moves no value (predictions, section 3.3).

### 10.1 The rest of item 6

1. **χ²_ν per tag kind and σ_est/σ_gen.** Already in `calibration.md` (section 7). Nothing new here.

2. **Mask counts** (rows 23-24 of the predictions' section 3.3; `masks`; txt §1). Each draw's counts sit beside its χ²_ν and N in the txt. No relation is computed. Rows masked over the 30 draws (k13531's masks included):
   - dropouts 9,325 (148-429 a draw);
   - frozen runs on drivers 14,396 (`frozen_driver_rows`; 0-1,027, nonzero on 29 draws);
   - event rows 954 (3-58);
   - frozen 604 (7-28);
   - over range 321, on 10 draws (191 on k13555);
   - fold rows 484, on 4 draws (121 each);
   - floor 150, on 29 draws;
   - outliers 51, on 7 draws (25 on k13563);
   - frozen command rows 1,563, on 7 draws (670 on k13536);
   - rule 5c's rows (`frozen_cmd_step_rows`) 818, on 6 draws, all stations with a drive: "station, every pump on a drive" 345 rows on 2 of 5 draws, "station, mixed" 473 rows on 4 of 8.

3. **The censored ACCEPTs, by which rows** (row 17; `censor.binding`; txt §2). Section 3 gives the share: 16 of 19 ACCEPTs.
   - The G rows that bind, by the number of the 16 each binds: u_minor 13; asbuilt.s_l 7; asbuilt.s_h 5; asbuilt.f_l 4; roughness 3; deposit 1 (k13542).
   - The worlds that bind:
     - another class's class-best world on 11;
     - the best world on 10;
     - the world R2 grades, a profile point below the best world, on 4 (k13512, k13544, k13555, k13576);
     - a world the margin's expected Δχ² rests on: none. No ACCEPT has an expected Δχ² entry (item 5).
   - Censored by the best world alone: 2 (k13528, k13563). Censored by other classes' worlds alone: 6 (k13506, k13515, k13536, k13539, k13566, k13574).

4. **The band check** (rows 15-16; `band_check`; txt §3).
   - **How often it ran, and on which trigger.** It ran on 9 draws (section 7). It was "not run" on 20, and k13531 has none. The trigger is df+slip on all 9. On each, the worlds behind the rejection lie both off the band (|Δf| > 0.05 Hz) and off print (`need.off_band` and `need.off_print` both non-empty). So no check rests on the slip alone, and none is slip-dependent.
   - **How often it survived:** 3 of 9: k13530, k13538 and k13554, each with a tight outcome of REJECT on R2m (k13554 on R3 at the band as well).
     - Not survived, 5: tight outcome ACCEPT on k13504, k13520, k13523 and k13552; MARGIN_DEPENDENT on k13534.
     - Incomplete, 1: k13571.
   - **How often it was incomplete, and why:** 1 of 9, k13571, "a failed band refit". The tight best's χ²_ν is 3.897, above T_fit, while the documented best's is 1.143. Its fits finished (`fits_status` done). The regrade's flag at 1.25 gives the same reason, naming 1.25.
     - No check was stopped by its CPU budget, its steps or a failure.
     - No check is incomplete for a lower band world under R3. On k13534, the one R3, the check graded the tight best, which converged.
   - **How often the graded world was not the tight best:** 7 of 9 (k13504, 13520, 13523, 13530, 13538, 13552, 13554). Each was a profile point at the band, 0.017 to 56.62 below the tight best (median 0.198; the largest is k13552's).
   - **The A6 fixes' parts** (row 15):
     - second starts on 3 checks: k13534 (2), k13552 (1) and k13554 (2);
     - rounds projected onto ISO 9906 2B on 4 checks: k13523 (4), k13530 (2), k13534 (4) and k13571 (4).
   - **CPU.** Each check took 62.9-336.7 CPU-s, 1,477 in all (`band_check.cpu_s`).

5. **The expected Δχ² entries' kinds, and their gap to the competitor's own point** (rows 13-14; `expected_dchi2.entries`; txt §4).
   - **Entries.** Only 3 draws have any: k13526, k13534 and k13554, with 6 entries. 3 are converged and 3 are upper bounds. None is observed: OD2's fallback never acted.
     - On 11 more draws every other class lies outside the window of 14.06. There are 26 such classes over 14 draws in all.
     - 15 draws have no other class (`calibration.md`'s nearest-other-class row, n 14).
   - **The gap**, the value at the competitor's own point minus D:
     - converged: 0.032, 0.086 and 0.287;
     - upper bounds: 0.303 (k13526, air_entrainment, a refit that stopped "no decrease at a fresh Jacobian"), and 0.000 twice (k13534, trim; k13554, no_fault). In those two no refit was kept, so D is the own-point value.
   - No margin is margin-dependent on an upper bound (`margin.reason` "upper bound": none).
   - **At the band** (setting tight): 2 entries, both upper bounds. k13534, air_entrainment: D 0.134 (own point 1.542). k13554, no_fault: D 0.058 (own point 0.319).

6. **W by kind and bounds** (rows 35 and 38-50; the primary reading's `magnitude_intervals`; txt §5, which lists every W with W_inner and W_outer).
   - **Entries.** 30 magnitude entries on 23 draws. The other 6 draws' best world is no_fault, and k13531 has none.
     - 2 are of kind "bound": a low level read from the logged source level, not profiled (row 50), W 0.0033 on k13563 and k13568.
     - 28 are profiled.
   - **Of the 28 profiled:**
     - undecided 22: W 0.000-0.257, median 0.038. 20 are determinable; 2 are not (k13538 0.257, k13554 0.237).
     - bounded 6: W 0.004-0.246. 3 are not determinable: k13504 0.212, k13530 0.246, k13552 0.220.
   - **Borderline** (|W − 0.2| ≤ 0.02): 2. k13504's trim, 0.212, is the borderline R2m. k13523's trim, 0.182, is determinable.
   - **The margin stop** stopped 19 profiles; the reference is certified on 11.
   - **At the band:** 8 magnitudes on 7 checks. The 3 not determinable are the 3 surviving R2m: k13530 0.204, k13538 0.214 and k13554 0.248.

7. **The pair screen's records** (rows 5-7; `pair_screen`; txt §6).
   - **Where it ran.** The pair stage ran on 6 draws, all stations: k13507, 13515, 13523, 13539, 13547 and 13555. On all 6 the best world is a pair.
   - **Pairs.** 346 pairs were screened and 79 chosen and fitted (11-16 a draw). None was "not evaluated". `all_pairs` is false.
   - **The scan against the prediction.** The screen value came from the scan, below the Gauss-Newton prediction, on 224 of the 346. 16 chosen pairs would not have been chosen by the prediction alone (build 3's threshold, its top K and the best singles). They are on 5 of the 6 draws; k13555 has none.
   - **Pairs with no screen gain** over their better single (screen value ≥ the better single's χ²): 213, of which 40 were fitted.
     - 22 of those 40 fits fell more than ln 3 below their better single, up to 3.66 million on k13507.
     - The other 18 fell by ln 3 or less, or rose. The most is k13555's pipe_scaling + throttled_valve, 2,226 above after a 2B projection.
     - Their fits took 352.7 CPU-s in all. The screen itself took 13.2-48.5 CPU-s a draw.

8. **Row 56: the world R2 grades** (`readings[documented/ticket].graded_world` and `best_world_grade`; txt §7).
   - **How often it is a profile point:** 16 of the 29 records (section 3).
   - **How far below the best world:** median 0.241, at most 1,005.1 (k13571).
     - **A correction to section 3:** at full precision 10 of the 16 lie 0.01 or more below, not 11. Section 3 counted k13539, whose gap is 0.0056 (`per-draw.md` shows it as 0.01).
   - **The points:** a best refit 8, a reference fit 5, "hi" 2, "lo" 1.
     - 15 did not converge: 14 stopped on their budget, and k13576's on "no decrease at a fresh Jacobian".
     - 1 converged: k13530's reference fit.
   - **How often that changes R2: never (0 of 16).** On each, R2 at the point equals R2 at the best world, under the record's gold (`grade` against `best_world_grade`):
     - 8 ACCEPTs;
     - R2m on 5;
     - R2b on 2 (k13520, k13523);
     - R2a on 1 (k13571).
     The labeller reading was also graded below its best world on 16 draws, with no R2 change.

9. **Row 57: continued fits** (`continued_fits`; txt §8).
   - **How often each ending:** 36 worlds went on, on 24 draws (section 3).
     - stalled 19;
     - "no decrease at a fresh Jacobian" 9;
     - converged 5 (k13515 twice, k13528, k13568, and k13574's worn pump);
     - their rounds 2 (k13536's air_entrainment, and k13571's best world);
     - crossed into another class 1 (k13526's worn pump).
   - The kept fit converged on 5 of the 36.
   - **Rounds:** 1 round 16 worlds, 2 rounds 8, 3 rounds 6, 4 rounds 2, and 6 rounds (the cap) 4. Of those 4, 2 ended on the cap, 1 stalled and 1 converged at round 6.
   - **The allowance** of 1,200 CPU-s never ran out. No world was left "not reached", and no stage was skipped.
   - **CPU:** 0.48-330.8 CPU-s a world (median 20.9; the most is k13574's worn pump). The stage took 1,337.9 CPU-s in all (0.37 CPU-h), at most 437.1 on one draw (k13574).

10. **What the records do not carry.** None of these is estimated here.
    - **Screen misses against `--pairs all`** (rows 5-7): no `--pairs all` decide ran on the calibration's draws. The one full pair run is k13523's pairs_all diagnostic (section 5).
    - **The full search's W on the 19 profiles the margin stop cut.** Their W is not the full search's W (AVMIN.md section 19, the margin stop's row). It would need a run with `--interval-margin-stop off`, which did not run.
    - **The CPU of the band check's second starts and projected rounds apart.** Only each check's and each refit's `cpu_s` are recorded. A second start's record and a round's record have no CPU field.

### 10.2 The owner's decisions since the note

1. **OD29: yes** (2026-10-19, about 11:00 EDT). The three exclusions stand: "station, mixed", "station, every pump DOL" and "DOL train, fixed". The kept types are those of section 9, item 1.
2. **k13531: no fix and no rerun before the H3b freeze** (2026-10-19, about 09:50 EDT). This is section 9, item 3's recommendation.
3. **OWNER-22 and OWNER-23 of PREREG-H3B: approved** (2026-10-19, evening). These are the two text errors in the predictions file that `opsbench/paper/h3b/AVMIN-H3B-FROZEN.md` (section 8, points 1-2) found.
   - **OWNER-22.** F2's scope (the predictions' section 3.3, row 9) follows the code: a protected single's boundary refit is made whatever its distance.
     - That is what ran. On the calibration it acted on one record: k13576's `passing_singles.boundary_refits` lists 10 such refits, of protected singles outside ln 10 + S.
   - **OWNER-23.** R3m (row 20 of the frozen record's table, in AVMIN.md section 19's order; row 18 of the predictions' section 3.3 table) is "not built; not a reject reason".
     - No calibration record carries it: "R3m" occurs in none of the 30 records, `calibration.json`, `results.jsonl` or the regrade.
   - **Both are in a dated correction note at the end of the predictions file** (2026-10-20). No value moves, and no record or score changes.

## Files

All are in `results-avmin-h3b-a8-2026-10-19\` beside this note:
- the walk: `walk.json`, `slots.jsonl`;
- the run's own summary: `calibration.md`;
- the T_fit rule: `tfit_rule.json`;
- the regrade's summary: `regrade-tfit-summary.md`;
- the classifier: `classify.txt`;
- the list of applicable diagnostics: `applicable.txt`, `applicable.json` (committed before the diagnostics ran);
- the diagnostics' lines: `diagnostics.jsonl`;
- the final reading: `reading-final.txt`, `reading-final.json`;
- the per-draw table: `per-draw.md`;
- the runner logs: `calibration-runner.log`, `diagnostics-runner-a1.log`, `diagnostics-runner-a2.log`;
- the jobs files;
- the dated addition's statistics (section 10, 2026-10-20), both new:
  - `item6_stats.py`, read-only, sha256 `ffc7838febcfbc8533865a5d278c84d1006710a4b07de76e054ba1480eeef4fe`. Run as `D:\worldparts-data\mutation\venv-branch\Scripts\python.exe -I -B item6_stats.py > item6-stats.txt`.
  - its output `item6-stats.txt`, CRLF, sha256 `f038e96e781a5b302ab8a754512f14367c33c445a9ea7417905d11b9ce3c5d39`.

Records and re-decides are on D:
- `D:\worldparts-data\avmin\runs\h3b-a8-calibration-20261018\`;
- `D:\worldparts-data\avmin\regrade\h3b-a8-calibration-20261018-tfit\`;
- `D:\worldparts-data\avmin\diagnostics\h3b-a11-diagnostics-20261019\`, with one folder per diagnostic line.
