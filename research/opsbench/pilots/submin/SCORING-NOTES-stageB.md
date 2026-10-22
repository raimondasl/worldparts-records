# Stage B scoring notes: how the ambiguous cells are read

Written 2026-10-14, before any stage-B record exists or is opened, and revised the same day after a verifier's
check (point 9: a sensor fault in the PB-16 witness; points 8, 12 and 13: three smaller additions). Nothing matching
`D:\worldparts-data\labeller\runs\submin-2026101*-B*` was opened, listed or read to write these notes, the builder or the
scorer.

**Sources** (all read only):

- The frozen predictions: `opsbench/pilots/LABELLER-SUBMIN-PREDICTIONS-2026-10-13.md`, frozen at `e1c1ff2` (blob
  `503392800c01…`, checked by the build). If the working copy gains dated addenda (§12), the builder reads the frozen
  blob from the repository's object store instead and checks its hash again.
- The design, `LABELLER-SUBMIN-DESIGN-2026-10-13.md` (§5.5, §5.6, §5.8, §6.2, §8.1), from the same commit.
- The labeller code, `worldparts-opsbench/research/labeller.py` at `919df2d`: reading names (`SubRun.classes`, L4143),
  `parsimony_classes` (L3503), the record writer (`submin_records`, L4719; `brief_row`, L4659).
- For the record format only: the stage-A record (`submin-20261014-A`), the smoke records (`submin-smoke-20261014-narrow`,
  `-wide`, `-d3h1-r2`) and the 10-08 records (`dev-20261008-review`, `-review-B`), which the bases cite.

**Files** (in `opsbench/pilots/submin/`, sha256 when these notes were written):

| file | sha256 |
|---|---|
| `build_cells_stageB.py` (new) | `5af453e098c9716cf3ae300761ccb221b5981695c8b2dd78e130a0ee2785ba42` |
| `cells-stageB.json` (new, built by it) | `641d7543aa0cffcd934c68970cd04ccd14c07a489cff9d3707a61c415bde58f8` |
| `score_submin.py` (extended; stage A unchanged) | `0d789e7a9c7c9e98e92a4817f8b65d91a6a4fc9cdd28ea6fe10e49d616bde069` |
| `build_cells_stageA.py` (unchanged; the stage-B builder imports its helpers) | `8978e510fbcfc7f24521818a49318e22bd9ef9e8799f1cc6c32704d763fb99fb` |
| `cells-stageA.json` (unchanged) | `3766fbacc3943ef2fb57d33c78b746d4a846dc93268fee3a9ad853febf6ca7c9` |

**The scoring command for stage B.** Use the stage-B output folder's records. Add `--defects` once the checklist has been
applied to the inspection set, and `--draws-not-run KEY …` for any draw the queue did not reach:

```
python score_submin.py --cells cells-stageB.json <stage-B folder>/records.jsonl
    --stage-a-json D:/worldparts-data/labeller/runs/submin-20261014-A-score.json
    [--defects defects-stageB.csv] [--draws-not-run k12000] --json-out <out>.json
```

The draw keys are `k10022-M1_2`, `k10022-M1_3`, `k10042-M1_2`, `k10042-M1_3`, `k10002-M1_2`, `k10002-M1_3`,
`k10022-clean`, `k12006` and `k12000`. Their draw ids are `head/pilot/k10022/M1_2` … `head/pilot/k10022/clean`,
`head/census/F3-G-ind/k12006` and `head/census/F3-G-ind/k12000`, as in the 10-08 records.

Each point below gives the frozen text, then the encoding. "§" means a section of the predictions file unless it says
design. Points that only repeat a stage-A rule say so; `SCORING-NOTES-stageA.md` gives that rule in full.

---

## Cell counts

| | cells |
|---|---|
| Row cells PB-1 to PB-17 transcribed | 252 |
| of which scored at stage B | 162 |
| of which void by S1 (PB-1, PB-3, PB-5, PB-7, PB-9, PB-11) | 90 |
| Default cells P0-1 to P0-5 on stage-B draws | 195 |
| of which scored at stage B | 129 |
| of which void by S1 | 66 |
| **Fixed cells scored at stage B** | **291** |
| **Fixed cells void by S1** | **156** |
| P0-6 | set by the run (below); on the six narrow M1 settings void by S1, number not set |
| P0-2 and P0-4 on stage C (18 and 15 cells) | not transcribed here (stage C) |
| Aggregates PG-2 to PG-7 | none scored at stage B; all go with stage C |

