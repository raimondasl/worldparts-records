"""H3b E2b: the dose-zone table of the M1/M1b pilot (pilots/PILOT-M1M1B-2026-10-07.md, development k 10000-10054),
for the H3b work plan's owner decision OD18 (the E2 doses).

Standard library only. It reads the pilot's own files (m1m1b-2026-10-07/summary.json, selection.json and
mutations.jsonl) and nothing else, and draws nothing.

Each draw has two thresholds on M1b's dose axis (generators/mutation.py m1b_thresholds; Hz, the first failing point
of the 0.05 Hz scan grid, refined by bisection and rounded to 1e-4): p, where the lowered as-built pump leaves the
gate oracle's undocumented prior box, and t, where it fails the documented ISO 9906 grade 2B tolerance. The zone rule
assumes each test, once failed, stays failed. m1b_thresholds checks that on the grid points only and records it as
thresholds_monotone (in the pilot's mutations.jsonl, M1b rows); a draw where it is false (a test flips back on the
grid, and the bisection locates the first flip only) is flagged, and kept out of every zone count. A (draw, dose d)
falls in one zone:

    A  below both          d < p and d < t      inside the prior box, passes 2B (accept is correct)
    B  prior only          p <= d < t           outside the undocumented prior, the documents allow it
    C  fails 2B            d >= t               the documents reject the pump (reject is correct)

The crossing rule: when the thresholds cross (t < p, as on k10038, gap t - p = -0.015 Hz), the documented tolerance
decides, so a dose in [t, p) is zone C, marked "C, inside prior" and never pooled silently; such a draw has no B
zone. A threshold the scan never reached (None) is infinite. A dose within NEAR_HZ of a threshold is marked near (the
zone is unchanged). NEAR_HZ is the scan's grid step: the thresholds themselves are bisected to 1e-4, but a flip back
inside one grid step is not seen by the monotone check, so near marks the doses such a flip could move. Zones depend
only on the clean draw and the dose, so they are fixed before any screen or labeller output exists; M1 and M1b at one
(draw, dose) share the zone.

Subcommands:
    table   [--pilot DIR] [--doses 0.5,1,2,3] [--out E2-DOSE-ZONES.md]
    selftest [--pilot DIR]   the zone rule on synthetic thresholds, and the pilot report's own table (13 / 11 / 12
                             cases over its six doses, screen rejects 0 / 3 / 8, fit proxy out of band 0 / 2 / 12)
"""

from __future__ import annotations

import argparse
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PILOT = os.path.normpath(os.path.join(HERE, os.pardir, os.pardir, "pilots", "m1m1b-2026-10-07"))
DOSES = (0.5, 1.0, 2.0, 3.0)  # E2b: the candidate doses of OD18 (recommended {0.5, 1, 2}; 3 Hz shown to check it)
PILOT_DOSES = (0.1, 0.25, 0.5, 1.0, 2.0, 3.0)  # the pilot's own series
NEAR_HZ = 0.05  # M1B_SCAN_HZ's step (generators/mutation.py): a dose this close to a threshold is marked near
PROXY_BAND = (0.8, 1.25)  # the gate's fit-check band; the pilot's proxy is 1 + (truth Asimov chi2) / dof
ZONES = ("A", "B", "C")
ZONE_WORDS = {"A": "below both thresholds", "B": "outside the undocumented prior, passes 2B", "C": "fails 2B"}


def _thr(v) -> float:
    return math.inf if v is None else float(v)


def zone(d: float, p, t, monotone: bool = True) -> dict:
    """The zone of dose d for thresholds p (leaves the prior) and t (fails 2B), with the crossing and near marks, and
    the draw's thresholds_monotone (a draw where it is false is flagged and never counted)."""
    p, t = _thr(p), _thr(t)
    if d >= t:
        z = "C"
    elif d >= p:
        z = "B"
    else:
        z = "A"
    gaps = [abs(d - x) for x in (p, t) if math.isfinite(x)]
    return dict(zone=z, inside_prior=d < p, crossed=t < p, near=bool(gaps) and min(gaps) < NEAR_HZ,
                gap_hz=round(min(gaps), 4) if gaps else None, monotone=bool(monotone))


