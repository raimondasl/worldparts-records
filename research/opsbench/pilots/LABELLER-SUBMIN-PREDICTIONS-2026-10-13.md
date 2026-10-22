# Predictions: the labeller's sub-minimum runs (frozen)

**Date:** written 2026-10-13, with design v3 (`LABELLER-SUBMIN-DESIGN-2026-10-13.md`).

**Status: frozen** by the commit that adds this file on branch `claude/labeller-submin-v3`, pushed 2026-10-14 before any labeller run. Changes after it go only into §12, as dated addenda.
- **The freeze.** The prediction cells are frozen by the commit that adds them, pushed before any labeller run (smoke runs on D3 or D3-H1 included). The freeze commit is the last commit on branch `claude/labeller-submin-v3` that changes this file before the first labeller run. The repository merges with merge commits, so that hash survives the merge. The hash and the push time go into the results file and into every run's `--label`. Any later change is a dated addendum below the cells (§12), never an edit of a cell.
- The original cells are scored whatever an addendum says.
- It replaces v2's §8.2–§8.7 and applies review 2's points P1–P5, N1 and N5 (`LABELLER-SUBMIN-REVIEWS-2026-10-13.md`), the v3 check's items for this file, and the fix check's R1–R5 (design §15). §11 lists what changed from v2.
- The owner's decisions of 2026-10-13 are assumed (design §1). No cell is disjunctive.

**Freeze record** (filled in on the branch before the first labeller run; the commit that fills it is then the freeze commit):
- speed-ups in force (design §9): **S1, S4 and S8**, the design's recommendation, which the owner took on 2026-10-13. So:
  - run 1's six M1 draws run wide only, and their narrow cells are void;
  - HEAD trains without a worn pump in stage B, and every stage-C draw, get 15-minute budgets;
  - `generator_policy` gets one reading refit.
- filled in 2026-10-14, before any labeller run of any kind.

A commit cannot hold its own hash. So the freeze commit's hash and push time, the labeller code commit and the frozen package's sha12 under `D:/worldparts-data/labeller/pkg/` are written in the results file, not here.

---

## 1. The run list and smoke runs

**No labeller run of any kind comes before the freeze** (smoke runs included).

**The run list.**

| Stage | Draws |
|---|---|
| A | D1: `D:/worldparts-data/census/controls-final/0bc65c2/dev/ops-f3-002/a000` |
| B | run 1's k10022, k10042 and k10002 at M1_2 and M1_3 (`D:/worldparts-data/mutation/pilot-m1m1b-20261007/draws/k<k>/M1_<d>.pkl`); k10022 `clean.pkl` (same folder); k12006 and k12000 (`D:/worldparts-data/labeller/fixtures/ops-f3-c12006-0`, `…/ops-f3-c12000-0`) |
| C | k10046 `clean.pkl` (`…/pilot-m1m1b-20261007/draws/k10046/`); k13006, k13014, k13016, k13024 and k13064 (`D:/worldparts-data/avmin/calib/draws/`) |

**Smoke runs** come after the freeze, and may use only:
- **D3:** `D:/worldparts-data/census/controls-final/0bc65c2/dev/ops-f3-002/a003` (pipe scaling 28.9 ×, with a trim witness at 4.07 % in narrow on 10-08, so the threshold step is exercised);
- **D3-H1:** `D:/worldparts-data/h1/witness/d3/data/task_a60.pkl` (a documented throttle with a leak, so the leak step and a documented w* are exercised);
- the test suite's synthetic states.

Smoke runs write to `D:/worldparts-data/labeller/runs/submin-smoke-*`. Their results are not findings and are not reported as such.

---

## 2. Scoring rule (fixed before any run)

1. **Cells.** One prediction per draw, setting, reading, margin and bracket, and per family where a row says so. "NI ×3 (0.95)" is three cells at 0.95, one per margin (power 0.10, ln 3, ln 10). "X / Y / Z" lists the three margins in that order. A row with one confidence applies it to every cell of the row.
   - **"–" entries are not cells** (for example the first entry of "– / T / T (0.6)", or "–" in a label column). They are neither hit, miss nor void, and are not counted. A confidence beside them applies to the other entries only.
   - **Defaults** (§5, P0-*) give one cell per draw, setting and margin in their scope where no row gives that reading's cell. A row cell replaces the default. "Given row by row" means the named draws get no default cell: where their row is silent, there is no cell. §5's expansion table lists every default cell, so the count is fixed now, except P0-6, whose cells the run sets by a fixed rule.
2. **Which result.** The record's final class and labels: after the threshold step, its extra pass, and on D1 the band (design §5.5, step 10). `class_search_only`, `class_before_band` and `labels_before_band` are reported, never scored.
3. **Hits.**
   - A class cell is a hit when the run gives that class.
   - A label cell is scored only when that reading's class at that margin is NI (or NI(tol) for a lo label). Otherwise it is void.
   - A family label cell is scored only when that family has a candidate within the margin at that bracket: any row of the family disjoint from the gold at that bracket with KL within the margin, step-1 rows included, interior or not (design §6.2). Otherwise it is void.
   - A number is a hit when it lies inside the stated interval or bound. A number whose quantity was not computed is void.
   - **A relational cell** ("X = main", "pp-f = pp-c", "= main") is one cell per margin (and bracket, for labels). It is a hit when the run's two values are equal there, whether or not a cell predicting either value hit. It is void when either value is void or was not computed.
   - **A band edge** at ln 3: walking outward from the profiled world's magnitude, the last grid point before the first point that is not a member or has KL > ln 3. A direction that reaches the grid end without a failure has its edge at the grid end.
4. **By construction.** The cells in §5's "By construction" table are not scored.
5. **Void cells** are listed with their reason: the class is not NI; the quantity was not computed; the budget ran out; or a speed-up named in the freeze record removed them. A speed-up added after the freeze also voids its cells, which are then listed apart as "voided after the freeze".
   - S1 voids the narrow M1 cells (PB-1, PB-3, PB-5, PB-7, PB-9, PB-11), and the default cells on those six settings.
   - S5 voids PA-20.
   - S6 voids PA-15 when the air family is interior at hi.
   - S4 and S8 void no cell; the confidences below were set knowing they may be taken.
   - **A stage the owner does not approve** (or stops): its cells are void, listed apart as "stage not run".