Per draw and setting (row cells + default cells; P0-6 not included):

| draw, setting | row | default | scored at B | void by S1 |
|---|---|---|---|---|
| k10022 M1@2 narrow | 16 (PB-1) | 12 | 0 | 28 |
| k10022 M1@2 wide | 16 (PB-2) | 12 | 28 | 0 |
| k10022 M1@3 narrow | 16 (PB-3) | 12 | 0 | 28 |
| k10022 M1@3 wide | 16 (PB-4) | 12 | 28 | 0 |
| k10042 M1@2 narrow | 16 (PB-5) | 12 | 0 | 28 |
| k10042 M1@2 wide | 16 (PB-6) | 12 | 28 | 0 |
| k10042 M1@3 narrow | 16 (PB-7) | 12 | 0 | 28 |
| k10042 M1@3 wide | 16 (PB-8) | 12 | 28 | 0 |
| k10002 M1@2 narrow | 13 (PB-9) | 9 | 0 | 22 |
| k10002 M1@2 wide | 22 (PB-10) | 6 | 28 | 0 |
| k10002 M1@3 narrow | 13 (PB-11) | 9 | 0 | 22 |
| k10002 M1@3 wide | 16 (PB-12) | 9 | 25 | 0 |
| k10022 clean narrow | 7 (PB-13) | 12 | 19 | 0 |
| k10022 clean wide | 19 (PB-14) | 6 | 25 | 0 |
| k12006 narrow | 4 (PB-15) | 15 | 19 | 0 |
| k12006 wide | 4 (PB-15) | 15 | 19 | 0 |
| k12000 narrow | 9 (PB-17) | 9 | 18 | 0 |
| k12000 wide | 17 (PB-16) | 9 | 26 | 0 |

The builder checks the defaults against §5's expansion table: P0-1 11 settings (4 narrow M1), P0-2 18 + 6 (6), P0-3 13 (4),
P0-4 17 with 5 on stage C (4), P0-5 11 (4).

"Scored at stage B" means the cell is evaluated; it can still be void at scoring time (class not NI, not computed, budget,
a failed certificate).

---

## 1. S1: the narrow M1 cells

**Frozen text.**

- Freeze record: "run 1's six M1 draws run wide only, and their narrow cells are void;"
- §2 item 5: "S1 voids the narrow M1 cells (PB-1, PB-3, PB-5, PB-7, PB-9, PB-11), and the default cells on those six
  settings."
- §2 item 5: "**A stage the owner does not approve** (or stops): its cells are void, listed apart as "stage not run"."

**Encoding.**

