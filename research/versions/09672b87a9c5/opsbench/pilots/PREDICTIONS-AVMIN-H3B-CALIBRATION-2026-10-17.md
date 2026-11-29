# AV-min H3b calibration (A8): rules and predictions written before the run (2026-10-17)

**Status.** H3b pre-registration text for work plan items A7 and A11 (`paper/H3B-WORKPLAN-2026-10-16.md`). It is written before any calibration draw exists: k 13500-13999 have never been drawn. It is pushed before the run starts, so its commit time is its timestamp. The placeholders `[filled at the run]` (the commit, the agentview_hash and the run name) are filled once at the run, in a dated note, never by an edit of the rules.
- **2026-10-18 evening: the dated note before the run is section 2.6.** It gives the calibration commit (46a5e82), the agentview_hash, the run name and the checks of section 2.1's list.
- **Frozen predictions.** The predictions were fixed on 2026-10-17 from A6's records at 703108f and the smokes at cb6bfa8 and a50ba13, and revised the same day after two critics' reviews, before the A6 rerun. They are not revised from the A6 rerun at the calibration commit. Any revision is a dated addendum pushed before the run, keeping the old values.
- **Revised 2026-10-17 evening, before the A6 rerun, from the owner's decisions and three development smokes.** The owner took option (a) of section 2.2 and decision (B), and both are built (head 8359d83, agentview_hash 24a30bce4ebcd6affc9e365a414b2b75eb553d023605629aac46e2a1bdc355db). This revision keeps block (a), deletes block (b), adds (B), and revises every prediction the build changes. The old values stand beside the new in section 6.5, with the evidence and its size. The rule above holds: nothing here is revised from the A6 rerun.
- **The revision was reviewed the same evening, before it was pushed.** The review brought it to 8359d83 (the verification of (B)) and to the diagnostics' runner as committed at 837353a. Its main finding: under K5 as approved, the continued-fit diagnostic cannot finish on several kinds of world an outcome can rest on, and such an outcome is then not cleared (section 4.3). That raises the expected exclusions (section 6.5). A dated amendment of K5 is put to the owner (K5a, section 1.1).
- **Revised 2026-10-18, before the A6 rerun, for the owner's decisions of 2026-10-17 (about 22:30 EDT).** These are decisions 1 (the hybrid), 2 (the diagnostics' CPU), 3a (continued_fit's procedure) and 3b (an uncertified profile after a certified reference). They are recorded in section 1.1 and built in the diagnostics' runner at 69bab8b, with the reader at sha256 `553ff61b…`.
  - The revision rewrites section 4.3's continued_fit and certified_reference rows, world by world, as built, and section 4.4's finishing rules.
  - The predictions are revised for the hybrid (section 6.1, and the new column of section 6.5). The hybrid column is now the scored one, as the review's rule said a K5 amendment taken before the run would make it.
  - Every earlier column is kept, and `calib_mc.py --inputs v2` still reproduces the reviewed main block byte for byte.
  - Nothing is revised from the A6 rerun, which has not run.
- **The revision of 2026-10-18 was reviewed the same day, before it was pushed.** The critic's 20 points are applied, and none moves a rule or an input:
  - what is the owner's decision and what is this file's reading of it (section 1.1, with a longer "Open for the owner" list);
  - the dates of the decisions, k13088's tight best (its band refit is not finished, it can be capped), the CPU sum, values quoted as printed, and the by-kind figures, now from a basis script (`basis\calib_bykind.py`);
  - the wording of sections 4.3-4.5 (role numbers, list B's heading, three more failure cases, the test's pin, `version` against commit).
  - No simulated value changed: `calib_mc.py` changed in two comments only, and its outputs are unchanged. Four values are now quoted as printed, where the shorter form could not be settled: P14 2.95 (was "3.0"), P27 0.35 (was "0.4"), the first type's verdict 0.445 / 0.305 / 0.250 (was "0.44 / 0.30 / 0.25") and every station type excluded 0.445 (was "0.45"). Three by-kind figures moved by 0.01 to their closed form (section 6.5).
  - The runner's commit ca5d785 changes a note's text, a docstring and the tests (no bytecode beside the reader; the reader re-pinned). The reader is at sha256 `ebaaee27…` (docstrings and selftest fixtures only; 95 checks, as before).
- **Revised 2026-10-18 (about 01:50 EDT), before the A6 rerun, for the owner's session's reading of decision 1.** The owner's session read decision 1 faithfully as R1-R6 (section 1.1, "The owner's session's reading of decision 1, 2026-10-18"). These readings replace this file's narrower ones. They were then awaiting the owner's confirmation, which the owner gave on 2026-10-18 at about 07:30 EDT (section 1.1).
  - **R1:** every unconverged graded profile point an outcome rests on goes to certified_reference, not continued_fit. **R2:** K5a applies inside certified_reference. **R3:** a point graded again after a certified reference is `done`, noted. **R4:** the rerun file's lines carry `commit`. **R5:** departures 7-11 and the record's own budget cuts stay as built. **R6:** H3a amendment 1's cap counts only the runs that pause H3a's sealed runner (so only runs after T_R).
  - R1-R4 are built in the runner at d76cec5 (on claude/avmin-h3b, not pushed) and in the reader at sha256 `d0165a4f…` (103 checks). Sections 1.1, 2.1, 2.2, 4.3-4.9 and 8 say what changed.
  - **The predictions are not revised.** Sections 2.2 and 6 stay the hybrid as built at 69bab8b, the scored column. R1 and R2 are not simulated here (section 1.1). Nothing is revised from the A6 rerun, which has not run. (Revised later the same day, below.)
- **The build of R1-R4 was reviewed the same day, before it was pushed.** The critic's six points were each checked against the code, and all six are fixed in the runner at fb814f2 (on claude/avmin-h3b, not pushed). The reader is unchanged (`d0165a4f…`). See section 1.1, "The review of the build of R1-R4", and section 4.3.
  - **R2** is now built as its words read. A reference fit is unmoved only when it gave no decrease from where it started (its first call). One that fell and then got stuck is `failed`, as at ca5d785.
  - **R3** lists a point graded again only after a reference was certified at that point's setting. A new unconverged graded point that no certified reference covers is `failed`.
  - **Band targets.** A band target that was not profiled is `not needed` only when the band check no longer rests on it.
  - **Budget cuts.** certified_reference now counts a later stage that the re-decide's CPU budget cut where the record's budget did not.
  - **Failures.** A failure inside the reference fit is now recorded.
  - **The predictions are not revised.** Except for the band-target rule, these changes push toward not clearing, while d76cec5 pushed toward clearing. (They are revised later the same day: the next entry.)
- **Revised 2026-10-18 (later the same morning), before the A6 rerun, for the owner's session's reading of decision 1 (R1-R6) as built at fb814f2.** R1-R6 are recorded in section 1.1 as the owner's session's reading of 2026-10-18 (then awaiting the owner's confirmation; confirmed 2026-10-18, about 07:30 EDT). The points they settle are taken off section 1.1's list "Open for the owner".
  - **The predictions are recomputed for R1 and R2,** with `basis\calib_mc.py --inputs reading` (now the default) and `basis\calib_bykind.py --reading` (section 6.1). Five inputs change, each stated in section 6.1: `P_GP_R` (a MARGIN_DEPENDENT's R2 point, 0.50), `P_GB` (new: the band world graded), `U_CR` (new, R2: 0.20), `C_CR_R`, and `P_NF_R` in place of `P_NF_H`. Every other input is the hybrid's.
  - **The new column of section 6.5, "Reading", is the scored one.** It is for the runner as built at fb814f2, so it followed the owner's confirmation of R1-R3. If they are not confirmed as built, the dated note before the run names the column scored. (Since the revision for the final rules, 2026-10-18, the "Final rules" column is scored: R1-R6 were confirmed as built, and STALL_RULE changed R2's build.)
  - Every earlier column is kept. Every earlier output of `calib_mc.py` and `calib_bykind.py` was reproduced byte for byte with the revised scripts.
  - **Main moves** (hybrid → reading): types excluded 3.6 [3-5] → 3.4 [2-4]; read outcomes that trace 2.95 [0-5] → 3.6 [1-6]; read outcomes not cleared 3.9 [1-6] → 2.6 [0-4]; no station type excluded 0.01 → 0.02. The decide-side values (P1-P13) are unchanged, draw for draw.
  - Sections 1, 2.1, 2.2, 4.3-4.9, 6, 7, 8 and "Files" are brought to R1-R6. Section 4.9: the cap counts only the runs that pause H3a's sealed runner (so only after T_R). The diagnostics' estimate is above the approved 8 CPU-h: about 9 as relayed, and about 10.5 under R1-R2 by this revision's counts (about 10.8 since its review, next entry).
  - Nothing is revised from the A6 rerun, which has not run.
- **The revision for R1-R6 was reviewed the same day, before it was pushed.** The critic's 16 points were each checked against the runner at fb814f2, `calib_mc.py`, `AMENDMENTS-H3A.md` and this file, and all 16 are applied. No scored value and no input of the simulation changes.
  - **Section 4.9's sums.** Under R1-R2 the diagnostics are estimated at about 10.8 CPU-h (7-14), not 10.5. The revision's parts added to 10.7, and continued_fit's second re-decides also repeat the continuation and the later stages (about 0.6 CPU-h, not 0.5). The central estimate was then at about this file's 11 CPU-h line (replaced on 2026-10-18 by the owner's hard limit of 14 CPU-h).
  - **R6's totals** now hold the baselines (about 2 CPU-h). Amendment 1 keeps them on its list of runs that pause the sealed runner, so they count if they run after T_R. With them, about 14-14.5 CPU-h (10-17.5) counts at the 10.8 estimate (12-12.5 without), inside the cap of about 18.
  - **Section 1.1.** Departure 8 was narrowed at fb814f2 after R5 had kept it as built, so it was open again (item 3). Item 4 gained an option: as built at fb814f2, a stall did not finish inside certified_reference (a reference fit still falling by less than `CONV_DCHI2` a call ran to its cap). Both were settled by the owner on 2026-10-18 (departure 8 accepted as narrowed; STALL_RULE).
  - **The model** (section 6.1). Three sensitivity runs of the reading are added, one for each simplification the critic named: the band world graded's points never unmoved, 3.50 types excluded; an R2m target's reference fit finishing as a graded point's, 3.47; an outcome whose certified_reference did not finish traced through the other diagnostics, 3.79 traced against 3.56, with every exclusion unchanged. The scored inputs are kept.
  - **Text.** Departure 14's reason; the wording of `C_CR_R` and `P_NF_R`; k13088's chances; the second re-decide's CPU in list B; where T_R comes from; the commit rule between steps 2 and 5 (R4) and the PAUSE file (R6); and stale phrases.
  - **The runner's docstring** gave departure 5's CPU as "about 8 CPU-h". It is fixed at 60315e8 (on claude/avmin-h3b, not pushed). That commit is text only, so this file's model of the runner at fb814f2 holds for it.
  - Nothing is revised from the A6 rerun, which has not run.
- **Revised 2026-10-18 (the final rules), before the A6 rerun, for the owner's decisions of 2026-10-18.** They are recorded in section 1.1, dated.
  - **About 07:15 EDT:** the diagnostics' CPU is approved up to 14 CPU-h, a hard limit; stalled reference fits are settled as recommended (STALL_RULE, built in the runner at 46a5e82); departures 8 (as narrowed at fb814f2), 13 and 14 are accepted as built.
  - **About 07:30 EDT:** R1-R6 are confirmed, with the re-decided ACCEPT under R1 (afea064, departure 12).
  - **The runner** is at 46a5e82 on claude/avmin-h3b (pushed). Since 60315e8 it carries the final review (afea064, 6adf697, 40ff5bd) and STALL_RULE (46a5e82). The agentview_hash is unchanged. Its test file passes 70 tests with the reader `d0165a4f…` (unchanged).
  - **The predictions are recomputed** with `basis\calib_mc.py --inputs final` (now the default) and `basis\calib_bykind.py --final` (section 6.1). Three inputs change, each stated in section 6.1: `U_CR_F` (0.25), `S_CR` (new, 0.20) and `P_NF_F` (in place of `P_NF_R`). afea064's re-decided ACCEPT is not in the main inputs, because the model does not tell a change's direction. A sensitivity run sizes it.
  - **The new column of section 6.5, "Final rules", is the scored one.** The rules it models are the owner's, confirmed. Every earlier column is kept, and every earlier output of `calib_mc.py` and `calib_bykind.py` was reproduced byte for byte with the revised scripts.
  - **Main moves** (reading → final rules): types excluded 3.4 [2-4] → 3.0 [2-4]; read outcomes that trace 3.6 [1-6] → 4.05 [1-7]; read outcomes not cleared 2.6 [0-4] → 1.0 [0-2]; no station type excluded 0.02 → 0.04. The decide-side values (P1-P13) are unchanged, draw for draw.
  - **Section 4.9:** the diagnostics are estimated at about 9.9 CPU-h (7-13), under the hard limit of 14.
  - Nothing is revised from the A6 rerun, which has not run.

**Rule for lines.** A result is in or out exactly as computed. Closeness to a line is never a finding, in this file or in its results.

**What the author did not do.**
- Did not draw, render, list or open anything with k ≥ 13122 under `D:\worldparts-data`. Did not list `D:\worldparts-data\avmin\avmin-cal` or `bundles\avmin-cal`.
- Every listing of `D:\worldparts-data\avmin\runs\` and `jobs\` used patterns that match only the A6 names of k13062-13121 (`h3b-a6-fresh-20261017-k1306?` to `-k1312[01]`, and `jobs\h3b-a6*`). The revision's smoke read the 20 A6 folders by explicit path, with no listing.
- Ran no AV-min decide, no regrade, no gate run and no diagnostic. Made no git write. Used no network.
- Did not open, list or search the sealed folders of H3a 7.1, the run operator's brief, or PREREG-H3A.md. Ran no seal.py subcommand.
- **The revision (2026-10-17 evening) and its review** read three smoke records and A6's records of k13062-13121 by explicit path, with no listing. They opened nothing under `D:\worldparts-data\census` or `D:\worldparts-data\h2`, and nothing with k ≥ 13122. They ran no decide, regrade, gate run or diagnostic. They ran the selftests of the two scripts and of `calib_mc.py`, and `calib_mc.py` itself, one at a time. They made no git write and used no network.
- **The revision of 2026-10-18** read the three smoke records of section 2.2 again, by explicit path, for their graded profile points and their profiles' reference fits.
  - It opened nothing else under `D:\worldparts-data`: nothing under `census` or `h2`, and nothing with k ≥ 13122 or k < 10000.
  - It ran no decide, regrade, gate run, calibration or diagnostic, and no courtesy run.
  - It ran, one at a time:
    - the selftests of the two scripts and of `calib_mc.py`;
    - the diagnostics' test file (`tests/test_avmin_diagnostics.py`, seconds);
    - `calib_mc.py` itself, in parts of under two minutes each.
  - It made no git write and used no network.
- **Its review (2026-10-18)** read the smoke records of k13088 and k13114 again, by explicit path, for their band checks' refits and the band world graded.
  - It opened nothing else under `D:\worldparts-data`.
  - It ran, one at a time: the selftests of the two scripts and of `calib_mc.py`; the diagnostics' test file; and `basis\calib_bykind.py` (arithmetic on `calib_mc.py`'s inputs, under a second).
  - It ran no decide, regrade, gate run, calibration, diagnostic or courtesy run, and not `calib_mc.py`'s simulation.
  - It made one git commit on the branch (ca5d785, not pushed) and used no network.
- **The revision for the owner's session's reading (2026-10-18)** opened nothing under `D:\worldparts-data`: no record, no draw, nothing with k ≥ 13122 or k < 10000, nothing under `census` or `h2`.
  - It ran no decide, regrade, gate run, calibration, diagnostic or courtesy run, and not `avmin_calibrate.py`.
  - It ran, one at a time: the diagnostics' test file (`tests/test_avmin_diagnostics.py`, seconds); the selftests of the two scripts, of `calib_mc.py` and of `calib_bykind.py`; and the runs of `calib_mc.py` and `calib_bykind.py` that "Files" documents, to check their outputs are unchanged.
  - It made one git commit on the branch (d76cec5, not pushed) and used no network.
- **The review of the build of R1-R4 (2026-10-18)** opened nothing under `D:\worldparts-data`.
  - It ran no decide, regrade, gate run, calibration, diagnostic or courtesy run, and not `avmin_calibrate.py`.
  - It ran, one at a time:
    - the diagnostics' test file (seconds);
    - the selftests of the reader (103 checks), of the classifier (33) and of `calib_mc.py`;
    - `calib_bykind.py`, which matches `calib_bykind.out.txt` byte for byte.
  - It did not run `calib_mc.py`'s simulation again. No script and no input changed (their sha256 values were checked).
  - It read `agentview/fit/interval.py` (`hyd_interval`, `interval_stage`), `agentview/decide/band.py` (`band_check`, `band_unneeded`) and `agentview/decide/pipeline.py` (`band_outcome`), read only.
  - It made one git commit on the branch (fb814f2, not pushed) and used no network.
- **The revision for R1-R6 (2026-10-18, later)** opened nothing under `D:\worldparts-data`: no record, no draw, nothing with k ≥ 13122 or k < 10000, nothing under `census` or `h2`. The smokes' facts it uses are this file's (sections 2.2 and 4.8).
  - It ran no decide, regrade, gate run, calibration, diagnostic or courtesy run, and not `avmin_calibrate.py`.
  - It ran, one at a time (the simulation's runs and the test file at idle priority):
    - the selftests of the reader (103 checks), of the classifier (33), of `calib_mc.py` and of `calib_bykind.py` (new);
    - the diagnostics' test file (`tests/test_avmin_diagnostics.py`, seconds);
    - `calib_mc.py`'s documented runs, in parts of under two minutes each: every earlier output reproduced byte for byte, then the reading's output;
    - `calib_bykind.py`, its earlier output reproduced byte for byte, then the reading's.
  - It read `C:\Users\raimo\world-model\reports\opsbench\paper\AMENDMENTS-H3A.md` (amendment 1). It did not open PREREG-H3A.md.
  - It made no git write (the runner is unchanged at fb814f2) and used no network.
- **The review of the revision for R1-R6 (2026-10-18)** opened nothing under `D:\worldparts-data`: no record, no draw, nothing with k ≥ 13122 or k < 10000, nothing under `census` or `h2`.
  - It ran no decide, regrade, gate run, calibration, diagnostic or courtesy run, and not `avmin_calibrate.py`.
  - It ran, one at a time, at idle priority:
    - the diagnostics' test file (65 passed, at 60315e8);
    - the selftests of the reader (103 checks), of the classifier (33), of `calib_mc.py` and of `calib_bykind.py`;
    - `calib_mc.py`'s documented runs, in parts of under two minutes each: the reading's (with its three new sensitivity runs), the hybrid's, v2's with k5a, and v1's;
    - `calib_bykind.py`, both of its documented runs.
  - It read `AMENDMENTS-H3A.md` again (amendment 1). It did not open PREREG-H3A.md.
  - It made one git commit on the branch (60315e8, the runner's docstring; not pushed) and used no network.
- **The revision for the final rules (2026-10-18)** opened nothing under `D:\worldparts-data`: no record, no draw, nothing with k ≥ 13122 or k < 10000, nothing under `census` or `h2`.
  - It ran no decide, regrade, gate run, calibration, diagnostic or courtesy run, and not `avmin_calibrate.py`.
  - It ran, one at a time, at idle priority with BLAS at 1 thread, Python with `-I -B`:
    - the selftests of the reader (103 checks), of the classifier (33), of `calib_mc.py` and of `calib_bykind.py`;
    - the diagnostics' test file once (70 passed, at 46a5e82);
    - `calib_mc.py`'s documented runs, in parts of under two minutes each: every earlier output reproduced byte for byte, then the final rules' output;
    - `calib_bykind.py`, its two earlier outputs reproduced byte for byte, then the final rules'.
  - It read the runner's changes since 60315e8 with `git show`, `git diff` and `git log` in the opsbench worktree, read only. It made no git write anywhere, and used no network. No `__pycache__` was left in `final-B` or `final-B\basis` (checked).

**What the author used.**
- The work plan (whole): A5, A7-A12, OD7-OD12, OD29, section 4 batches 2-3, and the critic's points in section 9.
- The A6 results note (whole; sections 9-10 for the defects, the known issues and what A7 and A11 must say): then in the worktree `_work/avmin-a6-note/opsbench/pilots/RESULTS-AVMIN-H3B-A6-2026-10-17.md`, which no longer exists. The note is now merged at `C:\Users\raimo\world-model\reports\opsbench\pilots\RESULTS-AVMIN-H3B-A6-2026-10-17.md` (path updated at the revision for the final rules, 2026-10-18).
- `AVMIN.md` at a50ba13: sections 14, 15, 17j, 17k (with the A6 fixes and their review), 18, 19 and 21. For option (a) only: AVMIN.md and the code at e1610e5, and the worktree's uncommitted diff on top of it, read with `git show` and `git diff` (read only).
- The code at a50ba13 (branch `claude/avmin-h3b`): `research/avmin_calibrate.py` (the walk), `research/avmin_tfit_rule.py`, `research/avmin_regrade.py` (`--t-fit`, `regrade_line`), the gate options of `research/avmin_harness.py`, and in `agentview/`: `decide/pipeline.py` (`band_outcome`, `documented_outcome`, `documented_flags`, `margin_verdict`), parts of `decide/band.py`, `fit/search.py` (the pair rule and `screened`), `fit/classes.py` (twins and boundary refits), the module constants of `fit/` and the options of `__main__.py`. Generator source for the walk's probabilities: `generators/train.py` line 76, `opsim/design.py` lines 177 and 381-382, `generators/station.py` lines 207-216 and 336-355. `opsim.faults.VOCABULARY` (its m_min values, by one import).
- The earlier predictions file `pilots/PREDICTIONS-AVMIN-FRESH2-2026-10-10.md`, for its form, and `pilots/RESULTS-AVMIN-FRESH2-2026-10-10.md` (its miss count and first-contact R1s).
- The frozen classifier `pilots/predictions-avmin-fresh-2026-10-08/classify_rejects.py` (sha256 `b0a320cd…ea154e9b`) and the proposed one with its check, in the session scratchpad `h3b-prep/avmin/classifier/`.
- Development records of the fresh block only (k13062-13121): the 20 A6 records (`runs\h3b-a6-fresh-20261017-k<k>\`: results.jsonl and decision.json), A6's jobs file, runner log and predictions file, and the pump tables of their rendered bundles (`bundles\calib\k<k>\r1\tables\pump_sets.csv`), read by the development check of section 4.8.
- The two critics' reviews of the first draft and their tools (the probe scripts, and `sens_mc.py` for the simulation's sensitivity). Every point is taken, or answered with a reason where it is not.
- Two memory notes, for how to run Python on this PC.
- **For the revision (2026-10-17 evening):**
  - `AVMIN.md` at 9dca24f: section 17k, "The world R2 grades" (with its reviews and verification) and "Continued fits" (with "Review of (B)" and "For the precondition"), section 10's record of `continued_fits`, and section 19's rows.
  - The code at 9dca24f, read only: `decide/pipeline.py` (`continue_fits`, `CONT_RULE`, `full_pass`, `_margin_comp`), `fit/classes.py` (`threshold_twins`), and the changes since a50ba13 of `research/avmin_calibrate.py` and `research/avmin_regrade.py` (`git diff`).
  - The A6 note's dated entry, section 10.1 (the go conditions revised before the rerun), in the worktree `C:\Users\raimo\world-model\_work\avmin-calib-pred`.
  - Three development smoke records (fresh block, not the A6 rerun): `D:\worldparts-data\avmin\runs\h3b-ga-smoke-20261017-k13075\new__k13075\decision.json` (at e1610e5), and `h3b-gb-smoke-20261017-k13114\new__k13114\` and `h3b-gb-smoke-20261017-k13088\new__k13088\` (at 9237e05). A6's records of the same three draws, for their cost.
  - The owner's decisions of 2026-10-17, as relayed from the owner's session: (a) taken; (B) taken and built; K1-K9 approved as written; the diagnostics' CPU approved.
  - **For the review (2026-10-17, late evening):** the critic's review of the draft; `AVMIN.md` and `decide/pipeline.py` (`continue_fits`, `graded_world`, `documented_flags`) at 8359d83, with `fit/interval.py` (how a profile point ends) and `fit/lm.py` (its stops); the diagnostics' runner `research/avmin_diagnostics.py` and `tests/test_avmin_diagnostics.py` at 837353a (commits 6db06d2, 45e5ca7, 837353a), read with `git show`; the graded profile points and band worlds of the three smoke records.
- **For the revision of 2026-10-18:**
  - The owner's decisions of 2026-10-17 (about 22:30 EDT), as relayed from the owner's session: "hybrid, yes to 8 CPU-h, 3a yes, 3b finished".
  - The runner's build of them, at 229a6b0 and 69bab8b: its report, its docstring (decisions, departures 1-13, "not cleared by construction"), `resting_on`, `cr_targets`, the status rules, `CertifiedReference`, and the test file's agreement tests.
  - The reader at sha256 `553ff61b…`: its docstring, `continued_fit_worlds`, `certified_reference_targets`, `applicable`, and the commit checks.
  - `agentview/fit/interval.py` at 8359d83: `profile_1d`'s "best refit" and reference fits. Read only.
  - The three smoke records' graded profile points, their profiles' points (`at`, `ended`, `stop`), `stopped_on_margin`, and their band checks' graded worlds.
  - **For its review (2026-10-18):** the critic's review; the runner at 69bab8b (`CertifiedReference`, `_refit_end`, `_start_end`, `_end_in`), its tests' `_reader`, and the reader's docstrings and selftest; the band checks of k13088 and k13114 (each refit's starts and rounds, and k13088's band world graded, point 9).
- **For the revision for the owner's session's reading (2026-10-18):**
  - The owner's session's reading of decision 1, R1-R6 (2026-10-18, about 01:50 EDT), as relayed, with what the owner was told before deciding (section 1.1).
  - `C:\Users\raimo\world-model\reports\opsbench\paper\AMENDMENTS-H3A.md` (amendment 1: its cap, and T_R). PREREG-H3A.md was not opened.
  - The runner and its tests at ca5d785, and `agentview/decide/band.py` (`lowest_world_found`, `lowest_band_world`, `band_check`), `agentview/decide/pipeline.py` (`band_outcome`, `documented_flags`) and `agentview/fit/interval.py` (`profile_1d`, `hyd_interval`) at that commit, read only.
- **For the revision for R1-R6 (2026-10-18, later):**
  - R1-R6 as relayed from the owner's session, with what the owner was told before deciding (section 1.1).
  - The runner at fb814f2, read only: its docstring (R1-R5, departures 3, 8, 12 and 14, the status rules of certified_reference and of the second re-decide). The reader's `graded_points` (sha256 `d0165a4f…`).
  - `AMENDMENTS-H3A.md`, amendment 1: its cap, its list of runs, and its "Timing" line, which gives T_R.
  - The smokes' graded points, band worlds and first calls as this file records them (sections 2.2, 4.8 and 6.1). No record was read again.
- **For the review of the revision for R1-R6 (2026-10-18):**
  - The critic's review of that revision (16 points).
  - The runner at fb814f2, read only: its docstring (departures 5, 8 and 14) and `CertifiedReference.hyd_interval` (how a reference fit's loop ends, and the CPU it gives back).
  - `calib_mc.py`'s `_read_r` (the reading's model), and the reader's `load_rerun` and `same_commit` (one `--expect-commit` for both kinds of line).
  - `AMENDMENTS-H3A.md`, amendment 1: its list of runs (the baselines kept, M8 removed), "How a pause is done" and "Timing".
- **For the revision for the final rules (2026-10-18):**
  - The owner's decisions of 2026-10-18, as relayed from the owner's session: about 07:15 EDT (the diagnostics' CPU, STALL_RULE, departures 8, 13 and 14, and the request for R1-R6's meaning) and about 07:30 EDT (R1-R6 confirmed, the re-decided ACCEPT under R1 included).
  - The runner at 46a5e82, read only: `git log 60315e8..46a5e82`, and `git diff 60315e8..46a5e82 -- research/avmin_diagnostics.py` (its docstring, R1-R2, departures 3, 5, 8 and 12-14, `STALL_RULE`, `CertifiedReference.hyd_interval`, `_certified`, `_own_points`, `_cr_points`, `_end_in`, `replay_check`, `cmd_run`'s `cpu_s`). AVMIN.md at 40ff5bd and the compare tool at 6adf697 were not read.
  - The smokes' first calls and graded points as this file records them (sections 2.2, 4.8 and 6.1). No record was read again.
  - Where section 10.1 of the A6 note now is: committed as 15d1fa7 on the worldparts-research branch `claude/avmin-h3b-calibration-predictions` (checked by the owner's session: the commit is on `origin/claude/avmin-h3b-calibration-predictions`, pushed 2026-10-18 06:00 EDT).

---

## 1. In short

- **The run.** One walk, `--calibration-from 13500 --calibration-n 30 --no-gate-tol`, at the calibration commit `[filled at the run]`. N = 30 supported draws (stations and direct-on-line trains), about k13502-k13582. R1 runs at the default T_fit 1.5; the calibrated T_fit is applied afterwards by `avmin_regrade.py --t-fit`.
- **The rules.** The T_fit rule of OD8 (grid {1.25, 1.5, 2, 3}, rate 0.05, no floor, cap 3). DET_W 0.2 kept (OD7 (a)). Every other section-19 row frozen as built (OD9), listed with its values in section 3.
- **The precondition (OD11 (c)).** The calibration draws' own REJECT, BAND_DEPENDENT and MARGIN_DEPENDENT outcomes are read. One traces to a known AV-min defect when a pre-registered diagnostic changes its decision. A plant type is excluded from H3b if any of its outcomes traces (PLAN's rule). The test is in section 4. Its transcription is `precondition_read.py`.
- **The classifier.** A new transcription with R2m ("not determinable", with subtypes), "band-dependent" and "margin-dependent" categories. Its transcription is `classify_rejects.py` (section 5).
- **The owner's decisions (2026-10-17).** Option (a) of section 2.2 is taken: R2 on the main reading grades the lowest world of the best world's class that the decide found. Decision (B) is taken and built: the decide continues the full pass's worlds that stopped on their Jacobian budget. Section 2.2 holds both, and block (b) is deleted.
- **The owner's decisions on the diagnostics (2026-10-17, about 22:30 EDT; section 1.1).**
  - Decision 1 is the hybrid. K5a's ends finish, and an R2b graded at an unconverged profile point goes to certified_reference instead of continued_fit.
  - Decision 2 approves the diagnostics' CPU, about 8 CPU-h (5-11).
  - Decision 3a approves continued_fit's procedure as restated.
  - Decision 3b: a certified reference whose reference converged, but whose profile is uncertified again, is finished.
  - The runner builds them at 69bab8b (section 4.3). Its commit ca5d785 changes only a note's text, a docstring and its tests.
  - Where this file reads the decisions beyond their words, it says so (section 1.1). The points the owner has settled since are marked there with their dates.
- **The owner's session's reading of decision 1 (2026-10-18, about 01:50 EDT; section 1.1),** confirmed by the owner on 2026-10-18 at about 07:30 EDT, with the re-decided ACCEPT under R1 (afea064). It replaces this file's narrower readings.
  - R1: every unconverged graded profile point an outcome rests on goes to certified_reference, not continued_fit: an R2b's (as before), a MARGIN_DEPENDENT's R2 point, the band world graded at a profile point, an R2b read from its reason's fields, the re-decide's own new point (inside continued_fit's account), and (afea064) the world R2 graded below the best world when the re-decide's outcome is an ACCEPT that rests on a new unconverged point.
  - R2: K5a applies inside certified_reference. A reference fit that does not move from where it started is unmoved: `done`, noted. At fb814f2 this meant a first call with no decrease. Since STALL_RULE (46a5e82) it means a fit that ends less than `CONV_DCHI2` below its start.
  - R3: a point graded again at an unconverged point after a certified reference is `done`, noted. Since fb814f2 this needs a reference certified at that point's setting; since 46a5e82 a stalled reference counts too. R4: the rerun file's lines carry `commit`, which the reader checks.
  - R5: the runner's departures 7-11 and the record's own budget cuts stay as built. R6: H3a amendment 1's cap counts only the runs that pause H3a's sealed runner (so only runs after T_R, 2026-10-20 12:00Z): the diagnostics and the wrapper smokes (and the baselines, if they run after T_R), not the A6 rerun or the calibration.
  - R1-R4 are built in the runner (d76cec5, reviewed at fb814f2, final at 46a5e82) and the reader (`d0165a4f…`).
- **The owner's decisions of 2026-10-18 (about 07:15 EDT; section 1.1).**
  - **The diagnostics' CPU** is approved up to 14 CPU-h. The owner's session treats 14 as a hard limit: no new diagnostic line starts once the diagnostics' total passes 14 CPU-h. An outcome left unread then counts as NOT CLEARED (K6).
  - **STALL_RULE** (stalled reference fits, as recommended; built at 46a5e82). Inside certified_reference, a call that falls by less than `CONV_DCHI2` (0.02), or gives no decrease, ends the reference fit.
    - A fit that ended less than `CONV_DCHI2` below its start is unmoved (R2): the frozen profile stands.
    - A fit that fell further is `stalled`: its lowest reference is kept (not converged), the frozen profile runs from it, and the decide regrades. It is finished (`done`), noted, whether or not that profile certifies. A point graded again after it is R3's.
    - A fit still falling by 0.02 or more a call when its cap stops it is `unresolved`.
  - **Departures 8** (as narrowed at fb814f2), **13 and 14** are accepted as built.
  - **The predictions below are recomputed for these rules** (the final rules; section 6.1). The reading's values, scored until then, and the earlier columns are kept in section 6.5.
- **Main predictions at this build** (revised 2026-10-18 for the final rules: R1-R6 as confirmed and STALL_RULE, as built at 46a5e82; scored. The reading's, the hybrid's and the earlier values are in section 6.5).
  - ACCEPT 16.0 [12-21] of 30, of which 11.7 [8-16] censored. REJECT 8.8 [5-12]. MARGIN_DEPENDENT 3.4 [1-5]. BAND_DEPENDENT 1.8 [0-3]. Neither the decisions nor the readings change a decide, so these are the reviewed values, draw for draw.
  - T_fit 1.25, with probability 0.83. The cap binds with probability 0.11 (two or more draws above 3, as on FRESH2's first contact).
  - CPU 7.3 CPU-h (10-90 %: 5.7-9.1) for the job, with (B)'s continued fits. It passes 9 CPU-h, where the runner pauses, with probability 0.11.
  - **The diagnostics' CPU** is estimated at about 9.9 CPU-h (7-13) under the final rules, below the hard limit of 14 CPU-h (section 4.9). The estimates before were about 8 CPU-h (5-11) when decision 2 approved it, about 9 under the hybrid, and about 10.8 (7-14) under the reading.
    - STALL_RULE ends most reference fits that do not converge before their cap, and saves most certified_reference reruns. afea064's re-decided ACCEPT adds a few second re-decides.
    - The top of the range, 13, is below the limit. How likely the limit is to bind is not estimated: the estimate is a judgment, not simulated. If it binds, the outcomes left unread are NOT CLEARED, which only adds exclusions.
    - By R6 the diagnostics count toward H3a amendment 1's cap, with the wrapper smokes, and with the baselines if those run after T_R; the A6 rerun and the calibration do not.
  - **The precondition will likely exclude most plant types, mostly by FAIL now.** About 4.05 of the about 14 read outcomes are expected to trace (80 %: 1-7), and about 1.0 not to be cleared (0-2). The expected number of excluded types is 3.0 of 5 [2-4]. The chance that no station type is excluded is 0.04.
  - **What STALL_RULE moves** (reading → final rules; section 6.5, by kind in closed form):
    - A reference fit that falls and then stalls or sticks now finishes, and so does one that ends within `CONV_DCHI2` of its start. So a graded point's reference fit finishes with about 0.95 in place of 0.7. Read outcomes not cleared: 2.57 → 1.02 (R2b 0.69 → 0.24, MARGIN_DEPENDENT 0.59 → 0.205, BAND_DEPENDENT 0.49 → 0.18).
    - A stalled reference can change the decision, as a converged one can: the decide regrades from it. Traced 3.56 → 4.05. Most of the fall in exclusions is NOT CLEARED, and FAIL rises (0.503 → 0.544 on stations with every pump on a drive).
    - k13088's band world graded (point 9, a stalled reference fit) now finishes: its next call most likely falls a little, which is unmoved under STALL_RULE.
    - afea064's re-decided ACCEPT is not in the main inputs. Its sensitivity run moves traced 4.05 → 3.98 and types excluded 3.02 → 3.00.
  - **What R1 and R2 moved before** (hybrid → reading, revision of 2026-10-18, later; section 6.5, by kind in closed form):
    - A MARGIN_DEPENDENT's R2 graded point is certified_reference's (R1), where continued_fit could not finish it. MARGIN_DEPENDENT outcomes not cleared: 1.58 → 0.59.
    - A reference fit stuck at its first call finishes (R2). So a graded point finishes with about 0.7 in place of 0.5. R2b outcomes not cleared: 0.92 → 0.69.
    - The band world graded is certified_reference's too (R1). Under the hybrid a stalled reference fit there finished by stalling again in continued_fit. Now its reference fit must converge or be unmoved, and an outcome resting on two graded points needs both. That pushes the other way: with R1 alone (no R2) the expected exclusions are 3.64, a little above the hybrid's 3.60.
    - More references converge, so certified_reference changes more decisions: traced 2.95 → 3.56.
  - **These rest on judged rates** for diagnostics that have run on no record (section 6.1). The largest moves in the final rules' sensitivity runs (types excluded, against 3.02):
    - a reference fit from a graded point converging less often (`F_CR` 0.25, so 0.30 does not finish): 3.37;
    - half the stalled share (`S_CR` 0.10, so 0.15 does not finish): 3.17;
    - a certified or stalled reference changing the decision half as often: 2.88; or with 0.5 on R2b, MARGIN_DEPENDENT and BAND_DEPENDENT: 3.18;
    - every reference fit from a graded point finishing (`S_CR` 0.25): 2.95; the band world graded never a target: 2.90;
    - half the trace rates: 2.41.
  - **The model's simplifications** (section 6.1): the band world graded's reference fit mostly unmoved (a stalled fit's next call falls a little), 3.01 types excluded; an R2m target's reference fit finishing as a graded point's, 3.04; an outcome whose certified_reference did not finish traced through continued_fit and pairs_all, the same 3.02 (traced 4.09); afea064's re-decided ACCEPT, 3.00 (traced 3.98).
  - The A6 note's risk for stations acted through known issue 2 (best worlds that stopped on their budget). At this build the decide continues those worlds itself. On the two smoked draws the best worlds were stuck and stalled at once. The continued-fit diagnostic, the same procedure with raised caps, would then stall on the best world too, and a stall counts as finished (K5).
  - **On both smokes the R2b rests on a graded profile point** (rule (a)) that neither the decide nor continued_fit continues. Under the hybrid, certified_reference takes such a point: a free reference fit from it, to convergence. As built at 69bab8b, a reference fit that stops with no decrease, or that its cap stops, left the outcome not cleared. Under the reading (R2, as built at fb814f2), one that gave no decrease at its first call was unmoved and finished, but one that fell first and then got stuck, or kept falling slowly to its cap, did not. **Since STALL_RULE (owner decision of 2026-10-18, built at 46a5e82)** both finish: a stall or a stick after a fall keeps the lowest reference and regrades from it, and a fit that ends within `CONV_DCHI2` of its start is unmoved. Only a fit still falling by 0.02 or more a call at its doubled cap, or one that fails, leaves the outcome not cleared. Under R1, k13088's band world graded (point 9, a stalled reference fit) is a second graded point of the same outcome. Its next call most likely falls a little, which STALL_RULE counts as unmoved (section 6.1). What moved outcomes on the smokes was rule (a) and the band check. Two draws are a small sample.

### 1.1 Choices this file makes (approved by the owner, 2026-10-17)

The owner decisions (OD7, OD8, OD8b, OD9, OD11) leave these open. This file makes each choice below. Each is in force unless the owner changes it in a dated commit before the run.

**2026-10-17 (owner): K1-K9 are approved as written.** The revision of that evening changes none of them. K5 and K9 are read with section 4.3's continued_fit as revised: the decide's own continuation, with the caps of K9's table.

**2026-10-17, about 22:30 EDT (owner): decisions 1, 2, 3a and 3b.** They answer the points below. The diagnostics' runner builds them at 229a6b0 and its review at 69bab8b (section 4.3).
- **Decision 1: the hybrid rule** for worlds the frozen continuation cannot move (K5a, taken as part of the hybrid).
  - These ends count as finished, with nothing changed (the runner's end `unmoved`):
    - a world stuck ("no decrease at a fresh Jacobian");
    - a continuation round that crossed into another class ("crossed");
    - a converged round that was not kept ("converged, not kept (above the lowest round)");
    - a threshold twin;
    - an expected Δχ² refit whose result was not used.
  - Failures (exceptions, errors) and CPU caps still do not finish.
  - **The profile-point route.** K5a's profile-point line (a profile point's own stop finishing) is replaced: where the outcome's R2b (rule (a)) graded a profile point below the best world (`readings[<primary>].graded_world` with `below` > 0) whose fit did not converge, the certified-reference procedure applies to that magnitude:
    - a free reference fit from that point to convergence (decide's own reference fit, as certified_reference already makes for R2m);
    - then the frozen profile search from the certified reference;
    - then decide's rules, so R2 grades again at the lowest world found.
  - That replaces continued_fit for that world.
  - **This file's and the runner's reading until 2026-10-18, not the owner's words:** a graded profile point other than an R2b's `graded_world` (a MARGIN_DEPENDENT's R2 graded point, the band world graded, an R2b read from its reason's fields) does not finish either and stays continued_fit's, which cannot finish it (section 4.3, "Not cleared by construction"). **Replaced by the owner's session's reading of decision 1, 2026-10-18 (R1, below).**
  - K5a as proposed (below) also counted a profile point that ended by its profile's own stop ("inside" or "far") as finished. The hybrid does not: for an R2b's graded point it runs certified_reference instead.
- **Decision 2: the diagnostics' CPU** of about 8 CPU-h (5-11) is approved ("yes to 8 CPU-h"), each diagnostic's replay of the decide included. It counts toward H3a amendment 1's cap of about 18 CPU-h (section 4.9).
- **Decision 3a: continued_fit's procedure as restated is approved:** the frozen decide re-run with its round caps raised, in one CPU account of the diagnostic's cap (2,700 CPU-s; 5,400 on the rerun) that starts where the replay ends.
- **Decision 3b: a certified_reference whose reference converged, but whose profile from it is still uncertified, counts as finished** (`done`), with a note in the line (`after_certified` false).

**2026-10-18, about 01:50 EDT: the owner's session's reading of decision 1, 2026-10-18** (relayed from the owner's session; **confirmed by the owner on 2026-10-18 at about 07:30 EDT**, with the re-decided ACCEPT under R1: below, "The owner's decisions of 2026-10-18"). It reads decision 1 faithfully, and it replaces this file's narrower readings (above) and those of the runner at 69bab8b. R1-R6 below are recorded as relayed. The revision of 2026-10-18 (later) took the points they settle off the list "Open for the owner" below, and recomputed the predictions for R1 and R2 (section 6.1).
- **What the owner was told before deciding** (2026-10-17): "For a graded profile point, refit freely from that point to convergence (the certified-reference procedure), instead of counting it as finished" and "K5a: the procedure can't move them, the same logic as 'a stall counts as finished'".
- **R1. Every graded profile point an outcome rests on goes to certified_reference, not continued_fit:**
  - an R2b's `graded_world` below the best world (as decision 1 says);
  - a MARGIN_DEPENDENT's R2 graded point (`graded_world` below the best world, not converged);
  - the band check's graded band world when it is a profile point at the band (below the tight best, not converged), at the second-answer band setting;
  - an R2b read from its reason's `graded_*` fields alone;
  - the re-decide's own R2b graded at a new unconverged profile point (departure 12), inside continued_fit's account;
  - **added at the revision for the final rules (2026-10-18; built at afea064, departure 12; the owner's session's reading under R1, confirmed by the owner with R1-R6 at about 07:30 EDT):** the re-decide's own ACCEPT, censored or not, whose world R2 graded lies below the best world and did not converge. It goes to certified_reference inside continued_fit's account, in the second re-decide, as the other new points do (`_own_points`). Taken at face value it would trace at once on a point whose χ² is only an upper bound (k13075's smoke pattern).
- **R2. K5a applies inside certified_reference.** A reference fit from a graded point (or from a profile's lowest point) that stops with no decrease from where it started is unmoved: finished (`done`), noted. Failures (exceptions, a point that does not replay) and CPU caps still do not finish. (Since STALL_RULE, 2026-10-18: a fit that ends less than `CONV_DCHI2` below its start is unmoved, and one that fell further and then stalled or stuck is `stalled`, finished. Below, "The owner's decisions of 2026-10-18".)
- **R3. "R2 graded again" at an unconverged point after a certified reference counts as `done`, noted.** It was this file's and the runner's reading of decision 1; it is kept, now under this reading.
- **R4. The rerun file's lines carry `commit`,** and the reader checks it, as it checks the diagnostics lines (section 4.5).
- **R5. Departures 7-11 and the record's own budget cuts stay as built.** They are listed in section 4.3.
- **R6. H3a amendment 1's cap (about 18 CPU-h) counts only the runs that pause H3a's sealed runner.** That runner starts at T_R, 2026-10-20T12:00Z (PREREG-H3A, as `AMENDMENTS-H3A.md` cites it; see the next line).
  - As read at this revision: amendment 1 gives T_R, 2026-10-20T12:00:00Z, in its "Timing" line, with the H3a public PR held until Mon 2026-10-19 (owner, 2026-10-17). It cites PREREG-H3A's section 9.4.3 for its list of runs. PREREG-H3A itself was not opened.
  - The A6 rerun (Sun Oct 18, night) and the calibration (planned Oct 20, about 02:00-10:00Z) run before T_R, so they do not count.
  - The diagnostics (about 9 CPU-h, 6-12) and the wrapper smokes (about 1-1.5 CPU-h) do (section 4.9).
  - As read at the review of 2026-10-18: amendment 1 also keeps the baselines (about 2 CPU-h) on its list of runs that pause the sealed runner (it removes only M8). So they count too if they run after T_R. Their timing is not fixed here.
  - The diagnostics' estimate, about 9 CPU-h, was above the approved 8. That was an item for the owner's confirmation, not a breach: the approval was "yes to 8 CPU-h" for an estimate (section 4.9). **Settled on 2026-10-18, about 07:15 EDT:** the owner approved up to 14 CPU-h, a hard limit (below).
  - The revision for R1-R6 counted about 10.8 CPU-h (7-14) for the diagnostics under R1-R2 (about 10.5 until its review corrected the sum). With the wrapper smokes, about 12-12.5 CPU-h (8-15.5) would count toward the cap of about 18, and about 14-14.5 (10-17.5) with the baselines if they run after T_R.
  - **Under the final rules (2026-10-18)** the diagnostics are estimated at about 9.9 CPU-h (7-13). With the wrapper smokes, about 11-11.5 CPU-h (8-14.5) counts toward the cap, and about 13-13.5 (10-16.5) with the baselines if they run after T_R. At the hard limit of 14, the totals are about 15-15.5 and 17-17.5, inside the cap of about 18 (section 4.9).
- **How R1-R4 are built** (runner d76cec5; reader `d0165a4f…`; section 4.3). Where the readings' words leave a choice, the build's choice is named here. R1-R6 were confirmed by the owner on 2026-10-18 (about 07:30 EDT); the build's choices that remain open are in "Open for the owner", item 1:
  - **The reader stays the definition.** Its new `graded_points` lists each unconverged graded profile point an outcome rests on, with its kind, magnitude, index and χ². `certified_reference_targets` takes them all, and `continued_fit_worlds` names none. The runner's `graded_points`, `cr_targets` and `resting_on` transcribe them. The tests check them against the reader on 27 hand cases and 3,000 random records.
  - **The band world graded** is a target when it is not the tight best: `lowest_band_world` then gives a point below the tight best. The tight best itself, graded, stays continued_fit's (the tight best's role).
  - **R1's last item** is built as a second re-decide in continued_fit's own process: the same overrides and continuation, with certified_reference's extension on the new points, drawing on the account (departure 12, as revised).
    - It runs only when the first re-decide replayed and every other world the line counts finished. Otherwise the points are listed, not run, and the line's status is its other worlds'.
    - The same rule covers the re-decide's own MARGIN_DEPENDENT R2 point and band world graded, which R1 names only for the R2b. continued_fit no longer counts them, so without it they would not be read. This is the build's reading.
    - It costs a second replay of the search on such a line. That was not in section 4.9's estimate; since the revision of 2026-10-18 (later) it is (about 0.6 CPU-h since its review: the second replay, the continuation and later stages again, and its reference fits; about 0.8 under the final rules, with afea064's ACCEPT lines).
    - **Since afea064** it also runs on a re-decide whose outcome is an ACCEPT graded at a new unconverged point below its best world (R1's list above; confirmed by the owner with R1-R6).
  - **R2** is built on the branch that was `failed`. A reference fit counts as unmoved when it gives no decrease from where it started, that is, from the graded point or from the profile's lowest point (its first call). The frozen profile stands: no profile is run from an uncertified reference. (Since STALL_RULE, 46a5e82: unmoved means ending less than `CONV_DCHI2` below the start, and the frozen profile does run from a stalled reference, below.)
    - **At d76cec5**, a fit that fell over earlier calls and then got stuck was unmoved too. That was the build's choice.
    - **From its review (fb814f2) to 46a5e82**, such a fit was `failed`, as at ca5d785, because it decreased from where it started. The line gives how far it fell (`fell`).
    - The other option was to keep the lower reference and run the frozen profile from it. **The owner took it on 2026-10-18 (STALL_RULE, below).**
    - **At fb814f2 a stall did not finish** (found at the review of the revision for R1-R6): a fit still falling by less than `CONV_DCHI2` a call ran to its cap. **Settled by STALL_RULE (2026-10-18):** such a call now ends the fit.
  - **R3** covers the band check's grade at the second-answer band as well as R2's.
    - **Since the review (fb814f2)**, R3 is read at the setting of a reference that the same decide certified. Certified means its reference fit converged and the frozen profile ran from it. Since STALL_RULE (46a5e82) a stalled reference from which the frozen profile ran counts too (`_certified`).
    - It then covers whatever world or magnitude R2 (or the band check) grades at that setting, as R3's words ("R2 graded again … after a certified reference") read.
    - An unmoved fit (R2) certifies nothing. When the same point is graded again, it is listed under its target, as unmoved.
    - A new unconverged graded point at a setting with no certified reference is not R3. It is `failed`: R1 makes it certified_reference's, and no further pass on it is built.
    - The narrower reading, the same world and magnitude only, is for the owner.
    - At d76cec5, every point that continued_fit's second re-decide graded was listed as R3, and certified_reference did not read its own re-decide's new points.
  - **R4:** the reader refuses a rerun line without a git commit name (hex, at least 7 characters), and with `--expect-commit` one at another commit. The runner refuses such a line too, and writes its commit into the line's `base` (`rerun_commit`).
  - **An R2b read from its reason's fields** keeps the first version's words for its "why", now under certified_reference, with the reading named after them.
- **The review of the build of R1-R4** (2026-10-18; the runner at fb814f2, whose test file passes 65 tests; the reader unchanged). Each of the critic's six points was checked against the code, and each is fixed:
  1. **R2 was built wider than its words** (major). Fixed as described above under R2.
  2. **New unconverged graded points that no certified reference covered counted as finished.** In continued_fit's second re-decide every such point was listed as R3, and certified_reference did not read its own re-decide's points at all. Fixed in both, as described above under R3 (`_cr_points`).
  3. **A band target that the second re-decide legitimately no longer profiled was `failed`.** This happens when the decision changed and no band check ran. It is now read as departure 8 reads it: `not needed` when the band check no longer rests on it.
  4. **certified_reference made every unprofiled band target `not needed` without checking why, and ignored budget cuts.**
     - An unprofiled band target is now `not needed` only when the band check did not run, is "not needed" or "slip-dependent", or rests on another tight best. It is `capped` when the CPU budget stopped the band check's fits, and `failed` otherwise.
     - A later stage that the re-decide's CPU budget cut, where the record's did not, now counts as `capped` (departure 14).
     - The record's own cuts, repeated, are listed and not counted. The re-decide runs at the record's own budget, so those cuts would repeat on both attempts (the doubled cap applies to the reference fits only). Counting them would change list D for every record with a budget cut (R5).
     - The critic's form, counting every cut as continued_fit does, was the other option. The owner accepted departure 14 as built on 2026-10-18 (below).
  5. **An exception inside the reference fit's continuation left its world with no end.** The resulting KeyError lost the line's record. The world is now `not continued` with its cause, and the decide's own handling follows. A world with no end counts as failed.
  6. **R3's labels were wrong.** In the second re-decide, an unmoved fit's point and the record's own point were labelled R3, and an R2m target's certified reference wrote no `graded_after`. Fixed: `graded_after` is written on every target, and `r3` and the note only after a certified reference.
  - **Direction.** Every change except point 3 pushes toward not clearing, where d76cec5 pushed toward clearing. Point 3 lets a second re-decide's changed decision trace instead of failing.
- **The predictions at the review of the build (fb814f2) were not revised for R1-R2.** Sections 2.2 and 6 stayed the hybrid as built at 69bab8b. The nearest simulated case was section 6.1's sensitivity run with certified_reference also on a MARGIN_DEPENDENT's R2 point and on the band world graded: 3.36 traced, 3.41 types excluded, 0.019 for no station type. That run did not hold R2, the band world graded as a second point of the same outcome, or the re-decide's own new point.
- **Revised 2026-10-18 (later): the predictions are recomputed for R1-R2** as built at fb814f2 (section 6.1, `calib_mc.py --inputs reading`), as a dated revision before the run that keeps every earlier column (section 6.5).
  - The changed inputs: `P_GP_R` (a MARGIN_DEPENDENT's R2 point, 0.50), `P_GB` (new: the band world graded), `U_CR` (new, R2: a reference fit stuck at its first call, 0.20 of the graded points), `C_CR_R` (a change on a MARGIN_DEPENDENT, and on an R2m or R2a/R3 through the band), and `P_NF_R` (in place of `P_NF_H`: what no diagnostic can finish as built). The R2b read from its reason's fields gives no route: no record of this build is such a record.
  - The "Reading" column was the scored one until the revision for the final rules (below). It followed the owner's confirmation of R1-R3 as built. If the owner confirmed them otherwise, the dated note before the run would name the column scored, or bring a dated revision.
  - Main values: 3.6 traced, 3.4 types excluded [2-4], 0.02 for no station type, 2.6 not cleared (the hybrid's: 2.95, 3.6, 0.01 and 3.9).

**2026-10-18 (owner): the owner's decisions of 2026-10-18** (relayed from the owner's session).
- **About 07:15 EDT.**
  1. **The diagnostics' CPU is approved up to 14 CPU-h.** The owner noted "this keeps rising and rising". The owner's session treats 14 as a hard limit: no new diagnostic line starts once the diagnostics' total passes 14 CPU-h. An outcome left unread then counts as NOT CLEARED (K6). This replaces this file's reading of decision 2, under which the owner would have been asked before the diagnostics passed 11 CPU-h (section 4.9).
  2. **Stalled reference fits** (item 4's stall option and its "fell then stuck" option, of the list "Open for the owner" before this revision): **approved as recommended**, and built at 46a5e82 as `STALL_RULE`:
     - inside certified_reference, a call that falls by less than `CONV_DCHI2` (0.02), or gives no decrease, ends the reference fit;
     - a fit that ended less than `CONV_DCHI2` below its start is unmoved (R2): finished, the frozen profile stands;
     - a fit that fell further is `stalled`: its lowest reference is kept (not converged), the frozen profile runs from it, and the decide regrades. It is finished (`done`), noted, whether or not that profile certifies;
     - a point graded again after a stalled reference is R3's (`done`, noted);
     - a fit still falling by 0.02 or more a call when its cap stops it is `unresolved`.
  3. **Departures 8 (as narrowed at fb814f2), 13 and 14 are accepted as built** (section 4.3).
  4. **R1-R6:** the owner asked what they are, and the owner's session explained them (about 07:15 EDT).
- **About 07:30 EDT: R1-R6 are confirmed by the owner,** with the re-decided ACCEPT under R1 (afea064, departure 12; R1's list above). So the readings recorded above under R1-R6 are the owner's, and the "Final rules" column of section 6.5 is the scored one.
- **The runner at 46a5e82** (section 4.3) builds these rules, after the final review of 60315e8 (afea064, 6adf697, 40ff5bd). The final review's changes to the runner (afea064):
  - the re-decide's own ACCEPT graded at a new unconverged profile point below the best world goes to certified_reference inside continued_fit's account, in the second re-decide (`_own_points`, departure 12);
  - `replay_check` counts a round 1 that is the full pass's own refit, set aside, among the full pass's fits, so its prefix is right;
  - a frozen profile that the CPU budget (or, inside continued_fit, its account) cut is `capped`, not `failed`;
  - a band check whose fits stopped before its table (or before a band refit) gives `capped` ends for its tight best (or that refit), when the CPU budget or its steps stopped them;
  - pairs_all's `cpu_s` includes the decide's own CPU (`decide_cpu_s`), which runs in a subprocess the runner's clock does not see;
  - `CONT_BUDGET_S`'s text: 1,200 CPU-s from the stage's start, after which the decide's budget is extended by the CPU the stage used.
  - 6adf697 changes the compare tool and its tests, and 40ff5bd AVMIN.md. Neither touches the runner.
- **Revised 2026-10-18 (the final rules): the predictions are recomputed** for STALL_RULE (section 6.1, `calib_mc.py --inputs final`), as a dated revision before the run that keeps every earlier column (section 6.5).
  - The changed inputs: `U_CR_F` 0.25 (unmoved: a fit that ends less than `CONV_DCHI2` below its start; the reading's `U_CR` 0.20 held a first call with no decrease only), `S_CR` 0.20 (new: stalled, finished, and able to change the decision), and `P_NF_F` (in place of `P_NF_R`: its second re-decide's points now finish more often). A graded point's reference fit now fails to finish with 0.05, against 0.30.
  - afea064's re-decided ACCEPT is not in the main inputs, because the model does not tell a change's direction. A sensitivity run sizes it: traced 4.05 → 3.98, types excluded 3.02 → 3.00, not cleared unchanged at 1.02 (section 6.1).
  - The "Final rules" column is the scored one.
  - Main values: 4.05 traced [1-7], 3.0 types excluded [2-4], 0.04 for no station type, 1.0 not cleared [0-2] (the reading's: 3.6, 3.4, 0.02 and 2.6).

**Put to the owner at the review (2026-10-17, late evening), and answered by decisions 1 and 3a above:**
- **continued_fit's procedure was restated after the approval** to follow the decide at the calibration commit. The first version said "from the projected point in the whole box". The revision's draft said "inside the shrunk box". At 8359d83 a round goes on from its refit's point in the world's own box. Section 4.3 now also states, world by world, what the diagnostic does and which ends finish, as the runner at 837353a does it. These restatements need the owner's dated OK.
- **K5 has a gap at this build** (section 4.3). Under K5 as approved, the diagnostic cannot finish on these worlds, so an outcome that rests on one is not cleared and excludes its type:
  - a graded profile point that ended by its profile's own rule;
  - a threshold twin;
  - a continuation that ends "crossed" or "converged, not kept";
  - an expected Δχ² entry whose refit was not used;
  - a band check whose fits failed.
  - This needs no defect to be shown. On both smoked R2b draws the graded world was such a point.
- **Proposed amendment K5a** (put to the owner; on 2026-10-17 taken as part of the hybrid, decision 1, without its profile-point line): in addition to K5, a world counts as finished when the frozen procedure, run with the diagnostic's raised caps, ends it in one of these ways:
  - on "no decrease at a fresh Jacobian";
  - "crossed" (the world's own class keeps its lowest world);
  - "converged, not kept";
  - as a profile point that ended by its profile's own stop ("inside" or "far");
  - as a threshold twin;
  - as an expected Δχ² entry whose refit was not used.
  - A failure (an exception, a decide with no record) and a cap that stops a world (the account, a round cap, a profile point's "round cap") still do not finish.
  - K5a needs the runner's status rules to follow it (at 837353a each of these is `failed`).
  - Under K5a the predictions would be those of section 6.5's "K5a" column.
  - The other remedy, continuing such worlds by a procedure of their own (a twin fitted from its point; a profile point refitted with its magnitude held), needs new runner code. Its predictions are also in section 6.5.

| # | Choice | Where | The other reading |
|---|---|---|---|
| K1 | A counted draw with no finite χ²_ν (R0, R4, ERROR, OUT_OF_SCOPE, NO_RECORD) is left out of the T_fit rule's n (`--missing exclude`) | 3.1 | Count it as above every grid value (`--missing above`), which raises T_fit to make room for a crash |
| K2 | Such a draw is a new-defect outcome: it fails its plant type with no diagnostic | 4.1 | Read it as not cleared, or leave it out of the precondition |
| K3 | A changed reason with the same decision does not trace; it is reported | 4.4 | Any change of reason traces (k13064's R2a label would then exclude its type) |
| K4 | pairs_all applies only where the pair stage ran under the pair rule and its screen left a pair unfitted. Where a single passed the fit check, `--pairs all` would make pairs candidates: the relative parsimony reading, not a test of a defect | 4.3 | Run `--pairs all` on every read outcome |
| K5 | A continued fit that stalls (its χ² falls by less than `CONV_DCHI2` 0.02 over a round) counts as finished. OD11 says "to convergence" | 4.3 | Only a converged fit finishes; a stalled one is not cleared |
| K6 | NOT CLEARED excludes its type. A type still NOT READ at the final check (Sat Oct 24, 12:00Z) is NOT CLEARED | 4.6 | Keep a NOT CLEARED type, stated as not shown |
| K7 | The five types split by archetype, control and the drive pattern. The template (k mod 8) decides nothing, so a trace on a two-fault station excludes the single-fault stations of its type too. OD29 lists "Doubles" and "P1 on a drive" as exclusions, which these types do not split. A12 allows the template as an exclusion field. The reader reports both splits, so OD29 can use them | 4.6 | Split each station type by template, or by P1's drive (cells of 1-5 draws) |
| K8 | "Not determinable" is R2m's own category (AVMIN.md §17j left this open) | 5.2, C5 | Keep R2m under "other" |
| K9 | The diagnostics' caps and stops (section 4.3's table) | 4.3 | Other caps; a cap is not a calibrated value |
| K5a | **Owner decision 1, 2026-10-17 (the hybrid).** Besides K5, an end the frozen procedure repeats finishes (the runner's `unmoved`): "no decrease at a fresh Jacobian", "crossed", "converged, not kept", a threshold twin, an expected Δχ² refit not used. An R2b's unconverged graded profile point below the best world goes to certified_reference. No graded profile point counts as finished. **The owner's session's reading, 2026-10-18 (confirmed by the owner, 2026-10-18, about 07:30 EDT):** every unconverged graded profile point an outcome rests on goes to certified_reference (R1), and K5a applies there too: a reference fit that stops with no decrease from where it started is unmoved (R2). **Owner decision of 2026-10-18 (STALL_RULE):** K5 and K5a inside certified_reference: a fit that ends less than `CONV_DCHI2` below its start is unmoved, and one that fell further and then stalled or stuck is `stalled`, finished, with the frozen profile run from its lowest reference | 4.3, 4.4 | K5 alone (as approved the same day, before the decision); or K5a as proposed, with a profile point's own stop counted as finished; or the hybrid as built at 69bab8b (only an R2b's `graded_world` to certified_reference, no K5a there) |

**Open for the owner** (for the dated note before the run; none is in force unless taken in a dated commit before the run).

**2026-10-18 (later): the points the owner's session's reading settles are taken off this list.** They stay recorded under R1-R6 above (then for the owner's dated confirmation with them; confirmed on 2026-10-18, about 07:30 EDT). R5 settled the runner's departures 7-11, whether `expected_one`'s rounds are raised (departure 11) and the record's own budget cuts, all as built (departure 8 as it read when R5 was given, at ca5d785; narrowed since at fb814f2: item 3 below). R1 settled where a MARGIN_DEPENDENT's R2 graded point, the band world graded, an R2b read from its reason's fields and the re-decide's own new point go (departure 12, as revised). R2 settled K5a inside certified_reference, R3 a point graded again after a certified reference, R4 the rerun file's `commit`, and R6 whether the A6 rerun counts toward H3a amendment 1's cap.

**2026-10-18 (the final rules): the points the owner's decisions of 2026-10-18 settle are taken off this list** (above, "The owner's decisions of 2026-10-18"). Before this revision the list had five items:
- item 1, R1-R6 themselves and which column is scored: **confirmed** (about 07:30 EDT), with the re-decided ACCEPT under R1; the "Final rules" column is scored;
- item 2, the diagnostics' CPU (an estimate above the approved 8 CPU-h, and this file's 11 CPU-h line): **settled** (about 07:15 EDT): up to 14 CPU-h, a hard limit;
- item 3, departures 8 (as narrowed at fb814f2), 13 and 14: **accepted as built** (about 07:15 EDT);
- item 4's points "a fit that fell first and then got stuck" and "a stall inside certified_reference": **settled** by STALL_RULE (about 07:15 EDT);
- item 5, the revised predictions' new inputs: kept below, with this revision's.

What stays open:
1. **The build's choices where the words of R1-R4 leave room** (section 1.1, "How R1-R4 are built", and its review). *Correction by the owner's session, 2026-10-18 about 12:00 EDT:* the first four were put to the owner before the decisions of 2026-10-18 and are settled. The owner's session explained R1 to the owner as covering "new points the diagnostic's own re-decide produces (now including a re-decided ACCEPT)", which R1's confirmation (07:30) took. The owner's answer "Accepted" (07:15) took, among the items put as "accept as built", "'graded again' is read by setting, and a new graded point with no certified reference counts as failed". So, as built and settled:
   - continued_fit's second re-decide for the re-decide's own new points, and its CPU (a second replay, and the continuation and later stages again; in section 4.9's estimate, about 0.8 CPU-h under the final rules);
   - the same rule for the re-decide's own MARGIN_DEPENDENT R2 point and band world graded, which R1 names for the R2b only;
   - R3 is read at the setting level (any point graded at the setting of a certified or, since STALL_RULE, stalled reference), and covers the band check's grade at the second-answer band. The other option: the same world and magnitude only;
   - a new unconverged graded point that no certified (or stalled) reference covers is `failed`. The other option: a further certified_reference pass on it;
   - **Still open, new at afea064** (the runner's departure 12; put to the owner on 2026-10-18 about 12:00 EDT): an R2m of the re-decide's own outcome, on an undecided or uncertified interval, is not read for certified_reference (the re-decide's outcome has no `cr_targets`). As built, such a line finishes on its other worlds, so a re-decide that changes a MARGIN_DEPENDENT or BAND_DEPENDENT into a REJECT on R2m traces without a certified reference. That direction can only add a trace, and the route needs the decision to change into an R2m, which the model gives no weight. The as-built rule is in force unless the owner rules otherwise in a dated commit before the run.
2. **The revised predictions' new inputs** (section 6.1; this file's judgments, stated for the record: they need no owner decision): `P_GB`, `U_CR`, and the new parts of `C_CR_R` and `P_NF_R` (revision for R1-R6), and `U_CR_F`, `S_CR` and `P_NF_F` (revision for the final rules). They are judgments on two smoked draws, as the hybrid's were. The sensitivity runs size them and the model's simplifications (section 6.1); they change no scored value.

---

## 2. The run

### 2.1 Code, options and command

- **Code.** Opsbench branch `claude/avmin-h3b`, commit `[filled at the run]`, agentview_hash `[filled at the run]`.
  - When this file was first written, the branch head was a50ba13 (agentview_hash e867c58c…).
  - **At the revision of 2026-10-17 evening the agentview code is that of 8359d83** (agentview_hash 24a30bce4ebcd6affc9e365a414b2b75eb553d023605629aac46e2a1bdc355db). Since a50ba13 it carries the owner's two decisions of 2026-10-17 (section 2.2):
    - rule (a): e1610e5, 565c45f and 123df84;
    - (B): 9237e05, d3996a6, 9dca24f (its review), and 8359d83 (its verification: rounds in the world's own box, a crossing ends the world, `ended` says when a converged round was not kept, A11's list keyed on `converged`).
    - The revision's draft described 9dca24f (agentview_hash 393462b4c71f01235a3b69d006925249d368c5fac3e6bbe83f4b168b82a64126).
  - At the review the branch head was 837353a. Its three newest commits (6db06d2, 45e5ca7, 837353a) add the diagnostics' runner, `research/avmin_diagnostics.py`, and its tests. They touch no file under `agentview/`, so the agentview_hash is 8359d83's.
  - **At the revision of 2026-10-18 the branch head is 69bab8b** (69bab8b53c9f87888309ab78e4ee8bbf516762d9).
    - Its two newest commits change only the runner and its tests: 229a6b0 builds the owner's decisions 1, 3a and 3b, and 69bab8b is its review.
    - Nothing under `agentview/` or `opsim/` has changed since 8359d83, so the agentview_hash is still `24a30bce4ebcd6affc9e365a414b2b75eb553d023605629aac46e2a1bdc355db`.
  - **At the review of that revision (2026-10-18) the branch head is ca5d785** (ca5d7856fb0e5f46f8c45556e147022d72ecee78; not pushed). It changes a note's text and a docstring of the runner, and its tests (no bytecode beside the reader; the reader re-pinned). It touches nothing under `agentview/` or `opsim/`, so the agentview_hash is unchanged. The runner's rules are 69bab8b's.
  - **At the revision for the owner's session's reading (2026-10-18) the branch head is d76cec5** (d76cec55f28286ce75ccfaca25fa75ab26969e4d; not pushed). It builds R1-R4 (section 1.1) in the runner and its tests only. It touches nothing under `agentview/` or `opsim/`, so the agentview_hash is still `24a30bce4ebcd6affc9e365a414b2b75eb553d023605629aac46e2a1bdc355db`.
  - **At the review of that build (2026-10-18), the branch head is fb814f2** (fb814f276bd2850a98170bd449c4bebf0848d889; not pushed).
    - It changes only the runner's status rules and its tests (section 1.1, "The review of the build of R1-R4").
    - It touches nothing under `agentview/` or `opsim/`, so the agentview_hash is unchanged.
  - **At the revision for R1-R6 (2026-10-18, later) the branch head is still fb814f2** (fb814f276bd2850a98170bd449c4bebf0848d889; not pushed; working tree clean). This revision changes no code on the branch.
    - The runner, `research/avmin_diagnostics.py`: sha256 `982367ba39615c4ea30276543b5dbc6e5b4430520830aab2a490b6022b37e4c2`. Its tests, `tests/test_avmin_diagnostics.py`: `290e8ca4892fb10a2582f36d8e2f035c6c725a367b3a6a6e32b0b519852a3506` (65 passed, rerun at this revision).
    - The reader it is tested against, `precondition_read.py` beside this file: sha256 `d0165a4f0bd245d5fdc728022324e5e021319283801eeed76ea28fb04dc6e6fe` (the test file pins it; 103 selftest checks, rerun at this revision).
    - agentview_hash `24a30bce4ebcd6affc9e365a414b2b75eb553d023605629aac46e2a1bdc355db`, unchanged since 8359d83.
  - **At the review of the revision for R1-R6 (2026-10-18) the branch head is 60315e8** (60315e83cfdf63b03e2df6c5957109122b33e9f5; not pushed; working tree clean).
    - It changes only departure 5's text in the runner's docstring: its CPU estimate, "about 8 CPU-h", now reads about 9 under the hybrid and about 10.8 under R1-R2 (section 4.9). No rule, status or output changes, so the predictions' model of the runner at fb814f2 holds for it.
    - The runner: sha256 `395246cf97768a411bed8f14daef0f1b4c125bd993e2696cf72be474f66f0531`. Its tests are unchanged (`290e8ca4…2a3506`; 65 passed, rerun at 60315e8). The reader is unchanged (`d0165a4f…`; 103 selftest checks, rerun).
    - Nothing under `agentview/` or `opsim/` has changed since 8359d83, so the agentview_hash is still `24a30bce4ebcd6affc9e365a414b2b75eb553d023605629aac46e2a1bdc355db`.
  - **At the revision for the final rules (2026-10-18) the branch head is 46a5e82** (46a5e823059ed0756a20a97b8dfcf3aa588406d1; pushed: `origin/claude/avmin-h3b` is at the same commit; working tree clean).
    - Its four commits since 60315e8: afea064 (the final review of the runner, section 1.1), 6adf697 (the compare tool reads the A6b rerun's go conditions, with tests), 40ff5bd (AVMIN.md) and 46a5e82 (STALL_RULE, the owner's decision of 2026-10-18: the runner, its tests and three lines of AVMIN.md).
    - The runner, `research/avmin_diagnostics.py`: sha256 `b3df42dcb0bff5be1a5b77fc7bfc40f5d63cb6ba1987e0e426a9224549203ddf`. Its tests, `tests/test_avmin_diagnostics.py`: `95f309248f5bdd63b96a43ba61bcf1a48b8f191c98335108397a8eb9d688660f` (70 passed, run once at this revision). Both checked against the working tree and against `git show 46a5e82:<path>`.
    - The reader is unchanged (`d0165a4f…`; the test file pins it; 103 selftest checks, rerun).
    - The four commits touch nothing under `agentview/` or `opsim/` (`git diff --stat 60315e8..46a5e82`: AVMIN.md, the compare tool, the runner and two test files). So the agentview_hash is still `24a30bce4ebcd6affc9e365a414b2b75eb553d023605629aac46e2a1bdc355db`.
  - The calibration commit is not yet fixed. Then come the A6 rerun at the commit that freezes the build, and its go conditions as revised (A6 note section 10.1).
  - The calibration commit becomes AV-min's frozen commit (PLAN 1.5). Any later change to `agentview/`, `families.json` or the harness's gold, tol or grading code forces a calibration rerun (A15). This file's rules apply to such a rerun unchanged, under a new run name. Its predictions are not scored again.
- **Command** (from the worktree root, by the owner's session, as A6 was run):
  `$PY -B -P research/avmin_calibrate.py --name h3b-a8-calibration-[filled at the run] --calibration-from 13500 --calibration-n 30 --no-gate-tol`
- **Options.** Every decide default, none passed:
  - `--setting documented` with `--refit-readings off`: the documented reading alone. The wide and narrow refits do not run.
  - `--magnitude-interval on`, `--interval-early-stop on`, `--interval-margin-stop on`, `--pairs auto`, `--batch-jacobian on`, `--short-singles on`.
  - `--budget-cpu-s 2700`. The band check runs until the search's CPU clock passes max(2,700, that clock when the check starts) + 900 CPU-s (`BAND_BUDGET_S`).
  - No `--t-fit`: R1 runs at the default 1.5 (OD8b).
- **The harness's gate tol is off** (`--no-gate-tol`; and `--no-gate-lookup` in the regrade, section 2.5). Pickled draws keep the floor tol. So every gold has the A5.1 floor tol, and every R2b is provisional (marked `provisional_R2b`). The options make this certain. It no longer rests on `gate_run.py`'s guard or on the rule proposed for the H3b record in AVMIN.md section 17j.
- **Before the run.** Each of these must hold:
  1. This file and its two scripts are pushed. The scripts' sha256 values are in "Files" below.
  2. The calibration commit carries rule (a) and (B) as section 2.2 and AVMIN.md section 17k describe them at 8359d83. Block (b) was deleted on 2026-10-17 (section 2.2's dated line). A change to either rule after this revision gets a dated note in this file before the run, saying what it changes in section 2.2 and section 6.5.
  3. The A6 rerun of the fresh block at the calibration commit has met the go conditions of the A6 note as revised in its dated entry, section 10.1 (2026-10-17 evening; listed in section 2.2). That entry was uncommitted when the earlier revisions were written. At the revision for the final rules it is committed as 15d1fa7 on the worldparts-research branch `claude/avmin-h3b-calibration-predictions` (pushed 2026-10-18 06:00 EDT; section 2.2). The dated note before the run names the commit its go conditions are read at. The rerun is the regression check (section 4.8).
  4. The `--setting both` regression decide and the slow gold-blind test pass at that commit. The slow test now also compares `continued_fits`.
  5. The diagnostics' code (section 4.3: `research/avmin_diagnostics.py`, on the branch since 6db06d2; at 837353a at the review, at 69bab8b at the revision of 2026-10-18, at ca5d785 at its review, at d76cec5 for the owner's session's reading, at fb814f2 at its review and at the revision for R1-R6, sha256 `982367ba…37e4c2`, and at 60315e8 at that revision's review (departure 5's docstring only), sha256 `395246cf…f0531`, and at 46a5e82 at the revision for the final rules (the final review and STALL_RULE), sha256 `b3df42dc…203ddf`; [its commit and hash: filled before the run]) is committed and hashed, tested on the A6 rerun's records only (development). Its commit and hash are in this file's dated note, with its departures from section 4.3's wording. A calibration run of the runner refuses uncommitted changes in `agentview/`, in its own files and in `opsim/` (departure 13).
  6. The owner has answered section 1.1's points: the restated procedure, and K5a (taken, or K5 kept as approved). A K5a taken brings a dated revision of sections 2.2 and 6.
     - **Answered 2026-10-17, about 22:30 EDT** (section 1.1): decision 3a approves the restated procedure. Decision 1 takes K5a as part of the hybrid, and sends an R2b's graded point to certified_reference.
     - **The dated revision is this one (2026-10-18):** sections 1.1, 2.2, 4.3, 4.4, 4.9, 6.1 and 6.5. Its review the same day changed no rule or input.
     - **2026-10-18, about 01:50 EDT:** the owner's session's reading of decision 1 (R1-R6, section 1.1) replaced this file's narrower readings. R1-R4 are built at d76cec5 and fb814f2. The revision of 2026-10-18 (later) recomputes sections 2.2 and 6 for R1-R2.
     - **2026-10-18, about 07:15 and 07:30 EDT (owner):** the diagnostics' CPU up to 14 CPU-h (a hard limit), STALL_RULE, departures 8, 13 and 14 as built, and R1-R6 confirmed (section 1.1). STALL_RULE is built at 46a5e82. The revision for the final rules recomputes sections 2.2 and 6 for them.
     - Section 1.1's points still open (its list "Open for the owner") are for the owner, before the run.
- **After the run, before any output is opened:** the labeller hash is pushed (OD6, strict).

### 2.2 The owner's decisions: the world R2 grades (a), and continued fits (B)

**2026-10-17 (owner): option (a) of this section is taken. Block (a) is kept and block (b) is deleted.** The owner also took decision (B) the same day, and it is built. The first version's two blocks had their own predictions. Those values are kept, not scored, in section 6.5. AVMIN.md at the calibration commit (section 17k, "The world R2 grades" and "Continued fits") is authoritative where it says more than this section. The items that depend on neither decision are in section 6.2.

> **RULE (a): R2 ON THE MAIN READING (the kept block).**
>
> **The rule.** On the main reading (documented/ticket at the EN 50160 band), R2 grades the lowest world of the best world's class that the decide found.
> - That world is the best world, or a point of its own magnitude profile (step 7) with a lower hydraulic χ²: a refit of its point, a point with a magnitude held, or the reference fit.
> - Only points whose answer is the best world's and whose record gives every magnitude of its world are taken. Points are compared by the hydraulic χ², strictly, with no noise floor. The UV lamp's magnitude is the best world's.
> - This is the rule the band check applies at the band since the A6 fixes.
> - **The labeller reading** of the primary setting is graded by the same rule (565c45f). On a UV train it reads the profile of the hydraulic world it shares with the ticket reading (`profile_owner`, 123df84).
> - **"Found" means found by the profiles,** which stop by their own rules. `profiled` and `cut` name hydraulic magnitudes only. A profile the CPU budget cut, or that failed, keeps no points. The record names it (`cut`), and a flag says when an R2b was graded after a cut.
> - **A profile point is not refitted further.** It ends by its profile's own rule: "converged", "inside" (within the profile's line; the graded points below the best world on all three smokes, none converged, ended so), "stalled", "far" or "round cap" (`fit/interval.py`; the point's `ended`).
>
> **The build.** e1610e5 (the rule); 565c45f (its review: the R2b fields, the old grade kept, the labeller reading, `profiled` and `cut`); 123df84 (its verification: `profile_owner`, provenance fields, the compare tool).
>
> **The record.**
> - `readings[<primary>/ticket].graded_world` and `readings[<primary>/labeller].graded_world`: `id`, `of`, `at`, `chi2`, `below`, `mags`, `unknown`, `converged`, `stop`, `df`, `ks`, `rows`, `profiled`, `cut`, `rule`.
>   - Where the world graded is the best world, `at` is "the best world" and `below` is 0.
>   - Where it lies below, the reading's own `best_world_grade` (`readings[<primary>/ticket].best_world_grade`) keeps the best world's grade.
> - Every R2b on such a reading carries `graded_world_id`, `graded_below`, `graded_converged`, `graded_stop` and `graded_magnitude_kind`, whichever world it is. F4's `best_stop`, `best_converged` and `magnitude_kind` still describe the best world.
> - A flag names the world graded when it is not the best world. calibration.json's per-draw entries have `graded_at`, `graded_below`, `graded_converged`, `graded_stop` and `graded_cut`.
>
> **What reads the world graded.**
> - R2 grades it. The regrade (`avmin_regrade.py` at the calibration commit) grades the record's `graded_world`, gold-blind. A record without one is graded at its best world.
> - The censor mark reads the rows its point recorded (`fit/censor.py: point_rows`). A point with no rows recorded is taken as binding.
> - The band trigger reads it behind an R2b ("R2b: the world graded, …"), where it lies (Δf, slip).
> - **Unchanged:** R1 and the margin (the best world's prediction), R2a, R2m, the band check's tight table, and every constant. R3 on the main reading still rests on the best world, with a flag when its profile found a lower world of its class.
>
> **What the scripts read.** continued_fit applies when the world graded is a profile point below the best world that did not converge (section 4.3). Signature 2 also tags a world graded that stopped on its budget (`graded_stop`). The classifier's C6 reads the world graded's own fields (subtype "world graded did not converge").
>
> **Smoke** (development, at e1610e5). k13075 was A6's REJECT on R2b at the budget-stopped best world (worn pump 13.926 vs 16.408 ± 1). It became an ACCEPT, censored: R2 graded the profile point at 15.644, 12.99 below the best world (worn pump's point 3, "hi", stopped on its budget, ended "inside"). Decide 1,372 CPU-s by decision.json `cost.cpu_s` (1,376 by the runner's log; A6's record: 1,535). Record: `D:\worldparts-data\avmin\runs\h3b-ga-smoke-20261017-k13075\new__k13075\decision.json`.

> **(B): CONTINUED FITS.**
>
> **What it does** (`decide/pipeline.py: continue_fits`, `CONT_RULE`).
> - With the documented setting primary, every world of the full-resolution pass that stopped on its Jacobian budget goes on in the decide. It runs after the full pass's own refit and before the threshold twins are made. These worlds are the best world and every class-best world within ln 10 + S of it, in both readings.
> - Rounds of 4 Jacobians (`CONT_JAC`), at most 6 (`CONT_ROUNDS`), from the last round's point and Jacobian. A refit the full pass set aside counts as round 1.
> - **ISO 9906 2B.** A round whose as-built left 2B is projected and refitted inside the shrunk box by `Search.fit`, as every fit is. The next round starts from that refit's point and Jacobian in the world's own box. A projected round whose refit converged ends the world.
> - A world ends when:
>   - a round converges (a converged round within 0.02 of the lowest is kept);
>   - a round stops for another reason (the LM's only other stop, "no decrease at a fresh Jacobian");
>   - a round stalls (its χ² changes by less than 0.02; this is checked before another stop);
>   - a round crosses into another class ("crossed": recorded with how far below the world kept it lay, flagged, not kept);
>   - after its rounds;
>   - or when 1,200 CPU-s from the stage's start have run out (`CONT_BUDGET_S`, checked before each round). The worlds not reached then stay as the full pass left them.
> - The lowest round of the world's own class is kept.
> - The stage's CPU is added to the decide's budget afterwards, so the later stages keep theirs. It is never R4. It is skipped (`skipped`) when the decide's budget is already spent.
> - **Not continued:** a converged world; one that stopped on "no decrease at a fresh Jacobian"; twins; a wide-primary run.
>
> **The build.** 9237e05 (the rule), d3996a6 (AVMIN.md), 9dca24f (its review: a true 1,200 CPU-s allowance, converged rounds kept, a crossing round not kept, the set-aside refit as round 1), 8359d83 (its verification: the rounds kept inside a shrunk box reverted to the main search's way; a crossing ends the world; `ended` says when a converged round was not kept).
>
> **The record.** decision.json `continued_fits`:
> - stage-level `rule`, `setting`, `jacobians_per_round`, `rounds_max` and `allowance_cpu_s`;
> - per world: `id` (the source fit's, a hydraulic id with no UV suffix), its source fit (`source_chi2`, `source_stop`, `source_njac`, `source_projected`), every round, and `crossed` (round, answer, χ², `below`);
> - the world kept (`chi2`, `gap`, `converged`, `stop`, `kept`);
> - why it ended (`ended`: converged; "converged, not kept (above the lowest round)"; the round's own stop, e.g. "no decrease at a fresh Jacobian"; stalled; crossed; rounds; allowance), and its CPU;
> - then `allowance_ran_out`, `not_reached`, `skipped` and the stage's `cpu_s`.
>
> **What it changes.** Every reading of the primary setting reads continued worlds: the class tables, R1's χ²_ν, R2 (with rule (a)), the expected Δχ² and the margin, the magnitude intervals, the censor mark and the band check. For the precondition, known issue 2 at this build is AVMIN.md 17k's list, which section 4.3's continued_fit reads.
>
> **Smokes** (development, at 9237e05, before (B)'s review fixes):
> - **k13114.** One round on the budget-stopped best world. It stopped on "no decrease at a fresh Jacobian" at the same χ² (ended stalled, 11 CPU-s). The outcome is unchanged: REJECT on R2b. R2 graded a profile point 8.02 below the best world (worn pump's point 4, "hi", 12.86, stopped on its budget, ended "inside"), still off the tol (11.3 ± 1.28), and the band check survives (it graded a converged reference fit). Decide 1,583 CPU-s (A6: 1,320; both decision.json `cost.cpu_s`).
> - **k13088.** One round, χ² −0.01, stalled (6 CPU-s). The outcome is BAND_DEPENDENT (there ACCEPT). In A6 it was a REJECT on R2b, which the A6 note had traced to the band-check defect D1, now fixed. Its EN-band R2b graded the trim's best refit (4.381, 0.74 below the best world, stopped on "no decrease", ended "inside"); the band check graded a stalled reference fit. Decide 361 CPU-s (A6: 369).
> - Records: `D:\worldparts-data\avmin\runs\h3b-gb-smoke-20261017-k13114\new__k13114\decision.json` and `D:\worldparts-data\avmin\runs\h3b-gb-smoke-20261017-k13088\new__k13088\decision.json`.
> - **Reading.** The budget-stopped best worlds of these draws are stuck (a fresh Jacobian gives no decrease) rather than short of iterations, and the continuation stalls at once.
>   - The continued-fit diagnostic, by the same procedure with raised caps, would stall on the best world too, and a stall counts as finished (K5).
>   - On both smokes the R2b rests on a graded profile point that neither the decide nor the diagnostic continues. Under K5 as approved the diagnostic cannot finish on it, so the outcome would not be cleared (section 4.3; read from the records and the runner's rules, no diagnostic run).
>   - What moves outcomes is rule (a) (lower profile points) and the band check.
>   - Two draws are a small sample.

**Section 19 at this build: 57 rows** (section 3.3). Rows 12, 15, 17 and 52 changed; rows 56 (the world R2 grades) and 57 (continued fits) are new.

**The regression check.** The A6 rerun at the calibration commit, with the go conditions revised in the A6 note's dated entry (section 10.1, 2026-10-17 evening, written before the rerun; uncommitted at the earlier revisions, in `C:\Users\raimo\world-model\_work\avmin-calib-pred`, whose HEAD was then 347ab00; at the revision for the final rules committed as 15d1fa7 on the worldparts-research branch `claude/avmin-h3b-calibration-predictions` (pushed 2026-10-18 06:00 EDT), in that worktree's `opsbench\pilots\RESULTS-AVMIN-H3B-A6-2026-10-17.md`; the dated note before the run names the commit it is read at):
1. Every band check grades the band's lowest world it found, or reports itself incomplete.
2. A draw where neither decision acts has the same decision and reason rules as in A6, and any difference is listed and explained. On such a draw `continued_fits` holds no world with a nonzero gap, and the primary reading grades its best world (`graded_world.below` 0).
3. Any other draw may change. Each change is listed with the continued world (its gap, how it ended) or the graded world (how far below) behind it. `avmin_compare_runs.py` gives the counts.
4. The `--setting both` regression decide and the slow gold-blind test pass at that commit.
5. No continued fit raises an error or an R4, and no draw's later stages lose their magnitude intervals to the continuation's CPU.

Expected from the smokes: k13075 becomes an ACCEPT (rule (a)); k13114 and k13088 end as their smokes. These are expectations only. No prediction is revised from the rerun.

**For the precondition.**
- Rule (a) resolves the k13075 pattern inside the decide.
- (B) continues the budget-stopped worlds inside the decide.
- continued_fit still applies to most read outcomes, because a stuck or stalled world is a kept fit that did not converge (section 4.3).
  - On a stuck best world it is expected to finish without a change.
  - On a graded profile point below the best world (rule (a)'s R2b) it cannot finish under K5 as approved, so such an outcome is not cleared (section 4.3; K5a in section 1.1 would change this).
  - **2026-10-18, under the hybrid (decision 1):**
    - An R2b's graded point is certified_reference's, and finishes when its reference fit converges.
    - The ends K5a names finish.
    - A MARGIN_DEPENDENT's R2 graded point, and the band world graded at a profile point, still cannot finish in continued_fit (section 4.3). That they stay continued_fit's was this file's and the runner's reading of decision 1.
  - **2026-10-18, the owner's session's reading of decision 1 (R1-R3; section 1.1):** every unconverged graded profile point an outcome rests on is certified_reference's, the re-decide's own new ones inside continued_fit's account. continued_fit reads none of them. In certified_reference a reference fit that stops with no decrease is unmoved and finishes (since fb814f2: at its first call).
    - The band world graded, when it did not converge and is not the tight best, is one of these points even when it is a reference fit that stalled (k13088's point 9). Under the hybrid such a fit finished by stalling again in continued_fit. Under the reading as built at fb814f2 its reference fit had to converge or be unmoved, and an outcome on two graded points needs both (section 6.1, `P_GB`).
  - **2026-10-18, the final rules (R1-R6 confirmed, STALL_RULE; section 1.1):** inside certified_reference a call that falls by less than `CONV_DCHI2`, or gives no decrease, ends the reference fit. A fit that ends within `CONV_DCHI2` of its start is unmoved, and one that fell further is `stalled`: the frozen profile runs from its lowest reference, the decide regrades, and it finishes. So the band world graded that is a stalled reference fit finishes again, now inside certified_reference. Only a fit still falling by 0.02 or more a call at its doubled cap, or one that fails, does not finish (section 6.1, `S_CR`).
- certified_reference and pairs_all are untouched by either decision. Owner decision 1 (2026-10-17) extends certified_reference to an R2b's unconverged graded point.

**Predictions at this build** (revised 2026-10-18 for the final rules: R1-R6 as confirmed by the owner and STALL_RULE, as the runner at 46a5e82 builds them; scored. The reading's values, scored until then, the hybrid's, and those at K5 as approved, the first version's, the draft's and those under K5a as proposed are in section 6.5. Basis: section 6.1. How each is counted: section 6.2):

| # | Prediction | Value [80 %] or probability |
|---|---|---|
| P1 | ACCEPT | 16.0 [12-21] |
| P2 | ACCEPT, censored | 11.7 [8-16] |
| P4 | REJECT | 8.8 [5-12] |
| P5 | MARGIN_DEPENDENT | 3.4 [1-5] |
| P6 | BAND_DEPENDENT | 1.8 [0-3] |
| P7 | ACCEPT on stations / on DOL trains | 10.6 [7-14] / 5.4 [3-8] |
| P8 | "Not determinable" / "tolerance" / R2a or R3 | 3.4 [1-5] / 2.3 [1-4] / 2.1 [0-3] |
| P12 | CPU of the job | 7.3 CPU-h (10-90 %: 5.7-9.1) |
| P14 | Read outcomes that trace | 4.05 [1-7] |
| P15 | Plant types excluded | 3.0 [2-4] |
| P16 | No station type excluded | 0.04 |
| P17 | Some DOL-train type excluded | 0.78 |
| P18 / P19 | Station, every pump on a drive: read / traced | 2.9 [1-5] / 0.8 [0-2] |
| P20 / P21 | Station, mixed: read / traced | 4.6 [2-7] / 1.3 [0-2] |
| P22 / P23 | Station, every pump DOL: read / traced | 2.3 [1-4] / 0.65 [0-1] |
| P24 / P25 | DOL train, fixed: read / traced | 2.7 [1-4] / 0.75 [0-1] |
| P26 / P27 | DOL train, valve_flow: read / traced | 1.5 [0-2] / 0.5 [0-1] |

- **Verdicts, scored by the Brier score** (FAIL / NOT CLEARED / PASS; the forecast is FAIL + NOT CLEARED):
  - stations, every pump on a drive: 0.54 / 0.09 / 0.37 (excluded 0.63);
  - stations, mixed: 0.70 / 0.09 / 0.21 (0.79);
  - stations, every pump DOL: 0.465 / 0.08 / 0.45 (0.55);
  - DOL trains, fixed: 0.515 / 0.095 / 0.39 (0.61);
  - DOL trains, valve_flow: 0.38 / 0.07 / 0.55 (0.45).
  - Expected Brier under the model: 0.227.
- **Reported, not scored.**
  - Read outcomes 14.0 (= 30 − P1).
  - Read outcomes that rest on an unconverged graded profile point (certified_reference's under R1): 6.4 [3-9], 2.9 [1-5] of them on the band world graded. Graded points in all: 7.3 [3-10]. Of them, a reference fit that ends less than `CONV_DCHI2` below its start (unmoved, R2): 1.8 [0-3]; one that falls and then stalls or sticks (stalled, STALL_RULE): 1.45 [0-2].
  - Read outcomes on which certified_reference is expected not to finish a graded point: 0.4 [0-1].
  - Read outcomes that rest on a world no diagnostic can finish as built at 46a5e82: 0.3 [0-1].
  - Read outcomes not cleared: 1.0 [0-2].
  - Every station type excluded: 0.29. Both DOL-train types excluded: 0.28. The job's CPU above 9 CPU-h: 0.11.
- **Expected misses** under the model: 4.7 of the 29 scored items.

### 2.3 N and the walk (OD8)

- **N = 30 supported draws.** The walk takes them in increasing k from 13500 over k mod 8 in {0, 2, 3, 6}, inside 13500-13999. 13500 itself is k mod 8 = 4, so the walk starts at 13502.
  - j0: a station with a single fault. j2: a train with a single fault. j3: a station with two faults. j6: a train with no fault.
- **Each k is drawn once,** as the first clean attempt of 10 on the census stream. It is pickled under `D:\worldparts-data\avmin\avmin-cal\draws\k<k>.pkl`, with its plant record in SCOPE-H3A's form beside it: cell, k, attempt, status, archetype, control, drive per unit, version, n_redraws.
- **Counting** (PREREG-H3A 6.5.2):
  - **Counted:** every station, with or without a drive; and every train with no unit on a drive and a control other than vfd_flow.
  - **Listed, not counted, not run:** a drive train (a unit on a drive, or vfd_flow), which is R0 in this build; and a k with no clean draw.
  - **Any other status** stops the walk as an error, never a skip.
  - The walk stops at the 30th counted draw. Reaching 13999 first leaves it incomplete, and the T_fit script refuses an incomplete walk.
- **Which k count follows from plant types alone.** The whole walk (slots.jsonl, walk.json) is written before AV-min runs on any draw.
- **An R1 that traces to a known defect still counts** (OD8). Every counted draw stays in the T_fit rule and in the decision mix. The precondition reads its outcome apart (section 4).
- **Generator checks** (from the generator's probabilities; reported, not scored):
  - about 41 in-scope slots walked [37-44], the last k about 13582 [13574-13587];
  - 20.4 stations [18-22] and 9.6 DOL trains (4.8 fixed, 4.8 valve_flow). The first version's run gave [19-22], holding 80 %. Its shortest range sits on the 80 % line, so its lower end moves with the simulation's noise; the revised run's [18-22] holds 89 %.
  - The work plan's critic (section 9, point 16) gives about 45 slots, from the fresh block's sample share of 0.67. The generator's share is 0.73, so 41.

### 2.4 Runner, budget and CPU

- **Runner.** The courtesy runner, as A6 ran: jobs file `D:\worldparts-data\avmin\jobs\<name>.json`, control folder `<name>-ctl` (PAUSE, WORKERS) and log `<name>-runner.log`. One process at idle priority, BLAS at 1 thread.
  - **The walk is one job.** `avmin_calibrate.py` runs its counted draws one after another in one process, and a run folder holds one walk. So the run uses 1 worker, whatever OD5 allows (its recommendation was 3 while away). Running draws in parallel would need a tool change, which is not proposed here.
  - **Resuming.** A pause is harmless. A rerun with the same name and start draws nothing again and reruns no finished decide.
- **Budget.**
  - Per draw: decide's 2,700 CPU-s. The band check runs until the search's CPU clock passes max(2,700, that clock when the check starts) + 900 CPU-s.
  - The run needs the owner's CPU OK (OD5: 6-9 CPU-h). If the job's CPU passes 9 CPU-h before it ends, the runner is paused and the owner is asked.
- **CPU estimate from A6's per-draw costs** (A6 note section 7, decide `cost.cpu_s`):
  - A6 costs per draw: stations 510 CPU-s on average (ACCEPT 298, other outcomes 695); fixed DOL trains 631; valve-flow trains 1,335.
  - At A6's means on the walk's expected mix (20.4 stations, 4.8 fixed, 4.8 valve-flow trains): 5.5 CPU-h of decides.
  - Add 0.17 h for the walk and rendering (8 CPU-s per slot drawn, 10 per counted draw), and about 25 CPU-s per band-checked rejection for the A6 fixes' extra band refits (their smokes: +18 to +28). That gives about 5.75 CPU-h.
  - **The simulation of section 6 in the first version: 6.5 CPU-h (option (b)), 6.4 (option (a)).**
  - **Why that simulation is higher than the point figure** (by switching each part off in the simulation):
    - more fixed DOL trains are predicted to reject, and each is priced at A6's one fixed-train rejection (1,320 CPU-s): +0.38 CPU-h, less 0.05 on stations;
    - log-normal noise raises the mean by about 4 %: +0.25;
    - R1 pair stages add 0.14 and R4 adds 0.05.
  - **At this build (revised 2026-10-17 evening): 7.3 CPU-h, 10-90 %: 5.7-9.1.** It lies above the first version's 6.4 under (a) by about 0.94 CPU-h, the expected values of three changed inputs:
    - (B)'s continued fits, +0.68. A draw has a full-pass world stopped on its budget with probability 0.75 (A6: 15 of 20 best worlds), one or two such worlds. A stuck world costs about 8.5 CPU-s (the smokes: 6 and 11). A world that is not stuck costs 25-1,000 CPU-s, log-uniform (AVMIN.md 17k's range). The stage is capped at 1,200 CPU-s plus one round. AVMIN.md 17k expects +0.5-2.5 CPU-h on the calibration.
    - The band check at this build, +0.13. Each band-checked rejection gets one of +18, +28, +33 or +211 CPU-s against A6, in place of a flat 25. The values are the A6 fixes' smokes, then k13088's and k13114's band checks at 9237e05 (144 and 1,008 CPU-s, against 111 and 797 in A6).
    - A draw that rule (a) or (B) turns into an ACCEPT is priced as the rejection it was, +0.13 (about one draw). k13075's smoke ACCEPT cost 1,372 CPU-s; the first version priced such draws as ACCEPTs.
  - The three smokes' decides cost 3,316 CPU-s, against 3,224 in A6 for the same draws, all by decision.json `cost.cpu_s`: k13075 1,372 against 1,535; k13088 361 against 369; k13114 1,583 against 1,320. (The draft quoted 1,376 for k13075's smoke, the runner log's figure, and 1,543 for its A6 cost.)
  - The review's changes (section 6.5) move no CPU input. The rerun gives 7.33 CPU-h, 10-90 %: 5.67-9.12.
  - **The pause line.** The job passes 9 CPU-h, where the runner pauses and the owner is asked, with probability 0.11.
  - **Wall time** is about the CPU time, at 1 worker. Started at 02:00Z, the job most likely ends at about 09:20Z. It is still running at 10:00Z with probability about 0.29. It then goes on at 1 worker in the daytime, which courtesy mode allows.
  - The work plan's 6-9 CPU-h holds the central estimate. The A6 note's 5.1 assumed a mix of 3 stations to 1 train.
- **How CPU is measured.**
  - The job's CPU (P12) is the runner log's CPU for the job (process tree), as A6's "jobs" figure (A6: 12,367 s, against 12,206 s of decide `cost.cpu_s`). The runner log gives that one figure for everything the job does. The decide sum is reported beside it.
  - Per step: `decision.json: steps` and `band_check.cpu_s`, not `stage_cpu_s` (A6 note section 7).

### 2.5 The steps after the run, in order

1. **The T_fit rule** (section 3.1): `avmin_tfit_rule.py`, with its output written to `D:\worldparts-data\avmin\regrade\<name>-tfit\tfit_rule.json`.
2. **The regrade at that T_fit:** `$PY -P research/avmin_regrade.py --name <name>-tfit --runs D:/worldparts-data/avmin/runs/<name> --t-fit <T_fit> --no-gate-lookup`.
   - Every line must reproduce its record, or be not regradable (an R0, R4, ERROR or OUT_OF_SCOPE record, whose line has `reproduces` and `regraded` null).
   - A line with NEEDS_RERUN (possible only when T_fit is above 1.5) is decided again. That is one decide of that draw at `--t-fit <T_fit>`, at the frozen commit, from its saved bundle and gold, in a scratch folder (as A6's regression decide was run).
   - A line that does not reproduce its record is treated as NEEDS_RERUN, and the non-reproduction is reported as a tool defect.
   - Each redecided draw gets one line in the rerun file (section 4.5). Its record replaces the old one.
3. **The classifier** (section 5) on every counted record, with `--regrade`, and on each redecided record.
4. **The list of applicable diagnostics.** `precondition_read.py` is run with no diagnostics file. Every applicable diagnostic then shows as pending. That list is committed before the first diagnostic runs (in the reports repo, not on the opsbench checkout).
   - **Nothing is committed on the opsbench checkout between step 2's redecides and the diagnostics** (review of 2026-10-18). `--expect-commit` is one value, checked against both the rerun lines' `commit` and the diagnostics lines' (R4, section 4.5). So both kinds of line must name the same frozen commit.
5. **The diagnostics** (section 4.3), at the code committed before the run (section 2.1, item 5). The owner approved their CPU on 2026-10-17: about 5 CPU-h at first, then about 8 CPU-h (5-11) by decision 2 (section 4.9). They were estimated at about 9 CPU-h under the hybrid and about 10.8 under R1-R2, both above the approved 8. **On 2026-10-18 (about 07:15 EDT) the owner approved up to 14 CPU-h, a hard limit:** no new diagnostic line starts once their total passes 14 CPU-h, and an outcome left unread counts as NOT CLEARED (K6). Under the final rules they are estimated at about 9.9 CPU-h (7-13) (section 4.9).
   - **They pause H3a's sealed runner** when they run after T_R, and by R6 only such runs count toward amendment 1's cap. The owner's session (not the run operator) creates the `PAUSE` file in the sealed runner's control folder before they start, and removes it when they end. It records the times in the H3b run log and tells the owner, who tells the run operator. Nothing else in that folder is opened (amendment 1, "How a pause is done").
6. **The precondition reading** (`precondition_read.py`, section 4) by Wed Oct 21, and the plant-type exclusions to OD29. The final check, Sat Oct 24 at 12:00Z, runs it with `--final`.

### 2.6 Dated note before the run (2026-10-18, evening)

Written by the owner's session before the calibration starts. No calibration draw exists: k 13500-13999 have not been drawn. This note fills the placeholders of section 2.1 and records the checks of its "Before the run" list. It changes no rule and no prediction.

**The placeholders of section 2.1:**
- **Commit:** opsbench 46a5e82 (`46a5e823059ed0756a20a97b8dfcf3aa588406d1`), the head of `claude/avmin-h3b`. It is AV-min's frozen commit (PLAN 1.5).
  - The branch was merged into master on 2026-10-18 as 7e1dd8e (opsbench PR #28). The merge commit differs from 46a5e82 only in `LABELLER.md`, `research/labeller.py` and `tests/test_labeller.py` (PR #27), which the decide, the harness and the calibration tool do not read.
  - The run starts from the detached snapshot worktree `C:\Users\raimo\world-model\_work\avmin-a6b`, at 46a5e82 with a clean working tree. The A6b rerun ran from the same worktree.
- **agentview_hash:** `24a30bce4ebcd6affc9e365a414b2b75eb553d023605629aac46e2a1bdc355db`, unchanged since 8359d83.
- **Run name:** `h3b-a8-calibration-20261018`. The command is section 2.1's, with that name:
  `$PY -B -P research/avmin_calibrate.py --name h3b-a8-calibration-20261018 --calibration-from 13500 --calibration-n 30 --no-gate-tol`
- **Runner:** the courtesy runner, one job at 1 worker (section 2.4). Jobs file `D:\worldparts-data\avmin\jobs\h3b-a8-calibration-20261018.json`, control folder `...-ctl`, output `D:\worldparts-data\avmin\jobs\h3b-a8-calibration-20261018\`.

**Section 2.1's "Before the run" list:**
1. **Pushed:** this file and its scripts, in worldparts-research PR #112, merged 2026-10-18. The scripts' sha256 values are those of "Files".
2. **Rules (a) and (B)** are as section 2.2 and AVMIN.md section 17k describe them. Nothing under `agentview/` or `opsim/` has changed since 8359d83.
3. **The A6 rerun at the calibration commit met its go conditions:** A6b, at 46a5e82 (worldparts-research PR #113, `opsbench/pilots/RESULTS-AVMIN-H3B-A6B-2026-10-18.md`).
   - Its go conditions were read at 15d1fa7: the A6 note's section 10.1, pushed 2026-10-18 06:00 EDT, before the rerun.
4. **The `--setting both` regression decide of k13120 and the slow gold-blind test passed at 46a5e82.** The A6b note's section 2 gives the evidence. The slow test now compares `continued_fits` and `graded_world`.
5. **The diagnostics' code** is `research/avmin_diagnostics.py` at 46a5e82, sha256 `b3df42dcb0bff5be1a5b77fc7bfc40f5d63cb6ba1987e0e426a9224549203ddf`. Its tests, `tests/test_avmin_diagnostics.py`, have sha256 `95f309248f5bdd63b96a43ba61bcf1a48b8f191c98335108397a8eb9d688660f` (70 passed). The reader is `precondition_read.py` beside this file (`d0165a4f…`).
   - **Its departures from section 4.3's wording** are those its docstring numbers 1-14 and section 4.3 lists. The owner settled them:
     - R5 and R1 (confirmed 2026-10-18, about 07:30 EDT);
     - departures 8, 13 and 14 accepted as built, and STALL_RULE (both about 07:15 EDT).
   - **The one point left open** (section 1.1, "Open for the owner", item 1, new at afea064): an R2m of the re-decide's own outcome is not read for certified_reference. It stays as built: the owner did not rule otherwise.
   - **Tested on the A6 rerun's records only (development).** `precondition_read.py --dev-runs` on the A6b records, at T_fit 1.5, listed the applicable diagnostics. Then continued_fit and certified_reference ran on A6b's k13088, a BAND_DEPENDENT on R2b with two unconverged graded points, at 46a5e82. Output in `D:\worldparts-data\avmin\diagnostics\dev-a6b-check\`. Result: both lines are `done` at 46a5e82, with the replay ok and no error (405 and 284 CPU-s). STALL_RULE ran on a real record there: the band target's reference fit fell 0.21, then stalled; the frozen profile ran from it, and the band check's grade after it was R3's. Both re-decides give REJECT on R2b where the record is BAND_DEPENDENT on R2b. With its fits continued (continued_fit) or its reference refitted (certified_reference), the band check's own grade becomes REJECT. On a calibration record that would trace. It is development data, never a precondition result, and it changes no rule or prediction.
6. **Section 1.1's points:** all answered (section 1.1, "The owner's decisions of 2026-10-18"), but for the one named in item 5.

**Also fixed here:**
- **The scored column** is section 6.5's "Final rules" (R1-R6 confirmed, STALL_RULE).
- **The pause line (section 2.4):** the job runs one process tree at a time, at idle priority with BLAS at 1 thread, so its CPU cannot pass its wall time. The owner's session pauses it (the `PAUSE` file) if it is still running 9 hours after it starts, and asks the owner.
- **Timing:** the run starts and is expected to end before T_R (2026-10-20T12:00Z). It does not pause H3a's sealed runner, and by R6 it does not count toward amendment 1's cap.

---

## 3. Rules fixed before the run

### 3.1 The T_fit rule and how it is applied (OD8, OD8b)

- **The draws.** The walk's 30 counted draws. The statistic is each draw's pooled χ²_ν: the best world of the documented/ticket reading (`calibration.json: chi2_nu`, with `chi2_nu_reading` documented/ticket). Under (B) that is the continued world (section 2.2).
- **The rule.** With n draws, at most floor(0.05 × n) may lie above T_fit; R1 fires at χ²_ν > T_fit.
  - T_rule is the smallest value of the grid {1.25, 1.5, 2, 3} with at most that many draws above it.
  - There is no floor.
  - The cap is 3. If no grid value up to 3 qualifies, T_fit is 3. The draws above it are R1 outcomes. The precondition reads them like any read outcome (section 4), with the diagnostics that apply to each.
  - With n = 30, one draw may lie above T_fit.
- **A draw without a finite χ²_ν** (R0, R4, ERROR, OUT_OF_SCOPE or NO_RECORD on a counted draw) is left out of n and listed (`--missing exclude`; choice K1).
- **Every other counted draw counts,** whatever its decision, and whether or not its R1 or its rejection traces to a known defect (OD8).
- **The command:**
  `$PY -P research/avmin_tfit_rule.py D:/worldparts-data/avmin/runs/<name> --grid 1.25,1.5,2,3 --rate 0.05 --cap 3 --missing exclude --expect-start 13500 --expect-n 30 --expect-reading documented/ticket --out D:/worldparts-data/avmin/regrade/<name>-tfit/tfit_rule.json`
- **What T_fit is** (OD8b). It is R1's threshold read over the frozen search, a grading setting. The search's own `T_FIT` constant stays 1.5. That constant drives the stop target, the F2 single rule and the parsimony rule that pairs are not candidates. So the calibrated T_fit changes no code and no agentview_hash.
- **How it is applied.** `avmin_regrade.py --t-fit <T_fit>` re-applies R1, and every rule after it, from each record, with no refit. This is done over the calibration's records here, and over every later AV-min run's records in H3b. The A15 frozen record names the T_fit and this command.
  - **A lower T_fit than 1.5** adds R1 where χ²_ν lies above it. It can also make a band check incomplete. A tight best above the calibrated T_fit, while the documented best is not, is a failed band refit (row 16). So a REJECT can become BAND_DEPENDENT. The regrade then equals a decide at that T_fit in decision, reasons, flags and outcome_detail.
  - The regrade line carries no band check, only its flags ("band check incomplete: …"). The classifier and the reader read why a check is incomplete from those flags (C8, C11; section 4.4's signature 6).
  - On A6's eight band checks no tight best lies between 1.25 and 1.5 (development records, section 4.8).
  - **A higher T_fit** can remove R1. A rejection that then needs a band check gives NEEDS_RERUN, handled as in section 2.5, step 2.

### 3.2 DET_W and R2m (OD7 (a))

- DET_W 0.2, the gate's own value, kept. It is not calibrated, and no gate screen is run on the calibration draws.
- BORDER_W 0.02: an R2m with |W − 0.2| ≤ 0.02 is labelled borderline. The rule still applies, so it is a REJECT and P4 counts it.
- **Borderline R2m is reported apart:** its own row in the decision mix (section 7, item 4), never pooled with the other REJECTs.
- MARGIN_W 0.05: the margin stop of 2026-10-13, on.
- R2m reads the documented setting (OD1 (b)). It is checked before R2b, and it fires only when the names match the gold's. It fires whether or not the fitted magnitude lands within the tol.

### 3.3 Every other section-19 row, frozen as built (OD9)

These are the values at a50ba13, with the owner's decisions of 2026-10-17 as built at 8359d83 (section 2.2): rows 12, 15, 17 and 52 changed, and rows 56 and 57 added. The calibration commit carries them unchanged. Each "informed by" statistic of section 19 is reported (section 7) and moves no value. A change after the run is a later change and forces a rerun.

| # | Row (AVMIN.md section 19) | Frozen value |
|---|---|---|
| 1 | T_fit | Calibrated by section 3.1. The search's `T_FIT` constant is 1.5 |
| 2 | Per-tag fit check | Reported only |
| 3 | Parsimony reading | Absolute (a world passes the fit check at the search's `T_FIT`) |
| 4 | Parsimony count with a logged low source level | Fitted faults; the logged low level is not counted (owner, 2026-10-10) |
| 5 | Pair screen S, K | S = 25 + 0.1 × χ²_best,single; K = 6 (`K_PAIRS`) |
| 6 | Pair screen value (F1) | min(Gauss-Newton prediction, scan); one direction; 7 scan points (`SCAN_POINTS`); ISO 9906 2B penalty excluded; build 3's top K by prediction kept |
| 7 | Pairs with no screen gain | Counted like any other pair (the optional item is not built) |
| 8 | F2, passing singles outside stage B's screen | `F2_JAC` 8 Jacobians a round, `F2_ROUNDS` 4, a stall at `CONV_DCHI2` 0.02; one second start of its own; a boundary refit whatever the distance |
| 9 | F2's scope | (a) as build 3: F2 acts on the passing singles outside stage B's screen only; (b) made: a protected single's boundary refit only when it ends within ln 10 + S; (c) no: a protected single that stays far does not enter the full pass |
| 10 | Narrow refits (F3) | `NARROW_JAC` 4, `NARROW_ROUNDS` 4, `NARROW_FAR` ln 10, 0.02, the documented centre. Off in the default run (`--refit-readings off`) |
| 11 | Narrow reading's grade | Unresolved when unconverged and more than ln 10 above its source world; any stop but `converged`. Off in the default run |
| 12 | Refit after an ISO 9906 2B projection | Narrow, wide and every other fit: the shrunk box. The band refits: the next round in the whole band box from the projected point (A6 fixes). The continued fits (row 57): as every other fit (the projected round refitted inside the shrunk box; the next round from that refit's point in the world's own box) |
| 13 | Primary margin and Δχ² kind (OD2 (c)) | R3 when the nearest other class by the expected Δχ² lies within power 0.10 (0.1319884); ACCEPT only beyond ln 3 (2.1972246); margin-dependent between; the observed Δχ² with a flag where no expected value is computed |
| 14 | The expected Δχ² | `EXP_WINDOW` 14.06 (ln 3 + 4 × 2√ln 3); `EXP_JAC` 4; `EXP_ROUNDS` 2; `EXP_ROUNDS_MAX` 6 while an unconverged value lies between power 0.10 and ln 10; `EXP_RESOLVE` ln 10 (4.6051702): an upper bound at or below it makes an ACCEPT margin-dependent; the margin records its target world's stop (D3) |
| 15 | The band check | `BAND_TRIGGER` df+slip: \|Δf\| > 0.05 Hz, or \|k_s − 1\| > `KS_TOL` 0.01, for a world behind the rejection; behind an R2b that is also the world it graded, when that is not the best world (rule (a)). Band ±0.05 Hz with the slip at print. Every class within the window refitted into the band. `BAND_JAC` 4, `BAND_ROUNDS` 4 a start, `BAND_STEPS` 4. `BAND_BUDGET_S` 900: the check runs until the search's CPU clock passes max(2,700, that clock when the check starts) + 900 CPU-s, on every plant type, trains included. After a 2B projection, the next round from the projected point in the whole band box. A start that ends unconverged on a stop other than its budget is followed by a second start at the band box's centre |
| 16 | The band check's grade | R2 grades the lowest band world of the tight best's class that the check found (hydraulic χ², strict, every magnitude its point records). **An incomplete check is BAND_DEPENDENT.** A check is incomplete when: its fits stopped (CPU budget, steps or a failure); the tight best's χ²_ν is above the calibrated T_fit while the documented best's is not (a failed refit); a profile at the band, or the expected Δχ² at the band where the margin decides, was cut by the CPU budget; or **R3 at the band rests on a tight best below which the check found a band world of its class** (owner choice (i), kept as built) |
| 17 | The censor mark | An ACCEPT is censored when a world it rests on sits on the edge of a G box. **World set: every class of the primary table at any distance, plus the worlds the margin's expected Δχ² rests on, plus the world R2 grades when it is a profile point below the best world (rule (a); read at the rows its point recorded, `fit/censor.py: point_rows`; a point with none recorded is taken as binding).** Edge tolerance 1e-6 of the box; the falling curve within 1e-3. f_irr's lower edge is J and its upper edge G; the leak exponent's lower edge is G; the UV sleeve rate's upper edge is G and its lower edge J |
| 18 | R3m (2·tol disjointness) | Reported only |
| 19 | Sub-threshold reading | The ticket reading |
| 20 | Primary setting (OD1 (b)) | Documented: EN 50160 ±0.5 Hz, the IEC slip 0.8-1.2 (0.7-1.3 below 1 kW), β 0.5-2.79, the boxes of `families.json`. Wide and narrow are not run (`--refit-readings off`) |
| 21 | W_D assumption rows without a labeller counterpart | Section 7 of AVMIN.md, as built |
| 22 | σ estimator, floor, deadband term, VFD input-variance term | Section 6 of AVMIN.md: σ = 1.4826 MAD(second differences)/√6 per tag, floored at 10^−decimals/√12 |
| 23 | L_meas, L_cmd, event mask, outlier z | 10, 60, ±2 rows, 8 (and `FLOOR_Z` 20) |
| 24 | Frozen SC runs ending in a jump (rule 5c) | Minimum run L_meas, jump threshold 2 deadbands, the event mask; offset_db 5; the "pump steps only" assumption stated (owner, 2026-10-10) |
| 25 | Null-effect margin | 0.132 (`NULL_MARGIN` 0.1319884) |
| 26 | Natural-parameter margin past the plausible maximum | 1.25 ×, with the `out_of_range` flag (owner, 2026-10-10) |
| 27 | Repeated autumn hour | Values as assigned |
| 28 | Biases | Profiled |
| 29 | Search budgets | max_nfev 12; 2 LHS starts; 2,700 CPU-s; `SINGLE_JAC` 6 |
| 30 | Speed-up B | `SHORT_JAC` 2; `SHORT_SCREEN` 2 × (ln 10 + S); `SHORT_RATE` 2; no name's best single forced to go on |
| 31 | Unlogged-input reading | Reported only |
| 32 | Harness gold tol | The gate's own tol where a finished gate run of the same draw gives one, else the A5.1 floor with R2b provisional. On the calibration: the floor everywhere, by `--no-gate-tol` (the run) and `--no-gate-lookup` (the regrade) |
| 33 | ACCEPTs that hold only under the gate's tol | Labelled `accepted_under_grader_tol`, with the floor reading reported (owner, 2026-10-12). Not reached on the calibration |
| 34 | Which gate run gives the tol | Finished runs only (`DONE.json`); full before the tol stage; the latest first; the identity checks |
| 35 | DET_W | 0.2 (OD7 (a), section 3.2) |
| 36 | The setting R2m decides on | Documented (OD1 (b)) |
| 37 | Interval level and scaling | Δχ² 3.841 (`LEVEL`); no reduced-χ² scaling |
| 38 | Borderline intervals | `BORDER_W` 0.02, reported apart |
| 39 | R2m when the fitted magnitude lands within the tol | Fires |
| 40 | R2m only when the names match | Yes |
| 41 | The profile search | `FIRST_FRAC` 0.05; `STEP_FRAC` 0.1; `SIDE_EVALS` 6; `MIN_SIDE_EVALS` 1; `UV_SIDE_EVALS` 20; `ROOT_TOL` 0.02; `END_TOL` 0.01; `HUG` 0.1; `WALL` 5 |
| 42 | The early stop | On |
| 43 | The margin stop | On; `MARGIN_W` 0.05 |
| 44 | The profile refits | `REFIT_JAC` 4; `REFIT_ROUNDS` 6; `FAR_LEVELS` 100; `FAR_RATE` 2; `MAG_ROUNDS` 30; the continuation start |
| 45 | What shows a point lies outside | A converged refit only |
| 46 | An undecided interval | Decided by its estimate W, and flagged |
| 47 | The interval's reference | The lowest χ² seen; `REF_FITS` 2; certified only by a converged fit with the fault free; a stalled reference fit does not certify |
| 48 | The CPU budget inside the intervals | No R4: the magnitudes not profiled are graded as in build 4, flagged. Inside the band check, a profile the budget cut makes the check incomplete |
| 49 | Ticket magnitudes that depend on refitted nuisances | The magnitude's range along the natural parameter's profile |
| 50 | A low level read from the logged source level | Not profiled; W bounded by the input-bias box's width over 3 m |
| 51 | Mask and model constants developed on reported items | As built (offset_db 5, L_cmd, L_meas, the deadband-hold prediction, the VFD reconstruction; `TWIN_NEAR` 0.10; driver windows 5, 61 and 31 rows) |
| 52 | Budget stops and twins in R2 and R3 | Flagged only (F4's `best_stop` and `magnitude_kind`), except R2b on the main reading, which grades the world of row 56 (its `graded_*` fields) |
| 53 | A record-start sensor offset inside the bias box | Counts, as fitted |
| 54 | Generator-derived wide rows | AVMIN.md section 7 (wide only; not in the default run) |
| 55 | Pair coverage | Only the best variant of each name enters the pair stage |
| 56 | The world R2 grades on the primary reading (rule (a), owner decision of 2026-10-17) | The lowest world of the best world's class that the decide found, its own magnitude profile's points included (the band check's rule since D1); the labeller reading of the primary setting too. R1 and the margin still read the best world. Strictly lower by the hydraulic χ², no noise floor |
| 57 | Continued fits ((B), owner decision of 2026-10-17) | With the documented setting primary, every full-pass world that stopped on its Jacobian budget goes on: rounds of 4 Jacobians (`CONT_JAC`), at most 6 (`CONT_ROUNDS`), from the last point and Jacobian (after a 2B projection from its refit's point, in the world's own box). It ends when converged (kept within 0.02 of the lowest), on another stop, on a stall (0.02), on a crossing into another class (flagged, not kept), after its rounds, or at 1,200 CPU-s from the stage's start (`CONT_BUDGET_S`). The lowest round of its own class is kept. The later stages keep their budget; never R4; none in a wide-primary run |

### 3.4 The outcomes and how each is reported

- **ACCEPT.** Censored (row 17) or not. A censored ACCEPT is reported apart and never counts as evidence that a task is valid.
- **REJECT.** R1 at the calibrated T_fit; R2a, R2m or R2b; R3. Borderline R2m has its own row; provisional R2b is marked.
- **MARGIN_DEPENDENT.** No rule fired, but another class lies between power 0.10 and ln 3, or at an unresolved upper bound at or below ln 10. Reported apart.
- **BAND_DEPENDENT.** An R2 or R3 rejection at the EN 50160 band that does not survive the second-answer band, or whose check is incomplete (row 16). That includes a check that its CPU budget stopped. Reported apart. A BAND_DEPENDENT for a reason of cost is still BAND_DEPENDENT (A6 note section 7, k13114's 797 CPU-s check).
- **No outcome is pooled with another.**

---

## 4. The precondition test, exactly (A11, OD11 (c))

### 4.1 What is read

- **The draws:** the walk's 30 counted draws.
- **Each draw's outcome** is its decision at the calibrated T_fit: its regrade line (section 2.5, step 2), or its redecided record for a NEEDS_RERUN draw.
- **The outcomes read** are every REJECT, BAND_DEPENDENT and MARGIN_DEPENDENT. ACCEPT is not read.
- **An R0, R4, ERROR, OUT_OF_SCOPE or NO_RECORD on a counted draw** is a new-defect outcome (choice K2). It fails its plant type by its own record, with no diagnostic.
  - Such an outcome is a defect found by the calibration, so it is a known defect from then on. The six-issue list does not cover it, but PLAN's rule would be empty if a defect found here could not exclude its type.
  - A NO_RECORD draw has no decision.json and no regrade line; its harness row says NO_RECORD. An R0, R4, ERROR or OUT_OF_SCOPE record has a not-regradable line.

### 4.2 The known AV-min defects

These are the work plan's six (A11), with issue 6 widened as OD11 asks:
1. Under-fit of trims and worn pumps.
2. Best worlds that stopped on their budget. **At this build** (owner decisions (a) and (B)): an outcome rests on issue 2 when a world it rests on has a kept fit that did not converge, read from each entry's `converged`, whatever its `ended` (AVMIN.md section 17k at 8359d83, "Continued fits", "For the precondition"). Section 4.3's continued_fit row reads that list from the record.
3. "Undecided" R2m near 0.2.
4. FC-001 on valve-flow trains.
5. Rule 5c and the ST-410 gain bias.
6. Narrow-refit failures, **and band-refit failures**. That is a refit that stops far above a world of its class, or that fails after an ISO 9906 2B projection: AVMIN.md section 19's row, which the A6 fixes built for the band refits only (k13104, k13088).

**And the pair screen.** A change made by pairs_all traces to the pair screen (section 19 rows 5-6), the defect class FRESH2 found and build 4 fixed (F1). OD11 names `--pairs all` among the diagnostics, so it counts as a known defect for this test.

### 4.3 The pre-registered diagnostics, and when each applies

They are agent-view diagnostics. They read the bundle, and the gold only to grade. They run at the frozen commit, with the frozen constants and decide's own functions, at the calibrated T_fit and the record's gold. Whether each applies follows from the outcome's record alone (`precondition_read.py: applicable`), and is fixed before any diagnostic runs (section 2.5, step 4).

| Diagnostic | Applies when | What it does | Finished when | Cap (and the one rerun) |
|---|---|---|---|---|
| **continued_fit** | A world the outcome rests on did not converge: known issue 2 at this build (AVMIN.md section 17k at 8359d83, "Continued fits", "For the precondition"). The worlds, by role, are the reader's `continued_fit_worlds` (list A below), read from the record alone. An R2b's unconverged graded profile point is certified_reference's (decision 1), not continued_fit's; since 2026-10-18 every unconverged graded profile point is (R1, section 1.1) | The frozen decide re-run with its round caps raised, in one CPU account of the cap that starts where the replay ends (decision 3a; list B) | Every world the outcome rests on finished: converged, stalled (K5), unmoved (K5a, decision 1) or not needed (list C) | 2,700 CPU-s (5,400) |
| **certified_reference** | An R2m at the EN 50160 band, or at the second-answer band, on an interval that is undecided or whose reference is not certified; and (decision 1) an R2b graded at a profile point below the best world that did not converge; and (R1, 2026-10-18) every other unconverged graded profile point the outcome rests on: a MARGIN_DEPENDENT's R2 point, the band world graded at a profile point (at the second-answer band), an R2b read from its reason's fields (list D) | A free reference fit (the fault free) from the lowest point of that magnitude's profile, or from the graded point, to convergence. Then the frozen profile search from the certified reference, and decide's rules, so R2 (or the band check) grades again at the lowest world found (list D) | Each target's reference fit converged, or was certified already. A profile from it that is uncertified again finishes too (decision 3b). A reference fit that stops with no decrease from where it started is unmoved and finishes (R2; since fb814f2, not one that fell first). **Since STALL_RULE (owner decision of 2026-10-18, 46a5e82):** a call that falls by less than `CONV_DCHI2`, or gives no decrease, ends the fit; one that ended within `CONV_DCHI2` of its start is unmoved, and one that fell further is `stalled` and finishes, with the frozen profile run from its lowest reference. A point graded again after a reference certified (or stalled) at its setting finishes, noted (R3; list D) | 900 CPU-s a magnitude (1,800) |
| **pairs_all** | Any read outcome whose pair stage ran under the pair rule (`pair_rule.fit_pairs` true, not `--pairs all`) and whose screen left a pair unfitted (decision.json `screened` non-empty) | One decide of the same bundle and gold with `--pairs all` and `--t-fit <T_fit>`, every other option as the calibration's. With pairs already candidates, the parsimony reading does not change, so a changed decision shows a screen miss | The decide ended in a decision other than ERROR or R4 | `--budget-cpu-s` 2,700 (5,400) |

**The rows as built (revision of 2026-10-18, for the owner's decisions of 2026-10-17; the runner at 69bab8b, the reader at sha256 `553ff61b…`).** Since that revision's review the runner is at ca5d785 and the reader at `ebaaee27…`, which change only text, the tests' loading of the reader, and the reader's selftest fixtures. The reader is the definition of which worlds count. The runner's `resting_on` and `cr_targets` transcribe it, with its role names. The test file checks that they agree, world for world, on 22 hand cases and 3,000 random records. The runner's build also reported 0 disagreements on 20,000 random records (the build's report; not reproducible from the files kept here, and not reproduced at the review).

**The rows as built for the owner's session's reading of decision 1 (2026-10-18; R1-R4, section 1.1; the runner at d76cec5, the reader at sha256 `d0165a4f…`).** These change the rows above and lists A-D below, where marked "R1" to "R4".
- The reader is still the definition. Its new `graded_points` lists the unconverged graded profile points an outcome rests on (kinds: the world R2b graded; the world R2b graded, from its reason; the world R2 graded; the band world graded). `certified_reference_targets` takes each, and `continued_fit_worlds` names none.
- The runner's `graded_points`, `cr_targets` and `resting_on` transcribe it. The test file checks them, world for world and point for point, on 27 hand cases and 3,000 random records (seed 20261017), which draw every kind of graded point.
- The reader's selftest passes 103 checks (95 before).

**The review of that build (2026-10-18; the runner at fb814f2; the reader unchanged).** It changes only the status rules marked "fb814f2" in lists B-D below (section 1.1, "The review of the build of R1-R4"). Which worlds and targets an outcome rests on is unchanged: `graded_points`, `cr_targets` and `resting_on` are as at d76cec5, and the agreement tests pass as before.

**The final review and STALL_RULE (2026-10-18; the runner at 46a5e82, pushed; the reader unchanged).** They change the status rules marked "afea064" and "46a5e82" in lists A-D below (section 1.1, "The owner's decisions of 2026-10-18"). Which worlds and targets a record's outcome rests on is unchanged. The re-decide's own outcome gains one kind of point (`_own_points`): an ACCEPT's world R2 graded below the best world that did not converge. The test file passes 70 tests (65 at 60315e8).

**A. continued_fit: the worlds an outcome rests on** (the reader's `continued_fit_worlds`). Worlds are matched by their hydraulic fit, so a UV train's world is named once.
- On every read outcome (REJECT, BAND_DEPENDENT and MARGIN_DEPENDENT):
  - **(1)** "a continued fit": every `continued_fits` entry with `converged` false, whatever its `ended`;
  - **(2)** "a world the continued fits did not reach": each `not_reached` id;
  - **(3)** "the continued fits (skipped)": a skipped stage (every budget-stopped full-pass world; the record names none).
- On a REJECT or BAND_DEPENDENT:
  - **(4)** "the best world": the best world, when it did not converge and is not already named in (1)-(2). This is a world not continued because it stopped on "no decrease at a fresh Jacobian", a threshold twin, a skipped stage (role (3), which names no world), or a record made before (B);
  - **(5)** "the world R2b graded": only when the R2b reason's `graded_*` fields say an unconverged world below the best world was graded, but the record has no `graded_world` showing it. No record of this build is such a record. **R1 (2026-10-18): not here; certified_reference's (list D);**
  - **(6)** the band check, when it ran (done or incomplete):
    - "the band check's tight best", if it did not converge;
    - "the band world graded", if it did not converge and is not the tight best. **R1 (2026-10-18): not here; certified_reference's, at the second-answer band (list D);**
    - "a band refit": any other band refit that did not converge;
    - "the band check's fits", if they are incomplete;
    - "the band margin's competitor", if it is an upper bound;
    - "an unresolved expected delta chi2 at the band": each other unresolved entry.
- On a MARGIN_DEPENDENT:
  - **(7)** "the world R2 graded": a `graded_world` below the best world that did not converge (R2 passed there). **R1 (2026-10-18): not here; certified_reference's (list D);**
  - **(8)** the margin:
    - "the margin's target", if it did not converge and is not already in (1)-(2);
    - "the margin's competitor", if it is an upper bound;
    - "the margin's competitor (a threshold twin)";
    - "an unresolved expected delta chi2": each other unresolved entry.
- **Not here (decision 1):** an R2b's `graded_world` below the best world that did not converge. It is certified_reference's (list D). A best world beside it that did not converge is still continued_fit's (role (1) or (4)).
- **Not here (R1, 2026-10-18):** any graded profile point that did not converge, so roles (5), (7) and the band world graded of (6) are empty. A best world, a margin's target or a tight best beside such a point that did not converge is still continued_fit's (roles (1), (4), (6) and (8)). The numbering of this list is kept.
- **The re-decide's own worlds.** The runner reads the re-decide's own outcome by the same rules.
  - A best world or margin's target of the record's outcome that the re-decide replaced (matched by id, then by hydraulic fit) is "not needed".
  - At 69bab8b: the re-decide's own R2b, graded at an unconverged profile point below its best world, counts and does not finish (departure 12). The exception is the record's own graded point, unchanged (the same id and χ²): it is certified_reference's world, listed and not counted.
  - **R1 (2026-10-18), departure 12 as revised:** each of the re-decide's own unconverged graded profile points (an R2b's, a MARGIN_DEPENDENT's R2, the band world graded, an R2b read from its reason) that is new goes to certified_reference inside continued_fit's account (list B, (vi)). The record's own point unchanged (the same id, setting and χ²) is still certified_reference's world, listed and not counted.
  - **afea064 (departure 12; R1 as confirmed by the owner, 2026-10-18):** so does the re-decide's own ACCEPT, censored or not, when its world R2 graded lies below the best world and did not converge (a point of the world R2 graded's kind). Before afea064 such an ACCEPT was taken at face value, and the outcome traced at once on a point whose χ² is only an upper bound. The same rule holds in certified_reference's own re-decide (list D).

**B. continued_fit: what it does** (decision 3a; the items marked "departure" are the runner's, open for the dated note).
- **The re-decide.** A re-decide of the draw's own bundle and gold, at the frozen commit and the calibrated T_fit, in a process of its own, with the record's own `--budget-cpu-s`.
  - The decide is deterministic where no CPU budget binds, so the search replays to the record's point.
  - A replay that differs from the record makes the attempt `failed`.
- **The account.** One CPU account, the cap (2,700 CPU-s; 5,400 on the rerun), starts where the replay ends (at `continue_fits`). It holds everything after it:
  - **(i) The continuation.** The full pass's budget-stopped worlds go on in the frozen `continue_fits`, one world at a time, with what is left of the account as the allowance.
    - Worlds in roles (1), (2) and (4), and the margin's target, go on with no round cap (departure 9).
    - When the record's stage was skipped, or the record predates (B), every budget-stopped world goes on with no round cap.
    - Every other world keeps its frozen 6 rounds.
    - A continuation the record skipped goes on in the account (departure 7).
    - The account is checked between worlds, so a world it cannot reach is recorded as not reached instead of being dropped.
  - **(ii) The band refits** go on with `BAND_ROUNDS` and `BAND_STEPS` raised. The band check draws on the account: its own 900 CPU-s beyond the decide's budget become 0.
  - **(iii) The expected Δχ² refits.** `expected_one`'s round cap is raised on a MARGIN_DEPENDENT, or where the outcome rests on the band margin's entries (departure 10). Whether it is raised is fixed from the record's outcome before the decide (departure 11).
  - **(iv) The profiles.** The magnitude profiles are recomputed from the continued worlds by the frozen profile search, with its caps as frozen. A profile point is not refitted further. R2 grades the lowest world the recomputed profiles find.
  - **(v) The later stages.** Every stage after the search is recomputed (class table, magnitude intervals, expected Δχ² and margin, band check, censor mark), and decide's rules give the outcome.
  - **(vi) The re-decide's own new graded points (R1, departure 12 as revised; since afea064 an ACCEPT's world R2 graded too, list A).** When the re-decide's own outcome rests on such a point, a second re-decide runs in the same process: the same overrides and continuation, with certified_reference's extension on those points (list D), each from its point in the first re-decide (by its index, checked by its χ²).
    - Its account is the cap again, from the end of its own replay. It holds the continuation, the later stages and the reference fits: nothing is given back, and certified_reference's own 900 CPU-s do not apply.
    - It runs only when the first re-decide replayed and every other world the line counts finished. Otherwise the points are listed ("not run"), and the line's status is its other worlds'.
    - It is checked against the record and against the first re-decide.
    - **A point it does not profile** is `failed` at the EN 50160 band. At the second-answer band it is read as list D reads it: `not needed` when its band check no longer rests on it (fb814f2).
    - Its reference fits end as list D's.
    - **The points it grades** are read as list D reads its re-decide's. They are listed after a reference certified at their setting (R3; since 46a5e82, a stalled reference too), or under their target when its fit was unmoved (R2). They are `failed` when no certified (or stalled) reference covers them (fb814f2; at d76cec5 all were listed as R3).
    - The line's outcome and record are the second re-decide's (`first_record` is the first's). Its replay, like the first's, is outside the cap (departure 5). Since the revision of 2026-10-18 (later) it is in section 4.9's estimate: about 0.6 CPU-h since its review (the second replay, the continuation and later stages again, and its reference fits), and about 0.8 under the final rules, with afea064's ACCEPT lines.
- **The replay check (afea064).** A round 1 that is the full pass's own refit, set aside (`came_from` "the full pass's own refit"), is one of the full pass's fits, not a round of its own. So the prefix of fits that must replay is counted right on records whose continuation set aside a refit.
- **Twins.** A threshold twin (an evaluation, not a fit) is not continued.
- **The runner:** `research/avmin_diagnostics.py` (69bab8b at this revision, ca5d785 at its review, d76cec5 for the owner's session's reading, fb814f2 at its review and at the revision for R1-R6, 60315e8 at that revision's review (a docstring only), 46a5e82 at the revision for the final rules (the final review and STALL_RULE); [its commit and hash: filled before the run]).

**C. continued_fit: how each world ends, and the line's status** (the runner's `end` per world).

| End | Counts as | When |
|---|---|---|
| converged; stalled (K5); not needed | finished | Stalled: a round changed its χ² by less than `CONV_DCHI2` 0.02. Not needed: the re-decide's outcome no longer rests on the world |
| unmoved (K5a, decision 1) | finished | A continuation that ended "no decrease at a fresh Jacobian", "crossed" or "converged, not kept (above the lowest round)"; a full-pass world stopped on "no decrease" that the decide does not continue; a threshold twin (best world, target or competitor); a band refit whose last start stopped on "no decrease" (the runner reads a refit's last start); an expected Δχ² refit "not used", or stopped on a stop other than its budget below its cap |
| capped | not finished: `unresolved` | The account ran out (`allowance`); a round cap; a world not reached; a band refit whose last start ended on its budget, even when an earlier start was stuck (as k13088's tight best did in its record); band fits stopped by the CPU budget or their steps; since afea064, the band check's tight best (or a band refit) when the band check's fits stopped before its table (or before that refit) on the CPU budget or their steps (on another stop: `not continued`); an expected entry at its raised cap, or observed by the CPU budget; a later stage cut by the budget |
| not continued, or an end the runner does not know | not finished: `failed` | At 69bab8b: a profile point that ended "inside", "far" or "round cap" (a MARGIN_DEPENDENT's R2 graded point, the band world graded, an R2b read from its reason alone); the re-decide's own R2b graded at a new unconverged point (departure 12). Since R1 (2026-10-18) none of these is continued_fit's: the re-decide's own new point goes to certified_reference inside the account (B (vi)), and only one whose id names no profile point is `failed`. Still: band fits that failed; an expected entry left observed by an exception, or at a frozen cap that was not raised; a world missing from the re-decide; a stage skipped again; an unknown `ended`; a point the second re-decide did not profile (at the second-answer band, only when its band check still rests on it, fb814f2); a graded point of the second re-decide that no certified (since 46a5e82: or stalled) reference covers (fb814f2) |
| listed; not run | not counted | The record's own graded point unchanged in the re-decide (certified_reference's world); the points the second re-decide grades after a reference certified (since 46a5e82: or stalled) at their setting (R3), or under their target when its fit was unmoved (R2; fb814f2); the first re-decide's points, certified in the second; and ("not run") new points when the line does not finish on its other worlds |

- A line is `failed` if any counted world failed, `unresolved` if any was capped, and `done` otherwise.
- It is also `failed` with no record, or an ERROR, R0 or OUT_OF_SCOPE decide, or a replay that differs. An R4 is `unresolved`.

**D. certified_reference** (decisions 1 and 3b; the reader's `certified_reference_targets`, transcribed as the runner's `cr_targets`).
- **Applies to:**
  - an R2m at the EN 50160 band on an interval that is undecided or whose reference is not certified;
  - an R2m at the second-answer band (REJECT or BAND_DEPENDENT), likewise;
  - **decision 1:** a REJECT or BAND_DEPENDENT with R2b whose `graded_world` lies below the best world and did not converge. The target is that point's world and magnitude at the primary setting. That world is no longer continued_fit's.
  - **R1 (2026-10-18):** a MARGIN_DEPENDENT whose `graded_world` lies below the best world and did not converge (R2 passed there), at the primary setting; a REJECT or BAND_DEPENDENT whose band check (done or incomplete) graded a band world that is not its tight best and did not converge, at the second-answer band setting; and a REJECT or BAND_DEPENDENT whose R2b reason's `graded_*` fields say it graded an unconverged world below the best world that no `graded_world` shows. The reader's `graded_points` lists them.
  - Inside continued_fit (R1's last item, list B (vi)): the re-decide's own new points of these kinds, and since afea064 an ACCEPT's world R2 graded below the best world that did not converge.
- **What it does.** The frozen decide, re-run with the record's own budget. After the frozen profile of a target magnitude, decide's own reference fit (the world with the fault free) goes on, call after call, until it converges (decide's `resolved`: a converged round within `CONV_DCHI2` of its lowest).
  - It starts from the lowest point of the profile. For an R2b's graded point it starts from that point, found by its index and checked against the record's χ². So does every graded point of R1, with the χ² checked where the record gives it (an R2b read from its reason's fields gives none). The band world graded's point is in the band check's profile at the second-answer band.
  - One CPU account of the cap (900 CPU-s a magnitude; 1,800 on the rerun) starts at the end of the frozen profile. It holds the reference fit and the profile from it.
  - Then the frozen profile search runs again from the certified reference, and decide's rules follow: R2 grades the lowest world found (at the second-answer band, the band check does).
  - No constant is changed. The frozen reference fit stops at a stall, which no constant lifts, so the runner extends `fit.interval.hyd_interval` and `profile_1d` in its own process (departure 2).
  - **STALL_RULE (owner decision of 2026-10-18, built at 46a5e82; K5 and K5a inside certified_reference).** A call of the reference fit that falls by less than `CONV_DCHI2` (0.02), or gives no decrease, ends it.
    - If the fit then lies less than `CONV_DCHI2` below where it started (the graded point or the profile's lowest point), it is unmoved (R2): the frozen profile stands.
    - If it fell further, it is `stalled`: the lowest reference it reached is kept, not converged. The frozen profile runs from it (its first point that fit, "reference fit (stalled)"), and decide's rules follow, as from a certified reference.
- **Status:**
  - `done`: each target's reference fit converged, or was certified already, or the graded point converged in the re-decide.
    - **Decision 3b:** a profile from the certified reference that ends on an uncertified reference again is still `done`, with a note (`after_certified` false).
    - When R2 then grades another unconverged point, the line is `done` too, noted (`graded_after`): this file's reading of decision 1 until 2026-10-18, now R3 of the owner's session's reading. At the second-answer band, the band check's grade is read the same way (the build's reading of R3). Since fb814f2 this holds at the setting of a reference that the decide certified, for every target (an R2m's too), and the line lists the re-decide's own graded points. Since 46a5e82 a stalled reference counts as certified here (`_certified`), and since afea064 the re-decide's own graded points include an ACCEPT's world R2 graded.
    - **R2 (2026-10-18):** a reference fit that stopped with no decrease from where it started is unmoved: `done`, noted (K5a inside certified_reference). At fb814f2, where it started meant its first call, from the graded point or the profile's lowest point. The frozen profile stands. At d76cec5, a fit that fell over earlier calls and then got stuck was unmoved too. From fb814f2 to 46a5e82 it was `failed`.
    - **At fb814f2 a stall did not finish** (review of the revision for R1-R6, from `CertifiedReference.hyd_interval` at fb814f2). The loop ended only when the fit resolved, when a call gave no decrease from where that call started, at the cap, or on an exception. So a fit still falling by less than `CONV_DCHI2` a call went on to its cap (`unresolved`, on both attempts), and one that fell a little and then stuck was `failed`. **Settled by the owner on 2026-10-18 (STALL_RULE, next item).**
    - **STALL_RULE (owner decision of 2026-10-18, 46a5e82):**
      - unmoved (R2): a fit that ends less than `CONV_DCHI2` below where it started: `done`, noted, the frozen profile stands;
      - `stalled`: a fit that fell by `CONV_DCHI2` or more from where it started and then stalled (a call falling by less than `CONV_DCHI2`) or stuck (no decrease): `done`, noted, whether or not the profile from the stalled reference certifies (`after_certified` says which). A point graded again after it is R3's.
  - `unresolved`:
    - the cap ran out, or the budget cut the profile from the certified (or stalled) reference. Inside continued_fit: its account ran out. Since 46a5e82 a cap ends a fit only while it is still falling by `CONV_DCHI2` or more a call;
    - since afea064, the CPU budget (inside continued_fit, its account) cut the frozen profile itself (until then `failed`);
    - a band target whose band check's fits the CPU budget stopped (fb814f2);
    - a later stage that the re-decide's CPU budget cut where the record's did not (fb814f2, departure 14). The record's own cuts, repeated, are listed (R5).
  - `failed`:
    - at 69bab8b only: a reference fit that stopped with no decrease from where it started (certified_reference had no K5a rule; since R2 it is unmoved);
    - a graded point that did not replay (missing, or its χ² differs);
    - a graded point whose id names no magnitude;
    - the frozen profile has no interval, when that is not a budget cut (since afea064; a budget cut is `unresolved`);
    - the frozen profile made no reference fit to continue (a target that starts from the lowest point of its profile);
    - the profile from the certified (or stalled) reference has no interval, when that is not a budget cut (a budget cut is `unresolved`);
    - an EN-band target the re-decide never profiled (departure 8);
    - **since fb814f2:**
      - from fb814f2 to 46a5e82 only: a reference fit that fell from where it started and then got stuck (since STALL_RULE it is `stalled`, `done`);
      - an exception inside the reference fit;
      - a new unconverged graded point of the re-decide's outcome at a setting where no reference was certified (since 46a5e82: or stalled) (R1 makes it certified_reference's, and no further pass is built). Since afea064 such points include an ACCEPT's world R2 graded;
      - a second-answer band target that was not profiled while the band check still rests on its world, or whose band fits stopped for a reason other than the CPU budget;
    - as for continued_fit: no record, ERROR, or a replay that differs.
  - `not needed`: a second-answer band target that the re-decide does not profile because its band check no longer rests on it. That is, the band check did not run, is "not needed" or "slip-dependent", or rests on another tight best (fb814f2; at d76cec5, every such target, whatever the reason).

**What the revision of 2026-10-18 changed in these two rows** (the reviewed rows of 2026-10-17, late evening, summarised):
- **continued_fit, "Applies when".**
  - The reviewed row's five items are list A: item (1), the continued fits; (2), the best world; (3), the world R2 graded; (4), the band check's worlds; (5), the margin. The runner now counts every world of it. At 837353a it had omitted the other continued class-best worlds, a MARGIN_DEPENDENT's graded point, the other band refits and the band margin, and a twin competitor.
  - Item (3), the world R2 graded, moves to certified_reference under an R2b with a `graded_world` (decision 1).
- **continued_fit, "What it does".**
  - The reviewed row gave no round cap to the best world and the margin's target only. Now every world the outcome rests on in roles (1), (2) and (4) has none (departure 9).
  - `expected_one`'s rounds are also raised where the outcome rests on the band margin's entries (departure 10).
  - A skipped stage goes on in the account (departure 7).
- **continued_fit, "Finished when".**
  - K5a's ends finish (decision 1). A twin, a crossing, a converged round not kept, and an expected refit not used no longer make the line `failed`.
  - Profile points that end by their profile's own rule still do not finish. The exception is an R2b's `graded_world`, which is certified_reference's.
- **certified_reference** gains decision 1's target and decision 3b's rule, and this file's reading of decision 1 for a point graded again. Its "finished when" was "the reference fit converged", which still holds.

- **What the revision of 2026-10-17 evening changed in `precondition_read.py`.** Only which worlds make continued_fit apply, and its selftests. Its command line, `diagnostics.jsonl`, the rerun file and the shape of what it reports as applicable (`{diagnostic: why}`) are unchanged.
  - (The items are the reviewed row's, now list A.) Item (1), the continued fits, is new: the reader now reads `continued_fits`, keyed on each entry's `converged` (so "crossed" and "converged, not kept" entries count, as AVMIN.md 17k says at 8359d83).
  - Item (2), the best world, already applied to every unconverged best world.
  - Item (3), the world R2 graded, applied to an R2b only. It now also applies to a MARGIN_DEPENDENT.
  - Item (4), the band check's worlds, gains the band refits and the band margin's upper bounds.
  - Item (5), the margin, gains a threshold twin as the competitor.
  - **Its review** matched worlds by their hydraulic fit. `continued_fits` and the band refits hold hydraulic ids, while `best`, the margin's target and the band check's best hold candidate ids, which carry "+uv_lamp_degraded[…]" on a UV train. It also restored the first version's "why" texts, character for character, for every case the first version read. The draft had reworded four of them: "stopped on budget" had become "stopped on 'budget'"; the margin target's "did not converge" had become "stopped on 'budget'"; "the expected delta chi2 of" had become "the margin's expected delta chi2 of"; and the R2b graded world's line was reworded. Nothing parses these texts: the runner records them as `applies`.
  - On A6's 9 read outcomes at 703108f, which carry no `continued_fits`, the reader gives the first version's `{diagnostic: why}` exactly (section 4.8).
- **What the build of the owner's decisions changed in `precondition_read.py`** (229a6b0 and 69bab8b; sha256 `c5fac6cf…` before, `553ff61b…` after). No copy of `c5fac6cf…` was kept, so this list cannot be checked against a diff here:
  - **Decision 1.** An R2b's unconverged graded profile point below the best world is no longer a continued_fit world. It is a certified_reference target (`certified_reference_targets`), with a "why" text of its own. Every other "why" text is unchanged.
  - **The worlds by role.** `continued_fit_worlds` gives each world an outcome rests on with its role (list A), the definition the runner transcribes.
  - **The commit check.**
    - `--expect-commit` (new) compares each diagnostics line's `commit`, the commit the runner ran at, as a prefix of at least 7 hex characters. With it, each line's agentview_hash must equal its record's.
    - `--expect-version` now means agentview's version string, `0.1.0`. decision.json's `version` names no commit.
    - Both flags refuse on a mismatch.
  - **Every line is checked** (`check_attempts`): T_fit, version, hash and commit, on every line of a diagnostic, not only the final one. Each attempt has one line at most, and an attempt 2 is refused unless attempt 1 did not finish.
  - **Each line must rest on the record read** (`check_base`): its `base` outcome must be this reading's, and its `base` record the draw's decision.json or rerun record. With `--expect-commit`, a line without `base` is refused.
  - Its selftest passes 95 checks (section 4.8).
- **What the review of 2026-10-18 changed in `precondition_read.py`** (sha256 `553ff61b…` before, `ebaaee278c2ca9a9b9d4111a319143c53887b2a2ad78060489c534efb91bfa67` now). Text and selftest fixtures only; no rule, check or output changed:
  - docstrings: the commit check is "found by the review of 2026-10-17, late evening; built with the diagnostics' runner at 229a6b0 and 69bab8b", and so is `check_attempts`; `continued_fit_worlds` cites list A; the rerun file's lines carry no `commit`, and `load_rerun` checks `version` and `agentview_hash`;
  - a comment: a skipped stage is one reason the best world is named (role (4));
  - the selftest's fixtures carry `version` "0.1.0" (agentview's version) in place of the commit-like "abc1234", and its case "a rerun at another commit" is now "a rerun at another version".
  - Its selftest passes 95 checks, as before. A copy of `553ff61b…` is kept beside the earlier copies, at `C:\Users\raimo\AppData\Local\Temp\claude\C--Users-raimo-world-model\b2148cc4-7ef7-4efa-b38d-01ce990bbccb\scratchpad\hybrid-rev\precondition_read-553ff61b.py`.
- **What the owner's session's reading of decision 1 changed in `precondition_read.py`** (2026-10-18; sha256 `ebaaee27…` before, `d0165a4f0bd245d5fdc728022324e5e021319283801eeed76ea28fb04dc6e6fe` now; a copy of `ebaaee27…` is kept in `final-B\superseded\`, with this file as it was before this revision):
  - **R1.** `graded_points` (new) lists the unconverged graded profile points a read outcome rests on, with their kind, world, setting, magnitude, index and χ². `certified_reference_targets` takes them all. `continued_fit_worlds` no longer names "the world R2b graded" (from the reason's fields), "the world R2 graded" or "the band world graded", and `ROLES` drops those three names (`GRADED_KINDS` holds the kinds).
  - **The "why" texts.** Every text of a case the first version read is the first version's, except the R2b read from its reason's fields: it keeps the first version's words, now under certified_reference, with ": a reference fit from it (the owner's session's reading of decision 1, 2026-10-18)" after them. The MARGIN_DEPENDENT's R2 point and the band world graded keep their earlier words, with the same ending, under certified_reference.
  - **R4.** `load_rerun` refuses a rerun line without `commit`, or whose `commit` is not a git commit name (hex, at least 7 characters), and with `--expect-commit` one at another commit (`same_commit`, as the diagnostics lines).
  - **Its selftest passes 103 checks** (95 before): 4 for R1 (a MARGIN_DEPENDENT's point beside its unconverged target, `graded_world` against the reason's fields, the tight best graded or a converged band world, two targets in order) and 4 for R4 (no commit, another commit, not a commit name, a short commit that names the frozen one). The checks R1 changes (a MARGIN_DEPENDENT's point, the reason's fields, the band world graded) now check certified_reference.
  - **A6's 9 read outcomes at 703108f** (section 4.8) were not read again with this reader. Their `{diagnostic: why}` changes only where a record's band check graded an unconverged band world that is not its tight best: that world moves from continued_fit to certified_reference.
- **What the record does not give.**
  - The record does not give the stop of a class-best world per class. So a class-best world that stopped on "no decrease" is not read, unless it is the best world or the margin's target or competitor. The decide's procedure does not continue such a world (a fresh Jacobian from the same point gives the same stop), so the diagnostic could not change an outcome through it.
  - decision.json saves no Jacobian, and saves full parameters only for the worlds it writes as candidates (`cand_json`: `best`, each reading's `best`, `band_check.best`). The class-table entries, profile points, band refits and expected Δχ² entries carry none. That is why the diagnostic replays the decide rather than starting from a saved point.
- **K5 at this build: a gap.** A world the decide's own continuation found stuck stalls again in the diagnostic. It then finishes and cannot change the outcome. But under K5 as approved the diagnostic cannot finish on these worlds:
  - a graded profile point below the best world that did not converge. Rule (a) grades such points, and the frozen code does not continue them. On both smoked R2b draws (k13114, k13088) the R2b rested on one;
  - a threshold twin;
  - a continuation that ends "crossed" or "converged, not kept (above the lowest round)". At 8359d83 the procedure ends a world so, and neither is converged or stalled. Crossings are likeliest where a fault sits at its minimum: the trim at 4 %, as on k13064 and the development fixed trains;
  - an expected Δχ² entry whose refit was not used;
  - a band check whose fits failed.
  - On such an outcome the runner's line is `failed`. The rerun with the cap doubled (section 4.4) ends the same way, because the procedure is deterministic. So the outcome is **not cleared** and its type is excluded (K6), although no diagnostic has shown a defect.
  - Section 6.1 models this (`P_NF`). The proposed amendment K5a (section 1.1) would count these ends as finished. It is not in force.
  - **Answered 2026-10-17, about 22:30 EDT (decision 1, the hybrid).**
    - A threshold twin, a "crossed" or "converged, not kept" continuation, and an expected Δχ² refit not used now finish (K5a, list C).
    - An R2b's graded profile point goes to certified_reference (list D).
    - What still cannot finish is in section 4.4, "Under the hybrid". Section 6.1 models it (`P_GP`, `F_CR`, `P_NF_H`).
  - **Under the owner's session's reading (R1-R2, 2026-10-18; revision of 2026-10-18, later).** Every unconverged graded profile point is certified_reference's, and a reference fit stuck at its first call finishes. What still cannot finish is in section 4.4, "Under the owner's session's reading of decision 1". Section 6.1 models it (`P_GP_R`, `P_GB`, `F_CR`, `U_CR`, `C_CR_R`, `P_NF_R`).
  - **Under the final rules (R1-R6 as confirmed, STALL_RULE; revision of 2026-10-18).** A reference fit that falls and then stalls or sticks finishes too, and one that ends within `CONV_DCHI2` of its start is unmoved. What still cannot finish is in section 4.4, "Under the final rules". Section 6.1 models it (`F_CR`, `U_CR_F`, `S_CR`, `P_NF_F`).
- **The runner at 837353a, against this text** (for the dated note before the run, which lists the departures of the runner's frozen commit):
  - It raises the caps named above. "To convergence" needs the caps lifted, and the frozen constants are kept everywhere else.
  - certified_reference extends the profile's reference fit in its own process, because no constant lifts its stop at a stall.
  - It counts "no decrease at a fresh Jacobian" as a stall (K5a would make this explicit).
  - pairs_all is `failed` on an R0 or OUT_OF_SCOPE decide, and `unresolved` when its budget cut a later stage.
  - Each cap is one account from the end of the replay. The replay is outside the cap (section 4.9).
  - continued_fit's status reads the worlds of its own `resting_on`: the best world, the margin's target, the world R2b graded, the band check's tight best, the band world graded, its fits, and the margin's upper bounds, on the record's outcome and the re-decide's.
    - Of the reviewed row's items, it does not count the other class-best worlds of item (1), the continued fits (it lists them for information and gives them their frozen 6 rounds); the MARGIN_DEPENDENT case of item (3), the world R2 graded; the other band refits (listed for information) and the band margin of item (4), the band check's worlds; or the twin competitor of item (5), the margin.
    - So continued_fit can apply by the reader where the runner counts no world. The line is then `done`, at the re-decide's outcome.
    - The runner's workflow should settle whether its `resting_on` takes these in, or the dated note records the departure. The predictions follow the runner.
    - **Settled at 229a6b0 and 69bab8b:** `resting_on` transcribes the reader's `continued_fit_worlds`, role for role (list A).
- **The runner at 69bab8b, against this text** (revision of 2026-10-18; for the dated note before the run, which lists the departures of the runner's frozen commit). The runner's docstring numbers them. Departures 7-12 are also written into this section's lists A-D, marked "departure". They are still departures from the rows the owner approved (decision 3a), and open for the dated note (section 1.1). ca5d785 changes none of them. **Since 2026-10-18 (R5, R1):** 7 and 9-11 stay as built; 8 is narrowed at fb814f2 (then open: R5 kept "not needed" for every unprofiled second-answer band target); 12 is revised by R1. 13 (69bab8b) and 14 (fb814f2, below) were then open too. **2026-10-18, about 07:15 EDT (owner): departures 8 (as narrowed), 13 and 14 are accepted as built.** Departure 3 is revised by STALL_RULE and departure 12 extended by afea064 (below, "The runner at 46a5e82"):
  1. continued_fit raises `CONT_ROUNDS` (for the worlds the outcome rests on only), `BAND_ROUNDS`, `BAND_STEPS` and, where the outcome rests on an expected Δχ² entry, `expected_one`'s rounds. It replaces the allowances `CONT_BUDGET_S` and `BAND_BUDGET_S` by the cap's account (decision 3a).
  2. certified_reference extends `fit.interval.hyd_interval` and `profile_1d` in its own process.
  3. K5a's ends finish (decision 1). Before it, "no decrease at a fresh Jacobian" counted as a stall. Since R2 (2026-10-18), so does a reference fit of certified_reference that stops with no decrease from where its call started.
  4. pairs_all is `failed` on an R0 or OUT_OF_SCOPE decide, and `unresolved` when its budget cut a later stage.
  5. Each cap is one account from the end of the replay. The replay is outside the cap, and inside decision 2's approved CPU.
  6. continued_fit's status reads the re-decide's own outcome's worlds too, and the later stages' budget cuts.
  7. A continuation the record skipped goes on in the account.
  8. An EN-band certified_reference target that the re-decide did not profile is `failed`. A second-answer band target that it did not profile is `not needed`.
  9. Every full-pass world the outcome rests on goes on with no round cap, not only the best world and the margin's target. On a record whose continuation was skipped, or that has none (development records only), every budget-stopped world does. With the frozen 6 rounds such a world would end "rounds" on both attempts.
  10. `expected_one`'s rounds are also raised on a REJECT or BAND_DEPENDENT whose band margin has an open entry.
  11. Whether `expected_one`'s rounds are raised is fixed from the record's outcome. So a REJECT whose re-decide is MARGIN_DEPENDENT on an entry at the frozen cap is `failed` on both attempts. It cannot trace, although its decision changed. The other rule, raising them always, was left to the owner; R5 (confirmed 2026-10-18) keeps departure 11 as built.
  12. The re-decide's own R2b, graded at a new unconverged profile point below its best world, counts and does not finish. **Revised for R1 (2026-10-18):** the re-decide's own new unconverged graded points (an R2b's, and, by the build's reading, a MARGIN_DEPENDENT's R2 and the band world graded) go to certified_reference inside continued_fit's account, in a second re-decide (list B (vi)).
  13. A calibration run refuses uncommitted changes in `agentview/`, in the runner's files and in `opsim/`. Attempt 2 runs only at attempt 1's commit and T_fit.
  - **Not cleared by construction** (the runner's statement at 69bab8b, not a departure). A graded profile point that is not a reference fit and did not converge lies below its world's χ², so within the profile's threshold, and its refit ends "inside" (`agentview/fit/interval.py`). The frozen profile does not refit it. So where continued_fit replays a MARGIN_DEPENDENT's R2 graded point, the band world graded, or an R2b read from its reason's fields alone, the line is `failed` on both attempts. **Gone with R1 (2026-10-18):** every such point is certified_reference's, and continued_fit reads none.
- **The runner at d76cec5, against this text** (the owner's session's reading, 2026-10-18; for the dated note before the run). **R5: departures 7-11 stay as built, and so do the record's own budget cuts** (`graded_world.cut`, `expected_dchi2.budget`, a competitor observed by the CPU budget), which do not make continued_fit apply. They are listed here:
  - 7. A continuation the record skipped goes on in the account.
  - 8. An EN-band certified_reference target that the re-decide did not profile is `failed`; a second-answer band target, `not needed`.
  - 9. Every full-pass world the outcome rests on goes on with no round cap.
  - 10. `expected_one`'s rounds are also raised where the outcome rests on the band margin's open entries.
  - 11. Whether they are raised is fixed from the record's outcome.
  - Departures 3 and 12 are changed by R2 and R1 (above). Departures 1, 2, 4-6 and 13 are unchanged.
- **The runner at fb814f2, against this text** (the review of d76cec5, 2026-10-18):
  - Departure 3 is narrowed (R2): a fit that fell first is `failed`.
  - Departure 8 now reads why a band target was not profiled, and it holds inside the second re-decide too. That narrows departure 8 as R5 kept it (every such target `not needed`), so it was open for the owner again. The owner accepted it as narrowed on 2026-10-18 (section 1.1).
  - Departure 12 reads the second re-decide's points by list D's rule.
  - Departure 14 is new: certified_reference counts a later stage that the re-decide's CPU budget cut where the record's did not, and lists the record's own cuts.
- **The runner at fb814f2, at the revision for R1-R6 (2026-10-18, later):** unchanged (sha256 `982367ba…37e4c2`; its tests `290e8ca4…2a3506`, 65 passed). R5 keeps departures 7 and 9-11 and the record's own budget cuts as built. Departures 8 (as narrowed), 13 and 14 were then open; the owner accepted them as built on 2026-10-18 (section 1.1). The predictions of section 6 modelled this runner from that revision (section 6.1, the inputs `reading`) until the revision for the final rules.
  - Departure 14 is judged rare in the predictions. `CertifiedReference.hyd_interval` gives back to the decide's budget the CPU from the start of the reference fit to its end, the profile from the certified reference included (as `continue_fits` does). So a later stage cut where the record's was not needs the re-decide's own later stages to cost more than the record's: a band check or interval that the changed grade brings, or CPU noise near the budget. It is held in the unresolved rate (0.05, kept). (Corrected at the review of 2026-10-18: the revision gave a profile from the certified reference that runs long as the cause, but that CPU is given back too.)
- **The runner at 60315e8, at the review of the revision for R1-R6 (2026-10-18):** departure 5's docstring gave section 4.9's estimate as "about 8 CPU-h". It now gives about 9 under the hybrid and about 10.8 under R1-R2. Nothing else changes (sha256 `395246cf…f0531`; its tests unchanged, 65 passed).
- **The runner at 46a5e82, at the revision for the final rules (2026-10-18; pushed):** sha256 `b3df42dc…203ddf`; its tests `95f30924…88660f`, 70 passed. Against the text above:
  - **Departure 3 is revised by STALL_RULE** (owner decision of 2026-10-18): a reference fit that ended less than `CONV_DCHI2` below its start is unmoved (R2), and one that fell further and then stalled or stuck keeps its lowest reference, the frozen profile runs from it, and the line finishes, noted. From fb814f2 to 46a5e82 such a fit was `failed`.
  - **Departure 12 is extended** (afea064): the re-decide's own ACCEPT graded at a new unconverged point below its best world is one of its new points (`_own_points`), in continued_fit's second re-decide and in certified_reference's re-decide alike. R1, as the owner confirmed it, includes this case. The runner also names a point for the owner: an R2m of the re-decide's own outcome, on an undecided or uncertified interval, is not read for certified_reference (section 1.1, "Open for the owner", item 1).
  - **Departure 5's docstring** still gives the estimates up to 10.8 under R1-R2 (unchanged since 60315e8). This file's estimate under the final rules is about 9.9 CPU-h, under the owner's hard limit of 14 (section 4.9).
  - **Departures 8 (as narrowed), 13 and 14** are as at fb814f2, accepted by the owner on 2026-10-18.
  - **Other changes of the final review** (afea064, no departure): `replay_check`'s prefix with a set-aside round 1 (list B); a budget-cut frozen profile `capped`, not `failed` (list D); a band check cut before its table, or before a band refit, gives `capped` ends (list C); pairs_all's `cpu_s` counts the decide's own CPU, which runs in a subprocess (`cpu_of`, `runner_cpu_s`; section 4.9); `CONT_BUDGET_S`'s text.
  - The predictions of section 6 now model this runner (section 6.1, the inputs `final`).
- **Where none applies,** the outcome stands, and it is cleared.
- **Why pairs_all reaches every read outcome.** A pair the screen missed can become the best world. That can change an R2b or R2m REJECT, a MARGIN_DEPENDENT, or a BAND_DEPENDENT through the band check.
- **Where it does not apply.** Where every pair was fitted, `--pairs all` repeats the same decide. Where a single passed the fit check (`fit_pairs` false), `--pairs all` switches pairs on as candidates. That is the relative parsimony reading, not a test of a defect (choice K4).
- **Code.** The diagnostics' runner, `research/avmin_diagnostics.py`, is being built (A11) against `precondition_read.py`'s current input and output formats: on the branch since 6db06d2, at 837353a at the review (sha256 `50d64c4986726d0afc5645217505cf0769a8fece03db8ec9a48019c4045780aa`), [its commit and hash at the run: filled before the run]. It changes no frozen code. Its jobs come from `precondition_read.py --json`, and its test `test_which_diagnostics_apply_matches_the_reader` checks its applicability against the reader's on its own cases.
  - **At the revision of 2026-10-18 it is at 69bab8b** (sha256 `bd0dc58dfcec826a16e16444f67cf316cdb5c663f8e28fc50059fa26ecb9f47b`; its tests `c28e3cc37b02649bda99a1869b182208852d31bda1b17606f0d018dcf351832b`).
  - **At its review (2026-10-18) it is at ca5d785** (sha256 `c969c5f9279ed7a2c919419da61a3ecf420453cf006edd024415676222b2b021`; its tests `4d549e3899f606130e50f297788ce16c6913ac20b5bdf5d37ca4265e32a63947`). ca5d785 changes a note's text and a docstring (list D's "graded again" and its failure cases), and in the tests stops the bytecode beside the reader and re-pins the reader.
    - The test file pins the reader's sha256 (`ebaaee27…` since ca5d785; `553ff61b…` at 69bab8b). It fails on a reader of another sha256 named by `AVMIN_PRECONDITION_READ`. When no reader of that sha256 is found it skips, and fails only with `AVMIN_REQUIRE_READER` set.
    - Its agreement tests compare `resting_on` and `cr_targets` with the reader on 22 hand cases and 3,000 random records.
  - **For the owner's session's reading (2026-10-18) it is at d76cec5** (sha256 `1429191134d2e40072b61291574a1cb5d5995a3a9d96f88280395f65b5f1c3df`; its tests `f73baed9056090f32f788476af6a36e13d865ce865433cb195ccd987970c0ff7`). It builds R1-R4, and it changes only those two files since ca5d785.
    - The test file pins the reader at `d0165a4f…`. Its agreement tests also compare `graded_points` with the reader's, on 27 hand cases and 3,000 random records, which draw every kind of graded point.
    - New tests: the re-decide's own graded points (listed, or waiting for certified_reference); the second re-decide end to end, inside the account (its record, its account, the first re-decide kept); its ends (R2 unmoved, R3 graded again, 3b, a point it does not profile, "not run", the band world graded); certified_reference on the band world graded at the second-answer band (R3 at the band); and a rerun line's commit (R4).
  - **At the review of that build (2026-10-18), it is at fb814f2** (fb814f276bd2850a98170bd449c4bebf0848d889; sha256 `982367ba39615c4ea30276543b5dbc6e5b4430520830aab2a490b6022b37e4c2`; its tests `290e8ca4892fb10a2582f36d8e2f035c6c725a367b3a6a6e32b0b519852a3506`).
    - It changes only those two files since d76cec5.
    - The test file passes 65 tests (61 at d76cec5). Five tests changed and four were added. They cover R2 for a fit that fell first, R3 and the new graded points in both re-decides, a band target that was not profiled, certified_reference's new budget cuts, and an exception inside the reference fit.
  - **At the review of the revision for R1-R6 (2026-10-18), it is at 60315e8** (60315e83cfdf63b03e2df6c5957109122b33e9f5; sha256 `395246cf97768a411bed8f14daef0f1b4c125bd993e2696cf72be474f66f0531`; its tests unchanged, `290e8ca4…2a3506`, 65 passed). It changes departure 5's docstring only (section 2.1).
  - **At the revision for the final rules (2026-10-18), it is at 46a5e82** (46a5e823059ed0756a20a97b8dfcf3aa588406d1, pushed; sha256 `b3df42dcb0bff5be1a5b77fc7bfc40f5d63cb6ba1987e0e426a9224549203ddf`; its tests `95f309248f5bdd63b96a43ba61bcf1a48b8f191c98335108397a8eb9d688660f`).
    - Since 60315e8 the runner and its tests changed at afea064 (the final review) and 46a5e82 (STALL_RULE). 6adf697 and 40ff5bd change the compare tool, `tests/test_avmin.py` and AVMIN.md.
    - The test file passes 70 tests (65 at 60315e8), with the reader `d0165a4f…` (`AVMIN_PRECONDITION_READ`, `AVMIN_REQUIRE_READER` set), run once at idle priority. It leaves nothing beside the reader (checked).
  - It is committed and hashed before the calibration run starts, tested on the A6 rerun's records only (development). Its commit and hash go in this file's dated note before the run (section 2.1, item 5).
  - If that is not met, the calibration's outputs are not opened until it is: the runner log is read for progress and CPU only. The results say so.
  - If outputs were opened first all the same, section 4.7 gets the line "The diagnostics' code was written after the calibration records were open."

### 4.4 When an outcome traces

- **An outcome traces to a known defect** when an applicable diagnostic that finished gives another decision than the read outcome, at the same gold and T_fit.
  - Any change of decision counts: REJECT to ACCEPT, BAND_DEPENDENT to REJECT, MARGIN_DEPENDENT to ACCEPT or REJECT, and so on. The direction is reported.
- **A changed reason with the same decision does not trace** (choice K3). It is reported ("reason changed"). This answers the A6 note's question on k13064: there a continued fit would likely move the R2 label from R2a, while R3 holds at both bands.
- **An applicable diagnostic that does not finish** is run once more with its cap doubled. If the rerun does not finish either, the outcome is **not cleared**.
  - A line's status `unresolved` (a cap stopped it) and `failed` (it could not finish, or the decide failed) both mean "did not finish" (`precondition_read.py`).
  - A `failed` attempt on a world the procedure cannot finish (section 4.3, "K5 at this build") repeats on the rerun, so its outcome is not cleared. The rerun is run all the same, as this rule says, and it costs a replay (section 4.9).
- **Under the hybrid** (owner decisions 1 and 3b of 2026-10-17; section 4.3, lists C and D):
  - **Finishes:**
    - continued_fit: a world that converged, stalled (K5), or ended unmoved (K5a: stuck, crossed, a converged round not kept, a threshold twin, an expected refit not used), or that the re-decide's outcome no longer needs;
    - certified_reference: a reference fit that converged. A profile from it that is uncertified again also finishes (decision 3b), with a note. So does one after which R2 grades another unconverged point (this file's reading of decision 1; since 2026-10-18 R3 of the owner's session's reading, section 1.1).
  - **Does not finish, and repeats on the rerun** (the procedure is deterministic, so the outcome is not cleared unless another applicable diagnostic changes it):
    - continued_fit:
      - a MARGIN_DEPENDENT's R2 graded at an unconverged profile point, the band world graded at such a point, or an R2b read from its reason's fields alone (not cleared by construction, section 4.3);
      - the re-decide's own R2b at a new unconverged profile point (departure 12);
      - a REJECT whose re-decide is MARGIN_DEPENDENT on an expected entry at the frozen cap (departure 11);
      - band fits that failed, an exception, or a replay that differs.
    - certified_reference:
      - a reference fit that stops with no decrease from where it started;
      - a graded point that does not replay, or names no magnitude;
      - a frozen profile with no interval, or (from the lowest point of a profile) with no reference fit to continue;
      - a profile from the certified reference with no interval, when that is not a budget cut;
      - an EN-band target the re-decide never profiled.
  - **Does not finish because a cap stopped it** (`unresolved`): it may finish on the rerun with the cap doubled.
  - Section 6.1 gives the chances (`P_GP`, `F_CR`, `C_CR`, `P_NF_H`).
- **Under the owner's session's reading of decision 1** (2026-10-18, R1-R3; section 1.1; section 4.3, lists A-D as marked). These replace the lists just above where they differ:
  - **Finishes, besides the above:**
    - certified_reference: a reference fit that stops with no decrease from where it started (unmoved, R2; its first call, fb814f2), noted; a point graded again at an unconverged point after a reference certified at its setting (R3), at the primary setting or at the second-answer band, noted;
    - continued_fit: the re-decide's own new graded points, when certified_reference inside its account finishes on them (list B (vi)).
  - **No longer continued_fit's** (so no longer "not cleared by construction"): a MARGIN_DEPENDENT's R2 graded at an unconverged profile point, the band world graded at such a point, an R2b read from its reason's fields alone. Each is certified_reference's, and finishes or not by its rules.
  - **Still does not finish, and repeats on the rerun:**
    - continued_fit: a REJECT whose re-decide is MARGIN_DEPENDENT on an expected entry at the frozen cap (departure 11); band fits that failed, an exception, or a replay that differs; a new graded point of the re-decide whose id names no profile point, or that its second re-decide does not profile; a graded point of its second re-decide that no certified reference covers (fb814f2);
    - certified_reference: a graded point that does not replay, or names no magnitude; a frozen profile with no interval, or (from the lowest point of a profile) with no reference fit to continue; a profile from the certified reference with no interval, when that is not a budget cut; an EN-band target the re-decide never profiled. Since fb814f2 also: a reference fit that fell from where it started and then got stuck; an exception inside it; a new unconverged graded point that no certified reference covers; a band target that was not profiled while its band check still rests on it.
  - **Does not finish because a cap stopped it** (`unresolved`), as above. Inside continued_fit, certified_reference's reference fits draw on continued_fit's account. Since fb814f2 also: a band target whose band fits the CPU budget stopped, and, in certified_reference, a later stage that the re-decide's budget cut where the record's did not. At fb814f2 that included a reference fit still falling by less than `CONV_DCHI2` a call, since a stall did not finish inside certified_reference (section 4.3, list D; settled by STALL_RULE, below).
  - **One more that did not finish under the reading as built at fb814f2:** the band world graded that is a reference fit which stalled (k13088's point 9). Under the hybrid it was continued_fit's, and a stall finished it (K5). Under R1 it is certified_reference's: at fb814f2 it finished only when its reference fit converged or was stuck at its first call. As a stalled fit it most likely falls a little on its next call, so it was rarely unmoved (section 6.1, `U_CR`). An outcome that rests on two graded points (an EN-band R2b's and the band world graded, as k13088's does) finishes only when both do.
  - **Revised 2026-10-18 (later):** section 6.1 gives the chances under these readings (`P_GP_R`, `P_GB`, `F_CR`, `U_CR`, `C_CR_R`, `P_NF_R`). Until then they were the hybrid's as built at 69bab8b, which section 6.5 keeps.
- **Under the final rules** (2026-10-18: R1-R6 as confirmed by the owner, and STALL_RULE; section 1.1; section 4.3, lists A-D as marked "afea064" and "46a5e82"). These replace the lists just above where they differ:
  - **Finishes, besides the above:**
    - certified_reference: a reference fit that ends less than `CONV_DCHI2` below its start (unmoved, R2, noted; at fb814f2 only a first call with no decrease); one that fell further and then stalled or stuck (`stalled`, STALL_RULE, noted), whether or not the profile from its lowest reference certifies; a point graded again after a stalled reference at its setting (R3).
  - **Still does not finish, and repeats on the rerun:** as above, less "a reference fit that fell from where it started and then got stuck" (now `stalled`, finished). "A new unconverged graded point that no certified reference covers" now reads "no certified or stalled reference". It also covers the re-decide's own ACCEPT graded at a new unconverged point (afea064). A frozen profile that the CPU budget cut is now `capped`, not `failed`.
  - **Does not finish because a cap stopped it** (`unresolved`): as above, and a frozen profile cut by the budget (afea064). A reference fit is capped only while it still falls by 0.02 or more a call: a call that falls by less ends it (STALL_RULE).
  - **The band world graded that is a stalled reference fit** (k13088's point 9) finishes again: a next call that falls by less than 0.02 makes it unmoved, and a larger fall that then stalls makes it `stalled`. It is capped only if it keeps falling by 0.02 or more a call to its doubled cap.
  - **afea064's re-decided ACCEPT.** Where continued_fit's re-decide changes the decision to an ACCEPT graded at a new unconverged point below its best world, the outcome traces only after the second re-decide's certified_reference finishes on that point and the decision still differs from the read outcome's. If that reference fit does not finish, the line is not finished. Before afea064 the ACCEPT traced at once.
  - Section 6.1 gives the chances (`F_CR`, `U_CR_F`, `S_CR`, `C_CR_R`, `P_NF_F`; and for afea064's ACCEPT, a sensitivity run).
- **A diagnostic line for a diagnostic that does not apply** is not read.
- **Known-issue signatures.** Each read outcome's record is also tagged with the known issues whose mark it carries. These decide nothing:
  - 1: an R2b on a trim or worn pump fitted below the gold;
  - 2: a best world that stopped on its budget;
  - 3: a borderline or undecided R2m;
  - 4: an R1 on a valve-flow train whose largest per-tag χ²/n is FC-001;
  - 5: an R1 on a station with a drive whose largest per-tag χ²/n is an ST- or SC- tag;
  - 6: a band refit that failed (at the calibrated T_fit too: a regrade flag "… a failed band refit"), stopped short on a stop other than its budget, or lay above a band world of its class.

### 4.5 The files `precondition_read.py` reads

**`diagnostics.jsonl`** has one JSON line per draw, diagnostic and attempt:
- `id` (`cal/k<k>`), `diagnostic` (continued_fit, certified_reference or pairs_all) and `attempt` (1, or 2 for the rerun with the cap doubled);
- `status`: done, unresolved or failed;
- `outcome`: `{decision, reasons}`, required when the status is done;
- `t_fit`, which must equal the calibrated T_fit;
- `version` and `agentview_hash`, which must equal the frozen build's (`version` is "0.1.0", which names no commit);
- optionally, `worlds` and `note`.
- **Revision of 2026-10-18** (the reader at `553ff61b…`, the runner at 69bab8b; unchanged at the review, `ebaaee27…` and ca5d785):
  - `version` is agentview's version string (`0.1.0`), which names no commit. The frozen commit is checked by the new field `commit`: the commit the runner ran at, which `--expect-commit` compares as a prefix of at least 7 hex characters. With `--expect-commit`, the line's agentview_hash must also equal its record's.
  - `base` (new) gives the record the line rests on (its absolute path) and its outcome at the T_fit. The reader refuses a line whose `base` outcome is not this reading's, or whose `base` record is not the draw's decision.json or rerun record. With `--expect-commit`, a line without `base` is refused.
  - The runner writes `commit` in every line, and refuses a run without one.
  - Every line of a diagnostic is checked, not only the final one. An attempt has one line at most, and an attempt 2 needs an attempt 1 that did not finish.

**The rerun file** (`--rerun-outcomes`) has one JSON line per redecided draw, for every NEEDS_RERUN draw and no other:
- `id`, `decision_json` (the redecided record's path), `t_fit`, `version` and `agentview_hash`.
- The reader loads that record in place of the old one, for the outcome, the diagnostics that apply and the signatures.
- It refuses another T_fit (in the line or in the record), another version or agentview_hash (the frozen ones when given, else the old record's), a rerun for a draw that needs none, and a rerun for a draw that is not counted.
- At the revision of 2026-10-18 the rerun file's lines still carried no `commit`. They were checked by `version` and `agentview_hash` only. That point is settled by R4 (below), and is no longer open.
- **R4 (the owner's session, 2026-10-18; reader `d0165a4f…`, runner d76cec5, unchanged at fb814f2):** the rerun file's lines carry `commit` too: `{id, decision_json, t_fit, version, agentview_hash, commit}`. `commit` is the commit the redecided draw's decide ran at: a git commit name (hex, at least 7 characters).
  - The reader (`load_rerun`) refuses a line without one, or with one that is not a commit name. With `--expect-commit` it must name the frozen commit (a prefix of at least 7 hex characters, `same_commit`, as the diagnostics lines' `commit`). The frozen commit is the one `--expect-commit` names, at which both the runner and the redecided draws' decides run.
  - The runner (`load_base`) refuses such a line too, and writes its commit into its line's `base` (`rerun_commit`).
  - So the reading's command (Files) gives `--expect-commit <the frozen commit>` with `--rerun-outcomes`, and both kinds of line are checked against it.
  - `--expect-commit` is one value. So nothing is committed on the opsbench checkout between step 2's redecides and the diagnostics (section 2.5, step 4; review of 2026-10-18).

**Regrade lines** are read as section 2.5, step 2 says. A not-regradable line on a record that is not R0, R4, ERROR or OUT_OF_SCOPE is refused.

### 4.6 Plant types, and the rule

- **Plant types,** from SCOPE-H3A-form plant fields only (archetype, control, drive per unit):
  1. station, every pump on a drive;
  2. station, mixed (at least one pump on a drive and one not);
  3. station, every pump DOL;
  4. DOL train, fixed;
  5. DOL train, valve_flow.
  - Drive trains and vfd_flow trains are outside the calibration (R0 in this build). They are outside AV-min's supported scope in H3b too.
  - **The template (k mod 8) is reported within each type and decides nothing** (choice K7). On stations the reader also reports whether P1 is on a drive. Fault type cannot be excluded (A12).
- **The verdict per type,** in this order:

  | Verdict | When | In H3b |
  |---|---|---|
  | FAIL | Any of its outcomes traces, or is a new-defect outcome | excluded |
  | NOT READ | Otherwise, an applicable diagnostic has no final line yet | the verdict waits |
  | NOT CLEARED | Otherwise, an outcome is not cleared; or the type is still NOT READ at the final check, Sat Oct 24 at 12:00Z (`--final`) | excluded |
  | PASS | Otherwise (every read outcome stands, or the type has none) | kept |
  | NOT TESTED | The type has no counted draw | kept, stated as not tested |

  NOT CLEARED excludes (choice K6), because the rule cannot then show that no rejection traces.
- **PLAN's rule.** A plant type is excluded in H3b if any of its rejections traces to a known defect. Here "rejections" means every read outcome (OD11 (c)).
  - Exclusions apply to H3b's uses of AV-min's decisions on that type, as the work plan reads them: the E3 W and E4 frames (A12, E4a), and E2's frame (section 9, point 12).
  - They go to the owner as OD29's input. The exclusion sizes are OD29's (work plan section 4, batch 6).
- **The risk the A6 note names for stations.**
  - On A6's block, 6 of the 7 REJECTs had best worlds that stopped on their budget.
  - On k13075 the decide's own profile found a world 12.99 lower whose worn magnitude lies inside the tol. So the continued-fit diagnostic would likely have changed that rejection.
  - If calibration draws showed this as often, the precondition would fail on stations. That is a known issue, not a new defect.
  - **The owner used both levers on 2026-10-17** (section 2.2). Rule (a) makes k13075 an ACCEPT inside the decide (smoke). (B) continues the budget-stopped worlds inside the decide. On k13114 and k13088 those worlds were stuck: the continuation stalled at once, and the diagnostic is expected to stall on them too.
  - **The risk has moved.** On both draws the R2b now rests on a graded profile point below the best world that did not converge. Under K5 as approved the continued-fit diagnostic cannot finish on such a point, so the outcome is not cleared and its type is excluded (section 4.3). K5a (section 1.1) would remove this route.
  - **Under the hybrid (decision 1, 2026-10-17),** certified_reference takes such a point. The outcome is cleared or traced when its reference fit converges, and not cleared when the fit is stuck or capped.
  - The runner now counts a MARGIN_DEPENDENT's R2 graded at such a point too, as the reader always did. continued_fit cannot finish there (section 4.3, "Not cleared by construction"). So the risk now runs through MARGIN_DEPENDENT outcomes as much as through R2b ones.
  - **Since the owner's session's reading (2026-10-18, R1-R2),** that point, the band world graded and an R2b read from its reason's fields are certified_reference's too, and a stuck reference fit finishes there (unmoved; since fb814f2, only one stuck at its start, not one that fell first). Such an outcome is then cleared or traced unless its reference fit is capped or fails. The band world graded, now certified_reference's, no longer finishes by stalling (section 4.4).
  - **The chances under this reading** (revision of 2026-10-18, later; section 2.2): about 3.4 types excluded [2-4], against 3.6 under the hybrid as built. No station type is excluded with probability 0.02, and every station type with 0.39. The MARGIN_DEPENDENT route mostly closes (not cleared 1.58 → 0.59). The band world graded, a second point on some outcomes, keeps a share of the R2b and BAND_DEPENDENT outcomes not cleared.
  - **The chances under the final rules** (R1-R6 as confirmed and STALL_RULE; revision of 2026-10-18; section 2.2): about 3.0 types excluded [2-4], against 3.4 under the reading as built at fb814f2. No station type is excluded with probability 0.04, and every station type with 0.29. A stall or a stick after a fall now finishes inside certified_reference, so most of the outcomes not cleared go (not cleared 2.57 → 1.02). A stalled reference can change the decision, so FAIL rises a little (0.503 → 0.544 on stations with every pump on a drive).
  - Section 2.2 gives the chances under the final rules as built at 46a5e82 (P15-P17 and the verdicts by type; since the revision for the final rules). Section 6.5 gives them under the reading as built at fb814f2, under the hybrid as built at 69bab8b, under K5 as approved and under K5a as proposed. They rest on two smoked draws for (B) and on judged rates.
- **A consequence the owner should see before OD29.** E2's M1/M1b frame is DOL trains only (work plan section 9, point 12). An exclusion of both DOL-train types removes bar item 5. An exclusion of fixed DOL trains removes about half of that frame.

### 4.7 Limits of the test, stated before the run

- An R1 caused by issues 4 or 5 (a misfit of FC-001, or of rule 5c on an ST- or SC- tag) is not changed by any of the three diagnostics when its best world converged. So by the rule it stands, and it does not exclude its type. Its signature is reported beside it.
- The same holds for an R2b from issue 1 on a converged best world: a trim fitted low at its own optimum. Trims were fitted at 0.67-0.97 times the gold in development, converged or not.
- The test cannot show that a standing outcome is right. It shows only that no pre-registered diagnostic changes it.
- **A stuck world** (the decide's own continuation stalls at once, or a fresh Jacobian gives no decrease) stays unconverged. The continued-fit diagnostic stalls on it too, so by K5 it finishes and the outcome stands. The test then shows that continuing the fit does not move the world. It does not show that the world is the class's optimum: a lower world elsewhere in the class is found only by the profiles (rule (a)) or by another start, which no diagnostic runs.
- **A world the diagnostic cannot finish** (section 4.3: a graded profile point, a twin, a crossing, a converged round not kept, an expected Δχ² refit not used, a failed band check) leaves its outcome not cleared under K5 as approved. The type is then excluded although no diagnostic showed a defect. That is a limit of the procedure, not a finding, and the results say so for each such outcome.
  - **Under the hybrid (2026-10-18),** the twins, crossings, converged rounds not kept and expected refits not used finish (K5a).
  - The limit remains for the ends listed in section 4.4, "Under the hybrid": chiefly a MARGIN_DEPENDENT's R2 graded point and the band world graded at a profile point, which continued_fit cannot finish, and an R2b's graded point whose reference fit is stuck or capped.
  - **Under the owner's session's reading (2026-10-18, R1-R2),** those points are certified_reference's, and a reference fit stuck at its first call finishes. The limit remains for a reference fit the cap stops, one that falls and then gets stuck, a point that does not replay, and the other failures of section 4.4. It now also reaches the band world graded when its reference fit stalled, which the hybrid finished by the stall (section 4.4).
  - **Under the final rules (STALL_RULE, 2026-10-18),** a reference fit that falls and then stalls or sticks finishes, and so does one that ends within `CONV_DCHI2` of its start. The limit remains for a reference fit still falling by 0.02 or more a call at its doubled cap, a point that does not replay, and the other failures of section 4.4. It also reaches an outcome whose diagnostics the 14 CPU-h limit leaves unread (section 4.9): such an outcome is NOT CLEARED (K6) although no diagnostic ran on it.
  - **An unmoved reference fit (R2) shows only that the free fit from the point did not move** (since STALL_RULE: by less than `CONV_DCHI2`). It does not show that the point is the class's optimum, as for a stuck world under K5a.
  - **A stalled reference (STALL_RULE) shows only that a free fit from the point fell and then stalled or stuck, and where R2 grades from it.** It is not converged, so it certifies less than a converged reference: the regrade rests on a world that a longer fit might still lower.
  - **A finished certified_reference shows only that a free fit from the graded point converged (or stalled), and where R2 then grades.** It does not show that the class has no lower world elsewhere.

### 4.8 The regression check (OD11 (a) as the check)

- **The A6 rerun** of the fresh block (k13062-13121, 20 draws) at the calibration commit is the regression check. Its go conditions are those of the A6 note's dated entry, section 10.1 (2026-10-17 evening, written before the rerun; uncommitted at the earlier revisions, committed as 15d1fa7 on the worldparts-research branch `claude/avmin-h3b-calibration-predictions` at the revision for the final rules, as relayed; the commit it is read at is named in the dated note before the run), which replace section 10's condition "no change outside the band check and the flags". Section 2.2 lists the five:
  - every band check grades the band's lowest world it found, or reports itself incomplete;
  - a draw where neither decision acts keeps A6's decision and reason rules;
  - any other change is listed with the continued or graded world behind it;
  - the `--setting both` regression decide and the slow gold-blind test pass;
  - no continued fit raises an error or an R4, and no draw's later stages lose their intervals to the continuation's CPU.
- **Its rejections decide no exclusion.** The fresh block has been development data since build 4.
- **A test of the tools on real lines.** The A6 rerun's records are regraded with the real `avmin_regrade.py --t-fit 1.25` (gate lookup as A6 ran it, under a development name). Then the classifier and `precondition_read.py --dev-runs` read them, as a development reading. If the diagnostics are run on those outcomes first, as a test of their code before it is frozen, their results are reported apart, labelled development. They would show how often an outcome rests on a world the diagnostic cannot finish (section 4.3). That could inform the owner's choice on K5a (made on 2026-10-17: the hybrid, decision 1). It revises no prediction.
- **The selftests,** on fake records whose regrade lines have the keys `regrade_line` writes at a50ba13. At 9dca24f and 8359d83 (`avmin_regrade.py` is the same file at both) the line's keys are the same; its `misses` entries gain `world`, which neither script reads.
  - `python -I precondition_read.py --selftest` passes 64 checks (36 in the first version, 53 in the revision's draft). **At the revision of 2026-10-18 it passes 95** (81 at 229a6b0, by the build's report: no copy of that reader was kept, so the figure is not reproducible here). At the review of 2026-10-18 (`ebaaee27…`) it passes the same 95. The added checks cover decision 1's targets, the commit checks (`--expect-commit`, `--expect-version` as agentview's version), `check_attempts` and `check_base`. **For the owner's session's reading (2026-10-18, `d0165a4f…`) it passes 103:** R1's targets and R4's rerun commit (section 4.3).
    - They cover the plant types, which diagnostics apply, the signatures, each verdict, `--final`, the new-defect outcomes (R4, ERROR, OUT_OF_SCOPE, NO_RECORD), not-regradable and non-reproducing lines, NEEDS_RERUN and its rerun record, and the refusals (another T_fit, another commit, another walk, a rerun at another version, a rerun for a draw that needs none, a not-regradable line on an ACCEPT).
    - **The revision's 17 cases for continued_fit at this build:**
      - the best world's continued fit ended stalled, after its rounds, on the allowance with 0 rounds, or on another stop: it applies, naming the world once (4);
      - a converged continuation with nothing else open: none applies;
      - a world not reached, another class-best world's stalled fit, and a skipped stage each make it apply (3);
      - a no-decrease best world that was not continued, and a threshold twin (2);
      - an unconverged graded profile point under an R2b, and the same point converged: none (2);
      - a MARGIN_DEPENDENT on converged worlds: none; the same with an unconverged graded profile point; a twin competitor (3);
      - a band refit that did not converge, and its converged control: none (2).
    - **The review adds 11:**
      - entries that ended "crossed" or "converged, not kept (above the lowest round)" with `converged` false (8359d83): it applies (2);
      - the band margin's upper bounds;
      - a UV train's best world, margin target and band refit, each named once by its hydraulic fit, and `_hyd` itself (4);
      - the first version's "why" texts, character for character: an unconverged best world, the margin's target, its upper bounds, and an R2b graded below the best world read from its reason's fields (4).
      - The draft's checks of the twin's and the no-decrease best world's texts now check the first version's text.
  - `python -I classify_rejects.py --selftest` passes 33 (section 5.3), unchanged.
  - The runner's 11 agreement cases (`tests/test_avmin_diagnostics.py: _applicability_cases` at 837353a, read in memory) give the same applicability with this reader as with the runner's `resting_on`, `cr_targets` and pairs_all rule.
  - **At 69bab8b** the agreement test compares worlds, not only applicability. It has 22 cases, world for world and role for role, and 3,000 random records (seed 20261017).
    - The prescribed test command (`idle_pytest.py … tests/test_avmin_diagnostics.py`, with `AVMIN_PRECONDITION_READ` set to this reader) passes 57 tests (rerun at the revision of 2026-10-18, and at its review at ca5d785 with the reader `ebaaee27…`).
    - **For the owner's session's reading (2026-10-18), at d76cec5 with the reader `d0165a4f…`, it passes 61 tests** (57 at ca5d785; two tests replaced and six added, section 4.3). The agreement tests compare worlds, targets and graded points on 27 hand cases and 3,000 random records. The command leaves nothing beside the reader.
    - **At the review of that build (fb814f2), it passes 65 tests** (61 at d76cec5; section 4.3). The command leaves nothing beside the reader (checked).
    - At 69bab8b that command left `final-B\__pycache__\precondition_read.cpython-312.pyc`, because the test loads the reader with `exec_module` and `-I` does not stop the write. Since ca5d785 the test's `_reader()` sets `sys.dont_write_bytecode` while it loads the reader, and the command leaves nothing beside it (checked at the review).
    - **At the revision for R1-R6 (2026-10-18, later), with the runner at fb814f2 and the reader `d0165a4f…`, it passes 65 tests** (rerun). The command leaves nothing beside the reader (checked).
    - `calib_mc.py --selftest` passes (rerun the same day, and at the review). **At the revision for R1-R6** it passes with its new checks: the reading with the hybrid's inputs draws exactly as the hybrid (and the hybrid's run nearest to R1 as that run), the reading's decide is v2's, the hybrid's reads drawn alongside are the hybrid run's, and R2's unmoved points finish with no change.
    - `calib_bykind.py --selftest` (new at the revision for R1-R6) passes: the reading's closed form with the hybrid's inputs is the hybrid's at three shifts, and it matches a direct draw of `calib_mc._read_r` (100,000 draws a kind, within 4 standard errors).
    - **At the review of the revision for R1-R6 (2026-10-18)** the test file passes 65 tests at 60315e8 with the reader `d0165a4f…`, and leaves nothing beside the reader (checked). `calib_mc.py --selftest` passes with new checks: the three new sensitivity runs' inputs, set to what the default says, draw exactly as the default; each moves what it should (a band world graded's point never unmoved at 0; an R2m target that never finishes leaves its outcome traced through `OTHER` or not cleared); and the run with an unfinished certified_reference's other routes leaves every outcome traced or not cleared exactly when it was, and every exclusion as it was. `calib_bykind.py --selftest` passes.
    - **At the revision for the final rules (2026-10-18)** the test file passes 70 tests at 46a5e82 with the reader `d0165a4f…`, run once, and leaves nothing beside the reader (checked). The reader's selftest passes 103 checks and the classifier's 33.
      - `calib_mc.py --selftest` passes with new checks: the final rules with the reading's inputs (`U_CR`, `S_CR` 0, `P_NF_R`) draw exactly as the reading, over several simulations in a row, and so does their last sensitivity run; their decide is v2's, and the reading's reads drawn alongside are the reading run's own; every point stalling finishes each outcome, and a sure change then traces every R2b and BAND_DEPENDENT; with `s_chg` off a stalled reference changes nothing; converged, unmoved, stalled and unfinished come in the stated shares (20,000 draws, within 4 standard errors); afea064's run lowers each trace rate to at most v2's, keeps `OTHER`'s part, gives v2's back with `A_ACC` 0, and leaves the decide-side draws as the default's.
      - `calib_bykind.py --selftest` passes with new checks: the final rules' form with `S_CR` 0 and the reading's inputs is the reading's, and it matches a direct draw of `calib_mc._read_r` with the final inputs (100,000 draws a kind, within 4 standard errors).
- **A smoke of the reader on A6's records at 703108f** (identity lines built from each record at 1.5, no diagnostics; temporary files removed).
  - It read 9 outcomes (8 stations, 1 fixed train).
  - Applicable diagnostics: continued_fit on 8, certified_reference on 2 (k13104, k13115), pairs_all on 3 (k13075, k13083, k13115).
  - Only k13067 needs none: a converged best world, a bounded and certified interval, and no pair stage.
  - No tight best of A6's 8 band checks has χ²_ν between 1.25 and 1.5. At 1.25 no A6 outcome would change: the largest χ²_ν is 1.136.
- **The revised reader on development records** (2026-10-17 evening, and again after its review; applicability only, read in memory, no file written).
  - On A6's 9 read outcomes at 703108f, which carry no `continued_fits`, it gives the first version's `{diagnostic: why}` exactly, on all 9: continued_fit 8, certified_reference 2, pairs_all 3.
  - On the (B) smokes at 9237e05, continued_fit applies to k13114 (REJECT R2b). The why names the continued fit that ended stalled after 1 round, the unconverged graded profile point (12.86, budget) and the band check's tight best (budget).
  - It also applies to k13088 (BAND_DEPENDENT). The why names the stalled continued fit (gap −0.01), the graded profile point that stopped on "no decrease" (4.381), the tight best ("no decrease") and the band world graded (budget).
  - k13075 at e1610e5 is an ACCEPT, not read.
  - **By the runner's status rules at 837353a** (read from the records, no diagnostic run), both smoked read outcomes would be `failed`. On each, the R2b graded a profile point that ended "inside": k13114's point 4 and k13088's best refit. The best worlds' stalled continuations and the band worlds graded (a converged and a stalled reference fit) would finish. Under K5 as approved both outcomes would be not cleared (section 4.3).
  - **The reader at `553ff61b…` on the same records** (revision of 2026-10-18; read in memory, no file written, no diagnostic run; the reader at `ebaaee27…` has the same rules):
    - **k13114:** certified_reference applies to the worn pump, from the graded point 4. continued_fit applies to its continued best world (ended stalled) and to the band check's tight best (stopped on its budget).
    - **k13088:** certified_reference applies to the trim, from the graded point 1 (the best refit, stopped on "no decrease" at its held magnitude). continued_fit applies to the stalled continued fit, to the tight best (its centre start used its 4 rounds on its budget; it goes on with `BAND_ROUNDS` raised and can be capped), and to the band world graded (point 9, a reference fit).
    - k13075 is an ACCEPT, not read.
    - **Under the owner's session's reading (2026-10-18, R1), by the rules alone** (the records were not read again): k13088's band world graded (point 9, a reference fit that did not converge) is certified_reference's at the second-answer band, not continued_fit's. continued_fit keeps its stalled continued fit and its tight best. k13114's worlds are as above. So k13088 rests on two graded points (the trim's point 1 and point 9), and certified_reference finishes there only when both reference fits do (section 6.1, `P_GB`).
  - **What that implies under the hybrid** (read from the records and the runner's rules, no diagnostic run):
    - Neither outcome rests any longer on a world continued_fit cannot finish. A cap can still stop the band refits of k13114 and k13088, which go on with their rounds raised.
      - k13088's tight best was kept from its first start, which stopped on "no decrease" after 1 round. Its second start, from the band box's centre, ran its 4 rounds and stopped on its budget each time, neither projected on its last round nor stalled. The runner reads a refit's last start (`_refit_end`), so this refit is not finished by K5a: it goes on (review of 2026-10-18, from the record).
    - Each outcome now turns on certified_reference: a free fit from the graded point.
    - On all three smokes, no profile of the primary reading made a reference fit. Each stopped on the margin stop.
    - So each such fit would be the first free fit from its point. Whether it converges, is stuck, or runs into its cap is not known from the records.

### 4.9 The diagnostics' CPU (approved by the owner, 2026-10-17; up to 14 CPU-h, a hard limit, 2026-10-18)

- **Expected:**
  - about 13 continued fits at 400-900 CPU-s each, with their later stages;
  - about 3 certified reference fits at 100-300 CPU-s;
  - about 5 `--pairs all` decides (A6's smoke: 3 of 9 read outcomes), each 2-3 times a decide of about 700 CPU-s (AVMIN.md section 17a, build 1: 2.4 times on D1 and 3.4 on dev ops-f3-003).
- **In all: about 5 CPU-h, range 3-7.** This is above the work plan's 0-1 CPU-h for A11, and above the 2 CPU-h line, so it needed the owner's OK.
- **2026-10-17 (owner): the diagnostics' CPU of about 5 CPU-h (3-7) is approved.** It counts toward H3a amendment 1's cap of about 18 CPU-h (OD12 (b)).
- These are judgments, not simulated.
- **At this build** (revision of 2026-10-17 evening), continued_fit is expected to apply to about 11 read outcomes (about 80 % of 14). On a stuck world its fit stalls within a round, a few CPU-s, so the fits themselves cost less than first estimated. Each diagnostic still recomputes the stages after the search (intervals, expected Δχ², band check), a few hundred CPU-s a draw.
- **Revised at the review (2026-10-17, late evening): about 8 CPU-h, range 5-11.** The runner re-decides each draw: continued_fit and certified_reference replay the search before their cap's account starts, and the replay is outside the cap (the runner's departure 5; 300-1,300 CPU-s a decide on A6). The first estimate did not count the replay. Judgments, not simulated:
  - continued_fit: about 11 first attempts and about 4 reruns. The reruns are mostly `failed` attempts, which repeat (section 4.4). Each costs about 700 CPU-s of replay plus 300-600 after it: about 4.7 CPU-h;
  - certified_reference: about 3 outcomes, each a replay plus 100-300 CPU-s of reference fit and a profile from it: about 1.0 CPU-h;
  - pairs_all: about 5 decides at 2-3 times about 700 CPU-s: about 2.4 CPU-h.
- **So the diagnostics will likely pass the approved 7 CPU-h.** By section 8, item 6, as it then read, the owner was to be asked before they went past it (replaced by decision 2, and since 2026-10-18 by the hard limit of 14 CPU-h, below). With the job (7.3 CPU-h) they come to about 15 CPU-h, inside H3a amendment 1's cap of about 18. The A6 rerun is not counted here. (By R6, 2026-10-18, the job does not count: below.)
- **A saving for the owner to consider:** skip the rerun of a `failed` attempt whose failure is a world the procedure cannot finish, since the rerun repeats it. That is about 0.5-1 CPU-h, and needs a dated change of section 4.4.
- **2026-10-17, about 22:30 EDT (owner, decision 2): the diagnostics' CPU of about 8 CPU-h (5-11) is approved,** each diagnostic's replay of the decide included. It counts toward H3a amendment 1's cap of about 18 CPU-h (OD12 (b)).
  - Until 2026-10-18 this file read the line as the top of the approved range, 11 CPU-h, where the owner would be asked during the diagnostics, as the first approval had been read (its range's top, 7). That was this file's reading: the owner's words were "yes to 8 CPU-h". **Replaced on 2026-10-18 (about 07:15 EDT) by the owner's decision: up to 14 CPU-h, a hard limit** (below).
- **Under the hybrid (revision of 2026-10-18): about 9 CPU-h, range 6-12.** Judgments, not simulated, on the simulation's expected counts (section 6.1):
  - **continued_fit, about 4.5 CPU-h:** about 11 first attempts and about 3.5 reruns. The reruns are fewer than at the review, because K5a's ends now finish. Most of the remaining reruns are on a MARGIN_DEPENDENT's R2 graded point (about 1.7 outcomes), which repeats on the rerun. Each attempt costs about 700 CPU-s of replay plus 300-600 after it.
  - **certified_reference, about 2.4 CPU-h:** about 5 outcomes, against about 3 at the review. The new ones are the about 2.6 that rest on an R2b's graded point, a few of which also carry an R2m.
    - Each is a replay plus a reference fit: about 100-600 CPU-s when it converges, a few when it is stuck, 900 when capped.
    - A profile from the certified reference adds 100-300 CPU-s.
    - About 1.5 reruns follow (the stuck and the capped), each a replay plus up to 1,800 CPU-s.
  - **pairs_all, about 2.4 CPU-h:** as at the review.
  - **In all, about 9 CPU-h.** That is inside the approved range but above its centre.
  - With the job (7.3 CPU-h) that is about 16.3 CPU-h, inside H3a amendment 1's cap of about 18. At the top of both ranges (9.1 and 12), the total would pass that cap, and the owner would be asked first (section 8, items 5 and 6). (By R6, 2026-10-18, the job does not count toward that cap: below.)
  - The A6 rerun is not counted here. Whether it counted toward that cap was open; R6 settled it (below: it does not). At A6's own job, 12,367 CPU-s (3.4 CPU-h), the total with it would be about 19.7 CPU-h.
  - The estimate, about 9 CPU-h, is above decision 2's "yes to 8 CPU-h", though inside its range of 5-11 (then for the owner's confirmation; settled on 2026-10-18 by the limit of 14 CPU-h, below).
  - The saving above still applies, now to the MARGIN_DEPENDENT R2 points and to the stuck reference fits: about 0.5-1 CPU-h.
- **2026-10-18, the owner's session's reading (R6; section 1.1): which runs count toward H3a amendment 1's cap.** The cap, about 18 CPU-h, counts only the H3b development runs that pause H3a's sealed runner (`AMENDMENTS-H3A.md`, amendment 1). That runner starts at T_R, 2026-10-20T12:00Z (the amendment's "Timing" line, with the H3a public PR held until Mon 2026-10-19; the amendment cites PREREG-H3A for its list of runs, 9.4.3, not for T_R).
  - **Not counted:** the A6 rerun (Sun Oct 18, night) and the calibration job (planned Oct 20, about 02:00-10:00Z; 7.3 CPU-h, 5.7-9.1). Both run before T_R, when the sealed runner does not yet exist (the amendment's "Timing" line says so of the calibration). The 16.3 and 19.7 CPU-h above add runs the cap does not hold.
  - **Counted:** the diagnostics, and the smokes of H3b's reported-run wrappers (about 1-1.5 CPU-h; the amendment: about 1.5).
    - With the diagnostics at about 9 CPU-h (6-12), as relayed, that is about 10-10.5 CPU-h in all (7-13.5).
    - With the revision for R1-R6's estimate under R1-R2, about 10.8 CPU-h (7-14), it is about 12-12.5 CPU-h (8-15.5).
    - With the final rules' estimate (2026-10-18), about 9.9 CPU-h (7-13), it is about 11-11.5 CPU-h (8-14.5); at the hard limit of 14, about 15-15.5.
  - **Counted too if they run after T_R:** the baselines, about 2 CPU-h (review of 2026-10-18). Amendment 1 keeps them on 9.4.3's list of runs that pause the sealed runner, as it cites that list; it removes only M8. Their timing is not fixed here.
    - With them, about 12-12.5 CPU-h (9-15.5) at the diagnostics' 9 CPU-h, and about 14-14.5 CPU-h (10-17.5) at 10.8. Under the final rules, about 13-13.5 CPU-h (10-16.5), and about 17-17.5 at the hard limit of 14.
  - All are inside the cap of about 18 CPU-h, the top of the widest range (17.5) too.
  - The calibration's own CPU still needs the owner's OK under OD5 (section 2.4), and the runner pauses past 9 CPU-h. R6 changes only what the amendment's cap counts. The amendment's rule that a run over about 2 CPU-h needs the owner's OK still holds.
- **Revised 2026-10-18 (later), under R1-R2 as built at fb814f2: about 10.8 CPU-h, range 7-14** (the revision quoted about 10.5; its review corrected the sum and the second re-decides' cost). Judgments, not simulated, on the reading's expected counts (section 6.1), with the hybrid's costs per attempt:
  - **continued_fit, about 3.7 CPU-h:** about 10.5 first attempts and about 1 rerun.
    - A MARGIN_DEPENDENT whose only unconverged world was its graded point no longer applies.
    - The hybrid's about 3.5 reruns were mostly a MARGIN_DEPENDENT's R2 point, which repeated. Under R1 that point is certified_reference's. The rerun left is for a world no diagnostic can finish (0.4 outcomes) or a cap.
    - Each attempt costs about 700 CPU-s of replay plus 300-600 after it.
  - **continued_fit's second re-decides, about 0.6 CPU-h** (R1's last item, list B (vi); not in the hybrid's estimate). One runs on a line whose re-decide grades a new unconverged point, which needs a world that is not stuck: about 1.3 lines (10.5 × 0.25 not stuck × 0.5). Each is a second replay (about 700 CPU-s), the continuation and later stages again (300-600) and its reference fits (about 500): about 1,650 CPU-s. (The revision counted the replay and the reference fits only: about 0.5 CPU-h.)
  - **certified_reference, about 4.1 CPU-h:** about 8 read outcomes, against about 5 under the hybrid. They are the 6.4 on graded points (7.3 points in all), and about 1.5 more with an R2m target alone.
    - Each is a replay plus a reference fit per target: about 100-600 CPU-s when it converges, with a profile from it of 100-300; a few CPU-s when it is stuck at its first call (R2, and no rerun); up to 900 when capped. That is about 1,200 CPU-s an outcome on attempt 1.
    - About 2.4 reruns follow (the 2.1 outcomes not finished on a graded point, and capped R2m targets). Each is a replay plus up to 1,800 CPU-s: about 2,100 CPU-s.
  - **pairs_all, about 2.4 CPU-h:** as at the review.
  - **In all, about 10.8 CPU-h (7-14)** (3.7 + 0.6 + 4.1 + 2.4), about 1.8 above the hybrid's 9 and 2.8 above the approved 8. The range, about ±3.5, is the hybrid's ±3 widened for the new judged counts. (The revision quoted about 10.5, against its parts' sum of 10.7.)
    - R1 moves the repeating MARGIN_DEPENDENT reruns out of continued_fit. But it adds certified_reference lines, each with a replay of its own, and the band world graded's reference fits.
    - R2 saves the reruns of the fits stuck at their first call.
  - The saving above (skip the rerun of an attempt that repeats) now applies only to the worlds no diagnostic can finish: about 0.2-0.5 CPU-h.
- **The estimate was above the approved CPU** (as the revision for R1-R6 stated it, for the owner's confirmation): decision 2 approved "yes to 8 CPU-h".
  - The diagnostics were estimated at about 9 CPU-h (6-12) as relayed (the hybrid's estimate), and at about 10.8 CPU-h (7-14) under R1-R2. So the estimate was about 1-2.8 CPU-h above what was approved.
  - This was not a breach: the approval was for an estimate, and no diagnostic has run.
  - The owner was asked to confirm an estimate, or to set another line, before the diagnostics start. **Answered on 2026-10-18 (next item).** This file's 11 CPU-h line is replaced.
- **2026-10-18, about 07:15 EDT (owner): the diagnostics' CPU is approved up to 14 CPU-h.** The owner noted "this keeps rising and rising".
  - **The owner's session treats 14 as a hard limit.** No new diagnostic line starts once the diagnostics' total passes 14 CPU-h. An outcome whose diagnostics are left unread then counts as NOT CLEARED (K6), and excludes its type.
  - **How the total is read** (this file's reading of the rule's words). It is the sum of the diagnostics lines' `cpu_s`. Since afea064 a pairs_all line's `cpu_s` includes its decide's own CPU (the record's `cost.cpu_s`), which runs in a subprocess the runner's clock does not see (`cpu_of` says so, `runner_cpu_s` keeps the runner's own). continued_fit's and certified_reference's lines count their re-decides, which run in the runner's process. The rule stops new lines only, so a line that is running when the total passes 14 finishes, and the total can end above 14 by that line.
  - It counts toward H3a amendment 1's cap of about 18 CPU-h by R6. At the limit, with the wrapper smokes (about 1-1.5), that is about 15-15.5 CPU-h, and about 17-17.5 with the baselines if they run after T_R: inside the cap.
- **Revised 2026-10-18 (the final rules: R1-R6 as confirmed and STALL_RULE, as built at 46a5e82): about 9.9 CPU-h, range 7-13.** Judgments, not simulated, on the final rules' expected counts (section 6.1), with the reading's costs per attempt:
  - **continued_fit, about 3.6 CPU-h:** about 10.5 first attempts and about 0.9 reruns. The rerun left is for a world no diagnostic can finish (0.3 outcomes, against 0.4) or a cap. Each attempt costs about 700 CPU-s of replay plus 300-600 after it.
  - **continued_fit's second re-decides, about 0.8 CPU-h:** the reading's about 1.3 lines, and about 0.4 lines more for afea064's re-decided ACCEPT (about 1.5 changes by continued_fit, of which `A_ACC` ends in such an ACCEPT, section 6.1). Each is about 1,650 CPU-s, as under the reading. STALL_RULE ends its reference fits sooner, but a stalled one then runs a profile from its lowest reference.
  - **certified_reference, about 3.1 CPU-h:** about 8 read outcomes, as under the reading (6.4 on graded points, 7.3 points in all; about 1.5 more with an R2m target alone).
    - Attempt 1 is about 1,200 CPU-s an outcome, as before. A fit that stalls now ends at that call instead of running to its cap, but it then runs the frozen profile from its lowest reference (100-300 CPU-s), as a converged one does.
    - About 0.8 reruns follow, against about 2.4: the 0.4 outcomes not finished on a graded point after the rerun, those an attempt-1 cap stops and the rerun finishes, and capped R2m targets. Each is a replay plus up to 1,800 CPU-s: about 2,100 CPU-s.
  - **pairs_all, about 2.4 CPU-h:** as at the review. afea064 changes what its line reports (the decide's CPU included), not what it costs: the estimate always counted the decides.
  - **In all, about 9.9 CPU-h (7-13)** (3.6 + 0.8 + 3.1 + 2.4), about 0.9 below the reading's 10.8. The range is ±3, the hybrid's: STALL_RULE removes most of the reruns the reading's wider range allowed for.
    - STALL_RULE saves most certified_reference reruns (about 1.0 CPU-h). afea064's ACCEPT lines add about 0.2.
  - **Against the hard limit of 14 CPU-h:** the top of the range, 13, is below it. How likely the limit is to bind is not estimated: the estimate is a judgment, not simulated. If it binds, the outcomes left unread are NOT CLEARED, which can only add exclusions. The predictions of section 6 do not model it.
  - The saving above (skip the rerun of an attempt that repeats) still applies only to the worlds no diagnostic can finish, now 0.3 outcomes: about 0.15-0.4 CPU-h. It would need a dated change of section 4.4.

---

## 5. Classification of every outcome (the classifier)

### 5.1 The rule

- **The frozen rule is reused,** except for the changes below. It is the rule of `PREDICTIONS-AVMIN-FRESH-2026-10-08.md`, as FRESH2 section 2 reused it unchanged, transcribed in `predictions-avmin-fresh-2026-10-08/classify_rejects.py` (sha256 `b0a320cd…ea154e9b`, commit 0bcd997), which is not edited.
- **The new transcription is `classify_rejects.py`,** beside this file. Its docstring repeats the changes. This text is authoritative.
- **Every counted draw is classified at the calibrated T_fit** (`--regrade`), and each redecided record as it is. No category is added or moved after the run. A case the rule handles badly is reported as such, with the rule's label kept.

### 5.2 The changes, and why

| # | Change | Why |
|---|---|---|
| C1 | The reading is the decision's primary reading (`primary.reading`, documented/ticket); a build-5 record keeps wide/ticket | The default run has no wide reading (OD1 (b), the follow-up of 2026-10-17). The frozen file read `readings["wide/ticket"]`, which no longer exists |
| C2 | R3's witness is the margin's competitor, and its gap the margin's Δχ² (expected; `gap_kind`) | R3 rests on the nearest class by the expected Δχ² (OD2 (c)), which can differ from the nearest by the observed one |
| C3 | R2a's gap is the gold class's expected Δχ² where the expected table holds it, else the observed one | The same measure as the margin, where it exists. On k13064 the gold's class lies at expected 6.1e-5 against observed 3.32 |
| C4 | A boundary refit (`[present:` or `[sub:`) counts as a twin (`[twin-`) | Both hold a fault on the other side of its minimum. On k13064 the gold's class exists only as a boundary refit at the trim's 4 % minimum. The frozen rule called it an interior witness; the A6 note reads it as a boundary tie (class A) |
| C5 | R2m: "not determinable", after the R3 branch and before R2b. Subtypes: borderline; undecided; also R2b; best world did not converge. On the R2a and R3 branches, "also R2m" | The R2m proposal of AVMIN.md section 17i, part (b), with the borderline label of OD7 (a). One category: a record the rule cannot place stays "other: no rule matched", as frozen. §17j left open whether "not determinable" is a second category; this file makes it R2m's (choice K8) |
| C6 | R2b: "tolerance", subtype "best world did not converge". Under rule (a), which the owner took on 2026-10-17, an R2b that carries the world graded's own fields (`graded_converged`; every R2b on a reading with `graded_world` does, since 565c45f) is read from them: subtype "world graded did not converge" | F4's field, read by the precondition's signatures. Under rule (a) the R2b rests on the world graded, not the best world (AVMIN.md 17k) |
| C7 | MARGIN_DEPENDENT: "margin-dependent". Subtypes: upper bound, or between power 0.10 and ln 3; observed fallback; target did not converge; boundary or interior competitor | Reported apart (OD2 (c)). The competitor is read as R3's witness is |
| C8 | BAND_DEPENDENT: "band-dependent". The subtype says why (does not survive: there ACCEPT or MARGIN_DEPENDENT; incomplete, with each reason's short name; fits stopped; slip-dependent); `en_band` gives the EN-band rejection's own label. With a regrade line, why a check is incomplete is read from the line's flags ("band check incomplete: …") | Reported apart (OD1 (b)). The record keeps the EN-band reasons, so their label is still known. The line's flags hold the check's state at the calibrated T_fit, which can differ from the record's (section 3.1) |
| C9 | ACCEPT: subtype censored or uncensored (H3b records). An ACCEPT made by the regrade reads the record's censor mark (`censor.censors`) | A censored ACCEPT is reported apart. The record's `censored` is false on a record that was not an ACCEPT, and decide's `documented_outcome` reads `censor.censors` |
| C10 | NEEDS_RERUN: "needs rerun" | A regrade's own outcome, for a raised T_fit |
| C11 | `--regrade`: the regraded decision and reasons replace the record's, and the line's flags are kept beside it. A not-regradable line (R0, R4, ERROR, OUT_OF_SCOPE) leaves the record as it is. A line that does not reproduce its record is refused: that draw is decided again, and its new record is classified | The outcome at the calibrated T_fit (OD8b) |
| C12 | R1: the largest per-tag χ²/n is named (H3b records) | Descriptive only; known issues 4 and 5 are per-tag |

### 5.3 Checks

- **The selftest** (`python -I classify_rejects.py --selftest`) passes 33 checks:
  - 19 fake records, one per branch, each against the label this text gives it;
  - the band-dependent record's `en_band`, and k13064's expected gap;
  - regrade lines with the keys `regrade_line` writes: one at a lower T_fit that turns an ACCEPT into R1, a refused non-reproducing line, an unchanged line, not-regradable lines on R4 and ERROR (classified from the record) and on an ACCEPT (refused);
  - an ACCEPT made by a higher T_fit that reads the censor mark;
  - a surviving REJECT that a lower T_fit makes BAND_DEPENDENT (a failed band refit), labelled from the line's flags;
  - rule (a)'s R2b fields (C6);
  - on seven build-5-shaped records (no `primary`), the frozen file and the new one give the same labels.
- **On the 20 A6 records** (development, at 703108f, with identity lines):
  - 11 accept (8 censored, which matches A6);
  - k13064 boundary tie (gap 6.1e-5, expected);
  - k13067 not determinable (borderline);
  - k13075, k13088 and k13114 tolerance (best world did not converge);
  - k13083 margin-dependent (between power 0.10 and ln 3; interior competitor; its record predates D3, so no target is recorded);
  - k13104 band-dependent (does not survive: there ACCEPT; en_band: not determinable, borderline, undecided);
  - k13112 not determinable (borderline; best world did not converge);
  - k13115 not determinable (borderline; undecided; also R2b; best world did not converge).
- **The critics' probes** (fake records shaped as the a50ba13 code writes them: an R4 draw with its real not-regradable line, an ACCEPT made by T_fit 2, a BAND_DEPENDENT made by T_fit 1.25, a margin entry that is an unresolved upper bound, OUT_OF_SCOPE, and a NEEDS_RERUN draw with its rerun record) pass 8 of 8 on the first version's scripts. They were not rerun at the revision of 2026-10-17 evening or at its review, because they write temporary files beside themselves. The revision changed the classifier's text only (C6's docstring and comments) and the reader's continued_fit applicability, whose MARGIN_DEPENDENT probe is also a selftest case. The review changed the reader's matching of UV worlds and restored the first version's "why" texts; the probes read decisions and verdicts, not those texts.

---

## 6. Predictions

### 6.1 How the numbers are made

- **Counts** are expected values, with an 80 % interval in brackets. Each interval is the shortest whole-number range that holds at least 80 % of the simulated runs (most hold 80-93 %). P3, P9 and P12 give 10-90 % ranges.
  - **Quoting (review of 2026-10-18).** Where the hybrid's printed value lies on a rounding half, so that its shorter form cannot be settled from the output, it is quoted as printed: P14 2.95, P27 0.35, the first type's verdict 0.445 / 0.305 / 0.250, and every station type excluded 0.445. The reading's values are quoted the same way (review of the revision for R1-R6): DOL trains, fixed, FAIL 0.465, and DOL trains, valve_flow, PASS 0.485, as printed.
  - The decide-side values (P1-P13), reviewed before and the same draw for draw, keep their quoted forms in every column. P8's "tolerance" is printed 2.25 and quoted 2.3. The scored item is its interval, [1-4], not its mean.
- **Probabilities** are the share of simulated runs.
- **The simulation:** `basis/calib_mc.py`, 40,000 runs, seed 20261019. Its output is `basis/calib_mc.out.txt`. It reads no task and no AV-min output: the walk comes from the generator's stated probabilities, and the costs are A6's, typed in.
  - **Revised 2026-10-17 evening, and reviewed.** The default inputs (`v2`) are those of the build of (a) and (B), each stated below as "revised" (and "reviewed" where the review changed it). `--sens` adds the 17 sensitivity runs quoted here, 40,000 runs each. `--part` and `--sens-runs` split a run into parts of a few minutes; the parts, in order, add up to the whole, since each run draws from its own seed.
  - `--inputs v1` reproduces the first version's output (options (b) and (a)) draw for draw. Its output equals the first version's `calib_mc.out.txt` byte for byte, so the old values in section 6.5 can be checked.
  - `--inputs draft` reproduces the main block of the revision's draft (before its review) draw for draw.
  - **Revised 2026-10-18 for the owner's decisions of 2026-10-17.** The default inputs are now `hybrid`: the build of (a) and (B) under decision 1, as the runner at 69bab8b builds it. Its output is `basis/calib_mc.hybrid.out.txt`, with 14 sensitivity runs.
    - `--inputs v2` (K5 as approved, as reviewed), `k5a`, `draft` and `v1` draw exactly as before. `--inputs v2 --part main` reproduces the first block of `calib_mc.out.txt` byte for byte (checked at this revision), and that file is kept unchanged. So every earlier column of section 6.5 can still be checked.
    - The hybrid changes no decide. Its read draws come from their own stream, Random(seed + 1). So its decide-side values (the decision mix, the censor marks, T_fit and the CPU: P1-P13) are v2's draw for draw. Only the precondition's items (P14-P27, the verdicts) move.
    - The main stream also draws v2's own reads beside the hybrid's. So the same simulated calibration is read both ways (the paired comparison, section 6.5).
  - **Revised 2026-10-18 (later) for the owner's session's reading of decision 1 (R1-R2).** The default inputs are now `reading`: the hybrid under R1 and R2, as the runner at fb814f2 builds them (below). Its output is `basis/calib_mc.reading.out.txt`, with 17 sensitivity runs (20 since its review, below). The by-kind figures are `basis/calib_bykind.py --reading` (`basis/calib_bykind.reading.out.txt`).
    - `--inputs hybrid` prints `basis/calib_mc.hybrid.out.txt` byte for byte, and `v2`, `k5a`, `draft` and `v1` draw exactly as before. Checked at this revision: the whole of `calib_mc.hybrid.out.txt`, the whole of `calib_mc.out.txt` (v2 with its 17 sensitivity runs, then k5a), the first version's output (`--inputs v1`, `…\avmin-calib-pred\final\basis\calib_mc.out.txt`), and `calib_bykind.out.txt`, each byte for byte.
    - The reading changes no decide. Its read draws come from Random(seed + 1), as the hybrid's do, so its decide-side values (P1-P13) are v2's draw for draw.
    - Its main block also draws the hybrid's own reads (from a second Random(seed + 1): the hybrid run's, draw for draw) and v2's (on the main stream). So the same simulated calibrations are read three ways (the paired lines, section 6.5).
    - **Reviewed 2026-10-18.** Three sensitivity runs of the reading are added before its last two (20 runs in all), one for each simplification the critic named (below: `U_CR`, and "How they combine"). `calib_mc.reading.out.txt` gains their three lines; every other line is byte for byte as before (checked). No input changes. The comments on `C_CR_R` and `P_NF_R` are reworded.
  - **Revised 2026-10-18 for the final rules** (R1-R6 as confirmed and STALL_RULE, owner decisions of 2026-10-18). The default inputs are now `final`: the reading, with STALL_RULE as the runner at 46a5e82 builds it (below). Its output is `basis/calib_mc.final.out.txt`, with 22 sensitivity runs. The by-kind figures are `basis/calib_bykind.py --reading --final` (`basis/calib_bykind.final.out.txt`).
    - `--inputs reading` prints `basis/calib_mc.reading.out.txt` byte for byte, `--inputs hybrid` prints `basis/calib_mc.hybrid.out.txt`, and `v2`, `k5a`, `draft` and `v1` draw exactly as before. Checked at this revision, byte for byte: the whole of `calib_mc.reading.out.txt`, `calib_mc.hybrid.out.txt` and `calib_mc.out.txt`, the first version's output, and both `calib_bykind.py` outputs.
    - The final rules change no decide. Their read draws come from Random(seed + 1), as the reading's do, so their decide-side values (P1-P13) are v2's draw for draw.
    - Their main block also draws the reading's own reads (from a third Random(seed + 1): the reading run's, draw for draw), the hybrid's and v2's. So the same simulated calibrations are read four ways (the paired lines, section 6.5).
- **Not simulated:** the CPU of the diagnostics (section 4.9), and the subtype splits marked "judgment".
- **The per-draw outcome probabilities (as built at a50ba13: before rule (a), (B) and R1).** A shared shift of every ACCEPT probability, sd 0.5 on the logit scale, stands for how well A6's picture carries over. FRESH2 used 0.45 on 24 draws. Here the rates rest on the same 20 development draws, decided three times, with fixes tuned on them, and FRESH2 missed 3 of its 11 counts against 1.2 expected.

| Draw kind | ACCEPT | R2m | R2b | R2a or R3 | MARGIN_DEP. | BAND_DEP. | Basis |
|---|---|---|---|---|---|---|---|
| Station single, trim | 0.15 | 0.35 | 0.15 | 0.10 | 0.10 | 0.15 | A6 at the fix commit: 0 of 4 trims accepted (k13064 R2a+R3, k13088 band-dependent, k13104 R2m, k13112 R2m); b6m 1 of 4; every development single trim rejected (FRESH2 section 3.2) |
| Station single, strainer | 0.75 | 0 | 0.10 | 0 | 0.075 | 0.075 | A6 2 of 2 accepted (k13080, k13120). FRESH2's prior was 0.60, for the held-level equivalence. 0.75 lies between them |
| Station single, check valve | 0.80 | 0.04 | 0.08 | 0 | 0.04 | 0.04 | A6 2 of 2 (k13072, k13096); development 2 of 2 |
| Station single, low level | 0.50 | 0.05 | 0.05 | 0.15 | 0.20 | 0.05 | None in A6. Development 1 of 2 accepted, 1 tie with a throttled valve at its minimum |
| Station double | 0.46 | 0.22 | 0.13 | 0.04 | 0.10 | 0.05 | A6 3 of 7 accepted, 2 of 7 R2m; b6m 3 of 7 accepted (k13083, k13091, k13107), 3 of 7 R2m; development pairs 8 of 8 accepted, after fixes tuned on them |
| Fixed DOL train, no fault | 0.30 | 0 | 0 | 0.325 | 0.325 | 0.05 | A6 1 of 1 (k13102, clear at expected 2.618). Development: 4 of 4 tied at a fault's minimum under builds 1-3 (the trim at 4 %, or pipe scaling at 8×; observed Δχ² 0.03-1.54), which OD2 (c) reads as R3 or margin-dependent. So 1 of 5 decided draws would accept under OD2 (c) |
| Fixed DOL train, single fault | 0.50 | 0 | 0.30 | 0.05 | 0.08 | 0.07 | A6 1 of 2 (k13090 ACCEPT, k13114 R2b); FRESH2's prior judgment 52 %, not an observation |
| Valve-flow train, no fault | 0.78 | 0 | 0 | 0.05 | 0.12 | 0.05 | A6 1 of 1 (k13062); development 3 of 3 |
| Valve-flow train, single fault | 0.60 | 0 | 0.25 | 0.03 | 0.07 | 0.05 | A6 1 of 1 (k13082); FRESH2's prior judgment 55 %, not an observation |

- **Rule (a)** (kept from the first version). 25 % of the R2b of the table above become ACCEPT and 5 % become R2m. The k13075 pattern was 1 of A6's 3 R2b-bearing rejections that are not band-dependent (k13075, k13114, k13115).
  - The smokes confirm both cases they reached: k13075 became an ACCEPT, and k13114 stayed R2b (its lowest world found, 12.86, misses the tol).
  - k13115 cannot become an ACCEPT by rule (a) alone, since its R2m also fires.
  - The smokes add no case beyond the rate's basis, so the rate is kept.
- **(B), revised and reviewed.** A further 7.5 % of the R2b that rule (a) leaves become ACCEPT, through the decide's own continuation. That is the share of continued worlds not stuck (0.25), times the chance that such a world then converges inside the tol (0.3, judgment), times the share of R2b resting on an unconverged best world (1: A6's 4 R2b-bearing outcomes, k13075, 13088, 13114 and 13115, all carried F4's flag).
  - The draft used 5 %, from "4 of 6". The 6 were A6's REJECTs with a budget-stopped best world, not its R2b-bearing outcomes. At 5 % the figures are the same to two decimals (types excluded 3.54, `--sens`).
  - The smokes: 0 of 2 changed by (B).
  - (B) moves no other rate of the table. Its other possible effects are not modelled, for example on an ACCEPT whose best world left 2B on every round (A6's k13107). The A6 rerun will show them, but it is not used here.
- **R0, R4, ERROR, OUT_OF_SCOPE or NO_RECORD** on a counted draw: 0.01 per draw. There was none in the 20 fresh-block draws, each decided three times (FRESH2's first contact, b6m, A6).
- **A new defect class.** A 10 % chance of one class that hits a quarter of one type's draws. Its outcomes trace with 0.80.
  - Each of the last two runs found a new defect class that changed 2 of 20 decisions: FRESH2's pair-screen miss and A6's D1. FRESH2 used 15 %.
  - It is kept at 10 % because both classes were fixed, and the A6 rerun checks the second before the run. A new class would have to lie outside what the fresh block reaches.
  - With the chance at 0.5: ACCEPT 15.7, types excluded 3.6 (reviewed; the draft: 15.65 and 2.6; first version, option (b): 14.7 and 3.4).
- **χ²_ν.**
  - The bulk follows N(0.99, 0.075). A6's range was 0.829-1.136.
  - A misfit tail per draw: 0.02 on stations with a drive, 0.01 on all-DOL stations and on fixed trains, 0.035 on valve-flow trains (FC-001). These rates are multiplied by a shared factor (log sd 0.7). A tail draw's value is log-uniform on 1.15-31.
  - The basis: no draw above 1.14 in A6 or b6m. FRESH2's first contact had two R1, at χ²_ν 3.33 and 30.45 (pair-screen misses, fixed in build 4). On that block the cap would have bound. Build 1's R1s on drive stations and valve-flow trains were fixed by rule 5c and by logging FC-001.
  - On each first contact with fresh draws so far, R1 appeared on 2-3 draws from a defect class later fixed (FRESH2: 2 of 20; build 1: 3 of 9 stations with P1 on a drive, fixed by rule 5c). This file assumes those fixes hold. With the tail rates doubled, P(T_fit = 1.25) is 0.63 and the cap binds with probability 0.26 (reviewed; the draft 0.63 and 0.27; first version 0.64 and 0.26).
- **Censored given ACCEPT:** stations 0.8 (A6: 6 of 7), trains 0.6 (A6: 2 of 4).
- **CPU.**
  - A6's per-draw decide CPU is resampled by type and outcome: station ACCEPT (7 values), other station outcomes (8), fixed-train ACCEPT (2), other fixed-train outcomes (1), valve-flow trains (2). Each draw gets log noise with sd 0.25, and all draws a shared log factor with sd 0.15.
  - Plus 25 CPU-s per band-checked rejection; times 1.8 when χ²_ν > 1.5 (the pair stage runs); 2,700 for an R4.
  - The walk adds 8 CPU-s per slot, and 10 per counted draw.
  - **Revised** (section 2.4 gives the sizes):
    - (B)'s continued fits are added. A draw has a budget-stopped full-pass world with probability 0.75, one or two such worlds. A stuck world costs 8.5 CPU-s; another costs 25-1,000 CPU-s, log-uniform. The draw's stage is at most 1,300 CPU-s.
    - The band check's extra CPU is resampled from +18, +28, +33 and +211 CPU-s per band-checked rejection.
    - A draw that rule (a) or (B) turns into an ACCEPT is priced as the rejection it was.
- **The chance that a diagnostic changes a read outcome.**
  - **First version, option (a):** R2b 0.28, R2m 0.28, R2a or R3 0.12, MARGIN_DEPENDENT 0.45, BAND_DEPENDENT 0.35, R1 0.40, a new-defect outcome 1, the new class's outcomes 0.80. Under option (b) R2b was 0.38.
  - **Revised 2026-10-17 evening: the split.** Each rate is split in two parts.
    - One part comes from certified_reference and pairs_all, which neither (a) nor (B) touches: R2m 0.15, R2b 0.05, R2a or R3 0.04, MARGIN_DEPENDENT 0.10, BAND_DEPENDENT 0.05, R1 0.25 (judgments).
    - The other part is continued_fit's, the rest (`calib_mc.py: trace_v2`).
  - **The continued-fit part.** Some of it runs through worlds that (B) does not continue but the diagnostic does: the margin's expected Δχ² refits and the band refits. That share (`F_UNTOUCHED`) is 0.2 for R2m, R2b and R2a or R3, 0.5 for MARGIN_DEPENDENT and BAND_DEPENDENT (about half rest on an upper bound or a band refit), and 0.1 for R1. The graded profile points, which the draft counted here, neither the decide nor the diagnostic continues; they are in `P_NF` below.
  - **The full-pass worlds,** which the decide now continues, carry the rest of it.
    - A world that the continuation finds stuck keeps none of its chance, because the diagnostic stalls too and that finishes it (K5). The share stuck is `Q_STUCK` 0.75: 2 of 2 smoked, by Laplace's rule (2 + 1) / (2 + 2).
    - A world that is not stuck keeps half its chance after the decide's own rounds (`R_LEFT` 0.5, judgment). The other half is settled in the decide, which changes the decision mix, not the trace.
  - **Revised rates:** R2m 0.19, R2b 0.12, R2a or R3 0.06, MARGIN_DEPENDENT 0.30, BAND_DEPENDENT 0.22, R1 0.28. A new-defect outcome stays 1, and the new class's outcomes 0.80. With nothing stuck and nothing settled in the decide, the split gives the first version's rates back (a selftest).
  - All shift together by a shared logit sd of 0.6 (unchanged).
  - **Reviewed: outcomes the continued-fit diagnostic cannot finish (`P_NF`).** A read outcome rests on a world the diagnostic cannot finish under K5 as approved (section 4.3) with probability:
    - R2b 0.70: rule (a) grades a profile point below an unconverged best world, which ends "inside" and is not refitted. The basis is the smokes: k13114's REJECT and k13088's EN-band R2b both rest on one, and so did k13075's ACCEPT. It is shaded down for best worlds that converge;
    - BAND_DEPENDENT 0.35: about half rest on an EN-band R2b, plus a failed band check or a band world graded at such a point. On both smokes the band world graded was a reference fit that converged or stalled;
    - R2a or R3 0.20: a crossing at a fault's minimum, or the band world graded;
    - R2m 0.15 and MARGIN_DEPENDENT 0.15: the band world graded, a twin, a crossing, or an expected Δχ² refit not used;
    - R1 0.05.
    - These are judgments, on two smoked draws and the runner's rules. Such an outcome traces only through certified_reference or pairs_all (the first part's rates above). Otherwise it is not cleared.
  - An outcome that does not trace, and does not rest on such a world, is unresolved after its rerun with probability 0.05, unchanged. Fewer worlds need long continuation now.
  - The R1 rate, the unresolved rate, the cluster's 0.80, every split share and every `P_NF` are judgments.
  - **These rates are judged for diagnostics whose runner is not yet frozen, on two smoked draws for (B).** Sensitivity of the reviewed simulation (`--sens`; traced, types excluded, no station type excluded):
    - as stated: 2.87, 3.54 and 0.013, with read outcomes not cleared 3.76;
    - with `Q_STUCK` 0.5: 3.05, 3.58 and 0.011; with `Q_STUCK` 0.25: 3.19, 3.61 and 0.011;
    - with no world stuck (`Q_STUCK` 0, `R_LEFT` 0.5): 3.32, 3.64 and 0.010;
    - with the decide's rounds settling nothing (`R_LEFT` 1): 3.02, 3.57 and 0.012;
    - at the first version's trace rates (both undone): 3.96, 3.77 and 0.007;
    - with `F_UNTOUCHED` R2b 0.8 and BAND_DEPENDENT 0.8: 3.03, 3.57 and 0.011; with R2b 1.0, BAND_DEPENDENT 0.8 and MARGIN_DEPENDENT 0.8: 3.31, 3.64 and 0.010;
    - **with `P_NF` 0 (K5a: those ends finish): 3.22, 2.50 and 0.095**, some DOL-train type excluded 0.66, not cleared 0.54;
    - with `P_NF` 0 and `F_UNTOUCHED` R2b and BAND_DEPENDENT 0.8 (the other remedy: the diagnostic continues those worlds by a procedure of their own): 3.63, 2.67 and 0.079;
    - with `P_NF` halved: 3.06, 3.10 and 0.035; with R2b 0.9 and BAND_DEPENDENT 0.5: 2.77, 3.68 and 0.009;
    - with (B)'s conversion at the draft's 0.05: 2.85, 3.54 and 0.013;
    - at half the trace rates (new-defect and cluster rates kept): 1.83, 3.27 and 0.022, with some DOL-train type excluded 0.84;
    - with the shared sd at 1.0: 3.11, 3.56 and 0.013.
  - **The draft's sensitivity, for comparison** (no `P_NF`): `Q_STUCK` 0.5: 3.47, 2.60 and 0.084; `Q_STUCK` 0.25: 3.70, 2.68 and 0.075; the first version's rates: 4.84, 3.09 and 0.041; half its rates: 1.88, 1.87 and 0.195; shared sd 1.0: 0.112.
  - **First version, for comparison:** at half its rates (option (b)), traced 3.0, types excluded 2.4, no station type excluded 0.11, some DOL-train type excluded 0.65. With the shared sd at 1.0, no station type excluded was 0.05.
  - **Revised 2026-10-18: the hybrid** (owner decision 1 of 2026-10-17, as built at 69bab8b).
    - Where every applicable diagnostic can finish, the trace rates are v2's (above).
    - `P_NF` is replaced by four inputs: three for the profile-point route (`P_GP`, `F_CR`, `C_CR`) and one for the worlds continued_fit still cannot finish (`P_NF_H`).
    - All four are judgments, stated here.
    - **`P_GP`: the chance that a read outcome rests on an R2b graded at a profile point below the best world that did not converge.** Under decision 1 this is certified_reference's world. Values: R2b 0.65, BAND_DEPENDENT 0.30, R2m 0.15, R2a or R3 0.05, MARGIN_DEPENDENT 0, R1 0.
      - R2b: the reviewed `P_NF` R2b of 0.70 was this route. Both smoked R2b-bearing read outcomes rested on such a point (k13114, k13088), as k13075's did before rule (a) made it an ACCEPT.
        - The 0.70 already allowed for best worlds that converge; the 0.05 taken off is the share K5a now finishes (twins, crossings, refits not used).
      - BAND_DEPENDENT: about half rest on an EN-band R2b (k13088 did).
      - R2m: an R2m that also carries an R2b (A6: 1 of 4, k13115).
    - **`F_CR` 0.5: the chance that certified_reference finishes on such a point.** Its reference fit converges within 900 CPU-s, or on the rerun's 1,800. Decision 3b counts a profile that is uncertified again as finished.
      - On all three smokes no profile of the primary reading made a reference fit: each stopped on the margin stop (`stopped_on_margin`). So the free fit from the graded point would be the first there.
      - Two of the three graded points stopped on their budget (k13075's point 3, k13114's point 4). One stopped on "no decrease at a fresh Jacobian" with its magnitude held (k13088's best refit, point 1).
      - A free fit adds the magnitude's direction. But these worlds were stuck or slow: (B)'s continuations of both best worlds stalled at once.
      - The band checks' reference fits on the same draws: one converged (k13114), and one stopped on its budget (k13088).
      - A reference fit that stops with no decrease fails, because certified_reference has no K5a rule. One that keeps falling slowly runs into its cap.
      - So the value is 0.5, Laplace's rule on 1 of 2.
    - **`C_CR` 0.3 (R2b and BAND_DEPENDENT): the chance that, once certified_reference finished, the regraded R2 changes the decision.** It moves with the shared trace shift.
      - k13114's band check graded its converged reference fit at 12.89, still off the tol (11.3 ± 1.28), as was its graded point (12.86): no change.
      - k13075's lower profile point moved its worn pump into the tol (the ACCEPT that rule (a) made).
      - The first version's R2b rate under option (a) was 0.28.
      - On an R2m or an R2a/R3 that also carries an R2b, the other rule stands, so the value there is 0. Their own chance is the first part's (`OTHER`).
    - **`P_NF_H`: the chance that a read outcome rests on a world continued_fit cannot finish as built** (section 4.4, "Under the hybrid"). Values: MARGIN_DEPENDENT 0.50, R2b 0.15, BAND_DEPENDENT 0.15, R2m 0.10, R2a or R3 0.10, R1 0.02.
      - MARGIN_DEPENDENT: its R2 graded at an unconverged profile point below the best world, which ends "inside" by construction.
        - R2 graded such a point on 3 of 3 smoked draws (Laplace 0.8). Best worlds are expected to be unconverged on about two thirds of draws at this build. That gives 0.53, so 0.50.
        - The runner at 837353a did not count this point, so the reviewed `P_NF` of 0.15 for MARGIN_DEPENDENT did not hold it. The runner at 69bab8b counts it, as the reader always did.
      - The other kinds rest on:
        - the band world graded at a profile point that is not a reference fit (0 of 2 smoked band checks: both graded reference fits);
        - the re-decide's own R2b at a new unconverged point (departure 12; only where a world is not stuck);
        - a REJECT whose re-decide is MARGIN_DEPENDENT on an entry at the frozen cap (departure 11);
        - failed band fits;
        - an exception.
    - **How they combine.**
      - An outcome that rests on a `P_NF_H` world, or on a graded point whose certified_reference did not finish, traces only through certified_reference's change or the first part's rates (`OTHER`). Otherwise it is not cleared.
      - Any other outcome traces at v2's rate, or through certified_reference's change. It is not cleared after its rerun with probability 0.05, as before.
      - With `P_GP` empty and `P_NF_H` set to `P_NF`, the hybrid draws exactly as v2 (a selftest).
    - **Sensitivity of the hybrid** (`--sens`, 40,000 runs each). Each line gives traced, types excluded, no station type excluded, and read outcomes not cleared:
      - as stated: 2.95, 3.60, 0.011 and 3.94;
      - `F_CR` 0.25: 2.78, 3.69, 0.008 and 4.47;
      - `F_CR` 0.75: 3.13, 3.52, 0.015 and 3.42;
      - `F_CR` 1 (every reference fit from a graded point converges): 3.32, 3.42, 0.019 and 2.90;
      - `C_CR` 0.15: 2.84, 3.59, 0.012 and 3.97;
      - `C_CR` 0.5: 3.12, 3.64, 0.010 and 3.91;
      - `P_GP` R2b 0.45 and BAND_DEPENDENT 0.20: 2.91, 3.53, 0.014 and 3.71;
      - `P_NF_H` MARGIN_DEPENDENT 0.25: 3.12, 3.45, 0.016 and 3.23;
      - **`P_NF_H` MARGIN_DEPENDENT 0.02** (as if the MARGIN_DEPENDENT's R2 graded point were not counted, as at 837353a): **3.28, 3.29, 0.021 and 2.54**;
      - **certified_reference also on a MARGIN_DEPENDENT's R2 graded point and on the band world graded** (an open owner question, section 1.1; taken by the owner's session's reading, R1, 2026-10-18, which also adds R2; the reading is simulated since the revision of 2026-10-18, later, below): **3.36, 3.41, 0.019 and 2.82**. The inputs for this run:
        - `P_GP`: MARGIN_DEPENDENT 0.50, R2m 0.25, R2a or R3 0.15, BAND_DEPENDENT 0.40;
        - `C_CR`: MARGIN_DEPENDENT 0.30;
        - `P_NF_H`: R2b 0.05, BAND_DEPENDENT 0.03, R1 0.02, the others 0;
      - `P_NF_H` halved: 3.17, 3.35, 0.019 and 2.80;
      - `Q_STUCK` 0.25: 3.25, 3.67, 0.010 and 3.94 (the job's CPU 8.52 CPU-h);
      - half the trace rates and `C_CR` (new-defect and cluster rates kept, and `OTHER` kept on outcomes no diagnostic finishes, as in v2's run): 1.93, 3.36, 0.019 and 4.01;
      - the shared sd at 1.0: 3.19, 3.63, 0.012 and 3.88.
    - **Reading.**
      - The figures move most with the MARGIN_DEPENDENT share of `P_NF_H`, and with `F_CR`.
      - No single input moved here brings the expected exclusions below 3.29 types. The two lowest are a MARGIN_DEPENDENT's graded point not counted (3.29) and that point sent to certified_reference (3.41).
      - K5a as proposed gave 2.50 (section 6.5), because it counted every profile point's own stop as finished.
  - **Revised 2026-10-18 (later): the owner's session's reading of decision 1 (R1-R2), as built at fb814f2** (`--inputs reading`, now the default).
    - Where every applicable diagnostic can finish, the trace rates are v2's (above), as under the hybrid. `F_CR` 0.5 is kept, now as the chance that a reference fit converges. Every input not named here is the hybrid's.
    - **Five inputs change.** All are judgments, stated here (values in the order R2m / R2b / R2a or R3 / MARGIN_DEPENDENT / BAND_DEPENDENT / R1):
      - **`P_GP_R`, the primary-setting graded point (R1):** an R2b's `graded_world`, as the hybrid's `P_GP`, and now also a MARGIN_DEPENDENT's R2 point. Values 0.15 / 0.65 / 0.05 / **0.50** / 0.30 / 0 (the hybrid's: MARGIN_DEPENDENT 0).
        - MARGIN_DEPENDENT 0.50 is the hybrid's `P_NF_H` value for this very point: R2 graded such a point on 3 of 3 smoked draws (Laplace 0.8), on best worlds unconverged on about two thirds of draws (0.53, so 0.50). Under the hybrid it could not finish. Under R1 it is certified_reference's.
        - The R2b read from its reason's fields alone (R1's fourth item) gives no route: no record of this build is such a record (section 4.3, role (5)).
      - **`P_GB` (new), the band world graded at the second-answer band (R1):** the band check graded a band world that is not the tight best and did not converge (a profile point, or a reference fit that stalled). Values 0.25 / 0.30 / 0.25 / 0 / 0.50 / 0. It is drawn apart from `P_GP_R`, so an outcome can rest on both points, as k13088's does.
        - 1 of the 2 smoked band checks graded such a world: k13088's point 9, a reference fit that stalled. k13114's graded a converged reference fit. Laplace gives 0.5 a band check.
        - A BAND_DEPENDENT has a band check, and its incomplete case "R3 at the band with a lower band world of the class" grades one by construction: 0.50.
        - A REJECT's band check runs on about 8 of 10 R2 and R3 rejections (section 6.3): 0.4. That is shaded to 0.30 for R2b (k13114's surviving check graded a converged one) and to 0.25 for R2m and R2a or R3.
        - A MARGIN_DEPENDENT or an R1 outcome has no band check.
        - Under the hybrid such a world was continued_fit's: a stalled reference fit finished by stalling again (K5), and a profile point did not finish (part of `P_NF_H`). Under R1 its reference fit must converge or be unmoved.
      - **`U_CR` (new) 0.20, a reference fit stuck at its first call (R2):** unmoved, so it finishes, the frozen profile stands, and nothing changes. Each graded point's reference fit converges (`F_CR` 0.5), is unmoved (`U_CR` 0.2), or does not finish (0.3: it falls and then gets stuck, `failed` since fb814f2; or its cap stops it after the rerun; or it fails). The hybrid had no such end: a fit that did not converge did not finish.
        - Of the four first calls from such worlds on the smokes, one gave no decrease: (B)'s continuation of k13114's best world. k13088's fell 0.01 and stalled. Of the two band reference fits, one converged and one stopped on its budget.
        - A free fit adds the magnitude's direction, which the graded points' own refits lacked (their magnitude was held). Two of the three graded points were still falling when their budget stopped them.
        - So 0.20, out of the half that does not converge.
        - **A limit (review of 2026-10-18).** A graded point that is itself a stalled reference fit (k13088's point 9, the only smoked `P_GB` case) most likely falls a little on its next call, so it is rarely unmoved. If it does not converge, it runs to its cap or falls and sticks, and neither finishes (section 4.3, list D). The 0.20 is kept for every point. The sensitivity run with `U_CR` 0 on the band world graded alone gives 3.50 types excluded and 3.03 not cleared; `U_CR` 0 on every point (3.64) bounds it.
      - **`C_CR_R`, the chance that the decision changes** once every graded point of the outcome finished and a reference converged: 0.10 / 0.30 / 0.10 / 0.30 / 0.30 / 0. It moves with the shared trace shift.
        - R2b and BAND_DEPENDENT 0.30: the hybrid's `C_CR`.
        - MARGIN_DEPENDENT 0.30 (new): the regraded R2 now fails, so the outcome becomes a REJECT. Judged as the R2b's.
        - R2m and R2a or R3 0.10 (new; the hybrid's 0): on any converged reference (the model's `conv_any`, so the primary-setting point's too, where the other rule stands), judged as mostly the band route: a certified band reference after which the band check no longer survives. A third of the R2b's. (The revision said "only through the band route", which the model does not do.)
      - **`P_NF_R`, in place of `P_NF_H`: what no diagnostic can finish as built at fb814f2.** Values 0.01 / 0.05 / 0.02 / 0.02 / 0.05 / 0.02 (the hybrid's `P_NF_H`: 0.10 / 0.15 / 0.10 / 0.50 / 0.15 / 0.02). It is `P_NF_H` less its graded points (MARGIN_DEPENDENT 0.50, and the band world graded's share of the other kinds), which are now `P_GP_R`'s and `P_GB`'s. That leaves MARGIN_DEPENDENT at 0: its 0.02 is new (an exception, a replay that differs, the second re-decide's points). What is left:
        - a REJECT whose re-decide is MARGIN_DEPENDENT on an entry at the frozen cap (departure 11);
        - band fits that failed; an exception, or a replay that differs;
        - the second re-decide's new points that do not finish (R1's last item). New points arise only where a world is not stuck, and they finish with `F_CR` + `U_CR`;
        - since fb814f2: a new graded point that no certified reference covers, and a band target not profiled while its band check rests on it.
    - **How they combine.** As under the hybrid, with every graded point counted:
      - An outcome that rests on a `P_NF_R` world, or on a graded point whose certified_reference did not finish, traces only through certified_reference's change or the first part's rates (`OTHER`). Otherwise it is not cleared.
      - Any other outcome traces at v2's rate, or through certified_reference's change. It is not cleared after its rerun with probability 0.05, as before.
      - That 0.05 also holds an R2m target's own reference fit (from the lowest point of its profile), which R2 now lets finish when stuck at its first call, and departure 14 (a later stage that the re-decide's budget cut where the record's did not; rare, since the reference fits and the profile from the certified reference are given back to the decide's budget, section 4.3). Neither is modelled apart.
      - **Two simplifications, with their direction** (review of 2026-10-18; a sensitivity run for each, below):
        - An R2m target's reference fit starts where the frozen reference already failed to certify. So it is likelier to fall slowly or stick than the 0.95 above implies: the same procedure from a graded point finishes with 0.7 here. This understates the not-cleared count. With half the R2m outcomes given such a target (A6: 2 of 4 R2m outcomes had a certified_reference target), finishing with `F_CR` + `U_CR`: 3.47 types excluded, 2.92 not cleared.
        - An outcome whose certified_reference did not finish traces here only at `OTHER`. Under R1 continued_fit counts no graded point, so it can still finish and change such an outcome, and so can pairs_all; certified_reference's own part cannot. So P14 and the traced counts by type are understated, and FAIL is understated against NOT CLEARED, on the same outcomes. P15-P17 and each type's chance of exclusion are not affected: such an outcome is excluded either way. Traced at v2's rate in place of `OTHER`'s (an upper bound, since it keeps certified_reference's own part): 3.79 traced against 3.56, and every exclusion as in the main run, draw for draw.
      - With `P_GB` empty and `U_CR` 0 the reading draws exactly as the hybrid (a selftest, and the last two runs below).
    - **Sensitivity of the reading** (`--sens`, 40,000 runs each). Each line gives traced, types excluded, no station type excluded, and read outcomes not cleared:
      - as stated: 3.56, 3.39, 0.019 and 2.57;
      - `U_CR` 0 (R1 without R2: a reference fit stuck at its first call does not finish): 3.36, 3.64, 0.009 and 3.69;
      - `U_CR` 0.4: 3.75, 3.07, 0.040 and 1.39;
      - `F_CR` 0.25: 3.07, 3.64, 0.010 and 3.97;
      - `F_CR` 0.8 (with `U_CR` 0.2, every reference fit from a graded point finishes): 4.21, 2.98, 0.049 and 0.76;
      - `P_GB` halved: 3.51, 3.27, 0.024 and 2.24;
      - `P_GB` 0 (the band world graded never a target): 3.48, 3.15, 0.032 and 1.90;
      - `P_GP_R` MARGIN_DEPENDENT 0.25: 3.52, 3.31, 0.022 and 2.36;
      - `C_CR_R` halved: 3.27, 3.30, 0.021 and 2.59;
      - `C_CR_R` R2b, MARGIN_DEPENDENT and BAND_DEPENDENT 0.5: 3.88, 3.47, 0.016 and 2.55;
      - `P_NF_R` doubled: 3.54, 3.45, 0.016 and 2.80;
      - `P_NF_R` 0: 3.60, 3.33, 0.022 and 2.34;
      - `Q_STUCK` 0.25: 3.90, 3.47, 0.016 and 2.55 (the job's CPU 8.52 CPU-h);
      - half the trace rates and `C_CR_R` (new-defect and cluster rates kept, and `OTHER` kept on outcomes no diagnostic finishes): 2.20, 2.99, 0.039 and 2.64;
      - the shared sd at 1.0: 3.78, 3.39, 0.022 and 2.53;
      - added at the review (2026-10-18), for the model's simplifications above:
        - the band world graded's own `U_CR` 0 (a stalled reference fit rarely unmoved): 3.50, 3.50, 0.014 and 3.03;
        - an R2m target on half the R2m outcomes, its reference fit finishing as a graded point's (`F_CR` + `U_CR`): 3.54, 3.47, 0.014 and 2.92;
        - an outcome whose certified_reference did not finish traced at v2's rate, not `OTHER`'s (an upper bound): 3.79, 3.39, 0.019 and 2.33, every exclusion the main run's;
      - the hybrid's inputs (`P_GP`, `P_NF_H`, `C_CR`; `P_GB` 0, `U_CR` 0): 2.95, 3.60, 0.011 and 3.94, the hybrid's line draw for draw;
      - the hybrid's run nearest to R1 (its inputs; `P_GB` 0, `U_CR` 0): 3.36, 3.41, 0.019 and 2.82, that run's line draw for draw.
    - **Reading.**
      - The figures move most with how often a graded point's reference fit finishes (`U_CR`, `F_CR`), and with how often the band world graded is a target (`P_GB`).
      - R1 alone does not lower the expected exclusions (3.64, against the hybrid's 3.60): the MARGIN_DEPENDENT route closes, but the band world graded opens. R2 lowers them to 3.39.
      - The traced count rises (2.95 → 3.56), because certified_reference finishes on more points and so changes more decisions. Most of the fall in exclusions is NOT CLEARED. The chance a type fails rises: 0.445 → 0.503 on stations with every pump on a drive.
      - No single input moved here brings the expected exclusions below 2.98 types.
      - The review's three runs move the expected exclusions by 0.11 at most (3.50, 3.47 and 3.39), up or not at all: the simplifications they size understate the exclusions a little, or not at all.
  - **Revised 2026-10-18: the final rules** (R1-R6 as confirmed by the owner, and STALL_RULE, the owner's decision of 2026-10-18, as built at 46a5e82; `--inputs final`, now the default).
    - Where every applicable diagnostic can finish, the trace rates are v2's (above), as before. `F_CR` 0.5, `P_GP_R`, `P_GB` and `C_CR_R` are the reading's. Every input not named here is the reading's.
    - **Three inputs change.** All are judgments, stated here:
      - **`U_CR_F` 0.25, in place of `U_CR` 0.20: a reference fit that ends less than `CONV_DCHI2` below its start** (unmoved, R2 under STALL_RULE: finished, no change). The reading's `U_CR` held only a first call with no decrease: 1 of the 4 smoked first calls (k13114's continuation), shaded down for the magnitude's direction a free fit adds. Under STALL_RULE k13088's continuation (−0.01, then a stall) is unmoved too: 2 of 4. Shaded as before: 0.25.
      - **`S_CR` 0.20 (new): a reference fit that falls by `CONV_DCHI2` or more and then stalls or sticks** (`stalled`: finished, the frozen profile runs from its lowest reference, and the decide regrades). This is most of the reading's 0.30 that did not finish: a fall and then a stick (`failed` from fb814f2 to 46a5e82), or a slow fall to the cap (`unresolved`). Two of the three graded points were still falling when their budget stopped them, so a free fit from them most likely falls by 0.02 or more at first.
      - **What is left does not finish: 1 − 0.5 − 0.25 − 0.20 = 0.05** (the reading's: 0.30). It is a fit still falling by 0.02 or more a call at its doubled cap (1,800 CPU-s), or an exception inside it. Few fits from points that stopped on their budget or on "no decrease" are expected to keep falling that fast for that long.
      - **`P_NF_F`, in place of `P_NF_R`: what no diagnostic can finish as built at 46a5e82.** Values 0.01 / 0.04 / 0.02 / 0.01 / 0.04 / 0.02 (the reading's: 0.01 / 0.05 / 0.02 / 0.02 / 0.05 / 0.02). STALL_RULE moves two of `P_NF_R`'s parts: the second re-decide's new points now finish with 0.95 in place of 0.70, and a new graded point at the setting of a stalled reference is R3's, not `failed`. About 0.01 comes off the kinds whose re-decide grades new points most (R2b, MARGIN_DEPENDENT, BAND_DEPENDENT). R2m, R2a or R3 and R1 are kept.
    - **A stalled reference can change the decision as a converged one can** (`C_CR_R`): R2, or the band check, grades the lowest world the profile from it finds. Its run with no change from a stalled reference gives 2.95 types excluded and 3.80 traced (below).
    - **afea064's re-decided ACCEPT is not in the main inputs.** The model draws one chance of a change per outcome and does not tell which way it goes, so it cannot pick out the changes to an ACCEPT graded at a new unconverged point. Its direction and size, from one sensitivity run (the decide-side draws the main run's):
      - `A_ACC`, the share of continued_fit's changes that end in such an ACCEPT: R2m 0.10, R2b 0.50, R2a or R3 0.10, MARGIN_DEPENDENT 0.25, BAND_DEPENDENT 0.25, R1 0.25. Half of an R2b's: its change is to an ACCEPT, and R2 graded an unconverged profile point on 3 of 3 smoked draws, on best worlds unconverged on about two thirds. A quarter of the others: about half their changes are to an ACCEPT. 0.10 where another rule must go too. Judgments.
      - `ACC_BACK` 0.30: once the second re-decide's reference converged or stalled, the chance the regrade brings the decision back to the read outcome's (judged as `C_CR`'s R2b). So such a change still traces with 0.5 × 0.7 + 0.25 + 0.20 × 0.7 = 0.74. Of the 0.26 lost, 0.21 stands (cleared) and 0.05 is not cleared. The 0.05 part is not modelled: about 0.005 outcomes.
      - **Direction: fewer outcomes traced, a few more cleared. Size: traced 4.05 → 3.98, types excluded 3.02 → 3.00, no station type excluded 0.044 → 0.045, not cleared 1.02 (unchanged to two decimals).**
    - **The 14 CPU-h limit is not modelled** (section 4.9). If it binds, it only adds NOT CLEARED outcomes.
    - **How they combine.** As under the reading: each graded point's reference fit converges (0.5), is unmoved (0.25), stalls (0.20) or does not finish (0.05), drawn from one number. An outcome finishes on its graded points when each does. Once each finished and at least one converged or stalled, the decision changes with `C_CR_R`. Otherwise the outcome traces at v2's rate, or through `OTHER` alone when it rests on a point that did not finish or a `P_NF_F` world, as before.
      - **The reading's three simplifications, again.** The band world graded that is a stalled reference fit (k13088's point 9) most likely falls a little on its next call. Under the reading that kept it from finishing. Under STALL_RULE it makes it unmoved. A run with the band world graded's own fit unmoved 0.40 and stalled 0.05 gives 3.01 types excluded. An R2m target on half the R2m outcomes, finishing as a graded point's (0.95): 3.04. An outcome whose certified_reference did not finish traced at v2's rate: 3.02, every exclusion the main run's (traced 4.09).
      - With `U_CR_F` 0.20, `S_CR` 0 and `P_NF_R`, the final rules draw exactly as the reading (a selftest, and the last run below).
    - **Sensitivity of the final rules** (`--sens`, 40,000 runs each). Each line gives traced, types excluded, no station type excluded, and read outcomes not cleared:
      - as stated: 4.05, 3.02, 0.044 and 1.02;
      - `S_CR` 0.10 (0.15 does not finish): 3.82, 3.17, 0.032 and 1.63;
      - `S_CR` 0.25 (every reference fit from a graded point finishes): 4.17, 2.95, 0.049 and 0.71;
      - `U_CR_F` 0.20 and `S_CR` 0.25: 4.10, 3.04, 0.041 and 1.01;
      - `U_CR_F` 0.35 and `S_CR` 0.10: 3.94, 2.99, 0.046 and 1.02;
      - a stalled reference changes nothing (as an unmoved fit): 3.80, 2.95, 0.049 and 1.04;
      - `F_CR` 0.25 (0.30 does not finish): 3.51, 3.37, 0.020 and 2.54;
      - `P_GB` halved: 3.92, 2.97, 0.048 and 0.98;
      - `P_GB` 0 (the band world graded never a target): 3.80, 2.90, 0.052 and 0.92;
      - `P_GP_R` MARGIN_DEPENDENT 0.25: 3.93, 2.97, 0.048 and 0.99;
      - `C_CR_R` halved: 3.63, 2.88, 0.053 and 1.05;
      - `C_CR_R` R2b, MARGIN_DEPENDENT and BAND_DEPENDENT 0.5: 4.54, 3.18, 0.033 and 0.98;
      - `P_NF_F` doubled: 4.02, 3.09, 0.039 and 1.23;
      - `P_NF_F` 0: 4.08, 2.96, 0.048 and 0.81;
      - `Q_STUCK` 0.25: 4.44, 3.15, 0.034 and 1.00 (the job's CPU 8.52 CPU-h);
      - half the trace rates and `C_CR_R` (new-defect and cluster rates kept, and `OTHER` kept on outcomes no diagnostic finishes): 2.40, 2.41, 0.107 and 1.11;
      - the shared sd at 1.0: 4.26, 3.01, 0.055 and 1.00;
      - the band world graded's own fit unmoved 0.40 and stalled 0.05: 3.99, 3.01, 0.045 and 1.02;
      - an R2m target on half the R2m outcomes, finishing as a graded point's (`F_CR` + `U_CR_F` + `S_CR`): 4.04, 3.04, 0.041 and 1.08;
      - an outcome whose certified_reference did not finish traced at v2's rate, not `OTHER`'s (an upper bound): 4.09, 3.02, 0.044 and 0.98, every exclusion the main run's;
      - afea064's re-decided ACCEPT (`A_ACC`, `ACC_BACK`; the decide-side draws the main run's): 3.98, 3.00, 0.045 and 1.02;
      - the reading's inputs (`U_CR` 0.20, `S_CR` 0, `P_NF_R`): 3.56, 3.39, 0.019 and 2.57, the reading's line draw for draw.
    - **Reading.**
      - STALL_RULE lowers the expected exclusions from 3.39 to 3.02. Not cleared falls (2.57 → 1.02), and traced rises (3.56 → 4.05), because a stalled reference finishes and can change the decision. FAIL rises: 0.503 → 0.544 on stations with every pump on a drive.
      - The figures move most with how often a reference fit converges (`F_CR` 0.25: 3.37), with how often a fit that does not converge stalls rather than staying unfinished (`S_CR` 0.10: 3.17), and with how often a certified or stalled reference changes the decision (`C_CR_R` halved: 2.88; at 0.5: 3.18).
      - Every reference fit finishing (`S_CR` 0.25) gives 2.95, the bound of this rule; the main value lies 0.07 above it. The reading's own bound, every fit finishing with `F_CR` 0.8, gave 2.98. The split between unmoved and stalled matters little (3.04 and 2.99).
      - Apart from half the trace rates (2.41), no single input moved here brings the expected exclusions below 2.88 types.
- **The basis of those chances:** the author's reading of A6's nine non-ACCEPT outcomes at the fix commit. Their applicable diagnostics come from the smoke of section 4.8, which the revised reader repeats. The last column is the revision's, at the build of (a) and (B), using the smokes where they exist. The column "hybrid" is the revision of 2026-10-18, under the owner's decision 1 as built at 69bab8b (bullets below the table). The column "reading" is the revision of 2026-10-18 (later), under R1-R2 as built at fb814f2. The column "final rules" is the revision for the final rules (2026-10-18), under R1-R6 as confirmed and STALL_RULE as built at 46a5e82 (the bullets below the table, last).

| k | Outcome at the fix commit | Diagnostics that apply | P(a change), first version | P(a change), revised | Why (revised) | P(a change), hybrid | P(a change), reading | P(a change), final rules |
|---|---|---|---|---|---|---|---|---|
| 13064 | REJECT R2a, R3 | continued_fit | 0.10 | 0.05 | R3 stands at both bands on a converged expected Δχ² (6e-5; 0.0009 at the band). A continued fit moves the R2 label only. (B) now continues the class-best worlds within ln 10 + S in the decide | 0.05 | 0.05 | 0.05 |
| 13067 | REJECT R2m | none | – | – | Converged best world; bounded, certified interval | – | – | – |
| 13075 | REJECT R2b | continued_fit, pairs_all | 0.80 | not read | Rule (a): ACCEPT, censored (smoke at e1610e5) | not read | not read | not read |
| 13083 | MARGIN_DEPENDENT | continued_fit, pairs_all | 0.50 | 0.30 | The target stopped on its budget, 17.3 above a documented world. (B) continues it in the decide, and a stuck target stalls in the diagnostic too. The margin's refits are not continued by (B), and pairs_all applies | 0.30; not cleared about 0.5 | 0.40; not cleared about 0.2 | 0.45; not cleared about 0.05 |
| 13088 | BAND_DEPENDENT (smoke) | continued_fit | 0.35 | 0, not cleared (draft: 0.15) | Smoke at 9237e05: the best world's continuation stalled (−0.01), and the graded profile point (4.381) stopped on "no decrease" and ended "inside". The band check (there ACCEPT) rests on a band world (6.541) that stopped on its budget, which the diagnostic continues. Reviewed: the EN-band R2b rests on the graded point, which the diagnostic cannot finish under K5 as approved, so the outcome would be not cleared | 0.15; not cleared about 0.5 | 0.1-0.15; not cleared about 0.5-0.65 | 0.2; not cleared about 0.1-0.15 |
| 13104 | REJECT R2m (smoke) | continued_fit, certified_reference | 0.50 | 0.40 | Undecided at the band, decided by its estimate. certified_reference applies, and neither decision touches it | 0.40 | 0.40 | 0.40 |
| 13112 | REJECT R2m | continued_fit | 0.20 | 0.10 | A bounded interval wholly above DET_W. Its best world is now continued in the decide | 0.10 | 0.10 | 0.10 |
| 13114 | REJECT R2b | continued_fit | 0.25 | 0, not cleared (draft: 0.08) | Smoke at 9237e05: the continuation stopped on "no decrease at a fresh Jacobian" at the same χ² (stalled). R2 graded a profile point 8.02 below (12.86), off the tol. The band check survives (12.89 at the band, also off). Reviewed: that point ended "inside", and the diagnostic cannot finish on it under K5 as approved, so the outcome would be not cleared | 0.05; not cleared about 0.5 | 0.05; not cleared about 0.3 | 0.05; not cleared about 0.05 |
| 13115 | REJECT R2m, R2b | continued_fit, certified_reference, pairs_all | 0.15 | 0.10 | Both R2m and R2b would have to go | 0.10 | 0.10 | 0.10 |

- **First version:** about 2.85 changes in 9 outcomes, 0.32 per outcome. Its rates by kind gave 2.8 on these nine. Its simulation gave 0.36 per read outcome (P14 over the read outcomes). The simulation's mix holds more MARGIN_DEPENDENT outcomes than A6's, it holds R1 outcomes, and new-defect outcomes trace by rule.
- **Revised:** about 1.18 changes in the 8 outcomes still read, 0.15 per outcome.
  - The revised rates by kind give 1.46 on these eight, more than the case-by-case reading. The rates are kept above it because the case reading rests on two smoked draws for (B). The calibration's draws may hold worlds that are not stuck.
  - The revised simulation gave 0.23 per read outcome (3.23 of 14.05).
- **Reviewed:** about 0.95 changes in the 8 outcomes, and 2 of them (k13088, k13114) not cleared under K5 as approved. The reviewed simulation gives 0.20 traced per read outcome (2.87 of 14.00), and 0.27 not cleared (3.76).
- **Hybrid (2026-10-18):** about 1.15 changes in the 8 outcomes, and about 1.5 expected not to be cleared (k13083, k13088 and k13114, about 0.5 each).
  - **k13114:** certified_reference from the graded point 4 (12.86). It finishes with about 0.5. Its band check's converged reference fit, 12.89, lies off the tol, so a converged fit near it would likely leave the R2b: a change about 0.05.
  - **k13088:** certified_reference from the trim's best refit (4.381). The band world graded (a stalled reference fit) finishes; the tight best's refit goes on with `BAND_ROUNDS` raised and can be capped. If the reference converges (0.5), the EN-band R2b changes with about 0.3, and the outcome leaves BAND_DEPENDENT: about 0.15.
  - **k13083:** its record (703108f) predates rule (a)'s fields. At this build its R2 likely grades an unconverged profile point below its budget-stopped target. If so, continued_fit cannot finish there, and only pairs_all can change it: not cleared about 0.5.
  - The hybrid simulation gives 0.21 traced per read outcome (2.95 of 14.00), and 0.28 not cleared (3.94).
- **Reading (2026-10-18, later; R1-R2 as built at fb814f2):** about 1.2-1.25 changes in the 8 outcomes, and about 1.0-1.15 expected not to be cleared (k13083 about 0.2, k13088 about 0.5-0.65, k13114 about 0.3; k13088's range since the review of 2026-10-18).
  - **k13114:** certified_reference from the graded point 4 finishes with about 0.7 (it converges with 0.5, or is stuck at its first call with 0.2). Its band world graded is a converged reference fit, so it is no target. A change about 0.05, as under the hybrid.
  - **k13088:** two graded points, the trim's best refit (point 1) and the band world graded (point 9, a reference fit that stalled). Both must finish: about 0.35-0.5, and not cleared about 0.5-0.65. By the model's inputs point 9 finishes with about 0.7, but as a stalled fit it most likely falls a little on its next call, so it is rarely unmoved: then about 0.5 (review of 2026-10-18). Under the hybrid point 9 finished by stalling again in continued_fit. The tight best's refit still goes on in continued_fit with `BAND_ROUNDS` raised, and can be capped. A change about 0.1-0.15 (0.15 under the hybrid).
  - **k13083:** its R2 likely grades an unconverged profile point below its target. Under R1 that point is certified_reference's: it finishes with about 0.7, and a converged reference changes the decision with about 0.3. With continued_fit on its target and pairs_all (0.30): a change about 0.40, not cleared about 0.2.
  - The reading's simulation gives 0.25 traced per read outcome (3.56 of 14.00), and 0.18 not cleared (2.57).
- **Final rules (2026-10-18; R1-R6 as confirmed and STALL_RULE, as built at 46a5e82):** about 1.35 changes in the 8 outcomes, and about 0.2-0.25 expected not to be cleared (k13083 about 0.05, k13088 about 0.1-0.15, k13114 about 0.05).
  - **k13114:** certified_reference from the graded point 4 finishes with about 0.95 (it converges with 0.5, is unmoved with 0.25, or stalls with 0.2). A change about 0.05, as before: its band check's converged reference fit, 12.89, lies off the tol.
  - **k13088:** two graded points, the trim's best refit (point 1) and the band world graded (point 9, a reference fit that stalled). Point 1 finishes with about 0.95. Point 9's next call most likely falls a little, which STALL_RULE counts as unmoved, so it finishes with about 0.95 too. Both: about 0.9, and not cleared about 0.1-0.15 (the tight best's refit still goes on in continued_fit with `BAND_ROUNDS` raised, and can be capped). A change about 0.2: point 1 converges or stalls with 0.7, and then the EN-band R2b changes with about 0.3.
  - **k13083:** its R2 likely grades an unconverged profile point below its target. certified_reference finishes there with about 0.95, and a converged or stalled reference changes the decision with about 0.3 (0.21). With continued_fit on its target and pairs_all (0.30): a change about 0.45, not cleared about 0.05.
  - The final rules' simulation gives 0.29 traced per read outcome (4.05 of 14.00), and 0.07 not cleared (1.02).
- The rates by outcome kind are judgments informed by these. R2b was set below A6's two R2b cases (0.80 and 0.25), because k13075 was the one clear case and A6's block is development data. At this build rule (a) resolves k13075's pattern inside the decide.

### 6.2 Scored predictions

**What is scored, and on what.**
- P1-P9, P14-P27 and the verdict Brier are scored on each draw's outcome at the calibrated T_fit (its regrade line, or its redecided record for NEEDS_RERUN), after every rerun.
- The values of the items the build changes (P1, P2, P4-P8, P12, P14-P27 and the verdicts) are in section 2.2, as revised on 2026-10-17 evening and reviewed. The first version's values of both blocks, and the draft's, are kept in section 6.5 and are not scored.
- **From the revision of 2026-10-18** the scored values were those of section 2.2 under the hybrid (owner decision 1, as built at 69bab8b). P1-P13 are the reviewed values, draw for draw. The reviewed values at K5 as approved are kept in section 6.5, with the earlier columns, and are not scored.
- **From the revision of 2026-10-18 (later)** the scored values were those of section 2.2 under the owner's session's reading of decision 1 (R1-R2, as built at fb814f2), then awaiting the owner's confirmation with R1-R3. P1-P13 are still the reviewed values, draw for draw. The hybrid's values are kept in section 6.5 and are not scored.
- **From the revision for the final rules (2026-10-18)** the scored values are those of section 2.2 under the final rules: R1-R6 as confirmed by the owner (2026-10-18, about 07:30 EDT) and STALL_RULE (the owner's decision of about 07:15 EDT), as built at 46a5e82. P1-P13 are still the reviewed values, draw for draw. The reading's values are kept in section 6.5 and are not scored.
- The items below marked "unchanged" have the same distribution under the first version's two options and at this build, because the walk and χ²_ν do not depend on them. Their values are those of the first version's option (b) simulation. The revised and reviewed simulations give the same values to the stated precision; only P9's upper end reads 19.1 and 18.8, which is simulation noise.

| # | Prediction, and how it is counted | Value |
|---|---|---|
| P1 | ACCEPT decisions | section 2.2 |
| P2 | ACCEPTs with the classifier's subtype "censored" | section 2.2 |
| P3 | Censored share of ACCEPTs (P2 / P1) | 0.73 (10-90 %: 0.58-0.88), unchanged |
| P4 | REJECT decisions, borderline R2m included, plus any ERROR, OUT_OF_SCOPE or NO_RECORD on a counted draw (the simulation counts them among REJECTs) | section 2.2 |
| P5 | MARGIN_DEPENDENT | section 2.2 |
| P6 | BAND_DEPENDENT | section 2.2 |
| P7 | ACCEPT on stations / on DOL trains | section 2.2 |
| P8 | Over REJECT records, the classifier's categories: "not determinable" / "tolerance" / "boundary tie" + "interior witness" + "other" with subtype "near-minimum win (gap above the margin)". BAND_DEPENDENT records count in none, whatever their `en_band` | section 2.2 |
| P9 | The largest finite χ²_ν of the counted draws (`calibration.json: chi2_nu`) | median 1.20 (10-90 %: 1.11-19.0), unchanged |
| P10 | No counted draw ends in R0, R4, ERROR, OUT_OF_SCOPE or NO_RECORD | probability 0.74, unchanged |
| P11 | T_fit = 1.25 | probability 0.83 (1.5: 0.01; 2: 0.02; 3 by the grid: 0.03; 3 by the cap: 0.11), unchanged |
| P12 | CPU of the job: the runner log's CPU for the job (process tree) | section 2.2 |
| P13 | Outcomes read by the precondition | = 30 − P1; not scored apart |
| P14 | Read outcomes that trace | section 2.2 |
| P15 | Plant types excluded (FAIL or NOT CLEARED) | section 2.2 |
| P16 | No station type excluded | section 2.2 |
| P17 | Some DOL-train type excluded | section 2.2 |
| P18-P27 | Read outcomes and traced outcomes, by plant type (P18/P19 every pump on a drive; P20/P21 mixed; P22/P23 every pump DOL; P24/P25 fixed trains; P26/P27 valve_flow trains) | section 2.2 |
| Verdicts | The Brier score of the five types. The forecast is P(FAIL) + P(NOT CLEARED); the outcome is 1 when the type is excluded, 0 when kept (PASS or NOT TESTED) | section 2.2 |

**Checks, not scored:**
- Counted draws by type: every pump on a drive 5.9 [3-8]; mixed 9.8 [7-13]; every pump DOL 4.7 [3-7]; fixed trains 4.8 [3-7]; valve_flow trains 4.8 [3-7].
- R1 at the calibrated T_fit: 0.6 [0-1]; at most one with probability 0.89.

**If the diagnostics do not all run.** The owner approved their CPU on 2026-10-17: about 5 CPU-h at first, then about 8 CPU-h (5-11) by decision 2. Under the hybrid they were estimated at about 9, and under R1-R2 at about 10.8. On 2026-10-18 the owner approved up to 14 CPU-h, a hard limit; under the final rules they are estimated at about 9.9 (7-13) (section 4.9). The limit is one way they may not all run: no new line starts once their total passes 14 CPU-h, and the outcomes left unread count as NOT CLEARED. If they do not all run all the same, for that reason or another, or any type is NOT READ on Sat Oct 24 at 12:00Z before `--final` converts it, these are not scored, and this is reported: P14, P15, P16, P17, the traced counts (P19, P21, P23, P25, P27) and the verdict Brier.

### 6.3 Judgments, reported and not scored

- **Of the R2a or R3 outcomes, most are boundary ties at a fault's minimum:** about 1.5 of the 2.1. The trim at 4 % is the most frequent witness, as on k13064 and in development. No interior witness on a no-fault gold is expected.
- **Of the BAND_DEPENDENT outcomes,** about half fail to survive ("there ACCEPT" or "there MARGIN_DEPENDENT") and half are incomplete. Of the incomplete ones, "R3 at the band with a lower band world of the class" is the most likely reason. An unconverged, profiled tight best nearly always has a lower profile point (review of the A6 fixes, point 1).
- **Of the MARGIN_DEPENDENT outcomes,** about half rest on an unresolved upper bound.
- **Best worlds** (revised). In A6 about a quarter converged (5 of 20). At this build the decide continues the rest. On the two smoked draws they were stuck and stalled at once.
  - About a third are expected to converge: A6's quarter, plus about half of the quarter that is not stuck.
  - continued_fit applies to about 80 % of read outcomes (first version: 85 %). Most of them apply through stalled or stuck worlds, where it is expected to finish without a change.
  - **Reviewed:** about 3.7 read outcomes are expected to rest on a world the diagnostic cannot finish under K5 as approved, most of them R2b rejections graded at a profile point (section 6.1, `P_NF`). About 3.8 read outcomes are expected not to be cleared.
  - **Hybrid (2026-10-18):**
    - About 2.6 read outcomes are expected to rest on an R2b's graded point. That point is certified_reference's, and certified_reference is expected not to finish on about 1.3 of them.
    - About 2.9 are expected to rest on a world continued_fit cannot finish as built. About 1.7 of them are MARGIN_DEPENDENT outcomes graded at an unconverged profile point.
    - About 3.9 are expected not to be cleared: about 1.6 MARGIN_DEPENDENT, 0.9 R2b, 0.6 R2m, 0.5 BAND_DEPENDENT and 0.3 R2a or R3 (section 6.1, `P_GP`, `F_CR`, `P_NF_H`; by kind in closed form, `basis\calib_bykind.py`, section 6.5).
  - **Reading (2026-10-18, later; R1-R2 as built at fb814f2):**
    - About 6.4 read outcomes are expected to rest on an unconverged graded profile point, all certified_reference's: about 7.3 points, 2.95 of the outcomes on the band world graded. About 1.5 of the points' reference fits are expected to be stuck at their first call (unmoved, R2), and certified_reference is expected not to finish on about 2.1 outcomes.
    - About 0.4 are expected to rest on a world no diagnostic can finish as built.
    - About 2.6 are expected not to be cleared: about 0.7 R2b, 0.6 MARGIN_DEPENDENT, 0.5 R2m, 0.5 BAND_DEPENDENT and 0.3 R2a or R3 (section 6.1, `P_GP_R`, `P_GB`, `F_CR`, `U_CR`, `P_NF_R`; by kind in closed form, `basis\calib_bykind.py --reading`, section 6.5).
  - **Final rules (2026-10-18; R1-R6 as confirmed and STALL_RULE, as built at 46a5e82):**
    - About 6.4 read outcomes are expected to rest on an unconverged graded profile point, all certified_reference's: about 7.3 points, 2.9 of the outcomes on the band world graded. About 1.8 of the points' reference fits are expected to end within `CONV_DCHI2` of their start (unmoved, R2), and about 1.45 to fall and then stall or stick (stalled, STALL_RULE). certified_reference is expected not to finish on about 0.4 outcomes.
    - About 0.3 are expected to rest on a world no diagnostic can finish as built.
    - About 1.0 are expected not to be cleared: about 0.24 R2b, 0.21 R2m, 0.205 MARGIN_DEPENDENT, 0.18 BAND_DEPENDENT, 0.16 R2a or R3 and 0.03 R1 (section 6.1, `F_CR`, `U_CR_F`, `S_CR`, `P_NF_F`; by kind in closed form, `basis\calib_bykind.py --reading --final`, section 6.5).
- **(B)'s continued fits** (new). Most draws continue one or two worlds. On the smoked draws each stalled after one round, at 6 and 11 CPU-s. How often a continued world converges, stalls, or uses its rounds or the allowance is reported (section 19's row 57), not predicted.
- **Rule (a)** (new). About one draw is expected to be graded at a profile point below its best world in a way that changes its decision (P1's shift). How often a world graded is a profile point at all is reported (row 56), not predicted.
- **pairs_all** applies to about a third of read outcomes (A6's smoke: 3 of 9).
- **The band check** runs on about 8 of the about 10 R2 and R3 rejections (first version: 9 of 11). At least one check is incomplete with probability about 0.7. No check is stopped by its CPU budget with probability about 0.75 (first version 0.8; A6: none of 8 checks reached it; k13114's check at 9237e05 took 1,008 CPU-s, against 797 in A6, and finished).
- **The diagnostics' CPU:** approved at about 5 CPU-h (3-7); estimated at the review at about 8 CPU-h (5-11), with the runner's replay of each decide (section 4.9). That was approved on 2026-10-17 (decision 2). Under the hybrid the estimate is about 9 CPU-h (6-12), and under R1-R2 about 10.8 CPU-h (7-14), both above the approved 8 (then for the owner's confirmation). On 2026-10-18 the owner approved up to 14 CPU-h, a hard limit. Under the final rules the estimate is about 9.9 CPU-h (7-13), below the limit.

### 6.4 How the predictions are scored

- **A hit** is an observed value inside its interval, ends included. For an event, it is an event that happens when its probability is above 0.5 (P10, P11 and P17), or that does not happen when its probability is below 0.5 (P16). The ranges of P3, P9 and P12 are scored the same way.
- **All hits and misses are reported,** misses first, with the Brier score of the verdicts.
- **Expected misses.** Under the model about 4.4 of the 29 scored items miss at this build (the draft: 4.6; under K5a: 4.7; first version: 4.4 under option (b), 4.5 under (a)). They are 25 intervals and 4 events. Under the hybrid (2026-10-18) the figure is also 4.4. Under K5 as approved, reviewed, it was 4.4. Under the owner's session's reading (2026-10-18, later; scored until the final rules) it is 4.7. **Under the final rules (2026-10-18; scored) it is also 4.7.**
- **Track record.** FRESH2 missed 3 of its 11 counts against 1.2 expected. The CPU predictions of FRESH2 and A6 both missed below their ranges.
- There is no miss-count trigger. Section 8 lists what changes the plan.
- **The walk's generator counts are checks,** not scored: slots, last k, stations, and trains by control.

### 6.5 Revision of 2026-10-17 evening, before the A6 rerun, from the owner's decisions and three development smokes, and its review; and the revision of 2026-10-18 for the owner's decisions of 2026-10-17 (the hybrid); and the revision of 2026-10-18 (later) for the owner's session's reading of decision 1 (R1-R2); and the revision of 2026-10-18 for the final rules (R1-R6 as confirmed, STALL_RULE)

**What moved the values.**
- **The owner's decisions:** rule (a) taken (block (b) deleted), and (B) taken and built (head 8359d83; section 2.2).
- **The three development smokes** of the fresh block, not the A6 rerun:
  - k13075 at e1610e5: A6's REJECT on R2b became an ACCEPT, censored, under rule (a).
  - k13114 and k13088 at 9237e05: (B)'s continuation stalled after one round on each. k13114 is still a REJECT on R2b; k13088 is BAND_DEPENDENT, as the A6 fixes had already made it.
- **The review (2026-10-17, late evening), before the file was pushed:**
  - the build at 8359d83;
  - the diagnostics' runner at 837353a. Its status rules make an outcome that rests on a world the procedure cannot finish `failed`, and its rerun the same (section 4.3);
  - the smokes' graded profile points, read from their records: on both R2b-bearing read outcomes the R2b rests on such a point.
- **The evidence is small.** It is three development draws, two of them for (B), all three among the A6 cases the first version's rates were built on.
  - The stuck share `Q_STUCK` 0.75 is Laplace's estimate from 2 of 2.
  - `P_NF` rests on the same two draws and on the runner's rules, read without running a diagnostic.
- **Inputs changed** (section 6.1):
  - (B)'s conversion of an R2b into an ACCEPT: 0.075 (the draft: 0.05, from a mislabelled count);
  - the split of the chance that a diagnostic changes an outcome, cut where the decide's own continuation met the world;
  - **reviewed:** the outcomes the continued-fit diagnostic cannot finish under K5 as approved (`P_NF`). They trace only through the other two diagnostics, and otherwise are not cleared;
  - (B)'s CPU, and the band check's extra CPU from the smokes;
  - a converted draw priced as the rejection it was.
- **Inputs kept:** the per-draw outcome table, rule (a)'s 0.25 and 0.05, χ²_ν, the censored shares, the new-defect rates and the unresolved rate.
- **Neither these values nor the first version's are revised from the A6 rerun.** The A6 rerun is the regression check (section 4.8). The values scored are those of section 2.2 (K5 as approved). If the owner takes K5a before the run, a dated revision makes the K5a column the scored one. **2026-10-17, about 22:30 EDT:** the owner took the hybrid (decision 1); the revision of 2026-10-18 makes its column the scored one. The column "K5 as approved" was scored until then. It is kept, as are the columns before it. **2026-10-18 (later):** the owner's session's reading of decision 1 (R1-R6), then awaiting the owner's confirmation, made the column "Reading" the scored one. The hybrid's column was scored until then, and is kept, as are the columns before it. **2026-10-18 (the final rules):** the owner confirmed R1-R6 (about 07:30 EDT) and decided STALL_RULE (about 07:15 EDT). The revision for the final rules makes the column "Final rules" the scored one. The reading's column was scored until then, and is kept, as are the columns before it.

**What moved the values at the revision of 2026-10-18.**
- **The owner's decisions of 2026-10-17** (about 22:30 EDT; section 1.1):
  - decision 1, the hybrid: K5a's ends finish, and an R2b's graded profile point goes to certified_reference;
  - decision 2: the diagnostics' CPU;
  - 3a: the restated procedure;
  - 3b: an uncertified profile after a certified reference finishes.
- **The runner's build of them** (229a6b0, 69bab8b). The runner now counts every world the reader names (section 4.3, list A). That includes a MARGIN_DEPENDENT's R2 graded point, which the runner at 837353a did not count, and which cannot finish by construction.
- **Inputs changed** (section 6.1): `P_NF` is replaced by `P_GP`, `F_CR`, `C_CR` and `P_NF_H`.
- **Inputs kept:** every other input. The decide-side values (P1-P13) are v2's draw for draw.
- **The evidence is as small as before:** the same three smokes, the runner's rules read without running a diagnostic, and judged rates.

**What moved the values at the revision of 2026-10-18 (later).**
- **The owner's session's reading of decision 1** (2026-10-18, about 01:50 EDT; section 1.1), as the runner builds R1-R4 at d76cec5 and fb814f2:
  - R1: every unconverged graded profile point an outcome rests on is certified_reference's: a MARGIN_DEPENDENT's R2 point and the band world graded as well as an R2b's, and the re-decide's own new points inside continued_fit's account;
  - R2: a reference fit stuck at its first call is unmoved and finishes (since fb814f2, not one that fell first);
  - R3 and R4 move no prediction. R5 keeps the build. R6 moves only what H3a amendment 1's cap counts (section 4.9).
- **Inputs changed** (section 6.1): `P_GP_R` (`P_GP` with MARGIN_DEPENDENT 0.50), `P_GB` (new), `U_CR` (new, 0.20), `C_CR_R` (`C_CR` with MARGIN_DEPENDENT 0.30, R2m and R2a or R3 0.10), and `P_NF_R` in place of `P_NF_H`.
- **Inputs kept:** every other input, `F_CR` 0.5 among them. The decide-side values (P1-P13) are v2's, draw for draw.
- **The evidence is as small as before:** the same three smokes as this file records them, the runner's rules read without running a diagnostic, and judged rates. No record was read again, and nothing comes from the A6 rerun, which has not run.
- **Its review (2026-10-18) moved no value.** It added three sensitivity runs of the reading (section 6.1): 3.50, 3.47 and 3.39 types excluded, against 3.39.

**What moved the values at the revision for the final rules (2026-10-18).**
- **The owner's decisions of 2026-10-18** (section 1.1):
  - STALL_RULE (about 07:15 EDT), built at 46a5e82: inside certified_reference a reference fit that falls and then stalls or sticks finishes (`stalled`), its lowest reference kept and the frozen profile run from it; one that ends within `CONV_DCHI2` of its start is unmoved;
  - R1-R6 confirmed (about 07:30 EDT), with the re-decided ACCEPT under R1 (afea064);
  - the diagnostics' CPU up to 14 CPU-h, a hard limit (not modelled, section 4.9), and departures 8, 13 and 14 as built (no input moves).
- **Inputs changed** (section 6.1): `U_CR_F` 0.25 in place of `U_CR` 0.20, `S_CR` 0.20 (new), and `P_NF_F` in place of `P_NF_R` (R2b, MARGIN_DEPENDENT and BAND_DEPENDENT 0.01 lower). A graded point's reference fit now fails to finish with 0.05, against 0.30.
- **Not in the main inputs:** afea064's re-decided ACCEPT, which the model cannot pick out. Its sensitivity run gives 3.00 types excluded and 3.98 traced, against 3.02 and 4.05.
- **Inputs kept:** every other input, `F_CR` 0.5 and `C_CR_R` among them. The decide-side values (P1-P13) are v2's, draw for draw.
- **The evidence is as small as before:** the same smoked first calls as this file records them, the runner's rules read without running a diagnostic, and judged rates. No record was read again, and nothing comes from the A6 rerun, which has not run.

| # | Prediction | First version, option (b) (block deleted) | First version, option (a) | Draft of the revision (9dca24f, not pushed) | Reviewed, K5 as approved (scored until 2026-10-18) | Reviewed, under K5a as proposed (not taken: the owner took the hybrid) | Hybrid, 2026-10-18 (decision 1, runner at 69bab8b; scored until the revision of 2026-10-18, later) | Reading, 2026-10-18, later (R1-R2, runner at fb814f2; scored until the final rules) | **Final rules, 2026-10-18 (R1-R6 as confirmed, STALL_RULE; runner at 46a5e82; scored)** |
|---|---|---|---|---|---|---|---|---|---|
| P1 | ACCEPT | 15.0 [10-20] | 15.8 [11-21] | 16.0 [11-21] | 16.0 [12-21] | 16.0 [12-21] | 16.0 [12-21] | 16.0 [12-21] | 16.0 [12-21] |
| P2 | ACCEPT, censored | 11.0 [7-15] | 11.6 [7-15] | 11.7 [8-16] | 11.7 [8-16] | 11.7 [8-16] | 11.7 [8-16] | 11.7 [8-16] | 11.7 [8-16] |
| P3 | Censored share of ACCEPTs | 0.73 (0.58-0.88) | same | unchanged | unchanged | unchanged | unchanged | unchanged | unchanged |
| P4 | REJECT | 9.8 [6-14] | 8.9 [5-12] | 8.8 [5-12] | 8.8 [5-12] | 8.8 [5-12] | 8.8 [5-12] | 8.8 [5-12] | 8.8 [5-12] |
| P5 | MARGIN_DEPENDENT | 3.4 [1-5] | 3.4 [1-5] | 3.4 [1-5] | 3.4 [1-5] | 3.4 [1-5] | 3.4 [1-5] | 3.4 [1-5] | 3.4 [1-5] |
| P6 | BAND_DEPENDENT | 1.8 [0-3] | 1.8 [0-3] | 1.8 [0-3] | 1.8 [0-3] | 1.8 [0-3] | 1.8 [0-3] | 1.8 [0-3] | 1.8 [0-3] |
| P7 | ACCEPT on stations / on DOL trains | 10.0 [6-14] / 5.0 [2-7] | 10.5 [7-14] / 5.3 [3-8] | 10.6 [7-14] / 5.4 [3-8] | 10.6 [7-14] / 5.4 [3-8] | 10.6 [7-14] / 5.4 [3-8] | 10.6 [7-14] / 5.4 [3-8] | 10.6 [7-14] / 5.4 [3-8] | 10.6 [7-14] / 5.4 [3-8] |
| P8 | "Not determinable" / "tolerance" / R2a or R3 | 3.2 [1-5] / 3.5 [1-5] / 2.1 [0-3] | 3.4 [1-5] / 2.4 [1-4] / 2.1 [0-3] | 3.4 [1-5] / 2.3 [1-4] / 2.1 [0-3] | 3.4 [1-5] / 2.3 [1-4] / 2.1 [0-3] | 3.4 [1-5] / 2.3 [0-3] / 2.1 [0-3] | 3.4 [1-5] / 2.3 [1-4] / 2.1 [0-3] | 3.4 [1-5] / 2.3 [1-4] / 2.1 [0-3] | 3.4 [1-5] / 2.3 [1-4] / 2.1 [0-3] |
| P9 | Largest finite χ²_ν | median 1.20 (1.11-19.0) | same | unchanged | unchanged | unchanged | unchanged | unchanged | unchanged |
| P10 | No new-defect outcome | 0.74 | same | unchanged | unchanged | unchanged | unchanged | unchanged | unchanged |
| P11 | T_fit = 1.25 | 0.83 (cap 0.11) | same | unchanged | unchanged | unchanged | unchanged | unchanged | unchanged |
| P12 | CPU of the job | 6.5 CPU-h (4.9-8.3) | 6.4 (4.8-8.1) | 7.3 (5.7-9.1) | 7.3 (5.7-9.1) | 7.3 (5.7-9.2) | 7.3 (5.7-9.1) | 7.3 (5.7-9.1) | 7.3 (5.7-9.1) |
| P14 | Read outcomes that trace | 5.4 [2-9] | 4.9 [1-7] | 3.2 [0-5] | 2.9 [0-4] | 3.2 [0-5] | 2.95 [0-5] | **3.6 [1-6]** | **4.05 [1-7]** |
| P15 | Plant types excluded | 3.3 [2-5] | 3.1 [2-5] | 2.5 [1-4] | 3.5 [3-5] | 2.5 [1-4] | 3.6 [3-5] | **3.4 [2-4]** | **3.0 [2-4]** |
| P16 | No station type excluded | 0.03 | 0.04 | 0.10 | 0.01 | 0.10 | 0.01 | **0.02** | **0.04** |
| P17 | Some DOL-train type excluded | 0.82 | 0.79 | 0.66 | 0.88 | 0.66 | 0.89 | **0.85** | **0.78** |
| P18 / P19 | Station, every pump on a drive: read / traced | 3.1 [1-5] / 1.1 [0-2] | 2.9 [1-5] / 1.0 [0-2] | 2.9 [1-5] / 0.7 [0-1] | 2.9 [1-5] / 0.6 [0-1] | 2.9 [1-5] / 0.7 [0-1] | 2.9 [1-5] / 0.6 [0-1] | 2.9 [1-5] / 0.7 [0-1] | 2.9 [1-5] / 0.8 [0-2] |
| P20 / P21 | Station, mixed: read / traced | 4.9 [2-7] / 1.8 [0-3] | 4.6 [2-7] / 1.6 [0-3] | 4.6 [2-7] / 1.1 [0-2] | 4.6 [2-7] / 1.0 [0-2] | 4.6 [2-7] / 1.1 [0-2] | 4.6 [2-7] / 1.0 [0-2] | 4.6 [2-7] / 1.2 [0-2] | 4.6 [2-7] / 1.3 [0-2] |
| P22 / P23 | Station, every pump DOL: read / traced | 2.4 [1-4] / 0.9 [0-2] | 2.3 [1-4] / 0.8 [0-1] | 2.3 [1-4] / 0.5 [0-1] | 2.3 [1-4] / 0.5 [0-1] | 2.3 [1-4] / 0.5 [0-1] | 2.3 [1-4] / 0.5 [0-1] | 2.3 [1-4] / 0.6 [0-1] | 2.3 [1-4] / 0.65 [0-1] |
| P24 / P25 | DOL train, fixed: read / traced | 2.9 [1-4] / 1.0 [0-2] | 2.8 [1-4] / 0.9 [0-2] | 2.7 [1-4] / 0.6 [0-1] | 2.7 [1-4] / 0.5 [0-1] | 2.7 [1-4] / 0.6 [0-1] | 2.7 [1-4] / 0.5 [0-1] | 2.7 [1-4] / 0.6 [0-1] | 2.7 [1-4] / 0.75 [0-1] |
| P26 / P27 | DOL train, valve_flow: read / traced | 1.7 [0-3] / 0.7 [0-1] | 1.5 [0-3] / 0.6 [0-1] | 1.5 [0-3] / 0.4 [0-1] | 1.5 [0-2] / 0.3 [0-1] | 1.5 [0-2] / 0.4 [0-1] | 1.5 [0-2] / 0.35 [0-1] | 1.5 [0-2] / 0.4 [0-1] | 1.5 [0-2] / 0.5 [0-1] |
| Verdict | Stations, every pump on a drive: FAIL / NOT CLEARED / PASS (excluded) | 0.65 / 0.04 / 0.32 (0.68) | 0.61 / 0.04 / 0.35 (0.65) | 0.47 / 0.06 / 0.47 (0.53) | 0.44 / 0.30 / 0.26 (0.74) | 0.47 / 0.06 / 0.47 (0.53) | 0.445 / 0.305 / 0.250 (0.75) | 0.50 / 0.21 / 0.29 (0.71) | 0.54 / 0.09 / 0.37 (0.63) |
| Verdict | Stations, mixed | 0.80 / 0.03 / 0.17 (0.83) | 0.77 / 0.03 / 0.20 (0.80) | 0.63 / 0.06 / 0.31 (0.69) | 0.59 / 0.29 / 0.12 (0.88) | 0.62 / 0.06 / 0.31 (0.69) | 0.60 / 0.29 / 0.11 (0.89) | 0.66 / 0.19 / 0.14 (0.86) | 0.70 / 0.09 / 0.21 (0.79) |
| Verdict | Stations, every pump DOL | 0.56 / 0.04 / 0.40 (0.60) | 0.52 / 0.04 / 0.44 (0.56) | 0.40 / 0.05 / 0.55 (0.45) | 0.36 / 0.29 / 0.34 (0.65) | 0.39 / 0.05 / 0.55 (0.44) | 0.37 / 0.29 / 0.33 (0.66) | 0.42 / 0.20 / 0.38 (0.62) | 0.465 / 0.08 / 0.45 (0.55) |
| Verdict | DOL trains, fixed | 0.62 / 0.04 / 0.34 (0.66) | 0.58 / 0.04 / 0.38 (0.62) | 0.43 / 0.06 / 0.51 (0.49) | 0.39 / 0.34 / 0.28 (0.72) | 0.43 / 0.06 / 0.51 (0.49) | 0.38 / 0.36 / 0.25 (0.74) | 0.465 / 0.22 / 0.31 (0.69) | 0.515 / 0.095 / 0.39 (0.61) |
| Verdict | DOL trains, valve_flow | 0.48 / 0.03 / 0.49 (0.51) | 0.43 / 0.03 / 0.54 (0.46) | 0.31 / 0.04 / 0.65 (0.35) | 0.28 / 0.27 / 0.45 (0.55) | 0.31 / 0.04 / 0.65 (0.35) | 0.29 / 0.27 / 0.44 (0.56) | 0.34 / 0.17 / 0.485 (0.51) | 0.38 / 0.07 / 0.55 (0.45) |
| – | Expected Brier under the model | 0.215 | 0.224 | 0.238 | 0.195 | 0.238 | 0.190 | 0.206 | 0.227 |
| – | Read outcomes (= 30 − P1; reported) | 15.0 | 14.2 | 14.0 | 14.0 | 14.0 | 14.0 | 14.0 | 14.0 |
| – | Read outcomes not cleared (reported) | – | – | – | 3.8 [1-6] | 0.5 [0-1] | 3.9 [1-6] | 2.6 [0-4] | 1.0 [0-2] |
| – | Every station type excluded (reported) | 0.36 | 0.31 | 0.18 | 0.43 | 0.18 | 0.445 | 0.39 | 0.29 |
| – | Both DOL-train types excluded (reported) | 0.34 | 0.29 | 0.17 | 0.40 | 0.18 | 0.41 | 0.35 | 0.28 |
| – | Expected misses (of 29) | 4.4 | 4.5 | 4.6 | 4.4 | 4.7 | 4.4 | 4.7 | 4.7 |
| – | Judged rates of a change (R2m / R2b / R2a or R3 / MARGIN_DEP. / BAND_DEP. / R1) | 0.28 / 0.38 / 0.12 / 0.45 / 0.35 / 0.40 | 0.28 / 0.28 / 0.12 / 0.45 / 0.35 / 0.40 | 0.19 / 0.12 / 0.06 / 0.30 / 0.22 / 0.28 | the same, on outcomes the diagnostic can finish; `P_NF` 0.15 / 0.70 / 0.20 / 0.15 / 0.35 / 0.05 | the same, `P_NF` 0 | v2's, where every applicable diagnostic can finish; `P_GP` 0.15 / 0.65 / 0.05 / 0 / 0.30 / 0, `F_CR` 0.5, `C_CR` 0.3 (R2b, BAND_DEP.); `P_NF_H` 0.10 / 0.15 / 0.10 / 0.50 / 0.15 / 0.02 | v2's, where every applicable diagnostic can finish; `P_GP_R` 0.15 / 0.65 / 0.05 / 0.50 / 0.30 / 0, `P_GB` 0.25 / 0.30 / 0.25 / 0 / 0.50 / 0, `F_CR` 0.5, `U_CR` 0.2, `C_CR_R` 0.10 / 0.30 / 0.10 / 0.30 / 0.30 / 0; `P_NF_R` 0.01 / 0.05 / 0.02 / 0.02 / 0.05 / 0.02 | the reading's, with `U_CR_F` 0.25 and `S_CR` 0.20 (0.05 does not finish); `P_NF_F` 0.01 / 0.04 / 0.02 / 0.01 / 0.04 / 0.02 |
| – | Read outcomes resting on an R2b's graded point, certified_reference's (reported) | – | – | – | – | – | 2.6 [0-4] | 6.4 [3-9], on any unconverged graded point (R1) | 6.4 [3-9], on any unconverged graded point (R1) |
| – | Of them, certified_reference not finished (reported) | – | – | – | – | – | 1.3 [0-2] | 2.1 [0-3] | 0.4 [0-1] |
| – | Read outcomes resting on a world continued_fit cannot finish (reported) | – | – | – | 3.7 [1-5] | 0 | 2.9 [1-5] | 0.4 [0-1] (no diagnostic can finish) | 0.3 [0-1] (no diagnostic can finish) |
| – | The same calibrations read under K5 as approved: the hybrid excludes fewer / as many / more types (reported) | – | – | – | – | – | 0.28 / 0.39 / 0.33 | the reading against K5 as approved: 0.36 / 0.37 / 0.27 | the final rules against K5 as approved: 0.49 / 0.32 / 0.185 |
| – | Graded points in all; of them, a reference fit stuck at its first call (unmoved, R2; reported) | – | – | – | – | – | – | 7.3 [3-10]; 1.5 [0-2] | 7.3 [3-10]; 1.8 [0-3] unmoved (ends within `CONV_DCHI2` of its start), 1.45 [0-2] stalled (STALL_RULE) |
| – | The same calibrations read under the hybrid as built: the reading excludes fewer / as many / more types (reported) | – | – | – | – | – | – | 0.38 / 0.37 / 0.24 | the final rules against the hybrid as built: 0.52 / 0.32 / 0.17 |
| – | The same calibrations read under the reading as built: the final rules exclude fewer / as many / more types (reported) | – | – | – | – | – | – | – | 0.44 / 0.33 / 0.225 |

- The verdict rows give P(FAIL) / P(NOT CLEARED) / P(PASS), and P(FAIL) + P(NOT CLEARED) in brackets; NOT TESTED is the rest. Section 2.2 holds the scored values.
- **The first version's wall time** (option (b)): the job most likely ended at about 08:30Z, and was still running at 10:00Z with probability about 0.13. At this build: about 09:20Z, and 0.29 (section 2.4).
- **The direction of the revision, and of its review.**
  - The draft expected fewer exclusions than the first version: 2.5 types against 3.1.
  - Part of that cut came from stuck worlds, and part from `R_LEFT`, the judged share of a not-stuck world's chance that is left after the decide's own rounds. Undoing each part in the draft's model (the review's critic, 40,000 runs each):
    - nothing stuck (`R_LEFT` 0.5): 2.77 types excluded;
    - `R_LEFT` 1: 2.59;
    - both undone (the first version's rates): 3.09;
    - `F_UNTOUCHED` R2b and BAND_DEPENDENT 0.8: 2.68.
  - So worlds that are short of iterations rather than stuck would have given 2.8, not 3.1.
  - **The review reverses the direction.** On both smoked R2b draws the R2b rests on a graded profile point that ended "inside". The diagnostic cannot continue such a point, so under K5 as approved the outcome is not cleared. With that route modelled (`P_NF`), the expected exclusions are 3.5 types, more than the first version's 3.1. Most of the rise is NOT CLEARED, not FAIL: the chance a type fails falls a little (for example 0.47 to 0.44 on stations with every pump on a drive), while NOT CLEARED rises from about 0.05 to about 0.3 a type.
- **What would undo it.**
  - K5a, if the owner takes it before the run, gives back the draft's figures: 2.5 types, no station type excluded 0.10.
  - The other remedy, continuing those worlds by a procedure of their own, gives 2.7 types and 0.08 (section 6.1).
  - Under K5 as approved, fewer R2b outcomes resting on an unconverged profile point would also undo part of it: with `P_NF` halved, 3.1 types and 0.04.
  - Calibration draws whose budget-stopped worlds are short of iterations rather than stuck move the figures little at this build: 3.6 types with `Q_STUCK` 0, against 3.5.
- **The direction of the revision of 2026-10-18.**
  - **The hybrid as built does not lower the expected exclusions: 3.60 types, against 3.54 under K5 as approved.** The traced count rises a little, from 2.87 to 2.95, and the not-cleared count from 3.76 to 3.94.
  - **The two moves, by outcome kind** (expected read outcomes not cleared, K5 as approved → hybrid). These are expected values from the inputs, in closed form over the shared trace shift, times the category means `calib_mc.py` prints. `calib_mc.py` does not print them; `basis\calib_bykind.py` does (`basis\calib_bykind.out.txt`):
    - R2b: 1.51 → 0.92, because certified_reference finishes on about half of the graded points;
    - BAND_DEPENDENT: 0.64 → 0.51;
    - R2a or R3: 0.48 → 0.33, because K5a's ends finish;
    - R2m: 0.54 → 0.59;
    - **MARGIN_DEPENDENT: 0.56 → 1.58.** The runner now counts a MARGIN_DEPENDENT's R2 graded at an unconverged profile point, as the reader always did, and that point cannot finish (this file's and the runner's reading of decision 1, until R1 settled it, 2026-10-18).
    - In all, with the R1 (fit-check) outcomes and without the new-defect outcomes: 3.765 → 3.951, against the simulated 3.76 → 3.94 (every kind). The revision's first figures (0.63, 0.47, 0.58) were within the simulation's noise of these.
  - The reviewed column did not hold that route, because the runner at 837353a did not count the point. So the comparison is between two runners as well as two rules.
  - **The same simulated calibrations read both ways** (`calib_mc.py`'s paired line): the hybrid excludes fewer types in 0.28 of them, as many in 0.39, and more in 0.33.
  - The verdicts move little: P(excluded) rises by 0.01-0.02 a type. FAIL rises a little (0.436 to 0.445 on stations with every pump on a drive), and NOT CLEARED stays about 0.3 a type.
- **What would lower it under the hybrid** (section 6.1's sensitivity):
  - not counting a MARGIN_DEPENDENT's R2 graded point (as at 837353a): 3.29 types, no station type excluded 0.021;
  - sending that point and the band world graded to certified_reference (an open owner question, section 1.1; R1 since 2026-10-18): 3.41 and 0.019;
  - every reference fit from a graded point converging: 3.42 and 0.019;
  - K5a as proposed, which also counted a profile point's own stop as finished, gave 2.50 and 0.095 (the K5a column).
- **The owner's session's reading of decision 1 (2026-10-18; section 1.1)** takes the second of these (R1), and adds K5a inside certified_reference (R2), the R2b read from its reason's fields and the re-decide's own new point. Only the second is simulated (3.41 and 0.019). The columns above are not revised for these readings: the scored column stays the hybrid as built at 69bab8b. A revision would be a dated addendum before the run. (That was the state at the review of the build; the revision of 2026-10-18, later, is that addendum: below.)
- **The direction of the revision of 2026-10-18 (later), for R1-R2.**
  - **The reading lowers the expected exclusions a little: 3.39 types, against 3.60 under the hybrid as built** and 3.54 under K5 as approved. The traced count rises, from 2.95 to 3.56, and the not-cleared count falls, from 3.94 to 2.57.
  - **The moves by outcome kind** (expected read outcomes not cleared, hybrid → reading; closed form over the shared trace shift, times the category means, `basis\calib_bykind.py --reading`, `basis\calib_bykind.reading.out.txt`):
    - **MARGIN_DEPENDENT: 1.58 → 0.59.** The R2 graded point is certified_reference's (R1), and finishes with about 0.7.
    - R2b: 0.92 → 0.69. A graded point finishes with about 0.7 in place of 0.5 (R2), less the outcomes that now also rest on the band world graded.
    - R2m: 0.59 → 0.47; R2a or R3: 0.33 → 0.30.
    - BAND_DEPENDENT: 0.51 → 0.49. The band world graded is a second point on half of them, which must finish too.
    - In all, with the R1 (fit-check) outcomes and without the new-defect outcomes: 3.951 → 2.566, against the simulated 3.94 → 2.57 (every kind).
  - **R1 and R2 pull in opposite directions** (section 6.1's sensitivity). R1 alone (`U_CR` 0) gives 3.64 types, a little above the hybrid's 3.60: the MARGIN_DEPENDENT route closes, but the band world graded, which the hybrid finished by a stall, now needs its reference fit to converge. R2 brings the figure to 3.39.
  - **The same simulated calibrations read three ways** (`calib_mc.py`'s paired lines): against the hybrid, the reading excludes fewer types in 0.38 of them, as many in 0.37, and more in 0.24. Against K5 as approved: 0.36, 0.37 and 0.27.
  - **The verdicts:** P(excluded) falls by 0.03-0.05 a type. FAIL rises (0.445 to 0.503 on stations with every pump on a drive), and NOT CLEARED falls from about 0.3 to about 0.2 a type.
  - **The nearest earlier case,** the hybrid's run with certified_reference also on a MARGIN_DEPENDENT's point and the band world graded, gave 3.41. The reading's 3.39 is close to it by a balance: R2 lowers it, the band world graded as a second point raises it, and `C_CR_R`'s changes on R2m and R2a or R3 raise the traced count.
- **The direction of the revision for the final rules (2026-10-18).**
  - **STALL_RULE lowers the expected exclusions: 3.02 types, against 3.39 under the reading as built at fb814f2,** 3.60 under the hybrid and 3.54 under K5 as approved. The traced count rises, from 3.56 to 4.05, and the not-cleared count falls, from 2.57 to 1.02.
  - **The moves by outcome kind** (expected read outcomes not cleared, reading → final rules; closed form over the shared trace shift, times the category means, `basis\calib_bykind.py --reading --final`, `basis\calib_bykind.final.out.txt`):
    - R2b: 0.69 → 0.24;
    - MARGIN_DEPENDENT: 0.59 → 0.205;
    - R2m: 0.47 → 0.21;
    - BAND_DEPENDENT: 0.49 → 0.18;
    - R2a or R3: 0.30 → 0.16; R1: 0.03, unchanged;
    - in all, with the R1 (fit-check) outcomes and without the new-defect outcomes: 2.566 → 1.020, against the simulated 2.57 → 1.02 (every kind).
    - A graded point's reference fit now finishes with about 0.95 in place of 0.7. So certified_reference fails to finish on an outcome's graded points with about 0.05 for one point, and about 0.1 for two.
  - **The same simulated calibrations read four ways** (`calib_mc.py`'s paired lines): against the reading, the final rules exclude fewer types in 0.44 of them, as many in 0.33, and more in 0.225. Against the hybrid: 0.52, 0.32 and 0.17. Against K5 as approved: 0.49, 0.32 and 0.185.
  - **The verdicts:** P(excluded) falls by 0.06-0.08 a type. FAIL rises (0.503 to 0.544 on stations with every pump on a drive), because a stalled reference can change the decision, and NOT CLEARED falls from about 0.2 to about 0.09 a type. The expected Brier score rises from 0.206 to 0.227, since the forecasts move toward 0.5.
  - **What remains NOT CLEARED** is mostly the 0.3 outcomes on a world no diagnostic can finish (`P_NF_F`), the 0.4 outcomes whose graded point's reference fit still falls fast at its doubled cap or fails, and the unresolved rate of 0.05 on the rest.
  - **The bound:** every reference fit finishing (`S_CR` 0.25) gives 2.95 types; the main value is 0.07 above it.


---

## 7. What is reported

In the calibration results note, by Tue Oct 20 for the run and Wed Oct 21 for the precondition:
1. **The walk:** the counted k with their plant fields and templates, the unsupported slots with theirs, any k without a clean draw, the last k and the slot count.
2. **Per draw:** the decision at 1.5 and at the calibrated T_fit, the reasons, the classifier's label (category, subtype, witness, gap and its kind), the censor mark, the margin (verdict, D, kind), the band check (status, survives, why incomplete, the world graded), the world R2 graded on the primary reading (`graded_world`: where, how far below the best world, its stop), the continued fits (each world: how it ended, its gap, its rounds and CPU; `not_reached`; `allowance_ran_out`), the plant type, the template and the CPU.
3. **T_fit:** the script's JSON, the count above each grid value, and the χ²_ν ranking.
4. **The decision mix at T_fit,** by plant type and in all, each in its own row, never pooled: ACCEPT (censored apart), REJECT (provisional R2b marked), borderline R2m (its own row), MARGIN_DEPENDENT and BAND_DEPENDENT.
5. **The classifier counts** by category and subtype.
6. **The section-19 "informed by" statistics,** reported only: the χ²_ν distribution per tag kind, mask counts, σ_est/σ_gen, the share of ACCEPTs censored and by which rows, how often the band check ran and on which trigger, how often it survived, how often it was incomplete and why, how often the graded world was not the tight best, the expected Δχ² entries' kinds and their gap to the competitor's own point, W by kind and bounds, and the pair screen's records. Two rows were added at this build: how often the world graded is a profile point, how far below the best world, and how often that changes R2 (row 56); and how often a continued world converges, stalls, or uses its rounds or the allowance, with its CPU (row 57).
7. **CPU:** the job's total from the runner log (process tree), with the decide sum beside it; per plant type and per step (from `steps` and `band_check.cpu_s`); and the wall time. For the diagnostics: their total from the lines' `cpu_s` (pairs_all's with its decide, since afea064), by diagnostic and attempt, against the hard limit of 14 CPU-h; whether the limit stopped any line, and which outcomes it left unread (NOT CLEARED, K6).
8. **The regression check's result** (section 4.8).
9. **The precondition:** the list of applicable diagnostics as committed before they ran; each diagnostic's result; each read outcome's verdict, reason changes and known-issue signatures; for each outcome not cleared, whether a cap stopped it, or it rests on a world the procedure cannot finish (section 4.3), or on an R2b's graded point whose certified_reference did not finish (section 4.4), named (since 2026-10-18, R1: on any unconverged graded profile point, with how its reference fit ended: converged, unmoved (since STALL_RULE: ended less than `CONV_DCHI2` below its start, R2), stalled (fell and then stalled or stuck, STALL_RULE, with whether the profile from it certified), capped or failed); for each re-decided ACCEPT graded at a new unconverged point (afea064), how its second re-decide ended; any tool defects; the verdict per plant type; the split by template and by P1's drive; and the exclusions proposed to OD29, with what each removes from E2, E3 W and E4.
10. **The scores** of section 6, on the revised values (section 2.2; from 2026-10-18 the hybrid's, from the revision of 2026-10-18, later, the reading's, and from the revision for the final rules the final rules': R1-R6 as confirmed by the owner and STALL_RULE). The earlier columns of section 6.5 (the reading, the hybrid, K5 as approved, the draft, K5a as proposed, the first version) are reported beside them, not scored.
11. **A dated correction note** for anything in this file found wrong after the run. Never an edit in place.

---

## 8. What would change the plan

1. **Station types excluded** (the predicted case: some station type is excluded with probability about 0.99 at this build under K5 as approved, 0.9 under K5a, about 0.99 under the hybrid as built, 2026-10-18, 0.98 under the owner's session's reading as built at fb814f2, and 0.96 under the final rules as built at 46a5e82, 2026-10-18, the scored value). OD29 takes the exclusions. E3 W and E4 then rest on the kept types, with their smaller bounds. A fix to AV-min after the run is a later change: a calibration rerun (6-9 CPU-h, the owner's OK), whose reading follows this file unchanged.
2. **Both DOL-train types excluded** (probability 0.28 under the final rules as built at 46a5e82, 2026-10-18, the scored value; 0.35 under the owner's session's reading as built at fb814f2, 2026-10-18, later; 0.41 under the hybrid as built, 2026-10-18; 0.40 at this build under K5 as approved, 0.18 under K5a, by the simulation; the draft 0.17; first version 0.34 under option (b), 0.29 under option (a)). E2's M1/M1b frame is lost, so bar item 5 needs another frame or moves to v2. That is the owner's call.
3. **A new-defect outcome** (R0, R4, ERROR, OUT_OF_SCOPE or NO_RECORD on a counted draw). Its type fails. A fix and a rerun of the calibration need the owner's OK.
4. **The cap binds,** with 2 or more draws above 3 (probability 0.11). T_fit is 3. The draws above it are R1 outcomes, read by the precondition like any read outcome.
5. **The job's CPU passes 9 CPU-h** (probability 0.11 at this build). The runner pauses and the owner is asked (section 2.4). S1's stage-1 table takes AV-min's unit cost from this run (the frozen commit), not from A6 (work plan section 9, point 11).
6. **The diagnostics' CPU reaches its hard limit, 14 CPU-h** (the owner's decision of 2026-10-18, about 07:15 EDT; sections 1.1 and 4.9), or the diagnostics cannot finish by Wed Oct 21.
   - The earlier approvals were about 5 CPU-h (3-7) on 2026-10-17, then about 8 CPU-h (5-11) the same evening by decision 2. The estimates were about 9 (6-12) under the hybrid and about 10.8 (7-14) under R1-R2. Until 2026-10-18 this file read decision 2's line as 11 CPU-h, where the owner would be asked; the hard limit replaces that line.
   - Under the final rules they are estimated at about 9.9 CPU-h (7-13), below the limit.
   - **The limit:** no new diagnostic line starts once the diagnostics' total passes 14 CPU-h. An outcome left unread then counts as NOT CLEARED (K6) and excludes its type. The results name each such outcome.
   - By R6 (confirmed 2026-10-18) the diagnostics count toward H3a amendment 1's cap with the wrapper smokes: about 11-11.5 CPU-h under the final rules, plus about 2 with the baselines if they run after T_R; about 15-15.5 and 17-17.5 at the limit. The A6 rerun and the calibration do not count.
   - A type stays NOT READ until its diagnostics are read. A type still NOT READ at the final check (Sat Oct 24, 12:00Z) is NOT CLEARED: excluded.
7. **K5 kept as approved** (K5a not taken). About 3.8 read outcomes are then expected not to be cleared, most because they rest on a world the procedure cannot finish (section 4.3), and about 3.5 of the 5 types are excluded. The results name each such outcome, so OD29 can see which exclusions rest on no defect shown.
   - **2026-10-17, about 22:30 EDT: the owner took the hybrid** (decision 1; revision of 2026-10-18). About 3.9 read outcomes are now expected not to be cleared, and about 3.6 types excluded.
     - About 1.6 of the outcomes not cleared are MARGIN_DEPENDENT outcomes whose R2 graded an unconverged profile point, which continued_fit cannot finish.
     - About 1.3 read outcomes rest on an R2b's graded point whose certified_reference is expected not to finish. Most of them are not cleared.
   - The results name each such outcome, as above. Whether certified_reference should also take a MARGIN_DEPENDENT's graded point was an open owner question (section 1.1) until R1; the hybrid's run of it gave 3.41 types.
   - **2026-10-18: the owner's session's reading (R1-R2, section 1.1) takes it:** certified_reference takes every unconverged graded profile point an outcome rests on, and a reference fit stuck at its first call finishes there. **Recomputed at the revision of 2026-10-18 (later):** about 2.6 read outcomes are expected not to be cleared, and about 3.4 types excluded (section 6.1). About 2.1 outcomes rest on a graded point whose certified_reference is expected not to finish, and about 0.4 on a world no diagnostic can finish. The results name each, as above.
   - **2026-10-18: the owner confirmed R1-R6 and decided STALL_RULE** (section 1.1): a reference fit that falls and then stalls or sticks finishes inside certified_reference, with its lowest reference kept and the frozen profile run from it. **Recomputed at the revision for the final rules:** about 1.0 read outcome is expected not to be cleared, and about 3.0 types excluded, now mostly by FAIL (section 6.1). About 0.4 outcomes rest on a graded point whose certified_reference is expected not to finish, and about 0.3 on a world no diagnostic can finish. The results name each, as above.

---

## Files

All paths are full Windows paths. The scratch folder is temporary.

- **Where this file is committed** (revision for the final rules, 2026-10-18). It goes into the research repo (worldparts-research, `C:\Users\raimo\world-model\reports\`) as:
  - `opsbench\pilots\PREDICTIONS-AVMIN-H3B-CALIBRATION-2026-10-17.md` (this file);
  - `opsbench\pilots\predictions-avmin-h3b-calibration-2026-10-17\` for its scripts: the reader (`precondition_read.py`) and the classifier (`classify_rejects.py`) at the folder's top, and `basis\` inside it (`calib_mc.py`, `calib_bykind.py` and their outputs).
  - The paths below are the scratch paths, where this and the earlier versions were written. The sha256 values hold for the committed copies. `superseded\` and `hybrid-rev\` are for audit, not for the PR.

- **This file:** `C:\Users\raimo\AppData\Local\Temp\claude\C--Users-raimo-world-model\b2148cc4-7ef7-4efa-b38d-01ce990bbccb\scratchpad\avmin-calib-pred\final-B\PREDICTIONS-AVMIN-H3B-CALIBRATION.md` (the revision of 2026-10-17 evening, with its review, and the revision of 2026-10-18 for the owner's decisions of 2026-10-17, with its review; the reviewed file had sha256 `09614f6a81bb80410fe23487696b9de48a3c806ee034ba7e3308a9e8e0359843`, and the revision of 2026-10-18 before its review `44611577c76acfc840195a306d11c805ab71e4150d84098da2497a28a0512bfe`; the first version is beside it in `…\avmin-calib-pred\final\`). **With the revision for the owner's session's reading of decision 1 (2026-10-18);** before it this file had sha256 `969bf97198ab66f50468ef2088ccf0c94b048e96a0c0bafa1d37d81d632907a3` (the review of 2026-10-18). **With the review of the build of R1-R4 (fb814f2, 2026-10-18);** before it this file had sha256 `befe41a095a40d8cfbd380bfbe37a2a5d55e7deab078c02bba0776e07c139db8`. **With the revision for R1-R6 (2026-10-18, later);** before it this file had sha256 `3446213e8e6af8c700efe7697ee3ca93ef1e5f9955a6aad9ce1b45782b1e5a99` (the review of the build of R1-R4). **With the review of the revision for R1-R6 (2026-10-18);** before it this file had sha256 `3107221fa1a23cfd1db8a24ca908317c712f2d9f5a61ae3e36e37cdbbd10e121` (the revision for R1-R6). **With the revision for the final rules (2026-10-18);** before it this file had sha256 `4d33981b059fe8f9d4d03d2284b155301a16b4805dbef32748e3bbe471fc7a0a` (the review of the revision for R1-R6).
  - Copies of the earlier files, for audit, in `C:\Users\raimo\AppData\Local\Temp\claude\C--Users-raimo-world-model\b2148cc4-7ef7-4efa-b38d-01ce990bbccb\scratchpad\hybrid-rev\`: the reviewed file (`PREDICTIONS-orig.md`, `09614f6a…`) and simulation (`calib_mc_orig.py`, `24021bff…`); and, from before the review of 2026-10-18, this file (`PREDICTIONS-44611577.md`), the reader (`precondition_read-553ff61b.py`) and the simulation (`calib_mc-7d2a2de5.py`). No copy of the reader at `c5fac6cf…` was kept.
  - From before the revision for the owner's session's reading, in `…\avmin-calib-pred\final-B\superseded\` (for audit, not for the PR): this file (`PREDICTIONS-969bf971.md`) and the reader (`precondition_read-ebaaee27.py`). From before the review of its build: this file (`PREDICTIONS-befe41a0.md`). From before the revision for R1-R6: this file (`PREDICTIONS-3446213e.md`), the simulation (`calib_mc-7227d426.py`) and the by-kind script (`calib_bykind-a081a7bd.py`). From before the review of the revision for R1-R6: this file (`PREDICTIONS-3107221f.md`), the simulation (`calib_mc-6d776e1f.py`) and the reading's output (`calib_mc.reading-d1f64324.out.txt`). From before the revision for the final rules: this file (`PREDICTIONS-4d33981b.md`), the simulation (`calib_mc-bfc043c0.py`) and the by-kind script (`calib_bykind-b03b97cf.py`). No output was replaced at that revision: its two outputs are new files.
- **The classifier:** `…\avmin-calib-pred\final-B\classify_rejects.py`, sha256 `c27b7d6efeb878fccf8716de692d12f9e168950439396e42f19bd396fa16e694` (first version `3a48dc96…bea03c67`; the revision changed its C6 text only; the review, the revisions of 2026-10-18 and the revision for the final rules changed nothing; 33 selftest checks, rerun at the final rules). Run it with `python -I classify_rejects.py <decision.json> … --regrade <regrade.jsonl>`. Its selftest: `--selftest`.
- **The precondition reader:** `…\avmin-calib-pred\final-B\precondition_read.py`, sha256 `d0165a4f0bd245d5fdc728022324e5e021319283801eeed76ea28fb04dc6e6fe` (the owner's session's reading of decision 1, 2026-10-18; the review of 2026-10-18 had `ebaaee278c2ca9a9b9d4111a319143c53887b2a2ad78060489c534efb91bfa67`, a copy in `final-B\superseded\`).
  - Earlier: the first version `cc452376…0705d351b`; the draft `c5c34b6a…a0925d76`; the reviewed version `c5fac6cfc8e1e20160351e836cf8483ac840079ae1fc7f3abfda8e4b61cd1ce5` (no copy kept); the revision of 2026-10-18 `553ff61b6d2a7053f504d33ca4f0f83e75de5a04c95947c2be2feac1b62dcdb1` (a copy in `hybrid-rev\`).
  - What changed: the revision changed continued_fit's applicability and its selftests. The review matched worlds by their hydraulic fit and restored the first version's "why" texts. The build of the owner's decisions of 2026-10-17 (229a6b0, 69bab8b) added decision 1's certified_reference target, the worlds by role, the commit checks, `check_attempts` and `check_base` (section 4.3). Its review of 2026-10-18 changed docstrings, a comment and the selftest's fixtures only (section 4.3). The owner's session's reading (2026-10-18) added `graded_points` (R1: every unconverged graded profile point is certified_reference's) and the rerun line's `commit` (R4) (section 4.3).
  - The diagnostics' test file pins this sha256 (`READER_SHA256`, since d76cec5; `ebaaee27…` at ca5d785).
  - **Run it with** `python -I precondition_read.py --cal <run folder> --regrade <regrade.jsonl> --t-fit <T_fit> --diagnostics <diagnostics.jsonl> [--rerun-outcomes <rerun.jsonl>] [--final] --expect-commit <the runner's commit> --expect-agentview-hash <hash>`, with `--expect-version 0.1.0` optional.
    - `--expect-commit` is checked against each diagnostics line's `commit`, and (R4, 2026-10-18) each rerun line's `commit`.
    - `--expect-version` is agentview's version string, not a commit. Until 2026-10-18 the command read `--expect-version <commit>`.
  - Its selftest: `--selftest` (103 checks; 95 before the owner's session's reading). Unchanged at the revision for R1-R6 and at the revision for the final rules, and its selftest rerun at both (103 passed). It was not edited (the test file pins its sha256).
- **The simulation:** `…\avmin-calib-pred\final-B\basis\calib_mc.py`, sha256 `e5c6eb97b0a591d52667858bd5223a6c239ece1c577c09a54deccc892221634c` (the revision for the final rules, 2026-10-18: the inputs `final`, now the default, with `U_CR_F`, `S_CR`, `P_NF_F`, `A_ACC` and `ACC_BACK`; `trace_acc`; `_read_r`'s `s_cr`, `s_cr_gb` and `s_chg`, which draw exactly as before when unset; the final rules' sensitivity runs (`final_runs`), paired lines and selftests; every other option draws as before; a copy of the earlier version in `final-B\superseded\calib_mc-bfc043c0.py`).
  - The review of the revision for R1-R6 (2026-10-18): `bfc043c04a5d5a41a80e57a70eb24c2f205e3a6fc0fb463ffb990ef11c3806de` (three sensitivity runs of the reading and their inputs in `_read_r`, unset by default; two comments; new selftest checks; no input changes).
  - The revision for R1-R6 (2026-10-18, later): `6d776e1f38c3b68ccea3ba3853c7bbe9baf5b10c627808eeb7c79f56c0e29abc` (the inputs `reading`, now the default, its sensitivity runs, `_read_r`, the paired lines and their selftests; every other option draws as before; a copy in `final-B\superseded\calib_mc-6d776e1f.py`).
  - Earlier versions: the review of 2026-10-18 `7227d426e81b947ccd72e86f5d8a1d8f50b70c53e7cac328f5995a5145b0b6bc` (two comments changed against `7d2a2de5…`, on `F_UNTOUCHED` and on `P_GP`'s basis; a copy in `final-B\superseded\calib_mc-7227d426.py`).
  - Before it: the revision of 2026-10-18 `7d2a2de507fb413402896a39277a378bdb171373e7c29f0a15c9ff4de0414ca7`, which wrote the outputs below; reviewed `24021bff9af564d99e3362797aa8a6dada076d6eb043f6797f38477516cabfed`; first version `8ae21c5a…57e7abc`; the draft `acd06bf7…7122b5`.
  - **The by-kind figures** of section 6.5: `basis\calib_bykind.py`, sha256 `fbb6132ce03fb080fe6b7a19cd801d4d084a9b16057f59bbcb55263f7a90c181` since the revision for the final rules (2026-10-18: `--final`, the final rules' row, and its selftest checks; a copy of the earlier version in `final-B\superseded\calib_bykind-b03b97cf.py`). Before it: `b03b97cffc6bdfdac22871d77416e6a60fc590afbabf9f5d0e60eae404e19fc0` since the revision for R1-R6 (unchanged at its review). It was new at the review of 2026-10-18 as `a081a7bd64e532b050680089b5fd91b56bd264690871c08b7120fdf35d5719a9`. Standard library only; it runs no simulation. It reads the category means of an output's first block and multiplies them by the closed-form chance of not being cleared, from `calib_mc.py`'s inputs, over the shared trace shift. Its output, `python -I calib_bykind.py`, is `basis\calib_bykind.out.txt` (sha256 `fdfa40b990bc3e62e7a423886ac932a47e53b71884dede69e6097c6026fbf4c5`, CRLF). Given `calib_mc.out.txt` it prints the same two rows.
    - **At the revision for R1-R6** it is sha256 `b03b97cffc6bdfdac22871d77416e6a60fc590afbabf9f5d0e60eae404e19fc0` (a copy of `a081a7bd…` in `final-B\superseded\`). It adds `--reading`, which prints a third row, the reading's (the closed form in its docstring), and `--selftest`. Without `--reading` it prints what it printed before: `python -I calib_bykind.py` gives `basis\calib_bykind.out.txt` byte for byte (checked at this revision).
    - `python -I calib_bykind.py --reading calib_mc.reading.out.txt` (run from `basis\`: the path argument resolves against the current directory) gives `basis\calib_bykind.reading.out.txt` (sha256 `657f6f887ae8225dfd61d48fb4c82042b5070aa466d28f87d69b080ce87a1126`, CRLF): the reading's not-cleared count by kind, 2.566 in all, against the simulated 2.57. Unchanged at the review of the revision for R1-R6: it reads the output's first block, which the review left as it was (both runs reproduced byte for byte).
    - **At the revision for the final rules** it adds `--final`, which prints a fourth row, the final rules' (the closed form in its docstring), after the other rows. Without `--final` it prints what it printed before: `calib_bykind.out.txt` and `calib_bykind.reading.out.txt` reproduced byte for byte (checked).
    - `python -I calib_bykind.py --reading --final calib_mc.final.out.txt` (run from `basis\`) gives `basis\calib_bykind.final.out.txt` (sha256 `f044e05a057746f69dcde17fd59afc7a0f6676279b2c93ea0dde982092fca301`, CRLF): the final rules' not-cleared count by kind, 1.020 in all, against the simulated 1.02.
  - **Its outputs:**
    - `basis\calib_mc.final.out.txt` (sha256 `a419cdfdee29e60faf85158eba58eca0f5b58def36121c9b4c588fd9a958c543`, new at the revision for the final rules): the final rules, the scored column;
    - `basis\calib_mc.reading.out.txt` (sha256 `dc7b8cf0c90266bf920ece9df164e19f8790398f90094499e7e150921659e7f7` since the review of the revision for R1-R6: its lines 107-109 are the three new sensitivity runs, and without them it is the revision's `d1f6432411d556de1c841c788ede17ecb2eb32298724533906df67b6b7969430` byte for byte, a copy in `final-B\superseded\`): the owner's session's reading, the scored column until the revision for the final rules (unchanged);
    - `basis\calib_mc.hybrid.out.txt` (sha256 `30e6e57808c05dd6e54327b483fc5a9888a72e7c1c8d9da5a9e4f0aeb63d6b60`): the hybrid, the scored column until the revision for R1-R6 (unchanged);
    - `basis\calib_mc.out.txt` (sha256 `064c47e1176b89fe345cfb8fd8ce49e6c5485b1a3cfb1e5303c66900bcb7637c`, unchanged): K5 as approved and K5a as proposed. Its earlier versions: first version `2640c187…a3899b63`; the draft `b9fa91d9…aedfbf3`.
  - **The final rules' output** is `python -I -B calib_mc.py --sims 40000 --sens` (the default inputs are now `final`), written on Windows (CRLF). It was run in parts of under two minutes each, at idle priority with BLAS at 1 thread: `--part main`, then `--part sens --sens-runs 0:4`, `4:8`, `8:12`, `12:16`, `16:19` and `19:22`. The parts, in order, add up to the whole (22 sensitivity runs).
  - **The reading's output** is `python -I calib_mc.py --inputs reading --sims 40000 --sens` (until the revision for the final rules the default inputs were `reading`), written on Windows (CRLF). It was run in parts of under two minutes each: `--part main`, then `--part sens --sens-runs 0:5`, `5:10`, `10:14`, `14:17` and (since the review of the revision for R1-R6, 20 runs) `17:20`. The parts, in order, add up to the whole.
  - **The hybrid output** is `python -I calib_mc.py --inputs hybrid --sims 40000 --sens` (until the revision for R1-R6 the default inputs were `hybrid`), written on Windows (CRLF).
    - It was run in parts of under two minutes each: `--part main`, then `--part sens --sens-runs 0:5`, `5:10` and `10:14`.
    - The parts, in order, add up to the whole.
  - **Checks at the revision of 2026-10-18** (with `7d2a2de5…`; the review's `7227d426…` differs in two comments only, and was run at the review for its selftest alone):
    - `--inputs v2 --part main` reproduces the first block of `calib_mc.out.txt` (82 lines) byte for byte.
    - On smaller runs the revised script prints exactly what the reviewed one printed (sha256 `24021bff…`): `--inputs v1` and `k5a` at 1,500 runs, `v2 --part main` at 1,500, and `draft --sens` and `v2 --sens` at 300.
  - **`calib_mc.out.txt`** is `python -I calib_mc.py --inputs v2 --sims 40000 --sens` followed by `--inputs k5a` (with the reviewed script, `--inputs v2` was the default), written on Windows (CRLF). It was run in parts of under two minutes each: `--part main`, then `--part sens --sens-runs 0:6`, `6:12` and `12:17`, then `--inputs k5a`. The parts, in order, add up to the whole.
  - `--inputs v1` reproduces the first version's output byte for byte (checked after the review's last edit).
  - `--inputs draft` reproduced the main block of the draft's output byte for byte (its first 79 lines; checked before that output was replaced).
  - **Checks at the revision for R1-R6** (with `6d776e1f…`; each run at idle priority, one at a time, its output compared byte for byte, CRLF included):
    - `--inputs hybrid --sims 40000 --sens`, in its four parts: the whole of `calib_mc.hybrid.out.txt`;
    - `--inputs v2 --sims 40000 --sens`, in parts (`--part main`, then `--sens-runs 0:6`, `6:12` and `12:17`), then `--inputs k5a --sims 40000`: the whole of `calib_mc.out.txt`;
    - `--inputs v1 --sims 40000`: the first version's output, `…\avmin-calib-pred\final\basis\calib_mc.out.txt` (sha256 `2640c187…a3899b63`);
    - in the reading's own output, its last two sensitivity runs (the hybrid's inputs, and the hybrid's run nearest to R1) give the hybrid's lines, field for field.
  - **Checks at the review of the revision for R1-R6** (with `bfc043c0…`; each run at idle priority, one at a time, compared byte for byte, CRLF included):
    - the reading's six parts: `calib_mc.reading.out.txt` as above, the revision's output with the three new lines inserted (lines 107-109) and nothing else changed;
    - `--inputs hybrid`, in its four parts: the whole of `calib_mc.hybrid.out.txt`;
    - `--inputs v2`, in its four parts, then `--inputs k5a`: the whole of `calib_mc.out.txt`;
    - `--inputs v1`: the first version's output (`2640c187…a3899b63`);
    - `calib_bykind.py`, with and without `--reading`: `calib_bykind.reading.out.txt` and `calib_bykind.out.txt`.
  - **Checks at the revision for the final rules** (with `e5c6eb97…` and `fbb6132c…`, the final scripts; Python `-I -B`, each run at idle priority with BLAS at 1 thread, one at a time, in parts of under two minutes; compared byte for byte, CRLF included):
    - `--inputs reading`, in its six parts: the whole of `calib_mc.reading.out.txt`;
    - `--inputs hybrid`, in its four parts: the whole of `calib_mc.hybrid.out.txt`;
    - `--inputs v2`, in its four parts, then `--inputs k5a`: the whole of `calib_mc.out.txt`;
    - `--inputs v1`: the first version's output, `…\avmin-calib-pred\final\basis\calib_mc.out.txt` (`2640c187…a3899b63`);
    - the final rules' seven parts, run again after the scripts' last edit: the whole of `calib_mc.final.out.txt`. Its last sensitivity run (the reading's inputs) gives the reading's line, field for field;
    - `calib_bykind.py` without options, with `--reading calib_mc.reading.out.txt`, and with `--reading --final calib_mc.final.out.txt`: `calib_bykind.out.txt`, `calib_bykind.reading.out.txt` and `calib_bykind.final.out.txt`. Given `calib_mc.out.txt` it prints the same two rows as `calib_bykind.out.txt`.
    - No `__pycache__` was left in `final-B` or `final-B\basis` (checked).
  - Its selftest: `--selftest` (passes at the revision for R1-R6, with the reading's checks, and at the revision for the final rules, with the final rules' checks).
- **The tools the rules name:**
  - at a50ba13: `C:\Users\raimo\world-model\_work\avmin-h3b\research\avmin_calibrate.py` (sha256 `723eff8a…0fd49`), `research\avmin_tfit_rule.py` (`86c0cd7a…94ca1`) and `research\avmin_regrade.py` (`4eb0eaae…d5567`);
  - at 9dca24f, 8359d83 and 837353a (the same files at all three): `avmin_calibrate.py` `80264fad111e14038b260f497698ecd909ed2c781de969ba68e39a814c475771` (calibration.json gains the `graded_*` fields), `avmin_tfit_rule.py` `86c0cd7a95a0d5c968a088bc48bd5cbcbad7b343cb0bbe537a9b69f3ed394ca1` (unchanged), and `avmin_regrade.py` `2b6ce8367410276612d8f87bdba79830787920a923e2bf26511528b8be5ffbd7` (it grades the record's `graded_world`, its `misses` name the world, and its flags read `continued_fits`);
  - **the diagnostics' runner at 46a5e82** (46a5e823059ed0756a20a97b8dfcf3aa588406d1, the branch head at the revision for the final rules, 2026-10-18; pushed): `research\avmin_diagnostics.py` `b3df42dcb0bff5be1a5b77fc7bfc40f5d63cb6ba1987e0e426a9224549203ddf` (the final review, afea064, and STALL_RULE, 46a5e82) and `tests\test_avmin_diagnostics.py` `95f309248f5bdd63b96a43ba61bcf1a48b8f191c98335108397a8eb9d688660f` (70 passed with the reader `d0165a4f…`). Both checked against the working tree and `git show 46a5e82:<path>`. `avmin_calibrate.py`, `avmin_tfit_rule.py` and `avmin_regrade.py` did not change since 60315e8 (`git diff --stat`). agentview_hash unchanged;
  - **the diagnostics' runner at 60315e8** (60315e83cfdf63b03e2df6c5957109122b33e9f5, the branch head at the review of the revision for R1-R6, 2026-10-18; not pushed): `research\avmin_diagnostics.py` `395246cf97768a411bed8f14daef0f1b4c125bd993e2696cf72be474f66f0531` (departure 5's docstring only since fb814f2) and `tests\test_avmin_diagnostics.py` `290e8ca4892fb10a2582f36d8e2f035c6c725a367b3a6a6e32b0b519852a3506` (unchanged; 65 passed with the reader `d0165a4f…`); agentview_hash unchanged;
  - **the diagnostics' runner at fb814f2** (fb814f276bd2850a98170bd449c4bebf0848d889, the branch head at the review of the build of R1-R4, 2026-10-18; not pushed): `research\avmin_diagnostics.py` `982367ba39615c4ea30276543b5dbc6e5b4430520830aab2a490b6022b37e4c2` and `tests\test_avmin_diagnostics.py` `290e8ca4892fb10a2582f36d8e2f035c6c725a367b3a6a6e32b0b519852a3506`. It changes only those two files since d76cec5 (section 1.1, "The review of the build of R1-R4"); agentview_hash unchanged. Unchanged at the revision for R1-R6 (the branch head, working tree clean; its test file rerun there, 65 passed, with the reader `d0165a4f…`).
  - **the diagnostics' runner at d76cec5** (d76cec55f28286ce75ccfaca25fa75ab26969e4d, the branch head at the revision for the owner's session's reading, 2026-10-18; not pushed): `research\avmin_diagnostics.py` `1429191134d2e40072b61291574a1cb5d5995a3a9d96f88280395f65b5f1c3df` and `tests\test_avmin_diagnostics.py` `f73baed9056090f32f788476af6a36e13d865ce865433cb195ccd987970c0ff7`. It changes only those two files since ca5d785 (R1-R4); agentview_hash unchanged;
  - **the diagnostics' runner at ca5d785** (ca5d7856fb0e5f46f8c45556e147022d72ecee78, the branch head at the review of 2026-10-18; not pushed): `research\avmin_diagnostics.py` `c969c5f9279ed7a2c919419da61a3ecf420453cf006edd024415676222b2b021` and `tests\test_avmin_diagnostics.py` `4d549e3899f606130e50f297788ce16c6913ac20b5bdf5d37ca4265e32a63947`. It changes only those two files since 69bab8b; agentview_hash unchanged;
  - **the diagnostics' runner at 69bab8b** (69bab8b53c9f87888309ab78e4ee8bbf516762d9, the branch head at the revision of 2026-10-18; not pushed): `research\avmin_diagnostics.py` `bd0dc58dfcec826a16e16444f67cf316cdb5c663f8e28fc50059fa26ecb9f47b` and `tests\test_avmin_diagnostics.py` `c28e3cc37b02649bda99a1869b182208852d31bda1b17606f0d018dcf351832b`. At 229a6b0: `10063243631bc4aa89d08102fd16fe1bc3bd09ddb43b33402c18d8d66edd36c3` and `4257446f53cac4e337bec203ed103217dcc19f2a54a93ea0ccaaba51557f32e4`. `avmin_calibrate.py`, `avmin_tfit_rule.py` and `avmin_regrade.py` are the same files at 69bab8b as at 8359d83 (their sha256 values above). Nothing under `agentview/` or `opsim/` changed since 8359d83: agentview_hash `24a30bce4ebcd6affc9e365a414b2b75eb553d023605629aac46e2a1bdc355db`;
  - the diagnostics' runner at 837353a: `research\avmin_diagnostics.py` `50d64c4986726d0afc5645217505cf0769a8fece03db8ec9a48019c4045780aa` and `tests\test_avmin_diagnostics.py` `ea060cd14c83f526e2a0d69c822baa6d64f96868f3e945d878532071e5443602`;
  - the calibration commit's copies are recorded at the run.
- **Sources:** `C:\Users\raimo\world-model\reports\opsbench\paper\H3B-WORKPLAN-2026-10-16.md`; the A6 note, now merged at `C:\Users\raimo\world-model\reports\opsbench\pilots\RESULTS-AVMIN-H3B-A6-2026-10-17.md` (until the revision for the final rules this file cited the worktree `C:\Users\raimo\world-model\_work\avmin-a6-note\`, which no longer exists), and, for its section 10.1, `C:\Users\raimo\world-model\_work\avmin-calib-pred\opsbench\pilots\RESULTS-AVMIN-H3B-A6-2026-10-17.md` (committed as 15d1fa7 on the worldparts-research branch `claude/avmin-h3b-calibration-predictions`, as relayed); the three smoke records of section 2.2; `C:\Users\raimo\world-model\_work\avmin-h3b\AVMIN.md`; `C:\Users\raimo\world-model\reports\opsbench\pilots\PREDICTIONS-AVMIN-FRESH2-2026-10-10.md`; `C:\Users\raimo\world-model\reports\opsbench\pilots\RESULTS-AVMIN-FRESH2-2026-10-10.md`; `C:\Users\raimo\world-model\reports\opsbench\pilots\predictions-avmin-fresh-2026-10-08\classify_rejects.py`. For R6: `C:\Users\raimo\world-model\reports\opsbench\paper\AMENDMENTS-H3A.md` (amendment 1).

---

## Correction note, 2026-10-20 (OWNER-22 and OWNER-23, approved 2026-10-19)

This note is written after the run (section 7, item 11). No earlier line of this file is edited: the file was pushed before the run (section 2.6). Before this note its sha256 was `c516f34f0c6cc885c186bac6e4c3c0cf74e915fd2808706efa0758609d37bb5f`. The owner approved both corrections on 2026-10-19 (evening), as OWNER-22 and OWNER-23 of PREREG-H3B. `opsbench/paper/h3b/AVMIN-H3B-FROZEN.md` (section 8, points 1-2) found them. Neither changes a value that ran, a record, a decision or a score.

1. **Section 3.3, row 9 (F2's scope): the row's wording differs from the code** (OWNER-22).
   - **The row reads:** "(a) as build 3: F2 acts on the passing singles outside stage B's screen only; (b) made: a protected single's boundary refit only when it ends within ln 10 + S; (c) no: a protected single that stays far does not enter the full pass".
   - **What the code does.** Part (b) is wrong. At 46a5e82 the class stage makes a protected single's boundary refit whatever its distance from the best:
     - `agentview/decide/pipeline.py`, line 424, passes `keep = search.passing_kept()`. Those are the passing singles that lay outside stage B's screen (`agentview/fit/search.py`, lines 954-957).
     - `agentview/fit/classes.py`, `boundary_refits`, lines 276-279, puts into its pool every class within ln 10 + S of the best, and also every world in `keep`: `(c.chi2 <= lim or id(c.hyd) in keep_ids)`.
     - `F2_RULE` (`search.py`) says the same: "The class stage gives it its boundary refit whatever its distance from the best."
     - Row 8 of this file's table also says so ("a boundary refit whatever the distance").
     - Parts (a) and (c) agree with the code.
   - **H3b uses the code's value,** which is what ran. On the calibration it acted on one record: k13576's `passing_singles.boundary_refits` lists 10 such refits, of protected singles outside ln 10 + S. The results note gives this in section 10, 2026-10-20.
2. **Section 3.3, row 18 (R3m, 2·tol disjointness): "Reported only" is wrong** (OWNER-23). PREREG-H3B and the frozen record call this row 20, AVMIN.md section 19's order.
   - **R3m is not built, and no record carries it.**
     - "R3m" occurs in none of the calibration's 30 records, its `calibration.json`, its `results.jsonl` or the regrade at T_fit 1.25.
     - AVMIN.md section 17i lists it under "Not built" ("R3m (still not built)").
     - `agentview/decide/grade.py` defines `disjoint` (line 66), and nothing in agentview calls it.
   - **H3b reads the row as "not built; not a reject reason."** Nothing that ran changes.
