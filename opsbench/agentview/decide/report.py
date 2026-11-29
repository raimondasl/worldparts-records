"""decision.json (schema avmin-decision/1, AVMIN.md section 10.6) and a short decision.md."""

from __future__ import annotations

import json
import os

from .pipeline import _jsonable


def write_report(rec, out_dir):
    rec = _jsonable(rec)
    with open(os.path.join(out_dir, "decision.json"), "w", encoding="utf-8", newline="\n") as fh:
        json.dump(rec, fh, indent=1, sort_keys=False, default=str)
        fh.write("\n")
    dec = rec.get("decision")
    if dec == "ACCEPT" and rec.get("censored"):  # H3b: never evidence that the task is valid
        dec = "ACCEPT (censored)"
    lines = [f"# AV-min decision: {dec}", ""]
    lines.append(f"- bundle: `{rec.get('bundle')}`; scope {rec.get('scope')}; archetype {rec.get('archetype', '-')}, "
                 f"control {rec.get('control', '-')}")
    rr = rec.get("readings_run")
    if rr:  # 2026-10-17: which settings' readings ran
        st = rr.get("stopped")
        lines.append(f"- readings run: {rr.get('primary')} (primary)"
                     + (f"; refitted from it and reported: {', '.join(rr['refitted'])}" if rr.get("refitted") else "")
                     + (f"; requested but not finished ({st.get('decision')} {st.get('rules')}): "
                        f"{', '.join(st.get('not_finished') or [])}" if st else "")
                     + (f"; not run: {', '.join(rr['not_run'])}" if rr.get("not_run") else ""))
    fc0 = rec.get("fit_check") or {}
    if "R1" in fc0:  # OD8b: the statistic R1 reads and the T_fit it applied
        lines.append(f"- fit check (R1): {fc0.get('statistic')} {fc0.get('chi2_nu')} of {fc0.get('reading')}'s best "
                     f"world against T_fit {fc0.get('T_fit')} (the search's T_FIT {fc0.get('search_T_fit')}): R1 "
                     f"{fc0['R1']}")
    prim = rec.get("primary")
    if prim:  # H3b (section 17k): the reading decided on, the outcome, the margin, the band check, the censor mark
        lines.append(f"- primary reading: {prim.get('reading')} ({prim.get('rules')})")
        if rec.get("outcome_detail"):
            lines.append(f"- outcome: {rec['outcome_detail']}")
        m = rec.get("margin") or {}
        c = m.get("competitor") or {}
        lines.append(f"- margin (OD2 (c)): {m.get('verdict')}; "
                     + ("an unresolved upper bound: " if m.get("reason") == "upper bound" else "nearest other class ")
                     + f"{c.get('cls', '-')} ({c.get('id', '-')}) at {m.get('kind')} delta chi2 "
                     + ("-" if m.get("dchi2") is None else f"{m['dchi2']:.4g}")
                     + (f" ({c.get('kind')})" if c.get("kind") else ""))
        bc = rec.get("band_check") or {}
        lines.append(f"- band check (OD1 (b)): {bc.get('status')}"
                     + (f" (trigger {bc['trigger']})" if bc.get("trigger") else "")
                     + ("" if bc.get("survives") is None else f"; the rejection survives: {bc['survives']}")
                     + (f"; at the second-answer band: {bc['tight_outcome']}" if bc.get("tight_outcome") else ""))
        if rec.get("decision") == "ACCEPT":
            lines.append(f"- censored (a G row binds the ACCEPT): {rec.get('censored')}")
    for r in rec.get("reasons", []):
        lines.append(f"- **{r['rule']}**: {r['detail']}")
    for f in rec.get("flags", []):
        lines.append(f"- flag: {f}")
    b = rec.get("best")
    if b:
        lines += ["", f"Best world: `{b['id']}`, class {b['cls']}, chi2_nu {b['nu']:.4f} (n {b['n']}, k {b['k']}); "
                      f"magnitudes {b['mags']}"]
    fc = rec.get("fit_check")
    if fc:
        lines.append("Per-tag chi2/n: " + ", ".join(f"{t} {v:.3f}" for t, v in fc["per_tag"].items()))
    gw = ((rec.get("readings") or {}).get((prim or {}).get("reading")) or {}).get("graded_world") or {}
    if b and isinstance(gw.get("below"), (int, float)) and gw["below"] > 0.0:  # owner decision of 2026-10-17, (a)
        lines += ["", f"World R2 graded: `{gw['id']}`, {gw['at']}, {gw['below']:.2f} below the best world "
                      f"({'converged' if gw.get('converged') else 'stop: ' + str(gw.get('stop'))}); magnitudes "
                      f"{gw['mags']}"]
    rd = rec.get("readings", {})
    if rd:
        lines += ["", "| reading | best class | chi2_nu | grade | competitor | delta chi2 | kind | R3 ln3 | "
                      "R3 power 0.10 | margin (expected) |", "|---|---|---|---|---|---|---|---|---|---|"]
        for k, v in rd.items():
            comp = v.get("competitor")
            gk = "not graded" if v.get("graded") is False else ("ok" if v["grade"]["correct"] else v["grade"]["kind"])
            dc = v["dchi2"] if v["dchi2"] is None else round(v["dchi2"], 3)
            lines.append(f"| {k} | {v['best']['cls']} | {v['chi2_nu']:.3f} | {gk} "
                         f"| {comp['cls'] if comp else '-'} | {dc} "
                         f"| {v.get('dchi2_kind', '-')} | {v['R3']['ln3']} | {v['R3'].get('power_0.10')} "
                         f"| {(v.get('margin') or {}).get('verdict', '-')} |")
    cost = rec.get("cost", {})
    lines += ["", f"Cost: {cost.get('cpu_s', 0):.0f} CPU-s, {cost.get('simulations', '-')} simulations; stages "
                  f"{cost.get('stage_cpu_s', {})}", ""]
    with open(os.path.join(out_dir, "decision.md"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(lines))
