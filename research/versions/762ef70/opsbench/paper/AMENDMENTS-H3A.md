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

---

**2026-10-22, amendment 2: the E3 manifest writer, the replacement draws' jobs, and the start of the full gate** (owner's approval of 2026-10-22, "H3a amendment 2"; `PREREG-H3B.md` OWNER-27, OWNER-29, OWNER-33 and TODO-7). Drafted on 2026-10-22, before the H3b freeze and before unsealing, and revised the same day to the run operator's review ("Checked against H3a", at the end). It holds the rules. It is merged on Fri 2026-10-23, before any run it governs. The values that only H3b's walk can give come in a separately dated addendum on Sat 2026-10-24 (item 2.9), merged before the H3b freeze and before any run that uses them.

- **Why.** On 2026-10-22 the run operator set two conditions:
  - any new program that opens the closed folders of H3a 7.1, or runs on census k 1000-4999, needs a dated amendment with its command line before the operator runs it;
  - the replacement draws run only from a jobs file that a dated amendment fixes, committed and pushed before they run.

  Item 1 meets the first, item 2 the second. Item 3 sets when the full gate starts. Item 4 adds the new files to H3a's reading rules.
- **What it changes.** Each change is stated where it applies:
  - an exception to brief section 1 rules 4 and 7, for the writer's command lines only (1.2);
  - two more jobs files that brief rule 7 admits, `SCOPE-JOBS-01.json` and `SCOPE-JOBS-02.json` (2.5), and the replacement jobs file once the addendum fixes its SHA-256 (2.7, 2.9);
  - a reading of H3a 3.3.5 that admits the replacement k through `SUBSAMPLE-EXT.json` (2.7);
  - H3a 7.2 extended to the replacement jobs' outputs in the sealed folder after unsealing, and brief rule 9 and H3a 10.3 extended to the end of those jobs (2.8);
  - the trigger of brief step 23.3, which starts the full gate (3);
  - new files in H3a 7.3.2's list files and 7.6.3's skip set (4).

  The replacement draws are H3a's own post-H3b runs (H3a 6.5.8), made by H3a's own code. The writer only copies draws that H3a's census X runs made.
- **Variables.** The command lines use these variables:
  - `H=C:/Users/raimo/world-model/_work/h3a-run/opsbench/paper/h3a`, the brief's `H`: H3a's list files and scripts in the run worktree;
  - `PY`, the brief's script interpreter (the llm-srbench-env Python, with -I), and `SCR`, the brief's scratch folder, both as the brief defines them;
  - `RPY=D:/worldparts-data/mutation/venv-branch/Scripts/python.exe`, the interpreter of H3a's runner and of the writer, under its own name so that the brief's `PY` keeps its meaning;
  - `E3M=C:/Users/raimo/world-model/_work/opsbench-e3m`, the writer's checkout (1.1).

  Unmarked lines are Bash, run in the brief's Git Bash. PowerShell lines are marked. In names and lines, `<version>` is 6613304 (HEAD) or 0bc65c2. `<I>` and `<II>` are defined in 2.5 and `<SCR>` in 2.7. In 2.7, `<python>`, `<KLISTS-H3A.json>` and `<SUBSAMPLE-EXT.json>` stand for the interpreter and the two files' paths as H3a's jobs builder writes them, and `<k>`, `<those k>` and `<its SHA-256>` for the values it fills in.

