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

**2026-10-22, amendment 2: the E3 manifest writer, the replacement draws' jobs, and the start of the full gate** (owner's approval of 2026-10-22, "H3a amendment 2"; `PREREG-H3B.md` OWNER-27, OWNER-29 and TODO-7). Drafted on 2026-10-22, before the H3b freeze and before unsealing. The replacement draws' jobs file is added on Sat 2026-10-24 (item 2.9). The amendment is merged after that, before the freeze.

- **Why.** On 2026-10-22 the run operator set two conditions:
  - any new program that opens the closed folders of H3a 7.1, or runs on census k 1000-4999, needs a dated amendment with its command line before the operator runs it;
  - the replacement draws run only from a jobs file that a dated amendment fixes, committed and pushed before they run.

  Item 1 meets the first, item 2 the second. Item 3 says why the full gate needs nothing new.
- **What it does not change.** No H3a rule, k list, job, cap, order or output root. The replacement draws are H3a's own post-H3b runs (H3a 6.5.8), made by H3a's own code. The writer only copies draws that H3a's census X runs made.

**1. The E3 manifest writer** (`research/e3_manifest.py`, opsbench PR #31, commit 5376964; `PREREG-H3B.md` 7.1, items 4-6).

- **1.1 The code.** The SHA-256 of `git -c core.autocrlf=false show 5376964:research/e3_manifest.py` is `73623c048b5dc4523b94a468d64ffb053da9119dd80df4a6650562bf2b5bd85f` (34,859 bytes; checked on 2026-10-22). In a real run the writer refuses (exit 3) unless it, and five more files that it loads or checks, equal the checkout's commit. At 5376964 those five are unchanged from opsbench master e416f1a:
  - `research/h3b_stage1.py` `a3c10f22a3161d9e97b8318437ec1ea9aa066e9a302d6edb395ce88eb8a0771f`;
  - `research/e4_scope.py` `ce67a5d5cf7209b58691492e0e95eecebb3a597fbe33351a51fd5e2ab4d2160c`;
  - `research/reported_k.py` `5cce062b3368f482ee2078be82312054b744e054544bc2fb6d8b557526bd0ba2`;
  - `research/e2_census.py` `ed00c8283c2416006b63bddb5a1d483ed09f220256dba9e7021e791b16376b75`;
  - `research/e2_reported.py` `47fce11451995ba424b6a677ab825debb77bbf4e6eb25be443221b188d82c8de`.

  5376964 is the second commit on PR #31's branch, `claude/h3b-e3-manifest`. From the first, 1c485e4, it changes only the writer and its tests: the writer reads `timing.jsonl` as text and parses only its "no clean draw" lines (1.4), and its docstring says exactly what it parses. The docstring's command line, which 1.3 uses, is the same at both commits.

  It runs from a clean opsbench checkout at the commit that merges PR #31 (`PREREG-H3B.md` TODO-13). If that merge changes any of these six files, this amendment is corrected before it is merged.
- **1.2 Who runs it, and when.** Only the H3a run operator, after the unsealing checks of H3a 7.7 have passed, and never before. The owner's session and H3b agents never run it. It is the only new program in this amendment that opens the closed folders of H3a 7.1. The H3a jobs of items 2.5 and 2.7 also write into closed folders, but they are H3a's own code.
- **1.3 The first run: the 23 subsample k at both versions.** Its command line is the one in the writer's docstring at 5376964, with the two input digests filled in. The digests are those of the operator's committed list files, as the run operator handed them over on 2026-10-22 (commit df0322d of those files). The run refuses unless each file has the SHA-256 given.

  ```
  PY=D:/worldparts-data/mutation/venv-branch/Scripts/python.exe
  PYTHONDONTWRITEBYTECODE=1 $PY -B -P <opsbench checkout>/research/e3_manifest.py \
      --subsample SUBSAMPLE-H3A.json --subsample-sha256 ed0d702a6a46b9b8cf04dcfbf719337a31e9784ad82e0417651151dcbdd68549 \
      --scope SCOPE-H3A.jsonl --scope-sha256 8a0daa75b06114ac0b92361312239112c64ffcdaf92144703856ddbb47e2e826 \
      --census-run head=D:/worldparts-data/census/sealed-h3a/x/6613304/x-6613304-F3_G-ind-sub-c01 \
      --census-run 0bc65c2=D:/worldparts-data/census/sealed-h3a/x/0bc65c2/x-0bc65c2-F3_G-ind-sub-c01 \
      --run e3-draws-s1
  ```

  - `<opsbench checkout>` is the checkout of 1.1.
  - **The census run folders are to be confirmed by the run operator.** The two above are the docstring's. `--census-run` is given once for each finished census X run that holds a subsample k at that version, each folder once. H3a's jobs builder (`paper/h3a/build_jobs.py`, `sealed_jobs`) puts into the job `x-<version>-F3_G-ind-sub-c01` only the subsample k that the X sample lacks. A subsample k that is also in the X sample was drawn in an F3/G-ind template run, `x-<version>-F3_G-ind-j<j>-c<NN>`, and each such run is one more `--census-run` at its version. Which runs these are is to be confirmed by the run operator.
- **1.4 What it reads.**
  - Outside the closed folders: the two list files above, and in the second run (1.7) the replacements file.
  - In each census X run named:
    - `census_reported.jsonl`, to check that the run finished at that version's commit;
    - `pairing.jsonl`: every line is parsed, and only the lines of the wanted k are kept. Census X writes a k's pairing line before the draw's checks (attempt, task id, plant fields, fingerprints and version), so the file holds no census result;
    - only when a wanted k has no draw folder, `timing.jsonl`. Besides the "no clean draw" lines, that file holds one line for each checked draw, with its census result. The writer reads the file as text and parses only the lines that contain the JSON string "no clean draw". Every other line, each draw's result among them, is passed over unparsed.
  - For each wanted k, it builds the path of the k's draw folder itself, so no cell folder is listed. It lists that one folder to find its attempt folder, and there reads `SHA256SUMS`, `task.pkl` and `r1/`. It checks that `census.json` exists without opening it.
  - It never opens `census.json`, `draw.json`, `datasheet.json`, `run.json` or `census_x-output.txt`. It parses no census result, unpickles nothing, draws nothing and runs nothing.
- **1.5 What it checks, before anything is written** (`PREREG-H3B.md` 7.1, item 5):
  - each draw's `task.pkl` and every `r1/` file against the `SHA256SUMS` that census X wrote when it drew the task;
  - the k's pairing line (attempt, task id, version, archetype) against the draw and against its SCOPE-H3A line.
- **1.6 What it writes.**
  - It writes only into a new folder, `D:/worldparts-data/avmin/reported/<run>`, and refuses if that folder exists. There it writes:
    - for each draw, `k<k>.<version>/`, with copies of `task.pkl` and `r1/`, their `SHA256SUMS` lines and `e3_draw.json`;
    - the manifest `e3-draws-manifest.json` (schema `h3b-e3-draws/1`), with SCOPE-H3A's plant fields and every input's SHA-256;
    - the run record `e3_manifest.jsonl`;
    - in the second run only, `SUBSAMPLE-EXT.json`.
  - It writes nothing in the census folders.
  - It prints counts of draws, the manifest's SHA-256 and the two values of the stage-1 config (`e3_draws` and `subsample_ext`), never a finding. The operator gives these values to the owner, who passes them to the owner's session for the stage-1 run loop.
- **1.7 The second run: the replacements at HEAD.** The operator runs the writer again into a new run folder once the HEAD census X job of item 2.7 has finished. The newer manifest holds every draw and replaces the first one in the stage-1 config. Its command line is the first run's, with every census run folder of the first run, plus these changes:

  ```
      --replacements REPLACEMENTS-E3.json --replacements-sha256 <its SHA-256, item 2.9> \
      --census-run head=D:/worldparts-data/census/sealed-h3a/x/6613304/x-6613304-F3_G-ind-rep-c01 \
      --run e3-draws-s1-rep
  ```

  - `--run e3-draws-s1-rep` replaces `--run e3-draws-s1`.
  - The `x-6613304-F3_G-ind-rep-c01` run exists only if some replacement k lack the X sample (2.7). Each HEAD template run that holds a replacement k, and is not named yet, is one more `--census-run head=`. These folders are to be confirmed by the run operator.
  - If the walk used a combined scope file (2.5), `--scope` and `--scope-sha256` name that file instead.
  - The `subsample_ext` SHA-256 that this run prints must equal that of `SUBSAMPLE-EXT.json` in item 2.9. If it does not, the operator stops and tells the owner.
- **1.8 If it stops.** A refusal (exit 2) writes nothing.
  - If the only fault is a census run folder missing or not needed, the operator corrects the folders and runs it again. That stays within this amendment.
  - Any other refusal, a hash mismatch (exit 3) or a crash (exit 1) goes to the owner, and nothing the run wrote is used.
  - Any other change to the command line is a new dated amendment.

**2. The replacement draws** (O21; `PREREG-H3B.md` 3.7 and 7.5, TODO-7, TODO-14 and OWNER-29; `AVMIN-H3B-FROZEN.md` 6.3).

OWNER-29 (a) stands. The replacements' census X and screens run after unsealing (H3a 7.7), with H3a's own code, into H3a's own roots, as post-H3b runs (H3a 6.5.8). This amendment gives them no output root of their own. It fixes only the rule that gives their jobs.

- **2.1 Inputs.** The first two come from the run operator's handover of 2026-10-22 (OWNER-32):
  - `E3-SUB-ORDER-H3A.json`, SHA-256 `55b0ef08798cf11cc141487e8c0cef28649e10d3b4ba6bfff3cbaed2aeff3378`: the E3-sub order, 1,000 k, taken unchanged from key `e3_sub_order` of `KLISTS-H3A.json` (SHA-256 `d1c1215e49e7ad98a9706fd51e2d342b539d67699413c981a71faa17da7bb4e9`);
  - `SCOPE-H3A.jsonl`, SHA-256 `8a0daa75…e826`: the plant fields of scope batch 0, the order's first 60 k;
  - the kept types: OD29's two, "station, every pump on a drive" and "DOL train, valve_flow" (`PREREG-H3B.md` 6.6), as the precondition's final check (TODO-8, Sat Oct 24, 12:00Z) leaves them.

  A k's type is `plant_type` of `research/e4_scope.py` (1.1) on the k's SCOPE-H3A plant fields.
- **2.2 The subsample, checked first.** H3a's own rule, `subsample_record` of `paper/h3a/klists.py` (SHA-256 `7ca044a6…c7fc` in H3a's manifest), is applied to the order and the scope file, with the digest, SHA-256 and round of `KLISTS-H3A.json` as handed over. The SHA-256 of its bytes, written as `klists.py`'s `file_bytes` writes them, must be `ed0d702a…8549`, that of `SUBSAMPLE-H3A.json`. Otherwise the walk stops and the owner is told. The check gives the 23 subsample k and the position of the last of them in the order.
- **2.3 The drops.** A subsample k whose type is not a kept type is dropped from W (OWNER-1). Call the drops, in subsample order, drop 1 to drop n. A dropped k stays in every H3a job and table (`PREREG-H3B.md` 7.5, item 1).
- **2.4 The walk.** Read the order's k one at a time, starting just after the last subsample k:
  - status `no clean draw`, an unsupported plant (H3a's `supported` is false, or `plant_type` gives none of the five types), or a type that is not kept: skip the k and list it with the reason;
  - status `ok` and a kept type: take the k;
  - any other status: stop the walk and tell the owner (as H3a 6.5.4);
  - stop when n k have been taken.

  The i-th k taken replaces drop i.
- **2.5 When the scoped records run out.** A k with no scope record is the end of the scoped batches.
  - If fewer than n k have been taken by then, the scope continues in the E3-sub order by H3a's batch rule (`AVMIN-H3B-FROZEN.md` 6.3, after H3a 6.5.8). This happens before unsealing, and only the run operator runs it.
  - Batch I (I = 1, then 2, as needed) is the k at positions 60I+1 to 60I+60 of the order. It is scoped as batch 0 was, with H3a's own commands. First `$PY -P paper/h3a/build_jobs.py scope --klists KLISTS-H3A.json --batch <I> --out SCOPE-JOBS-<I>.json` writes one job: `research/census_reported.py draw --pairing-only` at HEAD on that batch. Its output is `D:/worldparts-data/census/h3a-scope/batch-<II>` and its plant records `D:/worldparts-data/census/h3a-scope/batch-<II>-pairing.jsonl`, where II is I in two digits; these folder names are to be confirmed by the run operator. The operator runs that job as batch 0's was run.
  - Then `$PY -P paper/h3a/klists.py scope-extract --out SCOPE-H3A-REPL.jsonl <batch 0's pairing file> … <batch I's pairing file>` makes one plant-field file of all batches. It is handed over with its SHA-256, and the walk goes on from where it stopped. `SCOPE-H3A.jsonl` itself does not change.
  - If no further batch runs before unsealing, the walk ends there. The drops left without a replacement are listed, and W has fewer than 23 draws.
- **2.6 The two files of the walk.** The owner's session writes them. Neither holds a local path.
  - `REPLACEMENTS-E3.json`: `{"replacements": [{"k": K, "replaces": K0}, ...]}`, in the order taken, written as H3a's `klists.py` `file_bytes` writes JSON (indent 1, ASCII, a final newline). It is the R.json that the writer and `paper/h3b/e3_analyses.py --replacements` read.
  - `SUBSAMPLE-EXT.json`: the replacement k in the subsample's layout. Its bytes are those that the writer's `ext_bytes` gives for `SUBSAMPLE-H3A.json` and `REPLACEMENTS-E3.json`, so the writer's second run (1.7) writes the same bytes.
- **2.7 The jobs file, `JOBS-H3A-REPL.json`.**
  - **Its form** is that of H3a's jobs files, which `research/courtesy_run.py` reads: a JSON list of jobs, each with name, cmd, cwd and env. It is written with H3a's `paper/h3a/build_jobs.py` (SHA-256 `9e72962d…6b6e` in H3a's manifest): its `job`, `census_cmd` and `gate_cmd`, its `CFG` unchanged, and `klists.py`'s `file_bytes`.
  - **Its files.** The k-list file is `KLISTS-H3A.json` with its SHA-256. `SUBSAMPLE-EXT.json`, with its SHA-256, stands where H3a's jobs name `SUBSAMPLE-H3A.json`.
  - **Its jobs, in this order:**
    1. **Census X**, only if some replacement k are not in the X sample (the F3/G-ind lists under key `e3_x` of `KLISTS-H3A.json`). One job at each version, 0bc65c2 first, then 6613304, named `x-<version>-F3_G-ind-rep-c01`, on those k in the order taken. It is the job `x-<version>-F3_G-ind-sub-c01` of `sealed_jobs`, with `SUBSAMPLE-EXT.json` in place of the subsample: `<python> -P research/census_reported.py run --block E3 --version-src D:/worldparts-data/census/src-<version> --klists <KLISTS-H3A.json> --klists-sha256 d1c1215e… --checks all --subsample <SUBSAMPLE-EXT.json> --subsample-sha256 <its SHA-256> --out D:/worldparts-data/census/sealed-h3a/x/<version>/x-<version>-F3_G-ind-rep-c01 --cells F3/G-ind --k <those k>`. A replacement k that is in the X sample gets no new census X job. Its draws at both versions are in H3a's template runs, as for a subsample k.
    2. **Screens.** For each replacement k, in the order taken, one job at each version, 0bc65c2 first, named `s-<version>-k<k, five digits>`: `<python> -P research/e3_gate_run.py --stage screen --block E3 --version-src D:/worldparts-data/census/src-<version> --klists <KLISTS-H3A.json> --klists-sha256 d1c1215e… --subsample <SUBSAMPLE-EXT.json> --subsample-sha256 <its SHA-256> --out D:/worldparts-data/census/sealed-h3a/screen/<version>/k<k, five digits> --k <k>`.
    3. Nothing else. There is no full-gate job (item 3) and no job on a subsample k.
  - **The k rule.** The runners' k rule (H3a 3.3.5) admits these jobs because each names `SUBSAMPLE-EXT.json`, by its SHA-256, as its subsample file. The output folders are to be confirmed by the run operator.
  - **Who writes it.** The owner's session, on Sat Oct 24, from 2.4-2.6. The run operator hands over what the session does not hold: the X sample's F3/G-ind lists, and the two local paths that the jobs name, where the operator keeps `KLISTS-H3A.json` and `SUBSAMPLE-EXT.json`. The operator checks the file with the runner's `--dry-run`, which starts nothing.
- **2.8 Running them.** The run operator runs `JOBS-H3A-REPL.json` with H3a's runner, `research/courtesy_run.py` (SHA-256 `d104b959…ee67` in H3a's manifest), from H3a's frozen opsbench checkout (H3a 10.3).
  - They run after unsealing (H3a 7.7; OWNER-29), in the stage-1 window (`PREREG-H3B.md` 11.1, step S1.2).
  - They add no job to `JOBS-H3A.json` or `JOBS-H3A-FULL.json`, and change none (H3a 9.6.1).
  - Only this file runs. Any change to it is a new dated amendment, made before it runs.
- **2.9 Added on Sat Oct 24.** After the precondition's final check (TODO-8) and the walk (TODO-7), and before this amendment is merged, the owner's session adds here:
  - the walk's table: each subsample k with its type, and each k walked with what happened to it;
  - the bytes and SHA-256 of `REPLACEMENTS-E3.json` and `SUBSAMPLE-EXT.json`;
  - the SHA-256 of `SCOPE-H3A-REPL.jsonl`, if 2.5 made one;
  - the jobs file `JOBS-H3A-REPL.json` and its SHA-256.

  The jobs file names the operator's local folders, as `JOBS-H3A.json` does. Because this amendment is published, the file is given here with each local folder written as a placeholder. The SHA-256 is that of the operator's file.

  [To be added on Sat Oct 24.]

**3. The full gate.** Its jobs are the ones H3a fixed: `JOBS-H3A-FULL.json` (SHA-256 `f650d4bc520fde500c29b054d121c3dcfb793624f80339ac1b95f0e9d69b6ed7`, as handed over), unchanged.

- It starts after unsealing (H3a O5b and 7.7), when the H3b side gives word. That is after stage-1 step S1.5, E3 W at HEAD (`PREREG-H3B.md` 11.3, item 2; the full gate yields first, H3a 9.6.2).
- The owner's session tells the owner, who tells the run operator.
- It needs no new rule and no new program. No replacement k gets a full-gate job.

**Checked against H3a.** Before the merge, the run operator, who holds `PREREG-H3A.md`, checks this amendment against it. The owner records the result here. [Sat Oct 24.]

**Nothing else changes:** no k list, block, cap, H3a job or its order, rule for reading the runs, or sealing rule.