6. **Report:**
   - hits over scored cells, per confidence band (≤ 0.6, 0.65–0.75, ≥ 0.8), per stage and in total;
   - the Brier score, the mean of (confidence − hit)², over all scored cells and over stage A alone.
7. **Inspection, both ways (review 2, P4).**
   - **Stage A:** the defect checklist (§3) is applied to every cell, hits included, before stage A is reported.
   - **Stages B and C,** each stage apart: it is applied to every miss at confidence ≥ 0.85, and to the same number of hits drawn at random (all of the stage's hits if there are fewer).
     - **The draw:** Python's `random.Random(s).sample(hits, k)` (the standard library's Mersenne Twister), in the run's interpreter. s = int(the first 8 hex digits of the freeze commit, 16); k is the stage's number of such misses.
     - **The order of `hits`:** the stage's scored hits in this file's order. First the row cells, by ID (PB-1 to PB-17, PC-1 to PC-6), each row's columns left to right. Then the default cells: P0-1 to P0-5 in §5's expansion order (draws as listed there, narrow before wide), then P0-6 by reading (`primary`, `unforced`, pp-c), draw in §1's run-list order, narrow before wide. Then PG-2 to PG-7, which go with stage C. Within an entry, margins go power 0.10, ln 3, ln 10, and brackets hi before lo.
   - A defect found voids the cells it affects and is reported. The labeller is fixed and the stage rerun only after an ask. The outcome is reported either way.
8. **No prediction changes after the freeze.** Any later change is a dated addendum below the cells (§12), never an edit of a cell, and the original is still scored.
9. **Aggregates (PG-*)** are one cell each.
   - An aggregate is void when its scope holds nothing to check: PG-2 when no new certificate was written; PG-3a, PG-3b and PG-5 when no main label at hi exists on the draws or stages they name; PG-4 and PG-6 when no main label exists in stages A–C; PG-7 when no fill-twin row was built. A vacuous truth is not a hit.
   - An aggregate is void when a stage in its scope did not run.

---

## 3. Defect checklist (yes or no per item, per cell)

1. **Certificates.** Every certificate behind the cell passes `--verify`, rerun in a separate process.
2. **Membership.** The deciding worlds are members of W_D⁺ and of the reading, recomputed from the certificate, not read from the record.
3. **Twin positions.** T sits at c⁺ or c⁻ on its own side; T⁻ is T moved by exactly 2ε; c⁺ counts and c⁻ does not, under `counted`.
4. **Flip closure by hand.** The deciding world's and w*'s near faults at each bracket, from design §5.2's τ table, and every flip combination, recomputed by a short script on the record's numbers, outside the labeller.
5. **Reach from bounds.** Where a buffered refit decided interior, its bounds exclude the open band, or the 10⁻⁹ relative rule applied (design §6.1).
6. **Run order.** The class scored is the final class. Step rows entered main, `unforced` and `primary`, not `classic`. Band rows entered through the flip test only. The extra pass ran if, and only if, a class changed after the step.
7. **Early stop.** `stopped` is not an early stop, or the stopping world is interior at hi.
8. **Gold class.** When w* is not documented, KL_o's hypothesis has a stage-1 or later fit (stage 1, fill, fill twin, step or band). KL_o may still equal a stage-0 value, when that fit did not improve on its stage-0 start.
9. **Budgets.** Step CPU is within 600 s plus one refit; reading refits within 600 s plus one refit. Every `undecided (budget)` is named.
10. **Families.** Each family's label is recorded, and the reading's label follows the fixed order (interior, threshold tie, near-threshold, gold near threshold, undecided).
11. **Hidden information.** Main and `primary` use no MAG_PRIOR, generator policy or narrow rows. Every τ equals `tol_bracket` at m_min, with the sub-side cap.
12. **Readings.** The parsimony sentence is detected exactly where the ticket has it (absent on D1). `classic` excludes sub-minimum, forced, fill-twin and step rows.
13. **Bands.** The walk starts at the profiled world's magnitude, goes both ways, stops after two points above 23.03 or at the grid end, and the edge follows §2 item 3.
14. **Against 10-08.** Where `classic` differs from the 10-08 class, the search difference that explains it (budget, stage-1 order, early stop) is named before any sub-minimum effect is claimed.
15. **Off switch.** The 49 old certificates re-verified (PG-1) before the D1 run.

---

## 4. Abbreviations

- **Classes:** NI non_identifiable; NIt non_identifiable(tol_dependent); Ab absorbed; MC misfit_answer_changing; MP misfit_answer_preserving; PCb parsimony_conflict (boundary).
- **Labels:** I interior; T threshold tie; N near-threshold; G gold near threshold; U undecided; "–" no label, because the class is not NI (not a cell, §2 item 1).
- **Margins:** power 0.10 (KL 0.0660), ln 3 (1.0986), ln 10 (2.3026).
- **Brackets:** hi (the range-rule tolerance, primary); lo (the A5.1 floor, "at the floor").
- **Readings:** main; `primary` (design §5.6: `parsimony_pairs` counted on the unforced rows, on tickets with the sentence; `unforced` elsewhere); `unforced`; `classic`; pp-c `parsimony_pairs` counted; pp-f `parsimony_pairs` fitted; po `parsimony_order` counted; cf `parsimony_counterfactual` (D1 only); mm `mag_margin`; gp `generator_policy`.

---

## 5. Defaults (apply unless a row says otherwise)

| ID | Prediction | Conf. |
|---|---|---|
| P0-1 | `classic` class = the 10-08 main class at every margin, stages A and B (k10002 is given row by row). The 10-08 classes are listed below | 0.8 |
| P0-2 | gp class = the 10-08 gp class, stages A and B; Ab ×3 on stage C. The 10-08 classes are listed below | 0.85; 0.8 |
| P0-3 | mm class = main class, stages A and B (stage C, k10022 clean and k10002 M1@2 wide are given row by row) | 0.8 |
| P0-4 | pp-f = pp-c on HEAD tickets | 0.75 |
| P0-5 | po = pp-c on HEAD tickets (k10022 clean wide, k12000 narrow and stage C are given row by row) | 0.75 |
| P0-6 | the labels of `primary`, `unforced` and pp-c = main's labels, at every margin where that reading's class and main's class are both NI | 0.85 |

