# H3a: dated amendments

The H3a record (`PREREG-H3A.md`, frozen by `57c1547`, H3a hash `821395d6…1f15`) is never edited after the freeze (2.2.5). Every change goes here as a dated amendment. The H3b record lists each one, and the H3b public entry gives this file's commit.

---

**2026-10-17, amendment 1: two more H3b development runs may pause the sealed runner** (owner decision OD12 (b), 2026-10-17; `H3B-WORKPLAN-2026-10-16.md`, section 4, batch 3). Written before T_R and before the sealed runner exists.

- **What the record says.** Section 9.4.3 names H3b's critical-path development runs, which come first and pause the sealed runner while they run: AV-min calibration (about 8 CPU-hours), the M8 pilot (about 8) and the baselines (about 2). Other development runs wait for the sealed runner.
- **Added to that list:**
  - the AV-min precondition diagnostics (work plan A11; 0–1 CPU-hours);
  - the smoke runs of H3b's reported-run wrappers (work plan A14, E3b, E2c and L9; about 1.5 CPU-hours in all).
- **Removed in effect:** the M8 pilot. The owner moved M8 to stage 2 on 2026-10-17, so it does not run before H3b.
- **Cap.** The H3b development runs that pause the sealed runner add up to at most 18 CPU-hours, the budget of 9.4.3. Any run over about 2 CPU-hours still needs the owner's OK.
- **How a pause is done.**
  1. The owner's session (the one that drafts H3b, not the run operator) creates the `PAUSE` file in the sealed runner's control folder (9.4.2) before such a run, and removes it when the run ends.
  2. It records the times in the H3b run log and tells the owner, who tells the run operator, so that the operator's counts and its "PAUSE file present" line are read correctly.
  3. Nothing else in that folder is opened.
- **Timing.** With the H3a public PR held until Mon 2026-10-19 (owner, 2026-10-17), T_R is 2026-10-20T12:00:00Z. Calibration runs on the night before (about 02:00–10:00Z), so the sealed runner does not yet exist then. The added runs fall on Oct 20–22.
- **Nothing else changes:** no k list, block, job, cap, order, rule for reading the runs, or sealing rule.
