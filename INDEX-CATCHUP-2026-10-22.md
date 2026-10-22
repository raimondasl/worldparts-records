# Catch-up entry of 2026-10-22: index

## What this entry is

Each study below wrote its protocol or predictions, and froze its scripts, before the step they govern. But no hash of those files was published at the time. Their dates are known only from the private working repository: commit times, which the committer sets, and run logs.

This entry fixes their bytes from now on. Two manifests list the files, and the SHA-256 of each manifest goes into a public entry in [`benchmarks/operations/FREEZES.md`](https://github.com/raimondasl/worldparts/blob/main/benchmarks/operations/FREEZES.md).

- **What it proves:** these exact bytes existed by the time of that public entry. Nothing more.
- **What it does not prove:** that any file came before its step. For that, the dates below rest on private records only. In the audit's classes this is class (iii): "protocol written first; dated only in our private records".
- **Steps still ahead.** Where a file also governs a step taken after the public entry, the entry is a hash published before that step. Those steps are noted below.

All times are UTC. "Commit time" is the time recorded in the commit. "Self-reported" marks a time from our own logs.

## How to check

- **The research files.** From this repository's root, run `sha256sum -c MANIFEST-CATCHUP-2026-10-22.sha256`. It has 67 lines, each `<sha256> *research/<path>`, sorted by path, with LF line ends. `research/<path>` holds the bytes of `<path>` at the frozen commit named below.
- **The benchmark code.** `MANIFEST-CATCHUP-2026-10-22-opsbench.sha256` covers files in the benchmark repository (worldparts-opsbench), which are not copied here. It has 7 sections, one per commit. Each section starts with a line `# opsbench commit <commit id>: <what it is>`, followed by lines `<sha256> *opsbench/<path>`. A line checks against `git show <commit id>:<path> | sha256sum` in that repository.
- **Git object ids.** Two files list git object ids, not SHA-256 values: `FREEZE-HASHES.txt` of the tsumego audit and of the CaLM check. Check them with `git hash-object <file>` from the file's folder. Here every one matches.

## The studies

### H3a, amendment 1

- **File:** `research/opsbench/paper/AMENDMENTS-H3A.md`.
- **Frozen commit:** research `ba43c9b60e72ef6e1cbd3c232ea456224c9a9af5`, commit time 2026-10-17 04:43:58.
- **Step it governs:** when H3b development runs may pause the H3a sealed runner, from T_R (2026-10-20 12:00:00) on. Pauses made after the public entry are steps still ahead.
- **Class:** (iii).

### Reasoning Gym tsumego audit

- **Files** under `research/opsbench/external/reasoning-gym-tsumego/`:
  - `PROTOCOL.md` at `c3e22e8568761e72fe663b75b0d7bec827a5c0eb` (commit time 2026-10-19 20:46:33). That commit filled the freeze commit's id and the development summary's SHA-256 into section 2;
  - `RUN.md`, the run commands, unchanged since `420962e`;
  - `FREEZE-HASHES.txt`, the git object ids of the nine `.py` files, at the freeze commit `8738014e1dc90c3e6fa8c4423b8f4b3db73f9ac6` (commit time 2026-10-19 20:46:26);
  - the nine `.py` files (`controls.py`, `mechanism.py`, `rg_pinned.py`, `run_audit.py`, `samples.py`, `tsumego_audit.py`, `tests/test_controls_and_run.py`, `tests/test_tsumego_audit.py`, `verify/verify_independent.py`) at the freeze commit;
  - `dev-out/summary.json`, the development summary.
- **Step it governs:** the confirmatory run, started 2026-10-19 20:46:44 (self-reported).
- **Checks:** all nine `.py` files match `FREEZE-HASHES.txt`. `dev-out/summary.json` matches the SHA-256 the protocol gives, `79001b85…287f`.
- **Not the current file:** the protocol was changed once more after the run (one line, its embargo date). This entry holds the frozen version.
- **Class:** (iii).

### E5(a) supplementary search

- **File:** `research/opsbench/survey-e5a-supplement/ADDENDUM.md`.
- **Frozen commit:** `d62507b5aa9cc81476449cb514430455545a538b`, commit time 2026-10-09 17:37:28.
- **Step it governs:** the supplementary search, run later that day, and its seeded sample. The file's SHA-256 is the seed.
- **Check:** its SHA-256 equals the seed recorded by the sampling run, `4d5cd246…cdcdc`.
- **Class:** (iii).

### LLM-SRBench term check

- **File:** `research/opsbench/external/llm-srbench/CONTRACT-PREP-2026-10-12.md`.
- **Frozen commit:** `47365c82c3cb1dae0d442c90d300e82a5fa44cba`, commit time 2026-10-12 20:29:47. It holds the pre-registration with the owner's decisions; it was merged on 2026-10-13 at 00:28.
- **Step it governs:** the term check, dated 2026-10-13 (date only).
- **Not the current file:** after the run, the file gained a link to the results and a note on two added packages. This entry holds the version from before the run.
- **Class:** (iii).

### CaLM Lite over-flag check

- **Files** under `research/opsbench/external/calm-lite/`:
  - `PREREG-2026-10-13.md`, with amendment 1 (commit `baa2eb4`, 2026-10-13 20:26:21);
  - `FREEZE-HASHES.txt` and the six files of `gsearch/` at `84d096a10a0beb55ad1bb8727f762cb32695c057` (commit time 2026-10-13 21:02:43). The code commit `062d7d3`, which the results name, holds the same six files.
- **Step it governs:** the run on the yes/no items. Its start was not logged. Its results were committed at 21:12:18.
- **Check:** all six `.py` files match `FREEZE-HASHES.txt`.
- **Class:** (iii).

### Documented-only study

- **Files** under `research/opsbench/pilots/`:
  - `LABELLER-DOCONLY-PREDICTIONS-2026-10-15.md` at `f00a9e1f7d64b65488936325850bdca16557cd6e`. The predictions were frozen at `c9cb216` (commit time 2026-10-15 14:16:09). Dated addenda 1 to 10 follow them, the last at `f00a9e1` (2026-10-17 04:20:58);
  - `doconly/OWNER-DECISIONS.md` at `c9cb216`, the decisions the predictions file adopts;
  - the scorer, its cells file and its scoring notes for each stage:
    - DA: `doconly/score_doconly.py`, `cells-DA.json`, `SCORING-NOTES-DA.md` at `224be69` (2026-10-15 14:58:00);
    - DB: `score_doconly_db.py`, `cells-DB.json`, `SCORING-NOTES-DB.md` at `e5dface` (2026-10-15 23:23:30);
    - DC: `score_doconly_dc.py`, `cells-DC.json`, `SCORING-NOTES-DC.md` at `7cc4252` (2026-10-16 03:51:46);
    - DD: `score_doconly_dd.py`, `cells-DD.json`, `SCORING-NOTES-DD.md` at `e7a4cdf` (2026-10-16 15:07:28).
- **Steps it governs** (self-reported starts):
  - smoke runs from 2026-10-15 14:37:45;
  - stage DA from 15:24;
  - stage DB from 2026-10-16 00:51:59;
  - stage DC from 03:52:30;
  - stage DD from 15:08:02.
- **A step still ahead:** addenda 9 and 10 fix a "cited-range" reading, planned for December 2026 and not yet run.
- **Labeller code:** benchmark commits `78c3015` (stage DA) and `22fcdd1` (stages DB to DD), in the benchmark manifest.
- **Checks:** the four scorers and four cells files match the SHA-256 values that the addenda and results notes give (`9e971065…`, `87ae58b3…`, `6816157c…`, `c4d85341…`, `bac29b48…`, `f95a0bfe…`, `6c0f60ed…`, `21a3b1ce…`).
- **Class:** (iii).

### Labeller sub-minimum study

- **Files** under `research/opsbench/pilots/`:
  - `LABELLER-SUBMIN-PREDICTIONS-2026-10-13.md` at `74ccaa3ee526e8dc9bcf3fd56318510c2538e706`. The predictions were frozen at `e1c1ff2` (commit time 2026-10-14 04:13:41). Addenda 1 to 3 followed at `2c60de2` (17:48:32), and addenda 4 and 5 at `74ccaa3` (2026-10-15 00:38:09);
  - `LABELLER-SUBMIN-DESIGN-2026-10-13.md`, design v3, frozen with the predictions at `e1c1ff2`;
  - `submin/score_submin.py` at `f2f6da5`, its stage-C version;
  - `submin/cells-stageA.json`, `SCORING-NOTES-stageA.md` and `build_cells_stageA.py` at `0cb0606` (2026-10-14 14:12:29);
  - the same three files for stage B at `0c90d06` (16:57:25);
  - the same three for stage C at `f2f6da5` (2026-10-15 00:38:09).
- **Steps it governs** (self-reported):
  - stage A on 2026-10-14, with its D1 record written at 15:21;
  - stage B, first run 17:49;
  - stage C, first run 2026-10-15 00:38:47.
- **Labeller code:** benchmark commits `919df2d` (stage A), `0b7d023` (stage B) and `348f536` (stage C), in the benchmark manifest.
- **Class:** (iii).

### AV-min calibration (A8): rules and predictions

- **Files** under `research/opsbench/pilots/`:
  - `PREDICTIONS-AVMIN-H3B-CALIBRATION-2026-10-17.md` at `38d00c0c872c9e53d499fb9b236eb85cf653b000`. It was first pushed at `b456c85` (commit time 2026-10-18 16:00:20). `38d00c0` (23:14:33) adds the dated note written before the run, section 2.6;
  - under `predictions-avmin-h3b-calibration-2026-10-17/`, its two scripts (`classify_rejects.py`, `precondition_read.py`) and its `basis/` folder: two scripts and seven output files. All were pushed at `b456c85` and are unchanged at `38d00c0`.
- **Steps it governs** (self-reported):
  - the predictions are not revised from the A6b rerun of 2026-10-18 (from about 17:01);
  - the A8 calibration run, started 2026-10-18 23:14:42;
  - the precondition reading that follows it.
- **AV-min code:** benchmark commit `46a5e82`, which the section 2.6 note names, in the benchmark manifest.
- **Checks:**
  - The file's SHA-256 is `c516f34f…bb5f`. A correction note appended after the run gives that value as the file's hash before the note. The current file's first 358,751 bytes hash to the same value.
  - All eleven files in the folder match the SHA-256 values that the predictions file records. For ten of them the values are in its "Files" section; the value for `basis/calib_bykind.out.txt` is on its line 1991 (`fdfa40b9…26fbf4c5`).
- **Class:** (iii).

### Over-flag criteria for an outside control

- **File:** `research/opsbench/external/OVERFLAG-CRITERIA-2026-10-12.md`.
- **Frozen commit:** research `bc242e9`, commit time 2026-10-12 18:28:30.
- **What it does:** it fixes the criteria for choosing an outside control benchmark before any search for candidates.
- **Step it governs:** the search for candidates on 2026-10-13. Its results file comes from commit `fc54248` (2026-10-13 18:55:11) and is not part of this entry, because it was written after the step.
- **Class:** (iii). The provenance audit's list missed this file, and the check of 2026-10-22 added it.

### The labeller frozen for H3b

- **File:** `research/opsbench/paper/h3b/LABELLER-H3B-FROZEN.md`.
- **Frozen commit:** `6a2a6be595e3aa6d40296202782fc5a26e5104a7`, commit time 2026-10-18 03:18:30.
- **Step it governs:** the labeller is fixed before any A8 calibration output is opened. A8 started 2026-10-18 23:14:42 (self-reported).
- **Code:** benchmark commit `32e330c`, package `d014493748e7`, in the benchmark manifest. The five files there match the SHA-256 values this record gives.
- **Class:** (iii).

### H1 mechanism check, part 2 (P9)

- **Files** under `research/opsbench/headtohead/`: `FREEZE-H1-p9.sha256`, `MECH-H1-P9.md` and `mech-p9/run_p9.py`.
- **Frozen commit:** `1fe71e660b8a549525fbcd640074615abaffac4e`, commit time 2026-10-07 03:40:10.
- **Step it governs:** the P9 run, started 2026-10-07 03:40:23 (local log).
- **Check:** from `research/opsbench/headtohead/`, the first two lines of `FREEZE-H1-p9.sha256` check with `sha256sum -c`. Its third line names a copied simulator file kept outside git, in the run's data folder. On 2026-10-22 that file still matched, but it is not part of this entry.
- **Class:** (iii).

## Files frozen in more than one version

`research/` holds one version per path: the last one frozen before a step. Most earlier versions can be rebuilt from it exactly:

| File | Earlier version | SHA-256 of the earlier version | How to rebuild it |
|---|---|---|---|
| documented-only predictions | `c9cb216` (the freeze) | `924337da…299b` | the first 22,626 bytes, then the line `(none yet)` |
| documented-only predictions | addenda 1 to 9 (`167bc43` to `5d999ca`) | | each is a byte prefix of the file here |
| sub-minimum predictions | `e1c1ff2` (the freeze) | `d8bc91e5…789a` | the first 36,940 bytes, then the line `None. Each addendum is dated, sits here below the cells, and changes no cell.` |
| sub-minimum predictions | `2c60de2` | `c2ebd955…9ae5` | the first 40,377 bytes |
| AV-min predictions | `b456c85` | `a1575e01…e878` | the file without its line 4 and lines 641 to 672 (section 2.6) |

Two earlier versions of the sub-minimum scorer cannot be rebuilt this way, and are not in this entry. The stage-A version (`0cb0606`) has SHA-256 `d0b5c65c…45b9`; the stage-B version (`0c90d06`) has `0d789e7a…e069`.

## The benchmark manifest

| Section (benchmark commit) | Commit time | What it is | Named by | Files |
|---|---|---|---|---|
| `919df2d6d972615e7a634c926f78b76c9fabb1ef` | 2026-10-14 13:14:34 | labeller package `f5a2467563af` | sub-minimum stage A results | 4 |
| `0b7d023d41a21d98905de4898f14ea055b4f52de` | 2026-10-14 17:47:16 | labeller package `d953005f0402` | sub-minimum addendum 3 | 4 |
| `348f53667827a5b84a4937f56fff567a8514c337` | 2026-10-15 00:37:00 | labeller package `6b2c7550f0aa` | sub-minimum addendum 5 | 4 |
| `78c3015cb229d39916961dfe5bcd0d39847ab641` | 2026-10-15 15:21:00 | labeller package `16d354a4f326` | documented-only addendum 2 | 5 |
| `22fcdd110b05286ad508f3d3133cda621a469fb4` | 2026-10-16 00:49:49 | labeller package `e42b29f80a85` | documented-only addenda 6 to 8 | 5 |
| `32e330cdcebc51a16200cbc0351c05195fbd58cb` | 2026-10-17 11:32:24 | labeller package `d014493748e7` | the labeller frozen for H3b | 5 |
| `46a5e823059ed0756a20a97b8dfcf3aa588406d1` | 2026-10-18 14:27:12 | AV-min's frozen commit | the A8 note (section 2.6) | 122 |

- **A labeller package** is the files `research/labeller.py`, `labeller_allowlist.json`, `labeller_families.json` and `labeller_submin.json`, plus `labeller_documented.json` where it exists. A package is named by the first 12 hex digits of its `labeller.py` SHA-256. All six names match, and so do the full or partial SHA-256 values that the records give.
- **AV-min's section** holds:
  - every file of `agentview/`, `opsim/`, `generators/` and `validation/`;
  - the five `research/avmin_*.py` tools;
  - `tests/test_avmin.py` and `tests/test_avmin_diagnostics.py`;
  - `AVMIN.md`.

  The tree ids, object ids and SHA-256 values all match the values in H3b's AV-min record. So does the archive hash of its 63-file AV-min tree, `1a7f75d3…1e42`.
- **Not covered:** two kinds of file outside git. One is the `COMMIT` file each package folder holds. The other is the gate script that AV-min's record lists outside git.

## Not in this entry

- Pending studies: H3b and its prediction cells. Also the H3a run's own records.
- Run outputs and results notes, which were written after their steps. This includes A8's list of applicable diagnostics. That list was committed before the diagnostics ran, but it holds per-draw records.
- Working notes, reviews, scouting notes, and drafts written for outside readers.
- The documented-only design, `DOCONLY-DESIGN-2026-10-15.md`. The predictions file adopts its section 7 defaults. It is held back for review before release.

## Release

- **Release depends on the owner's decision.** Hashing a file here does not commit to releasing it. Before this repository is released, the owner decides file by file which listed files are released byte for byte.
- **What happens to a withheld file.** Its manifest line stays, but no one can check it. The release lists each withheld file and gives the reason.
- **Under review on 2026-10-22:**
  - the documented-only predictions file;
  - the tsumego protocol, because it holds one item-level fact. Its release would come after 2026-11-10.

**Pending, 2026-10-22.** The documented-only predictions file (`research/opsbench/pilots/LABELLER-DOCONLY-PREDICTIONS-2026-10-15.md`, manifest line `e02ccc4e…`) is not in this repository yet. It will be added before release. Until it is added, `sha256sum -c` reports that one file as missing. The tsumego protocol is in, and is released with the repository, which goes public after 2026-11-10.
