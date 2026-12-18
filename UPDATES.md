# Updates to the release

The release is the tag `v1` (commit `918206d`). The public log of `raimondasl/worldparts` records it, in its entry of 2026-12-01. `RELEASE-MANIFEST.sha256` lists the SHA-256 of every file of that release, and no update changes a file it lists. Each later addition is listed here, newest first. Its entry gives the SHA-256 of the added file, or names a list with the SHA-256 of every added file.

## 2026-12-17: records behind Appendices C and D

The release of 1 December left out some of the files behind Appendices C and D of the paper, and `WITHHELD.md` did not name them. So `README.md` is wrong where it says that `WITHHELD.md` names every file we did not release. This update adds 84 files (11.7 MB) and a list of their hashes, all in the repository. The data archive does not change.

- `UPDATE-MANIFEST-2026-12-17.sha256` lists the SHA-256 of each of the 84 files. Its own SHA-256 is `3518c54d992baedee14a83b64073004c719a9e3c932483da944f9d2bfdfb6b8d`.
- `WITHHELD-2026-12-17.md` names the files behind Appendices B.5, C and D that stay out, with the reasons. Read it together with `WITHHELD.md`.

Table 1 names the main files. The others are logs and counts of the same studies.

*Table 1. What this update adds.*

| Study (place in the paper) | Files |
|---|---|
| **CaLM Lite,** a negative control (C.9) | The run on CaLM Lite's 500 questions: `data/external/calm/run/`. The results: `research/opsbench/external/calm-lite/RESULTS-2026-10-13-RELEASED-COPY.md`. For this control we wrote a new search program. We checked it against our frozen CLadder search on 832 questions of CLadder's main file. That check is in `data/external/calm/dev/xcheck-full.jsonl`. The frozen search's answers are in `research/opsbench/external/cladder/dev-summary.json` |
| **LLM-SRBench** (C.11) | In `research/opsbench/external/llm-srbench/`: the programs in `scripts/`, the counts in `aggregate-2026-10-13.json` and the results in `RESULTS-2026-10-13-RELEASED-COPY.md`. One program is new, `scripts/recounts.py`. It replaces scripts that were not kept (`WITHHELD-2026-12-17.md`, section 6). Its output is `recounts-2026-12-17.txt` |
| **CLadder, the final run** (C.5, C.6, C.8) | The three input files whose hashes are in `data/external/cladder-work/confirm/run-started.json`. Two are in `research/opsbench/external/cladder/`: `sealed-dedup-counts.json` and `dev-predictions.json`. The third is `data/external/cladder-work/mechanism/out/values.jsonl`. In `research/opsbench/external/cladder-confirm-run/`: the run's logs (`log-step...`), and the counts by kind of story with the scripts that made them (`explore_...`) |
| **CLadder, the key errors known before the run** (C.8, C.10) | In `research/opsbench/external/cladder/mechanism/`: `results.json` counts the wrong keys among the questions that CLadder's released tables can produce. It leaves out one question type, explaining away, on a graph without loops. The counts are in its part `model_level_label_flips`, by graph and question type. Added up, `n_flips` gives the 397 wrong keys, and `n_question_variants` the 77,520 questions. `MECHANISM-NOTES.md` explains why the keys are wrong. `requirements-frozen.txt` lists the packages for the check with CLadder's own code |
| **CLadder, how we built the method** on the main file (C.1, C.8) | In `research/opsbench/external/cladder/`: `CLADDER-DEV-2026-10-08-RELEASED-COPY.md` and `BUILD-NOTES-RELEASED-COPY.md`. `verify/VERIFY-NOTES.md` gives what the second program found. Its counts are in `verify/verify-summary.json` and `verify/out/` |
| **Go puzzles, the development puzzles** (D.2, D.4) | In `research/opsbench/external/reasoning-gym-tsumego/`: `DEV-RESULTS.md`, and five files in `dev-out/`. The release already held `dev-out/summary.json`. Two of the five, `items.jsonl` and `controls.jsonl`, were not kept in October. We made them again on 17 December with the frozen code. Their hashes are the ones that `summary.json` gives |

