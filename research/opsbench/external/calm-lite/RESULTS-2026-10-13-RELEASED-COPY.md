# CaLM Lite over-flag check: results (2026-10-13)

> **Released copy.** This copy leaves out passages that we keep private. "[Left out.]" marks each one. All other text is unchanged. `WITHHELD-2026-12-17.md`, in the top folder of this release, names the original and gives its SHA-256.

**What this is.** The outside over-flag check the owner chose (research PR #80). It was pre-registered in `PREREG-2026-10-13.md` (PR #83) and amended before any yes/no item was analysed (§7, amendment 1: a general witness search, with a cross-check against the frozen CLadder results).
- **Code:** `gsearch/`, frozen at commit `062d7d3` (`FREEZE-HASHES.txt`). The freeze check passed before the run.
- **Per-item outputs** are only in `D:/worldparts-data/external/calm/run/` and `.../dev/`. This file holds counts.

## 1. In short

1. **The general search reproduces the frozen CLadder test exactly** on the development items it covers. This validates the general search, and so it is the first thing to establish:
   - all 294 C1 items the frozen code found under the exact reading and any-value support;
   - nothing extra;
   - no C1 on 200 items of 20 answerable (identified) type-and-graph pairs.
2. **On CaLM Lite's 500 English yes/no items it finds no C1 and no rounding (C3) case.** The pre-registered prediction is met.
   - **Primary (ATE, CDE, ETT):** 0 of 300 checkable items. The 95 % upper bound on the over-flag rate is 1.2 %, or 1.8 % on the 201 items whose effect is not zero by structure.
   - **Secondary (NDE, NIE):** 0 of 186 checkable items.
   - **All five types together:** 0 of 486 checkable items (upper bound 0.8 %), or 0 of 321 non-trivial ones (1.1 %).
3. **Two facts about CaLM itself, descriptions only:**
   - **14 items print numbers that no model of the stated graph can produce** (5 NDE, 9 NIE). For example, a probability is printed conditional on a variable it cannot depend on under the graph, with different values. CaLM's numbers are sample statistics. Under the declared contract this is a contract violation (class B).
   - **Every answer key agrees with the effect computed from the printing models,** except that **4 NIE items use an unstated near-zero rule.** Effects of at most 0.0008 in size are written "≈ 0" and answered "No", as CLadder's undeclared 0.005 cut does. The questions never state this rule.

## 2. The cross-check on CLadder (development items)

`gsearch/cladder_crosscheck.py` and `xcheck_compare.py`. Output: `D:/worldparts-data/external/calm/dev/xcheck-full.jsonl`.

**Setup:**
- the exact reading, with any-value support (the frozen code's "box");
- CLadder's own effect definitions and answer rule, from the frozen engine, read only;
- the shown quantities fixed at the released model's exact values.

**Covered:** every development item of the four pairs the frozen code analysed for C1 (632), plus 10 items of each other ATE, ETT, NDE and NIE pair (200).

| Pair | Items | C1, general search | C1, frozen code | Agree |
|---|---|---|---|---|
| ETT, confounding | 158 | 29 | 29 | 158 |
| NDE, arrowhead | 158 | 44 | 44 | 158 |
| NIE, arrowhead | 158 | 63 | 63 | 158 |
| ATE, IV | 158 | 157 | 158 | 157 |
| 20 answerable pairs | 200 | 0 | 0 (by construction) | 200 |

**The one difference (an ATE-on-IV item)** is a difference of definition, not a miss.
- The frozen code counts it as C1 in its "interval" mode: the witness reproduces the prompt's whole percentages, not the released model's exact values.
- With that rounding, the general search reaches it too, at −0.00970 against the frozen witness's −0.00969.
- So the two searches agree on all 294.

## 3. CaLM Lite, the English yes/no items

| Type | Items | C1 | C3 | No model prints the numbers | Zero by structure (no edge or path) | Effect sign agrees with the key's Step 7 |
|---|---|---|---|---|---|---|
| ATE | 100 | 0 | 0 | 0 | 33 | 67 of 67 |
| CDE | 100 | 0 | 0 | 0 | 33 | 67 of 67 |
| ETT | 100 | 0 | 0 | 0 | 33 | 67 of 67 |
| NDE | 100 | 0 | 0 | 5 | 33 | 62 of 62 |
| NIE | 100 | 0 | 0 | 9 | 33 | 54 of 54, plus 4 "≈ 0" |

**How the search behaved.**
- On every item whose numbers some model prints, the effect is fixed by those numbers. The range of the effect over all printing models collapsed to a single value, which equals the key's own computed value.
- Within 4-decimal rounding, no effect changed sign.
- The run took 458 CPU-seconds for 500 items, in one process at idle priority.

**What it does not show.** A search that finds no witness is not a proof that none exists. Section 2 is the evidence that this search finds witnesses where they exist.

## 4. Caveats (as pre-registered)

- **CaLM is only partly independent of CLadder.** CLadder's templates and stories were used in building it, and its graph enumeration follows the same group's work.
- **The NDE and NIE definitions** are the natural effects with respect to every mediator on a path from treatment to outcome. CaLM's own stated mediator set equals ours on every NDE and NIE item that states one (67 + 67; the other 66 are zero by structure).
- **CaLM's printed numbers are sample statistics, rounded to 4 decimals; its gold is its formula applied to the printed numbers.** Corrected on 2026-10-13: this bullet and the pre-registration had said the gold comes from unrounded statistics. In the -P files, the gold equals Step 6's arithmetic on the printed numbers exactly (670 of 670 parsed items). For the 14 "no model" items, the model of the graph closest to the printed numbers still misses one by 0.00045 to 0.034 (median 0.0048), at least 9 times the rounding. This replaces "about 10⁻²". [Left out.]

## 5. For the paper

- **A clean over-flag result on an outside benchmark:** 0 of 486 checkable items, upper bound under 1 %.
- **The general search reproduces the frozen CLadder test,** so the CLadder method is not tied to CLadder's ten graphs.
- **Two observations about CaLM** (14 items that no model prints; an undeclared near-zero rule on 4 items) are small class-B descriptions. [Left out.]
