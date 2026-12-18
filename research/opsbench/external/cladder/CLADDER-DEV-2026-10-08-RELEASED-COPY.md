# CLadder: development results (2026-10-08)

> **Released copy.** This copy leaves out passages that we keep private. "[Left out.]" marks each one. All other text is unchanged. `WITHHELD-2026-12-17.md`, in the top folder of this release, names the original and gives its SHA-256.

**Status: development, not a reported result.** Every number here comes from CLadder files we have already inspected: `full_v1.5_default.csv`, the released hidden worlds (`cladder-v1-meta-models.json`) and `cladder-v1-questions.json`. [Left out.] The confirmatory plan is in `PROTOCOL-draft.md`; the technical record is `BUILD-NOTES.md`.

## In short

CLadder (Jin et al., NeurIPS 2023) asks language models yes/no questions about cause and effect. Each question describes a small hidden world: a few yes/no variables and the probabilities that link them. The prompt prints some of those probabilities, rounded to whole percent. The answer key was computed by the generator from the hidden world itself. The authors released every hidden world, which lets us ask, item by item: **could the graded answer be worked out from what the prompt shows?**

For most items it can. For some it cannot, in three ways:
1. **C1, a number is missing.** The answer depends on a probability the prompt never shows. Two hidden worlds can print the identical prompt and still have different correct answers.
2. **C2, the key disagrees with its own world.** On graphs with loops, the generator's approximate arithmetic gave a different answer from exact arithmetic on the same hidden world. In 9 items, no world whose true probabilities round to the printed numbers has the key's answer. The cause is now confirmed: we ran CLadder's own code with the library version it pins, and the approximate method, used with its default settings, reproduces every stored value.
3. **C3, rounding decides.** The question is answerable in principle, but whole-percent rounding hides whether the effect is above or below CLadder's unstated cut of 0.005.

## Words used here

| Word | Meaning |
|---|---|
| Item | One CLadder question: a prompt and a yes/no key |
| Hidden world (model) | The variables and probability tables that generated the item. Released by the authors |
| Key | The stored answer |
| Cut | CLadder's rule that an effect smaller than 0.005 in size counts as "no". The prompt never mentions it |
| Witness | A complete hidden world that prints exactly the item's prompt and has a stated answer. We build each witness and check it from scratch |
| Own settings | The range of hidden worlds CLadder's generator could have drawn for this very item. A witness here is one the generator itself could have produced |
| Any values | Every probability anywhere between 0 and 1. A wider range |
| Exact reading | The printed numbers are the world's true probabilities, and answers are computed exactly |
| CLadder's own computation | The printed numbers and answers are what CLadder's code computes. That code uses an approximate method (loopy belief propagation, "BP") which is exact on graphs without loops and approximate on graphs with loops. Our searches use our own copy of it. We checked that copy against CLadder's own code run with its pinned library: same printed numbers, same answers |
| Distinct tables | CLadder reuses the same hidden probabilities under different stories, so we also count distinct hidden tables |

Every count below is for the item's own settings unless "any values" is said. All come from `run_dev.py` (outputs in `D:/worldparts-data/external/cladder-work/dev/`, committed summary `dev-summary.json`); the worked examples come from `examples.py` (output `dev-examples.json`).

## Summary

| Class | Exact reading | CLadder's own computation | Under both | Depends on the 0.005 cut? |
|---|---|---|---|---|
| C1, a number is missing | 155 of 632 (136 tables) | 355 of 1,580 (305 tables) | **66** (58 tables) | Mostly not: 133 of the 155 reach the other answer clearly on the other side of zero |
| C2, key disagrees with its world | **38** of 6,952 (33 tables); **9 impossible keys** (8 tables) | none, by definition | (see C2) | Not for 30 of the 38; the count moves only with CLadder's own cut |
| C3, rounding decides | 383 of 6,320 (298 tables) | 354 of 5,372 (275 tables) | **340** | Partly |