**1. The E3 manifest writer** (`research/e3_manifest.py`, opsbench PR #31, merged as 1bb1760; `PREREG-H3B.md` 7.1, items 4-6).

- **1.1 The code and its checkout.**
  - **The commit.** The writer is `research/e3_manifest.py` at opsbench commit `1bb176001bf9e60e5f2db71d75df3e01bd68b77b`, the merge of PR #31 into master on 2026-10-22. That merge has the same tree as PR #31's head, `53769644ffea4b1a3f48784d0c5d5530452ee7ed` (tree `c1bcb58c4636346c6de22f67b731fd688a4240c9` at both; `git diff --stat 5376964 1bb1760` prints nothing), so every file is byte-identical at those two commits (checked on 2026-10-22, after `git fetch`). The run operator's review checked the writer at 5376964, so it checked these bytes. 1bb1760 is already in opsbench master, so this amendment waits on no opsbench change.
  - **The six files.** The SHA-256 of `git -c core.autocrlf=false show 1bb1760:research/e3_manifest.py` is `73623c048b5dc4523b94a468d64ffb053da9119dd80df4a6650562bf2b5bd85f` (34,859 bytes). In a real run the writer refuses (exit 3) unless it, and the five more files that it loads, equal the checkout's commit. At 1bb1760 those five are unchanged from opsbench master e416f1a, 1bb1760's first parent:
    - `research/h3b_stage1.py` `a3c10f22a3161d9e97b8318437ec1ea9aa066e9a302d6edb395ce88eb8a0771f`;
    - `research/e4_scope.py` `ce67a5d5cf7209b58691492e0e95eecebb3a597fbe33351a51fd5e2ab4d2160c`;
    - `research/reported_k.py` `5cce062b3368f482ee2078be82312054b744e054544bc2fb6d8b557526bd0ba2`;
    - `research/e2_census.py` `ed00c8283c2416006b63bddb5a1d483ed09f220256dba9e7021e791b16376b75`;
    - `research/e2_reported.py` `47fce11451995ba424b6a677ab825debb77bbf4e6eb25be443221b188d82c8de`.
  - **Its history.** 5376964 is the second commit on PR #31's branch, `claude/h3b-e3-manifest`. From the first, 1c485e4, it changes only the writer and its tests: the writer reads `timing.jsonl` as text and parses only its "no clean draw" lines (1.4), and its docstring says exactly what it parses. The docstring's command line, on which 1.3 builds, is the same at both commits.
  - **What the docstring at 1bb1760 leaves out.** This amendment states it, and where the two differ, this amendment's text governs:
    - its command line shows one `--census-run` at each version; the first run gives the ten folders of 1.3, five at each version;
    - it says the writer "runs nothing". That means no draw, census or gate: the writer does start git, read-only (1.2);
    - it does not say that a census run that holds no wanted k is read and listed, not refused (1.3); that the kept types are fixed in the code (2.1); that it prints a count of pairs with no clean draw (1.6); that a 0bc65c2 draw of another archetype stops it (1.5); or what a stop in the write phase leaves (1.8).
  - **The checkout** is a dedicated detached worktree, `$E3M`. The run operator makes it:

    ```
    git -C C:/Users/raimo/world-model/worldparts-opsbench fetch
    git -C C:/Users/raimo/world-model/worldparts-opsbench worktree add --detach $E3M 1bb176001bf9e60e5f2db71d75df3e01bd68b77b
    ```

    It is not H3a's frozen worktree (brief rule 8), and nothing else uses it. Opsbench's `.gitattributes` gives LF files in every checkout, so the hashes above hold whatever `core.autocrlf` is.
  - **The pre-run checks.** Before each run of the writer (the `--help` line below, 1.3 and 1.7), the operator runs these checks and logs them. If one fails, nothing runs and the owner is told.

    ```
    git -C $E3M rev-parse HEAD                  # prints 1bb176001bf9e60e5f2db71d75df3e01bd68b77b
    git -C $E3M status --porcelain --ignored    # prints nothing
    cd $E3M && sha256sum research/e3_manifest.py research/h3b_stage1.py research/e4_scope.py research/reported_k.py research/e2_census.py research/e2_reported.py    # the six values above
    ```

    Why: the writer's own exit-3 check compares its files only with the checkout's commit, and only after every census run has been read and every draw hashed. So it guards what is written, not what is read. These checks guard the code before anything is read.
  - **The import check.** Before unsealing, the operator may run the writer once with `--help`, to prove its import chain with the `-P` invocation of 1.3. It opens no closed folder, runs on no census k and writes nothing. Its output is discarded, so no H3b text is read. Afterwards `git -C $E3M status --porcelain --ignored` must again print nothing.

    ```
    PYTHONDONTWRITEBYTECODE=1 $RPY -B -P $E3M/research/e3_manifest.py --help >/dev/null 2>&1; echo "exit $?"    # prints exit 0
    ```

  - **Tests.** At 1bb1760 the writer's tests (`tests/test_e3_manifest.py`) build a fake subsample of development k, put all subsample k of a version in one census run, and import the writer through pytest. On 2026-10-22 the owner's session ran them with fixtures only (16 passed), together with three tests of the real layout in a separate file (3 passed):
    - the subsample k of each version split over a sub run and two template runs, plus one run that holds no wanted k (that run is read and listed, not refused);
    - the two sub runs alone: the writer refuses (exit 2) at the second subsample k and writes nothing;
    - a replacement k drawn in a template run; the same k also in a second run of its version is refused.

    Those three are not committed. More tests are on the opsbench branch `claude/e3-manifest-tests`, commit `ed4f02bf84a56ab1afe317c0b3b25f94562fef23` (2026-10-22). It sits on c13ebe0, a commit that changed the writer's docstring, and restores the writer to 1bb1760's bytes. Its tests are test evidence only, not a condition of this amendment: compared with 1bb1760, that branch changes only the test file (`git diff --stat 1bb1760 ed4f02b`), so the writer and the five files it loads are 1bb1760's bytes there, and this amendment pins 1bb1760 whether or not the branch is ever merged. At ed4f02b the test file (SHA-256 `72fd1f6860bfb23cb8398fe1ef0a5be369ae1db71a2cf1df90ff952aea3fe245`, 33,616 bytes) has 20 tests, the 16 of 1bb1760 and four new ones:
    - H3a's layout: the 23 subsample k split 16, 1, 2, 1 and 3 over five census runs at each version, with draws of unwanted k in the four smaller runs. The two sub runs alone are refused (exit 2) at the second subsample k, with nothing written. The ten runs give 46 draws, each copied from the run that holds it, with no unwanted k's folder opened, and the jobs builder reads the manifest. With the replacements' own run as an eleventh, 47 draws. A further run that holds no wanted k is listed, not refused;
    - a stop in the write phase leaves the run folder and its record, and a second run under the same `--run` is refused (1.8);
    - a 0bc65c2 draw of another archetype stops the run with exit 3 (1.5);
    - the real command line, `<python> -B -P research/e3_manifest.py --help`, in a new process with no `PYTHONPATH` and an empty working folder: exit 0, the help text, nothing written and no `__pycache__`.

    An existing test now also checks that the kept types are the two of `KEPT` (2.1). On 2026-10-22, at ed4f02b, these 20 tests and the jobs builder's 26 passed (46 passed), with fixtures only and a short `--basetemp`, and the checkout stayed clean (`git status --porcelain --ignored` printed nothing). The session also ran the `--help` line above on a copy of the six files at 1bb1760 (exit 0, no bytecode written), and loaded a copy of `SCOPE-H3A.jsonl` with the writer's `read_digest`, `load_scope` and `scope_type` (its SHA-256 as given; every line parsed). No census path was opened. The tests at ed4f02b name the replacements' census X run `x-6613304-F3_G-ind-rep-c01`, as items 1.7 and 2.7 do.
- **1.2 Who runs it, and when.**
  - **When.** Only the H3a run operator runs it, and only after brief step 23.2 is complete: the checks of H3a 7.7.2 have passed, the deny rules are lifted, and the manifests are committed and pushed. Even then it runs only on the owner's word. It never runs before that, apart from the `--help` line of 1.1. The owner's session and H3b agents never run it.
  - **The exception.** The writer runs on census k 1000-2999 outside any jobs file, writes into the AV-min area, and makes H3b's stage-1 input. Brief rules 4 and 7 forbid each of these. So this item is an exception to brief section 1 rules 4 and 7 for exactly the command lines of 1.3 and 1.7 (with 1.8's fallback names, which change only `--run`) and the `--help` line of 1.1, and nothing else.
  - **What it runs.** It loads and runs the six files of 1.1 and no other module outside the standard library. The only program it starts is git, read-only on its own checkout (`rev-parse HEAD` and `status --porcelain`), for its exit-3 check and its run record. It starts no draw, census or gate. It is the only new program in this amendment that opens the closed folders of H3a 7.1.
  - **The other writes into closed folders.**
    - The scope jobs of 2.5 are H3a's own code. They write into the scope folder of H3a 7.1, which is closed (not sealed, but closed; H3a 6.5.3), as batch 0's job did. Each writes its pairing file `batch-<II>-pairing.jsonl` there (and a temporary `batch-<II>-tmp`, which it removes), and the runner writes its own files in the scope folder's `runner` subfolder. The operator reads that folder only through `seal.py counts` and `klists.py scope-extract`.
    - The jobs of 2.7 write into the sealed folder, and only after unsealing (H3a 7.7.3; 2.8).
