"""Headline, intervals, per-item tables and sensitivity rows after the fresh re-coding (PROTOCOL.md section 11).

A copy of analysis/headline_official.py with the new inputs. It reads
adjudication-final.json (the official codes with the five first-round units
replaced by their fresh re-coding, adjudicated by J2), the coding sheets for
sensitivity row 4 (coder A's and coder B's official-round items for 10 units,
coders A2's and B2's re-coded items for the other five), the provisional
adjudication.json (the provisional family codes for rows J2 and J2b), and
adjudication-official.json (the superseded official codes, for the comparison
row). Writes analysis/headline-final.txt. Lines that differ from
headline_official.py are marked "changed" or "new" in comments.
Only parses text and counts; the intervals are exact sums of binomial and
hypergeometric probabilities.

Run from the repository root:
    uv run --no-project --python 3.12 python opsbench/survey-e5a/analysis/headline_final.py
"""
import json
import sys
from collections import Counter
from math import comb
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
OUT = HERE / "headline-final.txt"  # changed
ALPHA = 0.05
N_ELIGIBLE = 204          # sample/eligible.txt
N_POOL = N_ELIGIBLE - 1   # less PeerGuard, found ineligible (I4) after sampling (DEVIATIONS item 64)

# changed: the four carry-over units and Hyperphantasia now use the fresh re-coding (coders A2 and B2)
RECODED = {"arxiv:2604.12312", "arxiv:2507.05515", "arxiv:2507.04023", "arxiv:2505.19914", "arxiv:2507.11932"}


# ---------- exact intervals ----------
def binom_tail_ge(k, n, p):
    return sum(comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(k, n + 1))


def binom_tail_le(k, n, p):
    return sum(comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(0, k + 1))


def bisect(f, lo, hi, iters=200):
    flo = f(lo)
    for _ in range(iters):
        mid = (lo + hi) / 2
        if (f(mid) > 0) == (flo > 0):
            lo, flo = mid, f(mid)
        else:
            hi = mid
    return (lo + hi) / 2


def clopper_pearson(k, n, alpha=ALPHA):
    lower = 0.0 if k == 0 else bisect(lambda p: binom_tail_ge(k, n, p) - alpha / 2, 0.0, 1.0)
    upper = 1.0 if k == n else bisect(lambda p: binom_tail_le(k, n, p) - alpha / 2, 0.0, 1.0)
    return lower, upper


def hypergeom_pmf(x, N, K, n):
    return comb(K, x) * comb(N - K, n - x) / comb(N, n)


def hypergeom_interval(k, n, N, alpha=ALPHA):
    """Exact interval for the number K of pool members with the design, given k of n sampled."""
    ok = []
    for K in range(k, N - (n - k) + 1):
        ge = sum(hypergeom_pmf(x, N, K, n) for x in range(k, min(n, K) + 1))
        le = sum(hypergeom_pmf(x, N, K, n) for x in range(max(0, n - (N - K)), k + 1))
        if ge > alpha / 2 and le > alpha / 2:
            ok.append(K)
    return min(ok), max(ok)


def wording(lo, hi, k, n):
    if n < 5:
        return "case series (fewer than 5): no interval-based wording"
    if lo >= 0.50:
        return "most generated benchmarks in our frame have this design"
    if lo >= 0.20:
        return "common: at least about one in five"
    if hi >= 0.20:
        return f"we found {k} of {n}; the survey cannot say whether this design is common"
    return "uncommon"


def h(r1, r3):
    return 1 if (r1 == "yes" and r3 in ("privileged_view", "none")) else 0


def norm(v):
    return str(v).strip().lower().replace(" ", "_")


def row(label, rows, hfun=lambda r: r["H"]):
    n = len(rows)
    k = sum(hfun(r) for r in rows)
    lo, hi = clopper_pearson(k, n)
    return {"label": label, "k": k, "n": n, "share": k / n, "lo": lo, "hi": hi, "wording": wording(lo, hi, k, n)}


def fmt(r):
    return (f"| {r['label']} | {r['k']} of {r['n']} | {r['share']:.0%} | {r['lo']:.0%} to {r['hi']:.0%} | "
            f"{r['wording']} |")


