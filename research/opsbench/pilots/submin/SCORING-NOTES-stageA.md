# Stage A scoring notes (D1): how the ambiguous cells are read

Written 2026-10-14, before the D1 record is opened. These notes are committed before anyone opens
`D:\worldparts-data\labeller\runs\submin-20261014-A\records.jsonl`. Nothing under that folder was opened, listed or read to
write them.

**Sources** (all read only):

- The frozen predictions: `C:\Users\raimo\world-model\_work\submin-stage-a\opsbench\pilots\LABELLER-SUBMIN-PREDICTIONS-2026-10-13.md`,
  frozen at `e1c1ff2` (blob `503392800c01…`, checked by the build).
- The design, from the same commit: `LABELLER-SUBMIN-DESIGN-2026-10-13.md` in the same folder.
- The labeller code: `worldparts-opsbench/research/labeller.py` at `919df2d`.

**The files these notes describe** (in `C:\Users\raimo\world-model\_work\submin-stage-a\opsbench\pilots\submin\`, sha256 at
the time of writing):

| file | sha256 |
|---|---|
| `score_submin.py` | `d0b5c65cfbcdd66cda045fcfd238c08895c6898bfd7c1e24b1a25cd8ced745b9` |
| `cells-stageA.json` | `3766fbacc3943ef2fb57d33c78b746d4a846dc93268fee3a9ad853febf6ca7c9` |
| `build_cells_stageA.py` | `8978e510fbcfc7f24521818a49318e22bd9ef9e8799f1cc6c32704d763fb99fb` |

**The scoring command for stage A.** Add `--defects` once the checklist has been applied:

```
python score_submin.py --cells cells-stageA.json D:/worldparts-data/labeller/runs/submin-20261014-A/records.jsonl
    --pg1 D:/worldparts-data/labeller/runs/reverify-20261014-p1.json D:/worldparts-data/labeller/runs/reverify-20261014-p2.json
    [--defects defects-stageA.csv] --json-out <out>.json
```

Each point below gives the frozen text, then the encoding the scorer applies. "§" means a section of the predictions file
unless it says design. Points 1 to 11 are the first agent's encodings. Point 6 is its PA-15 rule as fixed after the
verification.

---

## 1. Which field is the "main class"

**Frozen text.**

- §2 item 2: "**Which result.** The record's final class and labels: after the threshold step, its extra pass, and on D1
  the band (design §5.5, step 10). `class_search_only`, `class_before_band` and `labels_before_band` are reported, never
  scored."
- Design §5.5: "**The predictions and the paper use the result after step 10:** the record's final class and labels." Step
  11 comes after it: "11. **Leak step (V_full)** as today, then certificates."
- §5 (10-08 classes): "P0-1 reads `settings.<setting>.class`". This sentence is about the 10-08 source records it names,
  not about the stage-A record.

**Encoding.**

- The scored class is `settings.<s>.readings.<reading>.cls[<margin>]`, the class after step 10.
- `settings.<s>.class` is the class after the leak step (step 11). It is printed beside the scored class and never
  scored. `class_search_only`, `class_before_band` and `labels_before_band` are printed too.
- A class that reads `void` was voided by a failing certificate (the labeller's `void_record`, through
  `backs_readings`). It is void, as "certificate failed".

**Why it matters.** The two fields can differ. On the D3 smoke record, wide power 0.10 reads NI in one field and
NI(tol) in the other. On D3-H1, one field gives a class where the other reads `rescued_by_leak`.

## 2. "x ± d" intervals (PA-8, PA-19), and the "≥" bounds (PA-20)

**Frozen text.**

- "| PA-8 | narrow | trim band edge at ln 3, going up; going down | 5.75 ± 0.25; 2.5 ± 1.0 | 0.75; 0.5 |"
- "| PA-19 | wide | trim band edge at ln 3, going up; going down | 6.75 ± 0.5; 1.5 ± 1.0 | 0.55; 0.45 |"
- "| PA-20 | wide | air band edge at ln 3, going down; going up | ≥ 3.25; ≥ 4.25 | 0.65; 0.55 |"
- §2 item 3: "A number is a hit when it lies inside the stated interval or bound."
- §6: "Bands: narrow trim 0–8, wide trim 0–9, wide air 0–6, step 0.25."

**Encoding.**

- "x ± d" is the closed interval [x − d, x + d], compared with a tolerance of 1e-9 at both ends. The four intervals are:

  | cell | interval |
  |---|---|
  | PA-8.1 | [5.5, 6.0] |
  | PA-8.2 | [1.5, 3.5] |
  | PA-19.1 | [6.25, 7.25] |
  | PA-19.2 | [0.5, 2.5] |

- "≥ v" (PA-20.1, PA-20.2) is inclusive, with the same tolerance.

**Why it matters.** Band edges are grid points on a 0.25 grid, and every interval end and bound above is a grid point. An
edge that lands exactly on an end is a hit here, and would be a miss under an open reading.

## 3. "> 2.30" (PA-5.2, PA-15, PA-16.2)

**Frozen text.**

- "| PA-5 | narrow | `classic` class; `classic` KL_o | NI ×3; > 2.30 | 0.9; 0.9 |"
- "| PA-15 | wide | KL of the air family's twin (air moved to 3 % − ε) | > 2.30 | 0.75 |"
- "| PA-16 | wide | `classic` class; `classic` KL_o | NI ×3; > 2.30 | 0.9; 0.75 |"
- §4: "**Margins:** power 0.10 (KL 0.0660), ln 3 (1.0986), ln 10 (2.3026)."

**Encoding.** The literal strict bound: a hit when x > 2.30. It is not read as ln 10 = 2.3026.

**What it decides.** A value in (2.30, 2.3026] is a hit here, and would be a miss under "> ln 10". A value of exactly 2.30
is a miss.

## 4. KL_o recorded as "inf"

**Frozen text.**

- §2 item 3: "A number whose quantity was not computed is void."
- The KL_o cells: PA-5.2 and PA-16.2 (`classic` KL_o, "> 2.30"), and PA-2 and PA-10 (main's KL_o, "≤ 1·10⁻⁵").

**Encoding.**

- `kl_overlapping` = `"inf"` means the reading has no overlapping row. At 919df2d, KL_o is the best overlapping row's KL,
  or inf when there is none (w* is not documented on D1).
- That is a computed value, not a missing one. It is compared: inf hits "> 2.30" and misses "≤ 1·10⁻⁵". Each such cell
  is flagged for a person (checklist item 8).
- A `"nan"` or a missing field is void, as not computed.

## 5. Family labels (PA-13, PA-14)

**Frozen text.**

- "| PA-13 | wide | family labels at hi, ln 3: trim; air | I; I | 0.5; 0.55 |"
- "| PA-14 | wide | family labels at lo, ln 3: trim; air | I; I | 0.9; 0.9 |"
- §2 item 3: "A family label cell is scored only when that family has a candidate within the margin at that bracket: any row
  of the family disjoint from the gold at that bracket with KL within the margin, step-1 rows included, interior or not
  (design §6.2). Otherwise it is void."
- §5, by construction: "| on D1: `primary` = `unforced` = main; no pp or po class | no sentence, nothing forced |"

**Encoding.**

- **Reading.** The rows name no reading, so the reading is main. On D1, `primary` and `unforced` equal main by
  construction. The same holds for PA-11's claim-rule cell (`primary`, wide, power 0.10, hi): main's label is scored,
  and primary's label is printed beside it.
- **Value.** `settings.wide.threshold.readings.main.labels['ln3:<b>'].families['<family>'][0]`. When that is absent, the
  scorer uses `settings.wide.families.<family>.labels['main/ln3:<b>']`. A disagreement between the two is flagged.
- **Family names.** "trim" is `wrong_impeller_or_trim` and "air" is `air_entrainment`, the labeller's exact strings.
  `family_of` names the faults in which the row's answer and the gold's differ.
  - A world that also drops the throttle forms a different family (`throttled_valve+wrong_impeller_or_trim`). It is not
    merged into "trim".
  - Every family's label is printed beside the cell.
- **Gates.**
  - The cell is void unless main's class at ln 3 is NI. NI(tol) is also accepted for the lo cells (PA-14).
  - It is also void unless the family is in that label cell's `within` list. That list is the labeller's set of families
    with a row disjoint from the gold at that bracket within the margin, which is §2 item 3's definition.
  - A family label "undecided" with reason `budget` is void (point 8). So is a family label that reads `void`.

## 6. PA-15: the air family's twin (rule fixed on 2026-10-14)

**Frozen text.**

- "| PA-15 | wide | KL of the air family's twin (air moved to 3 % − ε) | > 2.30 | 0.75 |"
- §2 item 5: "S6 voids PA-15 when the air family is interior at hi."
- Freeze record (the file's header): "speed-ups in force (design §9): **S1, S4 and S8**, the design's recommendation, which the owner
  took on 2026-10-13." S6 is not in force.
- Design §9: "| S6 | Skip interior twins (Default 17) | 0.2–0.5 h | no counts under options B and C; the air-twin cell is
  void when the air family is interior |"
- Design §6.1: "T_int is the candidate refitted with S_int pinned on its own side (one refit); T_int⁻ is T_int moved by
  2ε (one simulation). K_int, the interior twin's KL, gives the option-B and option-C counts."
- §10, the basis: "...so the air twin lies above ln 10, and the air band does not go below 3.25 %. Whether air reaches
  4.05 % within the margin is open (0.55)."

**Encoding.**

1. **The switch is S6's own condition.** The question is whether the air family's main label at hi is `interior` at
   some margin. It is read from `settings.wide.families.air_entrainment.labels['main/<m>:hi']` and from the step's label
   cell (`threshold.readings.main.labels['<m>:hi'].families.air_entrainment[0]`). Either one being interior counts, and
   a disagreement between them is flagged.
2. **When the air family is interior at hi,** the cell scores `threshold.readings.main.families.air_entrainment.interior_twin.K_int`,
   the KL of T_int⁻.
   - S_int must be exactly {`air_entrainment`}.
   - `interior_twin.S` holds indices into `interior_twin.world.sides`, which is `[name, side]` per fault of the interior
     world. The smoke record shows `S: [1]`.
   - The `interior-twin` certificate (T_int⁻, matched by its hypothesis id and start) also names the faults.
   - `world.sides` is used, the certificate is the fallback, and a disagreement between them is flagged.
3. **Otherwise,** the cell scores the threshold twin's `K_twin` from `...air_entrainment.twin`: the hi twin first, then
   the lo twin. Its S must be exactly [`air_entrainment`].
4. **Void only when the chosen quantity was not computed.** That covers three cases:
   - no such twin was built (for example, the step's budget ended before step 5);
   - its S is not exactly {air}, in which case the KL of air moved alone was not computed;
   - its KL is missing or NaN.

   Neither twin stands in for the other.
5. **Computed but not certified is scored and flagged** (checklist items 1 to 3). This covers `certified` false on the
   interior twin, and `twin_member`, `twin_overlaps` or `T_ok` false on the threshold twin.
6. **Printed beside the cell:** both values (K_int, and K_twin per bracket), each twin's S, b, `certified`, `T_ok`,
   `twin_member`, `twin_overlaps` and reason, and the air labels at hi per margin.
7. **"3 % − ε".** Air's minimum is 3 % (design §5.2) and its ε is 6·10⁻⁶ (the cells file's τ table). With S = {air},
   either twin's T⁻ sits at c⁻, so air is at 3 % − ε.
8. **If S6 is ever named as taken after the freeze** (`--speedup-after-freeze S6`), PA-15 is void under the same
   condition, listed apart as "voided after the freeze".

**Why.** S6 was not taken, so the frozen void condition does not apply, and the design ties the air-twin cell to the
interior twin when air is interior.

- When air is interior at hi within power 0.10, it is closed at every hi cell. The threshold twin is then never built,
  so the earlier rule ("void when no twin was built") voided PA-15 exactly in the case PA-13.2 gives at about 0.55.
- The verifier's synthetic record showed the error: the cell came out void while K_int = 30 was in the record.

## 7. PA-2's parenthesis (and PA-10)

**Frozen text.**

- "| PA-2 | narrow | KL_o (the gold class: throttle + a trim below 4 %) | ≤ 1·10⁻⁵ | 0.85 |"
- "| PA-10 | wide | KL_o | ≤ 1·10⁻⁵ | 0.8 |"
- §10, the basis: "The twin at 4 % ± ε inherits the witness's 4.7·10⁻⁷, so the hi label is a tie and KL_o falls below
  10⁻⁵."

**Encoding.**

- The parenthesis describes which world is expected to give KL_o. It is not a condition.
- The quantity is main's KL_o, `settings.narrow.readings.main.kl_overlapping`, and it is a hit when x ≤ 1·10⁻⁵
  (inclusive, no tolerance).
- The best overlapping world is printed beside it (checklist items 2 and 8), so a person can see whether it is the
  gold-class world. A KL_o from another overlapping world still scores.

## 8. "The budget ran out" (voids), and `void` in the record

**Frozen text.**

- §2 item 5: "**Void cells** are listed with their reason: the class is not NI; the quantity was not computed; the budget
  ran out; or a speed-up named in the freeze record removed them."
- §3 item 9: "Every `undecided (budget)` is named."
- Design §5.5 step 9: "No further pass runs. A margin still NI without a label is `undecided (budget)`".
- Design §5.5 step 10: "A margin that becomes NI through band rows alone, with no interior band row there, is
  `undecided (band_only)`."

**Encoding.**

- A main label or a family label "undecided" whose reason is `budget` is void, as "budget ran out".
- Every other "undecided" is scored as U. The other reasons are `twin_failed`, `twin_not_member`, `twin_disjoint`,
  `twin_not_in_reading`, `twin_serves_hi_only`, `threshold_world_failed`, "no family with a candidate within the margin"
  and `band_only`.
- A class or label that reads `void` in the record (a failing certificate) is void, as "certificate failed".

**Note.** At 919df2d the labeller writes reason `budget` in three cases:

- the step's time ran out;
- the step never reached the family;
- a margin became NI only in the extra pass, which is design step 9's `undecided (budget)`.

All three are void under this encoding, and checklist item 9 names each one.

## 9. A band edge of None

**Frozen text.**

- §2 item 3: "**A band edge** at ln 3: walking outward from the profiled world's magnitude, the last grid point before the
  first point that is not a member or has KL > ln 3. A direction that reaches the grid end without a failure has its edge
  at the grid end."
- Design §5.7: "**The edge** of a direction at margin μ is the last point before the first point that is not a member or
  has KL > μ."

**Encoding.**

- The edge is read from `settings.<s>.band`, at `edges.ln3.edge_up` or `edge_down`. Narrow holds one band object. Wide
  holds a list, matched by fault: trim for PA-19 and air for PA-20.
- An edge of None means no grid point comes before the first failure: the start point itself is not a member or has KL
  > ln 3. That cell is void as not computed, and flagged (checklist item 13).
- These are also void as not computed: no band record, no band of that fault, or a band with an `error`.
- The scorer does not recompute edges. The band rows are printed for checklist item 13.

## 10. PG-4: counting "undecided main label cells" (stage-A part only)

**Frozen text.**

- "| PG-4 | at most 3 `undecided` main label cells over stages A–C | 0.65 |"
- §2 item 9: "PG-4 and PG-6 when no main label exists in stages A–C"

**Encoding (stage-A part, printed, pending).**

- The count covers every main label in the record: the flat `labels` map, keys `main/<margin>:<bracket>`, with value
  `undecided`. Labels with reason `budget` are included.
- The count over the predicted main label cells only (PA-3, PA-4, PA-11, PA-12) is printed beside it.
- PG-4 is scored with stage C. The reading is not settled: see the open readings below.

## 11. PG-1: from the saved `--verify` stdout

**Frozen text.**

- "| PG-1 | all 49 old certificates pass re-verification with the `--verify-root` fix | 0.95 |"
- §3 item 15: "**Off switch.** The 49 old certificates re-verified (PG-1) before the D1 run."

**Encoding.**

- PG-1 is a stage-A cell, at confidence 0.95. It is scored from the saved stdout of stage A step 2's two `--verify`
  processes, given with `--pg1`:
  - `D:\worldparts-data\labeller\runs\reverify-20261014-p1.json` (15 certificates of 0bc65c2);
  - `D:\worldparts-data\labeller\runs\reverify-20261014-p2.json` (34 certificates of d877b26, run with `--verify-root`).
- Every JSON object with `cert` and `ok` is one result. The 49 names of design Appendix B are matched by path suffix,
  ignoring case.
  - It is a **miss** if any result fails.
  - It is **void** (not computed) if any of the 49 is absent.
  - It is a **hit** otherwise.
- The scorer reads only the result objects. That `--verify-root` was used for the 34 is read from the step-2 command,
  and a person confirms it.

**Structure check (2026-10-14).** The parser finds 49 result objects in the two files, matches all 49 Appendix-B names,
and finds no extra results. Only the counts were printed; no pass or fail value was looked at.

---

## Scorer behaviour added with these notes (verification items 2 to 4)

- **Defects found (§2 item 7: "A defect found voids the cells it affects and is reported").**
  `--defects FILE` lists one defect per line: cell id, checklist item, note.
  - Each listed cell becomes void as "defect found (item n)". A cell with several items names them all.
  - Those cells are listed apart in a "DEFECTS FOUND" section, with the result each had before.
  - The counts and the Brier score are recomputed. The counts before the defects are printed below them.
  - Unknown cell ids, items outside 1 to 15, and empty notes stop the run before any output. A row id such as `PA-13`
    is refused, and the error lists that row's cell ids.
- **Checklist item 2 for PA-15** now reads the twin from the record root. Before, it always printed "(not in the
  record)". It now shows the threshold twin, the interior twin and which one is scored. Item 1 also lists the
  interior-twin certificates, and item 3 adds the interior twin's T and T⁻.
- **Record checks.** Without the D1 draw id `0bc65c2/dev/ops-f3-002/a000`, the scorer stops with an error that lists
  the draw ids it found. The D1 record must also have `sub_minimum.on == true` (top level, and in each setting that
  records it), and a label that contains `e1c1ff2`. The stage-A launch label does contain it.
- **`--stage-not-run`** voids every stage-A cell, PG-1 included, as "stage not run" (§2 item 5) and reads no record.
  Before item 4's check, this happened silently whenever the D1 record was missing.

---

## Open readings to settle before stage C

### PG-4

**Frozen text.** "| PG-4 | at most 3 `undecided` main label cells over stages A–C | 0.65 |"; §2 item 9: "PG-4 and PG-6
when no main label exists in stages A–C"; "An aggregate is void when a stage in its scope did not run."

1. **Which cells are counted.** There are two readings:
   - (a) Every main label the records hold, at every margin and bracket where main is NI, or NI(tol) for lo. The void
     rule's "no main label exists" points this way.
   - (b) Only the main label cells this file predicts (PA-, PB- and PC- label cells of reading main). The word "cells"
     (§2 item 1) points this way.

   The scorer prints both counts. Its stage-A part currently leads with (a).
2. **Whether an `undecided (budget)` counts.** It is void as a row cell (point 8), but it is still an `undecided` label
   in the record. The same question applies to `undecided (band_only)` and to a label that reads `void`. The original
   is kept in `labels_unverified`. At present, every `undecided` reason is counted and `void` is not.
3. **Labels dropped by the extra pass** (`label_before_pass`) are not final labels (§2 item 2), so they are not counted.
   This one looks settled, and is listed for completeness.

### PG-7

**Frozen text.** "| PG-7 | the fill-twin rows change a main class (against the same rows without them, recomputed from the
record) only on k10002 M1@2 wide, at power 0.10 | 0.6 |"; §2 item 9: "PG-7 when no fill-twin row was built"; §10:
"Its fill twin (the same world at 4 % + ε) is a wide member and fits as well, so the class is NI there, with a tie at hi
(new in v3, design Default 25)."

1. **"only".** There are two readings:
   - (a) The change set must be exactly {k10002 M1@2, wide, power 0.10}: a change there, and none elsewhere.
   - (b) The change set must lie within that one cell: no change elsewhere.

   They differ when fill-twin rows are built but change no class anywhere. That is a miss under (a). Under (b) it would
   be a hit, which §2 item 9's "A vacuous truth is not a hit" may rule out.
2. **What is compared.** There are two options:
   - the recomputation with every listed row against the recomputation without the `fill_twin` rows;
   - the recorded `readings.main.cls` (step 10, as in point 1) against the recomputation without them.

   They differ wherever the recomputation from the listed rows does not reproduce the recorded class. That can happen
   through band rows, the step's rows, grade-inconsistent rows, or listing cut-offs; the recomputation is exact only
   when the listed rows reach past ln 10. The scorer prints `recomputation_reproduces_record` for each setting.
3. **Which rows are "fill-twin rows".** The candidates are:
   - rows with `source == "fill_twin"` (Default 25's fill twins), which is what the scorer uses;
   - also the threshold step's twins (`source == "step"`) or the fill-up rows (`source == "fill"`).
4. **"at power 0.10".** Is a change on k10002 M1@2 wide at ln 3 or ln 10 a change "elsewhere"? The literal text says
   yes.
5. **Scope.** PG-7 is void if any of stages A to C did not run (§2 item 9).

---

## Format tests (smoke records and synthetic records; none of this is a score)

All cases ran in one process on the final `score_submin.py`. Outputs are in the session scratchpad
(`...\scratchpad\stageA-fix\`).

| case | result |
|---|---|
| D3 narrow + wide smoke, `--format-test-as D1` | exit 0; 41 / 54 scored, Brier 0.1723 (as before the fixes); PA-15 void "no air_entrainment family in reading main"; record checks pass |
| D3-H1 wide smoke, `--format-test-as D1` | exit 0; 19 / 26, Brier 0.2123 (as before) |
| D3 wide smoke without the flag | stops: "no record of draw 0bc65c2/dev/ops-f3-002/a000 …; draw ids found: ['0bc65c2/dev/ops-f3-002/a003']" |
| synthetic D1, air interior at hi, interior twin S [1] → {air}, K_int 30 | PA-15 hit, 30.0 [interior_twin.K_int]; checklist item 2 shows both twins; 45 / 60, Brier 0.1895 |
| same, `--defects` (PA-15 item 3; PA-2 items 8 and 4; PG-1 item 15) | PA-2 and PA-15 void "defect found", listed apart with their notes; 43 / 58, Brier 0.1946; the counts before the defects (45 / 60, 0.1895) printed below |
| bad defects file | stops: unknown cell id 'PA-13' (with its cell ids), item 16, empty note |
| interior at hi, S_int → {throttled_valve} | PA-15 void: S_int is not {air} |
| interior at hi, not certified, K_int 1.2 | PA-15 miss, flagged (certified False, twin_overlaps False) |
| interior at hi, no interior twin, a lo threshold twin present | PA-15 void: K_int not computed (the threshold twin is not used) |
| air not interior at hi, lo threshold twin S {air}, K_twin 3.1 | PA-15 hit, 3.1 [twin.lo.K_twin] |
| the smoke record's real interior twin (certificate names trim) | void (S_int is trim); with `world.sides` removed, S_int comes from the certificate; a disagreement between the two is flagged |
| `--speedup-after-freeze S6`, air interior | PA-15 "voided after the freeze" |
| `sub_minimum.on` false; label without e1c1ff2 | stops, naming the failed check |
| `--stage-not-run` | 64 void "stage not run", PG-1 included |

The synthetic records are built from the D3 wide smoke record (`submin-smoke-20261014-wide`), as the verifier built
its own. Their wide setting is copied to narrow, bands are added, and an `air_entrainment` family is added to reading
main. The synthetic `--pg1` file has 48 of the 49 certificates, so PG-1 is void there as designed.

## Process note (orchestrator, 2026-10-14)

At 09:57 EDT, while checking that the D1 run was alive, the orchestrator printed the last two lines of its stdout log:
an intermediate step refit in the narrow setting ("step bufhi* throttled_valve+wrong_impeller_or_trim@TP1 … KL 3112
… NOT A MEMBER", then its projection). No class, label or band edge was printed. The scorer fixes had been fully
specified by the blind verifier before then, and a blind agent applied them. After that, only process liveness was
checked until this commit was pushed.
