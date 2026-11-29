"""Coder agreement on the five re-coded units, before adjudication (PROTOCOL.md section 10).

The five units are the official units whose codes came from the first coding
round: the four carry-over units in sample/to-code.json (CompliBench, LEGO
Co-builder T3, LLMThinkBench Median, Enigmata Crypto KKA) and Hyperphantasia
Seven Segments (coder A's first-round sheet was reused). Fresh coders A2
(paper first) and B2 (code first) re-coded them from scratch:
coding/recode-A2.json and coding/recode-B2.json (commits d027d01 and 869563a).

For R1, R2, R3, R4 and the headline indicator H it writes Cohen's kappa
(unweighted), percent agreement and the confusion table, with the same
functions and conventions as analysis/kappa_official.py: categories as coded,
"unclear" and "not_applicable" as categories of their own, kappa undefined
when chance agreement is 1. Supplementary rows: R4a and R4b, and the same
statistics on all 15 official units with the re-coded pairs in place of the
first-round pairs (the other 10 units keep both coders' official-round items).

No code is changed: the sheets are read as committed.

Only parses text and counts. Run from the repository root:
    uv run --no-project --python 3.12 python opsbench/survey-e5a/analysis/kappa_recode.py
"""
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
from kappa_official import kappa, render, fmt_k, norm, h_value, round_of  # noqa: E402

RECODE = {"A": ROOT / "coding" / "recode-A2.json", "B": ROOT / "coding" / "recode-B2.json"}
OLD = {"A": ROOT / "coding-A.json", "B": ROOT / "coding-B.json"}
SAMPLE = ROOT / "sample" / "sample.json"
TO_CODE = ROOT / "sample" / "to-code.json"
OUT = HERE / "kappa-recode.txt"

ITEMS = ["R1", "R2", "R3", "R4", "H"]
SUPP = ["R4a_undetermined_option", "R4b_multiple_accepted"]
HYPER = "arxiv:2507.11932"  # Hyperphantasia: coder A's first-round sheet had been reused


def main():
    raw = {w: RECODE[w].read_bytes() for w in "AB"}
    docs = {w: json.loads(raw[w].decode("utf-8")) for w in "AB"}
    rec = {"A": {it["benchmark_id"]: it for it in docs["A"]["sheets"]},
           "B": {it["benchmark_id"]: it for it in docs["B"]["units"]}}
    old_raw = {w: OLD[w].read_bytes() for w in "AB"}
    old = {w: json.loads(old_raw[w].decode("utf-8"))["items"] for w in "AB"}
    sample = json.loads(SAMPLE.read_text(encoding="utf-8"))
    to_code = json.loads(TO_CODE.read_text(encoding="utf-8"))

    five = [u["benchmark_id"] for u in to_code["carry_over"]] + [HYPER]
    assert len(five) == 5
    for w in "AB":
        assert set(rec[w]) == set(five), (w, sorted(rec[w]))
        summ = {s["benchmark_id"]: s for s in docs[w]["summary"]}
        for b in five:
            it = rec[w][b]
            # the summary table must match the sheet, and its H must follow from R1 and R3
            for item in ("R1", "R2", "R3", "R4"):
                assert norm(summ[b][item]) == norm(it[item]), (w, b, item)
            assert norm(summ[b]["R4a"]) == norm(it["R4a_undetermined_option"]), (w, b)
            assert norm(summ[b]["R4b"]) == norm(it["R4b_multiple_accepted"]), (w, b)
            assert str(summ[b]["H"]) == h_value(it), (w, b, "H")

    units = sample["coding_units"]
    ids = [u["benchmark_id"] for u in units]
    names = {u["benchmark_id"]: u["name"].split(" (")[0] for u in units}
    fams = {u["benchmark_id"]: u["family"] for u in units}
    assert set(five) <= set(ids) and len(ids) == 15

    def old_official(w, b):
        found = [it for it in old[w] if it["benchmark_id"] == b and round_of(it) == "official"]
        assert len(found) == 1, (w, b, len(found))
        return found[0]

    chosen = {}
    for b in ids:
        if b in five:
            chosen[b] = {w: (rec[w][b], f"recode-{w}2") for w in "AB"}
        else:
            chosen[b] = {w: (old_official(w, b), "official round") for w in "AB"}

    lines = ["# Coder agreement on the five re-coded units, before adjudication (E5(a) survey)", "",
             f"Python {sys.version.split()[0]}",
             f"coding/recode-A2.json sha256 {hashlib.sha256(raw['A']).hexdigest()}",
             f"coding/recode-B2.json sha256 {hashlib.sha256(raw['B']).hexdigest()}",
             f"coding-A.json sha256 {hashlib.sha256(old_raw['A']).hexdigest()} (official-round items of the other 10 units, supplementary block only)",
             f"coding-B.json sha256 {hashlib.sha256(old_raw['B']).hexdigest()} (same)",
             f"sample/sample.json sha256 {hashlib.sha256(SAMPLE.read_bytes()).hexdigest()}",
             "Written before any adjudication of the re-coded units. 'A' below is coder A2 (paper first), "
             "'B' is coder B2 (code first) for the five units.", ""]

    lines.append("## The five units")
    for b in five:
        lines.append(f"- {b} ({names[b]}), official family: {fams[b]}")
        for w in "AB":
            it = rec[w][b]
            lines.append(f"  - {w}2: family '{it['family'][:70]}'; R1 {norm(it['R1'])}, R2 {norm(it['R2'])}, "
                         f"R3 {norm(it['R3'])}, R4 {norm(it['R4'])} ({norm(it['R4a_undetermined_option'])}/"
                         f"{norm(it['R4b_multiple_accepted'])}), H {h_value(it)}")
    lines.append("")

    def block(title, subset):
        lines.append(f"## {title}")
        lines.append("")
        summary = []
        for item in ITEMS + SUPP:
            pairs = [(h_value(chosen[b]["A"][0]) if item == "H" else norm(chosen[b]["A"][0][item]),
                      h_value(chosen[b]["B"][0]) if item == "H" else norm(chosen[b]["B"][0][item]))
                     for b in subset]
            res = kappa(pairs)
            label = item if item in ITEMS else item + " (supplementary)"
            render(label, res, lines)
            dis = [f"{b} {names[b]} (A {x}, B {y})" for b, (x, y) in zip(subset, pairs) if x != y]
            lines.append("Disagreements: " + (", ".join(dis) if dis else "none"))
            lines.append("")
            summary.append((label, res))
        lines.append(f"Summary, {title}:")
        lines.append("")
        lines.append("| Item | n | Agreement | Kappa |")
        lines.append("|---|---|---|---|")
        for label, res in summary:
            lines.append(f"| {label} | {res['n']} | {res['agree']}/{res['n']} ({res['po']:.0%}) | {fmt_k(res['kappa'])} |")
        lines.append("")

    block("The five re-coded units (coders A2 and B2)", five)
    block("Supplementary: all 15 official units, re-coded pairs in place of the first-round pairs", ids)

    lines.append("## Headline indicator from each sheet before adjudication")
    for w in "AB":
        k5 = sum(1 for b in five if h_value(rec[w][b]) == "1")
        k15 = sum(1 for b in ids if h_value(chosen[b][w][0]) == "1")
        lines.append(f"- Coder {w}2 on the five: H = 1 for {k5} of 5; coder {w} official-round sheet plus "
                     f"{w}2 on the five: H = 1 for {k15} of 15")
    lines.append("")

    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
