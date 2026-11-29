# Excerpt of H3b's run log

H3b is the later of the study's two pre-registered plans (`README.md`, "Words used here"). While its runs went on, we kept a dated working log, `H3B-RUNLOG.md`. It is private, and `WITHHELD.md`, Table 9, gives its SHA-256.

The log's history is in our private research repository: 34 commits, from 2026-10-25T00:31Z to 2026-11-09T22:32Z. After the commit of 2026-10-28T18:41:03Z, each commit only added text at the end. That commit and eight earlier ones also rewrote lines. Eight of these nine rewrote only the newest entry, while it was being written, for example to fill in a time left open. The other one, the first of the nine, at 2026-10-25T00:39Z, also rewrote one line of the entry of 2026-10-24. That line had given the time of the final check of our gate's precondition as about 13:23Z. It now says "by 13:24:15Z", the time Table 3 gives.

This file is not a copy of that log. It is new text, written for this release. It restates every line of the log that the paper cites. Its Table 3 gives the start and end of the study's runs that the log records, and some of the checks around them. The log also times many other checks, which this file leaves out. Among them are self-tests, hash checks, clock checks, lists of processes and the steps of reviews. Times are in UTC, as in the log. Where the log names a local folder, this file gives the release path instead (`PATHS.md`).

## Words used here

- **Stage 1.** The study's main runs: the experiments E2, E3 and E4 of the paper's Sections 5, 6 and 7. A program called the loop ran their jobs in rounds, called waves.
- **Our gate and our checker.** The log calls them by their program names, AV-min and the labeller.
- **The original check, the screen and the full gate.** The original check is the generator's own test of each task. Its first stage is the screen (paper, Appendix E.3). The full gate runs the whole original check, which the paper calls the full original check.
- **The writer.** A small program that copied the drawn tasks of E3 into one folder, with a manifest of their hashes.
- **The cut-off.** The time after which the analyses and the scorer ran, once: 2026-10-29T12:00:00Z.
- **H3a's census.** The runs of H3a on its census sample: 1,000 drawn tasks at each of two benchmark versions. They wrote one record per task into H3a's sealed outputs.
- **A beacon.** A public random number, published at a fixed time by the drand network. The study drew its lists of tasks from two of them.

## 1. Freeze day and the web captures

The log's entry of 2026-10-25 records how H3b's plan was frozen and made public. The paper's Appendix H.1 cites it for the capture times.

- **03:03:25Z.** The H3b manifest, `research/opsbench/paper/h3b/FREEZE-H3B.sha256`, was written, with 68 lines. Its SHA-256, the H3b hash, is `2e61c44afff6d9c09d44ec6e31f0594bdeb8c2ec3b1d023b538b0c827ec25b0b`.
- **The freeze commit.** It is commit `9ed8ac0d257a2ac041fa85d629aa24ec1cf595b6` of our private research repository. The manifest at that commit has the H3b hash.
- **03:04:46Z.** The public pull request <https://github.com/raimondasl/worldparts/pull/32> was opened. Its opening time fixed the next beacon round, R′ = 33389812 of the drand quicknet chain, at 2026-10-26T00:00:00Z.
- **03:10:54Z and 03:11:19Z.** The public pull request was merged as commit `24b499494d42ca3084a075d8fa32caba6af72560`. The research pull request that holds the freeze commit was merged as `0003e365977ff0ed29893d0a3bd52393544fa942`.
- **The captures.** The Internet Archive's Wayback Machine captured three pages, two before the merges and one after them (Table 1). Each capture was checked at once to show the H3b hash and R′, so each was public before the round.

*Table 1. The web captures of 2026-10-25 and their saved copies.*

| What was captured | Stamp of the capture | Saved copy in `data/h3b-captures/` | SHA-256 of the copy |
|---|---|---|---|
| The pull request's page | 20261025030606 | `pr32-20261025030606.html` | `336e3cddd19f14a25191783543534c203190c22f3ab106c8fe68b0e6fac5c3a4` |
| The public log `FREEZES.md` at the pull request's head | 20261025030724 | `freezes-head-20261025030724.md` | `8cfc6b5b8446e8962ffa40d5a3eb4d7c5f4024c7c37ad62a258d7c28f7600a67` |
| The public log on `main`, after the merge | 20261025031823 | `freezes-main-20261025031823.md` | `8cfc6b5b8446e8962ffa40d5a3eb4d7c5f4024c7c37ad62a258d7c28f7600a67` |

