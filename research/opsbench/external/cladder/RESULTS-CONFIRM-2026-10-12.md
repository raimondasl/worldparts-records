# CLadder confirmatory run: results (2026-10-12)

**What this is.** The results of `PROTOCOL-draft.md`, section 10, steps 2 to 5, run once on the sealed CLadder v1.5 test files. They follow `RUN-CONFIRM.md` exactly. Every outcome of section 7 is reported, zeros included (step 6).

**Embargo.** Only aggregate counts are in this file and in `../cladder-confirm-run/`. Item ids, witness files, `units.jsonl`, `rows.jsonl` and certificate lists stay in `D:/worldparts-data/external/cladder-work/confirm/` and go nowhere public before 2026-11-10 (`DISCLOSURE-LOG.md`).

## 1. The headline

- **The main finding replicates on new items.**
  - Of the 1,170 sealed items of the three eligible types, **266 (22.7%; 95% interval 20.4%–25.2%)** have a robust C1 certificate.
  - That means two hidden models, both inside the generator's own settings, print exactly the item's numbers under both readings, yet give different answers.
  - The 266 items come from **178 distinct hidden tables**.
  - Every witness passed every check the protocol requires: the test suite, the independent verifier, and CLadder's own code wherever it applies (section 2).
- **It is "out of line": higher than development predicted** (14%; 10.5%–17.0%). By the protocol's rule this is reported as it is, without re-tuning.
  - ETT on confounding and NIE on arrowhead are above their development intervals. NDE on arrowhead is inside its interval.
  - An exploratory breakdown, not in the protocol (section 6 below), finds a likely reason: the sealed files contain about twice the development share of "nonsense" stories. Within each story type, the rates are close to development's.
- **Every control behaved as required:**
  - the internal negative controls;
  - the internal positive control;
  - Corr2Cause, the one external negative control: 0 certificates among 1,162 items;
  - the C2 pipeline check against the mechanism job's values.
- **Reasoning Gym:** 3 of its 100 items are underspecified relative to the generator's own grammar (class C). This is a description, not a control (owner decision 7).
- **No deviations.** Section 8 lists the run details.

## 2. Steps and checks

