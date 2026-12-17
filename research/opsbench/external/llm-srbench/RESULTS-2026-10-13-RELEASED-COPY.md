# LLM-SRBench term check: results (2026-10-13)

> **Released copy.** This copy leaves out passages that we keep private. "[Left out.]" marks each one. All other text is unchanged. `WITHHELD-2026-12-17.md`, in the top folder of this release, names the original and gives its SHA-256.

**What this is.** The check pre-registered in `CONTRACT-PREP-2026-10-12.md` (research PRs #75 and #77, with the owner's decisions of 2026-10-12), plus what it turned up along the way.
- An independent agent re-derived every claim with its own code (workflow `wf_fa0bf3fa-817`; its scripts are in this session's scratchpad, `verify-llmsr`).
- Where it differed, this file says so and gives both numbers.

**Item-level results stay private.** Problem names and per-problem outputs are only in `D:/worldparts-data/external/llmsr-check/`: `run1.jsonl` (pre-registered reading) and `run2-repaired.jsonl` (repaired chemistry reading). This file and `aggregate-2026-10-13.json` hold counts and generic descriptions only. [Left out.]

## 1. In short

1. **Pre-registered primary outcome (no refit, training data).**
   - **Case 1** (removing a term changes the data by less than their precision): **0 of 93** readable problems. The prediction was 0–10 %.
     - This is robust. The smallest change from removing any single term is about 2,600 times the precision (verifier).
   - **Case 2** (the change is visible, but the shortened formula still passes Acc_0.1) **depends on how Acc_0.1 treats 0/0:**
     - **3 of 93 (3 %)** if a point where target and prediction are both exactly 0 counts as a failure;
     - **7 of 93 (7.5 %)** if it counts as zero error.

     All are material science. The prediction was 5–30 %, so the result is below it under the first convention and inside it under the second. The paper's formula is undefined at 0/0, and the authors' grading code for Acc_0.1 is not public.
2. **No term-dropping alternative is class A in the pre-registered reading.**
3. **The check exposed a design property of the data: in all 129 problems, every point lies on one curve.** That holds for training, in-domain test and OOD alike.
   - In material science, every point has temperature T = 273 + 500·ε (exact to float32 rounding) in all 25 problems.
   - The other 104 problems are each one time trajectory, with OOD only extending it to later times.

   So the data show each formula only along that curve. In material science, the effects of temperature and strain can never be separated by any data the benchmark gives.
4. **All 36 chemistry answer keys are not valid formulas.** They hold 53 numbers followed by an underscore and a letter. These appear to be separate constants whose names were overwritten by another constant's value:
   - in all 53, the number also appears elsewhere in the same key as a plain constant;
   - fitted on the data, 5 such constants settle 2 to 13 times away from the printed number.

## 2. What ran, and what differs from the plan

**The data.** `D:/worldparts-data/external/llm-srbench-data`, verified against its `SHA256SUMS` on 2026-10-13. LSR-Synth has 129 problems: biology 24, chemistry 36, material science 25 and physics 44.
- The paper, as read through a summarising fetch (not yet checked against the full text), gives physics 43 and 128 in all.
- LSR-Transform has 111. 111 + 129 = 240, against the paper's total of 239.

**The environment.** `D:/worldparts-data/external/llm-srbench-env`: Python 3.12.13 with pyarrow 26.0.0, h5py 3.16.0, numpy 2.5.4, scipy 1.18.1 and sympy 1.14.0. All were downloads approved by the owner on 2026-10-12. One process, idle priority, one BLAS thread. The run took 24 CPU-seconds.

**Scripts** (in `scripts/`): `term_check.py` (the check), `aggregate.py`, `summarize.py`, `manifold.py`, `offcurve.py` and `chem_tok.py`.

**Facts the pre-registration could not know, and how they were handled.** All of these were decided before any term result was seen.

| Point | Handling |
|---|---|
| Each data row holds the target f(state) at a stored state, so nothing needs re-integrating | Each term is evaluated on the stored inputs. The stored states are themselves only an approximate ODE solution: finite-difference derivatives differ from the stored target by up to about 9 % of max\|y\| (verifier). This affects no count |
| The 44 physics keys give their constants as names, not values | Those constants are fitted on the training data first. "The answer key" then means the key with these fitted values; every one reproduces its data within precision. "No refit" keeps these values |
| The numbers are stored as float32, and no noise is stated or found | Precision per point: one float32 spacing of the target, plus the change in the formula when each input moves up by one float32 spacing. "Noise-free" means the 99th percentile of \|residual\| / precision ≤ 1; we observe 0.40–0.55. The verifier's two-sided bound puts every point of all 93 within precision (maximum 0.50) |
| **The 36 chemistry keys do not parse** | Pre-registered: "not checkable". **Secondary, not pre-registered:** a repaired reading, in which each suffixed number is its own constant, fitted on the training data |
| The splitting into terms | The top-level sum as written (sympy, `evaluate=False`), with no expansion |
| Acc_0.1 is not in the authors' public code, which computes NMSE, R², Kendall τ and MAPE | The paper's formula: 1 if max over points of \|ŷ − y\| / \|y\| ≤ 0.1. **0/0 counts as a failure** in `term_check.py`; the other convention is reported beside it |

## 3. Outcomes

**Readable problems: 93 (biology 24, material science 25, physics 44).** Each has 2–5 top-level terms: 34, 34, 19 and 6 problems with 2, 3, 4 and 5 terms.

| Reading | Data | Case 1 problems | Case 2 problems (0/0 fails / 0/0 = 0) |
|---|---|---|---|
| **No refit (primary)** | **training** | **0** | **3 / 7** (material science) |
| No refit | in-domain test | 0 | 6 / 8 (material science) |
| No refit | OOD | 12 (biology 2, material science 3, physics 7) | 16 |
| Refitted | training | 9 (biology 2, material science 2, physics 5) | 3* |
| Refitted | in-domain test | 9* | 9* |
| Refitted | OOD | 11* | 27* |

\* These depend on the fit method: one start, unweighted least squares. The verifier's precision-weighted multi-start fits give training case 2 = 2, test 9/10 and OOD 10/29. Only the refitted training case 1 (9) is reproduced by both methods.

**Against the predictions:**
- **Case 1:** in range (0).
- **Case 2:** below or inside the range, depending on the 0/0 convention.
- **OOD fewer than training: wrong.** On OOD there are more case-1 and case-2 terms: a term that matters on the training range can be negligible on the OOD range. So the OOD tests do not check every term of the formula.

**The answer key and Acc_0.1.** Under "0/0 fails", the key itself fails Acc_0.1 on 28 of 93 training sets, 5 of 93 in-domain test sets and 0 OOD sets.
- In 20 of those 28, and all 5 test failures, the failing points are where target and key are both exactly 0.
- Only 8 training failures, all biology, are true near-zero float32 effects.
- With 0/0 counted as zero error, the key fails 8 training sets, 0 test sets and 0 OOD sets.

**The 9 refitted case-1 problems.** All 9 also match the test and OOD data within precision. Those data lie on the same curve as the training data (section 4), so they were also compared **off the curve**, at 4,000 random points in the box of the training inputs (`scripts/offcurve.py`):
- **8 agree everywhere** (relative difference at most about 2·10⁻⁸; that is fit precision). The removed term repeats a part that another term of the same key already has. With the constants refitted, the shorter formula is the same function. That is one answer written two ways.
- **1 agrees only on the curve,** differing by 1.2 % off it (material science). It is absorbed through the line T = 273 + 500·ε.
- **Both counts depend on a convention.** `term_check.py` ties repeated constants: equal numbers, or the same name, count as one constant. If every occurrence is a free constant, closer to the judge's "after removing parameters and constants", the verifier finds **18** problems. 17 of them agree everywhere (2 only as a degenerate parameter limit), and 1 only on the curve. **So 8 is a lower bound.**
- **There is a near-tie.** One more material-science term misses case 1 by 1.7 times the precision (robust to 60 restarts), and the next by 8.2 times.
- **A redundant term is a matter of form, not a defect by itself.** It matters only if the symbolic judge does not see the equivalence. That has not been tested.

**The repaired chemistry reading** (secondary, not pre-registered).
- With one fit start from the printed numbers, 31 of 36 keys reproduce their data within precision. With 30 random restarts (verifier), **all 36** do; the 5 were a weakness of the single-start fit.
- On all 36:
  - no refit, training data: case 1 0, case 2 0;
  - refitted, training data: case 1 0.
- The key fails Acc_0.1 on 10 training, 2 test and 1 OOD set under "0/0 fails".

## 4. Exploratory: every problem's data lie on one curve

This was not pre-registered. It was found while explaining the material-science absorption.
- **Material science, 25 of 25:** at every point of the training, test and OOD sets, T = 273 + 500·ε, exact to float32 rounding. A free linear fit gives a = 273.0000000 and b = 500.0000002. OOD only extends the line, to ε 0.54–0.60.
- **Biology, chemistry and physics, 104 of 104:** each is one trajectory on a uniform time grid, with the OOD set at strictly later times.
  - `scripts/manifold.py`'s rough test (largest jump between neighbours in time below 5 % of the range) passes 103. The last one has a fast early transient (7.4 %).
  - The verifier's stricter smoothness test (fourth-order interpolation residual at most 1.5·10⁻⁵ of the range) passes all 104.

**What follows:**
- **Material science.** The data determine each formula only along the line.
  - The key with T replaced by 273 + 500·ε contains no temperature at all, yet reproduces every training, test and OOD point within precision, in 25 of 25 problems (verifier).
  - So the benchmark's numeric metrics cannot tell such a formula from the key, while its symbolic grade asks for a temperature dependence that no data point shows.
- **The trajectory domains.** One trajectory also limits what the data can identify. But there is no closed-form alternative built from the key itself, so the "built from the key" argument does not apply there.

## 5. How this reads under `paper/VALIDITY-FRAMEWORK.md`

| Finding | Proposed class | Note |
|---|---|---|
| Pre-registered term check: case 1 = 0; case 2 = 3 or 7 | – | No class-A finding from dropping terms. Case 2 describes the grading |
| Redundant terms in keys (8, or 17 with free constants) | Not A: the same function | A form question for the symbolic judge, not shown to matter |
| The material-science term absorbed through the line (refitted reading) | A (secondary reading) | The key minus a term, refitted, fits every point exactly |
| **Chemistry keys are not valid formulas (36 of 36)** | **B: contract violation** | The published key is malformed, and the symbolic judge compares candidates with it |
| Acc_0.1 failing the exact key | Depends on 0/0 | With 0/0 as zero error: 8 training sets and no test or OOD set. Not a defect we can assert without the authors' code |
| **Material science: temperature always 273 + 500·ε** | **For the owner: A or C** | A key-derived alternative (substitution instead of deletion) fits every point. The formula space is undeclared, so the strict reading is C |
| The trajectory domains on one curve | C | No key-derived closed-form alternative |

## 6. Numbers in one place

`aggregate-2026-10-13.json` holds counts only, by domain, for both readings. It is from `term_check.py`'s conventions: "0/0 fails", tied constants, single-start fits. The verifier's alternative numbers are in this file only.

## 7. [Left out.]
