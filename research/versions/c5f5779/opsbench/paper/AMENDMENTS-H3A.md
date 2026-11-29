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

**2026-10-22, amendment 2: the E3 manifest writer, the replacement draws' jobs, and the start of the full gate** (owner's approval of 2026-10-22, "H3a amendment 2"; `PREREG-H3B.md` OWNER-27, OWNER-29, OWNER-33 and TODO-7). Drafted on 2026-10-22, before the H3b freeze and before unsealing. Revised on 2026-10-22 to the run operator's review, and on 2026-10-23 (UTC, the time base of H3a 2.1) to its second and third checks ("Checked against H3a", at the end). It holds the rules. It is merged on Fri 2026-10-23, before any run it governs. The values that only H3b's walk can give come in a separately dated addendum on Sat 2026-10-24 (item 2.9), merged before the H3b freeze and before any run that uses them.

- **Why.** On 2026-10-22 the run operator set two conditions:
  - any new program that opens the closed folders of H3a 7.1, or runs on census k 1000-4999, needs a dated amendment with its command line before the operator runs it;
  - the replacement draws run only from a jobs file that a dated amendment fixes, committed and pushed before they run.

  Item 1 meets the first. 1.3's command line is in this file. 1.7's is the command file of 2.7, committed and pushed, which the addendum fixes by its SHA-256 without printing it (2.9). Item 2 meets the second. Item 3 sets when the full gate starts. Item 4 adds the new files to H3a's reading rules.
- **What it changes.** Each change is stated where it applies:
  - an exception to brief section 1 rules 4 and 7, for the writer's command lines only (1.2);
  - six more jobs files that brief rule 7 admits, `SCOPE-JOBS-01.json` to `SCOPE-JOBS-06.json` (2.5), and the replacement jobs file once the addendum fixes its SHA-256 (2.7, 2.9);
  - a second kind of scope output. H3a 6.5.3 makes `SCOPE-H3A.jsonl` the only scope output anyone reads. This amendment adds the files `SCOPE-H3A-REPL-b<II>.jsonl`, which the walk and the writer's second run read (2.5). `SCOPE-H3A.jsonl` stays the subsample's scope file, and the check of 2.5 shows that it equals the batch-00 lines of each new file;
  - a reading of H3a 3.3.5 that admits the replacement k through `SUBSAMPLE-EXT.json` (2.7);
  - H3a 7.2, both of its paragraphs, extended to the replacement jobs after unsealing, and brief rule 9 and H3a 10.3 extended to the latest of the full gate's end, the replacement runner's end and the end of the writer's second run (2.8);
  - the trigger of brief step 23.3, which starts the full gate (3);
  - an exception to brief section 2, on what the run operator hands over before H3b is public. From this amendment's merge, beyond what section 2 allows, the operator also hands over exactly these: the contents of the scope files of 2.5, the placeholder copy and the command file of 2.7, and the expected CPU of 2.8. The channel is files in the hand-over folder. The expected CPU comes from `build_jobs.py`'s cost model (H3a 9.1), never from the CPU of a sealed or scope job. The copy of `SUBSAMPLE-H3A.json` for the check of 1.1 is not under this exception: the operator placed it in the hand-over folder at 2026-10-23T00:24:03Z, before the merge, on the basis of H3a 7.3.2 (it is a list file) and the owner's OK, as the run log records;
  - a departure from H3a 7.6.1, which keeps closed paths out of H3b work. This file itself names closed folders and H3a job names, in 1.3, 2.5, 2.7 and 2.8. So the H3b side logs each of its reads of this file (its addendum included), of the run operator's companion file of 2026-10-22 (`OPERATOR-AMEND2-EXACT-LINES-20261022.txt`, "Checked against H3a") and of the hand-over files of 2.5 and 2.7, as a known hit of the 7.6.3 scan (item 4). The command line of 1.7 and the placeholder copy are kept out of this file: they are files that the operator commits in `$H`, fixed by their SHA-256 in the addendum (2.7, 2.9);
  - new files in H3a 7.3.2's list files, with `seal.py` and its scan unchanged (4).

  The replacement draws are H3a's own post-H3b runs (H3a 6.5.8), made by H3a's own code. The writer only copies draws that H3a's census X runs made.
- **Variables.** The command lines use these variables:
  - `H=C:/Users/raimo/world-model/_work/h3a-run/opsbench/paper/h3a`, the brief's `H`: H3a's list files and scripts in the run worktree;
  - `PY`, the brief's script interpreter (the llm-srbench-env Python, with -I), and `SCR`, the brief's scratch folder, both as the brief defines them;
  - `RPY=D:/worldparts-data/mutation/venv-branch/Scripts/python.exe`, the interpreter of H3a's runner and of the writer, under its own name so that the brief's `PY` keeps its meaning;
  - `E3M=C:/Users/raimo/world-model/_work/opsbench-e3m`, the writer's checkout (1.1).

  "The hand-over folder" is `D:/worldparts-data/h3b-handoff/from-operator`, where the run operator places the files it hands over to the H3b side. It is a name in the text, not a shell variable.

  Shell variables do not last from one of the operator's tool calls to the next. So each Bash call starts with the brief's line that sets its variables (`H`, `PY`, `W` and `SCR`), followed by this line:

  ```
  RPY=D:/worldparts-data/mutation/venv-branch/Scripts/python.exe; E3M=C:/Users/raimo/world-model/_work/opsbench-e3m
  ```

  `H` works both in the C:/ form above and in the brief's /c/ form. Unmarked lines are Bash, run in the brief's Git Bash. PowerShell lines are marked. In names and lines, `<version>` is 6613304 (HEAD) or 0bc65c2. `<I>` and `<II>` are defined in 2.5, `<SCR>` in 2.7, `<the final manifest of brief step 21>` in 2.8, and `<checked>` and `<merge>` at the end. In 2.7, `<python>`, `<KLISTS-H3A.json>` and `<SUBSAMPLE-EXT.json>` stand for the interpreter and the two files' paths as H3a's jobs builder writes them, and `<k>`, `<those k>` and `<its SHA-256>` for the values it fills in.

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
    - it says the writer "runs nothing". That means no draw, census or gate: the writer does start git, on its own checkout (1.2);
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
  - **The import check.** Before unsealing, the operator may run the writer once with `--help`, to prove its import chain with the `-P` invocation of 1.3. It opens no closed folder and runs on no census k. Its output is discarded, so no H3b text is read. That it writes nothing rests on the test of this command line at ed4f02b (below) and on the status check after it: afterwards `git -C $E3M status --porcelain --ignored` must again print nothing.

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

    An existing test now also checks that the kept types are the two of `KEPT` (2.1). On 2026-10-22, at ed4f02b, these 20 tests and the jobs builder's 26 passed (46 passed), with fixtures only and a short `--basetemp`, and the checkout stayed clean (`git status --porcelain --ignored` printed nothing). The session also ran the `--help` line above on a copy of the six files at 1bb1760 (exit 0, no bytecode written), and loaded a copy of `SCOPE-H3A.jsonl` with the writer's `read_digest`, `load_scope` and `scope_type` (its SHA-256 as given; every line parsed). No census path was opened. The tests at ed4f02b name the replacements' census X run at HEAD as 2.7 does.
  - **The real subsample file, before the merge.** The run operator places a copy of `SUBSAMPLE-H3A.json` (an H3a 7.3.2 list file, SHA-256 `ed0d702a6a46b9b8cf04dcfbf719337a31e9784ad82e0417651151dcbdd68549`) in the hand-over folder. Before the merge, whatever n turns out to be, the owner's session runs the writer's `read_digest`, `load_klist` (block E3-sub, with that SHA-256) and `scope_type` for each of the 23 subsample k, on that copy and on the copy of `SCOPE-H3A.jsonl`. It loads the writer from a detached opsbench worktree at 1bb1760 (the same bytes as the six files above), and opens no census path. So 1.3 is not the first time that the writer loads H3a's real subsample layout, even when n = 0 and 2.6 does not happen.
    - **The result.** The owner's session ran this check on 2026-10-23 at 00:39:20 UTC. Nothing refused.
      - **Hashes.** The writer has the SHA-256 given above, and so do the five files that it loads. The copies of `SUBSAMPLE-H3A.json` and `SCOPE-H3A.jsonl` have the SHA-256 values of 1.3. `E3-SUB-ORDER-H3A.json` was not needed and was not opened.
      - **Method.** One Python start, `$RPY -I -B` (so `-P` applies), loaded the writer by its file path from a detached opsbench worktree at 1bb1760. It called `read_digest` on both copies, `load_klist` (block E3-sub, with the subsample's SHA-256), `load_scope`, and `scope_type` for each of the 23 subsample k.
      - **Calls.** The import and every call succeeded: `scope_type` for all 23 k, with 0 failures. The scope file's SHA-256 equals the subsample's `scope_sha256`. The writer loaded 23 distinct k. The scope file has 60 lines, all in cell F3/G-ind.
      - **Types of the 23 subsample k.** "station, every pump on a drive" 4 (kept), "station, mixed" 8, "station, every pump DOL" 2, "DOL train, fixed" 4, "DOL train, valve_flow" 5 (kept). So 9 are kept and 14 are dropped (2.3). With the kept types of 2.1, n = 14. The addendum gives n as the final check leaves the kept types (2.9).
      - **What it means for the walk.** Batch 0 holds only 34 k after the last subsample k (2.4). They may not give 14 k to take. If they do not, the walk goes on into batch 1 (2.5).
      - **Nothing else touched.** An audit hook counted 0 files opened in the census folder, and 0 other files of `D:/worldparts-data` outside the hand-over folder and the venv. No process was started, nothing used the network, and no k was printed.
      - **Clean-up.** Afterwards the worktree was clean: `git status --porcelain --ignored` printed nothing, and there was no `__pycache__`. It was removed with `git worktree remove`. Nothing was committed.
- **1.2 Who runs it, and when.**
  - **When.** Only the H3a run operator runs it, and only after brief step 23.2 is complete: the checks of H3a 7.7.2 have passed, the deny rules are lifted, and the manifests are committed and pushed. Even then it runs only on the owner's word. It never runs before that, apart from the `--help` line of 1.1. The owner's session and H3b agents never run it. Here "run" means its command line (1.3, 1.7) or any use of it on a census path. Calling its functions on copies of list files, as in 1.1 and 2.6, is not a run.
  - **The exception.** The writer runs on census k 1000-2999 outside any jobs file, writes into the AV-min area, and makes H3b's stage-1 input. Brief rules 4 and 7 forbid each of these. So this item is an exception to brief section 1 rules 4 and 7 for exactly the command lines of 1.3 and 1.7 (the second as its command file gives it, 2.7; with 1.8's fallback names, which change only `--run`) and the `--help` line of 1.1, and nothing else.
  - **What it runs.** It loads and runs the six files of 1.1 and no other module outside the standard library. The only program it starts is git, on its own checkout (`rev-parse HEAD` and `status --porcelain`), for its exit-3 check and its run record. They change no tracked or untracked file of the checkout, though `git status` may refresh the checkout's index, git's own cache; so "read-only" is approximate. It starts no draw, census or gate. It is the only new program in this amendment that opens the closed folders of H3a 7.1.
  - **The other writes into closed folders.**
    - The scope jobs of 2.5 are H3a's own code. They write into the scope folder of H3a 7.1, which is closed (not sealed, but closed; H3a 6.5.3), as batch 0's job did. Each writes its pairing file `batch-<II>-pairing.jsonl` there, a temporary `batch-<II>-tmp`, which it removes, and `batch-<II>-superseded` when a restart heals a cut-short line. The runner writes its own files in the scope folder's `runner` subfolder. The operator reads that folder only through `seal.py counts`, `klists.py scope-extract` and, after a second failure, `seal.py classify` (brief step 12, item 3; 2.5).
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
  - Outside the closed folders: the two list files above. In the second run (1.7) also the replacements file, and the scope file that 1.7 names.
  - In each census X run named:
    - `census_reported.jsonl`, to check that the run finished at that version's commit;
    - `pairing.jsonl`: every line is parsed, and only the lines of the wanted k are kept. Census X writes a k's pairing line before the draw's checks (attempt, task id, plant fields, fingerprints and version), so the file holds no census result;
    - `timing.jsonl`, only when a wanted k has no draw folder in any run of its version, and then that file of each run of that version. Besides the "no clean draw" lines, the file holds one line for each checked draw, with its census result. The writer reads the file as text and parses only the lines that contain the JSON string "no clean draw". Every other line, each draw's result among them, is passed over unparsed.
  - For each wanted k, it builds the path of the k's draw folder itself in each run of its version, and checks only whether that folder exists. So no cell folder is listed. It lists the one draw folder to find its attempt folder, and there reads `SHA256SUMS`, `task.pkl` and `r1/`. It checks that `census.json` exists without opening it.
  - It never opens `census.json`, `draw.json`, `datasheet.json`, `run.json` or `census_x-output.txt`. It parses no census result, unpickles nothing and draws nothing.
