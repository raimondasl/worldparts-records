# H3 pre-registration: the CLadder section (DRAFT, 2026-10-08)

**Status: draft for the owner. Not frozen.** Nothing in the sealed confirmatory files has been read except names, sizes, hashes, header rows, row counts and the count-only deduplication results in section 4. Development numbers appear only as predictions. Disclosure to the CLadder maintainers comes before anything public (DISCLOSURE-draft.md).

## 1. What this section tests

**The claim.** In CLadder, some graded answers cannot be worked out from what the model is shown. "Worked out" has a precise meaning (section 5): two hidden worlds that print the same prompt but get different answers, or an answer key that no world could produce if the printed numbers are read as its true probabilities, rounded.

**What it does not test.** Whether benchmark validators that read hidden generator state are common. CLadder v1.5 has no such validator, so this section says nothing about it; that question belongs to the separate design survey (E5(a)).

**Why CLadder.** It is public, independent of us and fully mechanical: no simulator, no noise, no model runs. Its authors released the hidden parameters of every item, which is what makes item-level checks possible.

## 2. Pins

| What | Pin |
|---|---|
| Generator code | github.com/causalNLP/cladder, commit `3d2d1169b4b939a09048a6a75956c8972a93cc38` |
| Dataset | Hugging Face `causal-nlp/CLadder`, revision `18d684e444ed07cc57ae0f3a91ee983a79b8119a` |
| Development file `full_v1.5_default.csv` | sha256 `d9f74e43dcd7a3a98eae35d5ec462b434162d3625402a9f595163c7d2a030676` |
| `data/cladder-v1-meta-models.json` (hidden parameters) | sha256 `f288ed9046a1ef5e39c0dbf6b971b8a3a485887130b7831dc5da4fe2af5d64b5` |
| `data/cladder-v1-questions.json` | sha256 `59ecdc5ac2a6b4583b798b1aaf7bab3744316762769325adea69317ac1b4ae40` |
| Sealed folder `confirm-sealed/SHA256SUMS` (the file itself) | sha256 `1d1abbcc72e70defc4be47d0332719aa905e270014c086d56025581b527c5267` |
| Python | `D:/worldparts-data/h1/mech/src/.venv`: Python 3.12.13, numpy 2.5.3, scipy 1.18.1, pandas 3.0.6, pytest 9.1.1 |
| Library check | `D:/worldparts-data/external/cladder-pomegranate/.venv`: Python 3.9.25, pomegranate 0.14.8 (the version CLadder pins), numpy 1.26.4. Runs CLadder's own code from the repository at the commit above |
| Control: Corr2Cause | Hugging Face `causal-nlp/corr2cause`, revision `42ba12c769e11ff6427c9f52d7db58e3f9bf3e53`; `test.csv` and `dev.csv` (sha256 in `D:/worldparts-data/external/corr2cause/SHA256SUMS`) |
| Descriptive measurement (decision 7): Reasoning Gym | github.com/open-thought/reasoning-gym, commit `49b07130b3fcd12f2d064bba7c43869543a0e7e7` |
| Exact package lists | `mechanism/requirements-frozen.txt` (a copy of the one in `D:/worldparts-data/external/cladder-pomegranate/`) and `requirements-checker.txt` (pip freeze of the checker environment), both committed, so that a stranger can rebuild both environments |

**The sealed files, as listed in SHA256SUMS:**

| File | sha256 | Rows (header excluded) |
|---|---|---|
| cladder-v1-prompts.json | `0b4052af3702679f3b6ca82e779dd02590ac29f8312323dd59d137e58ed31a71` | 10,112 records |
| full_v1.csv | `8e37f6e288e83428ecc51ab3c16714bd6fb07b22c1acfe8f8742e04a29f07eb1` | 10,112 |
| test-anticommonsense-v1.5.csv | `52b13db2edadcd44f4cb4bd617b707f010370601c77bc999bb0996f0cd8055f8` | 10,392 |
| test-balanced-v1.5.csv | `7ffcef6b2d14b172c1026addbf7c71bdd2a40b0a01f0974893a63c1a8a2d30b6` | 10,112 |
| test-commonsense-v1.5.csv | `e116405f1fd77b5e81e9e71ee0aec810bad478e7c6cde8bfecb816cdab118db8` | 10,392 |
| test-easy-v1.5.csv | `06f763ff33fb57a9333e4569a6511a958a561637d702fffa37487155170d7ba1` | 10,560 |
| test-hard-v1.5.csv | `be6c50212b5570c02b2074faf2cba320600a0ef7373dbbad81d89d1e4453079b` | 10,556 |
| test-noncommonsense-v1.5.csv | `43dfaf960408fae2ae2762c5b0a23f343619093ecba0f04eff7b35952e42c02e` | 10,240 |