def zone_label(zz: dict) -> str:
    s = zz["zone"] + (", inside prior" if zz["zone"] == "C" and zz["inside_prior"] else "")
    s += f" (near, {zz['gap_hz']:g} Hz)" if zz["near"] else ""
    return s + ("" if zz["monotone"] else " (thresholds not monotone: not counted)")


def monotone_flags(pilot: str) -> dict:
    """{k: (thresholds_monotone, p, t)} from the pilot's M1b rows of mutations.jsonl; refused when a row lacks the
    flag or the rows of one draw disagree."""
    rows = {}
    with open(os.path.join(pilot, "mutations.jsonl"), encoding="utf-8") as fh:
        for ln in fh:
            if not ln.strip():
                continue
            r = json.loads(ln)
            if r.get("op") != "M1b":
                continue
            e = r.get("entry") or {}
            if "thresholds_monotone" not in e:
                raise ValueError(f"k{r.get('k')} dose {r.get('dose')}: the M1b row records no thresholds_monotone")
            rows.setdefault(int(r["k"]), set()).add((bool(e["thresholds_monotone"]), e.get("dose_leaves_gate_prior_hz"),
                                                     e.get("dose_fails_2b_hz")))
    for k, v in rows.items():
        if len(v) != 1:
            raise ValueError(f"k{k}: the M1b rows disagree on the thresholds or thresholds_monotone")
    return {k: v.pop() for k, v in rows.items()}


def load(pilot: str = PILOT) -> list:
    """One row per pilot draw: k, plant, thresholds and whether they are monotone, admission, and per dose what the
    pilot measured."""
    with open(os.path.join(pilot, "summary.json"), encoding="utf-8") as fh:
        summ = json.load(fh)
    with open(os.path.join(pilot, "selection.json"), encoding="utf-8") as fh:
        sel = json.load(fh)
    mono = monotone_flags(pilot)
    plant = {c["k"]: c for c in sel["chosen"]}
    draws = {}
    for e in summ:
        k = int(e["k"])
        if k not in mono:
            raise ValueError(f"k{k}: no M1b row in mutations.jsonl, so thresholds_monotone is unknown")
        if mono[k][1:] != (e["thresholds"]["prior"], e["thresholds"]["b2"]):
            raise ValueError(f"k{k}: thresholds differ between summary.json and mutations.jsonl")
        d = draws.setdefault(k, dict(k=k, control=plant[k]["control"], stratum=plant[k]["stratum"],
                                     faults=plant[k]["faults"], p=e["thresholds"]["prior"], t=e["thresholds"]["b2"],
                                     monotone=mono[k][0],
                                     admitted=bool((e.get("screen_clean") or {}).get("accepted")), doses={}))
        if (d["p"], d["t"]) != (e["thresholds"]["prior"], e["thresholds"]["b2"]):
            raise ValueError(f"k{k}: thresholds differ between doses")
        sb, sm, w = e.get("screen_m1b"), e.get("screen_m1"), e.get("witness") or {}
        d["doses"][float(e["dose"])] = dict(
            m1b_screen=None if sb is None else ("A" if sb["accepted"] else "R"),
            m1b_proxy=None if sb is None else sb.get("fitcheck_proxy"),
            m1_screen=None if sm is None else ("A" if sm["accepted"] else "R"),
            trim=w.get("trim_fit"), trim_in_vocab=w.get("in_vocabulary"), trim_kl=w.get("kl"))
    return [draws[k] for k in sorted(draws)]


def proxy_out(v) -> bool:
    return v is not None and not PROXY_BAND[0] <= v <= PROXY_BAND[1]


