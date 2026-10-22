# Stage C scoring notes: the cells, the launch rule and the aggregate readings

Written 2026-10-14, before any stage-C labeller run exists. Nothing matching
`D:\worldparts-data\labeller\runs\submin-2026101*-C*` was opened, listed or read to write these notes, the builder or
the scorer. The runs folder itself was not listed for the first version. For the fixes after the check it was listed
once, through a filter that drops any stage-C name (section "Changes after the check").

**What was read, and what was already known.** Stages A and B are scored and public (`RESULTS-SUBMIN-STAGE-A-2026-10-14.md`,
`RESULTS-SUBMIN-STAGE-B-2026-10-14.md`). Their records and score files were read for the format and for the stage-A and
stage-B parts of the aggregates. So the aggregate readings in section 3 were settled with stages A and B known. Each
reading below is chosen on the frozen text, and section 3.8 states what each reading gives on stages A and B alone,
including where the choice decides the outcome (PG-7) or will probably decide it on stage C (PG-3b's KL limit).

**Sources** (all read only):

- The frozen predictions: `opsbench/pilots/LABELLER-SUBMIN-PREDICTIONS-2026-10-13.md`, frozen at `e1c1ff2` (blob
  `503392800c01…`). The working copy now carries addenda 1 to 3 (section 12), so the builder reads the frozen blob from
  the object store and checks its hash (the stage-B builder's `load_frozen`). Addendum text is quoted from the working
  copy's section 12 and marked as an addendum.
- The design, `LABELLER-SUBMIN-DESIGN-2026-10-13.md` (§5.5, §5.6, §6.1 to §6.3, §8.1, §8.2, Default 25). It has not
  changed since `e1c1ff2`.
- The labeller, `worldparts-opsbench/research/labeller.py` at `1c09e7f` (the merge of PR #21), for `--draw-id`,
  `--stage1-also` and the record fields (`stage1f`, `sub_minimum.stage1_also`, `draw.bundle_sha256`).
- For the record format and the aggregates: the stage-A record (`submin-20261014-A/records.jsonl`), the stage-B records
  (`submin-20261014-B/records.jsonl`), their score files (`submin-20261014-A-score.json`, `-B-score.json`) and
  `submin-20261014-B-verify.json`.

**Files** (in `opsbench/pilots/submin/`, sha256 after the fixes from the check, section "Changes after the check"):

| file | sha256 |
|---|---|
| `build_cells_stageC.py` (new) | `34f95041fea1df0df23a35723a758906b260601608236ae2a8c71b9d67479de2` |
| `cells-stageC.json` (new, built by it; a rebuild gives the same bytes) | `e989a4be46f7b7c077593ca06599f964fac30cc798e35ebed7a68f13d7975d0d` |
| `score_submin.py` (extended; A and B results unchanged; not changed by the fixes) | `d660ab7cff46f134486549fc6c60b34b2b344b499a93ed186d33dbbd42eae049` |
| `build_cells_stageA.py`, `build_cells_stageB.py` (unchanged; the stage-C builder imports their helpers) | `8978e510…`, `5af453e0…` |
| `cells-stageA.json`, `cells-stageB.json` (unchanged) | `3766fbac…`, `641d7543…` |

---

## The launch rule

Each stage-C draw runs in its own process, one after another, at idle priority, wide only, into one output folder. Every
run passes `--draw-id` exactly as below. The scorer finds each record by `draw.id` and stops, listing the ids it found,
when one is missing. Without `--draw-id`, the labeller's own id for a `.pkl` keeps only the last path parts
(`_draw_id`: `<version>/draws/k13006`), and the scorer would stop.

| key | `--draw-id` | `--draw` | `--stage1-also` |
|---|---|---|---|
| k10046-clean | `head/pilot/k10046/clean` | `D:/worldparts-data/mutation/pilot-m1m1b-20261007/draws/k10046/clean.pkl` | `pipe_scaling` |
| k13006 | `head/avmin-calib/k13006` | `D:/worldparts-data/avmin/calib/draws/k13006.pkl` | `wrong_impeller_or_trim@TP1` |
| k13014 | `head/avmin-calib/k13014` | `D:/worldparts-data/avmin/calib/draws/k13014.pkl` | `wrong_impeller_or_trim@TP1` |
| k13016 | `head/avmin-calib/k13016` | `D:/worldparts-data/avmin/calib/draws/k13016.pkl` | `low_suction_level+throttled_valve` |
| k13024 | `head/avmin-calib/k13024` | `D:/worldparts-data/avmin/calib/draws/k13024.pkl` | `wrong_impeller_or_trim@P1:sub` |
| k13064 | `head/avmin-calib/k13064` | `D:/worldparts-data/avmin/calib/draws/k13064.pkl` | `wrong_impeller_or_trim@P1:sub` |

Options on every run: `--setting wide --budget 15 --sub-minimum on --generator-policy-refits 1`, and a `--label` that
contains `e1c1ff2`.

- **`--stage1-also-source`,** as stage B passed it (its record reads "design v3 §8.1 stage B: k10022 clean forced
  pipe_scaling"): `"design v3 §8.1 stage C: <draw> forced <label>"`, with the draw named as in the cells file (k10046
  clean, k13006, k13014, k13016, k13024, k13064) and the label from the table, for example
  `--stage1-also-source "design v3 §8.1 stage C: k13016 forced low_suction_level+throttled_valve"`. The labeller records
  it (`sub_minimum.stage1_also_source`). The scorer prints it and checks nothing. The cells file lists each draw's text
  (`launch.per_draw[].stage1_also_source`).
- **Not in this rule:** `--version-src`, `--out` and the code package. The queue sets them and the results record them,
  as addendum 3 did for stage B.
- **Budget.** The freeze record: "HEAD trains without a worn pump in stage B, and every stage-C draw, get 15-minute
  budgets;" (S4). The design's §8.1 still reads `--budget 20`; S4 replaces it and voids no cell.
- **S8.** Addendum 1: "**Stage B and stage C** run with `--generator-policy-refits 1`."
- **Order.** §1's run-list order, as above.
- **The scorer checks each record** for `sub_minimum.on` true and a label with `e1c1ff2` (it stops otherwise). It notes,
  without stopping: a `sub_minimum.stage1_also` other than the table's, `reading_refit_limits.S8_in_force` not true, and
  any setting other than wide (ignored, as stage C is wide only).
- **r1.** Design §8.1: "For each k13xxx draw, the labeller renders its own r1 and records whether its sha256 equals
  AV-min's." The scorer prints each record's `draw.task_sha256`, `bundle_dir` and the number of bundle hashes. The
  comparison with AV-min's r1 is done outside the scorer and reported in the results.

## The scoring command

```
python score_submin.py --cells cells-stageC.json <stage-C folder>/records.jsonl
    --stage-a-records D:/worldparts-data/labeller/runs/submin-20261014-A/records.jsonl
    --stage-b-records D:/worldparts-data/labeller/runs/submin-20261014-B/records.jsonl
    --stage-a-json D:/worldparts-data/labeller/runs/submin-20261014-A-score.json
    --stage-b-json D:/worldparts-data/labeller/runs/submin-20261014-B-score.json
    [--verify-json <stage-C separate-process verify stdout>] [--defects defects-stageC.csv]
    [--draws-not-run KEY ...] [--checklist-all] --json-out <out>.json
```

The stage-A and stage-B records are needed for the aggregates. The two score files add stages A and B to the counts and
the Brier score.

---

## Cell counts

| | cells |
|---|---|
| Row cells PC-1 to PC-6 | 126 (PC-1, PC-2, PC-3: 19 each; PC-4: 25; PC-5, PC-6: 22 each) |
| P0-2 on stage C (gp class Ab, 0.8) | 18 (six draws × 3 margins) |
| P0-4 on stage C (pp-f = pp-c, 0.75) | 15 (k10046, k13006, k13014, k13024, k13064 × 3 margins) |
| P0-1, P0-3, P0-5 on stage C | 0 (the frozen text gives none; section 2) |
| **Fixed cells** | **159** |
| P0-6 | set by the run: at most 6 draws × 3 readings × 3 margins × 2 brackets = 108 positions |
| Aggregates PG-2 to PG-7 | 7, one cell each, scored with stage C |

Per draw (row + default cells): k10046 25, k13006 25, k13014 25, k13016 28, k13024 28, k13064 28.

The builder checks the row counts, the P0-2 count against the expansion table's "18 + 6; 54 + 18", and the P0-4 count
against "stage C: k10046, k13006, k13014, k13024, k13064".

---

## 1. Row cells PC-1 to PC-6

The stage-B encodings apply unchanged where the text has the same form (stage-B notes points 2 to 6 and 10): the class
scored is `settings.wide.readings.<reading>.cls[<margin>]`; label cells read `settings.wide.labels['main/<m>:<b>']` and
are void unless main is NI (hi) or NI or NI(tol) (lo); `undecided (budget)` is void; `void` in the record is void
("certificate failed"). "PCb" is the exact string `parsimony_conflict (boundary)`. The points below are the forms new in
stage C.

### 1.1 "pp-c and pp-f: Ab ×3 (0.85)" (PC-4)

**Frozen text.** "| PC-4 | k13016, gold low level 0.715 (`low_suction_level+throttled_valve`) | … | pp-c and pp-f: Ab ×3
(0.85); po: Ab ×3 (0.7); mm: Ab ×3 (0.7) |"; §2 item 1: "One prediction per draw, setting, reading, margin and bracket".

**Encoding.** Six class cells, three per reading: `PC-4.ppc.<m>` (`parsimony_pairs`) and `PC-4.ppf.<m>`
(`parsimony_pairs_fitted`), each at 0.85. In the inspection order the entry is one entry of the "Other" column; pp-c's
three margins come before pp-f's (the order of the text), carried by a `subentry` field.

### 1.2 "= main" in the `unforced`; `primary` column (PC-5, PC-6)

**Frozen text.** "| PC-5 | … | = main (0.7); = main (0.7) | …"; the column header "`unforced`; `primary`"; §2 item 3:
"**A relational cell** ("X = main", "pp-f = pp-c", "= main") is one cell per margin (and bracket, for labels)."

**Encoding.** The column holds classes in every other row ("Ab ×3 (0.7); Ab ×3 (0.7)"), so its entries are classes:
`unforced` class = main class (3 cells) and `primary` class = main class (3 cells), as stage B read PB-16's "= main" in
the `primary` class column. The labels of `unforced` and `primary` are P0-6 cells.

### 1.3 "pp-c = main" and "mm = main"

**Frozen text.** PC-1 to PC-3: "pp-c = main (0.85)"; PC-5 and PC-6: "pp-c = main (0.8)" and "mm = main (0.75)".

**Encoding.** Class only, one cell per margin, as stage B read PB-14's "pp-c = main" (stage-B note 4): the entries sit
in a column of class entries ("mm: Ab ×3", "po: Ab / PCb / PCb"). pp-c's labels on these draws are P0-6 cells at 0.85.
"mm = main" is `mag_margin`'s class = main's class.

### 1.4 "– / T / T (c)" and "– / I / I (0.85)"

As in stage B (note 5): two label cells, ln 3 and ln 10, at confidence c; the "–" entry is not a cell.

### 1.5 The draw column

"k13024, gold trim 6.044 on P1 (`wrong_impeller_or_trim@P1:sub`)" and the like give no cell. The forced label is
checked against the record's `sub_minimum.stage1_also` (section "The launch rule"), and the gold is printed beside the
draw (`gold_star`).

---

## 2. Defaults on stage C

**Frozen text.**

- "| P0-2 | gp class = the 10-08 gp class, stages A and B; Ab ×3 on stage C. … | 0.85; 0.8 |"; expansion: "the six
  stage-C draws, wide, Ab ×3 (0.8)".
- "| P0-4 | pp-f = pp-c on HEAD tickets | 0.75 |"; expansion: "stage C: k10046, k13006, k13014, k13024, k13064".
- P0-1: "stages A and B (k10002 is given row by row)". P0-3: "stages A and B (stage C, k10022 clean and k10002 M1@2 wide
  are given row by row)". P0-5: "(k10022 clean wide, k12000 narrow and stage C are given row by row)", and its
  expansion: "k10022 clean wide, k10046, k13006 and k13014 need no po cell: po is Ab there by construction (below), and
  their pp-c cell is in the row (PB-14, PC-1 to PC-3)".

**Encoding.**

- P0-2: `generator_policy` class = absorbed, wide, 3 margins, 0.8, on the six draws in §1's order. In the inspection
  order they follow stage B's 18 P0-2 settings (expansion indices 18 to 23).
- P0-4: `parsimony_pairs_fitted` class = `parsimony_pairs` class (relational), 0.75, on the five draws named. k13016 has
  no P0-4 cell: its row gives pp-f (PC-4). Expansion indices 12 to 16, after stage B's 12.
- P0-1, P0-3 and P0-5 give no stage-C cell. k13016, k13024 and k13064 have po row cells; k10046, k13006 and k13014 have
  none, by the expansion text.

### 2.1 P0-6 on stage C

**Frozen text.** The expansion: "set by the run: one cell per reading (`primary`, `unforced`, pp-c), draw, setting,
margin and bracket where that reading's class and main's are both NI (NI or NI(tol) for a lo label). Where nothing was
forced, `unforced` = main and `primary` = pp-c by construction, so only the pp-c cell counts there; on D1 no cell
counts."

**Encoding.** As in stage B (note 12), on the six wide settings. Every stage-C draw is launched with `--stage1-also`, so
a setting counts as forced when its record holds a forced row (`hypotheses` with `forced: true`) or a non-empty
`stage1f.fits`; then all three readings set cells. Draw order for the inspection: §1's run list, continuing stage B's
(positions 9 to 14).

**Forced fits that left no member row** (decided before launch). Stage B's rule is kept: the `primary` and `unforced`
cells still count, and the scorer flags the setting.
- Why: the frozen condition is "where nothing was forced", and on stage C the forcing runs on every draw. Keeping the
  rule also makes P0-6 read the same way in stages B and C. On stage B this case set no cell.
- The cost: with no forced row among the class rows, `unforced` has main's rows and `primary` has pp-c's rows. §5
  gives "the same rows" as the reason these pairs are equal by construction, so such cells are hits by construction,
  or nearly.
- So that the owner sees the effect, the results give P0-6's counts both ways on any such setting: with all three
  readings, and with the pp-c cells only.

---

## 3. The aggregates PG-2 to PG-7 (settled before any stage-C output exists)

**Frozen text, common to all.**

- §2 item 9: "**Aggregates (PG-*)** are one cell each." "An aggregate is void when its scope holds nothing to check:
  PG-2 when no new certificate was written; PG-3a, PG-3b and PG-5 when no main label at hi exists on the draws or stages
  they name; PG-4 and PG-6 when no main label exists in stages A–C; PG-7 when no fill-twin row was built. A vacuous
  truth is not a hit." "An aggregate is void when a stage in its scope did not run."
- §2 item 7: "Then PG-2 to PG-7, which go with stage C."
- §2 item 2: "**Which result.** The record's final class and labels: after the threshold step, its extra pass, and on D1
  the band (design §5.5, step 10)."

### 3.1 Common rules

1. **Scored with stage C.** Each aggregate is one stage-C cell. It counts in stage C's hits, its Brier score and its
   inspection draw, after the P0-6 cells.
2. **The records.** Stage A: D1, both settings. Stage B: the nine draws as scored (the six M1 draws wide only, S1).
   Stage C: the six draws, wide. Each is found by draw id and must pass the same record checks as in its own stage.
3. **Final labels only.** A "main label" is an entry `main/<margin>:<bracket>` of a setting's flat `labels` map, which
   holds the final labels (after step 10). `label_before_pass` and `labels_before_band` are not labels of the run
   (§2 item 2). A label outside the gate (hi with main not NI; lo with main neither NI nor NI(tol)) is listed and
   flagged; on stages A and B there is none.
4. **A label that reads `void`** (a failing certificate) is unknown. The aggregate is scored only when its outcome is the
   same whatever such labels are; otherwise it is void as "certificate failed". Why: §2 item 3 voids a relational cell
   "when either value is void", and an aggregate built on a void label has the same gap.
5. **"A stage in its scope did not run."**
   - No stage-C draw ran (`--stage-not-run`, or every draw declared not run): every aggregate is void as "stage not
     run".
   - Some draws in an aggregate's scope did not run (the queue stopped, `--draws-not-run`): the aggregate is void as
     "stage not run", unless the draws that ran already make it a miss, which no further draw can undo. That miss is
     scored and flagged. Why: §2 item 5 voids a stopped stage's cells as "stage not run", and item 9 voids an aggregate
     that would otherwise rest on missing evidence. A prediction the existing evidence already falsifies does not rest
     on the missing part. Voiding it would, for example, hide PG-2's miss behind the stop that a failing certificate
     causes (design §8.1: "any certificate that fails `--verify` stops the queue").
   - **Another reading** would void the aggregate whenever the stage stopped part way, which is closer to the letter
     of item 9. It was not taken, because it would let the stop that a failing certificate causes hide PG-2's miss.
   - **One oddity of the rule:** if no stage-C draw runs, PG-7 is void, even though stages A and B already decide it
     under reading (a) (section 3.8). The first bullet follows §2 item 5: a stage the owner does not approve has its
     cells void, and the aggregates are stage-C cells (§2 item 7). The rule is kept as written.
6. **Vacuous voids** follow §2 item 9's list, with the category "scope holds nothing to check".

### 3.2 PG-4: which labels, and which `undecided`

**Frozen text.** "| PG-4 | at most 3 `undecided` main label cells over stages A–C | 0.65 |"; §2 item 9: "PG-4 and PG-6
when no main label exists in stages A–C"; design §6.3: "`undecided` | every other case: T⁻ fails to simulate, is not a
member, or does not overlap the gold (`twin_disjoint`); the budget ran out before T⁻ (`budget`); or the margin became NI
through band rows alone (`band_only`)".

**Reading.**

- **Every main label in the records** (stage-A notes, open reading (a)), not only the predicted label cells. A "main
  label cell" is one position (draw, setting, margin, bracket) of reading main, the dimensions of §2 item 1.
  - Why: the void rule is written over the records ("when no main label exists in stages A–C"), not over predicted
    cells. Its neighbours PG-5 and PG-6 ("no main label at hi is …", "no main label is …") are about every label the
    run gives.
  - The count among the predicted main label cells (PA-, PB- and PC- label cells, reading main) is printed beside it.
- **Every `undecided` reason counts:** `budget`, `band_only`, `twin_disjoint`, `twin_not_member`, `twin_failed` and the
  rest.
  - Why: the design's `undecided` covers all of them, budget by name ("the budget ran out before T⁻ (`budget`)").
  - A row cell with `undecided (budget)` is void because its predicted quantity was cut off (§2 item 5). PG-4's
    quantity is the count of undecided labels itself, and the budget is one of the ways a label becomes undecided.
    Leaving budget labels out would remove the main way the count can exceed 3.
  - §2 item 5 also says "S4 and S8 void no cell; the confidences below were set knowing they may be taken", and design
    §9 gives S4's cost as "more budget-bounded classes". So PG-4's 0.65 was set knowing that the 15-minute budgets
    could leave more labels to the budget.
- **`void` labels:** rule 3.1.4. With u undecided and v void labels: u > 3 is a miss; u + v ≤ 3 is a hit; otherwise void.
- **Hit** when the count is at most 3.

### 3.3 PG-7: "only", the baseline, the rows, the margins

**Frozen text.** "| PG-7 | the fill-twin rows change a main class (against the same rows without them, recomputed from
the record) only on k10002 M1@2 wide, at power 0.10 | 0.6 |"; §2 item 9: "PG-7 when no fill-twin row was built";
§10: "Its fill twin (the same world at 4 % + ε) is a wide member and fits as well, so the class is NI there, with a tie
at hi (new in v3, design Default 25)."; design Default 25: "When the c⁺ world is a member of W_D⁺ under the setting's
pair rule, both worlds enter the rows (source `fill_twin`). … Expected effect this round: k10002 M1 at 2 Hz, wide, power
0.10 only."

**Readings.**

1. **"only" is exact (stage-A notes, reading (a)).** The set of (draw, setting, margin) where the fill-twin rows change
   main's class must equal {k10002 M1@2, wide, power 0.10}: a change there, and none elsewhere.
   - Why: "X changes a class only on Y" asserts the change on Y. The basis predicts it ("so the class is NI there"),
     and Default 25 names it as the expected effect.
   - The confidence 0.6 sits beside PB-10's power-0.10 NI cell (0.55), which rests on that same change. Under reading
     (b), which only forbids changes elsewhere, a far higher confidence would be expected.
   - **Reading (b)** reads "only" as forbidding a change outside the target, and nothing more. §2 item 9 does not
     settle between the two readings. Its PG-7 void case is "when no fill-twin row was built", and fill-twin rows were
     built (section 3.8). Its sentence "A vacuous truth is not a hit" can be read as part of that list or as a general
     rule. Section 3.8 gives the outcome under each.
2. **The comparison.** Main's class is recomputed from the record's listed rows twice: with every row, and without the
   rows of source `fill_twin`. A change is a margin where the two differ.
   - The recomputation with every row must reproduce the recorded final class (`readings.main.cls`) at that margin.
     Where it does not, the change there is "not computed".
   - Why: "against the same rows without them, recomputed from the record" compares the same row set with and without
     the fill-twin rows. The reproduction check ties it to the class §2 item 2 scores.
   - The recomputation is the stage-A/B scorer's `recompute_classes`: member rows not listed as grade-inconsistent,
     robust disjoint, then tol-dependent, then overlapping. It reproduces the recorded main class on every setting of
     stages A and B.
3. **Fill-twin rows** are the rows of source `fill_twin` (Default 25's c⁺ and c⁻ worlds). The step's twins (source
   `step`) and the fill-up rows (`fill`) are not, since the frozen text and Default 25 name the fill twin.
4. **Rows that are not listed.** When a setting's `fill_twin.added` is true but no `fill_twin` row is in the listing
   (the listing keeps the best rows), the twins' KLs are read from `fill_twin.kl_plus` and `kl_minus`.
   - At a margin where both exceed the margin and the recorded class is NI, NI(tol) or absorbed, the rows cannot change
     the class: those classes rest on rows within the margin. Elsewhere the change is not computed.
   - This is D1 wide: twins at KL 7.3·10⁵, class NI at every margin.
5. **"at power 0.10" is literal:** a change on k10002 M1@2 wide at ln 3 or ln 10 is a change elsewhere.
6. **Status.**
   - A miss when there is a known change outside the target.
   - A miss when the target is known not to change.
   - Void ("not computed") when a margin that could decide it is not computed.
   - A hit when the target changes, and nothing else changes or is unknown.
   - Void when no fill-twin row was built anywhere in stages A to C.
7. **No fill twin is expected on stage C.** Design §5.5 step 4: "**Fill twin** (w* not documented; Default 25)". The
   labeller builds one only when it does not find w* in W_D; otherwise it records `fill_twin.reason` "w* documented",
   as on every stage-B clean record. §8 has w* documented on every stage-C draw. The scorer does not rely on this: a
   stage-C fill-twin row would enter the comparison like any other. Under reading (a), PG-7's outcome is fixed by stage
   B anyway (section 3.8).

### 3.4 PG-3b: "interior at hi", the margin, and the readings

**Frozen text.** "| PG-3b | on k12000, k13016, k13024 and k13064, no world whose answer names a counted fault is interior
at hi. (A world answering "no fault" cannot be: by construction, not scored) | 0.85 |"; §11: "| PG-3 | one cell | PG-3a
scored; PG-3b scored apart from its by-construction part | P5, N1 |"; design §6.1: "**b-interior world.** A member of
W_D⁺ and of the reading, disjoint from the gold at b …"; design §6.3: "`interior` | a b-interior world with KL ≤ μ …".

**Readings.**

1. **A KL within a margin is needed: KL ≤ ln 10** (the labeller's 2.3025851, the largest margin).
   - Why: PG-3b is the old PG-3 ("no main label at hi is interior") on the four draws whose gold sits near its minimum,
     with its by-construction part split off (§11). An interior label needs a b-interior world with KL ≤ μ, at some
     margin μ.
   - The void rule speaks of labels too ("PG-3a, PG-3b and PG-5 when no main label at hi exists").
   - Without a bound, the claim would depend on far-off worlds the step happens to record. Stage A recorded interior
     worlds at KL 4.9·10⁴ (stage-A results, finding 4). A strainer at KL 1,553 that is disjoint and far from its minimum
     is interior in the §6.1 sense, but no prediction is about it.
2. **Every labelled reading's threshold record counts** (`primary`, `unforced`, main, pp-c).
   - Why: the text names worlds, not a reading.
   - Main admits every row the other labelled readings admit (design §5.6, the main row: "every member, grade-consistent
     row of W_D⁺ (search, 1f, fill, fill twin, reading refits, step, band …)"). The interior test depends on the reading
     only through membership "of the reading". So a world interior at hi in any labelled reading is a main world
     interior at hi.
   - The union also catches a world built by a reading whose step ran after main's.
3. **The worlds.** In each labelled reading's threshold record, per family:
   - `interior_world.hi`;
   - every `flip_rows.hi` and `flip.hi` entry with `interior: true` (buffered refits appear there).

   One entry per world (hid, start). Excluded: worlds with `member` false, and flip entries with `consistent` false.
4. **"Names a counted fault":** the world's `sides` holds a fault judged `counted`, which is a fault its answer names.
   Worlds answering "no fault" are listed apart: by construction, not scored. One found there is flagged (checklist
   item 4).
5. **A failing certificate:** a qualifying world whose certificate (same hid and start) failed its end-of-run verify is
   not counted on its own. If every qualifying world is so, the cell is void ("certificate failed").
6. **Status.** A miss when a qualifying world exists. Otherwise void when no main label at hi exists on the four draws.
   Otherwise a hit.

### 3.5 PG-3a, PG-5 and PG-6

**Frozen text.** "| PG-3a | no main label at hi is interior on k10022 clean, k12006, k10046, k13006 or k13014 | 0.85 |";
"| PG-5 | no main label at hi is `near_threshold` in stages A–C | 0.6 |"; "| PG-6 | no main label is
`gold_near_threshold` in stages A–C | 0.75 |".

**Reading.** Main only, the literal text (stage-B notes, 16). The labels are the flat-map main labels of rule 3.1.3:
- PG-3a: at hi, on both settings of k10022 clean and k12006 (stage B ran both) and on the wide settings of k10046,
  k13006 and k13014;
- PG-5: at hi, stages A to C;
- PG-6: both brackets, stages A to C.

Rule 3.1.4 handles `void` labels. A miss when one such label exists; void when no label of the kind named exists
(§2 item 9); otherwise a hit.

### 3.6 PG-2

**Frozen text.** "| PG-2 | every new certificate passes `--verify` at the end of its run | 0.95 |".

**Reading.**

- "New certificates" are those the stage A to C runs wrote: the union of each record's top-level `verify` list and every
  setting's `certificates` list.
- "At the end of its run" is the run's own end-of-run `--verify`, the record's `verify` list.
- **Status.**
  - A miss when any entry is not `ok`.
  - Void ("not computed") when a listed certificate has no entry.
  - Void when no certificate was written.
  - Otherwise a hit.
- The separate-process rerun (checklist item 1) is printed in the certificate check (section 5), not scored here.

### 3.7 Checklist facts for the aggregates

An aggregate in the inspection set gets its own evidence:
- item 1 for PG-2: the failing and uncovered certificates;
- items 2 and 4 for PG-3b: the worlds, for a hand recheck of the flip closure;
- item 10 (and 9 for PG-4) for the label aggregates: the labels;
- item 6 for PG-7: the recomputation per setting.

The other items point to the AGGREGATES section of the printout.

### 3.8 What stages A and B already give (known when these readings were settled)

| aggregate | stages A and B alone | what stage C can change |
|---|---|---|
| PG-2 | 69 certificates (A 14, B 55), all `ok` at the end of their runs | any failing stage-C certificate makes it a miss |
| PG-3a | k10022 clean wide: T at ln 3 and ln 10 (hi); narrow and k12006: no label at hi. None interior | an interior main label at hi on k10046, k13006 or k13014 |
| PG-3b | k12000: no main label at hi in either setting, and no world interior at hi. Nothing to check yet | decided by k13016, k13024 and k13064 |
| PG-4 | 50 main labels (A 12, B 38), none undecided | more than 3 undecided stage-C main labels |
| PG-5 | 25 main labels at hi (A 6, B 19), none near_threshold | any near_threshold main label at hi |
| PG-6 | 50 main labels, none gold_near_threshold | any gold_near_threshold main label |
| PG-7 | fill-twin rows on D1 narrow and wide and on k10022 and k10042 at M1@2 and M1@3 (wide). They change no main class anywhere. k10002 M1@2 wide has no fill twin (`fill_twin.built` false, reason `no_near_sub_fault`) | under (a), nothing. Under (b), a stage-C fill-twin row that changes a main class (none is expected: section 3.3, point 7) |

**PG-7 is therefore decided before stage C runs, and its outcome depends on the reading.** The owner should see all
three outcomes:

| reading | outcome on stages A and B |
|---|---|
| (a), the committed reading: a change on k10002 M1@2 wide at power 0.10, and none elsewhere | **miss**: the target does not change (nor does anything else) |
| (b), no change outside the target, with §2 item 9's PG-7 void case read literally ("when no fill-twin row was built") | **hit**: rows were built, and none changes a class outside the target |
| (b), with "A vacuous truth is not a hit" read as a general rule | **void**: (b) holds only because nothing changed anywhere |

- The scorer gives (a). It was chosen on the text (section 3.3, point 1): "only on Y" says the change happens on Y,
  and 0.6 sits beside PB-10's 0.55, which rests on that change. It is also the reading that gives the miss.
- If stage C does not run at all, PG-7 is void with the other aggregates (rule 3.1.5).

**PG-3b's KL limit will probably decide its outcome on stage C.** The limit is KL ≤ ln 10 (section 3.4, point 1).
- Buffered refits can record worlds that name a counted fault and are interior at hi far outside every margin. On
  stages A and B, 9 of the 14 settings recorded a world that names a counted fault and is interior at hi, at some KL.
  On two of them every such world lay beyond ln 10: D1 narrow (KL 4.9·10⁴ and above) and k10022 clean wide
  (`pipe_scaling`, the forced label, at KL 1.48·10⁵).
- Without the limit, one such world on k13016, k13024 or k13064 would make PG-3b a miss.
- The limited reading is the more natural one:
  - PG-3b is the old label-level PG-3, split by answer (§11);
  - its void rule is about main labels at hi;
  - a confidence of 0.85 cannot have been about worlds far outside every margin.
- The literal text does match design §6.1's "b-interior world", which has no KL limit.
- The scorer prints both sets (`naming_a_counted_fault_within_ln10` and `naming_a_counted_fault_beyond_ln10`), so the
  results can say whether this choice decided the cell.

The other choices also bear on known parts:
- Under the alternative PG-4 reading (predicted main label cells only), stages A and B also give none: no predicted
  main label cell of either stage reads undecided.
- PG-3b's KL bound changes nothing on stage B, where k12000 recorded no world interior at hi.

---

## 4. The inspection draw for stage C

**Frozen text.** §2 item 7: "**Stages B and C,** each stage apart: it is applied to every miss at confidence ≥ 0.85, and
to the same number of hits drawn at random (all of the stage's hits if there are fewer)." The draw and the order are as
quoted in the stage-B notes (14).

**Encoding.**

- s = int('e1c1ff22', 16) = 3787587362.
- k counts stage C's scored misses at confidence ≥ 0.85, with P0-6 and the aggregates included (PG-2 is at 0.95, PG-3a
  and PG-3b at 0.85).
- `hits` is stage C's scored hits in the frozen order:
  1. PC-1 to PC-6, columns left to right, entries left to right, pp-c before pp-f in PC-4's two-reading entry, margins,
     brackets;
  2. P0-2, then P0-4, by expansion index;
  3. P0-6 by reading (`primary`, `unforced`, pp-c), then draw, margin and bracket;
  4. PG-2, PG-3a, PG-3b, PG-4, PG-5, PG-6, PG-7.
- The `subentry` field added to the order key is 0 on every stage-B cell, so stage B's order and its drawn set are
  unchanged (checked below).
- The draw comes before any `--defects`. The scorer prints the misses, the drawn hits and their checklist facts
  (`--checklist-all`: every scored cell).

## 5. The certificate check

**Frozen text.** Design §8.1: "**Throughout:** any certificate that fails `--verify` stops the queue." Checklist item 1:
"Every certificate behind the cell passes `--verify`, rerun in a separate process."

**What it prints.** It stops nothing and judges nothing. Per stage-C record:
- the end-of-run `verify` list and its failures;
- certificates a setting lists that the list does not cover;
- the settings' `void` lists.

With `--verify-json` (the saved stdout of the separate-process `--verify` of the stage-C certificates), each stage-C
certificate is matched to its rerun, and missing, failed and extra results are listed. A banner line reads "CERTIFICATE
FAILURE" with the failing files, or "no failing certificate".

## 6. Counts and the Brier score

Stage C alone, per confidence band and in total, with the rows, defaults and P0-6 split from the aggregates; then
stages A and B (from their score files) and the totals over stages A to C per band; the Brier score over all scored
cells (stages A to C) and over stage A alone, as §2 item 6 asks, with stage B's and stage C's own printed and labelled.
`--defects` works as in stages A and B (cell id, checklist item, note; P0-6 and PG ids accepted). The counts before the
defects are printed below.

## 7. The stage-B cosmetic fix

The stage-B results (§4, finding 6) found that in `generator_policy` cells the item-6 fact `class_after_leak_step`
printed main's class. The record keeps one leak-step class per setting (`settings.<s>.class`), and it is main's.

- **Now:** for a class cell of any reading other than main, item 6 reads `class_after_leak_step`: "not recorded for
  <reading> (settings.<s>.class, the leak step's class, is main's)", followed by `main_class_after_leak_step` with the
  value.
- Main's cells print as before.

The same applies to the reading sides of relational cells.

## 8. Records, wide only, draws not run

- **Finding the records.** Each draw's record is found by `draw.id`. A missing draw stops the scorer, which lists the ids
  it found. Duplicate records: the last is used, with a note. Records of other draws are ignored, with a note.
- **Wide only.** A setting other than wide in a stage-C record is dropped from the scorer's view with a note (section 8:
  "Stage C (wide only; …)").
- **Draws not run.**
  - A draw the queue did not reach is declared with `--draws-not-run KEY`: its cells are void as "stage not run", its
    P0-6 cells are not set, and the aggregates follow rule 3.1.5.
  - `--stage-not-run` voids every stage-C cell and every aggregate.
- **Checklist item 14** (against 10-08) has no 10-08 class on stage-C draws: section 5's 10-08 table lists stage A and B
  draws only. The fact block says so.

## 9. Cells reported with addendum 2 (the interior-twin fix)

**Text.** Addendum 2 (working copy, §12; it changes no cell): "So the change can lower a KL_o or change a parsimony
class in stages B and C. That is a code change after the freeze, so any such cell is reported with it." §12 opens:
"The original cells are scored whatever an addendum says."

**Which cells.** On stage C, KL_o is 0 by construction (§5: "KL_o = 0 where w* is documented"), so only the class
route is open. The stage-C cells whose class is a parsimony class, alone or as one side of a relational cell, are:
- `primary`: PC-1 to PC-4 "Ab ×3"; PC-5 and PC-6 "= main". It is included because on these tickets `primary` is pp-c
  applied to the unforced rows (design §5.6), and step rows enter it (design §6.2, "Rows": "main and `unforced` (when
  not derived from a forced row) and so `primary`").
- pp-c: "pp-c = main" in PC-1 to PC-3, PC-5 and PC-6; "Ab ×3" in PC-4.
- pp-f: "Ab ×3" in PC-4; P0-4's "pp-f = pp-c" on the other five draws.
- po: "Ab ×3" in PC-4; "Ab / PCb / PCb" in PC-5 and PC-6.

A P0-6 cell exists only where its reading's class is NI. So a P0-6 cell that is set, or not set, because of such a
class change is reported too.

**The check.** The results make it from the records, as stage B's finding 4 did for KL_o. The scorer does not compute
it.
1. **Find the interior-twin rows.** Per setting, each family's `threshold.readings.<r>.families.<f>.interior_twin`
   with `certified` true gives its T⁻ as `T_minus` (hid, start, KL = `K_int`).
   - In the row listing (`hypotheses`), such a row has source `step`, a hid ending `T-` and a start ending `+T-twin`.
   - A threshold twin's T⁻ (step 3, `families.<f>.twin.<b>.T_minus`) has the same form. So a row counts as an
     interior-twin row only when it matches an `interior_twin.T_minus` by hid and start.
2. **The margins it can touch.** A listed cell can be affected only at a margin μ with an interior-twin row within it
   (KL ≤ μ). The classes at μ rest on rows within μ, and on stage C w* sits at KL 0, within every margin.
3. **At such a margin:**
   - check whether the cell's deciding rows include an interior-twin row (item 2: the best disjoint row for NI, the
     best overlapping row for absorbed, and for PCb the simpler row within μ behind the conflict);
   - check whether the class would differ without that row, applying the reading's rule to the listed rows.
4. **Reporting.** A cell whose class would differ is reported with addendum 2, beside its status. It is still scored as
   the original cell. The results state the outcome even when no cell is affected, as stage B did ("no class
   changed").

---

## Stage A and stage B re-check (after the extension)

Both were scored with the extended scorer and compared with the scorer as it was before this extension (sha256
`0d789e7a…`, run in the same session on the same records).

| stage | command | result |
|---|---|---|
| A | `--cells cells-stageA.json …/submin-20261014-A/records.jsonl --pg1 …p1.json …p2.json` | 59 / 63, Brier 0.0629; one void (PA-15); PG-1 hit |
| B | `--cells cells-stageB.json …/submin-20261014-B/records.jsonl --stage-a-json …-A-score.json` | 275 / 305, Brier 0.0931; stages A and B 334 / 368, Brier 0.0879; inspection k = 9 and the same 9 hits drawn |

- **Per-cell statuses and observed values:** identical to the earlier scorer's and to the runs' own score files
  (`submin-20261014-A-score.json`, `-B-score.json`).
- **The `--json-out` files:** identical except the checklist's item 6.
- **The printouts:** identical line for line, except item-6 lines of non-main class cells (30 in stage A, 17 in stage B)
  and the `wrote <path>` line.
- **After the fixes from the check** (scorer unchanged, `d660ab7c…`): stages A and B were scored again. The `--json-out`
  files are byte-identical to the ones from the check, and the printouts differ only in the `wrote <path>` line. The
  comparison with the earlier scorer and the runs' own score files gives the same result as above: 59 / 63 (Brier
  0.0629), 275 / 305 (Brier 0.0931), 334 / 368 (Brier 0.0879), and the same 9 hits drawn.

## Format tests (synthetic records; none of this is a score)

The synthetic stage-C records are built from the stage-B records by `make_synth_c.py` in the session scratchpad
(`…\scratchpad\stageC\`). Each stage-C draw id is given a stage-B record's content, wide only, with the table's
`--stage1-also` and a forced row and `stage1f` added:
- k10046 from k10022 clean;
- k13006 from k12006, keeping its narrow setting;
- k13014 from k10022 M1@2;
- k13016 from k12000;
- k13024 from k10042 M1@3;
- k13064 from k10002 M1@2.

The variants edit labels, verify entries and rows. All cases ran in one process (`run_variants.py`), with the real stage-A
and stage-B records and score files unless stated.

| case | result |
|---|---|
| all six draws | exit 0; 202 cells (159 fixed, 36 P0-6, 7 aggregates); stage C 138 / 194, stages A to C 472 / 562; the narrow setting of k13006 noted and ignored; P0-6 sets cells in all three readings where forced; inspection k = 2 (PG-3a, PG-3b), 2 hits drawn |
| `--checklist-all` | exit 0; facts for every scored cell, aggregate cells included |
| `--defects` (a PC cell item 2, a P0-6 cell item 10, PG-2 item 1) | the three cells void "defect found", listed apart; counts recomputed (136 / 191); counts before the defects printed |
| bad defects file (row id `PC-4`, `PG-9`, item 16) | stops, listing PC-4's cell ids, the unknown id and the bad item |
| k13016 record missing, not declared | stops: "no record of ['head/avmin-calib/k13016'] …; draw ids found: … (declare … with --draws-not-run k13016 …)" |
| `--draws-not-run k13016` | PC-4's 25 and P0-2's 3 cells on k13016 void "stage not run", and its P0-6 cells not set; PG-2, PG-4, PG-5 and PG-6 void "stage not run" (the draws that ran give a hit); PG-3b and PG-7 misses decided by the draws that ran, flagged; PG-3a scored (k13016 is outside its scope) |
| `--stage-not-run` | 166 cells void "stage not run", the 7 aggregates included; totals over stages A and B alone (334 / 368, Brier 0.0879) |
| a failing end-of-run verify entry on k13014; a wrong `--stage1-also` on k13006; `--verify-json` with stage B's separate-process file | "CERTIFICATE FAILURE" with the file; PG-2 a miss (1 of 69 fail) and in the inspection set; the `--stage1-also` mismatch noted; the separate-process block lists missing, failed and extra results |
| four main labels undecided (`twin_disjoint`) on k10046 | PG-4 a miss (4 > 3); the undecided reasons and the predicted cells among them printed |
| three undecided (`budget`) and one `void` main label; a gold_near_threshold label on k13064 | PG-4 void ("certificate failed": the void label decides); PG-6 a miss; the budget label cells void "budget ran out" |
| no interior label on the PG-3a draws, no counted-fault interior world on the PG-3b draws | PG-3a and PG-3b hits |
| a synthetic stage-B record with a fill-twin row on k10002 M1@2 wide that makes power 0.10 NI | PG-7 a hit; with the real stage-B records PG-7 is a miss in every case |
| no `--stage-a-records` / only `--stage-a-json` | stops: both are required |
| stage-C flags on the stage-A or stage-B cells file; `--format-test-as B` on stage C's; an unknown `--draws-not-run` key | refused |

After the fixes, the "all six draws" case was run again with the rebuilt cells file. It gives the same counts (stage C
138 / 194, stages A to C 472 / 562). The printout differs only in the PG-7 facts' note (point 7a below) and in the
record paths.

---

## Changes after the check (2026-10-14, before any stage-C run)

A verifier checked the transcription and the scorer. It found the 159 cells, the scorer's fields and the stage-A and
stage-B results correct, and listed one fix to make and six optional points. Each was checked against the frozen file
(blob `503392800c01…`) and the design. All seven were applied; none was rejected. No cell, confidence or scoring rule
changed, and `score_submin.py` is unchanged.

| # | point | what changed |
|---|---|---|
| 1 | PG-7: these notes contradicted themselves on reading (b). §3.3 said (b) "would be a hit only as a vacuous truth", while §3.8 said (b) "would be a hit". Also, §2 item 9's PG-7 void case is "when no fill-twin row was built", and rows were built | §3.3 point 1 drops the vacuity sentence as an argument for (a); (a) rests on its other two grounds. §3.8 gives all three outcomes: (a) a miss; (b) with item 9 read literally, a hit; (b) with the vacuity sentence read as a general rule, void |
| 2 | PG-3b's KL limit will probably decide the cell on stage C | one paragraph in §3.8: the far-off counted-fault worlds of stages A and B, why the limited reading is the more natural one, and that the literal text matches design §6.1 |
| 3 | Addendum 2 ("any such cell is reported with it") was not covered | new section 9: the cells (adding `primary`, which is pp-c on the unforced rows), how the interior-twin rows are found, and the check the results make |
| 4 | Rule 3.1.5 for a stage stopped part way could be read otherwise | rule 3.1.5 names the other reading and why it was not taken, and states the oddity that PG-7 is void if stage C does not run at all. The rule is unchanged |
| 5 | PG-4: further support for counting budget labels | §3.2 cites §2 item 5 ("S4 and S8 void no cell; …") and design §9's cost of S4 ("more budget-bounded classes") |
| 6 | P0-6 where forced fits left no member row: decide before launch | §2.1 keeps stage B's rule (all three readings count, flagged) and commits the results to giving the counts both ways on such a setting |
| 7 | (a) §3.3 point 7 said stage C "cannot" build a fill twin; (b) the launch rule could add `--stage1-also-source` | (a) reworded: none is expected, since the labeller builds one only when it does not find w* in W_D; the same wording goes into the cells file's PG-7 note. (b) the launch rule gains `--stage1-also-source` in stage B's form, and says `--version-src`, `--out` and the code package are left to the queue |

**Rebuild.** `build_cells_stageC.py` changed in the PG-7 note text (7a) and in the launch rule: each draw's
`stage1_also_source`, and two rule texts (7b). Its docstring changed to match. `cells-stageC.json` was rebuilt
twice, giving the same bytes (`e989a4be…`). A field-by-field comparison with the checked file (`2cff7399…`) finds the
159 cells identical. It differs only in `aggregates[PG-7].fill_twin_not_on_stage_c` and the added `launch` fields.

**Blindness.** As in the check, `D:/worldparts-data/labeller/runs/` was listed once, through a filter that drops any
`submin-2026101?-C` name, to find the stage-A PG-1 files. No stage-C name was seen and nothing of stage C was opened.
Python ran with `-B`, so no bytecode was written into the worktree.
