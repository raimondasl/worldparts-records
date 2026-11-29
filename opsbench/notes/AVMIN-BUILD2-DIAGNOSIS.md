# AV-min build 2: why four fresh-run draws did not fit (2026-10-09)

**Status.** Development work on draws k13019, k13043, k13046 and k13048. These are development draws already (RESULTS-AVMIN-FRESH-2026-10-08 §3.1, §3.7), and nothing here is a reported result.

**Sources.**
- The saved outputs of the fresh run: `D:\worldparts-data\avmin\runs\calib-fresh-20261008-k<k>\new__k<k>\`.
- The agent-visible files of each bundle (`bundles\calib\k<k>\r1`).
- AV-min's own model functions:
  - the saved best worlds were re-evaluated at full resolution, with no refit;
  - for k13046, one first no-fault fit was made (11 CPU-s after the fix, 39 before).

The generator code was read only to understand the export artefacts. No number from it is used in `agentview/`.

## In short

- **A. The three stations with P1 on a drive (k13019, k13043, k13048) misfit because of a frozen drive-command export that AV-min did not mask.**
  - On each, the logged command SC-510 stayed constant for 8 to 36 minutes while the drive ran on its own command. The real command kept moving: the shaft speed ST-410 moved inside the run. The run then ended in a jump of 6.7 to 48 deadbands, with no pump starting or stopping at that time.
  - AV-min masks a constant SC run only when it lasts 60 or more drive-own rows. These runs were shorter, so the model ran the drive at the frozen value.
  - Those rows carried most of the best world's χ²: about 92 %, 18 % and 73 %.
  - On k13043 a second artefact carried another 16 %: one PT-212 row that began a second frozen run straight after a first one.
- **B. k13046 (a clean valve-flow train) misfit because of one row.**
  - FC-001 read 0.00 for one minute, a 4-20 mA under-range spike, at 2025-02-23 03:41, and the 03:40 row was missing (a dropout).
  - The floor-spike mask compares the value with the rows on either side, so the missing row hid the spike.
  - That one row sat at −1,981σ and was 99.5 % of the no-fault χ² (χ²_ν 268.05).
- **All three causes are mask defects.** Each fix uses only the bundle, and each is committed with a test (commits below).
- **After the fixes** (saved best worlds re-evaluated, no refit):

  | Draw | χ²_ν before | χ²_ν after |
  |---|---|---|
  | k13019 | 13.00 | 1.030 |
  | k13043 | 1.518 | 1.014 |
  | k13048 | 3.590 | 0.949 |
  | k13046 (first no-fault fit) | 268.05 | 1.013 |

  - "Before" is the same build-2 code without these fixes. For k13046 it is the saved run's value.
  - The six stations with P1 on a drive that fitted still fit, at 0.957–0.997.

## A. Stations with P1 on a drive

**What the nine documents have in common.**
- All nine plant.md files have the same "Controls and operation" text:
  - drives follow the SC command;
  - direct-on-line (DOL) pumps run at 50 Hz;
  - parallel pumps run at one speed.
- They also share the same historian description (1-minute averages, deadband 0.1 % of span).
- They differ in pump count, time zone and whether a level is held, but none of these separates the three from the six:
  - k13059 and k13016 are also on Europe/Vilnius time;
  - k13024 and k13059 also hold the reservoir level;
  - none of the three records crosses a daylight-saving change.
- **The documents do not explain the misfit. The logs do.**

**Where the χ² sits.** The saved best world was re-evaluated with AV-min's own model, and the χ² was split by row and tag.

- **k13019** (`pump_running_slow@P1+throttled_valve`): 92 % of χ² falls in one hour, nearly all of it in six rows, 2026-07-30 10:49–10:54.
  - P2 (DOL) stopped at 10:46. The drive then went back to its own command, near 47 Hz.
  - SC-510 stayed at 49.96 Hz, the value it held while P2 ran (constant since 08:33), until 10:54:57, when it jumped to 47.07.
  - ST-410 read 840–842 rpm. The model, driven at 49.96 Hz, predicted 889 rpm: −79σ to −83σ per row, and the same rows on FT-101, PT-301, JT-310 and PT-212.
  - Rows 764–768 are inside the event mask. Rows 769–774 were not masked.
- **k13043** (same class):
  - 18 % of χ² is in SC-510's run at 49.70 Hz, 2025-08-29 08:41–09:03 (22 drive-own rows). In those rows ST-410 fell from 923 to 916 rpm while the model held 922. The run ended with a jump of −0.40 Hz (6.7 deadbands).
  - 16 % is one PT-212 row at 22:48. PT-212 had frozen at 6.616 bar for two hours. The next row began a second frozen run at 4.8535 bar, a value held from earlier (the export's frozen runs overlapped).
    - AV-min keeps the first value of a run as genuine. This one had no live row before it.
    - Its neighbours were masked, so the outlier rule's centred median was the value itself. It stayed in at 58σ.
- **k13048** (`wrong_impeller_or_trim@P1`): 73 % of χ² falls in one hour, nearly all of it in SC-510's run at 44.65 Hz, 2026-05-28 08:09–08:45 (36 drive-own rows).
  - ST-410 fell steadily from 1,328 to 1,309.5 rpm. The residual grew from −1σ to −23σ, and the flows followed.
  - The run ended with a jump of −0.67 Hz (11.2 deadbands).
  - A second frozen run, at 43.68 Hz for 89 drive-own rows, was already masked by the L_cmd rule.
- **Why ST-410 and the flows.** ST-410 reads the drive speed almost directly. A frozen command moves the predicted speed, and through it the flows, power and pressures. ST-410's gain bias also sat at its ±0.25 % bound on k13019 and k13043.

**Why the six fit.** Every such run on the six was already masked:
- k13016, k13035, k13040 and k13059 have frozen SC runs that end in an unexplained jump, but each lasts 60 or more drive-own rows, so the L_cmd rule masked it. One k13040 run of 53 rows fell inside a frozen LT-002 run, so that mask covered it.
- k13024 and k13056 have none.
- The report's remark that "frozen drive-command rows do not explain it" counted the rows the L_cmd rule masked. Those are harmless. The harm came from the shorter runs it did not mask.

**The fix** (commits 8dab4b6 and 1fe6ebf, `fit/noise.frozen_command_runs`, applied in `StationWorld`).
- A constant SC run of L_meas (10) rows or more is read as a frozen export when:
  - its next stored value differs by more than two deadbands, and
  - no pump starts or stops within the event mask (±2 rows).
- Its rows after the first are masked for every tag, but only where the held value matters:
  - rows where the drive is stopped are kept, because its frequency does not enter the model;
  - rows where a direct-on-line pump runs beside the drive and the held value is within two deadbands of 50 Hz are kept, because the drive then runs at that pump's grid speed (plant.md: parallel pumps run at one speed; DOL pumps at 50 Hz).
- The masked rows are counted as `masks.frozen_cmd_step_rows`, and they also enter the unlogged-input reading.
- **Why the second commit.** A check of the other fresh-run stations found k13027, an ACCEPT. P2's SC-520 held 50.0 Hz from P2's start beside P1 until 94 minutes after P2 stopped. The first version masked that whole run, 265 of 1,440 rows, although no row of it needed the held value. It now masks none.
- **Basis:**
  - plant.md: a value is stored when it moves by more than 0.1 % of span, so a moving command is stored about one deadband at a time;
  - plant.md: parallel pumps run at one speed, so a pump start or stop steps the command;
  - task.md: frozen runs are artefacts;
  - two deadbands is the step threshold the command reconstruction already uses.
- **Assumption, labelled in the code and in decision.json's assumptions:** a drive command has no other steps. The documents do not say so outright. An operator's drive-command event would be in events.csv, and the parser rejects such an event (R0).
- k13019 now loses 56 observations (the nine drive-own rows of the run). The 132 rows in which P2 ran beside the drive at the held 49.96 Hz are kept.

**The k13043 PT-212 fix** (commit 6531527). A frozen run that starts where another run ends loses its first row too. At most one row is masked per such pair.

## B. k13046

- With the decision stopped by its budget, decision.json had no per-tag table. One first no-fault fit (AV-min's own search, 8 Jacobians, 39 CPU-s) showed it:
  - every tag fits at χ²/n 0.98–1.10 except FC-001, at 1,986;
  - all of FC-001's excess is one row: 2025-02-23 03:41, value 0.00 against a predicted 57.17 %;
  - the 03:40 row is a dropout.
- The command-tag floor rule (a value at range_lo whose neighbours both differ by more than ten deadbands) compared the value with the adjacent rows. With one of them missing, the test came out false, and the spike stayed in.
- **The fix** (commit e34c625). The floor rules compare a floor value with the nearest logged value on each side, skipping dropouts. This covers command tags and measured tags.
- **Result.** k13046's first no-fault fit converges at χ²_ν 1.013, with FC-001 at 0.959. Before the fix it was 268.05, stopped on its budget.
- **End-to-end check:** see "Reruns" below.

## Commits (branch claude/avmin-build2)

- e34c625: floor spike beside a dropout is masked (B);
- 8dab4b6: frozen drive-command run ending in an unexplained jump is masked (A);
- 6531527: a frozen run that starts where another ends loses its first row (A, k13043);
- 1fe6ebf: the frozen drive-command mask keeps the rows where the held value does not matter (A, found on k13027);
- the AVMIN.md §5 and §19 entries, and this note.

**Tests.**
- Each fix has its test in `tests/test_avmin.py`. One of them reads the r1 folders of k13019, k13043 and k13048 and is skipped when they are absent.
- The full non-slow AV-min test file passes (46 tests). `ruff check` is clean.

## Reruns

Both reruns were made at commit 6531527, before 1fe6ebf. That commit changes neither rerun: k13046 is a train, and k13043's 22 masked rows are all drive-own. They were run at idle priority, one at a time. Each had a CPU cap of 25 minutes or less, set below the standard 2,700 s to keep within this task's CPU rule. The output is in `D:\worldparts-data\avmin\runs\build2-diag-20261009\`.

**k13046** (both settings, cap 1,500 s; build 1 took 2,730 s and stopped in the pair stage):
- **No-fault fit.** The first fit reached χ²_ν 1.013 and the continued fit 1.008. Every single fits at 1.005–1.008, except reverse rotation, which is far worse.
- **Pair stage.** Pairs were not fitted: none passes the fit check.
- **Full pass, wide setting.**
  - The best world is a flow-sensor offset on FT-002 at −0.026 %, below its 1 % minimum, so its class is no_fault (the gold), at χ²_ν 1.0034.
  - The nearest other class is wrong_impeller_or_trim at its 4 % minimum, 10.5 behind. Air entrainment at 3 % is 439 behind.
  - The best world stopped on its budget, so Δχ² is indeterminate.
- **Decision: R4.** The run hit the 1,500 s cap during the narrow refits, so no decision was reached. On the wide reading nothing in the log points to R1, R2 or R3. The standard budget would have let the narrow refits run.

**k13043** (wide setting only, cap 1,200 s; build 1 took 847 s and gave R1):
- **Decision: ACCEPT, in 722 CPU-s.**
- **Best world.** It is the gold's class, `pump_running_slow@P1+throttled_valve`, converged at χ²_ν 1.0105.
  - pump_running_slow: 6.22 (gold 6.32 ± 1);
  - throttled_valve: 43.49 (gold 43.21 ± 5).
- **Per tag.** Every tag is at 0.77–1.02, except ST-410 at 1.40.
- **Masks.** The new rules masked 22 drive-command rows.
- **Flag.** No other class reached the full pass (Δχ² kind "none"), as on six of the ten ACCEPTs of the fresh run.
- **Unlogged-input reading: REJECT** (reported only). It lists the DOL frequency and the frozen drive-command rows.

**Not rerun.** k13019 and k13048 took 1,762 and 1,688 CPU-s in build 1, above this task's 25-minute limit per run. Their saved best worlds fit at 1.030 and 0.949 under the new masks.

## Open points

- **L_cmd.** The new rule catches every frozen SC run that ends in an unexplained jump of more than two deadbands. L_cmd (60 drive-own rows) still masks long constant runs that end without one.
  - Whether L_cmd is still needed is an H3 item (added to §19).
  - So is the "pump steps only" assumption.
- **ST-410 on k13043.** Its gain bias sits at the +0.25 % bound (its stated accuracy), with χ²/n 1.40 at the saved world and 1.398 after the rerun's refit. This is not a blocker: the pooled χ²_ν is 1.0105. The cause was not traced.
- **What the fixes cannot catch.**
  - The older L_cmd rule still masks every row of its runs, including rows where the drive is stopped or runs beside a DOL pump at the grid speed. The same restriction would keep more data there; it was not changed here.
  - A frozen SC run whose end change is two deadbands or less is not masked. The reconstruction then interpolates across it, which is close to right for a slow drift.
  - A frozen run that ends exactly at a pump start or stop is read as explained.
- **Reruns.** The other draws in the rerun list of RESULTS §3.7 still need their reruns, as do k13019, k13048 and k13046 under the standard budget.
  - The new rules can change the masks of any draw: by one row where a floor value sits next to a dropout or where two frozen runs touch, and by whole runs on stations whose drive command froze.
