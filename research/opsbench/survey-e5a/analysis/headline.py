"""Headline, intervals, per-item tables and sensitivity analyses (PROTOCOL.md section 11).

Reads adjudication.json (final codes after adjudication) and writes analysis/headline.txt.
Only parses text and counts; the intervals are exact sums of binomial and
hypergeometric probabilities.

Run from the repository root:
    uv run --no-project --python 3.12 python opsbench/survey-e5a/analysis/headline.py
"""
import json
import sys
from collections import Counter
from math import comb
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
OUT = HERE / "headline.txt"
ALPHA = 0.05
N_POOL_PROVISIONAL = 205  # S1's provisional eligible list (sample/eligible-provisional-S1.txt)


# ---------- exact intervals ----------
def binom_tail_ge(k, n, p):
    return sum(comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(k, n + 1))


def binom_tail_le(k, n, p):
    return sum(comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(0, k + 1))


def bisect(f, lo, hi, iters=200):
    """Root of a monotone f on [lo, hi]."""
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
    ks = range(k, N - (n - k) + 1)
    ok = []
    for K in ks:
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


# ---------- helpers ----------
def h(r1, r3):
    return 1 if (r1 == "yes" and r3 in ("privileged_view", "none")) else 0


def headline_row(label, rows, hfun=lambda r: r["H"]):
    n = len(rows)
    k = sum(hfun(r) for r in rows)
    lo, hi = clopper_pearson(k, n)
    return {"label": label, "k": k, "n": n, "share": k / n, "lo": lo, "hi": hi,
            "wording": wording(lo, hi, k, n)}


def fmt_row(r):
    return (f"| {r['label']} | {r['k']} of {r['n']} | {r['share']:.0%} | {r['lo']:.0%} to {r['hi']:.0%} | "
            f"{r['wording']} |")