**The 10-08 classes behind P0-1 and P0-2** (power 0.10 / ln 3 / ln 10). Source: `D:/worldparts-data/labeller/runs/dev-20261008-review/records.jsonl` (line 1 D1, line 5 k12000) and `D:/worldparts-data/labeller/runs/dev-20261008-review-B/records.jsonl` (lines 1–8: k10022 M1_2, k10022 M1_3, k10042 M1_2, k10042 M1_3, k10002 M1_2, k10002 M1_3, k10022 clean, k12006). P0-1 reads `settings.<setting>.class`; P0-2 reads `settings.<setting>.readings.generator_policy.cls`.

| Draw | Main, narrow | Main, wide | gp, narrow | gp, wide |
|---|---|---|---|---|
| D1 | NI ×3 | NI ×3 | MP ×3 | MP ×3 |
| k10022 M1@2 | NI ×3 | NI ×3 | MC ×3 | MC ×3 |
| k10022 M1@3 | NI ×3 | NI ×3 | MC ×3 | MC ×3 |
| k10042 M1@2 | NI ×3 | NI ×3 | MC ×3 | MP ×3 |
| k10042 M1@3 | NI ×3 | NI ×3 | MC ×3 | MC ×3 |
| k10002 M1@2 | MC ×3 | MC / NI / NI | MP ×3 | MP ×3 |
| k10002 M1@3 | MC ×3 | NI ×3 | MP ×3 | MP ×3 |
| k10022 clean | Ab ×3 | Ab ×3 | Ab ×3 | Ab ×3 |
| k12006 | Ab ×3 | Ab ×3 | Ab ×3 | Ab ×3 |
| k12000 | Ab ×3 | Ab ×3 | Ab ×3 | Ab ×3 |

**How the defaults expand into cells** (§2 item 1). "Settings" counts draw-settings; each gives three cells, one per margin. S1 voids the narrow M1 settings (§2 item 5).

| Default | Draws and settings it covers (no row gives that cell) | Settings; cells | Of these, narrow M1 (void under S1) |
|---|---|---|---|
| P0-1 | k10022 M1@2, k10022 M1@3, k10042 M1@2, k10042 M1@3, both settings (NI ×3); k10022 clean narrow and k12006 both settings (Ab ×3). D1, k10022 clean wide and k12000 have row cells (PA-5, PA-16, PB-14, PB-16, PB-17). k10002 has row cells where its row gives one (PB-9 to PB-11) and no cell on M1@3 wide | 11; 33 | 4; 12 |
| P0-2 | every stage-B draw, both settings, at its 10-08 gp class above (0.85); the six stage-C draws, wide, Ab ×3 (0.8). D1 has row cells (PA-6, PA-17) | 18 + 6; 54 + 18 | 6; 18 |
| P0-3 | k10022 M1@2 and M1@3, k10042 M1@2 and M1@3, both settings; k10002 M1@3, wide; k12006 and k12000, both settings. k10002 M1@2 wide has a row cell (PB-10) | 13; 39 | 4; 12 |
| P0-4 | k10022 M1@2 and M1@3, both settings; k10002 M1@2 and M1@3, narrow; k10022 clean, k12006 and k12000, both settings; stage C: k10046, k13006, k13014, k13024, k13064 | 17; 51 | 4; 12 |
| P0-5 | k10042 M1@2 and M1@3, k10002 M1@2 and M1@3, both settings; k10022 clean narrow; k12006, both settings. k12000 narrow has a row cell (PB-17). k10022 clean wide, k10046, k13006 and k13014 need no po cell: po is Ab there by construction (below), and their pp-c cell is in the row (PB-14, PC-1 to PC-3) | 11; 33 | 4; 12 |
| P0-6 | set by the run: one cell per reading (`primary`, `unforced`, pp-c), draw, setting, margin and bracket where that reading's class and main's are both NI (NI or NI(tol) for a lo label). Where nothing was forced, `unforced` = main and `primary` = pp-c by construction, so only the pp-c cell counts there; on D1 no cell counts. The results file lists the cells | – | – |

**By construction (not scored):**

| Cell | Why |
|---|---|
| `unforced` = main, and `primary` = pp-c, where nothing was forced | the same rows |
| on D1: `primary` = `unforced` = main; no pp or po class | no sentence, nothing forced |
| KL_o = 0 where w* is documented | w* is a row at KL 0 (design Default 27) |
| po = Ab on documented gold-none draws | w* at KL 0 drops every single |
| on documented single-fault golds, pp-c and pp-f drop every pair witness | w* at KL 0 is a single |
| a reading that only removes rows (`unforced`, `primary`, pp, po) is never NI where main is not | no witness is added |
| a label interior at hi is interior at lo | design §6.1 (N3) |
| on k12000, k13016, k13024 and k13064, no world answering "no fault" is interior at hi | the gold's fault lies within τ_hi of its minimum, so the gold-side flip gives "no fault" (N1) |
| on k10002 narrow, the fill twin is not a member | worn pump and trim both act on `pump:TP1`, and narrow pairs must be component-disjoint |

---

## 6. Stage A: D1

Gold {throttled_valve 37.1}; w* not documented; no parsimony sentence; nothing forced. Bands: narrow trim 0–8, wide trim 0–9, wide air 0–6, step 0.25.