The saved copies are the bytes that the archive served, decompressed. The two copies of the public log are equal, byte for byte. The stamp is the capture's time, as year, month, day, hour, minute and second.

The entry of 2026-10-28 records the same steps for the public entry of H3b's amendment 2. Its pull request, <https://github.com/raimondasl/worldparts/pull/33>, was opened at 20:36:46Z and merged at 20:43:02Z.

*Table 2. The web captures of 2026-10-28 and their saved copies.*

| What was captured | Stamp of the capture | Saved copy in `data/h3b-captures/` | SHA-256 of the copy |
|---|---|---|---|
| The pull request's page | 20261028203725 | `pr33-20261028203725.html` | `1b5df36486a8269a8db2308ea755bc23424860679310f94dea340ff73bdf20e7` |
| The public log at the pull request's head | 20261028203741 | `freezes-head-20261028203741.md` | `d3d2cac8abc3b272eb7b8d22370db149985f58edec2a3000fff38154af51fb2a` |
| The public log on `main`, after the merge | 20261028204401 | `freezes-main-20261028204401.md` | `d3d2cac8abc3b272eb7b8d22370db149985f58edec2a3000fff38154af51fb2a` |

## 2. Run times

Each row gives a run that the log records, with its start and end. A dash means that the log gives no such time. "By" means that the log gives a time at or before which the run had ended.

*Table 3. The runs that H3b's run log records.*

| Run | Start | End | What the log adds |
|---|---|---|---|
| The final check of our gate's precondition, `precondition_read.py --final` | | by 2026-10-24T13:24:15Z | exit 0 |
| The walk of E3's replacements, `walk_e3.py run` | 2026-10-24T13:25:52Z | | exit 0; 14 replacements of 14 |
| H3a's unsealing, step 23.1: `seal.py verify` against the final list of sealed outputs | 2026-10-25T03:19:39Z | | 35,465 files listed; 0 missing, 0 changed, 0 extra |
| The writer's first run, `e3-draws-s1` | 2026-10-25T14:57:35Z | 2026-10-25T14:57:42Z | exit 0; 46 drawn tasks |
| A dry run of the stage-1 loop | 2026-10-25T15:42:22Z | | 55 jobs listed, none run |
| Stage 1's jobs, run by the loop | 2026-10-25T15:51:02Z, the first job's start | 2026-10-27T08:45:28Z, the last job's end | the loop started at 15:51:00Z and stopped at 2026-10-27T08:45:54Z, exit 0; paused 2026-10-26T03:57:41Z to 13:16:42Z |
| The fetch of the two beacons of round R′ | 2026-10-26T00:02:06Z | | HTTP 200 from both hosts |
| The derivation of H3b's lists of tasks, `klists_h3b.py derive` | 2026-10-26T00:02Z | | exit 0 |
| The replacement runner of H3a's amendment 2, item 2.8 | 2026-10-26T04:00:24Z | 2026-10-26T05:58:40Z | 2 census jobs and 28 screens finished, 0 failed |
| The writer's second run, `e3-draws-s1-rep` | 2026-10-26T04:02:43Z | 2026-10-26T04:02:58Z | exit 0; 60 drawn tasks |
| The check of the sealed folder after the replacement runner, `seal.py verify --since` | 2026-10-26T06:04:11Z | | 0 missing, 0 changed, 0 extra |
| H3a's full gate, 10 jobs | 2026-10-27T15:41:26Z | by 2026-10-27T18:17:06Z | 10 finished, 0 failed; the end was seen by polls every 5 minutes |
| The checks of the verdict script on the full gate's jobs, identity checks only | 2026-10-27T22:56:54Z, 2026-10-28T00:57:59Z and 01:35:17Z | | 10 of 10 each time; a first run's time was not logged |
| The run after the cut-off: self-tests, count, analyses and scorer, `after_cutoff.py run` | 2026-10-29T13:51:09Z | by 2026-10-29T13:55:34Z | every step exit 0; its lines were read at 13:55:34Z |
| Analysis 1 of amendment 3, one call | 2026-10-29T20:45:48Z | 2026-10-29T20:46:21Z | every step exit 0 |
| Amendment 4, item 5: the rebuilt certificate of task D1 | 2026-11-08 | | before the amendment's merge; the log gives no time in UTC |
| Amendment 4, item 1: the margin curves | 2026-11-08T21:43:42Z | 2026-11-08T21:43:44Z | self-test OK; every other step exit 0 |
| Amendment 4, item 3: the census and key check on k3966 | 2026-11-08T21:43:52Z | 2026-11-08T21:43:59Z | both exit 0 |
| Amendment 4, item 4: the full original check on k4910 | 2026-11-08T22:05:45Z | 2026-11-09T02:15:37Z | exit 0; 14,883.64 CPU-seconds, 14,991.83 s of wall time |
| Amendment 5: the full original check on k4910's clean twin | 2026-11-09T16:22:40Z | 2026-11-09T20:53:07Z | exit 0; 15,918.47 CPU-seconds, 16,227.87 s of wall time |