**How to read these files.**
- Three files are new, of 17 December 2026: `WITHHELD-2026-12-17.md`, `recounts.py` and `recounts-2026-12-17.txt`. Two more, `items.jsonl` and `controls.jsonl` of the Go puzzles, were made again on that day (Table 1). The others are working records of October 2026.
- We release the records of October byte for byte, except four. Their names end in `-RELEASED-COPY.md`. They leave out some passages, and "[Left out.]" marks each place. Where a record names the original, such as `BUILD-NOTES.md`, read the copy.
- Where a working record and the paper differ, the paper holds.
- Where a path starts with `D:/worldparts-data/`, read `data/` instead (`PATHS.md`). The file is there only if we released it.
- Earlier public records hold the hashes of only six of these files: the three input files in Table 1, and `items.jsonl`, `controls.jsonl` and `positive.json` of the Go puzzles. For every other file, the hash shows only that the file has not changed since this update.

**Words in these files.**
- An item is a question. The confirmatory run is the final run. An over-flag check is a negative control. The sealed files are CLadder's test files before we opened them.
- In the CLadder and CaLM Lite records, C1 means missing information, C2 a wrong key, and C3 a question that rounding decides.
- Classes A, B and C are three ways in which a task can be invalid. In class A, two answers fit the rules that the task states. In class B, the key or the numbers that the task prints break those rules. In class C, the task does not state the rules that would settle its answer.

**How to check the files.** Run this in bash, such as Git Bash on Windows, from the root of a clone. The data archive is not needed.

```
sha256sum -c --quiet UPDATE-MANIFEST-2026-12-17.sha256
```

It prints nothing if every file is right. Otherwise it names each file that fails.

**How to run the CLadder programs.** `run_confirm.py` refuses to run, and one of its tests fails, if the folder `research/opsbench/external/cladder/` holds a Python file that was not frozen. Two folders that we added after the run hold such files: `after-results-2026-11-28/` and `corr2cause-examination-2026-11-08/`. Move both out of your clone first. The programs also need their inputs at the local paths written in them (`PATHS.md`). With both done, 121 of the 122 tests passed on 17 December 2026. The other test takes about 18 minutes and runs only if you ask for it.

**The material of others.** The terms in `NOTICE` for CLadder (section 1) and Reasoning Gym (section 2) also hold for the new files of those studies.
- **CaLM Lite** is part of <https://github.com/OpenCausaLab/CaLM>. We used commit `1c1e93a80c3f9b3250bd79faf4dee8f8bc3479dd`, whose LICENSE file is the Apache License, Version 2.0. Our records hold each question's number, kind and key, the variable names of its graph, and our search's result. They also hold short passages copied from CaLM Lite's stored solutions. They do not hold the questions' text.
- **LLM-SRBench's** data set is on Hugging Face, at `nnheui/llm-srbench`. We used revision `4f22d48100d94125d3af1e7bd40897fcc7f9597d`. When we got it, in October 2026, Hugging Face gave it only to signed-in users who accepted its terms. The new files hold no answer formula of its problems. They do state one relation between two inputs of the material-science problems.

## 2026-12-01: the paper

- `paper/checking-the-key-is-not-enough-2026-12-01.pdf`, SHA-256 `a563010eac3b7e7ded08c3149f64d589666f1b8f976b420611ac7fd8ffaa8a61`. The paper "Checking the key is not enough: missing and false information in generated benchmarks", by Raimondas Lencevicius and André Artelt, in the version that names its authors, as it stood on 1 December 2026 (132 pages). It has not been peer reviewed. It is under the Creative Commons Attribution 4.0 International licence (CC BY 4.0).