def main():
    doc = json.loads((ROOT / "adjudication.json").read_text(encoding="utf-8"))
    rows_all = doc["final_codes"]
    rows = [r for r in rows_all if r["eligible"]]
    L = ["# Headline and tables (E5(a) survey, after adjudication)", "",
         f"Python {sys.version.split()[0]}; input adjudication.json ({len(rows_all)} coded, "
         f"{len(rows)} eligible after adjudication)", ""]

    # ----- headline -----
    main_row = headline_row("Primary: coded benchmarks confirmed eligible", rows)
    L += ["## Headline", "",
          "k = benchmarks with R1 = yes and R3 = privileged view or none; n = coded benchmarks confirmed eligible.",
          "", "| Set | k of n | Share | Exact 95 % interval (Clopper-Pearson) | Wording rule |",
          "|---|---|---|---|---|", fmt_row(main_row), ""]
    Kl, Kh = hypergeom_interval(main_row["k"], main_row["n"], N_POOL_PROVISIONAL - 1)
    L += [f"Secondary (hypergeometric, exact 95 %): in S1's provisional pool of {N_POOL_PROVISIONAL - 1} eligible "
          f"benchmarks (205 less Graph2Eval), between {Kl} and {Kh} would have this design "
          f"({Kl / (N_POOL_PROVISIONAL - 1):.0%} to {Kh / (N_POOL_PROVISIONAL - 1):.0%}).", ""]

    # ----- per-item counts -----
    L += ["## Counts per item (eligible set)", ""]
    for item in ["R1", "R2", "R3", "R4", "R4a_undetermined_option", "R4b_multiple_accepted", "H"]:
        c = Counter(str(r[item]) for r in rows)
        L.append(f"- {item}: " + ", ".join(f"{v} {c[v]}" for v in sorted(c)))
    L.append("")

    # ----- R1 x R3 -----
    r3cats = ["agent_view", "privileged_view", "none", "unclear"]
    L += ["## R1 by R3 (eligible set)", "", "| R1 \\ R3 | " + " | ".join(r3cats) + " | total |",
          "|---|" + "---|" * (len(r3cats) + 1)]
    for r1 in ["yes", "no", "unclear"]:
        sub = [r for r in rows if r["R1"] == r1]
        if not sub and r1 == "unclear":
            continue
        cnt = Counter(r["R3"] for r in sub)
        L.append(f"| {r1} | " + " | ".join(str(cnt[c]) for c in r3cats) + f" | {len(sub)} |")
    L.append("")

    # ----- R1 x R2 -----
    r2cats = ["yes", "no", "not_applicable", "unclear"]
    L += ["## R1 by R2 (eligible set)", "", "| R1 \\ R2 | " + " | ".join(r2cats) + " | total |",
          "|---|" + "---|" * (len(r2cats) + 1)]
    for r1 in ["yes", "no"]:
        sub = [r for r in rows if r["R1"] == r1]
        cnt = Counter(r["R2"] for r in sub)
        L.append(f"| {r1} | " + " | ".join(str(cnt[c]) for c in r2cats) + f" | {len(sub)} |")
    L.append("")

    # ----- breakdowns -----
    for field, title in [("generator_kind", "kind of generator"), ("year", "year of first public version")]:
        L += [f"## H by {title} (eligible set)", "", f"| {title} | H = 1 | n |", "|---|---|---|"]
        groups = {}
        for r in rows:
            groups.setdefault(r[field], []).append(r)
        for g in sorted(groups):
            L.append(f"| {g} | {sum(r['H'] for r in groups[g])} | {len(groups[g])} |")
        L.append("")

    # ----- per-benchmark table -----
    L += ["## Per-benchmark table (all coded, eligible first)", "",
          "| Benchmark | Family | R1 (state) | R2 | R3 | R4 (a/b) | H | Eligible | Unit |",
          "|---|---|---|---|---|---|---|---|---|"]
    for r in sorted(rows_all, key=lambda r: (not r["eligible"], -r["H"], r["name"])):
        st = ", ".join(r["R1_state"]) if r["R1_state"] else "-"
        L.append(f"| {r['name']} ({r['corrected_id']}) | {r['family_final'][:40]} | {r['R1']} ({st}) | {r['R2']} | "
                 f"{r['R3']}{' (audit)' if r['R3_audit_only'] else ''} | {r['R4']} "
                 f"({r['R4a_undetermined_option']}/{r['R4b_multiple_accepted']}) | {r['H']} | "
                 f"{'yes' if r['eligible'] else 'no'} | {r['family_status']} |")
    L.append("")

    # ----- sensitivity analyses -----
    by = {r["benchmark_id"]: r for r in rows_all}
    sens = []
    # protocol-fixed
    sens.append(headline_row("S1 'unclear' on R1 or R3 counts toward k", rows,
                             lambda r: 1 if (r["R1"] in ("yes", "unclear") and r["R3"] in ("privileged_view", "none", "unclear")) else 0))
    sens.append(headline_row("S2a without the section 9 example benchmarks (none was sampled)",
                             [r for r in rows if not r["section9_example"]]))
    sens.append(headline_row("S2b without Appendix A benchmarks (drops Enigmata)",
                             [r for r in rows if not r["appendix_A_pilot"]]))
    sens.append(headline_row("S3 audit-only agent-view checks count as not agent view", rows,
                             lambda r: h(r["R1"], "privileged_view" if r["R3_audit_only"] else r["R3"])))
    for who in "AB":
        sheet = {i["benchmark_id"]: i for i in json.loads((ROOT / f"coding-{who}.json").read_text(encoding="utf-8"))["items"]}
        sens.append(headline_row(f"S4 coder {who}'s sheet before adjudication, all 15 as sampled", rows_all,
                                 lambda r, s=sheet: h(s[r["benchmark_id"]]["R1"], s[r["benchmark_id"]]["R3"])))
    # added by J
    sens.append(headline_row("E1 as sampled: all 15, Graph2Eval included", rows_all))
    sens.append(headline_row("E1b as sampled, and S3 applied (Graph2Eval audit not counted)", rows_all,
                             lambda r: h(r["R1"], "privileged_view" if r["R3_audit_only"] else r["R3"])))
    strict = [r for r in rows if not r["I5_scorer_only"]]
    sens.append(headline_row("E2 strict I5 reading: drop HERB, CompliBench, OSI-Bench (public scorer only)", strict))
    alt = by["arxiv:2507.11932"]["alternative_family_codes_coder_B"]
    sens.append(headline_row("E3 Hyperphantasia coded on coder B's family (Linear Trajectory)", rows,
                             lambda r: alt["H"] if r["benchmark_id"] == "arxiv:2507.11932" else r["H"]))
    stand = [r for r in rows if not r["family_status"].startswith("stand_in")]
    sens.append(headline_row("E4 drop stand-in families (SIBB, TimelineQA)", stand))
    sens.append(headline_row("E5 DARG R3 as coder A coded it (agent view)", rows,
                             lambda r: 0 if r["benchmark_id"] == "arxiv:2406.17271" else r["H"]))
    low = [r for r in strict if not r["family_status"].startswith("stand_in")]
    sens.append(headline_row("E6 lowest combination: E2 + E4 + E5", low,
                             lambda r: 0 if r["benchmark_id"] == "arxiv:2406.17271" else r["H"]))
    sens.append(headline_row("E7 highest combination: S1 + E3", rows,
                             lambda r: alt["H"] if r["benchmark_id"] == "arxiv:2507.11932" else
                             (1 if (r["R1"] in ("yes", "unclear") and r["R3"] in ("privileged_view", "none", "unclear")) else 0)))
    L += ["## Sensitivity analyses", "",
          "S rows are fixed in PROTOCOL.md section 11; E rows were added by J for questions the protocol did not foresee.",
          "", "| Set | k of n | Share | Exact 95 % interval | Wording rule |", "|---|---|---|---|---|", fmt_row(main_row)]
    L += [fmt_row(s) for s in sens]
    L.append("")

    OUT.write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main()
