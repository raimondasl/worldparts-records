# Scoring notes: documented-only stage DB

**Written 2026-10-15, before any stage-DB output existed.**
- No DB run had been made, so the writer had no DB output to see.
- **What the writer read:**
  - the frozen predictions (`../LABELLER-DOCONLY-PREDICTIONS-2026-10-15.md`, frozen c9cb216, with addenda 1–5) and the design (`../DOCONLY-DESIGN-2026-10-15.md` §3.5, §4.2, Default 24);
  - stage DA's scorer, cells, notes, results and score JSON;
  - the sub-minimum stage-A and stage-C cells and notes, as a model for reading labels from a record;
  - the labeller that will run DB (opsbench PR #24: `research/labeller.py`, LABELLER.md §7.14–7.15);
  - the documented smoke records (`doconly-smoke-20261015-*`; old code, not findings), for the record format only.
- **DA output seen.** Stage DA's step-0 `recheck.jsonl` was opened to learn its format and to test the expected-import list. That list shows which D1 certificates are members at 0.05 Hz, which is already in the DA results.
- **The files:**
  - the scorer is `score_doconly_db.py`;
  - its cells are `cells-DB.json`, transcribed from the predictions §7;
  - it imports four helpers from `score_doconly.py` by file path, and that file is unchanged: `_norm`, `read_concat_json`, `load_json` and `band_of`.
- **Self-test:** `python -I score_doconly_db.py --self-test` passes 103 of 103 checks (below), after the checks before the run (last section).

## Inputs

```
python -I score_doconly_db.py --cells cells-DB.json --record <DB run>/records.jsonl
    --verify-json <separate --verify stdout> [...]
    --step0 <DA step-0 folders> --da-score D:/worldparts-data/labeller/runs/doconly-20261015-DA-score.json
    [--draw-id 0bc65c2/dev/ops-f3-002/a000] [--certs-dir DIR] [--run-json FILE] [--defects FILE]
    [--stage-not-run] [--json-out FILE]
```

- **`--record`:** the DB run's `records.jsonl`. The scored line is the one whose `draw.id` is D1's (`0bc65c2/dev/ops-f3-002/a000`, as in stage A), unless `--draw-id` names another.
- **`--verify-json`:** the stdout of one `labeller.py --verify <every certificate the DB run wrote>`, run in a separate process from the new frozen package. Use a plain `>` redirect.
- **The run folder.** By default the scorer reads two files from the record's folder:
  - `certs/`, every `*.json` file under it, for CC-10;
  - `run.json`, its argv, for the setup checks.
- **`--step0`:** stage DA's two step-0 folders (`doconly-20261015-DA-step0-0bc`, `-head`). These give item 17's "was a member at step 0" and the expected import list.
- **`--da-score`:** stage DA's score JSON. It gives the combined tally.
- **Inputs that are missing or not given** are listed under "Inputs missing or noted", and the quantities that depend on them are void or "not checked". Nothing is dropped silently.

## What each cell reads (predictions §2 and §7)

All paths are keys into the scored record line. `S` stands for `settings.documented`.

| Cell | Conf. | Class gate | Value read | Hit when |
|---|---|---|---|---|
| PD-2.power_0.10 | 0.3 | `S.readings.primary.cls.power_0.10` | `S.labels["primary/power_0.10:hi"]`; reason `S.threshold.readings.primary.labels["power_0.10:hi"].reason` | the label is `interior` |
| PD-2.ln3 | 0.45 | `S.readings.primary.cls.ln3` | `S.labels["primary/ln3:hi"]`, reason as above at `ln3:hi` | the label is `interior` |
| PD-2.ln10 | 0.5 | `S.readings.primary.cls.ln10` | `S.labels["primary/ln10:hi"]`, reason at `ln10:hi` | the label is `interior` |
| PD-3 | 0.4 | `S.readings.own_search.cls.ln3` | `S.labels["own_search/ln3:hi"]`; reason `S.threshold.readings.own_search.labels["ln3:hi"].reason` | the label is `interior` |
| PD-4.1 | 0.45 | `S.readings.primary.cls.ln3` | `S.threshold.readings.primary.labels["ln3:hi"].families["wrong_impeller_or_trim"]` = [label, reason]; `within` from the same cell | the family is in `within` and its label is `interior` |
| PD-4.2 | 0.6 | `S.readings.primary.cls.ln3` | the same, for `air_entrainment` | the family's label is not `interior`, including no label |

- **Fallbacks.** When the flat `S.labels` entry is missing, the threshold label cell's `label` is read. When a family's entry is missing from the label cell, `S.families.<family>.labels["primary/ln3:hi"]` is read. A disagreement between the two sources is flagged.
- **Printed beside each cell:**
  - the class;
  - the reason;
  - for a family cell, every family's label at that cell and the `within` list;
  - the certificates whose `backs_labels` (or, for a family cell, `backs_family_labels`) name the cell, each with its separate-process verify result (passed, FAILED, or not in the separate verify output), or "backers: none". These are facts for checklist item 1.
- **Flags from the backers** (facts for checklist item 1 and §2 item 10; they change no outcome, and a defect found goes into `--defects`):
  - a certificate behind the label failed the separate verify;
  - a certificate behind the label is not in the separate verify output;
  - no certificate written by the run backs a recorded label (other than `undecided`). For a family label the flag adds that the run certifies one family per reading and cell, so a family other than the backer's has none by construction.
- **Flags from the reading's own label at a family cell:** `undecided` (`budget`), meaning the step did not serve the cell (judgment 6); or `void`, with `labels_unverified` printed (a certificate behind it failed, through another family).

**The outcome of each case** (§2 items 3–5 and 9):

| Case | Interior cells (PD-2, PD-3, PD-4.1) | Not-interior cell (PD-4.2) |
|---|---|---|
| The label (family label for PD-4) is `interior` | hit | miss |
| Another label, or `undecided` for a reason other than `budget` | miss | hit |
| `undecided` with reason `budget` | void (budget) | void (budget) |
| `undecided` with no recorded reason (the budget test cannot be made) | void (not computed) | void (not computed) |
| The class at that margin is not `non_identifiable`, so there is no label (first departure of item 3) | miss | hit |
| PD-4 only: the family is not in the cell's `within` list (second departure) | miss | hit |
| The class or label is `void` in the record (a certificate failed its verification) | void (defect) | void (defect) |
| The class is missing, or the class is NI but no label (or no label cell, or no `within`) is recorded | void (not computed) | void (not computed) |
| No record, or the setup check fails (below) | void with that reason | void with that reason |
| Listed in `--defects` (checklist §3) | void (defect), the underlying outcome kept | same |

## Construction checks (pass or fail, never hits)

| Check | Reads | Passes when |
|---|---|---|
| CC-5 | `S.readings.main.cls.<m>` for power_0.10, ln3 and ln10; KL_o = `S.readings.main.kl_overlapping`; `S.class`; the isolation audit | all three classes are exactly `non_identifiable`, KL_o is a number ≤ 1·10⁻⁵, the isolation audit did not fail, and `S.class` is not `void` at any margin |
| CC-6 | `S.labels["primary/<m>:lo"]` for the three margins; the isolation audit | all three are `interior`, and the isolation audit did not fail |
| CC-10 | the union of `S.certificates` and every `*.json` file under `<run>/certs/`, against `--verify-json` | every certificate in the union appears in the separate verify output, and every appearance has `ok` true |

**A failure is a defect** (§2 item 10): it is reported, and the stage stops until the owner is asked. The cells it affects go to `--defects`. The printed report carries this line under the checks.

**Details of each check:**
- **CC-5:**
  - KL_o `"inf"` is a computed value and fails. A missing value or `"nan"` fails as not computed.
  - A failed isolation audit (top level or in `S`) fails it: the labeller then sets `S.class` to `void` and the labels are unverified. Without one, `S.class` `void` at a margin (a certificate behind it failed in process, `void_record`) fails it, with `S.void_reason` printed.
  - Printed beside it: `S.kl_overlapping`, `S.class` (after the leak step; a difference from main's class that is not a void is flagged), the imports and `S.fill_twin`.
- **CC-6:** any other label, or no label, fails. A failed isolation audit fails it (the labels are unverified). Each margin's label, reason and `primary` class are printed.
- **CC-10:**
  - The record's list and the disk listing are compared, and each difference is listed both ways.
  - Without `--verify-json`, the check fails.
  - If nothing was written, it passes with a flag (the DA convention).
  - Printed beside it: the in-process verify failures (`verify`) and `S.void`.
- **Without a record** (the stage was not run or did not finish), CC-5 and CC-6 are "not evaluated", with the reason. CC-10 is evaluated only if certificates exist on disk.

## The claim rule (reported, never scored)

Two lines, each with the result **in**, **out** or **unknown**. Each condition reads true, false or None:
- a line is "in" when every condition holds;
- it is "out" when any condition fails;
- otherwise it is "unknown".

| Condition | Read from | Line (1) as frozen (Default 24) | Line (2) with addendum 5's 2B line |
|---|---|---|---|
| `primary` at hi, power 0.10, interior | `S.readings.primary.cls.power_0.10` (the gate, read as the cells read it), then `S.labels["primary/power_0.10:hi"]`, then its backing certificates' separate verify | yes | yes |
| at the grid-code band with print slip | `documented.overrides` and `S.documented.overrides` both equal {dol_band 0.05, slip print} | yes | yes |
| not 2B-reading-dependent | `S.documented.label_dependence["primary/power_0.10:hi"].iso_reading_dependent` is false, with `n_worlds` ≥ 1 | yes | — |
| not slip-dependent | `...slip_dependent` is false, with `n_worlds` ≥ 1 | yes | yes |
| meets the claim's 2B line | `...fails_claim_2b` is false, with `n_worlds` ≥ 1 | — | yes |

- **When the label is not `interior`,** the flags do not apply and the line is out. This includes `undecided` for the budget: the rule counts D1 only if the label is interior.
- **When primary's class at power 0.10 is not NI** (another class, not `void`), there is no label, and the line is out. A label recorded anyway is flagged.
- **These read as unknown:**
  - primary's class at power 0.10 `void` or not in the record (the cells void these: defect, not computed);
  - a `void` label, or a missing label while the class is NI;
  - an `interior` label with a backing certificate (`backs_labels` names it) that failed the separate verify or is not in its output (CC-10 then fails too);
  - a missing `label_dependence` entry; `n_worlds` 0 or not recorded (no interior world behind the label was checked, so the three flags are vacuous); a flag that is None or not recorded. Old-code records have no `fails_claim_2b`, so their line (2) is unknown.
- **Both lines read unknown, whatever the conditions,** with the reason named, when:
  - the run has a setup defect (below): the record does not answer the frozen DB row, a run at another band or slip included;
  - `--defects` names PD-2.power_0.10, the cell that reads the same label.
- **Flagged, result kept:** an `interior` label that no certificate written by the run backs (checklist item 1). The labeller writes a certificate for each interior reading label (its step backer), so this points to a missing certificate or folder.
- **The line's point, beside line (2)** (addendum 5 rules 1 and 4: the line comes from the documents as printed). It is read from `S.documented.printed_refs`: per unit the flow (m³/h), head (m) and efficiency (%) of the printed BEP row, and P2 (W), which is not printed and is the code's `p2_max` (LABELLER.md §7.15); the report says so. Units with None (no printed row) are listed. A record without `printed_refs` (old code) says "not recorded". These are the line's inputs, not margins.
- **No margins and no closeness.** Under addendum 5's rule for lines, the lines carry no KL, margin or "close to" text. The self-test checks that the claim output holds no KL key or KL word.

## Item 17 facts (the imports)

These are facts for the checklist, never pass or fail. They are read from `S.documented.imports` (one entry per `--import-certs` path) and from `documented.import_certs`. For each import, the scorer reports:
- **The certificate and its hash.** Whether the entry names its file and sha256, and whether that sha256 equals the file's sha256 now.
- **Step 0.** Whether step 0 found the certificate a member at 0.05 Hz (`membership["0.05"].member` in DA's `recheck.jsonl`).
- **Its source folder.** It is allowed only if it was written in `dev-20261008-review` (10-08, D1) or `submin-20261014-A` (stage A), and its name does not start with `trade-`. So band-refit, trade and smoke certificates are flagged.
- **`forced` and `source`.** The entry's values are compared with the source certificate's. A 10-08 certificate carries neither field, and the import code reads it as forced false with source "".
- **`sides`.**
  - The import entry carries no `sides` (LABELLER.md §7.14: sides follow from the world). So they are read from the import's **own** row and certificate, then compared with the source certificate's `sides`:
    - the own row is the `S.hypotheses` row whose `start` is `imp<sha12>` (`fit_from_cert` names an import's fit so);
    - the own certificate is a DB certificate whose `search.start` is `imp<sha12>`.
  - **Derived rows and certificates are listed apart and never compared.** Projections (`+proj`), stage-2 refinements (`+leaf`), refits (`+<tag>`), step twins (`-twin`), the fill twin and band rows copy the import's sha (`imported`, `imported_from`), and their sides may differ by construction.
  - **The own row can be absent.** `S.hypotheses` keeps the lowest-KL row per (hid, label, verdict, pilot, member), at most 40, so a refinement of the same hypothesis can hide the import's own row. The report says so; equality is then read from an own certificate if there is one, otherwise it is None.
  - 10-08 certificates record no sides. This is reported as "n/a", never guessed.

**The expected import list.** These are the step-0 entries of D1 from those two folders that are members at 0.05 Hz. The scorer lists the expected entries the run did not import, and the imports it did not expect. On DA's step-0 output, this list has 10 certificates: 2 from 10-08 and 8 from stage A.

## Setup checks of the record

**Hard checks.** A failure voids every cell as a defect (§2 item 9). Both claim lines then read unknown, with the defect named.
- `S` exists.
- Both `documented.overrides` and `S.documented.overrides` equal {dol_band 0.05, slip print} (the frozen DB row) and hold no other key.
- `sub_minimum.on` is true.
- The isolation audit is not false, at top level or in `S`.

**Soft checks.** These are flagged for the checklist and void nothing:
- the label names c9cb216;
- `band_role` is "second answers" and `open_rows` is "A(a)";
- the recorded bands are trim and air (checklist item 13);
- run.json's argv has `--budget 30` (item 9), `--setting documented`, `--sub-minimum on`, both frozen `--band` specs and the two `--doc-override`s;
- a band that was not computed;
- an `out_of_scope` or `void` class in `S.class`.

**Missing or duplicate records:**
- no record file: void, "stage not run";
- only `records.partial.json` exists: void, "the run failed to finish";
- the file holds no line of D1: void, "the run failed to finish", with the draw ids found and any unreadable lines listed;
- several lines of D1: the last is scored, and this is noted;
- `--stage-not-run`: void, "stage not run".

## Report (§2 item 11)

- **The tally** gives hits over scored cells per confidence band (≤ 0.6, 0.65–0.75, ≥ 0.8; every band printed, 0/0 included), the Brier score and the void cells with their reasons. It is reported for:
  - DB;
  - DA (from its score JSON);
  - DA + DB.
- **Without PD-11 and PD-12.** Each figure is also given with those two rows excluded. DA and DB hold neither row, so the two versions are equal here. The scorer still computes both, and the self-test checks the exclusion.
- **DA's cells** are checked against the nine frozen ids and confidences in `cells-DB.json`:
  - a missing cell is listed as void ("not in the DA score file");
  - an extra cell, or a confidence that differs, is flagged.
- **On DA's real score file** this gives 8/9 and Brier 0.2942, as DA reported.

## Judgment calls in reading the frozen text

1. **Which class.** §2 item 2's "final class ... after the threshold step, its extra pass and the frozen bands" is read as `S.readings.<reading>.cls`, as in the sub-minimum scorers. `S.class` (main after the leak step) is printed, and a difference from main's class is flagged in CC-5. PD-12, which names "the record's `class`", is not a DB cell.
2. **NI means exactly `non_identifiable`** (the sub-minimum abbreviations). For a hi cell, `non_identifiable(tol_dependent)` gives no hi label, so it is a miss for an interior cell and a fail for CC-5.
3. **"Class not NI" and "no family candidate" are misses (or hits), not voids.**
   - The role description grouped them with the voids. The frozen §2 item 3 states two departures from the sub-minimum rule: a label cell is no longer void when the class is not NI, and a family cell is no longer void when the family has no candidate.
   - So for interior cells they are misses, and for the not-interior cell (item 4, "including no label at all") they are hits. The self-test checks each branch.
4. **The family gate comes first.**
   - A family not in the label cell's `within` list has no label at that cell, whatever the step records for it. The labeller writes labels for the families of its step state outside `within` too, and its own reading label uses only `within`.
   - When such a family carries `interior` or `undecided`/`budget`, that is flagged and not scored. So a budget label of a family without a candidate does not void PD-4.2.
5. **Family names are exact strings**, `wrong_impeller_or_trim` and `air_entrainment`, from `family_of`: the faults in which a world's answer and the gold's differ.
   - Compound families such as `throttled_valve+wrong_impeller_or_trim`, and magnitude families such as `wrong_impeller_or_trim (magnitude)`, are not merged into them. This follows the stage-A notes §5.
   - Every family's label is printed beside the cell.
6. **The budget void reads the label the cell reads.** For PD-2 and PD-3 that is the reading's label; for PD-4, the family's own [label, reason].
   - The reason must be exactly `budget`. `band_only`, `twin_failed` and the rest count as "not interior" (§2 item 5). An `undecided` whose reason is not recorded is void (not computed), since the budget test cannot be made.
   - **PD-4 does not read the reading's label** (decided before the run, checker point P5). The row names "family labels at hi, ln 3", and §2 item 5 voids "every cell that reads" a budget label; PD-4 reads each family's own [label, reason], as stage A's PA-13/PA-14 did. So when the reading's label at `primary/ln3:hi` is `undecided` (`budget`) and a family's label is not, the family cell is scored.
   - That case is the labeller's "NI only after the extra pass, no further pass" (`labels`, design §5.5 step 9): the threshold step did not serve the cell. The family's label then comes from the row scan (an interior row within the margin) and from the step's state built for other cells, not from the step's work on this cell, and the run writes no certificate for this cell's labels (the backer is dropped). The flag on the cell says this, for the checklist.
7. **A label or class `void` in the record** means a certificate behind it failed the run's own verification (`void_record`). It is voided as a defect, with `labels_unverified` printed.
8. **Setup defects void every cell.** These are wrong overrides, the switch off, no documented setting, or a failed isolation audit. The frozen cells ask about D1 at the grid-code band with print slip, so a run at another reading does not answer them. Other deviations are flagged for the person applying §3 and void nothing.
9. **CC-5 reads `S.readings.main.kl_overlapping`** (stage A's PA-10 path). `"inf"` fails as computed. The parenthesis ("the 50 Hz narrow certificates and the fill twin are imported") describes the expected cause, not a condition; the imports and `fill_twin` are printed beside it.
10. **CC-10's written list is the union of the record and the disk.** A difference between them is reported, not a failure in itself. Every certificate in the union must pass the separate verify, and a certificate verified twice must pass both times.
11. **The claim rule.**
    - The band and slip condition is read from the run's overrides. A run at another reading is a setup defect, and both lines read unknown: the record does not hold the label at the claim's reading, so it can say neither in nor out (as judgment 8 voids the cells). The other setup defects (switch off, no documented setting, a failed isolation audit) read unknown in the same way.
    - The label is read behind primary's class at power 0.10, as PD-2.power_0.10 reads it: a `void` or missing class is unknown; another class is out.
    - Line (2) keeps every condition of Default 24 and replaces only "not 2B-reading-dependent" with "`fails_claim_2b` false", as addendum 5 says ("It replaces ...").
    - `fails_claim_2b` None (a world's line was not computed) reads as unknown. So does `n_worlds` 0 or missing: the labeller then writes all three flags false on no world.
    - An interior label whose backing certificate failed the separate verify, or is not in it, reads unknown: CC-10 fails on that certificate, and had the in-process verify failed the labeller would have voided the label. A checklist defect in PD-2.power_0.10, which reads the same label, also makes both lines unknown.
12. **No KL edge windows.** DB's cells read labels, which the labeller decides with its own margins. Under addendum 5's rule for lines, the report has no "close to" flags. This differs from the DA scorer, which flagged a window between the rounded and exact margins; no DB cell reads a KL.
13. **Item 17's "carries sides".** Import entries do not record sides (by design, they follow from the world). So the scorer reads them from the import's own row (`start` `imp<sha12>`) and own certificate (`search.start` `imp<sha12>`) and compares them with the source certificate's. Rows and certificates derived from the import carry its sha too, but their sides can differ by construction; they are listed, never compared. When the own row is not among the record's deduplicated, capped hypotheses, that is said. A source certificate from 10-08 has no sides to compare, and that is said.
14. **The expected import list** keeps every D1 certificate of the two folders that step 0 found a member at 0.05 Hz, deciding or not. The design's wording ("the D1 certificates ... that step 0 finds members") does not restrict it to deciding ones.
15. **Backing certificates flag, they do not void.** A cell whose backer failed the separate verify, or is missing from it, or that no certificate backs, keeps its outcome and is flagged. §2 item 10 makes the CC-10 failure a defect and §3 item 1 is judged by a person; a defect found goes into `--defects`, which voids the cell. The claim lines, which have no `--defects` path of their own, read such a label as unknown (judgment 11).
16. **CC-5 and CC-6 under a failed isolation audit or a void class.** A failed isolation audit fails both (the class is void and the labels unverified), and `S.class` `void` at a margin fails CC-5. §6 has only pass or fail; "not evaluated" is kept for a missing record.

## Self-test (`--self-test`; 103 checks, all pass)

**How it is built.** Synthetic records are built from the structure of `doconly-smoke-20261015-c/records.jsonl`, with fields injected (D1's id, the frozen overrides, classes, labels, threshold cells, families, label_dependence, imports, certificates). They are written to a temporary folder that is removed afterwards.

**What it checks:**
- **Format.** The unmodified smoke structure, with only its id and overrides set, scores without error. This is not a score.
- **Hits:** every cell, CC-5, CC-6 and CC-10 pass, and both claim lines are in.
- **Misses:** another label; undecided for another reason; class NI(tol) or absorbed (no label); trim not within; air interior.
- **PD-4.2 hits** through the class not being NI, through no candidate, and through undecided for another reason. A flag shows for an out-of-`within` interior label.
- **Voids:**
  - budget, on a reading label and on both family labels;
  - not computed;
  - a void label (defect);
  - `--defects`;
  - no record file;
  - partial record only;
  - no D1 line (a truncated line listed);
  - `--stage-not-run`;
  - wrong overrides.
- **Two D1 lines:** the last is scored and noted.
- **CC fails:** CC-5 (NI(tol), KL_o inf); CC-6; CC-10 (a failed verify; no `--verify-json`; record and disk differ both ways).
- **Claim lines:**
  - 2B-reading-dependent only: out / in;
  - fails the claim's line only: in / out;
  - slip-dependent: out / out;
  - `fails_claim_2b` None or not recorded: in / unknown;
  - no `label_dependence` entry: unknown / unknown;
  - `n_worlds` 0, and `n_worlds` not recorded: unknown / unknown;
  - class not NI: out / out;
  - undecided (budget): out / out;
  - wrong band (a setup defect): unknown / unknown, the defect named;
  - a failed isolation audit: unknown / unknown (every cell void, CC-5 and CC-6 fail);
  - primary's class at power 0.10 `void`, or missing, with the label still interior: unknown / unknown (the cell void: defect, not computed);
  - a backer of the label that failed, or is missing from, the separate verify: unknown / unknown (CC-10 fails; the cell a hit, flagged);
  - `--defects` naming PD-2.power_0.10: unknown / unknown;
  - no certificate behind the label: in / in, flagged.
  - In each case the cells still score the label as recorded.
- **The line's point:** `printed_refs` with one unit None is reported and printed beside line (2), P2 named as the code's; an old record says "not recorded".
- **Backers:** failed or missing from the separate verify flags the PD-2 cell and the PD-4.1 family cell, and the report prints each backer with its result; no backer flags the cell and the family cell.
- **Family cells:** the reading's own label `void` (F6) or `undecided` (`budget`) (P5): PD-4 scored, with a flag; a one-element `["undecided"]` family entry, and a label `undecided` with no reason: void (not computed).
- **CC-5:** fails on `S.class` `void` at one margin.
- **Item 17:** a sha256 match and a mismatch; membership at step 0; forced, source and sides carried from the import's own row; a derived twin row and certificate with other sides listed apart, not compared; the own row hidden behind a `+leaf` refinement said, not compared; a 10-08 source without sides; a trade import flagged; expected imports missing and unexpected; each import printed with its run folder.
- **Tallies:** DB counts and Brier; DA from a score file with a missing cell listed and an extra cell flagged; combined; without PD-11/PD-12 (with an injected PD-12); no `--da-score` listed as missing; every confidence band printed, 0/0 included.
- **Report:** the §2 item 10 line under the construction checks; an unreadable line beside the scored D1 line listed.
- **Transcription:** every `frozen_text` in `cells-DB.json` is a verbatim substring of the predictions file (when it is found next to the scorer's folder).

## Report and checklist

- The scorer prints the cells, construction checks, claim lines, item 17 facts and the tallies. `--json-out` writes everything, the per-cell details included.
- The defect checklist (§3) is applied by a person to every DB cell before the results are reported. A defect found goes into `--defects`, and the scores are recomputed.

## Checks before the run

Two independent checkers read the scorer, the cells and these notes on 2026-10-15, before any stage-DB output existed. Their points were decided by re-reading the frozen predictions (§2, §3, §6, §7, §11 addendum 5) and the labeller's code (opsbench master 1bfa826, the merge of PR #24, read with `git show` from the `_work/labeller-names` checkout; `fit_from_cert`, the derived `Fit`s, `hyp_rows`, `labels`, `label_dependence`, `printed_references`, `submin_cert_todo`, `void_record`, the isolation audit). Still no DB output was seen. The self-test passes 103 of 103 checks after the changes.

| Point | Decision | Why, and what changed |
|---|---|---|
| F1 (item 17 sides read from derived rows) | applied | Every derived `Fit` copies `imported`, and `documented_cert_fields` writes `imported_from` for it, so twins and refits with other sides made `sides.equal` false. Only the import's own row (`start` `imp<sha12>`) and own certificate (`search.start` `imp<sha12>`) are compared; derived ones are listed apart; an own row hidden by deduplication is said. Item 17 text and judgment 13 updated. |
| P1 (the same) | applied | Same change as F1. |
| F2 (claim lines ignore setup defects) | applied, extended | Any setup defect makes both lines unknown, the defect named. The band/slip mismatch also reads unknown, not out: the record holds no label at the claim's reading (judgment 8 voids the cells for the same reason); F2 allowed out, P2 suggested unknown. |
| P2 (setup defects; the class gate; CC-5 on a void record) | applied | Claim lines: setup defects make them unknown; primary's class at power 0.10 gates the label as in PD-2 (void or missing: unknown; not NI: out). CC-5 fails on a failed isolation audit or `S.class` `void`; CC-6 fails on a failed isolation audit (judgment 16). |
| F3 (`printed_refs` not read) | applied | `cells-DB.json` gains `claim_rule.printed_refs` (`S.documented.printed_refs`). The printed point per unit and the units with None are printed beside line (2), P2 named as the code's `p2_max` (not printed). No margins. Self-test case with one unit None. |
| F4 (backers and §2 item 10 not printed) | applied | Each cell prints its backers with their separate-verify result and flags a failed or missing one; the §2 item 10 line is printed under the construction checks and written in these notes. |
| P4 (the same; no backer; claim lines) | applied | As F4, plus a flag when no certificate backs a recorded label or family label. On the claim lines a failed or missing backer reads unknown and no backer is flagged; a `--defects` entry for PD-2.power_0.10 also makes both lines unknown (judgments 11 and 15). |
| F5 (`n_worlds` 0) | applied | `label_dependence` writes all three flags false when no world is behind the label; `n_worlds` 0 or missing now reads unknown. |
| P3 (the same) | applied | Same change as F5. |
| F6 (reading label `void` at a family cell) | applied | `void_record` voids the reading's label cell but only the backer's family entry. The family cell is still scored from its own entry, now with a flag and `labels_unverified`. |
| P5 (reading label `undecided` (`budget`) beside a scored family label) | decided: rule kept, documented | PD-4 reads the family labels, not the reading's label, as stage A's PA-13/PA-14 did, and §2 item 5 voids the cells that read the budget label. Judgment 6 now says such a family label was not produced by the step's work on that cell and has no certificate; the flag says so too. |
| P6 (`undecided` with no recorded reason) | applied | Void (not computed): the budget test of §2 item 5 needs the reason. The same for a one-element family entry. |
| F7 (bands with no cell hidden) | applied | All three bands are printed, 0/0 included. |
| P7 (unreadable lines, bands, import folders) | applied | Unreadable record lines are printed beside a scored line, all bands are printed, and each import line names its run folder. |
| P8 (`claim_rule.frozen_text` a paraphrase) | applied | Now the verbatim text with its list lines; the self-test checks that every `frozen_text` is a substring of the predictions file. |