Row counts are from `sealed_counts.py` (output `sealed-counts.json`).

**Scripts.** Before the confirmatory run, the owner freezes a commit of `opsbench/external/cladder/` (including `verify/`), and the git object id of every `.py` file in it is written to `FREEZE-HASHES.txt` and committed. The confirmatory script refuses to run if the object id of any file (`git hash-object`) differs. Command, from that folder: `git ls-tree -r <frozen commit> . | grep '\.py$' > FREEZE-HASHES.txt`. Git object ids do not depend on line-ending conversion; two of the `.py` files have Windows line endings.

## 3. Development and confirmatory data

**Development (already inspected; no confirmatory claim may rest on it):**
- `full_v1.5_default.csv`, all 10,112 items;
- `cladder-v1-meta-models.json`: the hidden parameters of all 7,064 released models;
- `cladder-v1-questions.json`.

**Confirmatory (sealed):** five of the six `test-*-v1.5.csv` files: anticommonsense, commonsense, easy, hard and noncommonsense. `test-balanced-v1.5.csv`, `full_v1.csv` and `cladder-v1-prompts.json` turned out to hold the development items in another format (section 4) and are excluded.

**A known leak, stated in advance.** The hidden parameters of every model are already in development hands, and every model's stored answer values have been compared with exact computation (model-level C2). Model-level findings are therefore not confirmatory. For C2 even the item level is fixed already: the mechanism job computed the C2 label of every possible question of every released model (`mechanism/results.json`, `model_level_label_flips`: 397 flips among 77,520 possible questions, counting every model, question type, treated variant and direction). That table leaves out only the explaining-away questions, which sit on the loop-free collision graph, where C2 is zero. What stays confirmatory is C1 and C3 on items not used in development, judged by code frozen before unsealing. To keep it that way, no C1 or C3 search is run on any (model, question) pair outside the development items before the freeze.

**The cause of C2 is no longer a hypothesis.** CLadder's own code, run with the library version it pins, reproduces all 60,880 stored model values and all 7,272 stored question values bit for bit (BUILD-NOTES.md, D12; `mechanism/scripts/10_keys_lib.py`, `09_prompt_numbers_lib.py`, `lib_prompt_check.py`). Those runs used only released models, development items and development witnesses; no sealed file. Because they cover every released model and question type, they also cover the printed numbers of any confirmatory item that maps to a released model.

## 4. Deduplication and the question's direction, fixed in advance

