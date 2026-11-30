# H3b: tools, designs, predictions and analyses. Pre-registration (frozen 2026-10-25)

**Status.** Frozen on Sun 2026-10-25 by the freeze commit that adds `paper/h3b/FREEZE-H3B.sha256` (2.2). Drafted from 2026-10-19 by H3b builder agents from the skeleton (`PREREG-H3B-skeleton.md`, 2026-10-17), and checked by the critics and checkers of 2026-10-22 to 2026-10-25 (Review log). The owner's decisions are in section 16 and in the open markers, each with its date; those of freeze day were given on the owner's word of 2026-10-25, 01:08Z. Where the text says "this draft", it means this record. After the freeze commit, anything changed goes into a dated amendment, never into an edit of this record.

**What H3b is.** The second Path 1 freeze. It is chained to H3a:
- H3a hash `821395d6327abd304619ae0967521cdc624e57f43627da45a1b81d8f2b521f15` (the SHA-256 of `paper/h3a/FREEZE-H3A.sha256`);
- H3a's freeze commit 57c1547, merged as c54522a (research PR #104).

H3b fixes the ten items that H3a section 1.2 leaves to it. Its v1 scope is the one the owner approved on 2026-10-19 (`REPLAN-2026-10-19.md`): M8, the generator-space baseline (E2f), E2's third dose, E4 draws 61-100 and E3 W at 0bc65c2 move to stage 2, and there is no more AV-min engineering. **There is no stage 2.** On 2026-10-21/22 the owner decided that v1 is the only report, with no v2 (REPLAN, 999dacf line 191). So every item placed in stage 2, and the E3 extension, is dropped and named as a limit of v1 (1.2; §17).

**Read for this record:**
- `PREREG-H3A.md` (read as a copy with every line that quotes a closed name withheld) and `AMENDMENTS-H3A.md`;
- `H3B-WORKPLAN-2026-10-16.md` (sections 1-4, every OD, section 9), `REPLAN-2026-10-19.md`, `STUDY-PLAN-2026-10-07.md`, `PLAN-MID-NOVEMBER-2026-10-09.md` (sections 1.5 and 3, weeks 2-3);
- `paper/h3b/`: `LABELLER-H3B-FROZEN.md`, `E2-DOSE-ZONES.md`, `SESSIONS.md`, and the docstrings of `klists_h3b.py`, `xweights.py`, `margin_curves.py`, `e2_zones.py`;
- the research branches `claude/h3b-analysis` (82ddde8) and `claude/h3b-avmin-record` (4b5b3f0, 0fcd161);
- the opsbench branch `claude/h3b-wrappers` at bc00aa1 (the docstrings of its six files);
- `../pilots/PREDICTIONS-AVMIN-H3B-CALIBRATION-2026-10-17.md` (sections 1, 1.1, 4.6), `RESULTS-AVMIN-H3B-A8-2026-10-19.md`, `RESULTS-AVMIN-H3B-A6B-2026-10-18.md` (its summary), `LABELLER-DOCONLY-PREDICTIONS-2026-10-15.md` (sections 1-11, for the style of section 10);
- `VALIDITY-FRAMEWORK.md` section 4; `../external/reasoning-gym-tsumego/` (`PROTOCOL.md` sections 7 and 13, `RESULTS-CONFIRM-2026-10-19.md`, and one private file of that folder, by search).

**Style.** As PREREG-H3A: plain, numbered, and every rule checkable. The owner's rule for lines applies: every line comes from a document or a cited standard, and no line moves after an output exists. Predictions follow the documented-only cells' style (`../pilots/LABELLER-DOCONLY-PREDICTIONS-2026-10-15.md`, c9cb216).