- **1.5 What it checks, before anything is written** (`PREREG-H3B.md` 7.1, item 5):
  - each draw's `task.pkl` and every `r1/` file against the `SHA256SUMS` that census X wrote when it drew the task;
  - the k's pairing line (attempt, task id, version, archetype) against the draw and against its scope line.

  A draw is written and marked `plant_as_scope: false` when its control or drive differ from its scope line, and also when, at HEAD, its attempt differs from the scope line's (`e3_manifest.py`, lines 463-464). A draw whose archetype differs from its scope line (HEAD's plant fields) stops the writer with exit 3, at either version, before anything is written. At 0bc65c2, H3a 5.9.3 treats such a difference as a pairing difference to report. So the operator gives that case to the owner as a known 5.9.3 case.
- **1.6 What it writes and prints.**
  - It writes only into a new folder, `D:/worldparts-data/avmin/reported/<run>`, and refuses if that folder exists. There it writes:
    - for each draw, a folder `k<k, five digits>.<head or 0bc65c2>`, with copies of `task.pkl` and `r1/`, their `SHA256SUMS` lines and `e3_draw.json`;
    - the manifest `e3-draws-manifest.json` (schema `h3b-e3-draws/1`), with the scope file's plant fields, the pairing facts (attempt, the draw's own plant fields, `plant_as_scope`), the source paths and every input's SHA-256, but no census result;
    - the run record `e3_manifest.jsonl`;
    - in the second run only, `SUBSAMPLE-EXT.json`.
  - It writes nothing in the census folders.
  - It prints counts of draws (subsample draws at each version, replacement draws at HEAD), "<count> pairs with no clean draw" (an H3a draw-status count; H3a 5.9.2), the manifest's SHA-256, and the two values of the stage-1 config (`e3_draws` and `subsample_ext`). It prints no census result.
  - On a stop, its error line names the k, the version and source paths.
  - All of this is fine after unsealing. In the run log the operator logs the writer's exit code, the run name, the manifest's SHA-256 and the draw counts. The no-clean-draw count and any error line go to the owner only, not into the run log. The operator passes the counts, the no-clean-draw count among them, to the owner with the two config values. The owner passes them to the owner's session for the stage-1 run loop.
- **1.7 The second run: the replacements at HEAD.**
  - **Only if n is at least 1** (2.3). If n = 0, there are no files of 2.6-2.9 and no second run.
  - **When.** When this command, run from `$H`, shows for census X 0 failed and 0 not finished, after any retry of brief step 19 with this root and jobs file:

    ```
    cd $H
    $PY seal.py counts D:/worldparts-data/census/h3a-repl --jobs JOBS-H3A-REPL.json 2>/dev/null
    ```

    A second failure goes to the owner, and the second run waits. If `JOBS-H3A-REPL.json` has no census X job (2.7), the second run comes right after the first. If a -b file has replaced `JOBS-H3A-REPL.json`, its name stands in this line and this paragraph (2.8, "The -b rule"). The pre-run checks of 1.1 come first, as for 1.3.
  - **Its command line** is the first run's, with every census run folder of the first run, and with these changes:
    - `--replacements REPLACEMENTS-E3.json --replacements-sha256 <its SHA-256>` (2.9);
    - one more `--census-run head=`, the replacements' own census X run at HEAD (2.7), exactly when `JOBS-H3A-REPL.json` has census X jobs. No other folder is added. Every F3/G-ind template has a single chunk at HEAD, and 1.3 already names those of j0, j2, j3 and j6, the only templates that a replacement k (k mod 8 in {0, 2, 3, 6}; 2.7) can fall in;
    - `--scope <the latest scope file> --scope-sha256 <its SHA-256>` in place of `SCOPE-H3A.jsonl` and its SHA-256, where the latest scope file is the one of 2.5 that the walk read, if it is not `SCOPE-H3A.jsonl`;
    - `--run e3-draws-s1-rep` in place of `--run e3-draws-s1`.

    These folders are fully known once `JOBS-H3A-REPL.json` is built. So the run operator writes the whole command line, every folder named, into the command file `E3M-RUN2-H3A.txt` in `$H`, and commits and pushes it (2.7). It names closed folders and job names, so it is kept out of this file ("What it changes"). Before the commit, the operator checks the command file against 1.3's line (in `build_repl.py`, or as a diff) and logs the check: it must equal 1.3's line with exactly the four changes above and no other. If it does not, nothing is committed and the owner is told. The addendum fixes its SHA-256 (2.9). Before the run, the operator checks the file against that SHA-256. The line in that file is the one that runs.
  - **Its output.** The newer manifest holds every draw and replaces the first one in the stage-1 config. The `subsample_ext` SHA-256 that this run prints must equal that of `SUBSAMPLE-EXT.json` in the addendum. If it does not, the operator stops and tells the owner.
