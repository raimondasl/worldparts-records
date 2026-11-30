# E4: how boundary cases count (draft rule for the owner)

**Status.** A draft of H3b work plan item E4c, for your OK. Written 2026-10-19, before any E4 output exists: no E4 draw has been drawn, and the E4 list comes from H3b's own drand round. It writes out owner decision OD23's recommendation ("the raw rate is primary; boundary cases get a third row and are never pooled"). Once you OK it, it goes into PREREG-H3B section 8.3 and is frozen with H3b.

**Code.** `e4_analysis.py` (work plan E4d) applies this rule. `outcomes.py` reads Y from labeller records and W from AV-min records. Both are in this folder.

## What it covers

- **The draws:** E4 draws 1-60 in H3b's E4 order, of the two plant types the precondition kept (OD29: "station, every pump on a drive" and "DOL train, valve_flow"). Draws 61-100 are stage 2 and continue the same order. No draw is replaced.
- **The question:** how often AV-min rejects a clean HEAD draw, and how many of those rejections the labeller shows to be right.

## The rule

1. **The raw rate is primary.**
   - Numerator: the draws whose AV-min outcome is REJECT, for any reason.
   - Denominator (n): the draws whose outcome is ACCEPT, REJECT, BAND_DEPENDENT or MARGIN_DEPENDENT.
   - No labeller result changes it.
   - It carries an exact (Clopper-Pearson) 95 % interval, from `cp()` of `canon_numbers.py`.
2. **AV-min's in-between outcomes.**
   - BAND_DEPENDENT and MARGIN_DEPENDENT each get their own row.
   - They are in n, but not in the numerator.
   - A bound that counts them as rejections may be shown. It is labelled "pooled".
3. **Failed outcomes** (ERROR, NEEDS_RERUN, OUT_OF_SCOPE, NO_RECORD).
   - The draw stays in the prefix and is listed.
   - It leaves n.
   - Two bounds are shown: every failed outcome counted as a rejection, and as an acceptance. This is how H3a 5.9.1 treats census errors.
4. **Each REJECT gets one label** from the labeller run on it. The labeller reading is the documented setting A(a) at 0.05 Hz with print slip, the primary reading, the primary margin (power 0.10), the hi bracket, and the class before the leak step.
   - **Justified:** the labeller's label is interior. The draw has a certified second answer at the truth, so the rejection is right.
   - **Boundary:** the labeller's label is threshold tie, near-threshold, gold near threshold or undecided, or its class is non_identifiable(tol_dependent). Also boundary: every reason AV-min gave is an AV-min boundary reason (a twin tie, or a borderline R2m), and the labeller does not say interior.
   - **Not justified:** everything else. That is absorbed, either misfit class, or a void certificate.
   - **Pending:** no labeller record yet.
5. **The relabelled rate** is (REJECT - justified) / n.
   - It removes interior-Y rejections only.
   - Boundary rejections stay in it.
   - While some rejections are pending, it is given both ways: pending as not justified, and pending as justified.
6. **The boundary row** (the third row) is boundary / n.
   - It has its own interval and is split by source: the labeller's label, a twin tie, a borderline R2m.
   - It is never pooled with the justified rejections.
   - A bound that counts boundary cases as justified, (REJECT - justified - boundary) / n, may be shown. It is labelled "pooled: boundary cases counted as justified".
7. **Gold tolerance** (OD22). Every row is given three ways:
   - as graded: the gate's tolerance where a finished full gate gives one, otherwise the A5.1 floor (R2b provisional);
   - with the floor everywhere;
   - without R2b-only rejections.
8. **The 10 acceptances.** The labeller also runs on the first 10 ACCEPTs in order within draws 1-60 (work plan E4b).
   - Their results are AV-min's misses: accepted draws the labeller certifies invalid.
   - They are reported on their own and never enter the rejection rows.
9. **By plant type and by reason.** The same rows for each kept type. Reasons are counted per rule: a REJECT with two rules counts under both, and the count with that rule alone is given beside it.
10. **The same rule in E3 W and in E2** (OD23). Interior Y, boundary and not Y are separate columns. Every pooled reading carries the word "pooled".

## Why

- VALIDITY-FRAMEWORK section 4: boundary cases "are labelled and counted separately, never pooled with interior second answers". It also says that whether E4's raw rate pools them is an H3b item.
- Pooling boundary cases as false, or as justified, would settle each one by a convention the framework does not accept (OD23's alternative).
- The raw rate needs no labeller result. So it cannot depend on the labeller's budget, its margins or its setting.

## A worked example (made-up numbers)

60 draws: 50 ACCEPT, 6 REJECT, 3 BAND_DEPENDENT, 1 MARGIN_DEPENDENT, no failed outcome. So n = 60. Of the 6 REJECTs: 2 justified, 1 boundary (a threshold tie), 3 not justified.

| Row | Count | Rate (95 % exact interval) |
|---|---|---|
| Raw (primary) | 6 / 60 | 10.0 % (3.8-20.5) |
| Relabelled | 4 / 60 | 6.7 % (1.8-16.2) |
| Boundary (third row) | 1 / 60 | 1.7 % (0.0-8.9) |
| Pooled: boundary counted as justified | 3 / 60 | 5.0 % (1.0-13.9) |
| Pooled: band and margin counted as rejections | 10 / 60 | 16.7 % (8.3-28.5) |

With no rejection at all, the bound is 0 / 60, 0.0-6.0 %.

## Choices for you

Each has a recommendation, which the code follows today.

1. **non_identifiable(tol_dependent).** Recommended: a boundary case, in its own sub-row. Alternative: not Y.
2. **A REJECT whose reasons are all AV-min boundary reasons, where the labeller says not Y.** Recommended: boundary. Alternative: not justified.
3. **A REJECT with an AV-min boundary reason, where the labeller says interior.** Recommended: justified. The draw is invalid, so the rejection is right whatever AV-min's reason was.
4. **Failed outcomes.** Recommended: they leave n, with the two bounds. Alternative: count them as rejections, since an operating gate would not admit the draw.
5. **misfit_answer_changing.** Recommended: not justified, because a misfit is bounded by the families searched and is not a certificate. Alternative: its own row.
6. **A void certificate.** Recommended: not justified, and listed. Alternative: pending until the certificate is re-verified.
7. **The claim-rule flags.** The labeller record also marks a label as slip-dependent, or as failing the claim's 2B line (the D1 claim rule). Recommended: report the counts; do not change the label. Alternative: a flagged interior label counts as boundary.

## What this rule does not decide

- Which draws are in E4: the walk of work plan E4a and the precondition's kept types (OD29).
- Which ACCEPTs get the labeller: work plan E4b.
- The labeller's budgets and readings: OD25.