- **1.3 The first run: the 23 subsample k at both versions.**
  - **Its command line** is the one in the writer's docstring, with the two input digests filled in and every census run folder that holds a subsample k. The digests are those of the operator's committed list files (commit df0322d), as handed over on 2026-10-22. The run refuses unless each file has the SHA-256 given.
  - **The folders.** Each `--census-run` is the `--out` of a census X job of `JOBS-H3A.json` (SHA-256 `8f7181658e030cc01ec520ee88ba7664469b828dfc0009771b73e2904100f2ea`) with `--cells F3/G-ind` whose `--k` holds a subsample k. The operator took them from that file on 2026-10-22. At each version, each of the 23 subsample k is in exactly one of them:
    - the sub job, `x-<version>-F3_G-ind-sub-c01`, holds the 16 subsample k that the X sample lacks;
    - the other 7 are in the X sample. They were drawn in four F3/G-ind template chunk jobs: `j0-c01` (1 k), `j2-c01` (2 k), `j3-c01` (1 k) and `j6-c01` (3 k).

    So there are ten folders, five at each version. The operator gives exactly these folders, no more and no fewer. The writer does not refuse a folder it does not need: it reads that folder's record and pairing file, and lists it.
  - **The working folder** is `$H`, so that the two list files' relative paths resolve.

  ```
  cd $H
  PYTHONDONTWRITEBYTECODE=1 $RPY -B -P $E3M/research/e3_manifest.py \
      --subsample SUBSAMPLE-H3A.json --subsample-sha256 ed0d702a6a46b9b8cf04dcfbf719337a31e9784ad82e0417651151dcbdd68549 \
      --scope SCOPE-H3A.jsonl --scope-sha256 8a0daa75b06114ac0b92361312239112c64ffcdaf92144703856ddbb47e2e826 \
      --census-run head=D:/worldparts-data/census/sealed-h3a/x/6613304/x-6613304-F3_G-ind-sub-c01 \
      --census-run head=D:/worldparts-data/census/sealed-h3a/x/6613304/x-6613304-F3_G-ind-j0-c01 \
      --census-run head=D:/worldparts-data/census/sealed-h3a/x/6613304/x-6613304-F3_G-ind-j2-c01 \
      --census-run head=D:/worldparts-data/census/sealed-h3a/x/6613304/x-6613304-F3_G-ind-j3-c01 \
      --census-run head=D:/worldparts-data/census/sealed-h3a/x/6613304/x-6613304-F3_G-ind-j6-c01 \
      --census-run 0bc65c2=D:/worldparts-data/census/sealed-h3a/x/0bc65c2/x-0bc65c2-F3_G-ind-sub-c01 \
      --census-run 0bc65c2=D:/worldparts-data/census/sealed-h3a/x/0bc65c2/x-0bc65c2-F3_G-ind-j0-c01 \
      --census-run 0bc65c2=D:/worldparts-data/census/sealed-h3a/x/0bc65c2/x-0bc65c2-F3_G-ind-j2-c01 \
      --census-run 0bc65c2=D:/worldparts-data/census/sealed-h3a/x/0bc65c2/x-0bc65c2-F3_G-ind-j3-c01 \
      --census-run 0bc65c2=D:/worldparts-data/census/sealed-h3a/x/0bc65c2/x-0bc65c2-F3_G-ind-j6-c01 \
      --run e3-draws-s1
  ```

- **1.4 What it reads.**
  - Outside the closed folders: the two list files above. In the second run (1.7) also the replacements file, and `SCOPE-H3A-REPL.jsonl` if 1.7 names it.
  - In each census X run named:
    - `census_reported.jsonl`, to check that the run finished at that version's commit;
    - `pairing.jsonl`: every line is parsed, and only the lines of the wanted k are kept. Census X writes a k's pairing line before the draw's checks (attempt, task id, plant fields, fingerprints and version), so the file holds no census result;
    - `timing.jsonl`, only when a wanted k has no draw folder in any run of its version, and then that file of each run of that version. Besides the "no clean draw" lines, the file holds one line for each checked draw, with its census result. The writer reads the file as text and parses only the lines that contain the JSON string "no clean draw". Every other line, each draw's result among them, is passed over unparsed.
  - For each wanted k, it builds the path of the k's draw folder itself in each run of its version, and checks only whether that folder exists. So no cell folder is listed. It lists the one draw folder to find its attempt folder, and there reads `SHA256SUMS`, `task.pkl` and `r1/`. It checks that `census.json` exists without opening it.
  - It never opens `census.json`, `draw.json`, `datasheet.json`, `run.json` or `census_x-output.txt`. It parses no census result, unpickles nothing and draws nothing.
