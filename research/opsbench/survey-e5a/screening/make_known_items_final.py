"""Known-item recall check (PROTOCOL.md section 7): J's final table from S1's and S2's judgements.

Reads known-items-S1.csv and known-items-S2.csv; writes known-items-final.csv and prints the recall.
ZebraLogic is on both lists (Appendix A says so; list 2 as printed omits it), so list 2 has seven items.
    uv run --no-project --python 3.12 python opsbench/survey-e5a/screening/make_known_items_final.py
"""
import csv, json, pathlib

HERE = pathlib.Path(__file__).resolve().parent

# J's rulings where the screeners differ (eligibility, code or retrieval).
J = {
    "R2E-Gym": ("no", "X-gen", "S1",
                "Abstract (arXiv 2504.07164): environments are curated from real commits; generation writes tests and "
                "back-translated issue text only. Task content is mined, as SWE-Gym and SWE-rebench (both screeners "
                "X-gen) and Code2Bench (D1764)."),
    "ITBench": ("no", "X-gen", "S1",
                "Abstract: an initial set of 94 real-world scenarios, extended by community contributions, i.e. "
                "authored one by one; I2 fails before I4."),
    "SREGym": ("no", "X-interactive", "S2",
               "Abstract: a live system environment with fault and noise injectors; the 90 problems are not shown to "
               "be hand-written, so the first criterion the evidence shows failing is I4."),
}
RETRIEVAL = {
    "Reasoning Gym": ("no", "Only a third-party environment wrapper (D1340, X-type) and the Multilingual Reasoning Gym "
                            "extension (D1259, its own benchmark arxiv:2603.10793) were retrieved; not the paper or the "
                            "main repository."),
}


def read(name):
    with open(HERE / name, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def main():
    a = read("known-items-S1.csv")
    b = read("known-items-S2.csv")
    # The two files list the items in the same order; S2 adds ZebraLogic as a 33rd row on list 2.
    assert len(a) == 32 and len(b) == 33 and b[32]["item"].startswith("ZebraLogic")
    zebra = next(r for r in a if r["item"] == "ZebraLogic")
    pairs = list(zip(a, b[:32])) + [(dict(zebra, list="2"), dict(b[32], **{
        k: v for k, v in next(r for r in b if r["item"] == "ZebraLogic").items() if k not in ("list", "item")}))]
    rows = []
    for x, y in pairs:
        assert x["list"] == y["list"] and y["item"].startswith(x["item"].split(" (")[0][:8]), (x["item"], y["item"])
        s1 =("yes" if x["S1_judgement"] == "eligible" else "no", x["S1_code"])
        s2 = (y["S2_eligible"], y["S2_exclusion_code"])
        name = x["item"]
        ret1 = x["retrieved_by_search"].split(" ")[0]
        ret2 = y["retrieved_by_search"]
        if name in J:
            fe, fc, side, why = J[name]
            by = "J"
        else:
            assert s1 == s2, name
            fe, fc, side, why, by = s1[0], s1[1], "", "", "agreed"
        if name in RETRIEVAL:
            ret, rwhy = RETRIEVAL[name]
            by = "J (retrieval)" if by == "agreed" else by
            why = (why + " " if why else "") + rwhy
            side = side or "S1"
        else:
            assert ret1 == ret2, name
            ret = ret1
        rows.append({"list": x["list"], "item": name, "benchmark_id": y["benchmark_id"],
                     "retrieved_by_search": ret, "records_or_groups": y["records_or_groups"],
                     "S1_eligible": s1[0], "S1_code": s1[1], "S1_retrieved": x["retrieved_by_search"],
                     "S2_eligible": s2[0], "S2_code": s2[1], "S2_retrieved": ret2,
                     "final_eligible": fe, "final_code": fc, "decided_by": by, "J_matches": side, "J_reason": why})
    with open(HERE / "known-items-final.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    out = {}
    for lst in ("1", "2"):
        el = [r for r in rows if r["list"] == lst and r["final_eligible"] == "yes"]
        hit = [r["item"] for r in el if r["retrieved_by_search"] == "yes"]
        out[f"list {lst}"] = {"items": sum(r["list"] == lst for r in rows), "eligible": len(el),
                              "eligible_and_retrieved": len(hit), "retrieved_items": hit,
                              "eligible_items": [r["item"] for r in el]}
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
