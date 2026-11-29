"""The T_fit rule (AVMIN.md section 19; H3b work plan A5 and owner decision OD8) applied to an AV-min calibration.json.
It reads that one file, runs nothing and changes no decision; with --out it also writes its result as JSON.

The rule. The draws are the calibration's counted draws (calibration.json 'walk': the N supported draws in increasing
k), and the walk must be the one the rules fix (--expect-start, --expect-n: both required with a walk). A
calibration.json without a walk is refused unless --no-walk is given (a development first look); it then gives every
draw that is not a development item (those are listed apart). Each draw's statistic is its pooled chi2_nu (the best
world of decide's primary reading: documented/ticket since H3b's A2, owner decision OD1 (b); wide/ticket in build 5's
runs; the output's chi2_nu_reading names it, from calibration.json; --expect-reading refuses another), and R1 fires
above T_fit (chi2_nu > T_fit, as decide's rules). Every decision a documented decide can give counts (ACCEPT, REJECT,
MARGIN_DEPENDENT, BAND_DEPENDENT): R1 reads chi2_nu alone, before the margin and the band check; the output counts
the draws by decision.
With n draws and rate r, at most floor(r x n) of them may lie above T_fit:
* T_rule: the smallest grid value, up to the cap, with at most floor(r x n) draws above it;
* T_fit = max(T_rule, floor) when a floor is given (floor_binds when it raises T_rule);
* no grid value up to the cap meets the rule: T_fit is the cap (cap_binds), and the draws above it are listed for
  the precondition check (OD8: "draws above the cap go to the precondition check as defects").
A draw without a finite chi2_nu (R0, R4, no record) is left out of n and listed (--missing exclude), or counted in n as
lying above every value (--missing above). The grid, rate, floor, cap, the missing rule and the walk (start, N) are
parameters: H3b's calibration rules file fixes them before the calibration is opened.

What the result is. T_fit here is R1's threshold read over the search as built: R1 at T is chi2_nu > T on the
recorded best world, as decide records R1 at {1.25, 1.5, 2, 3, inf} (decide/pipeline.py T_FIT_READINGS). In
agentview, T_FIT (fit/search.py, 1.5) also drives the search: the stop target, the F2 single rule and the parsimony
rule "pairs are not candidates". Setting a new T_FIT constant would change worlds and parsimony, not R1 alone, and is
an agentview change after the calibration (it forces a rerun). Owner decision OD8b (2026-10-17) takes the first: T_fit
is a grading setting, applied to the records by research/avmin_regrade.py --t-fit (R1 and every rule after it, from
the recorded chi2_nu, with no refit), so it changes no code and no agentview_hash; the search's T_FIT stays 1.5.

    $PY -P research/avmin_tfit_rule.py <run folder or calibration.json> --grid 1.25,1.5,2,3 --expect-start 13500
                                       --expect-n 30 [--expect-reading documented/ticket] [--rate 0.05]
                                       [--floor 1.5] [--cap 3] [--missing exclude|above] [--out <file>]
    $PY -P research/avmin_tfit_rule.py <calibration.json without a walk> --grid ... --no-walk
    --grid step:0.05   the multiples of 0.05 up to the cap (--cap is then required)

--out writes under D:/worldparts-data/avmin/ only (avmin_harness.check_out).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import avmin_harness as H  # noqa: E402

DIGITS = 10  # grid values are rounded to this many decimals (0.05 x 23 is 1.1500000000000001)
NOT_RECORDED = "not recorded in calibration.json (written before H3b)"
# the decisions a calibration draw can carry (agentview.decide.pipeline.OUTCOMES, with R0/R4 records, which are
# REJECT, and the harness's own): all are read; R1 reads chi2_nu alone
DECISIONS = ("ACCEPT", "REJECT", "MARGIN_DEPENDENT", "BAND_DEPENDENT", "OUT_OF_SCOPE", "ERROR", "NO_RECORD")


def parse_grid(text, cap=None):
    """The grid as a sorted tuple of positive values: an explicit list ('1.25,1.5,2,3') or 'step:S' (the multiples of
    S up to the cap). The cap defaults to the largest value of an explicit list."""
    text = str(text).strip()
    if text.startswith("step:"):
        step = float(text[5:])
        if not (math.isfinite(step) and step > 0):
            raise ValueError(f"grid step {text[5:]!r} is not a positive number")
        if cap is None:
            raise ValueError("a step grid needs --cap")
        grid = [round(i * step, DIGITS) for i in range(1, int(math.floor(cap / step + 1e-9)) + 1)]
    else:
        grid = [round(float(x), DIGITS) for x in text.split(",") if x.strip()]
    if not grid or any(not (math.isfinite(g) and g > 0) for g in grid):
        raise ValueError(f"grid {text!r}: no values, or a value that is not a positive number")
    grid = tuple(sorted(set(grid)))
    cap = grid[-1] if cap is None else float(cap)
    if cap < grid[0]:
        raise ValueError(f"cap {cap} lies below the grid's smallest value {grid[0]}")
    return tuple(g for g in grid if g <= cap + 1e-12), cap


def _nu(x):
    """A finite chi2_nu, else None (decision.json writes a non-finite float as a string)."""
    if isinstance(x, bool) or not isinstance(x, (int, float)):
        return None
    return float(x) if math.isfinite(x) else None


def draws_of(cal, expect_start=None, expect_n=None, no_walk=False, expect_reading=None):
    """(draws, left_out, source): draws [(id, chi2_nu or None)] in the calibration's order; left_out [(id, why)]. A
    walk must be the expected one (start and N); without a walk, no_walk must be given. expect_reading: the reading the
    rules fix (H3b: documented/ticket); a calibration of another reading is refused."""
    dec = cal.get("decisions") or {}
    walk = cal.get("walk")
    off = cal.get("chi2_nu_reading_mismatch")
    if off:
        raise ValueError(f"the chi2_nu of {off} is not the {cal.get('chi2_nu_reading')} reading's best world")
    if expect_reading is not None and cal.get("chi2_nu_reading") != expect_reading:
        raise ValueError(f"the calibration's chi2_nu is the {cal.get('chi2_nu_reading') or NOT_RECORDED} reading's, "
                         f"not the expected {expect_reading}")
    odd = sorted({str(d.get("decision")) for d in dec.values()} - set(DECISIONS))
    if odd:
        raise ValueError(f"decisions {odd} are not decisions an AV-min run gives")
    if walk is not None:
        if no_walk:
            raise ValueError("calibration.json holds a walk: --no-walk is for a run without one")
        if expect_start is None or expect_n is None:
            raise ValueError("a walk needs --expect-start and --expect-n (the calibration rules file fixes them)")
        if (walk.get("start"), walk.get("n")) != (int(expect_start), int(expect_n)):
            raise ValueError(f"the walk is from k{walk.get('start')} with N = {walk.get('n')}, not the expected "
                             f"k{int(expect_start)} with N = {int(expect_n)}")
        ids = list(walk.get("ids") or [])
        missing = [i for i in ids if i not in dec]
        if missing:
            raise ValueError(f"the walk's counted draws {missing} have no decision in calibration.json")
        if not walk.get("complete") or len(ids) != walk.get("n"):
            raise ValueError(f"the walk is not complete ({len(ids)} of N = {walk.get('n')} supported draws)")
        return [(i, _nu(dec[i].get("chi2_nu"))) for i in ids], [], "walk"
    if not no_walk:
        raise ValueError("calibration.json holds no walk: give --no-walk to read every draw (a development look)")
    if expect_start is not None or expect_n is not None:
        raise ValueError("--expect-start and --expect-n check a walk, and calibration.json holds none")
    draws, out = [], []
    for i, d in dec.items():
        if d.get("development_item"):
            out.append((i, f"development item: {d['development_item']}"))
        else:
            draws.append((i, _nu(d.get("chi2_nu"))))
    return draws, out, "every draw (no walk)"


def apply_rule(draws, grid, cap, rate=0.05, floor=None, missing="exclude"):
    """The rule on draws [(id, chi2_nu or None)]; returns the result record (module docstring)."""
    if missing not in ("exclude", "above"):
        raise ValueError(f"missing must be 'exclude' or 'above' (got {missing!r})")
    if not (0 <= rate < 1):
        raise ValueError(f"rate {rate} is not in [0, 1)")
    if floor is not None and floor > cap:
        raise ValueError(f"floor {floor} lies above the cap {cap}")
    no_nu = [i for i, v in draws if v is None]
    used = [(i, v) for i, v in draws if v is not None or missing == "above"]
    n = len(used)
    if n == 0:
        raise ValueError("no draw to apply the rule to")
    allowed = int(math.floor(rate * n + 1e-9))

    def above(t):
        return [i for i, v in used if v is None or v > t]

    table = [dict(value=g, above=len(above(g))) for g in grid]
    t_rule = next((row["value"] for row in table if row["above"] <= allowed), None)
    cap_binds = t_rule is None
    t_fit = cap if cap_binds else t_rule
    floor_binds = floor is not None and t_fit < floor
    if floor_binds:
        t_fit = float(floor)
    over = above(t_fit)
    ranked = sorted(((i, v) for i, v in used if v is not None), key=lambda x: -x[1])
    return dict(T_fit=t_fit, T_rule=t_rule, floor_binds=floor_binds, cap_binds=cap_binds,
                rule=dict(grid=list(grid), cap=cap, rate=rate, floor=floor, missing=missing),
                n=n, allowed_above=allowed, above_T_fit=over, n_above_T_fit=len(over),
                to_precondition_check=over if cap_binds else [],
                without_chi2_nu=no_nu, table=table, chi2_nu_ranked=[dict(id=i, chi2_nu=v) for i, v in ranked])


def run(path, grid_text, rate=0.05, floor=None, cap=None, missing="exclude", expect_start=None, expect_n=None,
        no_walk=False, expect_reading=None):
    """The rule on one calibration.json (or the run folder that holds it)."""
    if os.path.isdir(path):
        path = os.path.join(path, "calibration.json")
    with open(path, "rb") as fh:
        raw = fh.read()
    cal = json.loads(raw.decode("utf-8"))
    grid, cap = parse_grid(grid_text, cap)
    draws, left_out, source = draws_of(cal, expect_start, expect_n, no_walk, expect_reading)
    out = apply_rule(draws, grid, cap, rate, floor, missing)
    dec = cal.get("decisions") or {}
    counts = {}
    for i, _ in draws:
        d = str((dec.get(i) or {}).get("decision"))
        counts[d] = counts.get(d, 0) + 1
    out["decisions"] = dict(sorted(counts.items()))
    out.update(input=path.replace("\\", "/"), input_sha256=hashlib.sha256(raw).hexdigest(), draws_from=source,
               left_out=[dict(id=i, why=w) for i, w in left_out],
               walk=None if cal.get("walk") is None else {k: cal["walk"].get(k) for k in ("start", "n", "k_last")},
               chi2_nu_reading=cal.get("chi2_nu_reading") or NOT_RECORDED,
               reads_as="R1's threshold over the search as built (chi2_nu > T on the recorded best world), a grading "
                        "setting (owner decision OD8b): applied to the records by avmin_regrade.py --t-fit, with no "
                        "refit; the search's own T_FIT constant is unchanged",
               note="no AV-min decision is changed here: R1 at T_fit is read from each draw's recorded chi2_nu")
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("calibration", help="a calibration.json, or the run folder that holds it")
    ap.add_argument("--grid", required=True, help="'1.25,1.5,2,3' or 'step:0.05'")
    ap.add_argument("--rate", type=float, default=0.05, help="the largest share of draws above T_fit (default 0.05)")
    ap.add_argument("--floor", type=float, default=None, help="T_fit is at least this (default: none)")
    ap.add_argument("--cap", type=float, default=None, help="T_fit is at most this (default: the grid's largest)")
    ap.add_argument("--missing", choices=("exclude", "above"), default="exclude",
                    help="a draw without a finite chi2_nu: left out of n (default), or counted above every value")
    ap.add_argument("--expect-start", type=int, default=None, metavar="K",
                    help="the walk's start the rules fix (required with a walk)")
    ap.add_argument("--expect-n", type=int, default=None, metavar="N",
                    help="the walk's N the rules fix (required with a walk)")
    ap.add_argument("--no-walk", action="store_true",
                    help="read a calibration.json without a walk: every draw but the development items")
    ap.add_argument("--expect-reading", default=None, metavar="READING",
                    help="the reading the rules fix (H3b: documented/ticket); another is refused")
    ap.add_argument("--out", default=None, help="also write the result here (under D:/worldparts-data/avmin/)")
    a = ap.parse_args(argv)
    try:
        res = run(a.calibration, a.grid, a.rate, a.floor, a.cap, a.missing, a.expect_start, a.expect_n, a.no_walk,
                  a.expect_reading)
    except ValueError as e:
        raise SystemExit(f"avmin_tfit_rule: {e}") from None
    text = json.dumps(res, indent=1)
    if a.out:
        out = H.check_out(a.out)
        os.makedirs(os.path.dirname(out), exist_ok=True)
        with open(out, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text + "\n")
    print(text)
    return res


if __name__ == "__main__":
    main()