| ID | Setting | Item | Prediction | Conf. |
|---|---|---|---|---|
| PA-1 | narrow | main class | NI ×3 | 0.95 |
| PA-2 | narrow | KL_o (the gold class: throttle + a trim below 4 %) | ≤ 1·10⁻⁵ | 0.85 |
| PA-3 | narrow | main labels at hi | T ×3 | 0.8 |
| PA-4 | narrow | main labels at lo | I ×3 | 0.9 |
| PA-5 | narrow | `classic` class; `classic` KL_o | NI ×3; > 2.30 | 0.9; 0.9 |
| PA-6 | narrow | mm; gp | NI ×3; MP ×3 | 0.9; 0.85 |
| PA-7 | narrow | cf counted; cf fitted | Ab ×3; NI ×3 | 0.8; 0.75 |
| PA-8 | narrow | trim band edge at ln 3, going up; going down | 5.75 ± 0.25; 2.5 ± 1.0 | 0.75; 0.5 |
| PA-9 | wide | main class | NI ×3 | 0.95 |
| PA-10 | wide | KL_o | ≤ 1·10⁻⁵ | 0.8 |
| PA-11 | wide | main labels at hi (the claim-rule cell is power 0.10; note below) | I / I / I | 0.5 / 0.65 / 0.7 |
| PA-12 | wide | main labels at lo | I ×3 | 0.9 |
| PA-13 | wide | family labels at hi, ln 3: trim; air | I; I | 0.5; 0.55 |
| PA-14 | wide | family labels at lo, ln 3: trim; air | I; I | 0.9; 0.9 |
| PA-15 | wide | KL of the air family's twin (air moved to 3 % − ε) | > 2.30 | 0.75 |
| PA-16 | wide | `classic` class; `classic` KL_o | NI ×3; > 2.30 | 0.9; 0.75 |
| PA-17 | wide | mm; gp | NI ×3; MP ×3 | 0.9; 0.85 |
| PA-18 | wide | cf counted; cf fitted | Ab ×3; NI ×3 | 0.8; 0.7 |
| PA-19 | wide | trim band edge at ln 3, going up; going down | 6.75 ± 0.5; 1.5 ± 1.0 | 0.55; 0.45 |
| PA-20 | wide | air band edge at ln 3, going down; going up | ≥ 3.25; ≥ 4.25 | 0.65; 0.55 |

PA-1 to PA-20 hold 63 cells (28 narrow, 35 wide; each "×3" and "/" entry counts three). Label cells are void where the class is not NI.

**PA-11 and the claim rule** (plan §1.5 and D2; design §8.4). D1 counts as having an interior second answer only if its `primary` label in the wide setting, at the primary tolerance (hi), is interior at the primary margin, power ≤ 0.10 (KL 0.0660; OBJECTIONS §5 item 4, accepted by the owner in the pre-freeze list). The labels at ln 3 and ln 10 are reported beside it. On D1 `primary` = main by construction (§5), so PA-11's first cell (0.5) is the claim-rule cell.

---

## 7. Stage B

### 7.1 Run 1's M1 draws (HEAD tickets with the sentence; w* not documented; nothing forced)

Each cell gives its confidence in brackets.

| ID | Draw, setting | Main class | Main labels hi | Main labels lo | KL_o | `primary` class | Other |
|---|---|---|---|---|---|---|---|
| PB-1 | k10022 M1@2 narrow (gold none) | NI ×3 (0.95) | T ×3 (0.65) | I ×3 (0.9) | ≤ 10⁻⁵ (0.85) | NI ×3 (0.9) | po: Ab ×3 (0.85) |
| PB-2 | k10022 M1@2 wide | NI ×3 (0.95) | I / I / I (0.5 / 0.6 / 0.65) | I ×3 (0.9) | ≤ 10⁻⁵ (0.85) | NI ×3 (0.9) | po: Ab ×3 (0.85) |
| PB-3 | k10022 M1@3 narrow | NI ×3 (0.95) | I ×3 (0.75) | I ×3 (0.95) | > 2.30 (0.6) | NI ×3 (0.9) | po: NI ×3 (0.6) |
| PB-4 | k10022 M1@3 wide | NI ×3 (0.95) | I ×3 (0.85) | I ×3 (0.95) | ≤ 0.066 (0.7) | NI ×3 (0.9) | po: Ab ×3 (0.6) |
| PB-5 | k10042 M1@2 narrow (gold uv 42.2) | NI ×3 (0.9) | T ×3 (0.65) | I ×3 (0.8) | ≤ 0.02 (0.65) | Ab ×3 (0.7) | pp-f: NI ×3 (0.7) |
| PB-6 | k10042 M1@2 wide | NI ×3 (0.95) | I / I / I (0.5 / 0.55 / 0.6) | I ×3 (0.85) | ≤ 0.005 (0.6) | Ab ×3 (0.8) | pp-f: NI ×3 (0.7) |
| PB-7 | k10042 M1@3 narrow | NI ×3 (0.95) | I ×3 (0.7) | I ×3 (0.95) | > 2.30 (0.6) | NI ×3 (0.6) | pp-f: NI ×3 (0.8) |
| PB-8 | k10042 M1@3 wide | NI ×3 (0.95) | I ×3 (0.8) | I ×3 (0.95) | ≤ 0.066 (0.65) | Ab ×3 (0.6) | pp-f: NI ×3 (0.75) |
| PB-9 | k10002 M1@2 narrow (gold worn 11.9) | Ab ×3 (0.65) | – | – | ≤ 0.066 (0.65) | Ab ×3 (0.65) | `classic`: MC ×3 (0.7); mm: Ab ×3 (0.6) |
| PB-10 | k10002 M1@2 wide | NI ×3 (0.55 / 0.85 / 0.85) | T / I / I (0.5 / 0.8 / 0.8) | I ×3 (0.5 / 0.85 / 0.85) | ≤ 0.066 (0.6) | Ab ×3 (0.6) | pp-f: NI ×3 (0.5 / 0.7 / 0.7); `classic`: MC / NI / NI (0.7 / 0.85 / 0.85); mm: Ab / NI / NI (0.35 / 0.8 / 0.8) |
| PB-11 | k10002 M1@3 narrow | MP ×3 (0.55) | – | – | > 2.30 (0.6) | MP ×3 (0.55) | `classic`: MC ×3 (0.7); mm: MP ×3 (0.6) |
| PB-12 | k10002 M1@3 wide | NI ×3 (0.9) | I ×3 (0.65) | I ×3 (0.9) | ≤ 0.066 (0.6) | Ab ×3 (0.55) | pp-f: NI ×3 (0.7) |

On the M1 draws `primary` = pp-c by construction (nothing forced), so the `primary` column is also the pp-c prediction.

