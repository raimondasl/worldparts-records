"""S2s: write screening/stage2-S2s.csv from S2s's stage-2 decision table.

Input: a tab-separated file with one line per stage-2 group and eight fields:
  dedup_group, decision (eligible|excluded), exclusion_code (empty if eligible), benchmark_id,
  unit (rule e), flags, evidence, reason.
A flags field that starts with "merged_into E...." (X-dup) is moved to the merged_into column.
The script checks that every id in the stage-2 group list appears exactly once, and fills record_ids
from this round's records (D:/worldparts-data/survey-e5a-supplement/records-full.jsonl).
Usage (CPython 3.12, from the repository root):
  python opsbench/survey-e5a-supplement/screening/s2s_stage2_sheet.py <decisions.tsv> <stage2-groups.json>
"""
import collections, csv, json, pathlib, re, sys

DATA = pathlib.Path("D:/worldparts-data/survey-e5a-supplement")
OUT = pathlib.Path(__file__).resolve().parent / "stage2-S2s.csv"
CODES = {"X-date", "X-type", "X-model", "X-gen", "X-gold", "X-interactive", "X-code", "X-lang", "X-access",
         "X-dup", "X-withdrawn"}
ID_RE = re.compile(r"^(arxiv:\d{4}\.\d{4,5}|gh:[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+|doi:10\.\S+|url:https://\S+)$")


def main():
    rows = [l.rstrip("\n").split("\t") for l in open(sys.argv[1], encoding="utf-8") if l.strip()]
    groups = json.load(open(sys.argv[2], encoding="utf-8"))
    recs = collections.defaultdict(list)
    for line in (DATA / "records-full.jsonl").open(encoding="utf-8"):
        r = json.loads(line)
        recs[r["dedup_group"]].append(r["record_id"])
    seen = collections.Counter(r[0] for r in rows)
    assert all(len(r) == 8 for r in rows), "every line needs eight fields"
    assert set(seen) == set(groups) and max(seen.values()) == 1, "groups missing, extra or repeated"
    out = []
    for g, dec, code, bid, unit, flags, evidence, reason in sorted(rows):
        assert dec in ("eligible", "excluded") and (dec == "eligible") == (code == ""), g
        assert dec == "eligible" or code in CODES, g
        assert ID_RE.match(bid), (g, bid)
        merged = ""
        m = re.match(r"^merged_into (E\d+)\s*;?\s*(.*)$", flags)
        if m:
            merged, flags = m.group(1), m.group(2)
        assert (code == "X-dup") == bool(merged), g
        out.append({"dedup_group": g, "record_ids": ";".join(sorted(recs[g])), "decision": dec,
                    "exclusion_code": code, "benchmark_id": bid, "unit": unit, "merged_into": merged,
                    "flags": flags, "evidence": evidence, "reason": reason, "screener": "S2s",
                    "model_id": "claude-opus-5-5"})
    with OUT.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(out)
    c = collections.Counter(r["decision"] for r in out)
    x = collections.Counter(r["exclusion_code"] for r in out if r["decision"] == "excluded")
    print(f"wrote {OUT} rows={len(out)} eligible={c['eligible']} excluded={c['excluded']}", dict(sorted(x.items())))


if __name__ == "__main__":
    main()
