# CLadder checker: independent verification (2026-10-08, development data only)

**What this is.** An adversarial check of the builder's CLadder checker (commit 412fb3f). I tried to refute its flags with my own code.

**Independence.**
- The code in this folder imports none of the builder's modules.
- I re-derived the item-to-model mapping, exact enumeration, loopy belief propagation (BP), the prompt rendering, the answer rules and the support directly from the generator source (repo commit 3d2d1169).
- I read the builder's outputs only as data: its id lists (`summary.json`, `items.jsonl`) and the parameters in its witness files.

**Status.** Every number here is development evidence on `full_v1.5_default.csv`. I did not touch the sealed files.

## Terms

| Term | Meaning |
|---|---|
| BP | Loopy belief propagation. My own sum-product code stands in for pomegranate's `predict_proba`. It reproduces every stored answer value of all 6,440 Bernoulli models to 1.7e-15 (`model_level.py`). That pomegranate itself does this is still a hypothesis: it was not run |
| Generator-faithful reading | A model's prompt numbers and its answer are computed the way CLadder's code computes them, i.e. with BP |
| Exact reading | A model's prompt numbers are its true conditional probabilities, and its answer is the generator's recipe evaluated with exact enumeration. This is the builder's reading |
| Textbook reading | For arrowhead NDE/NIE only: Pearl's natural effects, computed exactly |
| Witness | A model in the generator's support that prints the identical prompt but gets the other answer |
| Rounding box | Every printed k% replaced by the interval [k − 0.5, k + 0.5] % |
| Own spec / box | Support readings: the item's own generator settings, or any value in (0, 1) |
| Parameter set | One distinct table of hidden probabilities. CLadder reuses the same tables across stories |

## Verdict per class

