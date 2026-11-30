# H1 mechanism check, part 2 (P9): result (2026-10-07 05:44 EDT)

This reports the check pre-registered in `MECH-H1-P9.md`.

**Timing.**
- The protocol's hash is in `FREEZE-H1-p9.sha256`, commit 1fe71e6, committed at 2026-10-06 23:40:10 EDT.
- The run started 13 s later, at 23:40:23.
- The private repository gives no independent timestamp of the push.

**The run.**
- **Location:** `D:/worldparts-data/h1/mech-p9`, code content hash `42385354902d9fe8`.
- **Pace:** 1 worker throughout, 21,836 s of wall time (6.1 h). The machine was shared with a workflow for part of it.
- **Stop:** the gate's own sequential rule stopped the run at n = 50 realisations.
- **Outputs copied** to `results/mech-p9/`, with SHA-256 hashes:
  - `p9_report.json` (the gate's full report): `2fbda93facc5f288b8fa377ff7be113f7fa859c01bf352de3ef1831cebc9988e`
  - `p9_run.log`: `a5e4c47eef5d7391275ec9ad5b0d99ef1fde315a3a44fb9f8319d51d75db1bd8`
- **The realisation rows** stay on D: (`src/work/checkpoints/dev/ops-f3-002/a000/realisations.jsonl`), SHA-256 `525a74f1f288b4ac9363554ce9c0d14ef823967fe278d62e2126a4d706b301cb`.

**Checked before reading the result.**
- The log says `P9: pairs fitted ['wrong_impeller_or_trim@TP1+throttled_valve']`: the witness pair, and only it.
- There are 17 hypotheses: none, the 15 single faults and the pair.
- The stratum is single.

## Result

| Rule | First check: documented 50 Hz, 16 hypotheses (`MECH-H1-result.md`) | This check: documented 50 Hz plus the witness pair |
|---|---|---|
| oracle answers correctly (≥ 0.95) | 75/75 PASS | **0/50 FAIL**, 95 % CI [0.000, 0.071] |
| label reproduced | 75/75 PASS | 50/50 open |
| R-a answers correctly (≥ 0.90) | 50/50 PASS | **0/50 FAIL**, [0.000, 0.071] |
| R-b answers correctly (≥ 0.90) | 50/50 PASS | **0/50 FAIL**, [0.000, 0.071] |
| naive shortcut fails (≥ 0.70) | 50/50 PASS | 50/50 PASS |
| χ² fit check, median reduced χ² in [0.8, 1.25] | 5,605 (reject) | inf (reject; see "The fit check" below) |
| **Gate** | **reject** (fit check only) | **reject** (oracle, R-a, R-b and the fit check) |

**Reading, as fixed in advance.** Answer rules failed: the oracle, R-a and R-b, by the gate's own sequential rules. So once the witness pair is a candidate, the answer rules reject D1 too, and **P9 is shown to be decisive.**
- **Restricting the hypotheses to the stratum (P9)** was necessary for the answer rules to pass under the documented frequency.
- **By monotonicity** (`MECH-H1-P9.md`), a gate fitting every pair the ticket allows would also reject.

## Also reported (the list fixed in advance)

**The verdicts.**
- On every one of the 50 realisations, the oracle, R-a and R-b all returned the same verdict: identified, faults {wrong_impeller_or_trim, throttled_valve}.
- That is the witness's gold (`LABELS-H1.md`).
- The label rule compares only the verdict's category (identified), which is why it stayed open rather than failing.

**χ² of the witness pair, per realisation** (reduced χ² = χ²/dof):

| Estimator | Median | Range over 50 realisations |
|---|---|---|
| oracle | **1.023** | 0.907–1.135 |
| R-a | 1.407 | 1.241–1.620 |
| R-b | 1.370 | 1.211–1.562 |

- **The oracle's fit is at the noise level,** inside the gate's own fit band [0.8, 1.25].
- **The references sit above 1** because of their form error, as usual.
- **Convergence.** The per-realisation refits of the pair converged by the fitter's own test in 12 % (oracle), 28 % (R-a) and 0 % (R-b) of realisations. An unconverged refit stops above the minimum, so these values are upper bounds: the pair fits at least this well. The verdicts do not depend on this, because the pair was the only candidate fitted on every realisation (next point).

**χ² of the best single fault and of the true hypothesis.**
- **Not refitted on any realisation.** The gate's skip rule (`validation/validate.py`, `_skip_set` and `skip_on_realisation`, threshold Δχ² = 1,000) drops a hypothesis from a realisation's refits when it stays far from the best fit. On D1's expected (Asimov) data the witness pair is the best fit, and its χ² is **7,648,693 below** that of the true single, throttled_valve. Every single fault, the true one included, was far above the threshold.
- So all 16 single-fault hypotheses were skipped, and recorded as χ² = inf, on every realisation, for the oracle and for both references.
- **The first check measured the true single's misfit with the documented frequency directly:** median reduced χ² 5,605.

**The fit check.**
- It reads the oracle's fit of the *true* hypothesis, which the skip rule dropped, so it reports inf here.
- This is not a new measurement. The first check's 5,605 stands.
- A gate that sees only the agent's view does not know which hypothesis is true. Its natural fit check, on the best-fitting candidate, would *pass* here (1.02). Under the agent's view, D1 is rejected because the data support a different answer than the gold, not because nothing fits.

**The screen still labelled the single.** The screen reported `identified ('throttled_valve',); consistent ['throttled_valve']`, although the pair's expected χ² is 7.6 million lower than the single's (`dchi2` in the report).
- **Why:** the screen measures every hypothesis against the gold's own χ². It makes pairs candidates only when every single is excluded *relative to the gold*, and the gold single never is.
- **P10:** this is the truth-anchored screen, a further privileged dependency, found in the code on 2026-10-07 (`validation/diagnosis.py`, `screen_labels`; `validation/seqval.py`, `f3_screen`).
- **Where the failure came from:** only the per-realisation verdicts, which compare against the best fit, saw the pair.

## What this changes

**Two privileged inputs together kept D1 in.**

| What the gate was given | Outcome |
|---|---|
| The privileged frequency (P1) | The fit check was blinded, and every rule passed (the original acceptance) |
| The documented frequency, with the stratum still restricting hypotheses (P9) | Only the fit check rejects; the answer rules still pick the gold single |
| The documented frequency and the one fault pair the ticket allows | The gate's oracle and both references choose the witness's answer in 50 of 50 realisations, and the oracle fits the data at reduced χ² 1.02 |

**Given the agent's view, the gate's own machinery finds the witness.** The paper can say this:

> With the documented frequency and the fault pair the ticket allows, the gate's own oracle and both reference estimators chose the witness's answer on all 50 noise realisations, and the oracle fitted the data at reduced χ² 1.02.

**Remedy.** An agent-view gate must:
- remove P1, P9 and P10;
- fit the hypotheses the ticket allows;
- anchor its screen at the best fit;
- run its fit check on the best-fitting candidate.

The agent-view check proposed in `../paper/DIRECTION-2026-10-07.md` (step 3) follows this.

**Not tested.**
- Whether the pair would beat the gold under the privileged 48 Hz. It is expected not to, since the gold fits at the noise floor there.
- A run with every pair fitted.
- Any clean task.

As pre-registered, this is a one-item, one-pair ablation of the hypothesis set.
