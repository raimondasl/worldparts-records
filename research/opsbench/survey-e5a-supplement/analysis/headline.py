"""E5(a) supplement, step 10: headline, intervals, tables and sensitivity rows (ADDENDUM.md section 11).

Inputs:
  coding/adjudication/final-codes.json  (J3's final codes; no owner change exists yet)
  coding/A3/coding-A3.json, coding/B3/coding-B3.json  (row S4)
  screening/stage2-final.csv  (arms and the O1 / unverified-code flags)
  sample/eligible-new.txt  (N_new)
  main final codes: git show 805f62a:opsbench/survey-e5a/adjudication-official.json (pooled row only)
Run from the repository root. Only parses text and counts; no heavy computation.
"""
import csv, json, math, subprocess, sys
from pathlib import Path

ROOT = Path("opsbench/survey-e5a-supplement")
MAIN_COMMIT = "805f62a"
MAIN_ADJ = "opsbench/survey-e5a/adjudication-official.json"
MAIN_POOL = 203  # main eligible pool after PeerGuard (main DEVIATIONS item 69; ADDENDUM section 11)
ALPHA = 0.05

# Descriptive labels (J3), for the breakdowns only. Kinds follow main section 11's list.
DESC = {
    "arxiv:2505.24701": ("ABSA conversations", "aspect-based sentiment in dialogue", "language-model pipeline", 2025),
    "arxiv:2310.16049": ("MuSR", "narrative reasoning (object placements, beliefs)", "language-model pipeline", 2023),
    "arxiv:2402.19450": ("Functional MATH()", "math word problems", "template over curated problems", 2024),
    "arxiv:2406.13945": ("CityBench", "image geolocation (street view)", "template over real data", 2024),
    "arxiv:2609.37918": ("SYNCR", "cross-video reasoning (simulated scenes)", "physical simulator", 2026),
    "arxiv:2409.20163": ("MemSim / MemDaily", "personal-assistant memory QA", "procedural program with LLM rewriting", 2024),
    "doi:10.1609/aaai.v40i37.40358": ("FinMathBench", "financial math", "procedural program", 2026),
    "arxiv:2305.10355": ("POPE", "object hallucination in images", "template over real data", 2023),
    "arxiv:2506.05746": ("TempTabQA-C", "temporal table QA", "template over real data", 2025),
    "arxiv:2605.19341": ("HalluWorld-Chess", "chess position probes", "procedural program", 2026),
}
SEC9_EXAMPLES = set()  # CLadder, Corr2Cause, ZebraLogic, Reasoning Gym: none is in this round's sample
APPENDIX_A = {"arxiv:2310.16049"}  # MuSR is on main Appendix A list 1

# Judgement calls the coders flagged in their notes (not pre-registered rows), each toward H = 1.
# No coder flagged a reading that would lower k.
FLAGGED_UP = {
    "J1a solving audits count only under R2 (A3 reading 1): MuSR R3 none, SYNCR R3 privileged view":
        {"arxiv:2310.16049": {"R3": "none"}, "arxiv:2609.37918": {"R3": "privileged_view"}},
    "J1b borderline R1 = no read as yes (A3 reading 2): MATH() solution functions unreleased; TempTabQA-C unstated age convention":
        {"arxiv:2402.19450": {"R1": "yes"}, "arxiv:2506.05746": {"R1": "yes"}},
    "J1c FinMathBench expert screen read as not covering the multi-formula texts (A3 reading 4): R3 none":
        {"doi:10.1609/aaai.v40i37.40358": {"R3": "none"}},
}


def binom_cdf(k, n, p):
    return sum(math.comb(n, i) * p**i * (1 - p) ** (n - i) for i in range(0, k + 1))


def bisect(f, lo=0.0, hi=1.0, it=200):
    # f increasing in p: find p with f(p) = 0
    for _ in range(it):
        mid = (lo + hi) / 2
        if f(mid) < 0:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def clopper_pearson(k, n, a=ALPHA):
    L = 0.0 if k == 0 else bisect(lambda p: (1 - binom_cdf(k - 1, n, p)) - a / 2)
    U = 1.0 if k == n else bisect(lambda p: a / 2 - binom_cdf(k, n, p))
    return L, U


