"""Build screening/stage1.csv (S1 decisions, one row per record) and screening/stage1-check.csv (blind S2 list).

S1 screened each unique record once (one dedup group = one unique record); every record in the group
carries that decision. Decisions file: D:/worldparts-data/survey-e5a/s1/stage1-decisions.txt
(lines 'Dxxxx|I/E/U|code|reason'). The check sample follows PROTOCOL.md section 6 exactly.
"""
import csv, hashlib, math, pathlib, random, subprocess, sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
DEC = pathlib.Path("D:/worldparts-data/survey-e5a/s1/stage1-decisions.txt")
PROTOCOL_COMMIT = "2b2f73e7e527dcde327bb6f89f867f9b20ff580d"

blob = subprocess.run(["git", "show", f"{PROTOCOL_COMMIT}:opsbench/survey-e5a/PROTOCOL.md"],
                      capture_output=True, check=True, cwd=ROOT).stdout
sha = hashlib.sha256(blob).hexdigest()

dec = {}
for line in DEC.read_text(encoding="utf-8").splitlines():
    if not line.strip():
        continue
    g, d, code, reason = line.split("|", 3)
    dec[g] = ({"I": "include", "E": "exclude", "U": "unsure"}[d], code, reason)

with (ROOT / "search" / "records.csv").open(encoding="utf-8", newline="") as f:
    recs = list(csv.DictReader(f))

missing = sorted({r["dedup_group"] for r in recs} - dec.keys())
if missing:
    sys.exit(f"groups without a decision: {missing[:10]}")

with (HERE / "stage1.csv").open("w", encoding="utf-8", newline="") as f:
    w = csv.writer(f)
    w.writerow(["record_id", "dedup_group", "source", "title", "S1_decision", "S1_exclusion_code", "S1_reason"])
    for r in sorted(recs, key=lambda r: (r["dedup_group"], r["record_id"])):
        d, code, reason = dec[r["dedup_group"]]
        w.writerow([r["record_id"], r["dedup_group"], r["source"], r["title"], d, code, reason])

record_ids = [r["record_id"] for r in recs]
k = max(100, math.ceil(0.10 * len(record_ids)))
k = min(k, len(record_ids))
check = random.Random(f"{sha}:stage1-check").sample(sorted(record_ids), k)
byid = {r["record_id"]: r for r in recs}
with (HERE / "stage1-check.csv").open("w", encoding="utf-8", newline="") as f:
    w = csv.writer(f)
    w.writerow(["draw_order", "record_id", "source", "title", "url", "repo_url", "S2_decision", "S2_exclusion_code", "S2_reason"])
    for i, rid in enumerate(check, 1):
        r = byid[rid]
        w.writerow([i, rid, r["source"], r["title"], r["url"], r["repo_url"], "", "", ""])

print("python", sys.version.split()[0])
print("sha", sha)
print("records", len(record_ids), "unique records (groups)", len(dec), "check sample k", k)
from collections import Counter
print("S1 by unique record:", Counter(v[0] for v in dec.values()))
print("S1 by record:", Counter(dec[r["dedup_group"]][0] for r in recs))