With any values allowed, C1 rises to 294 (exact) and 708 (CLadder's computation), and the "both" core to 99.

## Why the key disagrees: confirmed with CLadder's own code

**What we ran.** CLadder's own code, at the released commit, with the exact library version it pins (pomegranate 0.14.8). It ran in a separate environment set up for this. No language models were involved.

**What it shows.**
- **The cause.** CLadder gets almost every probability from one library call, `predict_proba`. Only the correlation question's joint probabilities are computed exactly. That call runs loopy belief propagation (BP) with its default settings. BP repeatedly passes messages between neighbouring variables. On a graph without loops this is exact. On a graph with loops it settles on an approximate answer, and more iterations do not move it (checked up to 1,000 iterations on 60 models per graph type with loops; `mechanism/scripts/04_iterations.py`).
- **The key is exactly that answer.** Run with the pinned library, CLadder's code reproduces all 60,880 stored values of the hidden worlds and all 7,272 stored question values, bit for bit.
- **A one-world example: hidden world 2950** (mediation graph, item 23996). With no evidence, BP's P(Y) is what you get if you treat Y's two causes as independent. Here they are not: V2 is much more likely without X (97%) than with X (58%). BP gives 0.503, which is the stored value. Adding up all 8 combinations of the three variables gives the true value, 0.409.
- **Our copy of BP agrees with the library everywhere we looked.**
  - On every released hidden world and question type (29,400 combinations), it prints the same whole percentages as the library.
  - On all 6,952 numeric items, the library prints the item's numbers. For the easy, hard and nonsense items (4,722), CLadder's code also writes the whole prompt, character for character.
  - The library accepts all 3,893 witnesses we built under CLadder's own computation.
  - So no count in this note changes.
- **Some printed numbers are BP values too.** On IV, the printed chances of the outcome given the instrument; on arrowhead, those given the treatment. Exact arithmetic would print a different whole percent in 270 items: 72 on IV and 198 on arrowhead. A 271st, item 2535, fits two hidden worlds, and only one of them would print differently. This is why the IV result depends on the reading (C1 below).

The numbers in this section come from `mechanism/scripts/09_` to `12_*.py`, run with the pinned library, and from `lib_prompt_check.py`, which compares their output with our checker (table at the end). The technical record is `BUILD-NOTES.md`, D12.

## C1: a number is missing

**What it means.** The answer depends on a probability the prompt never shows. We prove it by building two hidden worlds that print the identical prompt, one answering "yes" and one "no".

**Where it happens.** Four question types never print what their answer needs:

| Question type and graph | Exact reading | CLadder's own computation | Both readings (and for arrowhead, the textbook effect too) |
|---|---|---|---|
| ETT ("effect on the treated"), confounding graph | 29 of 158 | 29 | 29 |
| NDE ("direct effect"), arrowhead graph | 24 of 158 | 33 | 18 |
| NIE ("indirect effect"), arrowhead graph | 32 of 158 | 19 | 19 |
| ATE ("average effect"), instrumental-variable (IV) graph | 70 of 158 | not missing (see below) | none |
| "Is Y more likely than not?", the 7 graphs with loops | not missing | 274 of 1,106 | none |

- **ETT on confounding** needs how the hidden cause affects the treatment; the prompt shows only how common the hidden cause is. All 29 items use the "nonsense" stories, whose hidden probabilities are drawn freely.
- **NDE and NIE on arrowhead** need the outcome's full table; the prompt shows only an averaged version. CLadder's definition of these effects differs from the textbook one on this graph, so we report all three versions: CLadder's recipe computed exactly, CLadder's recipe as its code computes it, and the textbook effect. 37 items are flagged under all three.
- **ATE on IV depends on the reading.** If the printed numbers are true probabilities, they do not fix the effect; this is a known property of yes/no instruments. But CLadder's code computes the printed numbers with BP, and then they fix the effect exactly: the ratio in CLadder's worked solution, computed from the unrounded printed values, equals the key in all 800 released IV worlds (to 1e-12; `tests/test_identification.py`). Under that reading these items are fine apart from rounding (14 rounding ties, counted in C3).
- **"More likely than not?" on graphs with loops also depends on the reading.** If the printed numbers are true probabilities, the answer follows from them by simple arithmetic. But CLadder's key is a BP value, which is not a function of the printed numbers.
- **How clear the flip is.** Of the 155 exact-reading items, 147 can reach both answers at least 0.005 beyond zero on both sides. 133 reach the answer other than the key at least 0.005 beyond zero on the opposite side from the hidden world's own value.
- **The "insufficient information" objection.** In 130 of the 155 items, CLadder's own worked-solution formula, applied to the printed numbers, gives the key's answer anyway. So a solver who follows CLadder's intended recipe usually gets credit, by luck of typical parameters, not because the prompt determines the answer. In 15 of the other 25, CLadder's own formula gives the other answer. In 9, all IV items whose two printed outcome percentages are equal, it gives exactly zero, which CLadder's rule calls "unknown". In the last one (item 25827, IV), the two printed treatment percentages are equal as well, so the formula divides zero by zero (`dev-summary.json`, `c1_worked_formula_not_key_item_ids`).

**Example 1: item 20875** (ETT, confounding, a nonsense story; key "yes"). The prompt prints the outcome's chance in four groups (70%, 8%, 38%, 100%) and how common the hidden cause is (27%). The answer needs how the hidden cause affects the treatment, which is never shown. Keeping every printed number fixed and changing only that, the quantity asked about ranges from −0.618 to +0.616. The hidden world has −0.327 ("yes"); a witness at +0.604 says "no". This holds under both readings. The worked solution writes 0.73 × (0.08 − 0.70) + 0.27 × (1.00 − 0.38), which equals −0.29, but prints −0.33, the hidden value.

**Example 2: item 19516** (NDE, arrowhead, an anti-commonsense story about smoking, a gene and cancer; key "no"). Nine numbers are printed. Changing only the outcome's never-shown full table, the direct effect ranges from −0.022 to +0.021 (CLadder's recipe, exact), −0.040 to +0.038 (CLadder's own computation) and −0.018 to +0.021 (textbook). The hidden world has +0.015 under CLadder's recipe computed exactly (+0.020 as CLadder's code computes it, +0.016 textbook), all "no". Under each version a witness below −0.005 says "yes"; under CLadder's recipe computed exactly, it is at −0.022.

**A reading-dependent example: item 1613** (ATE, IV; key "no"). Printed: 52% and 50% (outcome given the instrument), 22% and 49% (treatment given the instrument). Under the exact reading a world with effect +0.254 prints the same numbers and says "yes". Run through CLadder's own computation, that world would print 44% instead of 52%. Under CLadder's computation the printed numbers allow effects from −0.115 to −0.036 only, all "no". Across all 70 such IV witnesses, CLadder's computation would change the printed numbers by 2 to 26 percentage points. Run with the pinned library, CLadder's own code prints the prompt for none of the 70.

**Verification.**
- Our checker found every flag, and every witness is re-checked from its file by a test.
- An independent verifier, using code written separately, confirmed all 29 ETT flags and all arrowhead counts under all three versions. It refuted the IV flags under CLadder's own computation, which is why IV now counts under the exact reading only.
- After the fixes, the verifier's code accepts all 7,198 witness files and reproduces every C1 count above, including 133 (`verify/out/all_witnesses.json`, `verify/verify-summary.json`).
- CLadder's own code with the pinned library accepts every witness built under CLadder's computation (3,893 of 3,893).
- Status: ETT and arrowhead **confirmed**; IV **confirmed under the exact reading only, refuted under CLadder's computation**; the loop-graph marginal counts **checked** by both codes and by the library. The verifier's finer grid finds a few more marginal items (with any values allowed: 148 and 81 on confounding and mediation, against our 138 and 79), and every one of ours is in its lists.

**Limits.**
- C1 says a witness exists. It does not say the other answer is likely.
- The IV and marginal counts come from searches, so they are lower bounds.
- With any values allowed, counts roughly double; we lead with the item's own settings, the stricter test.

## C2: the key disagrees with its own world

**What it means.** We recompute each answer from the released hidden world, exactly, using CLadder's own definitions and yes/no rules. On graphs without loops this reproduces every key. On graphs with loops the generator's approximate method (BP) gave different numbers, and in 38 items a different answer.

**Counts.**

| Question type | Graphs | Answer flips |
|---|---|---|
| "More likely than not?" | confounding 7, frontdoor 6, mediation 5, diamondcut 2, IV 1, diamond 1, arrowhead 1 | 23 |
| NIE | arrowhead | 10 |
| NDE | arrowhead | 4 |
| ETT | arrowhead | 1 |
| Loop-free graphs (chain, fork, collision) | | 0 |

- In 30 flips the deciding value changes side: P(Y=1) crosses 0.5 (23), or an effect moves from beyond +0.005 to beyond −0.005 or back (7). In the other 8, one of the two values lies inside the 0.005 zone; in 4 of these the sign also changes (13292, 21105, 24996, 29417). 11 flips have both values at least 0.005 from the boundary (`dev-summary.json`, `c2_flip_kind_detail`).
- **Impossible keys:** in 9 items (8 tables), no world whose true probabilities round to the printed numbers can give the key's answer: 4218, 14610, 20876, 21002, 22290, 23329, 23996, 25982, 28626.
- **Sensitivity to the cut:** if CLadder's cut were 0, 0.001, 0.0025, 0.005 (actual) or 0.01, the flips would number 42, 41, 39, 38 and 35. No count depends on a tolerance of ours.
- **Why (confirmed):** CLadder's own code, run with its pinned library, reproduces every stored value bit for bit, and exact arithmetic departs exactly where BP is approximate. See "Why the key disagrees" above.
- The worlds' own values also differ more broadly: in 1,738 items by more than 1e-9 and in 473 by more than 0.005. Across the released worlds, the largest difference is 0.234 (P(Y) on confounding).

**Example 1: item 23996** ("more likely than not?", mediation, a nonsense story; key "yes"). Printed: X happens 52% of the time; Y happens 23% of the time without X and 58% with X. By simple arithmetic, P(Y) = 0.52 × 0.58 + 0.48 × 0.23 = 0.41. Any world whose true probabilities round to these numbers has P(Y) between 0.405 and 0.419: "no". The key uses 0.503 and says "yes". The worked solution prints "0.52*0.58 - 0.48*0.23 = 0.50". The released world itself has 0.409.

**Example 2: item 25041** (NDE, arrowhead, a nonsense story; key "yes" to "positively affect?"). The generator's value is +0.055; the same recipe computed exactly on the same hidden world gives −0.034 ("no"), and the textbook direct effect is −0.038. This item is also in the C1 core: the printed numbers allow anything from −0.108 to +0.169.

**C2 also has a non-numeric form.** In 37 of the 158 deterministic counterfactual items on the diamondcut graph, the answer contradicts the prompt's own sentence. The sentence puts the "not" on one variable, while the hidden table puts it on another (graphs/stories/deterministic.py:220-229). In item 9570, the prompt says the CEO's decision to fire leads to the manager *not* signing and the director signing, and that either signature gets the employee fired. The CEO retains the employee, and the question asks what happens if the manager does not sign. Read literally, a retaining CEO means the director does not sign either, so nobody signs and nobody is fired: "no". The key "yes" follows the hidden table, in which the director signs exactly when the CEO retains.

**Verification.**
- The verifier's code finds the identical 38 items, the same 9 impossible keys, the same 11 clear flips and the same cut row.
- The verifier also checked 23996 by hand.
- Item 9570 and the source lines were checked by hand; the 37 were counted by our checker only.
- Status: **confirmed** (the 37 deterministic items: **checked**).

**Limits.**
- C2 reads the prompt as true probabilities. Under CLadder's own computation the key is consistent by definition, and these items become C1 instead. All 9 impossible-key items are C1 under that reading.
- Either way, the prompt does not give the key's answer.
- The cause is confirmed with CLadder's own code and its pinned library (pomegranate 0.14.8), not only with our copy of BP.

## C3: rounding decides

**What it means.** The question can be answered from the printed probabilities in principle, but each printed number stands for any value within half a percent. Within that rounding, both answers are possible. We certify each case with two witnesses, one per answer.

**Counts.**
- Exact reading: 383 of 6,320 (298 tables): correlation 221, "more likely than not?" 56, ATE 46, NIE 29, ETT 24, NDE 4, explaining-away 3. 323 of them have both witnesses at least 0.005 from the boundary.
- CLadder's own computation: 354 of 5,372 (275 tables). It adds the 14 IV items and drops the 43 "more likely than not?" items on graphs with loops, which become C1.
- Under both readings: 340.
- Separately, in 90 items (74 tables) the printed numbers taken at face value give the other answer.

**Example 1: item 1121** (ATE, mediation, the penguin story; key "yes" to "will taking the elevator increase the chance of penguin death?").
- Both printed numbers are 67%, and the hidden effect is 0.00577, just above the unstated cut.
- Rounding allows any effect from −0.01 to +0.01. A witness at −0.0099998 says "no".
- The worked solution prints "0.67 - 0.67 = 0.01".
- Certified under both readings.

**Example 2: item 2390** (ATE, arrowhead; key "yes").
- Printed: 58% without treatment, 57% with it. The effect can be anywhere from −0.02 to 0.
- The key's world has −0.011 ("yes"); a witness at −0.0000002 says "no".
- Certified under both readings with worlds the generator could have drawn for this item.

**Verification.** The verifier confirmed 20 of 20 sampled ties under the exact reading. Six failed under CLadder's own computation with the earlier witnesses. The four arrowhead ones are now certified with new witnesses under that reading, and the two loop-graph marginal ones are C1 there. Status: **confirmed**.

**Limits.** C3 depends on the 0.005 cut for some items: only 323 of the 383 are clear of it. A rounding tie is the weakest class; it is the one closest to "nitpicking within tolerances".

## What this supports, and what it does not

**It supports** the first sentence of our thesis (a task is valid only if its graded answer can be worked out from what the solver is shown), by showing on an external, public benchmark that this fails for some items:
- **A missing number.** Some graded answers cannot be identified from what the model sees. The core that holds under every reading is 66 items (58 hidden tables), and some are far from any threshold (item 20875: anything from −0.62 to +0.62).
- **A wrong key.** 9 keys contradict any world that prints their prompt, read as true probabilities (item 22290: arithmetic gives 0.62, the key says "not more likely").

**It does not show:**
- **That hidden-state validators are common.** CLadder has no admission validator that reads hidden state. Its keys were simply computed from it. Whether such validators are common is a question for our separate survey of benchmark designs (E5(a)); nothing here bears on it.
- **That CLadder is broadly broken.** Most items are fine. The 66-item core is about 1% of the 6,952 numeric items. Within the affected question types the shares are higher, for example 29 of the 158 ETT items on the confounding graph.
- **Any prevalence beyond these items.** These are development numbers on a file we have studied; the confirmatory run on new items is planned in `PROTOCOL-draft.md`.
- **Anything about model scores.** We ran no language models.

## Limits that apply throughout

- **Two readings.** Several counts change between the exact reading and CLadder's own computation. We report both and lead with what holds under both.
- **Our searches use our own copy of BP.** It matches CLadder's own code with the pinned library on every stored value, printed percentage and witness we checked. The whole prompt text was compared for 4,722 items; the 2,230 anti-commonsense items use reworded stories that this run did not re-create, so only their numbers were compared.
- **Three judgement calls,** recorded per item so they can be re-scored:
  - reading "A causes B" as "B equals A" in deterministic prompts;
  - treating an exact zero ("unknown") as "no";
  - the fork backdoor-set items, where both offered sets are valid yet the key calls one "more correct" (79 of 158).
- **The sealed confirmatory files appear to omit the question sentence.** This is from counts only, not from reading them (`BUILD-NOTES.md`). The protocol says how the question's direction will be recovered.

## Where the numbers come from

| Numbers | Script | Output |
|---|---|---|
| All class counts, distinct tables, cut row | `run_dev.py --c1-box`, then `--resummarise` | `D:/worldparts-data/external/cladder-work/dev/summary.json`; `dev-summary.json` |
| Worked examples | `examples.py` | `dev-examples.json` |
| Independent re-check of every witness | `verify/check_all_witnesses.py` | `verify/out/all_witnesses.json` |
| Verifier recounts (flips, impossible keys, three definitions, strict metric, marginal grid) | `verify/stage_*.py`, `verify/marginal_gen.py`, `verify/worked_formula.py` | `D:/worldparts-data/external/cladder-work/verify/`; `verify/verify-summary.json` |
| CLadder's own code with the pinned library: stored values, prompt numbers, witnesses | `mechanism/scripts/09_prompt_numbers_lib.py`, `10_keys_lib.py`, `12_witnesses_lib.py`, then `lib_prompt_check.py` | `mechanism/prompt-numbers-check.json`; logs in `mechanism/out/` |
| The one-world example (hidden world 2950) | `mechanism/scripts/11_minimal_repro.py` | `mechanism/out/11_minimal_repro.log` |
| The separate mechanism job (iterations, closed form, first bit-for-bit check) | `mechanism/scripts/00_explore.py` to `08_shown_terms.py` | `mechanism/results.json`, `mechanism/MECHANISM-NOTES.md` |
| Tests (84 pass) | `pytest tests` | console |
