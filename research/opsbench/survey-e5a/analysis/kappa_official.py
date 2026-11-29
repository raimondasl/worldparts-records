"""Coder agreement on the official sample, before final adjudication (PROTOCOL.md section 10).

The official coding units are the 15 in sample/sample.json ("coding_units"),
with SSLogic (arxiv:2602.13218) in place of PeerGuard, as J confirmed
(DEVIATIONS.md item 63). For each unit the script takes one item from each
coder's sheet:
  - carry-over units (sample/to-code.json "carry_over"): the provisional item,
    because both coders coded the official family at the official pin;
  - Hyperphantasia: coder A's provisional item (Seven Segments, the official
    family) and coder B's official-round item;
  - every other unit: the official-round item of each coder.
No code is changed: the sheets are read as committed.

For R1, R2, R3, R4 and the headline indicator H it writes Cohen's kappa
(unweighted), percent agreement and the confusion table. Categories are as
coded; "unclear" and "not_applicable" are categories of their own; kappa is
undefined when chance agreement is 1. Supplementary rows: R4a and R4b, and the
same statistics on the 10 units both coders coded in the official round
(the 11 new units less Hyperphantasia, where coder A's sheet is provisional).

Only parses text and counts. Run from the repository root:
    uv run --no-project --python 3.12 python opsbench/survey-e5a/analysis/kappa_official.py
"""
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
FILES = {"A": ROOT / "coding-A.json", "B": ROOT / "coding-B.json"}
SAMPLE = ROOT / "sample" / "sample.json"
TO_CODE = ROOT / "sample" / "to-code.json"
OUT = HERE / "kappa-official.txt"

ITEMS = ["R1", "R2", "R3", "R4", "H"]
SUPP = ["R4a_undetermined_option", "R4b_multiple_accepted"]

REPLACED = "gh:bhavishya011/research-integrity-gym"  # PeerGuard, I4 (DEVIATIONS item 63)
REPLACEMENT = "arxiv:2602.13218"                     # SSLogic, first unused reserve
A_PROVISIONAL_REUSED = {"arxiv:2507.11932"}          # Hyperphantasia: A's Seven Segments sheet


def norm(v):
    return str(v).strip().lower().replace(" ", "_")


def h_value(item):
    r1, r3 = norm(item["R1"]), norm(item["R3"])
    return "1" if (r1 == "yes" and r3 in ("privileged_view", "none")) else "0"


def round_of(item):
    r = str(item.get("coding_round", item.get("round", "")))
    return "official" if r.startswith("official") else "provisional"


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
    return {"n": n, "agree": agree, "po": po, "pe": pe, "kappa": k, "cats": cats, "table": table}


def fmt_k(k):
    return "undefined (chance agreement = 1)" if k is None else f"{k:.3f}"


def render(name, res, lines):
    lines.append(f"### {name}")
    lines.append(f"n = {res['n']}; agreement {res['agree']}/{res['n']} = {res['po']:.1%}; "
                 f"chance agreement {res['pe']:.3f}; Cohen's kappa {fmt_k(res['kappa'])}")
    cats = res["cats"]
    w = max(16, max(len(c) for c in cats) + 2)
    lines.append("Confusion table (rows: coder A, columns: coder B)")
    lines.append("".ljust(w) + "".join(c.ljust(w) for c in cats))
    for x in cats:
        lines.append(x.ljust(w) + "".join(str(res["table"][(x, y)]).ljust(w) for y in cats))


def main():
    raw, hashes, sheets = {}, {}, {}
    for who, p in FILES.items():
        raw[who] = p.read_bytes()
        hashes[who] = hashlib.sha256(raw[who]).hexdigest()
        sheets[who] = json.loads(raw[who].decode("utf-8"))["items"]
    sample = json.loads(SAMPLE.read_text(encoding="utf-8"))
    to_code = json.loads(TO_CODE.read_text(encoding="utf-8"))
    carry = {u["benchmark_id"] for u in to_code["carry_over"]}

    units = [u for u in sample["coding_units"]]
    ids = [u["benchmark_id"] for u in units]
    assert REPLACED in sample["sample_ids"] and REPLACED not in ids and REPLACEMENT in ids
    assert len(ids) == 15 and len(set(ids)) == 15

    def pick(who, bid):
        want = "provisional" if (bid in carry or (who == "A" and bid in A_PROVISIONAL_REUSED)) else "official"
        found = [it for it in sheets[who] if it["benchmark_id"] == bid and round_of(it) == want]
        assert len(found) == 1, f"{who} {bid} {want}: {len(found)} items"
        it = found[0]
        assert norm(it["H"]) == h_value(it), f"{who} {bid}: stored H does not match R1/R3"
        return it, want

    chosen = {b: {w: pick(w, b) for w in ("A", "B")} for b in ids}
    new_both = [b for b in ids if chosen[b]["A"][1] == "official" and chosen[b]["B"][1] == "official"]

    lines = ["# Coder agreement on the official sample, before final adjudication (E5(a) survey)", "",
             f"Python {sys.version.split()[0]}",
             f"coding-A.json sha256 {hashes['A']}",
             f"coding-B.json sha256 {hashes['B']}",
             f"sample/sample.json sha256 {hashlib.sha256(SAMPLE.read_bytes()).hexdigest()}",
             f"Official coding units: {len(ids)} (PeerGuard replaced by SSLogic, DEVIATIONS item 63)", ""]

    lines.append("## Units and the sheet items used")
    for u in units:
        b = u["benchmark_id"]
        (ia, ra), (ib, rb) = chosen[b]["A"], chosen[b]["B"]
        lines.append(f"- {b} ({u['name'].split(' (')[0]}), official family: {u['family']}")
        lines.append(f"  - A: {ra} item, family '{ia['family'][:80]}'")
        lines.append(f"  - B: {rb} item, family '{ib['family'][:80]}'")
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
            dis = [f"{b} (A {x}, B {y})" for b, (x, y) in zip(subset, pairs) if x != y]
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

    block("All 15 official units (the protocol's statistic)", ids)
    block(f"Supplementary: the {len(new_both)} units both coders coded in the official round", new_both)

    lines.append("## Headline from each sheet before adjudication (sensitivity analysis 4)")
    for who in ("A", "B"):
        k = sum(1 for b in ids if h_value(chosen[b][who][0]) == "1")
        lines.append(f"- Coder {who}: H = 1 for {k} of {len(ids)}")
    lines.append("")

    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
