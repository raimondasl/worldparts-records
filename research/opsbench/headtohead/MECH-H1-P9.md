# H1 mechanism check, part 2: does the stratum restriction (P9) explain why the answer rules passed? (2026-10-07, written before the run)

**Background.**
- **The first check** (MECH-H1.md and MECH-H1-result.md) fed the pre-fix gate the documented 50 Hz. Every answer rule still passed D1, and only the oracle's fit check rejected it (median reduced χ² 5,605).
- **The code** (MECH-H1-addendum-2026-10-02.md) shows that the gate fits fault pairs only for draws generated as double faults. D1 is a single-fault draw, so its answer rules chose among 16 hypotheses: none plus the single faults.
- **The witness's gold** is a pair, {throttled_valve, wrong_impeller_or_trim} (LABELS-H1.md), which was never a candidate. The agent's ticket, by contrast, says "a pair of faults may be present".

**Question.** Under the documented 50 Hz, once the witness pair is a candidate, do the gate's answer rules still pass D1?

**Owner approval:** 2026-10-07 ("Go ahead with #1").

## Design

**Code.** The ablated pre-fix gate of the first check (`D:/worldparts-data/h1/mech/src`, content hash `700286082e3fa262`) is copied to `D:/worldparts-data/h1/mech-p9/src`. One change is made, active only when the environment variable `P9_PAIRS` is set, in `validation/seqval.py`, `f3_screen`:
- pairs count as fitted (`do_pairs = True`, so `pairs_fitted = True`, and the per-realisation verdicts may admit pairs: `allow_pairs`);
- the pairs fitted are limited to those whose two fault names are listed in `P9_PAIRS`. Here that is `throttled_valve,wrong_impeller_or_trim`, which gives the witness pair alone.

**Unchanged from the first check:** the simulator, the draw (attempt 0: fixed control, direct-on-line, throttled_valve 37.116), the documented-frequency operating log, the truth, every rule and threshold, the seeds and the sequential stopping rule.

**Reuse.** The screen's single-fault fits, the setup and the draw are reused from the first check's checkpoint, which they do not depend on. The references' Asimov fits and all realisation rows are computed again.

**Run.** `headtohead/mech-p9/run_p9.py` calls `validation.seqval.validate_draw` on a fresh checkpoint folder, through the generator's own runtime: courtesy mode, 1 worker while the PC is in use.

## Reading, fixed now

- **Monotonicity.** The verdict of a realisation admits a single fault only if it lies within the rule's margin of the best-fitting candidate (`diagnosis.verdict`). Adding candidates can only lower the best fit, so it can only remove singles from a verdict.
- **If any answer rule fails** (oracle, label, R-a or R-b, by the gate's own sequential rules), then once the witness pair is a candidate, the answer rules reject D1 as well. Restricting the hypotheses to the stratum (P9) was then necessary for them to pass. By monotonicity, the gate with every pair fitted would reject too. **P9 is shown to be decisive.**
- **If every answer rule still passes,** the witness pair does not beat the best single fault by the selection margins. P9 is not shown to be decisive through this pair. A run with every pair fitted would be a further check; it is not run now.

**Also reported:**
- per estimator and realisation, the χ² of the best single, of the witness pair and of the true hypothesis;
- the verdict labels;
- the gate's full report.

**Scope.** Either result is reported. This is a one-item, one-pair ablation of the hypothesis set. It is not arm (a), and it says nothing about clean tasks.