**What the count-only runs showed.** Count-only scripts have run on the sealed files four times: `sealed_counts.py` once (by the builder), then three versions of `sealed_dedup.py` on 2026-10-08 (run 2's version is kept as `sealed_dedup_run2.py`). Each printed counts only. The first two `sealed_dedup.py` runs used keys that the sealed formatting defeated, as recorded in its docstring; their outputs are kept as `sealed-dedup-counts-run1.json` and `-run2.json`. The third run (`sealed-dedup-counts.json`) gives:
- **Duplicates of development data (all three files excluded):**
  - `full_v1.csv` and `cladder-v1-prompts.json`: 10,112 of 10,112 prompts each equal a development prompt once case and spacing are normalised;
  - `test-balanced-v1.5.csv`: all 10,112 rows share an id with a development item, print the same percentages, and have text contained in that item's text.
- **The v1.5 test prompts appear to lack the question.** In all six test files, no prompt contains a "?" or any question direction phrase ("increase the chance of", "more likely than", and so on), and every prompt ends with a period. In `test-balanced`, the development question is never contained in the sealed text, although the rest is. This rests on counts only.
- **New items:** the five other test files (anticommonsense, commonsense, easy, hard, noncommonsense) hold **9,850** numeric combinations of story, graph, question type and printed percentages that do not occur in the development file. All 9,850 map to a released hidden model. Of these:
  - ETT on confounding: 229;
  - NDE on arrowhead: 323;
  - NIE on arrowhead: 313;
  - ATE on IV: 285;
  - "more likely than not?" on the seven graphs with loops: 1,559.

**The deduplication rule** (`sealed_dedup.py`, run 3). A sealed item is a duplicate of development data if any of these hold:
1. its prompt, with spacing collapsed, the fixed opening sentence removed, lower-cased and stripped of everything except letters and digits, equals a development prompt treated the same way;
2. it has the same id as a development item and either text (as in 1) contains the other;
3. for numeric types: its story, graph, question type and printed percentages, in order, equal a development item's. This rule is needed because the direction word cannot be read from the sealed prompts.

**Seen numbers.** Rule 3 keys on the story, so it does not remove everything development has already settled. Units that differ from a development item only in the story (same graph, question type, printed percentages and support) have a C1 and C3 status already fixed by development. They are kept, flagged as "seen numbers", and every primary count is also reported without them.

**The confirmatory unit.** One unit is one combination of story, graph, question type, printed percentages and recovered direction (below). A unit that appears in several files counts once.

**Recovering the question's direction** (needed because the prompts lack the question). For each numeric item:
1. Find its released hidden model(s) by the development mapping: same story and graph, and the model's generator-faithful rendering prints the item's percentages.
2. For each direction (for example "increase" and "decrease"), apply CLadder's answer rule to the generator-faithful value.
3. The item's direction is the one whose answer equals the item's key.
4. If both directions, or neither, give the key, or the candidate models disagree, the item is "direction not identified". This happens, for example, when the effect lies inside the 0.005 zone, where both directions answer "no". Such items are counted and reported, but not classified.

In development, this rule would leave 109 of the 6,952 numeric items unclassified, including 4 of the 66 robust-C1 items, 3 of the 38 C2 flips (13292, 21105, 24996) and 66 of the 340 C3 ties. Every class count is therefore a lower bound. On the other 6,843 items the rule recovers the printed direction every time (`predictions.py`, block `direction_recovery` of `dev-predictions.json`; `tests/test_direction.py`).

By construction, the generator-faithful answer then equals the key. C2 (exact versus key) keeps its meaning.

**Consequence, fixed by rule.** Each outcome is reported as a **prevalence**, with exact 95% intervals, if at least 1,000 units of its eligible types remain after deduplication with a recovered direction and a mapped hidden model. Otherwise that outcome is reported as **certificates**: verified individual cases, each listed.
- Eligible types for robust C1: ETT on confounding, and NDE and NIE on arrowhead. The count-only run gives 865 candidate combinations of these types (229 + 323 + 313) before direction recovery, so certificates are likely.
- Eligible types for C2 and C3: all numeric types. The count-only run gives 9,850 candidate combinations before direction recovery, so a prevalence is likely.

The decision is made by the rule on the confirmatory counts, not on these expectations.

## 5. Definitions a stranger can apply

| Term | Definition |
|---|---|
| Item | One CLadder question: a prompt and a yes/no key |
| Printed numbers | The whole percentages in the prompt, in order. Python's `format(x, '.0%')` turns a probability x into the printed text |
| Hidden model | A small network of yes/no variables, each with a table of probabilities given its parents. The released hidden model of an item is the one in `cladder-v1-meta-models.json` with the same story and graph whose generator-faithful rendering (as CLadder's code computes it) prints the item's numbers; if several do, an item is classified only if all of them agree |
| Answer rule | CLadder's own code that turns the quantity asked about into yes or no. For most types an effect smaller than 0.005 in size counts as "no" (the "cut"); the code lines are listed in BUILD-NOTES.md, D3 |
| Exact reading | A model prints its true conditional probabilities, and its answer is CLadder's own definition of the quantity, computed exactly (adding up all joint states) |
| Generator-faithful reading | A model prints, and is graded on, what CLadder's own code computes. That code uses an approximate method (loopy belief propagation, BP) for every marginal and conditional probability; the correlation question's joint probabilities are exact. We use our replica of it (`bp.py`), which reproduces every stored answer value of the 6,440 released numeric models to within 1e-12 (`tests/test_readings.py`). It is confirmed against CLadder's own code run with the pinned library: the same whole percentages for every released model and question type (29,400 combinations), and the library accepts all 3,893 development witnesses of this reading (`lib_prompt_check.py`; `tests/test_library.py`) |
| Definition | Which effect is graded: CLadder's own recipe (default) or the textbook natural effect. They differ only for NDE and NIE on the arrowhead graph |
| Support, own settings | The parameter values CLadder's builder could have drawn for this very item (its "spec"), as derived in `support.py` |
| Support, any value | Every probability anywhere strictly between 0 and 1 |
| Witness | A complete hidden model, inside the support, that prints exactly the item's numbers under a reading and gets a stated answer under the same reading |

**Classes.**

- **C1, the answer needs a number that is never shown.** Under one reading and one support, there are two witnesses, one answering yes and one answering no. One of them may be the released model, if it prints the prompt under that reading.
- **Robust C1.** C1 under the exact reading **and** under the generator-faithful reading, with own-settings support; for NDE and NIE on arrowhead, also under the textbook definition.
- **C2, the key disagrees with the released hidden model.** Under the exact reading, the released model's answer differs from the key.
- **C2, impossible key** (the strongest form). In addition, no model with any probabilities whose true values round to the printed numbers can give the key's answer. For identified question types this is checked by interval arithmetic over the identifying formula; it reads the prompt as true probabilities.
- **C3, rounding tie.** For question types that are identified (the answer is a fixed function of the printed quantities), both answers are reached by witnesses in the own-settings support, because the printed percentages are rounded. Counted per reading; "C3 under both readings" is the headline.
- **Literal contradiction** (reported, not an outcome). The identifying formula evaluated at the printed numbers taken as exact gives the other answer.

**Why these choices.**
- **Readings.** Both readings are kept. Confirming what CLadder's code computed settles the cause of C2; it does not settle which reading a solver should assume, so neither reading is dropped. Two counts change with the reading. ATE on IV is C1 only under the exact reading. The "more likely than not?" question on graphs with loops is C1 only under the generator-faithful reading. The primary C1 outcome therefore counts only items flagged under both readings, so that no choice of reading drives it. C2 is defined under the exact reading, because under the generator-faithful reading the key agrees with its own world by construction.
- **Supports.** Each claim is tested in the range that makes it hardest to establish. "A witness exists" (C1, C3) uses the item's own settings, the narrowest range: every such witness is a world the generator itself could have drawn for that item. "No world gives the key's answer" (impossible key) uses any values, the widest range. Any-value C1 counts are reported as a sensitivity reading.

## 6. How a witness is verified

A witness counts only if it passes these checks from scratch (1 to 3 are `witness.verify`):
1. it lies inside the stated support (with a margin of 1e-9);
2. recomputed under the stated reading (with the BP replica itself, never the fast closed form used in searches) and formatted with `'.0%'`, it prints exactly the item's numbers, and substituting them into the prompt text gives the identical prompt;
3. its value under the stated reading and definition, put through CLadder's answer rule, gives the stated answer;
4. Required (owner decision 6). Under the generator-faithful reading, CLadder's own code run with the pinned library also prints the item's numbers for the witness model, and its answer value gives the stated answer (`mechanism/scripts/12_witnesses_lib.py`, compared by `lib_prompt_check.py`). The same is required of exact-reading witnesses of (type, graph) pairs that the reading does not change, because they stand for both readings. In development this held for all 3,893 generator-faithful witnesses and all 1,089 such exact witnesses.

Every witness is written to a file and must re-verify from the file alone (`tests/test_witnesses.py`). The independent verifier's code (`verify/check_all_witnesses.py`, which imports none of the checker's modules) must accept every witness file as well. A witness that any of these checks rejects does not count. `12_witnesses_lib.py` and `lib_prompt_check.py` currently read the development folders; pointing them at the confirmatory output is part of step 1 of section 10.

## 7. Outcomes

All on the deduplicated confirmatory items, numeric question types only.

**Primary outcome (the only one; owner decision 1): robust C1.** The number of items with a verified robust-C1 certificate, by question type and graph, with the number of distinct hidden tables behind them. If prevalence is reported (section 4), also the share among units of the eligible types (defined in section 4), with an exact (Clopper-Pearson) 95% interval.

**Descriptive, not confirmatory: C2.** The number of items whose key disagrees with the released hidden model under the exact reading, and of those, the number with an impossible key. Requires the released model and the question's direction to be found (section 4); items without them are counted as "not checkable", not as clean. This count follows from the mapping alone, because every possible question's C2 label is already known (section 3). It is reported as a description of the sealed files and a check of the frozen pipeline, not as confirmatory evidence.

**Secondary: C3.** The number of rounding ties certified under both readings.

**Reported next to every outcome, with no extra claims:**
- the same counts under each reading alone (exact only, generator-faithful only), and with any-value support;
- for C2, the count at the cuts 0, 0.001, 0.0025, 0.005 and 0.01 (CLadder's own cut is 0.005);
- how many C1 items CLadder's own worked-solution formula, applied to the printed numbers, gets "right" by luck;
- distinct hidden tables next to every item count.

**Predictions from development** (shares of the development items whose direction the section 4 rule recovers, recomputed with that rule: 6,843 of the 6,952 numeric items; exact 95% intervals; `predictions.py`, block `direction_recovered` of `dev-predictions.json`; not evidence). The last column gives the share among all development items, for reference (top-level keys of the same file).

| Outcome | Development share, direction recovered | 95% interval | All items, for reference |
|---|---|---|---|
| Robust C1, ETT on confounding | 29 / 158 = 18% | 13%–25% | 29 / 158 |
| Robust C1, NDE on arrowhead | 16 / 153 = 10% | 6%–16% | 18 / 158 |
| Robust C1, NIE on arrowhead | 17 / 148 = 11% | 7%–18% | 19 / 158 |
| Robust C1, all three types | 62 / 459 = 14% | 11%–17% | 66 / 474 |
| C2 flips, all numeric items | 35 / 6,843 = 0.51% | 0.36%–0.71% | 38 / 6,952 |
| C2 impossible keys, all numeric items | 9 / 6,843 = 0.13% | 0.06%–0.25% | 9 / 6,952 |
| C3 under both readings, all numeric items | 274 / 6,843 = 4.0% | 3.6%–4.5% | 340 / 6,952 |

**The ETT finding depends on story type.** In development, all 29 ETT items come from the "nonsense" stories, whose hidden probabilities are drawn freely: 29 of 52 there (56%), against 0 of 106 elsewhere. The direction rule identifies all 158 ETT items on confounding, so these counts do not change. The confirmatory files mix story types differently, so ETT counts are also reported by story type (nonsense or not, read from the story id).

## 8. Controls

**Internal negative controls (run on the confirmatory items):**
- Graphs without loops (chain, fork, collision): C2 must be zero, because approximate and exact inference agree there. Development: 0 flips among 1,738 numeric loop-free items, 1,715 of them with a recovered direction (`dev-predictions.json`).
- Identified question types cannot be C1 by construction; `tests/test_identification.py` must pass on the frozen code.

**Internal positive control.** Under each reading, every non-identified (type, graph) pair must produce two models with identical printed numbers and different answers on random parameters (`tests/test_identification.py`, null-space construction). If this test fails, the C1 machinery is broken and no C1 count is reported.

**External negative control** (approved, owner decision 3; run with the same frozen criterion):
- **Corr2Cause** (same domain; pinned in section 2). Its labels are derived from what the solver sees: a formal rule on the stated correlations. Expected: no certificates. A certificate here can only come from a fault in the code. ZebraLogic is not used.

**External descriptive measurement** (owner decision 7, 2026-10-12; replaces this section's earlier text):
- **Reasoning Gym `number_sequence`** (repo commit `49b07130b3fcd12f2d064bba7c43869543a0e7e7`), on its own published evaluation sets. It was first planned as a control expected to be "not invalid", because the official answer was the most likely continuation under the generator's own rule probabilities. That reasoning was wrong.
  - Those probabilities are hidden from the solver, who is not told the rule. Using them to call an alternative "far-fetched" would use exactly the hidden information this study argues a validity check must not use.
  - "The simplest rule" does not rescue it either. Simplicity depends on which operations count as basic: "distance from 2, mirrored at 0" continues "2, 1, 0, 1" with 2 (official: 0), and a mirror at 0 continues "4, 2, 1, 0" with 1 (official: 0). Both are as natural as the official rules.
  - The task ("complete the sequence") declares no space of rules. So whether an item is determined rests on an unstated preference: it is underspecified (`paper/VALIDITY-FRAMEWORK.md`, class C), not a proven defect.
  - Its certificates, two rules of the generator's own grammar that fit the shown terms but give different next terms, are counted and reported as an illustration of class C. They are never a control failure.
- **What a CLadder certificate rests on** is the task's own declared space, not a probability or a notion of simplicity: models with the stated graph, within the generator's own settings (own-settings support).
  - That restriction uses generator-side information only in the cautious direction. If two answers exist inside the generator's narrow settings, they exist in any wider range of values, as long as the printed numbers are read the same way; the robust core holds under both readings (`paper/VALIDITY-FRAMEWORK.md`, §6).
  - So a robust C1 certificate is a defect of class A: the task contradicts its own declaration.
- **No severity threshold.** The severity number proposed in `paper/PLAN-MID-NOVEMBER-2026-10-09.md` (§4 item 8, and the "best accuracy of a solver who knows the generator") is dropped, for the same reason.

## 9. What counts as a null result

- **CLadder null:** no robust-C1 certificate among the checkable confirmatory items. We would report that the development finding did not replicate on new items, whatever the C2 description shows. Because every C2 label is already known (section 3), a C2 count that differs from the labels that the mechanism job's model-level values (`D:/worldparts-data/external/cladder-work/mechanism/out/values.jsonl`) give for the mapped questions points to a fault in the frozen pipeline, not to a finding.
- **Mixed result:** robust C1 is zero while the C2 description is not, or the reverse. Both are reported; the zero is not explained away.
- **Out of line:** if a primary count falls outside the 95% interval around the development prediction, we report it as such, without re-tuning.
- **Control failure:** if the external negative control (Corr2Cause) yields a certificate under the frozen rule, CLadder claims are reported only together with that failure. Reasoning Gym's certificates are a descriptive finding (section 8, owner decision 7), not a control failure.

## 10. Run order

0. **Private notice sent first** (owner decision 5): the maintainers get the notice, with the embargo the owner chose, before the sealed files are opened. **Done 2026-10-08**; nothing item-level is public before 2026-11-10 (`DISCLOSURE-LOG.md`).
1. **Write the confirmatory script before unsealing.** `run_confirm.py` reuses `run_dev.py`'s functions and adds the direction recovery of section 4. It is tested on the development file, where the direction is known, and must recover the printed direction on every development item where the rule identifies one, and must report "direction not identified" for exactly the rest (in development: 6,843 and 109 items; `predictions.py`, `tests/test_direction.py`).
2. Owner freezes the code commit; `FREEZE-HASHES.txt` is committed.
3. `sealed_dedup.py` is re-run unchanged; its counts must equal section 4's.
4. The confirmatory run opens the five sealed files once, with the frozen scripts, one process, all outputs to `D:/worldparts-data/external/cladder-work/confirm/`.
5. `pytest` on the frozen code; then the independent verifier's scripts re-check every certificate; then the library re-check of section 6, step 4 (required, owner decision 6), in the pinned environment, one process at a time.
6. Every outcome in section 7 is reported, including zeros. Any change after unsealing is reported as a deviation, with the reason.
7. Nothing item-level is made public before the embargo ends. If the maintainers publish a corrected version first, we say so and credit them.

## 11. Decisions (owner, 2026-10-08; decision 7: 2026-10-12)

1. **Primary outcome:** robust C1 with own-settings support is the only primary outcome. C2 is reported as a description of the sealed files and a check of the frozen pipeline. Every possible question's C2 label is already known, so it cannot be confirmatory.
2. **The 1,000-unit threshold** for prevalence against certificates, applied per outcome to its eligible types (section 4): accepted as drafted.
3. **External controls:** Reasoning Gym `number_sequence` and Corr2Cause, both pinned in section 2. Corr2Cause was downloaded on 2026-10-08. ZebraLogic is not used. (Amended by decision 7: Reasoning Gym is a descriptive measurement, not a control.)
4. **The missing question in the sealed test files:** the direction-recovery rule (section 4) is accepted. The sealed files and the public dataset viewer are not inspected.
5. **Disclosure timing:** the private notice goes to the maintainers **before** the confirmatory run, once the owner has filled in the placeholders in DISCLOSURE-draft.md. The sealed files are pinned to a dataset revision, so a correction published by the maintainers cannot change the confirmatory data.
6. **The library re-check of witnesses** (section 6, step 4): required.
7. **Reasoning Gym is a descriptive measurement, not a control** (owner, 2026-10-12, before any sealed file was opened and before the control was run on its published sets).
   - Its task declares no rule space, so its certificates illustrate underspecification (class C of `paper/VALIDITY-FRAMEWORK.md`), not proven defects.
   - Judging plausibility by the generator's hidden rule probabilities is rejected as privileged. "The simplest rule" is rejected as ill-defined.
   - Corr2Cause is the only external negative control.
   - No severity threshold is used (section 8).
   - *Naming:* `paper/VALIDITY-FRAMEWORK.md` calls its three cases classes A, B and C. This protocol's and the letter's "kinds" (kind 1 = C2, kind 2 = C1, kind 3 = C3) are a different list.