The loop's waves inside stage 1, from the log's entry of 2026-10-27:

- Wave b005 started at 2026-10-26T01:10:08Z. It was paused from 03:57:41Z to 13:16:42Z for the replacement runner, and its last job ended at 17:16:59Z.
- The regrade of E4's gate decisions ran from 2026-10-26T17:17:11Z to 17:17:14Z, exit 0. A regrade grades the gate's records again, without running the gate again.
- Wave b007 ran from 2026-10-26T17:17:14Z to 2026-10-27T08:45:28Z, the last job's end. No job failed.
- The regrades of E2 and of E3 W ran at 2026-10-27T08:45:50Z to 08:45:52Z and 08:45:52Z to 08:45:53Z, both exit 0.

Stage 1's five steps built 376 jobs. All finished, none failed, and they used 76.64 CPU-hours on the runner. The log gives each step's total from the count at the cut-off:

*Table 4. Stage 1's jobs and CPU-hours, by step.*

| Step | Jobs | Finished | Failed | CPU-hours |
|---|---|---|---|---|
| S1.1 | 46 | 46 | 0 | 19.26 |
| S1.2 | 14 | 14 | 0 | 4.24 |
| S1.3 | 149 | 149 | 0 | 25.63 |
| S1.4 | 144 | 144 | 0 | 20.26 |
| S1.5 | 23 | 23 | 0 | 7.25 |

## 3. Reads of results before the scorer

The study's rule was strict: nobody reads a result before the scorer runs. The paper's Appendix H.5.2 lists the reads that broke the rule, in its Table H.5, and says that the run log records each one. This log holds the records of the table's first seven rows, and of the second transcript search in its eighth row. These are those records. The rest of the eighth row is recorded in `research/opsbench/paper/PREREG-H3B.md`, section 3.3. The ninth row is recorded in the notes of 2026-10-20 to 2026-10-22 in `research/opsbench/paper/h3b/PREDICTIONS-H3B-STAGE1.md`. The reads came from the AI sessions that ran our work, and from the AI agents those sessions started.

- **A progress print, about 08:49Z on 2026-10-27.** An AI session printed the top-level fields of stage 1's count file, cut at 1,500 characters. The print showed E4's first three tasks with our gate's decision on each: all three kept. It also showed the slip rule's block, with its counts and its verdict.
- **Job names.** On E4, our checker ran on each of our gate's first 10 kept tasks and on every rejected task. So the names of our checker's jobs showed which tasks our gate had rejected. Seven rejected tasks could be named this way.
- **Progress notes and CPU.** Progress notes during stage 1 gave job counts. The entry of 2026-10-26 gave S1.1's CPU, 19.26 CPU-hours.
- **The full gate's folders, 2026-10-27 to 2026-10-28.** After the full gate ended, one AI workflow worked out how H3b should use its outputs. Its readers were told to read names, key structure and hashes only. Four more workflows then reviewed the result, and one more agent checked each reader's list of reads. Their reads touched these:
  - File names. Two files of a job exist only when the screen let the task through. So the listings showed the screen's verdict on the five tasks of the full gate.
  - Folder times. Each job's folder time acts as its end time, so the listings gave each job's length.
  - Five file sizes of one job, and the start and end of the whole gate, from the runner's own files.
  - From each job's event log, only each event's name and exit code, not its times.
  - No file inside a job's results, and no output of E2, E3 W or E4, was opened.