- **1.5 What it checks, before anything is written** (`PREREG-H3B.md` 7.1, item 5):
  - each draw's `task.pkl` and every `r1/` file against the `SHA256SUMS` that census X wrote when it drew the task;
  - the k's pairing line (attempt, task id, version, archetype) against the draw and against its scope line.

  A draw whose control or drive differ from its scope line is written and marked `plant_as_scope: false`. A draw whose archetype differs from its scope line (HEAD's plant fields) stops the writer with exit 3, at either version, before anything is written. At 0bc65c2, H3a 5.9.3 treats such a difference as a pairing difference to report. So the operator gives that case to the owner as a known 5.9.3 case.
- **1.6 What it writes and prints.**
  - It writes only into a new folder, `D:/worldparts-data/avmin/reported/<run>`, and refuses if that folder exists. There it writes:
    - for each draw, a folder `k<k, five digits>.<head or 0bc65c2>`, with copies of `task.pkl` and `r1/`, their `SHA256SUMS` lines and `e3_draw.json`;
    - the manifest `e3-draws-manifest.json` (schema `h3b-e3-draws/1`), with the scope file's plant fields, the pairing facts (attempt, the draw's own plant fields, `plant_as_scope`), the source paths and every input's SHA-256, but no census result;
    - the run record `e3_manifest.jsonl`;
    - in the second run only, `SUBSAMPLE-EXT.json`.
  - It writes nothing in the census folders.
  - It prints counts of draws (subsample draws at each version, replacement draws at HEAD), "<count> pairs with no clean draw" (an H3a draw-status count; H3a 5.9.2), the manifest's SHA-256, and the two values of the stage-1 config (`e3_draws` and `subsample_ext`). It prints no census result.
  - On a stop, its error line names the k, the version and source paths.
  - All of this is fine after unsealing. The operator passes the counts, the no-clean-draw count among them, to the owner with the two config values. The owner passes them to the owner's session for the stage-1 run loop.
- **1.7 The second run: the replacements at HEAD.**
  - **Only if n is at least 1** (2.3). If n = 0, there are no files of 2.6-2.9 and no second run.
  - **When.** When `$PY seal.py counts D:/worldparts-data/census/h3a-repl --jobs JOBS-H3A-REPL.json 2>/dev/null`, run from `$H`, shows census X with nothing not finished. If `JOBS-H3A-REPL.json` has no census X job (2.7), the second run comes right after the first. The pre-run checks of 1.1 come first, as for 1.3.
  - **Its command line** is the first run's, with every census run folder of the first run, and with these changes:
    - `--replacements REPLACEMENTS-E3.json --replacements-sha256 <its SHA-256>` (2.9);
    - one more `--census-run head=` for each HEAD census X run that holds a replacement k: the replacements' own run, `x-6613304-F3_G-ind-rep-c01`, if 2.7 has one, and each HEAD template run that holds a replacement k in the X sample and is not named yet;
    - `--scope SCOPE-H3A-REPL.jsonl --scope-sha256 <its SHA-256>` in place of `SCOPE-H3A.jsonl` and its SHA-256, if the walk used that file (2.5);
    - `--run e3-draws-s1-rep` in place of `--run e3-draws-s1`.

    These folders are fully known once `JOBS-H3A-REPL.json` is built. So the addendum (2.9) gives the whole command line, every folder named, as the run operator hands it over. That line is the one that runs.
  - **Its output.** The newer manifest holds every draw and replaces the first one in the stage-1 config. The `subsample_ext` SHA-256 that this run prints must equal that of `SUBSAMPLE-EXT.json` in the addendum. If it does not, the operator stops and tells the owner.
- **1.8 If it stops.**
  - A stop before the write phase, a refusal (exit 2) or a hash mismatch (exit 3), writes nothing. A refusal, a hash mismatch or a crash (exit 1) in the write phase comes after the run folder and its run record exist (`e3_manifest.py`, `write_run`). So a re-run under the same `--run` is then refused as existing.
  - Every refusal, hash mismatch or crash goes to the owner, and nothing the run wrote is used.
  - A re-run is made only on the owner's word. After a stop in the write phase it uses a fallback name, with the command line otherwise unchanged: `--run e3-draws-s1b` for 1.3, and `--run e3-draws-s1-rep-b` for 1.7. After a stop before the write phase, with nothing written, it uses the same line.
  - Any other change to the command line is a new dated amendment.

**2. The replacement draws** (O21; `PREREG-H3B.md` 3.7 and 7.5, TODO-7, TODO-14 and OWNER-29; `AVMIN-H3B-FROZEN.md` 6.3).

OWNER-29 (a) stands. The replacements' census X and screens run after unsealing (H3a 7.7), with H3a's own code, into H3a's own roots, as post-H3b runs (H3a 6.5.8). This amendment gives them no output root of their own. The replacement runner's own folder, `h3a-repl/runner` (2.8), is a runner folder, not an output root: no job writes there, only the runner itself, and 1.7 and 2.8 name its parent, `h3a-repl`, only as the root that `seal.py counts` reads. It fixes the rules that give their jobs, and the run operator builds the jobs file.

