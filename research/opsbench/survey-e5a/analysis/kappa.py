"""Agreement between coder A and coder B before adjudication (PROTOCOL.md section 10).

Reads coding-A.json and coding-B.json (one object per benchmark, Appendix B fields)
and writes, for R1, R2, R3, R4 and the headline indicator H:
  - Cohen's kappa, unweighted, over all coded benchmarks;
  - percent agreement;
  - the confusion table.
Categories are taken as coded; "unclear" and "not_applicable" are categories of
their own. Kappa is reported as undefined when chance agreement is 1.

Also reported, as supplementary rows (not in the protocol):
  - R4a and R4b separately;
  - the same statistics on the benchmarks where both coders coded the same task
    family (the coders drew different families for three benchmarks, so on
    those their codes describe different units).

Only parses text and counts. Run from the repository root:
    uv run --no-project --python 3.12 python opsbench/survey-e5a/analysis/kappa.py
"""
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
FILES = {"A": ROOT / "coding-A.json", "B": ROOT / "coding-B.json"}
OUT = HERE / "kappa.txt"

ITEMS = ["R1", "R2", "R3", "R4", "H"]
SUPP = ["R4a_undetermined_option", "R4b_multiple_accepted"]


def norm(v):
    return str(v).strip().lower().replace(" ", "_")


def h_value(item):
    r1, r3 = norm(item["R1"]), norm(item["R3"])
    return "1" if (r1 == "yes" and r3 in ("privileged_view", "none")) else "0"


# Benchmarks where the two coders coded different task families (read from the
# "family" fields of the two sheets; listed here so the subset is explicit):
#   SIBB: A gen_reminder_with_calendar_event, B move_reminder_between_lists
#   Hyperphantasia: A Seven Segments, B triangle_completion (Linear Trajectory)
#   Graph2Eval: A all document-understanding task types as one family, B summarization only
DIFFERENT_FAMILY = {"gh:maziars/sibb", "arxiv:2507.11932", "arxiv:2510.00507"}


def kappa(pairs):
    n = len(pairs)
    cats = sorted({a for a, _ in pairs} | {b for _, b in pairs})
    agree = sum(1 for a, b in pairs if a == b)
    po = agree / n
    ca, cb = Counter(a for a, _ in pairs), Counter(b for _, b in pairs)
    pe = sum((ca[c] / n) * (cb[c] / n) for c in cats)
    k = None if abs(1 - pe) < 1e-12 else (po - pe) / (1 - pe)
    table = {(x, y): 0 for x in cats for y in cats}
    for a, b in pairs:
        table[(a, b)] += 1
    return {"n": n, "agree": agree, "po": po, "pe": pe, "kappa": k,
            "cats": cats, "table": table}


def fmt_k(k):
    return "undefined (chance agreement = 1)" if k is None else f"{k:.3f}"


def render(name, res, lines):
    lines.append(f"### {name}")
    lines.append(f"n = {res['n']}; agreement {res['agree']}/{res['n']} = {res['po']:.1%}; "
                 f"chance agreement {res['pe']:.3f}; Cohen's kappa {fmt_k(res['kappa'])}")
    cats = res["cats"]
    w = max(14, max(len(c) for c in cats) + 2)
    lines.append("Confusion table (rows: coder A, columns: coder B)")
    lines.append("".ljust(w) + "".join(c.ljust(w) for c in cats))
    for x in cats:
        lines.append(x.ljust(w) + "".join(str(res["table"][(x, y)]).ljust(w) for y in cats))
    lines.append("")


def main():
    sheets, hashes = {}, {}
    for who, p in FILES.items():
        raw = p.read_bytes()
        hashes[who] = hashlib.sha256(raw).hexdigest()
        sheets[who] = {it["benchmark_id"]: it for it in json.loads(raw.decode("utf-8"))["items"]}
    ids = sorted(sheets["A"])
    assert ids == sorted(sheets["B"]), "the two sheets cover different benchmarks"

    for who in sheets:
        for bid, it in sheets[who].items():
            assert norm(it["H"]) == h_value(it), f"{who} {bid}: stored H does not match R1/R3"

    same_family = [b for b in ids if b not in DIFFERENT_FAMILY]

    lines = ["# Coder agreement before adjudication (E5(a) survey)", "",
             f"Python {sys.version.split()[0]}",
             f"coding-A.json sha256 {hashes['A']}",
             f"coding-B.json sha256 {hashes['B']}",
             f"Benchmarks coded by both: {len(ids)}", ""]

    lines.append("## Families coded")
    for b in ids:
        fa, fb = sheets["A"][b]["family"], sheets["B"][b]["family"]
        mark = "same" if b in same_family else "DIFFERENT"
        lines.append(f"- {b} ({sheets['A'][b]['name']}): {mark}. A: {fa[:70]} | B: {fb[:70]}")
    lines.append("")

    def block(title, subset):
        lines.append(f"## {title}")
        lines.append("")
        summary = []
        for item in ITEMS + SUPP:
            pairs = [(h_value(sheets["A"][b]) if item == "H" else norm(sheets["A"][b][item]),
                      h_value(sheets["B"][b]) if item == "H" else norm(sheets["B"][b][item]))
                     for b in subset]
            res = kappa(pairs)
            label = item if item in ITEMS else item + " (supplementary)"
            render(label, res, lines)
            summary.append((label, res))
            dis = [f"{b} (A {x}, B {y})" for b, (x, y) in zip(subset, pairs) if x != y]
            lines.insert(len(lines) - 1, "Disagreements: " + (", ".join(dis) if dis else "none"))
        lines.append(f"Summary, {title}:")
        lines.append("| Item | n | Agreement | Kappa |")
        lines.append("|---|---|---|---|")
        for label, res in summary:
            lines.append(f"| {label} | {res['n']} | {res['agree']}/{res['n']} ({res['po']:.0%}) | {fmt_k(res['kappa'])} |")
        lines.append("")

    block("All coded benchmarks (the protocol's statistic)", ids)
    block(f"Supplementary: benchmarks where both coders coded the same family ({len(same_family)})", same_family)

    lines.append("## Headline from each sheet before adjudication (sensitivity analysis 4)")
    for who in ("A", "B"):
        k = sum(1 for b in ids if h_value(sheets[who][b]) == "1")
        lines.append(f"- Coder {who}: H = 1 for {k} of {len(ids)}")
    lines.append("")

    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
