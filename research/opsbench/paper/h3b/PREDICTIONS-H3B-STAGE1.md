# H3b stage 1: prediction cells and blind scorer (DRAFT, 2026-10-19)

**Status: draft, not frozen.** This file fills PREREG-H3B section 10 (TODO-10, work plan item P1).
- Written on 2026-10-19 by the P1 builder, before any stage-1 output exists. No reported E2 or E4 k exists yet: R′ is not drawn.
- Before the freeze:
  - a second agent checks each cell, the cells file and the scorer (TODO-10; done on 2026-10-22, and its thirteen defects, D1-D13, were fixed the same day: see the change log at the end);
  - the scorer's pins are set again after TODO-27 changes `e2_analysis.py` and `e3_analyses.py` (section 10, point 4; done on 2026-10-20), and again after TODO-28 and TODO-20 (done on 2026-10-22);
  - the owner reviews the open points of section 10.
- It is frozen with the H3b manifest (PREREG-H3B 2.3 lists "the cells file, the scorers"). It is pushed before the first stage-1 run it scores, which is E3 Y.
- After the freeze, nothing here changes. Changes go into dated addenda (section 11). The original cells are scored whatever an addendum says.

**The files** (all in `opsbench/paper/h3b/`):
- `PREDICTIONS-H3B-STAGE1.md`: this file. The rules, the cells and their bases.
- `cells-h3b-stage1.json`: the cells as the scorer reads them.
- `score_h3b.py`: the blind scorer, with `selftest`.

**Style.** As the documented-only cells (`../../pilots/LABELLER-DOCONLY-PREDICTIONS-2026-10-15.md`, c9cb216): construction checks CC-n, one band per cell, a confidence per cell, a Brier score, a blind scorer pushed before the run. The re-plan's lean process applies: cells for the scored items only (REPLAN-2026-10-19, item 7).

**Owner answers.** The owner approved all 26 OWNER answers of PREREG-H3B on 2026-10-19 (evening), as recommended, with OWNER-17 revised to run E2 before E4. A cell that uses one cites it as (OWNER-n). The ones the cells use:
- OWNER-1: AV-min's E2 reading counts on "DOL train, valve_flow" draws only. Y, Z, X, E2's screen and E2's labeller keep all five plant types.
- OWNER-2 and OWNER-12: no full gate in v1. The screen stands in for the original gate.
- OWNER-5 and OWNER-15: the E4 boundary rule as drafted. The raw rate is primary. The relabelled rate removes interior-Y rejections only. Boundary cases are a third row.
- OWNER-10: v1 runs E2 at 1 and 2 Hz.
- OWNER-11: a draw is admitted when its clean twin passes the screen. The first 6 admitted DOL trains are E2's.
- OWNER-14: the 10-12 rule. Every E4 gold is at the floor tol in stage 1.
- OWNER-16: Z is the screen.
- OWNER-17 and OWNER-18: the stage-1 order (E3 Y, E2, E4, E3 W) and the slip rule.
- OWNER-25: "R2b-only" is a REJECT whose only reason is R2b (not read by any cell).
- OWNER-27 and OWNER-29 (approved 2026-10-22): E3 Y starts after the run operator's unsealing, and so do the O21 replacements' census X and screens. If the replacements are not finished at the cut-off, W reports only the kept-type draws of the original 23. E3-WH and S1-1 are then void (sections 8.2, 8.4 and 9).

---

## 1. What is scored, and from which files

The scorer reads only the outputs that the stage-1 analysis runs write, plus one CPU total.

| Input | Written by | Fields the cells read |
|---|---|---|
| `E2.json` | `e2_analysis.py analyse --doses 1,2 --klists KLISTS-H3B.json --klists-sha256 <digest> --out E2.json` | `draws`, `thresholds_not_monotone`, `doses`, `order_source`, `inputs.klists.sha256`, `units` (k, op, dose, zone, screen, proxy_out, avmin, labeller), `onsets`, `counts_by_op_and_dose`, `counts_by_op_and_zone` (CC-6; new for E2-1b, 2026-10-21), and `draw_types` (new: TODO-27, section 10 point 1) |
| `E3-DRAWS.jsonl` | `e3_analyses.py assemble --out E3-DRAWS.jsonl` | each row's `version`, `k`, `pos`, `kept`, `replaces`, `x`, `y` (`row`, `budget_bound`), `z`, `w` |
| `E3.json` | `e3_analyses.py analyse --draws E3-DRAWS.jsonl --out E3.json` | `sets`, `dropped`, `4_prevalence`, `5_x_by_y`, `8_pairing` |
| `E4.json` | `e4_analysis.py analyse --klists KLISTS-H3B.json --klists-sha256 <digest> --prefix 60 --out E4.json` | `prefix`, `walk.complete`, `pending`, `draws` (type, decision, y), `readings.graded`, `relabel`, `inputs.klists.sha256` |
| `CPU.json` | the S1 counter (TODO-9): opsbench `research/h3b_stage1.py count --config STAGE1.json --runner-out <out>/runner --at <cut-off> --json CPU.json`, run once the run loop has stopped at the cut-off | `steps` (`step`, `stage`, `built`, `done`, `waiting`, `cpu_h`) |
| the KLISTS-H3B digest | the H3b run log (TODO-25) | CC-2 and CC-10 |

**How it runs.** Once, after the stage-1 cut-off (Mon Nov 2, 11:00Z, or Mon Nov 9, 11:00Z under the slip rule), on the analysis outputs of the reported prefixes. Never earlier: a partial score would show results.

```
PY="D:/worldparts-data/mutation/venv-branch/Scripts/python.exe -B -P"
$PY score_h3b.py score --e2 E2.json --e3-draws E3-DRAWS.jsonl --e3 E3.json --e4 E4.json --cpu CPU.json --klists-sha256 <digest> --json-out SCORE-H3B-STAGE1.json
$PY score_h3b.py selftest
```

**The analysis scripts are imported, not copied.** The scorer loads `outcomes.py`, `e2_analysis.py`, `e3_analyses.py` and `e4_analysis.py` by path from its own folder. First it checks the SHA-256 of each, and of the helpers they load (`e2_zones.py`, `xweights.py`, `klists_h3b.py`), against the pins in the cells file. The bytes hashed are the bytes run. A mismatch refuses the scoring (exit 3). The report records every hash: the scorer's, the cells file's, the scripts' and each input's.

**What the scorer uses from them:** `outcomes` (the Y rows, the AV-min outcomes, the kept types, the versions), `e2_analysis.onset` (the onset rule), `e3_analyses.in_set` and `y_group` (the draw sets and Y groups), and in the self-test their own `analyse` functions and test helpers.

---

## 2. The scoring rule (fills PREREG-H3B 10.1)

1. **Cells.** Each row of section 6 is one cell. No cell is disjunctive. E2-H is the conjunction of three other cells.
2. **Which result.**
   - Labeller: the Y reading of PREREG-H3B 5.3. "Y" means the row is interior.
   - AV-min: the decision at T_fit 1.25. "W" means REJECT.
   - Screen: the screen's verdict.
   - All as the analysis outputs give them.
3. **One band per cell.** A closed interval on a count or on a share. The predicted value lies in it. The confidence is the predictor's probability that the result lands in the band (section 8 says how each was set).
   - E2-1b is the one exception. Its band is the owner's question, "at least one such unit". The predicted value, 0.56 units, lies below it, so its confidence, 0.4, is below 0.5. It is scored like every other cell.
4. **Two readings.** Each cell's number is read twice: the lowest and the highest value its unknowns allow.
   - **Unknowns:** a labeller row "undecided"; a void Y row (a failing certificate); a missing record or verdict; an AV-min outcome other than ACCEPT and REJECT; census errors; AV-min's listed outcomes (ERROR, NEEDS_RERUN, OUT_OF_SCOPE, NO_RECORD); pending labeller records on E4 rejections.
   - **Hit:** both readings lie in the band. **Miss:** both lie outside it. **Void, "undetermined":** a band edge lies between them.
   - This is how PREREG-H3B 10.1 item 3 is applied. A budget-caused undecided label voids a cell only where it could move the cell across a band edge.
   - In the E2 and E4 outputs the scorer cannot tell a budget-caused "undecided" from a failed twin. So it treats every undecided label there as unknown. In E3 it counts an undecided row as unknown when the record says the budget ran out (`budget_bound`).
   - Void rows, census errors, listed outcomes and pending records are counted both ways, as the analyses bound them (H3a 5.9.1; the E4 boundary rule, choice 4).
   - **Except a void Y row in E4.** There the E4 boundary rule's choice 6 decides (PREREG-H3B 8.3 item 4; `e4_analysis.relabel`): a void certificate on a rejection is "not justified", in both readings, so it never widens E4-2's or E4-3's readings. In E2 and E3 a void row is unknown and counts both ways (PREREG-H3B 5.3 item 5). (Stated on 2026-10-22, TODO-10, D3: this list had named void rows without the E4 exception, which the scorer and the E4 rule already applied.)
