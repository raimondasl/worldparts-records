# CLadder confirmatory run: steps 2 to 5

**What this is.** The exact commands for steps 2 to 5 of `PROTOCOL-draft.md`, section 10, with the CPU each takes. Step 1 (write and test the confirmatory script before unsealing) is this commit's pull request.

**Where things are.**
- This folder: `C:\Users\raimo\world-model\reports\opsbench\external\cladder` (the research repo, on `main` after the merge).
- The sealed files: `D:\worldparts-data\external\cladder\confirm-sealed\`. Only step 3 and step 4 open them, and step 5 reads them again to re-check the witnesses.
- Every output: `D:\worldparts-data\external\cladder-work\confirm\`.

**Rules for every step.**
- Run one step at a time. Never run two of these processes at once.
- Use one BLAS thread, and idle priority if you can.
- The commands below are for Git Bash. Set these once per shell:

```
cd /c/Users/raimo/world-model/reports/opsbench/external/cladder
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
PY=/d/worldparts-data/h1/mech/src/.venv/Scripts/python.exe
LIB=/d/worldparts-data/external/cladder-pomegranate/.venv/Scripts/python.exe
C=D:/worldparts-data/external/cladder-work/confirm
```

- **If a step's check fails, stop.** Do not go on to the next step. Any change after the sealed files are opened is a deviation (section 10, step 6).

**CPU times** are estimates for this PC, scaled from development runs of the same code (one process):
- the confirmatory pipeline took 18 minutes on the 6,843 development items whose direction it recovers, and wrote 12,584 witness files;
- the sealed files hold about 9,850 units, so expect about 1.4 times as much.

## Before you merge: choices the protocol does not fix

Merging freezes these choices. Each one is a deviation from the protocol, or a detail the protocol leaves open. To change one, ask for it before you merge.

1. **The mapping, and its effect on the development numbers.**
   - The protocol (section 4, step 1; section 5) maps a row to every released model with the same story and graph whose generator-faithful rendering prints its percentages. The code does exactly that.
   - The development run (`data.map_item`) also required the model's story text to start the prompt, and it broke ties with the key. The sealed prompts lack the question, so the tie-break cannot run. The story-text check is left out, because the protocol's wording leaves it out.
   - In development, the protocol's mapping adds candidates to 4,451 of the 6,952 numeric items.
     - For 4,401 of them, the added model has the same tables: the same hidden model told with another story wording.
     - For 50, the tables differ. An item counts only if all its candidates agree.
   - The whole development file, run through this pipeline with its question removed, gives exactly the direction-recovered predictions of `dev-predictions.json`:
     - robust C1: 62 of 459 (ETT 29 of 158, NDE 16 of 153, NIE 17 of 148);
     - C2: 35 flips and 9 impossible keys among 6,843;
     - C3 under both readings: 274.
   - Every candidate record that the development run also computed (6,875) is identical. The independent verifier accepts all 12,584 witness files the pipeline wrote. The pinned library accepts all 6,390 generator-faithful witnesses, and all 2,394 exact-reading witnesses on pairs that the reading does not change.
2. **The representative row and the search seeds.** A unit that appears in several rows is analysed once, on its first row: files in the order anticommonsense, commonsense, easy, hard, noncommonsense, then row order. Its searches are seeded from that row's file and id, as development seeded them from the item id.
3. **"Seen numbers"** (section 4): the same graph, question type, printed percentages and direction, and the same support as a development item. The support is the builder and spec of every candidate model.
4. **C3 with any-value support** (section 7, "reported next to every outcome") was never computed in development, so it has no development number.
5. **Labels** are lower-cased. A row whose label is not "yes" or "no" is counted as not checkable, not guessed.
6. **Errors do not stop the run.** A row or unit that raises an error is recorded and counted as not checkable, because the run happens once.
7. **Reasoning Gym: a descriptive measurement, not a control** (owner decision 7, 2026-10-12; PROTOCOL section 8).
   - **Items.** The protocol pins the repository, not the items. The code uses Reasoning Gym's own published evaluation sets at that commit: "easy" and "hard", seed 45, 50 items each. They have not been run; their result stays unknown until the freeze.
   - **Its certificates illustrate underspecification** (`paper/VALIDITY-FRAMEWORK.md`, class C). A certificate is a sequence that another rule of the generator's own grammar also prints, with a different next term. The task declares no rule space, so such an item is underspecified relative to that grammar, not a proven defect.
     - On a development seed (2024, 50 items per configuration) the code finds 5 and 1 such items.
     - They are counted and reported, never a control failure; `decision_inputs` lists them under `descriptive_external`.
   - **Its own check** (`passed`) is only that every official answer is explained by its own rule. If not, the code is wrong.
   - **No severity number.** The per-item posteriors in `items.jsonl` use the generator's hidden rule probabilities; they are kept as a record and never summarised or thresholded.
8. **The Corr2Cause control.**
   - It runs on `test.csv`. It was developed on `dev.csv` only.
   - The hypothesis templates are read as follows:
     - "directly causes" is an edge;
     - "a cause, but not a direct one" is an ancestor that is not a parent;
     - "causes something else which causes" is a directed path through at least one other variable;
     - a "collider (common effect)" is a common child;
     - a "confounder (common cause)" is a common parent.
   - With this reading, the label recomputed from the premise equals the dataset's label on 1,039 of the 1,076 `dev.csv` items. This reading reproduces the most labels of those tried.
   - No reading tried reproduces the other 37. For each of them, no graph that prints the premise gets the dataset's label under the rule.
   - This is reported as a description only. It is not part of the criterion. It could be a misreading of the templates or label noise in Corr2Cause, so it needs a look before anyone cites it.
   - A certificate is impossible by construction: an answer depends only on what the premise shows. So this control can only catch a fault in the code.
9. **`--unseal`** must be given to open the sealed files. This guards against an accidental run.

## Step 2: the freeze

**What freezes the code.** The pull request's last commit adds `FREEZE-HASHES.txt` and nothing else. The file lists the git object id of every `.py` file in this folder (including `verify/`, `mechanism/scripts/` and `tests/`). It was computed from the commit just before it, with the protocol's command, run in this folder:

```
git ls-tree -r <that commit> . | grep '\.py$' > FREEZE-HASHES.txt
```

**Your merge of the pull request is the freeze.**
- A git object id is a hash of the file's bytes, and nothing else.
- Merging does not change any file's bytes. That holds for a merge commit, a squash or a rebase.
- So every id in `FREEZE-HASHES.txt` is still right after the merge.
- `FREEZE-HASHES.txt` is not a `.py` file, so adding it changed no id.
- The repository's `.gitattributes` (`* -text`) turns line-ending conversion off. A checkout therefore writes the same bytes, and the ids stay the same on any machine.

**Check it after the merge** (seconds):

```
git pull                                   # on main
$PY run_confirm.py --check-freeze          # prints: freeze: OK (N .py files match FREEZE-HASHES.txt)
git ls-tree -r HEAD . | grep '\.py$' | diff - FREEZE-HASHES.txt && echo SAME
```

- Write down the merge commit's hash. It is the frozen commit for H3a.
- **After this, do not edit any `.py` file in this folder.** That includes the tests and `verify/`. `run_confirm.py` refuses to run if any `.py` file differs from `FREEZE-HASHES.txt`, or if one is added or removed.
- `--check-freeze` opens no data file.

## Step 3: re-run the count-only deduplication, unchanged

`sealed_dedup.py` is the script that produced section 4's counts. Run it again, unchanged, into a new file, then compare. It was not timed here; expect a few minutes.

```
mkdir -p /d/worldparts-data/external/cladder-work/confirm-step3
$PY sealed_dedup.py --out D:/worldparts-data/external/cladder-work/confirm-step3/sealed-dedup-counts-rerun.json
$PY -c "import json; a = json.load(open('sealed-dedup-counts.json')); b = json.load(open('D:/worldparts-data/external/cladder-work/confirm-step3/sealed-dedup-counts-rerun.json')); print('EQUAL' if a == b else 'DIFFERENT')"
```

- **Expected:** `EQUAL`. Its block `v1.5_test_files_union_numeric` holds the section-4 counts: 9,850 new combinations, all mapped; ETT on confounding 229; NDE on arrowhead 323; NIE on arrowhead 313; ATE on IV 285; marginal on graphs with loops 1,559.
- The script prints counts only.
- **If it says `DIFFERENT`, stop.**

## Step 4: the confirmatory run (once)

```
$PY run_confirm.py --unseal --progress
```

**What it does.**
- It checks the freeze first, as in step 2.
- It refuses to run if `$C/run-started.json` exists. A run is done once.
- It checks the hashes of the development inputs and of `SHA256SUMS` before it writes `run-started.json`. If one differs, it stops without opening any sealed file. The run has then not started: fix the input and run the same command again, with no reason.
- It records the sha256 of `sealed-dedup-counts.json`, `dev-predictions.json` and the mechanism job's `values.jsonl` in `run-started.json`. These inputs feed the decision rules but are not `.py` files, so `FREEZE-HASHES.txt` does not cover them.
- It reads each of the five sealed files once. It hashes the bytes against section 2 before it parses them.
- Then it deduplicates, maps, recovers the direction, groups the rows into units, analyses every unit, and runs both external runs: the Corr2Cause negative control and the Reasoning Gym descriptive measurement.
- It writes everything to `$C`.

**CPU:** about 30 to 35 minutes, one process.
- The CLadder units take about 25 to 30 minutes.
- The Reasoning Gym measurement takes about 4 minutes: about 2.5 minutes to enumerate the grammar once, then about 1.2 minutes for the 100 items.
- The Corr2Cause control and the in-process positive control take under a minute together.

**What to read first:** `$C/outcomes.json`.
- `decision_inputs` holds the inputs of the decision rules in sections 4 and 9:
  - which form each outcome is reported in;
  - CLadder null, mixed result and out of line;
  - the control failure of the one external negative control, Corr2Cause (`control_failure`), and each external run's own overall check (`control_own_checks_passed`; for example, Corr2Cause items it could not parse);
  - Reasoning Gym's certificate count (`descriptive_external`), reported as an illustration of underspecification (class C), not a control failure (owner decision 7);
  - the C2 pipeline check;
  - the two internal negative controls and the positive control;
  - whether the deduplication counts equal section 4;
  - analysis errors.
- `outcomes` holds every outcome of section 7. The table at the end of this file says where each one is.
- None of these inputs stops the run. If `dedup_counts_equal_section_4`, a negative control or the positive control is false, or `analysis_errors` is not 0, report it with the outcomes (section 10, step 6). Any fix and new run after that is a deviation. Step 3 is the deduplication gate.

**If the run stops part-way** (for example, a power cut): run it again with a reason:

```
$PY run_confirm.py --unseal --progress --rerun-reason "power cut at 14:05; first run did not finish"
```

The reason and the first start are recorded in `summary.json` as a deviation. Report it.

## Step 5: tests, the independent verifier, the library re-check

Run these one at a time, in this order.

**5a. pytest on the frozen code** (about 10 minutes; before the run, the suite takes under 3):

```
$PY -m pytest tests -q -p no:cacheprovider --basetemp D:/worldparts-data/tmp-cladder-pytest
```

- Every test must pass.
- `tests/test_identification.py` is the internal positive control (section 8). If it fails, no C1 count is reported. `run_confirm.py` also ran it in-process: `internal_positive_control` in `outcomes.json`.
- Now that the run has happened, `tests/test_confirm.py::test_confirmatory_witnesses_reverify` re-checks every confirmatory witness from its file and its sealed row. It re-reads the sealed files.
- `--basetemp` keeps pytest's temporary files on D:. Delete that folder afterwards.

**5b. The independent verifier** (about 5 minutes; 12,584 development files took 3.3 minutes):

```
cd verify
$PY check_all_witnesses.py --confirm $C
cd ..
```

- This is the verifier's own code. It imports none of the checker's modules.
- For every witness file, it re-reads the item's row from the sealed file and re-derives the printed numbers, the released models and the question's direction. Then it judges the witness model.
- **Expected:** `"all_accepted": true`. It writes `$C/verify-all-witnesses.json`.
- `all_accepted` also needs at least one witness file, and `files` equal to `expected_files` (the `witness_files` count in `$C/summary.json`). So a wrong or incomplete folder cannot pass.

**5c. The library re-check** (section 6, step 4; required by owner decision 6). It runs in the pinned environment, with the CLadder repository as the working folder. Expect about 7 minutes: the 11,326 development files took about 5.

```
cd /d/worldparts-data/external/cladder-repo
$LIB "C:/Users/raimo/world-model/reports/opsbench/external/cladder/mechanism/scripts/12_witnesses_lib.py" gen $C/witnesses/gen $C/library/12_witnesses_lib_gen.jsonl
$LIB "C:/Users/raimo/world-model/reports/opsbench/external/cladder/mechanism/scripts/12_witnesses_lib.py" exact $C/witnesses $C/library/12_witnesses_lib_exact.jsonl
cd /c/Users/raimo/world-model/reports/opsbench/external/cladder
$PY lib_prompt_check.py --confirm $C
```

- **Expected:** `passed: True`. It needs at least one witness file, so an empty or wrong folder cannot pass.
- This means CLadder's own code, with pomegranate 0.14.8, prints the item's numbers and gives the stated answer for every generator-faithful witness. The same must hold for every exact-reading witness of a (type, graph) pair that the reading does not change.
- Every witness file must have been run.
- It writes `$C/library/library-check.json`.
- A witness that any of 5a, 5b or 5c rejects does not count (section 6). Recount without it, and report it.

## Where each outcome is

All keys are in `$C/outcomes.json`, under `outcomes` unless another place is named.

| Protocol (section 7 or 8) | Key |
|---|---|
| Primary: robust C1, own settings, by type and graph, with distinct tables | `primary_robust_c1`: `robust_c1_units`, `distinct_tables`, `by_type_and_graph`, `certificates` |
| Prevalence or certificates (section 4) | `primary_robust_c1.report_form`, `eligible_units`, `share_among_eligible_units` (prevalence only) |
| Without "seen numbers" | `primary_robust_c1.without_seen_numbers` |
| ETT by story type | `primary_robust_c1.ett_confounding_by_story_type` |
| Each reading alone, and any-value support | `primary_robust_c1.c1_by_reading_definition_and_support`, `any_value_support` |
| CLadder's worked formula on the C1 items | `primary_robust_c1.worked_formula_on_printed_numbers`; for every exact-reading C1 item, `c1_worked_formula_agreement` in `summary.json`, under `development_style_summary` |
| C2 flips and impossible keys, with "not checkable" | `descriptive_c2`: `flips`, `impossible_keys`, `not_checkable` |
| C2 at the cuts 0, 0.001, 0.0025, 0.005, 0.01 | `descriptive_c2.flips_by_cut` |
| C2 against the mechanism job's labels (section 9) | `descriptive_c2.pipeline_check_against_mechanism_values` |
| C3 under both readings, each reading, any-value support | `secondary_c3` under `own-spec` and `box` |
| Internal negative controls | `internal_negative_controls` |
| Internal positive control | `internal_positive_control` (top level) |
| External runs (the Corr2Cause control; the Reasoning Gym measurement, not a control since decision 7) | `external_controls` (top level). Full outputs are in `$C/controls/` |
| Decision-rule inputs | `decision_inputs` (top level) |
| Distinct hidden tables next to every item count | a `distinct_tables` key next to each count; where a count is a plain number, a key of the same name ending in `_distinct_tables` |

**Item-level outputs stay private until the embargo ends** (2026-11-10; `DISCLOSURE-LOG.md`). That covers `units.jsonl`, `rows.jsonl`, the witness files, and the certificate lists.