- The 156 cells on the six narrow M1 settings (rows PB-1, PB-3, PB-5, PB-7, PB-9, PB-11, and the P0-1 to P0-5 cells there)
  are void as "speed-up in the freeze record". Their reason says the setting was not run ("stage not run for that
  setting"), and they are listed apart. They are never evaluated, even if a record holds a narrow setting.
- A narrow setting found on an M1 record is dropped from the scorer's view of that record, with a note. No cell,
  P0-6 candidate, aggregate part or fact block sees it.
- P0-6's cells on those six settings are void by S1. Their number is not set, because the run sets P0-6's cells and these
  settings were not run. They are listed apart, with no count.

## 2. Which class is scored, and the reading names

**Frozen text.**

- §2 item 2: "**Which result.** The record's final class and labels: after the threshold step, its extra pass, and on D1
  the band (design §5.5, step 10)."
- §4: "**Readings:** main; `primary` (…); `unforced`; `classic`; pp-c `parsimony_pairs` counted; pp-f `parsimony_pairs`
  fitted; po `parsimony_order` counted; cf `parsimony_counterfactual` (D1 only); mm `mag_margin`; gp
  `generator_policy`."
- §4: "PCb parsimony_conflict (boundary)."

**Encoding.**

- As in stage A (stage-A note 1): the class scored is `settings.<s>.readings.<reading>.cls[<margin>]`. A class that reads
  `void` is void, as "certificate failed".
- The reading keys are the labeller's: pp-c is `parsimony_pairs`, pp-f is `parsimony_pairs_fitted`, po is
  `parsimony_order`, mm is `mag_margin`, gp is `generator_policy`.
- "PCb" is the exact string `parsimony_conflict (boundary)`. The class-B string `parsimony_conflict` (a simpler world
  interior at hi) is a miss against PCb.
- P0-1 scores the stage-B record's `readings.classic.cls`. P0-2 scores its `readings.generator_policy.cls`. The predicted
  value is the 10-08 class from §5's table. The sentence "P0-1 reads `settings.<setting>.class`" is about the 10-08 source
  records.

## 3. The `primary` column on the M1 draws

**Frozen text.** "On the M1 draws `primary` = pp-c by construction (nothing forced), so the `primary` column is also the
pp-c prediction." By construction (§5): "| `unforced` = main, and `primary` = pp-c, where nothing was forced | the same
rows |".

**Encoding.**

- The `primary` column's cells score `readings.primary.cls`. There are no separate pp-c class cells from that column. They
  would score the same value twice, and the identity is listed as "by construction (not scored)".
- Where nothing was forced and pp-c's class differs from `primary`'s at that margin, the scorer flags the cell (checklist
  item 12). The by-construction block prints `primary_eq_ppc` per setting.
- pp-c's labels are scored through P0-6 (point 12).

## 4. Relational class cells: "= main", "pp-c = main", P0-3 to P0-5

**Frozen text.**

- §2 item 3: "**A relational cell** ("X = main", "pp-f = pp-c", "= main") is one cell per margin (and bracket, for
  labels). It is a hit when the run's two values are equal there, whether or not a cell predicting either value hit. It
  is void when either value is void or was not computed."
- PB-14, column "Other": "pp-c = main (0.85); `classic`: Ab ×3 (0.8); mm: Ab ×3 (0.8)".
- PB-16, column "`primary` class": "= main (0.85)".
- P0-3: "mm class = main class, stages A and B …"; P0-4: "pp-f = pp-c on HEAD tickets"; P0-5: "po = pp-c on HEAD tickets
  (…)".

**Encoding.**

- One cell per margin, comparing the two readings' classes (`readings.<a>.cls[m]` against `readings.<b>.cls[m]`). It is a
  hit when the two strings are equal, whatever the class: absorbed = absorbed is a hit.
- It is void as "not computed" when either class is missing (for example, no parsimony reading because the sentence was
  not detected; flagged, checklist item 12). It is void as "certificate failed" when either class reads `void`.
- **PB-14's "pp-c = main" is the class only** (3 cells). It sits in a column of class entries ("`classic`: Ab ×3",
  "mm: Ab ×3"). pp-c's labels on k10022 clean wide are P0-6 cells (point 12), at the same confidence 0.85.
- **PB-16's "= main"** sits in the "`primary` class" column, so it is `primary`'s class = main's class, 3 cells.

## 5. "follows from main (by construction)" and the "–" entries

**Frozen text.**

- PB-15 and PB-17, column "`primary` class": "follows from main (by construction)".
- §2 item 1: "**"–" entries are not cells** (…). They are neither hit, miss nor void, and are not counted. A confidence
  beside them applies to the other entries only."
- PB-14 hi and lo labels: "– / T / T (0.6)"; PB-16: "– / T / T (0.65)" (hi) and "– / T / T (0.55)" (lo).

**Encoding.**

- "follows from main (by construction)" is not a cell.
- The "–" label columns of PB-9, PB-11, PB-13, PB-15 and PB-17 give no cell.
- "– / T / T (c)" gives two label cells, ln 3 and ln 10, at confidence c.

## 6. Label cells

As in stage A (stage-A notes 5 and 8): `settings.<s>.labels['main/<m>:<b>']`. The cell is void unless main's class at
that margin is NI (hi), or NI or NI(tol) (lo). An `undecided` label with reason `budget` is void as "budget ran out", and
any other `undecided` is scored. A label that reads `void` is void.

## 7. KL_o bounds (PB-1 to PB-12)

**Frozen text.** The KL_o column: "≤ 10⁻⁵", "≤ 0.066", "≤ 0.02", "≤ 0.005", "> 2.30". §4: "power 0.10 (KL 0.0660)".

