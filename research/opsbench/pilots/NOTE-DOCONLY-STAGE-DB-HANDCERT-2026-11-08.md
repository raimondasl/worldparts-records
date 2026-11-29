# Stage DB: the hand-built D1 trim-world certificate, rebuilt and re-checked (2026-11-08)

**What this is.** A dated note, added after the results. It belongs beside `RESULTS-DOCONLY-STAGE-DB-2026-10-15.md`, which is not edited. It is the record of H3b amendment 4, item 5 (`paper/AMENDMENTS-H3B.md`; decision D45). That entry lists the work so that the paper's records of this date stand in one place. The work itself is outside H3b, because D1 is development slot ops-f3-002 at 0bc65c2.

**Why.** The results file says, in §4 item 2, that a certificate built by hand from the record row passes the frozen package's `--verify`. That certificate was written on 2026-10-15 to a session scratch folder, and the folder was later emptied. So the file no longer existed. It now exists again, and the check has been run again.

**The certificate.** The labeller certifies only the lowest-KL interior world behind each label. For D1 at primary hi that world is H19bufhi, so the trim family's interior world, H16bufhi, got no certificate from the run. This one is built from the record's row and from the run's own certificates, which serve as a template and for the grades. Its `search.note` says "HAND-BUILT for a check; not written by the run". It is not one of the stage's certificates. That is why its folder stands beside the DB run and not inside it.

**The script.** `build_handcert.py` was not retyped. A script took it, byte for byte, from the heredoc in the Bash input of line 249 of the session log `C:/Users/raimo/.claude/projects/C--Users-raimo-world-model/b2148cc4-7ef7-4efa-b38d-01ce990bbccb/subagents/workflows/wf_07a0edcc-fb8/agent-ab14a50dbd6ed16ae.jsonl`.
- The log's SHA-256 was checked first and equals the amendment's `80036baa762236c0f6605129018e761c69578bdcf082d8ade284bbd119240704`.
- The heredoc's opening and closing lines each occur exactly once in that input.
- The file is the heredoc's body with its final newline: 2,504 bytes.
- It contains no new logic and no new search.

**What it read.** `D:/worldparts-data/labeller/runs/doconly-20261015-DB/records.jsonl` and, in `certs/0bc65c2_dev_ops-f3-002_a000/`, `documented-interior-hi-H19bufhi-s4+bufhi.json` (the template, and the control of the re-check) and `documented-interior-twin-world-H16bufhiT-s1+bufhi+T.json` (the grades).

**The commands.** Run on 2026-11-08 at about 15:20 local time, one process at a time, in `D:/worldparts-data/labeller/runs/doconly-20261015-DB-handcert-2026-11-08`, with `handcert/` inside it because the script writes a relative path. Both interpreters are Python 3.12.13.

```
D:/worldparts-data/external/llm-srbench-env/Scripts/python.exe -I build_handcert.py
PYTHONPATH=D:/worldparts-data/census/src-0bc65c2 OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 D:/worldparts-data/mutation/venv-branch/Scripts/python.exe -B -P D:/worldparts-data/labeller/pkg/e42b29f80a85/labeller.py --verify <that folder>/handcert/HANDBUILT-interior-hi-H16bufhi.json D:/worldparts-data/labeller/runs/doconly-20261015-DB/certs/0bc65c2_dev_ops-f3-002_a000/documented-interior-hi-H19bufhi-s4+bufhi.json --verify-root D:/worldparts-data/census/src-0bc65c2 > verify-out.json 2> verify-err.txt
```

Three things differ from the line of 2026-10-15. `-B` and `PYTHONDONTWRITEBYTECODE=1` only stop a `__pycache__` in the package. And `verify-out.json` and `verify-err.txt` now go in the folder's root and not in `handcert/`.

**What it printed.** The build exited with 0, wrote nothing to stderr, and printed this line:

```
written; mag_bounds [[20.00008, 80.0], [6.625, 15.0]] kl 0.00642363694083216
```

The check exited with 0. `verify-err.txt` is empty. `verify-out.json` ends with `{"verified": 2, "failed": 0}`.

| Field | Hand-built (H16bufhi) | Control (H19bufhi) |
|---|---|---|
| `ok` | true | true |
| `diffs` | `{}` | `{}` |
| `member` | true | true |
| `kl` | 0.00642363694083216 | 0.004117809443376492 |
| `flip.hi` | interior true, N `[]`, N_star `[]` | interior true, N `[]`, N_star `[]` |
| `source_pin_set` | 0bc65c2 | 0bc65c2 |
| `pins_digest` | `7cc51a1d28e3073c756f31c7fe16ea0f27433831ea38c3f5a98e14428000e50b` | the same |

Every expected value in the amendment's item 5 was met. The KL agrees at every digit.

**What was already known.** The result. This re-check tests nothing new: the amendment wrote down the expected line and fields before the run.

**The limit.** The original file's SHA-256 was never logged. So nothing shows that this file is byte-identical to the one of 2026-10-15. That it is the same certificate rests on the script, the KL and the fields above.

**Where the files are.** In the data folder named above, and copied to `handcert-2026-11-08/` beside this note, with the same layout. `SHA256SUMS` checks in both places.

| File | SHA-256 |
|---|---|
| `build_handcert.py` | `259cb50ea29450c33b214fc4dae6b0b6891fb314780bd9d966faa9cb772fa17f` |
| `handcert/HANDBUILT-interior-hi-H16bufhi.json` | `835d01f03f71a17fc64c57175460ef752a639cebad12c99ea9eb8c9fe7c0c020` |
| `verify-out.json` | `6958b7f8e99c1228ca7de3cce5921cfaca5778653f940fda42fceefabf1134d3` |
| `verify-err.txt` (empty) | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `SHA256SUMS` (the list of the four above) | `59956f701206a5c8e8dd00d15a517bca141abf1524efc41095c46918b26cbf8b` |

**What did not change.** The DB run's folder has no file modified since 2026-11-01, and its nine certificates in `certs/0bc65c2_dev_ops-f3-002_a000/` stay as they are. No cell, score or claim of the documented-only study changes.

**What it allows in the paper.** §4 and Appendices E and F, which say that "our results record that it passed", can now say that it passes.
