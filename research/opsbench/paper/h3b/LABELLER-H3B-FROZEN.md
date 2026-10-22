# The labeller frozen for H3b (2026-10-17)

**What this is.** The labeller package H3b uses, with its hashes, pushed before any AV-min calibration output exists. This is owner decision OD6 (strict) of the H3b work plan (`H3B-WORKPLAN-2026-10-16.md`): "the labeller hash is pushed before the calibration outputs are opened". When this file was pushed, AV-min's calibration block (k13500-13999) had never been drawn, and the calibration (A8) had not run.

## The package

- **Folder:** `D:\worldparts-data\labeller\pkg\d014493748e7\`. The folder's name is the first 12 hex digits of `labeller.py`'s sha256.
- **Source:** opsbench `master` at `32e330c`, the merge of PR #27. There `research/labeller.py` is blob-identical to branch commit `b0e15d0`. Every file was written with `git show 32e330c:research/<file>`.
- **What it holds:** labeller `1a6c72d` plus the H3b fixes under owner decision OD3 (B):
  - the k-range guard (L2);
  - defects 1, 2 and 4 of the documented-only study's DC stage, and defect 5 of its DD stage (5a, 5b, 5c);
  - V_full's limits in `bounded_by` (L6).
  - Defect 3 is never fixed: fixing it would change `labeller_documented.json`.
- **The four rule files** are byte-identical to the previous package, `e42b29f80a85`.

| File | sha256 |
|---|---|
| `labeller.py` | `d014493748e7419e8d9d841882897dfac945d182b3b981545a4ee9a1d4db7d98` |
| `labeller_families.json` | `5c0666fce37fc3319cf0cdc89812047fed94f8c5f4c087fb85b0238202ee0839` |
| `labeller_submin.json` | `1337f3465a80bce42a755108fefa6beae26ca89c45b391769dfd3efa9f7aa1f3` |
| `labeller_documented.json` | `16c2f49f6ec0419ac41737c9fa1f7c773469f5016f937db8c111db5aa0896bab` |
| `labeller_allowlist.json` | `8b000e4881318b82587d7a4a702e2a3d24d45999d7812c519d73ddf0b08663e6` |
| `COMMIT` (the line `32e330c (opsbench master, merge of PR #27; labeller.py = b0e15d0)`) | `3ebda5ef710cb9db7b0d7b2428a4245f7acc881b778c1c447de25a55cf1ca8d9` |

**From here on.** Any change to the labeller is a new package with its own hash and a dated note, pushed before the run that uses it. H3b's later labeller items read this package, and do not change it:
- the reported-run wrapper (L9);
- the budgets and readings of OD25;
- E2f's baseline, hashed with the labeller.

The work plan's critic point 4 (H3B-WORKPLAN section 9) lists them. If M8 anchoring goes ahead (OD15), it gets its own hash, with a statement that no calibration draw is an M8 draw.

## The coverage smokes (work plan L12), run before this push

These are development runs, not findings. They test the paths that had never run, and their CPU. All seven runs used package `d014493748e7` under the courtesy runner, at idle priority with BLAS at 1 thread. Settings:
- `--setting documented --sub-minimum on --doc-override dol_band=0.05 --doc-override slip=print` (A(a));
- the budgets of OD25: 15 CPU-min for trains, 20 for stations; the D3 recheck at DD's 30.

The jobs file and its notes are `D:\worldparts-data\labeller\runs\h3b-l12-smokes-20261017.json` and `.md`. The runs are in `D:\worldparts-data\labeller\runs\h3b-l12-20261017-<name>\`.

| Run | Draw | What it covers | CPU-s | Documented class (power 0.10 / ln 3 / ln 10) |
|---|---|---|---|---|
| 0bc-station-k12008 | 0bc65c2 census draw F3/G-ind k12008, a station (check valve passing 10.2) | a 0bc65c2 station | 1,365 | absorbed / absorbed / absorbed |
| 0bc-doltrain-k12034 | 0bc65c2 k12034, a train at fixed speed (DOL), UV lamp degraded 29.2 | a 0bc65c2 DOL train | 1,954 | non_identifiable ×3 |
| 0bc-dblstation-k12019 | 0bc65c2 k12019, a station with leak 9.0 + throttled valve 42.3 | a 0bc65c2 double-fault station (added) | 1,206 | absorbed ×3 |
| head-dblstation-k12011 | HEAD census draw k12011, a double-fault station | a HEAD double-fault station | 814 | void ×3 |
| head-M1b_2-k10022 | run 1's M1/M1b pilot, k10022 M1b at 2 Hz (pickle reused read-only) | HEAD M1b | 1,628 | non_identifiable ×3 |
| head-M1_2-k10022 | the same pilot, M1 at 2 Hz | the documented search on HEAD M1 | 1,736 | non_identifiable ×3 |
| d3-recheck | DD's D3 (0bc65c2 dev ops-f3-002 attempt 3), DD's command but for the package | L3's optional check of the defect-5 fix | 3,053 | non_identifiable ×3 (DD: rescued_by_leak / rescued_by_leak / non_identifiable) |

- **Every run ended with its record written and exit 0.** No run raised an error. In all: 11,756 CPU-s (3.27 CPU-h), within OD5's approval (2-4 CPU-h, plus 0.9 for the recheck).
- **The D3 recheck.** The label at power 0.10 and ln 3 moved from `rescued_by_leak` (DD, package `e42b29f80a85`) to `non_identifiable`. That is the change the work plan expected of the defect-5 fix: defect 5 "biases toward rescued_by_leak" (L3). It is a development reading, not a scored prediction; DD's results stand as reported.
- **The 0bc65c2 draws came as pickles.** At the 0bc65c2 root, `generators.cells.STREAM` has no `census` stream. `research/census_x.py` adds it at run time (index 3), and the labeller does not: its allowlist does not give `STREAM`. So `--census` raises there, and works at HEAD roots. The reported runs read pickles (`--draw`), so the smokes did too. The 0bc65c2 draws were drawn to pickles under `D:\worldparts-data\labeller\fixtures\0bc65c2-l12\`, the way census_x draws them (its own `import_version`, `template_slot` and `first_clean`). Only `draw_task` reads the stream, so rendering a pickle does not. k12002, k12018 and k12026 were drawn too, as VFD trains, and were not used.
- **Five runs first refused to start** on the labeller's own memory guard (less than 4.0 GB of RAM free). They ran later, one at a time, unchanged.

**For the reported-run wrapper (L9).**
- A draw's fixture path does not name its version (`fixtures/<task id>-<attempt>/task.pkl`), and it is written only if absent. A k drawn at two versions through `--census` would record the first version's pickle hash.
- `--census` draws attempt 0 only, with no first-clean loop.
- L9 reads pickles, so neither matters there if it keeps to them.