**Encoding.**

- The quantity is main's KL_o, `readings.main.kl_overlapping`.
- The bounds are literal and inclusive for "≤": 1e-5, 0.066, 0.02 and 0.005. "≤ 0.066" is 0.066, not the labeller's
  0.0659942, so a KL_o in (0.0659942, 0.066] is a hit. "> 2.30" is strict and literal, as in stage A note 3.
- `inf` (no overlapping row) is compared as computed and flagged, as in stage A note 4. NaN or missing is void.
- The 7.2 rows (documented w*) have no KL_o column. "KL_o = 0 where w* is documented" is by construction and only
  printed.

## 8. "nearest disjoint KL" (PB-13, PB-15)

**Frozen text.**

- "| PB-13 | k10022 clean narrow (gold none; `pipe_scaling` forced) | … | nearest disjoint KL > 2.30 (0.85) |"
- "| PB-15 | k12006 narrow and wide (gold none) | … | nearest disjoint KL > 23.03 (0.85) |"
- §10: "On 10-08 the nearest disjoint world was a strainer at 1,553 (narrow) and a flow-sensor drift at 211 (wide)." In the
  10-08 record those are `settings.<s>.best_disjoint`.

**Encoding.**

- The quantity is main's best disjoint row's KL, `readings.main.best_disjoint.kl`. That is the robust, hi-disjoint
  best row, the field the basis cites.
- The reading is main, which includes the forced rows on k10022 clean. A forced pipe-scaling witness therefore counts.
- The bounds are strict and literal: 2.30, and 23.03 (not 23.0259).
- Against a gold of none, no tol-dependent row can exist, since every row naming a fault differs in names.
  `best_tol_dependent` is printed beside the cell.
- The cell is void as "not computed" when no best disjoint row is recorded. This differs from stage A's note 4 on
  purpose: there the labeller itself records KL_o as the number `inf`, while here it records no row (`best_disjoint`
  null) and so no number, and §2 item 3 says "A number whose quantity was not computed is void." On a gold-none draw
  it would mean that no fitted world names a counted fault, which is very unlikely. The scorer then gives the reason
  "no best disjoint row recorded" and flags the cell for a person.
- PB-15 gives one cell per setting.

## 9. "the best ln-3 witness is a P1 trim below 4 %" (PB-16)

**Frozen text.**

- "| PB-16 | k12000 wide (gold trim 5.229 on P1) | Ab / NI / NI (0.55 / 0.6 / 0.65) | … | the best ln-3 witness is a P1
  trim below 4 % (0.7); po: Ab / PCb / PCb (0.55 / 0.6 / 0.6); `classic`: Ab ×3 (0.75) |"
- §10: "The expected witness is a P1 trim just below 4 %: its own flip to 4 % overlaps the gold at both brackets, so a twin
  is built and the labels are ties."
- Design §5.5, stage-1 item 3: "For each gold fault within τ_hi above its minimum: H* with that fault on its sub side
  (k12000, …)."

**Encoding (strict).**

- **The witness.** "The best ln-3 witness" is main's best witness at ln 3:
  - `readings.main.best_disjoint` when main's class at ln 3 is NI;
  - `readings.main.best_tol_dependent` when it is NI(tol).
- **Void.** When main's class at ln 3 is neither, there is no ln-3 witness, and the cell is void as "class is not NI". It
  is also void when the row is not recorded, or the class reads `void`.
- **Hit.** The witness world's fitted faults (`theta.faults`) are exactly one: `wrong_impeller_or_trim` on host `P1`,
  on its sub side (`sides` says `sub`; magnitude < 4), with no sensor fault. That is the world the basis names: H* with
  the trim on its sub side, answering "no fault".
- **Where a sensor fault appears.** A fitted sensor fault is not in `theta`: the labeller writes `theta` from the fit's
  delta, and a profiled sensor fault sits in the fit's own `sensor`, so `theta.sensor` stays null (as on every 10-08
  sensor row, k12000's nearest disjoint world among them). It appears in the row's `sides` (every fault with an effect,
  sensor included; `SubRun.row` at `919df2d`), in `H` and, when counted, in the answer. "No sensor fault" is therefore
  read as `sides` holding exactly one entry, the trim's.