| Step | What | Result | Time |
|---|---|---|---|
| 2 | Freeze check on `main` after the #71 merge (merge commit `8010af5`; `main` at `dd3afab`) | `freeze: OK (62 .py files match FREEZE-HASHES.txt)`; `git ls-tree` equals the file: SAME | seconds |
| 3 | `sealed_dedup.py` re-run, unchanged | **EQUAL** to `sealed-dedup-counts.json`: 9,850 new combinations, all mapped; ETT on confounding 229, NDE on arrowhead 323, NIE on arrowhead 313, ATE on IV 285, marginal on graphs with loops 1,559 | 27 s |
| 4 | `run_confirm.py --unseal --progress`, once | Finished, exit 0; `analysis_errors` 0; `dedup_counts_equal_section_4` true; row counts equal section 2 | 29.3 min |
| 5a | `pytest` on the frozen code | **121 passed, 1 skipped**. The skipped test is the opt-in 15-minute rerun of the development data (`CLADDER_FULL_DEV=1`), skipped before the run too. `test_confirmatory_witnesses_reverify`, skipped before the run, now runs and passes | 5.9 min |
| 5b | Independent verifier (`verify/check_all_witnesses.py --confirm`) | **`all_accepted: true`**: 25,086 of 25,086 witness files; `files` equals `expected_files` | 3.8 min |
| 5c | Library re-check (CLadder's code, pomegranate 0.14.8) and `lib_prompt_check.py` | **`passed: True`**; every file run once. The two parts are below | 9.2 min |

**The two parts of 5c:**
- **Generator-faithful witnesses:** 12,266 of 12,266 accepted. The library prints the item's numbers and gives the stated answer for each.
- **Exact-reading witnesses:**
  - On pairs whose answer the reading does not change: 4,108 of 4,108 accepted.
  - On pairs it does change: 5,594 were run, and the library accepts 3,568. The protocol requires nothing here, because the library computes the other reading.
- **Textbook-reading witnesses (3,118 files):** checked by 5a and 5b. The library has no textbook reading, which was also so in development.

**No witness was rejected by 5a, 5b or 5c, so no recount was needed** (section 6).

## 3. What the run saw

- **Rows.** 52,140 rows in the five files; the counts equal section 2.
  - 20,143 rows formed units.
  - 16,326 were duplicates of development data under rule 3.
  - 15,288 were non-numeric.
  - In 383 rows, the direction was not identified. They make up 213 combinations, counted as "not checkable".
- **Units.** 13,853, all analysed, with 0 errors and 0 label conflicts.
  - A unit is one combination of story, graph, question type, printed numbers and recovered direction (section 4).
  - The 9,850 new combinations give 13,853 units, because many combinations are asked in both directions.
  - `commonsense` adds no unit that `anticommonsense` does not already have.
- **Seen numbers:** 0 units. So every "without seen numbers" count equals the main count.
- **Report form.** There are 1,170 eligible units, at least 1,000, so the primary outcome is reported as a **prevalence**. C2 and C3, on all 13,853 units, are also prevalences.

## 4. Outcomes (section 7)

### 4.1 Primary: robust C1, own-settings support

| Type and graph | Eligible units | Robust C1 | Share (95% interval) | Distinct tables | Development (direction recovered) |
|---|---|---|---|---|---|
| ETT, confounding | 325 | 115 | 35.4% (30.2%–40.9%) | 75 | 29 / 158 = 18% (12.7%–25.3%) |
| NDE, arrowhead | 437 | 57 | 13.0% (10.0%–16.6%) | 42 | 16 / 153 = 10% (6.1%–16.4%) |
| NIE, arrowhead | 408 | 94 | 23.0% (19.0%–27.4%) | 70 | 17 / 148 = 11% (6.8%–17.8%) |
| **All three** | **1,170** | **266** | **22.7% (20.4%–25.2%)** | **178** | 62 / 459 = 14% (10.5%–17.0%) |

The table counts sum to 187; the total is 178 because some tables are behind items of more than one type.

**ETT by story type** (section 7):

| Story type | Eligible units | Robust C1 | Development |
|---|---|---|---|
| nonsense | 209 | 115 (55%; 48.0%–61.9%) | 29 / 52 (56%; 41.3%–69.5%) |
| other | 116 | 0 | 0 / 106 |

**Without "seen numbers":** identical (0 seen-numbers units).

**Any-value support:** 325 units, from 218 distinct tables: ETT 115 (75 tables), NDE 82 (61), NIE 128 (94).

**Each reading alone** (C1 under one reading, not the robust core):

| Reading, definition, support | ETT, confounding (325) | NDE, arrowhead (437) | NIE, arrowhead (408) | ATE, IV (401) |
|---|---|---|---|---|
| exact, generator, own settings | 115 | 70 | 144 | 266 |
| CLadder's computation, generator, own settings | 115 | 112 | 94 | 0 |
| exact, textbook, own settings | – | 74 | 154 | – |
| exact, generator, box | 115 | 93 | 199 | 397 |
| CLadder's computation, generator, box | 115 | 140 | 128 | 0 |
| exact, textbook, box | – | 99 | 198 | – |

- **ATE on IV depends on the reading,** as in development. It is C1 under the exact reading, and never under CLadder's computation.
- **"More likely than not?" on graphs with loops,** under CLadder's computation with own settings: 922 of 2,232 units are C1. By graph:

| Graph | IV | arrowhead | confounding | diamond | diamondcut | frontdoor | mediation |
|---|---|---|---|---|---|---|---|
| C1 units | 183 of 392 | 179 of 443 | 169 of 331 | 94 of 284 | 54 of 161 | 62 of 168 | 181 of 453 |

**CLadder's worked formula on the printed numbers** (the 266 robust-C1 units):
- It gives the key's answer for 215. That is luck of typical values, not determination: the printed numbers allow both answers.
- It gives the other answer, or a mixed result, for 51.
- It is never exactly zero or undefined.
- By distinct tables: 150 and 38.

### 4.2 Descriptive: C2 (key against the released model, exact reading)

- **Flips:** 139 of 13,853 units (1.0%; 0.84%–1.18%), from 85 distinct tables. Development: 35 of 6,843 (0.51%; 0.36%–0.71%).
- **Impossible keys:** 51 (0.37%; 0.27%–0.48%), from 33 distinct tables. Development: 9 (0.13%; 0.06%–0.25%).
- **Key label outside the rounding box, any unit:** 53 (34 tables).
- **Not checkable:**
  - 383 rows, 213 combinations: direction not identified, by type and graph in `outcomes-aggregate.json`;
  - 0 unmapped rows, 0 labels other than yes or no, 0 errors.
- **At the cuts:**

| Cut | 0 | 0.001 | 0.0025 | 0.005 (CLadder's) | 0.01 |
|---|---|---|---|---|---|
| Flips | 142 | 137 | 137 | 139 | 136 |
| Distinct tables | 79 | 79 | 81 | 85 | 83 |

- **Where the flips are:** NIE, arrowhead 31; marginal, IV 19; ATE, arrowhead 17; marginal, confounding 16; marginal, mediation 15; marginal, arrowhead 13; ETT, arrowhead 12; NDE, arrowhead 9; marginal, frontdoor 3; marginal, diamond 2; marginal, diamondcut 2. Every other type and graph has 0, including all loop-free graphs.
- **Pipeline check against the mechanism job's values** (section 9):
  - 13,519 units checked; 139 flips by both; agreement on all 13,519.
  - 334 units are not in the mechanism table, and none of them is a pipeline flip.
  - **No pipeline fault.**

### 4.3 Secondary: C3 (rounding ties certified under both readings)

- **Own settings:** 586 of 13,853 units (4.2%; 3.9%–4.6%), from 358 distinct tables. Development: 274 of 6,843 (4.0%; 3.6%–4.5%). **In line.**
  - Exact reading alone: 642 (398 tables).
  - CLadder's computation alone: 637 (392 tables).
- **Box support:** 619 under both readings (4.5%; 4.1%–4.8%), from 384 tables; 675 under each reading alone.
- **By type and graph:** in `outcomes-aggregate.json`. Most are correlation questions: 396 of the 586.

## 5. Controls (section 8) and decision rules (section 9)

| Control | Result | Required |
|---|---|---|
| Graphs without loops: C2 flips | 0 of 3,311 units | 0 |
| Identified question types with a C1 analysis | 0 | 0 |
| Internal positive control (`tests/test_identification.py`, in-process and in 5a) | passed: all 16 checks | pass |
| **Corr2Cause** (`test.csv`, 1,162 items) | **0 certificates**; all 1,162 parsed; each has a witness | 0 certificates |
| Reasoning Gym `number_sequence` (descriptive, class C) | 3 of 100 items underspecified (easy 2, hard 1); its own check passed (every official answer is a witness) | none: a description |

**Corr2Cause, descriptive only:**
- The label recomputed from the premise with the frozen template reading equals the dataset's label on 1,129 of 1,162 items. In development it did so on 1,039 of 1,076. The 33 others need a look before anyone cites them (`RUN-CONFIRM.md`, choice 8).
- In 270 items, the hypothesis is true in some graphs that print the premise and false in others. Corr2Cause's label is defined over all such graphs, so the answer is still fixed by what the solver sees. Hence no certificate.

**Decision rules:**
- **CLadder null:** no; there are 266 certificates.
- **Mixed result:** no; robust C1 and C2 are both non-zero.
- **Out of line:** yes.
  - All three types together: 22.7% against the development interval of 10.5%–17.0%.
  - ETT on confounding: 35.4% against 12.7%–25.3%.
  - NIE on arrowhead: 23.0% against 6.8%–17.8%.
  - NDE on arrowhead is in line: 13.0% against 6.1%–16.4%.
  - All are above, not below. Reported as is.
- **Control failure:** no. Corr2Cause gave 0 certificates.
- **C1 counts reportable:** yes. The positive control passed.

## 6. Exploratory, after unsealing (not in the protocol; no outcome above is changed)

These breakdowns were chosen after the results were seen, to understand the "out of line" result. They are descriptions, not tests.

- **Scripts:** `../cladder-confirm-run/explore_*.py`. They read the outputs only and import the frozen code without changing it (`python -B`).
- **Their outputs:** `*.out.txt`.

**Robust C1 by story type, all three eligible types:**

| Type and graph | Story type | Confirmatory | Development |
|---|---|---|---|
| ETT, confounding | nonsense | 115 / 209 = 55% (48.0%–61.9%) | 29 / 52 = 56% (41.3%–69.5%) |
| | other | 0 / 116 | 0 / 106 |
| NDE, arrowhead | nonsense | 50 / 234 = 21% (16.3%–27.2%) | 9 / 34 = 26% (12.9%–44.4%) |
| | other | 7 / 203 = 3% (1.4%–7.0%) | 7 / 119 = 6% (2.4%–11.7%) |
| NIE, arrowhead | nonsense | 85 / 215 = 40% (33.0%–46.4%) | 9 / 32 = 28% (13.7%–46.7%) |
| | other | 9 / 193 = 5% (2.2%–8.7%) | 8 / 116 = 7% (3.0%–13.1%) |

- **Nonsense stories make up more of the sealed files.**
  - Among eligible units: ETT 64%, NDE 54%, NIE 53%.
  - Among development items: ETT 33%, NDE 22%, NIE 22%.
  - Among all units: 66%, against 36% of development items.
  - By file, robust C1 is 0–6% of eligible units in `anticommonsense` and `commonsense`, and 12–54% in `easy`, `hard` and `noncommonsense`.
- **Within each story type, the confirmatory rates lie inside the development intervals.**
  - Development's within-type rates, applied to the confirmatory mix, predict about 264 robust-C1 units: 117 ETT, 74 NDE, 74 NIE. The run found 266: 115, 57, 94.
  - So the story mix accounts for the overall rise.
  - The split between NDE and NIE is less well predicted. The development samples there are small (32 to 34 nonsense items).
- **What this means.**
  - Robust C1 sits mainly where the hidden probabilities are drawn freely: nonsense stories, whose numbers are not tied to common sense. This was already true of ETT in development; it now holds, less sharply, for NDE and NIE too.
  - **The headline rate depends on the mix of story types.** Report it by story type next to the pooled share, rather than as one CLadder-wide number.
- **C2 by story type:**
  - Nonsense: 130 of 9,124 units (1.42%) confirmatory, against 20 of 2,433 (0.82%) in development.
  - Other: 9 of 4,729 (0.19%) against 15 of 4,410 (0.34%).
  - Impossible keys are almost all in nonsense stories: 50 of 51.
  - So the rise in C2 is partly the mix, and partly a higher rate within nonsense stories. C2 is descriptive only.
- **Combinations without direction.**
  - The 1,170 eligible units are 829 combinations of story, graph, type and numbers: 865 in section 4, less 36 whose direction was never identified.
  - Robust C1 touches 187 of them: ETT 75, NDE 42, NIE 70.
  - The protocol's unit, like development's item, counts each direction separately.

## 7. How this reads under `paper/VALIDITY-FRAMEWORK.md`

- **Robust C1 is class A:** two answers inside the task's own declared space (the stated graph, the generator's own settings), under both readings of the printed numbers. 266 confirmatory units, from 178 tables.
- **C2 is class B:** the key contradicts the task's own model read exactly. Read as CLadder's code computes, it is class A instead.
- **C3 is class A within the printing precision.** It stays secondary.
- **Reasoning Gym is class C:** 3 of 100 items. It is an illustration only.

## 8. Run details

- **Commands.** The commands of `RUN-CONFIRM.md`, one at a time:
  - each launched at idle priority with `cmd //c "start /low /b /wait ..."`, with one BLAS thread;
  - console output saved to `D:/worldparts-data/external/cladder-work/confirm-logs/`, copied to `../cladder-confirm-run/log-*.txt`.
- **Timing.** Step 4 started at 16:41:08 UTC and finished at 17:10:25 UTC (1,757 s), with no rerun (`rerun_reason` null).
- **Small differences from the written steps, none affecting any output:**
  - The folder `$C/library` was created before step 5c.
  - pytest's temporary folder `D:/worldparts-data/tmp-cladder-pytest` was deleted afterwards, as `RUN-CONFIRM.md` asks.
- **Input hashes** recorded at the start: `run-started.json`, copied to `../cladder-confirm-run/`.
- **Aggregate copies** of `outcomes.json`, `verify-all-witnesses.json` and `library/library-check.json`:
  - in `../cladder-confirm-run/`, every item-level list replaced by its length (`aggregate_copy.py`);
  - scanned afterwards for item ids, with 0 matches.

## 9. Open points for the owner

1. **Telling the CLadder authors.** The confirmatory result is new information for the maintainers, who have the development package (`cladder-checks`). A short aggregate-only note is possible; Claude can draft it. Whether and when to send it is the owner's call.
2. **The paper's wording.** Lead with the pooled share and its interval, with the story-type table next to it (section 6), and state the "out of line" result plainly.
