"""Build screening/stage2-S1s.csv from S1s's stage-2 decisions file.

Usage:
    python s1s_build_stage2.py [DECISIONS_FILE]

DECISIONS_FILE (default D:/worldparts-data/survey-e5a-supplement/stage2/S1s/stage2-decisions.txt)
has one line per group, fields separated by " || ":
    group || eligible|excluded || code || benchmark_id || merged_into || unit || crit7 || evidence || flags || notes
crit7 gives I1..I7 in order: p = passes, f = fails, u = unclear, - = not assessed (checking stops
at the first failing criterion, main section 5 order).

The script checks that every group S1s sent to stage 2 (include or unsure in stage1-S1s.csv) has
exactly one decision, that eligible rows pass all seven criteria, and that excluded rows carry a
code from main section 5. It writes the sheet sorted by group, UTF-8, LF line endings.
"""
import csv
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROUND = HERE.parent
DEFAULT = Path("D:/worldparts-data/survey-e5a-supplement/stage2/S1s/stage2-decisions.txt")
CODES = ["X-date", "X-type", "X-model", "X-gen", "X-gold", "X-interactive", "X-code",
         "X-lang", "X-access", "X-dup", "X-withdrawn"]
WORD = {"p": "pass", "f": "fail", "u": "unclear", "-": ""}
COLS = ["dedup_group", "record_ids", "benchmark_id", "decision", "exclusion_code", "merged_into",
        "unit", "I1", "I2", "I3", "I4", "I5", "I6", "I7", "evidence", "flags", "notes",
        "screener", "model_id"]


def main():
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT
    stage1 = list(csv.DictReader((HERE / "stage1-S1s.csv").open(encoding="utf-8")))
    wanted = [r["dedup_group"] for r in stage1 if r["decision"] in ("include", "unsure")]
    records = {}
    for r in csv.DictReader((ROUND / "search" / "records.csv").open(encoding="utf-8")):
        records.setdefault(r["dedup_group"], []).append(r["record_id"])

    rows, problems = {}, []
    for n, line in enumerate(src.read_text(encoding="utf-8").split("\n"), 1):
        if not line.strip():
            continue
        f = line.split(" || ")
        if len(f) != 10:
            problems.append(f"line {n}: {len(f)} fields")
            continue
        g, dec, code, bid, merged, unit, crit, ev, flags, notes = [x.strip() for x in f]
        if g in rows:
            problems.append(f"line {n}: {g} decided twice")
        if not re.fullmatch(r"[pfu-]{7}", crit):
            problems.append(f"line {n}: {g} criteria '{crit}'")
            continue
        if dec == "eligible" and (crit != "ppppppp" or code):
            problems.append(f"line {n}: {g} eligible but criteria {crit} code {code}")
        if dec == "excluded" and code not in CODES:
            problems.append(f"line {n}: {g} bad code '{code}'")
        if dec not in ("eligible", "excluded"):
            problems.append(f"line {n}: {g} bad decision '{dec}'")
        if code == "X-dup" and not merged:
            problems.append(f"line {n}: {g} X-dup without merged_into")
        if not bid:
            problems.append(f"line {n}: {g} no benchmark id")
        row = {"dedup_group": g, "record_ids": ";".join(sorted(records.get(g, []))),
               "benchmark_id": bid, "decision": dec, "exclusion_code": code,
               "merged_into": merged, "unit": unit, "evidence": ev, "flags": flags,
               "notes": notes, "screener": "S1s", "model_id": "claude-opus-5-5"}
        for i, c in enumerate(crit, 1):
            row[f"I{i}"] = WORD[c]
        rows[g] = row

    missing = [g for g in wanted if g not in rows]
    extra = [g for g in rows if g not in set(wanted)]
    if missing:
        problems.append(f"no decision for {len(missing)} groups: {' '.join(missing)}")
    if extra:
        problems.append(f"decisions for groups not at stage 2: {' '.join(extra)}")
    if problems:
        print("\n".join(problems))
        sys.exit(1)

    out = HERE / "stage2-S1s.csv"
    with out.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=COLS, lineterminator="\n")
        w.writeheader()
        for g in sorted(rows):
            w.writerow(rows[g])
    elig = sum(r["decision"] == "eligible" for r in rows.values())
    by = {}
    for r in rows.values():
        if r["decision"] == "excluded":
            by[r["exclusion_code"]] = by.get(r["exclusion_code"], 0) + 1
    print(f"wrote {out}: {len(rows)} groups, {elig} eligible, {len(rows) - elig} excluded")
    print("excluded by code:", ", ".join(f"{c} {by[c]}" for c in CODES if c in by))


if __name__ == "__main__":
    main()