- **2.1 Inputs.** The first two come from the run operator's handover of 2026-10-22 (OWNER-32):
  - `E3-SUB-ORDER-H3A.json`, SHA-256 `55b0ef08798cf11cc141487e8c0cef28649e10d3b4ba6bfff3cbaed2aeff3378`: the E3-sub order, 1,000 k, taken unchanged from key `e3_sub_order` of `KLISTS-H3A.json` (SHA-256 `d1c1215e49e7ad98a9706fd51e2d342b539d67699413c981a71faa17da7bb4e9`);
  - `SCOPE-H3A.jsonl`, SHA-256 `8a0daa75b06114ac0b92361312239112c64ffcdaf92144703856ddbb47e2e826`: the plant fields of scope batch 0, the order's first 60 k;
  - the kept types: OD29's two, "station, every pump on a drive" and "DOL train, valve_flow" (`PREREG-H3B.md` 6.6), as the precondition's final check (TODO-8, Sat Oct 24, 12:00Z) leaves them.

  A k's type is `plant_type` of `research/e4_scope.py` (1.1) on the k's plant fields in the scope file.

  **The kept types are fixed in the writer.** They must equal `KEPT` of `research/e4_scope.py` at 1bb1760, which the writer checks every replacement against (`e3_manifest.py`, `load_replacements`): "station, every pump on a drive" and "DOL train, valve_flow". No option of the writer changes them. If the final check leaves other kept types, the writer's second run would refuse. Only a code change, and so a new amendment, would fix that. So in that case the walk stops and the owner is told. The addendum states that the kept types equal `KEPT` at 1bb1760.
