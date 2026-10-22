"""Aggregate counts of a CaLM run (calm_check.py outputs), per type; no item ids printed.

    python summarize_calm.py OUT_ATE.jsonl OUT_CDE.jsonl ... [--items FILE.json ...]

Per type: items, statuses (C1, C3, none, no model prints the numbers, error), structurally zero items, and, for
items whose exact range collapses (identified), whether the sign of the effect computed from the printing models
equals the sign the item's own Step 7 states (a description of the key: class B if not)."""
import argparse
import collections
import json
import re


def step7_sign(item):
    s7 = (item.get("Reason") or {}).get("Step 7", "") if isinstance(item.get("Reason"), dict) else ""
    m = re.search(r"([<>=])\s*0\s*so the answer", s7)
    return {"<": -1, ">": 1, "=": 0}.get(m.group(1)) if m else None


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("outs", nargs="+")
    ap.add_argument("--items", nargs="*", default=[])
    a = ap.parse_args(argv)
    items = {}
    for f in a.items:
        for line in open(f, encoding="utf-8"):
            if line.strip():
                x = json.loads(line)
                items[(x["Type"], x["index"])] = x
    for f in a.outs:
        rows = [json.loads(line) for line in open(f, encoding="utf-8") if line.strip()]
        t = rows[0]["type"] if rows else "?"
        st = collections.Counter(r["status"] for r in rows)
        zero = sum(1 for r in rows if (r.get("query") or {}).get("structural_zero"))
        sign_ok = sign_bad = sign_na = 0
        for r in rows:
            rng = r.get("exact_range")
            x = items.get((r["type"], r["index"]))
            if r["status"] != "none" or not rng or None in rng or x is None or abs(rng[1] - rng[0]) > 1e-6:
                continue
            s = step7_sign(x)
            v = 0.5 * (rng[0] + rng[1])
            ours = 0 if abs(v) < 1e-9 else (1 if v > 0 else -1)
            if s is None:
                sign_na += 1
            elif s == ours:
                sign_ok += 1
            else:
                sign_bad += 1
        print(f"{t}: n {len(rows)}; {dict(st)}; structurally zero {zero}; "
              f"collapsed effect sign vs Step 7: same {sign_ok}, different {sign_bad}, no Step 7 sign {sign_na}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