### 7.2 Clean draws (HEAD tickets with the sentence; w* documented, so KL_o = 0)

| ID | Draw, setting | Main class | Main labels hi | Main labels lo | `primary` class | Other |
|---|---|---|---|---|---|---|
| PB-13 | k10022 clean narrow (gold none; `pipe_scaling` forced) | Ab ×3 (0.85) | – | – | Ab ×3 (0.9) | nearest disjoint KL > 2.30 (0.85) |
| PB-14 | k10022 clean wide | Ab / NI / NI (0.8 / 0.55 / 0.6) | – / T / T (0.6) | – / T / T (0.6) | Ab ×3 (0.7) | pp-c = main (0.85); `classic`: Ab ×3 (0.8); mm: Ab ×3 (0.8) |
| PB-15 | k12006 narrow and wide (gold none) | Ab ×3 (0.9) | – | – | follows from main (by construction) | nearest disjoint KL > 23.03 (0.85) |
| PB-16 | k12000 wide (gold trim 5.229 on P1) | Ab / NI / NI (0.55 / 0.6 / 0.65) | – / T / T (0.65) | – / T / T (0.55) | = main (0.85) | the best ln-3 witness is a P1 trim below 4 % (0.7); po: Ab / PCb / PCb (0.55 / 0.6 / 0.6); `classic`: Ab ×3 (0.75) |
| PB-17 | k12000 narrow | Ab ×3 (0.55) | – | – | follows from main (by construction) | `classic`: Ab ×3 (0.85); po: Ab ×3 (0.55) |

---

## 8. Stage C (wide only; w* documented; HEAD tickets with the sentence)

| ID | Draw (forced label) | Main class | Main labels hi | Main labels lo | `unforced`; `primary` | Other |
|---|---|---|---|---|---|---|
| PC-1 | k10046 clean, gold none (`pipe_scaling`) | Ab / NI / NI (0.8 / 0.5 / 0.55) | – / T / T (0.55) | – / T / T (0.55) | Ab ×3 (0.7); Ab ×3 (0.7) | mm: Ab ×3 (0.75); pp-c = main (0.85) |
| PC-2 | k13006, gold none (`wrong_impeller_or_trim@TP1`) | Ab / NI / NI (0.75 / 0.5 / 0.6) | – / T / T (0.6) | – / T / T (0.55) | Ab ×3 (0.55); Ab ×3 (0.55) | mm: Ab ×3 (0.7); pp-c = main (0.85) |
| PC-3 | k13014, gold none (`wrong_impeller_or_trim@TP1`) | Ab / NI / NI (0.55 / 0.6 / 0.65) | – / T / T (0.65) | – / T / T (0.55) | Ab ×3 (0.6); Ab ×3 (0.6) | mm: Ab ×3 (0.7); pp-c = main (0.85) |
| PC-4 | k13016, gold low level 0.715 (`low_suction_level+throttled_valve`) | Ab / NI / NI (0.7 / 0.55 / 0.6) | – / T / T (0.6) | – / T / T (0.55) | Ab ×3 (0.55); Ab ×3 (0.85) | pp-c and pp-f: Ab ×3 (0.85); po: Ab ×3 (0.7); mm: Ab ×3 (0.7) |
| PC-5 | k13024, gold trim 6.044 on P1 (`wrong_impeller_or_trim@P1:sub`) | Ab / NI / NI (0.75 / 0.5 / 0.6) | – / T / T (0.6) | – / I / I (0.85) | = main (0.7); = main (0.7) | pp-c = main (0.8); po: Ab / PCb / PCb (0.75 / 0.5 / 0.6); mm = main (0.75) |
| PC-6 | k13064, gold trim 5.388 on P1 (`wrong_impeller_or_trim@P1:sub`) | Ab / NI / NI (0.75 / 0.5 / 0.6) | – / T / T (0.65) | – / T / T (0.55) | = main (0.7); = main (0.7) | pp-c = main (0.8); po: Ab / PCb / PCb (0.75 / 0.5 / 0.6); mm = main (0.75) |

---

## 9. Aggregate predictions

| ID | Prediction | Conf. |
|---|---|---|
| PG-1 | all 49 old certificates pass re-verification with the `--verify-root` fix | 0.95 |
| PG-2 | every new certificate passes `--verify` at the end of its run | 0.95 |
| PG-3a | no main label at hi is interior on k10022 clean, k12006, k10046, k13006 or k13014 | 0.85 |
| PG-3b | on k12000, k13016, k13024 and k13064, no world whose answer names a counted fault is interior at hi. (A world answering "no fault" cannot be: by construction, not scored) | 0.85 |
| PG-4 | at most 3 `undecided` main label cells over stages A–C | 0.65 |
| PG-5 | no main label at hi is `near_threshold` in stages A–C | 0.6 |
| PG-6 | no main label is `gold_near_threshold` in stages A–C | 0.75 |
| PG-7 | the fill-twin rows change a main class (against the same rows without them, recomputed from the record) only on k10002 M1@2 wide, at power 0.10 | 0.6 |

---

## 10. Bases

**D1 narrow.**
- The 10-08 band reaches 5.0 % at KL 1.1·10⁻⁴ (far at lo) and 5.75 % at 0.154; 6.0 % is at 85, and 2B fails from 6.5 %. So no narrow trim world reaches 6.625 % (interior at hi), and the lo label is interior.
- Air in narrow reached only KL 9.65 (the `mag_margin` refit, stage 1). No other family came within ln 10 on 10-08.
- The twin at 4 % ± ε inherits the witness's 4.7·10⁻⁷, so the hi label is a tie and KL_o falls below 10⁻⁵.
- The down edge: the up side reaches 1.66 pp above the witness's 4.09 % at ln 3. The narrow box and 2B bound the as-built pump on both sides, so the down side should reach about as far: 2.5 % ± 1.0.

