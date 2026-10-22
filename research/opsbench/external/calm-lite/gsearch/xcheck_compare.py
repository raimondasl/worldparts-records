"""Compare the general search's CLadder cross-check with the frozen code's exact-reading, any-value C1 items.

    python xcheck_compare.py XCHECK.jsonl

Frozen: dev-summary.json c1_item_ids_by_reading['exact|generator']['box'] (294 development items)."""
import collections
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SUMMARY = os.path.normpath(os.path.join(HERE, "..", "..", "cladder", "dev-summary.json"))


def main(path):
    frozen = set(json.load(open(SUMMARY, encoding="utf-8"))["c1_item_ids_by_reading"]["exact|generator"]["box"])
    rows = [json.loads(line) for line in open(path, encoding="utf-8")]
    status = collections.Counter(r["status"] for r in rows)
    ni = [r for r in rows if not r["identified"]]
    ours = {r["item_id"] for r in ni if r["status"] == "C1"}
    covered = {r["item_id"] for r in ni}
    fz = frozen & covered
    by = collections.defaultdict(lambda: [0, 0, 0, 0])
    for r in ni:
        x = by[f"{r['qt']}|{r['graph']}"]
        x[0] += 1
        x[1] += r["status"] == "C1"
        x[2] += r["item_id"] in frozen
        x[3] += (r["status"] == "C1") == (r["item_id"] in frozen)
    ident = [r for r in rows if r["identified"]]
    print("items:", len(rows), dict(status))
    print("non-identified pairs (n, general C1, frozen C1, agree):", {k: tuple(v) for k, v in by.items()})
    print(f"C1 agreement on {len(covered)} items: both {len(ours & fz)}, only general {len(ours - fz)}, "
          f"only frozen {len(fz - ours)}")
    print(f"frozen C1 items not covered here: {len(frozen - covered)}")
    print(f"identified pairs: {len(ident)} items, general C1 {sum(r['status'] == 'C1' for r in ident)} "
          f"(must be 0); pairs {len({(r['qt'], r['graph']) for r in ident})}")
    print("only general:", sorted(ours - fz)[:30])
    print("only frozen:", sorted(fz - ours)[:30])
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1]))