- **2.2 The subsample, checked first.** H3a's own rule, `subsample_record` of `paper/h3a/klists.py` as frozen (`git show 57c1547:opsbench/paper/h3a/klists.py`), is applied to the order and `SCOPE-H3A.jsonl`, with the digest, SHA-256 and round of `KLISTS-H3A.json` as handed over. The SHA-256 of its bytes, written as `klists.py`'s `file_bytes` writes them, must be `ed0d702a6a46b9b8cf04dcfbf719337a31e9784ad82e0417651151dcbdd68549`, that of `SUBSAMPLE-H3A.json`. Otherwise the walk stops and the owner is told. The check gives the 23 subsample k and the position of the last of them in the order.
- **2.3 The drops.** A subsample k whose type is not a kept type is dropped from W (OWNER-1). Call the drops, in subsample order, drop 1 to drop n. A dropped k stays in every H3a job and table (`PREREG-H3B.md` 7.5, item 1).
- **2.4 The walk.** Read the order's k one at a time, starting just after the last subsample k, with the plant fields of the scope file (`SCOPE-H3A-REPL.jsonl`, once 2.5 has made it):
  - status `no clean draw`, an unsupported plant (H3a's `supported` is false, or `plant_type` gives none of the five types), or a type that is not kept: skip the k and list it with the reason;
  - status `ok` and a kept type: take the k;
  - any other status: stop the walk and tell the owner (as H3a 6.5.4);
  - stop when n k have been taken.

  The i-th k taken replaces drop i.
- **2.5 The scope batches after batch 0.** Only batch 0 has scope records. H3a's batch rule (`AVMIN-H3B-FROZEN.md` 6.3, after H3a 6.5.8) scopes the next batch of the E3-sub order until the walk has taken n k.
  - **The batches.** Batch I covers the k at 0-based positions 60I to 60I + 59 of the order (H3a 6.5.3). Batch 1 is positions 60-119, batch 2 positions 120-179. Each is scoped as batch 0 was, with H3a's own commands. Its one job, `scope-b<II>`, writes one output, the pairing file `D:/worldparts-data/census/h3a-scope/batch-<II>-pairing.jsonl` (1.2). Here I is the batch number and II the same number in two digits.
  - **The admitted files.** Brief rule 7 admits these two jobs files, by this amendment:
    - `SCOPE-JOBS-01.json`, SHA-256 `c0a892f62a3e05a0119dfacc54fb873b0796b014af5961202ef1279af84bc92c`;
    - `SCOPE-JOBS-02.json`, SHA-256 `7fc66271282c2b0c1393b3e0085d67825d6b67de6fb390f21d2e7ef6a5582d3a`.

    Their bytes are deterministic. The operator built them on 2026-10-22 into scratch, from `$H` with the brief's `PY` and the committed `KLISTS-H3A.json`. Built the same way, `SCOPE-JOBS-00.json` gives `fffef2f426f84c79ef5311f2b645bfec34706dff618b9fd755a413fa726c1ac8`, equal to the committed file. Brief step 13's condition for batch 1 (only when subsample exits 2) does not apply to these two files: they serve H3a 6.5.8's replacements.
  - **When.** Only the run operator runs them, before unsealing. The operator may scope batches 1 and 2 as soon as this amendment is in force (Fri Oct 23), before the walk needs them. The walk still reads in order, so this changes nothing that it takes.
  - **The steps,** run from `$H` for I = 1, then 2:

    ```
    cd $H
    $PY build_jobs.py scope --klists KLISTS-H3A.json --batch <I> --out SCOPE-JOBS-<II>.json
    sha256sum SCOPE-JOBS-<II>.json        # must equal the value above; log, commit and push before it runs
    ```

    Start it with brief step 12's PowerShell block, with `SCOPE-JOBS-<II>.json` in place of `SCOPE-JOBS-00.json`. Keep its runner folder (`D:/worldparts-data/census/h3a-scope/runner`), `--work D:/worldparts-data/census/h3a-work` and console `D:/worldparts-data/census/h3a-scope/runner/console.txt`, with the checks of brief step 16.2 before the start. Then:

    ```
    $PY seal.py counts D:/worldparts-data/census/h3a-scope --jobs SCOPE-JOBS-<II>.json 2>/dev/null     # until 'other: 1 finished, 0 failed, 0 not finished' and 'runner alive: no'
    ```

    After the last batch, one plant-field file of all batches:

    ```
    $PY klists.py scope-extract --out SCOPE-H3A-REPL.jsonl D:/worldparts-data/census/h3a-scope/batch-00-pairing.jsonl D:/worldparts-data/census/h3a-scope/batch-01-pairing.jsonl [... batch-<II>-pairing.jsonl] 2>/dev/null
    sha256sum SCOPE-H3A-REPL.jsonl        # log, commit and push; check that its batch-00 lines equal SCOPE-H3A.jsonl
    ```

  - **Hand-over.** The operator hands over `SCOPE-H3A-REPL.jsonl` with its SHA-256, and the walk reads it. `SCOPE-H3A.jsonl` itself does not change.
  - **More batches.** If batches 1 and 2 do not give n kept k, each further batch (I = 3, 4, ...) runs only after its `SCOPE-JOBS-<II>.json` SHA-256 is fixed in a dated addendum to this amendment, merged before it runs. The walk does not end with fewer than n replacements. There is no departure from H3a 6.5.8 here.
- **2.6 The two files of the walk.** The owner's session writes them. They are all that the H3b side supplies for the replacement jobs (2.7). Neither holds a local path.
  - `REPLACEMENTS-E3.json`: `{"replacements": [{"k": K, "replaces": K0}, ...]}`, in the order taken, written as H3a's `klists.py` `file_bytes` writes JSON (indent 1, ASCII, a final newline). It is the R.json that the writer and `paper/h3b/e3_analyses.py --replacements` read.
  - `SUBSAMPLE-EXT.json`: the replacement k in the subsample's layout. Its bytes are those that the writer's `ext_bytes` gives for `SUBSAMPLE-H3A.json` and `REPLACEMENTS-E3.json`, so the writer's second run (1.7) writes the same bytes. To produce them, the owner's session imports the writer's module from a copy of the six files at 1bb1760. As built, `ext_bytes` copies `scope_sha256` from `SUBSAMPLE-H3A.json` even when the second run names `SCOPE-H3A-REPL.jsonl`, and its `note` names the writer. Both stay as built, since the second run must write the same bytes.
  - **Checked on the real files.** Before handing the two files over, the owner's session runs the writer's own functions on them, with no census path: `load_klist` on `SUBSAMPLE-H3A.json` (block E3-sub, its SHA-256) and on `SUBSAMPLE-EXT.json` (its own SHA-256); `check_k` for each replacement k; and `load_scope`, `scope_type` and `load_replacements` on the scope file that 1.7 names, as the second run's plan does. None may refuse.
- **2.7 The jobs file, `JOBS-H3A-REPL.json`.**
  - **Who builds it.** The run operator builds, checks, commits and pushes it. The owner's session never writes it, so no closed path, sealed-form job name or census-k command enters H3b work before the freeze (H3a 7.6.1 and 7.6.3). Building jobs files is the operator's job, as in brief steps 12 and 14.
  - **Its form** is that of H3a's jobs files, which `research/courtesy_run.py` reads: a JSON list of jobs, each with name, cmd, cwd and env. It is built in `$H` with H3a's `paper/h3a/build_jobs.py` as frozen (`git show 57c1547:opsbench/paper/h3a/build_jobs.py`): its `job`, `census_cmd` and `gate_cmd`, its `CFG` unchanged, and `klists.py`'s `file_bytes`.
  - **Its files.** The k-list file is `KLISTS-H3A.json` with its SHA-256. `SUBSAMPLE-EXT.json`, with its SHA-256, stands where H3a's jobs name `SUBSAMPLE-H3A.json`. The operator puts both files of 2.6 in `$H`, and checks each against the SHA-256 handed over.
  - **Its jobs, in this order:**
    1. **Census X**, only if some replacement k are not in the X sample (the F3/G-ind lists under key `e3_x` of `KLISTS-H3A.json`). One job at each version, 0bc65c2 first, then 6613304, named `x-<version>-F3_G-ind-rep-c01`, on those k in the order taken. It is the job `x-<version>-F3_G-ind-sub-c01` of `sealed_jobs`, with `SUBSAMPLE-EXT.json` in place of the subsample: `<python> -P research/census_reported.py run --block E3 --version-src D:/worldparts-data/census/src-<version> --klists <KLISTS-H3A.json> --klists-sha256 d1c1215e49e7ad98a9706fd51e2d342b539d67699413c981a71faa17da7bb4e9 --checks all --subsample <SUBSAMPLE-EXT.json> --subsample-sha256 <its SHA-256> --out D:/worldparts-data/census/sealed-h3a/x/<version>/x-<version>-F3_G-ind-rep-c01 --cells F3/G-ind --k <those k>`. A replacement k that is in the X sample gets no new census X job. Its draws at both versions are in H3a's template runs, as for a subsample k.
    2. **Screens.** For each replacement k, in the order taken, one job at each version, 0bc65c2 first, named `s-<version>-k<k, five digits>`: `<python> -P research/e3_gate_run.py --stage screen --block E3 --version-src D:/worldparts-data/census/src-<version> --klists <KLISTS-H3A.json> --klists-sha256 d1c1215e49e7ad98a9706fd51e2d342b539d67699413c981a71faa17da7bb4e9 --subsample <SUBSAMPLE-EXT.json> --subsample-sha256 <its SHA-256> --out D:/worldparts-data/census/sealed-h3a/screen/<version>/k<k, five digits> --k <k>`.
    3. Nothing else. There is no full-gate job (item 3) and no job on a subsample k.
  - **The k rule (H3a 3.3.5).** As built, both wrappers read only the key "sub" of their `--subsample` file ("full_gate_k" for the full gate), checked only against its SHA-256. So any file whose "sub" lists the k is admitted. "The subsample" in 3.3.5 means `SUBSAMPLE-H3A.json`, so admitting k through `SUBSAMPLE-EXT.json` is a new reading of 3.3.5. This item makes that reading, for `SUBSAMPLE-EXT.json` only. The operator checks, with no H3b content, that every k in its "sub":
    - is in the E3-sub order after the last subsample k;
    - is not in `SUBSAMPLE-H3A.json`'s "sub";
    - has k mod 8 in {0, 2, 3, 6}.
  - **Its checks, before the commit:**
    1. `build_jobs.accepts` gives no complaint for any job, with `SUBSAMPLE-EXT.json` as the subsample;
    2. the job names are unique, and none is a job name of `JOBS-H3A.json` or `JOBS-H3A-FULL.json`;
    3. the k checks above;
    4. the runner's `--dry-run`, with its runner folder and its work folder both in scratch. The dry run checks only the file's form (keys, names, cwd), not the k rule, the digests, the interpreter or the output roots. It opens `DONE.json` under its runner folder for every job and reads the work folder's control files, so neither folder may be a closed one. `<SCR>` is the brief's `SCR`, written out:

    ```
    (PowerShell) $env:PYTHONPATH = "C:/Users/raimo/world-model/_work/opsbench-h3a"; Set-Location $env:PYTHONPATH; & D:/worldparts-data/mutation/venv-branch/Scripts/python.exe -P research/courtesy_run.py C:/Users/raimo/world-model/_work/h3a-run/opsbench/paper/h3a/JOBS-H3A-REPL.json <SCR>/repl-dry/runner --workers 3 --active-workers 1 --work <SCR>/repl-dry/work --dry-run
    ```

  - **Commit and hand-over.** Then the operator commits and pushes it in `$H` on `claude/h3a-run`, and logs its SHA-256. The operator hands over:
    - its SHA-256;
    - the copy `JOBS-H3A-REPL-PLACEHOLDERS.json`, with its token table (below);
    - the full command line of 1.7, every folder named, in a file like the companion file of 2026-10-22 (the owner's session logs its read as a known hit);
    - the expected CPU of the jobs (2.8).
  - **The placeholder copy.** `JOBS-H3A-REPL-PLACEHOLDERS.json` is the jobs file with each local path replaced by a token, so that the published addendum can print it and a reader can check it:
    - The operator lists, in a table, every local path string that the file names, each with a token of the form `<NAME>` (capital letters and hyphens), for example `<CENSUS>` for `D:/worldparts-data/census`. No token occurs in the jobs file.
    - The copy is the jobs file's bytes with every occurrence of each string replaced by its token, longest string first. It contains no `C:/`, `D:/`, `C:\` or `D:\` (checked).
    - Replacing each token by its string gives the jobs file's bytes again. The operator checks this by the SHA-256.
    - The addendum gives the table, the copy, and both SHA-256 values: the copy's and the jobs file's.
- **2.8 Running them.**
  - **When.** After unsealing (H3a 7.7; OWNER-29): only after brief steps 23.1-23.2 are done and logged, and the addendum is merged. They run in the stage-1 window (`PREREG-H3B.md` 11.1, step S1.2).
  - **With what.** H3a's runner, `research/courtesy_run.py` as frozen (opsbench c009b9e), from H3a's frozen opsbench worktree (H3a 10.3). It has its own runner folder, `D:/worldparts-data/census/h3a-repl/runner`, outside the closed folders. It does not reuse the sealed run's runner folder: that would overwrite the ended sealed runner's state, log and console, and add runner files that show as changed or extra against the final manifest.
  - **Before the start**, the checks of brief step 16.2, with `JOBS-H3A-REPL.json`, `KLISTS-H3A.json` and `SUBSAMPLE-EXT.json` in the sha256sum line (each equal to its logged value).
  - **The start**, in the form of brief step 23.3 (PowerShell): the block "The start of 2.8" at the end of this item. It stands at the left margin, outside this list, so that its closing `'@` starts its line in the raw file too, as PowerShell requires.
  - **Checking it**, as in brief step 16.4, with this command from `$H`:

    ```
    $PY seal.py counts D:/worldparts-data/census/h3a-repl --jobs JOBS-H3A-REPL.json 2>/dev/null
    ```

    A failed job is retried and classified as in brief step 19, with this root and jobs file. The counts are reported as post-H3b runs (H3a 6.5.8).
  - **The work folder.** The runner takes the lock on the work folder `D:/worldparts-data/census/h3a-work`, as the full gate's runner does. So the two never run at once: a second runner exits 3 (PoolBusy). Item 3 orders them. The replacement runner yields as the full gate does (H3a 9.6.2): a `PAUSE` file in the work folder pauses it, as it pauses the full gate. H3b's stage-1 loop keeps itself and this runner from running at once, as it does with the full gate (its `--other-work` option and the runners' `PAUSE` files; `PREREG-H3B.md` 11.3, item 2).
  - **Where it writes.** The jobs' outputs go into the sealed folder (2.7), because the frozen wrappers accept no other root. Only the runner's own files go into `h3a-repl/runner`. This extends H3a 7.2, which says that only the sealed runner's jobs write in the sealed folder, to these jobs, after unsealing. After the runner has ended, the operator runs and logs a `seal.py verify --since` check against the final manifest of brief step 23.2. It must show every sealed file unchanged, and new files only under the output folders of the jobs of `JOBS-H3A-REPL.json`.
  - **Files and worktrees.** Each new file of this amendment (`SCOPE-JOBS-<II>.json`, `SCOPE-H3A-REPL.jsonl`, `REPLACEMENTS-E3.json`, `SUBSAMPLE-EXT.json`, `JOBS-H3A-REPL.json`) goes in `$H` on `claude/h3a-run`, and is committed and pushed, with its SHA-256 in the run log, before it is used. Before each runner start, the operator runs the checks of brief step 16.2. The files stay unchanged until the replacement runner has ended and the check above is logged. Brief rule 9 and H3a 10.3 (keep the run worktree and the frozen worktree) hold until then.
  - **Expected CPU.** There are 2n screens, one for each replacement k at each version, and, if some replacement k are not in the X sample, two census X jobs. A double-fault station screen takes about 4,400 s at each version (the operator's estimate of 2026-10-22), so about 2.4 CPU-hours for a station replacement's two screens. The addendum gives the total by type, from the operator's figures, so that S1.2 can be planned.
  - **Nothing else runs.** Only this file runs. Its jobs add no job to `JOBS-H3A.json` or `JOBS-H3A-FULL.json`, and change none (H3a 9.6.1). Any change to the file is a new dated amendment, made before it runs.

**The start of 2.8** (PowerShell, in the form of brief step 23.3):

```
$cmd = @'
$env:PYTHONPATH = "C:/Users/raimo/world-model/_work/opsbench-h3a"
Set-Location $env:PYTHONPATH
& D:/worldparts-data/mutation/venv-branch/Scripts/python.exe -P research/courtesy_run.py C:/Users/raimo/world-model/_work/h3a-run/opsbench/paper/h3a/JOBS-H3A-REPL.json D:/worldparts-data/census/h3a-repl/runner --workers 3 --active-workers 1 --work D:/worldparts-data/census/h3a-work *>> D:/worldparts-data/census/h3a-repl/runner/console.txt
'@
New-Item -ItemType Directory -Force D:/worldparts-data/census/h3a-repl/runner, D:/worldparts-data/census/h3a-work | Out-Null
$enc = [Convert]::ToBase64String([Text.Encoding]::Unicode.GetBytes($cmd))
Start-Process powershell.exe -ArgumentList '-NoProfile', '-NonInteractive', '-EncodedCommand', $enc -WindowStyle Hidden | Out-Null
"replacement runner started"
```

- **2.9 The addendum of Sat Oct 24.** After the precondition's final check (TODO-8) and the walk (TODO-7), a separately dated addendum to this amendment gives these values. It is merged before the H3b freeze and before any run that uses them.
  - the kept types as the final check leaves them, stated to equal `KEPT` of `research/e4_scope.py` at 1bb1760 (2.1);
  - the walk's table: each subsample k with its type, and each k walked with what happened to it; and n;
  - the SHA-256 of `SCOPE-H3A-REPL.jsonl` (2.5);
  - the bytes and SHA-256 of `REPLACEMENTS-E3.json` and `SUBSAMPLE-EXT.json` (2.6);
  - from the run operator: the SHA-256 of `JOBS-H3A-REPL.json` as committed and pushed, its token table, the placeholder copy and the copy's SHA-256 (2.7);
  - from the run operator: the full command line of 1.7, every folder named;
  - the expected CPU of the replacement jobs, by type (2.8);
  - the run operator's check of the addendum against H3a.

  If n = 0, the addendum says so and gives only the walk's table and the kept types: there are no files of 2.6-2.9 and no second run.

**3. The full gate.** Its jobs are the ones H3a fixed: `JOBS-H3A-FULL.json` (SHA-256 `f650d4bc520fde500c29b054d121c3dcfb793624f80339ac1b95f0e9d69b6ed7`, as handed over), unchanged.

- **The trigger.** This item replaces only the trigger of brief step 23.3, which starts the full gate right after unsealing. The full gate starts after unsealing (H3a O5b and 7.7), on the owner's word, after stage-1 step S1.5, E3 W at HEAD (`PREREG-H3B.md` 11.3, item 2), under H3a 9.6.2 (the full gate yields first). The owner's session tells the owner, who tells the run operator. The rest of step 23.3 stands.
- **After the replacement runner.** The full gate starts only after the replacement runner of 2.8 has ended, or, on the owner's word, after the operator has stopped that runner first. Both runners take the lock on the work folder, so a second runner exits 3 (PoolBusy), into a console nobody reads. The replacement screens may still be running when the word comes: a double-fault station screen takes about 4,400 s at each version.
- It needs no new program. No replacement k gets a full-gate job.

**4. The new files in H3a's reading rules** (H3a 7.3.2 and 7.6.3). These files are read before H3b, or handed to the H3b side:

- `SCOPE-JOBS-01.json`, `SCOPE-JOBS-02.json`, and any further `SCOPE-JOBS-<II>.json` of 2.5;
- `SCOPE-H3A-REPL.jsonl`;
- `REPLACEMENTS-E3.json` and `SUBSAMPLE-EXT.json`;
- `JOBS-H3A-REPL.json` and its copy `JOBS-H3A-REPL-PLACEHOLDERS.json`.

They are added to the list files of H3a 7.3.2, and to the skip set of H3a 7.6.3's transcript scan. This is in force from this amendment's merge, before any of them is read.

**Checked against H3a.** On 2026-10-22 the run operator reviewed the draft at research commit 6261120 (`AMENDMENTS-H3A.md` SHA-256 `b102cdaf071bf972a57766cbe45d7008817a5bd049ee12b2679358d4a09fbc76`). The review checked it against `PREREG-H3A.md`, the operator brief, the H3a scripts and list files, the writer at 5376964, and the frozen wrappers and runner at opsbench c009b9e. It is in `OPERATOR-COMMENTS-AMEND2-20261022.txt` (SHA-256 `d8ad3bbdd501b72ea2355cb236d63c384e6437b95af1260c80d3c2cbaa5b91c3`), with the exact lines in its companion, `OPERATOR-AMEND2-EXACT-LINES-20261022.txt` (SHA-256 `b2dfa49546a2bab107838b9267399239625f90541628909453ac1fb534dd9343`). This text is revised to every item of that review. One part of S12, the writer's functions run on the real `SUBSAMPLE-H3A.json` and on the walk's files, comes on Sat Oct 24, before the hand-over (2.6). The review checked the writer at 5376964; this amendment pins 1bb1760, which has the same bytes (1.1). The review covers the H3a side only: the H3b references (OWNER-*, TODO-*, `PREREG-H3B.md`, `AVMIN-H3B-FROZEN.md`, S1.2, S1.5) were not checked (brief rule 4). Before the merge on Fri Oct 23, the run operator checks this revision against `PREREG-H3A.md`, and the owner records the result here. [Fri Oct 23.]

**Nothing else changes** beyond the changes listed at its start ("What it changes"): no k list, block, cap, job of `JOBS-H3A.json` or `JOBS-H3A-FULL.json` or its order, rule for reading the runs, or sealing rule.