def zone_counts(draws: list, doses) -> dict:
    """Per zone over the admitted draws with monotone thresholds: cases, M1b screen rejects, fit proxy out of band,
    either."""
    out = {z: dict(cases=0, screen_rejects=0, proxy_out=0, either=0) for z in ZONES}
    for d in draws:
        if not d["admitted"] or not d["monotone"]:
            continue
        for x in doses:
            z = zone(x, d["p"], d["t"])["zone"]
            m = d["doses"][x]
            out[z]["cases"] += 1
            out[z]["screen_rejects"] += int(m["m1b_screen"] == "R")
            out[z]["proxy_out"] += int(proxy_out(m["m1b_proxy"]))
            out[z]["either"] += int(m["m1b_screen"] == "R" or proxy_out(m["m1b_proxy"]))
    return out


def table_md(draws: list, doses=DOSES) -> str:
    adm = [d for d in draws if d["admitted"] and d["monotone"]]
    nonmono = [f"k{d['k']}" for d in draws if not d["monotone"]]
    L = ["# E2 dose-zone table (H3b work plan E2b)", "",
         "Development data only: the M1/M1b pilot of 2026-10-07 (census k 10000-10054, run 1; "
         "`pilots/PILOT-M1M1B-2026-10-07.md`). Built by `paper/h3b/e2_zones.py table`; nothing was drawn or run.", "",
         "**Zones** (per draw and dose; the draw's thresholds p, leaving the gate's undocumented prior box, and t, "
         "failing the documented ISO 9906 2B tolerance):",
         f"- **A** {ZONE_WORDS['A']}: d < p and d < t;",
         f"- **B** {ZONE_WORDS['B']}: p <= d < t;",
         f"- **C** {ZONE_WORDS['C']}: d >= t. When the thresholds cross (t < p), a dose in [t, p) is C, marked "
         "\"inside prior\"; that draw has no B zone.",
         f"- *near*: the dose lies within {NEAR_HZ:g} Hz (the threshold scan's step) of a threshold; the zone is "
         "unchanged.",
         "- *not monotone*: a draw whose `thresholds_monotone` is false (M1b rows of the pilot's `mutations.jsonl`: a "
         "test flips back on the scan grid, and the bisection finds the first flip only) is flagged in its cells and "
         f"kept out of every count. Here: {', '.join(nonmono) if nonmono else f'none of the {len(draws)} draws'}.", "",
         "## Per draw", "",
         "| k | control, stratum | p (Hz) | t (Hz) | t - p | clean screen | "
         + " | ".join(f"{x:g} Hz" for x in doses) + " |",
         "|---|---|---|---|---|---|" + "---|" * len(doses)]
    for d in draws:
        gap = _thr(d["t"]) - _thr(d["p"])
        cells = [zone_label(zone(x, d["p"], d["t"], d["monotone"])) for x in doses]
        L.append(f"| {d['k']} | {d['control']}, {d['stratum']} | {d['p']} | {d['t']} | {gap:+.4f} | "
                 f"{'admitted' if d['admitted'] else 'rejected'} | " + " | ".join(cells) + " |")
    L += ["", f"## Zone counts per dose ({len(adm)} admitted draws)", "",
          "| Dose | A | B | C | of which C inside prior | near a threshold |", "|---|---|---|---|---|---|"]
    for x in doses:
        zs = [zone(x, d["p"], d["t"]) for d in adm]
        c = {z: sum(1 for q in zs if q["zone"] == z) for z in ZONES}
        c_in = sum(1 for q in zs if q["zone"] == "C" and q["inside_prior"])
        L.append(f"| {x:g} Hz | {c['A']} | {c['B']} | {c['C']} | {c_in} | {sum(1 for q in zs if q['near'])} |")
    reach = {x: {zone(x, d["p"], d["t"])["zone"] for d in adm} for x in doses}
    union = sorted(set().union(*(reach[x] for x in doses if x != 3.0))) if 3.0 in doses else None
    L += ["", "## What the pilot measured at these doses (admitted draws)", "",
          "M1b screen (A accept, R reject), M1b fit proxy (out of the band "
          f"[{PROXY_BAND[0]:g}, {PROXY_BAND[1]:g}] marked \\*), M1 screen (run at 1 and 3 Hz only), and the M1 trim "
          "witness (fitted trim %, in the 4-15 % vocabulary or not, KL).", "",
          "| k | dose | zone | M1b screen | M1b proxy | M1 screen | trim witness |", "|---|---|---|---|---|---|---|"]
    for d in adm:
        for x in doses:
            m = d["doses"][x]
            px = "-" if m["m1b_proxy"] is None else (f"{m['m1b_proxy']:.3g}"
                                                     + ("\\*" if proxy_out(m["m1b_proxy"]) else ""))
            tw = "-" if m["trim"] is None else (f"{m['trim']:.2f} % ({'in' if m['trim_in_vocab'] else 'out'}), "
                                                f"KL {m['trim_kl']:.3g}")
            L.append(f"| {d['k']} | {x:g} | {zone_label(zone(x, d['p'], d['t']))} | {m['m1b_screen'] or '-'} | {px} | "
                     f"{m['m1_screen'] or '-'} | {tw} |")
    zc = zone_counts(draws, doses)
    L += ["", "## Per zone over these doses (admitted draws)", "",
          "| Zone | Cases | M1b screen rejects | Fit proxy out of band | Either |", "|---|---|---|---|---|"]
    for z in ZONES:
        L.append(f"| {z}: {ZONE_WORDS[z]} | {zc[z]['cases']} | {zc[z]['screen_rejects']} | {zc[z]['proxy_out']} | "
                 f"{zc[z]['either']} |")
    L += ["", "## Reading for OD18", ""]
    for x in doses:
        zs = sorted(reach[x])
        L.append(f"- {x:g} Hz reaches zone{'s' if len(zs) > 1 else ''} {', '.join(zs)}.")
    if union is not None:
        L.append(f"- The doses other than 3 Hz reach {', '.join(union)} together; 3 Hz reaches "
                 f"{', '.join(sorted(reach[3.0]))} only, so on these draws it adds no zone.")
    L.append(f"- Doses within {NEAR_HZ:g} Hz of a threshold are marked near in the tables above: their zone would "
             "change if the threshold moved by less than the threshold scan's step, or if a test flipped back between "
             "two grid points (the monotone check sees the grid points only).")
    L += ["", "The two draws the clean screen rejected (never admitted, so not counted) are listed in the first table "
          "only. k10038 is the crossing case.", ""]
    return "\n".join(L)