- **Not a hit:**
  - a world that also holds another fault, even a sub-minimum one, a sensor fault included;
  - a trim on another host;
  - a trim at or above 4 %;
  - a tol-dependent witness. That witness is a trim answer, never a P1 trim below 4 %, since a "no fault" answer is
    robustly disjoint from the gold trim.
- **Printed beside it.** The lenient reading: some P1 trim below 4 % among the faults, and the answer "no fault". When the
  lenient reading would hit and the strict one misses, the cell is flagged.
- **Checks flagged.** The row's KL is checked to lie within ln 3. A disagreement between `sides` and the magnitude is
  flagged.

## 10. Rows that cover two settings, and the per-margin confidences

**Frozen text.** "| PB-15 | k12006 narrow and wide (gold none) | Ab ×3 (0.9) | – | – | follows from main (by construction) |
nearest disjoint KL > 23.03 (0.85) |"; "| PB-10 | k10002 M1@2 wide | NI ×3 (0.55 / 0.85 / 0.85) | T / I / I (0.5 / 0.8 /
0.8) | …"; §2 item 1: "A row with one confidence applies it to every cell of the row."

**Encoding.**

- PB-15 gives its cells in each setting: 3 main-class cells and 1 nearest-disjoint cell per setting, 8 in all.
- A confidence list "a / b / c" is per margin (power 0.10, ln 3, ln 10). A single confidence applies to every cell of
  its entry.

## 11. The default expansion and its order

**Frozen text.** §5's expansion table (each P0 row), and "P0-2 | every stage-B draw, both settings, at its 10-08 gp class
above (0.85) …". §2 item 7: "Then the default cells: P0-1 to P0-5 in §5's expansion order (draws as listed there, narrow
before wide)".

**Encoding.**

- Every default cell is transcribed from the expansion table exactly. The draws and settings are those the table names,
  and the counts are checked against its "Settings; cells" and "narrow M1" columns.
- **Expansion order.** Each draw comes in the order written ("k10022 M1@2 and M1@3, both settings" is k10022 M1@2 narrow,
  M1@2 wide, M1@3 narrow, M1@3 wide), narrow before wide.
- **P0-2's "every stage-B draw".** P0-2 lists no draws, so its order is that of the 10-08 table it reads ("above"):
  - k10022 M1@2, M1@3;
  - k10042 M1@2, M1@3;
  - k10002 M1@2, M1@3;
  - k10022 clean, k12006, k12000.

  This is also §1's run-list order and the 10-08 records' line order.
- P0-2's six stage-C cells (Ab ×3, 0.8) and P0-4's five stage-C settings are not transcribed here.
- **k10002 has no P0-1 cell.** "k10002 is given row by row", and its rows give `classic` on PB-9 to PB-11 only, so
  k10002 M1@3 wide has no `classic` cell.
- **k10022 clean narrow has no mm cell.** P0-3 says "k10022 clean … given row by row", and PB-13 is silent there.

## 12. P0-6: the labels of `primary`, `unforced` and pp-c

**Frozen text.**

- "| P0-6 | the labels of `primary`, `unforced` and pp-c = main's labels, at every margin where that reading's class and
  main's class are both NI | 0.85 |"
- Expansion: "set by the run: one cell per reading (`primary`, `unforced`, pp-c), draw, setting, margin and bracket where
  that reading's class and main's are both NI (NI or NI(tol) for a lo label). Where nothing was forced, `unforced` = main
  and `primary` = pp-c by construction, so only the pp-c cell counts there; on D1 no cell counts. The results file lists
  the cells"

**Encoding.**

- **Where the scorer sets cells.** On every stage-B draw-setting that ran (the six M1 wide settings, k10022 clean, k12006
  and k12000 in both settings), at every margin and bracket.
- **When a cell exists.** A cell exists when both classes are NI (hi), or both are NI or NI(tol) (lo). Each reading's
  class is `readings.<reading>.cls[m]`. A position where this fails is not a cell: it is not void and not counted.