- **The first attempt.** On 2026-10-28, the source paths in the manifest of E3's drawn tasks showed that each of the 60 tasks was its census job's first attempt. No prediction reads this.
- **E2's job counts and names.** E2, the experiment of the paper's Section 5, planted known defects into drawn tasks. Before the scorer, E2's job counts and names could be read, in progress notes of 2026-10-26 and 2026-10-27. They showed that 8 candidate tasks were screened and 6 kept, and that all 24 planted cases could be built. No outcome of the screen, our gate or our checker on any E2 case was read. The log's entry on the defect checklist, of 2026-10-29, records this read.
- **Two listings, 2026-10-29 at 14:45:48Z and 14:46:10Z.** While amendment 3 was written, two AI agents listed two sample job folders of H3a's census. The listings showed the sizes and times of a few files. No file was opened.
- **22 records of the census sample.** Analysis 1 of amendment 3 ran once after the scorer, on the records of all 2,000 drawn tasks of H3a's census sample. The log's entry of 2026-10-29 on its results records that 22 of these 2,000 had already been read in the scored run. That entry keeps analysis 1's results apart from the scored predictions, as amendment 3's item 10 says.
- **The final transcript scan, 2026-10-25 at 01:25:11Z.** Before H3b's freeze, the AI sessions' transcripts were searched for traces of H3a's sealed runs, such as their folders and job names. A snapshot of 167 transcripts was taken at 01:21:28Z and searched at 01:25:11Z. The search found 907 matches, 509 of them new since the earlier search. It classed none as a real access and 23 as needing review, and the 23 were judged clean before the freeze. This is the second search of Table H.5's eighth row.

## 4. Undecided labels

The entry of 2026-10-29 that applies the defect checklist records seven undecided labels of our checker. An undecided label is one where our checker's main reading finds another answer, but the reading that sets the verdict removes it by the stated tie-break (paper, Appendix H.5.3). Six of the seven are read by predictions: four of E2 and two of E3. All six had used up their search budget.

The log then adds what would have followed, had these labels been decided as borderline, which the log calls boundary rows. E3-YH would read 0 of 23, a hit. E2-2 would read 12 of 12 alike, and E2-O5 would read 1. E2-H would then be a hit. The paper's Appendix H.5.3 gives these as predictions 22, 3, 11 and 5. This is given for completeness, and it is not a result.

## 5. The margin curves

The paper's Appendix H.5.6 notes that the frozen script for the looser margins, `margin_curves.py`, was not in the study's run order. The log has no entry for it before amendment 4. Under amendment 4, item 1, the frozen script ran once, unedited. The run went from 2026-11-08T21:43:42Z to 21:43:44Z, at research commit `f4a967af58ab66c5eec848fa25f64ac3da695f20`. Its self-test passed, and each of its four steps ended with exit 0. Its lines file, `h9-rows.jsonl`, has 285 rows and SHA-256 `e949971c39370b993535e9d30e4dc50d932a88e50a85bb5cb5f38d29ae5ed375`. The outputs are in `data/h3b-stage1/amendment-4/margin-curves/` (archive).

## 6. The entries of the full log

The full log has these dated entries. This list lets a reader see what the excerpt leaves out.

*Table 5. The headings of the entries of H3b's run log.*

| Date | Entry |
|---|---|
| none | Amendment 1's pauses |
| none | Values received from H3a (by reference) |
| 2026-10-24 | The precondition's final check and the walk |
| 2026-10-25 | Freeze day |
| 2026-10-25 | H3a's unsealing, the writer's first run and the start of stage 1 |
| 2026-10-26 | H3b's round and `KLISTS-H3B.json` |
| 2026-10-26 | S1.2, the replacement runner and the writer's second run |
| 2026-10-27 | The end of stage 1 |
| 2026-10-27 | H3a's full gate starts |
| 2026-10-27 | H3a's full gate ends |
| 2026-10-28 | Amendment 2 before the merge |
| 2026-10-28 | Amendment 2 merged, and the steps before the run |
| 2026-10-29 | The run after the cut-off |
| 2026-10-29 | The score, the outputs' SHA-256 and the job counts |
| 2026-10-29 | The defect checklist |
| 2026-10-29 | Amendment 3 before the merge |
| 2026-10-29 | Amendment 3 merged, and the checks before the run |
| 2026-10-29 | Analysis 1, the run and its outputs' SHA-256 |
| 2026-10-29 | Analysis 1, the results |
| 2026-11-08 | Amendment 4 written and closed; no run it governs has started |
| 2026-11-08 | Amendment 4, items 1 and 3: the runs, item 3's reading, and the outputs' SHA-256 |
| 2026-11-09 | Amendment 4, item 4: the full original check on k4910, its reading, and the outputs' SHA-256 |
| 2026-11-09 | Amendment 5 merged, the checks before its run, and a correction |
| 2026-11-09 | Amendment 5: the full original check on k4910's clean twin, its reading, and the outputs' SHA-256 |
| 2026-11-09 | Amendment 5, the line the run printed |