**D1 wide.**
- The narrow world is a wide member, so the gold class fits at least as well.
- The trim family: the 10-08 pilot row (trim 4.066 %, KL 0.0969) is a member, so the family is within ln 3 and ln 10 before any stage-1 fit. 2B binds in both settings, so the extra trim reach comes mainly from the +0.5 Hz, about 1 pp: an up edge of 6.75 % ± 0.5, and interior at hi (≥ 6.625 %) about as likely as not. The down edge gains the same 1 pp from −0.5 Hz: 1.5 % ± 1.0.
- The air family: the witness at 3.589 % is far at lo (0.589 ≥ 0.5), so lo is interior. AV-min's free air optimum (observed data) is 3.99 %, and its sub-minimum air refit is 54 Δχ² behind, about 27 nats: so the air twin lies above ln 10, and the air band does not go below 3.25 %. Whether air reaches 4.05 % within the margin is open (0.55).
- The wide hi label is interior if either family is; the two are positively linked through the frequency, so 0.65 at ln 3.

**Run 1's M1 draws.**
- The 10-08 `mag_margin` refits put a counted trim at 5.0 % within every margin on k10022 M1@2 (3.4·10⁻⁷ narrow) and k10042 M1@2 (0.017 narrow, 0.004 wide). That gives the lo labels.
- **M1@3 (6 % speed).** A trim ≥ 6.625 % is only 0.5 pp above the 10-08 narrow witnesses (6.12 % and 6.13 %). The narrow witnesses need no as-built help, so the reach is likely.
- **Wide hi labels at M1@2 (PB-2, PB-6).** The 2 Hz offset is a 4 % speed loss, so the trim witness sits near 4 % (10-08 wide: 4.0003 % on k10022, 4.0 % on k10042).
  - Interior at hi needs a trim of at least 6.625 % within the margin. The gold adds no near fault: k10022's gold is none, and k10042's uv 42.2 lies 22.2 above its minimum, beyond τ_hi 10.5.
  - The wide `mag_margin` refits held a trim of 5.0 % at KL 2.8·10⁻⁹ (k10022) and 0.004 (k10042), so the first pp costs little (below power 0.10's KL 0.066 on both).
  - The rest must come as on D1, which has the same 4 % speed loss: an up edge of 6.75 % ± 0.5 at ln 3 (PA-19). So interior at hi through the trim is about as likely as not at power 0.10, and a little more likely at the wider margins.
  - **k10022 (PB-2):** a second family helps at ln 3 and ln 10. Air at 3.52 % was a wide member at KL 0.30 on 10-08 (stage 1), within ln 3 but not power 0.10; it is interior at hi from 4.05 %. Hence 0.5 / 0.6 / 0.65.
  - **k10042 (PB-6):** each pp of trim costs more (0.004 at 5 % against 2.8·10⁻⁹), and air (uv + air 3.63 %) reached only KL 1.43, within ln 10 alone. Hence 0.5 / 0.55 / 0.6.
- AV-min's twins at 3 Hz (k10022: 0.002; k10042: 0.039 Δχ²) give the wide KL_o.
- **pp-c on k10042.** The witness {uv, trim} is a pair; uv plus a sub-minimum trim has one counted fault and fits within the margin wherever KL_o does, so the pair is dropped and the class is absorbed. Counted as fitted faults, that world is a pair, and uv alone did not fit on 10-08, so pp-f stays NI.
- **k10002 (worn pump, about 300 s per stage-1 start).**
  - On M1@2 wide, H18 (worn 10.19 + air 4.39 %, KL 0.395) takes the stage-1 budget again, and H15 (worn + trim) is not reached.
  - H18 is interior at hi by its own flip test: air is 1.39 pp above its minimum; flipping the worn pump gives {air}, which is disjoint from {worn}; the gold's worn pump is 6.9 pp above its minimum.
  - At power 0.10 only the gold-class world (worn + a trim just below 4 %) lies within the margin. Its fill twin (the same world at 4 % + ε) is a wide member and fits as well, so the class is NI there, with a tie at hi (new in v3, design Default 25).
  - In narrow, worn pump and trim share a component, so neither H15 nor the fill twin is a member: M1@2 narrow stays absorbed, and on M1@3 narrow the gold-class world is the best world but stays above ln 10 (MP).
  - **mm on M1@2 wide (PB-10).** mm drops the fill twin, whose trim at 4 % + ε lies below MAG_PRIOR's 5 %. It keeps the gold-class world: that world's trim is not counted, so mm does not check it, and its worn pump (about 11.9) lies in [6, 18]. So at power 0.10 mm is absorbed when KL_o ≤ 0.066 (0.6), unless a counted trim of at least 5 % also fits there. That trim world is the lo-interior world behind PB-10's lo cell at power 0.10 (0.5 of main's NI cases, 0.55), and mm keeps it. Hence about 0.6 − 0.55 × 0.5 ≈ 0.35. When the gold-class fit fails, mm stays misfit, as on 10-08 (MC there: no mm world within 0.066, mm's KL_o 5.3·10⁷). At ln 3 and ln 10, H18 (worn 10.19, inside [6, 18]; air is not checked) kept mm NI on 10-08 (`-review-B` line 5, `readings.mag_margin.cls`). Hence 0.8, a little below main, which also has the fill twin.

**Clean draws.**
- **k10022 clean.** AV-min's pipe scaling at 8 × lies 1.52 Δχ² from no fault on the observed data. In the wide boxes the forced fit should land at 8 + ε within ln 3. Its twin is the no-fault class. Without the forced row nothing fits (10-08's nearest disjoint was a flow-sensor drift at 184).
- **k12006.** On 10-08 the nearest disjoint world was a strainer at 1,553 (narrow) and a flow-sensor drift at 211 (wide). Sub-minimum faults add no counted fault, so nothing new can be a witness.
- **k12000** (rewritten for N1). The gold trim 5.229 % lies 1.229 pp above its minimum, inside τ_hi (2.625) and outside τ_lo (1). So at hi a world answering "no fault" can never be interior: flipping the gold's trim also gives "no fault". The expected witness is a P1 trim just below 4 %: its own flip to 4 % overlaps the gold at both brackets, so a twin is built and the labels are ties. Interior at lo would need a trim of at most 3.0 % within the margin (the gold is far at lo), which needs 2.2 pp of trim absorbed.
  - **po in narrow (PB-17).** When main is absorbed, no "no fault" row lies within the margin (such a row is disjoint from the gold), so po drops no single and is absorbed too: 0.55, as main. When main is NI through a "no fault" witness, po is PCb, as PB-16 predicts in wide.