- **Readings.** pp-c is `parsimony_pairs`, whose labels are `labels['parsimony_pairs/<m>:<b>']`.
- **"Something was forced"** when the setting's record holds a forced row: a listed `hypotheses` row with `forced: true`,
  or a non-empty `stage1f.fits`.
  - **Where something was forced**, the `primary`, `unforced` and pp-c cells all count. Only k10022 clean is run with
    `--stage1-also`.
  - **Elsewhere**, only pp-c counts.
  - **Flag.** Forced fits that left no member row are flagged: `primary` and `unforced` may then equal pp-c and main by
    construction. Their cells still count, since the frozen condition is "where nothing was forced" and the forcing
    ran; the flag lets a person see that such cells are hits by construction. This bears only on k10022 clean.
- **A missing class.** A reading (or main) whose class is not in the record sets no P0-6 cell and voids none. The
  scorer flags it in the P0-6 block (`flag_missing_class`) and in the notes, so that, for example, an undetected
  parsimony sentence (no pp-c reading) does not pass silently. P0-4 and P0-5 show the same case as void cells.
- **Hit.** The reading's label equals main's label, `labels['<reading>/<m>:<b>']` against `labels['main/<m>:<b>']`.
- **Void:**
  - when either label is missing (not computed, flagged);
  - when either reads `void` (certificate failed);
  - when either is `undecided` with reason `budget` (budget ran out). This is the same rule as stage A's label cells, read
    into "void when either value is void or was not computed".
  - When a class reads `void`, so that whether the cell exists cannot be set, the cell is listed as void ("certificate
    failed").
- **Cell ids** look like `P0-6.k10022-clean.wide.unforced.ln3:hi`. The scorer prints every P0-6 cell, and per setting
  whether something was forced and how many cells were set.

## 13. Draws, records and draws not run

**Frozen text.** §2 item 5: "**A stage the owner does not approve** (or stops): its cells are void, listed apart as "stage
not run"." Design §8.1: "**Stop rule:** an interior label at hi on k10022 clean, k12006 or k12000 stops the queue."

**Encoding.**

- **Finding the records.** Each draw's record is found by `draw.id`. The record must have `sub_minimum.on` true and a
  label containing `e1c1ff2`. A missing draw stops the scorer, which lists the draw ids it found.
- **For the launch.** Each stage-B draw must be run with `--draw-id` set to the cells file's id (for example
  `head/pilot/k10022/M1_2`), as the 10-08 runs were. The labeller's own id for a `.pkl` (`_draw_id`) keeps only the
  last path parts and drops `pilot/`, and the scorer would then stop and list the ids it found.
- **Draws the queue did not reach.** A draw not reached (the stop rule, or the owner stopping the stage) is declared with
  `--draws-not-run KEY`. Its cells are void as "stage not run", and its P0-6 cells are not set. `--stage-not-run` voids
  every cell of the stage, except S1's, which stay void by S1.
- **Duplicate records.** When several records share a draw id, the last is used, with a note.
- **Other draws.** Records of draws that are not in stage B are ignored, with a note.
- **Missing settings.** A missing non-M1 setting voids its cells as "not computed", with a note.
- **k10022 clean.** `sub_minimum.stage1_also` is printed for it (the design gives `--stage1-also "pipe_scaling"`).
- **Stop-rule facts.** The scorer prints them (interior labels at hi on k10022 clean, k12006 and k12000, any reading) and
  judges nothing.

## 14. The inspection draw (§2 item 7, stage B)