def main():
    doc = json.loads((ROOT / "adjudication-final.json").read_text(encoding="utf-8"))  # changed
    rows = doc["final_codes"]
    by = {r["benchmark_id"]: r for r in rows}
    assert len(rows) == 15

    L = ["# Headline and tables on the official sample, after the fresh re-coding of five units (E5(a) survey, final)", "",
         f"Python {sys.version.split()[0]}; input adjudication-final.json ({len(rows)} official units, all eligible; "
         f"5 re-coded by coders A2 and B2 and adjudicated by J2)", ""]  # changed

    main_row = row("Primary: the 15 official units", rows)
    lo, hi = main_row["lo"], main_row["hi"]
    L += ["## Headline", "",
          "k = units with R1 = yes and R3 = privileged view or none; n = coded units. No unit has 'unclear' on R1 or R3.",
          "", "| Set | k of n | Share | Exact 95 % interval (Clopper-Pearson) | Wording rule (section 11) |",
          "|---|---|---|---|---|", fmt(main_row), "",
          f"Clopper-Pearson bounds to four places: {lo:.4f} to {hi:.4f}.", ""]
    Kl, Kh = hypergeom_interval(main_row["k"], main_row["n"], N_POOL)
    L += [f"Secondary (exact hypergeometric, 95 %): in the eligible pool of {N_POOL} benchmarks "
          f"({N_ELIGIBLE} in eligible.txt less PeerGuard), between {Kl} and {Kh} would have this design "
          f"({Kl / N_POOL:.0%} to {Kh / N_POOL:.0%}).", ""]

    L += ["## Counts per item", ""]
    for item in ["R1", "R2", "R3", "R4", "R4a_undetermined_option", "R4b_multiple_accepted", "H"]:
        c = Counter(str(r[item]) for r in rows)
        L.append(f"- {item}: " + ", ".join(f"{v} {c[v]}" for v in sorted(c)))
    c = Counter(s for r in rows for s in r["R1_state"])
    L.append("- R1 state (units with R1 = yes; a unit can have several): " + ", ".join(f"{k} {v}" for k, v in sorted(c.items())))
    L.append("- Items settled by an adjudicator: " + ", ".join(
        f"{d['name']} {d['item']} ({d.get('adjudicator', 'J')})" for d in doc["item_decisions"]))  # changed
    L.append("")

    r3cats = ["agent_view", "privileged_view", "none", "unclear"]
    L += ["## R1 by R3", "", "| R1 \\ R3 | " + " | ".join(r3cats) + " | total |", "|---|" + "---|" * (len(r3cats) + 1)]
    for r1 in ["yes", "no", "unclear"]:
        sub = [r for r in rows if r["R1"] == r1]
        cnt = Counter(r["R3"] for r in sub)
        L.append(f"| {r1} | " + " | ".join(str(cnt[x]) for x in r3cats) + f" | {len(sub)} |")
    L.append("")

    r2cats = ["yes", "no", "not_applicable", "unclear"]
    L += ["## R1 by R2", "", "| R1 \\ R2 | " + " | ".join(r2cats) + " | total |", "|---|" + "---|" * (len(r2cats) + 1)]
    for r1 in ["yes", "no"]:
        sub = [r for r in rows if r["R1"] == r1]
        cnt = Counter(r["R2"] for r in sub)
        L.append(f"| {r1} | " + " | ".join(str(cnt[x]) for x in r2cats) + f" | {len(sub)} |")
    L.append("")

    for field, title in [("generator_kind", "kind of generator"), ("year", "year of first public version"),
                         ("domain", "domain")]:
        L += [f"## H by {title}", "", f"| {title} | H = 1 | n |", "|---|---|---|"]
        groups = {}
        for r in rows:
            groups.setdefault(r[field], []).append(r)
        for g in sorted(groups):
            L.append(f"| {g} | {sum(r['H'] for r in groups[g])} | {len(groups[g])} |")
        L.append("")

    L += ["## Per-unit table", "", "| Benchmark | Family | R1 (state) | R2 | R3 | R4 (a/b) | H | Settled by J or J2 |",
          "|---|---|---|---|---|---|---|---|"]
    for r in sorted(rows, key=lambda r: (-r["H"], r["name"])):
        st = ", ".join(r["R1_state"]) if r["R1_state"] else "-"
        js = ", ".join(f"{d['item']} ({d.get('adjudicator', 'J')})" for d in r["J_decisions"]) or "-"  # changed
        L.append(f"| {r['name']} ({r['benchmark_id']}) | {r['family'][:45]} | {r['R1']} ({st}) | {r['R2']} | {r['R3']} | "
                 f"{r['R4']} ({r['R4a_undetermined_option']}/{r['R4b_multiple_accepted']}) | {r['H']} | {js} |")
    L.append("")

    # ---------- sensitivity rows ----------
    sheets = {w: json.loads((ROOT / f"coding-{w}.json").read_text(encoding="utf-8"))["items"] for w in "AB"}
    # changed: the five re-coded units take coders A2's and B2's items
    recode = {"A": {it["benchmark_id"]: it for it in
                    json.loads((ROOT / "coding" / "recode-A2.json").read_text(encoding="utf-8"))["sheets"]},
              "B": {it["benchmark_id"]: it for it in
                    json.loads((ROOT / "coding" / "recode-B2.json").read_text(encoding="utf-8"))["units"]}}

    def sheet_item(who, bid):
        if bid in RECODED:
            return recode[who][bid]
        found = [it for it in sheets[who] if it["benchmark_id"] == bid and
                 str(it.get("coding_round", it.get("round", ""))).startswith("official")]
        assert len(found) == 1, (who, bid)
        return found[0]

    prov = {r.get("corrected_id") or r["benchmark_id"]: r for r in
            json.loads((ROOT / "adjudication.json").read_text(encoding="utf-8"))["final_codes"]}
    changed_family = ["arxiv:2603.20133", "arxiv:2506.23139", "arxiv:2406.17271", "arxiv:2306.01069"]
    prov_h = {b: prov[b]["H"] for b in changed_family}
    hyper_alt = prov["arxiv:2507.11932"]["alternative_family_codes_coder_B"]["H"]

    # changed: Enigmata joins the calls read toward H = 0 (flagged by both A2 and B2; decided by J2)
    to_zero = {"arxiv:2510.16476", "arxiv:2601.04809", "arxiv:2602.13218", "arxiv:2505.19914"}  # NP-Engine, SCALER, SSLogic, Enigmata
    to_one = {"arxiv:2603.20133", "arxiv:2507.11932"}  # BOULDER, Hyperphantasia (unchanged)
    strict = [r for r in rows if not r["I5_scorer_only"]]

    S = []
    S.append(("protocol", row("S1 'unclear' on R1 or R3 counts toward k (no unit has 'unclear')", rows,
              lambda r: 1 if (r["R1"] in ("yes", "unclear") and r["R3"] in ("privileged_view", "none", "unclear")) else 0)))
    S.append(("protocol", row("S2a without the section 9 example benchmarks (none was sampled)",
              [r for r in rows if not r["section9_example"]])))
    S.append(("protocol", row("S2b without Appendix A benchmarks (drops Enigmata)",
              [r for r in rows if not r["appendix_A_pilot"]])))
    S.append(("protocol", row("S3 audit-only agent-view checks count as not agent view (no unit has one)", rows,
              lambda r: h(r["R1"], "privileged_view" if r["R3_audit_only"] else r["R3"]))))
    for who in "AB":
        S.append(("protocol", row(f"S4 coder {who}'s sheet before adjudication (coder {who}2's items for the five re-coded units)", rows,  # changed
                  lambda r, w=who: h(norm(sheet_item(w, r["benchmark_id"])["R1"]), norm(sheet_item(w, r["benchmark_id"])["R3"])))))
    S.append(("J", row("J1 strict I5 reading: drop HERB and CompliBench (public scorer only; owner default 1)", strict)))
    S.append(("J", row("J2 the four units whose drawn family changed, on their provisional family "
                       "(BOULDER shortest path, HERB people-search, DARG GSM8K with J's ruling, TimelineQA multi-hop; first-round codes)", rows,  # changed
              lambda r: prov_h.get(r["benchmark_id"], r["H"]))))
    S.append(("J", row("J2b as J2, and Hyperphantasia on first-round coder B's provisional family (Linear Trajectory; not adjudicated)", rows,
              lambda r: hyper_alt if r["benchmark_id"] == "arxiv:2507.11932" else prov_h.get(r["benchmark_id"], r["H"]))))
    S.append(("J", row("J3 NP-Engine R1 as coder A coded it (no)", rows,
              lambda r: 0 if r["benchmark_id"] == "arxiv:2510.16476" else r["H"])))
    S.append(("J", row("J4 judgement calls the coders flagged, read toward H = 0 (NP-Engine, SCALER, SSLogic, Enigmata)", rows,  # changed
              lambda r: 0 if r["benchmark_id"] in to_zero else r["H"])))
    S.append(("J", row("J5 judgement calls read toward H = 1 (BOULDER; Hyperphantasia's 'drawn first' reading, flagged in the "
                       "earlier rounds but not by A2 or B2)", rows,  # changed
              lambda r: 1 if r["benchmark_id"] in to_one else r["H"])))
    S.append(("J", row("J6 lowest combination: J1 + J4", strict,
              lambda r: 0 if r["benchmark_id"] in to_zero else r["H"])))
    S.append(("J", row("J7 highest combination: J5, and DARG on its provisional GSM8K family", rows,
              lambda r: 1 if (r["benchmark_id"] in to_one or r["benchmark_id"] == "arxiv:2406.17271") else r["H"])))
    # new: J2's one H-relevant decision, reversed
    S.append(("J", row("J8 Enigmata R1 as coder A2 coded it (no: the family as built and released, Caesar only)", rows,
              lambda r: 0 if r["benchmark_id"] == "arxiv:2505.19914" else r["H"])))
    # new: the superseded official codes, for comparison (not a sensitivity row)
    prev_rows = json.loads((ROOT / "adjudication-official.json").read_text(encoding="utf-8"))["final_codes"]
    prev = row("Comparison: the superseded official codes (first-round codes for the five units; adjudication-official.json)", prev_rows)

    L += ["## Sensitivity rows", "",
          "S rows are fixed in PROTOCOL.md section 11. J rows answer questions the protocol did not foresee "
          "(owner default 1, family changes, and the judgement calls the coders flagged in their notes).", "",
          "| Set | k of n | Share | Exact 95 % interval | Wording rule |", "|---|---|---|---|---|", fmt(main_row)]
    L += [fmt(r) for _, r in S]
    L += [fmt(prev)]  # new
    L.append("")
    # new: unit-level changes against the superseded official codes
    pby = {r["benchmark_id"]: r for r in prev_rows}
    moved = [f"{r['name']} {pby[r['benchmark_id']]['H']} -> {r['H']}" for r in rows if r["H"] != pby[r["benchmark_id"]]["H"]]
    L.append("Units whose H differs from the superseded official codes: " + (", ".join(moved) if moved else "none"))
    for c in doc["changes_against_adjudication_official"]:
        items = [k for k in c["changed"] if k in ("R1", "R2", "R3", "R4", "R4a_undetermined_option", "R4b_multiple_accepted")]
        L.append(f"- {c['name']}: H {c['H_before']} -> {c['H_after']}; rubric codes changed: "
                 + (", ".join(f"{k} {c['changed'][k]['before']} -> {c['changed'][k]['after']}" for k in items) or "none"))
    L.append("")
    changes = [r["label"].split(" ")[0] for _, r in S if r["wording"].split(":")[0] != main_row["wording"].split(":")[0]]
    L.append("Rows whose wording differs from the primary row: " + (", ".join(changes) if changes else "none"))
    L.append("")

    # ---------- eligible benchmarks found only by web search (section 4.2) ----------
    import csv
    rec_src = {r["record_id"]: r["source"] for r in csv.DictReader(open(ROOT / "search" / "records.csv", encoding="utf-8"))}
    eligible = {x.strip() for x in open(ROOT / "sample" / "eligible.txt", encoding="utf-8") if x.strip()}
    src = {}
    for r in csv.DictReader(open(ROOT / "screening" / "stage2-final.csv", encoding="utf-8")):
        bid = r["benchmark_id"] or r["merged_into"]
        if bid:
            src.setdefault(bid, set()).update(rec_src[x] for x in r["record_ids"].split(";") if x in rec_src)
    combos = Counter(" + ".join(sorted(src[b])) for b in eligible)
    web_only = sorted(b for b in eligible if src[b] == {"web"})
    L += ["## Sources of the eligible benchmarks (section 4.2)", "",
          "Sources of the records behind each eligible benchmark (stage-2 groups, merged duplicates included):"]
    L += [f"- {c}: {v}" for c, v in sorted(combos.items(), key=lambda x: -x[1])]
    L += [f"- Found only by general web search: {len(web_only)} ({', '.join(web_only)}); "
          f"in the official sample: {len([b for b in web_only if b in by])}", ""]

    OUT.write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main()
