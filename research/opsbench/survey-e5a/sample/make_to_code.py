"""Which official coding units can reuse provisional codes, and which need new coding (sample/to-code.json).

A unit's provisional codes carry over only when BOTH provisional coders coded the same benchmark id and
the same family as sample.json draws (owner default 3: stand-in families are replaced). Family names
differ in spelling between the sheets, so SAME lists, by hand, the coder spellings that name the drawn
family. This script reads only benchmark_id, family and pins from coding-A.json and coding-B.json.
Run from the repository root:

    uv run --no-project --python 3.12 python opsbench/survey-e5a/sample/make_to_code.py
"""
import json, pathlib

D = pathlib.Path("opsbench/survey-e5a")
sample = json.loads((D / "sample/sample.json").read_text(encoding="utf-8"))
sheets = {c: {it["benchmark_id"]: {"family": it["family"], "pins": it.get("pins")}
              for it in json.loads((D / f"coding-{c}.json").read_text(encoding="utf-8"))["items"]}
          for c in "AB"}

# provisional benchmark id -> official id (owner default 5: TimelineQA's id was wrong in the provisional sample)
ID_FIX = {"arxiv:2306.01061": "arxiv:2306.01069"}
for c in "AB":
    sheets[c] = {ID_FIX.get(k, k): v for k, v in sheets[c].items()}

# coder spellings that name the officially drawn family (judged by the sampling step)
SAME = {
    "arxiv:2604.12312": {  # single family; both coders coded all three domains as one family
        "A": "Turn-level guideline identification and violation detection in simulated contact-centre dialogues (single family; three domains share one generator)",
        "B": "compliance-violation dialogues (single family; airlines, healthcare, insurance are content variants of one pipeline)"},
    "arxiv:2507.05515": {"A": "T3 State Detection", "B": "T3 state detection"},
    "arxiv:2507.04023": {"A": "median", "B": "median"},
    "arxiv:2505.19914": {"A": "crypto_KKA", "B": "crypto_KKA"},
    "arxiv:2507.11932": {"A": "Seven Segments"},  # B coded Linear Trajectory
}

units = []
for u in sample["coding_units"]:
    b = u["benchmark_id"]
    prov = {c: sheets[c].get(b) for c in "AB"}
    same = {c: bool(prov[c]) and SAME.get(b, {}).get(c) == prov[c]["family"] for c in "AB"}
    off_pins = next(x["pins"] for x in sample["sampled"] + sample["reserve_units_prepared"] if x["benchmark_id"] == b)
    pins_match = {c: bool(prov[c]) and prov[c]["pins"].get("code", "").startswith(off_pins["code"]) for c in "AB"}
    entry = {"benchmark_id": b, "name": u["name"], "family": u["family"],
             "provisional_family": {c: (prov[c]["family"] if prov[c] else None) for c in "AB"}}
    if "condition" in u:
        entry["condition"] = u["condition"]
    if same["A"] and same["B"]:
        assert pins_match["A"] and pins_match["B"], b
        entry.update(status="carry_over", coders_needed=[],
                     reason="both provisional coders coded this family at the official code pin")
    else:
        need = [c for c in "AB" if not same[c]]
        entry.update(status="new_coding", coders_needed=need,
                     reason=("not in the provisional sample" if not (prov["A"] or prov["B"]) else
                             "provisional coders coded a different family" if not (same["A"] or same["B"]) else
                             "only coder " + "".join(c for c in "AB" if same[c]) + " coded this family"))
        if any(same.values()):
            entry["reusable_sheet"] = {c: f"coding-{c}.json" for c in "AB" if same[c]}
    units.append(entry)

pg = next(x for x in sample["sampled"] if x["benchmark_id"] == "gh:bhavishya011/research-integrity-gym")
out = {
    "about": "Official coding units (sample/sample.json) against the provisional coding (coding-A.json, coding-B.json). "
             "carry_over: both provisional coders coded this benchmark and family, so their codes and J's adjudication "
             "of them are kept. new_coding: the listed coders must code the unit under section 10. Made by "
             "sample/make_to_code.py.",
    "carry_over": [x for x in units if x["status"] == "carry_over"],
    "new_coding": [x for x in units if x["status"] == "new_coding"],
    "pending_J": {
        "benchmark_id": pg["benchmark_id"], "name": pg["name"],
        "issue": "no family passes I4 (DEVIATIONS item 56); section 8 needs J to confirm before replacement",
        "if_J_confirms": "code arxiv:2602.13218 (SSLogic), family as in new_coding",
        "if_J_does_not_confirm": {"code": pg["benchmark_id"], "family": pg["drawn_family_if_removals_not_confirmed"],
                                  "coders_needed": ["A", "B"]},
    },
    "provisional_units_not_in_official_sample": sorted(
        set(sheets["A"]) - {u["benchmark_id"] for u in sample["coding_units"]}),
}
out["counts"] = {"coding_units": len(units), "carry_over": len(out["carry_over"]),
                 "new_coding": len(out["new_coding"])}
(D / "sample/to-code.json").write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
for x in units:
    print(f'{x["status"]:10s} {x["benchmark_id"]:20s} {x["name"][:22]:22s} {x["family"][:40]:40s} needs={x["coders_needed"]} | {x["reason"]}')
print(out["counts"])
