"""Build screening/stage2-S1.csv, sample/eligible-provisional-S1.txt and screening/prisma-counts.json.

Input: S1's stage-2 decisions, one line per stage-2 dedup group, in
D:/worldparts-data/survey-e5a/s1/stage2-decisions.txt with the fields
  group|benchmark_id|name|EL or EX|code|I1|I2|I3|I4|I5|first_public_date|notes
Each I-field is "y: evidence", "n: evidence" or "-" (not reached: criteria are checked in section 5 order
and the first failing one gives the exclusion code). Stage-1 decisions come from stage1-decisions.txt.

Only S1 has screened. S2 and the adjudicator J have not, so the eligible list written here is
provisional and is NOT sample/eligible.txt (see DEVIATIONS.md).
"""
import csv, json, pathlib, re, sys
from collections import Counter, defaultdict

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
S1 = pathlib.Path("D:/worldparts-data/survey-e5a/s1")
WINDOW = ("2023-01-01", "2026-09-30")

recs = list(csv.DictReader((ROOT / "search" / "records.csv").open(encoding="utf-8", newline="")))
by_group = defaultdict(list)
for r in recs:
    by_group[r["dedup_group"]].append(r)

stage1 = {}
for line in (S1 / "stage1-decisions.txt").read_text(encoding="utf-8").splitlines():
    if line.strip():
        g, d, code, reason = line.split("|", 3)
        stage1[g] = (d, code, reason)

rows = []
for line in (S1 / "stage2-decisions.txt").read_text(encoding="utf-8").splitlines():
    if not line.strip():
        continue
    p = line.split("|")
    p += [""] * (12 - len(p))
    rows.append(p[:12])

st2_groups = sorted(g for g, v in stage1.items() if v[0] in ("I", "U"))
decided = sorted(p[0] for p in rows)
if st2_groups != decided:
    sys.exit(f"stage-2 groups and decisions differ: {sorted(set(st2_groups) ^ set(decided))[:10]}")

for p in rows:
    assert p[3] in ("EL", "EX"), p[0]
    if p[3] == "EL":
        assert all(p[i].startswith("y") for i in range(5, 10)), p[0]
        assert WINDOW[0] <= p[10] <= WINDOW[1], p[0]
    assert re.match(r"^(arxiv:\d{4}\.\d{4,5}(#[\w.-]+)?|doi:10\.\S+|gh:[a-z0-9_.-]+/[a-z0-9_.-]+|url:\S+)$", p[1]), p[1]

with (HERE / "stage2-S1.csv").open("w", encoding="utf-8", newline="") as f:
    w = csv.writer(f)
    w.writerow(["dedup_group", "record_ids", "benchmark_id", "name", "S1_decision", "S1_exclusion_code",
                "I1_benchmark", "I2_generated", "I3_automated_gold", "I4_static", "I5_public_code",
                "I6_english", "I7_first_public_version", "notes"])
    for p in sorted(rows):
        g = p[0]
        el = p[3] == "EL"
        i6 = "y: paper or README in English" if el else "-"
        i7 = (f"y: {p[10]}" if el else (p[10] or "-"))
        w.writerow([g, ";".join(r["record_id"] for r in by_group[g]), p[1], p[2],
                    "eligible" if el else "excluded", "" if el else p[4],
                    p[5], p[6], p[7], p[8], p[9], i6, i7, p[11]])

# benchmark level: one benchmark id may cover several groups (duplicates and versions, X-dup)
bench = defaultdict(list)
for p in rows:
    bench[p[1]].append(p)
bench_status = {}
for bid, ps in bench.items():
    if any(p[3] == "EL" for p in ps):
        bench_status[bid] = "eligible"
    else:
        codes = [p[4] for p in ps if p[4] != "X-dup"]
        bench_status[bid] = codes[0] if codes else "X-dup"
eligible = sorted(b for b, s in bench_status.items() if s == "eligible")
(ROOT / "sample").mkdir(exist_ok=True)
(ROOT / "sample" / "eligible-provisional-S1.txt").write_text("\n".join(eligible) + "\n", encoding="utf-8")

# PRISMA-style counts
per_query = Counter()
for r in recs:
    for q in r["query_ids"].split(";"):
        per_query[(r["source"], q)] += 1
st1_codes = Counter(v[1] for g, v in stage1.items() if v[0] == "E")
counts = {
    "records_total": len(recs),
    "records_per_source": dict(Counter(r["source"] for r in recs)),
    "records_per_source_query": {f"{s} {q}": n for (s, q), n in sorted(per_query.items())},
    "unique_records_dedup_groups_as_built": len(by_group),
    "stage1_groups_include": sum(1 for v in stage1.values() if v[0] == "I"),
    "stage1_groups_unsure": sum(1 for v in stage1.values() if v[0] == "U"),
    "stage1_groups_excluded": sum(1 for v in stage1.values() if v[0] == "E"),
    "stage1_excluded_by_code": dict(st1_codes.most_common()),
    "stage2_groups_assessed": len(rows),
    "stage2_records_assessed": sum(len(by_group[p[0]]) for p in rows),
    "stage2_groups_by_decision": dict(Counter(p[3] for p in rows)),
    "stage2_groups_excluded_by_code": dict(Counter(p[4] for p in rows if p[3] == "EX").most_common()),
    "benchmarks_assessed": len(bench),
    "benchmarks_excluded_by_reason": dict(Counter(s for s in bench_status.values() if s != "eligible").most_common()),
    "benchmarks_eligible_provisional_S1": len(eligible),
}
(HERE / "prisma-counts.json").write_text(json.dumps(counts, indent=2) + "\n", encoding="utf-8")
print("python", sys.version.split()[0])
print(json.dumps(counts, indent=2))