**Frozen text.** "**Stages B and C,** each stage apart: it is applied to every miss at confidence ≥ 0.85, and to the same
number of hits drawn at random (all of the stage's hits if there are fewer)." "**The draw:** Python's
`random.Random(s).sample(hits, k)` … s = int(the first 8 hex digits of the freeze commit, 16); k is the stage's number of
such misses." "**The order of `hits`:** the stage's scored hits in this file's order. First the row cells, by ID (PB-1 to
PB-17, …), each row's columns left to right. Then the default cells: P0-1 to P0-5 in §5's expansion order (draws as
listed there, narrow before wide), then P0-6 by reading (`primary`, `unforced`, pp-c), draw in §1's run-list order, narrow
before wide. Then PG-2 to PG-7, which go with stage C. Within an entry, margins go power 0.10, ln 3, ln 10, and brackets
hi before lo."

**Encoding.**

- s = int('e1c1ff22', 16) = 3787587362. k counts stage B's scored misses at confidence ≥ 0.85, P0-6 cells included.
- `hits` is the list of stage B's scored hits, as cell ids, sorted by `inspection_order_key`:
  - **Row cells:** row number, column (left to right), entry within the column (left to right, as in "pp-f: …;
    `classic`: …; mm: …"), setting (narrow before wide, for PB-15), margin, bracket.
  - **P0-1 to P0-5:** P0 number, expansion index (point 11), margin.
  - **P0-6:** reading (`primary`, `unforced`, pp-c), draw in §1's run-list order (point 11), setting, margin, bracket.
  - **Aggregates:** none is scored at stage B.
- §1's run list says "run 1's k10022, k10042 and k10002 at M1_2 and M1_3". It is read draw by draw: k10022 M1_2, k10022
  M1_3, k10042 M1_2, and so on.
- **The draw comes before any `--defects`.** The defects come from this inspection, so the drawn set does not depend on
  them.
- The scorer prints the misses at ≥ 0.85 and the drawn hits, and the checklist facts for exactly those cells.
  `--checklist-all` prints them for every scored cell.
- Relational and witness cells get the facts of each class or label they compare.

## 15. Counts and the Brier score

**Frozen text.** §2 item 6: "hits over scored cells, per confidence band (≤ 0.6, 0.65–0.75, ≥ 0.8), per stage and in
total; the Brier score, the mean of (confidence − hit)², over all scored cells and over stage A alone."

**Encoding.**

- Stage B alone is always printed: per band, in total, and its own Brier score. The stage-B Brier score is extra and is
  labelled so.
- With `--stage-a-json` (the stage-A scorer's `--json-out`, e.g.
  `D:/worldparts-data/labeller/runs/submin-20261014-A-score.json`), stage A's scored cells (62 PA cells and PG-1) are
  added to the per-band and total counts. The Brier score over all scored cells is then printed, with stage A's alone
  beside it.
- **Defects.** `--defects` works as in stage A: cell id, checklist item, note. Each listed cell becomes void as "defect
  found (item n)" and is listed apart. The counts are recomputed, and the counts before the defects are printed below
  them. P0-6 cell ids are accepted.

## 16. Aggregates: none is scored at stage B

**Frozen text.** §2 item 7: "Then PG-2 to PG-7, which go with stage C." §2 item 9: "An aggregate is void when a stage in its
scope did not run."

**Encoding.**

| aggregate | scope | at stage B |
|---|---|---|
| PG-1 | A | scored with stage A (hit) |
| PG-2 | A–C | pending; stage-B part printed (each record's `verify` list) |
| PG-3a | B–C (k10022 clean, k12006; k10046, k13006, k13014) | pending; stage-B part printed (main labels at hi, interior ones listed) |
| PG-3b | B–C (k12000; k13016, k13024, k13064) | pending; stage-B part printed (every world interior at hi in any labelled reading, with its counted faults, whether it answers "no fault", and whether it lies within each margin) |
| PG-4 | A–C | pending; stage-B part printed (undecided main labels) |
| PG-5 | A–C | pending; stage-B part printed (near-threshold main labels at hi) |
| PG-6 | A–C | pending; stage-B part printed (gold-near-threshold main labels) |
| PG-7 | A–C | pending; stage-B part printed (main classes recomputed with and without `fill_twin` rows) |

**Open readings to settle before stage C** (in addition to stage A's PG-4 and PG-7 points):

- **PG-3b,** "no world whose answer names a counted fault is interior at hi". There are two questions:
  - whether "interior at hi" means a label, which needs KL within a margin, or any world the flip test calls interior.
    Stage A's finding 4 shows interior worlds recorded far outside every margin.
  - whether it covers main only or every labelled reading.

  The stage-B part prints both sets, with the margins each world lies within.
- **PG-3a and PG-5,** "main label at hi": main only. That is the literal text, and it is how the stage-B part is printed.

## 17. What S8 and the two pre-stage-B fixes change here

- **S8.** §2 item 5: "S4 and S8 void no cell; the confidences below were set knowing they may be taken." So whether S8 is
  in force in the stage-B build changes no cell. The scorer prints each record's label.
- **The interior-twin fix** (build the twin from the family's interior world within the margins; record a reason when it
  is skipped). No stage-B cell reads an interior twin.
- Both fixes are recorded as dated addenda (§12), which change no cell. If the predictions file's working copy gains them,
  the builder still reads blob `503392800c01…` (tested on a scratch copy with an appended addendum).

---

## Stage A re-check (after the extension)

`score_submin.py --cells cells-stageA.json …/submin-20261014-A/records.jsonl --pg1 …p1.json …p2.json` gives:

- 59 of 63 scored cells, Brier 0.0629.
- Bands: ≤ 0.6, 4 of 7; 0.65–0.75, 10 of 11; ≥ 0.8, 45 of 45. One cell void (PA-15).
- **The printout** is identical line for line to the scorer at `0cb0606`, except the `wrote <path>` line.
- **The `--json-out` file** is identical to that scorer's.
- **Against the run's own score file** (`submin-20261014-A-score.json`): the per-cell statuses are equal.
- **After the verifier's fixes** (the scorer above): the same three results again, printout and `--json-out`
  identical to the earlier run's. The new code touches stage-B cells only (the witness kind, P0-6, and number cells
  that carry a `row_key`, which no stage-A cell has).

## Format tests (synthetic records; none of this is a score)

**The synthetic records.** They are built from the stage-A D1 record by `make_synth.py` in the session scratchpad
(`…\scratchpad\stageB\`):

- one record per stage-B draw id, wide only on the M1 draws (k10002 M1@3 also carries a narrow copy);
- the parsimony readings and pp-c labels added;
- k10022 clean given a forced row and `stage1f`;
- k12000 wide given a P1 trim at 3.999985 % as main's best disjoint row;
- classes, labels and KLs edited by hand to produce hits, misses and voids.

All cases ran in one process. The four cases added after the verifier's check (the two sensor witnesses, no pp-c,
no best disjoint row) use variants written by
`make_synth_fix.py` (same folder). After the fixes, every earlier case prints exactly as before, except that the
PB-16 line no longer shows `sensor=None`; the inspection draw is unchanged.

| case | result |
|---|---|
| all nine draws | exit 0; 483 cells: 156 void by S1, 1 void (budget); 286 / 326 scored; P0-6 set 36 cells (pp-c only where nothing was forced; `primary`, `unforced` and pp-c on k10022 clean); the narrow k10002 M1@3 setting noted and ignored; inspection draw k = 20, 20 hits drawn, with their checklist facts |
| with `--stage-a-json` (the stage-A score) | stage A 59 / 63 and the A + B totals and Brier printed |
| `--defects` (PB-2.klo item 8, a P0-6 cell item 3, PB-16.witness_ln3 item 2) | the three cells void "defect found", listed apart with their notes; counts recomputed (283 / 323); counts before the defects printed |
| k12000 record missing | stops: "no record of ['head/census/F3-G-ind/k12000'] …; draw ids found: […] (declare … with --draws-not-run k12000 …)" |
| `--draws-not-run k12000` | k12000's 44 cells void "stage not run"; its P0-6 cells not set |
| witness: an extra sub-minimum air in the world | PB-16.witness_ln3 miss, flagged (the lenient reading would hit) |
| witness: main absorbed at ln 3 | PB-16.witness_ln3 void, "no ln-3 witness: main's class at ln 3 is absorbed" |
| witness: a P1 sub trim at 3.9999 % plus a counted flow-sensor drift (`sides` holds both; `theta.sensor` null) | PB-16.witness_ln3 miss, not flagged (the answer names the sensor fault); 285 / 326 |
| witness: the same trim plus a sub-minimum flow-sensor drift (answer "no fault") | PB-16.witness_ln3 miss, flagged (the lenient reading would hit) |
| no pp-c reading on k10042 M1@2 wide (sentence not detected) | P0-6 sets no cell there and flags it (`flag_missing_class`, and a note); P0-5's three cells there void "not computed"; 283 / 323 |
| k12006 wide `best_disjoint` null | PB-15.wide.nearest void, "no best disjoint row recorded", flagged; 286 / 325 |
| `--stage-not-run` | 447 void: 156 by S1, 291 "stage not run" |
| unknown `--draws-not-run` key | stops, listing the keys |
| `--checklist-all` | exit 0; facts for all 326 scored cells, relational and witness cells included |
| stage-B flags on the stage-A cells file | refused |