| Class | Checked | Confirmed (builder's exact reading) | Confirmed (generator-faithful reading) | Refuted, and why |
|---|---|---|---|---|
| C1, ETT on confounding | all 158; 10 in the sample of 40 | 29 of 29 flags; witnesses rebuilt and verified (29/29) | 29 of 29 | none |
| C1, NDE on arrowhead | all 158; 10 in the sample | 24 of 24 (own spec) | the count changes to 33 | count depends on which NDE definition grades the witness (see finding 3) |
| C1, NIE on arrowhead | all 158; 10 in the sample | 32 of 32 (own spec) | the count changes to 19 | 4 of the 10 sampled NIE flags fail under the generator's own definition |
| C1, ATE on IV | all 158; 10 in the sample | 70 of 70 (own spec), 158 of 158 (box) | **0 of 70** | none of the builder's IV witnesses prints the prompt when run through CLadder's own pipeline (see finding 1) |
| C2, label flips | all 38 (sample of 30 drawn, stratified by graph) | 38 of 38; the same 38 ids; the same 9 "impossible key" ids | n/a (C2 is a claim under the exact reading) | none; caveats on wording and counting |
| C3, rounding ties | 20 (stratified by question type) | 20 of 20 | 14 of 20 with the builder's witnesses | 6 loopy-graph items need witnesses rendered with BP (see finding 7); I found such witnesses for 4 of them (box support) |
| Literal contradictions | 10 | 10 of 10 (none relies on reading an exact zero as "no") | same | none |
| Controls (unflagged) | 15 | 15 of 15 clean | same | none |

**The sample of 40 C1 flags** (10 per question type and graph, seed 20261008):
- Under the builder's reading, all 40 are confirmed.
- Under the generator-faithful reading, 26 are confirmed (all 10 ETT, all 10 NDE, 6 of 10 NIE, 0 of 10 IV).
- Source: `stage_checks.py`, `c1_sample40_verdicts` in `verify-summary.json`.

## Findings, most important first

### 1. The IV ATE flags do not survive CLadder's own rendering

**What the prompt really prints.** On the IV graph, CLadder computes the printed "probability of Y given V2" with BP. BP treats the hidden confounder V1 and the treatment X as independent. The printed number is therefore not the true conditional. It equals P(Y | do(X=0)) + ATE × P(X=1 | V2).

**The consequence.** The Wald ratio of the printed numbers is then exactly the ATE, which is the answer key. CLadder's own worked-solution formula is right, up to rounding.

**Checks** (`stage_checks.py`, `checks.json`, `c1_tallies`):
- The identity holds in 158 of 158 IV ATE items (error below 1e-12).
- My mapping matches every IV prompt with BP rendering. Exact rendering fails in 72 of 158.
- **The builder's witnesses are valid only under the exact reading.** Its 70 own-spec witnesses (and 158 box witnesses) all print the prompt under exact rendering, lie in the support and carry the other label; I re-verified each one.
- **Under BP, none of them prints the prompt.** Run through BP, they would print numbers 2 to 26 percentage points away from the prompt (`extra.json`).
  - Example, item 1613: the prompt shows 52 % for P(Y | V2=0). CLadder's code, run on the builder's witness, would print 44 %.
- **What remains under the generator-faithful reading is rounding.** In 14 of 158 IV items (box support), the other label is reachable within the rounding box, with explicit, verified witnesses. These are rounding ties (C3), not C1.

**What this means.** "IV ATE needs a number the prompt never shows" is true only if the prompt is read as stating true conditional probabilities. Under that reading, the hidden model itself contradicts its own prompt in 72 of 158 items.

### 2. Which question types are "not identified" depends on the reading

`stage_checks.py` checks every identification formula on every mapped item (`identification` in `verify-summary.json`).

**Under the exact reading,** the builder's four types are the right set:
- ETT on confounding;
- NDE and NIE on arrowhead;
- ATE on IV.
- Explaining-away is identified in sign only. All other pairs match a formula in the shown numbers to 6e-16.

**Under the generator-faithful reading,** the set changes:
- **ATE on IV is identified,** to 4.4e-15.
- **The marginal question on all 7 loopy graphs is not identified.** CLadder's BP P(Y) differs from the law of total probability of its own printed numbers by up to 0.143.
  - The other label is reachable for 148 of 158 confounding items and 81 of 158 mediation items (box support, prompt numbers held fixed; `marginal_gen.py`).
  - Explicit witnesses verified for 7 of 8 sampled confounding items (`marginal_gen_witness.py`).
- **The two readings move defects between C1 and C2.**
  - Under the exact reading, these marginal errors are C2: 23 flips, 9 impossible keys.
  - Under the generator-faithful reading, they are C1.

### 3. Arrowhead NDE/NIE counts depend on which definition grades the witness

The key is CLadder's NDE/NIE computed with BP. The builder grades witnesses with the same recipe computed exactly, which is a third quantity. I computed an exact linear-programme range under each definition (`stage_checks.py`, `c1_tallies`).

| Own spec (box) | Generator, BP | Generator recipe, exact (builder) | Textbook, exact | All three agree |
|---|---|---|---|---|
| NDE | 33 (57) | 24 (44) | 24 (43) | 18 (36) |
| NIE | 19 (34) | 32 (63) | 28 (48) | 19 (34) |

**Overlap with C2.** 14 of the builder's 56 own-spec arrowhead flags (4 NDE, 10 NIE) are items whose own hidden model already gets the other label under exact computation. These are the C2 flips 2461, 13292, 13317, 21105, 22823, 23283, 24996, 25041, 25862, 25888, 26316, 27221, 29417 and 29446.
- In all 14, both labels are also reachable under the exact reading, so they stay C1 under a consistent exact reading.
- But `run_dev.py` counts C1 as "a witness whose exact label differs from the key's BP label". That mixes the two readings.

### 4. "147 of 155 flip clearly across zero" overstates the metric

**What the builder's metric counts.** Items whose reachable range extends beyond both −0.005 and +0.005 (`extra.json`): 29 + 19 + 29 + 70 = 147. I reproduce this.

**A stricter count.** Require instead that the other label be reached on the opposite side of zero from the released model's value. Then the count is 29 + 14 + 20 + 70 = 133.

### 5. Item counts overstate independent evidence

**Why.** CLadder reuses each hidden probability table across stories (6,440 Bernoulli models, only 4,220 distinct tables). Most questions are also asked in both polarities. Example: items 4218 and 14610 have different stories but the same table and the same numbers.

**Distinct tables behind each flag list** (`extra.json`):

| Flag list | Items | Distinct tables |
|---|---|---|
| C1, own spec | 155 | 136 |
| C1, box | 294 | 244 |
| C2 flips | 38 | 33 |
| Impossible keys | 9 | 8 |
| C3 certified | 383 | 298 |
| Literal contradictions | 90 | 74 |

### 6. CLadder's own worked formula usually lands on its key

Take the estimand formula CLadder prints in each worked solution and evaluate it on the shown quantities. It gives the key's label for 133 of the 155 own-spec C1 items (`worked_formula.py`):
- ETT: 25 of 29;
- NDE: 17 of 24;
- NIE: 28 of 32;
- IV, on exact conditionals: 63 of 70.

So in most C1 items, a solver who follows CLadder's intended recipe gets the "right" answer by luck of typical parameters. Only 22 C1 items have CLadder's own formula disagreeing with its own key. This matters for the "insufficient information" objection.

### 7. C2 holds up; its counts depend only on the generator's own cut

**Independent recount** (`stage_pop.py`, `pop.json`):
- 38 flips, the identical id list;
- the same 9 impossible-key ids;
- 11 clear flips, as the builder reports;
- value differences: 1,738 items above 1e-9; 472 above 0.005, against the builder's 473. The one extra (item 3820) is a two-candidate item where the builder kept one model by tie-break.

**Tolerances.**
- No count depends on a tolerance we chose. The closest any flip value comes to a label boundary is 1.4e-4.
- The count does move with the generator's own near-zero cut: 42, 41, 39, 38 and 35 flips at cuts 0, 0.001, 0.0025, 0.005 and 0.01.
- The 9 impossible-key items use exact rounding boxes. The tightest margin is 0.00075, for items 4218 and 14610.

**Model level** (`model_level.py`): reproduced exactly.
- P(Y=1) is off on all 7 loopy graphs: maximum 0.234 (confounding); 78 to 305 models per graph off by more than 0.005.
- Arrowhead effects are off by up to 0.206.

### 8. C3 ties hold under the exact reading; loopy-graph witnesses need BP rendering

- All 20 sampled ties are confirmed with the builder's witnesses under the exact reading (`stage_checks.py`, `c3_sample20`).
- **Six fail under the generator-faithful reading:**
  - 2390, 7150, 7318 and 21517 (arrowhead ATE/ETT): a witness does not print the prompt under BP.
  - 3809 and 15135 (loopy-graph marginals): a witness's BP label differs from its exact label.
- **Simple BP-faithful witnesses exist for the 4 arrowhead items** under box support: make Y depend on X only (`c3_gen_witness.py`). Under own spec, only 21517 got one, so 3 stay open.
- Item 1121 reproduces exactly: key 0.00577, box [−0.01, 0.01], "no" witness at −0.0099998.

### 9. Mapping agrees

- My mapping finds candidates for all 6,952 numeric items.
- 70 items have two label-equivalent models. The printed 2-decimal value settles 37 of them. The remaining 33 are exactly the builder's ambiguous list (`extra.json`).
- For every flagged item, our candidate sets are identical.

### 10. Diamondcut deterministic items (spot check only)

- The source confirms the mismatch: deterministic.py:220-229 puts the negation on X in the sentence and on V3 in the tables.
- I read items 9570 and 9584 by hand. Under the "A causes B means B = A" reading, both labels contradict the sentence.
- I did not recount the 37.

## Hand reading (raw prompt text, `print_items.py`)

**C1.**
- **20875 (ETT, confounding).** The prompt shows four P(Y | V1, X) values (70, 8, 38, 100 %) and P(V1) = 27 %. Nothing about P(X | V1).
  - The worked solution writes the P(V1)-weighted sum, which by hand is −0.29, but prints −0.33.
- **21811 (ETT, confounding).** The same pattern; the stratum differences are −0.30 and +0.18, so both labels are possible.
- **1613 (IV).** The prompt shows 52, 50, 22 and 49 %; the Wald ratio is −0.074, so "no".
- **2461 (NDE, arrowhead).** The prompt shows P(Y | X, V3), P(V3 | X, V2) and P(V2) = 96 %, even though the background says V2 is unobserved.
- **2569 (NIE, arrowhead).** The worked solution prints "0.00 = 0".

**C2.**
- **23996.** By hand, 0.52 × 0.58 + 0.48 × 0.23 = 0.41; the key answers that Y is more likely, and the worked solution prints "0.50".
- **22290.** By hand 0.62; the key says no.
- **1377.** By hand 0.502, within rounding of 0.5. A weak flip.
- **25041.** NDE, arrowhead: the BP key is +0.055, the exact value −0.034.
- **26793.** ETT, arrowhead: the prompt shows 36 % and 38 %, so the key is consistent with the prompt. Only the hidden model disagrees.

**C3.**
- **1121.** The prompt shows 67 % and 67 %.
- **6029.** 55 % and 55 %. The question itself is garbled: it asks vaccinated people about having been vaccinated.
- **7519.** 1 % and 1 %.
- **3809.** By hand 0.5034.
- **26012.** P(X) = 1 %, so P(Y | X=1) can be anywhere from 0.33 to 1.

**Literal contradictions.**
- **1888.** By hand 0.497.
- **7605.** P(X) = 3 %, the literal value is +0.048, and the worked solution prints −0.14.
- **11627.** 49 % against 50 %.
- **19366.** By hand −0.004.
- **25570.** By hand +0.22, while the worked solution prints −0.14.
- These are rounding effects, magnified when P(X) is tiny.

**Controls** (1676, 3123, 7733, 17025, 24508): all match the key by hand.

## Required fixes for the builder's code and docs (most important first)

1. **Fix one reading and use it for both the prompt and the answer, in every class; state it in H3.**
   - **Where the code mixes them today:**
     - `witness.verify` and `shown.render` render witnesses by exact enumeration, while the mapping and keys use BP.
     - `run_dev.py` counts C1 as an exact-computed witness label against a BP key.
   - **What to report:** C1 under both readings, at minimum. In each, compare a witness with the released model under the same computation.
2. **ATE on IV:**
   - drop it from C1 under the generator-faithful reading, or label it "C1 under the exact reading only";
   - add the Wald identity to BUILD-NOTES;
   - say that the builder's witnesses would print different numbers (by 2 to 26 points) if run through CLadder's own code;
   - under the generator-faithful reading, add the 14 IV rounding ties (box support) to C3.
3. **Marginal on loopy graphs:**
   - say that under the generator-faithful reading it is a C1 type (148 of 158 confounding and 81 of 158 mediation items, box support);
   - say that the 23 marginal flips and 9 impossible keys are C2 only under the exact reading.
4. **Arrowhead NDE/NIE:**
   - report counts under all three definitions (own spec: generator BP 33/19, generator recipe exact 24/32, textbook 24/28) and the robust intersection (18 + 19 = 37);
   - list the 14 items that are both C1 and C2.
5. **Reword "147 flip clearly across zero"** to "both labels reachable beyond ±0.005". Under the stricter opposite-side-of-zero definition the count is 133.
6. **Report distinct hidden tables next to item counts** (C1 155 → 136, C2 38 → 33, impossible keys 9 → 8, C3 383 → 298, literal 90 → 74), and note polarity pairs.
7. **C3 on loopy graphs:**
   - certify with BP-rendered witnesses, or limit the claim to the exact reading;
   - 3 arrowhead ties still lack an own-spec witness under the generator-faithful reading.
8. **Add CLadder's own formula agreement** (133 of 155 C1 items) next to C1. It is the honest answer to the "insufficient information" and "nitpicking" objections.
9. **C2 docs:**
   - give the cut-sensitivity row (42/41/39/38/35);
   - say the impossible-key claim reads the prompt as true probabilities (it is vacuous under the generator-faithful reading).

**Under every reading I tried, a robust core remains** (own spec):
- 29 ETT-confounding items;
- 37 arrowhead NDE/NIE items;
- 9 items whose key contradicts the prompt read as true probabilities;
- these 9 are the easiest to explain to an ML reader.

## Provenance

Every number above comes from these scripts:

| Script | What it does | Output (D:/worldparts-data/external/cladder-work/verify/) | Time |
|---|---|---|---|
| `vcore.py` | Model, exact enumeration, BP, generator recipes, answer rules, rendering, parsing, support | (library) | n/a |
| `vchecks.py` | Identification formulas, rounding boxes, the ETT range, the arrowhead linear programme under three definitions, the IV generator-faithful check, full witness verification | (library) | n/a |
| `stage_map.py` | Maps all 6,952 numeric items and recomputes their values | `items_v.jsonl` | 104 s |
| `stage_pop.py` | Population C2 recount, rendering failures, tolerance and cut sensitivity | `pop.json` | seconds |
| `stage_checks.py` | C1 (all 632), C2 (38), C3 (20), literal (10), controls (15) | `checks.json`, plus `verify/verify-summary.json` | 75 s |
| `stage_extra.py` | Mapping agreement, distinct tables, metric definitions, IV witness deviations | `extra.json` | seconds |
| `model_level.py` | All 6,440 models: stored values against exact and BP | `model_level_v.json` | about 2 min |
| `marginal_gen.py`, `marginal_gen_witness.py` | Marginal question under the generator-faithful reading | `marginal_gen.json`, `marginal_gen_witness.json` | seconds to 1 min |
| `c3_gen_witness.py` | BP-faithful witnesses for 4 arrowhead ties | `c3_gen_witness.json` | seconds |
| `worked_formula.py` | CLadder's own formula against its key, for the C1 types | `worked_formula.json` | seconds |
| `print_items.py` | Raw prompt text for hand reading | console | seconds |

Copies of the small outputs are in `verify/out/`. Every run used one process with OMP/OPENBLAS/MKL threads set to 1.

**How to run** (from `opsbench/external/cladder/verify/`, with the h1 venv):

```
python stage_map.py && python stage_pop.py && python stage_checks.py && python stage_extra.py
python model_level.py; python marginal_gen.py; python marginal_gen_witness.py
python c3_gen_witness.py; python worked_formula.py
python check_all_witnesses.py
```

## Re-run on the final outputs (after the builder's fixes, 2026-10-08)

**What was run.**
- **Every script above**, unchanged, on the final development run of the fixed checker. Logs: `D:/worldparts-data/external/cladder-work/verify/rerun-final.log` and `rerun-final2.log`. The small copies in `out/` are refreshed.
- **One new script:** `check_all_witnesses.py`. It re-checks every witness file the checker wrote, using this folder's code only, under each file's declared reading.

**Results.**
- **Witness files:** all 7,198 pass, with 0 failures: 2,530 under the exact reading, 3,893 under the generator-faithful reading and 775 under the textbook definition (`out/all_witnesses.json`).
- **C2:** the same 38 flips and the same 9 impossible keys. 11 flips are clear, and the cut row is unchanged at 42 / 41 / 39 / 38 / 35 (`out/pop.json`, `verify-summary.json`).
- **C1 counts:** no disagreements with the checker's lists (`c1_disagreements_with_builder` is empty).
  - The arrowhead counts under the three definitions are unchanged.
  - The stricter metric gives 29 / 14 / 20 / 70 = 133, which the checker now also reports.
- **Distinct tables** are unchanged (`out/extra.json`). The checker's own count now matches: 136, 244, 33, 8, 298 and 74.
- **The fixes, checked against this folder's findings:**
  - Every IV witness is now labelled exact-reading only.
  - The four arrowhead rounding ties (2390, 7150, 7318, 21517) now have generator-faithful witnesses with own-spec support. This folder's code accepts all of them.
  - The marginal question under the generator-faithful reading is now counted by the checker on all 7 loopy graphs. On confounding and mediation its lists (138 and 79, box) are subsets of `marginal_gen.json` (148 and 81).

Addendum (2026-10-08): pomegranate 0.14.8 has since been run; it reproduces every stored value bit for bit (`../BUILD-NOTES.md`, D12).