- **1.8 If it stops.**
  - Every refusal (exit 2), hash mismatch (exit 3) or crash (exit 1) goes to the owner, and nothing the run wrote is used.
  - A re-run is made only on the owner's word, by one rule. If `D:/worldparts-data/avmin/reported/<run>` exists, it uses the fallback name, with the command line otherwise unchanged: `--run e3-draws-s1b` for 1.3, and `--run e3-draws-s1-rep-b` for 1.7. Otherwise it re-runs the same line.
  - Why: a stop in the write phase comes after the run folder and its run record exist (`e3_manifest.py`, `write_run`), so a re-run under the same `--run` would be refused as existing. A stop before the write phase writes nothing. The writer's exit-3 identity check (1.1) is one of these: it comes before the run folder is created (`e3_manifest.py`, lines 522-526).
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
- **2.4 The walk.** Read the order's k one at a time, starting just after the last subsample k, with the plant fields of the latest scope file (2.5):
  - status `no clean draw`, an unsupported plant (H3a's `supported` is false, or `plant_type` gives none of the five types), or a type that is not kept: skip the k and list it with the reason;
  - status `ok` and a kept type: take the k;
  - any other status: stop the walk and tell the owner (as H3a 6.5.4);
  - stop when n k have been taken.

  The i-th k taken replaces drop i. Batch 0 already holds 0-based positions 26-59 of the order, the 34 k after the last subsample k, which is at position 25 (the run operator's second check). So the walk may take all n k in batch 0.
- **2.5 The scope batches after batch 0.** Only batch 0 has scope records. H3a's batch rule (`AVMIN-H3B-FROZEN.md` 6.3, after H3a 6.5.8) scopes the next batch of the E3-sub order until the walk has taken n k.
  - **The batches.** Batch I covers the k at 0-based positions 60I to 60I + 59 of the order (H3a 6.5.3): batch 1 is positions 60-119, batch 2 positions 120-179, and so on to batch 6, positions 360-419. Each is scoped as batch 0 was, with H3a's own commands. Its one job, `scope-b<II>`, writes one output, the pairing file `D:/worldparts-data/census/h3a-scope/batch-<II>-pairing.jsonl` (1.2). Here I is the batch number, II the same number in two digits, and II-1 the number of the batch before it, in two digits.
  - **The admitted files.** Brief rule 7 admits these six jobs files, by this amendment:
    - `SCOPE-JOBS-01.json`, SHA-256 `c0a892f62a3e05a0119dfacc54fb873b0796b014af5961202ef1279af84bc92c`;
    - `SCOPE-JOBS-02.json`, SHA-256 `7fc66271282c2b0c1393b3e0085d67825d6b67de6fb390f21d2e7ef6a5582d3a`;
    - `SCOPE-JOBS-03.json`, SHA-256 `8ff8e87912852f6a3aa80e3716343d34516cdf404b4f160ace63f444f55a9ffa`;
    - `SCOPE-JOBS-04.json`, SHA-256 `2be9599bfe9ee3ec0106eb70c2ace15960e180832bd65140c9aad0d0f87cb579`;
    - `SCOPE-JOBS-05.json`, SHA-256 `645c1d15de3119abe15f5140d5bd82dd51507d453be9f0ad3bcf343082aba1f6`;
    - `SCOPE-JOBS-06.json`, SHA-256 `4a22cd657f0c1dd5f6abcc722484928afa2dc6594ec9b2d5b659af9c767a6f47`.

    Their bytes are deterministic. The operator built them on 2026-10-22 into scratch, from `$H` with the brief's `PY` and the committed `KLISTS-H3A.json`. Built the same way, `SCOPE-JOBS-00.json` gives `fffef2f426f84c79ef5311f2b645bfec34706dff618b9fd755a413fa726c1ac8`, equal to the committed file. So no batch up to 6 needs an addendum. Brief step 13's condition for batch 1 (only when subsample exits 2) does not apply to these six files: they serve H3a 6.5.8's replacements. These values admit only these six files, not a -b file that replaces one of them (2.8, "The -b rule").
  - **When.** Only the run operator runs them, before unsealing, one batch at a time and in order. Batches 1 and 2 may be scoped as soon as this amendment is in force (Fri Oct 23), before the walk needs them. Since batch 0 already holds 34 k after the last subsample k (2.4), they may turn out not to be needed. Batches 3 to 6 run only when the walk needs them, on the owner's word. The walk still reads in order, so scoping a batch early changes nothing that it takes.
  - **The steps,** run from `$H` for each batch I:

    ```
    cd $H
    $PY build_jobs.py scope --klists KLISTS-H3A.json --batch <I> --out SCOPE-JOBS-<II>.json
    sha256sum SCOPE-JOBS-<II>.json        # must equal the value above; log, commit and push before it runs
    ```

    Before the start: brief step 16.1 (ask whether an H3b run is going; if so, its `PAUSE` first) and the checks of brief step 16.2, with `SCOPE-JOBS-<II>.json` and `KLISTS-H3A.json` in its sha256sum line. Start it with brief step 12's PowerShell block, with `SCOPE-JOBS-<II>.json` in place of `SCOPE-JOBS-00.json`. Keep its runner folder (`D:/worldparts-data/census/h3a-scope/runner`), `--work D:/worldparts-data/census/h3a-work` and console `D:/worldparts-data/census/h3a-scope/runner/console.txt`. Follow step 12's items 1-3: the pid from `POOL.json`; on a failure, one retry, then classify and stop, telling the owner. Then:

    ```
    $PY seal.py counts D:/worldparts-data/census/h3a-scope --jobs SCOPE-JOBS-<II>.json 2>/dev/null     # until 'other: 1 finished, 0 failed, 0 not finished' and 'runner alive: no'
    ```

    After each batch I, one plant-field file of batches 00 to II, `SCOPE-H3A-REPL-b<II>.jsonl`, checked against `SCOPE-H3A.jsonl` before it is committed:

    ```
    $PY klists.py scope-extract --out SCOPE-H3A-REPL-b<II>.jsonl D:/worldparts-data/census/h3a-scope/batch-00-pairing.jsonl [... each batch up to] D:/worldparts-data/census/h3a-scope/batch-<II>-pairing.jsonl 2>/dev/null
    grep -Fxf SCOPE-H3A.jsonl SCOPE-H3A-REPL-b<II>.jsonl | cmp - SCOPE-H3A.jsonl     # prints nothing: the batch-00 lines equal SCOPE-H3A.jsonl
    grep -Fxf SCOPE-H3A-REPL-b<II-1>.jsonl SCOPE-H3A-REPL-b<II>.jsonl | cmp - SCOPE-H3A-REPL-b<II-1>.jsonl     # for I of 2 or more: prints nothing, b<II> keeps b<II-1>'s lines
    wc -l < SCOPE-H3A-REPL-b<II>.jsonl    # prints 60 times (I + 1), the number of batches
    sha256sum SCOPE-H3A-REPL-b<II>.jsonl  # log, commit and push
    ```

    `scope-extract` sorts the lines of all batches by k, so batch 0's lines are spread through the file, not a prefix; the `grep` lines pick them out. If a -b file has replaced the file of II-1, the -b file stands in the second `grep` line. If a check fails, the operator stops and tells the owner. Each batch gets a new file because `scope-extract` refuses an existing output file and brief rule 8 forbids editing a committed file.
  - **The latest scope file** is the `SCOPE-H3A-REPL-b<II>.jsonl` with the highest II, which holds every batch scoped so far, or `SCOPE-H3A.jsonl` if none has been made. If a -b file has replaced the file of that II (`SCOPE-H3A-REPL-b<II>-b.jsonl`; 2.8, "The -b rule"), the latest scope file is that -b file. A -b file of a lower II is never the latest: the file of the highest II is extracted from the pairing files of all its batches, not from an earlier scope file. The walk (2.4), the writer's second run (1.7) and the addendum (2.9) read the latest scope file. No batch is scoped after the walk has taken n k, so the latest scope file is the one the walk read.
  - **Hand-over.** The operator hands over each `SCOPE-H3A-REPL-b<II>.jsonl` with its SHA-256, as a file in the hand-over folder, and the walk reads the latest. `SCOPE-H3A.jsonl` itself does not change.
  - **More batches.** If batches 0 to 6 do not give n kept k, each further batch (I = 7, 8, ...) runs only after its `SCOPE-JOBS-<II>.json` SHA-256 is fixed in a dated addendum to this amendment, merged before it runs. The walk does not end with fewer than n replacements. There is no departure from H3a 6.5.8 here.
- **2.6 The two files of the walk.** The owner's session writes them. They are all that the H3b side supplies for the replacement jobs (2.7). Neither holds a local path.
  - `REPLACEMENTS-E3.json`: `{"replacements": [{"k": K, "replaces": K0}, ...]}`, in the order taken, written as H3a's `klists.py` `file_bytes` writes JSON (indent 1, ASCII, a final newline). It is the R.json that the writer and `paper/h3b/e3_analyses.py --replacements` read.
  - `SUBSAMPLE-EXT.json`: the replacement k in the subsample's layout. Its bytes are those that the writer's `ext_bytes` gives for `SUBSAMPLE-H3A.json` and `REPLACEMENTS-E3.json`, so the writer's second run (1.7) writes the same bytes. To produce them, the owner's session imports the writer's module from a detached opsbench worktree at 1bb1760. As built, `ext_bytes` copies `scope_sha256` from `SUBSAMPLE-H3A.json` even when the second run names another scope file, and its `note` names the writer. Both stay as built, since the second run must write the same bytes.
  - **Checked on the real files.** Before handing the two files over, the owner's session runs the writer's own functions on them, with no census path: `load_klist` on `SUBSAMPLE-H3A.json` (block E3-sub, its SHA-256) and on `SUBSAMPLE-EXT.json` (its own SHA-256); `check_k` for each replacement k; and `load_scope`, `scope_type` and `load_replacements` on the latest scope file, which 1.7 names, as the second run's plan does. None may refuse.
- **2.7 The jobs file, `JOBS-H3A-REPL.json`.**
  - **Who builds it.** The run operator builds, checks, commits and pushes it. The owner's session never writes it, so that the jobs file and its census-k commands are built by the run operator, not in H3b work. Building jobs files is the operator's job, as in brief steps 12 and 14.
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
  - **The build.** The operator writes the build and checks 1-5 below as one script, `build_repl.py`, commits and pushes it in `$H` with its SHA-256 logged, and runs it from `$H` as `$PY -B build_repl.py`. The brief's `PY` runs with -I, which leaves `$H` off `sys.path`, so the script puts its own folder first on `sys.path`, as `build_jobs.py` does (its line 32). The -B keeps `__pycache__` out of `$H`. The script opens no closed folder and runs nothing on a census k: it only writes the jobs file and its copy, and checks them. Its refs are written as the jobs builder writes them: `KLISTS-H3A.json` and `SUBSAMPLE-EXT.json`, each with its SHA-256. The census X pair comes first, if there is one, then the screen pairs in the order taken. The file's bytes are those that `klists.py`'s `file_bytes` gives for the list of jobs.
  - **Its checks, before the commit.** None needs H3b content. If one fails, nothing more is committed, the owner is told, and a fix follows the -b rule (2.8).
    1. `build_jobs.accepts` gives no complaint for any job, with `SUBSAMPLE-EXT.json` as the subsample.
    2. The job names are unique, and none is a job name of `JOBS-H3A.json` or `JOBS-H3A-FULL.json`.
    3. The k checks of 3.3.5 above.
    4. The two files of 2.6: `SUBSAMPLE-EXT.json`'s "sub" equals the k of `REPLACEMENTS-E3.json`, in order. The "replaces" values are distinct, lie in `SUBSAMPLE-H3A.json`'s "sub", and are in subsample order. Each replacement k has a scope record with status ok in the latest scope file, and `klists.py`'s `supported()` is true for it.
    5. The census X jobs: the `--k` of each equals exactly the replacement k that are not in the X sample. These k are computed separately from the build, by `sealed_jobs`' rule: the k of `SUBSAMPLE-EXT.json`'s "sub", in order, that are in none of `KLISTS-H3A.json`'s `e3_x` lists `F3/G-ind|j0` to `F3/G-ind|j7`. This is not a call to `build_jobs.sealed_jobs`: with `SUBSAMPLE-EXT.json` it raises `KeyError` at `full_gate_k`, and it would name the pair -sub-c01. If there are no such k, there is no census X job. Why: `build_jobs.accepts` and the wrappers admit any k that `SUBSAMPLE-EXT.json` lists. So a census X job that wrongly held a replacement k from the X sample would draw a reported draw again (brief rule 7: "never regenerate a reported draw").
    6. The runner's `--dry-run`, with its runner folder and its work folder both in scratch. It is a separate PowerShell line, run after the script, not part of it. The dry run checks only the file's form (keys, names, cwd), not the k rule, the digests, the interpreter or the output roots. It opens `DONE.json` under its runner folder for every job and reads the work folder's control files, so neither folder may be a closed one. `<SCR>` is the brief's `SCR`, written out:

    ```
    (PowerShell) $env:PYTHONPATH = "C:/Users/raimo/world-model/_work/opsbench-h3a"; Set-Location $env:PYTHONPATH; & D:/worldparts-data/mutation/venv-branch/Scripts/python.exe -P research/courtesy_run.py C:/Users/raimo/world-model/_work/h3a-run/opsbench/paper/h3a/JOBS-H3A-REPL.json <SCR>/repl-dry/runner --workers 3 --active-workers 1 --work <SCR>/repl-dry/work --dry-run
    ```

  - **Commit and hand-over.** Then the operator commits and pushes in `$H` on `claude/h3a-run`, and logs the SHA-256 of each: `JOBS-H3A-REPL.json`, its placeholder copy `JOBS-H3A-REPL-PLACEHOLDERS.json` (below), and the command file `E3M-RUN2-H3A.txt` of 1.7. All of them stay in `$H`, committed, so that brief step 16.2's clean status holds at the replacement runner's start (2.8). The operator hands over, as files in the hand-over folder:
    - the SHA-256 of `JOBS-H3A-REPL.json`, of the copy, of the command file and of `build_repl.py`;
    - the copy and the command file;
    - the expected CPU of the jobs (2.8).

    The H3b side logs each read of these files as a known hit ("What it changes").
  - **The placeholder copy.** `JOBS-H3A-REPL-PLACEHOLDERS.json` is the jobs file with each local path string replaced by a token, so that a reader without the local paths can check the jobs file by its SHA-256. It is kept out of this file and out of the addendum, which fixes its SHA-256 (2.9).
    - The tokens are fixed here, and applied longest string first:
      - `<H>` for `C:/Users/raimo/world-model/_work/h3a-run/opsbench/paper/h3a` (`$H`);
      - `<VENV-PYTHON>` for `D:/worldparts-data/mutation/venv-branch/Scripts/python.exe` (the venv interpreter);
      - `<FROZEN>` for `C:/Users/raimo/world-model/_work/opsbench-h3a` (H3a's frozen worktree);
      - `<CENSUS>` for `D:/worldparts-data/census` (the census root).
    - No token occurs in the jobs file (checked).
    - The copy is the jobs file's bytes with every occurrence of each string replaced by its token. It contains no `C:/`, `D:/`, `C:\` or `D:\` (checked). If this check fails because the jobs file names another local path string, the operator stops and tells the owner; a further token is then fixed in the addendum (2.9).
    - Replacing each token by its string gives the jobs file's bytes again. The operator checks this by the SHA-256.
    - What stays in the copy: the closed folder's name in the `--out` paths, the job names and the census k.
- **2.8 Running them.**
  - **When.** After unsealing (H3a 7.7; OWNER-29): only after brief steps 23.1-23.2 are done and logged, and the addendum is merged. Then the runner starts on the owner's word, after brief step 16.1 (ask whether an H3b run is going; if so, its `PAUSE` first) and the checks of brief step 16.2. The owner gives the word in H3b's stage-1 window (`PREREG-H3B.md` 11.1, step S1.2); the operator needs no H3b text for it.
  - **With what.** H3a's runner, `research/courtesy_run.py` as frozen (opsbench c009b9e), from H3a's frozen opsbench worktree (H3a 10.3). It has its own runner folder, `D:/worldparts-data/census/h3a-repl/runner`, outside the closed folders. It does not reuse the sealed run's runner folder: that would overwrite the ended sealed runner's state, log and console, and add runner files that show as changed or extra against the final manifest.
  - **Before the start**, the checks of brief step 16.2, with `JOBS-H3A-REPL.json`, `KLISTS-H3A.json` and `SUBSAMPLE-EXT.json` in the sha256sum line (each equal to its logged value).
  - **The start**, in the form of brief step 23.3 (PowerShell): the block "The start of 2.8" at the end of this item. It stands at the left margin, outside this list, so that its closing `'@` starts its line in the raw file too, as PowerShell requires.
  - **Checking it**, as in brief step 16.4, with this command from `$H`:

    ```
    $PY seal.py counts D:/worldparts-data/census/h3a-repl --jobs JOBS-H3A-REPL.json 2>/dev/null
    ```

    A failed job is retried and classified as in brief step 19, with this root and jobs file. The counts are reported as post-H3b runs (H3a 6.5.8).
  - **Stops, restarts and retries.**
    - A replacement runner stopped on the owner's word for the full gate (item 3), or not yet started when the full gate started, starts with the block "The start of 2.8" (after the checks of brief step 16.2, and with a new pid), on the owner's word, after the full gate's runner has ended or has been stopped.
    - One that stopped otherwise, for example in a PC restart, is restarted as in brief step 20. Restarts and retries follow brief steps 19.1 and 20 with that block, with `--retry-failed` added to the runner's arguments for a retry.
    - The check after the runner (below) and the extension of brief rule 9 and H3a 10.3 apply after the runner's last end.
  - **The work folder.** The runner takes the lock on the work folder `D:/worldparts-data/census/h3a-work`, as the full gate's runner does. So the two never run at once: a second runner exits 3 (PoolBusy). Item 3 orders them. The replacement runner yields as the full gate does (H3a 9.6.2): a `PAUSE` file in the work folder pauses it, as it pauses the full gate. H3b's stage-1 loop keeps itself and this runner from running at once, as it does with the full gate (its `--other-work` option and the runners' `PAUSE` files; `PREREG-H3B.md` 11.3, item 2).
  - **Where it writes.** The jobs' outputs go into the sealed folder (2.7), because the frozen wrappers accept no other root. Only the runner's own files go into `h3a-repl/runner`. This extends H3a 7.2, which says that only the sealed runner's jobs write in the sealed folder, to these jobs, after unsealing. It extends 7.2's second paragraph, on the census code's writes to the exports' deadband caches, to the replacement census X jobs in the same way. As H3a 6.5.9 says of the x-sub job, the replacement census X results serve only the X-by-Y table and never enter the weighted X estimate.
  - **The check after the runner.** After the replacement runner's last end, the operator runs this from `$H`, and logs it:

    ```
    cd $H
    $PY seal.py verify D:/worldparts-data/census/sealed-h3a <the final manifest of brief step 21> --since --jobs JOBS-H3A-REPL.json 2>/dev/null; echo "exit $?"
    ```

    The first path is the sealed folder, written out. `<the final manifest of brief step 21>` is a placeholder, defined here. It stands for the path where brief step 21 wrote the final manifest, the file `MANIFEST-H3A-20261021T172755Z.sha256` (SHA-256 `ebacacd529c818c8c34f341439327c10e8a2fcfc15c8494c28be8c6d688b9d49`, as handed over on 2026-10-22), and not for step 23.2's copy of it (23.2 only copies it). The run operator writes out the path where brief step 21 wrote it. Before the line runs, the operator checks with `sha256sum` that the file at that path has the SHA-256 above. This comes after brief steps 23.1-23.2, and brief rule 1 binds only before unsealing. If the SHA-256 differs, the operator stops and tells the owner. `--since` is a flag, and the manifest is the second positional argument. With `--jobs JOBS-H3A.json` instead, the new folders would belong to no job and count as extra. The line must print "... 0 missing, 0 changed, 0 extra ... -> OK" with exit 0. The operator logs only that summary line. It runs without `--names`, so it prints only the summary, even on a difference. On DIFFERS, the operator runs the same line again with `--names` and gives the names to the owner only, never to the run log. Any difference goes to the owner.
  - **Files and worktrees.** Each new file of this amendment goes in `$H` on `claude/h3a-run`, and is committed and pushed, with its SHA-256 in the run log, before it is used: `SCOPE-JOBS-<II>.json`, `SCOPE-H3A-REPL-b<II>.jsonl`, `REPLACEMENTS-E3.json`, `SUBSAMPLE-EXT.json`, `build_repl.py`, `JOBS-H3A-REPL.json`, `JOBS-H3A-REPL-PLACEHOLDERS.json` and `E3M-RUN2-H3A.txt`. None stays uncommitted in `$H`, so brief step 16.2's clean status holds. Before each runner start, the operator runs the checks of brief step 16.2. The files stay unchanged until the replacement runner has ended, the check above is logged, and the writer's second run (1.7) has ended. Brief rule 9 and H3a 10.3 (keep the run worktree and the frozen worktree) hold until the latest of the full gate's end, the replacement runner's end (with the check above logged) and the end of the writer's second run, which reads its files from `$H`.
  - **The -b rule.**
    - **The fix.** A fault found in a committed file before the addendum is merged is fixed with a new file, suffixed -b before its extension (for example `JOBS-H3A-REPL-b.json`, or `SCOPE-H3A-REPL-b02-b.jsonl` for `SCOPE-H3A-REPL-b02.jsonl`). It is committed and pushed beside the old one, with its SHA-256 in the run log, before it is used. The addendum names the file that runs. A fault found in a -b file goes to the owner.
    - **Its reach.** From then on, the -b file replaces the old one wherever this amendment names the old one: every rule, check, list and command line is read and run with the -b file's name in its place, and the old file is not used again. For `JOBS-H3A-REPL.json`, this covers 1.7's trigger (its counts line and its "no census X job" condition), 2.7's checks (the dry run among them), 2.7's hand-over, and in 2.8 the sha256sum line of brief step 16.2, the block "The start of 2.8", the counts line and the verify line. For a `SCOPE-H3A-REPL-b<II>.jsonl`, the definition of the latest scope file (2.5) says which file is read.
    - **What comes with it.** A -b jobs file comes with a -b placeholder copy. A -b file of a file that another committed file names comes with a -b file of each file that names it: for example, a -b `SUBSAMPLE-EXT.json` comes with a -b jobs file and its -b copy, and a -b `REPLACEMENTS-E3.json` or latest scope file with a -b command file. The writer's output names (1.6) are not renamed.
    - **A -b scope jobs file.** 2.5's SHA-256 values admit only the six files named there. So a -b file of a `SCOPE-JOBS-<II>.json` (`SCOPE-JOBS-<II>-b.json`) runs only after its own SHA-256 is fixed in a dated addendum to this amendment, merged before it runs, as for the further batches of 2.5 ("More batches"). Brief rule 7 then admits it. It keeps the job name `scope-b<II>` and its output name, so if the faulty file ran, the runner counts the job as done. The addendum that admits it also fixes its runner folder and its output.
  - **Expected CPU.** There are 2n screens, one for each replacement k at each version, and, if some replacement k are not in the X sample, two census X jobs. By `build_jobs.py`'s cost model (`SCREEN_S`; H3a 9.1), a double-fault station's two screens take about 2.5 CPU-hours (4,237 s at HEAD and 4,613 s at 0bc65c2, 8,850 s in all), a single-fault station's about 0.1 CPU-hours and a train's about 0.2. The addendum gives the total by type, from that cost model and never from the CPU of a sealed or scope job, so that S1.2 can be planned.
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
  - the SHA-256 of each `SCOPE-H3A-REPL-b<II>.jsonl`, and which is the latest scope file, the one the walk read (2.5);
  - the bytes and SHA-256 of `REPLACEMENTS-E3.json` and `SUBSAMPLE-EXT.json` (2.6);
  - from the run operator: the SHA-256 of `JOBS-H3A-REPL.json` as committed and pushed, of its placeholder copy, of the command file of 1.7 and of `build_repl.py` (2.7). Neither the copy nor the command line is printed in the addendum ("What it changes");
  - the expected CPU of the replacement jobs, by type, from `build_jobs.py`'s cost model (2.8);
  - the run operator's check of the addendum against H3a. It covers the H3a side only: the kept types and the type column of the walk's table are not checked (brief rule 4).

  If n = 0, the addendum says so and gives only the walk's table and the kept types: there are no files of 2.6-2.9 and no second run.

**3. The full gate.** Its jobs are the ones H3a fixed: `JOBS-H3A-FULL.json` (SHA-256 `f650d4bc520fde500c29b054d121c3dcfb793624f80339ac1b95f0e9d69b6ed7`, as handed over), unchanged.

- **The trigger.** This item replaces only the trigger of brief step 23.3, which starts the full gate right after unsealing. The full gate starts after unsealing (H3a O5b and 7.7), on the owner's word, after stage-1 step S1.5, E3 W at HEAD (`PREREG-H3B.md` 11.3, item 2), under H3a 9.6.2 (the full gate yields first). The owner's session tells the owner, who tells the run operator. The rest of step 23.3 stands. This is consistent with H3a 6.6.6, 7.7.3 and 9.3.5, which require only that the full gate start after unsealing: this item fixes when after unsealing.
- **After the replacement runner.** The full gate starts only after the replacement runner of 2.8 has ended, or has been stopped on the owner's word, or has not been started. A replacement runner that was stopped, or not yet started, then starts only as 2.8 says ("Stops, restarts and retries"). Both runners take the lock on the work folder, so a second runner exits 3 (PoolBusy), into a console nobody reads. The replacement screens may still be running when the word comes: a double-fault station's screen takes about 4,200-4,600 s at each version (2.8). If n = 0, there is no replacement runner, and this condition does not apply.
- It needs no new program. No replacement k gets a full-gate job.

**4. The new files in H3a's reading rules** (H3a 7.3.2 and 7.6.3). These files are read before H3b, or handed to the H3b side:

- `SCOPE-JOBS-01.json` to `SCOPE-JOBS-06.json`, and any further `SCOPE-JOBS-<II>.json` of 2.5;
- each `SCOPE-H3A-REPL-b<II>.jsonl` (2.5);
- `REPLACEMENTS-E3.json` and `SUBSAMPLE-EXT.json`;
- `JOBS-H3A-REPL.json` and its copy `JOBS-H3A-REPL-PLACEHOLDERS.json`;
- the command file of 1.7, `E3M-RUN2-H3A.txt`, and the build-and-check script `build_repl.py` (2.7);
- any -b file of 2.8 that replaces one of these.

They are added to the list files of H3a 7.3.2. `seal.py` is not changed. Its skip set is a pattern frozen in `seal.py` (`ALLOWED_READS`). The run operator's second check found that it already skips `JOBS-H3A-REPL.json` and its copy, but not `SCOPE-JOBS-0I.json`, the replacement scope file (then one file, `SCOPE-H3A-REPL.jsonl`), `REPLACEMENTS-E3.json` or `SUBSAMPLE-EXT.json`. The third check gave the fact for the whole list: of these files, the frozen pattern skips only `JOBS-H3A-REPL*.json` (so also its -b file and its placeholder copy), and, as for `SUBSAMPLE-H3A.json`, only in Read, Grep and Glob calls. The scan runs as frozen, and the operator reports every hit by file and line. A hit in a read of any file of the list above, of this file (`AMENDMENTS-H3A.md`, its addendum included) or of the run operator's companion file of 2026-10-22 (`OPERATOR-AMEND2-EXACT-LINES-20261022.txt`) is set aside when the hits are examined in the H3b record (7.6.3), whether or not the pattern skips that file. This covers `E3M-RUN2-H3A.txt`, `build_repl.py`, each `SCOPE-H3A-REPL-b<II>.jsonl` and every -b file. The H3b side has read this file's drafts and the companion file since 2026-10-22. It lists its reads of them before the final scan. This rule is in force from this amendment's merge. The hits are examined after the merge, at the final scan, so the rule covers those earlier reads too.

**Checked against H3a.**

- **The first review.** On 2026-10-22 the run operator reviewed the draft at research commit 6261120 (`AMENDMENTS-H3A.md` SHA-256 `b102cdaf071bf972a57766cbe45d7008817a5bd049ee12b2679358d4a09fbc76`). The review checked it against `PREREG-H3A.md`, the operator brief, the H3a scripts and list files, the writer at 5376964, and the frozen wrappers and runner at opsbench c009b9e. It is in `OPERATOR-COMMENTS-AMEND2-20261022.txt` (SHA-256 `d8ad3bbdd501b72ea2355cb236d63c384e6437b95af1260c80d3c2cbaa5b91c3`), with the exact lines in its companion, `OPERATOR-AMEND2-EXACT-LINES-20261022.txt` (SHA-256 `b2dfa49546a2bab107838b9267399239625f90541628909453ac1fb534dd9343`). This text is revised to every item of that review. The review checked the writer at 5376964; this amendment pins 1bb1760, which has the same bytes (1.1).
- **The second check.** The run operator then checked the revision at research commit 762ef70 (`AMENDMENTS-H3A.md` SHA-256 `0add91aaf122423cdf18948cb9223c407be86408508bf53c440f1fd5d7011c21`) against the same sources, the writer at opsbench 1bb1760, `seal.py`, and the first review. It found no blocker. It is in `OPERATOR-CHECK2-AMEND2-20261022.txt` (SHA-256 `520b8bd507a59996eb59bdb256f28f5f87a2bd60af5a479a95301721d7976f69`), and this text is revised to every item of it (C1-C13 and m1-m16).
- **The third check.** The run operator then checked the diff from 762ef70 to bd8f586 (`AMENDMENTS-H3A.md` SHA-256 `1ab2a8b8e7036647e39433395fe91e3686764b2e65b1adf68173cdd5b5273327`) against the second check, the record, the brief, the H3a scripts and list files, `seal.py` and the writer at 1bb1760, and tested the commands concerned. It found no blocker, and every point of the second check fixed; `seal.py scan --mode embargo` on bd8f586 gave 0 hits. It is in `OPERATOR-CHECK3-AMEND2-20261023.txt` (SHA-256 `1742e70f2049782d84c67cee40816a7a24b9fe272e30b79767832010e1f7b8ba`), and this text is revised to every item of it: the two to fix before the merge (D1, the merge check, and D2, stops and restarts) and the 15 minor ones (e1-e15).
- **What the checks cover.** They cover the H3a side only. The H3b references (OWNER-*, TODO-*, `PREREG-H3B.md`, `AVMIN-H3B-FROZEN.md`, S1.2, S1.5) were not checked (brief rule 4). The five files that the writer loads (1.1) were hashed, not read. So the claims that rest on them are the owner's: the git commands that the writer starts, that it needs only the standard library, `KEPT`, `plant_type` and `OWN_FILES`. Part of S12, the writer's functions run on the real `SUBSAMPLE-H3A.json`, was done on 2026-10-23, before the merge (1.1, "The result"); the rest, on the walk's files, comes on Sat Oct 24, before the hand-over (2.6).
- **The merge.** The merge changes only the paragraph below that ends "[Fri Oct 23.]". The result of 1.1's check on the real subsample file is recorded in 1.1 before the run operator's last check, so that check covers it. Before the first run that this amendment governs (a scope batch of 2.5 or the `--help` line of 1.1), the operator fetches the merge, logs the merge commit and the merged file's SHA-256, and checks that the merge changes only that paragraph. The lines name the run worktree with `git -C`: the brief's line that starts each Bash call ends in `cd "$H"`, and from `$H` the pathspec below matches nothing, so the diff would print nothing and exit 0.

  ```
  git -C C:/Users/raimo/world-model/_work/h3a-run fetch origin
  git -C C:/Users/raimo/world-model/_work/h3a-run show <merge>:opsbench/paper/AMENDMENTS-H3A.md | sha256sum
  git -C C:/Users/raimo/world-model/_work/h3a-run diff <checked> <merge> -- opsbench/paper/AMENDMENTS-H3A.md
  ```

  `<checked>` is the research commit that the run operator's last check before the merge covered, and `<merge>` is the merge commit. The diff must show a change to that paragraph and nothing else. Any other difference, or an empty diff, is a stop-and-ask.

**The run operator's check before the merge.** Before the merge on Fri Oct 23, the run operator checks this revision against `PREREG-H3A.md`, and the owner records the result here. The result: the run operator's fourth check, of the diff from bd8f586 to 7d7fddb (`AMENDMENTS-H3A.md` SHA-256 `8959c87b8538be95e05a0500f0790117e324242fbe1cb890aba9598011c73fbc`, 68,605 bytes), is clean. It is in `OPERATOR-CHECK4-AMEND2-20261023.txt` (SHA-256 `01bb39a4c1376128d10b7585eb2827a6826e4274acfdfc94580b2517294325a2`, written 2026-10-23T04:06:12Z). It found no blocker and no point to fix before the merge, every point of the third check (D1, D2 and e1-e15) fixed, and 0 hits in `seal.py scan --mode embargo` on 7d7fddb. So `<checked>` for the merge check is 7d7fddb. Its minor points do not change this text before the merge. The run operator's readings of its own steps (f1-f5) stand. The wording points (f6-f12) go into the addendum of Sat Oct 24 (2.9). [Fri Oct 23: recorded by the owner.]

**Nothing else changes** beyond the changes listed at its start ("What it changes"): no k list, block, cap, job of `JOBS-H3A.json` or `JOBS-H3A-FULL.json` or its order, rule for reading the runs, or sealing rule.

---

**2026-10-24, addendum to amendment 2: the walk's values (item 2.9) and wording points of the fourth check** (owner's approval of 2026-10-22, "H3a amendment 2", item 2.9; `PREREG-H3B.md` 3.7 item 4, TODO-7, TODO-8 and TODO-31). Drafted on Sat 2026-10-24 (UTC), after the precondition's final check and the walk, before the H3b freeze and before unsealing. It gives the values of item 2.9, in that item's order, and the fourth check's wording points f6-f12 as dated changes. It is merged before the H3b freeze and before any run that uses its values.

- **Kept types (2.1).** The precondition's final check (TODO-8: `precondition_read.py --final`, run by the owner's session on 2026-10-24 at about 13:23Z, exit 0) leaves two kept types: "station, every pump on a drive" and "DOL train, valve_flow" (`PREREG-H3B.md` 6.6 item 7). They equal `KEPT` of `research/e4_scope.py` at opsbench 1bb1760.
- **The walk's table and n (2.2-2.4).** The walk is `opsbench/paper/h3b/walk_e3.py` on research main (SHA-256 `3dc6049a3562a6bd6a88ace000e898b265168b5fc01ac4599def1ee3c3c7f4d6`). The owner's session ran it on 2026-10-24 at 13:25:52Z, exit 0. Its outputs are committed in research at `claude/h3b-prereg` 775fc43, in `opsbench/paper/h3b/walk-e3/`: the table `WALK-E3.md` (SHA-256 `260e75c754c747c007928d6f02a975551597af6d1d7b113efe82f42c58e62dd0`), its data `WALK-E3.json` (SHA-256 `41c5ee81290a0fbc0572279fbe43de152140fcb13da2f8298469524db78d13fa`) and the two files of 2.6.
  - **The subsample.** H3a's `subsample_record` gives bytes with the SHA-256 of `SUBSAMPLE-H3A.json` (2.2). The last subsample k is at position 25. Of the 23 subsample k, 9 are of a kept type and 14 are dropped, so n = 14.
  - **The walk.** On the latest scope file, it walked positions 26-90 of the E3-sub order (65 k). It took 14 k and skipped 51: 21 unsupported, 30 of a type not kept and 0 with no clean draw. No status stopped it.
  - **Its checks.** The writer's own checks refused nothing (2.6, "Checked on the real files"). The walk's nine pre-checks of the run operator's checks 3 and 4 of 2.7 hold. Check 5, which k are outside the X sample, needs `KLISTS-H3A.json`'s X lists, so the walk does not make it.

  The two tables below are copied byte for byte from `WALK-E3.md`. Positions are 0-based positions in the E3-sub order. The subsample, each k with its type:

| # | Position | k | Type | Kept or dropped |
|---|---|---|---|---|
| 1 | 0 | 2448 | station, mixed | dropped (drop 1) |
| 2 | 1 | 1126 | DOL train, fixed | dropped (drop 2) |
| 3 | 2 | 1306 | DOL train, valve_flow | kept |
| 4 | 3 | 1152 | station, mixed | dropped (drop 3) |
| 5 | 4 | 2163 | station, mixed | dropped (drop 4) |
| 6 | 5 | 2982 | DOL train, valve_flow | kept |
| 7 | 6 | 2027 | station, every pump on a drive | kept |
| 8 | 7 | 1854 | DOL train, valve_flow | kept |
| 9 | 8 | 1891 | station, every pump on a drive | kept |
| 10 | 9 | 2760 | station, every pump on a drive | kept |
| 11 | 10 | 1054 | DOL train, valve_flow | kept |
| 12 | 11 | 1702 | DOL train, fixed | dropped (drop 5) |
| 13 | 13 | 2147 | station, every pump DOL | dropped (drop 6) |
| 14 | 14 | 2824 | station, mixed | dropped (drop 7) |
| 15 | 15 | 2542 | DOL train, fixed | dropped (drop 8) |
| 16 | 16 | 2683 | station, mixed | dropped (drop 9) |
| 17 | 17 | 1072 | station, every pump DOL | dropped (drop 10) |
| 18 | 18 | 2976 | station, mixed | dropped (drop 11) |
| 19 | 19 | 2512 | station, mixed | dropped (drop 12) |
| 20 | 20 | 1182 | DOL train, valve_flow | kept |
| 21 | 21 | 2155 | station, every pump on a drive | kept |
| 22 | 24 | 2896 | station, mixed | dropped (drop 13) |
| 23 | 25 | 2474 | DOL train, fixed | dropped (drop 14) |

The walk, each k walked with what happened to it:

| Position | k | Status | Type | Outcome |
|---|---|---|---|---|
| 26 | 1728 | ok | station, every pump DOL | skipped: type not kept |
| 27 | 2664 | ok | station, every pump DOL | skipped: type not kept |
| 28 | 2718 | ok | - | skipped: unsupported (train, control fixed, drive [True] (klists.supported false)) |
| 29 | 2427 | ok | station, mixed | skipped: type not kept |
| 30 | 1874 | ok | - | skipped: unsupported (train, control valve_flow, drive [True] (klists.supported false)) |
| 31 | 2328 | ok | station, mixed | skipped: type not kept |
| 32 | 1598 | ok | - | skipped: unsupported (train, control valve_flow, drive [True] (klists.supported false)) |
| 33 | 1446 | ok | - | skipped: unsupported (train, control vfd_flow, drive [True] (klists.supported false)) |
| 34 | 2296 | ok | station, mixed | skipped: type not kept |
| 35 | 1688 | ok | station, mixed | skipped: type not kept |
| 36 | 2667 | ok | station, mixed | skipped: type not kept |
| 37 | 2886 | ok | - | skipped: unsupported (train, control vfd_flow, drive [True] (klists.supported false)) |
| 38 | 1312 | ok | station, mixed | skipped: type not kept |
| 39 | 1050 | ok | - | skipped: unsupported (train, control vfd_flow, drive [True] (klists.supported false)) |
| 40 | 1064 | ok | station, mixed | skipped: type not kept |
| 41 | 1802 | ok | - | skipped: unsupported (train, control vfd_flow, drive [True] (klists.supported false)) |
| 42 | 2904 | ok | station, every pump DOL | skipped: type not kept |
| 43 | 2035 | ok | station, mixed | skipped: type not kept |
| 44 | 1430 | ok | DOL train, valve_flow | taken, replaces 2448 (drop 1) |
| 45 | 1491 | ok | station, mixed | skipped: type not kept |
| 46 | 2314 | ok | - | skipped: unsupported (train, control vfd_flow, drive [True] (klists.supported false)) |
| 47 | 1515 | ok | station, every pump on a drive | taken, replaces 1126 (drop 2) |
| 48 | 1176 | ok | station, mixed | skipped: type not kept |
| 49 | 1354 | ok | - | skipped: unsupported (train, control vfd_flow, drive [True] (klists.supported false)) |
| 50 | 2838 | ok | DOL train, fixed | skipped: type not kept |
| 51 | 1864 | ok | station, mixed | skipped: type not kept |
| 52 | 2650 | ok | - | skipped: unsupported (train, control vfd_flow, drive [True] (klists.supported false)) |
| 53 | 2170 | ok | - | skipped: unsupported (train, control vfd_flow, drive [True] (klists.supported false)) |
| 54 | 1846 | ok | - | skipped: unsupported (train, control vfd_flow, drive [True] (klists.supported false)) |
| 55 | 1843 | ok | station, mixed | skipped: type not kept |
| 56 | 1038 | ok | - | skipped: unsupported (train, control valve_flow, drive [True] (klists.supported false)) |
| 57 | 1587 | ok | station, every pump on a drive | taken, replaces 1152 (drop 3) |
| 58 | 2038 | ok | DOL train, valve_flow | taken, replaces 2163 (drop 4) |
| 59 | 1662 | ok | - | skipped: unsupported (train, control fixed, drive [True] (klists.supported false)) |
| 60 | 2563 | ok | station, mixed | skipped: type not kept |
| 61 | 2534 | ok | DOL train, fixed | skipped: type not kept |
| 62 | 1918 | ok | - | skipped: unsupported (train, control fixed, drive [True] (klists.supported false)) |
| 63 | 1443 | ok | station, mixed | skipped: type not kept |
| 64 | 2686 | ok | DOL train, valve_flow | taken, replaces 1702 (drop 5) |
| 65 | 2426 | ok | - | skipped: unsupported (train, control vfd_flow, drive [True] (klists.supported false)) |
| 66 | 1784 | ok | station, every pump on a drive | taken, replaces 2147 (drop 6) |
| 67 | 1872 | ok | station, mixed | skipped: type not kept |
| 68 | 2040 | ok | station, every pump on a drive | taken, replaces 2824 (drop 7) |
| 69 | 2738 | ok | - | skipped: unsupported (train, control fixed, drive [True] (klists.supported false)) |
| 70 | 1418 | ok | DOL train, fixed | skipped: type not kept |
| 71 | 1288 | ok | station, mixed | skipped: type not kept |
| 72 | 1382 | ok | - | skipped: unsupported (train, control vfd_flow, drive [True] (klists.supported false)) |
| 73 | 2726 | ok | DOL train, fixed | skipped: type not kept |
| 74 | 2086 | ok | DOL train, valve_flow | taken, replaces 2542 (drop 8) |
| 75 | 2118 | ok | DOL train, valve_flow | taken, replaces 2683 (drop 9) |
| 76 | 2370 | ok | - | skipped: unsupported (train, control fixed, drive [True] (klists.supported false)) |
| 77 | 2651 | ok | station, mixed | skipped: type not kept |
| 78 | 1248 | ok | station, every pump DOL | skipped: type not kept |
| 79 | 2678 | ok | DOL train, valve_flow | taken, replaces 1072 (drop 10) |
| 80 | 2098 | ok | DOL train, valve_flow | taken, replaces 2976 (drop 11) |
| 81 | 1386 | ok | DOL train, fixed | skipped: type not kept |
| 82 | 1627 | ok | station, mixed | skipped: type not kept |
| 83 | 1984 | ok | station, mixed | skipped: type not kept |
| 84 | 2456 | ok | station, every pump on a drive | taken, replaces 2512 (drop 12) |
| 85 | 2394 | ok | DOL train, fixed | skipped: type not kept |
| 86 | 2944 | ok | station, every pump on a drive | taken, replaces 2896 (drop 13) |
| 87 | 1224 | ok | station, mixed | skipped: type not kept |
| 88 | 2138 | ok | - | skipped: unsupported (train, control vfd_flow, drive [True] (klists.supported false)) |
| 89 | 2490 | ok | - | skipped: unsupported (train, control vfd_flow, drive [True] (klists.supported false)) |
| 90 | 1424 | ok | station, every pump on a drive | taken, replaces 2474 (drop 14) |

- **The scope files (2.5).**
  - `SCOPE-H3A-REPL-b01.jsonl`, SHA-256 `f30116b35461b4dcafabd866456974c45d7814b95dffab99bc66023c44ccff76`: batches 00-01, 120 records, the run operator's commit bbdbcf9.
  - `SCOPE-H3A-REPL-b02.jsonl`, SHA-256 `59c7bea9a583538f0d30b59250c6f77eb049e958d34ef521468c895cc26dc382`: batches 00-02, 180 records, commit cf649a3.

  No batch after 2 was scoped. The latest scope file, the one the walk read, is `SCOPE-H3A-REPL-b02.jsonl`. The writer's second run (1.7) names it with that SHA-256.
- **The two files of 2.6.** On 2026-10-24 the owner's session placed both for the run operator in `D:/worldparts-data/h3b-handoff/to-operator`, beside the hand-over folder. Their bytes follow, each file exactly as committed in research at `claude/h3b-prereg` 775fc43, between the fences.

`REPLACEMENTS-E3.json`, 627 bytes, SHA-256 `320626e6d364fc8207f372395fa16b23432244fcec1b21ab44378196c4bc89a7`:

```
{
 "replacements": [
  {
   "k": 1430,
   "replaces": 2448
  },
  {
   "k": 1515,
   "replaces": 1126
  },
  {
   "k": 1587,
   "replaces": 1152
  },
  {
   "k": 2038,
   "replaces": 2163
  },
  {
   "k": 2686,
   "replaces": 1702
  },
  {
   "k": 1784,
   "replaces": 2147
  },
  {
   "k": 2040,
   "replaces": 2824
  },
  {
   "k": 2086,
   "replaces": 2542
  },
  {
   "k": 2118,
   "replaces": 2683
  },
  {
   "k": 2678,
   "replaces": 1072
  },
  {
   "k": 2098,
   "replaces": 2976
  },
  {
   "k": 2456,
   "replaces": 2512
  },
  {
   "k": 2944,
   "replaces": 2896
  },
  {
   "k": 1424,
   "replaces": 2474
  }
 ]
}
```

`SUBSAMPLE-EXT.json`, 952 bytes, SHA-256 `5db18cf2dd9ea561268835c00e347791498902d601ceb75767e20e6222f0e031` (the writer's `ext_bytes` for `SUBSAMPLE-H3A.json` and `REPLACEMENTS-E3.json`):

```
{
 "extends": {
  "replacements_sha256": "320626e6d364fc8207f372395fa16b23432244fcec1b21ab44378196c4bc89a7",
  "subsample_sha256": "ed0d702a6a46b9b8cf04dcfbf719337a31e9784ad82e0417651151dcbdd68549"
 },
 "klists_digest": "83adf7f2ac0e3b16bb11f81906bb6ed553343ec427e62f70a67d8d71d1eee702",
 "klists_sha256": "d1c1215e49e7ad98a9706fd51e2d342b539d67699413c981a71faa17da7bb4e9",
 "note": "O21 replacements (PREREG-H3B 7.5), written by research/e3_manifest.py from R.json",
 "replaces": {
  "1424": 2474,
  "1430": 2448,
  "1515": 1126,
  "1587": 1152,
  "1784": 2147,
  "2038": 2163,
  "2040": 2824,
  "2086": 2542,
  "2098": 2976,
  "2118": 2683,
  "2456": 2512,
  "2678": 1072,
  "2686": 1702,
  "2944": 2896
 },
 "scope_sha256": "8a0daa75b06114ac0b92361312239112c64ffcdaf92144703856ddbb47e2e826",
 "status": "ok",
 "sub": [
  1430,
  1515,
  1587,
  2038,
  2686,
  1784,
  2040,
  2086,
  2118,
  2678,
  2098,
  2456,
  2944,
  1424
 ],
 "sub_n": 14
}
```

- **From the run operator (2.7).** Neither the placeholder copy nor the command line is printed here ("What it changes").
  - `JOBS-H3A-REPL.json`, as committed and pushed: SHA-256 `eea446591139386481f88e038cd23b7c3cd333ddd9db5c444a1b1146ae5288c9`. It has 30 jobs: 2 census X jobs and 28 screens (the 14 replacement k at both versions).
  - Its placeholder copy, `JOBS-H3A-REPL-PLACEHOLDERS.json`: SHA-256 `fe387920e036ba74748993abe3ca163a3efcc1581f8dda7bd6f73b527fdd82cd`.
  - The command file of 1.7, `E3M-RUN2-H3A.txt`: SHA-256 `27c39afad790a369f21274cacc329b8d5d1a41cfea3f556e3d5cd29e943665a4`. It differs from 1.3's block by exactly the four changes of 1.7.
  - `build_repl.py`: SHA-256 `d9d4780f7501bfda6b9479da24bc4e144d0e1e89149013ccd8b0f22d2dd44ca7`. It was run from `$H` as `$PY -B build_repl.py --amendment <this file at 2ff4dc1>`, which checks this file's SHA-256 (`c3c832d5…26c4`). The `--amendment` argument goes beyond 2.7's printed line, and this addendum admits it. Exit 0: checks 1-5 of 2.7 hold, and so do the placeholder copy's checks. Check 6, the runner's `--dry-run` with both folders in scratch, gave exit 0 and "30 jobs: 0 done, 0 failed, 30 to run". Two independent read-only agents of the run operator's session rebuilt the three files byte for byte and found no blocker.
  - Their commits on `claude/h3a-run`, each pushed: `build_repl.py`, with its two inputs `REPLACEMENTS-E3.json` and `SUBSAMPLE-EXT.json` (SHA-256 as above), d5da2ea; the jobs file, its copy and the command file, e972dac.
  - Census X jobs in `JOBS-H3A-REPL.json`: yes. 10 of the 14 replacement k are outside the X sample, so there is one census X job at each version on those 10 k. The command file's one added `--census-run` is the replacements' census X run at HEAD. The other 4 replacement k are in the X sample, in F3/G-ind template runs that 1.3 already names.
  - Further tokens of the placeholder copy (2.7): none. The copy's checks hold with 2.7's four tokens.
  - The -b files (2.8, "The -b rule"): none.
- **Expected CPU, by type (2.8).** The run operator's figures, from `build_jobs.py`'s cost model only (H3a 9.1; the screens by `screen_cost`, two per k; census X at the table's 3.0 s per draw), in CPU-hours, low / central / high:
  - screens of single-fault stations (5 k, 10 jobs): 0.51 / 0.59 / 1.33;
  - screens of double-fault stations (2 k, 4 jobs): 4.71 / 4.92 / 10.25;
  - screens of trains (1 k, 2 jobs): 0.18 / 0.22 / 0.55;
  - screens of no-fault trains (6 k, 12 jobs): 1.08 / 1.31 / 3.29;
  - census X (10 k, 2 jobs): 0.02 / 0.02 / 0.02;
  - total: 6.50 / 7.06 / 15.44.

  They come from the run operator's hand-over note `OPERATOR-REPL-HANDOVER-20261024.txt` (SHA-256 `67ead77876d5bcad409d1abc0f82d496453cca21c3662fd6ae57b6f0668dd921`, written 2026-10-24T17:22:27Z). None is the CPU of a sealed or scope job.
- **Wording changes to amendment 2** (the fourth check's points f6-f12). Amendment 2 is merged and is not edited. From this addendum's merge, each sentence quoted below is read as the new text given (for f9, the sentences given are added after the quoted one).
  - **f6, item 4.** In place of "This covers `E3M-RUN2-H3A.txt`, `build_repl.py`, each `SCOPE-H3A-REPL-b<II>.jsonl` and every -b file.", read: "This covers every file named here, whether or not the pattern skips it."
  - **f7, 2.8, the -b rule, "What comes with it".** In place of "A -b file of a file that another committed file names comes with a -b file of each file that names it: for example, a -b `SUBSAMPLE-EXT.json` comes with a -b jobs file and its -b copy, and a -b `REPLACEMENTS-E3.json` or latest scope file with a -b command file.", read: "A -b file of a file that another committed file names or fixes by its SHA-256 as an input comes with a -b file of each file that does so: for example, a -b `SUBSAMPLE-EXT.json` comes with a -b jobs file and its -b copy; a -b `REPLACEMENTS-E3.json` comes with a -b `SUBSAMPLE-EXT.json` (whose bytes hold its SHA-256 and its `replaces` map), and so with a -b jobs file and its -b copy, and with a -b command file; and a -b latest scope file comes with a -b command file."
  - **f8, 2.8, the -b rule, "A -b scope jobs file".** In place of "It keeps the job name `scope-b<II>` and its output name, so if the faulty file ran, the runner counts the job as done. The addendum that admits it also fixes its runner folder and its output.", read: "If the faulty file ran, its pairing file exists, and a job with the same output name would resume into it. So the addendum that admits it gives it a new runner folder and a new output path, which stand in place of 2.5's runner folder and console for that batch, and 2.5's scope-extract line then names that output."
  - **f9, item 3, "After the replacement runner".** After "A replacement runner that was stopped, or not yet started, then starts only as 2.8 says ("Stops, restarts and retries").", add: "A full gate that was stopped for the replacement runner starts again on the owner's word, and only after the replacement runner has ended or has been stopped on the owner's word. This fixes only when it starts again; how it starts again is as the brief says for a stopped full gate. If the two runners still clash, the second exits 3 (PoolBusy), as this item says, and the operator stops and asks, so a clash does no harm (the fourth check, f9)."
  - **f10, 2.5, "The latest scope file".** In place of "No batch is scoped after the walk has taken n k, so the latest scope file is the one the walk read.", read: "Batches 1 and 2 are scoped before the walk (Sat Oct 24). After that, any batch is scoped only on the owner's word, when the walk needs it. So the latest scope file is the one the walk read."
  - **f11, item 4.** In place of "The hits are examined after the merge, at the final scan, so the rule covers those earlier reads too.", read: "Hits from those reads, in any scan, interim or final, are examined under this rule."
  - **f12, "What it changes".** In place of "The copy of `SUBSAMPLE-H3A.json` for the check of 1.1 is not under this exception: the operator placed it in the hand-over folder at 2026-10-23T00:24:03Z, before the merge, on the basis of H3a 7.3.2 (it is a list file) and the owner's OK, as the run log records;", read: "The copy of `SUBSAMPLE-H3A.json` for the check of 1.1 is not under this exception: the operator placed it in the hand-over folder at 2026-10-23T00:24:03Z (run-log entry of 00:24:10Z), before the merge, on the basis of H3a 7.3.2 (it is a list file) and the owner's OK, as the run log records;".
  - **f1-f5.** The run operator's readings of its own steps stand, as amendment 2's last paragraph says.

**The run operator's check of this addendum.** Before the merge, the run operator checks this addendum against `PREREG-H3A.md` and its own files of 2.7, and the owner records the result here. It covers the H3a side only: the kept types and the type column of the walk's table are not checked (brief rule 4). The result: the run operator's check of 07450a4 (`AMENDMENTS-H3A.md` SHA-256 `c6c82cd73f36732f02d3ca879f6afaa8d660cd415066747a12f1fb2eb9db6621`, 88,385 bytes; the diff from 2ff4dc1) is clean for the merge. It is in `OPERATOR-CHECK-ADDENDUM-20261024.txt` (SHA-256 `bfc8667ace9ebab1e2cf236ea297421776ee9b215e278fe5e43188532810c167`, written 2026-10-24T20:02:41Z). It found no blocker, and 0 hits in `seal.py scan --mode embargo` on 07450a4. Its readings g1-g4 stand. g1: a full gate stopped for the replacement runner is stopped and started again as brief step 20 says, with step 23.3's block in place of step 16's, on the owner's word. g2: after the merge, and before the first run that uses this addendum's values, the run operator runs the merge check of "The merge" with `<checked>` = 07450a4; its diff must show only this bracket replaced. g3: f6's "every file named here" means the files of item 4's rule (its list, this file with its addendum, and the companion file of 2026-10-22), never the closed files that amendment 2 names. g4: the command file runs from `$H` after the per-call lines, by `. ./E3M-RUN2-H3A.txt` once its SHA-256 is checked, and a re-run of `build_repl.py` takes this file at 2ff4dc1. Its minor points m1-m5 change no text. [Sat Oct 24: recorded by the owner.]

---

**2026-11-08, amendment 3: the calendar line, and a note on runs on census k** (the owner's decision of 2026-11-08). This file's rule is that every change goes here, so one dated entry records them.

- **What changes.** "arXiv v1 about Nov 17, then the choice between TMLR at once and ICML first" (PREREG-H3A, opening list and section 2's calendar) was a plan estimate. No date is fixed now. arXiv first and TMLR very soon after is what the owner expects, subject to the co-author's view. ICML is not planned, because the owner chose TMLR as the venue on 2026-10-21. No H3a rule depends on the date.
- **What stays.** The floor of 2026-11-10T12:00:00Z for item-level CLadder material (O18), and the authors' copy at least 7 days before a public version.
- **Runs on census k.** H3b amendment 4 (`AMENDMENTS-H3B.md`, 2026-11-08) adds a census on E4's k3966 and a full gate on E2's k4910, both after the results. The owner's session and the owner run them, and the run operator runs nothing. So the operator's condition of 2026-10-22 (amendment 2, "Why") and the brief's rule 7 are not engaged. Each k stays in its own block. No H3a file, list, job or folder changes, and the census code and `e3_gate_run.py` are unedited.
- **Nothing else changes:** no k list, block, job, cap, order, rule for reading the runs, or sealing rule.

---

**2026-11-09, addendum to amendment 3: one more run on census k** (the owner approved this run on 2026-11-09). This file's rule is that every change goes here, so one dated entry records it.

- **The run.** H3b amendment 5 (`AMENDMENTS-H3B.md`, 2026-11-09) adds a full gate on the clean twin of E2's k4910, after the results. The owner starts it, and the run operator runs nothing. So the operator's condition of 2026-10-22 (amendment 2, "Why") and the brief's rule 7 are not engaged. k4910 stays in its block. No H3a file other than this one, and no list, job or folder, changes, and `e3_gate_run.py` is unedited.
- **Nothing else changes:** no k list, block, job, cap, order, rule for reading the runs, or sealing rule.