**Stage C** (AV-min, observed data, wide):
- k13006: the trim at 4.000 lies 1.537 Δχ² from no fault (and air at 3.0 % within 2.142, so the unforced search may also find a witness: 0.55).
- k13014: 0.033.
- k13016: low level + throttle at its minimum within 1.14 (an upper bound). The forced witness is a pair, and w* (a single) is a row at KL 0, so the pair readings drop it.
- k13024: the twin of trim 5.669 at 3.9999 within 1.489. Host P1, from AV-min's decision (`calib-fresh-20261008-k13024/new__k13024/decision.json`, best world `wrong_impeller_or_trim@P1`). At lo, the flip of a trim just below 4 % gives 4.0 %, which is disjoint from 6.044 at the floor (2.044 > 2), so any witness answering "no fault" is interior at lo: 0.85.
- k13064: within 0.93 of trim 4.156. At lo, the flip to 4.0 % overlaps 5.388 (1.388 ≤ 2), so a twin is built.
- On k13024 and k13064, stage-1 item 3 fits the gold's sub side without forcing, so `unforced` = main.
- **pp-c on k13024 and k13064 (PC-5, PC-6).** w*, a single at KL 0, drops every row with two counted faults at every margin. The expected witness answers "no fault" (a P1 trim below 4 %), which pp-c keeps. So pp-c differs from main only where main's class rests on a pair. AV-min saw no pair class near either draw: k13024's class table holds only the trim and no fault (`calib-fresh-20261008-k13024/new__k13024/decision.json`); on k13064 the next class after no fault is air entrainment at +306.7 (AVMIN.md §17h, F2). It is not by construction: pp-c keeps the forced rows, which `primary` drops, and a pair witness in main would be dropped.
- `mag_margin` on stage C: the forced witnesses at a counted minimum (trim 4, pipe scaling 8, throttle 20) lie below MAG_PRIOR's lower bounds (5, 10, 25), so mm loses them. A witness answering "no fault" (k13024, k13064) has no counted fault for mm to check.

---

## 11. Changes from v2's §8

