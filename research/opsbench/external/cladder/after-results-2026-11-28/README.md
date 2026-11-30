# Counts made after the results

The paper compares its results with public work that we found on 27 and 28 November 2026, after the study's results. For CLadder, this work is a bug report, an independent audit and a study that gives two CLadder questions as examples. For Corr2Cause, it is a corrected copy of its data on Hugging Face, and a corrected and extended version called Corr2Cause++. The paper marks each count or match made for these comparisons as made after the results. None of them is in the study's frozen outputs.

This folder holds the scripts that made those counts. They are copied byte for byte from the scratch folder where they ran on 28 November 2026. `SCRIPTS.json` gives each script's SHA-256 and each input's SHA-256. It also names the sentence of the paper that each script supports, as facts F1 to F9. This `README.md` and `SCRIPTS.json` are copies adapted for the release; the scripts are not.

*Table 1. The folders here and what their scripts do.*

| Folder | What its scripts do | Facts |
|---|---|---|
| `cross/` | Cross-check the audit's per-question file with our three lists of CLadder's main data file. `common.py` holds the loaders, and `run.ps1` ran each step at IDLE priority on one thread. | F1 to F5 |
| `cross-verify/` | Count the same facts again, with code written from scratch (`v03_main.py`, `v06_more.py`). | F1 to F5 |
| `related2/` and `scripts/` | Check the 69 questions of the tool cladder-inspect, and match the study's two example questions to main-file questions 23996 and 27383. | F6 and F7 |
| `c2c/` | Compare the corrected Corr2Cause test file with the pinned original (`s01_compare.py`, and `s05_bytes.py` for their bytes). Join the changed labels with our Corr2Cause examination of 8 November (`s02_join.py`). | F8 |
| `c2c-verify/` | Count F8 again, with code written from scratch (`v1_files.py`, `v2_frozen.py`, `v3_generator.py`). | F8 |
| `c2c-plus/` | Match the two examples of wrong labels that Corr2Cause++ prints to test rows 285 and 810 (`p02_examples.py`). | F9 |
| `inputs/` | The inputs of ours that the scripts read and that the release holds nowhere else. | |

## Before you run them

- **Paths.** The scripts name the local paths they ran with. `PATHS.md`, section 7, at the root of this release, maps each one to a release path. For a file that this release does not hold, it names the source instead. Change the paths before you run a script.
- **Inputs of others.** Some inputs are data or text of others, and this release does not hold them. They are CLadder's main data file and released tables, the audit's per-question file, Corr2Cause's files, and the corrected Corr2Cause test file. They also include two file listings of Hugging Face datasets and the text of the Corr2Cause++ paper. Get each from its source, and check its SHA-256 against `SCRIPTS.json`. The scripts read these files only as data.
- **Inputs of ours.** `inputs/` holds our three lists of questions of CLadder's main data file and their summary, in `inputs/cladder-checks/lists/`. It also holds our exact engine for CLadder's questions, `inputs/cladder-checks/checker/exact.py`, and `inputs/dev-predictions.json`, the 109 main-file questions without a recovered direction. Our run on CLadder's main data file is `data/external/cladder-work/dev/items.jsonl` (archive). The Corr2Cause scripts also read files of the study, in `research/opsbench/external/cladder/` and `data/external/cladder-work/confirm/controls/corr2cause/` (archive).
- **Python.** Plain Python 3.12, run with `-I -B -X utf8`. `cross/s03_engine.py`, `s04_rules.py` and `s06_cl_und.py` import `exact.py`, and they need the benchmark's Python environment, which `opsbench/uv.lock` gives.