**Markers.** Two kinds, each with a number:
- `[TODO-n: what; who; when]` is a placeholder. Someone must fill it before the freeze, or at the time named.
- `[OWNER-n, approved 2026-10-19: …]` is an owner answer. **The owner approved all 26 on 2026-10-19 (evening), as recommended**, with OWNER-17 as revised that evening: E2 before E4. **OWNER-27 to OWNER-32 were approved on 2026-10-22, as recommended** (the freeze plan's decisions D1 to D6, `FREEZE-PLAN-H3B-2026-10-22.md` section 3). **OWNER-33, the start of H3a's full gate (TODO-33), was approved by the owner on 2026-10-22.**
- **"REPLAN, 999dacf line 191"** is the dated line of `REPLAN-2026-10-19.md` at research main 999dacf (PR #139), "Recorded 2026-10-22: no stage 2". A marker made moot by it is deleted, and one sentence stands in its place: "Not run in H3b. By the owner's decision of 2026-10-21/22 (REPLAN, 999dacf line 191), v1 is the only report: there is no v2 and no stage 2. [Item] is dropped and named as a limit of v1."

---

## Open markers

### TODO markers

| # | What | Who | When |
|---|---|---|---|
| TODO-1 | **Done 2026-10-25:** the manifest has 68 lines (2.2 item 6). The H3b hash and the freeze commit go into the public entry and the H3b run log; this record, which the manifest lists, cannot hold them | owner's session | done |
| TODO-2 | The PR's opening time, T_R′ and R′: in the public entry and the H3b run log (4.2 item 5). They exist only after the freeze commit | owner's session | after the freeze commit, Sun Oct 25 |
| TODO-3 | **Recorded 2026-10-22, except the captures** (3.1): H3a's R, T_R, both beacon files and the six list-file digests (work plan C1), from the run operator's handover of 2026-10-22, read from its run log at e373806 (that commit as the run operator reported to the owner, who passed it on, 2026-10-22; the handover's files carry their own commits, b479dbe and df0322d). The owner's session checked both beacon files' SHA-256. **Done 2026-10-25:** each capture's URL and 14-digit stamp, and the run log's own SHA-256 for its manifest line (2.3), handed over by the run operator on 2026-10-25, as read from its run log (3.1 item 5) | owner's session, from the operator's handover [OWNER-32] | done |
| TODO-4 | **Done 2026-10-22, final** (3.2; 11.3 item 4): the sealed runs have ended. No interim manifest was made; the final manifest is `MANIFEST-H3A-20261021T172755Z.sha256` (SHA-256 `ebacacd5…9d49`, 2026-10-21T17:33:20Z); 0 pending and 0 failed in each block, no failure classes; the runner has ended. From the run operator's handover of 2026-10-22, read from its run log at e373806 (that commit as the run operator reported to the owner, who passed it on, 2026-10-22; 3.1) | owner's session, from the operator's handover [OWNER-32] | done |
| TODO-5 | The transcript scan's hit counts and the examination of each hit (work plan C3). The interim scan of 2026-10-22 is done and examined (3.3 item 5). **Done 2026-10-25:** the final scan on the snapshot (3.3 item 6): `snapshot-20261025T012128Z` (167 transcripts), scanned at 01:25:11Z; 907 hits, all 398 interim hits found again and 509 new; real access 0; 23 hits on 9 lines re-read text examined on 2026-10-22 and are clean on the owner's ruling of 2026-10-25T03:02Z. Each new hit was examined; none changes a rule | run operator scans; owner's session records | done |
| TODO-6 | **Done 2026-10-25:** the folder-name scan of 3.4. None in 12500-12999; in 13500-13999, 30 k, all within the calibration's k13502-13576 (k13504 to k13576); none at or above 13577 | owner's session | done |
| TODO-7 | The named O21 replacements (E3d): the walk of H3a amendment 2 (items 2.1-2.6) and its two files, `REPLACEMENTS-E3.json` and `SUBSAMPLE-EXT.json`, handed to the run operator, who builds the jobs file `JOBS-H3A-REPL.json` from them (3.7). The walk's values go into amendment 2's addendum dated Sat Oct 24 (TODO-31) | owner's session: the subsample and its drops from scope batch 0's plant fields (`SCOPE-H3A.jsonl`) in the operator's handover [OWNER-32], and the walk from the latest scope file. After each scope batch I that amendment 2 allows, the run operator builds a new file, `SCOPE-H3A-REPL-b<II>.jsonl` (the plant fields of batches 00 to II), and hands it over before the walk. The latest is the one with the highest II (`SCOPE-H3A-REPL-b02.jsonl` after batches 1 and 2), or `SCOPE-H3A.jsonl` if none was made. Amendment 2 fixes the jobs files of batches 1 to 6 (`SCOPE-JOBS-01.json` to `SCOPE-JOBS-06.json`), so no batch up to 6 needs an addendum (3.7). **Inputs in, 2026-10-23:** after amendment 2's merge, the run operator scoped batches 1 and 2 and handed over `SCOPE-H3A-REPL-b01.jsonl` (SHA-256 `f30116b3…ff76`, 120 records; commit bbdbcf9 on `claude/h3a-run`) and `SCOPE-H3A-REPL-b02.jsonl` (`59c7bea9…c382`, 180 records; commit cf649a3), with a note (`SCOPE-SHA256-20261023.txt`) that 2.5's checks passed. So the latest scope file is `SCOPE-H3A-REPL-b02.jsonl`. The owner's session checked them mechanically, printing no line and no k. Both hashes match the note. The line counts are 120 and 180. Each file keeps `SCOPE-H3A.jsonl`'s lines, and b02 keeps b01's. Every record parses and is in cell F3/G-ind with status ok, sorted by k with no k repeated. Each file's k are exactly the first 120 or 180 of the E3-sub order (`E3-SUB-ORDER-H3A.json`, `55b0ef08…3378`). So the walk has 154 k after the last subsample k, against n = 14. **The walk script is ready, 2026-10-23:** `opsbench/paper/h3b/walk_e3.py` (research PR #143, `claude/h3b-walk` at 4f2ca1a, merged into research main as d3f7970 on 2026-10-23T14:30:26Z; SHA-256 `3dc6049a…f4d6`). It does amendment 2's items 2.1-2.6 and pre-checks what the run operator checks in 2.7. It writes the walk's two files and the table for the addendum (`WALK-E3.json`, `WALK-E3.md`), and refuses to leave partial outputs. It was written and tested on synthetic fixtures (92 checks), reviewed for the spec, the code and bytes, and safety, fixed, and checked again (workflow `wf_ae7c4057-a93`). Its preflight on the real hand-over files (no walk, nothing written, counts only) passed on 2026-10-23. All inputs and the writer's six files have their SHA-256. H3a's `subsample_record` re-derives the subsample byte for byte, with the last subsample k at position 25. The kept types equal `KEPT`, and n = 14 with the type counts of 3.7. Saturday's run is `walk_e3.py run --kept <type> --kept <type> --out <new folder>`, after TODO-8. **Done 2026-10-24, 13:25:52Z** (the owner's session, on the owner's word, after TODO-8): `walk_e3.py run` (research main, sha256 `3dc6049a…f4d6`), exit 0. It walked positions 26-90 of the E3-sub order (65 k) on `SCOPE-H3A-REPL-b02.jsonl`. It took 14 of n = 14 and skipped 21 unsupported and 30 of a type not kept (0 no clean draw). The writer's checks refused nothing, and all nine 2.7 pre-checks hold. The 14 replacements are 2 double-fault stations (j3), 5 single-fault stations (j0), 1 j2 train and 6 j6 trains: 4 from batch 0 and 10 from batch 1, so batch 2 is not needed for the walk. Outputs, in `paper/h3b/walk-e3/`: `REPLACEMENTS-E3.json` (sha256 `320626e6…89a7`), `SUBSAMPLE-EXT.json` (`5db18cf2…e031`), `WALK-E3.json` (`41c5ee81…13fa`) and `WALK-E3.md` (`260e75c7…2dd0`). The first two were placed for the run operator in `D:/worldparts-data/h3b-handoff/to-operator` on 2026-10-24 (amendment 2's "hand-over folder" is the from-operator folder beside it). The run operator: the scope batches, their scope files and the jobs file | done, Sat Oct 24 |
| TODO-8 | **Done 2026-10-24 (about 13:24Z):** the precondition's final check (`--final`) confirms the kept types, "station, every pump on a drive" and "DOL train, valve_flow" (6.6 item 7) | owner's session | Sat Oct 24, 12:00Z |
| TODO-9 | **Done 2026-10-22, except one question.** The jobs builder, counter and run loop are merged (opsbench PRs #29 and #30, master e416f1a; 15.1), and 11.1 holds the order and cost table that `h3b_stage1.py plan` printed. **Settled 2026-10-25** (the owner's word of 2026-10-25, 01:08Z): the table counts as 15.6's timing check on development k (as H3a 10.9) | owner's session | done |
| TODO-10 | **Checked 2026-10-22, and the defects fixed** (15.1): a second agent checked all 29 cells and found 13 defects (D1-D13) in 17 of them. All 13 were fixed the same day on `claude/h3b-predictions` at 15c42f9: four of the scorer's readings and six confidences changed, and no band or pin moved. **Done:** PR #122 merged into research main at 2026-10-24T23:31:52Z as 8adbd33 (head 15c42f9, the bytes checked); 10.1-10.6 point to the predictions file; S1-1 stays scored (the owner's word of 2026-10-25, 01:08Z; the predictions file, section 10 point 6) | P1 builder and the owner's session; the owner (S1-1) | done |
| TODO-11 | **Done 2026-10-22:** the E4 scope tool (E4a), `research/e4_scope.py`, merged in opsbench PR #29 and changed in PR #30; its hash is in 15.1 | builder | done |
| TODO-12 | **Done 2026-10-22:** the reported screen runner (E2d), `research/e2_screen.py`, merged in opsbench PR #29 and changed in PR #30; its hash is in 15.1, its smoke in 15.3 | builder | done |
| TODO-13 | **Done 2026-10-22: merged.** E4's draw step is `e4_scope.py draw`. E3's draws come from the manifest writer `research/e3_manifest.py`, which the run operator runs after unsealing [OWNER-27] (opsbench 5376964 on `claude/h3b-e3-manifest`, sha256 `73623c04…d85f`; 7.1 items 4-6 match it; 15.1). It is merged into opsbench master by PR #31 as 1bb1760 (2026-10-22). The merge commit's tree is 5376964's (`c1bcb58c…40c9`), so every file is byte-identical to 5376964's: the writer's sha256 is `73623c04…d85f` at both, and its test file's `99178eae…f94a` (checked with git on 2026-10-22; 15.1). H3a amendment 2 pins the writer at 1bb1760, the bytes the run operator reviewed (3.6 item 3). More tests, on `claude/e3-manifest-tests` at ed4f02b (on c13ebe0; compared with 1bb1760 it changes only the tests), are test evidence for the amendment, not a condition of it (15.1); merged into opsbench master by PR #32 as bd96ffa (2026-10-23T00:15:53Z), the test file only | owner (the merge), then the owner's session | done |
| TODO-14 | **Done 2026-10-22** [OWNER-29]: the O21 replacement screens wait for unsealing; no H3a amendment gives them their own output root. Their jobs file, `JOBS-H3A-REPL.json`, is built by the run operator with H3a's own code from the two files of H3b's walk, `REPLACEMENTS-E3.json` and `SUBSAMPLE-EXT.json` (3.7). It runs under H3a amendment 2, as the run operator requires: the amendment's rules merge on Fri Oct 23, and the jobs file's values are in its addendum dated Sat Oct 24, merged as 7b304f3 (PR #145; 3.6 item 3) | owner's session | done |
| TODO-15 | **Done 2026-10-22:** the validity-framework addendum (L7; DOCONLY-DESIGN 8, item 8) is merged into `VALIDITY-FRAMEWORK.md` (research PR #140, merged as 7a83c2c on 2026-10-22; 5.6) | owner | done |
| TODO-16 | **Done 2026-10-20** (research PR #125): the results note's section 10, the rest of item 6's statistics; no value moves | AV-min record builder | done |
| TODO-17 | Not run in H3b. By the owner's decision of 2026-10-21/22 (REPLAN, 999dacf line 191), v1 is the only report: there is no v2 and no stage 2. M8 is dropped and named as a limit of v1 [OWNER-30]. Setting `M8_FRAME` to `"off"` is part of TODO-20 | — | — |
| TODO-18 | Not run in H3b. By the owner's decision of 2026-10-21/22 (REPLAN, 999dacf line 191), v1 is the only report: there is no v2 and no stage 2. The generator-space baseline (E2f) is dropped and named as a limit of v1 [OWNER-30] | — | — |
| TODO-19 | Not run in H3b. By the owner's decision of 2026-10-21/22 (REPLAN, 999dacf line 191), v1 is the only report: there is no v2 and no stage 2. E3 W at 0bc65c2 is dropped and named as a limit of v1 [OWNER-30] | — | — |
| TODO-20 | **Done 2026-10-22** [OWNER-30]: `klists_h3b.py` sets `M8_FRAME = "off"` and its `KAT_DIGEST` is re-recorded (`c5901759…e201`); `KAT_FIXED` and the E4 and E2/M1 orders do not move. The same bytes (sha256 `e051b8ff…19e7`) on `claude/h3b-predictions` (a787442) and on this branch (d3725bb) (4.1, 15.1) | owner's session | done |
| TODO-21 | **Done 2026-10-25:** `OPSBENCH-H3B-COMMIT.txt` (committed as afb4f93) gives the stage-1 run commit, opsbench bd96ffa3c1cff1ff00f3c04ad89d1b5726400c8d, its tree `d158b54a…` and its archive hash `1f10e2d1…6a12`; stage 1 runs from the frozen worktree `_work/opsbench-h3b`, as H3a 10.3 (15.5) | owner's session | done |
| TODO-22 | **Done, except this record:** opsbench PRs #27-#32 (master bd96ffa); research PRs #119, #120, #122 (8adbd33), #140, #141, #143, #144 and #145. This record's PR #121 is merged after the freeze commit, as a merge commit, never squashed or rebased | owner | done |
| TODO-23 | The pin checks and the self-tests on the freeze commit's files (Appendix B). **Done 2026-10-25** (15.2, 15.4, Appendix B): every pin matches, and every self-test and test passes. The H3a group's hand-over copies are checked before `filelist` (2.3, 15.2) | owner's session | done |
| TODO-24 | **Text fixed 2026-10-25:** the entry (Appendix A) and the embargo scan's terms (2.4 item 4). The scan's result, the PR and the captures come after the freeze commit; they go into the public PR and the H3b run log (2.5) | owner's session | after the freeze commit, Sun Oct 25 |
| TODO-25 | The H3b run log's path and its entries (amendment 1's pauses, every digest of section 4). **Done 2026-10-25:** the run log is `paper/h3b/H3B-RUNLOG.md`. Its first entries are amendment 1's pauses (none after T_R), the values of 3.1, the walk and the final check, and the freeze-day steps; section 4's digests follow after T_R′ | owner's session | done; later entries after the freeze commit |
| TODO-26 | **The wrapper smokes are done; L9's development smoke did not run, so OWNER-31's plan stands** (15.3). The wrapper smokes ran on Oct 19, before T_R, with no pause and nothing toward amendment 1's cap. On 2026-10-22 the owner approved a development smoke of L9 with the real labeller, in place of OWNER-31's plan. It stopped before it started, on 2026-10-22: as built, `labeller_reported.py` takes only a k from a verified census k list, or, through its test switch, a dev-e2 k (14000-14999) with its outputs outside `D:/worldparts-data`, and every source root it has used lies in the census folder, whose sealed subfolders are closed. No wrapper or labeller process ran. So OWNER-31's plan (D5) stays: the first labeller job of stage 1 serves as L9's smoke, and if it fails the loop stops with exit 5. **Closed 2026-10-25** (the owner's word of 2026-10-25, 01:08Z): no development smoke before the freeze; OWNER-31's plan stands | owner (the choice) | done |
| TODO-27 | **Done 2026-10-20** (research PR #122, 60d2ced, 9530a1e and 88bcb18): `e3_analyses.py` makes Y primary on all 23 k; `e2_analysis.py` reads the reported E2 runs (its `collect` step), writes `draw_types` and reads AV-min on valve_flow trains, fixed trains apart; E3 W and E4 read AV-min at T_fit 1.25 from the regrade lines; E2's diff baseline is analysed | analysis builders | done |
| TODO-28 | **Done 2026-10-24:** the critic confirmed the gap, and OWNER-28's change was built on 2026-10-22: E4's reported row "AV-min's world" in `outcomes.py` and `e4_analysis.py` (`claude/h3b-predictions` at a787442; 5.3, 8.4); the labeller and the primary Y are unchanged. Research PR #122 merged at 2026-10-24T23:31:52Z as 8adbd33 (head 15c42f9), after OWNER-28's date of Sat Oct 24, 18:00Z. On the owner's word of 2026-10-25, 01:08Z the row "AV-min's world" stands and the fallback is not taken (§17 item 22). The row reads the main label; `parsimony_pairs` is not adopted | owner | done |
| TODO-29 | Which other protocols H3b cites by hash (the tsumego audit) and under which neutral labels. **Done 2026-10-25** (2.3, 14.3): `external-audit/PROTOCOL.md` and `external-audit/RESULTS-CONFIRM.md` (the tsumego audit's protocol and confirmatory results, with section 13's embargo note), and `pilots/LABELLER-DOCONLY-PREDICTIONS-2026-10-15.md` | owner's session | done |
| TODO-30 | Not run in H3b. By the owner's decision of 2026-10-21/22 (REPLAN, 999dacf line 191), v1 is the only report: there is no v2 and no stage 2. The E3 extension, and with it the v2 cut-off, is dropped and named as a limit of v1 [OWNER-30] | — | — |
| TODO-31 | **H3a amendment 2 is merged** (its rules; the values of its item 2.9 are in its addendum dated Sat Oct 24, merged as 7b304f3; 3.6 item 3): merged into research main on 2026-10-23T04:41:14Z as 2ff4dc1 (PR #141; its branch head f90afdd; the merged file has the same SHA-256), `AMENDMENTS-H3A.md` sha256 `c3c832d5…26c4`. It was first drafted at 55ec0cd; the run operator checked the draft at 6261120 against H3a on 2026-10-22; it was revised to that review at 4bcb1cb; 3efb189 moved its writer to a docstring change, c13ebe0, and 3953362 pins the writer at 1bb1760 again; the run operator checked it a second time at 762ef70, and e2dff36 revises it to that check; 55b8da4 adds the result of the real-file load check (C4) to its item 1.1 and clarifies five points of the text (the manifest path in the sealed folder's verify line (its item 2.8), the hand-over exception to the brief's section 2, where the rule for a fixed file with the suffix -b applies, the set-aside rule of its item 4, and "batches 0 to 6" in its item 2.5); bd8f586 fixes the real-file check's wording; the run operator checked the diff from 762ef70 to bd8f586 a third time, and 7d7fddb revises it to that check; the run operator's fourth check, of the diff to 7d7fddb, is clean, and f90afdd records it in the amendment's last paragraph. It covers the E3 manifest writer at opsbench 1bb1760 (the code that 7.1 and 15.1 cite: its hash, reads and command line), the replacement draws' jobs file and the start of the full gate, as the owner approved on 2026-10-22, and adds its new files to H3a's reading rules (its item 4). Its item 1.1 names the writer at 1bb1760, the merge of opsbench PR #31, byte-identical to 5376964, the commit the run operator checked; it states as its own text what the writer's docstring leaves out, and cites the tests at ed4f02b as evidence only (TODO-13). **The run operator's second check** of 762ef70 (`OPERATOR-CHECK2-AMEND2-20261022.txt`, SHA-256 `520b8bd5…6f69`, 2026-10-22) finds no blocker, with every item of the first review addressed. It lists 13 points to fix before the merge (C1-C13) and 16 minor ones (m1-m16), and e2dff36 revises the text to every one of them (3.6 item 3). **The run operator's third check** of the diff from 762ef70 to bd8f586 (`OPERATOR-CHECK3-AMEND2-20261023.txt`, SHA-256 `1742e70f…b8ba`, 2026-10-23) finds no blocker, with every point of the second check fixed and 0 hits in its embargo scan. It asks for two fixes before the merge (D1, the merge check, which as written would pass silently; D2, the stops and restarts of the two runners) and lists 15 minor points (e1-e15), and 7d7fddb revises the text to every one of them (3.6 item 3). Done: the real-file load check (C4), run on 2026-10-22, before the merge, with its result in the amendment's item 1.1 at bd8f586, before the run operator's third check, so that the check covers it (its counts: 3.7); the third check; the fourth check (`OPERATOR-CHECK4-AMEND2-20261023.txt`, SHA-256 `01bb39a4…25a2`, 2026-10-23: clean, so `<checked>` for the merge check is 7d7fddb), recorded at f90afdd; the merge of the rules (items 1, 2.1-2.8, 3 and 4), on Fri Oct 23 at 04:41:14Z, so that they are in force before any run they allow. **The addendum is merged:** dated Sat Oct 24, with item 2.9's values and the fourth check's wording points f6-f12 (3.7 item 4); drafted at 19d45fd, revised at ce06d10 and at 07450a4 (the run operator's values of its items 2.7-2.8), and its check by the run operator recorded at 7e69434 (clean, `<checked>` = 07450a4); merged at 2026-10-24T23:24:34Z as 7b304f3 (PR #145). `AMENDMENTS-H3A.md` sha256 `8cd2cba037ae41adfbe9cfb860963ae1cc3b109c55c8d750bfcdaa5b18b63789` (89,458 bytes). The run operator's merge check (its reading g2): OK on 2026-10-25, with `<checked>` = 07450a4 and the merge 7b304f3. The diff is one line, the last paragraph's bracket replaced by the owner's record; the merged file equals the branch head 7e69434's, and amendment 2's bytes (2ff4dc1) are its exact prefix. No later amendment by the freeze. No scope batch up to 6 needs an addendum (a -b replacement of an admitted scope jobs file still needs its own dated addendum; amendment 2, items 2.5 and 2.8): amendment 2 fixes the jobs files of batches 1 to 6 (7.5 item 3) | owner's session; the run operator (the check, the scope batches and the jobs file); the owner (the merge) | done |
| TODO-32 | **Done 2026-10-22: approved by the owner.** OD11 is "in force by 2026-10-17 05:57 EDT (a463759)", and it is in the calibration's rules at b456c85, before the run (6.6 item 1, 16) | owner | done |
| TODO-33 | **Done 2026-10-22: approved by the owner** [OWNER-33]: H3a's full gate starts when the H3b side gives word to the run operator after unsealing, after stage-1 step S1.5, E3 W at HEAD, the jobs builder's last stage-1 step (11.3 item 2; H3a amendment 2, item 3). Item 3 of amendment 2, as revised to the run operator's checks, also says that the full gate starts only after the runner of the replacement jobs has ended, has been stopped on the owner's word, or has not been started (11.3 item 2) | owner | done |
| TODO-34 | **Done 2026-10-22** [OWNER-30]: E2 v1 fits no dose-response model; zones, counts and onset intervals stand in, for the reason in 9.7 | owner's session | done |

### OWNER markers

| # | Question | Answer (approved by the owner, 2026-10-19, evening, unless dated) |
|---|---|---|
| OWNER-1 | Which uses OD29's exclusions bind | AV-min's own measurements only (E4, E3 W, AV-min's reading in E2). Y, Z, X and E2's screen and labeller keep all five types |
| OWNER-2 | Full-gate runs in v1 | No `gate_run.py` run and no full gate on E2 or E4 draws in v1; the screen stands in; the full gate on planted doses is stage 2 (so it is dropped: there is no stage 2, 1.2) |
| OWNER-3 | What a "later change" to AV-min covers | agentview/ (families.json included), opsim/, and the harness's gold, tol and grading code |
| OWNER-4 | E4b: what the labeller gets from AV-min | AV-min's best world when an R2 rule fired, and the margin competitor, as `--stage1-also` hypotheses; gold-blind; sensor-fault worlds skipped |
| OWNER-5 | The E4 boundary rule's seven choices | As drafted in `E4-BOUNDARY-RULE-DRAFT.md` |
| OWNER-6 | OD13, D4 outline | (a) 8 pages plus an appendix, one main number per experiment |
| OWNER-7 | OD14, D7 release | (b): (a) plus opsim and the grading code `--verify` needs; generators and truth private. Fallback (a) |
| OWNER-8 | OD16, D2 | (a) close it, with the four results beside the claim |
| OWNER-9 | OD17, v1 scope | (a), as changed by the re-plan |
| OWNER-10 | OD18, E2 doses | {0.5, 1, 2} Hz; v1 runs 1 and 2 Hz (re-plan item 3) |
| OWNER-11 | OD19, E2 admission | The clean twin must pass the screen; walk the order until 6 admitted DOL trains |
| OWNER-12 | OD20, E2's stand-in for the gate | The screen alone; the fit-check proxy as a sensitivity reading |
| OWNER-13 | OD21, the labeller-free paired test | Withdrawn |
| OWNER-14 | OD22, gold tolerance | The 10-12 rule |
| OWNER-15 | OD23, boundary cases | Raw rate primary; relabelled rate removes interior-Y rejections only; boundary cases a third row, never pooled |
| OWNER-16 | OD24, Z in the Y-and-Z count | Z is the screen; full-gate verdicts beside it |
| OWNER-17 | OD26, stage-1 order | E3 Y, E2 at 2 doses, E4 1-60, E3 W at HEAD (the work plan's order with the re-plan's moves, and E2 before E4 so that the headline cell, E2-1, is known earlier) |
| OWNER-18 | OD27, slip rule | Move the cut-off to Nov 9 11:00Z if fewer than 60 E4 items or fewer than 2 E2 doses are finished |
| OWNER-19 | OD28, stage-2 E3 extension | **Superseded** by OWNER-30 (2026-10-22): no stage 2, so the extension is "none". Approved on 2026-10-19 as: a prefix of the E3-sub order, capped at 75 k |
| OWNER-20 | OD30, stage-1 workers and restart | 6 while away when persistgym pauses, otherwise 3; one restart before the first stage-1 job |
| OWNER-21 | OD31, entry and PR time | OK the entry once the freeze commit is in |
| OWNER-22 | F2's scope, section 19 row 9 | A dated correction note in the calibration's predictions file; H3b uses the code's value |
| OWNER-23 | R3m, section 19 row 20 | "Not built; not a reject reason" |
| OWNER-24 | Which gate run gives a regrade its tol | The full run, named with `--gate-run`, with `--no-gate-lookup` |
| OWNER-25 | "R2b-only" | A REJECT whose only reason is R2b |
| OWNER-26 | Who does H3b's round and freeze steps | The owner's session (critic point 5) |
| OWNER-27 | Where E3's reported draws come from (TODO-13; freeze plan D1) | 2026-10-22: option (b). The jobs builder stays as it is, and E3 Y starts after the run operator's unsealing (H3a 7.7). A small manifest writer, which the operator runs after unsealing, writes the `h3b-e3-draws/1` manifest; it replaces a draw step built to run before unsealing. Not taken: (a), a new E3 draw command before unsealing |
| OWNER-28 | Y on E4 when only AV-min's world makes a draw non-identifiable (TODO-28; D2) | 2026-10-22: if the critic confirms the gap, a separate reported row, "AV-min's world", read from the main reading's label. The primary Y stays as registered. If the change cannot be merged by Sat Oct 24, 18:00Z, the current reading stays and the justified count is stated as a lower bound. The change merged at 2026-10-24T23:31:52Z, after this date; on the owner's word of 2026-10-25, 01:08Z the row stands (TODO-28; §17 item 22) |
| OWNER-29 | When the O21 replacements' census X and screens run (TODO-14; D3) | 2026-10-22: (a), after unsealing (H3a 7.7); no H3a amendment. If they are not finished at the cut-off, W reports only the kept-type draws of the original 23. Not taken: (b), an H3a amendment with their own output root |
| OWNER-30 | The drops (D4) | 2026-10-22: confirmed. M8 is off (TODO-17; `M8_FRAME = "off"` in TODO-20). E2f is dropped and named in the paper's limits (TODO-18). W at 0bc65c2 is dropped (TODO-19). The E3 extension is "none", OD28's listed alternative (TODO-30; OWNER-19 superseded). v1 fits no dose-response model, with a one-line reason (TODO-34; 9.7) |
| OWNER-31 | The L9 wrapper smoke (TODO-26; D5) | 2026-10-22: the first labeller job of stage 1 serves as the smoke. If it fails, the loop stops with exit 5. Later the same day the owner approved a development smoke before the freeze, since the sealed runner had ended. That smoke could not start, because the wrapper as built takes no labeller development k and its every source root lies in the census folder (TODO-26). The owner then confirmed this plan (2026-10-22, evening). Not taken: a smoke switch, a narrowed test mode with a new source root, and a development run before the freeze |
| OWNER-32 | The route of H3a's values (TODO-3, TODO-4, TODO-7; D6) | 2026-10-22: "from the operator's handover", which the run operator writes to `D:/worldparts-data/h3b-handoff/from-operator/`. A departure from 3.1, stated in §17 |
| OWNER-33 | When H3a's full gate starts (TODO-33) | 2026-10-22 (the owner approved the recommended wording "after stage-1 step 4, by our word"; the jobs builder calls that step S1.5, and the number OWNER-33 was assigned afterwards): when the H3b side gives word to the run operator after unsealing, after stage-1 step S1.5, E3 W at HEAD. It runs H3a's own full-gate jobs file, unchanged (H3a amendment 2, item 3; 11.3 item 2) |

---

## Where the sources disagree

Found while drafting. The draft follows the latest dated owner decision; where there is none, it follows the built code and marks the point.

1. **The tsumego embargo (settled).** The owner changed it on 2026-10-19 (evening) to no item-level claim in public before **2026-11-10**, the CLadder date (research PR #118: `PROTOCOL.md` section 13's dated note). The draft now follows that (section 13).
2. **gate_run.py's guard.** The skeleton (4.4) and the work plan (A4, critic point 8) say "narrowed and hashed". As built it is hashed, not narrowed (it allows 13000-13999). **The draft states it as not narrowed, with no run in v1** (OWNER-2).
3. **How far OD29 reaches.** The calibration's predictions file (section 4.6) and the work plan (critic point 12) apply the exclusions to E2's frame too. The AV-min frozen record (6.2) reads them as binding AV-min's E2 reading only. **Settled by the owner's answer** (OWNER-1, 2026-10-19).
4. **Y's primary set in E3.** `e3_analyses.py` makes Y primary on the kept types (`PRIMARY_SET`), with all 23 k beside it. OWNER-1 keeps Y on all five types. **Done:** Y is primary on all 23 k (TODO-27, 2026-10-20).
5. **AV-min's E2 reading.** `e2_analysis.py` does not split AV-min's E2 outcomes by plant type. OWNER-1 reads them on valve_flow trains, with fixed trains apart. **Done** (TODO-27, 2026-10-20).
6. **"Later change".** The work plan (A15) leaves out `opsim/`. The AV-min record recommends adding it. The built runner (`avmin_reported.py`) already refuses any difference in the trees of agentview/, opsim/, generators/ and validation/. **Settled by the owner's answer** (OWNER-3, 2026-10-19).
7. **M8's list.** `klists_h3b.py` had `M8_FRAME = "stations"`, so it would have derived a 125-k M8 list. The re-plan takes M8 out of v1, and its frame was never decided (critic point 10). **Settled: M8 is dropped** (no stage 2; OWNER-30), and `M8_FRAME` is now `"off"` (TODO-20, done 2026-10-22).
8. **E3 W's versions.** The work plan (E3b, A14) runs W at both versions. The re-plan (item 5) moves 0bc65c2 to stage 2, and A14 is built for HEAD only. **The draft follows the re-plan.** With no stage 2, W at 0bc65c2 is dropped (OWNER-30; 7.2).
9. **E2f.** `LABELLER-H3B-FROZEN.md` lists E2f, "hashed with the labeller", among the later labeller items. The re-plan (item 2) moves E2f to the start of stage 2. **The draft follows the re-plan.** With no stage 2, E2f is dropped (OWNER-30; 9.6).
10. **Stage-1 order.** The work plan's OD26 has seven steps. The re-plan moves four of them to stage 2. **The draft follows the re-plan, with E2 moved before E4** (OWNER-17, 2026-10-19). The four are now dropped: there is no stage 2 (1.2).
11. **The precondition.** PLAN 1.5 checks it on the fresh development block on Oct 24. As run (OD11 (c)), it read the calibration draws' own outcomes on Oct 19, with the fresh block as the regression check, and a final check on Oct 24. **The draft states the run** (section 17).
12. **A14's reproduction check.** The work plan (A14) names 2 calibration draws and two 0bc65c2 renders; critic point 9 objects to the calibration use. As built, the runner's development switch takes k 13000-13121 or dev-e2 only, never a calibration k, and has no 0bc65c2 path. **The draft follows the build.**
13. **E2's dose model.** STUDY-PLAN (E2, factor B) fixes a logistic model with draw random effects. `e2_analysis.py` reports zones, counts and onset intervals, and fits no model. **Settled: no model in v1** (OWNER-30; the reason is in 9.7).
14. **F2's scope (row 9) and R3m (row 20).** The predictions file's wording of row 9 differs from the code; AVMIN.md calls R3m "reported only" but it is not built. **The draft uses the code** (OWNER-22, OWNER-23).
15. **The labeller's hypothesis input in E4.** The work plan (E4b) says `--stage1-also` reaches only the main reading. Y reads the primary reading's label (`outcomes.py`). **The critic confirmed the gap on 2026-10-22.** OWNER-28's separate row is built and merged (PR #122, 8adbd33, 2026-10-24T23:31:52Z); it reads the main label, as approved (TODO-28; 5.3, 8.4).
16. **The fresh-block rerun.** The skeleton (6.9) calls it "at the candidate commit". A6 ran at 703108f; A6b reran it at 46a5e82, the frozen commit. **The draft cites A6b** (section 6.9).

---

**Words used here.** H3a's table holds (k, cell, template, version, X, Z, screen, full gate, supported, run log, R and T_R). Added here:

| Word | Meaning |
|---|---|
| **Y** | The labeller certifies a second answer: the class before the leak step at power ≤ 0.10 is non_identifiable, and the primary reading's label at the hi bracket is interior (section 5.3) |
| **W** | AV-min rejects the draw: its decision is REJECT, graded at T_fit 1.25 (section 6) |
| **interior** | The second answer survives moving every minimum, its own world's and the true world's, by up to one grader tolerance τ (VALIDITY-FRAMEWORK 4) |
| **threshold tie** | No interior world, and the same world moved just across the deciding minimum (its twin) also fits within the margin |
| **near-threshold** | No interior world, and the twin does not fit, but the answer depends on a minimum less than τ away |
| **gold near threshold** | No interior world, and the answers overlap only when a fault of the true world, less than τ from its minimum, is moved across it |
| **undecided** | The twin could not be built, or the budget ran out |
| **boundary case** | Every label except interior, and non_identifiable(tol_dependent) (OWNER-5, choice 1). Never pooled with interior second answers |
| **twin tie** | AV-min's own label: a threshold twin, or a world clamped at a minimum, lies within the margin |
| **borderline R2m** | An R2m within `BORDER_W` 0.02 of `DET_W` 0.2; labelled and reported apart, the rule still applies |
| **band-dependent** | AV-min's outcome BAND_DEPENDENT: a rejection at the EN 50160 band that the tight-band check (±0.05 Hz, slip at print) does not confirm, or whose check is incomplete (OD1 (b)) |
| **margin-dependent** | AV-min's outcome MARGIN_DEPENDENT: the nearest other class lies between power 0.10 and ln 3 (OD2 (c)) |
| **kept types** | "station, every pump on a drive" and "DOL train, valve_flow", the two plant types the precondition kept (OD29) |
| **stage 1, stage 2** | Stage 1: reported runs from the H3b entry to the cut-off (Mon Nov 2, 11:00Z, or Nov 9 under the slip rule), reported in v1. Stage 2 was to hold later runs, reported in v2. There is no stage 2 and no v2 (REPLAN, 999dacf line 191) |
| **R′, T_R′** | H3b's drand round and the UTC time that names it (section 4) |
| **the owner's session** | The Claude Code session that drafts H3b with the owner. It is not the run operator |

---

## 0. In short

1. **The labeller** is package `d014493748e7`: labeller 1a6c72d with the narrowed guard and defects 1, 2, 4 and 5 fixed, its four JSON files byte-identical. It was pushed before any AV-min calibration output existed (OD6). Y is read in the documented setting A(a) at 0.05 Hz with print slip, before the leak step, at power ≤ 0.10. Budgets are 15 CPU-minutes for trains and 20 for stations (section 5).
2. **AV-min** is frozen at opsbench 46a5e82 (agentview_hash `24a30bce…55db`). T_fit is 1.25, calibrated on the 30 counted draws (29 with a χ²_ν); every other section 19 row is frozen as built. The precondition kept 2 of the 5 plant types (OD29). Golds use the 10-12 tolerance rule (section 6).
3. **E2:** M1 and M1b on the first 6 admitted DOL trains of H3b's E2 order, at 1 and 2 Hz (the 0.5 Hz dose is dropped: there is no stage 2). Each clean twin must pass the screen. The screen stands in for the gate; AV-min, the labeller and the diff baseline are measured. The generator-space baseline and M8 are dropped (section 9).
4. **E4:** draws 1-60 of the two kept types in H3b's E4 order, at HEAD. The labeller runs on every REJECT and the first 10 ACCEPTs. The raw rate is primary; boundary cases are a row of their own (section 8).
5. **E3 Y and W:** Y on the 46 subsample draws; W at HEAD on the kept-type subsample k and their O21 replacements; W at 0bc65c2 is dropped. Eight analyses, coded and self-tested (section 7).
6. **Predictions:** cells for the scored items only, with blind scorers pushed before the first run they score (section 10; PREDICTIONS-H3B-STAGE1.md).
7. **Stage 1:** E3 Y, E4 draws 1-60, E2 at 2 doses, E3 W at HEAD. Cut-off Mon Nov 2, 11:00Z; slip to Mon Nov 9, 11:00Z on finished-job counts only (section 11).
8. **The H3b round:** R′ and T_R′ by H3a rule 4.3; `klists_h3b.py` derives the lists with purposes `E4` and `E2` (section 4).
9. **The E3 extension:** none. There is no stage 2 (section 11.5; OWNER-30, which supersedes OWNER-19).
10. **Release:** D7 (b) (section 13; OWNER-7).

---

## 1. Scope

### 1.1 The ten items H3a 1.2 leaves to H3b

#### 1.1.1 The labeller (item 1)
- Package `d014493748e7` and its six hashes (5.1).
- The documented-only table, `labeller_documented.json` (5.6).
- The margins: power ≤ 0.10 primary, ln 3 and ln 10 as sensitivity readings (5.4).
- Families as frozen; budgets 15 and 20 CPU-minutes (5.7).
- The narrowed guard: new draws 12000-12499 only (4.4).

#### 1.1.2 AV-min (item 2)
- Thresholds: T_fit 1.25, DET_W 0.2, every other row of AVMIN.md section 19 as built (6.4).
- The frozen commit 46a5e82 and its hashes (6.5).
- The narrowed guard of the harness; `gate_run.py` not narrowed (4.4).
- The calibration: N = 30, its run and results (6.3).
- The precondition and the three excluded types (6.6).
- The gold tolerance of the 46 subsample draws and of E4 (6.7).

#### 1.1.3 The E2 design (item 3)
Operators M1 and M1b; doses; 6 admitted DOL trains with their clean twins; the diff baseline in v1; the generator-space baseline dropped (section 9).

#### 1.1.4 The E4 design (item 4)
Draws 1-60 of the kept types in v1 (draws 61-100, planned for stage 2, are dropped); the labeller on every REJECT plus 10 ACCEPTs; how boundary cases count (section 8).

#### 1.1.5 E3 Y and W (item 5)
Y on the 46 draws; W at HEAD; the eight analyses beyond and including H3a 6.4's X weights; drops by plant type and the O21 replacements (section 7).

#### 1.1.6 The predictions (item 6)
The scoring rule, cells and blind scorers (section 10).

#### 1.1.7 The stage-1 and stage-2 split (item 7)
Stage 1 only: there is no stage 2 (REPLAN, 999dacf line 191). The run order, the cut-off Mon Nov 2 11:00Z and the slip rule to Mon Nov 9 11:00Z (section 11).

#### 1.1.8 The drand round for the E4 and E2 lists (item 8)
R′ and T_R′ by H3a rule 4.3; H3a 4.5's derivation with purposes `E4` and `E2` (section 4).

#### 1.1.9 The stage-2 E3 extension (item 9)
None (11.5). Not run in H3b. By the owner's decision of 2026-10-21/22 (REPLAN, 999dacf line 191), v1 is the only report: there is no v2 and no stage 2. The E3 extension is dropped and named as a limit of v1 [OWNER-30, approved 2026-10-22: the E3 extension is "none"; OWNER-19 is superseded].

#### 1.1.10 The release decision (item 10)
D7 (section 13).

### 1.2 Dropped (no stage 2), and left to H3c

- **Dropped.** Not run in H3b. By the owner's decision of 2026-10-21/22 (REPLAN, 999dacf line 191), v1 is the only report: there is no v2 and no stage 2. Each item below was placed in stage 2 by this draft, and each is dropped and named as a limit of v1 (§17 gives each one's reason):
  - E4 draws 61-100 (re-plan item 4);
  - E2's 0.5 Hz dose (re-plan item 3);
  - E3 W at 0bc65c2 (re-plan item 5) [OWNER-30];
  - the generator-space baseline, E2f (re-plan item 2) [OWNER-30];
  - M8 (OD15 (3), taken 2026-10-17, as `AMENDMENTS-H3A.md` amendment 1 records; re-plan item 1) [OWNER-30];
  - the E3 extension (OWNER-19, superseded) [OWNER-30];
  - the stage-2 readings: the labeller's absence reading and the narrow setting (OD25), and the full gate on planted doses (OWNER-2);
  - the optional trim-transform twin (9.8).
- **H3c:** AV-min drive trains, G-epa and the F4 region check (PLAN, "Nov 2 to December").
- **Not in v1** (there is no v2): F4/M5 (OWNER-9) and LLM-SRBench. The PLAN's within-model cross-check closes as answered by DB (OWNER-9; work plan L15).
- **AV-min's next version:** the k13531 defect (6.10).

### 1.3 In neither freeze

- The Codex replication (not in v1; there is no v2).
- E7, the re-scoring of Stage 0 (no CPU, no registered rule).
- The outside gate-failure audits (re-plan item 8): each runs under its own protocol (14.3).
- The paper's text.

---

## 2. Times and the freeze record

### 2.1 Times

UTC. The owner's clock is UTC−4 until Sun Nov 1, then UTC−5.

| When (UTC) | What |
|---|---|
| Sun Oct 18, 03:18 | The labeller frozen record pushed (6a2a6be), before any AV-min calibration output (OD6; 5.9) |
| Sun Oct 18, 23:14 - Mon Oct 19, 04:15 | AV-min calibration (A8) at 46a5e82 |
| Mon Oct 19, 04:19 - 08:10 | The precondition diagnostics (A11), all before T_R |
| Mon Oct 19 | Re-plan approved; OD29; the k13531 decision; the calibration results (research PR #115) |
| Tue Oct 20, 12:00 | H3a's T_R, as amendment 1 gives it (round 33231412; 3.1). Then the scope pass and the sealed runner. From now on H3b's development runs pause it (amendment 1) |
| Tue Oct 20 - Wed Oct 21 | The section-19 addition (TODO-16, done Oct 20, PR #125). OD13, OD14, OD16 and OD17 were answered on Oct 19 (OWNER-6 to OWNER-9) |
| Thu Oct 22 | This draft complete (batch 5, OD18-OD28, and the other owner answers were given on Oct 19). One critic pass, Oct 22-23 |
| Fri Oct 23, 00:00 | H3a's checkpoint (H3a 9.6.4) |
| Fri Oct 23 | H3a amendment 2 merges with its rules (items 1, 2.1-2.8, 3 and 4), after the run operator's check (done: merged at 04:41:14Z as 2ff4dc1), so that they are in force before any run they allow, such as the scope batches 1 and 2 of its item 2.5 (TODO-31; 3.6 item 3) |
| Fri Oct 23 - Sat Oct 24, before the walk | Once amendment 2 is in force, the run operator scopes batches 1 and 2 of the E3-sub order (0-based positions 60-179) with H3a's own code, one at a time. After each batch I it builds a new scope file, `SCOPE-H3A-REPL-b<II>.jsonl` (the plant fields of batches 00 to II), so `SCOPE-H3A-REPL-b01.jsonl` and then `SCOPE-H3A-REPL-b02.jsonl`, and hands each over with its SHA-256 before the walk. A further batch gives a further such file (amendment 2, item 2.5; 3.7; TODO-7) |
| Fri Oct 23 - Sat Oct 24 | Prediction cells and scorers (TODO-10). The owner's merges (TODO-22) |
| Sat Oct 24, 12:00 | The precondition's final check (TODO-8). Then the O21 replacements' walk on the latest scope file, the `SCOPE-H3A-REPL-b<II>.jsonl` with the highest II, which is `SCOPE-H3A-REPL-b02.jsonl` unless a later batch ran (TODO-7): the owner's session hands `REPLACEMENTS-E3.json` and `SUBSAMPLE-EXT.json` to the run operator, who builds, commits and pushes `JOBS-H3A-REPL.json` (3.7). Then amendment 2's addendum, dated Sat Oct 24, gives item 2.9's values (TODO-31). OD30 |
| Sun Oct 25 | Last H3b tool call; transcript scan; freeze commit; public PR. A PR opened by 12:00 gives T_R′ Mon Oct 26, 00:00; one opened by Mon Oct 26, 00:00 (Sun 20:00 EDT) gives T_R′ Mon Oct 26, 12:00 |
| After the H3b entry is public and captured | Unsealing by H3a 7.7. Then the run operator writes the E3 draws manifest, and E3 Y may start (its k come from H3a's lists) [OWNER-27] |
| T_R′ | R′ published. Beacons, capture check, derive, verify, commit (section 4). Then E4 and E2 |
| Tue Oct 27 | Buffer |
| Wed Oct 28 | The work plan's slip date: H3b is reconsidered if not frozen |
| Mon Nov 2, 11:00 | Stage-1 cut-off |
| Mon Nov 9, 11:00 | The slip date (OWNER-18) |
| Tue Nov 10, 12:00 | Item-level CLadder material may be public (H3a O18) |
| Tue Nov 10 | Item-level tsumego material may be public (section 13; the owner's change of 2026-10-19) |
| About Tue Nov 17 | arXiv v1 |

If the freeze slips, every row after it moves with it, and T_R′ is set again by rule 4.3.

### 2.2 The freeze manifest (the "H3b hash")

1. `paper/h3b/FREEZE-H3B.sha256` is written by `h3a/seal.py filelist`, run by the owner's session, except the lines of the H3a files of 2.3 that the owner's session does not hold: H3a's run log, and the list files `KLISTS-H3A.json`, `JOBS-H3A.json`, `JOBS-H3A-FULL.json` and `PLAN-H3A.json`, which the handover gave by SHA-256 only (3.1 item 4). seal.py hashes only files it reads, so each such line is written as `<sha256>  <label>` from the value the run operator handed over (3.1 items 4 and 5), and the parts are joined in 2.3's order, the H3a group's copies before its value lines (§17 item 23). H3b agents run no seal.py subcommand.
2. One line per file, `<sha256>  <label>`, LF line ends, in a fixed order. Its own SHA-256 is the H3b hash.
3. **Its first line is the H3a hash:** the line for `paper/h3a/FREEZE-H3A.sha256`, whose SHA-256 is `821395d6…1f15`.
4. Items of the opsbench repo are hashed from `git -c core.autocrlf=false show <commit>:<path>` bytes, never from a working tree (H3a 2.2.2). Research-repo items are hashed from a checkout with autocrlf `input` or `false`, and checked against `git show <freeze commit>:<path>` after the freeze. The opsbench commit is the stage-1 run commit bd96ffa of `OPSBENCH-H3B-COMMIT.txt`: seal.py takes one commit per run, and every opsbench item listed has the same bytes there as at the commit this record cites for it (15.1; `AVMIN-H3B-FROZEN.md` 2.2-2.3).
5. The listing is never printed in public before Tue Nov 10, 12:00Z. The public entry gives only the H3b hash and the number of lines.
6. **The manifest has 68 lines.** The H3b hash and the freeze commit go into the public entry (2.4) and the H3b run log (TODO-1, done).

### 2.3 What the manifest lists

- **This record**, `paper/PREREG-H3B.md`.
- **The chain:** `paper/h3a/FREEZE-H3A.sha256` (first line) and `paper/AMENDMENTS-H3A.md`.
- **The H3b scripts and records of `paper/h3b/`:** `klists_h3b.py`, `xweights.py`, `margin_curves.py`, `e2_zones.py`, `outcomes.py`, `e2_analysis.py`, `e3_analyses.py`, `e4_analysis.py`, `E2-DOSE-ZONES.md`, `LABELLER-H3B-FROZEN.md`, `AVMIN-H3B-FROZEN.md`, the walk script `walk_e3.py` and the walk's four output files (`REPLACEMENTS-E3.json`, `SUBSAMPLE-EXT.json`, `WALK-E3.json`, `WALK-E3.md` in `walk-e3/`; TODO-7; added 2026-10-23, confirmed by the owner's word of 2026-10-25, 01:08Z), the E4 boundary rule as approved (`E4-BOUNDARY-RULE-DRAFT.md`, OWNER-5), the cells file `cells-h3b-stage1.json`, the predictions file `PREDICTIONS-H3B-STAGE1.md` (it holds every cell's basis and the scoring rules; added by the owner on 2026-10-22), the scorer `score_h3b.py`, and `OPSBENCH-H3B-COMMIT.txt`.
- **The stage-1 files of opsbench:** `research/e2_screen.py` (E2d), `research/e4_scope.py` (E4a), the jobs builder `research/h3b_stage1.py` and its run loop `research/h3b_stage1_loop.py` (S1), and the E3 draws manifest writer `research/e3_manifest.py` (OWNER-27; 7.1; TODO-13), hashed at bd96ffa, where their bytes equal their merge commits' (e416f1a; 1bb1760 for the writer; 15.1).
- **The labeller package:** its six files under `D:/worldparts-data/labeller/pkg/d014493748e7/` (5.1), with neutral labels `labeller-pkg:<file>`.
- **AV-min:** the frozen commit's files of `AVMIN-H3B-FROZEN.md` 2.3 (the eight files of its table, as `opsbench:` labels hashed at bd96ffa, where their bytes and the four AV-min trees equal 46a5e82's), and `gate_run.py` by its SHA-256 as `avmin-gate:gate_run.py`.
- **The wrappers:** the six files of 5.8, 6.8 and 9.3-9.5, hashed at bd96ffa, where their bytes equal bc00aa1's and e416f1a's (15.1).
- **The calibration:** `pilots/PREDICTIONS-AVMIN-H3B-CALIBRATION-2026-10-17.md`, `pilots/RESULTS-AVMIN-H3B-A8-2026-10-19.md` and `pilots/predictions-avmin-h3b-calibration-2026-10-17/precondition_read.py`. The final check's two outputs and the calibration's `diagnostics.jsonl` are not listed (the owner's word of 2026-10-25, 01:08Z); 6.6 item 7 cites them by hash.
- **H3a's list files and run log at the freeze,** as `h3a-lists:<name>` and `h3a-runlog:<name>` labels: the six list files of 3.1 item 4, both beacon files (3.1 item 2), and the three files that amendment 2's item 4 adds and the handover holds copies of, `SCOPE-H3A-REPL-b01.jsonl`, `SCOPE-H3A-REPL-b02.jsonl` and `E3-SUB-ORDER-H3A.json` (TODO-7). Each file with a hand-over copy (`SCOPE-H3A.jsonl`, `SUBSAMPLE-H3A.json`, both beacons and the three amendment-2 files) is hashed on that byte-identical copy. `KLISTS-H3A.json`, `JOBS-H3A.json`, `JOBS-H3A-FULL.json` and `PLAN-H3A.json` have no copy in the handover, so their lines carry the SHA-256 of 3.1's table; the run log's line carries the SHA-256 the run operator hands over (3.1 item 5; 2.2 item 1; OWNER-32). The other files amendment 2 adds (the scope jobs files, the replacement jobs file, its placeholder copy, the command file and `build_repl.py`) are fixed by their SHA-256 in amendment 2 and its addendum, which the manifest lists, so they are not listed again (the owner's word of 2026-10-25, 01:08Z). Before `filelist`, the owner's session hashes each hand-over copy and compares it with 3.1's table and TODO-7's values: seal.py hashes whatever file is at the path.
- **Cited protocols** (TODO-29, done): `external-audit/PROTOCOL.md` and `external-audit/RESULTS-CONFIRM.md` (14.3), and `pilots/LABELLER-DOCONLY-PREDICTIONS-2026-10-15.md`, at the freeze commit. The case-study and survey protocols (14.1-14.2) are in `FREEZE-H3A.sha256`, the first line.

### 2.4 The public entry and its PR

1. It goes in `worldparts/benchmarks/operations/FREEZES.md`, after the H3a entry. Appendix A has the text.
2. It gives:
   - the H3b hash and the number of manifest lines;
   - the chain: the H3a hash, the H3a capture (H3a's entry says "The capture is given in the H3b entry"), and the commit of `AMENDMENTS-H3A.md`;
   - the latest interim manifest's SHA-256 of H3a's sealed outputs (H3a's entry says it "will be listed in the H3b entry"). The sealed runs have ended and no interim manifest was made, so it is the final manifest's SHA-256 (3.2);
   - R′ and T_R′.
3. **The PR's title and description also carry the H3b hash, the chain, R′ and T_R′,** so that a capture of the PR page shows them.
4. **The embargo scan, before the PR opens.** The owner's session saves the PR title, description, branch name, every commit message and the diff, and runs `seal.py scan --mode embargo` on them. It must report no hit for "cladder" (any case) or "2312.04350" (H3a 2.3.4). It must also report no hit, by a separate search since seal.py's patterns are fixed, for "tsumego", "reasoning gym" (with a space, hyphen, underscore or none) and "srbench", any case [TODO-24, done: the owner's word of 2026-10-25, 01:08Z].

### 2.5 The web-archive captures

1. Right after the PR opens: the PR's conversation page, and the raw `FREEZES.md` at the PR's head commit. Each is checked at once with `klists_h3b.py check-public` (4.2).
2. After the merge: `FREEZES.md` on `main`.
3. Each capture's URL and 14-digit time-stamp go into the H3b run log, in its dated entry of the freeze.
4. They are made by the owner's session, with the owner's OK [OWNER-26, approved 2026-10-19: the owner's session].

### 2.6 Who does the round and the freeze steps

[OWNER-26, approved 2026-10-19: the owner's session, not an H3b agent and not the run operator (work plan critic point 5).] The owner's session:
- runs `seal.py filelist` and `seal.py scan --mode embargo`;
- opens the PR with the owner's OK, makes and checks the captures;
- after T_R′, fetches the beacon from two endpoints, derives and verifies the lists, and commits them;
- creates and removes the sealed runner's pause file for amendment 1's runs, and records the times (TODO-25).

The run operator keeps its H3a tasks only: the counts, the manifests, the transcript scan (H3a 7.6.3) and the unsealing checks (H3a 7.7). H3b agents never message it.

---

## 3. Carried over from H3a

### 3.1 List files, digests, beacons, captures and stamps

From the run operator's handover [OWNER-32, approved 2026-10-22: "from the operator's handover"]. The operator reads the values from its committed list files and run log (H3a 9.3.6, 2.4.3; work plan C1) and writes those values, with copies of the files they name and no copy of the run log, to `D:/worldparts-data/h3b-handoff/from-operator/`. The owner passes the path to the owner's session, which records each value here as "handed over by the run operator on <date>, as read from the run log at <commit>". The route first written here, the owner's session reading those files itself, is not used (§17).

**The values, from the run operator's handover of 2026-10-22, read from its run log at e373806** (TODO-3). The run log's commit, e373806, is not in the handover's files: it is as the run operator reported to the owner, who passed it on (2026-10-22). The handover's files carry their own commits (b479dbe, df0322d). Each file named here is committed on the run operator's branch at the commit given, and the handover's copies are byte-identical to those commits.

1. **R = 33231412,** drand quicknet (chain `52db9ba70e0cc0f6eaf7803dd07447a1f5477735fd3f661792ba94600c84e971`). **T_R = 2026-10-20T12:00:00Z**, and the round's time is 2026-10-20T12:00:00Z.
2. **The two beacon files** (commit b479dbe). Each fetch time is the UTC time printed right after that fetch, to the second.

| File | URL | Fetched (UTC) | SHA-256 |
|---|---|---|---|
| `H3A-BEACON-R33231412-api.json` | `https://api.drand.sh/52db9ba70e0cc0f6eaf7803dd07447a1f5477735fd3f661792ba94600c84e971/public/33231412` | 2026-10-20T12:53:37Z | `7ea1b3222288f128229adc288f75ab2d9a5bb5a1c368190157fb65be1db19f8f` |
| `H3A-BEACON-R33231412-cf.json` | `https://drand.cloudflare.com/52db9ba70e0cc0f6eaf7803dd07447a1f5477735fd3f661792ba94600c84e971/public/33231412` | 2026-10-20T12:53:37Z | `59fba15638c6b60eb565392c5bc3dccb625273e7bfa5b48f6add8174e8cac181` |

3. **Checked by the owner's session on 2026-10-22, on the handover's copies:** each file's SHA-256 equals the value above. Both files give round 33231412 with the same signature and randomness, and the randomness is the SHA-256 of the signature (the beacon checks of 4.3 item 2). The signature itself was not checked against the chain's key here.
4. **The list files' SHA-256:**

| File | Commit | SHA-256 |
|---|---|---|
| `KLISTS-H3A.json` | b479dbe | `d1c1215e49e7ad98a9706fd51e2d342b539d67699413c981a71faa17da7bb4e9`; its digest, as the handover gives it, `83adf7f2ac0e3b16bb11f81906bb6ed553343ec427e62f70a67d8d71d1eee702` |
| `SCOPE-H3A.jsonl` | df0322d | `8a0daa75b06114ac0b92361312239112c64ffcdaf92144703856ddbb47e2e826` |
| `SUBSAMPLE-H3A.json` | df0322d | `ed0d702a6a46b9b8cf04dcfbf719337a31e9784ad82e0417651151dcbdd68549` |
| `JOBS-H3A.json` | df0322d | `8f7181658e030cc01ec520ee88ba7664469b828dfc0009771b73e2904100f2ea` |
| `JOBS-H3A-FULL.json` | df0322d | `f650d4bc520fde500c29b054d121c3dcfb793624f80339ac1b95f0e9d69b6ed7` |
| `PLAN-H3A.json` | df0322d | `1f4e9ce50025f90e97a77a8d8987e296b18f44f099e948e6f728f948a2405135` |

   The handover's copy of `SCOPE-H3A.jsonl` (for TODO-7) has this SHA-256 too (checked 2026-10-22).
5. **The captures and the run log, handed over by the run operator on 2026-10-25** (TODO-3, done; OWNER-32). H3a's captures, each URL with its 14-digit stamp, as read from the run log at e62ea83e92d4cf79b703d4176ca8da91b0e223b7 (`claude/h3a-run`, pushed): the PR page `https://web.archive.org/web/20261019135421/https://github.com/raimondasl/worldparts/pull/30` (stamp 20261019135421); the raw `FREEZES.md` at the PR's head, `https://web.archive.org/web/20261019135609/https://raw.githubusercontent.com/raimondasl/worldparts/6c9eb731d670662cd2cc61d9100f6ee6d026ac4e/benchmarks/operations/FREEZES.md` (stamp 20261019135609); and the raw `FREEZES.md` on main after the merge, `https://web.archive.org/web/20261019140126/https://raw.githubusercontent.com/raimondasl/worldparts/main/benchmarks/operations/FREEZES.md` (stamp 20261019140126). The run operator reports `check-public` OK for each: public before round 33231412 (T_R 2026-10-20T12:00:00Z). The run log for its manifest line (2.2 item 1; 2.3): `opsbench/paper/h3a/H3A-RUNLOG.md` at e62ea83e92d4cf79b703d4176ca8da91b0e223b7, SHA-256 `987f2d3682249bcdd52df6d445785c11ac4722ece902430546a6dc5d180e8721` (28,811 bytes), as `git -c core.autocrlf=false show` gives it; its manifest label is `h3a-runlog:H3A-RUNLOG.md`. No copy of it was sent. No H3a list file changed or was added since the hand-over of 2026-10-24, except the run log.

### 3.2 The interim manifests

**Final: the sealed runs have ended.** From the run operator's handover of 2026-10-22, read from its run log at e373806, that commit as the run operator reported to the owner, who passed it on (TODO-4, done 2026-10-22; OWNER-32; 3.1):
- **No interim manifest was made.** The sealed runs had ended by the run operator's first daily check (2026-10-21T17:27:32Z). The latest manifest is the final one, and the only one.
- **The final manifest:** `MANIFEST-H3A-20261021T172755Z.sha256`, SHA-256 `ebacacd529c818c8c34f341439327c10e8a2fcfc15c8494c28be8c6d688b9d49`, UTC time 2026-10-21T17:33:20Z.
- **Pending (not finished), per block:** census X 0, screen 0.
- **Failed, per block:** census X 0, screen 0. Failure classes: none.
- **The runner has ended:** it was not running when the operator read the counts again, at 2026-10-22T16:55:27Z.

- **The residual-signal statement (H3a 7.4.4).** A crash that happens only in a later stage of a gate job would hint at that draw's screen verdict through the failed count. The failed counts per block above are reported for that reason. Both are 0, so they carry no such hint.
- No job is pending at the freeze, so no later manifest follows (H3a 7.5.5).

### 3.3 The transcript scan and its hits

1. The run operator runs `seal.py scan --mode sealed` on every transcript that `paper/h3b/SESSIONS.md` lists, after the last H3b tool call and before the freeze commit (H3a 7.6.3).
2. **How the counts reach this record:** the operator tells the owner; the owner's session writes them here.
3. Every hit is examined here. The known hits are listed in `SESSIONS.md`, with the reads and listings of each builder.
4. **The slice after the scan** (examining hits, the freeze commit, filelist, the PR) gets a dated entry with its own tool calls (work plan critic point 6).
5. **Interim scan (2026-10-22).**
   - **What was scanned.** The run operator froze copies of the 67 H3b transcripts in `h3b-handoff/snapshot-20261022T160624Z` (323,007,498 bytes), listed in `transcripts-snapshot-20261022T160624Z.txt` (SHA-256 `0ddadeb8f64d2ec44c234f9a374c4f928dcd451be2d107fa8fbccaeed488bd7a`), and checked each copy against the list by SHA-256 and size.
   - **The scan.** It ran `seal.py scan --mode sealed` on the copies at 2026-10-22T16:27:33Z, without opening them. It found 398 hits in 7 files:
     - runner state 286 (200 in commands, 86 in results);
     - closed folder 99 (56, 43);
     - reported census k 7 (all commands);
     - job name 6 (all results).
   - **The examination.** The owner's session examined each hit in the frozen copies, reading only short windows of text around it. An independent check re-implemented the scan on the copies, found the same 398 hits and checked 143 of them; its corrections are included. The per-hit table is kept in the private research record (`h3b/SCAN-INTERIM-EXAMINATION-ROWS-20261022.md`, SHA-256 `d326fac8ab0f3c9c9c7d56d18b91eba6b74290f2e2a93933a44b3b4d83c5cd8f`).
   - **By verdict:**
     - names in agents' rules: 52;
     - document or source text: 55;
     - names only: 227 (listings, search patterns, refusal and removal messages, and 170 uses of the development job runner on development k);
     - PAUSE-file actions: 0;
     - numbers that are not census k: 7;
     - real access: 17;
     - for the run operator's review: 40.

     Real access counts the calls that tried to open a closed folder, plus the one result that showed an H3b agent the run operator's log. At least 118 hits repeat earlier records in the same file.
   - **Real access, event 1.** On 2026-10-16, before H3a's freeze, the owner's session tested its deny rules. It created the three closed folders of H3a 7.1, each with a throwaway file. All six reads it tried were refused, and it deleted the folders 20 seconds later. Nothing sealed existed yet.
   - **Real access, event 2.** On 2026-10-21 at about 23:30 EDT, after sealed outputs existed, a provenance-audit agent printed 17 lines of the run operator's log that matched a broad search: lines 3, 5-10, 12-14, 19-21 and 23-26 (the log at commit 6772338). Only line 26 matches the scan's patterns. It gives the sealed-output manifest's name, hash and time.
     - **The run operator's check of all 17 lines.** The run operator checked them, with three independent read-only agents (2026-10-22T18:28:19Z). None gives a census X flag, a screen or gate result, or any count of these, in any wording.
     - **What the counts in them are.** They are job-progress counts, which H3a 7.3.1 allows. "Finished" is not "accepted", because every outcome ends a job with exit 0. Every failed count is 0.
     - **What else saw these lines.** The examination itself read only the end of line 25 and line 26. The audit's written results quote only line 26.
   - **For review.** These are 11 reads by the owner's session on 2026-10-16, each recorded twice, made while it drafted and froze H3a: reads of the H3a record, its draft, the operator brief, and reports quoting them.
     - **The record's rules, as the run operator set them out.** H3a 7.3 concerns the runs' outputs. The record, its draft and the brief are not run outputs. H3a 7.6.5 expects the drafting session to have read them. On 2026-10-16 no k list, jobs file or run output existed.
     - **The ruling.** Under H3a 7.6.4 the owner ruled the 11 reads clean (2026-10-22).
   - **Conclusion of the interim scan.** No hit shows an H3b session seeing a census X flag, a screen or gate result, or the sealed runner's state, or using a census k below 10000. The interim scan shows no exposure of sealed outputs to H3b.
6. **The final scan at the freeze (2026-10-25; TODO-5, done).** After the last H3b tool call (2026-10-25T01:10:16Z), the owner made the snapshot and the run operator ran `seal.py scan --mode sealed` on it, without opening the copies.
   - **The snapshot.** `h3b-handoff/snapshot-20261025T012128Z`: 167 transcripts of the owner's session (its main transcript, subagents and workflow agents), listed in `transcripts-snapshot-20261025T012128Z.txt` (SHA-256 `6ab327f9343e68ca3af880203be5f89821181489998cccfd075dc6cdba22fe51`). The run operator checked each copy against the list by SHA-256 and size.
   - **The scan.** `SCAN-FINAL-20261025T012128Z.txt` (SHA-256 `fde93e1aac81dc718022aa553592549cb0705b2d9a1292b53f019f2b92ce32fe`), run at 2026-10-25T01:25:11Z. It found 907 hits in 65 files. All 398 hits of the interim scan were found again, at the same file, line, kind and category, and 509 are new: closed folder 248 (37 in commands, 211 in results), runner state 177 (18, 159), job name 83 (all results) and reported census k 1 (a command).
   - **The examination.** The owner's session examined each new hit in the frozen copies, in the slice after the scan (item 4), reading only short windows of text around it, and an independent check re-implemented the scan over all 167 copies, found the same 907 hits and re-checked 126 rows. The per-hit table is kept in the private research record (`h3b/SCAN-FINAL-EXAMINATION-ROWS-20261025.md`, SHA-256 `309aca0e5f2ba9755e5bb46e8ad87279a1ee2efde7215cd33f435c9d0a43b2e3`).
   - **By verdict:** names in agents' rules and checks 34; document or source text 429, mostly reads of amendment 2 and the hand-over files (the standing rule of `SESSIONS.md`); names only 22; PAUSE-file actions 0; numbers that are not census k 1 (a workflow prompt restating the rule on a census k range, whose first bound matched); real access 0; for review 23.
   - **For review.** The 23 hits lie on 9 transcript lines, all results. On the owner's ruling of 2026-10-25T03:02Z (H3a 7.6.4), these 23 hits are clean. Eight lines re-read text examined on 2026-10-22: windows of the 11 pre-T_R reads, which the owner ruled clean that day, and of run-log lines 25-26, which the run operator checked that day and found to hold no outcome information. The ninth is a helper's search of 2026-10-17, before T_R, that printed lines of the operator brief, which holds no run output (already in `SESSIONS.md`).
   - **Conclusion.** No hit shows an H3b session seeing a census X flag, a screen or gate result, or the sealed runner's state, or using a census k below 10000, and no hit changes a rule.


### 3.4 Every k drawn in 12500-12999 and 13500-13999

H3a 3.3.6 asks for every k drawn in these sub-blocks, from folder names under `D:\worldparts-data\`.
- **The scan covers** `labeller\`, `avmin\` and `mutation\` (work plan C2, critic point 7).
- **Departure:** the closed folders of H3a 7.1 and their parent are not listed (H3a 7.6). This narrows H3a 3.3.6's "under D:\worldparts-data\". Under the three roots, every folder named `reported` is pruned too: the scan does not enter it.
- **Known before the scan:**
  - 12500-12999: none known. The labeller refuses this sub-block (4.4).
  - 13500-13999: the calibration's walk, 38 in-scope slots in k13502-13576, 30 counted. No k at or above 13577 was drawn (`SESSIONS.md`; results note, section 2). The diagnostics re-decided the same k.
- **The scan (2026-10-25; TODO-6, done).** The owner's session listed the folder names under the three roots, with every `reported` folder pruned, and kept every number in the two sub-blocks.
  - 12500-12999: none.
  - 13500-13999: 30 k, all within the calibration's k13502-13576 (k13504 to k13576). None at or above 13577.
  - So the folder names show no k drawn in either sub-block beyond the calibration's walk.

### 3.5 The external case study and other known results

As H3a 7.9 requires: **the CLadder results** (266 of 1,170 items robust C1, the confirmatory run of 2026-10-12) **were known when H3b was written. No H3b choice depends on them.**

Also known, and no H3b choice depends on them:
- the E5(a) survey (FINAL);
- the Reasoning Gym tsumego audit's confirmatory results of 2026-10-19 (aggregates: 24 of 100 published items, ceiling 76.4 %);
- the documented-only study (17 of 22).

### 3.6 H3a amendments

1. **Amendment 1, 2026-10-17** (OD12 (b)). The H3b development runs that may pause the sealed runner are the AV-min calibration, the baselines, the precondition diagnostics and the wrapper smokes, up to about 18 CPU-hours in all. The M8 pilot is removed. Any run over about 2 CPU-hours still needs the owner's OK. The owner's session makes each pause.
2. **The owner's reading R6, 2026-10-18** (calibration predictions file, section 1.1): the cap counts only the runs that pause the sealed runner, so only runs after T_R. The A6 rerun, the calibration and the diagnostics all ran before T_R and do not count. Nor do the wrapper smokes, which ran on Oct 19 (15.3). L9's smoke is the first labeller job of stage 1 (OWNER-31), a reported run and not a development run, so it uses none of the cap.
3. **Amendment 2, 2026-10-22 (merged on Fri Oct 23 at 04:41:14Z; item 2.9's values are in its addendum dated Sat Oct 24, merged at 23:24:34Z that day as 7b304f3, PR #145; `AMENDMENTS-H3A.md` sha256 `8cd2cba0…3789`).** Research commit 2ff4dc1 on main, the merge of PR #141, whose branch head f90afdd on `claude/h3a-amend2` has the same file (first drafted at 55ec0cd, checked by the run operator at 6261120, revised to that check at 4bcb1cb, then at 3efb189 and 3953362, checked by the run operator a second time at 762ef70 and revised to that check at e2dff36; 55b8da4 and bd8f586 add the real-file load check's result to its item 1.1; checked by the run operator a third time at bd8f586 and revised to that check at 7d7fddb; checked a fourth time at 7d7fddb, clean, with that result recorded at f90afdd), `AMENDMENTS-H3A.md` sha256 `c3c832d5bcd2c87b94e004a0bfedf807db98c6b0aab92fdc088bf99e41fa26c4` (69,394 bytes), drafted before the freeze and before unsealing, as the owner approved on 2026-10-22. It meets the run operator's two conditions of that day: a new program that opens H3a's closed folders needs a dated amendment with its command line before the operator runs it, and the replacement draws run only from a jobs file that a dated amendment fixes, committed and pushed before they run. So it fixes the E3 manifest writer's code at opsbench 1bb1760 (sha256 `73623c04…d85f`, 15.1), its command line, reads and writes (7.1 items 4-5; OWNER-27), and the rules for the replacement draws' jobs file, which the run operator builds with H3a's own code from the two files of H3b's walk, with no new output root (3.7; 7.5; OWNER-29). It also says that the full gate needs nothing new: H3a's own full-gate jobs file, unchanged, started after unsealing and after stage-1 step S1.5, when the H3b side gives word, and only after the runner of the replacement jobs has ended, has been stopped on the owner's word, or has not been started (11.3 item 2; OWNER-33). It changes no k list, no job of `JOBS-H3A.json` or `JOBS-H3A-FULL.json`, and no cap, order or output root. The changes it does make, it lists at its start: an exception to two rules of the operator brief (section 1, rules 4 and 7), for the writer's command lines only; six more scope jobs files that the brief admits, `SCOPE-JOBS-01.json` to `SCOPE-JOBS-06.json`, and the replacement jobs file once the addendum fixes its SHA-256; a second kind of scope output beside `SCOPE-H3A.jsonl`, which H3a 6.5.3 makes the only scope output anyone reads: the files `SCOPE-H3A-REPL-b<II>.jsonl`, which the walk and the writer's second run read (`SCOPE-H3A.jsonl` stays the subsample's scope file, and equals the batch-0 lines of each new file; 3.7); a reading of H3a 3.3.5 that admits the replacement k through `SUBSAMPLE-EXT.json`; both paragraphs of H3a 7.2 (which jobs write in the sealed folder, and the census code's writes to the exports' caches) extended to the replacement jobs after unsealing, and the brief's rule 9 and H3a 10.3 (keeping the run and frozen worktrees) extended to the latest of the full gate's end, the replacement runner's end and the end of the writer's second run; the trigger of the full gate's start; an exception to the brief's section 2, on what the run operator hands over before H3b is public: from the merge, beyond what that section allows, exactly the contents of the scope files, the placeholder copy and the command file of the writer's second run, and the expected CPU, which comes from H3a's cost model and never from the CPU of a sealed or scope job (3.7); a departure from H3a 7.6.1, which keeps closed paths out of H3b work: the amendment itself names closed folders and H3a job names, so the H3b side logs each of its reads of the amendment (its addendum included), of the run operator's companion file of 2026-10-22 (`OPERATOR-AMEND2-EXACT-LINES-20261022.txt`) and of the hand-over files of its items 2.5 and 2.7, as a known hit of H3a 7.6.3's transcript scan (3.3; 3.7 item 3); and its new files added to H3a's list files (its item 4). The copy of `SUBSAMPLE-H3A.json` for the real-file load check is not under the section 2 exception: the run operator placed it in the hand-over folder at 2026-10-23T00:24:03Z (run-log entry of 00:24:10Z), before the merge, as a list file of H3a 7.3.2 and with the owner's OK, as its run log records. H3a's transcript scan itself is not changed: the run operator reports every hit by file and line, and a hit in a read of one of the new files, of the amendment or of the companion file is set aside when the hits are examined (3.3).
   - **When it is in force.** The run operator's review of the draft, on 2026-10-22, found that if the amendment were merged only after item 2.9, it would not be in force when the scope batches of its item 2.5 run (before unsealing, during the walk of Sat Oct 24). So its rules, items 1, 2.1-2.8, 3 and 4, merged as amendment 2 on Fri Oct 23. The values of item 2.9 (the walk's table, the walk's two files and the jobs file `JOBS-H3A-REPL.json`, with their SHA-256) are in an addendum dated Sat Oct 24, merged as 7b304f3.
   - **Item 1.1 names the writer at opsbench 1bb1760.** Opsbench PR #31 is merged as 1bb1760, byte-identical to 5376964, the commit the checked draft cited, so the writer the amendment pins is the one the run operator reviewed. 1bb1760 is already in opsbench master, so the amendment waits on no opsbench change. Where the writer's docstring at 1bb1760 says less than the amendment needs (the ten census runs, the git it starts, the fixed kept types, the no-clean-draw count, the archetype stop and a stop in the write phase), item 1.1 states it as amendment text. The tests at ed4f02b on `claude/e3-manifest-tests` (on c13ebe0; compared with 1bb1760 it changes only the tests) are cited as test evidence, not as a condition (TODO-13; 15.1).
   - **The run operator's second check.** The run operator checked 762ef70 against H3a a second time, in `OPERATOR-CHECK2-AMEND2-20261022.txt` (in the operator's handover, OWNER-32; SHA-256 `520b8bd507a59996eb59bdb256f28f5f87a2bd60af5a479a95301721d7976f69`; written 2026-10-22T22:27:16Z). Its verdict: no blocker, and every item of the first review addressed. It lists 13 points to fix before Friday's merge (C1-C13) and 16 minor ones (m1-m16), most of them one-line wording changes. e2dff36 revises the amendment's text to every one of them, and the run operator's third check covers only the diff from 762ef70.
   - **The run operator's third check.** The run operator checked the diff from 762ef70 to bd8f586, in `OPERATOR-CHECK3-AMEND2-20261023.txt` (SHA-256 `1742e70f2049782d84c67cee40816a7a24b9fe272e30b79767832010e1f7b8ba`; written 2026-10-23T01:23:33Z). Its verdict: no blocker, every point of the second check fixed, and 0 hits in `seal.py scan --mode embargo` on bd8f586. It asks for two fixes before the merge. D1: as written, the merge check ran from a folder where its path matched nothing, so it would pass silently. D2: the stops and restarts of the replacement runner and the full gate could wait on each other. It also lists 15 minor points (e1-e15). 7d7fddb revises the amendment's text to every one of them. The run operator's check of the diff from bd8f586 to 7d7fddb is recorded in the amendment's last paragraph at the merge.
   - **The run operator's fourth check.** The run operator checked the diff from bd8f586 to 7d7fddb, in `OPERATOR-CHECK4-AMEND2-20261023.txt` (SHA-256 `01bb39a4c1376128d10b7585eb2827a6826e4274acfdfc94580b2517294325a2`; written 2026-10-23T04:06:12Z). Its verdict: clean. It found no blocker and no point to fix before the merge, D1, D2 and e1-e15 all fixed, and 0 hits in `seal.py scan --mode embargo` on 7d7fddb. So `<checked>` for the merge check is 7d7fddb. f90afdd records the result in the amendment's last paragraph, the only change since 7d7fddb, as the merge check requires. The check's minor points change nothing before the merge. The run operator's readings of its own steps (f1-f5: brief step 16.1 also before a restart; files of a failed check moved out of `$H`; the command-file check as a diff of 1.3's block; an empty-input hash from `git show` as a stop; and "the changes above that apply") stand. Its wording points (f6-f12) go into the addendum of Sat Oct 24 (item 4 below). It also notes that a merge after 20:00 EDT on Friday would fall on Sat 2026-10-24 in UTC, the amendment's time base.
   - **The real-file load check (C4)** was run before the merge, whatever n was to be, on 2026-10-22 at 20:39 EDT (2026-10-23, 00:39:20 UTC, as the amendment gives it), and its result is in the amendment's item 1.1 at bd8f586, before the run operator's third check, so that the check covers it: the writer's `read_digest`, `load_klist` (block E3-sub, `SUBSAMPLE-H3A.json`, SHA-256 `ed0d702a…8549`; 3.1) and `scope_type`, on the real files, for the 23 k. Every call succeeded; the counts are in 3.7. Without it, if n = 0, the writer's first load of H3a's real subsample layout would come only after unsealing (amendment 2, item 1.3).

   [TODO-31: done; see the Open markers row.]

### 3.7 Replacements of dropped subsample k

Named by O21's rule from H3a's scope plant fields, before unsealing (H3a 6.5.8; section 7.5), by the walk of H3a amendment 2 (items 2.1-2.6). The plant fields come from the run operator's handovers:

- **Batch 0** (the E3-sub order's first 60 k, which hold the 23 subsample k): `SCOPE-H3A.jsonl`, with its SHA-256, from the operator's handover (OWNER-32; 3.1). It gives the subsample check and the drops (amendment 2, items 2.1-2.3). Of the 23 subsample k, 9 are of a kept type (4 "station, every pump on a drive" and 5 "DOL train, valve_flow") and 14 are not (8 "station, mixed", 2 "station, every pump DOL" and 4 "DOL train, fixed"), so n = 14 by the real-file check of 2026-10-22, final once the precondition's final check (TODO-8) has fixed the kept types (amendment 2, items 1.1 and 2.9) (amendment 2, item 1.1; 3.6 item 3).
- **Later batches**, which the walk past the subsample reads. Batch I is the order's 0-based positions 60I to 60I + 59, so batches 1 and 2 are positions 60-179. Amendment 2 (item 2.5) admits the scope jobs files of batches 1 to 6, `SCOPE-JOBS-01.json` to `SCOPE-JOBS-06.json`, by their SHA-256, so no batch up to 6 needs an addendum; a batch from 7 on needs its jobs file fixed in a dated addendum first (7.5 item 3). Once the amendment is in force (Fri Oct 23), the run operator scopes batches 1 and 2 with H3a's own code, one at a time; batches 3 to 6 run only if the walk needs them, on the owner's word. A committed scope file is never edited, so after each batch I the run operator builds a new file, `SCOPE-H3A-REPL-b<II>.jsonl` (II is I in two digits), from the pairing files of batches 00 to II. It checks that the file's batch-0 lines equal `SCOPE-H3A.jsonl`, commits and pushes it, and hands it over with its SHA-256 before the walk.
- **The latest scope file** is the `SCOPE-H3A-REPL-b<II>.jsonl` with the highest II, which holds every batch scoped so far: `SCOPE-H3A-REPL-b02.jsonl` after batches 1 and 2. If none has been made, it is `SCOPE-H3A.jsonl`. The walk reads it (amendment 2, item 2.4), and so do the writer's second run and the addendum.

1. **The H3b side supplies two files only.** The owner's session does the walk and writes `REPLACEMENTS-E3.json` (each replacement k, in the order taken, with the dropped k it replaces) and `SUBSAMPLE-EXT.json` (the replacement k in the subsample's layout, with the bytes that the writer's own `ext_bytes` gives, so that the writer's second run writes the same bytes; 7.1 item 5). Neither file holds a local path. It hands both to the run operator.
2. **The run operator builds the jobs file**, `JOBS-H3A-REPL.json`, from these two files with H3a's own code (`build_jobs.py`'s job and command builders with its configuration unchanged, and `klists.py`'s way of writing JSON). It checks every job with `build_jobs.py`'s own check (`accepts`), commits and pushes the file, and records its SHA-256 in its run log. Beside the jobs file it commits and pushes a copy in which each local path is replaced by a token that amendment 2 fixes (its item 2.7), a command file with the full command line of the writer's second run (amendment 2, item 1.7), every folder named, and `build_repl.py`, the script that builds the jobs file and checks it. It hands over, as files, the copy and the command file, the SHA-256 of the jobs file, of the copy, of the command file and of `build_repl.py`, and the jobs' expected CPU (item 4).
3. **Why the run operator builds it.** So that the jobs file and its census-k commands are built by the run operator, not in H3b work (amendment 2, item 2.7). Building H3a's jobs files is the run operator's task in H3a. This does not keep every closed name out of H3b work, as H3a 7.6.1 would: amendment 2 itself, the placeholder copy and the command file name closed folders and H3a job names, and the copy also holds the census k. So amendment 2 states a departure from 7.6.1 (3.6 item 3): the H3b side logs each of its reads of these files as a known hit of H3a 7.6.3's transcript scan (3.3). The command file and the placeholder copy are kept out of the amendment and its addendum, which fix them by their SHA-256.
4. **When.** Sat Oct 24, after the precondition's final check (TODO-8) and after the latest scope file (above), which the walk reads, is handed over. Amendment 2's addendum dated Sat Oct 24 (its item 2.9; 3.6 item 3) then holds:
   - the kept types as the final check leaves them, stated to equal those fixed in the writer's code (`KEPT` of `research/e4_scope.py` at 1bb1760);
   - the walk's table (each subsample k with its type, and each k walked with what happened to it) and n, the number of drops;
   - the SHA-256 of each `SCOPE-H3A-REPL-b<II>.jsonl`, naming the latest scope file, the one the walk read;
   - the bytes and SHA-256 of `REPLACEMENTS-E3.json` and `SUBSAMPLE-EXT.json`;
   - from the run operator: the SHA-256 of `JOBS-H3A-REPL.json` as committed and pushed, of its placeholder copy, of the command file of the writer's second run and of `build_repl.py`. Neither the copy nor the command line is printed in the addendum; the copy's tokens are fixed in amendment 2 itself (item 2.7);
   - the expected CPU of the replacement jobs, by type, from H3a's cost model in `build_jobs.py` (7.5 item 4);
   - the wording points f6-f12 of the run operator's fourth check of amendment 2 (none was needed for the merge);
   - the run operator's check of the addendum against H3a. It covers the H3a side only: the kept types and the type column of the walk's table are not checked.

   If n = 0, the addendum says so and gives only the walk's table and the kept types: there are then no walk files, no jobs file, no command file and no second run of the writer.

**Done 2026-10-24, 13:25:52Z** (the owner's session, on the owner's word, after TODO-8): `walk_e3.py run` (research main, sha256 `3dc6049a…f4d6`), exit 0. It walked positions 26-90 of the E3-sub order (65 k) on `SCOPE-H3A-REPL-b02.jsonl`. It took 14 of n = 14 and skipped 21 unsupported and 30 of a type not kept (0 no clean draw). The writer's checks refused nothing, and all nine 2.7 pre-checks hold. The 14 replacements are 2 double-fault stations (j3), 5 single-fault stations (j0), 1 j2 train and 6 j6 trains: 4 from batch 0 and 10 from batch 1, so batch 2 is not needed for the walk. Outputs, in `paper/h3b/walk-e3/`: `REPLACEMENTS-E3.json` (sha256 `320626e6…89a7`), `SUBSAMPLE-EXT.json` (`5db18cf2…e031`), `WALK-E3.json` (`41c5ee81…13fa`) and `WALK-E3.md` (`260e75c7…2dd0`). The first two were placed for the run operator in `D:/worldparts-data/h3b-handoff/to-operator` on 2026-10-24 (amendment 2's "hand-over folder" is the from-operator folder beside it). The table is `WALK-E3.md`, and the addendum dated Sat Oct 24 gives it (item 4 above).

---

## 4. Seed blocks and the H3b round

### 4.1 Purposes, strata and frames

From the constants block of `paper/h3b/klists_h3b.py` (sha256 `e051b8ff…19e7` on `claude/h3b-predictions` at a787442 and on this branch at d3725bb; before TODO-20 it was `da64fd4a…64ab` on research main f0f1ac4). The blocks are H3a's (`klists.BLOCKS`, read from the frozen H3a script).

| Purpose | Stratum | Frame | Size | Source |
|---|---|---|---|---|
| `E4` | `F3/G-ind` | F3/G-ind, k in the E4 block (3000-3999), k mod 8 in {0, 2, 3, 6} | 500 k | work plan E4a |
| `E2` | `M1` | F3/G-ind, k in the E2 block (4000-4999), k mod 8 in {2, 6} (the train templates). M1b shares M1's draws and twins | 250 k | work plan E2a |
| `E2` | `M8` | None: M8 is dropped [OWNER-30], and `M8_FRAME` is `"off"` (TODO-20), so no M8 list is derived. Before TODO-20 the script had `"stations"` (k in the E2 block, k mod 8 = 0, 125 k) | — | OWNER-30 |

- The purposes are exactly `E4` and `E2` (H3a 4.8). M1 is a stratum under `E2`; M8 was one until it was dropped.
- **The admission walks are not in this script.** Which k of an order are supported, kept or admitted is decided from plant fields and screens, by the E4 scope tool (`research/e4_scope.py`) and the jobs builder with the E2 screen runner (`research/h3b_stage1.py`, `research/e2_screen.py`; 15.1).
- **The final constants (TODO-20, done 2026-10-22).** `M8_FRAME` is `"off"`, and `KAT_DIGEST` was re-recorded from the self-test (`c5901759…e201`). `KAT_FIXED` (`28c2ac5b…1f7f`) did not move, and neither did the E4 and E2/M1 orders: each list has its own sort key.

### 4.2 The round

1. **T_R′** is the first 00:00 or 12:00 UTC at least 12 hours after the H3b PR opens (`klists_h3b.py tr --pr-opened <UTC>`; H3a 4.3.2).
2. **R′** is the first quicknet round at or after T_R′ (`klists_h3b.py round --at <T_R′>`).
3. **Condition.** At least one web-archive capture with a 14-digit stamp before T_R′ shows both the H3b hash and R′ (`klists_h3b.py check-public --round <R′> --capture <stamp> --archived <file> --h3b-hash <hash>`). Otherwise R′ is void and a new dated entry names a new T_R′ (H3a 4.3.4).
4. If quicknet fails to deliver, H3a 4.2 applies.
5. The PR's opening time, T_R′ and R′ go into the public entry and the H3b run log (TODO-2).

### 4.3 The derivation and the output

1. `klists_h3b.py` loads `../h3a/klists.py` by path only after its SHA-256 equals the value pinned in the script, `7ca044a6…c7fc` (its line in `FREEZE-H3A.sha256`). The bytes hashed are the bytes run.
2. **The derivation is H3a's, unchanged** (H3a 4.4-4.5): the chain, the beacon checks (two hosts, one round, signature and randomness agree, randomness = SHA-256 of the signature), the master seed and the rank key. Only the purposes, strata and layout are new.
3. `klists_h3b.py derive` on two saved beacons writes `KLISTS-H3B.json` (layout `worldparts-h3b-klists-v1`).
4. `klists_h3b.py verify` re-derives from the saved beacons and must find the file byte-identical.
5. **Before any E4 or E2 job,** the file and both beacons are committed, and their SHA-256 goes into the H3b run log (TODO-25). Every reported E4 and E2 job carries the file's SHA-256, and the wrappers refuse a mismatch (5.8, 6.8, 9.3).
6. A sample of size n is the first n of an order; a longer one continues it, so every prefix is a simple random sample of its frame (H3a 4.5.4).

### 4.4 The narrowed guards

| Tool | Guard as built | Where |
|---|---|---|
| AV-min harness (46a5e82) | Refuses k < 10000. New development draws only 13122-13499 (`NEW_K`); calibration 13500-13999 only (`CAL_K`) | `research/avmin_harness.py:55-56` |
| `gate_run.py` | **Not narrowed:** still 13000-13999. Hashed only (6.5). **No run in H3b v1** [OWNER-2, approved 2026-10-19: no `gate_run.py` run in v1] | `D:\worldparts-data\avmin\gate\gate_run.py` |
| Labeller (package d014493748e7) | New draws only 12000-12499; 12500-12999 refused (no labeller calibration); dev-e2 14000-14999 read-only, tagged | `labeller.py` constants (`LABELLER_CAL_K`, `DEV_E2_K`) |
| `labeller_reported.py` | Exactly the run's k, checked against its block's verified k list; `--census` refused | 5.8 |
| `avmin_reported.py` | Exactly the run's k and the one pickle hashed at start; new draws and the calibration refused | 6.8 |
| `e2_reported.py`, `e2_census.py` | Exactly the run's k, in the verified E2-M1 list, so inside 4000-4999 | 9.3, 9.5 |
| `census_x.py`, `census_reported.py`, `e3_gate_run.py` | Unchanged (H3a 3.3.4-3.3.5) | H3a |
| `mutation_draw.py` | No guard. Development use passes k ≥ 10000 only (H3a 3.3.4). Reported use only through `e2_reported.py` | — |

The development switches of the wrappers take development k only: `avmin_reported.py` 13000-13121 or 14000-14999; `e2_reported.py` and `e2_census.py` 14000-14999. No wrapper test opens a census k below 10000.

### 4.5 Tests

`klists_h3b.py selftest` uses fake beacons only. Run on 2026-10-19 for this draft: OK (Appendix B). Run again on 2026-10-22 after TODO-20: OK, with `M8_FRAME` "off" (15.4).

---

## 5. The labeller

### 5.1 The frozen package

Built under OD3 (B) and pushed under OD6 (`paper/h3b/LABELLER-H3B-FROZEN.md`, sha256 `d3d0f301…8a6b`).

| Item | Value |
|---|---|
| Folder | `D:\worldparts-data\labeller\pkg\d014493748e7\` (the first 12 hex digits of `labeller.py`'s SHA-256) |
| Source | opsbench master 32e330c, the merge of PR #27; `research/labeller.py` is blob-identical to b0e15d0 |
| `labeller.py` | `d014493748e7419e8d9d841882897dfac945d182b3b981545a4ee9a1d4db7d98` |
| `labeller_families.json` | `5c0666fce37fc3319cf0cdc89812047fed94f8c5f4c087fb85b0238202ee0839` |
| `labeller_submin.json` | `1337f3465a80bce42a755108fefa6beae26ca89c45b391769dfd3efa9f7aa1f3` |
| `labeller_documented.json` | `16c2f49f6ec0419ac41737c9fa1f7c773469f5016f937db8c111db5aa0896bab` |
| `labeller_allowlist.json` | `8b000e4881318b82587d7a4a702e2a3d24d45999d7812c519d73ddf0b08663e6` |
| `COMMIT` | `3ebda5ef710cb9db7b0d7b2428a4245f7acc881b778c1c447de25a55cf1ca8d9` |

The four JSON files are byte-identical to the previous package, `e42b29f80a85`. Any change to the labeller is a new package with its own hash and a dated note, pushed before the run that uses it.

### 5.2 Defects fixed and carried

- **Fixed** (OD3 (B); LABELLER.md 7.18): defects 1, 2 and 4 of the documented-only study's stage DC, and defect 5 of its stage DD (starts 5a, 5b and 5c). OD3 required 2 and 5 and allowed 1 and 4.
- **Never fixed:** defect 3. Its fix would change `labeller_documented.json`, and `--verify` would then refuse the DB-DD certificates.
- **Defects 1, 3 and 4 are inert** under two H3b rules: no `--import-certs`, and A(a) only (OD3). The wrapper refuses both (5.8).
- **Addendum 10** to the documented-only predictions (OD4 (a), 2026-10-17): the fixes land on opsbench master; the cited reading stays on 1a6c72d plus its one change, with all five defects, comparable to DB-DD.

### 5.3 The setting, reading and label that define Y (work plan L10)

**One definition, used in every experiment.** It is transcribed in `paper/h3b/outcomes.py` (`y_reading`).

1. **The setting:** documented, sub-minimum on, open rows A(a) (no `open_rows` override), with `dol_band=0.05` and `slip=print`.
   - This is the second-answers reading (OD25): a second answer counts at the grid-code band, ±0.05 Hz, with the slip at print (k_s = 1).
   - No `--import-certs` (OD3).
   - A record of any other setting is refused, except by a development switch.
2. **The reading and margin:** the primary reading, at the primary margin power ≤ 0.10 (KL 0.0660), at the hi bracket. ln 3 and ln 10 are sensitivity readings (5.4).
3. **The class is read before the leak step** (`class_V_int`).
   - Validity is judged on V_int (STUDY-PLAN 2).
   - A final class `rescued_by_leak` is flagged and reported apart. It never changes Y (OD25).
4. **The label.** When the class is non_identifiable, the primary reading's threshold label at power 0.10 and hi decides:
   - **interior:** Y;
   - **threshold tie, near-threshold, gold near threshold, undecided:** boundary rows, each its own, never pooled with Y (VALIDITY-FRAMEWORK 4; OWNER-15);
   - an NI margin with no label recorded is undecided, flagged.
5. **The other classes:**
   - non_identifiable(tol_dependent): a boundary row of its own [OWNER-5, approved 2026-10-19: boundary, its own sub-row];
   - absorbed, misfit_answer_changing, misfit_answer_preserving: not Y, each its own row. A misfit is bounded by the families searched and is not a certificate;
   - void (a failing certificate): neither Y nor not Y. It is bounded both ways, as H3a 5.9.1 bounds census errors. **Except on an E4 rejection:** there the E4 boundary rule's choice 6 decides, and a void certificate is "not justified" in both readings (8.3 item 4), so it widens no E4 reading. In E2 and E3 a void row counts both ways (the predictions file, section 2 item 4; D3 of TODO-10's check).
6. **The claim-rule flags** (slip-dependent, failing the claim's 2B line) are counted and reported. They do not change the label [OWNER-5, approved 2026-10-19: report the counts, keep the label].
7. **Budget.** Y is a lower bound where the budget binds (OD25). An `undecided` label caused by the budget is a boundary case, and voids a prediction cell that reads it (10.1).

**Per experiment:**

| Experiment | Draws the labeller runs on | Budget | Hypothesis input | Section |
|---|---|---|---|---|
| E3 Y | The 23 subsample k at both versions (46 draws), every plant type (OWNER-1). The O21 replacements at HEAD, for W against Y (this draft's reading of OWNER-1) | stations 20, trains 15 | none | 7.1 |
| E4 | Every REJECT, and the first 10 ACCEPTs in order within draws 1-60 | stations 20, trains 15 | AV-min's worlds as `--stage1-also` [OWNER-4] | 8.2 |
| E2 | Each admitted draw's clean twin, and M1 and M1b at each v1 dose | 15 (trains) | none | 9.4 |

**The narrow setting and the absence reading** (the EN 50160 band, ±0.5 Hz, with IEC slip; OD25): not run in H3b. By the owner's decision of 2026-10-21/22 (REPLAN, 999dacf line 191), v1 is the only report: there is no v2 and no stage 2. These two stage-2 readings are dropped and named as a limit of v1.

[OWNER-28, approved 2026-10-22: if the critic confirms the gap, a separate reported row, "AV-min's world", is read from the main reading's label; the primary Y stays as registered. If the change cannot be merged by Sat Oct 24, 18:00Z, the current reading stays, and the justified count of E4 (8.3) is stated as a lower bound.] **The gap, as the critic confirmed it (2026-10-22).** Y takes its class from the main reading, which keeps the forced (1f) rows that carry AV-min's worlds, but its label from the primary reading, which drops them. So when only AV-min's world makes an E4 draw non-identifiable, the primary reading has no label, Y reads "undecided" (a boundary row), and that REJECT can never count as justified. **The change of OWNER-28** is built on `claude/h3b-predictions` at a787442, in the analysis scripts only, never in the labeller (OD6): `outcomes.py` names the row's reading (`Y_AVMIN_READING = "main"`), and `e4_analysis.py` reports the row "AV-min's world" beside the primary rows (8.4). **The row's reading is `main`, the main label, as approved (D2; OWNER-28).** It keeps AV-min's worlds, but it also leaves out the primary reading's parsimony rule, so the row is "the main reading, which includes AV-min's worlds". The alternative, `parsimony_pairs`, differs from the primary reading only in keeping the forced rows, but is missing from any record without the parsimony sentence. It is not adopted. [TODO-28, done 2026-10-24: PR #122 merged at 2026-10-24T23:31:52Z as 8adbd33, after the 18:00Z date; on the owner's word of 2026-10-25, 01:08Z the row stands and the fallback is not taken (§17 item 22).]

### 5.4 The margins and the curves

- **Power ≤ 0.10 is primary.** It is stated here, not in the families file. `labeller_families.json` still says `margins.primary` "ln3" and is left unedited, so that earlier certificates still verify (work plan risk 11).
- ln 3 and ln 10 are sensitivity readings.
- **Every count is also a curve** over the margin, from (0, ln 10], with the power axis (`paper/h3b/margin_curves.py`, sha256 `ce2edc0d…5239`). It checks itself on every record at the three named margins. Self-test OK on 2026-10-19 (Appendix B).

### 5.5 The V_full limits

V_full tests up to 8 candidates, one per hypothesis label and kind, each constrained search at most 15 evaluations. The limits are in every record's `bounded_by` (`vfull_limits_note`) and in LABELLER.md (sections 4 and 7.18, L6).

### 5.6 The documented-only table

- `labeller_documented.json`, sha256 `16c2f49f…6bab`, unchanged since the documented-only study.
- The framework addendum (DOCONLY-DESIGN 8, item 8) is merged into `VALIDITY-FRAMEWORK.md`: research PR #140, merged as 7a83c2c on 2026-10-22 (TODO-15, done).

### 5.7 Budgets (work plan L11)

1. **Search budgets** (OD25): **15 CPU-minutes for trains, 20 for stations** (single- and double-fault). Passed as `--budget` through the wrapper. No other budget is used in stage 1.
2. **Y is a lower bound where the budget binds.** The record's own budget cuts are reported per draw.
3. **Measured run CPU at these budgets** (the L12 smokes, package d014493748e7, idle priority, 1 BLAS thread):

| Run | Draw | CPU-s |
|---|---|---|
| 0bc-station-k12008 | 0bc65c2 station | 1,365 |
| 0bc-doltrain-k12034 | 0bc65c2 DOL train | 1,954 |
| 0bc-dblstation-k12019 | 0bc65c2 double-fault station | 1,206 |
| head-dblstation-k12011 | HEAD double-fault station | 814 |
| head-M1b_2-k10022 | HEAD M1b at 2 Hz | 1,628 |
| head-M1_2-k10022 | HEAD M1 at 2 Hz | 1,736 |
| d3-recheck (budget 30) | DD's D3 | 3,053 |

4. The jobs builder takes the labeller's unit cost from these runs (`h3b_stage1.py`, its `UNITS`; 11.1, 11.4).

### 5.8 The reported-run wrapper (L9)

`research/labeller_reported.py` (opsbench `claude/h3b-wrappers` at bc00aa1, sha256 `c73f55d7…1958`), on the shared module `research/reported_k.py` (sha256 `5cce062b…0ba2`).

1. **Hash checks at start:** every file of the frozen package; it executes exactly the `labeller.py` bytes it hashed.
2. **It replaces three names and nothing else:**
   - `check_existing_census_k`: accepts exactly the run's k, checked against the verified k list of the named block, and only the pickle hashed at start;
   - `check_new_census_k`: refuses every k (a reported run draws nothing);
   - `SCRATCH`: `D:/worldparts-data/labeller/reported/<run>`, one job folder each.
3. **Per-block k-list checks:** E3-sub (`SUBSAMPLE-H3A.json`), E4 and E2-M1 (`KLISTS-H3B.json`). The file's SHA-256 must equal the digest given.
4. **Each task.pkl's SHA-256 is recorded**, with every input file's, in an append-only run record.
5. **Refused options:** `--census`, `--dev`, `--slot`, `--import-certs`, `--doc-override open_rows=…`, a hand-given `--stage1-also`, and the options the wrapper sets.
6. **For E4,** AV-min's hypotheses come through the separately hashed extractor `research/avmin_hypothesis.py` (sha256 `5ed88390…c513`, pinned in the wrapper and recorded in every E4 run record) [OWNER-4]. The wrapper also checks that the bundle the labeller renders equals the one AV-min read.
7. **Exit codes:** 0 finished; 2 refusal; 3 hash or identity mismatch; 4 the labeller declined; 1 crash. It prints and records no finding.
8. **Tests:** fake k lists of dev-e2 k only, a stub labeller, outputs outside `D:/worldparts-data`.
9. **No smoke before the freeze.** The wrapper has no development switch, and its tests use a stub labeller [OWNER-31, approved 2026-10-22: the first labeller job of stage 1 serves as L9's smoke; if it fails, the loop stops with exit 5]. As built, the run loop finishes the wave it is in and then stops with exit 5 while failed jobs remain (`research/h3b_stage1_loop.py`, step 5); no failed job runs again until a person has read why it failed (`--retry-failed`). A fix after such a failure is a dated amendment. A development smoke, which the owner approved on 2026-10-22 in place of this plan, stopped before it started because the wrapper as built takes no labeller development k, so this plan stands (TODO-26).

### 5.9 The labeller hash before AV-min outputs

- **OD6, strict:** the hash was pushed before the calibration outputs existed. `LABELLER-H3B-FROZEN.md` was pushed in 6a2a6be on 2026-10-17 at 23:18:30 EDT. The calibration started on 2026-10-18 at 19:14:42 EDT. The calibration block had never been drawn before.
- **The later labeller items read the package and do not change it** (critic point 4):
  - the wrapper (L9) replaces two guards and the output root at run time;
  - OD25's budgets are command-line options, and its readings are read from records by `outcomes.py`;
  - the E4 extractor is a separate hashed file;
  - E2f is not run (9.6), so it is not a labeller item.
- **The coverage smokes (L12) ran before the push**, so no smoke could force a labeller change after AV-min outputs existed.

### 5.10 Coverage smokes and M8 anchoring

- **The L12 smokes** (5.7) covered every path that had never run: a 0bc65c2 station, a 0bc65c2 DOL train, a 0bc65c2 double-fault station, a HEAD double-fault station, HEAD M1b, and the documented search on HEAD M1. All ended with a record and exit 0. 3.27 CPU-h in all, within OD5's approval. The D3 recheck moved D3's label at power 0.10 and ln 3 from `rescued_by_leak` to `non_identifiable`, the change expected of the defect-5 fix. It is a development reading, not a scored result.
- **M8 anchoring** is not built: M8 is dropped (9.9).

---

## 6. AV-min

AV-min's frozen record is `paper/h3b/AVMIN-H3B-FROZEN.md` (merged into research main by PR #119 at 4b5b3f0; worded for publication on 2026-10-22 on branch `claude/h3b-prereg`, no value moved; sha256 `dda5c393…6325`). This section takes its tables by reference and hash.

### 6.1 The documented table (OD1 (b))

- **One fit at the EN 50160 band:** ±0.5 Hz, IEC slip 0.8-1.2 (0.7-1.3 below 1 kW), β 0.5-2.79, the boxes of `families.json`.
- **A tight-band check** (±0.05 Hz, slip at print) runs only for the worlds behind an R2 or R3 rejection, triggered by |Δf| > 0.05 Hz or |k_s − 1| > 0.01.
- **If the rejection does not survive at the tight band, or the check is incomplete, the outcome is BAND_DEPENDENT,** reported apart.
- **An ACCEPT that a G row binds is censored.**
- Section 19 rows 15-17 and 22 hold the values.

### 6.2 The primary margin (OD2 (c))

- Per claim, on the expected Δχ² (built):
  - an R3 rejection needs a competitor within power 0.10 (Δχ² 0.1319884);
  - an ACCEPT needs none within ln 3 (Δχ² 2.1972246);
  - anything between is MARGIN_DEPENDENT, reported apart.
- Where no expected value is computed, the observed Δχ² is used, with a flag.
- Section 19 rows 13-14.

### 6.3 The calibration (OD8)

1. **The rules were pushed before the run:** `../pilots/PREDICTIONS-AVMIN-H3B-CALIBRATION-2026-10-17.md` (research PR #112; its dated note, section 2.6, PR #114, pushed 9 seconds before the run; sha256 `c516f34f…bb5f` as pushed before the run). A correction note is appended at its end on 2026-10-20 (OWNER-22 and OWNER-23; research PR #125): the file's first bytes still hash to `c516f34f…bb5f`, and the whole file to `09672b87…73b0`.
2. **The walk:** the first N = 30 supported draws (stations and DOL trains) in increasing k from 13500, over k mod 8 in {0, 2, 3, 6}. Drive-train slots listed, not counted.
3. **The run:** `h3b-a8-calibration-20261018` at 46a5e82, 2026-10-18 19:14:42 to 00:15:38 EDT, 4.93 CPU-h. 38 slots in k13502-13576 gave 30 counted draws; the 8 others were drive trains.
4. **The T_fit rule:** grid {1.25, 1.5, 2, 3}, rate 0.05, no floor, cap 3; n = 29 (k13531 has no χ²_ν). The largest χ²_ν was 1.191, the median 1.008. **T_fit = 1.25**, and R1 fires nowhere.
5. **Decisions at T_fit 1.25:** ACCEPT 19 (16 censored), BAND_DEPENDENT 6, REJECT 3 (all R2m, "not determinable"), MARGIN_DEPENDENT 1, ERROR 1 (k13531).
6. **Scores:** 23 of 29 scored predictions hit (4.7 misses expected, 6 seen). The verdicts' Brier score was 0.201 (0.227 expected).
7. **Results:** `../pilots/RESULTS-AVMIN-H3B-A8-2026-10-19.md` (research PR #115; `40fdf2fb…7fda9` at eb01f47, the version H3b's values come from; with the dated addition of 2026-10-20 (10c0947, PR #125: section 10 and one file-list line), `f6108db1…87ef`, the bytes the manifest lists; no earlier value moved).

### 6.4 The thresholds

- **T_fit 1.25, calibrated** (OD8, OD8b). It is a grading setting: it changes no fit and no agentview_hash.
- **DET_W 0.2, as built and not calibrated,** with BORDER_W 0.02 and MARGIN_W 0.05 (OD7 (a)). Borderline R2m is reported apart.
- **Every other row of AVMIN.md section 19 is frozen as built** (OD9): 57 rows, each with its value and file:line at 46a5e82, in `AVMIN-H3B-FROZEN.md` section 5.
- **T_fit is applied by the grading command.** The decide's default is 1.5. Every reported AV-min decision is graded at 1.25 with `research/avmin_regrade.py --t-fit 1.25`. A regrade to a lower T_fit equals a decide at it. The jobs builder checks this (TODO-9).
- **Built on 2026-10-20:** the stage-1 jobs builder regrades every stage-1 AV-min run at T_fit 1.25 (E2, E3 W and E4; opsbench `claude/h3b-stage1-order`), and counts an AV-min job as finished only once its decision at 1.25 is known. The analyses read only regraded decisions: a line at another T_fit, or one that does not reproduce its record, holds the decision, and a decision without a line awaits the regrade; neither is counted at the decide's own T_fit.
- **Two text points:**
  - F2's scope, row 9: the code makes a protected single's boundary refit whatever its distance; the predictions file's wording differs [OWNER-22, approved 2026-10-19: a dated correction note there; H3b uses the code's value].
  - R3m, row 20: not built, no record carries it [OWNER-23, approved 2026-10-19: "not built; not a reject reason"].
- TODO-16 is done (2026-10-20, research PR #125): the results note's section 10 gives the rest of the section-19 "informed by" statistics (mask counts, censored ACCEPTs by row, the band check, the expected Δχ² entries, W by kind, the pair screen, rows 56 and 57), and says which ones the records do not carry. No value moves. It corrects one count of the note's section 3: 10 graded worlds lie 0.01 or more below the best world, not 11.

### 6.5 The frozen commit

| Item | Value |
|---|---|
| Frozen commit | opsbench `46a5e823059ed0756a20a97b8dfcf3aa588406d1`, the calibration commit (PLAN 1.5) |
| Its tree | `33c1162e57df4d02b7992f2f4d23bcd59a179a05` |
| On master as | `7e1dd8e` (PR #28), which changes only the labeller's own files |
| agentview_hash | `24a30bce4ebcd6affc9e365a414b2b75eb553d023605629aac46e2a1bdc355db`, recomputed from git bytes; all 30 calibration records carry it |
| `agentview/families.json` | `d40b581da86912ad8eaaa2e9d41b7f2b2e1d35f8cf8fc8b95a0689b0d4ceb762` |
| `research/avmin_harness.py` | `341c7100ae42b21cfc681a54ae1f4893e89cd5397eb9af36650522c5671b14fb` |
| `gate_run.py` (outside git) | `41f09d80ad89e2b5ed695c80ace2257805162d84b35ca1ada317488fc8e6b31a` |
| Archive, AV-min-relevant tree (63 files) | `1a7f75d3505db86679a58a90964ac6dfb86dfd92ce28a297e44d1bd653c21e42` |
| Archive, agentview/ alone | `5f7384e637683380c9e3dbc7106cf1b29b7feebc210aa619e56a5e24a79a2548` |
| Archive, the whole commit | `d34f19d7481bb9281a1bfa630542f41cd83970f594158696272d0065893dff28` |

The other object ids and SHA-256 values are in `AVMIN-H3B-FROZEN.md` 2.2-2.3, with the commands to check them (2.8).

**What counts as a later change** [OWNER-3, approved 2026-10-19: any change after 46a5e82 to agentview/ (families.json included), to opsim/, or to the harness's gold, tol and grading code (`avmin_harness.py:135-461`, `validation/validate.py` `_floor` and `_truth_magnitudes`, `research/avmin_regrade.py`)].
- **It forces** a calibration rerun before any reported AV-min decision uses it: at the new commit, with the predictions file's rules unchanged, with the A6-style regression check, and with the owner's OK (A15; PLAN 1.5).
- **Not a later change:** a new file that changes none of the above, such as the reported-k runner.
- **The runner enforces it:** `avmin_reported.py` refuses to run (exit 3) unless the trees of agentview/, opsim/, generators/ and validation/ equal the frozen commit's, the harness's bytes equal 46a5e82's, and the working tree's agentview_hash equals the frozen one.

### 6.6 The precondition and the exclusions

1. **The test** (OD11 (c), with (a) as the regression check; in force by 2026-10-17 05:57 EDT, when the A6 results note (a463759) says "A6 is the precondition's regression check (OD11 (a))", and written into the calibration's rules at b456c85, 2026-10-18 12:00 EDT, before the run; no committed file gives the day the owner chose it; the owner approved this wording on 2026-10-22, TODO-32): the calibration draws' own REJECT, BAND_DEPENDENT and MARGIN_DEPENDENT outcomes are read. One traces to a known AV-min defect when a pre-registered diagnostic changes its decision. A plant type is excluded if any of its outcomes traces, is not cleared, or is a new-defect outcome.
   - Written before the run: the predictions file, section 4; its transcription `precondition_read.py` (sha256 `d0165a4f…e6fe`).
   - The diagnostics: continued_fit, certified_reference and pairs_all; 7.96 CPU-h, all before T_R.
2. **The result, by plant type** (SCOPE-H3A's plant fields only: archetype, control, drive per unit):

| Plant type | Draws | Verdict | Why | In H3b |
|---|---|---|---|---|
| station, every pump on a drive | 5 | PASS | no read outcome | **kept** |
| station, mixed | 8 | FAIL | k13531 ERROR (a new defect); k13552 traced; k13571 not cleared | excluded |
| station, every pump DOL | 6 | FAIL | k13523 traced | excluded |
| DOL train, fixed | 5 | NOT CLEARED | k13534 not cleared (a cap) | excluded |
| DOL train, valve_flow | 6 | PASS | k13538's REJECT stands | **kept** |

3. **OD29** (owner, 2026-10-19, about 11:00 EDT): yes, the three exclusions. Fault type cannot be excluded. The template decides nothing.
4. **Both traces have one pattern:** with the band check's fits continued, its own grade became a REJECT. Those BAND_DEPENDENT outcomes rested on unconverged band-check fits (known issue 2).
5. **What the exclusions bind** [OWNER-1, approved 2026-10-19: AV-min's own measurements only]:
   - E4: only the kept types enter the walk (8.1);
   - E3 W: only subsample k of the kept types, plus O21 replacements (7.2);
   - E2: AV-min's reading is made on "DOL train, valve_flow" draws; on "DOL train, fixed" draws its outcomes are reported apart, as an excluded type (9.4);
   - **not bound:** Y, Z, X, and E2's frame, screen and labeller.
6. **All five types are shown in the paper** with their precondition results, never only the kept two (the re-plan).
7. **The final check** (Sat Oct 24, 12:00Z, `--final`) has nothing left to read. It was run on 2026-10-24 by the owner's session, after 12:00Z, with the script as committed (sha256 `d0165a4f…e6fe`): `python -I -B precondition_read.py --cal D:/worldparts-data/avmin/runs/h3b-a8-calibration-20261018 --regrade D:/worldparts-data/avmin/regrade/h3b-a8-calibration-20261018-tfit/regrade.jsonl --t-fit 1.25 --diagnostics diagnostics.jsonl --final --expect-start 13500 --expect-n 30 --expect-commit 46a5e82 --expect-agentview-hash 24a30bce…55db --expect-version 0.1.0` (and again with `--json`), on the calibration's committed `diagnostics.jsonl` (sha256 `fa63b322…75dd`). Exit 0. Its verdicts are the table above, unchanged: PASS for "station, every pump on a drive" and "DOL train, valve_flow" (kept), FAIL for "station, mixed" and "station, every pump DOL", NOT CLEARED for "DOL train, fixed" (excluded). Its text differs from the reading of 2026-10-19 (`reading-final.txt`) only in its first line, which names the final check. The output is in `opsbench/pilots/results-avmin-h3b-a8-2026-10-19/` as `reading-final-check-20261024.txt` (sha256 `a2faf7ea…b3eb`) and `.json` (`748924f8…b095`). So the kept types equal `KEPT` of `research/e4_scope.py` at 1bb1760, and n = 14 stands (3.7).

### 6.7 The gold tolerance of the 46 E3 draws and of E4

[OWNER-14, approved 2026-10-19: the 10-12 rule (OD22).]
1. **The gold of a census draw** is made from the pickle by the harness, each fault with the gate's A5.1 floor as its tol. The floor is a lower bound on the gate's own tol, so an R2b against it is provisional and marked.
2. **Where a finished full gate of the same draw gives a tol, that tol decides.** It is applied by a regrade, never by rerunning AV-min: `avmin_regrade.py --t-fit 1.25 --gate-run <the full run> --no-gate-lookup` [OWNER-24, approved 2026-10-19: name the full run; no lookup]. Only finished runs count, after the identity checks.
3. **Beside every count under a gate tol, the floor reading is reported.** An ACCEPT that only the gate's tol allows is labelled `accepted_under_grader_tol`.
4. **W and E4 are also reported without R2b-only rejections** [OWNER-25, approved 2026-10-19: "R2b-only" is a REJECT whose only reason is R2b]. BAND_DEPENDENT stays in its own row in both readings.
5. **E4:** no full gate runs on E4 draws in stage 1, so every E4 gold has the floor and every E4 R2b is provisional.
6. **E3:** a draw keeps the floor unless an H3a full gate of that draw has finished and gives a tol. H3a's full-gate outputs are read only after unsealing (section 12).

### 6.8 The reported-k runner and isolation (A14, A16)

`research/avmin_reported.py` (bc00aa1, sha256 `cd31475e…75ec`), on `reported_k.py`.
1. **At HEAD only** in v1 (re-plan item 5). Blocks E3-sub (HEAD draws only), E4 and E2-M1.
2. **It executes exactly the harness bytes of 46a5e82** and replaces seven names: the two k guards, the data root (`D:/worldparts-data/avmin/reported/<run>`), the labeller paths and comparisons, and the gate-run lookup.
3. **Everything else is the harness's own,** as the calibration ran it: the render with the generator's writer, the gold at the floor tol (the calibration's `--no-gate-tol`), the decide as a subprocess at idle priority with one BLAS thread, no decide options. T_fit is applied afterwards by `avmin_regrade.py --t-fit 1.25` (6.4).
4. **Identity checks (exit 3):** before the run, the trees, the harness, agentview_hash and the imports (6.5); after the render, the render equals the draw folder's r1/; after the decide, the decision's agentview_hash, the pickle and the harness.
5. **A16, no reported AV-min decision reads labeller output.** The labeller paths and comparisons are replaced, and an audit hook refuses and records every open, listing or glob under `D:/worldparts-data/labeller` in the process. The decide is AV-min itself, which reads only its neutral bundle copy and the gold it is handed. Tests check that its command line names no labeller path.
6. **The development switch** takes 13000-13121 or 14000-14999 only, never a calibration k, and can compare a new decision with an earlier one (`--expect-decision`).
7. **The smokes** (15.3). A14's development switch ran on two development draws, k13120 and k13088, on Oct 19 (about 0.2 CPU-h). It ran before H3a's T_R, so it paused nothing and counts toward none of amendment 1's cap (reading R6; 3.6).

### 6.9 The fresh-block rerun

- **A6** reran the fresh block (k13062-13121, 20 draws) at 703108f: 3.44 CPU-h.
- **A6b** reran it at 46a5e82, the frozen commit, as the regression check (OD11 (a)): go. All five go conditions held; 4 of 20 draws changed, each traced to owner decisions (a) or (B); no job failed. 3.78 CPU-h in all (`../pilots/RESULTS-AVMIN-H3B-A6B-2026-10-18.md`, research PR #113).
- **The cost pilot is A8 itself:** about 590 CPU-s per counted draw (results note, section 9, item 5).

### 6.10 The new defect on k13531

- **What:** an LM step proposed a supply frequency at or below zero on a "station, mixed" draw; `opsim/station.py` raised an error that left the search; decide recorded ERROR. It is not one of the six known issues.
- **Owner decision, 2026-10-19:** no fix and no rerun before the H3b freeze (re-plan item 6). It is listed for AV-min's next version.
- **Why it changes no verdict:** "station, mixed" is excluded by k13552's trace and k13571's "not cleared" as well.

---

## 7. E3: Y, W and the analyses

The analyses are `paper/h3b/e3_analyses.py` (research PR #122, 88bcb18; sha256 `d374f09a…b927`), with `xweights.py` and `outcomes.py` (a787442; sha256 `f561bc90…f9f7`). W is read at T_fit 1.25 from the regrade lines (6.4). **It never runs on sealed outputs before unsealing** (H3a 7.7).

### 7.1 Y

1. **The labeller on the 23 subsample k at both versions** (46 draws), with the definition of 5.3 and the budgets of 5.7.
2. **Only subsample k and O21 replacements** (block E3-sub of the wrapper; an extension file is named by its own digest).
3. **All five plant types** [OWNER-1]. Y on the kept types is reported beside it.
4. **The draws, and when E3 Y starts** [OWNER-27, approved 2026-10-22: option (b). The jobs builder stays as it is, and E3 Y starts after the run operator's unsealing (H3a 7.7). A small manifest writer, which the operator runs after unsealing, writes the `h3b-e3-draws/1` manifest the jobs builder reads; it replaces a draw step built to run before unsealing.] E3 Y starts after the unsealing of H3a 7.7, not when the H3b entry is public, because its draws are H3a's own census X draws, which stay sealed until then. After the unsealing, the H3a run operator (never the owner's session or an H3b agent) runs `research/e3_manifest.py` (opsbench commit 5376964, merged as 1bb1760 with the same bytes; sha256 `73623c04…d85f`; 15.1; its command line is fixed by H3a amendment 2, 3.6 item 3) on H3a's finished census X runs at both versions. **It reads ten census runs, five at each version:** at each version, H3a's census X drew the 23 subsample k in five runs, the subsample's own run and four runs of the X sample, which holds some subsample k. Amendment 2's item 1.3 names the ten. Given fewer, the writer refuses (exit 2). (The draft of the amendment named only two; the run operator's review of 2026-10-22 corrected this.) It covers the 23 subsample k at HEAD and at 0bc65c2, and later, in a second run once their census X runs have finished, each named O21 replacement at HEAD (7.5). The labeller reads only these pickles (`--draw`); at the 0bc65c2 root it cannot use `--census` (`LABELLER-H3B-FROZEN.md`). The writer's merge is done: opsbench PR #31, merged as 1bb1760 on 2026-10-22, with every file byte-identical to 5376964 (TODO-13; 15.1). Amendment 2 pins the writer at 1bb1760. An r1/ at 0bc65c2 is not needed: not run in H3b. By the owner's decision of 2026-10-21/22 (REPLAN, 999dacf line 191), v1 is the only report: there is no v2 and no stage 2. W at 0bc65c2, the only use of that render, is dropped and named as a limit of v1 (7.2).
5. **Each task.pkl is checked against its census X copy before any E3 Y job** (work plan E3a). For each draw, the writer checks task.pkl and every file of r1/ against the SHA256SUMS that census_x wrote when it drew the task, and checks the k's pairing line (attempt, task id, version, archetype). Only then does it copy task.pkl and r1/ to `D:/worldparts-data/avmin/reported/<run>/k<k>.<version>` and hash the copies again. It then writes the `h3b-e3-draws/1` manifest, with SCOPE-H3A's plant fields, which the jobs builder reads for S1.1, S1.2 and S1.5 (11.1). For the replacements it also writes their k-list file, `SUBSAMPLE-EXT.json`, named by its own digest (item 2). H3b's walk makes the same bytes before unsealing, with the writer's own `ext_bytes`, and hands the file to the run operator for the replacements' jobs file (3.7). A pair with no clean draw at one version is listed in the manifest as missing, so that pair has an unknown side in the McNemar tests (7.4).
6. **The k come from H3a's lists, not from R′.** The cost of waiting for the unsealing is E3 Y's head start (step S1.1, 17.4 CPU-h central; 11.1); the run loop does E2 and E4 in the meantime.

### 7.2 W

1. **AV-min at HEAD** on the subsample k of the kept types plus their O21 replacements (OWNER-1), through `avmin_reported.py`.
2. **Graded at T_fit 1.25**; golds by 6.7; BAND_DEPENDENT and MARGIN_DEPENDENT apart; with and without R2b-only rejections.
3. **W at 0bc65c2:** not run in H3b. By the owner's decision of 2026-10-21/22 (REPLAN, 999dacf line 191), v1 is the only report: there is no v2 and no stage 2. W at 0bc65c2 is dropped and named as a limit of v1 [OWNER-30, approved 2026-10-22: W at 0bc65c2 is dropped]. It would have needed the 0bc65c2 writer or the census bundles after unsealing (work plan risk 8), and no runner path for it exists.

### 7.3 The X weights (analysis 1)

H3a 6.4 per version, the paired difference HEAD minus 0bc65c2, and the exact McNemar test (`paper/h3b/xweights.py`, sha256 `560e94de…8175`). Also every indicator of H3a 5.4 and 5.6, and X-literal. Its k guard works on folder names: with `--klists`, only the k of each template's E3-X list are opened. Self-test OK on 2026-10-19.

### 7.4 The other seven analyses

2. **Exact McNemar for Y, Z and W** on the paired draws. Y is interior; Y pooled with boundary cases is beside it, labelled as pooling. A pair with an unknown side is listed, not counted. (W is HEAD-only, so W has no paired test: W at 0bc65c2 is dropped, 7.2.)
3. **Y by Z per version, and the Y-and-Z count:** Y interior and the screen accepts [OWNER-16, approved 2026-10-19: Z is the screen]. On the full-gate draws, Y and the full gate's acceptance, as built and corrected, beside it.
4. **Prevalence per version** with exact Clopper-Pearson intervals: Y among all usable draws and among screen-accepted draws; the boundary row; the pooled row, labelled; bounds with void counted both ways; `rescued_by_leak` and budget-bound counts. Also Z's acceptance share and W's REJECT share.
5. **X by Y per version** (X, and X without the frozen-command-tag row).
6. **W against Y:** AV-min's outcome by Y's groups; W's REJECT share among Y interior (sensitivity) and among not Y (false rejection), each with an exact interval; the boundary row; the reading without R2b-only rejections.
7. **The screen against the full gate,** on the full-gate draws, by the as-built and by the corrected verdict (H3a 6.6.2). Caps and undecided verdicts listed. It runs only if H3a's full gate finishes before the cut-off; otherwise it is not in v1 (11.3).
8. **The pairing check** of H3a 5.9.3.

The draw sets: "subsample" (the 23 k as H3a fixed them) and "kept" (the kept-type subsample k plus the replacements). X and Z use "subsample". W uses "kept". Y uses "subsample" as primary and "kept" beside it (OWNER-1; TODO-27). Self-test OK on 2026-10-19, on fake inputs with development k only.

### 7.5 Drops and replacements

1. **Drops are by plant type only,** under the precondition rule, from SCOPE-H3A's plant fields (H3a 6.5.8). Under OWNER-1, a k of an excluded type leaves the W analyses only. A drop never removes an H3a job; dropped k stay in the X and Z tables.
2. **Replacement (O21):** walk the E3-sub order past the last subsample k, and take each supported k of a kept type until W's count is back at 23. Skip and list a k with no clean draw, an unsupported one, or one of an excluded type.
3. **Size, for planning:** in the calibration, 11 of 38 in-scope slots were of a kept type. At that share, about 80 in-scope k of the order are needed, more than one scope batch of 60. So the run operator scopes batches 1 and 2 (0-based positions 60-179 of the order) before the walk, under H3a amendment 2's item 2.5, which admits the jobs files of batches 1 to 6 and is in force from Fri Oct 23 (3.6 item 3; 3.7). Only the run operator can run a scope batch (critic point 13). If batches 0-2 still hold too few kept k, the run operator scopes further batches from batch 3 on, on the owner's word. Amendment 2 fixes the SHA-256 of the jobs files of batches 1 to 6 (`SCOPE-JOBS-01.json` to `SCOPE-JOBS-06.json`), so no batch up to 6 needs an addendum; a batch from 7 on runs only after its jobs file is fixed in a dated addendum, merged before it runs. After each batch I, the run operator builds a new scope file, `SCOPE-H3A-REPL-b<II>.jsonl` (batches 00 to II), and the walk reads the latest, the one with the highest II (3.7). The walk does not end with fewer than n replacements.
4. **The replacements' census X and screens** run after the H3b entry, in the stage-1 window, reported as post-H3b runs (H3a 6.5.8). [OWNER-29, approved 2026-10-22: (a), they wait for the 7.7 verification, and no H3a amendment gives them their own output root. If they are not finished at the cut-off, W reports only the kept-type draws of the original 23.] The run operator runs them after unsealing, from the jobs file `JOBS-H3A-REPL.json` that it builds from the two files of H3b's walk (3.7). As amendment 2 gives them (items 2.7 and 2.8), for n replacement k (about 15-23): 2n screens, one for each replacement k at each version (about 30-46), and at most two census X jobs, one at each version, only if some replacement k are not in H3a's X sample. A replacement's two screens take about 2.5 CPU-h for a double-fault station (4,237 s at HEAD and 4,613 s at 0bc65c2), about 0.1 CPU-h for a single-fault station and about 0.2 for a train (the run operator's second and third checks of amendment 2, from the screen times in `build_jobs.py`). How many replacements are double-fault stations is known only after the walk, so the screens of 15-23 replacements take from about 1.5 CPU-h to about 57, by the mix (11.1). These figures are for the screens; the census X jobs, if any, come on top. Amendment 2's addendum gives the expected CPU by type (3.7 item 4). The jobs builder's S1.2 counts these jobs as the operator's, and cell S1-1 leaves them out (11.1).
5. **Done 2026-10-24, 13:25:52Z** (the owner's session, on the owner's word, after TODO-8): `walk_e3.py run` (research main, sha256 `3dc6049a…f4d6`), exit 0. It walked positions 26-90 of the E3-sub order (65 k) on `SCOPE-H3A-REPL-b02.jsonl`. It took 14 of n = 14 and skipped 21 unsupported and 30 of a type not kept (0 no clean draw). The writer's checks refused nothing, and all nine 2.7 pre-checks hold. The 14 replacements are 2 double-fault stations (j3), 5 single-fault stations (j0), 1 j2 train and 6 j6 trains: 4 from batch 0 and 10 from batch 1, so batch 2 is not needed for the walk. Outputs, in `paper/h3b/walk-e3/`: `REPLACEMENTS-E3.json` (sha256 `320626e6…89a7`), `SUBSAMPLE-EXT.json` (`5db18cf2…e031`), `WALK-E3.json` (`41c5ee81…13fa`) and `WALK-E3.md` (`260e75c7…2dd0`). The first two were placed for the run operator in `D:/worldparts-data/h3b-handoff/to-operator` on 2026-10-24 (amendment 2's "hand-over folder" is the from-operator folder beside it).

---

## 8. E4

### 8.1 Frame, order and prefix

1. **The E4 order** of `KLISTS-H3B.json` (purpose `E4`, stratum `F3/G-ind`; 500 k).
2. **Draws:** at HEAD (6613304), the first clean attempt.
3. **The walk:** rows are taken in the order. A k with no clean draw, an unsupported plant (a drive train, a `vfd_flow` train) or an excluded type (OD29) is skipped and listed. Any other status stops the walk (as H3a 6.5.4). Plant types come from the E4 scope tool's plant fields only (`research/e4_scope.py`, sha256 `ce67a5d5…160c`; 15.1). It has no development switch, so its first real run is the first E4 scope batch after T_R′.
4. **v1 reports draws 1-60** of the kept types (re-plan item 4). No draw is replaced. Draws 61-100: not run in H3b. By the owner's decision of 2026-10-21/22 (REPLAN, 999dacf line 191), v1 is the only report: there is no v2 and no stage 2. E4 draws 61-100 are dropped and named as a limit of v1.
5. **Size:** at the calibration's share of kept types (11 of 38 in-scope slots), 60 draws need about 207 in-scope k of the order and 100 need about 345, inside the 500-k frame.

### 8.2 The labeller on E4

1. **On every REJECT**, whatever its reason.
2. **On the first 10 ACCEPTs** in the E4 order within draws 1-60 (work plan E4b). Their results are AV-min's misses, reported on their own.
3. As drafted, BAND_DEPENDENT and MARGIN_DEPENDENT outcomes get no labeller run (`e4_analysis.py`, its progress rule) [OWNER-5].
4. **AV-min's worlds as hypotheses** [OWNER-4, approved 2026-10-19: AV-min's best world when a rule of the R2 family fired, and the margin record's competitor whenever the record has one, as `--stage1-also`; read gold-blind; worlds with a sensor fault, a doubled fault name or an unparsed id skipped and listed]. Built in `research/avmin_hypothesis.py`; it reads no gold, grade or magnitude.
5. Budgets: stations 20, trains 15 (5.7).

### 8.3 Boundary cases

[OWNER-15, approved 2026-10-19: OD23 as below.] [OWNER-5, approved 2026-10-19: the seven choices as drafted.] The rule is `paper/h3b/E4-BOUNDARY-RULE-DRAFT.md` (82ddde8; sha256 `e7bd37f2…8cc5`), written before any E4 output:
1. **The raw rate is primary:** REJECT / n, for any reason. n counts ACCEPT, REJECT, BAND_DEPENDENT and MARGIN_DEPENDENT. No labeller result changes it. Exact 95 % interval.
2. **BAND_DEPENDENT and MARGIN_DEPENDENT** each get a row; in n, not in the numerator. A bound counting them as rejections is labelled "pooled".
3. **Failed outcomes** (ERROR, NEEDS_RERUN, OUT_OF_SCOPE, NO_RECORD) stay in the prefix, are listed, and leave n. Bounds count them both ways (choice 4).
4. **Each REJECT gets one label:**
   - justified: the labeller's Y row is interior (choice 3: also when AV-min's reason was a boundary reason);
   - boundary: a boundary label, non_identifiable(tol_dependent) (choice 1), or every AV-min reason a boundary reason (twin tie, borderline R2m) while the labeller does not say interior (choice 2);
   - not justified: absorbed, either misfit (choice 5), or a void certificate (choice 6);
   - pending: no labeller record yet.
5. **The relabelled rate** is (REJECT − justified) / n. Pending rejections are counted both ways.
6. **The boundary row** is a third row with its own interval, split by source. It is never pooled with justified rejections. A bound counting them as justified is labelled "pooled".
7. **Gold tolerance:** every row as graded, with the floor everywhere, and without R2b-only rejections (6.7).
8. **The 10 ACCEPTs** never enter the rejection rows.
9. **By plant type and by reason;** a REJECT with two rules counts under both, with the single-rule count beside it.
10. **The same rule in E3 W and in E2** (OD23).
11. Claim-rule flags are counted; labels are not changed (choice 7).

### 8.4 The E4 analysis

`paper/h3b/e4_analysis.py` (research PR #122, a787442; sha256 `8ce4709c…85cf`): each AV-min decision at T_fit 1.25 from the regrade lines (a held decision, or one awaiting the regrade, makes the draw pending); the walk, the raw and relabelled rates, the boundary row and pooled bounds, the floor and gate-tol readings, by plant type and by reason, the 10 acceptances, and progress for the slip rule (an item is finished when its AV-min row exists and, if it needs the labeller, its labeller record). Exact intervals from `cp()`, a hash-checked copy of `paper/canon_numbers.py` lines 212-223. Self-test OK on 2026-10-19, on fake inputs and on the development records of b6m, A6b and the calibration; rerun on fixtures on 2026-10-22 (15.4).
- **The reported row "AV-min's world"** [OWNER-28; TODO-28; 5.3]. Each REJECT is labelled again by 8.3 item 4, with Y read from the label of `outcomes.py`'s `Y_AVMIN_READING` ("main") in place of the primary reading's (`relabel_avmin_world`, with a `y_avmin_world` field per draw and one summary line). It is reported beside the primary rows. It never replaces the raw rate, the relabelled rate or the boundary row of 8.3, and no prediction cell reads it. Its self-test case: a REJECT with only a main interior label is justified in this row and stays a boundary case under Y.

---

## 9. E2

### 9.1 Frames and the draw rule

1. **Frame:** the E2 order of `KLISTS-H3B.json` (purpose `E2`, stratum `M1`; F3/G-ind train templates, 250 k), drawn from the HEAD export `D:/worldparts-data/census/src-6613304`.
2. **The draw:** the first clean attempt (`--max-attempts` 10).
3. **Admission** [OWNER-11, approved 2026-10-19: yes]: a draw counts when it is a DOL train (no unit on a drive, control `fixed` or `valve_flow`) and its clean twin passes the screen. Walk the order until 6 draws are admitted. Rejected candidates are listed.
4. **Both DOL types are in the frame** (OWNER-1). AV-min's reading is split by type (9.4).
5. **Operators:** M1 with `ref=follows`, and M1b with full affinity (`form=affinity`), on the same draw and clean twin.
6. **Infeasible cases** (an operator not applicable, or infeasible at a dose, or no mutated pickle) are recorded, never counted, and get no screen, AV-min, labeller or diff-baseline job (the jobs builder, 2026-10-20).
7. A draw whose thresholds are not monotone is flagged and kept out of every count.
8. **The admission walk is in the jobs builder** (`research/h3b_stage1.py`, step S1.3; 15.1): a scope batch of 30 positions of the E2-M1 order, draws for the first 6 + 2 candidates not rejected, then each drawn candidate's clean-twin screen.

### 9.2 Doses and zones

1. **Doses** [OWNER-10, approved 2026-10-19: {0.5, 1, 2} Hz]. **v1 runs 1 and 2 Hz** (re-plan item 3). The 0.5 Hz dose: not run in H3b. By the owner's decision of 2026-10-21/22 (REPLAN, 999dacf line 191), v1 is the only report: there is no v2 and no stage 2. E2's third dose, 0.5 Hz, is dropped and named as a limit of v1.
2. **Zones,** from each draw's own M1b thresholds (`paper/h3b/e2_zones.py`, sha256 `d40fb820…2ac9`):
   - p: where the lowered as-built pump leaves the gate's undocumented prior box;
   - t: where it fails the documented ISO 9906 2B tolerance;
   - **A** (d < p and d < t), **B** (p ≤ d < t), **C** (d ≥ t).
3. **The crossing rule:** when t < p, the documented tolerance decides: a dose in [t, p) is C, marked "inside prior", never pooled silently; that draw has no B zone.
4. **Near marks:** a dose within 0.05 Hz (the scan's step) of a threshold is marked near; its zone is unchanged.
5. **Zones are fixed in advance:** they depend only on the clean draw and the dose, so they exist before any screen or labeller output. M1 and M1b at one (draw, dose) share the zone.
6. **On the pilot** (development k, `E2-DOSE-ZONES.md`): 0.5 Hz reaches A and B; 1 Hz reaches A, B and C; 2 Hz reaches B and C; 3 Hz adds no zone.

### 9.3 The E2 runner

`research/e2_reported.py` (bc00aa1, sha256 `47fce114…c8de`).
1. **It executes exactly the export's `mutation_draw.py` bytes,** pinned by SHA-256, and replaces two names: `parse_ks` (exactly the run's k, from the verified E2-M1 list, so inside 4000-4999) and `SCRATCH` (`D:/worldparts-data/mutation/reported/<run>/<job>`).
2. **The HEAD export, read-only:** its commit and tree are checked, every blob is compared with git, and an audit hook refuses every write under it during the call. The blob check runs again after.
3. **It refuses:** an operator other than M1 or M1b (M8 is dropped, 9.9), a dose outside {0.5, 1, 2} Hz, any other option, a run name that names a census k, a job of another operator, dose, block, k list or export than its run's record, and a finished job.
4. **One run holds one operator and dose.** Each job writes the clean twin and the mutated draw, with each task.pkl's SHA-256 in its run record.

### 9.4 Measurements

At each admitted draw's clean twin and at each (draw, operator, v1 dose):
1. **The screen**, the stand-in for the original gate [OWNER-12, approved 2026-10-19: the screen alone]. One screen function for E2 and E3. **Every M1 screen runs in v1** (12 screens, about 1.5 CPU-h): the headline cell, E2-1, needs them. A screen not run is unknown. The runner is `research/e2_screen.py` (E2d; sha256 `81f39ab1…9828`; 15.1); its development smoke ran on Oct 19 (15.3).
2. **The fit-check proxy** (out of [0.8, 1.25]) as a sensitivity reading: "screen or proxy".
3. **AV-min** (`avmin_reported.py`, block E2-M1, jobs `k<k>.<clean|mut>`). Its reading counts on "DOL train, valve_flow" draws; on "DOL train, fixed" draws its outcomes are reported apart (OWNER-1).
4. **The labeller** (5.3; budget 15).
5. **The diff baseline** (9.5).
6. **No full gate** [OWNER-2, approved 2026-10-19: none in v1; the full gate on planted doses is stage 2]. With no stage 2, the full gate on planted doses is dropped (1.2).

### 9.5 The diff baseline

`research/e2_census.py` (bc00aa1, sha256 `ed00c828…6b75`). A new wrapper; neither `census_x.py` nor the H3a-frozen census wrapper is edited.
- It checks `census_x.py` and `census_registry.json` against H3a 5.2, executes exactly those bytes, and replaces two names: `DEV_BLOCK` (exactly the run's k) and `SCRATCH`.
- It copies each E2 draw and runs census_x's own `check --checks all` on the copy, from the HEAD export, read-only as in 9.3.
- The mutated draw's planted defect is the positive case; the clean twin is the control.

### 9.6 The generator-space baseline

Not run in H3b. By the owner's decision of 2026-10-21/22 (REPLAN, 999dacf line 191), v1 is the only report: there is no v2 and no stage 2. The generator-space baseline (E2f) is dropped and named as a limit of v1 [OWNER-30, approved 2026-10-22: E2f is dropped and named in the paper's limits]. The re-plan (item 2) had moved it to the start of stage 2; no code for it exists.

### 9.7 The E2 analysis

`paper/h3b/e2_analysis.py` (research PR #122, 88bcb18; sha256 `5fa88bfe…891d`). Its `collect` step reads the reported runs (the E2 draw runs and their `mutation.json`, which records each draw's M1b thresholds; the screen runs; the E2 scope run; AV-min with its regrade lines at T_fit 1.25; the labeller; the diff baseline), matching each record to its unit by the pickle's SHA-256. Then:
1. **Counts by operator and zone, and by operator and dose:** cases; screen and screen-or-proxy rejections; AV-min outcomes; labeller groups.
2. **The cross counts the claim reads:** Y interior and the screen accepts (the hidden-information check passes a certified-invalid draw); Y interior and AV-min ACCEPT; not Y and AV-min REJECT.
3. **Onset intervals** of each detector per (draw, operator), over the clean twin and the doses: the onset lies in (lo, hi]; right-censored, left-open and not-monotone cases are marked.
4. **The AV-min against labeller onset gap,** as an interval in Hz, with its order.
5. Tested on the M1/M1b pilot (it reproduces the zone table) and on run 1's development records. Self-test OK on 2026-10-19.
6. **No dose-response model** [OWNER-30, approved 2026-10-22: v1 fits no dose-response model, with a one-line reason]. The reason: at v1's two doses on 6 draws the checks catch the planted fault almost always or almost never (the labeller's power 0.98-1.00 in the pilot; the original gate cannot see M1 by construction), so the logistic model's estimates would not be finite, and the zones, counts and onset intervals answer the same question without a model. TODO-27 is done (2026-10-20): `draw_types` is written, and AV-min's counts, cross counts and onsets count on valve_flow draws, with fixed draws apart. The diff baseline is a detector of its own (census_x's flags; its rate on clean twins is the false positive rate), on every admitted draw.

### 9.8 The labeller-free paired test

[OWNER-13, approved 2026-10-19: withdrawn.] Power between M1 and M1b was 0.98-1.00, so a gate that reads only agent-visible information is not tested by it. The optional trim-transform twin, planned for stage 2, is not run (1.2).

### 9.9 M8

Not run in H3b. By the owner's decision of 2026-10-21/22 (REPLAN, 999dacf line 191), v1 is the only report: there is no v2 and no stage 2. M8 is dropped and named as a limit of v1 [OWNER-30, approved 2026-10-22: M8 is off]. It had been moved to stage 2 (OD15 (3), taken 2026-10-17; re-plan item 1); no anchoring, pilot or doses exist, and `e2_reported.py` refuses M8. `klists_h3b.py`'s `M8_FRAME` is set to `"off"`, so no M8 list is derived (TODO-20, done 2026-10-22; 4.1).

---

## 10. Predictions

The re-plan (item 7) limits the cells to the scored items. **E2's headline prediction is scored as frozen here**, with its scope as fixed at this freeze, OD29 included, so it must be a cell. **The owner decided on 2026-10-19 (evening) that the headline cell is E2-1 alone:** M1 units at 1 and 2 Hz that the screen accepts and whose Y is interior (the part measured with the labeller, as the re-plan says). E2-2, E2-3 and their conjunction E2-H are reported beside it and are not the headline cell.

**The strict case, beside the headline cell (the owner, 2026-10-21).** M1's documents misstate the plant (50 Hz shown, a slower pump run), so E2-1 counts tasks whose shown information is false of the generator's world: a mixed case, like D1. Cell **E2-1b** counts the clean case: M1b units at 1 and 2 Hz in zones A and B (9.2), where the as-built deficit is inside the documented ISO 9906 2B tolerance, that the screen accepts and whose Y is interior. Their shown information is true (at 2 Hz, only to the threshold's precision) but does not settle the answer. By the owner's argument, no check from the generator's side can catch that; E2 tests one such check, the screen. E2-1b is reported beside the headline cell and does not replace it; the headline cell is still E2-1 alone. Its forecast is "at least one such unit", with probability 0.4, from development data only (0.3 until two reviews the same day; the predictions file, 8.1). Two unscored readings are printed beside it: the count without units near a threshold, and the interior-Y units the screen rejected.

### 10.1 The scoring rule

Fixed before any run. The full rule is the predictions file's section 2 (`paper/h3b/PREDICTIONS-H3B-STAGE1.md`, in the manifest); the items below summarise it:
1. **Cells:** each entry of 10.5 is one cell. No cell is disjunctive.
2. **Which result:** for a labeller cell, the Y reading of 5.3; for an AV-min cell, the decision at T_fit 1.25; for a screen cell, the screen's verdict.
3. **Budget voids:** an `undecided` label caused by the budget voids every cell that reads it, in either direction.
4. **Void reasons, listed:** the block did not run or did not finish by the cut-off; a run failed; a quantity was not computed; a defect found by the checklist.
5. **Report:** hits per confidence band (≤ 0.6, 0.65-0.75, ≥ 0.8) and in total; the Brier score over all scored cells; both again without the non-blind cells (10.3).
6. **The full rule,** as the cells need it, is the predictions file's section 2.

### 10.2 The defect checklist

Applied to every cell that a run reaches, hits included. A defect voids the cells it affects and is reported. The items are the predictions file's section 3.

### 10.3 Known before the freeze (not cells)

Read by H3b's writers, or seen summarised:
- the AV-min calibration, its diagnostics and every record (6.3, 6.6);
- A6 and A6b on the fresh block;
- the labeller's L12 smokes and the D3 recheck (5.7, 5.10);
- the M1/M1b pilot (run 1) and its zone table (9.2);
- run 2's development census and the development gate runs (H3a 11);
- the CLadder, survey, tsumego and documented-only results (3.5).

**Not known:** no reported k has been drawn by an H3b agent; no sealed output has been opened. Each writer's exposure is stated with the cells. Non-blind cells are scored and also reported without.

### 10.4 Construction checks CC-n

Reported pass or fail, never hits. A failure stops the block until the owner is asked. The checks are the predictions file's section 5.

### 10.5 The cells

The cells are the predictions file's section 6: 29 cells (E2 17, E3 8, E4 3, stage-1 CPU 1), among them E2's headline cell E2-1 and the strict-case cell E2-1b beside it. Its section 7 gives the cell count and its section 8 the bases. The cells file `cells-h3b-stage1.json` (`34320ab0…95b3`) holds them for the scorer. A second agent checked each cell (TODO-10, 15.1).

### 10.6 Scoring and the blind scorers

The scorers and their cells file are written without access to any output. A second agent checks them cell by cell. They are pushed before the first run they score. The scorer is `score_h3b.py` (`20cc4846…1067`), with the cells file `cells-h3b-stage1.json` (`34320ab0…95b3`); its reading of each cell is the predictions file's section 9. Both are at 15c42f9, in research main since 2026-10-24T23:31:52Z (PR #122, 8adbd33), and in the manifest (2.3).

---

## 11. Stage 1 (there is no stage 2)

### 11.1 The order

[OWNER-17, approved 2026-10-19: E3 Y, then E2 at 1 and 2 Hz, then E4 1-60, then E3 W at HEAD (OD26 with the re-plan's moves, and E2 before E4, revised 2026-10-19 evening so that the headline cell, E2-1, is known earlier)] The jobs builder's order and cost table, as `research/h3b_stage1.py plan` printed it on 2026-10-22 (opsbench master e416f1a, sha256 `a3c10f22…771f`; 15.1). Its costs come from measured units (11.4). Each scenario takes every unit and count at its own level:

| Step | Block | CPU-h, low | central | high | Running total, central |
|---|---|---|---|---|---|
| S1.1 | E3 Y: the labeller on the 46 draws | 14.2 | 17.4 | 20.2 | 17.4 |
| S1.2 | E3 O21 replacements: their Y at HEAD, and their census X and screens (H3a's code, run by the operator) | 0.0 | 10.0 | 29.9 | 27.5 |
| S1.3 | E2 at 2 and 1 Hz | 21.5 | 24.2 | 41.7 | 51.6 |
| S1.4 | E4 draws 1-60 | 12.3 | 17.2 | 32.6 | 68.9 |
| S1.5 | E3 W at HEAD | 1.2 | 3.8 | 7.3 | 72.6 |
| | **Stage 1** | **49.1** | **72.6** | **131.8** | |

- **The window.** The table is printed for the builder's default T_R′, Mon Oct 26 12:00Z. To the cut-off that is 6.96 days: 77, 139 or 244 CPU-h at the work plan's low, middle and high rates (11, 20 and 35 CPU-h a day). Stage 1's central 72.6 CPU-h leaves 4, 67 or 171. A PR opened by Sun Oct 25, 12:00Z gives T_R′ Mon Oct 26 00:00Z and half a day more (5.5, 10 or 17.5 CPU-h). H3a's full gate takes what stage 1 leaves (11.3).
- **E3 waits for unsealing** [OWNER-27]. S1.1, S1.2 and S1.5 need the E3 draws manifest, which the run operator writes after unsealing (`research/e3_manifest.py`; 7.1). Until then the loop runs S1.3 and S1.4. Once the manifest exists, the builder again puts the costly jobs in the table's order, E3 Y's first. So the table gives the order of the jobs, not a timetable.
- **S1.3 and S1.4 carry the bar items** (PLAN 1.5, items 5 and 4). S1.1 gives the certified-invalid rate.
- **E2 runs before E4** (OWNER-17, revised 2026-10-19 evening). E2 holds the headline cell (E2-1), and it is the core evidence for the strict reading of Claim 2 (its strict case is cell E2-1b, reported beside the headline cell; section 10); this order gives E2's results about 21 CPU-h sooner. E3 Y was put first because it could start before T_R′; under OWNER-27 it starts after unsealing.
- **What the replacements' screens cost depends on the mix** (the run operator's second and third checks of amendment 2, 2026-10-22 and 2026-10-23, from the screen times in H3a's `build_jobs.py`). A replacement's two screens take about 2.5 CPU-h for a double-fault station (8,850 s), about 0.1 for a single-fault station and about 0.2 for a train. How many replacements are double-fault stations is not known before the walk. So for 15-23 replacements, the screens take from about 1.5 CPU-h (15 single-fault stations) to about 57 (23 double-fault stations): at most about 5 if none is a double-fault station, and about 2.3-2.4 more for each one that is. The census X jobs, if any, come on top (7.5 item 4). S1.2 gives the whole step 0.0, 10.0 or 29.9 CPU-h (low, central and high), so the screens alone may take less than its central figure, if few replacements are double-fault stations, or nearly twice its high, if most are. They run on the operator's replacement runner, after unsealing, and count toward the window: if many are double-fault stations, the margin at the low rate is gone, while the middle rate still leaves room. Cell S1-1 leaves them out (8.4). The addendum of Sat Oct 24 gives the expected CPU by type.
- **No stage 2.** The builder's `STAGE2` list (S2.1-S2.5: E2f, E4 draws 61-100, W at 0bc65c2, the 0.5 Hz dose and M8; 44.2 CPU-h central) stays in its code, and its `stage2-jobs.json` is never run (1.2).

### 11.2 The cut-off and the slip rule

1. **Cut-off: Mon Nov 2, 11:00Z.** Each block reports its items in the fixed order, up to the first one not finished by the cut-off. What is unfinished is not reported: there is no stage 2 (1.2).
2. **The slip rule** [OWNER-18, approved 2026-10-19: OD27]. At the cut-off, it moves to Mon Nov 9, 11:00Z if:
   - fewer than 60 E4 items have finished (AV-min and every labeller job it queued); or
   - fewer than 2 E2 doses have every job finished.
3. **It reads finished-job counts only,** never results. Labeller job counts depend a little on results (a REJECT queues a labeller job); this is stated.

### 11.3 H3a's spill and full gate

1. **Unfinished H3a jobs keep the order of `JOBS-H3A.json`.** H3b may interleave them with its blocks (pausing one runner while the other runs), change worker counts or stop the run. It may not reorder, drop or add H3a jobs (H3a 9.6.1).
2. **The full gate yields first** (H3a 9.6.2). It runs after unsealing and after stage-1 step S1.5, E3 W at HEAD (the last block of OWNER-17's order), so after every H3b block. As built, the jobs builder builds no full-gate job, and its plan gives the full gate what stage 1 leaves ("H3a's full gate yields to stage 1 (9.6.2) and takes what is left"). The loop's `--other-work` option and the two runners' PAUSE files keep the runners from running at once (`research/h3b_stage1_loop.py`, step 1). [OWNER-33, approved 2026-10-22: the full gate starts when the H3b side gives word to the run operator after unsealing, after S1.5.] The owner's session tells the owner, who tells the run operator (H3a amendment 2, item 3; TODO-33, done).
   - **It also waits for the replacement runner** (amendment 2's item 3, as revised to the run operator's checks). The full gate starts only after the runner of the replacement jobs (`JOBS-H3A-REPL.json`, 3.7; 7.5 item 4) has ended, has been stopped on the owner's word, or has not been started. A replacement runner stopped for the full gate, or not yet started when it started, starts on the owner's word after the full gate's runner has ended or has been stopped (amendment 2, item 2.8). Both runners take the same lock on H3a's work folder, so a runner started while the other holds it would stop at once, with no one reading its console. The replacements' screens may still be running when the word to start the full gate comes: a double-fault station's screen takes about 4,200-4,600 s at each version.
   - **What item 3 replaces.** The operator brief starts the full gate right after unsealing. Item 3 replaces only that trigger: the full gate starts on the owner's word after S1.5, and it yields first (H3a 9.6.2). Its jobs file, `JOBS-H3A-FULL.json`, is unchanged.
3. In the middle and low cases the full gate is likely to finish only after the cut-off (H3a 9.6.3). Waiting for it after the cut-off: not run in H3b. By the owner's decision of 2026-10-21/22 (REPLAN, 999dacf line 191), v1 is the only report: there is no v2 and no stage 2. That wait is dropped and named as a limit of v1: if the full gate has not finished by the cut-off, analysis 7 of 7.4 and the gate-tol readings (6.7) of W and E3 are not in v1, and only their floor readings are.
4. **The spill at H3b** (TODO-4, done 2026-10-22; 3.2): none. H3a's sealed census X and screen runs have ended, with 0 pending and 0 failed in each block, and the runner has ended (the run operator's handover of 2026-10-22, read from its run log at e373806, that commit as the run operator reported to the owner, who passed it on; 3.1). H3a's full gate starts only after unsealing (item 2; section 12), so it is not part of this count.

### 11.4 The jobs builder and the counter

Built: `research/h3b_stage1.py` (`plan`, `jobs`, `count`) and its run loop `research/h3b_stage1_loop.py`, opsbench PRs #29 and #30, master e416f1a (15.1). As this section asked, it:
- builds every stage-1 job from the list files and their digests, in the order of 11.1;
- carries the measured unit costs: AV-min about 590 CPU-s per counted draw (A8 at the frozen commit); the labeller from the L12 smokes (5.7); the screen from the M1/M1b pilot's records, 434 CPU-s a screen (this draft first named H3a 9.1 as the source);
- checks that every AV-min decision is graded at T_fit 1.25 (6.4);
- counts finished jobs for the slip rule (11.2). That counting is unchanged: it reads finished-job counts only;
- writes, for each step, the CPU-h of its jobs (`steps[].cpu_h`, the CPU of each job's finishing attempt). Cell S1-1 reads the sum of `cpu_h` over S1.1-S1.5, and is void unless every one of these steps finished, with E3 Y on 46 draws and W on 23 kept draws (D11 of TODO-10's check; the predictions file, sections 8.4 and 9).

### 11.5 No stage 2 and no E3 extension

Not run in H3b. By the owner's decision of 2026-10-21/22 (REPLAN, 999dacf line 191), v1 is the only report: there is no v2 and no stage 2. The E3 extension is dropped and named as a limit of v1 [OWNER-30, approved 2026-10-22: the E3 extension is "none", OD28's listed alternative; OWNER-19 is superseded].
- OWNER-19 had approved a prefix of the E3-sub order after the subsample and the replacements, capped at 75 k (about 106-126 CPU-h). With nothing found, it would have lowered HEAD's bound from 14.8 % to about 4.8 %. v1 reports the bound from the 23 subsample k: 14.8 % if nothing is found.
- No stage-2 block, pooled analysis or v2 cut-off exists. Every design that this draft placed in stage 2 is dropped (1.2).

---

## 12. Unsealing H3a

The sealed folders of H3a 7.1 are opened only by H3a 7.7, after the H3b entry is public and captured. H3b changes nothing in that rule. In particular:
- E3 analyses that read census X, the screens or the full gate run only after unsealing;
- the check of each E3 Y task.pkl against its census X copy (7.1 item 5) runs after unsealing, before any E3 Y job;
- H3a's full gate starts after unsealing (H3a O5b).

---

## 13. Release

1. **D7, what is released with v1** [OWNER-7, approved 2026-10-19: (b): certificates and the verifier (CLadder after Nov 10, 12:00Z), pump certificates with both worlds' exports and a standalone checker, opsim and the grading code `--verify` needs, and the H3a and H3b files; generators and truth stay private. Fallback (a), without opsim]. It cannot be undone. The package is due by the authors' copy.
2. **CLadder:** nothing item-level in public before **2026-11-10T12:00:00Z** (H3a O18). The authors get the preprint at least 7 days before it is public. Until then the public entry names "an external case-study protocol", never CLadder.
3. **The Reasoning Gym tsumego audit:** no item-level claim in public before **2026-11-10** (the owner's change of 2026-10-19; `../external/reasoning-gym-tsumego/PROTOCOL.md` section 13's dated note, research PR #118). The preprint reaches its authors at least 7 days before it is public. Before then, aggregates only.
4. **The v1 scope** [OWNER-9, approved 2026-10-19: OD17 (a), as changed by the re-plan]: the full gate only as H3a 9.6.1 allows, with the screen standing in; bar item 1 restated without the dropped severity number; F4/M5 not in v1 (1.2); the within-model cross-check closed as answered by DB.
5. **D2** [OWNER-8, approved 2026-10-19: close it; report four results beside the claim: wide interior, narrow threshold tie, DC's A(b) misfit, and the distractor_only flag].
6. **The D4 outline** [OWNER-6, approved 2026-10-19: (a) 8 pages plus an appendix, with a claim-evidence map and one main number per experiment].

---

## 14. Protocols cited, not registered here

### 14.1 The external case study

CLadder: the protocol and hashes of H3a 8.1, unchanged at research main f0f1ac4 (rechecked 2026-10-19):

| File | SHA-256 |
|---|---|
| `external/cladder/FREEZE-HASHES.txt` | `6b7ef1463d6378c5dabf33d8fab4a9b9da46b859d01dbbd85c8051fde30a48b2` |
| `external/cladder/PROTOCOL-draft.md` | `a045c3904714cf863f1ac74e6716974eaa2f3eb97a321b9e5975745fb72eb4da` |
| `external/cladder/RUN-CONFIRM.md` | `d21b37c19ce4407ba41296891bcd481b10b0224ef6a12a0aaa0ca536321a7db3` |
| `external/cladder/RESULTS-CONFIRM-2026-10-12.md` | `1b404b0d31f433a7398eeba1267ea81916cab18c5572f1b571451a39eb0670bc` |

The statement H3a 7.9 requires is 3.5. H3b adds nothing to the protocol.

### 14.2 The E5(a) survey protocol

As H3a 8.2 (O10): `survey-e5a/PROTOCOL.md`, SHA-256 `93a6a7f79eaa9fdd4543825da235d8969e6336badc5178bb910ab62b7666ff90`, unchanged at research main f0f1ac4. No change.

### 14.3 Other protocols H3b cites

- **The Reasoning Gym tsumego audit** (re-plan item 8). `external/reasoning-gym-tsumego/PROTOCOL.md`, SHA-256 `2895986198f83ae63aef89717b3ab44977d61b73e218d07b46f29ce7886a08cb` as frozen on 2026-10-19 (8738014, 420962e, c3e22e8; at f0f1ac4); with section 13's dated embargo note (dd9372e, PR #118), `b9ab3868160212962c02bc9fe21ca9d4d013e8344085eb8f71597f99cc8dee84`, the bytes the manifest lists. Confirmatory results `RESULTS-CONFIRM-2026-10-19.md`: `9252ae32…5480` at f80394c, and `11a47efe…d6df` with the same note (dd9372e), the bytes the manifest lists. Cited because its results were known when H3b was written (3.5); it ran under its own protocol.
- **The AV-min calibration's predictions and results** (6.3): pre-registered on their own, before the run.
- **The documented-only study** (`../pilots/LABELLER-DOCONLY-PREDICTIONS-2026-10-15.md`, SHA-256 `e02ccc4e…b748` with addenda 9 and 10 (f0f1ac4); `a4cd0ec1…46e4` with addendum 11 (PR #144, 72d7d59), the bytes the manifest lists): it validated the labeller's documented setting (17 of 22).
- **MuSR:** no MuSR protocol was frozen; H3b cites none.
- [TODO-29, done: as 2.3.] The manifest lists the tsumego protocol and its confirmatory results as `external-audit/PROTOCOL.md` and `external-audit/RESULTS-CONFIRM.md`, and the documented-only predictions as `pilots/LABELLER-DOCONLY-PREDICTIONS-2026-10-15.md`, each in the version with its latest dated note above.

---

## 15. Before the freeze: builds and checks

### 15.1 The builds

| Item | Where | Commit | Status |
|---|---|---|---|
| Labeller package d014493748e7 (L1-L6) | opsbench master | 32e330c (PR #27) | merged |
| AV-min frozen commit (A2-A5) | opsbench master | 46a5e82, merged as 7e1dd8e (PR #28) | merged |
| Shared module, L9, E4 extractor, A14, A16, E2c, E2e, E2d, S1, E4a | opsbench master (PR #29) | 534c23c, merged as 1b7f921 | merged; S1's order and regrades, and E2d and E4a, changed in PR #30 (merged as e416f1a) |
| Analysis scripts (E2g, E3c, E4d, `outcomes.py`) and the E4c draft | research main (PR #120); changed on `claude/h3b-predictions` (PR #122) | 82ddde8; 88bcb18; a787442 | merged; changes in PR #122, among them TODO-28's row "AV-min's world" in `outcomes.py` and `e4_analysis.py` (a787442, 2026-10-22); PR #122 merged into research main at 2026-10-24T23:31:52Z as 8adbd33 (head 15c42f9) |
| AV-min frozen record (A9, A12, A13, A15) | research main (PR #119); worded for publication on `claude/h3b-prereg` (2026-10-22, sha256 `dda5c393…6325`) | 4b5b3f0 (and 0fcd161, 860642b, SESSIONS.md) | merged; the wording change merges with this PR |
| k lists (R1), X weights (E3c-1), margin curves (L8), zones (E2b), labeller record, sessions | research main | f0f1ac4 | merged; `klists_h3b.py` changed by TODO-20 (2026-10-22) with the same bytes on `claude/h3b-predictions` (a787442) and `claude/h3b-prereg` (d3725bb) |
| E4 scope tool (E4a): `research/e4_scope.py` | opsbench master (PRs #29 and #30) | 9dbc50e and 7e7cf74, merged as e416f1a | merged |
| E2 screen runner (E2d): `research/e2_screen.py` | opsbench master (PRs #29 and #30) | 534c23c and 7e7cf74, merged as e416f1a | merged |
| Draw step for E4: `e4_scope.py draw` | opsbench master | as E4a | merged |
| E3 draws manifest writer (OWNER-27): `research/e3_manifest.py` | opsbench master (PR #31), from `claude/h3b-e3-manifest` on master e416f1a | 1c485e4, then 5376964, merged as 1bb1760 | merged on 2026-10-22 (TODO-13). 1bb1760's tree is 5376964's (`c1bcb58c4636346c6de22f67b731fd688a4240c9`), so every file has the same bytes at both commits (checked with git, 2026-10-22). The writer's sha256 is `73623c048b5dc4523b94a468d64ffb053da9119dd80df4a6650562bf2b5bd85f` (34,859 bytes) at 5376964 and 1bb1760, and its test file `tests/test_e3_manifest.py` has `99178eae8acf9470aa215ac17885a9615b1c6feba6dccb7796af295ab57ef94a` (22,038 bytes). 5376964 (2026-10-22) changes only these two files: `timing.jsonl` is read as text and only its "no clean draw" lines are parsed, the docstring says exactly what is parsed, and the tests need a short `--basetemp` on Windows. Its 16 tests passed at 5376964; at 1c485e4 (`cdaf9ee6…25de`, 33,052 bytes; tests `ec38daa1…9073`) its 15 tests and the jobs builder's 26 passed (fake dev-e2 k in a temporary folder, 2026-10-22). H3a amendment 2 fixes this code at 1bb1760, with its reads and command line (3.6 item 3). More tests, as test evidence only and not a condition of anything: `claude/e3-manifest-tests` at ed4f02b (2026-10-22, on c13ebe0) changes, compared with 1bb1760, only the test file (sha256 `72fd1f6860bfb23cb8398fe1ef0a5be369ae1db71a2cf1df90ff952aea3fe245`, 33,616 bytes), so the writer there has 1bb1760's bytes; merged into master by PR #32 as bd96ffa (2026-10-23T00:15:53Z). Its 20 tests are the 16 of 5376964 and four new ones: H3a's layout (23 subsample k in five census runs at each version), a stop in the write phase, a 0bc65c2 draw of another archetype, and the real `-B -P` command line with `--help` in a new process. They and the jobs builder's 26 passed at ed4f02b (fake dev-e2 k in a temporary folder, 2026-10-22). Its parent, c13ebe0, also changed the writer's docstring; ed4f02b undoes that change. The writer has never run on census folders |
| Jobs builder, counter and run loop (S1): `research/h3b_stage1.py`, `research/h3b_stage1_loop.py` | opsbench master (PRs #29 and #30) | 9dbc50e, 534c23c, 2797f94 and 7e7cf74, merged as e416f1a | merged |
| Cells and scorers (P1) | research `claude/h3b-predictions` (PR #122) | a787442, then 15c42f9 | merged: PR #122 merged into research main at 2026-10-24T23:31:52Z as 8adbd33 (head 15c42f9). Drafted, 29 cells with E2-1b (2026-10-21; its review fixes the same day, confidence 0.4; wording for publication 2026-10-22, no cell or pin moved; re-pinned the same day after TODO-28 and TODO-20, no cell, band or confidence moved). The second agent's check (TODO-10, 2026-10-22) found 13 defects (D1-D13) in 17 of the 29 cells; 15c42f9 fixes all 13 the same day. Four of the scorer's readings changed (`fired_by` in E2-O4 to E2-O11, E4-3's high reading, E3-WH void unless the kept set holds 23 k, S1-1 read from the S1 counter as built) and six confidences (E2-2 0.85, E2-3 0.7, E2-O4 0.8, E2-O9 and E2-O11 0.6, E3-XHn 0.85); no band and no pin moved. At 15c42f9: `cells-h3b-stage1.json` `34320ab0…95b3`, `score_h3b.py` `20cc4846…1067`, `PREDICTIONS-H3B-STAGE1.md` `6a0850a1…5397` |
| `OPSBENCH-H3B-COMMIT.txt` | opsbench master | bd96ffa (tree `d158b54a…`) | written at the freeze (research afb4f93, 2026-10-25; TODO-21); frozen worktree `_work/opsbench-h3b` |

**The wrappers at bc00aa1** (`git show bc00aa1:<path> | sha256sum`):

| File | Bytes | SHA-256 |
|---|---|---|
| `research/reported_k.py` | 23,520 | `5cce062b3368f482ee2078be82312054b744e054544bc2fb6d8b557526bd0ba2` |
| `research/labeller_reported.py` | 28,254 | `c73f55d7ceabf351bfd79f74f8b299f7e57b96355429d68b6692e6e811fd1958` |
| `research/avmin_hypothesis.py` | 5,956 | `5ed88390053cad3bbb2c0f69481fc6b839ba84dab0f24bd7534ad9d9527dc513` |
| `research/avmin_reported.py` | 39,338 | `cd31475ec0dbae1533433108f84ba736280b2d05a0079514de915c31b1d275ec` |
| `research/e2_reported.py` | 29,655 | `47fce11451995ba424b6a677ab825debb77bbf4e6eb25be443221b188d82c8de` |
| `research/e2_census.py` | 20,413 | `ed00c8283c2416006b63bddb5a1d483ed09f220256dba9e7021e791b16376b75` |
| `tests/test_reported_k.py` | 17,198 | `19d9a29f8d4855464a2af62a6131950ca58133ac9f45bf663d4d44bc06175f05` |
| `tests/test_labeller_reported.py` | 30,821 | `4652af740868149af82853d09964139e8f94eaee993f0a6e2dcc5ad6fa334443` |
| `tests/test_avmin_reported.py` | 26,008 | `a65340260bf5d9eb48aedec308451860b8fbb54fa7512379ce33ada5732fb7c3` |
| `tests/test_e2_reported.py` | 17,675 | `002c32916590a24b4d3345057df9347e2757e76817454de9e5dc248eebf2d04e` |
| `tests/test_e2_census.py` | 11,428 | `d154b5ada4f760d74ffdabcf89ea66379f09f3f9e7c839c4b1230bea88c43afe` |

The six wrappers and their five test files are byte-identical at bc00aa1 and at master e416f1a (an empty `git diff`, 2026-10-22).

**The stage-1 files at e416f1a** (`git -c core.autocrlf=false show e416f1a:<path> | sha256sum`, 2026-10-22):

| File | Bytes | SHA-256 |
|---|---|---|
| `research/e2_screen.py` | 29,578 | `81f39ab1e062745531e745b3ae6ea7344030d24342db826a180ac252d0b89828` |
| `research/e4_scope.py` | 34,076 | `ce67a5d5cf7209b58691492e0e95eecebb3a597fbe33351a51fd5e2ab4d2160c` |
| `research/h3b_stage1.py` | 84,587 | `a3c10f22a3161d9e97b8318437ec1ea9aa066e9a302d6edb395ce88eb8a0771f` |
| `research/h3b_stage1_loop.py` | 24,621 | `d6f977592f29359aa1730ffda842780ad13f0d352e9baaa9cbd25d8976c594af` |

**The research scripts and records** (`git show <commit>:opsbench/paper/h3b/<file> | sha256sum`):

| File | Commit | SHA-256 |
|---|---|---|
| `klists_h3b.py` | a787442 (`claude/h3b-predictions`) and d3725bb (`claude/h3b-prereg`), the same bytes; f0f1ac4 had `da64fd4a…64ab` | `e051b8ff4f710c4326dea5e766fd45e39b1d47e55c62f419ccc31be84c5a19e7` |
| `xweights.py` | f0f1ac4 | `560e94de0eab5b7c55b285db1aa2a431e69aa7197fb8c282d4e19e30245f8175` |
| `margin_curves.py` | f0f1ac4 | `ce2edc0d67f2cfd110512a4da66c8ed90544c83ff73817eb8be41fa97ef55239` |
| `e2_zones.py` | f0f1ac4 | `d40fb82016722c33ec9e6988f2fd35d349c75aac7eae4a03096e7ed015ed2ac9` |
| `E2-DOSE-ZONES.md` | f0f1ac4 | `e4ed4005d4ea62a495ab63ec9a5d112e05f5a3dbdbffa4f5b6d33d5a1badc904` |
| `LABELLER-H3B-FROZEN.md` | f0f1ac4 | `d3d0f3013860472ac5c8d21d7fe725ce643543a8e08af5a9efdda62e664d8a6b` |
| `outcomes.py` | a787442 (88bcb18 had `ae481d50…947c`) | `f561bc90f7d8ff9c8385616be88b774db0a8aa802183c0f74a376eb04d93f9f7` |
| `e2_analysis.py` | 88bcb18 | `5fa88bfe317b9a184bdf00ff1bf347dda0e5b00d9dce3d3cdbbb669192d3891d` |
| `e3_analyses.py` | 88bcb18 | `d374f09ae2bff40d8b208defbece15b9cf581bb8a77f6c97ed63151aca9db927` |
| `e4_analysis.py` | a787442 (88bcb18 had `4a18ff3f…73f4`) | `8ce4709cad4d8bb56231d5ef6f4fa5ae7d3e05d6552b15a777e561d4367585cf` |
| `cells-h3b-stage1.json` | 15c42f9 (a787442 had `3706de39…d700`; 703f9c8 had `2c17b2d1…0b34`) | `34320ab00a24efc3682381cc78375ad2240fb4dd99ae115f91091833551d95b3` |
| `score_h3b.py` | 15c42f9 (a787442 and 703f9c8 had `c5d4834e…7651`) | `20cc4846a896329e00b763e62cdb6c7254943d0f1cddbaf074c694ca82c91067` |
| `PREDICTIONS-H3B-STAGE1.md` | 15c42f9 (a787442 had `36edb180…17b4`) | `6a0850a1869aae2dae6fb2d354d616adcc6acd5b0361ce35640144cf85bb5397` |
| `E4-BOUNDARY-RULE-DRAFT.md` | 82ddde8 | `e7bd37f2a65e79c5b80ccb5f70a189646776e7eb990551e4f7005df67a608cc5` |
| `AVMIN-H3B-FROZEN.md` | `claude/h3b-prereg`, 2026-10-22 (4b5b3f0 worded for publication) | `dda5c393593303ea69cb35bd4c26eda7b7044ada4bf0ef91277f06e0c9796325` |

These are the values on 2026-10-19, except where a row names a later commit or date. At 15c42f9 the other scripts of `claude/h3b-predictions` (`outcomes.py`, `e2_analysis.py`, `e3_analyses.py`, `e4_analysis.py`, `e2_zones.py`, `xweights.py`, `margin_curves.py` and `klists_h3b.py`) still have the bytes given here (2026-10-22). The freeze lists the values at the merge commits.

### 15.2 The pin checks

At the freeze, the owner's session re-checks every pinned hash (TODO-23, done 2026-10-25; the results follow the list):
- the H3a hash and the `FREEZE-H3A.sha256` lines this record relies on: `paper/h3a/klists.py` (`7ca044a6…c7fc`, the pin in `klists_h3b.py`, `xweights.py` and `walk_e3.py`);
- the labeller package's six hashes (5.1);
- AV-min's object ids, SHA-256 values, archive hashes and agentview_hash (6.5), and `gate_run.py`'s SHA-256;
- the wrappers' hashes at their merge commit, and the extractor's pin inside `labeller_reported.py`;
- the `paper/h3b/` scripts.

**The results (2026-10-25, on the merged files of af90b3b and on opsbench bd96ffa): every pin matches.**
- **AV-min:** the object ids and trees of `AVMIN-H3B-FROZEN.md` 2.8; the three archive hashes of its 2.4 (`1a7f75d3…`, `5f7384e6…`, `d34f19d7…`; 63 and 39 files), with git 2.54.0.windows.1; agentview_hash `24a30bce…55db` over 39 files, by Appendix A's script.
- **The pins inside the scripts:** the `klists.py` pin `7ca044a6…` in `klists_h3b.py`, `xweights.py` and `walk_e3.py`; the extractor pin in `labeller_reported.py`; the cells file's seven pins, which equal `klists_h3b.py`, `xweights.py`, `e2_zones.py`, `outcomes.py`, `e2_analysis.py`, `e3_analyses.py` and `e4_analysis.py`.
- **Every file the manifest lists,** outside the H3a group, hashed again and compared with the value this record cites: all match. One citation had a typo in its last four characters and is fixed (`SUBSAMPLE-EXT.json`, `5db18cf2…e031`; TODO-7, 3.7, 7.5 item 5). The H3a group's hand-over copies are not pins of this list: the owner's session hashes each of them before `filelist` and compares it with 3.1's table and TODO-7's values (2.3). A copy that differs holds the freeze. Checked on 2026-10-25 at 00:42Z: all seven copies have the SHA-256 of 3.1's table or TODO-7 (the H3b run log).

### 15.3 The smokes and development runs

| Run | When (EDT) | CPU-h | Folder | Counts toward amendment 1's cap |
|---|---|---|---|---|
| A6, fresh block at 703108f | see `RESULTS-AVMIN-H3B-A6-2026-10-17.md` | 3.44 | `D:\worldparts-data\avmin\runs\h3b-a6-fresh-20261017` | no (before T_R) |
| A6b, fresh block at 46a5e82 | Oct 18, 13:01-14:24 | 3.78 | `…\avmin\runs\h3b-a6b-fresh-20261018-k*` | no |
| L12 labeller smokes (7 runs) | Oct 17 | 3.27 | `…\labeller\runs\h3b-l12-20261017-<name>` | no |
| A8 calibration | Oct 18, 19:14 - Oct 19, 00:15 | 4.93 | `…\avmin\runs\h3b-a8-calibration-20261018` | no |
| A11 diagnostics | Oct 19, 00:19-04:10 | 7.96 | `…\avmin\diagnostics\h3b-a11-diagnostics-20261019` | no |
| A14 smoke: `avmin_reported.py`'s development switch on k13120 and k13088 | Oct 19, 17:46-17:49 and 18:11-18:17 | about 0.2 | `…\avmin\runs\a14-dev-repro-20261019` | no (before T_R) |
| E2c smokes: `e2_reported.py` on dev-e2 (M1 at 1 and 2 Hz, M1b at 2 Hz) | Oct 19, about 17:58 | seconds | `…\mutation\dev-e2\e2c-smoke-{m1-1hz,m1-2hz,m1b-2hz}` | no (before T_R) |
| E2e smoke: `e2_census.py` on dev-e2 (M1 at 2 Hz) | Oct 19, about 18:05 | seconds | `…\mutation\dev-e2\e2e-smoke-m1-2hz` | no (before T_R) |
| E2d smoke: `e2_screen.py` on dev-e2 k14002 (the clean twin and M1b at 2 Hz), exit 0 | Oct 19, 19:33-19:39 | 0.19 (331 + 368 CPU-s) | `…\mutation\dev-e2\e2screen-smoke-20261019` | no (before T_R) |
| L9 smoke | none before the freeze: the first labeller job of stage 1 serves as it [OWNER-31]. A development smoke that the owner approved on 2026-10-22 stopped before it started, because the wrapper as built takes no labeller development k (TODO-26) | — | — | no (a reported run) |
| E2f development tests, M8 pilot | not run: there is no stage 2 (1.2) | — | — | — |

Every run is on development k only. The wrapper smokes, about 0.4 CPU-h in all, ran before H3a's T_R (Tue Oct 20, 12:00Z), so they paused nothing and do not count toward amendment 1's cap (reading R6; 3.6). OD5 approved A6, L12 and A8; the owner approved the diagnostics up to 14 CPU-h (2026-10-18).

### 15.4 The self-tests

Run on 2026-10-19 for this draft, with `D:/worldparts-data/mutation/venv-branch/Scripts/python.exe -B -P`, one BLAS thread, scratch folders outside the repo:

| Script | Result |
|---|---|
| `klists_h3b.py selftest` | OK (fake beacons; klists.py pin checked; `M8_FRAME` "stations"; KAT_FIXED and KAT_DIGEST matched) |
| `xweights.py selftest` | OK (fake inputs; klists.py pin checked) |
| `margin_curves.py selftest` | OK |
| `e2_zones.py selftest` | OK (zone rule; the pilot's table reproduced) |
| `outcomes.py selftest` | OK (`cp` and `plant_type` copies pinned; Y, W, Z readings) |
| `e2_analysis.py selftest` | OK (onset and gap rules; a fake run; the pilot reproduced) |
| `e3_analyses.py selftest` | OK (fake inputs, development k only) |
| `e4_analysis.py selftest` | OK (fake inputs; development records of b6m, A6b and A8) |
| opsbench wrapper tests at bc00aa1 (5 files) | 77 passed (stubs, fake dev-e2 k lists) |

Rerun on 2026-10-22, after the wording change of that day, on the files of `claude/h3b-predictions` at 703f9c8, with `-I -B`, on fixtures only (`e2_zones.py` with its pilot group skipped; `e2_analysis.py` and `e4_analysis.py` with `--no-dev`): all nine OK, `score_h3b.py selftest` included (hit scenario 29 of 29, Brier 0.0715; void scenario 15 void cells).

Rerun later on 2026-10-22, after TODO-28 and TODO-20, on the files of `claude/h3b-predictions` at a787442, and on `klists_h3b.py` of this branch (d3725bb, the same bytes), with `-I -B`, in one Python start, on fixtures only (`e2_zones.py` with its pilot group skipped; `e2_analysis.py` and `e4_analysis.py` with the development switch off, as `--no-dev`): all OK.
- `outcomes.py` and `e4_analysis.py` include the cases of the new row "AV-min's world" (5.3, 8.4).
- `klists_h3b.py`, in both worktrees: `M8_FRAME` "off", the klists.py pin `7ca044a6…`, KAT_FIXED `28c2ac5b…` and the new KAT_DIGEST `c5901759…` matched.
- `score_h3b.py selftest`: hit scenario 29 of 29, Brier 0.0715, expected misses 7.05; void scenario 15 void cells; E2-1b's reader fixture OK. The cells file's seven pins equal the files of a787442.

Rerun again on 2026-10-22, after TODO-10's fixes, on the files of `claude/h3b-predictions` at 15c42f9, with `-I -B`, in one Python start, on fixtures only (`e2_zones.py` with its pilot group skipped; `e2_analysis.py` and `e4_analysis.py` with the development switch off, as `--no-dev`): all nine OK. `klists_h3b.py` has the same bytes on this branch (`e051b8ff…19e7`).
- `outcomes.py`, `e3_analyses.py`, `e4_analysis.py`, `xweights.py` and `margin_curves.py`: OK; `e2_zones.py`: OK, the pilot table skipped; `e2_analysis.py`: OK, the pilot reproduced; `klists_h3b.py`: OK, `M8_FRAME` "off", KAT_FIXED `28c2ac5b…` and KAT_DIGEST `c5901759…` matched.
- `score_h3b.py selftest`: hit scenario 29 of 29, Brier 0.0744, expected misses 7.15; void scenario 15 void cells; E2-1b's reader fixture OK; the TODO-10 fixtures OK (D1 `fired_by`, D2 E4-3's high reading, D4 E3-WH's kept set, D11 S1-1 from the counter).
- The cells file's seven pins equal the files of 15c42f9.

**Rerun on freeze day, 2026-10-25 (TODO-23, done),** on the merged files of this branch (af90b3b; the freeze commit changes no script, so these are the freeze commit's files), with `-I -B`, in one Python start, on fixtures only (`e2_zones.py` with its pilot group skipped; `e2_analysis.py` and `e4_analysis.py` with `--no-dev`). Their outputs are in Appendix B.
- `klists_h3b.py`, `xweights.py`, `margin_curves.py`, `e2_zones.py` (the pilot group skipped), `outcomes.py`, `e2_analysis.py`, `e3_analyses.py` and `e4_analysis.py`: OK. `klists_h3b.py` and `xweights.py` checked the `klists.py` pin `7ca044a6…`; `klists_h3b.py` has `M8_FRAME` "off", KAT_FIXED `28c2ac5b…` and KAT_DIGEST `c5901759…`.
- `score_h3b.py selftest`: OK. Hit scenario 29 of 29, Brier 0.0744, expected misses 7.15; void scenario 15 void cells; unpinned files: none.
- `walk_e3.py selftest`: 92 PASS, 0 FAIL.
- **The opsbench tests in the frozen worktree** `_work/opsbench-h3b` at bd96ffa (15.5), with `-B -p no:cacheprovider` and a `--basetemp` outside the worktree: 135 passed, 0 failed (the 77 wrapper tests of five files, `test_h3b_stage1.py`, `test_h3b_stage1_loop.py` and `test_e3_manifest.py`). Afterwards `git status --porcelain --ignored` in the worktree was empty.

### 15.5 Exports and controls

- **E2's draws and its diff baseline** run from the HEAD export `src-6613304` (H3a 5.1). The wrappers check its commit, tree and every blob at each call, and fence it read-only.
- **AV-min's reported runs** use an opsbench checkout whose code trees equal the frozen commit's (6.5).
- **The census code** is byte for byte H3a 5.2's.
- **Controls:** E2's planted defect is the positive case of each mutated draw, and its clean twin the negative.
- **The stage-1 run commit** (TODO-21, done 2026-10-25): opsbench bd96ffa3c1cff1ff00f3c04ad89d1b5726400c8d (tree `d158b54a7c114dda3d6821e2d608e21cbc388d53`; archive hash `1f10e2d17c41bb80956bbdde2f0105470ba44775d7c5bf919ad84fd86a446a12`, git 2.54.0.windows.1), in `paper/h3b/OPSBENCH-H3B-COMMIT.txt` (sha256 `dfb6ef30…46c6`). Stage 1 runs from the frozen worktree `_work/opsbench-h3b`, detached at that commit. It is never edited, and it is removed only after stage 1, the replacement runs and the full gate have ended (as H3a 10.3). Every opsbench file the manifest lists has the same bytes there as at the commit this record cites for it.

### 15.6 The round and timing checks

- `klists_h3b.py tr`, `round` and `check-public` are covered by its self-test on fake inputs (4.5).
- **The jobs builder's timing checks.** The builder and the loop have no development path, only a test switch on fake dev-e2 k lists (opsbench `tests/test_h3b_stage1.py` and `tests/test_h3b_stage1_loop.py`). The cost table of 11.1 is built from units measured on development runs (A8, the L12 smokes, the M1/M1b pilot). [TODO-9, settled 2026-10-25: on the owner's word of 2026-10-25, 01:08Z, that table counts as 15.6's timing check on development k (as H3a 10.9).]

---

## 16. The owner's decisions

| # | Choice | Decision | Alternative, not taken |
|---|---|---|---|
| OD1 | How AV-min takes the documented table | **(b)**, 2026-10-17 | (a) both bands on every DOL task; (c) wide-primary |
| OD2 | AV-min's primary margin | **(c)** per claim, on the expected Δχ², 2026-10-17 | (a) observed Δχ²; (b) expected only; (d) ln 3 |
| OD3 | Labeller version | **(B)**, 2026-10-17; defects 1 and 4 fixed too | (A) unchanged; (C) with M8 |
| OD4 | Addendum 10 | **(a)**, 2026-10-17 | (b) freeze unfixed code |
| OD5 | CPU for A6, L12 and A8 | **Yes to all three, 3 workers while away**, 2026-10-17 | 1 worker |
| OD6 | Labeller hash before AV-min outputs | **Strict**, 2026-10-17 | Loose |
| OD7 | DET_W | **(a)** 0.2, BORDER_W 0.02, MARGIN_W 0.05 | (b) calibrate |
| OD8 | Calibration | **N = 30; grid {1.25, 1.5, 2, 3}; no floor; cap 3** | N = 20 or 25; another grid |
| OD9 | Section 19's open choices | **Freeze as built** | Change any now |
| OD10 | PC restart | **In the daytime, Oct 18 or 19** | Wait |
| OD11 | The precondition's block | **(c), with (a) as the check**, as the calibration's rules apply it; in force by 2026-10-17 05:57 EDT (a463759), and in the calibration's rules at b456c85 (2026-10-18 12:00 EDT), before the run; this wording approved by the owner on 2026-10-22 (TODO-32) | (a) or (b) alone |
| OD12 | Development runs under H3a 9.4.3 | **(b)** (amendment 1), 2026-10-17 | (a) as written |
| OD13 | D4 outline | [OWNER-6, approved 2026-10-19: (a)] | (b) long report; (c) defer |
| OD14 | D7 | [OWNER-7, approved 2026-10-19: (b), fallback (a)] | (c) everything; (d) reviewer-only |
| OD15 | M8 | **Dropped (no stage 2)**, 2026-10-22 [OWNER-30]. Taken first as (3) stage 2, 2026-10-17 (amendment 1; re-plan item 1, 2026-10-19) | (1) build now; (2) without the labeller |
| OD16 | D2 | [OWNER-8, approved 2026-10-19: (a) close] | (b) keep open; (c) narrow |
| OD17 | v1 scope | [OWNER-9, approved 2026-10-19: (a), as changed by the re-plan] | (b); (c) |
| OD18 | E2 doses | [OWNER-10, approved 2026-10-19: {0.5, 1, 2} Hz; 0.5 Hz in stage 2]. With no stage 2, 0.5 Hz is not run (1.2) | {1, 2, 3}; per-draw doses |
| OD19 | E2 admission | [OWNER-11, approved 2026-10-19: yes] | No, admission reported per draw |
| OD20 | E2's gate stand-in | [OWNER-12, approved 2026-10-19: the screen alone] | Screen plus proxy |
| OD21 | Labeller-free paired test | [OWNER-13, approved 2026-10-19: withdrawn] | — |
| OD22 | Gold tolerance | [OWNER-14, approved 2026-10-19: the 10-12 rule] | A tol stage (30-100 CPU-h) |
| OD23 | Boundary cases | [OWNER-15, approved 2026-10-19: raw rate primary; a third row, never pooled] | Pool as false or justified |
| OD24 | Z in the Y-and-Z count | [OWNER-16, approved 2026-10-19: the screen] | Only draws the full gate admits |
| OD25 | Labeller budgets and readings | **15 trains, 20 stations; second-answers reading in stage 1; Y before the leak step; lower bound where the budget binds**, 2026-10-17 | 15 for all; 30 |
| OD26 | Stage-1 order | [OWNER-17, approved 2026-10-19: E3 Y, then E2 at 1 and 2 Hz, then E4 1-60, then E3 W at HEAD (OD26 with the re-plan's moves, and E2 before E4, revised 2026-10-19 evening so that the headline cell, E2-1, is known earlier)] | The PLAN's order |
| OD27 | Slip rule | [OWNER-18, approved 2026-10-19: 60 E4 items or 2 E2 doses] | AV-min jobs only |
| OD28 | Stage-2 E3 extension | **None**, 2026-10-22 [OWNER-30]. [OWNER-19, approved 2026-10-19: 75 k cap] is superseded | 75 k (OWNER-19); 50 k |
| OD29 | Plant-type exclusions | **Yes: exclude "station, mixed", "station, every pump DOL", "DOL train, fixed"**, 2026-10-19 | Keep everything |
| OD30 | D5 workers and restart | [OWNER-20, approved 2026-10-19: 6 while persistgym pauses, else 3; one restart] | 3 throughout |
| OD31 | Entry and PR time | [OWNER-21, approved 2026-10-19: OK once the freeze commit is in] | — |
| — | k13531's defect | **No fix and no rerun before the freeze**, 2026-10-19 | Fix and rerun (about 5 + 8 CPU-h) |
| — | Re-plan items 1-9 | **Taken**, 2026-10-19; E2f at the start of stage 2. Their moves to stage 2 are superseded (no stage 2), 2026-10-21/22 (REPLAN, 999dacf line 191): those items are dropped (1.2; OWNER-30) | — |
| — | No v2 and no stage 2 | **v1 is the only report**, 2026-10-21/22 (REPLAN, 999dacf line 191); every stage-2 item is dropped and named as a limit of v1 (1.2; §17) | Stage 2 reported in v2 |
| — | Where E3's draws come from (TODO-13) | [OWNER-27, approved 2026-10-22: (b), a manifest writer run by the operator after unsealing; E3 Y starts then] | (a) a new E3 draw command before unsealing |
| — | Y on E4 and AV-min's world (TODO-28) | [OWNER-28, approved 2026-10-22: if the critic confirms the gap, a separate "AV-min's world" row read from the main label, with the primary Y unchanged; if that change is not merged by Sat Oct 24 18:00Z, the current reading stays and the justified count is stated as a lower bound] | Read the main label on E4 records with fitted 1f rows |
| — | When the replacements are screened (TODO-14) | [OWNER-29, approved 2026-10-22: (a) after unsealing; no H3a amendment] | (b) an H3a amendment with their own root; (c) no replacements, not allowed (`AVMIN-H3B-FROZEN.md` 6.3) |
| — | The drops (D4) | [OWNER-30, approved 2026-10-22: M8 off; E2f dropped and named in the limits; W at 0bc65c2 dropped; the E3 extension "none"; no dose-response model in v1] | Build E2f, W at 0bc65c2 or the model for v1 |
| — | L9's smoke (TODO-26) | [OWNER-31, approved 2026-10-22: the first labeller job of stage 1; a failure stops the loop with exit 5] | A smoke switch and a development run with the real labeller before the freeze |
| — | The route of H3a's values (TODO-3, TODO-4, TODO-7) | [OWNER-32, approved 2026-10-22: the operator's handover through `D:/worldparts-data/h3b-handoff/from-operator/`] | The owner's session reads the operator's files; or the owner merges the list files to research main (TODO-7) |
| — | When H3a's full gate starts (TODO-33) | [OWNER-33, approved 2026-10-22: when the H3b side gives word to the run operator after unsealing, after stage-1 step S1.5, E3 W at HEAD; H3a's own full-gate jobs file, unchanged] | — |
| — | E2's headline cell | **Cell E2-1 alone**, 2026-10-19 (evening); E2-2, E2-3 and E2-H beside it; and from 2026-10-21 the strict case, cell E2-1b (M1b in zones A and B), beside it too, not replacing it (section 10) | E2-H, the three-part conjunction |
| — | The calibration's own decisions | **(a) and (B)**, 2026-10-17; decisions 1, 2, 3a, 3b, 2026-10-17; R1-R6 and STALL_RULE, diagnostics up to 14 CPU-h, 2026-10-18 | As listed in the predictions file, 1.1 |
| — | OWNER-1 to OWNER-5 | **Approved as recommended**, 2026-10-19 (evening) | — |
| — | AV-min record's open points (OWNER-22 to OWNER-25) | **Approved as recommended**, 2026-10-19 (evening) | — |
| — | Who does the round and freeze steps (OWNER-26) | **The owner's session**, 2026-10-19 (evening) | The run operator |
| — | OWNER-28's date (TODO-28) | **The row "AV-min's world" stands; the fallback is not taken**, the owner's word of 2026-10-25, 01:08Z (§17 item 22) | OWNER-28's fallback: the current reading, with E4's justified count as a lower bound |
| — | S1-1 (TODO-10) | **It stays scored**, the owner's word of 2026-10-25, 01:08Z | Drop it and report the CPU unscored |
| — | 15.6's timing check (TODO-9) | **The 11.1 table counts as it, on development k** (as H3a 10.9), the owner's word of 2026-10-25, 01:08Z | Drop the check and name it in §17 |
| — | A development smoke of L9 (TODO-26) | **None; OWNER-31's plan stands**, the owner's word of 2026-10-25, 01:08Z | A smoke through the test switch, or on a dev-e2 draw |
| — | The embargo scan's terms (TODO-24) | **Also "tsumego", "reasoning gym" (with a space, hyphen, underscore or none) and "srbench", any case, by a separate search**, the owner's word of 2026-10-25, 01:08Z (2.4 item 4) | H3a's terms only |
| — | Cited protocols and their labels (TODO-29) | **`external-audit/PROTOCOL.md`, `external-audit/RESULTS-CONFIRM.md` and `pilots/LABELLER-DOCONLY-PREDICTIONS-2026-10-15.md`**, the owner's word of 2026-10-25, 01:08Z (2.3, 14.3) | — |
| — | H3a's group in the manifest (TODO-3, TODO-7) | **The six list files, both beacons and the three amendment-2 list files with hand-over copies, as `h3a-lists:<name>`, and the run log**, the owner's word of 2026-10-25, 01:08Z (2.3) | Also list the replacement jobs files, which amendment 2 and its addendum fix by hash |
| — | The walk's files in the manifest (TODO-7) | **Listed: `walk_e3.py` and its four outputs**, the owner's word of 2026-10-25, 01:08Z (2.3) | Leave them out |
| — | The run log's manifest line | **Written from the run operator's SHA-256** (option A), the owner's word of 2026-10-25, 01:08Z (2.2 item 1; §17 item 23) | Hash a note of the run operator that states it (option C) |
| — | The final check's outputs and `diagnostics.jsonl` | **Not listed**, the owner's word of 2026-10-25, 01:08Z (2.3) | List them |

---

## 17. Departures

**No stage 2.** By the owner's decision of 2026-10-21/22 (REPLAN, 999dacf line 191), v1 is the only report: there is no v2 and no stage 2. Every item this draft had placed in stage 2 is dropped and named as a limit of v1: items 2, 3, 5, 6, 8 and 17-20 below. "No stage 2" is the reason they all share; each item also says why it was not moved into stage 1.

**From PLAN-MID-NOVEMBER:**
1. **The precondition** read the calibration draws' own outcomes (OD11 (c)) on Oct 19, with the fresh block as the regression check, not the fresh block on Oct 24. The final check is still Oct 24.
2. **M8, its anchoring and its pilot** are dropped (OD15; re-plan item 1; OWNER-30). Why not in stage 1: M8 needs labeller machinery that does not exist (no M8 labeller package, and the wrappers refuse M8), and its frame was never decided (critic point 10).
3. **The generator-space baseline (E2f)** is dropped and named in the paper's limits (re-plan item 2; OWNER-30). PLAN week 3 ran it with E2. Why not in stage 1: no code exists, and building it for v1 would take about 4-6 agent-hours and 4-7 CPU-hours in an already full stage 1, with no critic pass before the freeze.
4. **Stage-1 order:** E3 Y first (OD26), not E4. Under OWNER-27, E3 Y starts after unsealing, and E2 and E4 run until then (11.1).
5. **E4 in v1** is draws 1-60 of two kept types; draws 61-100 are dropped, and no excluded type is measured. With no rejection, the bound is about 6 % in place of 3.6 %. Why not in stage 1: stage 1's window holds draws 1-60 (re-plan item 4); draws 61-100 would add about 8.7 CPU-h central (`h3b_stage1.py`, S2.2).
6. **E3 W at 0bc65c2** is dropped (OWNER-30), so W is at HEAD only and has no paired test (7.4). Why not in stage 1: it needs a 0bc65c2 rendering path that does not exist; building it with its reproduction check would take about 3-6 agent-hours and 3-5 CPU-hours (re-plan item 5), which does not fit before the freeze.
7. **No AV-min change after the calibration.** k13531's defect is listed, not fixed.

**From STUDY-PLAN:**
8. **E2's full gate on at least 10 draws** is not run; the screen stands in (OWNER-2, OWNER-12). The full gate on planted doses, planned for stage 2, is dropped. Why not in stage 1: tens of CPU-hours that stage 1 does not have (OWNER-2).
9. **E2's labeller-free headline test** is withdrawn (OWNER-13).
10. **E2's logistic dose model** is not fitted (OWNER-30). Why: at v1's doses the checks catch the planted fault almost always or almost never, so the model's estimates would not be finite; the zones, counts and onset intervals stand in (9.7).
11. **E2 v1 holds M1 and M1b only.** M2, M3, M4, M5, M7 and M8 are not run.
12. **E4** has 60 G-ind draws in v1, not 100 with G-ind and G-epa reported apart.
13. **The Codex replication** is not in v1, and there is no v2.

**From PREREG-H3A:**
14. **`gate_run.py`'s guard is not narrowed** (H3a 3.3.6 says H3b's tool freezes narrow the guards). It is hashed, and no run of it is planned in v1 (OWNER-2).
15. **The k scan of 3.4 leaves out the closed census folders** (H3a 3.3.6 says folder names "under D:\worldparts-data\").
16. **Amendments 1 and 2** (3.6). Amendment 2: its rules merged on Fri Oct 23 at 04:41:14Z, and the values of its item 2.9 are in its addendum dated Sat Oct 24, merged as 7b304f3 (PR #145; TODO-31). Research commit 2ff4dc1 on main, the merge of PR #141 at f90afdd (first drafted at 55ec0cd; checked by the run operator at 6261120 and revised to that check at 4bcb1cb, then at 3efb189 and 3953362; checked by the run operator a second time at 762ef70 and revised to that check at e2dff36; the real-file load check's result added at 55b8da4 and bd8f586; checked by the run operator a third time at bd8f586 and revised to that check at 7d7fddb; its fourth check, clean, recorded at f90afdd), `AMENDMENTS-H3A.md` sha256 `c3c832d5…26c4` (`8cd2cba0…3789` with the addendum, the bytes the manifest lists). It fixes the E3 manifest writer's code at opsbench 1bb1760 (the merge of PR #31, byte-identical to 5376964, the commit the run operator checked) and its command line; the rules for the replacement draws' jobs file, which the run operator builds and requires before running them; and the trigger of the full gate's start (11.3 item 2). It also adds its new files to H3a's reading rules, and lists at its start each change it makes (3.6 item 3). It changes no k list, no job of `JOBS-H3A.json` or `JOBS-H3A-FULL.json`, and no cap, order or output root.

**From this draft's stage 2** (dropped: no stage 2):
17. **E2's third dose, 0.5 Hz** (OWNER-10; re-plan item 3). Why not in stage 1: stage 1's CPU; with its screens, AV-min and labeller jobs it would add about 9.6 CPU-h central (`h3b_stage1.py`, S2.4). In the pilot, 0.5 Hz reached zones A and B, which 1 Hz also reaches (9.2), so no zone is lost, but onset intervals below 1 Hz stay open at their lower end.
18. **The E3 extension** (OWNER-19, superseded by OWNER-30; 1.1.9). Why not in stage 1: about 106-126 CPU-hours, far beyond stage 1's window. v1 reports HEAD's bound from the 23 subsample k (14.8 % if nothing is found), not the extension's about 4.8 %.
19. **The labeller's stage-2 readings,** the narrow setting and the absence reading (OD25), and the optional trim-transform twin (9.8). Why not in stage 1: stage 1 reads the second-answers reading only (OD25), and its CPU goes to the registered blocks.
20. **Waiting for H3a's full gate after the cut-off** (11.3). With no stage 2 there is nothing to wait in: if the full gate has not finished by the cut-off, analysis 7 (7.4) and the gate-tol readings of W and E3 (6.7) are not in v1, and only the floor readings are.

**From 3.1 as first drafted:**
21. **H3a's values come from the run operator's handover** (3.1, 3.2, 3.7; OWNER-32), not from the owner's session reading the operator's committed list files and run log itself, as 3.1 first said (after H3a 9.3.6 and 2.4.3, and work plan C1). The values and the files they are read from are the same; only who reads them changes. Why: the owner's session is kept apart from H3a's sealed material and its run log. The handover came on 2026-10-22, with the values read from the run log and copies of the files they name. The handover's files carry their own commits (b479dbe, df0322d); the run log's commit, e373806, is as the run operator reported to the owner, who passed it on (2026-10-22). It gave TODO-3's values except the captures, and TODO-4's final values; the owner's session checked the beacon files' SHA-256 (3.1, 3.2). One earlier exception is disclosed in `SESSIONS.md`: on 2026-10-21 an audit agent of the owner's session read the run log and learned the name, SHA-256 and time of this same manifest. The handover gives the same three values.

**At the freeze (2026-10-25):**
22. **OWNER-28's date.** PR #122 merged at 2026-10-24T23:31:52Z, about 5.5 hours after OWNER-28's date (Sat Oct 24, 18:00Z). On the owner's word of 2026-10-25, 01:08Z the row "AV-min's world" stands and the fallback is not taken. Why: the change was built, checked and re-pinned by 2026-10-22 (15c42f9); only the merge came late, and no E4 output exists.
23. **H3a's value lines in the manifest** (2.2 item 1). seal.py hashes only files it reads. The owner's session holds no copy of H3a's run log (OWNER-32), nor of four list files, `KLISTS-H3A.json`, `JOBS-H3A.json`, `JOBS-H3A-FULL.json` and `PLAN-H3A.json`, whose SHA-256 the handover gave (3.1 item 4). So these five lines are written as `<sha256>  <label>` from the run operator's values, after the H3a group's hashed copies, and joined with seal.py's two outputs in 2.3's order. Why: 2.3 lists these files by their own SHA-256; the run log stays closed to the H3b side, and the four list files were not handed over. The values are the run operator's; the H3b side does not recompute them.

---

## Appendix A. The public entry (text to fill in)

[TODO-24: text fixed; the H3b hash, R′ and T_R′ exist only after the freeze commit and go into the public entry and the H3b run log.]

**The PR.** Title: `H3b freeze: <H3b hash>, drand quicknet round <R′> (<T_R′> UTC)`. Description: the entry below. The embargo scan of 2.4.4 passes on the title, description, branch name, commit messages and diff before it opens.

> ## H3b locked before any E4 or E2 run (2026-10-25)
>
> H3b is the second part of the private pre-registration H3. It fixes the tools (the labeller and the agent-view gate, each frozen and hashed), the designs of the planted-defect, prevalence and false-rejection experiments, the predictions, the analyses, and the order of the runs with their cut-off.
>
> The private manifest `FREEZE-H3B.sha256` has 68 entries, one per file, each `<sha256>  <label>` with LF line ends. Its first entry is the H3a manifest, whose SHA-256 is `821395d6327abd304619ae0967521cdc624e57f43627da45a1b81d8f2b521f15`. The SHA-256 of this manifest file's bytes is `<H3b hash>`.
>
> - **H3a's capture:** `https://web.archive.org/web/20261019135421/https://github.com/raimondasl/worldparts/pull/30`, time-stamp `20261019135421` (the PR page; the raw `FREEZES.md` was captured at the PR's head, `20261019135609`, and on main, `20261019140126`). H3a's dated amendments: commit `7b304f3b4122ede1a55a099102e78258e2287098`.
> - **H3a's sealed outputs:** the sealed runs have ended, and no interim manifest was made. The final manifest's SHA-256 is `ebacacd529c818c8c34f341439327c10e8a2fcfc15c8494c28be8c6d688b9d49` (2026-10-21T17:33:20Z).
> - **Randomness:** drand quicknet (chain `52db9ba70e0cc0f6eaf7803dd07447a1f5477735fd3f661792ba94600c84e971`), round R′ = `<R′>`, published at `<T_R′>` UTC. R′ counts only if a web-archive capture of this entry, dated before that time, shows this hash and R′.
> - **Publication:** the files are published with the study's results.

## Appendix B. Scripts and self-tests

**The interpreter of this draft's run:** `D:/worldparts-data/mutation/venv-branch/Scripts/python.exe -B -P`, `PYTHONDONTWRITEBYTECODE=1`, one BLAS thread. The `paper/h3b/` scripts use the standard library only and reach no network.

| Script | Purpose | Self-test, 2026-10-19 | Freeze day, 2026-10-25 (15.4) |
|---|---|---|---|
| `h3b/klists_h3b.py` | T_R′ and R′; derive, verify and check-public for the E4 and E2 lists; loads `h3a/klists.py` after its pin | OK | OK (`M8_FRAME` "off"; pin, KAT_FIXED and KAT_DIGEST matched) |
| `h3b/xweights.py` | E3 analysis 1, H3a 6.4's X weights and McNemar | OK | OK |
| `h3b/margin_curves.py` | Count-by-margin curves of the labeller's classes (L8) | OK | OK |
| `h3b/e2_zones.py` | E2's zone rule and the pilot's zone table (E2b) | OK | OK (the pilot group skipped) |
| `h3b/outcomes.py` | Y, W and Z readings; `cp()`; `plant_type()` | OK | OK |
| `h3b/e2_analysis.py` | E2g | OK | OK (`--no-dev`) |
| `h3b/e3_analyses.py` | E3c, analyses 2-8 and assembly | OK | OK |
| `h3b/e4_analysis.py` | E4d | OK | OK (`--no-dev`) |
| `h3b/walk_e3.py` | The O21 walk of H3a amendment 2 (items 2.1-2.6; 3.7) | not yet written (it dates from 2026-10-23) | 92 PASS, 0 FAIL |
| the cells file and the scorer | P1 | not yet drafted | `score_h3b.py selftest`: OK (15.4): 29 of 29 hits, Brier 0.0744, expected misses 7.15; 15 void cells; unpinned none |
| opsbench `research/h3b_stage1.py` and `h3b_stage1_loop.py` | S1, the jobs builder, counter and run loop | tests in opsbench; `plan` run on 2026-10-22, its table in 11.1 | in the frozen worktree at bd96ffa, 135 opsbench tests passed, 0 failed (with the wrapper and writer tests; 15.4) |
| `FREEZE-H3B.sha256`, `OPSBENCH-H3B-COMMIT.txt` | the freeze | — | done (TODO-1, TODO-21) |

```
PY="D:/worldparts-data/mutation/venv-branch/Scripts/python.exe -B -P"
$PY klists_h3b.py selftest --tmp <scratch> && $PY xweights.py selftest --tmp <scratch> && $PY margin_curves.py selftest --tmp <scratch>
$PY e2_zones.py selftest && $PY outcomes.py selftest && $PY e2_analysis.py selftest
$PY e3_analyses.py selftest --tmp <scratch> && $PY e4_analysis.py selftest --tmp <scratch>
# the freeze (owner's session): the manifest in three parts, joined in 2.3's order (2.2 item 1)
set -o noclobber
SPY="D:/worldparts-data/mutation/venv-branch/Scripts/python.exe -I -B"
R=<research worktree>/opsbench; H=$R/paper/h3b
OPS=<opsbench checkout>; OC=bd96ffa3c1cff1ff00f3c04ad89d1b5726400c8d
PKG=D:/worldparts-data/labeller/pkg/d014493748e7; FO=D:/worldparts-data/h3b-handoff/from-operator
S=<new scratch folder>; mkdir "$S"
$SPY $R/paper/h3a/seal.py filelist --out $S/part1.sha256 --git-repo $OPS --git-commit $OC \
 paper/h3a/FREEZE-H3A.sha256=$R/paper/h3a/FREEZE-H3A.sha256 \
 paper/PREREG-H3B.md=$R/paper/PREREG-H3B.md \
 paper/AMENDMENTS-H3A.md=$R/paper/AMENDMENTS-H3A.md \
 paper/h3b/klists_h3b.py=$H/klists_h3b.py paper/h3b/xweights.py=$H/xweights.py \
 paper/h3b/margin_curves.py=$H/margin_curves.py paper/h3b/e2_zones.py=$H/e2_zones.py \
 paper/h3b/outcomes.py=$H/outcomes.py paper/h3b/e2_analysis.py=$H/e2_analysis.py \
 paper/h3b/e3_analyses.py=$H/e3_analyses.py paper/h3b/e4_analysis.py=$H/e4_analysis.py \
 paper/h3b/E2-DOSE-ZONES.md=$H/E2-DOSE-ZONES.md paper/h3b/LABELLER-H3B-FROZEN.md=$H/LABELLER-H3B-FROZEN.md \
 paper/h3b/AVMIN-H3B-FROZEN.md=$H/AVMIN-H3B-FROZEN.md paper/h3b/walk_e3.py=$H/walk_e3.py \
 paper/h3b/walk-e3/REPLACEMENTS-E3.json=$H/walk-e3/REPLACEMENTS-E3.json \
 paper/h3b/walk-e3/SUBSAMPLE-EXT.json=$H/walk-e3/SUBSAMPLE-EXT.json \
 paper/h3b/walk-e3/WALK-E3.json=$H/walk-e3/WALK-E3.json paper/h3b/walk-e3/WALK-E3.md=$H/walk-e3/WALK-E3.md \
 paper/h3b/E4-BOUNDARY-RULE-DRAFT.md=$H/E4-BOUNDARY-RULE-DRAFT.md \
 paper/h3b/cells-h3b-stage1.json=$H/cells-h3b-stage1.json \
 paper/h3b/PREDICTIONS-H3B-STAGE1.md=$H/PREDICTIONS-H3B-STAGE1.md paper/h3b/score_h3b.py=$H/score_h3b.py \
 paper/h3b/OPSBENCH-H3B-COMMIT.txt=$H/OPSBENCH-H3B-COMMIT.txt \
 opsbench:research/e2_screen.py=git:research/e2_screen.py opsbench:research/e4_scope.py=git:research/e4_scope.py \
 opsbench:research/h3b_stage1.py=git:research/h3b_stage1.py \
 opsbench:research/h3b_stage1_loop.py=git:research/h3b_stage1_loop.py \
 opsbench:research/e3_manifest.py=git:research/e3_manifest.py \
 labeller-pkg:labeller.py=$PKG/labeller.py labeller-pkg:labeller_families.json=$PKG/labeller_families.json \
 labeller-pkg:labeller_submin.json=$PKG/labeller_submin.json \
 labeller-pkg:labeller_documented.json=$PKG/labeller_documented.json \
 labeller-pkg:labeller_allowlist.json=$PKG/labeller_allowlist.json labeller-pkg:COMMIT=$PKG/COMMIT \
 opsbench:agentview/families.json=git:agentview/families.json \
 opsbench:research/avmin_harness.py=git:research/avmin_harness.py \
 opsbench:research/avmin_regrade.py=git:research/avmin_regrade.py \
 opsbench:research/avmin_calibrate.py=git:research/avmin_calibrate.py \
 opsbench:research/avmin_tfit_rule.py=git:research/avmin_tfit_rule.py \
 opsbench:research/avmin_diagnostics.py=git:research/avmin_diagnostics.py \
 opsbench:validation/validate.py=git:validation/validate.py opsbench:AVMIN.md=git:AVMIN.md \
 avmin-gate:gate_run.py=D:/worldparts-data/avmin/gate/gate_run.py \
 opsbench:research/reported_k.py=git:research/reported_k.py \
 opsbench:research/labeller_reported.py=git:research/labeller_reported.py \
 opsbench:research/avmin_hypothesis.py=git:research/avmin_hypothesis.py \
 opsbench:research/avmin_reported.py=git:research/avmin_reported.py \
 opsbench:research/e2_reported.py=git:research/e2_reported.py opsbench:research/e2_census.py=git:research/e2_census.py \
 pilots/PREDICTIONS-AVMIN-H3B-CALIBRATION-2026-10-17.md=$R/pilots/PREDICTIONS-AVMIN-H3B-CALIBRATION-2026-10-17.md \
 pilots/RESULTS-AVMIN-H3B-A8-2026-10-19.md=$R/pilots/RESULTS-AVMIN-H3B-A8-2026-10-19.md \
 pilots/predictions-avmin-h3b-calibration-2026-10-17/precondition_read.py=$R/pilots/predictions-avmin-h3b-calibration-2026-10-17/precondition_read.py \
 h3a-lists:SCOPE-H3A.jsonl=$FO/<copy> h3a-lists:SUBSAMPLE-H3A.json=$FO/<copy> \
 h3a-lists:H3A-BEACON-R33231412-api.json=$FO/<copy> h3a-lists:H3A-BEACON-R33231412-cf.json=$FO/<copy> \
 h3a-lists:SCOPE-H3A-REPL-b01.jsonl=$FO/<copy> h3a-lists:SCOPE-H3A-REPL-b02.jsonl=$FO/<copy> \
 h3a-lists:E3-SUB-ORDER-H3A.json=$FO/<copy>
printf '%s  %s\n' \
 d1c1215e49e7ad98a9706fd51e2d342b539d67699413c981a71faa17da7bb4e9 h3a-lists:KLISTS-H3A.json \
 8f7181658e030cc01ec520ee88ba7664469b828dfc0009771b73e2904100f2ea h3a-lists:JOBS-H3A.json \
 f650d4bc520fde500c29b054d121c3dcfb793624f80339ac1b95f0e9d69b6ed7 h3a-lists:JOBS-H3A-FULL.json \
 1f4e9ce50025f90e97a77a8d8987e296b18f44f099e948e6f728f948a2405135 h3a-lists:PLAN-H3A.json \
 '<run log sha256>' 'h3a-runlog:<run log name>' > $S/part2.sha256    # the run operator's values (3.1 items 4 and 5)
$SPY $R/paper/h3a/seal.py filelist --out $S/part3.sha256 \
 external-audit/PROTOCOL.md=$R/external/reasoning-gym-tsumego/PROTOCOL.md \
 external-audit/RESULTS-CONFIRM.md=$R/external/reasoning-gym-tsumego/RESULTS-CONFIRM-2026-10-19.md \
 pilots/LABELLER-DOCONLY-PREDICTIONS-2026-10-15.md=$R/pilots/LABELLER-DOCONLY-PREDICTIONS-2026-10-15.md
cat $S/part1.sha256 $S/part2.sha256 $S/part3.sha256 > $H/FREEZE-H3B.sha256
sha256sum $H/FREEZE-H3B.sha256; wc -l < $H/FREEZE-H3B.sha256     # the H3b hash; the line count
# <copy>: each hand-over copy's file name, hashed and compared with 3.1 and TODO-7 before this command (2.3)
$PY ../h3a/seal.py scan --mode embargo pr-title.txt pr-body.txt branch.txt commits.txt diff.txt     # must print 0 hits
grep -n -i -E 'tsumego|reasoning[ _-]?gym|srbench' pr-title.txt pr-body.txt branch.txt commits.txt diff.txt   # must print nothing (2.4 item 4)
$PY klists_h3b.py tr --pr-opened <UTC time the PR opened>                                         # T_R′ and R′
# after T_R′ (owner's session)
$PY klists_h3b.py check-public --round <R′> --capture <stamp> --archived <saved capture> --h3b-hash <H3b hash>
$PY klists_h3b.py derive --round <R′> --beacon <file 1> --beacon-url <url 1> --beacon-fetched <UTC> --beacon <file 2> --beacon-url <url 2> --beacon-fetched <UTC> --out KLISTS-H3B.json
$PY klists_h3b.py verify --klists KLISTS-H3B.json --beacon <file 1> --beacon <file 2>
```

## Sources

All in the private research repo's `opsbench\` folder unless stated:
- `paper\PREREG-H3A.md` (sha256 `1456271b…50fa` at f0f1ac4), `paper\AMENDMENTS-H3A.md` (`8cd2cba0…3789` at 8adbd33: amendments 1 and 2 (2ff4dc1) and the addendum of Sat Oct 24 (7b304f3); amendment 1 only was `124752b2…706b`), `paper\h3a\` (klists.py, seal.py, build_jobs.py, FREEZE-H3A.sha256)
- `paper\PREREG-H3B-skeleton.md`, `paper\H3B-WORKPLAN-2026-10-16.md`, `paper\REPLAN-2026-10-19.md`, `paper\STUDY-PLAN-2026-10-07.md`, `paper\PLAN-MID-NOVEMBER-2026-10-09.md`, `paper\VALIDITY-FRAMEWORK.md`
- `paper\h3b\` on main f0f1ac4, on `claude/h3b-analysis` 82ddde8 and on `claude/h3b-avmin-record` 4b5b3f0 and 0fcd161 (hashes in 15.1)
- `pilots\PREDICTIONS-AVMIN-H3B-CALIBRATION-2026-10-17.md`, `pilots\RESULTS-AVMIN-H3B-A8-2026-10-19.md` (`40fdf2fb…7fda9` at eb01f47, the version H3b's values come from; with the dated addition of 2026-10-20 (10c0947, PR #125: section 10 and one file-list line), `f6108db1…87ef`, the bytes the manifest lists; no earlier value moved), `pilots\RESULTS-AVMIN-H3B-A6B-2026-10-18.md`, `pilots\LABELLER-DOCONLY-PREDICTIONS-2026-10-15.md`
- `external\cladder\` and `survey-e5a\PROTOCOL.md` (hashes in 14.1-14.2); `external\reasoning-gym-tsumego\` (14.3)
- The opsbench repository (read with `git show`): `research/avmin_harness.py` at 46a5e82 (its k-guard constants), `research/labeller.py` and `LABELLER.md` at 32e330c (guard constants, V_full limits, section 7.18), and the branch `claude/h3b-wrappers` at bc00aa1 (the six files' docstrings and the tests)
- `LABELLER-QUEUE.md` and `aiml-progress.md`, as the work plan's L14 docs PR refreshes them (not read for this draft)

## Review log

The checks: the TODO-28 critic (2026-10-22, gap confirmed); the second agent's cell check (TODO-10, 2026-10-22: D1-D13, fixed at 15c42f9); the independent checks of 2026-10-22 and their fix passes (How this draft was made); the run operator's four checks of amendment 2 and its check of the addendum (3.6 item 3; TODO-31); the walk script's spec, code and safety reviews (`wf_ae7c4057-a93`; TODO-7); the two independent checks of the freeze checklist (2026-10-24, `wf_26c97ea0-816`); and the four freeze-day checks of 2026-10-25 (`wf_b732257e-c73`: the rehash of every manifest row, the pin checks, the self-tests and tests, and the k scan of 3.4).

## How this draft was made, and sealing

- **Written** on 2026-10-19 in the worktree `_work\h3b-prereg` (branch `claude/h3b-prereg`), from the files of "Read for this record".
- **PREREG-H3A.md was read only as a copy** in the session scratchpad with every line that quotes a closed name withheld (36 lines). The copy still shows the sealed runner's own file names and job-name patterns where H3a's sections 3.3, 6.5, 7.3, 7.5, 7.6 and the review log mention them, so the scan may flag that read.
- **Closed names in commands:** the first content search of this session used the closed names as search patterns, to find which lines of PREREG-H3A.md to withhold. Two folder listings of `paper\` were filtered with a pattern that is part of the operator brief's name; neither printed the brief's name.
- **Not opened, listed or searched:** the closed folders of H3a 7.1 and their parent, the operator brief, `D:\worldparts-data\h2`, any codex-home folder, any process command line. No seal.py subcommand was run.
- **Runs:** none. Only the self-tests of 15.4 (seconds of CPU, fake inputs and development records) and the wrapper unit tests (stubs, fake dev-e2 k lists).
- **Changed on 2026-10-22** for publication, wording only, in this worktree: references to private files and local paths are taken out, and E2-1 is called the headline cell. No rule, cell or hash of the study moved, apart from the citations of the files reworded that day: `AVMIN-H3B-FROZEN.md` (6, 15.1) and the cells file and scorer (15.1). Two times of a decision that H3b does not rely on were taken out (2.1, 16). Not opened, listed or searched: the closed folders of H3a 7.1 and their parent, PREREG-H3A.md, the operator brief, `D:\worldparts-data\h2`, any codex-home folder. Every search ran on an explicit list of files. Runs: the self-tests of 15.4 on fixtures, a few CPU-seconds.
- **The text pass of 2026-10-22** (one agent, in this worktree): the owner's answers OWNER-27 to OWNER-32; the markers made moot by "no stage 2" replaced by the standard sentence (see "Markers"); the drops listed in §17 with their reasons; TODO-9, TODO-11, TODO-12, TODO-14, TODO-26, TODO-32, TODO-33 and TODO-34 filled. Read: this record, the owner's decision sheet, `AMENDMENTS-H3A.md`, the "no stage 2" line of `REPLAN-2026-10-19.md` at 999dacf, the OD11 lines of a463759 and b456c85, and opsbench at e416f1a by `git show` (the four stage-1 files, hashed; `h3b_stage1.py`, its loop and the modules it loads, read; the wrappers, compared with bc00aa1). Run: `h3b_stage1.py plan` once, on a copy of its e416f1a bytes; it reads only its own module files and prints a table from constants. Not opened, listed or searched: the closed folders of H3a 7.1 and their parent, PREREG-H3A.md, the operator brief, `D:\worldparts-data\h2`, any codex-home folder, any transcript, the run operator's branch and worktrees. Besides this record, only two files outside the manifest changed (the decision sheet and the sessions list). No hash cited here moved.
- **The consolidation of 2026-10-22** (one agent, in this worktree) brought in three pieces of work done that day: TODO-28's change and TODO-20 (`claude/h3b-predictions` at a787442, and `klists_h3b.py` here at d3725bb), and the E3 draws manifest writer (opsbench 1c485e4). It reworded 7.1 items 4-6, named the new E4 row (5.3, 8.4), and moved the citations of `outcomes.py`, `e4_analysis.py`, `klists_h3b.py`, the cells file and the scorer to their new hashes (4.1, 7, 8.4, 15.1). It reran the self-tests once on fixtures (15.4) and checked the cells file's pins. Read: this record, the sessions list, the freeze plan and its audits, the TODO-28 critic's note, the scripts of `paper/h3b/` in both worktrees (their self-tests' reads checked by search), and the writer's docstring at 1c485e4 by `git show`. Not opened, listed or searched: the closed folders of H3a 7.1 and their parent, PREREG-H3A.md, the operator brief, the run log, `D:\worldparts-data\h2`, any codex-home folder, any transcript, the run operator's branch and worktrees.
- **The fix pass of 2026-10-22** (one agent, in this worktree) made the record's fixes from that day's independent check and recorded the run operator's handover. Fixes: two short hash citations with a typo in their last four characters (5.1, 8.3; the full values in 15.1 were right and are unchanged); the last "v2" line (13 item 4) and the re-plan row of §16; the MuSR clause (14.3); TODO-28 states that the main label stands; TODO-32 and TODO-33 are open again, awaiting the owner's OK, because no owner approval of their text is on record. Recorded: TODO-3 except the captures (3.1), and TODO-4, which is final (3.2, 11.3 item 4, 2.4, Appendix A, §17 item 21). Read: this record, the sessions list, the freeze plan and its freeze-day audit, the reports of that day's critic, verifier, cell check and addendum builder, and the handover's values file and two beacon files. Hashed: the handover's six files, and two research files by `git show` (5.1, 8.3). No Python start and no run. Not opened, listed or searched: the closed folders of H3a 7.1 and their parent, PREREG-H3A.md, the operator brief, the run log, `D:\worldparts-data\h2`, any codex-home folder, any transcript, the run operator's branch and worktrees. No hash citation of the cells file, the scorer, the predictions file, `outcomes.py` or `e4_analysis.py` changed.
- **The second consolidation of 2026-10-22** (one agent, in this worktree) brought in four pieces of that afternoon's work: the fixes of TODO-10's check (`claude/h3b-predictions` at 15c42f9: the cells file, the scorer and the predictions file), the manifest writer's change (opsbench 5376964), the draft of H3a amendment 2 (research 55ec0cd), and the L9 development smoke, which did not run. It moved the citations of the cells file, the scorer, the predictions file and the writer to their new hashes (TODO-13, 7.1, 15.1); cited amendment 2 as a draft to merge before the freeze (TODO-14, TODO-31, 3.6 item 3, §17 item 16); filled TODO-26 with the smoke's outcome, keeping OWNER-31's plan (5.8 item 9, 15.3); and brought TODO-10's row up to date. It reran the self-tests once on fixtures (15.4) and checked the cells file's seven pins. Read: this record, the sessions list, the L9 smoke agent's report, the cell check's summary, the self-test driver and log of the TODO-10 fixes, the predictions file's headings and its S1-1 lines, and the header and item 1 of amendment 2's draft by `git show` (not from its worktree). Hashed: the three changed files at a787442 and 15c42f9, the other `paper/h3b/` files at 15c42f9, the writer and its test at 1c485e4 and 5376964, and `AMENDMENTS-H3A.md` at 55ec0cd and 999dacf. One Python start, for the self-tests. Not opened, listed or searched: the closed folders of H3a 7.1 and their parent, PREREG-H3A.md, the operator brief, the run log, the handover folder, `D:\worldparts-data\h2`, any codex-home folder, any transcript, the run operator's branch and worktrees, and amendment 2's worktree. No hash citation of `outcomes.py`, `e4_analysis.py` or the other analysis scripts changed.
- **The second fix pass of 2026-10-22** (one agent, in this worktree and in amendment 2's own worktree) made the fixes of that day's second independent check. In this record: 11.4 now agrees with D11 (S1-1 reads the counter's per-step `cpu_h` over S1.1-S1.5; the slip rule's counting is unchanged); the run log's commit e373806 is given as the run operator reported it to the owner, who passed it on (TODO-3, TODO-4, 3.1, 3.2, 11.3 item 4, §17 item 21); TODO-32 and TODO-33 are approved by the owner on 2026-10-22, TODO-33 as OWNER-33, with S1.5 named throughout (Markers, 6.6 item 1, 11.3 item 2, §16); TODO-15 is done (5.6); TODO-26 names the census folder's sealed subfolders as the closed ones, and its L9 decision is unchanged; 5.3 item 5 states D3's E4 exception; amendment 2 is cited at its new commit (TODO-31, 3.6 item 3, 15.1, §17 item 16). In amendment 2 (6261120 on `claude/h3a-amend2`): item 1 cites the writer at opsbench 5376964, with its hash and its reads there (the docstring's command line is the same at 1c485e4 and 5376964); item 1.2 says "the only new program"; item 2.3 names its drops drop 1 to drop n. Read: the check's report, this record, the sessions list, the amendment 2 draft in its worktree (it names two sealed census X run folders as text), the writer at both commits by `git show` (their diff, the start of the docstring with census paths masked, and the functions that read a census run), and the predictions file's D3, D11 and S1-1 lines at 15c42f9 by `grep`. Hashed: the writer at both commits and the five files it pins at 5376964, and `AMENDMENTS-H3A.md` at 55ec0cd, 6261120 and 999dacf. No Python start and no run. Not opened, listed or searched: the closed folders of H3a 7.1 and their parent, PREREG-H3A.md, the operator brief, the run log, the handover folder, `D:\worldparts-data\h2`, any codex-home folder, any transcript, the run operator's branch and worktrees. No hash citation of the cells file, the scorer, the predictions file or the analysis scripts changed.
- **The alignment pass of 2026-10-22** (one agent, in this worktree) aligned this record with the run operator's review of amendment 2's draft at 6261120, given that day. The writer reads ten census runs, five per version, which amendment 2's item 1.3 names (7.1 item 4). The H3b side supplies only the walk's two files, `REPLACEMENTS-E3.json` and `SUBSAMPLE-EXT.json`, and the run operator builds `JOBS-H3A-REPL.json` (3.7; 7.1 item 5; 7.5 items 3-5; TODO-7, TODO-14). Amendment 2's rules merge on Fri Oct 23, and the values of its item 2.9 come in an addendum dated Sat Oct 24 (TODO-31; 3.6 item 3; 2.1; §17 item 16). The full gate starts only after the replacement runner has ended, or on the owner's word to stop that runner first, and item 3 replaces only the trigger of its start (11.3 item 2; TODO-33; 3.6 item 3). The writer is merged as 1bb1760, byte-identical to 5376964 (TODO-13; 7.1 item 4; 15.1). Read: this record; the run operator's review in the handover folder, and no other file there (the review names no closed folder, no H3a job name and no census k); amendment 2's draft at 6261120 by `git show`, only its headings, its header and items 2 and 3, with local paths masked (item 2.7 quotes H3a job-name patterns as text; item 1 was not read). Checked with git in the opsbench repository: the tree of the merge commit 1bb1760 equals that of 5376964, and the writer and its test file have the same SHA-256 and size at both. No Python start and no run. Not opened, listed or searched: the review's companion file, the closed folders of H3a 7.1 and their parent, PREREG-H3A.md, the operator brief, the run log, `D:\worldparts-data\h2`, any codex-home folder, any transcript, the run operator's branch and worktrees. No hash citation of `AMENDMENTS-H3A.md` changed.
- **The third consolidation of 2026-10-22** (one agent, in this worktree and in amendment 2's own worktree) brought in amendment 2 as revised to the run operator's check (research 4bcb1cb) and the writer's docstring change (opsbench c13ebe0 on `claude/e3-manifest-tests`, not yet pushed or merged). In amendment 2, at 3efb189: item 1.1 names the writer at c13ebe0, with its new hash, the five unchanged files it loads, the condition that c13ebe0 is merged into opsbench master before the amendment, and c13ebe0's tests; items 2.1, 2.6 and 2.9 name `KEPT` and the six files at c13ebe0; and items 1.7 and 2.7 name the replacements' census X run as c13ebe0's tests do (the revision at 4bcb1cb and c13ebe0 had each renamed it to the other's earlier name). In this record: amendment 2 is cited at 3efb189 with its new hash (TODO-31, 3.6 item 3, §17 item 16), and the writer at c13ebe0 with its new hash (TODO-13, 3.6 item 3, 7.1 item 4, 15.1); TODO-13 is open again for c13ebe0's merge (also TODO-22 and 2.1); amendment 2's rules are items 1, 2.1-2.8, 3 and 4 (TODO-31, 2.1, 3.6 item 3); and 3.6 item 3 lists the changes the amendment states. Read: this record's cited lines; amendment 2 in its worktree (it names closed census folders and H3a job names as text); the writer's diff from 1bb1760 to c13ebe0 by `git diff` (the old docstring names two sealed census X run folders as text); and the lines of the run operator's review and of its companion file that match a search for the replacement run's name, with local paths masked in the output (the companion's lines name a closed folder as text). Hashed: the writer, its test file and the five files it loads at 1bb1760 and c13ebe0, the review and its companion, and `AMENDMENTS-H3A.md` at 4bcb1cb and 3efb189. Run: the writer's and the jobs builder's tests once at c13ebe0, on fixtures with a short `--basetemp` (46 passed; one Python start, and the one a test starts). Not opened, listed or searched: the closed folders of H3a 7.1 and their parent, PREREG-H3A.md, the operator brief, the run log, `D:\worldparts-data\h2`, any codex-home folder, any transcript, the run operator's branch and worktrees.
- **The fix pass of the evening of 2026-10-22** (one agent, in this worktree, in amendment 2's own worktree and in the opsbench test branch) made the fixes of an independent check of 3efb189 and a4136c5. The writer is pinned at 1bb1760 again, the bytes the run operator reviewed at 5376964, and no merge of an opsbench PR is a condition any more. In opsbench, `claude/e3-manifest-tests` is now tests only: ed4f02b, on c13ebe0, restores the writer to 1bb1760's bytes and keeps the new tests, which are cited as test evidence. In amendment 2, at 3953362: item 1.1 pins 1bb1760 and states as amendment text what the writer's docstring at 1bb1760 leaves out; items 2.1, 2.6 and 2.9 name `KEPT` and the six files at 1bb1760; the wording of items 1.2, 2 and the last line is narrowed; and the PowerShell start block of item 2.8 stands at the left margin, so that it runs when pasted from the raw file. In this record: the writer is cited at 1bb1760 again (TODO-13, TODO-22, 2.1, 3.6 item 3, 7.1 item 4, 15.1), with ed4f02b's tests as evidence; amendment 2 is cited at 3953362 with its new hash (TODO-31, 3.6 item 3, §17 item 16); 3.7, TODO-7 and 7.5 item 5 say where the walk's plant fields come from (batch 0 from the operator's handover, batches 1 and 2 from `SCOPE-H3A-REPL.jsonl`, which the run operator builds and hands over before the walk), with a row for it in 2.1; 3.7 item 4 lists everything amendment 2's addendum holds; 7.5 item 3 says that each batch from batch 3 on needs its own dated addendum; and 7.5 item 4 gives the replacement jobs as amendment 2 does (2n screens, at most two census X jobs, about 2.4 CPU-h for each station replacement). Read: this record's cited lines; amendment 2 in its worktree (it names closed census folders and H3a job names as text); the writer's docstring diff from 1bb1760 to c13ebe0, with local paths masked in the output; the independent check's report. Hashed: the writer and its test file at ed4f02b, and `AMENDMENTS-H3A.md` at 3953362. Run: the writer's and the jobs builder's tests once on ed4f02b's files, on fixtures with a short `--basetemp` (46 passed; one Python start, and the one a test starts), and ruff's check. Not opened, listed or searched: the closed folders of H3a 7.1 and their parent, PREREG-H3A.md, the operator brief, the run log, `D:\worldparts-data\h2`, any codex-home folder, any transcript, the run operator's branch and worktrees.
- **The alignment with the run operator's second check, late evening of 2026-10-22** (one agent, in this worktree). It aligned this record with the run operator's second check of amendment 2 at 762ef70: the replacements' screen costs by type (2.4, 0.1 and 0.2 CPU-h for the two screens of a double-fault station, a single-fault station and a train) and the range for 15-23 replacements by the mix (11.1; 7.5 item 4); the later scope outputs `SCOPE-H3A-REPL-b<II>.jsonl`, of which the walk reads the latest, and the jobs files of batches 3 to 6, which amendment 2 fixes, so that no addendum per batch is needed (3.7, TODO-7, 7.5 items 3 and 5, 2.1); the check's file, hash and verdict, and the real-file load check before the merge (3.6 item 3, TODO-31). No hash citation of the amendment moved. Read: this record's cited lines, the sessions list, and the second check in the handover folder (it names no closed folder, no H3a job name and no census k), and no other file there. Hashed: the second check. No Python start and no run. Not opened, listed or searched: `AMENDMENTS-H3A.md`, the closed folders of H3a 7.1 and their parent, PREREG-H3A.md, the operator brief, the run log, `D:\worldparts-data\h2`, any codex-home folder, any transcript, the run operator's branch and worktrees.
- **The citation of e2dff36 and the fix pass after it, night of 2026-10-22** (in this worktree). Commit 67e7a54 cited amendment 2 at e2dff36, its revision to the run operator's second check (`AMENDMENTS-H3A.md` sha256 `21d94515…0091`, 59,067 bytes), in TODO-31, 3.6 item 3 and §17 item 16, and changed nothing else. The fix pass (one agent) then made the fixes of a check of this record against e2dff36. The scope files of the batches after batch 0 are named as e2dff36 names them: one new file after each batch I, `SCOPE-H3A-REPL-b<II>.jsonl`, and the walk reads the latest, the one with the highest II; amendment 2 fixes the jobs files of batches 1 to 6, so no batch up to 6 needs an addendum, and a batch from 7 on does (TODO-7, TODO-31, 2.1, 3.7, 7.5 items 3 and 5). 3.7 item 4 gives what the addendum holds as amendment 2's item 2.9 does: the SHA-256 of the jobs file, of the placeholder copy, of the command file of the writer's second run and of `build_repl.py`, with neither the copy nor the command line printed there; 3.7 item 2 gives what the run operator hands over to match. 3.7 item 3 gives the reason for the operator's build as amendment 2 rewords it, with its departure from H3a 7.6.1. 3.6 item 3 lists every change that amendment 2 states at its start, and says that H3a's transcript scan is unchanged and that hits in reads of the new files are set aside (3.3). TODO-31 and 3.6 item 3 say that e2dff36 revises the text to every point of the second check, and that the real-file load check's result is added before the run operator's third check. The entries above keep the file names they used at the time. No hash citation of the amendment moved in this pass. Read: this record, the check's report, amendment 2 at e2dff36 by `git show` (it names closed census folders and H3a job names as text: a known hit), and four lines of it at 762ef70 by `grep`. Hashed: `AMENDMENTS-H3A.md` at e2dff36 (the value cited). No Python start and no run. Not opened, listed or searched: the closed folders of H3a 7.1 and their parent, PREREG-H3A.md, the operator brief, the run log, the handover folder, `D:\worldparts-data\h2`, any codex-home folder, any transcript, the run operator's branch and worktrees.
- **The citation of 55b8da4, evening of 2026-10-22** (one agent, in this worktree). It cites amendment 2 at 55b8da4 (`AMENDMENTS-H3A.md` sha256 `1ab2a8b8…3327`, 63,608 bytes), which adds the real-file load check's result to its item 1.1 and clarifies five points of the text, in TODO-31, 3.6 item 3 and §17 item 16, and it marks the real-file load check as done there and in the TODO-31 bracket. 3.6 item 3's exception to the brief's section 2 now also lists the copy of `SUBSAMPLE-H3A.json`, as 55b8da4 does. 3.7 gives the check's counts: of the 23 subsample k, 9 are of a kept type and 14 are not, so n = 14, final once the precondition's final check (TODO-8) has fixed the kept types (amendment 2, items 1.1 and 2.9). No k value was printed or copied. Read: this record's cited lines; the real-file load check's report (counts only, which was checked with its digits masked before it was read); and the amendment's diff from e2dff36 to 55b8da4 by `git diff` with its digits masked, then three of its phrases by `grep` (it names closed census folders and H3a job names as text: a known hit). Hashed: `AMENDMENTS-H3A.md` at 55b8da4 (the value cited) and at e2dff36. No Python start and no run. Not opened, listed or searched: the closed folders of H3a 7.1 and their parent, PREREG-H3A.md, the operator brief, the run log, the handover folder, any secrets or codex-home folder, any transcript, the run operator's branch and worktrees.
- **The citations of bd8f586 and 7d7fddb, night of 2026-10-23 (UTC)** (the owner's session, in this worktree). af19388 cited amendment 2 at bd8f586 (`AMENDMENTS-H3A.md` sha256 `1ab2a8b8…3327`, 63,608 bytes). This pass cites it at 7d7fddb (`8959c87b…3fbc`, 68,605 bytes), its revision to the run operator's third check (D1, D2 and e1-e15), in TODO-31, 3.6 item 3 (with a new bullet for the third check) and §17 item 16. It also aligns this record with that revision: the full gate may start when the replacement runner has not been started (TODO-33, 3.6 item 3, 11.3 item 2); the brief's rule 9 and H3a 10.3 last until the writer's second run has ended too; the copy of `SUBSAMPLE-H3A.json` is outside the section 2 exception, handed over at 2026-10-23T00:24:03Z as a list file with the owner's OK; the known-hit and set-aside rules cover the amendment and the run operator's companion file; and a double-fault station's two screens take about 2.5 CPU-h (8,850 s), not 2.4, so the screens of 15-23 replacements take from about 1.5 to about 57 CPU-h (7.5 item 4, 11.1). Its reads are in `SESSIONS.md` (the entry for the owner's session, night of 2026-10-23).
- **The fourth check and f90afdd, 2026-10-23** (the owner's session, in this worktree). The run operator's fourth check of amendment 2, of the diff from bd8f586 to 7d7fddb, is clean. f90afdd records it in the amendment's last paragraph, the only change since 7d7fddb, and PR #141 is out of draft. This pass cites amendment 2 at f90afdd (`AMENDMENTS-H3A.md` sha256 `c3c832d5…26c4`, 69,394 bytes) in TODO-31, 3.6 item 3 (with a new bullet for the fourth check) and §17 item 16. It adds the check's wording points f6-f12 to the addendum's contents (3.7 item 4). Its reads are in `SESSIONS.md` (the entry for the fourth check).
- **The merge of amendment 2, 2026-10-23** (the owner's session, in this worktree). The owner merged PR #141 into research main at 2026-10-23T04:41:14Z (00:41 EDT), as 2ff4dc1 (parents 7a83c2c and f90afdd). The merged `AMENDMENTS-H3A.md` has SHA-256 `c3c832d5…26c4`, the same as at f90afdd, and its diff from 7d7fddb changes only the "[Fri Oct 23.]" paragraph. This pass cites the merge in TODO-31, the Fri Oct 23 row of 2.1, 3.6 item 3 and §17 item 16. Read: `gh pr view 141` (state, merge time, merge commit); `git show` of the merged file, hashed only; `git diff --stat` from 7d7fddb and from f90afdd. No Python start besides the one that edited this record.
- **The scope files of batches 1 and 2, 2026-10-23** (the owner's session, in this worktree). TODO-7 records their hand-over and the owner's session's mechanical checks of them. Their reads are in `SESSIONS.md` (the entry for these files).
- **The walk script, 2026-10-23** (the owner's session, in this worktree). TODO-7 records the walk script (research PR #143) and its real-file preflight. 2.3 lists the script and the walk's four outputs for the freeze manifest, for the owner to confirm. Reads: `SESSIONS.md` (the entries for the walk-script workflow and the preflight).
- **The precondition's final check, 2026-10-24** (the owner's session, in this worktree). TODO-8 and 6.6 item 7 record its run and output; the two output files are added to the calibration's results folder. Its reads are in `SESSIONS.md`.
- **The walk, 2026-10-24** (the owner's session, in this worktree). TODO-7, 3.7 and 7.5 item 5 record the walk's run and outputs. The four output files are added in `paper/h3b/walk-e3/`. Its reads are in `SESSIONS.md`.
- **Freeze day, 2026-10-25 (UTC): the merge of main and the stage-1 run commit** (the owner's session, in this worktree). At 00:10:07Z, af90b3b merged research main 8adbd33 (PRs #122-#145, all those merged since 6f44692) into this branch. The merge was clean: only `klists_h3b.py` had changed on both sides, with the same bytes, and the merged tree differs from 8adbd33 in this branch's 11 files only. At 00:10:37Z, afb4f93 added `paper/h3b/OPSBENCH-H3B-COMMIT.txt` (sha256 `dfb6ef30…46c6`): the stage-1 run commit opsbench bd96ffa, its tree and its archive hash, and the frozen worktree `_work/opsbench-h3b`, detached at that commit (TODO-21; 15.5). Its reads are in `SESSIONS.md`.
- **Freeze day: the four checks** (workflow `wf_b732257e-c73`, done by 00:45Z, on the merged files). The rehash of every manifest row outside the H3a group against this record's citations: all match, with one citation typo (15.2). The pin checks (15.2). The self-tests and the opsbench tests (15.4). The folder-name scan of 3.4 (TODO-6). Their reads, runs and not-opened lists are in `SESSIONS.md`.
- **Freeze day: the text pass** (one agent of the owner's session's workflow, in this worktree). It applied the freeze checklist's text updates to this record: the title and Status; the open markers (TODO-1, 2, 3, 5, 6, 7, 9, 10, 13, 14, 21 to 26, 28, 29 and 31, and OWNER-28); 2.2-2.5, 3.1 item 5, 3.3 item 6, 3.4, 3.6 item 3, 4.2 item 5, 5.3, 6.3 item 7, section 10, 14.3 and 15.1-15.6; section 16, with the freeze-day decisions on the owner's word of 2026-10-25, 01:08Z; §17 item 16 and the new items 22 and 23; Appendices A and B, Sources, the Review log and these entries. It fixed one citation typo in three places (`SUBSAMPLE-EXT.json`, `5db18cf2…e031`). It created the H3b run log, `paper/h3b/H3B-RUNLOG.md`, and added the freeze-day entries to `SESSIONS.md`. Values still pending at its commit are placeholders in double brackets, which the owner's session fills before the freeze commit. Every hash it cites was checked by the freeze-day rehash, or comes from the commits named with it.
  - **Read:** the freeze checklist and its corrections (session scratchpad); this record; `SESSIONS.md`; `OPSBENCH-H3B-COMMIT.txt`; the headings and S1-1 lines of `PREDICTIONS-H3B-STAGE1.md`; the archive-hash lines and headings of `AVMIN-H3B-FROZEN.md`; the scratch copy of H3a's `OPSBENCH-RUN-COMMIT.txt` (`freeze\opsbench-run-commit.txt`, which gives the frozen H3a worktree's path as text); the four checks' output files in the scratchpad (the rehash table, the self-test log and the test log). Listed: the scratchpad's `freeze\` to depth 3, and `paper/h3b/` by name. Hashed: the final check's two outputs. Git: `log`, `status`, `ls-files`, `config`, and the subjects of the addendum's commits.
  - **Runs:** no Python start and no run. Edits with the Edit and Write tools, and two `sed -i` replacements in one table of this record. One commit in this worktree; no fetch and no push.
  - **Not opened, listed or searched:** `AMENDMENTS-H3A.md`, the closed folders of H3a 7.1 and their parent, `avmin\reported`, `D:\worldparts-data\h2`, the `h3b-handoff` folder, any codex-home or secrets folder, PREREG-H3A.md, the operator brief, the run log, `claude/h3a-run` and the `_work/h3a-*` worktrees, `_work/opsbench-h3a`, the workflow result files, and any transcript. It typed or printed no census k.
- **Freeze day: the review of the text pass and its fix pass** (two agents of the owner's session's workflow, in this worktree). A reviewer read the text pass's diff and found no blocking defect and seven fixes. The fix pass checked each and applied them: the final check's time (13:24:15Z, the commit of its outputs), the frozen worktree's path written as `_work/opsbench-h3b`, the scope of TODO-23 and 15.2 (the hand-over copies are checked before `filelist`), "go into" for values that come after the freeze commit, the run log's list of what is still to come, the text pass's reads above, and the review's and the fix pass's entries in `SESSIONS.md`. Their reads are in `SESSIONS.md`. The reviewer wrote only scratch files; the fix pass made one commit in this worktree, with no fetch and no push.
- **Freeze day: the last H3b tool call, the snapshot and the final scan.** The last H3b tool call printed its own UTC time: 2026-10-25T01:10:16Z. Then the owner made the snapshot `snapshot-20261025T012128Z` (01:21:28Z), and the run operator ran the final scan on it at 01:25:11Z (`SCAN-FINAL-20261025T012128Z.txt`; 3.3 item 6).
- **Freeze day: the slice after the scan** (the owner's session, logged as its own dated entry; 3.3 item 4). It writes the last call's time into the H3b run log, examines each new hit in short windows of text (3.3 item 6), fills the run operator's values (3.1 item 5; TODO-31) and the line count (TODO-1), runs `seal.py filelist` (2.2; Appendix B) and makes the freeze commit, which adds `FREEZE-H3B.sha256` and this record and updates `SESSIONS.md` and the run log. The public branch, the embargo scan, the PR and the captures follow the freeze commit; they go into the H3b run log (2.4, 2.5). Its reads and tool calls are in `SESSIONS.md` and the run log.