| Cell | v2 | Now | Why |
|---|---|---|---|
| PA-8 down edge | 3.0 ± 1.0 | 2.5 ± 1.0 | the reach above the witness at ln 3 (1.66 pp) applied below it |
| PA-11 | 0.55 / 0.65 / 0.7 | 0.5 / 0.65 / 0.7 | the trim family's reach is smaller (P2) |
| PA-13 trim | 0.6 | 0.5 | P2 |
| PA-14 | – | new: family labels at lo | one cell per family and bracket |
| PA-19 (v2 PA-18) trim up | 7.25 ± 1.0 | 6.75 ± 0.5 | P2: 2B binds in both settings; the +0.5 Hz gives about 1 pp |
| PA-19 trim down | – | new: 1.5 ± 1.0 | the wide trim band walks both ways |
| PA-20 air | down ≥ 2.75; up ≥ 4.05 | down ≥ 3.25; up ≥ 4.25 | the down edge made consistent with PA-15; the up edge put on the grid |
| `primary` | – | a cell on every draw | N5 |
| pp-c | missing on eight draws | a cell or a default on every HEAD draw | P3 |
| PB-10 | Ab / NI / NI; – / I / I; – / I / I | NI ×3; T / I / I; I ×3 | the fill twin (design Default 25) |
| PB-16 basis | "interior at hi would need at most 1.375 %" | at hi, a "no fault" witness cannot be interior | N1 |
| PC-4 | – | `primary` Ab ×3 (0.85) | N5 |
| PC-5 lo | 0.6 | 0.85 | the lo label follows from any "no fault" witness |
| P0-3 | mm = main everywhere | stages A and B only; stage C, k10022 clean and k10002 M1@2 wide row by row | the stage-C witnesses sit below MAG_PRIOR; fix check R2: on k10002 M1@2 wide main's power-0.10 witness is the fill twin, below MAG_PRIOR too |
| PB-10 mm | P0-3 (mm = main) | Ab / NI / NI (0.35 / 0.8 / 0.8), with a basis (§10) | fix check R2 |
| P0-5 | po = pp-c on every HEAD ticket without a row cell | not on k10022 clean wide, k12000 narrow or stage C; PB-17 gains po: Ab ×3 (0.55) | fix check R1: po is Ab by construction on documented gold-none draws, so there the default predicted pp-c absorbed, against the rows' pp-c = main; on k12000 narrow po is PCb whenever main is NI through a "no fault" witness |
| "–" entries | unstated | not cells (§2 item 1) | fix check R3 |
| family label cells | scored when the family "has a candidate" | scored when the family has a disjoint row within the margin, step-1 rows included (§2 item 3; design §6.2 now runs steps 2–4 per family) | fix check R4 |
| inspection draw | "seeded by the freeze commit" | generator, seed, k and cell order named (§2 item 7) | fix check, minor |
| PA-11 note | "AV-min … keep their own margins" | sentence dropped | fix check R5: it contradicted the plan's one table and one margin |
| PG-3 | one cell | PG-3a scored; PG-3b scored apart from its by-construction part | P5, N1 |
| PG-6, PG-7 | – | new | the new label and the fill twin |
| k13024 host | "copied by hand" | P1 | P3 |
| scrutiny | misses at ≥ 0.85 only | checklist on every stage-A cell; misses and as many random hits in B–C | P4 |
| smoke runs | not ruled | only D3 and D3-H1, and only after the freeze | P1; v3 check (D3 is D1's sister plant, so a smoke run would inform PA-8, PA-11, PA-13 and PA-19) |
| freeze commit | "a PR the owner merges" | the last commit on `claude/labeller-submin-v3` that changes this file before the first labeller run; hash and push time in the results file and `--label`; later changes as dated addenda (§12) | v3 check |
| PA-11 claim-rule cell | ln 3 | power 0.10 (the plan's primary margin), `primary` reading, wide, hi; ln 3 and ln 10 reported | v3 check; plan §1.5, OBJECTIONS §5 item 4 |
| PC-5, PC-6 | no pp-c cell | pp-c = main (0.8), with a basis | v3 check (P3 residual) |
| scoring rule | defaults, relational cells, aggregates and stages not run unstated | §2 items 1, 3, 5 and 9; §5's 10-08 class table and expansion table | v3 check |
| checklist item 8 | "never from a stage-0 fit" | KL_o's hypothesis has a stage-1 or later fit | v3 check |
| PB-2, PB-6 hi bases | none written | §10 | v3 check |

---

## 12. Addenda after the freeze

Each addendum is dated, sits here below the cells, and changes no cell. The original cells are scored whatever an addendum says.

**2026-10-14, addendum 1: S8 is now in force.**
- **Why:** stage A's freeze record named speed-up S8 (one `generator_policy` reading refit), but the labeller at 919df2d had no switch for it, so stage A ran two refits per setting (`RESULTS-SUBMIN-STAGE-A-2026-10-14.md` §4, finding 1).
- **The change:** the labeller gained `--generator-policy-refits N` (opsbench commits e7d4241 and 7dfe855; PR #21). With 1, the `generator_policy` reading refits only its first hypothesis, and `mag_margin` keeps 2.
- **Recording:** `run.json`, every record and every setting's record carry `reading_refit_limits` with `S8_in_force: true`.
- **Behaviour otherwise:** without the option, behaviour is as at 919df2d.
- **Stage B and stage C** run with `--generator-policy-refits 1`.

**2026-10-14, addendum 2: the interior twin (design Default 17).**
- **Why:** in stage A the narrow interior twin was built from a world at KL 4.9·10⁴, outside every margin (results §4, finding 4).
- **The rule now:** step 5 builds the twin from the family's lowest-KL interior row within the largest margin at which the family's label at that bracket is interior, trying hi before lo (opsbench commits 9696088 and 7dfe855; LABELLER.md §7.12).
- **Sharing:** twins are shared across readings by world and bracket.
- **Recording skips:** a skipped twin is recorded in `interior_twin_skipped`, which holds the final state, and in `interior_twin_not_built` events, which trace each visit.
- **More budget may be spent:** step 5 also visits families that only a buffered round noted (design §6.2 step 5).
- **What this can change:**
  - With the switch on, a gold-overlapping T_int⁻ from an interior world within the margins can now enter the rows, as the design's "Rows" paragraph allows; stage A's twin of the KL 4.9·10⁴ world could not.
  - So the change can lower a KL_o or change a parsimony class in stages B and C. That is a code change after the freeze, so any such cell is reported with it.
  - The interior-twin counts behind Decision 1's options B and C (design §6.2 step 5) now use the corrected twin.

**2026-10-14, addendum 3: the stage-B run setup.**
- **Code:** stage B runs from the frozen copy `D:/worldparts-data/labeller/pkg/d953005f0402/`, which is research/labeller.py at opsbench `0b7d023`, the head of PR #21 before its merge. The owner approved going ahead with stage B before the merge.
- **Source root:** `D:/worldparts-data/census/src-d877b26` (pins `HEAD-28b89e2`).
- **Queue:** one process, idle priority, in the order of design §8.1.
  - **Run 1's six M1 draws, wide only (S1):**
    - k10022 and k10042 at M1_2 and M1_3 with `--budget 15` (S4: HEAD trains without a worn pump);
    - k10002 at M1_2 and M1_3 with `--budget 20`.
  - **Then both settings:**
    - k10022 `clean.pkl` with `--budget 15 --stage1-also "pipe_scaling"`;
    - k12006 with `--budget 15`;
    - k12000, a station, with `--budget 20`.
  - Every run passes `--sub-minimum on --generator-policy-refits 1` and the cells file's `--draw-id`.
- **Stop rule (design §8.1):** a script checks the `main` label at hi on k10022 clean, k12006 and k12000 after each finishes. It stops the queue on any interior label and prints only that decision.
- **Scorer:** extended blind and pushed before any stage-B run (research commit 0c90d06).

**2026-10-14, addendum 4: parsimony readings' step rows come from the open margins only.**
- **Why:** after stage B (`RESULTS-SUBMIN-STAGE-B-2026-10-14.md` §4, finding 2), the owner approved making the code match LABELLER.md §7.10 departure 7.
- **The rule now:** the threshold step takes a parsimony reading's step rows only from the rows kept at the margins that the step call labels. It no longer takes them from every margin (opsbench commits 8e59082, cd6ba8c and 348f536; PR #22; LABELLER.md §7.13).
- **What does not change:** readings whose rows do not depend on the margin, and runs with `--sub-minimum off`.
- **Effect on stage B, read from its record:** only k10002 M1@2 would differ. Its `primary` and pp-c readings would record no air-family label at ln 3 and ln 10 lo, and no twin of H18 would be built for `primary`. No class, reading label or scored cell would change.
- **Stage C runs with this rule.** A stage-C parsimony cell that this change affects is reported with it. No cell changes.

**2026-10-14, addendum 5: the stage-C run setup.**
- **Code:** stage C runs from the frozen copy `D:/worldparts-data/labeller/pkg/6b2c7550f0aa/`, which is research/labeller.py at opsbench `348f536`, the head of PR #22 before its merge. The owner approved going ahead with stage C, with the fix, before the merge.
- **Source root:** `D:/worldparts-data/census/src-d877b26`.
- **Queue:** wide only, one process at idle priority, in the order of design §8.1: k10046 clean, then k13006, k13014, k13016, k13024 and k13064.
  - Every run uses `--budget 15` (S4), `--sub-minimum on --generator-policy-refits 1`, and the draw ids, `--stage1-also` and `--stage1-also-source` of `submin/SCORING-NOTES-stageC.md` ("The launch rule").
- **Certificate stop (design §8.1, "any certificate that fails `--verify` stops the queue"):** after each draw, a check reads that draw's record and stops the queue if any entry of its `verify` list fails. Unlike the stage-B check, it reads the record by `draw.id`, and its exit code is not masked.
- **Scorer:** the stage-C scorer, its cells and its notes were extended blind and pushed before any stage-C run. The notes settle the readings of the aggregates PG-3b, PG-4 and PG-7 in advance.
