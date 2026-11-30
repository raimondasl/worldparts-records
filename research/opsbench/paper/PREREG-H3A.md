# H3a: sampling and sealing of the E3 runs. Pre-registration (2026-10-16)

**Status.** Final; frozen by the commit that adds `paper/h3a/FREEZE-H3A.sha256` (the manifest of 2.2, written by the owner's session). After that commit, anything changed goes into a dated amendment (2.2.5). The owner took every choice of section 12 at its default on 2026-10-16. The results of the export check and the controls (0 item 10, 9.3.1, 10.4, 10.5), the choice of which pre-freeze files the manifest lists (2.2.3) and the self-tests on the freeze commit's files (10.6) were filled in by the owner's session on 2026-10-16, before the freeze commit. The sessions that wrote this record ran no census, gate, labeller or AV-min job on a reported k: the pre-freeze checks of section 10 used development k only, and the scripts in `h3a/` ran on fake inputs only (Appendix B). Two critics reviewed the first draft. The Review log at the end gives each point and what was done, and the finalisation of 2026-10-16.

**What H3a is.** H3a is the first of the two H3 freezes of the mid-November plan. The owner chose Path 1 on 2026-10-16:
- H3a about Mon Oct 19–20;
- sealed runs Oct 20–25;
- H3b about Oct 25–27;
- stage-1 runs to Nov 2;
- arXiv v1 about Nov 17, then the choice between TMLR at once and ICML first.

H3a fixes everything about **sampling and sealing** that must be fixed before the opsbench runs between the two freezes. H3b fixes the tools, the designs, the predictions and the analyses (section 1.2).

**Read for this record:**
- `PLAN-MID-NOVEMBER-2026-10-09.md` (§1.2, §1.3, §2 scenario A, §3 weeks 1–3, §4);
- `STUDY-PLAN-2026-10-07.md` (§2, §4 E3, §6);
- `../pilots/RUN2-CENSUS-2026-10-07.md`;
- `../pilots/RESULTS-AVMIN-B5-GATE-2026-10-11.md` and `RESULTS-AVMIN-B4-GATE-2026-10-10.md`;
- `../pilots/RESULTS-AVMIN-FRESH2-2026-10-10.md` (§1.1–1.3, the supported draws);
- `../pilots/PILOT-M1M1B-2026-10-07.md`;
- `../external/cladder/` (`FREEZE-HASHES.txt`, `PROTOCOL-draft.md`, `RUN-CONFIRM.md`, `RESULTS-CONFIRM-2026-10-12.md`, `DISCLOSURE-LOG.md`);
- `../survey-e5a/PROTOCOL.md` and `RESULTS.md`;
- in `C:\Users\raimo\world-model\worldparts-opsbench\`: `CENSUS.md`, `research/census_x.py`, `research/census_registry.json`, `research/courtesy_run.py`, `research/avmin_harness.py`, `research/avmin_calibrate.py`, `research/labeller.py` (seed guard), `generators/cells.py`, `generators/mutation.py`, `generators/scheduler.py`;
- `D:\worldparts-data\avmin\gate\gate_run.py` and the `summary.json` of its runs;
- in `C:\Users\raimo\world-model\worldparts\benchmarks\operations\`: `FREEZES.md` and `PREREGISTRATION.md` ("Test seed");
- the drand documentation (docs.drand.love: the specification page and the quicknet announcement, read 2026-10-16);
- the folder names under `D:\worldparts-data\` (every census k already used, section 3.2);
- the run commit c009b9e of opsbench (10.1, 10.2): `research/census_reported.py`, `research/e3_gate_run.py`, their tests, and the exports' `validation/bins.py` (the deadband cache, 10.2.9).

**Style.** As in `../h2/PREREG-H2.md` and `../pilots/LABELLER-DOCONLY-PREDICTIONS-2026-10-15.md`: plain, numbered, and every rule checkable. **The owner's rule for lines applies.** Every line comes from a document or a cited standard, and no line is moved after a census or gate output exists. A draw near a line is reported by the line as written.

**Words used here.**

| Word | Meaning |
|---|---|
| **k** | The census index. For each cell, census k selects one generated task: the test set's slot template j = k mod n of that cell (`generators/mutation.py` `census_slot`), drawn from the census stream with the public seed. Its first clean attempt is the draw |
| **cell, template j** | A cell is a (family, generator) pair. It has n test-set slots: F1/G-ind 5, F1/G-epa 5, F2/G-ind 8, F3/G-ind 8, F3/G-epa 8, F4/G-ind 4, F4/G-epa 4, so **42** in all. Template j is slot j of that cell (`generators/cells.py` `F3_TEMPLATES`, `F4_TEMPLATES`) |
| **version** | **0bc65c2:** the generator that admitted D1. **6613304** (HEAD): its draws are identical to 9ee0110's, and `generators/`, `opsim/` and `validation/` are unchanged through opsbench master 22fcdd1 (checked 2026-10-16). Both run from the census exports `D:/worldparts-data/census/src-<version>` |
| **X** | A privileged dependency, as the census code at 6b0ec50 counts it (section 5.4) |
| **Z** | The original gate's acceptance screen accepts the draw |
| **screen, full gate** | Each version's own admission path, from its export. **Screen:** `devset.screen_draw`, that is `seqval.f3_screen`. **Full gate:** the screen, then `devset.validate_screened` (`seqval.validate_draw`) |
| **supported** | A draw that the v1 tools cover: an F3/G-ind station, or an F3/G-ind train with no unit on a drive and control other than `vfd_flow` (section 6.5) |
| **sealed folder** | `D:/worldparts-data/census/sealed-h3a/` (section 7) |
| **closed** | Before unsealing, no person or agent who drafts, critiques or approves H3b, and no development run, opens, lists or searches it. Only the scripts of `seal.py` read it (and, for `h3a-scope`, `klists.py scope-extract`, 6.5.3), and they print only what 7.3.1, 7.4.2 and 7.5 allow (section 7.3) |
| **run operator** | A separate Claude Code session (the owner's option (a), 2026-10-16), started fresh with the brief `paper/RUN-OPERATOR-H3A.md`. It drafts, critiques and coordinates no part of H3b, and H3b's agents never get its transcript. The session that drafted this record never takes the role. Only the run operator starts the sealed runner and reads its counts |
| **run log** | `opsbench/paper/h3a/H3A-RUNLOG.md` in the private research repo: append-only, dated UTC entries of every digest, time, count and failure class of the runs. Never a job name or a result |
| **R, T_R** | The drand round that fixes every H3a k list, and the UTC time that names it (section 4) |

---

## 0. In short

1. H3a fixes three **E3 blocks** on the same census k:
   - **census X** on 1,000 census k at each of the two versions (2,000 draws), **sealed**;
   - the original gate's **screen** on a paired subsample: 23 k at both versions, 46 draws, **sealed**;
   - the **full gate** on 10 of those 46 draws. Its jobs are fixed now, and it **starts only after unsealing**, so that its run times cannot reveal screen verdicts before H3b (O5b).
2. **Every reported census k comes from k 1000–4999.** E3 uses 1000–2999. Development k (10000 and up, plus 0–50 already looked at) never mix with reported ones (section 3).
3. **Every H3a k list comes from one drand quicknet round R.**
   - R's number and time T_R are fixed in the public freeze entry and in its PR's title. T_R is the first 00:00 or 12:00 UTC at least 12 hours after the PR opens (O6).
   - R counts only if a web-archive capture dated before T_R shows the H3a hash and R.
   - The beacon is saved from two endpoints that must agree, and the lists come from hash ranking by a frozen, self-tested script that anyone can rerun (section 4).
4. **The census is `research/census_x.py` at opsbench 6b0ec50, byte for byte** (sha256 `94b5cfce…6035`). It runs through a thin wrapper that opens only the E3 block.
   - **X** counts the census's own X findings, with the frozen-command-tag rule of PR #16 as its own row.
   - **The 9 standing classes** each get their own row and are not counted in X (O1).
   - **The gold-rule patterns** are frozen by line range and hash (section 5).
5. **E3 strata are the 42 test-set templates, each weighing 1/42.**
   - The two train templates are oversampled about 5-fold, and the two certified-pump templates about 1.7-fold.
   - The 14 templates whose draws alternate with k (F1 deterioration; the F3 ambiguous class) are split into equal halves (O17).
   - The prevalence weights follow from the design (section 6.4).
6. **The paired subsample is a simple random sample of supported F3/G-ind k.** It is taken in the round's order from plant types alone. A pairing-only scope pass gives the plant types and writes nothing else.
   - The full gate runs on the first 5 of the 23 k that are not double-fault stations, at both versions (O5). It runs as built and, where the corrected R-a rule is undecided, continues to a corrected verdict within a 16 CPU-hour cap (O15).
7. **Sealing.**
   - Every census X and screen output goes to one sealed folder. Its runner's console goes into the folder too.
   - Before H3b, only `seal.py counts` (job counts per block and whether the runner is alive) and the list files are read.
   - Daily interim manifests go to a closed folder; only their SHA-256, time and file name (a UTC stamp) are committed. H3b lists the latest one.
   - H3b's agents and development runs are kept out by deny rules and checked by a transcript scan (section 7).
8. **Two protocols that ran before H3a are cited by hash only:** CLadder (in public, "an external case-study protocol" until Nov 10, 12:00 UTC) and the E5(a) survey (section 8).
9. **CPU (central, low–high):** the sealed blocks about **43 CPU-hours** (35–79); the full gate after unsealing about **39** (14–62); in all about 82 (49–142).
   - H3b's critical-path development runs (about 18 CPU-hours) come first. The sealed blocks then end about Oct 23 in the plan's middle case and about Oct 26 in its low case.
   - The full gate runs in the stage-1 window and yields first to the stage-1 bar items. In the middle and low cases it is likely to finish only in stage 2 (section 9).
10. **Before the freeze** (section 10): the census wrapper with a pairing-only draw and the E3 gate runner are built and merged (opsbench PR #26; the run commit c009b9e). The frozen opsbench worktree exists. The two timing checks ran on 2026-10-16 and are in the cost model. The export check passed at both versions, and the rerun of the census controls met 5.10 at both versions (10.4, 10.5).
11. **The run operator is a separate Claude Code session** (7.6.5), briefed by `paper/RUN-OPERATOR-H3A.md`. Deny rules in the owner's user settings refuse Read, Glob and Grep on the three closed folders (7.6.2).

---

## 1. Scope

### 1.1 Fixed by H3a

1. The seed blocks for every purpose, and the list of development k already used (section 3).
2. The drand chain, the round rule, the derivation of every H3a k list, and the script that applies it (section 4).
3. The census definitions (section 5):
   - versions, code and hashes;
   - what counts as X;
   - the frozen-command-tag rule;
   - the treatment of the 9 standing classes;
   - the gold-rule patterns;
   - errors and the controls precondition.
4. The E3 sampling (section 6):
   - population, strata, half-strata, allocation and inclusion probabilities;
   - the prevalence weights;
   - the paired subsample of 23 k and the rule for any replacement;
   - the screen on its 46 draws;
   - the full-gate list of 10 draws, its cap, its corrected-R-a rule and its start.
5. The sealing rule, the interim and final manifests, what may be read, the closed list, the transcript scan, the unsealing rule, and the rule that no development run uses a reported k (section 7).
6. The hashes of the external case-study protocol and of the E5(a) survey protocol (section 8).
7. The job lists, their run order and priority, their CPU, and the pacing (section 9).
8. What must be built and checked before the freeze (section 10).

### 1.2 Left to H3b (not in H3a)

1. **The labeller:** its frozen code and hash, the documented-only table, the margins (power ≤ 0.10, ln 3, ln 10), and its families and budgets. Its new-draw guard is narrowed to its own sub-blocks in H3b's tool freeze (3.3.6).
2. **AV-min:**
   - its thresholds (T_fit, DET_W and the rest of AVMIN.md §19);
   - its frozen commit, and its guard narrowed to its own sub-blocks (3.3.6);
   - the calibration's size and results (its k block and order are H3a's: 3.1, O11);
   - the precondition check;
   - any plant type it excludes;
   - which tolerance grades the gold of the 46 subsample draws (6.6.1: only full-gate draws get the gate's own tolerance).
3. **The E2 design:** operators, doses, draws, twins and baselines.
4. **The E4 design:** the 100 unmodified draws, the labeller on every rejection plus 10 acceptances, and how boundary cases count.
5. **E3 Y and W:** the labeller and AV-min on the 46 subsample draws, and every E3 analysis beyond the X weights of section 6.4. That includes:
   - the version comparison (McNemar);
   - the Y-and-Z count;
   - prevalence among screen-accepted draws;
   - how the as-built and corrected full-gate verdicts (6.6.2) enter the analyses;
   - which plant types, if any, are dropped from the Y and W analyses (6.5.8). Dropped k are replaced by the rule O21 fixes (6.5.8); H3b names the replacements by that rule.
6. **The predictions.**
7. **The stage-1 and stage-2 split:** the run order after H3b (within the limits of 9.6.1), the cut-off (Mon Nov 2, 11:00 UTC) and the slip rule (Mon Nov 9, 11:00 UTC).
8. **The drand round for the E4 and E2 k lists.** H3b names it by the same rule (section 4.8).
9. **Whether a stage-2 E3 extension runs, and its size.** If it runs, it continues the subsample order of section 6.5.
10. **The release decision** (D7).

### 1.3 In neither freeze

- LLM-SRBench (v2 only, the default of D6).
- The Codex replication (v2, if approved).

---

## 2. Times and the freeze record

### 2.1 Times (UTC; the owner's clock is UTC−4 until Sun Nov 1, then UTC−5)

| When (UTC) | What |
|---|---|
| Fri Oct 16 – early Sat Oct 17 | The draft, revised after the critics. The owner's decisions (section 12). The builds merged (opsbench PR #26, the run commit). The timing checks (10.9). This record |
| Sat Oct 17 – Sun Oct 18 | The export check and the controls (10.4, 10.5) end. The owner's final read |
| Mon Oct 19, by 18:00 | The freeze commit in the private research repo holds this record (the owner's choices are in section 12), the scripts (their constants are those choices, 10.8) and `FREEZE-H3A.sha256` (2.2) |
| Mon Oct 19, by 22:00 | The run operator opens the PR on `raimondasl/worldparts` with the public entry (Appendix A), with the owner's OK, after the embargo check of 2.3.4. It makes the web-archive captures of the PR page and of the raw `FREEZES.md` at the PR's head commit (2.4) and checks each at once (4.3.3). The owner merges; the run operator captures `FREEZES.md` on `main` again |
| Owner's night of Mon Oct 19 (about Oct 20, 02:00–10:00) | AV-min calibration (development, 13500–13999), first in the run order (9.3) |
| **T_R**, for example Tue Oct 20 12:00:00 (quicknet round 33231412) | Round R is published. The run operator saves both endpoints, checks the capture, and derives and verifies the k lists (4.3–4.6) |
| Tue Oct 20 | The scope pass (minutes), the scope file, the subsample list and the jobs files (6.5, 9.3). All are committed, with their digests in the run log. The run operator starts the sealed runner |
| Oct 20 – about Oct 23 (middle case), about Oct 26 (low case) | The sealed runs (census X and screens), paused while H3b's critical-path development runs (9.4). Daily counts and interim manifests (7.5) |
| About Oct 25–27 | The H3b freeze. It lists the latest interim manifest's SHA-256 (7.5) |
| After the H3b entry is public and captured | Unsealing (7.7). Then the full gate starts (O5b) |
| Mon Nov 2, 11:00 | The stage-1 cut-off (H3b). Its slip date is Mon Nov 9, 11:00 |
| From Tue Nov 10, 12:00 | Item-level CLadder material may be public (`DISCLOSURE-LOG.md`: "10 November 2026", read as the UTC instant when it is 10 November everywhere) (O18) |
| About Tue Nov 17 | arXiv v1. The CLadder authors get the preprint at least 7 days before it is public. Then the owner decides between TMLR at once and ICML first |

If the freeze slips, every row moves with it, and T_R is set again by rule 4.3.

### 2.2 The freeze manifest (the "H3a hash")

1. `FREEZE-H3A.sha256` is written by `h3a/seal.py filelist` (the owner's session, after 10.4 and 10.5 end): one line per file, `<sha256>  <label>`, LF line ends, in a fixed order. Its own SHA-256 (of the file's bytes) is **the H3a hash**.
2. **How each item is hashed.**
   - Items of the opsbench repo (`opsbench:` labels) are hashed from the bytes of `git -c core.autocrlf=false show <run commit>:<path>` (`seal.py filelist --git-repo <opsbench> --git-commit <run commit> <label>=git:<path>`), never from a working tree.
   - Items of the private research repo are hashed from a checkout with `core.autocrlf` `input` or `false`. After the freeze commit, each is checked against `git show <freeze commit>:<path>`.
3. It lists:
   - **This record:** `paper/PREREG-H3A.md`.
   - **The scripts:** `paper/h3a/klists.py`, `seal.py` and `build_jobs.py`.
   - **The run operator's brief:** `paper/RUN-OPERATOR-H3A.md` (7.6.5). The record wins where the two differ. A change to the brief after the freeze is a dated amendment, as for the record.
   - **The census code**, with the hashes of section 5.2: `opsbench:research/census_x.py`, `opsbench:research/census_registry.json`, `opsbench:research/census_export.sh`.
   - **The runner and wrappers:** `opsbench:research/census_reported.py` and `opsbench:research/e3_gate_run.py` (section 10), plus `opsbench:research/courtesy_run.py` and `opsbench:generators/scheduler.py`.
   - **`paper/h3a/OPSBENCH-RUN-COMMIT.txt`.** It holds the opsbench run commit's full id, its tree id and its archive hash, the SHA-256 of `git -c core.autocrlf=false archive --format=tar <commit>`, as `FREEZES.md` does for freeze-0a.
   - **The outputs of the pre-freeze checks** (section 10). The originals are `D:/worldparts-data/census/prefreeze-h3a.log` (10.4, 10.5), `D:/worldparts-data/census/controls-h3a/<version>/controls.json` (10.5, with the tag-plant controls), the six `D:/worldparts-data/census/h3a-timing-20261016/k110xx/timing.jsonl` (10.9.2), and the two 0bc65c2 screens' `status.json` (10.9.1, in the owner's session's temporary folder). Copies of all of them are in `paper/h3a/prefreeze/`, whose README maps each copy to its original. The manifest lists the copies, under their repository paths (`paper/h3a/prefreeze/<file>`): they are committed, so each can be checked with `git show` after the freeze. The originals stay where the runs wrote them.
   - **The two deadband caches the gate seeds from** (10.2.9, 13.16), labels `export-cache:0bc65c2/deadband-5fe65d6e2534.json` and `export-cache:6613304/deadband-5ccc5dcdf678.json`: the untracked files `validation/_cache/deadband-<hash>.json` of `D:/worldparts-data/census/src-0bc65c2` and `src-6613304`. The blob check of 10.4 does not cover them. Their SHA-256 is taken when the manifest is written, after 10.4 and 10.5 end, because a census run may add curves to them (10.2.9). The manifest's value is that snapshot; how a later file is judged against it is in 10.2.9.
   - **The external case-study files, under neutral labels:** `case-study/FREEZE-HASHES.txt`, `case-study/PROTOCOL.md`, `case-study/RUN-CONFIRM.md` and `case-study/RESULTS-CONFIRM.md`. Section 8.1 maps them to their paths.
   - **The survey protocol:** `survey-e5a/PROTOCOL.md`.
4. **The listing is never printed in public** before Tue Nov 10, 12:00 UTC: the public entry gives only the H3a hash and the number of lines.
5. Anything changed after the freeze goes into a dated amendment, never into an edit of this record.

### 2.3 The public entry and its PR

1. It goes in `worldparts/benchmarks/operations/FREEZES.md`, the log that holds the H1 and H2 entries. Appendix A has the text.
2. It gives:
   - the H3a hash, as the SHA-256 of the manifest file's bytes in the `<sha256>  <label>` LF format;
   - the number of manifest lines;
   - the chain, T_R and R;
   - one sentence on what is sealed.
3. **The PR's title and description also carry the H3a hash, the chain, R and T_R,** so that a capture of the PR page shows them (2.4).
4. **The embargo check, before the PR opens.** The run operator saves the PR title, the description, the branch name, every commit message and the diff to text files, and runs `seal.py scan --mode embargo` on them. It must report no hit for "cladder" (any case) or "2312.04350". Until Tue Nov 10, 12:00 UTC, the entry names "an external case-study protocol", never CLadder.

### 2.4 The web-archive captures (owner OK; made by the run operator)

1. **Right after the PR opens,** capture on web.archive.org:
   - the PR's conversation page;
   - the raw file at the PR's head commit: `https://raw.githubusercontent.com/raimondasl/worldparts/<head sha>/benchmarks/operations/FREEZES.md`.

   Each capture is checked as soon as it is made (4.3.3).
2. **After the merge,** capture `FREEZES.md` on `main`.
3. **Record** each capture's URL and its 14-digit Wayback time-stamp (UTC) in the run log, and again in the H3b record.
4. **No second time-stamp** (archive.today) of the same two URLs (O19): the 12-hour margin of 4.3.2 leaves time for a slow Save Page Now queue.
5. The Wayback capture is new practice for this study's freeze record. The record says so. The GitHub events feed keeps only the newest 100 events, so it is not relied on.

---

## 3. Seed blocks

### 3.1 The blocks (census k, all cells; `klists.py BLOCKS`)

| k | Block | Kind | Purpose | k lists from |
|---|---|---|---|---|
| 0–50 | looked-at | excluded | Looked at during the hook build (study plan §6) | never used |
| 51–999 | buffer | never used | None | – |
| **1000–2999** | **E3** | reported | E3: the census X sample, the paired subsample, its screen and full gate. A stage-2 E3 extension and any H3b replacement (6.5.8) continue the same order | **H3a's round** |
| 3000–3999 | E4 | reported | E4 false-rejection draws (about 300 k give 100 supported draws, section 6.5) | H3b's round |
| 4000–4999 | E2 | reported | E2 planted defects and their twins | H3b's round |
| 5000–9999 | reserve | reserved | Unassigned. A dated amendment names the purpose before the first use | – |
| 10000–10999 | dev-run1 | development | Run 1 (the M1/M1b pilot drew 10000–10054) and its reuse by the labeller and AV-min | – |
| 11000–11999 | dev-census | development | Run 2 census, controls, the frozen-rule recheck and the timing checks of 10.9 | – |
| 12000–12499 | dev-labeller | development | Labeller development | – |
| 12500–12999 | labeller-cal | development | Labeller calibration, if H3b uses one | – |
| 13000–13499 | dev-avmin | development | AV-min development (fresh blocks 13002–13061 and 13062–13121). New draws from 13122 | – |
| **13500–13999** | **avmin-cal** | development | **AV-min calibration only**, in increasing k over k mod 8 in {0, 2, 3, 6} (the AV-min in-scope templates) (O11) | none (increasing k) |
| 14000–14999 | dev-e2 | development | E2 development pilots (M8 at small doses, baselines) | – |
| 15000–19999 | dev-future | development | Later development | – |

### 3.2 Development k already used (found 2026-10-16)

Census k in the names of folders and files under `D:\worldparts-data\`. The scan skipped `h2/secrets` and the virtual environments.

| Census k | Where | Block |
|---|---|---|
| 0–10 | `mutation/{cmp, fix-review, golden-branch, golden-master, probe, review-identity, review-semantics, runs, scratch}`: the hook build (MUTATIONS.md, golden hashes at census k 0) | looked-at |
| 22 | `avmin/review-decisions/tie/k22m12`, a reviewer's fixture. Read as k 22 it is in looked-at; read as k 10022 it is in dev-run1 | either way excluded |
| 10002, 10018, 10022, 10038, 10042, 10046, 10050, 10054 | `mutation/pilot-m1m1b-20261007` (run 1 drew k 10000–10054); reused in `avmin/{bundles, runs, scratch}` and `labeller/{bundles, runs, review-soundness}` | dev-run1 |
| 11000–11007 | `census/{controls, controls-final, identity, timing, timing-final, timing-templates, review-controls, scratch, frozen-rule-2026-10-12}` | dev-census |
| 12000, 12003, 12006, 12010 | `labeller/{bundles, runs}` | dev-labeller |
| 13000, 13002–13121 | `avmin/{calib, bundles, jobs, runs, scratch, scratch-b5, regrade, gate}`; the labeller on 13006, 13014, 13016, 13024 and 13064 | dev-avmin |

Other streams are not census k:
- the acceptance stream k 0–9 in `mutation/cmp/*/accept`;
- the development and test streams.

The documents agree with the scan:
- STUDY-PLAN §6: "census k 0–50 during the hook build";
- CENSUS.md: run 1 used 10000–10054, and run 2 used 11000–11999;
- `labeller.py`: new census k only from 12000–12999;
- `avmin_harness.py`: new census k only from 13000–13999.

No census k from 51 to 9999 appears anywhere.

### 3.3 Rules

1. Reported runs use census k below 10000 only, from their own block. Development uses 10000 and above. **Reported and development draws are never pooled.**
2. k 0–50 and 51–999 are never used.
3. A k of one block is never used for another block's purpose, and a reported k is never used in development, **including by regenerating its draw**. Draws are deterministic from the public seed and k, so any tool can rebuild a reported draw without opening a folder; 7.6.3 checks for this.
4. **The development guards stay as they are:**
   - `census_x.py` (DEV_BLOCK 11000–11999);
   - `avmin_harness.check_k` (refuses k < 10000; new draws only from 13000–13999);
   - `labeller.py` (new census k only from 12000–12999);
   - `pilot_m1_m1b.py` (k ≥ 10000).

   **`mutation_draw.py` has no guard.** A development run with it must pass k ≥ 10000, and the transcript scan of 7.6.3 looks for any census k in 1000–4999 in development commands. H3b's E2 runner must refuse k outside 4000–4999.
5. **The reported runners** (`census_reported.py`, `e3_gate_run.py`; section 10) refuse, before anything is drawn:
   - any k outside 1000–2999;
   - a k-list file whose SHA-256 differs from `--klists-sha256` (the value the jobs files carry and the run log records);
   - for census X: a k not in the k list of its own cell and template; for the census X job on subsample k (`x-…-sub`), a k not in the subsample;
   - for the scope pass: a k not in the `E3-sub` order;
   - for the screen: a k not in the subsample; for the full gate, a k not in the full-gate list;
   - a subsample file whose SHA-256 differs from `--subsample-sha256`.

   `build_jobs.py accepts` is this rule on a job's command line, and its self-test applies it to every job.
6. **AV-min calibration uses 13500–13999 and nothing else does;** labeller calibration, if any, uses 12500–12999. New AV-min development draws come from 13122–13499.
   - **These sub-blocks are not enforced by today's guards:** `labeller.py` allows new draws anywhere in 12000–12999, and `avmin_harness` and `gate_run.py` anywhere in 13000–13999. Until H3b, they rest on review.
   - H3b's tool freezes narrow the guards to the sub-blocks.
   - The H3b record lists every k drawn in 12500–12999 and 13500–13999, from the folder names under `D:\worldparts-data\`.
7. The reserve 5000–9999 is opened only by a dated amendment, made before its first run.
8. A change to this table after the freeze is a dated amendment. It never moves a k already drawn.

---

## 4. The k lists from one drand round

### 4.1 The chain

**drand quicknet (O7):**

| Field | Value |
|---|---|
| Chain hash | `52db9ba70e0cc0f6eaf7803dd07447a1f5477735fd3f661792ba94600c84e971` |
| Period | 3 s |
| Genesis | 1692803367 (2023-08-23T15:09:27Z) |
| Scheme | `bls-unchained-g1-rfc9380` |
| Beacon ID | `quicknet` |
| Group hash | `f477d5c89f21a17c863a7f937c6a6d15859414d2be09cd448d4279af331c5d3e` |

Sources: docs.drand.love, the quicknet announcement, read 2026-10-16; the chain info of two endpoints, fetched 2026-10-16 (10.7). quicknet replaced the deprecated fastnet. The announcement says the legacy 30 s chain might be deprecated.

- **Confirmed 2026-10-16 (10.7).** `https://api.drand.sh/<hash>/info` and `https://drand.cloudflare.com/<hash>/info` both give the hash, period, genesis, scheme, beacon ID and group hash of the table. The first four match `klists.py`'s frozen constants (`CHAINS`); the script holds no beacon ID or group hash. The run operator reads the info of both endpoints again before it saves the beacon (4.4.1).
- **Round arithmetic** (drand specification): round 1 is at genesis. The time of round r is genesis + (r − 1) × period.
- **`klists.py` derives only from the frozen chain** (`FROZEN_CHAIN`). Using another chain is an amendment that changes the script, with a new hash, before its round.

### 4.2 If quicknet does not deliver

1. **R not published within 72 hours after T_R:** a dated public entry names a new T_R on quicknet by rule 4.3. No round is ever chosen after its randomness is known.
2. **quicknet retired before T_R:** the legacy default chain is named by an amendment made before its round:
   - chain hash `8990e7a9aaed2ffed73dbd7092123d6f289930540d7651336225dc172e51b2ce`;
   - 30 s period;
   - genesis 1595431050.

### 4.3 The round rule

1. **The public entry and the PR's title state T_R and R.**
   - T_R is a whole UTC hour, 00:00 or 12:00.
   - R is the first quicknet round whose time is at or after T_R (`klists.py round --at T_R`).
   - Example: T_R 2026-10-20T12:00:00Z gives round 33231412, published at exactly 12:00:00Z.
2. **T_R is the first 00:00 or 12:00 UTC at least 12 hours after the PR opens (O6)** (`klists.py tr --pr-opened <UTC>`). Example: a PR opened Mon Oct 19, 22:00 gives T_R Tue Oct 20, 12:00. The alternative, not taken, was 2 hours plus a second time-stamp (O19).
3. **Condition.** At least one web-archive capture (2.4.1) must:
   - carry a 14-digit Wayback time-stamp before T_R; and
   - show, in its archived content, both the H3a hash and R.

   The run operator saves the archived content and runs `klists.py check-public --round R --capture <stamp> --archived <file> --h3a-hash <hash>`.
   - It checks each capture as soon as it is made. If none is accepted, it captures again, still before T_R, and tells the owner. After T_R it runs the check again on the saved content.
   - A failed fetch of the archived content (an error, a redirect stub, a rate-limit page) is retried. It is not a capture that fails.

   This puts into practice the plan's "the first public random-number round after the H3a hash is public", with a third-party time-stamp.
4. **If the condition fails, R is void.** It is never used, even after it is published. A new dated entry names a new T_R by point 2, before anything is derived.
   - The absence of a capture is established only by a Wayback CDX query for the two URLs of 2.4.1, made after T_R and recorded with its output in the run log.
   - A capture whose archived content does not show both the hash and R does not count.

**Why a fixed round rather than "the first round after the hash is public".** quicknet publishes every 3 seconds, and the moment the entry becomes public is known only to the minute (the merge, the capture). A round named in advance and checked against a third-party capture is the stricter form of the same idea. It follows the opsbench precedent: "The round number is fixed in that commit."

### 4.4 The beacon

1. **Save the beacon from two endpoints.** After T_R, the run operator first reads the chain info of both endpoints again (`/<chain hash>/info`). Every field of the table of 4.1 must match, or the derivation stops. It then saves, unchanged, the JSON of `GET https://api.drand.sh/<chain hash>/public/<R>` and of `GET https://drand.cloudflare.com/<chain hash>/public/<R>` (api2 or api3 may replace either). The files are `H3A-BEACON-R<R>-<host>.json` in the private repo. The URLs and UTC fetch times go into the run log and into `KLISTS-H3A.json`. A fetch that fails, or whose JSON does not parse or names another round, is retried and never kept as a beacon file.
2. **Check them.** `klists.py derive` refuses unless:
   - there are two files from two different hosts, each URL naming the chain hash and `/public/<R>`;
   - both give the same round R, signature and randomness;
   - `randomness` equals SHA-256 of `signature` (the drand specification's derivation).

   Any refusal stops the derivation and is logged as a deviation.
3. **What this proves, and what it does not.** The self-consistency check alone would pass a made-up beacon. Agreement of two independent endpoints ties it to the chain. **Anyone can refetch round R from any drand endpoint and compare.**
4. **Optional BLS check.** The run operator may also verify the BLS signature with the drand client and record it. Anyone can do the same later.

### 4.5 The derivation (`worldparts-h3a-klists-v2`)

1. **seed** = SHA-256(signature bytes), which equals the beacon's `randomness`.
2. **master** = SHA-256 of these bytes, in order:
   - `"worldparts-h3a-klists-v2"`;
   - 0x00;
   - the chain hash (32 bytes);
   - R as 8 bytes, big-endian;
   - the seed.
3. **The key of a k.** Each eligible k of a list gets the key SHA-256(master ‖ `"<purpose>"` 0x00 `"<stratum>"` 0x00 `"<k in decimal>"`), compared as lowercase hex. Ties fall back to k; none has been seen.
4. **The order.** A list is its eligible k sorted by key. A sample of size n is the first n of that order. A larger sample continues the same order, so every prefix is a simple random sample of its eligible set.
5. **Half-strata (O17).** In 14 templates the draw alternates with k (`census_slot`, 6.1):
   - the 10 F1 templates, by k mod 2;
   - the 4 F3 ambiguous templates (j4 and j5 of F3/G-ind and F3/G-epa), by (k // 8) mod 2.

   Each half is ranked under its own label `<cell>|j<j>|s<s>` and gives n_h / 2. The template's list interleaves the halves (s0, s1, s0, s1, …), so every even prefix holds both halves equally. In 1000–2999 each half is exactly half of the template's eligible k.
6. **The lists H3a derives:**

| Purpose | Stratum label | Eligible k | Used for |
|---|---|---|---|
| `E3-X` | `<cell>\|j<j>` (or its two halves), for each of the 42 templates | k in 1000–2999 with k mod n = j | the census X sample (section 6.3): the first n_h of each |
| `E3-sub` | `F3/G-ind` | k in 1000–2999 with k mod 8 in {0, 2, 3, 6} (1,000 k) | the paired subsample, any replacement and any continuation (section 6.5) |

No list is derived for AV-min calibration: it uses 13500–13999 in increasing k (O11), whatever time it starts.

### 4.6 The output

1. **The file.** `KLISTS-H3A.json` holds:
   - the derivation id, the chain, R and its time, the randomness and the master;
   - the beacon sources (URL, fetch time, SHA-256 of each saved file);
   - the allocation and the split templates;
   - all 42 E3-X lists (1,000 k);
   - the E3-sub order (1,000 k);
   - a digest, the SHA-256 of the canonical JSON.
2. **Commit and check.** `klists.py verify --klists KLISTS-H3A.json --beacon <file> --beacon <file>` re-derives from the saved beacons and must find the file byte-identical. The file and both beacons are committed to the private repo before any job starts. The file's SHA-256 goes into the run log and into every job's command line, and the reported runners check it.
3. **Anyone can re-derive the lists** from the public beacon with the frozen script, and so check that no list was hand-picked.

### 4.7 Tests (`klists.py selftest`, run 2026-10-16; Appendix B)

1. **Round arithmetic.** Genesis is round 1, and rounds round up. Four sample times each land between rounds R−1 and R. drand's own CurrentRound formula agrees at each round's time. The examples give 33231412 (12:00) and 33217012 (00:00). A non-UTC time is refused; a 14-digit Wayback stamp is read as UTC.
2. **The T_R rule.** A PR at 22:00 gives 12:00 the next day; exactly 12 hours gives that boundary; one second later gives the next one.
3. **Beacon checks.** A wrong round, a randomness that does not match and a missing randomness are each refused. So are one source only, two disagreeing endpoints, the same host twice, a URL of another round, and a chain other than the frozen one.
4. **The blocks.** They are contiguous and disjoint. Every development k found in 3.2 lies in an excluded or development block. The allocation sums to 1,000. `CELL_N` and the ambiguous templates match `generators/cells.py`, and the two k rules match `generators/mutation.py` `census_slot` (read as text).
5. **The lists.**
   - Every stratum list has its size, its block and residue, and no repeats.
   - The 14 split templates have equal halves in the frame and interleaved halves in the list; F2's parity is fixed by j.
   - No list touches a used development k.
   - The orders are permutations of their frames, and purposes are separated.
   - The derivation is deterministic, and its known-answer digest is fixed in the script.
6. **Uniformity.** Over 300 fake rounds, the selection frequencies of the 250 eligible k of F3/G-ind j2 give a dispersion statistic of 260 on 249 df. The accepted band is 150–361.
7. **verify.** A byte-identical file passes. A hand-edited k under the old digest, a reordered list with a recomputed digest, and a beacon file other than the one recorded are each refused.
8. **The subsample rule.**
   - It keeps 23 supported k in the round's order, and skips a k with no clean draw.
   - A record with no status, or any status other than `ok` and `no clean draw`, stops the rule.
   - The full-gate list is the first 5 k that are not double-fault stations; the frozen parameters are recorded.
   - The rule stops where the scope ends and names the next batch.
9. **The scope reader and extract** keep only the plant fields of F3/G-ind records, and refuse a k in two files.
10. **check-public** accepts a capture before the round's time that shows the hash and R, and refuses one at the round's time, one without the hash, and one without R.

### 4.8 E4 and E2

H3b names its own round, by rule 4.3 and in its own entry, for the E4 (3000–3999) and E2 (4000–4999) lists. It uses the same derivation with purposes `E4` and `E2` and strata fixed in H3b. H3a fixes only this rule.

---

## 5. Census definitions

### 5.1 Versions and exports

1. **The two versions:** 0bc65c2, and 6613304 (HEAD).
2. **The exports.** Each runs from its fresh `git -c core.autocrlf=false archive` export: `D:/worldparts-data/census/src-0bc65c2` and `src-6613304`.
3. **Before the first job,** `census_export.sh export` checks every blob id against its commit (as on 2026-10-07: 144 and 199 blobs, 0 differ). The log goes into the freeze manifest.
4. **The interpreter:** `D:/worldparts-data/mutation/venv-branch/Scripts/python.exe -P` (Python 3.12.13, numpy 2.5.3, scipy 1.18.1, pandas 3.0.6, wntr 1.5.0; CENSUS.md §0). Each `run.json` records the library versions.

### 5.2 Code (opsbench PR #16, merge 6b0ec50, 2026-10-12T06:38:25Z; unchanged on master 22fcdd1)

| File at 6b0ec50 | SHA-256 | git blob |
|---|---|---|
| `research/census_x.py` (3,554 lines) | `94b5cfced224bbdef2d34b1b6cc1bc8d583b39893d899fef459f94ea6fe56035` | `6c7a329c0c43d9ed9d7b1d5134f55e6a9e7b312a` |
| `research/census_registry.json` | `71449114dfd2e7f7f70f4d9142010f7533bfafc14d53ace70d58fcb96a13688b` | `0ff125e24e98ebfbe517b235351e92ceb5ccec09` |
| `research/census_export.sh` | `2255b594f53e47249d2c69cda4f5f9cbe396083821b36b05aee689c14d57c75b` | `cbcec0eccbb2542be267936b4cdbd79cf038509d` |
| `tests/test_census_x.py` | `1905de9df133a604e6f1ef241a6534f95138b92588c67223d8cd75dae46beb11` | `7ebe94cb238a45ca4b2b317934c8abfbe4a0370b` |
| `CENSUS.md` (documentation) | `c008b4d10b2977fa88ff611a8f800d16bbd85c5a75bb07565cdf9bd9abd4f468` | `88657c7ff710d747463f3a368fe9004f97b5da27` |

1. **How these hashes are taken.** A file hash is the SHA-256 of the bytes of `git show 6b0ec50:<path>`. A line-range hash is the SHA-256 of those lines joined by LF, the last line included with its LF, for example `git show 6b0ec50:research/census_x.py | sed -n 996,1061p | sha256sum` (rechecked 2026-10-16 for the three ranges of 5.5 and 5.8).
2. **Byte for byte.** Reported runs use `census_x.py` and the registry exactly as above.
3. **The wrapper.** `census_x.py` refuses census k outside 11000–11999, so reported runs go through `research/census_reported.py` (section 10.1). The wrapper:
   - imports `census_x`;
   - replaces only its k guard (the E3 block and the derived lists, 3.3.5) and its output root, and adds the pairing-only draw of 6.5.3;
   - checks both hashes at start.
4. **Agreement with the tag-rule run.** Between 1391d3f, the commit that ran the tag-rule recheck and planted controls, and 6b0ec50, `census_x.py` changed only in its docstring, and the registry gained two `notes` fields.

### 5.3 What runs on each draw

1. **The command:** `run --checks all`, which runs registry, plant_inp, gold_rules, d2, f4_flip, leak and selftest.
2. **The draw.** It is the first clean attempt (attempts 0–9). No k is replaced: a k with no clean draw is listed with its reasons.
3. **Realisation r1 only.** The frozen command tag is a property of the bundle the agent gets (CENSUS.md §3.5), so the census names its realisation.
4. **Constants, as in the code:**
   - **F4 flip scan:** 1-D, 40 points per unknown; 2-D, 15 × 15, with the box on.
   - **Leak check:** one joint perturbation (LEAK_REL 0.05, LEAK_FAULT 0.9, LOGGED_SHIFT 0.1). Its generator is seeded by SHA-256 of `census-leak:<cell>:<k>:<attempt>`.
   - **Print tolerance:** half a unit of the last printed digit, inclusive.

### 5.4 What counts as X

1. **A draw is X** when its `census.json` carries at least one finding of class `X` (`summary.X > 0`).
2. **The rows** (channel and kind):

| Channel | Kinds |
|---|---|
| Input boundary | `no_source`, `value_mismatch`, `convention_mismatch`, `outside_documented_tolerance`, `outside_declared_range`, `frozen_tag_truth_moves` |
| plant.inp | `not_documented_reference` |
| Gold rules | `rule_unstated` |
| D2 | `certified_pump_with_asbuilt_nuisance`, and its reverse |
| Leak | `hidden_input_changes_document`, `exact_logged_value_in_document` |

3. **Three counts are reported:**
   - **X**, the primary;
   - **X without the frozen-command-tag row.** That row is the same at both versions and comes from the historian, not from the documents (CENSUS.md §3.5);
   - **each row on its own.**

### 5.5 The frozen-command-tag rule (as merged in PR #16; CENSUS.md §1.2)

**Code:**
- `census_x.py` lines 996–1061, `frozen_runs` and `tag_agreement` (SHA-256 of those lines `cfe28523bd9c79e295e38bba5d1f34ac16f7850b929d8c9ed2cf8fdcd9250525`);
- lines 1796–1814, `_tag_tol` (`32d998e3ae393a88c1373c3f0880f139ebe17fc13bae1d75099838dece77aa42`).

**The rule:**
1. **Tags.** It covers the logged command tags whose stated accuracy is "exact (commanded value)": SC-101 and SC-5k0 (drive frequency) and FC-001 (valve travel command).
2. **Rows.** It reads them as the reference cleaning keeps them:
   - Good quality only;
   - timestamps to UTC in the stated zone, with the ambiguous autumn hour dropped;
   - on the export grid;
   - under-range rows removed.
3. **Intervals.** Only intervals on which the unit runs throughout are compared.
4. **Tolerance, from the documents:** half a unit of the tag's printed decimals (instruments.csv), plus the exception deadband (plant.md: "more than 0.1 % of the instrument span") times the span. That is 0.065 Hz for SC tags and 0.105 % travel for FC-001.
5. **Frozen run:** two or more consecutive kept rows with one value.
6. **X findings:**
   - `frozen_tag_truth_moves`: a frozen run has a running row beyond the tolerance of the gate's value;
   - `value_mismatch`: a live row is beyond it.

   No share of the record is forgiven, and no ramp allowance is added.
7. **What a missing document element means.** A census error, never a pass.
8. **Planted controls:** 4 of 4 at both versions on 2026-10-12 (CENSUS.md §2.6). They are rerun at the run commit before the freeze (section 10.5).

### 5.6 The nine standing classes (O1)

These appear identically at both versions. The census records them as `declared`, not as X. Run 2 asked H3 to fix each one (RUN2-CENSUS, decision 1).

**The treatment (O1).** None is counted in X. Each is reported in its own row with its prevalence. A secondary count, **X-literal**, adds the classes marked † to X: inputs or rules with no source in the bundle. It departs from STUDY-PLAN §4 E3's literal X (13.9).

| Class | What it is (CENSUS.md §1.2) | Where | Treatment and the document behind it |
|---|---|---|---|
| `uv_sleeve_fouling` † | Sleeve fouling rate 0.01/day and the start state, stated nowhere | trains | A nuisance constant no document states. STUDY-PLAN §2 gives such parameters "an explicitly declared range, labelled as an assumption" in W_D, so its effect on validity is what the labeller's ranges measure. Own row |
| `sensor_drift_unstated` † | Turbidity and UV-window drift laws, stated nowhere | tags with drift | As above. Own row |
| `stopped_pump_loss` † | Forward loss of a stopped pump (30), no document | G-ind stations with a standby unit | As above. Own row |
| `station_compliance` † | Header pocket compliance, no document | G-ind stations with steps where no pump runs | As above. Own row |
| `leak_exponent_unstated` † | The leak's pressure exponent (0.5–1.0), in no F1–F3 ticket | draws with a leak | As above. Its range 0.5–1.0 is the one the F4 ticket states (GOLD_RULES `f4.leak_exponent`). Own row |
| `reference_clearwell_level` | The filtration reference clearwell level, stated only in plant.inp | filtration | plant.inp is in the bundle and is declared "a model of the plant as documented" (CENSUS.md §1.3), so the value has an agent-visible source. When it differs from plant.inp's CW head, the census already counts X (as at 0bc65c2). Own row |
| `f4_second_point_coarse_print` | The second test point printed to 1 % travel, while the gold uses 0.1 % | F4 valve_main, leak_wear | Within print tolerance, so it fails STUDY-PLAN §4 E3's X test ("differs … beyond a print-precision tolerance"). Its effect on the F4 gold is measured by the flip scan. Own row |
| `precision_leak` (plant.inp) | The filter TCV printed to 12 significant figures in plant.inp and to 3 in plant.md | trains, filtration | A leak toward the agent, the mirror failure: "Leaks without invalidity are reported as the mirror failure" (STUDY-PLAN §2). Reported in the leak table |
| `grading_convention_unstated` † | Tolerances, determinability width, the ambiguous +1 slack, Asimov thresholds, the F4 linearisation point (`DECLARED_CONVENTIONS`, 7 entries) | every draw | Stated in the benchmark's public pre-registration, not in the task. By construction it is on every draw at both versions, so it cannot separate channels or versions. Reported once as a standing finding, with where each convention is stated |

**Why.**
- The classes are identical at both versions by construction, so they cannot change the version comparison.
- Counting them would put every draw at X at both versions (`grading_convention_unstated` is on every draw), and X would no longer separate channels.

**The alternative, not taken.** Count the † classes as X, as STUDY-PLAN §4 E3's words "an input with no source" read literally. X-literal reports that count either way.

**The HEAD negative control.** Under this treatment, a HEAD control that is `pass_modulo_standing` with only these nine classes counts as a pass (CENSUS.md §3.2).

### 5.7 The plan's own declared classes

These are reported in their own rows, never as X:
- `f4_flip_1d`, `f4_flip_box`, `f4_gray_reachable`;
- `gray_at_truth`, which leaves the flip denominators;
- `quantised_span`.

### 5.8 The gold-rule patterns

1. **Where they are.** `GOLD_RULES` and `DECLARED_CONVENTIONS` are in `census_x.py` lines 2506–2571 (SHA-256 of those lines, by the convention of 5.2.1, `cb6266660cd824e4cf7d72fe7baaf86f4a95266d422b1518bd8bfb039d1235db`).
2. **What they hold:**
   - **33 patterns:** F3 12, F4 11, F1 4, F2 6;
   - **7 declared conventions:** F3 3, F4 2, F1 1, F2 1.
3. **Matching.** Each pattern is matched with `re.search(pattern, task.md, re.S)`. Conditional patterns apply only when their condition holds: the excluded-faults list, a second test point, or `worn_pump` or `leak` as an F4 unknown. A pattern not found is `X rule_unstated`.
4. **They are frozen as written.**
5. **Limit.** The patterns are HEAD's literal sentences. So the channel cannot flag HEAD by construction, and a rule stated in other words counts as unstated. The paper says so (CENSUS.md §1.4, §3.3).

### 5.9 Errors, missing draws, pairing

1. **Census errors** (`unregistered_input`, `resimulation_failed`, `unparsed_document`, `error`):
   - they are reported per stratum;
   - in a prevalence, an error draw leaves the stratum's denominator;
   - bounds with every error counted as X, and with none, are reported beside it.
2. **A k with no clean draw** is not replaced. The stratum's n is what remains, and the k is listed.
3. **Pairing.** After unsealing, `census_x.py pair` compares the two versions' pairing records per (cell, k). Any pair whose plant differs is listed. A subsample k whose 0bc65c2 plant differs from HEAD's scope record is reported as such; the subsample and any drop or replacement (6.5.8) use HEAD's plant fields only.

### 5.10 The controls precondition (section 10.5)

Before the freeze, `controls` runs at both versions with the run commit's census code, on development k only (11000–11007 and the development slots). It must give:
- **0bc65c2:** 3 of 3 pass;
- **6613304:** 10 of 10 pass, or pass only modulo standing classes, with no class outside the nine;
- **tag plants:** 4 of 4 at both versions.

Any other outcome stops the freeze, and the owner is asked.

---

## 6. E3 sampling

### 6.1 The population

The census draws of the test-set composition:
- **between templates:** each of the 42 templates (cell, j) weighs 1/42;
- **within a template:** the draw is what a census k with k mod n = j gives.

The generator draws each (cell, k, attempt) from its own seed sequence. So draws are independent across k, and a uniform sample of k is a random sample of the template's draws.

**k-dependent sub-structure.** `census_slot` sets part of the slot from k itself: F1's deterioration is on when k is even (n = 5, so it alternates within a template), and the F3 ambiguous templates' class is `AMBIGUOUS_CLASSES[(k // 8) mod 2]`. F2's fouling stratum also follows k's parity, but n = 8 fixes it by j. A simple random sample of a template is still unbiased, but its mix of the two halves would be random. H3a samples the halves equally (4.5.5, O17), which matches the population's exact 50/50 split.

### 6.2 Strata and allocation (O2)

The strata are the 42 templates; 14 of them are split into two equal halves (6.1). The same k lists run at both versions.

| Cell | Templates j | n_h per template | Draws per version | Eligible k per template in 1000–2999 (N_h) | Inclusion probability n_h / N_h |
|---|---|---|---|---|---|
| F1/G-ind | 0–4 (each 9 + 9 by k mod 2) | 18 | 90 | 400 | 0.045 |
| F1/G-epa | 0–4 (each 9 + 9 by k mod 2) | 18 | 90 | 400 | 0.045 |
| F2/G-ind | 0–7 | 18 | 144 | 250 | 0.072 |
| F3/G-ind | 0, 1, 3, 4, 5, 7 (j4, j5: 9 + 9 by class) | 18 | 108 | 250 | 0.072 |
| F3/G-ind, **trains** (j2 single train, j6 no-fault train) | 2, 6 | **118** | 236 | 250 | 0.472 |
| F3/G-epa | 0–7 (j4, j5: 9 + 9 by class) | 18 | 144 | 250 | 0.072 |
| F4/G-ind | 0, 1, 3 | 18 | 54 | 500 | 0.036 |
| F4/G-ind, **certified pump** (j2, leak_wear) | 2 | **40** | 40 | 500 | 0.080 |
| F4/G-epa | 0, 1, 3 | 18 | 54 | 500 | 0.036 |
| F4/G-epa, **certified pump** (j2) | 2 | **40** | 40 | 500 | 0.080 |
| **Total** | 42 | | **1,000** | | |

**Why this allocation.**
- STUDY-PLAN §4 E3 oversamples trains and F4 certified pumps, "because trains are only 2 of the test set's 42 slots".
- Proportional allocation would give 23.8 per template. Trains get 118, about 5 times that: about 236 train draws per version, of which about a third are direct-on-line (section 6.5).
- Certified pumps get 40, about 1.7 times. Each certified F4/G-epa draw costs about 5.7 CPU-minutes (section 9.1).
- The other templates get 18.

### 6.3 Selection

1. Each template's k list is the first n_h k of its `E3-X` order, or n_h / 2 from each half's order, interleaved (4.5).
2. The lists are fixed when `KLISTS-H3A.json` is committed, before any job.

### 6.4 Weights (fixed by the design)

1. **The estimator.** For any draw-level indicator y (X, a row, a standing class) at one version, the composition-weighted prevalence is P = Σ_h (1/42) × ȳ_h, where ȳ_h is the share in template h. In a split template, ȳ_h is the mean of its two halves' shares (each half is exactly half of the template's k, so this is self-weighting).
2. **Its variance** is Σ_h (1/42)² × s²_h / n_h, with s²_h / n_h replaced by the halves' (s²_h0 / n_h0 + s²_h1 / n_h1) / 4 in a split template. There is no finite-population correction: the population is the generator's, not the block.
3. **Per draw,** the weight is (1/42) / n_h:
   - a train-template draw weighs 1/(42 × 118);
   - a draw in an 18-draw template weighs 1/(42 × 18).
4. **Also reported:** per stratum and per cell, unweighted.
5. **Everything else is H3b's** (1.2, item 5).

### 6.5 The paired subsample (23 k, 46 draws)

1. **The frame.** F3/G-ind k in 1000–2999 with k mod 8 in {0, 2, 3, 6}, 1,000 k. These are the AV-min harness's in-scope templates (G-ind, not ambiguous, not filtration; `avmin_harness.py` line 440):
   - j0: a single fault on a station;
   - j2: a single fault on a train;
   - j3: a double fault on a station;
   - j6: a no-fault train.
2. **Supported.** A draw is supported when:
   - its archetype is `station` (with or without a drive); or
   - its archetype is `train`, no unit has a drive, and the control is not `vfd_flow`.

   This is the set of "supported draws" in RESULTS-AVMIN-FRESH2 §1.3, and the plan's "F3/G-ind stations and direct-on-line trains".
3. **The scope pass (not sealed, but closed).**
   - It is `census_reported.py draw --pairing-only` at HEAD (realisation r1 is not written), on batch b of the `E3-sub` order: the k at positions 60b to 60b + 59. Batch 0 runs first.
   - **Pairing-only** means: each k is drawn in memory (first clean attempt), and only its plant fields are appended to `D:/worldparts-data/census/h3a-scope/batch-<bb>-pairing.jsonl`: cell, k, attempt, status, archetype, control, drive, the version and the number of redraws. No task, gold, datasheet, fault, fingerprint or bundle is written, and nothing but counts is printed (10.1.2).
   - `klists.py scope-extract` copies the plant fields of every batch into `SCOPE-H3A.jsonl`, which is committed. That file is the only scope output anyone reads; the `h3a-scope` folder is on the closed list (7.3.3).
   - The plant is the same at both versions for the same k (pairing, 56 of 56 in run 2), so HEAD's scope holds for both. Any difference found after unsealing is reported by 5.9.3.
4. **The rule.** Walk the `E3-sub` order and keep each supported k until 23 are kept (`klists.py subsample`).
   - A k with no clean draw, or an unsupported one, is skipped and listed.
   - A record with any other status, or none, stops the rule (an error, never a skip).
   - If the scoped batches hold fewer than 23 supported k, the next batch is scoped by the same rule.
5. **No result is read.** The subsample list depends only on the round and on plant types, so reading it before H3b reveals nothing sealed.
6. **It is self-weighting.** Every supported k has the same chance.
   - HEAD's rate rests on 23 draws. If none is certified invalid, the two-sided 95 % Clopper–Pearson upper bound is 14.8 %.
   - About a quarter of the supported frame is direct-on-line trains: in the fresh block, 5 of 15 trains had no drive, and stations and trains are equally common in the frame. So about 6 of the 23 are expected to be trains (O3).
7. **The 46 draws** are the 23 k at both versions.
8. **Drops and replacements (H3b).**
   - H3b may leave subsample k out of the E3 Y and W analyses only by plant type, under its precondition rule, using only the plant fields of `SCOPE-H3A.jsonl`.
   - **A drop never removes an H3a job.** Every sealed job runs, and dropped k stay in the X and Z tables.
   - **Replacement (O21).** Each dropped k is replaced: the scope continues in the `E3-sub` order by the same batch rule, and each supported k of a kept type is taken until the count is back at 23. The replacements are fixed in H3b, before unsealing. Their census X and screens run after the H3b entry, in the stage-1 window, and are reported as post-H3b runs.
   - **In stage 1, no other k is ever added or removed.** A stage-2 E3 extension continues the same order.
   - **Without replacement, the expected shrinkage** (fresh-block shares; FRESH2 §1.1–1.2):

| Plant type left out | Expected k left of 23 | Upper bound if none is invalid (95 %, two-sided) |
|---|---|---|
| none | 23 | 14.8 % |
| direct-on-line trains | about 17 | 19.5 % |
| double-fault stations | about 14 | 23.2 % |
| stations with P1 on a drive (8 of 15 fresh stations) | about 14 | 23.2 % |
| stations with any pump on a drive (13 of 15 fresh stations) | about 8 | 36.9 % |

9. **Census X also runs on any subsample k the X sample does not hold,** at both versions (job `x-…-sub`, about 3 s each). Those results serve only the X-by-Y table and never enter the weighted X estimate.

### 6.6 The screen (46 draws) and the full gate (10 draws)

1. **The screen (O16).** Each version's own screen (`devset.screen_draw`, that is `seqval.f3_screen`) runs from its export on the draw's first clean attempt. It covers setup, the oracle's Asimov fits, the labels, the magnitude profiles and the W rule. **Z** = the screen accepts.
   - **Tolerance.** The screen computes no gold tolerance. The gate's own tolerance (the oracle's Monte Carlo on 50 realisations, as `gate_run.py --stage tol` computes it) exists only for draws that reach the full gate's validation. **So only full-gate draws get a gate tolerance.** AV-min build 5(a) grades a gold with the gate's tolerance only when a gate run has one, so H3b must say which tolerance grades the gold of the other draws (1.2, item 2).
   - **The alternative, not taken:** the screen job runs the tol stage (the screen, then the oracle's Monte Carlo on screen-accepted draws, N_TOL 50), and the full gate seeds from it. Its cost: 974 s per screen-accepted single-fault station (k13104); not measured on trains or doubles. It also makes a screen job's length depend on its verdict, which the daily counts could reveal. That is why it was not chosen.
2. **The full gate.** Each version's own path: `devset.screen_draw`, then `devset.validate_screened` (`seqval.validate_draw`, min_n 25, n_max 200).
   - **As built first.** It runs with R-a's rule as in `validation/diagnosis.py` `verdict`, seeded from the screen's checkpoint (seqval's resume design), so the screen is not computed twice. Its verdict is the **as-built verdict**.
   - **Then the corrected R-a rule (O15).** The nested rule of RESULTS-AVMIN-B5-GATE §4 regrades the saved realisations with the gate's own grading code and its sequential Clopper–Pearson rule, as `regrade_ra_nested.py` does. If every rule is decided, that is the **corrected verdict**. If not, the job continues from its checkpoint with the nested rule (as `gate_run.py --ra-rule nested` does) until a decision or n_max 200. Both verdicts are recorded.
   - **Why.** On k13062 the as-built gate stopped at n = 25 (R-a 0/25), and the corrected verdict needed realisations 26–75 under the nested rule (4.60 CPU-hours more; B5 §4). A regrade alone cannot reach it. B5 §5 asks E3 to report the gate both as built and corrected.
   - **The alternative, not taken:** regrade only; an undecided regrade is reported as "corrected verdict: undecided".
3. **The full-gate list (O5).** The first 5 subsample k, in subsample order, that are not double-fault stations (k mod 8 ≠ 3), at both versions: 10 draws. If the 23 hold fewer than 5 such k, the list holds all of them, and the record says so.
   - **Why doubles are left out.** No full gate on a double has been measured. The one development double, ops-f3-003, took 20,155 s of wall time in a multi-worker pool, so its CPU was higher. One double could take more than the whole census.
   - **The limit is reported:** the screen's validation then covers single-fault stations and direct-on-line trains only.
   - **The list chosen and the alternatives, with their expected cost** (CPU-hours low / central / high, both versions, before the scope pass; `build_jobs.py cost`, rerun 2026-10-16 after the timing checks of 10.9 and the cap count of 6.6.4):

| Full-gate list | Low | Central | High |
|---|---|---|---|
| **The first 5 k that are not double-fault stations (chosen)** | 14.1 | 39.0 | 62.2 |
| The first 5 k whatever their type | 8.8 | 40.8 | 98.9 |
| The first 5 single-fault stations | 0.1 | 11.8 | 24.2 |
| The first 4 single-fault stations and the first train | 7.1 | 25.4 | 43.2 |

   About four fifths of the chosen list's central cost (32 of 39 CPU-hours) is trains, 9.2 of it the no-fault train's corrected-R-a continuation. Their as-built verdict is foreseeable when R-a fails every realisation (all three B5 trains), but the corrected verdict is not, except on worn-pump trains, which stay rejected by design.
4. **The CPU cap is 16 CPU-hours per full-gate job,** as-built run and continuation together, twice the largest full gate measured (8.2, k13062 with its continuation) (O5).
   - **What the cap counts (as built, 10.2.5):** the full-gate job's own CPU over every start, restarts included. The screen it is seeded from is not counted: its CPU belongs to the screen job, and the full gate replays it from the screen's checkpoint at a cost of about 0.
   - `build_jobs.full_draw_cost` counts the same way since 2026-10-16. It had capped screen + as-built + continuation and then taken the screen off, which lowered a job that reaches the cap by at most one screen's CPU (13.15).
   - A job that reaches the cap stops, and the verdict it has not reached is reported as "no verdict (cap)". The block's order continues; a cap is not an unfinished job under the cut-off rule.
5. **Exit codes.** Every scientific outcome (accept, reject, cap, undecided) ends the job with exit 0. A nonzero exit means a refusal (2, 3) or a crash (1) only (10.2.4), so the failed counts of 7.3.1 carry no verdict.
6. **When the full gate runs (O5b).** Its 10 jobs are a separate jobs file, `JOBS-H3A-FULL.json`, built and committed with the sealed jobs before the sealed runner starts, and started only after unsealing (7.7). Its outputs go to `D:/worldparts-data/census/h3a-full/`.
   - **Why.** Run last in the sealed runner, ten full gates that end within an hour or two of the last screen mean screen rejections, and ten that take a day mean acceptances. Even job counts alone would then give Z for 5 of the 23 k before H3b fixes its Z predictions.
   - **The alternative, not taken:** run it before H3b in its own runner (folder `sealed-h3a/full/`, its own runner subfolder), started by the run operator when the screens have all finished. Its counts and liveness are never read before H3b, and H3b states the remaining leak (the machine's load is visible). It fits before H3b in the plan's middle case (9.6.3).
7. **The lists are fixed before any sealed job starts.** None changes after a result exists.

---

## 7. The sealing rule

### 7.1 The folders

| Folder | What | Closed before unsealing? |
|---|---|---|
| `D:/worldparts-data/census/sealed-h3a/` | **The sealed folder.** `runner/`: the courtesy runner's output (per-job stdout, stderr, attempts and `DONE.json`, its state file `COURTESY_RUN.json`, its log, its pool lock, and `console.txt`, the runner's own stdout and stderr). `x/<version>/<job>/`: census X. `screen/<version>/k<k>/` | yes |
| `D:/worldparts-data/census/sealed-h3a-manifests/` | The interim and final manifests and their pending-name files (7.5) | yes |
| `D:/worldparts-data/census/h3a-scope/` | The scope pass's pairing-only files and its runner folder | yes; its plant fields are read only through the committed `SCOPE-H3A.jsonl` |
| `D:/worldparts-data/census/h3a-work/` | The sealed runner's control files (`PAUSE`, `WORKERS`) and work-folder lock | no |
| `D:/worldparts-data/census/h3a-full/` | The full gate (O5b), written only after unsealing | written after unsealing |

The sealed folder sits under `census/` because the census code's scratch guard requires it.

### 7.2 Writers

Only the sealed runner's jobs and the runner itself write into the sealed folder. Only `seal.py manifest` writes into the manifest folder. The scope pass, the k lists, the subsample list and the jobs files are written elsewhere (6.5, 4.6, 9.3).

**One write by sealed jobs outside the sealed folder.** The census code merges any deadband curve it computes into its export's cache file (10.2.9), so sealed census X jobs may add curves to the two exports' cache files. A key names only an instrument kind, its span and the averaging window (for example `flow|0.0|600.0|60`). This is accepted as carrying no X or Z information, and the cache files are not closed.

### 7.3 What may be read before H3b

1. **The counts.** The output of `h3a/seal.py counts`, run by the run operator:
   - per block (census X, screen), how many jobs finished, failed, or have not finished;
   - a full-gate block, if a jobs file holds one, only as "all finished: yes/no";
   - "runner alive: yes/no", from the age of the runner's state file (rewritten every 5 s while it runs, paused or not). The file is only `stat()`ed, never opened. So "no" with jobs not finished always means that the runner has stopped.

   It opens only the jobs file and the `DONE.json` files, and from those only `ok` and `returncode`. No CPU, no wall time and no job name is shown.
2. **The list files.** `KLISTS-H3A.json`, `SCOPE-H3A.jsonl`, `SUBSAMPLE-H3A.json`, `JOBS-H3A.json`, `JOBS-H3A-FULL.json`, `PLAN-H3A.json`, the beacon files, and the run log.
   - **Also, in `h3a-work` (not closed, 7.1):** whether `PAUSE` exists, and `POOL.json`, the pool lock's record of the last runner that took it (its pid, its start time and its command line, which names the jobs file and the runner folder, never a job). The run operator uses the pid to check and stop a runner it started. Nothing else in `h3a-work` is read.
3. **Closed: everything else about the runs,** in particular:
   - every file under the three closed folders of 7.1, including `console.txt`, `COURTESY_RUN.json`, `courtesy_run.log`, stdout and stderr, `timing.jsonl` and the times in `DONE.json`;
   - the manifests themselves and their pending-name files (only their SHA-256, time and file name, 7.5.2);
   - the command lines of running sealed jobs in the process list (Task Manager, `Get-Process`, WMI), which name a job's stage and k;
   - the runner's console: it has none, because its output goes to `console.txt` (9.4.4).
4. **No liveness from anything else.** The first draft's "runner's console line" is withdrawn: the runner prints each job's name, CPU and wall time.

### 7.4 Failed jobs

1. A failed job is retried once (`courtesy_run.py --retry-failed`) without anything being read.
2. **If it fails again,** the run operator runs `seal.py classify`. It prints, for each failed job, only its block and one class: refusal, memory, environment/IO, code error or unknown. The class comes from the exit code and from the exception class name on the last traceback line of its `stderr.txt`. Nobody reads the stderr text: not the owner, not the run operator, not an agent. For exit 2 and 3, `classify` does not even open it. The run log records block, class and the date, never the job name.
3. **A runner fix** is a dated amendment, with new hashes, made before the job runs again. A fix may never change:
   - a check;
   - a list;
   - a gate rule;
   - the census code of 5.2.
4. **Residual signal.** A crash that occurs only in a later stage of a gate job (for example a numerical failure during validation) would hint at that draw's screen verdict through the failed count. The record reports the failed counts per block at H3b, and H3b states this.

### 7.5 The manifests

1. **Format and place.** `h3a/seal.py manifest` writes the SHA-256 of every file in the sealed folder, sorted by path, LF line ends, into the closed manifest folder (`MANIFEST-H3A-<UTC stamp>.sha256`). It reads the set of finished jobs before it walks the folder: a `DONE.json` that appears during the walk is left out, and that job counts as pending in this manifest. A symbolic link or junction in the folder stops it.
2. **What is committed.** Only the manifest's SHA-256, its UTC time and its file name (which holds only a UTC stamp) go into the run log, which is committed and pushed. The file names let the chain of 7.7.2 be built from the run log. The script prints nothing else but the pending counts per block. The pending job names go to a side file in the closed folder. **The manifest file itself stays closed until unsealing:** its paths would show each output's layout (how far a gate got), and the hash of a small, low-entropy file could be found by trying its few possible contents.
3. **When.**
   - Once a day while the runs go on (interim manifests). The run operator pauses the runner for it: it creates `h3a-work/PAUSE` at least 10 s before (unless the owner's pause is already in force) and removes it after. On Windows, a job's atomic replace of a file that is being hashed can fail, and a file that disappears during the walk stops the script. A manifest that fails writes nothing, and is made again under a new name.
   - When the last sealed job ends, with `--final` (refused while any job is unfinished).
4. **The rule between two manifests** (`seal.py verify --since`, `seal.py chain`). A job is finished at a manifest when the manifest lists its `runner/<job>/DONE.json`. From one manifest to any later state:
   - every file of a job finished at the earlier manifest, and every file that belongs to no job, must be present and unchanged;
   - files may change, appear or disappear only under jobs pending at the earlier manifest, under jobs retried since (a new `DONE.failed-*.json` from `--retry-failed`), and in the runner's own files (`COURTESY_RUN.json`, `courtesy_run.log`, `console.txt`, the pool lock).
5. **The H3b record lists** the latest manifest's SHA-256 and time, and the pending counts per block at that time. If jobs are still pending, the final manifest's SHA-256 follows in a dated entry when the last job ends. Unfinished jobs keep the order of `JOBS-H3A.json` (9.6.1).

### 7.6 H3b's agents and development runs

1. **Prompts.** The agents that draft, critique or check H3b get no path into the closed folders, and their prompts name them as closed. They are not given `paper/RUN-OPERATOR-H3A.md`: it names the closed folders, and the scan of point 3 does not skip a read of it.
2. **Deny rules (set by the owner and verified, 2026-10-16).** The owner set six deny rules in the user settings file `C:/Users/raimo/.claude/settings.json`, so that they apply in every project folder, to subagents and to workflow agents: `Read(//d/worldparts-data/census/sealed-h3a)` and `Read(//d/worldparts-data/census/sealed-h3a/**)`, and the same two for `h3a-scope` and for `sealed-h3a-manifests`. A Read rule also covers Glob and Grep (code.claude.com: the permissions, settings, sub-agents, workflows and sandboxing pages).
   - **Verified** with throwaway probe files in the three folders, deleted afterwards: Read was refused in all three; Glob and Grep inside them were refused; a Glob or Grep from the parent `census` folder left them out; a Bash `cat` was refused.
   - **Not blocked, by the tool's design:** a Python script or any other program that opens the files itself. On native Windows there is no sandbox. So a shell command cannot be fenced by path reliably, and point 3 stays the check for shell commands.
   - **Why the three folders and not all of `census/**`:** development reads elsewhere under `census/` (the exports, the controls, run 2's folders) still work.
   - The rules bind the run operator's session too. It reads the closed folders only through `seal.py` and `klists.py scope-extract`. Before T_R, it checks that the rules refuse none of these commands, nor its creation of the runner folders (`RUN-OPERATOR-H3A.md`, step 1).
3. **The transcript scan.** Before the H3b freeze, the run operator runs `seal.py scan --mode sealed` on the transcript of every H3b agent and of every development session from T_R to the freeze. It looks in tool inputs and tool results (not in the agents' own prose, which may name the sealed folder when it describes H3a), for:
   - the closed folders and files: `sealed-h3a`, `h3a-scope`, `MANIFEST-H3A`;
   - the runner's files: `COURTESY_RUN`, `courtesy_run.log`, `runner/console.txt`;
   - sealed job names (`s-`, `f-` or `x-`, then a version, then `-`);
   - in commands only, a census k in 1000–4999 after `--k`, `census k` or `k`.

   Results of reads of the list files of 7.3.2 and of this record are skipped. The scan prints file, line, kind and category, never the text. The hit counts (expected: none) go into the H3b record, and each hit is examined there.
4. **If a hit shows that a closed item was seen,** the owner decides whether agents that did not see it redraft H3b.
5. **The run operator is not an H3b agent.** It is a separate Claude Code session (the owner's option (a), 2026-10-16), started fresh by the owner with the brief `paper/RUN-OPERATOR-H3A.md`, in a folder of its own, so that its transcript is stored apart from the H3b sessions'. That session starts the sealed runner, reads its counts, writes its manifests and classifies its failures. It drafts, critiques and coordinates no part of H3b, and H3b's agents never get its transcript. The session that drafted this record never takes the role.

### 7.7 Unsealing

1. **When.** After the H3b entry is public and captured (2.4) (O12).
2. **First, verify.**
   - `seal.py chain` over every interim manifest and the final one, in time order: each must pass the rule of 7.5.4 against the one before it.
   - Each manifest's SHA-256 must equal the value in the run log.
   - `seal.py verify` against the final manifest: no missing, changed or extra file.

   Any difference is reported, with the paths (`--names`), before anything is opened. The runner's own temporary files (`runner/*.tmp`, written for an instant while the runner replaces its state or pool file, and caught by a walk) count as runner files in `--since` and `chain` (`seal.py volatile`), so they cause no difference. Any other difference goes to the owner.
3. **Then** the owner lifts the six deny rules of 7.6.2, the manifests are committed, and the folders are open. The full gate starts (O5b).

### 7.8 No development run uses a reported k

Rules 3.3.3–3.3.6 and the scan of 7.6.3 enforce this. In addition, no development run reads a closed folder at any time.

### 7.9 CLadder is not sealed

The CLadder results have been known since 2026-10-12. No H3b choice depends on them, and H3b states that they were known.

---

## 8. Protocols cited, not registered here

### 8.1 The external case study (CLadder; "an external case-study protocol" in public until Nov 10, 12:00 UTC)

**H3a records these hashes only.** The confirmatory run took place on 2026-10-12, under its own protocol, before H3a. So H3a does not pre-register it. The public H3a entry gives these files their first public time-stamp, and the paper says so.

| Item | Label in `FREEZE-H3A.sha256` | Value |
|---|---|---|
| Frozen code | – | research commit `15585190f0ea590ec8a7d83acbbab623899f7d4e` (2026-10-12T15:10:32Z) |
| `external/cladder/FREEZE-HASHES.txt` | `case-study/FREEZE-HASHES.txt` | the git object ids of the 62 .py files at that commit. Added by `6440d0824f1425fb12de35a2b0bd2c9bec014c43` (2026-10-12T15:10:33Z). SHA-256 `6b7ef1463d6378c5dabf33d8fab4a9b9da46b859d01dbbd85c8051fde30a48b2`; blob `42929bd1d222d8e844f0962cd19f6a3d18a33108` |
| `external/cladder/PROTOCOL-draft.md` | `case-study/PROTOCOL.md` | SHA-256 `a045c3904714cf863f1ac74e6716974eaa2f3eb97a321b9e5975745fb72eb4da` (blob `c0f6904f…`); unchanged since 1558519 |
| `external/cladder/RUN-CONFIRM.md` | `case-study/RUN-CONFIRM.md` | SHA-256 `d21b37c19ce4407ba41296891bcd481b10b0224ef6a12a0aaa0ca536321a7db3` (blob `7f93ce91…`) |
| Merge | – | research PR #71, merge `8010af55e7b55d59f8001fc0303f5deed67e1457` (2026-10-12T15:57:18Z) |
| The run | – | once, on `main` at `dd3afabb4f50ce27a4de836e6b4de413cee84810`. Freeze check OK: 62 .py files match |
| `external/cladder/RESULTS-CONFIRM-2026-10-12.md` | `case-study/RESULTS-CONFIRM.md` | SHA-256 `1b404b0d31f433a7398eeba1267ea81916cab18c5572f1b571451a39eb0670bc`. Research PR #73, merge `36528ebc0418b68d1fccf77f773c31ccc93fc7d5` (2026-10-12T17:53:46Z) |
| Severity threshold | – | none. The protocol dropped it (`PROTOCOL-draft.md` §8, line 186), so H3a adds none |
| Disclosure | – | `DISCLOSURE-LOG.md`: nothing item-level public before 10 November 2026 (read here as 2026-11-10T12:00:00Z, O18), and the authors get the preprint at least 7 days before it is public |

### 8.2 The E5(a) survey protocol (O10)

1. **The file.** `survey-e5a/PROTOCOL.md`, committed in `2b2f73e7e527dcde327bb6f89f867f9b20ff580d` (2026-10-09T04:45:37Z, "protocol fixed before any search").
   - SHA-256 `93a6a7f79eaa9fdd4543825da235d8969e6336badc5178bb910ab62b7666ff90`;
   - blob `783d6a00ae567f093d30b6eabe16e26c599ed7d0`;
   - unchanged at the research HEAD.

   Its SHA-256 is also the survey's sampling seed (RESULTS.md).
2. **Its hash goes in the public H3a entry (O10).** That shows the file existed, unchanged, by the H3a date. It does not show that the file came before the search. The only evidence of that is the private repo's commit and GitHub's push record, and the paper says so either way.
3. **The survey is FINAL** (RESULTS.md, 2026-10-09, revised). Its results were known when H3a was written.

---

## 9. CPU, run order and pacing

### 9.1 Measured unit costs (CPU seconds unless marked)

**Census X, per draw** (draw, write and all checks). The source is every record of run 2's timing samples: k 11000–11007, 7 cells, both versions, 16 records per cell (`D:/worldparts-data/census/timing-{final,templates}/<version>/timing.jsonl`). F4/G-ind j2 also has the six HEAD records of 10.9.2 (`D:/worldparts-data/census/h3a-timing-20261016/k110xx/timing.jsonl`), so F4/G-ind has 22 records.

| Cell | Mean | Range | Note |
|---|---|---|---|
| F1/G-ind | 5.8 | 4.2–7.2 | |
| F1/G-epa | 45.4 | 17.6–66.6 | |
| F2/G-ind | 3.6 | 2.6–5.2 | |
| F3/G-ind | 1.6 | 0.7–2.6 | |
| F3/G-epa | 2.2 | 1.3–3.1 | |
| F4/G-ind | 105.3 | 1.5–565.6 | j2 (certified): 3.5–565.6, **bimodal by draw, not by version**. Run 2: k11002 4.3–4.5 s and k11006 565 s, at both versions. 10.9.2, at HEAD: k11010 498.7, k11014 3.9, k11018 4.0, k11022 512.3, k11026 3.5 and k11030 8.8 s. So 3 of its 8 timed draws are slow. Its central, 217.0 s, is the mean of the 10 records. This one template is about 4.8 of census X's 19.5 central CPU-hours: 0.1 if every draw were fast, 12.6 if every draw were slow |
| F4/G-epa | 167.3 | 2.9–383.7 | j2: 320.6–383.7 |
| **The E3 allocation, averaged** | **35.1 s a draw (0.58 CPU-min)** | | |

This agrees with the plan (§1.3: about 35 s a draw at the test composition). E3's census X comes to 19.5 central CPU-hours, just under the plan's 20–45 (13.5). Per-draw costs near a minute or more occur only in F1/G-epa (about 0.8 minutes) and in four F4 templates: F4/G-epa j0, j2 and j3 (1.2–5.7 minutes on average) and F4/G-ind j2 (up to 9.4 minutes). The allocation oversamples the cheap train templates more than the expensive certified-pump ones.

**The screen, per draw** (setup, oracle Asimov fits, profiles). At HEAD-equivalent code: `summary.json` of the development gate runs. At 0bc65c2: the two screens of 10.9.1, run with the run commit's `e3_gate_run.py`.

| Plant type | Measured | Cost model: low / central / high |
|---|---|---|
| Single-fault station | k13104 185, k13112 240 | 185 / 213 / 480 |
| Double-fault station | k13115: 4,237 at HEAD-equivalent code and 4,613 at 0bc65c2 (10.9.1). **One draw**, timed at both versions | 4,237 / 4,425 / 9,226 |
| Train | k13062 324 (and 324 at 0bc65c2, 10.9.1), k13114 435, k13082 493; the M1/M1b pilot averaged 435 s over 72 screens (8.7 CPU-hours) | 324 / 394 / 986 |

- The model's low is the smallest measurement, its central the mean, and its high twice the largest.
- The acceptance-stream screens of 2026-09-25 (older, slower code) took a median of 8,449 s on doubles, against 827 s on single stations and about 1,300 s on trains. So doubles are the expensive type in every measurement.
- The double-fault screens make up about 21 of the screen block's 23.5 central CPU-hours, on that one draw.

**The full gate, per draw** (CPU-hours, screen included; RESULTS-AVMIN-B5-GATE §1 and §4; `summary.json`):

| Plant type | Measured | Model: low / central / high |
|---|---|---|
| Single station | k13104 accepted, 1.24 (tol stage 1,164.5 s + full 3,299.4 s = 4,464 s); k13112 rejected at the screen, 0.07 | 0.07 / 1.24 / 2.48 |
| Train, as built | k13062 3.62, k13114 5.78, k13082 7.96 | 3.62 / 5.78 / 7.96 |
| No-fault train, corrected-R-a continuation (6.6.2) | k13062: realisations 26–75 under the nested rule, 4.60 (16,573 s), so 8.2 for both verdicts | adds 0 / 4.60 / 9.2, within the 16 CPU-hour cap |
| Double station | not measured. k13115 was rejected at its screen at 1.18. The development double ops-f3-003 took 5.6 hours of wall time in a pool | 1.18 / 5.6 / 17.2 (its screen, then the full-gate job's whole 16 CPU-hour cap, 6.6.4); left out (O5) |

The five full runs of B5 averaged 3.96 CPU-hours (1.18–7.96).

**A full-gate job's own cost** is the model's value less the screen's central (the screen's CPU is the screen block's), plus the continuation, within the cap (6.6.4; `build_jobs.full_draw_cost`).

**The scope pass:** about 2 s per pairing-only F3/G-ind draw, so about 2 minutes for a batch of 60.

### 9.2 Per block (`h3a/build_jobs.py cost`; both versions; the expected mix of the frame)

| Block | Jobs | Low | Central | High (CPU-hours) |
|---|---|---|---|---|
| Census X, 1,000 k × 2 versions | 114 (57 chunks × 2) | 12.8 | 19.5 | 29.7 |
| Screen, 46 draws | 46 | 22.2 | 23.5 | 49.7 |
| Census X on subsample k outside the sample | 2 (0 only if the X sample holds every subsample k) | ≈ 0 | ≈ 0 | ≈ 0 |
| **Sealed, before H3b** | **≈ 162** | **35.1** | **43.0** | **79.4** |
| Full gate, 10 draws, after their screens, after unsealing (O5b) | 10 | 14.1 | 39.0 | 62.2 |
| **Total** | **≈ 172** | **49.1** | **82.0** | **141.6** |

Recomputed on 2026-10-16 after the timing checks of 10.9 and the cap count of 6.6.4. Before them the table read: census X 12.9 / 21.0 / 29.7, screen 22.2 / 22.7 / 46.1, full gate 14.1 / 39.0 / 62.0.

The 57 chunks per version are the same for any round: they depend only on the allocation and the chunk costs (13.17). The self-test's 116 census X jobs (Appendix B) are these 114 and the 2 x-sub jobs its fake subsample needs. A real subsample almost surely needs them too, since a station k is in the X sample with probability 0.072 (6.2).

1. **Days for the sealed blocks,** with H3b's critical-path development (about 18 CPU-hours: AV-min calibration 8, the M8 pilot 8, the baselines 2; PLAN §1.3) run first: 5.5 days in the plan's low case (11 CPU-hours a day after losses), 3.0 in its middle case (20), 1.7 in its high case (35).
2. **The O5 alternatives** for the full gate are in the table of 6.6.3.
3. **After the scope pass,** the builder recomputes the table from the actual plant types. That table goes into `PLAN-H3A.json` and the run log.
4. **The pre-freeze checks** (section 10): the controls about 0.5 CPU-hours (estimate); the wrappers' tests about 0.2 (estimate); the timing checks of 10.9, 1.66 as measured (the two 0bc65c2 screens 4,948.6 CPU-s in all; the six census X draws 1,031.1 s by the census's own timing).

### 9.3 Run order

1. **R0, before the freeze, development k only** (section 10; all done 2026-10-16):
   - the export blob check;
   - the census controls at both versions (about 0.5 CPU-hours: 441 s and 1,283 s on 2026-10-07, plus about 1 minute of tag plants);
   - the runners' smoke tests (10.1, 10.2) and the timing checks (10.9).
2. **R1, before and around T_R (development):** AV-min calibration on 13500–13999, the night of Oct 19 (PLAN week 2). It is on H3b's critical path, so it goes first.
3. **R2, after the round (not sealed):** scope batch 0 (then more batches if needed), `klists.py scope-extract`, `klists.py subsample`, `build_jobs.py sealed`, and the commits of 9.3.6.
4. **R3, the sealed runner, one jobs file** (`JOBS-H3A.json`), in this order:
   1. census X on subsample k that the X sample lacks (if any);
   2. **screens and census X interleaved:** one screen pair (a k at 0bc65c2, then at HEAD), then one census X chunk pair (the same k at 0bc65c2, then at HEAD). Each chunk is one template's next k, in list order, worth at most 30 central CPU-minutes (sized from run 2's records, 13.17). The chunks go round-robin over the 42 templates.
5. **R4, the full gate** (`JOBS-H3A-FULL.json`), after unsealing (O5b), in the full-gate list's order, both versions per k.
6. **Committed before the sealed runner starts,** with their SHA-256 in the run log: the beacon files, `KLISTS-H3A.json`, `SCOPE-H3A.jsonl`, `SUBSAMPLE-H3A.json`, `JOBS-H3A.json`, `JOBS-H3A-FULL.json` and `PLAN-H3A.json`. The H3b record lists them. `build_jobs.py sealed` refuses to write the jobs unless the k lists re-derive byte for byte from the saved beacons and the subsample re-computes byte for byte from the k lists and the scope file.

**Why this order.**
- The screen on the subsample and the census X are what v1 needs: Z for the claim rule's Y-and-Z count, and X for "measured precisely".
- Interleaving keeps both moving. Paired chunks and round-robin templates mean that a stop at any moment leaves paired data, and every template holds a prefix of its list, which is itself a random sample (an even prefix of a split template holds both halves equally).
- The full gate validates the screen, so it can come last, and after unsealing it cannot leak (6.6.6).

### 9.4 Pacing (courtesy mode; the owner's rule of 2026-09-26, the CPU note of 2026-10-09)

1. **The runner:** `research/courtesy_run.py` at the run commit, `--active-workers 1 --workers N --work D:/worldparts-data/census/h3a-work`.
   - **1 worker** while the owner is active (input within the last 600 s).
   - **N workers** once away: N = 3 while persistgym holds a worker (O9); up to 6 only with the owner's OK.
2. **Controls.** The sealed runner has its own control folder (`h3a-work`), so its `WORKERS` file caps it and its `PAUSE` file stops new work and freezes its running jobs, apart from development runs. Jobs run at idle priority with one BLAS thread each.
3. **Priority and one run at a time** (PLAN rules: "one run at a time"). In Oct 19–25, H3b's critical-path development runs come first: AV-min calibration (about 8 CPU-hours), the M8 pilot (about 8) and the baselines (about 2). While one of them runs, the sealed runner is paused. Development runs off the critical path wait for the sealed runner.
4. **How it is started.** The run operator, a separate Claude Code session (7.6.5), starts it detached: a hidden PowerShell process runs the command of Appendix B, with the runner's stdout and stderr appended to `sealed-h3a/runner/console.txt` (`RUN-OPERATOR-H3A.md`, "Start the sealed runner"). The brief tests this launch first, with a harmless job; if the test fails, the owner pastes the same command into a separate Windows PowerShell window that no session reads. The runner's pid is taken from `h3a-work/POOL.json` (7.3.2). Nothing of its output returns to any session. Never from a session that drafts or coordinates H3b, and never with a session's background-run tool, whose output would enter that session's transcript.

### 9.5 Restarts

1. The runner resumes: a job without `DONE.json` runs again.
2. The census wrapper keeps the draws of a chunk that are complete. It moves a partial draw folder to `superseded/` inside the job's own output folder (nothing is deleted) and redoes it.
3. The gate runner resumes from its checkpoint.
4. The planned PC restart (D5) waits for a pause between blocks if one comes within a day.

### 9.6 Spill and checkpoints

1. **Unfinished H3a jobs at H3b.** They keep the order of `JOBS-H3A.json`. H3b may interleave them with its own blocks (by pausing one runner while the other runs), change worker counts, or stop the run. It may not reorder, drop or add H3a jobs. v1 reports each block's items in the fixed order, up to the first one not finished by the stage-1 cut-off (Mon Nov 2, 11:00 UTC, or the H3b slip date).
2. **The full gate yields first.** If stage-1 bar items are at risk, the full gate is the H3a block that waits. It runs after the H3b blocks that carry the bar items (PLAN week 3, steps 1–3).
3. **Expected spill** (central costs, `build_jobs.py cost` of 2026-10-16; the window from T_R, Oct 20 12:00, to the H3b freeze, about Oct 26 00:00, is 5.5 days; the 18 CPU-hours of development all counted inside it):

| Case | CPU-hours to H3b | Needed (development + sealed) | Sealed blocks end | Spill at H3b | The full gate (39) in the stage-1 window (low 77, middle 140, high 245; stage-1 runs planned 133–137) |
|---|---|---|---|---|---|
| Low (11 a day) | 60.5 | 61.0 | about Oct 26, 01:00 | about 0.5 CPU-hour (about 37 at the high costs) | does not run before the cut-off: stage 2 |
| Middle (20 a day) | 110 | 61.0 | about Oct 23 | none; about 49 spare | mostly stage 2, unless the stage-1 runs come in cheaper. The O5b alternative, not taken, would have used the spare 49 before H3b |
| High (35 a day) | 192 | 61.0 | about Oct 22 | none | fits |

4. **Checkpoint.** The counts of 7.3 are read once a day. If by Fri Oct 23 00:00 UTC fewer than half of the census X jobs or fewer than half of the screen jobs have finished, the owner is asked: more away workers, or accept the spill.

---

## 10. Before the freeze: builds and checks

Done on 2026-10-16, except 10.4 and 10.5, which were still running when this record was written, and the self-test rerun on the freeze commit's files (10.6).

**The builds.** Both runners are one opsbench PR, #26 (branch `claude/h3a-wrappers`), merged on 2026-10-16 at 22:16:36Z. Its merge commit is the **run commit**:
- commit `c009b9e0bf5629a77ecde807ad7368d51c0bda7a`, tree `d4bea41948bab5aa350273d216cfd596faa8a116`;
- archive hash `cacdf2c1cff0d2b1333ec8c75fe737961936adf943f8fbaf6ced1b44eb0aa0f6`, the SHA-256 of `git -c core.autocrlf=false archive --format=tar c009b9e` (git 2.54.0.windows.1);
- `h3a/OPSBENCH-RUN-COMMIT.txt` holds these three, in the freeze-0a style of `FREEZES.md` (2.2.3).

Against opsbench master 22fcdd1, the run commit adds `research/census_reported.py`, `research/e3_gate_run.py`, their two test files and 55 lines of `CENSUS.md`, and changes nothing else. So `census_x.py`, the registry and `census_export.sh` have the hashes of 5.2 (rechecked from `git show c009b9e:<path>`).
- **Tests:** 109 fast and 13 slow passed, on development k only.
- **The departures recorded at the build** are 13.12–13.16. Each is stated in its place below.

### 10.1 `research/census_reported.py` (built, PR #26)

1. **Hashes.** It imports `census_x` from the run commit and refuses to start unless `census_x.py` and `census_registry.json` have the SHA-256 values of 5.2.
2. **Commands.** `run` and `draw` with `census_x`'s arguments, plus `--block E3`, `--klists <file> --klists-sha256 <digest>`, and, for the census X job on subsample k, `--subsample <file> --subsample-sha256 <digest>`.
   - **`draw --pairing-only`** (the scope pass, 6.5.3): each k is drawn in memory, and only cell, k, attempt, status, archetype, control, drive, version and the number of redraws are appended to `<out>-pairing.jsonl`. It writes no draw folder (no `task.pkl`, `draw.json`, `datasheet.json`, `SHA256SUMS` or bundle) and prints only counts.
   - **Refusals:** the k rules of 3.3.5; a digest that differs from its file's SHA-256; `run` output outside `sealed-h3a/x/`; `draw` without `--pairing-only` or outside `h3a-scope/`.
3. **Resume** as 9.5 says.
4. **Exit codes and output.** Exit 0 for every census outcome: X or not, any census error recorded, no clean draw. Exit 2 for a refusal, 3 for a hash or identity mismatch (as built, `census_x.import_version`'s check that `generators` came from the code root named also exits 3, 13.14), 1 for a crash only. It prints no finding or count of findings; its per-draw log goes into its own output folder. On exit 2 or 3 it prints a one-line reason to stderr (13.13); `seal.py classify` maps those exits to "refusal" from the exit code alone, without using or printing the text.
5. It changes no check, tolerance, pattern or registry entry.
6. **Its tests:**
   - on development k 11000–11002 (with a test switch that only the tests use), its `run` records equal `census_x.py`'s own on the same draws, every field but provenance;
   - `draw --pairing-only` on 11000–11007: the output folder holds only the pairing file, each record has only the allowed keys, and its plant fields equal `census_x.py draw`'s pairing records;
   - every refusal is exercised, including a k from another cell's list;
   - exit 0 on a forced census error and on a forced "no clean draw".
7. **As built, it refuses more than `build_jobs.accepts` states** (13.12): `run --subsample` with a cell other than F3/G-ind; an `--out` path that leaves its root through `..`; `run` output that is not one folder under `sealed-h3a/x/<version>/`, the version of its own `--version-src`; a scope draw from an export other than HEAD's; `--checks` other than `all`, or `--no-f4-box`.

### 10.2 `research/e3_gate_run.py` (built, PR #26)

1. **Stages.** `--stage screen` (the tol stage of O16's alternative is not built) and `--stage full`, with `--seed-from` (it waits for the screen's `DONE.json`), `--cpu-cap-h` and `--ra-corrected continue|regrade-only` (6.6.2). It takes the draw's version from `--version-src` and imports that export's `generators/` and `validation/` (as `census_x.import_version` does).
2. **The draw.** First clean attempt of `template_slot(("F3", "G-ind"), k)` on the census stream with the public seed. Its pickle hash is recorded.
3. **Refusals and output.** The k rules of 3.3.5 and the digests of 10.1.2. Output only under `sealed-h3a/screen/`, or for the full gate under `h3a-full/full/` (O5b; `sealed-h3a/full/` was the O5b alternative, not taken).
4. **Exit codes and output.** Exit 0 for accept, reject, cap and undecided. Exit 2 for a refusal, 3 for a hash or identity mismatch, 1 for a crash only. It prints no verdict, label or fit value to stdout or stderr; its log goes into its own output folder. **Amended at the build (13.13):** stderr receives an uncaught traceback or, on exit 2 or 3, a one-line reason. That line never holds a verdict, label or fit value, and `seal.py classify` maps exit 2 and 3 to "refusal" from the exit code alone, without using or printing the text (7.4.2; the script reads each failed job's `stderr.txt` into memory, but for these exits it does not look at it). Stdout gets one line that is the same for every outcome.
5. **The full gate** runs as built, then regrades its saved realisations under the nested rule, then (with `continue`) continues from its checkpoint under the nested rule to a decision, all within the cap. It records both verdicts and the CPU of each part. **The cap, as built (13.15):** no job starts once the full-gate job's own CPU, over every start, reaches `--cpu-cap-h`. The screen it is seeded from is not counted (6.6.4).
6. **Resume.** It resumes from its seqval checkpoint after a restart, and records code provenance: export commit, seqval content hash, libraries.
7. **Its tests:**
   - its screen on development k13104 at HEAD reproduces the saved screen of `D:/worldparts-data/avmin/gate/tol-20261010-k13104` (labels and Δχ²);
   - the same draw's screen at 0bc65c2 runs to the end;
   - its nested regrade of the saved frozen run `full-20261011-k13062` reproduces `regrade_ra_nested.out.jsonl` (R-a 25/25, undecided at n = 25), with no fit made;
   - a full gate with a tiny cap stops with exit 0 and "no verdict (cap)";
   - every refusal is exercised.
8. **Cost:** about 0.2 CPU-hours.
9. **The code hash and the deadband cache (as built; stricter than this spec, 13.16).**
   - The gate pins each export's `seqval.code_hash_full` (`e3_gate_run.CODE_HASH`, computed 2026-10-16 under the interpreter of 5.1.4): 0bc65c2 `ed64b3e257623db020ef374f1b776b04a464b7fe2d406f0dbd2bbca90246bf8b`, 6613304 `d8cb15a3b28253f55bc6e3b215e668b579defd946b66aff7176890fe2ca46353`. A changed venv or export stops a job with exit 3.
   - It keeps every write out of the export. Its deadband disk cache is `<out>/cache`, seeded, when absent, from the export's own untracked `validation/_cache/deadband-<hash>.json` (read only). The job records the source and SHA-256 of the copy it seeded from (`run.json`, `redirect`). The two export files are in the freeze manifest (2.2.3).
   - **These export files can change after the freeze.** The census code imports its export's `validation/` and merges any deadband curve it computes into that export's cache file (`validation/bins.py` `_store_curve`, an atomic replace). HEAD's file was rewritten on 2026-10-17 at 01:23:34Z, when the last census draw of 10.9.2 ended. A curve is a deterministic function of the code (`deadband_curve`: a fixed seed and common random numbers), so a later file holds the same curves plus new ones (two writers at once may drop one, which is then computed again), and a gate seeded from it computes the same values.
   - **How a later file is judged against the manifest.** The manifest's SHA-256 is the snapshot at the freeze (2.2.3). A later file may differ from it only by added keys, or by keys that a write race dropped; every key present in both has the identical value. A later SHA-256 mismatch is judged by that rule, key by key, and is not by itself a deviation.
   - No check that replays realisation 1 is added. The checkpoint's code-hash stamp and the pickle check stand in.
10. **As built, it refuses more than `build_jobs.accepts` states** (13.12): an `--out` path that leaves its root through `..`; `--cpu-cap-h` other than 16.0; `--ra-corrected` other than `continue` (O5, O15).

### 10.3 The frozen worktree (done)

`C:/Users/raimo/world-model/_work/opsbench-h3a` is a clean checkout of the run commit, detached at c009b9e (checked 2026-10-16: no changed, untracked or ignored file). Its archive hash is in `OPSBENCH-RUN-COMMIT.txt`. It is never edited, and it is removed only after the full gate ends (the memory note on worktrees in use).

### 10.4 Exports

`census_export.sh export` passes at both versions (5.1). Run from the frozen worktree on 2026-10-16 (owner's time); log `D:/worldparts-data/census/prefreeze-h3a.log`.

**Result** (2026-10-16, 21:24 local, from the frozen worktree at `c009b9e`; `prefreeze-h3a.log`): 0bc65c2, 144 blobs checked, 0 differ; 6613304, 199 blobs checked, 0 differ. Both exports already existed and were not rewritten.

### 10.5 The controls

As in 5.10, run from the frozen worktree at both versions into `D:/worldparts-data/census/controls-h3a/<version>/`, log `D:/worldparts-data/census/prefreeze-h3a.log`. The outputs go into the freeze manifest (2.2.3).

**Result** (2026-10-16, 21:24–21:50 local, from the frozen worktree at `c009b9e`, into `D:/worldparts-data/census/controls-h3a/<version>/`). **5.10 is met.**
- **0bc65c2:** 7 controls, all pass: the 3 development controls (3 of 3) and the tag plants (4 of 4).
- **6613304:** 14 controls, 0 fail. The 10 development and mutant controls pass only modulo standing classes, and every class is within the nine of 5.6 (grading_convention_unstated, sensor_drift_unstated, uv_sleeve_fouling, precision_leak, f4_second_point_coarse_print). The tag plants pass, 4 of 4.
- **Comparison:** the verdicts equal those of `controls-final/<version>`, control for control (the tag plants are new there).

### 10.6 Self-tests

Run on 2026-10-16 (owner's time), after the timing update of 10.9, with `D:/worldparts-data/external/llm-srbench-env/Scripts/python.exe -I` and `--tmp` in a scratch folder: `klists.py`, `seal.py` and `build_jobs.py` self-tests all OK (Appendix B).

**Result** (2026-10-16, on the exact files of the freeze commit, before it was made):
- **klists:** OK (9 groups; known-answer digest `1bf490f3…`).
- **seal:** OK, including the three hardening cases of the review log's finalisation entry.
- **build_jobs:** OK (162 sealed jobs and 10 full-gate jobs; census X central 19.5 CPU-h).
- **The run commit's fast tests of both wrappers** (109) also pass against these files, with `H3A_SCRIPTS` pointing at them. The frozen worktree was left clean.

### 10.7 drand (done 2026-10-16)

The chain info, fetched from `https://api.drand.sh/<hash>/info` and from `https://drand.cloudflare.com/<hash>/info`, gives in both: hash `52db9ba7…e971`, period 3, genesis_time 1692803367, schemeID `bls-unchained-g1-rfc9380`, beaconID `quicknet`, groupHash `f477d5c89f21a17c863a7f937c6a6d15859414d2be09cd448d4279af331c5d3e`. The hash, period, genesis and scheme match `klists.py`'s frozen constants (`CHAINS`); the beacon ID and group hash match the table of 4.1, which the run operator checks again before it saves the beacon (4.4.1).

### 10.8 The owner's choices (done)

1. The owner's choices are written into section 12 of this record, which the H3a hash covers.
2. The scripts' constants are set to them: `MARGIN_H` 12, `FROZEN_CHAIN` quicknet, `ALLOC` (18 per template, trains 118, certified pumps 40), the half-strata, `FULL_EXCLUDE_J` (3,), `FULL_CAP_H` 16.0, `FULL_AFTER_H3B` True, `RA_CORRECTED` "continue", `SCREEN_STAGE` "screen" and `CHUNK_TARGET_S` 1800. `e3_gate_run.py` holds the same `FULL_CAP_H`, `RA_CORRECTED`, `SCREEN_STAGE` and `FULL_AFTER_H3B`, and the run commit's tests check them against `build_jobs.py`.
3. **The scripts have no option that changes a list, a cap, a chunk or an order.** The subsample and plan files record the parameters, and `build_jobs.py sealed` refuses a subsample that the frozen rule does not give.

### 10.9 Timing checks (done 2026-10-16, development k; in `build_jobs.py`)

Run with the run commit's code, at idle priority, on development k only. The runs ended between 2026-10-16T23:46:59Z and 2026-10-17T01:23:34Z.

1. **The 0bc65c2 screen** (`e3_gate_run.py --stage screen` from `src-0bc65c2`; the screen part of `status.json`, in CPU seconds):
   - k13062, a direct-on-line train: 324.4 (329.6 in all), the same as at HEAD-equivalent code (324). It was the case to time: at 0bc65c2, direct-on-line trains run at 48 Hz against a documented 50 (pairing: `drivers.f` differs on F3/G-ind k11002), so their fits might have cost differently.
   - k13115, the only measured double: 4,613.2 (4,618.9 in all), against 4,237 at HEAD-equivalent code.
   - In `build_jobs.py`, `SCREEN_S` "double station" is now [4237, 4613] (one draw, timed at both versions) and "train" gains 324.
2. **Census X at HEAD on six more F4/G-ind j2 draws (O20)**, seconds per draw (draw + write + checks; `D:/worldparts-data/census/h3a-timing-20261016/k110xx/timing.jsonl`): k11010 498.7, k11014 3.9, k11018 4.0, k11022 512.3, k11026 3.5, k11030 8.8. Bimodal, as in run 2: 3 of the 8 draws timed so far are slow. `CENSUS_S[("F4/G-ind", 2)]` gains the six records, and its central falls from 284.8 s to 217.0 s.
3. **Then** `build_jobs.py cost` and the three self-tests were rerun. The numbers of 0 item 9, 6.6.3, 9.1, 9.2, 9.6.3, 12 (O5), 13.2 and 13.5 come from that output. Three self-test assertions changed with the figures, and new ones were added (Appendix B). The job lists do not change: census X chunks are still sized from run 2's records (13.17).

---

## 11. Known before the freeze

The writers of this record read, or saw summarised:
1. **Run 2's development census** (56 draws per version):
   - X at 0bc65c2 was 33 of 56 before the tag rule and 45 after;
   - at HEAD it was 2 before and 19 after;
   - the standing-class counts are in CENSUS.md §2.4;
   - the per-draw timing records used in 9.1, which carry the development draws' X counts.
2. **The development gate runs** on k13062, k13082, k13104, k13112, k13114 and k13115, and their costs and verdicts (RESULTS-AVMIN-B4/B5), including the corrected-gate run on k13062.
3. **AV-min's fresh blocks** (k13002–13121), including the share of drive trains and of stations with a pump on a drive.
4. **The acceptance-stream screen records** of 2026-09-25: costs by stratum.
5. **The CLadder confirmatory results** (266 of 1,170 robust C1).
6. **The E5(a) survey results** (FINAL).
7. **The pre-freeze checks of section 10, on development k only:** the records of the two 0bc65c2 screens (k13062, k13115) and of the six census X draws of 10.9 (their `timing.jsonl` lines carry each draw's X findings), and the controls of 10.5 when they end.
8. **No reported k.** No census k in 51–9999 has been drawn by anyone, so no reported draw, X value, screen or gate verdict is known. The scripts' trials used fake beacons and fake scope records only.

---

## 12. The owner's decisions (2026-10-16)

The owner took every choice below at its default, in chat on 2026-10-16. The alternatives are kept for the record; none was taken.

| # | Choice | Decision | Alternative, not taken |
|---|---|---|---|
| O1 | The nine standing classes (5.6) | **None counted in X; each in its own row; X-literal reported beside X** (a departure, 13.9) | Count the † classes as X |
| O2 | E3 allocation (6.2) | **18 per template; trains 118; certified F4 pumps 40** | Another split of the 1,000 |
| O3 | Subsample design (6.5) | **Self-weighting simple random sample of supported k** | Oversample direct-on-line trains (for example 12 stations and 11 trains), with weights |
| O4 | Subsample size | **23 k, 46 draws** (the plan) | – |
| O5 | Full-gate list and cap (6.6.3–6.6.4) | **First 5 k that are not double-fault stations, both versions; a 16 CPU-h cap per full-gate job, on the job's own CPU** (central 39.0 CPU-h) | First 5 k whatever their type (40.8); the first 5 single-fault stations (11.8); 4 single-fault stations and the first train (25.4); no cap |
| O5b | When the full gate runs (6.6.6) | **After unsealing, from its own jobs file; it yields first to the stage-1 bar items** (likely stage 2 in the low and middle cases) | Before H3b in its own runner, its counts and liveness never read; H3b states the remaining leak (fits in the middle case) |
| O6 | Margin between the PR and T_R (4.3.2) | **12 hours, at a 00:00 or 12:00 UTC boundary** | 2 hours plus the archive.today stamp of O19; or 24 hours, as the opsbench test-seed rule |
| O7 | Chain (4.1) | **quicknet** | The legacy 30 s chain |
| O8 | Run order (9.3) | **Screens and census X interleaved; the full gate last** | Census X first, then screens |
| O9 | Away workers (9.4) | **3** | Up to 6 while persistgym pauses |
| O10 | E5(a) protocol hash in the public entry (8.2) | **Yes, with the caveat in the paper** | Only the paper's statement that it has no public time-stamp |
| O11 | AV-min calibration block and order (3.1) | **13500–13999, in increasing k over k mod 8 in {0, 2, 3, 6}, whenever it starts** | Another development range |
| O12 | When the sealed results open (7.7) | **After the H3b entry is public and captured** | At the stage-1 cut-off |
| O13 | The reserve 5000–9999 | **Unassigned** | Name stage-2 uses now |
| O14 | Pooled CPU in the counts (7.3) | **Not shown** | The total CPU of all sealed jobs, pooled over the blocks, for budgeting |
| O15 | The corrected R-a verdict (6.6.2) | **Continue to a decision within the cap** (adds about 4.6 CPU-h per no-fault train draw) | Regrade only; an undecided regrade is reported as "corrected verdict: undecided" |
| O16 | The screen stage (6.6.1) | **Screen only; only full-gate draws get the gate's tolerance** | The tol stage on every screen-accepted draw (974 s per station; trains and doubles unmeasured) |
| O17 | Half-strata in the 14 templates that alternate with k (4.5.5) | **Yes, equal halves** | Simple random sample within each template |
| O18 | The embargo instant (2.1, 8.1) | **2026-11-10T12:00:00Z** (10 November everywhere) | 2026-11-10T05:00:00Z (the owner's midnight) |
| O19 | A second capture service (2.4.4) | **No** | archive.today captures of the same two URLs |
| O20 | Timing of six more F4/G-ind j2 draws (10.9.2) | **Yes, at HEAD, at most about 1 CPU-h** (done 2026-10-16) | No; the two-draw mean stays |
| O21 | Replacing subsample k that H3b drops by plant type (6.5.8) | **Replace by continuing the order; post-H3b screens reported as such** | No replacement; the expected shrinkage of 6.5.8 applies |

**The owner's other decisions and actions (2026-10-16):**
- **The run operator** is a separate Claude Code session (the owner's option (a)). The session that drafted this record never takes the role (7.6.5). Its brief is `paper/RUN-OPERATOR-H3A.md`.
- **The deny rules of 7.6.2** are set in the user settings file and were verified with probe files.
- **The Wayback captures of 2.4** are OK'd, and the run operator makes them. The CDX query of 4.3.4 is made only if no capture meets the condition of 4.3.3.
- **The builds of 10.1 and 10.2** are merged (opsbench PR #26; the run commit c009b9e).

---

## 13. Departures from the plans

1. **The subsample no longer depends on X.**
   - STUDY-PLAN §4 E3 ran Y, Z and W on "every X-positive draw plus a random set of X-negative ones".
   - H3a takes a simple random sample of supported k instead. X is sealed until H3b, and an X-dependent list would reveal it. The mid-November plan's v1 design is already 23 paired k of stations and direct-on-line trains (§2 A).
2. **The screen costs more than planned.** The plan budgets about 6 CPU-hours for the 46 screens (0.12 per F3 train). Measured costs give about 23.5, because double-fault stations, about 3/8 of the frame, take about 1.2–1.3 CPU-hours each at the screen (k13115: 4,237 s at HEAD-equivalent code and 4,613 s at 0bc65c2; one draw).
3. **The full gate leaves out doubles** (6.6, O5). The plan's 40–60 CPU-hours for 10 full gates assumed 4–6 per draw. The measured range is 0.07–8.2, and doubles are unmeasured.
4. **The full gate runs after unsealing** (6.6.6, O5b). The plan put it among the sealed runs before H3b. Its run times would reveal screen verdicts before H3b.
5. **Census X is cheaper than the plan's bound:** 19.5 central against the plan's 20–45, recomputed from H3a's strata as the plan asked, with the six F4/G-ind j2 timings of 10.9.2.
6. **The round is fixed in the entry and checked against a capture** (4.3), rather than "the first round after the hash is public". The same idea, with a third-party time-stamp.
7. **CLadder: H3a only cites it.** The plan's draft of H3a carried "the final CLadder protocol … including the severity threshold for the controls". The protocol was frozen and run on 2026-10-12, before H3a, and dropped the severity threshold (8.1).
8. **Reported runs need two wrappers** (10.1, 10.2). The census and gate tools of record refuse reported k by design: `census_x.py` DEV_BLOCK, and `gate_run.py`'s k 13000–13999 and AV-min identity checks.
9. **The standing classes are not counted in X** (5.6, O1). STUDY-PLAN §4 E3's literal X counts "an input with no source". The standing list was set after both versions' outputs were seen (CENSUS.md §3 item 2), so the chosen treatment keeps each class in its own row and reports X-literal beside X.
10. **The manifest file is not committed when the runs end.** The plan commits the sealed folder's SHA-256 manifest when the runs end. H3a commits the SHA-256, time and file name of daily interim manifests and of the final one, and keeps the manifest files closed until unsealing (7.5). Besides the job-completion counts and the subsample list that the plan allows, only the other list files of 7.3.2 and a runner-alive flag are read before H3b.
11. **The dates follow Path 1** (2026-10-16) instead of the plan's Oct 15 and Oct 25.

**Departures recorded at the build** (opsbench PR #26, 2026-10-16) **and at the timing update:**

12. **Both wrappers refuse more than `build_jobs.accepts` states** (10.1.7, 10.2.10). They also refuse:
    - `--subsample` with a cell other than F3/G-ind;
    - an `--out` path that leaves its root through `..`;
    - census X `--out` that is not one folder under its own export's version folder (`sealed-h3a/x/<version>/`);
    - a scope draw from an export other than HEAD's;
    - `--checks` other than `all`, or `--no-f4-box`;
    - in the gate, `--cpu-cap-h` other than 16.0 and `--ra-corrected` other than `continue`.

    `build_jobs.accepts` is not changed. The run commit's tests import `build_jobs.py` from its path and check that the two k rules agree on the same command lines, so changing `accepts` now would break a test of the frozen run commit. A job must pass both rules. Every job `build_jobs.py` writes passes both (tested in the run commit).
13. **10.2.4 amended: a one-line reason on stderr.** On exit 2 or 3, both wrappers print a one-line reason to stderr. It never holds a verdict, label or fit value. `seal.py classify` maps exit 2 and 3 to "refusal" from the exit code alone, without using or printing the text (7.4.2).
14. **An identity mismatch exits 3 in both wrappers:** `census_x.import_version`'s check that the export's `generators` came from the code root named.
15. **The cap rule of 6.6.4, as built.** The 16 CPU-hours count the full-gate job's own CPU over every start. The seeded screen's CPU belongs to the screen job, and its replay costs about 0. `build_jobs.full_draw_cost` was changed to count the same way. It had capped screen + as-built + continuation and then taken the screen off, which lowered a job that reaches the cap by at most one screen's central CPU. With the costs of 10.9, the highs of the four full-gate lists of 6.6.3 would be 62.0, 94.1, 24.2 and 43.1 CPU-hours under the old count; they are 62.2, 98.9, 24.2 and 43.2. Lows and centrals do not change.
16. **The gate pins each export's code hash and seeds its deadband cache from the export** (10.2.9). This is stricter than the spec: a changed venv or export stops a job with exit 3. The two untracked cache files are added to the freeze manifest (2.2.3). They can grow after the freeze, because the census code writes new curves into its export's cache (sealed census X jobs included, 7.2); a curve is a deterministic function of the code, each gate job records the SHA-256 of the copy it seeded from, and a later file is judged against the manifest key by key (10.2.9). No realisation-1 replay check is added: the checkpoint's code-hash stamp and the pickle check stand in.
17. **Census X chunks are sized from run 2's records** (`build_jobs.CHUNK_S`; 9.3.4), not from every timing record. With the six records of 10.9.2, greedy chunking would merge F4/G-ind j2's 7 chunks into 5, that is 110 chunk jobs instead of 114 (in the self-test, which adds 2 x-sub jobs, 112 census X jobs instead of 116). The run commit's test of the two k rules builds jobs from synthetic inputs, as the self-test does, and asserts at least 116 census X jobs (x-sub included) before it compares them, so it would stop. A chunk of 6 such draws is still worth at most 30 central CPU-minutes at the new central (6 × 217.0 s = 1,302 s). The job lists, their order and every k are as before: the self-test's jobs file is byte-identical before and after the update.

---

## Appendix A. The public entry (text to fill in)

**The PR.** Title: `H3a freeze: <H3a hash>, drand quicknet round <R> (<T_R> UTC)`. Description: the entry below. Before it opens, the embargo scan of 2.3.4 passes on the title, description, branch name, commit messages and diff.

> ## H3a locked before any reported census or gate run (<merge date, UTC>)
>
> H3a is the first part of the private pre-registration H3. It fixes how the census tasks of the next runs are sampled and how their outputs are sealed. That covers:
> - the census index blocks for every purpose;
> - the derivation of every index list from one public randomness round;
> - the census definitions;
> - the stratified sample of 1,000 indices per generator version;
> - a paired subsample of 23 indices, with the admission screen on its 46 draws and the full admission gate on 10 of them;
> - the rule that these outputs stay sealed until the second part, H3b, is locked.
>
> The private manifest `FREEZE-H3A.sha256` has N entries, one per file, each `<sha256>  <label>` with LF line ends. It also holds the hashes of an external case-study protocol, frozen and run earlier under its own protocol, and of a survey protocol. The SHA-256 of the manifest file's bytes is `<H3a hash>`.
>
> - **Randomness:** drand quicknet (chain `52db9ba70e0cc0f6eaf7803dd07447a1f5477735fd3f661792ba94600c84e971`), round R = `<R>`, published at `<T_R>` UTC. R counts only if a web-archive capture of this entry, dated before that time, shows this hash and R. The capture is given in the H3b entry.
> - **Sealing:** the SHA-256 of the sealed outputs' manifest will be listed in the H3b entry.
> - **Publication:** the files are published with the study's results.

## Appendix B. Scripts and self-tests (fake inputs only; rerun 2026-10-16 after the timing update of 10.9)

**The interpreter:** `D:/worldparts-data/external/llm-srbench-env/Scripts/python.exe -I` (Python 3.12.13). The scripts use the standard library only, and none reaches the network.

| Script | Purpose | Self-test result |
|---|---|---|
| `h3a/klists.py` | The T_R rule and the round; checks two saved beacons; derives every H3a list (with half-strata); verify; scope-extract; the subsample rule; check-public | **OK.** 9 groups; `CELL_N`, the ambiguous templates and `census_slot`'s two k rules matched the opsbench source; uniformity statistic 260 on 249 df; known-answer digest `1bf490f3…` |
| `h3a/seal.py` | counts (`DONE.json` ok/returncode only; full gate as all-finished; alive from the state file's age); manifest (closed folder; no names printed; a late `DONE.json` left out); verify, `--since` and chain; classify; scan; filelist with `git show` bytes | **OK.** counts opened only the jobs file and `DONE.json`; `--since` and chain found a changed, an added and a removed file and allowed pending, retried and runner files; a junction was refused; classify gave block and class only; both scans; filelist format and refusals |
| `h3a/build_jobs.py` | The scope job; the input checks; the sealed and full-gate jobs files in run order; the wrapper k rule; the CPU table | **OK.** 162 sealed jobs (116 census X: the 114 chunk jobs and the 2 x-sub jobs its fake subsample needs; 46 screens) and 10 full-gate jobs in their own file; inputs re-derived byte for byte, and 5 tamperings refused (a hand-edited k, a swapped subsample k, `full_exclude_j = []`, a scope record with no status, one beacon file); every job passed the wrapper k rule, and a k from another cell's list, a wrong digest and a screen k outside the subsample failed it; census X central 19.5 CPU-hours. Since the timing update it also checks the new costs (train screen central 394.0 s; double screen 4,237 / 4,425 / 9,226 s; F4/G-ind j2 central 217.0 s over 10 records), that the cap bounds every full-gate job's own CPU (6.6.4), that every census X chunk is within 30 central CPU-minutes under both cost tables, and that at least 116 census X jobs are written (13.17). Three assertions changed with the figures: the train screen central (417.3 s before); the no-fault train's full-gate cost (now 20,822 − 394.0 + 16,573 s; before, 20,822 + 16,573 − 417.3); and the double's cap bound, now an equality (its full-gate job may use its whole cap after its screen; before, "at most the cap") |

**An end-to-end trial of the commands below** (2026-10-16, before the timing update; the job lists are the same after it, 13.17), on a fake beacon (round 33231412, two "endpoints") and a fake scope batch: `derive` gave 1,000 k per version and `verify` found the file byte-identical; `scope-extract` kept 60 plant records; `subsample` gave 23 k and 5 full-gate k; `sealed` wrote 162 + 10 jobs and the plan; `counts` showed 116 and 46 not finished and the runner not alive; `manifest` printed only its SHA-256, time and pending counts, and `--final` refused; `check-public` refused a capture at the round's own time.

**Commands** (all paths under the private repo's `opsbench/paper/h3a/` unless stated; `<CH>` is the chain hash). `paper/RUN-OPERATOR-H3A.md` gives them filled in, step by step, for the run operator.
```
PY="D:/worldparts-data/external/llm-srbench-env/Scripts/python.exe -I"
$PY klists.py selftest && $PY seal.py selftest && $PY build_jobs.py selftest
# the freeze
$PY seal.py filelist --out FREEZE-H3A.sha256 --git-repo <opsbench> --git-commit <run commit> paper/PREREG-H3A.md=../PREREG-H3A.md opsbench:research/census_x.py=git:research/census_x.py ...
$PY seal.py scan --mode embargo pr-title.txt pr-body.txt branch.txt commits.txt diff.txt     # must print 0 hits
$PY klists.py tr --pr-opened <UTC time the PR opened>                                     # T_R and R for the entry
# after T_R
$PY klists.py check-public --round <R> --capture <14-digit stamp> --archived <saved capture> --h3a-hash <H3a hash>
$PY klists.py derive --round <R> --beacon H3A-BEACON-R<R>-api.json --beacon-url https://api.drand.sh/<CH>/public/<R> --beacon-fetched <UTC> --beacon H3A-BEACON-R<R>-cf.json --beacon-url https://drand.cloudflare.com/<CH>/public/<R> --beacon-fetched <UTC> --out KLISTS-H3A.json
$PY klists.py verify --klists KLISTS-H3A.json --beacon H3A-BEACON-R<R>-api.json --beacon H3A-BEACON-R<R>-cf.json
$PY build_jobs.py scope --klists KLISTS-H3A.json --batch 0 --out SCOPE-JOBS-00.json        # run it (courtesy runner, out D:/worldparts-data/census/h3a-scope/runner, console appended to its console.txt, as below)
$PY klists.py scope-extract --out SCOPE-H3A.jsonl D:/worldparts-data/census/h3a-scope/batch-00-pairing.jsonl
$PY klists.py subsample --klists KLISTS-H3A.json --scope SCOPE-H3A.jsonl --out SUBSAMPLE-H3A.json   # exit 2: scope the next batch
$PY build_jobs.py sealed --klists KLISTS-H3A.json --beacon H3A-BEACON-R<R>-api.json --beacon H3A-BEACON-R<R>-cf.json --scope SCOPE-H3A.jsonl --subsample SUBSAMPLE-H3A.json --out JOBS-H3A.json --full-out JOBS-H3A-FULL.json --plan PLAN-H3A.json
# commit the beacons, KLISTS, SCOPE, SUBSAMPLE, JOBS, JOBS-FULL, PLAN; their SHA-256 into the run log
# the sealed runner, started by the run operator in a hidden PowerShell process that no session reads (opsbench venv; worktree = the run commit):
#   New-Item -ItemType Directory -Force D:/worldparts-data/census/sealed-h3a/runner, D:/worldparts-data/census/h3a-work
#   $env:PYTHONPATH = "C:/Users/raimo/world-model/_work/opsbench-h3a"; Set-Location $env:PYTHONPATH
#   & D:/worldparts-data/mutation/venv-branch/Scripts/python.exe -P research/courtesy_run.py <repo>/JOBS-H3A.json D:/worldparts-data/census/sealed-h3a/runner --workers 3 --active-workers 1 --work D:/worldparts-data/census/h3a-work *>> D:/worldparts-data/census/sealed-h3a/runner/console.txt
#   (*>> appends, so a restart keeps the earlier console; a retry of failed jobs (7.4.1) is the same command with --retry-failed, once the runner has ended)
$PY seal.py counts D:/worldparts-data/census/sealed-h3a --jobs JOBS-H3A.json               # daily; the only read before H3b
$PY seal.py manifest D:/worldparts-data/census/sealed-h3a --jobs JOBS-H3A.json --out D:/worldparts-data/census/sealed-h3a-manifests/MANIFEST-H3A-<UTC stamp>.sha256   # daily, the runner paused (7.5.3); file name, SHA-256 and time into the run log
$PY seal.py classify D:/worldparts-data/census/sealed-h3a --jobs JOBS-H3A.json             # after a second failure
$PY seal.py scan --mode sealed <transcripts of H3b agents and development sessions>        # before the H3b freeze
# at the end, and at unsealing
$PY seal.py manifest D:/worldparts-data/census/sealed-h3a --jobs JOBS-H3A.json --out D:/worldparts-data/census/sealed-h3a-manifests/MANIFEST-H3A-<UTC stamp>.sha256 --final
$PY seal.py chain --jobs JOBS-H3A.json --sealed D:/worldparts-data/census/sealed-h3a <every manifest, in time order> --names
$PY seal.py verify D:/worldparts-data/census/sealed-h3a <final manifest> --names
```

## Sources

All in the private research repo's `opsbench\` folder (main checkout `C:\Users\raimo\world-model\reports\opsbench\`) unless stated:
- `paper\PLAN-MID-NOVEMBER-2026-10-09.md`
- `paper\STUDY-PLAN-2026-10-07.md`
- `pilots\RUN2-CENSUS-2026-10-07.md`
- `pilots\RESULTS-AVMIN-B4-GATE-2026-10-10.md` and `RESULTS-AVMIN-B5-GATE-2026-10-11.md`
- `pilots\RESULTS-AVMIN-FRESH2-2026-10-10.md`
- `pilots\PILOT-M1M1B-2026-10-07.md`
- `external\cladder\*` (hashes in 8.1)
- `survey-e5a\PROTOCOL.md` and `RESULTS.md`
- `h2\PREREG-H2.md` and `pilots\LABELLER-DOCONLY-PREDICTIONS-2026-10-15.md` (style)
- `C:\Users\raimo\world-model\worldparts-opsbench\` at master 22fcdd1 (2026-10-15):
  - `CENSUS.md`
  - `research\census_x.py`, `research\census_registry.json`, `research\courtesy_run.py`, `research\avmin_harness.py`, `research\avmin_calibrate.py`, `research\labeller.py`, `research\pilot_m1_m1b.py`
  - `generators\cells.py`, `generators\mutation.py`, `generators\devset.py` (the diff 0bc65c2..6613304), `generators\scheduler.py`
- the opsbench run commit c009b9e (PR #26; the frozen worktree `C:\Users\raimo\world-model\_work\opsbench-h3a`): `research\census_reported.py`, `research\e3_gate_run.py`, `tests\test_census_reported.py`, `tests\test_e3_gate_run.py`, and `git diff --stat 22fcdd1 c009b9e`
- `D:\worldparts-data\census\src-<version>\validation\bins.py` (the deadband cache) and the two cache files of 2.2.3
- `D:\worldparts-data\avmin\gate\gate_run.py`, `regrade_ra_nested.py` and the runs' `summary.json` (screen and gate costs)
- `C:\Users\raimo\world-model\worldparts\benchmarks\operations\FREEZES.md` and `PREREGISTRATION.md` (the H1 and H2 entries; "Test seed"; the freeze-0a form of a run commit)
- `D:\worldparts-data\census\timing-{final,templates}\*\timing.jsonl` (census costs, run 2)
- the timing checks of 10.9: `D:\worldparts-data\census\h3a-timing-20261016\k110xx\timing.jsonl`, and the two 0bc65c2 screens' `status.json` (copies of all of them in `opsbench\paper\h3a\prefreeze\`, 2.2.3)
- `C:\Users\raimo\world-model\worldparts-opsbench\work\accept\F3_G-ind\screen_*.json` and `work\dev\ops-f3-00*.attempts.jsonl` (older screen and development-set gate times)
- docs.drand.love: the specification (round and time; randomness = SHA-256 of the signature) and the quicknet announcement (chain info), read 2026-10-16; the chain info of `api.drand.sh` and `drand.cloudflare.com`, fetched 2026-10-16 (10.7)
- code.claude.com: the permissions, settings, sub-agents, workflows and sandboxing pages (the deny rules of 7.6.2), read 2026-10-16

---

## Review log (2026-10-16)

The rows below describe the first draft as revised; the Finalisation entry after the table gives the later changes. Two critics reviewed the first draft. Their point ids overlap, so critic A's points are A-…, critic B's B-…. "Applied" means the draft and, where named, the scripts changed; the self-tests were rerun afterwards (Appendix B).

| Point | Decision | What was done, or why not |
|---|---|---|
| A-M1 (scope pass writes gold and bundles of the subsample k) | Applied | The scope pass is `draw --pairing-only`: plant fields only, no draw folder (6.5.3, 10.1.2, 10.1.6 test). `h3a-scope` is closed (7.1, 7.3.3) and scanned (7.6.3); its plant fields are read only through the committed `SCOPE-H3A.jsonl` (`klists.py scope-extract`) |
| A-M2 (runner console reveals per-job CPU) | Applied | Console redirected into `sealed-h3a/runner/console.txt`, runner started by the run operator only (9.4.4, Appendix B); 7.3.3 liveness withdrawn, replaced by `seal.py counts` "alive" from the state file's age; full-gate block shown only as all-finished; job-name patterns in the scan |
| A-M3 (corrected R-a verdict needs a continuation run) | Applied | 6.6.2: as built, then nested regrade, then continuation to a decision within the 16 CPU-hour cap, both verdicts recorded; `--ra-corrected` in the jobs and 10.2.5/10.2.7; +4.6 CPU-h per no-fault train draw in the cost model; alternative O15 |
| A-M4 (interim manifest cannot pass verify) | Applied | `seal.py verify --since` and `chain` with the rule of 7.5.4 (finished jobs unchanged; pending, retried and runner files free), self-tested |
| A-M5 (no k-list file or digest in the commands; x-sub ambiguous) | Applied | `--klists/--klists-sha256` on every command, `--subsample/--subsample-sha256` on gate and x-sub jobs; wrapper k rule 3.3.5 = `build_jobs.accepts`, applied to every job in the self-test; run log defined; SUBSAMPLE, JOBS, JOBS-FULL, PLAN committed before the runner (9.3.6) |
| A-M6 (development competes with the sealed runner) | Applied | 9.4.3: H3b's critical-path development first (calibration, M8 pilot, baselines; 18 CPU-h); expected spill per case (9.6.3); the full gate yields first (9.6.2); Oct 23 checkpoint kept (9.6.4); own control folder so the sealed runner can be paused |
| A-M7 (screen gives no gate tolerance) | Applied (decided) | 6.6.1: default screen only, so only full-gate draws get the gate's tolerance, stated for H3b (1.2 item 2); the tol stage is the alternative O16, with its measured cost and the reason it is not the default (it would make job length depend on the verdict) |
| A-m1 (double screen cost rests on one draw; 0bc65c2 untimed) | Applied | 10.9.1 timing checks (k13115 and k13062 at 0bc65c2); the double's low labelled a single measurement (9.1, `build_jobs` cost output) |
| A-m2 (F4/G-ind j2 bimodal) | Applied | Stated as a two-draw mean, ±6 CPU-h (9.1); optional timing of six more draws, O20 |
| A-m3 (k13104 is 1.24, not 1.21) | Applied | 4,464 s from `summary.json` (tol 1,164.5 + full 3,299.4) in 9.1 and `FULL_S` |
| A-m4 (dropped plant types shrink the subsample) | Applied | 6.5.8: replacement by continuing the order, before unsealing, post-H3b screens reported as such (O21); expected-shrinkage table; "no other k added" limited to stage 1. Note: FRESH2 §1.1 gives 13 of 15 stations with a pump on a drive, not 11 |
| A-m5 (most full-gate CPU goes to trains with a foreseeable as-built verdict) | Applied | O5 alternatives with costs (6.6.3). The model gives 11.8 central for five single-fault stations (all reaching validation at k13104's cost), not about 7 |
| A-m6 (calibration sub-blocks not enforced) | Applied | 3.3.6: stated; H3b narrows the guards; the H3b record lists every k drawn in both sub-blocks |
| A-m7 (a PR-page capture may not show the hash) | Applied | Merged with B-M10 (4.3.3–4.3.4, 2.3.3, 2.4) |
| A-m8 (H3b could reorder or drop H3a jobs) | Applied | 9.6.1: interleave, worker counts or stop only; no reorder, drop or add |
| A-m9 (O1 default not listed as a departure) | Applied | 13.9, citing CENSUS.md §3 item 2 |
| A-m10 (k-dependent sub-structure inside templates) | Applied | 6.1 sentence; half-strata implemented in `klists.py` (derivation v2) and tested against `census_slot`'s source text; O17 |
| A-m11 (AVMIN-cal list unused if calibration precedes T_R) | Applied | AVMIN-cal dropped from KLISTS; calibration in increasing k, fixed now (3.1, O11) |
| B-B1 (runner console and COURTESY_RUN.json leak) | Applied | As A-M2; 7.3.3 lists console.txt, COURTESY_RUN.json and the process list as closed |
| B-M1 (full-gate timing reveals Z even from counts) | Applied | Default: the full gate is its own jobs file, committed before the runner, started after unsealing (6.6.6, O5b); the alternative keeps counts and liveness unread and states the leak |
| B-M2 (pending job names printed and listed) | Applied | `seal.py manifest` prints pending counts per block only; names go to a side file in the closed folder; unfinished jobs keep the JOBS order (9.6.1) |
| B-M3 (the manifest itself bears results) | Applied, stricter | Only the SHA-256 and time are committed before unsealing; the files stay in the closed manifest folder (7.5.2). The line count is withheld too, as an aggregate of the output layout |
| B-M4 (no tamper evidence while jobs run) | Applied, modified | Daily interim manifests with SHA-256 and time committed (7.5.3); `verify --since` and `chain` (7.5.4); list files committed before the runner (9.3.6). No pause is needed: the script reads the finished set before the walk and leaves out a late `DONE.json` (tested) |
| B-M5 (stderr read by the owner) | Applied | 7.4.2: nobody reads stderr; `seal.py classify` gives block and class only; residual signal stated (7.4.4) |
| B-M6 (nonzero exits for scientific outcomes) | Applied | 6.6.5, 10.1.4, 10.2.4: exit 0 for every outcome; tests for forced census error, no clean draw and cap |
| B-M7 (scope output open) | Applied | As A-M1 |
| B-M8 (no re-derivation; tampering accepted) | Applied | `klists.py verify`; `build_jobs.py sealed` re-derives KLISTS byte for byte and recomputes SUBSAMPLE from KLISTS and the scope file; status must be `ok` or `no clean draw`; each refusal self-tested; verify step in Appendix B |
| B-M9 (options settable after the round) | Applied | All flags that change a list, cap, chunk or order removed; constants frozen (10.8); parameters recorded in SUBSAMPLE and PLAN; O11 fixed now; `derive` refuses another chain |
| B-M10 (capture may not show the hash; short margin) | Applied | Hash, chain, R, T_R in the PR title and body; raw-file capture at the head commit; only a capture showing hash and R with a stamp before T_R counts (`check-public --archived`); voiding needs a recorded CDX query; default margin 12 hours (O6); archive.today as O19 |
| B-M11 (protection is a prompt and a grep) | Applied, partly | Deny rules for Read, Glob and Grep set by the owner (7.6.2); shell commands cannot be path-fenced reliably, so `seal.py scan` searches tool inputs and results for the closed names, job names and reported k in commands (7.6.3); the run operator takes no part in H3b (7.6.5); regeneration of reported draws named in 3.3.3 |
| B-M12 (CLadder could leak through the PR) | Applied | Embargo scan before the PR opens (2.3.4, `seal.py scan --mode embargo`); no listing printed (2.2.4); neutral `case-study/` labels (8.1) |
| B-m1 (embargo has no time zone) | Applied | 2026-11-10T12:00:00Z (O18) |
| B-m2 (line-range hash convention; autocrlf) | Applied | 5.2.1 convention and command (rechecked); opsbench items hashed from `git show` bytes (`seal.py filelist --git-repo --git-commit`), 2.2.2 |
| B-m3 (beacon check is self-consistency only) | Applied | Two endpoints from different hosts must agree; URLs, fetch times and file hashes in KLISTS; anyone can refetch (4.4). BLS stays optional |
| B-m4 (links escape the manifest) | Applied | manifest and verify refuse any symbolic link or junction (tested with a junction). Empty folders are still not recorded: they hold no content |
| B-m5 (entry format) | Applied | Heading dated by the merge's UTC date; manifest format stated; the "public before" assertion replaced by the capture rule; Wayback practice noted as new (2.4.5) |
| B-m6 (source of plant types for drops) | Applied | 6.5.8 and 5.9.3: HEAD's scope plant fields only; 0bc65c2 differences reported after unsealing |

### Finalisation (2026-10-16)

The owner took every choice of section 12 at its default and chose a separate Claude Code session as the run operator. The record was then finalised from the draft (`PREREG-H3A-draft.md`, kept unchanged; git history holds it):
- the decisions written into section 12, and each "[OWNER]" mark replaced by its choice number;
- the deny rules recorded as set and verified (7.6.2), and the run operator named as a separate session (Words, 0 item 11, 7.6.5, 9.4.4), with its brief `paper/RUN-OPERATOR-H3A.md`;
- section 10 recorded as done: opsbench PR #26, the run commit c009b9e and `h3a/OPSBENCH-RUN-COMMIT.txt`; the frozen worktree; the timing checks; drand. the placeholders of 0 item 10, 9.3.1, 2.2.3 and 10.4–10.6 were filled by the owner's session before the freeze commit, from the logs and outputs named there;
- the departures found at the build listed (13.12–13.16), and the two deadband caches and the pre-freeze outputs named in the manifest list (2.2.3);
- `h3a/build_jobs.py` updated: the six F4/G-ind j2 timings and the two 0bc65c2 screens of 10.9; the cap count of 6.6.4 in `full_draw_cost` (13.15); `CHUNK_S`, so that the job lists and the run commit's test stay as they were (13.17). `build_jobs.py cost` and the three self-tests were rerun, and their numbers carried into 0 item 9, 6.6.3, 9.1, 9.2, 9.6.3, 12 and 13;
- Appendix B's runner command appends to `console.txt` (`*>>`), so that a restart keeps the earlier console.

Two checkers then read the finalised record, `build_jobs.py` and the brief. Changed after their checks (2026-10-16):
- 1.2 item 5 and 6.5.8 now say the same thing: dropped k are replaced by O21's rule, and H3b names the replacements by it;
- 9.2 counts census X as 114 chunk jobs (57 per version, for any round) plus the 2 x-sub jobs; the self-test's 116 holds both (13.17, Appendix B);
- 10.9.3 and Appendix B: three self-test assertions changed, not two;
- 4.1, 4.4.1 and 10.7: the run operator rereads the chain info of both endpoints before it saves the beacon; `klists.py` holds four of the six fields; a failed or wrong beacon fetch is retried, never kept;
- 4.3.3, 2.4.1: each capture is checked as soon as it is made, and captured again before T_R if none is accepted; a failed fetch of a capture is retried, not counted;
- 7.3.1–7.3.2: "runner alive" holds while paused; the run operator may test for `PAUSE` and read `h3a-work/POOL.json` (the runner's pid);
- 7.5.2–7.5.3: the runner is paused for an interim manifest; the manifest's file name goes into the run log;
- 7.2, 10.2.9, 13.16: sealed census X jobs may add curves to the exports' cache files, and a later cache file is judged key by key;
- 7.6.2, 7.6.5, 7.7.2–7.7.3: the run operator tests its commands on the closed paths before T_R and runs in a folder of its own; a chain difference of only `runner/*.tmp` files goes to the owner; the owner lifts the deny rules at unsealing;
- 2.2.3: the brief is in the freeze manifest;
- 10.2.4, 13.13: `classify` maps exit 2 and 3 from the exit code alone, and does not open their stderr;
- `h3a/seal.py`, three small changes before the freeze, each made after a checker's point:
  - the runner's `runner/*.tmp` files count as runner files in `--since` and `chain` (`volatile`; checker point m1);
  - a file that vanishes between the walk and its hash is left out of a manifest (checker point M5);
  - `classify` no longer opens stderr for exit 2 and 3 (checker point P10).

  The self-test gained cases for the first two;
- the Status line and 10.6 reworded; the brief revised to match (the launch test, the PID from `POOL.json`, the T_R check right before the push, the capture checks, the beacon checks, the manifest pause).
