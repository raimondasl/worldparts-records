# H3a pre-freeze check outputs (2026-10-16)

Copies of the outputs of PREREG-H3A sections 10.4, 10.5 and 10.9, run with the run commit's code (opsbench `c009b9e`) on development k only. The originals stay where the runs wrote them.

| File | What | Original |
|---|---|---|
| `prefreeze.sh`, `prefreeze-h3a.log` | 10.4 export blob check (0bc65c2: 144 blobs, 0 differ; 6613304: 199 blobs, 0 differ) and 10.5 controls at both versions, from the frozen worktree `_work/opsbench-h3a` | `D:/worldparts-data/census/prefreeze-h3a.log` |
| `controls-0bc65c2.json` | 10.5: 7 controls, 7 pass (3 development controls, 4 tag plants) | `D:/worldparts-data/census/controls-h3a/0bc65c2/controls.json` |
| `controls-6613304.json` | 10.5: 14 controls: 4 tag plants pass; 10 pass only modulo standing classes, every class within the nine of 5.6; verdicts equal to `controls-final/6613304` | `D:/worldparts-data/census/controls-h3a/6613304/controls.json` |
| `timing_h3a.py`, `timing-driver.jsonl` | 10.9: the timing driver and its job log (its CPU column reads 0.0, because the GetProcessTimes call failed; the CPU comes from the files below) | this session's scratchpad |
| `screen-0bc65c2-k13062-status.json`, `screen-0bc65c2-k13115-status.json` | 10.9.1: e3_gate_run's own CPU account of the two 0bc65c2 screens (324.4 and 4,613.2 CPU-s in the screen part) | the timing scratch folder |
| `census-6613304-F4j2-k110xx-timing.jsonl` (6 files) | 10.9.2 (O20): census_x's per-draw timing for F4/G-ind j2 at HEAD | `D:/worldparts-data/census/h3a-timing-20261016/k110xx/timing.jsonl` |
