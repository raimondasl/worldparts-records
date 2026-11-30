"""Build screening/stage1-S1s.csv from screener S1s's stage-1 decisions (ADDENDUM.md section 6).

Inputs:
- this round's search/records.csv (record ids, titles, dates, sources per deduplication group);
- D:/worldparts-data/survey-e5a-supplement/groups-after-overlap.json (the groups screened at stage 1);
- D:/worldparts-data/survey-e5a-supplement/screening-S1s/stage1-decisions.tsv
  (one line per group: group, I|U|X, exclusion code or "-", reason; written by S1s while reading
  the stage-1 view);
- D:/worldparts-data/survey-e5a-supplement/screening-S1s/abs-review/ar-*.txt (the groups first
  excluded on the title and then re-read with the full abstract; see DEVIATIONS.md).

Output: screening/stage1-S1s.csv, UTF-8, LF line endings, one row per group, sorted by group id.
It makes no decision. Only stdlib. Run: uv run --no-project --python 3.12 python s1s_build_stage1.py
"""
import collections
import csv
import json
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
ROUND = HERE.parent
DATA = pathlib.Path("D:/worldparts-data/survey-e5a-supplement")
DECISIONS = DATA / "screening-S1s" / "stage1-decisions.tsv"
ABS_REVIEW = DATA / "screening-S1s" / "abs-review"
OUT = HERE / "stage1-S1s.csv"

SCREENER = "S1s"
MODEL_ID = "claude-opus-5-5"
DECISION_WORD = {"I": "include", "U": "unsure", "X": "exclude"}
CODES = {"X-date", "X-type", "X-model", "X-gen", "X-gold", "X-interactive", "X-code",
         "X-lang", "X-access", "X-dup", "X-withdrawn"}
MERGED_RE = re.compile(r"merged_into (E\d{4})")


def main():
    groups = json.loads((DATA / "groups-after-overlap.json").read_text(encoding="utf-8"))
    gset = set(groups)

    recs = collections.defaultdict(list)
    with open(ROUND / "search" / "records.csv", encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            if row["dedup_group"] in gset:
                recs[row["dedup_group"]].append(row)

    dec = {}
    for ln in DECISIONS.read_text(encoding="utf-8").splitlines():
        if not ln.strip():
            continue
        parts = ln.split("\t")
        if len(parts) != 4:
            sys.exit(f"bad line: {ln!r}")
        g, d, code, reason = parts
        if g in dec:
            sys.exit(f"duplicate decision for {g}")
        if d not in DECISION_WORD:
            sys.exit(f"bad decision {d!r} for {g}")
        if d == "X" and code not in CODES:
            sys.exit(f"bad code {code!r} for {g}")
        if d != "X" and code != "-":
            sys.exit(f"code given for non-exclusion {g}")
        dec[g] = (d, code, reason)

    missing = [g for g in groups if g not in dec]
    extra = [g for g in dec if g not in gset]
    if missing or extra:
        sys.exit(f"missing {missing[:10]} extra {extra[:10]}")

    second_pass = set()
    for p in sorted(ABS_REVIEW.glob("ar-*.txt")):
        for ln in p.read_text(encoding="utf-8").splitlines():
            m = re.match(r"^(E\d{4}) \| ", ln)
            if m:
                second_pass.add(m.group(1))

    rows = []
    for g in sorted(groups):
        rs = recs[g]
        if not rs:
            sys.exit(f"no records for {g}")
        # title: an arXiv record's title if there is one, else the first record's
        rs_sorted = sorted(rs, key=lambda r: (r["source"] != "arxiv", r["record_id"]))
        title = rs_sorted[0]["title"]
        dates = sorted(r["first_version_date"] for r in rs if r["first_version_date"])
        d, code, reason = dec[g]
        merged = ""
        if code == "X-dup":
            m = MERGED_RE.search(reason)
            merged = m.group(1) if m else ""
        if g in second_pass and d == "X":
            reason += " [excluded on the title first; abstract read in a second pass, decision kept]"
        elif g in second_pass:
            reason += " [excluded on the title first; changed after reading the abstract]"
        rows.append({
            "dedup_group": g,
            "record_ids": ";".join(sorted(r["record_id"] for r in rs)),
            "title": title,
            "first_version_date": dates[0] if dates else "",
            "sources": ";".join(sorted({r["source"] for r in rs})),
            "decision": DECISION_WORD[d],
            "exclusion_code": code if d == "X" else "",
            "merged_into": merged,
            "reason": reason,
            "screener": SCREENER,
            "model_id": MODEL_ID,
        })

    with open(OUT, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)

    c = collections.Counter(r["decision"] for r in rows)
    cx = collections.Counter(r["exclusion_code"] for r in rows if r["decision"] == "exclude")
    print("groups", len(rows), dict(c))
    print("exclusions by code", dict(sorted(cx.items())))
    print("second-pass groups", len(second_pass),
          "changed", sum(1 for r in rows if r["dedup_group"] in second_pass and r["decision"] != "exclude"))


if __name__ == "__main__":
    main()