# ----------------------------------------------------------------------------------------------------- selftest


def selftest(pilot: str = PILOT) -> int:
    fails = []

    def ok(cond, msg):
        if not cond:
            fails.append(msg)

    # 1. the zone rule: boundaries, crossing, unreached and zero thresholds, near
    ok([zone(d, 0.5, 1.5)["zone"] for d in (0.49, 0.5, 1.49, 1.5, 3.0)] == ["A", "B", "B", "C", "C"],
       "zones, thresholds inclusive (the first failing dose)")
    z = zone(1.455, 1.4645, 1.4492)
    ok(z["zone"] == "C" and z["inside_prior"] and z["crossed"], "crossing: [t, p) is C, inside prior")
    ok(zone(1.0, 1.4645, 1.4492)["zone"] == "A" and zone(2.0, 1.4645, 1.4492)["zone"] == "C", "crossing: no B zone")
    ok(zone(9.0, None, None)["zone"] == "A" and zone(9.0, 0.3, None)["zone"] == "B", "an unreached threshold")
    ok(zone(0.0, 0.0, 1.0)["zone"] == "B", "a prior already left at dose 0")
    ok(zone(1.0, 1.0027, 2.0269)["near"] and not zone(0.5, 1.0027, 2.0269)["near"], "near a threshold")
    ok(zone(2.0, 0.8616, 2.0273)["gap_hz"] == 0.0273, "gap to the nearest threshold")
    ok(zone_label(zone(1.455, 1.4645, 1.4492)).startswith("C, inside prior"), "label")
    ok(zone_label(zone(1.0, 0.5, 1.5, monotone=False)).endswith("(thresholds not monotone: not counted)"),
       "a non-monotone draw is flagged")
    m = dict(m1b_screen="R", m1b_proxy=2.0)
    syn = [dict(k=10900 + i, p=0.5, t=1.5, admitted=True, monotone=mono, doses={1.0: m}) for i, mono in
           enumerate((True, False))]
    ok(zone_counts(syn, (1.0,))["B"] == dict(cases=1, screen_rejects=1, proxy_out=1, either=1),
       "a non-monotone draw is kept out of the zone counts")

    # 2. the pilot's own table (PILOT-M1M1B 2026-10-07, section 2), recomputed from its data
    if not os.path.exists(os.path.join(pilot, "summary.json")):
        print("e2_zones selftest: pilot data absent, group 2 skipped")
        pilot_ok = None
    else:
        draws = load(pilot)
        ok(len(draws) == 8 and sum(d["admitted"] for d in draws) == 6, "8 draws, 6 admitted by the clean screen")
        ok(all(d["k"] >= 10000 for d in draws), "development k only")
        ok(all(d["monotone"] for d in draws), "every pilot draw's thresholds monotone (mutations.jsonl, M1b rows)")
        ok(all(sorted(d["doses"]) == list(PILOT_DOSES) for d in draws), "every pilot dose present")
        zc = zone_counts(draws, PILOT_DOSES)
        ok([zc[z]["cases"] for z in ZONES] == [13, 11, 12], f"pilot cases per zone: {zc}")
        ok([zc[z]["screen_rejects"] for z in ZONES] == [0, 3, 8], f"pilot screen rejects per zone: {zc}")
        ok([zc[z]["proxy_out"] for z in ZONES] == [0, 2, 12], f"pilot proxy out of band per zone: {zc}")
        ok(zc["B"]["either"] == 5 and zc["C"]["either"] == 12, "the gate's likely rejects: 5 of 11, 12 of 12")
        k38 = [d for d in draws if d["k"] == 10038][0]
        ok(not k38["admitted"] and round(k38["t"] - k38["p"], 4) == -0.0153, "k10038: rejected, thresholds cross")
        ps = sorted(d["p"] for d in draws if d["admitted"])
        ts = sorted(d["t"] for d in draws if d["admitted"])
        ok(ps[0] == 0.0895 and max(d["p"] for d in draws) == 1.4645 and ts[0] == 0.7245 and ts[-1] == 2.0273,
           "threshold ranges as the report (0.09-1.46 Hz, 0.72-2.03 Hz)")
        reach = {x: {zone(x, d["p"], d["t"])["zone"] for d in draws if d["admitted"]} for x in (0.5, 1.0, 2.0, 3.0)}
        ok(set().union(reach[0.5], reach[1.0], reach[2.0]) == set(ZONES) and reach[3.0] == {"C"},
           "OD18: {0.5, 1, 2} reach all three zones; 3 Hz only C")
        md = table_md(draws)
        ok(md.count("\n| 100") >= 8 + 6 * len(DOSES), "the table has a row per draw and per (admitted draw, dose)")
        pilot_ok = True

    if fails:
        print(f"e2_zones selftest: FAIL ({len(fails)})")
        for f in fails:
            print("  -", f)
        return 1
    print(f"e2_zones selftest: OK (zone rule; pilot table {'reproduced' if pilot_ok else 'skipped'})")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    a = sp.add_parser("table")
    a.add_argument("--pilot", default=PILOT)
    a.add_argument("--doses", default=",".join(f"{x:g}" for x in DOSES))
    a.add_argument("--out", default=None)
    a = sp.add_parser("selftest")
    a.add_argument("--pilot", default=PILOT)
    a = ap.parse_args(argv)
    if a.cmd == "table":
        doses = tuple(float(x) for x in a.doses.split(","))
        draws = load(a.pilot)
        bad = [x for x in doses if any(x not in d["doses"] for d in draws)]
        if bad:
            raise SystemExit(f"doses {bad} were not run in the pilot")
        md = table_md(draws, doses)
        if a.out:
            if os.path.exists(a.out):
                raise SystemExit(f"{a.out} exists: nothing is overwritten")
            with open(a.out, "w", encoding="utf-8", newline="\n") as fh:
                fh.write(md)
        else:
            print(md)
        return 0
    if a.cmd == "selftest":
        return selftest(a.pilot)
    return 2


if __name__ == "__main__":
    sys.exit(main())
