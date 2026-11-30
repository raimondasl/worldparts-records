"""S2s: draw the seeded stage-1 check sample (ADDENDUM section 6 and Appendix B).

group_ids are the groups screened at stage 1: every dedup group in search/records.csv
that is not record-level overlap (search/overlap-records.csv). The result is cross-checked
against the search runner's groups-after-overlap.json on D:.

Run from the repository root with CPython 3.12.
"""
import csv, hashlib, json, math, random, subprocess, sys

ADDENDUM_COMMIT = "d62507b5aa9cc81476449cb514430455545a538b"
PATH = "opsbench/survey-e5a-supplement/ADDENDUM.md"
BASE = "opsbench/survey-e5a-supplement/"

blob = subprocess.run(["git", "show", f"{ADDENDUM_COMMIT}:{PATH}"],
                      capture_output=True, check=True).stdout
sha = hashlib.sha256(blob).hexdigest()

with open(BASE + "search/records.csv", encoding="utf-8", newline="") as f:
    groups = {r["dedup_group"] for r in csv.DictReader(f)}
with open(BASE + "search/overlap-records.csv", encoding="utf-8", newline="") as f:
    overlap = {r["dedup_group"] for r in csv.DictReader(f)}
group_ids = groups - overlap

with open("D:/worldparts-data/survey-e5a-supplement/groups-after-overlap.json", encoding="utf-8") as f:
    runner_ids = set(json.load(f))
assert group_ids == runner_ids, "group set differs from the search runner's list"

N = len(group_ids)
k = min(N, max(100, math.ceil(N / 10)))
check = random.Random(f"{sha}:stage1-check").sample(sorted(group_ids), k)

print(json.dumps({"python": sys.version, "addendum_commit": ADDENDUM_COMMIT,
                  "sha256": sha, "N": N, "k": k, "check": check}, indent=1))
