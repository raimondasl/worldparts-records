# Reasoning Gym tsumego: confirmatory results (2026-10-19)

**What this is.** The results of `PROTOCOL.md`, run once by `RUN.md` steps 3-5 at the frozen code.
- **The freeze:** commit 8738014, pushed 2026-10-19 at 16:46 EDT; c3e22e8 then filled its hash into `PROTOCOL.md`.
- **The run:** started 16:46:44 EDT, after the freeze check ("freeze: OK (9 .py files match FREEZE-HASHES.txt)", SAME) and 30 tests passing. It took 10.6 CPU-seconds.
- **Reasoning Gym:** commit 49b0713, its files pinned by git blob id.

**Embargo.** This file and `confirm-out/` hold aggregates only. The item-level files (`items.jsonl`, `certificates.jsonl`, `controls.jsonl`, `positive.json`) stay in `D:\worldparts-data\external\rg-tsumego-work\confirm\`. Nothing item-level goes public before 2026-11-17, or 21 days after the notice is sent, whichever is later (`PROTOCOL.md` section 13). *Dated note, 2026-10-19 (evening): the owner changed the embargo to 2026-11-10, before the notice was sent (`PROTOCOL.md` section 13).*

## 1. The headline

- **Outcome 1 is material.** On Reasoning Gym's own published evaluation sets, the graded key captures nothing in **24 of 100 items (24%; exact 95% interval 16.0%-33.6%)**. All 24 are tsumego easy and hard at `default_seed: 45`, 50 items each.
  - **By setting:** easy 8 of 50 (16%), hard 16 of 50 (32%).
  - **In 19 of the 24, no Black move captures anything.** The item has no correct answer under any of its prompts, yet one move scores 1.0. In the other 5, another move captures, and it scores 0.05.
  - **No item has another move capturing as many stones as the key, or more** (T2 = 0). So the count is the same under both readings of template 2.
  - **All 24 are class B under both readings:** the graded answer is not a correct answer to the declared task.
- **Criterion C2 is material.**
  - A perfect solver, one that does exactly what each prompt asks, can score at most **76.4%** on the published sets (95% interval from the count: 67.0%-84.3%). The margin was a ceiling of 95% or lower.
  - In the worst case it scores 66.9%, because some items have a second correct move that scores 0.05.
  - **By setting:** easy at most 84.2%, hard at most 68.6%.
- **"As declared"** (`PROTOCOL.md` 3.3): under templates 0-1 ("capture some stones"), every capturing move is correct, but only the key scores. Counting those items too, **34 of 100** items are defective as declared.
- **The secondary sample** (seed 50,000; 1,000 items at each setting; 7 hard indices raised): the key captures nothing in **535 of 1,993 (26.8%; 24.9%-28.8%)**, and the ceiling is at most 73.5%. It is reported beside the primary, never pooled.

## 2. Checks

- **Negative controls:** sudoku and mini_sudoku on their published sets, 0 certificates in 200 items, with no errors.
- **Positive controls:** both pass. P1, the constructed fault, has key F5 capturing 0. P0, the clean case, has key F5 capturing 4.
- **The independent verifier** has its own Go rules and its own code path. It agrees on all 2,093 tsumego items, on the 7 generation errors and on all 200 control items: `"all_agree": true`, no problems (`confirm-out/verify.json`).
- **Pipeline checks:** all zero.
- **The mechanism (D5):** in all 24 broken items, the planted group had joined an earlier White stone (24 of 24). In the other 76, it had not. The generator's forced move equals the graded key in all 100.

## 3. Against the predictions (`PROTOCOL.md` section 10)

| Measure | Predicted | Observed | |
|---|---|---|---|
| Outcome 1 on the published sets | about 23 (15-32), material | 24, material | hit |
| of which T1 | all or nearly all | 24 of 24 | hit |
| of which T2 | 0 | 0 | hit |
| As declared | about 29 | 34 | (no range stated) |
| C2 upper ceiling | about 77% (68%-85%), material | 76.4%, material | hit |
| C2 lower ceiling | about 71% | 66.9% | (no range stated) |
| Negative controls | 0 of 200 | 0 of 200 | hit |
| Positive controls | both pass | both pass | hit |
| D5, merged | all | 24 of 24 | hit |
| D6, a published hard index raises | about a 50% chance | none of 50 | (a chance, not a range) |
| Secondary sample | 430-505 of 2,000 (23.4% ± about 2) | 535 of 1,993 (26.8%) | **miss: above the range** |

- **The miss.** The secondary rate is above its predicted range. Development's 23.4% (20.8%-26.1%) lies just below the secondary's interval (24.9%-28.8%), though the two intervals overlap.
- **"Out of line"** (`PROTOCOL.md` 7.3) compares development with the published sets' interval (16.0%-33.6%). By that rule this run is not out of line.
- No explanation is offered. The two samples use different seed ranges of the same generator. Both rates are reported, and neither changes a label.

## 4. Descriptive (reported, not claims)

- **How much the key threatens.** It leaves the adjacent White group with this many liberties, over the 24 broken items:
  - 1 liberty (atari): 7;
  - 2: 8;
  - 3: 6;
  - 4: 1;
  - 5: 2.

  So in 17 of the 24, the key does not even leave White in atari. This bears on the multi-move reading, stated as a limitation in `PROTOCOL.md` 3.4.
- **Positions that cannot occur in a game:** 5 items have a Black group with no liberties, and 1 has a White group with none.
- **Partial credit:** a wrong move gets partial credit on 3 items (2/3 for "D10" when the key is "D1").
- **Formations among the broken items:** L 9, T 8, plus 7.

## 5. What this means for the paper

- **Criterion C1** (an outside gate failure) **is met.** Reasoning Gym's tsumego admits an item when its hidden key is legal (`tsumego.py` L236). It never checks that the key does what the solver is asked. So a quarter of its published evaluation items grade a non-answer as the only correct one.
- **Criterion C2** (the broken items cap what a perfect solver can score) **is met:** at most 76.4% on the published sets.
- **The contrast:** the same suite's sudoku generators check the puzzle the solver sees, and show no defect.

## 6. Next

- **The private notice** (`NOTICE-draft.md`, v2, with these numbers) goes to the Reasoning Gym maintainers. The owner fills in the recipients and the signature and sends it, by about 2026-10-23 and no later than 2026-10-27. Then a `DISCLOSURE-LOG.md` is created here.
- **MuSR team allocation**, the second case, follows under its own protocol.

## Files

In this folder:
- `PROTOCOL.md` (frozen at 8738014), `RUN.md`, `FREEZE-HASHES.txt`;
- `DEV-RESULTS.md` and `dev-out/` (development);
- `confirm-out/summary.json`, `confirm-out/verify.json`, `confirm-out/run-started.json` (aggregates);
- `NOTICE-draft.md`.

Item-level outputs: `D:\worldparts-data\external\rg-tsumego-work\confirm\`.