def hyper_pmf(x, N, K, n):
    if x < max(0, n - (N - K)) or x > min(n, K):
        return 0.0
    return math.comb(K, x) * math.comb(N - K, n - x) / math.comb(N, n)


def hyper_interval(k, n, N, a=ALPHA):
    def p_ge(K):
        return sum(hyper_pmf(x, N, K, n) for x in range(k, n + 1))

    def p_le(K):
        return sum(hyper_pmf(x, N, K, n) for x in range(0, k + 1))

    KL = min(K for K in range(0, N + 1) if p_ge(K) > a / 2)
    KU = max(K for K in range(0, N + 1) if p_le(K) > a / 2)
    return KL, KU


def wording(k, n, L, U, frame="this round's frame", who="this round"):
    if n < 5:
        return "case series (fewer than 5 units): no interval-based wording"
    if L >= 0.50:
        return f"most generated benchmarks in {frame} have this design"
    if L >= 0.20:
        return "common: at least about one in five"
    if U >= 0.20:
        return f"we found {k} of {n}; {who} cannot say whether this design is common"
    return "uncommon"


def h_of(r1, r3):
    return 1 if r1 == "yes" and r3 in ("privileged_view", "none") else 0


def pct(x):
    return f"{100 * x:.0f}%"


def row(label, k, n, words=True):
    L, U = clopper_pearson(k, n)
    w = wording(k, n, L, U) if words else "no wording (labelled sensitivity)"
    return f"| {label} | {k} of {n} | {pct(k / n)} | {pct(L)} to {pct(U)} | {w} |"


