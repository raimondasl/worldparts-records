"""Coding agreement before adjudication (ADDENDUM.md section 10, step 7).

Reads the two committed coding sheets (coder A3, paper first; coder B3, code
first) and reports, for R1, R2, R3, R4, the headline indicator H, and the extra
rows R4a and R4b:
  - Cohen's kappa, unweighted, with categories as coded ("unclear" and
    "not_applicable" are categories of their own);
  - percent agreement;
  - the confusion table (rows A3, columns B3).
Kappa is "undefined" when chance agreement is 1.
H = 1 when R1 = yes and R3 is privileged_view or none, else 0.

Run from the repository root:
  python opsbench/survey-e5a-supplement/analysis/kappa.py > opsbench/survey-e5a-supplement/analysis/kappa.txt
It only parses JSON and counts.
"""
import hashlib, json, sys
from collections import Counter
from pathlib import Path

ROOT = Path("opsbench/survey-e5a-supplement")
SHEETS = {"A3": ROOT / "coding/A3/coding-A3.json", "B3": ROOT / "coding/B3/coding-B3.json"}
SAMPLE = ROOT / "sample/sample.json"
ITEMS = ["R1", "R2", "R3", "R4", "H", "R4a", "R4b"]
FIELD = {"R4a": "R4a_undetermined_option", "R4b": "R4b_multiple_accepted"}


def h_of(u):
    return "1" if u["R1"] == "yes" and u["R3"] in ("privileged_view", "none") else "0"


def value(u, item):
    if item == "H":
        return h_of(u)
    return str(u[FIELD.get(item, item)]).strip()


def kappa(pairs):
    n = len(pairs)
    po = sum(a == b for a, b in pairs) / n
    ca, cb = Counter(a for a, _ in pairs), Counter(b for _, b in pairs)
    pe = sum(ca[c] * cb[c] for c in set(ca) | set(cb)) / (n * n)
    k = None if abs(1 - pe) < 1e-12 else (po - pe) / (1 - pe)
    return po, pe, k


def main():
    sys.stdout.reconfigure(encoding="utf-8", newline="\n")
    sample_ids = [s["benchmark_id"] for s in json.loads(SAMPLE.read_text(encoding="utf-8"))["sample"]]
    sheets = {}
    print("E5(a) supplement: coding agreement before adjudication")
    print("Python", sys.version.split()[0])
    for coder, path in SHEETS.items():
        raw = path.read_bytes()
        print(f"sheet {coder}: {path.as_posix()}  sha256 {hashlib.sha256(raw).hexdigest()}")
        d = json.loads(raw.decode("utf-8"))
        units = {u["benchmark_id"]: u for u in d["units"]}
        assert sorted(units) == sorted(sample_ids), f"{coder}: units differ from sample.json"
        sheets[coder] = units
    ids = sample_ids
    print(f"units: {len(ids)} (order of sample.json)")
    print("Confusion tables: rows are coder A3 (paper first), columns coder B3 (code first).")
    print()
    summary = []
    for item in ITEMS:
        pairs = [(value(sheets["A3"][i], item), value(sheets["B3"][i], item)) for i in ids]
        po, pe, k = kappa(pairs)
        cats = sorted(set(a for a, _ in pairs) | set(b for _, b in pairs))
        ks = "undefined (chance agreement = 1)" if k is None else f"{k:.3f}"
        summary.append((item, f"{po*100:.0f} %", ks))
        print(f"== {item}")
        print(f"agreement {sum(a == b for a, b in pairs)}/{len(pairs)} = {po*100:.1f} %; chance agreement {pe:.3f}; Cohen's kappa {ks}")
        w = max(len(c) for c in cats + ["A3 vs B3"]) + 2
        print("A3 vs B3".ljust(w) + "".join(c.ljust(w) for c in cats))
        for ra in cats:
            print(ra.ljust(w) + "".join(str(sum(1 for a, b in pairs if a == ra and b == cb)).ljust(w) for cb in cats))
        dis = [(i, a, b) for i, (a, b) in zip(ids, pairs) if a != b]
        for i, a, b in dis:
            print(f"  disagreement: {i}: A3 {a}, B3 {b}")
        print()
    print("== Summary (item, percent agreement, kappa)")
    for row in summary:
        print(" | ".join(row))
    kA = sum(h_of(sheets["A3"][i]) == "1" for i in ids)
    kB = sum(h_of(sheets["B3"][i]) == "1" for i in ids)
    print()
    print(f"H = 1 on sheet A3: {kA} of {len(ids)}; on sheet B3: {kB} of {len(ids)} (before adjudication)")


if __name__ == "__main__":
    main()