5. **Void reasons:**
   - the block did not finish by the cut-off. E2: fewer than 6 admitted draws. E4: fewer than 60 draws in the walk, or a draw without its AV-min row. E3 W: a kept set of other than 23 k, as under OWNER-29's fallback (E3-WH). Stage 1: a stage-1 step not finished, or E3 Y or W short of its draws (S1-1);
   - too few draws or pairs for the cell's share: E2-2 under 6 pairs, E2-3 under 4 pairs, E2-O8 to E2-O11 under 2 valve_flow draws;
   - an input or a field is missing, or a quantity was not computed (S1-1 without the counter's file);
   - "undetermined" (item 4);
   - a defect found by the checklist (section 3).
6. **E2-H** is a hit when E2-1, E2-2 and E2-3 are all hits; a miss when any of them is a miss; void otherwise.
7. **Report:**
   - hits over scored cells per confidence band (≤ 0.6, 0.65-0.75, ≥ 0.8) and in total;
   - the Brier score, the mean of (confidence − hit)² over the scored cells;
   - the expected misses, the sum of (1 − confidence) over the scored cells;
   - the void cells, with their reasons;
   - the construction checks, apart;
   - all of it again without the non-blind cells (there are none: section 4);
   - E2-1's status, printed as "the headline cell (E2-1)", and beside it E2-1b's status (the strict case, which does not replace the headline cell) with its two unscored readings (section 9), and E2-H's.
8. **Construction checks** (section 5) are reported pass or fail, never as hits. A failure is a defect. It is reported, and the block stops until the owner is asked (PREREG-H3B 10.4). The scorer still prints every cell; the checklist decides which cells a failure voids.
9. **No cell changes after the freeze.**

---

## 3. The defect checklist (fills PREREG-H3B 10.2)

Applied by the scoring session to every cell a run reaches, hits included: yes, no or not applicable per cell. A defect voids the cells it affects and is reported.

1. The SHA-256 of the scorer, the cells file and every analysis script equal the freeze manifest's (CC-1).
2. Every labeller record a cell reads comes from package `d014493748e7`, at the Y setting (documented, A(a), 0.05 Hz, slip at print). It used no `--import-certs`, and `--stage1-also` only on E4. Its budget was 15 CPU-minutes for a train and 20 for a station (PREREG-H3B 5.3, 5.7, 5.8).
3. Every AV-min decision a cell reads carries agentview_hash `24a30bce…55db` and was graded at T_fit 1.25 (6.4, 6.8).
4. Every record's k is in its block's verified k list: KLISTS-H3B.json for E2 and E4; SUBSAMPLE-H3A.json and the named O21 replacements for E3. Each task.pkl's SHA-256 is in its run record (5.8, 6.8, 9.3).
5. No reported AV-min decision read labeller output: each run's A16 audit record is empty (6.8, item 5).
6. E2: every unit's screen ran through the one reported screen runner (TODO-12), with the same screen function as E3. No M1 screen was skipped (CC-4).
7. E2: the 6 draws are the first 6 of the E2 order whose clean twin the screen accepts. Rejected candidates are listed (9.1).
8. E3: each E3 Y task.pkl matches its census X copy after unsealing (7.1, item 5). E3 W reads only kept-type subsample k and the named replacements (7.2; TODO-7).
9. E4: every gold has the floor tol, and every R2b is marked provisional (6.7, item 5). The 10 labelled ACCEPTs are the first 10 in order (8.2).
10. Nobody read a result before the scorer ran on the final outputs, apart from the slip rule's finished-job counts (11.2).
11. Each undecided label a cell reads is checked by hand against its record's budget flag. A budget cause is listed.

---

## 4. Known before the freeze (fills PREREG-H3B 10.3)

**Read by this file's writer on 2026-10-19.** Development data and summaries only:
- the M1/M1b pilot (run 1, development k from 10000): `PILOT-M1M1B-2026-10-07.md` and the zone table `E2-DOSE-ZONES.md`: screens, fit proxies and trim witnesses at 0.5-3 Hz;
- the labeller's L12 smokes, as `LABELLER-H3B-FROZEN.md` tabulates them: the class at each margin only. No label at hi was seen;
- the labeller's sub-minimum stage B (wide setting) on run 1's M1 draws, and the documented-only results of stages DB (D1) and DD (D3);
- AV-min at the frozen commit:
  - A6b's results note and its records (b6m's records beside them);
  - the calibration A8's results note and its records (`results.jsonl`, `slots.jsonl`), read for the kept types;
  - `RESULTS-AVMIN-B5-GATE-2026-10-11.md` (the gate's screen on six fresh-block draws);
- run 2's development census (`RUN2-CENSUS-2026-10-07.md`): X by version;
- the analysis scripts' self-test expectations on development records (`e2_analysis.py`, `e4_analysis.py`);
- today's dev-e2 smoke folders were listed (the E2 runner's and the diff baseline's smokes). Nothing in them was opened.

**Not opened by this writer:**
- any reported draw or output (none exists for E2 and E4);
- the sealed folders of H3a 7.1 and their parent; the run operator's brief;
- `D:/worldparts-data/h2`, any codex-home folder;
- any labeller run folder. The labeller results above were read only as documents tabulate them.

**So every cell is blind.**

**Note, 2026-10-20.** After the cells were set, two builders read development outputs:
- the dev-e2 smokes under `D:/worldparts-data/mutation/dev-e2` (dev-e2 k14002 and k14006: the E2 runner's, the screens' and the diff baseline's smokes of 2026-10-19);
- the self-tests' development records: the M1/M1b pilot, run 1's AV-min rows (`checks-feb3039-combined`) and the labeller's stage-B records (`submin-20261014-B`) in `e2_analysis.py`; b6m's and A6b's records, A6b's regrade at T_fit 1.5, and A8's records with its regrade at T_fit 1.25 in `e4_analysis.py`.

No cell, band or confidence changed. No reported output was read.

**Note, 2026-10-21.** The writer of the new cell E2-1b read development documents only: `E2-DOSE-ZONES.md`, `PILOT-M1M1B-2026-10-07.md`, the bases of section 8, and the one M1b line of `LABELLER-H3B-FROZEN.md` (L12's k10022 at 2 Hz). It ran the self-tests on fixtures only: the analysis scripts with `--no-dev`, so no development record under `D:/worldparts-data` was opened. The self-tests of `e2_zones.py` and `e2_analysis.py` (with `--no-dev` too) did read the M1/M1b pilot's files kept in the repository (`pilots/m1m1b-2026-10-07`, development k 10000-10054). No stage-1 or E2-block output exists, and none was looked for. No other cell, band or confidence changed. E2-1b is blind.

**Note, 2026-10-21, later.** Two reviews of E2-1b followed, and a fix pass set its confidence to 0.4 (section 8.1). The fix pass read the same development documents and the pilot's `summary.md` (its screen verdicts per draw and dose), in the repository. It ran the self-tests on fixtures: `e2_zones.py` with its pilot group skipped, and `e2_analysis.py --no-dev`, which reads the pilot's files in the repository. No E2-block output exists. No other cell, band or confidence changed. E2-1b is still blind.

**Note, 2026-10-22.** E4's new row "AV-min's world" (TODO-28) follows a critic's check of the labeller's code and of ten development labeller records that ran stage 1f (development k only, under `D:/worldparts-data/labeller/runs`). The builder of that change and of TODO-20 read no record and ran the self-tests on fixtures only (section 9). No stage-1 output exists. No cell, band or confidence changed, so every cell is still blind.

**Note, 2026-10-22, later.** The fixes of the second agent's check (TODO-10, D1-D13) changed six confidences, six predicted values (S1-1's number, E2-2's and E2-3's typical values, and "about" in three) and the readings of the onset cells, E3-WH, E4-3 and S1-1. The confidences come from the priors of section 8 only, recomputed by scratch scripts that read no file. The fixer read the check's report, this file, the cells file, the scorer and the analysis functions the cells use, and opsbench's S1 counter, run loop and courtesy runner (code only, for S1-1). It ran the self-tests on fixtures only (section 9). It read no record, no stage-1 output (none exists) and no sealed folder. No band changed. Every cell is still blind.

---

## 5. Construction checks (fills PREREG-H3B 10.4)

| ID | Check |
|---|---|
| CC-1 | The SHA-256 of `outcomes.py`, `e2_analysis.py`, `e3_analyses.py`, `e4_analysis.py`, `e2_zones.py`, `xweights.py` and `klists_h3b.py` equal the pins in the cells file. The scorer refuses on a mismatch |
| CC-1b | The analysis scripts' kept types and versions are the cells file's |
| CC-2 | E2 ran at exactly 1 and 2 Hz, in the E2 list's order, and its KLISTS-H3B SHA-256 equals the run log's |
| CC-3 | E2 admitted 6 draws, and the screen accepted each clean twin. Non-monotone draws and infeasible units are listed |
| CC-4 | Every M1 and M1b unit at 1 and 2 Hz of the 6 draws has a screen verdict: no M1 screen was skipped |
| CC-5 | Every E2 draw has its plant type in the output (`draw_types`), and each is a DOL type |
| CC-6 | The scorer's screen onsets and its Y-and-screen-accepts counts (by operator and dose, and by operator and zone: the second added for E2-1b on 2026-10-21), recomputed from the units, equal the E2 output's |
| CC-7 | E3 has 23 subsample k at both versions. The output's draw sets and dropped k equal those of E3-DRAWS.jsonl |
| CC-8 | The E3 counts the cells read (X, Y groups, Z, W outcomes), recomputed from E3-DRAWS.jsonl, equal the output's |
| CC-9 | The E3 pairing check (H3a 5.9.3) lists no pair whose plant or attempt differs between the versions |
| CC-10 | E4's prefix is 60, every draw is of a kept type, and its KLISTS-H3B SHA-256 equals the run log's |
| CC-11 | E4's n and REJECT count, recomputed from the per-draw table, equal the graded reading, and the relabel parts add up |

---

## 6. The cells

**Words used in the table.**
- **Unit:** one (draw, operator, dose). **Pair:** M1 and M1b at one (draw, dose).
- **Fired by d Hz:** the detector fires at some dose of d Hz or less, the clean twin included. The screen fires when it rejects; AV-min when it rejects (REJECT); the labeller when Y is interior. Fired: a known fire at a dose of d or less (`e2_analysis.onset`'s upper end is d or less). Not fired: every unit of the draw at a dose of d or less, the clean twin included, is known and did not fire. Otherwise the draw is unknown. No monotonicity in the dose is assumed (section 9; fixed 2026-10-22, D1).
- **Share** is k / n as the analysis computes it:
  - X: draws with X / (X + not X);
  - Y: interior / (interior + boundary + not Y);
  - Z: screen accepts / screened;
  - W, and E4's raw rate: REJECT / (ACCEPT + REJECT + BAND_DEPENDENT + MARGIN_DEPENDENT).

### 6.1 E2

**Block:** E2 at 1 and 2 Hz (OWNER-10), on the first 6 admitted DOL trains of the E2 order (OWNER-11), at HEAD. The screen stands in for the gate (OWNER-12). Y as 5.3, budget 15. AV-min graded at T_fit 1.25, read on "DOL train, valve_flow" draws only (OWNER-1). Counted draws exclude any whose thresholds are not monotone (9.1, item 7).

| ID | What is counted (`e2_analysis` output) | Prediction: value; band | Conf. |
|---|---|---|---|
| **E2-H** | **The three-part headline, reported beside the headline cell E2-1.** The screen admits M1 mutants that the labeller certifies invalid, while the agent-view checks decide M1 and M1b alike: E2-1, E2-2 and E2-3 all hit | all three hit | **0.45** |
| **E2-1** | **The headline cell: E2's headline prediction is this cell alone** (the owner, 2026-10-19). M1 units at 1 and 2 Hz with the screen accepting and Y interior (`units`: screen "A", labeller "interior"; the sum equals `counts_by_op_and_dose.M1.<d>.Y_and_screen_accepts`) | 2 units; 1 or more | 0.8 |
| **E2-1b** | **The strict case, reported beside the headline cell; it does not replace it** (the owner, 2026-10-21). M1b units at 1 and 2 Hz in zones A and B (PREREG-H3B 9.2: the as-built deficit is inside the documented ISO 9906 2B tolerance, so the shown information is true of the generator's world) with the screen accepting and Y interior (`units`: zone A or B, screen "A", labeller "interior"; with the doses at 1 and 2 Hz only, the sum equals `counts_by_op_and_zone.M1b.A.Y_and_screen_accepts` plus `.B`'s). Hit: at least one such unit in both readings; miss: none in both; void: an unknown could be one | 0.56 units expected, most likely none; 1 or more | 0.4 |
| E2-2 | The labeller decides M1 and M1b alike: the share of pairs whose Y status (interior or not) is the same for both operators. All 6 draws, both doses. Void under 6 pairs | 10 of 12; share 0.75 or more | 0.85 |
| E2-3 | AV-min decides M1 and M1b alike: the share of pairs with the same W (REJECT or ACCEPT), on valve_flow draws (OWNER-1). Void under 4 pairs | share 0.79 on about 7 pairs; share 0.75 or more | 0.7 |
| E2-4 | The screen decides M1 and M1b differently: pairs whose screen verdicts differ | 4 pairs; 1 or more | 0.95 |
| E2-O1 | Draws where the screen has fired on M1 by 2 Hz | 0 of 6; band 0-0 | 0.8 |
| E2-O2 | Draws where the screen has fired on M1b by 1 Hz | 2 of 6; band 1-4 | 0.8 |
| E2-O3 | Draws where the screen has fired on M1b by 2 Hz | 3 of 6; band 2-5 | 0.85 |
| E2-O4 | Draws where the labeller has fired on M1 by 1 Hz | 0 of 6; band 0-1 | 0.8 |
| E2-O5 | Draws where the labeller has fired on M1 by 2 Hz | 2 of 6; band 1-3 | 0.7 |
| E2-O6 | Draws where the labeller has fired on M1b by 1 Hz | 0 of 6; band 0-1 | 0.8 |
| E2-O7 | Draws where the labeller has fired on M1b by 2 Hz | 2 of 6; band 1-3 | 0.7 |
| E2-O8 | Share of valve_flow draws where AV-min has fired on M1 by 1 Hz. Void under 2 draws | 0.25; band 0-0.5 | 0.85 |
| E2-O9 | Share of valve_flow draws where AV-min has fired on M1 by 2 Hz | 0.5 or more; band 0.5-1 | 0.6 |
| E2-O10 | Share of valve_flow draws where AV-min has fired on M1b by 1 Hz | 0.25; band 0-0.5 | 0.85 |
| E2-O11 | Share of valve_flow draws where AV-min has fired on M1b by 2 Hz | 0.5 or more; band 0.5-1 | 0.6 |

### 6.2 E3

**Block:** the 23 subsample k at both versions ("subsample": every plant type (OWNER-1)). X and Z are H3a's census X and screens, read after unsealing. Y is E3 Y (46 draws). W is AV-min at HEAD on the "kept" set: the kept-type subsample k and their O21 replacements.

| ID | What is counted (`e3_analyses` output) | Prediction: value; band | Conf. |
|---|---|---|---|
| E3-X0 | X share, subsample, 0bc65c2 (`5_x_by_y["subsample/0bc65c2"].X`) | 1.00 (23 of 23); band 0.90-1.00 | 0.85 |
| E3-XH | X share, subsample, HEAD 6613304 | 0.33 (about 8 of 23); band 0.08-0.53 | 0.75 |
| E3-XHn | X share without the frozen-command-tag row, subsample, HEAD (`.X_without_frozen_tag`) | 0.00 (0 of 23); band 0-0.05 | 0.85 |
| E3-Y0 | Y share, subsample, 0bc65c2 (`4_prevalence["subsample/0bc65c2"].all_draws`) | 0.09 (2 of 23); band 0.04-0.18 | 0.7 |
| E3-YH | Y share, subsample, HEAD | 0.00 (0 of 23); band 0-0.05 | 0.75 |
| E3-Z0 | Z share (screen accepts), subsample, 0bc65c2 (`.Z_accept`) | 0.70 (16 of 23); band 0.52-0.87 | 0.75 |
| E3-ZH | Z share, subsample, HEAD | 0.70 (16 of 23); band 0.52-0.87 | 0.8 |
| E3-WH | W share (AV-min REJECT), kept set, HEAD (`4_prevalence["kept/6613304"].W`). Void unless the kept set holds 23 k (OWNER-29's fallback; section 9) | 0.19 (about 4 of 23); band 0.04-0.35 | 0.85 |

### 6.3 E4

**Block:** E4 draws 1-60 of the two kept types, at HEAD, every gold at the floor tol (OWNER-14). The boundary rule as drafted (OWNER-5, OWNER-15).

| ID | What is counted (`e4_analysis` output) | Prediction: value; band | Conf. |
|---|---|---|---|
| E4-1 | The raw false-rejection rate: REJECT / n (`readings.graded.raw`) | 0.19 (about 12 of 60); band 0.08-0.30 | 0.75 |
| E4-2 | The relabelled rate: (REJECT − justified) / n (`relabel.relabelled`) | 0.18 (11 of 60); band 0.08-0.30 | 0.75 |
| E4-3 | The boundary row: boundary rejections / n (`relabel.boundary_row`) | 0.067 (4 of 60); band 0.015-0.135 | 0.8 |

### 6.4 Stage-1 CPU

| ID | What is counted | Prediction: value; band | Conf. |
|---|---|---|---|
| S1-1 | CPU of the stage-1 H3b jobs as the S1 counter totals it at the cut-off: the sum of `cpu_h` over its stage-1 steps S1.1-S1.5, which is the CPU of each job's finishing attempt (retried and stopped attempts are not counted). Void unless every stage-1 step finished, with E3 Y on 46 draws and W on 23 kept draws (section 9). The operator's jobs (the replacements' screens and census X), H3a's spill and full gate are not counted | 72 CPU-h; band 55-105 | 0.75 |

---

## 7. Cell count

29 cells (28 until 2026-10-21, when E2-1b was added):
- E2: 17 (E2-H, E2-1, E2-1b, E2-2 to E2-4, E2-O1 to E2-O11);
- E3: 8;
- E4: 3;
- stage-1 CPU: 1.

By confidence band: 4 at 0.6 or less, 10 at 0.65-0.75, 15 at 0.8 or more.

If every cell is scored and the confidences are right:
- the expected misses are 7.15 (6.55 without E2-1b);
- the expected Brier score is 0.172 (0.170 without E2-1b). A forecast of 0.5 everywhere scores 0.250.
- Before the fixes of 2026-10-22 (TODO-10): 2, 12 and 15 cells by band; 7.05 expected misses (6.45); Brier 0.172 (0.169).

---

## 8. Bases: how each value and band was set

**Method.**
- **Priors.** For each count or share, a prior on the per-draw rate, from cited development counts. Where the evidence is direct, it is a Beta with half a success and half a failure added to the counts. Where the evidence is indirect, it is a judgement prior, stated below.
- **Predictive.** From the prior, the predictive distribution for the block's size: beta-binomial; for E2 and E4's relabelling, a seeded simulation of the same priors.
- **Band.** About the central 80 % of the predictive, moved to whole counts. Some bands are narrower, to say more.
- **Confidence.** The predictive probability of the band, rounded to 0.05. Where it is rounded down further, the reason is given.
  - It is the probability given that the cell is scored. Where too few draws or pairs void a cell (E2-3, E2-H, E2-O8 to E2-O11), those blocks are left out (stated 2026-10-22). Unknowns are not simulated.
- **Reproducing.** A scratch script did the arithmetic (seed 20261019, about 6 CPU-seconds). Every prior it used is in this section, so a checker can recompute it.
  - The second agent's check (TODO-10, 2026-10-22) recomputed every cell from these priors. The fixes of that day were recomputed by three scratch scripts (seeds 20261024, 20261025 and 20261026; 600,000 blocks for the onset and screen cells, 300,000 for the joint model; exact where a cell is beta-binomial; about 45 CPU-seconds in all). None reads a file.

**H3a's design.** For E3, PREREG-H3B states only the design's framing: 23 paired draws per version, and "with nothing found, HEAD's bound falls from 14.8 % to about 4.8 %" (11.5). PLAN-MID-NOVEMBER says: "If none is found at HEAD, the 95 % upper bound is 15 %". So the design expects HEAD's Y count may be zero. It states no other number for E3. The values below come from development evidence.

### 8.1 E2

**The screen.**
- **E2-O1.** The pilot's screen accepted M1 12 of 12 (at 1 and 3 Hz), with the fit proxy in band. The screen reads the simulator's frequency, so M1 is "zero by construction" (STUDY-PLAN, E2). Prior Beta(0.5, 12.5) per draw. P(0 of 6) = 0.82, so 0.8.
- **E2-O2 and E2-O3.** On the pilot's 6 admitted draws, at v1's doses, the screen fired on M1b by 1 Hz on 2 draws (k10022, k10054) and by 2 Hz on 3 (and k10046). Fixed-control draws fired earlier.
  - Priors by 1 Hz: fixed control Beta(1.5, 1.5) (the pilot's 1 of 2); valve_flow Beta(1.5, 3.5) (1 of 4).
  - By 2 Hz, the construction (stated 2026-10-22, D9). A fixed draw has fired by 2 Hz when it fired by 1 Hz, or else when it fires first at 2 Hz, at a rate with the judgement prior Beta(2, 1): the pilot's one fixed draw not fired by 1 Hz (k10046) fired at 2 Hz. On a valve_flow draw, firing by 2 Hz is the same event as firing by 1 Hz: no valve_flow draw of the pilot fired first at 2 Hz (0 of 3).
  - Mix: 55 % valve_flow (the calibration's DOL trains: 6 of 11 valve_flow).
  - By 1 Hz: mean 2.3; P(1-4) = 0.82, so 0.8. By 2 Hz: mean 3.2; P(2-5) = 0.84, so 0.85.
  - Checks of the 2 Hz construction. The half rule on the pilot's counts by 2 Hz (fixed 2 of 2, Beta(2.5, 0.5); valve_flow 1 of 4, Beta(1.5, 3.5)) gives the same mean and 0.83. Letting a valve_flow draw fire first at 2 Hz, at the half rule on 0 of 3, Beta(0.5, 3.5), gives mean 3.5 and 0.85. The earlier text could be read as giving fixed draws a whole by-2-Hz rate of Beta(2, 1); that reading gives mean 2.8 and 0.76, and is not what the forecast used.

**The labeller (Y interior).**
- **Evidence at 2 Hz:**
  - D1 is a natural M1 at 2 Hz (0bc65c2, fixed control). At the Y setting it is interior (DB, budget 30).
  - L12: k10022's M1 at 2 Hz is non_identifiable at all three margins, at budget 15. Its label at hi was not seen.
  - Stage B (the wide setting, not the Y setting): interior on 1 of 3 draws at 2 Hz (k10022, fixed control). k10042 was absorbed in `primary`, and k10002 was MP.
  - The pilot's single-trim witness misses power 0.10 on 6 of 6 draws at 2 Hz.
- **Priors at 2 Hz.** M1: fixed control Beta(1.5, 2.5) (0.38); valve_flow Beta(0.7, 4.3) (0.14). M1b: a little lower, Beta(1.2, 2.8) and Beta(0.6, 4.4). L12's k10022 M1b at 2 Hz is non_identifiable too.
- **At 1 Hz.** The equivalent trim is about 2 %, below the 4 % vocabulary minimum (pilot). Prior Beta(0.5, 6) (0.08) for both operators. It is a judgement prior: the Y setting has never been run on a 1 Hz draw.
- **The clean twin** (added 2026-10-22, D6). "Fired by d" counts a fire on the clean twin (section 6), so these four cells need the clean twin's Y too. Prior: the HEAD priors of E3-YH for clean draws, fixed DOL Beta(0.5, 4) and valve_flow DOL Beta(0.5, 15). The clean twin is the same unit for M1 and M1b.
- **Results** (a seeded simulation; a draw has fired by 1 Hz when its clean twin or its 1 Hz unit is interior, and by 2 Hz when any of the three is):
  - E2-O4 (M1 by 1 Hz): mean 0.84; P(0-1) = 0.78, so 0.8. Without the clean twin: mean 0.46, 0.89.
  - E2-O6 (M1b by 1 Hz): its priors are E2-O4's, so the same: mean 0.84; P(0-1) = 0.78, so 0.8. Without the clean twin: 0.89. (The earlier text gave 0.83, which does not follow from these priors: D7.)
  - E2-O5 (M1 by 2 Hz): mean 2.1; P(1-3) = 0.71, so 0.7. Without the clean twin: mean 1.8, 0.70.
  - E2-O7 (M1b by 2 Hz): mean 1.9; P(1-3) = 0.71, so 0.7. Without the clean twin: mean 1.6, 0.68. (The earlier text gave the mean as 1.7: D8.)
  - Until 2026-10-22, E2-O4 and E2-O6 were set at 0.85 and 0.8, a step below their values without the clean twin, because the Y setting has never been run on a 1 Hz draw. With the clean twin both are 0.78, which rounds to 0.8, and both are set there. The earlier step down is not repeated: it was a margin on the value without the clean twin, and the clean twin's term lowers that value by more than the margin (0.89 to 0.78).

**AV-min (valve_flow draws only).**
- **Evidence:**
  - At the frozen commit, AV-min accepted the clean twins of valve_flow trains 7 of 8 times (A8: 5 of 6, k13538's R2m; A6b: 2 of 2).
  - No AV-min record of M1 or M1b at the frozen commit exists.
  - Run 1's development AV-min (an older build, wide setting, in `e2_analysis.py`'s self-test) rejected k10042's M1 only from 3 Hz, and it rejected k10022's clean twin.
  - A 2 Hz speed drop lies outside the band AV-min's fit allows (±0.5 Hz, IEC slip), so a speed-like trim competitor is likely. At 1 Hz, the as-built and band freedoms can absorb most of it.
- **Priors:** fired by 1 Hz Beta(1, 3) (0.25); by 2 Hz Beta(2, 2) (0.5). The same for both operators. They are judgement priors on "fired by d" as section 6 defines it, the clean twin included: the clean twins' record above (accepted 7 of 8 times) is part of their evidence.
- **Results** (exact: the number of valve_flow draws is binomial, 6 at 0.55, and a cell is scored with 2 or more, probability 0.93):
  - E2-O8 and E2-O10: P(share 0.5 or less, given scored) = 0.85.
  - E2-O9 and E2-O11: P(share 0.5 or more, given scored) = 0.58, so 0.6 (corrected 2026-10-22, D5). The earlier 0.63, so 0.65, is the value for exactly 4 valve_flow draws. With 2, 3, 4, 5 or 6 draws it is 0.70, 0.50, 0.63, 0.50 or 0.60: a share of exactly 0.5, at the band's edge, needs an even number of draws.

**The headline and its parts.** One joint simulation with the priors above. M1 and M1b share a latent at each draw and dose: correlation 0.7 for the labeller, 0.6 for AV-min. They share the draw, the documents and most of the data.
- **The joint model** (stated on 2026-10-22, D10: the earlier text named the correlations but not how the latent was built, so no checker could recompute E2-2, E2-3 and E2-H).
  - A block is 6 draws, each valve_flow with probability 0.55.
  - Rates. Each prior above gives one rate per block. The labeller's rates are drawn apart for the two operators, each from its own prior (at 1 Hz both from Beta(0.5, 6)): whether the labeller finds a second answer depends on the faults each operator's documents leave open. AV-min has one prior for both operators, and one rate for both: Beta(1, 3) at 1 Hz and Beta(2, 2) at 2 Hz, read as its decision at that dose. It reads only the shown data, which the two operators share almost entirely.
  - The latent. At each draw and dose, M1's and M1b's units get a pair of standard normal latents with correlation 0.7 (labeller) or 0.6 (AV-min). A unit fires (Y interior; REJECT) when the normal CDF of its latent is below its rate. Given the rates, units at different draws or doses are independent, and so are the two detectors.
  - The screen rejects each M1 unit at the block's rate from Beta(0.5, 12.5) (E2-O1), independently.
  - Each confidence is given that the cell is scored. E2-3 needs 4 pairs, so 2 valve_flow draws (probability 0.93). E2-H is void when E2-1 and E2-2 hit and E2-3 is void.
- **E2-1:** P(at least one M1 unit with Y interior that the screen accepts) = 0.81, so 0.8.
- **E2-2:** P(labeller alike on 75 % of pairs or more) = 0.83, so 0.85 (on average 9.9 of 12 pairs alike). The earlier text gave 0.80, from a model that was not stated.
- **E2-3:** P(AV-min alike on 75 % of valve_flow pairs or more, given 4 pairs or more) = 0.70, so 0.7 (on average a share of 0.79 alike, on about 7 pairs). The earlier 0.76, so 0.75, came from a model that was not stated, and it counted the void case (under 4 pairs) as a miss.
- **E2-4:** P(the screen differs on at least one pair) = 0.98, so 0.95. The pilot had 5 of 12 such pairs at 1-2 Hz.
- **E2-H:** P(E2-1, E2-2 and E2-3 together, given scored) = 0.45 (0.445 and 0.447 on two seeds), so 0.45. The parts are not independent: E2-1 and E2-2 both read the labeller.
- **Sensitivity.** The dependence model is a judgement: no record measures how alike the two operators' outcomes are. Each variant changes one thing (seeds 20261025 and 20261026):
  - AV-min's rates drawn apart for the two operators too: E2-3 0.46, E2-H 0.29.
  - Every rate shared by the two operators (the labeller's as the same quantile of each operator's prior): E2-2 0.95, E2-3 0.70, E2-H 0.52.
  - AV-min's 0.6 read as the correlation of its decisions themselves (M1b's decision copies M1's with probability 0.6): E2-3 0.86, E2-H 0.55.
  - Latent correlations 0.5 and 0.4: E2-2 0.79, E2-3 0.59, E2-H 0.35. Correlations 0.9 and 0.8: 0.87, 0.84 and 0.56.
  - One latent per draw for both doses: E2-1 0.77, E2-2 0.82, E2-3 0.70, E2-H 0.41.
  - The earlier values (E2-2 0.80, E2-3 0.76, E2-H 0.47) come back only under a mixed reading that the second agent found: the labeller's 0.7 as a latent and AV-min's 0.6 as the decisions' own correlation, with E2-3's void case counted as a miss.
- **What "alike" rests on.** The pilot found M1 and M1b told apart by the most powerful test (power 0.98-1.00), and OD21 withdrew the paired test for that reason. So "alike" here means both checks make the same coarse decision. It does not follow from equal information (section 10, point 3).

**The strict case, E2-1b (added 2026-10-21; its confidence corrected from 0.3 to 0.4 the same day, after two reviews).**
- **Why it is a separate cell.** E2-1 counts M1 units. M1's documents say 50 Hz while the pump runs slower, so the shown information is false of the generator's world: a mixed case, like D1. In zones A and B, M1b's as-built deficit is inside the documented 2B tolerance, so the shown information is true (for 2 Hz units, see the near marks below). An interior Y there is a task with true information and several answers. By the owner's argument (section 10, point 9), only a check from the solver's side can see that. That is an argument, not a measurement: E2 tests one check from the generator's side, the screen. A hit would be the clean in-house evidence.
- **Zones.** Zones A and B together are the doses below the draw's 2B threshold t. On the pilot's 6 admitted draws (`E2-DOSE-ZONES.md`):
  - at 1 Hz, 4 of 6 units are in A or B (1 in A, 3 in B); at 2 Hz, 2 of 6 (both in B, both near: t is 2.027 Hz on k10002 and k10042). So about 6 of the block's 12 M1b units are expected in A or B.
  - The 2 Hz units in B are on valve_flow draws only. Both admitted fixed draws fail 2B below 2 Hz (t 0.77 Hz on k10022, 1.18 Hz on k10046).
  - Priors on where a draw's t falls (1 Hz or below; above 1 and up to 2 Hz; above 2 Hz), the pilot's counts with a half added: fixed Dirichlet(1.5, 1.5, 0.5); valve_flow Dirichlet(1.5, 1.5, 2.5). The mix is 55 % valve_flow, as for E2-O2.
- **Near marks at 2 Hz.** Both pilot units at 2 Hz in zone B sit 0.027 Hz below t, and t is almost the same on both draws (2.0273 and 2.0269 Hz, the pilot's largest).
  - That suggests a ceiling for t near 2.03 Hz. If so, every 2 Hz unit in zone B will carry a near mark.
  - Such a unit is inside 2B only to the threshold's precision, and `E2-DOSE-ZONES.md` notes that a near unit's zone could change. It still counts, since a near mark keeps its zone. But for it, "the shown information is true" rests on that precision. About half the expected count is at 2 Hz (0.27 of 0.56 units).
  - So the scorer also prints E2-1b without near units, unscored (section 9).
- **The screen on the units this cell counts.** The cell reads the screen alone, as every E2 cell does (OWNER-12). The fit proxy is a sensitivity reading only (PREREG-H3B 9.4 item 2).
  - A unit at 1 Hz in zone A or B needs t above 1 Hz; one at 2 Hz needs t above 2 Hz.
  - On the pilot's 4 admitted draws with t above 1 Hz (k10002, k10042, k10046, k10050), the screen accepted every unit in zones A and B at all six doses: 18 of 18, and 6 of 6 at 1 and 2 Hz.
  - In zone B it accepted 8 of 11 over the six doses. Its 3 rejections there are all on the two draws with t below 1 Hz (k10022 at 0.5 Hz; k10054 at 0.25 and 0.5 Hz; the pilot's `summary.md`). Those draws have no unit this cell counts.
  - In the pilot the screen's verdicts on a draw were monotone: after its first rejection it rejected every higher dose. On the four draws with t above 1 Hz it fired only in zone C, if at all.
  - Prior: the 1 and 2 Hz record with a half added, Beta(6.5, 0.5) (mean 0.93) for each such unit.
  - The first forecast pooled zone B over all six doses, Beta(8.5, 3.5) (mean 0.71). Its reason, that most A and B units at 1 and 2 Hz are in B, does not make those three rejections relevant. That was the error the review found.
  - A soft check agrees. E2-O2 expects a mean of 2.3 draws where the screen fires on M1b by 1 Hz (2.34; given as 2.4 until 2026-10-22). About 2.1 draws are expected with t at or below 1 Hz, where the pilot's screen fired on both. If the screen fires by 1 Hz on three quarters to all of those, then with acceptance 0.93 on the 1 Hz units in A or B the expected number of draws is 1.8-2.3; with 0.71 it would be 2.7-3.2.
- **The gate's own error, and why a rejection here is not one.** Zone B lies outside the gate's undocumented prior box for the as-built pump. So the gate, and the screen that stands in for it, may reject a pump the documents allow: a false rejection of a good task.
  - The units this cell counts are not good tasks: their Y is interior. A rejection there removes an invalid task for a reason unrelated to why it is invalid: the right outcome for the wrong reason. It is the gate's own error only on a unit whose Y is not interior.
  - Either way a rejected unit is not counted. So the scorer prints beside E2-1b, unscored, the M1b units at 1 and 2 Hz in zones A and B whose Y is interior and which the screen rejected (section 9).
  - The pilot's estimate of the gate in zone B ("reject 5 of 11", `PILOT-M1M1B-2026-10-07.md`) counts the screen or the fit proxy. Under that "screen or proxy" reading, the 1 and 2 Hz record is 4 of 6: the proxy is out of band on k10046 at 1 Hz (1.29) and on k10042 at 2 Hz (772). That record, as the prior Beta(4.5, 2.5), would give 0.29. The cell does not read the proxy.
- **The labeller in zones A and B.** No development record shows the labeller on an M1b unit in zone A or B: its one M1b record (L12, k10022 at 2 Hz, non_identifiable at all three margins) is in zone C. So the M1b priors of E2-O6 and E2-O7 are used unchanged. Both are judgements:
  - **At 1 Hz, Beta(0.5, 6) (0.08).** The trim that mimics a 1 Hz deficit is about 2 %, below the 4 % vocabulary minimum. That argument covers the trim family only. The labeller searches the fault families jointly, and no record bounds another family at 1 Hz.
  - **At 2 Hz, fixed Beta(1.2, 2.8) (0.30), valve_flow Beta(0.6, 4.4) (0.12).** These are E2-O7's M1b priors, set a little below M1's. No record supports that step down: at k10022 at 2 Hz (L12), the one paired record, M1 and M1b are both non_identifiable.
  - The valve_flow prior is low because of M1 records: stage B (k10042 absorbed, k10002 MP), and the M1 trim witness. On valve_flow draws the best-fitting trim fault lies further from M1's data (KL 3.0-3.6 at 2 Hz on three of the four, against 0.27 and 0.37 on the two fixed draws), so a competing trim answer is less likely there.
  - Those records measured M1, not M1b. The pilot told M1 and M1b apart easily (power 0.98-1.00), so M1's distance from the best trim fault need not carry over to M1b. About 60 % of the expected 2 Hz count is on valve_flow draws (0.17 of 0.27), so this is the forecast's largest sensitivity (below).
- **Result.** A seeded simulation of these priors (seed 20261021, 100,000 blocks; units independent given the block's rates; a scratch script, about 8 CPU-seconds with the variants): mean 0.56 units (1 Hz 0.28; 2 Hz 0.17 on valve_flow and 0.11 on fixed draws); P(at least one) = 0.38, so 0.4.
  - Variants (40,000 blocks each): the screen's 18 of 18 record, Beta(18.5, 0.5), 0.39; the screen accepting every unit, 0.40; its verdicts alike at both doses of a draw, 0.38; the labeller's rows at 1 and 2 Hz correlated (0.7), 0.36; zones pooled over the two types, 0.44.
  - **The largest sensitivity:** the labeller at 2 Hz on valve_flow draws at the fixed-draw prior, Beta(1.2, 2.8): 0.51.
  - Lower: the screen-or-proxy reading (4 of 6), 0.29; the first forecast's screen rate, Beta(8.5, 3.5), 0.31.
- **Why it is far below E2-1 (0.8).** E2-1 expects about 1.86 units: 1.42 at 2 Hz and 0.44 at 1 Hz. About two thirds of the 2 Hz units (0.97) are on fixed draws, where the labeller prior is highest.
  - For M1b, most of those 2 Hz units are in zone C, where the documents reject the pump, so E2-1b leaves them out. Fixed draws keep 0.11 of their 0.97, and valve_flow draws 0.17 of their 0.44.
  - At 1 Hz, about two thirds of the units are in A or B, so 0.28 of 0.44 remain.
  - M1b's labeller priors at 2 Hz are a little lower than M1's, and its screen accepts a little less often (0.93 against 0.96). Each takes a little more.
  - What remains, 0.56 units, is half at 1 Hz and half at 2 Hz. Six draws then give about a 0.38 chance of at least one.

### 8.2 E3

- **E3-X0.** Run 2's development census: at 0bc65c2 every F3 draw (16 of 16) has X, through the unstated parsimony rule. That is H3a's X row `gold_rule:rule_unstated` (`xweights.X_ROWS`).
  - Prior Beta(16.5, 0.5). P(21-23 of 23) = 0.92.
  - Set at 0.85, for the risk that H3a's frozen census reads the gold rule differently from run 2's checker.
- **E3-XH.** Run 2 at HEAD: 2 of 56 draws had X before the frozen-command-tag rule (none of them F3). With the rule, 19 of 56 (the correction of 2026-10-12). No cell was given.
  - Prior Beta(2, 4) (0.33), wide on purpose. P(2-12 of 23) = 0.76, so 0.75.
- **E3-XHn.** Run 2 at HEAD: 0 of 16 F3 draws had X without that row.
  - Prior Beta(0.5, 16.5). P(0-1) = 0.84, so 0.85. (Set at 0.8 until 2026-10-22, rounded down with no reason given; corrected by the rule of this section, D13.)
- **E3-Y0 and E3-YH.**
  - Evidence at 0bc65c2: D1 interior (fixed DOL); D3 a threshold tie (fixed DOL); k12034 (a DOL train at fixed speed) non_identifiable, label not seen; two stations absorbed.
  - Evidence at HEAD: no clean draw has shown an interior second answer at hi in any labeller run (stage B: k10022 clean, k12006, k12000; stages C and DC; L12's HEAD double-fault station was void).
  - The frame's make-up, from the calibration's walk of the same templates: fixed DOL 5, valve_flow DOL 6, drive trains 8, stations 19, of 38 slots (assumed to hold for the subsample).
  - Priors at 0bc65c2: fixed DOL Beta(1.5, 2.5); valve_flow DOL Beta(0.5, 2); drive trains Beta(0.3, 6); stations Beta(0.5, 12). Mean 2.6 of 23; P(1-4) = 0.72, so 0.7.
  - Priors at HEAD: fixed DOL Beta(0.5, 4); every other type Beta(0.5, 15). Mean 1.0; P(0-1) = 0.75.
- **E3-ZH and E3-Z0.** The screen accepted 6 of 8 clean DOL trains in the pilot, and 4 of 6 fresh-block draws (B5: two stations were rejected at the screen). That is 10 of 14.
  - HEAD: Beta(10.5, 4.5). P(12-20 of 23) = 0.81, so 0.8.
  - 0bc65c2: no verdict of the screen on a 0bc65c2 F3 draw was read. (The two pre-freeze screen status files give CPU only.) The same rate, with a wider prior Beta(7, 3): P = 0.75.
- **E3-WH.** AV-min at 46a5e82 on kept-type draws: A6b 2 of 6 REJECT (k13067, borderline R2m only; k13115, R2m and R2b); A8 1 of 11 (k13538, R2m). That is 3 of 17, with no BAND_DEPENDENT or MARGIN_DEPENDENT outcome. The calibration's largest χ²_ν was 1.191 and the fresh block's 1.139, so T_fit 1.25 adds no R1.
  - Prior Beta(3.5, 14.5). P(1-8 of 23) = 0.87, so 0.85 (mean 4.5 of 23).
  - **On how many draws** (added 2026-10-22, D4). The band and the confidence are for the full kept set: 23 draws, the kept-type subsample k (about 7) and one O21 replacement for each other subsample k. Under OWNER-29, if the replacements are not finished by the cut-off, W reports only the kept-type subsample k. On 6, 7 or 8 draws the band holds 1 or 2 rejections, and the same prior gives 0.56, 0.56 and 0.54: about 0.55, not 0.85.
  - So the cell is scored only on the full set. With 23 kept k, the confidence is 0.85. With any other number, as under the fallback, the cell is void, "block not finished" (section 9), rather than scored at a confidence its basis does not support. A replacement that is in the set but has no W decision counts both ways, as before.

### 8.3 E4

- **E4-1.** The same 3 of 17 kept-type REJECTs at the frozen commit. Prior Beta(3.5, 14.5). For 60 draws: mean 11.7 (0.195); P(5-18 of 60) = 0.75.
  - The work plan's risk 5 guessed 25-55 %. That came from build 5 at T_fit 1.5, with R1 in play. The calibration then showed that R1 fires nowhere at T_fit 1.25, so the frozen commit's own kept-type rate is the better evidence.
- **E4-2.** A justified rejection needs a clean HEAD draw with Y interior: about 0.04 per rejection (the HEAD prior of E3-YH). Simulation: mean 11.2 (0.187); P(5-18) = 0.76, so 0.75.
- **E4-3.** Of the rejections that are not justified, a share is boundary: prior Beta(2.5, 4.5) (0.36).
  - At 46a5e82, 1 of the 3 kept-type rejections was a borderline R2m alone.
  - Threshold ties at a minimum are the labeller's usual label on clean draws that are not absorbed (k10022 clean in stage B, D3 in DD).
  - Mean 4.0 (0.067); P(1-8 of 60) = 0.79, so 0.8.

### 8.4 Stage-1 CPU

**What is counted** (re-derived on 2026-10-22, D11). The S1 counter as built (opsbench `research/h3b_stage1.py count`, TODO-9) writes, for each step, the CPU-h of the step's jobs (`steps[].cpu_h`). It takes them from the courtesy runner's DONE.json files: the CPU of each job's whole process tree, for the attempt that wrote the file. S1-1 reads the sum over the five stage-1 steps, S1.1-S1.5, and only when every one of them finished (section 9). So it counts each stage-1 job's finishing attempt, and nothing else.
- Not counted: a retried job's earlier attempts (the runner moves their DONE.json aside); an attempt ended at a stop or at the cut-off (it writes no DONE.json); the run loop's own builds, regrades and counts.
- Not counted either: the jobs the builder does not build. These are the replacements' census X and screens (H3a's code, run by the operator; S1.2 costs them but does not build them), and H3a's spill and full gate.

Central components of what the counter counts, in CPU-h:

| Step | Basis | CPU-h |
|---|---|---|
| S1.1 E3 Y, 46 runs | 1,450 CPU-s each: the mean of the six L12 runs at budgets 15 and 20 | 18.5 |
| S1.2 the O21 replacements' Y at HEAD, about 16 k | 1,450 CPU-s each. About 7 of the 23 subsample k are expected of a kept type (calibration: 11 of 38 slots). Their screens (about 0.4 CPU-h each, 6.4 in all; B5: 0.07-1.18 for stations, 0.12 for trains) are the operator's, so they are not counted | 6.4 |
| S1.3 E2 | screens: 8 clean twins and 24 mutants, 0.12 CPU-h each (pilot); AV-min 30 units × 700 CPU-s (trains); the labeller 30 × 1,700 CPU-s (L12's train runs); draws and the diff baseline 0.2 | 24.0 |
| S1.4 E4 | AV-min 60 × 590 CPU-s; the labeller on about 22 draws × 1,450 CPU-s; the scope pass 0.3 | 19.0 |
| S1.5 E3 W, 23 draws | 590 CPU-s each, A8's cost per counted draw | 3.8 |
| **All** | | **71.8** |

- Until 2026-10-22 the total was 78.2. It counted the replacements' screens (6.4 CPU-h), which the counter cannot see, and its E2 row was 24.1 (the arithmetic gives 24.04).
- **When it is scored.** Since OWNER-27 and OWNER-29, E3 Y, the replacements and W wait for the unsealing, whose date is not known. A total read with them missing would measure the schedule, not the cost model: E2 and E4 alone are 43.0 CPU-h, below the band. So S1-1 is scored only when stage 1 ran in full by the cut-off: every stage-1 step finished, E3 Y on 46 draws and W on 23 (so with the replacements). Otherwise it is void, "block not finished" (section 9). Under OWNER-29's fallback, with W on about 7 draws and no replacement Y, the total would be about 62.7 CPU-h; the cell is then void.
- **The spread** is a judgement, made explicit on 2026-10-22. The total is the central times a common factor, lognormal with sigma 0.28 on the log scale. That is the spread at which the earlier forecast (central 78.2, band 55-105) had probability 0.75. At 78.2 its 5th and 95th percentiles are 49 and 124, close to the earlier low and high cases (46 and 124). At the central 71.8, its 10th and 90th percentiles are 50 and 103.
- **The band**, 55-105, is unchanged: P(55-105) = 0.74, so 0.75. With sigma 0.25 it would be 0.79; with 0.30, 0.71; with 0.35, 0.64.
- The calibration's CPU came in below its own band (P12: 4.93 against 5.67-9.12), so the band reaches down to 0.77 of the central. The work plan's central for the same blocks is 58.8, before the replacements and W.

---

## 9. How each cell is scored (the scorer's reading)

**E2-1** (`e2_yz`):
- It reads the M1 units at 1 and 2 Hz of the counted draws. An infeasible unit is absent from `units` and is not counted.
- Low: units with screen "A" and labeller "interior".
- High: units whose screen is "A" or missing, and whose labeller row is interior, undecided, void or missing.

**E2-1b** (`e2_yz`, with the cell's `zones` A and B and `doses` 1 and 2 Hz):
- It reads the M1b units at 1 and 2 Hz of the counted draws exactly as E2-1 reads M1's, with one more filter, the unit's zone.
- **The zone label.** The zone is read from the unit's zone label (`units[].zone`). The label must be exactly as `e2_zones.zone_label` writes it: "A", "B", "C" or "C, inside prior", perhaps followed by a near mark, " (near, <gap> Hz)", which keeps the zone.
  - A unit whose draw has no thresholds in the reported records ("unknown: no thresholds in the reported records") has an unknown zone.
  - Any other label refuses the scoring. That includes a missing label (the pinned `e2_analysis.py` writes one on every M1 and M1b unit), labels such as "B, inside prior" or "A x", and the not-monotone mark on a counted draw (such a draw must be listed in `thresholds_not_monotone`, and then no cell reads it).
- Low: units in zone A or B with screen "A" and labeller "interior".
- High: units in zone A, B or unknown, whose screen is "A" or missing, and whose labeller row is interior, undecided, void or missing.
- An infeasible unit is absent from `units` and is not counted. A draw whose thresholds are not monotone is out of the count, as for every E2 cell.
- Void when 1 or 2 Hz is not among the output's doses (a quantity not computed), and when the block did not finish.
- **Two unscored readings, printed beside it** (in the cell's detail and on the report's line for the strict case; section 8.1 says why):
  - *Without near units:* the same low and high readings, leaving out every unit whose label has a near mark. A unit of unknown zone counts in the high reading only.
  - *Y interior, but the screen rejected:* the M1b units at 1 and 2 Hz in zones A and B whose Y is interior and which the screen rejected. These are tasks with true information and several answers that the screen removed for an unrelated reason. Low: zone A or B, screen "R", labeller "interior". High: zone A, B or unknown, screen "R" or missing, labeller interior, undecided, void or missing.
- **Why `units` and not the analysis's own count.** `counts_by_op_and_zone` pools each zone over every dose of the output; it does not split by dose. In stage 1 the output's doses are exactly 1 and 2 Hz (CC-2), so the low reading then equals `counts_by_op_and_zone.M1b.A.Y_and_screen_accepts` plus `.B`'s. CC-6 checks that equality for both operators and all three zones.

**E2-2 and E2-3** (`e2_alike`):
- They read the pairs at 1 and 2 Hz with both units present.
- Labeller: interior or not. Undecided, void and missing rows are unknown.
- AV-min: REJECT or ACCEPT. Any other outcome is unknown.
- Share = pairs alike / pairs. The low reading counts unknown pairs as different; the high reading counts them as alike.
- E2-2 is void under 6 pairs (the cells file's `min_pairs`; written here on 2026-10-22, D12). With 6 draws at 2 doses it has 12 pairs, less any left out by an infeasible unit.
- E2-3 reads only draws whose `draw_types` entry is "DOL train, valve_flow". It is void without `draw_types`, or under 4 pairs.

**E2-4** (`e2_differs`):
- Low: pairs whose screen verdicts are known and differ.
- High: those plus every pair with a missing verdict.

**E2-O1 to E2-O11** (`e2_onset`):
- For each draw, the scorer builds the detector's series over the clean twin and the doses from `units`, as `e2_analysis` builds it for its onsets: an infeasible unit is left out. The labeller's undecided and void rows, AV-min's outcomes other than ACCEPT and REJECT, and missing verdicts are unknown.
- "Fired by d": a known fire at a dose of d or less. This is the same as `e2_analysis.onset`'s upper end being d or less.
- "Known not fired by d": every unit of the series at a dose of d or less, the clean twin included, is known and did not fire.
- Otherwise the draw is unknown. It counts in the high reading only.
- **Fixed on 2026-10-22 (D1).** Before, "known not fired by d" meant that the onset's lower end, the largest known non-firing dose below the first fire, was d or more. That ignored unknown units below it, the clean twin's included, so it assumed the detector monotone in the dose, which section 6.1 does not assume. Two cases the check ran: the clean twin not fired, 1 Hz unknown and 2 Hz not fired was read "not fired by 2 Hz"; the clean twin unknown, 1 Hz not fired and 2 Hz fired was read "not fired by 1 Hz". Both are unknown now. The screen cells E2-O1 to E2-O3 are not affected, since admission and CC-4 make every screen verdict they read known.
- The cell's number is a count of draws. For AV-min it is a share of the valve_flow draws, void under 2 draws.

**E3 cells** (`e3_share`), on the set and version named:
- **X:** from the `5_x_by_y` table. Census errors and missing records count both ways.
- **Y:** from `4_prevalence ... all_draws.groups`. Void rows, missing records, and E3-DRAWS rows that are "undecided" with the budget run out count both ways.
- **Z:** from `Z_accept`. Draws without a screen verdict count both ways.
- **W:** from `4_prevalence ... W`. Listed outcomes and missing rows count both ways.
  - E3-WH is void, "block not finished", unless the kept set at HEAD holds exactly 23 k (the cell's `kept_k`). Under OWNER-29's fallback W reads only the kept-type subsample k, about 7, and the cell is not scored on that shorter set (section 8.2; added 2026-10-22, D4).

**E4 cells** (`e4_rate`). Each is void unless the walk holds 60 draws, each with its AV-min row.
- Raw: REJECT / n. The listed outcomes count both ways.
- Relabelled: (REJECT − justified) / n. Rejections with a pending labeller record, or an undecided label, count both ways.
- Boundary row: boundary / n.
  - Low: (boundary − undecided rejections) / (n + listed). An undecided rejection may be interior.
  - High: (boundary + pending + listed) / (n + listed). A pending rejection may be boundary, and so may a listed outcome counted as a rejection, which has no labeller record.
  - Fixed on 2026-10-22 (D2). The high reading was (boundary + pending) / n, which left the listed outcomes out. With 57 decided draws, 3 listed and 7 boundary rejections, it read 0.123 and scored a hit, where the full high reading, 0.167, makes the cell void.
- A void Y row on a rejection (a failing certificate) is "not justified" in both readings, by the E4 boundary rule's choice 6 (PREREG-H3B 8.3 item 4; `e4_analysis.relabel`). So it widens neither E4-2 nor E4-3 (section 2 item 4; D3).
- **The row "AV-min's world"** (`relabel_avmin_world`, added 2026-10-22, TODO-28) is reported beside these rows. No cell reads it.
  - Why it exists. On E4 the labeller fits AV-min's worlds as forced rows (`--stage1-also`). The primary reading, which Y reads, drops forced rows, and the labeller writes a reading's label only where that reading's own class is non-identifiable. So when only AV-min's world makes a draw non-identifiable, Y finds no label and reads "undecided". E4-2 and E4-3 then count that REJECT both ways, and it can never count as justified.
  - What it reads. The same rule as the relabelled and boundary rows, with each record's row read at the main reading's label (`outcomes.Y_AVMIN_READING`). The main reading includes AV-min's worlds. Unlike the primary reading, it also does not apply the parsimony rule.
  - Y, the relabelled rate and the boundary row are unchanged.

**S1-1** (`cpu`; fixed on 2026-10-22, D11: it read a field, `stage1_cpu_s`, that the counter as built does not write):
- It reads the S1 counter's file: opsbench `research/h3b_stage1.py count --config STAGE1.json --runner-out <out>/runner --at <cut-off> --json CPU.json`, run once the run loop has stopped at the cut-off (Mon Nov 2, 11:00Z, or Mon Nov 9, 11:00Z under the slip rule). The counter's CPU-h are not filtered by `--at`, but after the stop no stage-1 job runs; a job that ended after the cut-off is not done at `--at`, so it voids the cell.
- The value: the sum of `steps[].cpu_h` over the steps the cell names (`steps`: S1.1-S1.5, stage 1). Stage-2 steps are not read.
- Void when: the file or its `steps` is missing; its stage-1 steps are not exactly S1.1-S1.5; a stage-1 step lists a waiting item, or has a built job that is not done (`done` differs from `built`: a job failed, is still running, or was ended at the cut-off); E3 Y (S1.1) built other than 46 jobs, or W (S1.5) other than 23 (the cell's `built`; OWNER-29's fallback gives W about 7); a step has no CPU-h.
- So the value is the CPU of each stage-1 job's finishing attempt. A retried job's earlier attempts and attempts ended at a stop are not counted (section 8.4).

**The self-test** (`score_h3b.py selftest`) builds fake inputs on development k only: dev-e2 k for E2, and k from 11000 upward for E3 and E4. It runs the analysis scripts' own `analyse` functions on them, and writes their outputs as the analysis CLIs do. Then it scores three scenarios:
- "hit": every cell hits;
- "miss": E2-1, E2-1b, E2-O5, E2-H, E3-YH, E4-1, E4-2 and S1-1 miss, and the rest of what it checks holds;
- "void": M1 screens skipped, no `draw_types`, a budget-undecided Y row across a band edge (in E3, and on the one M1b unit in zone B at 2 Hz that E2-1b reads), a short E4 walk and no CPU file.

It also checks the band rule, `fired_by`, the tally, the pins (a wrong pin refuses with exit 3) and the command line. Since 2026-10-22 its CPU input is a counter file in the counter's own format (`fake_count`).

**The fixtures of the second agent's check** (TODO-10, added 2026-10-22):
- D1: `fired_by` on fourteen series, among them the two cases the check ran, each also checked against `e2_analysis.onset` for "fired". Through the E2 cells, on the hit scenario's output: two clean twins undecided make E2-O4 void; a void row at 1 Hz below a known non-fire at 2 Hz makes E2-O5 void; AV-min's clean twins unknown (BAND_DEPENDENT) make E2-O8 void. Each was a hit under the old rule. An infeasible unit is left out of the series, not read as unknown.
- D2: an E4 output built by `e4_analysis.analyse` with 57 decided draws, 3 ERRORs (listed) and 12 REJECTs, 7 of them boundary. E4-3 reads 0.117 to 0.167 and is void (the old high reading, 0.123, made it a hit); E4-1 and E4-2 read 0.20 to 0.25.
- D4: E3-WH on the hit scenario's rows without the replacements (9 kept k: void), and with the replacements' W missing (counted both ways: void).
- D11: S1-1 on counter files: a hit, two misses, a stage-2 step left out, and void for each of nine reasons (no file; the old format; a step missing; a waiting item; a failed job; a job ended at the cut-off; OWNER-29's fallback; E3 Y on fewer draws; no CPU-h).

**E2-1b's reader has its own fixture** (added 2026-10-21, and extended the same day after review). It has seven admitted dev-e2 draws at 0.5, 1 and 2 Hz, built by `e2_analysis.analyse`, every unit screen-accepted, with Y interior on eight units.
- Two count: M1b at 1 Hz in zone A, and M1b at 2 Hz in zone B.
- Six do not: M1b at 0.5 Hz (a dose the cell leaves out); M1b at 2 Hz in zone C; three M1 units (the other operator: at 1 Hz in zones B and C, and at 0.5 Hz in zone A); and M1b at 1 Hz on a draw whose thresholds are not monotone. One M1b unit is infeasible.
- The test checks:
  - the hit (2 units), a miss, and void readings from an undecided, a void and a missing labeller row, a missing screen verdict and an unknown zone;
  - that "C, inside prior" is left out, with or without a near mark, and that a near mark keeps its zone;
  - that a dose not in the output voids the cell;
  - that E2-1 on the same output reads every zone and dose: 3 units, where a filter by zone or by dose would give 2;
  - the two unscored readings: a near unit left out, an unknown zone in the high reading, a screen-rejected interior unit, and a missing screen verdict;
  - that each of these refuses: a missing zone label, a unit without its zone field, and labels `e2_zones.zone_label` never writes on a counted draw ("D", "B, inside prior", "A x", a near mark without its gap or with more after it, an empty label, the not-monotone mark);
  - CC-6 by zone, passing and failing.
- The hit scenario also checks the report's unscored readings beside E2-1b.
- A mutation check after the fixes (scratch copies of the scorer, one change at a time): the self-test caught all 19 mutations tried, among them E2-1 filtered by zone or by dose, a missing label read as unknown, the earlier loose label pattern, and each unscored reading broken.

Run on 2026-10-19, with the analysis scripts of `claude/h3b-analysis` (82ddde8) through `--h3b-dir`: **OK** (hit scenario 28 of 28, Brier 0.0612; void scenario 14 void cells).

Run again on 2026-10-21, after E2-1b was added, with the pinned analysis scripts in this folder: **OK** (hit scenario 29 of 29, Brier 0.0759, expected misses 7.15; void scenario 15 void cells; E2-1b's reader fixture OK). The analysis scripts' own self-tests, on fixtures only, were also OK: `outcomes.py`, `e2_zones.py`, `e2_analysis.py --no-dev`, `e3_analyses.py` and `e4_analysis.py --no-dev`.

Run again on 2026-10-21, after the review fixes (E2-1b at 0.4, the exact zone labels, the unscored readings, the extended fixture): **OK** (hit scenario 29 of 29, Brier 0.0715, expected misses 7.05; void scenario 15 void cells; E2-1b's reader fixture OK). The analysis scripts' self-tests were also OK: `outcomes.py`; `e2_zones.py` with its pilot group skipped; `e2_analysis.py --no-dev` (it reads the pilot's files in the repository); `e3_analyses.py`; `e4_analysis.py --no-dev`.

Run again on 2026-10-22, after that day's wording change (the cells file's flag `headline_cell`, and the scorer's report key and lines; see the end of this file): **OK** (hit scenario 29 of 29, Brier 0.0715, expected misses 7.05; void scenario 15 void cells; E2-1b's reader fixture OK). The analysis scripts' self-tests were also OK, on fixtures: `outcomes.py`; `e2_zones.py` with its pilot group skipped; `e2_analysis.py --no-dev` (it reads the pilot's files in the repository); `e3_analyses.py`; `e4_analysis.py --no-dev`; `klists_h3b.py`, `xweights.py` and `margin_curves.py`.

Run again on 2026-10-22, after TODO-28 (E4's row "AV-min's world") and TODO-20 (`klists_h3b.py`: M8 off, KAT_DIGEST re-recorded), with the re-pinned scripts: **OK** (hit scenario 29 of 29, Brier 0.0715, expected misses 7.05; void scenario 15 void cells; E2-1b's reader fixture OK). The analysis scripts' self-tests were also OK, on fixtures, in one Python start:
- `outcomes.py`, with a new case: a record that is non-identifiable with only a main label reads "undecided" as Y and "interior" in the new row;
- `e2_zones.py` with its pilot group skipped; `e2_analysis.py --no-dev` (it reads the pilot's files in the repository); `e3_analyses.py`;
- `e4_analysis.py --no-dev`, with a new case: a REJECT whose record has only a main interior label is justified in the new row, and stays boundary under Y;
- `klists_h3b.py` (M8 frame off; KAT `28c2ac5b763f` fixed, `c5901759b6e7` constants), `xweights.py` and `margin_curves.py`.

Run again on 2026-10-22, after the fixes of the second agent's check (TODO-10, D1-D13), with the pinned analysis scripts unchanged: **OK** (hit scenario 29 of 29, Brier 0.0744, expected misses 7.15; void scenario 15 void cells; E2-1b's reader fixture OK; the TODO-10 fixtures OK). The analysis scripts' self-tests were also OK, on fixtures, in the same Python start: `outcomes.py`; `e2_zones.py` with its pilot group skipped; `e2_analysis.py --no-dev` (it reads the pilot's files in the repository); `e3_analyses.py`; `e4_analysis.py --no-dev`; `klists_h3b.py`, `xweights.py` and `margin_curves.py`. After that run one predicted value's wording in the cells file was corrected (E2-3's), so the scorer's self-test ran once more on the final cells file, with the same result.

---

## 10. Open points (for the owner and the checker), with proposals

1. **TODO-27 adds plant types to the E2 output. Done on 2026-10-20.**
   - `e2_analysis.py` writes `draw_types`: {k: plant type} for every k of the E2 run, from the E2 scope run's lines (SCOPE-H3A's plant fields), through `outcomes.plant_type`. `analyse --scope <scope.jsonl>` reads the lines. The new `collect` step gathers them from the scope run, with the E2 runs' records, screens, AV-min rows and labeller records.
   - Without scope lines, `draw_types` is null. The cells E2-3, E2-H and E2-O8 to E2-O11 are then void, and CC-5 fails, as before.
   - AV-min's E2 reading is split as OWNER-1 says. Its counts, its two cross counts, its onsets and its gaps to the labeller count on "DOL train, valve_flow" draws. On "DOL train, fixed" draws, and on a draw of unknown type, they are reported apart (`avmin_apart`).
   - `units` still carries every AV-min outcome. The scorer reads E2-3 and E2-O8 to E2-O11 from `units`, on the valve_flow draws that `draw_types` names, so no cell's reading changes.
   - The scorer's self-test now gets `draw_types` from `e2_analysis.analyse` itself, built from fake scope lines; before, the test added it by hand. Its void scenario passes no scope lines.
   - Outside TODO-27: `collect` takes AV-min's E2 decisions at T_fit 1.25 only from `avmin_regrade.py` lines (checklist item 3). **Done for E3 W and E4 on 2026-10-20** (point 4): `e3_analyses.py` and `e4_analysis.py` read their AV-min decisions the same way. Still open in opsbench: `h3b_stage1.py` builds the regrade for E4 only; its extension to E2's and E3 W's AV-min runs is being built. The analyses take the regrade files as options and do not depend on their names.
   - Still open: the labeller's budget flag per unit in the E2 and E4 outputs. With it, the scorer could stop treating every undecided label there as unknown.
2. **M1 screens.**
   - PREREG-H3B 9.4 item 1 lets M1 screens be skipped. Skipping them makes E2-1, E2-4, E2-O1 and the headline void, and CC-4 fails.
   - Proposal: run every M1 screen in v1: 12 screens, about 1.5 CPU-h. **Settled 2026-10-19:** they run (PREREG-H3B 9.4 item 1; `h3b_stage1.py` builds them).
3. **The headline's form.**
   - As asked, E2-H joins three parts, so its confidence is 0.45.
   - The "alike" parts no longer rest on equal information. The pilot told M1 and M1b apart (power 0.98-1.00), and OD21 withdrew the paired test. AV-min's part also depends on OD29 and TODO-27.
   - The re-plan says E2's headline "rests mainly on" the part measured with the labeller, which is E2-1 (0.8).
   - **Decided by the owner, 2026-10-19 (evening): the headline cell is E2-1 alone.** E2-2, E2-3 and E2-H are reported beside it. The cells file flags E2-1 as `headline_cell`, and the scorer prints it as "the headline cell (E2-1)".
   - With E2-1 as the headline cell, point 2 (the M1 screens) is no longer optional: without them the headline cell is void.
   - E2-1b (point 9) is reported beside the headline cell too, from 2026-10-21. The headline cell is still E2-1 alone.
4. **Pins. Set again on 2026-10-20, after TODO-27, and again the same day after the T_fit reading and the diff baseline; set again on 2026-10-22, after TODO-28 and TODO-20.**
   - After TODO-27: `e2_analysis.py` `cc8e4553…90d4` and `e3_analyses.py` `afd79a2f…a394`.
   - Then three changes (PREREG-H3B 6.4 and 6.7; 9.4 item 5 and 9.5):
     - `e3_analyses.py` (W) and `e4_analysis.py` read every AV-min decision at T_fit 1.25 from `avmin_regrade.py`'s lines (new options `--avmin-regrade`, repeatable, and the development switch `--avmin-own-t-fit`). The rule is `outcomes.at_t_fit`, the one `e2_analysis.py collect` used, now shared. A line at another T_fit, or one that does not reproduce its record, holds the decision. A decision without a line awaits the regrade. Neither is ever counted with the decide's own decision.
     - `e2_analysis.py` analyses E2's diff baseline, census_x's check by `research/e2_census.py` (its rule 8): `collect --census-run`, `analyse --census`, counts by operator and zone and by operator and dose, the false positives on the clean twins, and onsets. No cell reads it.
     - The scorer's self-test gives its fake E3 AV-min rows regrade lines at T_fit 1.25. Without them, E3 W would be pending and E3-WH void.
   - New pins: `outcomes.py` `ae481d50…f947c`, `e2_analysis.py` `5fa88bfe…891d`, `e3_analyses.py` `d374f09a…b927`, `e4_analysis.py` `4a18ff3f…73f4`. `e2_zones.py`, `xweights.py` and `klists_h3b.py` are unchanged since 82ddde8.
   - Self-tests on 2026-10-20, all OK: `score_h3b.py selftest` (hit scenario 28 of 28, Brier 0.0612; void scenario 14 void cells), and the self-tests of `outcomes.py`, `e2_analysis.py`, `e3_analyses.py` and `e4_analysis.py`.
   - What the cells read. E3-WH and E4-1 to E4-3 now read AV-min's decisions at T_fit 1.25, as section 2 and checklist item 3 say. Before, `e3_analyses.py` and `e4_analysis.py` read harness rows at the decide's own 1.5. A decision awaiting the regrade, or held, is a missing row (section 9): E3-WH counts it both ways, and the E4 cells stay void until every draw of the walk has its decision at T_fit 1.25. No cell, band or confidence changed.
   - Set again on 2026-10-22 (the owner's decisions of that day):
     - TODO-28: `outcomes.py` names the main reading for E4's new row "AV-min's world" (`Y_AVMIN_READING`), and `e4_analysis.py` writes that row beside the relabelled rows (section 9). Y is unchanged.
     - TODO-20: `klists_h3b.py` sets `M8_FRAME` to "off", because M8 is dropped (there is no stage 2). Its `KAT_DIGEST` is re-recorded, as the file says. The E4 and E2 M1 orders do not move: each list has its own sort key, and a fake derivation (a scratch check, not committed) gives the same two orders under "stations" and "off". `KAT_FIXED` is unchanged.
     - New pins: `outcomes.py` `f561bc90…f9f7`, `e4_analysis.py` `8ce4709c…85cf`, `klists_h3b.py` `e051b8ff…19e7` (before: `ae481d50…f947c`, `4a18ff3f…73f4`, `da64fd4a…64ab`). `e2_analysis.py`, `e3_analyses.py`, `e2_zones.py` and `xweights.py` are unchanged.
     - No cell reads the new row, and no cell, band or confidence changed.
   - After any later analysis change: set the pins again in `cells-h3b-stage1.json`, rerun the self-test, and have the second agent check the scorer against the final scripts.
   - `e3_analyses.py`'s `PRIMARY_SET` now makes Y primary on "subsample", all 23 k (OWNER-1). This does not change what the E3 cells read: they name their set.
5. **The second agent's check** of each cell (TODO-10). **Done on 2026-10-22.** It found 12 cells fine and 17 with a defect, through thirteen defects, D1-D13; 13 of the 17 cells were affected in a score or a confidence. **All thirteen were fixed the same day** (the change log lists each).
6. **S1-1 reads the S1 counter's file,** the one input that is not an analysis output.
   - **Fixed on 2026-10-22 (D11).** The counter is built (opsbench `research/h3b_stage1.py count`). It writes per-step CPU-h (`steps[].cpu_h`), not the proposed `stage1_cpu_s`, so the cell now reads the stage-1 steps' sum. It counts each job's finishing attempt only, and the cell is scored only when stage 1 ran in full by the cut-off (sections 8.4 and 9).
   - Still the owner's choice (Saturday): keep S1-1 so, or drop it and report CPU unscored, if the scorer should read analysis outputs only.
7. **Y on all types.** E3-Y0 and E3-YH read the subsample, as OWNER-1 (approved 2026-10-19) keeps Y on all five types. Settled.
8. **When a block is cut.** If E4 or E2 does not finish by the slip date, their cells are void ("block not finished"). They are not scored on a shorter prefix.
9. **The strict case, E2-1b. Approved by the owner on 2026-10-21.**
   - The owner's three aspects of a task: (1) does the shown information settle the answer (no answer, one, or several); (2) is the shown information true of the generator's world; (3) is the key or grader right in that world. A check from the generator's side cannot see aspect 1 fail, since the hidden world always settles its own answer. The clean evidence for the claim is tasks whose information is true but does not settle the answer.
   - E2-1, the headline cell, counts M1 units. Their documents misstate the plant (50 Hz shown, a slower pump run), so they fail aspect 2: a mixed case, like D1. E2-1b counts M1b units in zones A and B, where the as-built deficit is inside the documented 2B tolerance, so the information is true (at 2 Hz, only to the threshold's precision: section 8.1). An interior Y there fails aspect 1 while its information is true: a hidden-state blind spot. By the argument above, a check from the generator's side cannot catch it. That is the owner's argument, not a result: E2 tests one such check, the screen.
   - So E2-1b is reported beside the headline cell, as "the strict case (cell E2-1b ...)", with two unscored readings (section 9). **The headline cell is still E2-1 alone.** No other cell, band, confidence or check changed, apart from CC-6, which now also compares the counts by zone (section 5).
   - Its forecast is low (0.4, section 8.1): on 6 draws, the most likely result is no such unit. It was 0.3 until a review the same day found that the screen rate had been taken from rejections on draws that have no unit this cell counts.

---

## 11. Addenda after the freeze

None.

---

## How this file was made, and sealing

- **Written** on 2026-10-19 in the worktree `_work/h3b-predictions` (branch `claude/h3b-predictions`, from research main f0f1ac4). Read: the PREREG-H3B draft (`_work/h3b-prereg`), the work plan, the re-plan, the study plan, the documents of section 4, and the four analysis scripts at 82ddde8 (`_work/h3b-analysis`).
- **PREREG-H3A.md was not opened.** One content search of it (for "prior" and "expected") printed four lines. One of them names the sealed runner's control folder and its control files. That folder is not one of the closed folders of H3a 7.1, and it was not touched.
- **Not opened, listed or searched:** the closed folders of H3a 7.1 and their parent; the operator's brief; `D:/worldparts-data/h2`; any codex-home folder; any process command line. No seal.py subcommand was run. Every listing of a folder that could hold the brief was filtered; none printed its name.
- **Runs:** none. Only the scorer's self-test (fake inputs, about 2 CPU-seconds), a read of AV-min's development records (A6b, b6m, A8) through `e4_analysis.py`'s functions, and the band arithmetic (about 6 CPU-seconds).
- **Changed on 2026-10-20** by the TODO-27 builder, in the same worktree: section 10 points 1 and 4, the cells file's pins and status, and the scorer's self-test (its fake E2 output now gets `draw_types` from `e2_analysis.py`). No cell, band or confidence changed. The builder read the dev-e2 smoke outputs of 2026-10-19 (k14002, k14006) and no reported output.
- **Changed again on 2026-10-20** by the builder of the T_fit reading and the diff baseline, in the same worktree: section 4's note, section 10 points 1 and 4, the cells file's pins and status, and the scorer's self-test (regrade lines for its fake E3 AV-min rows). No cell, band or confidence changed. The builder read development outputs only (section 4's note) and no reported output.
- **Changed on 2026-10-21** by the builder of E2-1b (the owner's new cell), in the same worktree: sections 1, 2, 4 (its note), 5 (CC-6), 6.1, 7, 8.1, 9 and 10 (points 3 and 9); the cells file (the cell and its status); the scorer (E2-1b's reading through `e2_yz`'s new `zones` and `doses`, CC-6 by zone, the report line beside the headline cell, and the self-test). No other cell, band or confidence changed. The pins are unchanged: no analysis script changed. New SHA-256: `cells-h3b-stage1.json` `27152c79d61a035b84b5ab700f4d5df3ac736f269a2ef9fc4a8c15f6c06ce684`, `score_h3b.py` `80e6eaa31a5c54d165afbb99ed55a584f5e49f7c3f8fea9a7e5658bb1ce6d1f7` (before: `d4264d26…11ef` and `013ccd0f…5814`). The forecast's arithmetic is a scratch script (section 8.1), not committed.
- **Changed again on 2026-10-21** by the fix pass after two reviews of E2-1b (one checking the mechanics, one the forecast), in the same worktree:
  - E2-1b's confidence, 0.3 to 0.4, and its predicted value, 0.4 to 0.56 units: the screen's rate is now the pilot's record on the units the cell counts (section 8.1). Sections 2, 6.1, 7 and 10 (point 9) follow.
  - Its basis (section 8.1): the near marks at 2 Hz, the gate's error restated, the screen-or-proxy and labeller variants, the comparison with E2-1 corrected (two thirds of E2-1's 2 Hz units are on fixed draws, not half), and arguments marked as arguments.
  - The scorer: zone labels read exactly as `e2_zones.zone_label` writes them, with a missing label refusing; two unscored readings beside E2-1b (without near units; Y interior but the screen rejected); the fixture extended so that E2-1 must read every zone and dose (section 9).
  - Section 4's notes: the pilot files the self-tests read.
  - No other cell, band or confidence changed. The pins are unchanged.
  - New SHA-256: `cells-h3b-stage1.json` `947f639e81fca1821dd136b56688a53bb6661de4d67ddc678b59ae94ddad7792`, `score_h3b.py` `c5ec42045a08b1c7bfb7bcfe272be0ca0130b259721517dd37a60e4ab0dda261` (before: `27152c79…e684` and `80e6eaa3…d1f7`). The corrected forecast and the mutation check are scratch scripts, not committed.
- **Changed on 2026-10-22** for publication, in the same worktree. Wording only:
  - E2-1 is called "the headline cell" in sections 2, 6.1 and 10 (points 3 and 9) and in this list. Section 10, point 5 no longer gives a reason.
  - The cells file flags E2-1 as `headline_cell`, and its status says so. The scorer reports it under the key `headline_cell_E2_1` and prints "the headline cell (E2-1)"; its constant, report lines and self-test are renamed to match (section 9).
  - No cell, band, confidence, check or pin changed. No analysis script changed.
  - The writer read no stage-1 output, no sealed folder and no development record under `D:/worldparts-data`, and ran the self-tests on fixtures only (section 9; `e2_analysis.py --no-dev` read the pilot's files in the repository, as before).
  - New SHA-256: `cells-h3b-stage1.json` `2c17b2d177f4ec1efbc66cfeda2510bb5180b068eda2b35025f1b22d67d90b34`, `score_h3b.py` `c5d4834e97c349c54e0c5d1b98562bbbe8937fc284664dd248beb5d003f37651` (before: `947f639e…7792` and `c5ec4204…a261`).
- **Changed again on 2026-10-22** for two of the owner's decisions of that day, in the same worktree:
  - TODO-28. A critic confirmed that Y on E4 cannot count a REJECT as justified when only AV-min's world makes the draw non-identifiable. As the owner decided, Y stays as registered, and E4 reports a separate row, "AV-min's world", read at the main label. `outcomes.py` (the constant `Y_AVMIN_READING` and a self-test case) and `e4_analysis.py` (the row, a field per draw, a summary line and a self-test case) changed. The labeller did not change. The status list at the top and sections 4 (its note), 9 and 10 (point 4) follow.
  - TODO-20. M8 is dropped, so `klists_h3b.py` sets `M8_FRAME` to "off" and its `KAT_DIGEST` is re-recorded (section 10, point 4).
  - The cells file's three pins and its status are set again. No cell, band, confidence or check changed, and the scorer did not change.
  - The writer read no stage-1 output, no sealed folder and no record under `D:/worldparts-data`, and ran the self-tests on fixtures only (section 9).
  - New SHA-256: `cells-h3b-stage1.json` `3706de39ebcdae2acc1feadbdddad175b025cc7b1eee6318f11b42cd4d25d700` (before: `2c17b2d1…0b34`); `outcomes.py` `f561bc90f7d8ff9c8385616be88b774db0a8aa802183c0f74a376eb04d93f9f7`, `e4_analysis.py` `8ce4709cad4d8bb56231d5ef6f4fa5ae7d3e05d6552b15a777e561d4367585cf`, `klists_h3b.py` `e051b8ff4f710c4326dea5e766fd45e39b1d47e55c62f419ccc31be84c5a19e7`. `score_h3b.py` is unchanged (`c5d4834e…7651`).
- **Changed again on 2026-10-22: the fixes of the second agent's check** (TODO-10), in the same worktree. The check (on a787442) found 12 cells fine and 17 with a defect, through thirteen defects. Each is fixed:
  - **D1** (E2-O4 to E2-O11; the scorer). `fired_by` read "known not fired by d" from the onset's lower end, which ignores unknown units below it, the clean twin's included. It now reads the draw's series: not fired only when every unit at a dose of d or less is known and did not fire. An infeasible unit is left out of the series, as `e2_analysis` does. Sections 6 and 9.
  - **D2** (E4-3; the scorer). Its high reading is now (boundary + pending + listed) / (n + listed). Section 9.
  - **D3** (E4-2, E4-3; text). Section 2 item 4 now says that in E4 the boundary rule's choice 6 decides a void certificate ("not justified", in both readings), as the scorer and `e4_analysis.relabel` already did. Section 9.
  - **D4** (E3-WH; the scorer and the cells file). It is void unless the kept set holds 23 k (`kept_k`): under OWNER-29's fallback it is void, not scored at a confidence set for 23 draws (0.85 there, about 0.55 on 6-8 draws). Sections 6.2, 8.2 and 9.
  - **D5** (E2-O9, E2-O11). P = 0.58 given 2 or more valve_flow draws, so 0.6 (was 0.65; the earlier 0.63 held only for exactly 4 draws). Section 8.1.
  - **D6** (E2-O4 to E2-O7). The labeller's onset bases now include the clean twin (E3-YH's HEAD priors): E2-O4 0.78, so 0.8 (was 0.85); E2-O6 0.78, so 0.8 (unchanged); E2-O5 and E2-O7 0.71, so 0.7 (unchanged). Section 8.1.
  - **D7** (E2-O6). Its stated 0.83 is replaced (its prior gives 0.89 without the clean twin, 0.78 with it).
  - **D8** (E2-O7). Its mean is 1.6 without the clean twin (was given as 1.7), 1.9 with it.
  - **D9** (E2-O3). The 2 Hz construction is stated, its fixed-draw prior is marked as a judgement, and the means are 2.3 and 3.2 (were given as 2.4 and 3.3). Its confidence, 0.85, is unchanged. Section 8.1.
  - **D10** (E2-2, E2-3, E2-H). The joint model is stated (the labeller's rates apart, AV-min's shared; a Gaussian latent per draw and dose; confidences given that the cell is scored), with its sensitivities. E2-2 0.83, so 0.85 (was 0.8); E2-3 0.70, so 0.7 (was 0.75); E2-H 0.45 (unchanged); E2-1 0.81 (unchanged). Section 8.1.
  - **D11** (S1-1; the scorer and the cells file). It reads what the counter as built writes, the stage-1 steps' `cpu_h` (the CPU of each job's finishing attempt; retried and stopped attempts are not counted), and is void unless stage 1 ran in full by the cut-off (`steps`, `built`). Its basis leaves out the operator's replacement screens (72 CPU-h, was 78) and its spread is made explicit; the band, 55-105, and the confidence, 0.75, are unchanged. Sections 1, 6.4, 8.4, 9 and 10 (point 6).
  - **D12** (E2-2; text). Its void rule, under 6 pairs, is now in sections 2, 6.1 and 9, as the cells file already had it.
  - **D13** (E3-XHn). P = 0.84 is rounded to 0.85 by section 8's rule (was 0.8 with no reason given). Section 8.2.
  - Also: the method states that confidences are given that the cell is scored (section 8); three predicted values say "about" where a share and a count differed (E3-XH, E3-WH, E4-1); E2-2's and E2-3's predicted values follow the stated model; section 7's counts are 4, 10 and 15 by band, with 7.15 expected misses and an expected Brier score of 0.172; OWNER-27 and OWNER-29 join the list at the top; sections 4 (its note) and 10 (point 5) follow.
  - The scorer's self-test has new fixtures for D1, D2, D4 and D11, and its CPU input is now a counter file (section 9). All self-tests ran on fixtures (section 9).
  - No band changed. No analysis script changed, so the pins are unchanged. No opsbench code changed. The writer read no record, no stage-1 output and no sealed folder.
  - New SHA-256: `cells-h3b-stage1.json` `34320ab00a24efc3682381cc78375ad2240fb4dd99ae115f91091833551d95b3`, `score_h3b.py` `20cc4846a896329e00b763e62cdb6c7254943d0f1cddbaf074c694ca82c91067` (before: `3706de39…d700` and `c5d4834e…7651`).