def main():
    sys.stdout.reconfigure(encoding="utf-8", newline="\n")
    fc = json.loads((ROOT / "coding/adjudication/final-codes.json").read_text(encoding="utf-8"))
    units = fc["units"]
    owner = ROOT / "coding/owner/CHANGES.md"
    n = len(units)
    k = sum(u["H"] for u in units)
    assert all(u["H"] == h_of(u["R1"], u["R3"]) for u in units)
    n_new = len([l for l in (ROOT / "sample/eligible-new.txt").read_text(encoding="utf-8").splitlines() if l.strip()])
    s2 = {r["benchmark_id"]: r for r in csv.DictReader(open(ROOT / "screening/stage2-final.csv", encoding="utf-8"))
          if r["decision"] == "eligible"}
    sheets = {c: {u["benchmark_id"]: u for u in json.loads((ROOT / f"coding/{c}/coding-{c}.json").read_text(encoding="utf-8"))["units"]}
              for c in ("A3", "B3")}

    print("# Headline and tables (E5(a) supplementary round)")
    print()
    print(f"Python {sys.version.split()[0]}; input coding/adjudication/final-codes.json ({n} units). "
          f"Owner changes: {'present' if owner.exists() else 'none (no coding/owner/CHANGES.md)'}.")
    print()
    print("## Headline")
    print()
    print("k = units with R1 = yes and R3 = privileged view or none; n = coded units. "
          f"Units with 'unclear' on R1 or R3: {sum(1 for u in units if 'unclear' in (u['R1'], u['R3']))}.")
    print()
    print("| Set | k of n | Share | Exact 95 % interval (Clopper-Pearson) | Wording rule (main section 11, applied to this round) |")
    print("|---|---|---|---|---|")
    print(row("This round: the 10 coded units", k, n))
    L, U = clopper_pearson(k, n)
    print()
    print(f"Clopper-Pearson bounds to four places: {L:.4f} to {U:.4f}.")
    KL, KU = hyper_interval(k, n, n_new)
    print()
    print(f"Secondary (exact hypergeometric, 95 %): in this round's new eligible pool of {n_new} benchmarks, "
          f"between {KL} and {KU} would have this design ({pct(KL / n_new)} to {pct(KU / n_new)}).")
    mKL, mKU = hyper_interval(11, 15, MAIN_POOL)
    print(f"Check of the hypergeometric routine on the main figures (11 of 15, pool {MAIN_POOL}): {mKL} to {mKU}.")

    print()
    print("## Counts per item")
    print()
    for it in ("R1", "R2", "R3", "R4", "R4a", "R4b", "H"):
        c = {}
        for u in units:
            c[str(u[it])] = c.get(str(u[it]), 0) + 1
        print(f"- {it}: " + ", ".join(f"{v} {cnt}" for v, cnt in sorted(c.items())))
    print(f"- R3 agent view resting on an audit only: {sum(1 for u in units if u['R3_audit_only'])} "
          f"({', '.join(DESC[u['benchmark_id']][0] for u in units if u['R3_audit_only'])})")
    print(f"- Items settled by J3: " + ", ".join(f"{DESC[u['benchmark_id']][0]} {i}" for u in units for i in u["adjudicated_items"]))

    print()
    print("## R1 by R3")
    print()
    cats = ["agent_view", "privileged_view", "none", "unclear"]
    print("| R1 \\ R3 | " + " | ".join(cats) + " | total |")
    print("|---" * (len(cats) + 2) + "|")
    for r1 in ("yes", "no", "unclear"):
        cnt = [sum(1 for u in units if u["R1"] == r1 and u["R3"] == c) for c in cats]
        print(f"| {r1} | " + " | ".join(map(str, cnt)) + f" | {sum(cnt)} |")
    print()
    print("## R1 by R2")
    print()
    cats2 = ["yes", "no", "not_applicable", "unclear"]
    print("| R1 \\ R2 | " + " | ".join(cats2) + " | total |")
    print("|---" * (len(cats2) + 2) + "|")
    for r1 in ("yes", "no"):
        cnt = [sum(1 for u in units if u["R1"] == r1 and u["R2"] == c) for c in cats2]
        print(f"| {r1} | " + " | ".join(map(str, cnt)) + f" | {sum(cnt)} |")

    for title, idx in (("kind of generator", 2), ("year of first public version", 3), ("domain", 1)):
        print()
        print(f"## H by {title}")
        print()
        print(f"| {title} | H = 1 | n |")
        print("|---|---|---|")
        groups = {}
        for u in units:
            key = DESC[u["benchmark_id"]][idx]
            g = groups.setdefault(key, [0, 0])
            g[0] += u["H"]
            g[1] += 1
        for key in sorted(groups, key=str):
            print(f"| {key} | {groups[key][0]} | {groups[key][1]} |")

    print()
    print("## H by how the benchmark was found (arm)")
    print()
    print("| arm | H = 1 | n |")
    print("|---|---|---|")
    arms = {}
    for u in units:
        a = s2[u["benchmark_id"]]["arms"]
        g = arms.setdefault(a, [0, 0])
        g[0] += u["H"]
        g[1] += 1
    for a in sorted(arms):
        print(f"| {a} | {arms[a][0]} | {arms[a][1]} |")

    print()
    print("## Per-unit table")
    print()
    print("| Benchmark | Family | Found by | R1 | R2 | R3 | R4 (a/b) | H | Settled by J3 |")
    print("|---|---|---|---|---|---|---|---|---|")
    for u in sorted(units, key=lambda u: (-u["H"], DESC[u["benchmark_id"]][0])):
        d = DESC[u["benchmark_id"]]
        r3 = u["R3"] + (" (audit)" if u["R3_audit_only"] else "")
        print(f"| {d[0]} ({u['benchmark_id']}) | {u['family'][:60]} | {s2[u['benchmark_id']]['arms']} | {u['R1']} | {u['R2']} | {r3} | "
              f"{u['R4']} ({u['R4a']}/{u['R4b']}) | {u['H']} | {', '.join(u['adjudicated_items']) or '-'} |")

    print()
    print("## Sensitivity rows")
    print()
    print("S rows are fixed by ADDENDUM section 11. J rows are the judgement calls the coders flagged in their notes; they are not pre-registered.")
    print()
    print("| Set | k of n | Share | Exact 95 % interval | Wording rule |")
    print("|---|---|---|---|---|")
    print(row("Primary: the 10 coded units", k, n))

    def kn(sel=lambda u: True, override=None):
        kk = nn = 0
        for u in units:
            if not sel(u):
                continue
            r1, r3 = u["R1"], u["R3"]
            o = (override or {}).get(u["benchmark_id"], {})
            r1, r3 = o.get("R1", r1), o.get("R3", r3)
            nn += 1
            kk += h_of(r1, r3)
        return kk, nn

    unclear_up = sum(1 for u in units if u["H"] == 1 or ("unclear" in (u["R1"], u["R3"]) and u["R1"] != "no"))
    print(row("S1 'unclear' on R1 or R3 counts toward k (no unit has 'unclear')", unclear_up, n))
    kk, nn = kn(lambda u: u["benchmark_id"] not in SEC9_EXAMPLES)
    print(row("S2a without the main section 9 example benchmarks (none was sampled)", kk, nn))
    kk, nn = kn(lambda u: u["benchmark_id"] not in APPENDIX_A)
    print(row("S2b without Appendix A benchmarks (drops MuSR)", kk, nn))
    audit_override = {u["benchmark_id"]: {"R3": "none"} for u in units if u["R3_audit_only"]}
    kk, nn = kn(override=audit_override)
    print(row("S3 audit-only agent-view checks count as not agent view (MuSR, SYNCR, MemSim)", kk, nn))
    for c in ("A3", "B3"):
        kc = sum(h_of(sheets[c][u["benchmark_id"]]["R1"], sheets[c][u["benchmark_id"]]["R3"]) for u in units)
        print(row(f"S4 coder {c}'s sheet before adjudication", kc, n))
    o1 = {b for b, r in s2.items() if r["flag_O1"] == "yes"}
    unv = {b for b, r in s2.items() if r["flag_unverified_code"] == "yes"}
    dropped = [DESC[u["benchmark_id"]][0] for u in units if u["benchmark_id"] in o1]
    kk, nn = kn(lambda u: u["benchmark_id"] not in o1)
    print(row(f"S5 strict I5 (owner default O1): drop {', '.join(dropped) or 'none'}", kk, nn))
    dropped = [DESC[u["benchmark_id"]][0] for u in units if u["benchmark_id"] in unv]
    kk, nn = kn(lambda u: u["benchmark_id"] not in unv)
    print(row(f"S6 unverified code links (rule (c)): drop {', '.join(dropped) or 'none (no sampled unit has one)'}", kk, nn))
    allup = {}
    for label, ov in FLAGGED_UP.items():
        kk, nn = kn(override=ov)
        print(row(label, kk, nn))
        for b, v in ov.items():
            allup.setdefault(b, {}).update(v)
    kk, nn = kn(override=allup)
    print(row("J1 all flagged calls toward H = 1 (J1a + J1b + J1c)", kk, nn))
    hi = dict(allup)
    for b, v in audit_override.items():
        hi.setdefault(b, {}).update(v)
    kk, nn = kn(override=hi)
    print(row("J2 highest combination: S3 + J1", kk, nn))
    print()
    print("No coder flagged a reading that would lower k, so there is no downward J row.")

    print()
    print("## Pooled sensitivity P: not the result of either round")
    print()
    main = json.loads(subprocess.run(["git", "show", f"{MAIN_COMMIT}:{MAIN_ADJ}"], capture_output=True, check=True).stdout.decode("utf-8"))
    mk = sum(h_of(u["R1"], u["R3"]) for u in main["final_codes"])
    mn = len(main["final_codes"])
    print(f"Main final codes ({MAIN_COMMIT}:{MAIN_ADJ}): k = {mk}, n = {mn}.")
    print()
    print("| Set | k of n | Share | Exact 95 % interval | Wording |")
    print("|---|---|---|---|---|")
    print(row(f"Pooled sensitivity P (main {mk} of {mn} + this round {k} of {n}): not the result of either round", mk + k, mn + n, words=False))
    w = (MAIN_POOL * (mk / mn) + n_new * (k / n)) / (MAIN_POOL + n_new)
    print()
    print(f"Weighted point estimate (description only, no interval): ({MAIN_POOL} x {mk}/{mn} + {n_new} x {k}/{n}) / ({MAIN_POOL} + {n_new}) = {w:.3f} ({pct(w)}).")


if __name__ == "__main__":
    main()
