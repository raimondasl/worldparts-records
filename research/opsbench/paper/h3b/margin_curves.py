"""H3b L8: count-by-margin curves of the labeller's classes (PLAN-MID-NOVEMBER: "power <= 0.10 as the primary margin,
with every count as a curve").

Standard library only; it reads labeller records (records.jsonl, schema labeller-record/1) and nothing else, and
writes only its --out file.

The class of one record, setting and reading at a margin mu (a KL threshold) follows from what the record keeps
(labeller.py classes_of, LABELLER.md 4.7):
  non_identifiable                 the best robust disjoint world (best_disjoint) has KL <= mu;
  non_identifiable(tol_dependent)  else the best tol-dependent world (best_tol_dependent) has KL <= mu;
  absorbed                         else KL_o (kl_overlapping; 0 when w* is documented) <= mu;
  misfit_answer_changing           else, when the best world of all (best_any) is the robust one;
  misfit_answer_preserving         otherwise.
After the leak step (leak_classes), a non_identifiable class at mu stays so when a V_full survivor of kind robust has
KL <= mu, becomes the tol-dependent form when only a tol-dependent survivor does, and is rescued_by_leak otherwise. A
survivor without a kind comes from the build before the review (2026-10-08), whose leak step re-tested robust
witnesses only (LABELLER.md S2), and is read as robust.

The best world of all is the robust one when best_any's grades say so (cross_grade's robust: analytic_disjoint and
grader_disjoint at the hi bracket); only a row without grades falls back to comparing it with best_disjoint.

So each class is a step function of mu, exact between its breakpoints (the KLs above), when the record keeps all of
them; a setting or reading that records no best_tol_dependent key has an unknown breakpoint, and is left out and
listed. Over a set of records the count of each class is a step function too; this script gives it exactly (every
breakpoint) and on a display grid, with the power axis power(mu) = Phi(sqrt(2 mu) - z_0.95) (the families file's
note: power 0.10 is KL 0.0660). The domain is (0, ln 10]: the leak step tests only witnesses within the largest
margin, so above ln 10 the final class is not defined by the record.

It checks itself on every record: at the three named margins its V_int class must equal class_V_int and its final
class must equal class (or a reading's cls). A record that fails the check is left out of the curves and listed; a
record with a void margin (a recorded class "void") is counted as void over the whole final curve (conservative: a
failing certificate voids the margins it backs). A parsimony reading's parsimony_conflict classes do not follow from
the best rows, so such records fail the check and are listed.

With --reading R the unit is that reading: its class at mu follows from the reading's own best rows by the same
rule (no leak step) and is checked against the reading's cls; settings that returned early count with their one
class, and a setting that records no such reading is left out and listed. The check runs at the three named
margins only, so it cannot show a curve exact between them. Readings written by the classic (not sub-minimum) path
record cls, best_disjoint, best_any and kl_overlapping but no best_tol_dependent: they are left out and listed
("records no best_tol_dependent; its curve is not exact"), since where the reading's own tol-dependent world lies
within mu the rule would give absorbed or misfit for non_identifiable(tol_dependent).

Also per record: the number of distinct hypotheses with a robust (or tol-dependent) disjoint member row within mu,
from the search rows (hypotheses) only. Those rows are built from every fitted row, grade-inconsistent ones included
(a row keeps no consistency flag; classes_of uses consistent rows only), so the count can include grade-inconsistent
rows. Up to them it is a lower bound on the second answers: the list is truncated to report_hypotheses rows, and
band or step rows can add more.

Subcommands:
    curves RECORDS.jsonl [RECORDS.jsonl ...] [--setting S] [--reading R] [--out OUT.json]
    selftest
"""

from __future__ import annotations

import argparse
import json
import math
import os
import sys

# the margins (research/labeller_families.json margins.thresholds; KL of one realisation). H3b's primary margin is
# power_0.10 (work plan L8, OD2), stated in H3b's text; the families file's margins.primary still says "ln3" and is
# left unedited, because --verify refuses certificates if that file changes (work plan risk 11)
MARGINS = {"power_0.10": 0.0659942, "ln3": 1.0986123, "ln10": 2.3025851}
PRIMARY = "power_0.10"
MU_MAX = MARGINS["ln10"]
Z95 = 1.6448536269514722  # z_0.95: alpha 0.05, one-sided
GRID = sorted({round(10 ** (e / 4), 6) for e in range(-24, 2)} | set(MARGINS.values()))  # 1e-6 .. ln 10
GRID = [g for g in GRID if g <= MU_MAX]
CLASSES = ("non_identifiable", "non_identifiable(tol_dependent)", "absorbed", "misfit_answer_changing",
           "misfit_answer_preserving", "rescued_by_leak")
INF = float("inf")


def power(mu: float) -> float:
    """Neyman-Pearson power at alpha 0.05 of a test between two worlds whose KL is mu (one realisation)."""
    return 0.5 * (1.0 + math.erf((math.sqrt(2.0 * mu) - Z95) / math.sqrt(2.0)))


def _kl(row) -> float:
    if not row:
        return INF
    v = row.get("kl")
    return INF if v is None else float(v)


def _num(v) -> float:
    return INF if v is None else float(v)  # records write an infinite KL as the string "inf"


# ------------------------------------------------------------------------------------- one record's step function


class Source:
    """The four numbers behind one setting's (or one reading's) classes, and the leak-step survivors."""

    def __init__(self, src: dict, setting: dict, leak: bool):
        br, ba = src.get("best_disjoint"), src.get("best_any")
        self.k_rob = _kl(br)
        self.k_tol = _kl(src.get("best_tol_dependent"))
        self.k_o = _num(src.get("kl_overlapping"))
        self.exact = "best_tol_dependent" in src  # the classic path's readings do not record it
        # classes_of: misfit_answer_changing when best_any's grades say robust, which cross_grade sets from the hi
        # bracket's analytic and grader verdicts; a row without grades falls back to being best_disjoint's row
        hi = ((ba or {}).get("grades") or {}).get("hi")
        if isinstance(hi, dict) and "analytic_disjoint" in hi and "grader_disjoint" in hi:
            self.best_is_robust = bool(hi["analytic_disjoint"] and hi["grader_disjoint"])
        else:
            self.best_is_robust = bool(br and ba and _kl(br) == _kl(ba) and br.get("H") == ba.get("H")
                                       and (br.get("hid") is None or ba.get("hid") is None or br["hid"] == ba["hid"]))
        lk = setting.get("leak") or {}
        self.leak = bool(leak and lk.get("leak_present"))
        surv = (lk.get("V_full") or {}).get("survivors") if self.leak else None
        self.leak_known = (not self.leak) or surv is not None
        self.surv = [(s.get("kind") or "robust", _num(s.get("kl"))) for s in (surv or [])]

    def v_int(self, mu: float) -> str:
        if self.k_rob <= mu:
            return "non_identifiable"
        if self.k_tol <= mu:
            return "non_identifiable(tol_dependent)"
        if self.k_o <= mu:
            return "absorbed"
        return "misfit_answer_changing" if self.best_is_robust else "misfit_answer_preserving"

    def final(self, mu: float) -> str:
        c = self.v_int(mu)
        if not self.leak or not c.startswith("non_identifiable"):
            return c
        if any(k == "robust" and kl <= mu for k, kl in self.surv):
            return "non_identifiable"
        if any(k == "tol_dependent" and kl <= mu for k, kl in self.surv):
            return "non_identifiable(tol_dependent)"
        return "rescued_by_leak"

    def breakpoints(self) -> list:
        """Every mu in (0, MU_MAX] at which a class can change."""
        pts = {self.k_rob, self.k_tol, self.k_o} | {kl for _, kl in self.surv}
        return sorted(p for p in pts if 0.0 < p <= MU_MAX)


def witness_counts(setting: dict, mu: float) -> dict:
    """Distinct hypotheses with a robust / tol-dependent disjoint member row within mu, from the search rows (which
    keep no grade-consistency flag, so grade-inconsistent rows are not excluded)."""
    rob, tol = set(), set()
    for h in setting.get("hypotheses") or []:
        if h.get("member") is False or _num(h.get("kl")) > mu:
            continue
        if h.get("disjoint") == "robust":
            rob.add(h.get("H"))
        elif h.get("disjoint") == "tol_dependent":
            tol.add(h.get("H"))
    return dict(robust=len(rob), tol_dependent=len(tol - rob))


def record_units(rec: dict, setting=None, reading=None) -> list:
    """One unit per setting of the record (or the one named): its source, its checks against the record, and what
    happened to it."""
    out = []
    for sn, s in sorted((rec.get("settings") or {}).items()):
        if setting and sn != setting:
            continue
        u = dict(draw=(rec.get("draw") or {}).get("id"), label=rec.get("label"), setting=sn, reading=reading or "-",
                 failed_certificates=len(s.get("void") or []))
        if "class_V_int" not in s:  # an early return: a class that holds at every margin, or none
            vals = set((s.get("class") or {}).values())
            u.update(kind="constant", constant=vals.pop() if len(vals) == 1 else None)
            u["check"] = "ok" if u["constant"] is not None else "differs across margins"
            out.append(u)
            continue
        if reading:
            rd = (s.get("readings") or {}).get(reading)
            if not rd or "best_disjoint" not in rd:  # listed, never dropped silently
                u.update(kind="steps", src=None, void=False, check=f"records no reading {reading} with its best rows")
                out.append(u)
                continue
            src, want_v, want_f = Source(rd, s, leak=False), None, rd.get("cls")
        else:
            src, want_v, want_f = Source(s, s, leak=True), s.get("class_V_int"), s.get("class")
        # void: a recorded class says so. The setting's 'void' list names failing certificates; before the review
        # (S7) a failing certificate left the class unchanged, so the list alone does not void anything
        void = any(v == "void" for v in (want_f or {}).values())
        bad = [] if src.exact else [f"{'reading' if reading else 'setting'} records no best_tol_dependent; its curve "
                                    f"is not exact"]
        if want_v is not None:
            bad += [f"V_int {m}: {src.v_int(mu)} vs {want_v.get(m)}" for m, mu in MARGINS.items()
                    if src.v_int(mu) != want_v.get(m)]
        if not void and want_f is not None:
            bad += [f"final {m}: {src.final(mu)} vs {want_f.get(m)}" for m, mu in MARGINS.items()
                    if src.final(mu) != want_f.get(m)]
        if not src.leak_known:
            bad.append("leak step ran but no V_full survivors are recorded")
        u.update(kind="steps", src=src, void=bool(void), check="ok" if not bad else "; ".join(bad),
                 witnesses={m: witness_counts(s, mu) for m, mu in MARGINS.items()} if not reading else None)
        out.append(u)
    return out


# ------------------------------------------------------------------------------------------------- the curves


def unit_class(u: dict, mu: float, final: bool) -> str:
    if u["kind"] == "constant":
        return u["constant"]
    if final and u["void"]:
        return "void"
    return u["src"].final(mu) if final else u["src"].v_int(mu)


def curves(units: list) -> dict:
    """Count of each class as a step function of mu, for V_int and for the final class, over the units that pass
    their checks; exact at every breakpoint and on GRID."""
    good = [u for u in units if u["check"] == "ok"]
    pts = sorted({p for u in good if u["kind"] == "steps" for p in u["src"].breakpoints()} | set(GRID))
    pts = [pts[0] / 2] + pts  # the state just above 0, below every breakpoint
    res = dict(n_units=len(units), n_used=len(good),
               left_out=[dict(draw=u["draw"], setting=u["setting"], reading=u["reading"], why=u["check"])
                         for u in units if u["check"] != "ok"])
    for which, final in (("V_int", False), ("final", True)):
        steps, prev = [], None
        for mu in pts:
            cnt = {}
            for u in good:
                c = unit_class(u, mu, final)
                cnt[c] = cnt.get(c, 0) + 1
            if cnt != prev:
                steps.append(dict(mu_from=mu, power=power(mu), counts=dict(sorted(cnt.items()))))
                prev = cnt
        named = {m: dict(mu=mu, power=power(mu), counts=_counts(good, mu, final)) for m, mu in MARGINS.items()}
        grid = [dict(mu=mu, power=power(mu), counts=_counts(good, mu, final)) for mu in GRID]
        res[which] = dict(steps=steps, named=named, grid=grid)
    res["witnesses"] = {m: _witness_sum(good, m) for m in MARGINS}
    return res


def _counts(units, mu, final):
    cnt = {}
    for u in units:
        c = unit_class(u, mu, final)
        cnt[c] = cnt.get(c, 0) + 1
    return dict(sorted(cnt.items()))


def _witness_sum(units, m):
    ws = [u["witnesses"][m] for u in units if u["kind"] == "steps" and u.get("witnesses")]
    return dict(units=len(ws), with_robust=sum(1 for w in ws if w["robust"]),
                robust_hypotheses=sorted(w["robust"] for w in ws))


def read_records(paths: list) -> list:
    recs = []
    for p in paths:
        with open(p, encoding="utf-8") as fh:
            for i, ln in enumerate(fh):
                if ln.strip():
                    r = json.loads(ln)
                    if r.get("schema") != "labeller-record/1":
                        raise ValueError(f"{p} line {i + 1}: schema {r.get('schema')!r} is not labeller-record/1")
                    recs.append(r)
    return recs


def text(res: dict) -> str:
    out = [f"units: {res['n_units']}, used {res['n_used']}, left out {len(res['left_out'])}"]
    for which in ("V_int", "final"):
        out.append(f"{which}: at the named margins (primary {PRIMARY})")
        for m, v in res[which]["named"].items():
            out.append(f"  {m:10s} KL {v['mu']:.4g} power {v['power']:.3f}: {v['counts']}")
        ni = [(s["mu_from"], s["counts"].get("non_identifiable", 0)) for s in res[which]["steps"]]
        out.append(f"  {len(ni)} steps; the non_identifiable count from each step's mu on: "
                   + ", ".join(f"{n}@{mu:.3g}" for mu, n in ni[:12]) + (" ..." if len(ni) > 12 else ""))
    w = res["witnesses"]
    out.append("witness hypotheses (search rows, grade-inconsistent ones not excluded): " + "; ".join(
        f"{m} {v['with_robust']}/{v['units']} units have one" for m, v in w.items()))
    return "\n".join(out)


# ----------------------------------------------------------------------------------------------------- selftest


def _setting(k_rob=None, k_tol=None, k_o=INF, best_robust=None, leak=None, survivors=None, cls=None, vint=None,
             hyps=(), void=None):
    br = None if k_rob is None else dict(H="R", hid="H1", kl=k_rob)
    bt = None if k_tol is None else dict(H="T", hid="H2", kl=k_tol)
    best = [x for x in (br, bt) if x]
    ba = min(best, key=lambda r: r["kl"]) if best else None
    if best_robust is False and br is not None:
        ba = dict(H="O", hid="H9", kl=min(k_rob, k_tol if k_tol is not None else INF) / 2)
    s = dict(best_disjoint=br, best_tol_dependent=bt, kl_overlapping="inf" if k_o == INF else k_o, best_any=ba,
             leak=dict(leak_present=bool(leak), V_full=None if survivors is None else dict(survivors=survivors)),
             hypotheses=list(hyps), void=void)
    src = Source(s, s, leak=True)
    s["class_V_int"] = vint or {m: src.v_int(mu) for m, mu in MARGINS.items()}
    s["class"] = cls or {m: src.final(mu) for m, mu in MARGINS.items()}
    return s


def selftest(tmp=None) -> int:
    fails = []

    def ok(cond, msg):
        if not cond:
            fails.append(msg)

    # 1. power and the margins
    ok(abs(power(MARGINS["power_0.10"]) - 0.10) < 2e-6, f"power at KL 0.0660: {power(MARGINS['power_0.10'])}")
    ok(abs(power(0.0) - 0.05) < 1e-12 and power(MARGINS["ln3"]) < power(MARGINS["ln10"]) < 1, "power is monotone")
    ok(abs(MARGINS["ln3"] - math.log(3)) < 1e-7 and abs(MARGINS["ln10"] - math.log(10)) < 1e-7, "ln 3, ln 10")
    ok(abs(math.sqrt(2 * MARGINS["power_0.10"]) - (Z95 - 1.2815515655446004)) < 1e-6, "families note formula")
    ok(GRID[0] < MARGINS["power_0.10"] and GRID[-1] == MU_MAX and all(a < b for a, b in zip(GRID, GRID[1:])), "grid")

    # 2. the class rule, step by step
    s = Source(_setting(k_rob=0.5, k_tol=0.01, k_o=2.0), {}, leak=False)
    ok([s.v_int(mu) for mu in (0.005, 0.01, 0.4, 0.5, 1.9, 2.0)] ==
       ["misfit_answer_preserving", "non_identifiable(tol_dependent)", "non_identifiable(tol_dependent)",
        "non_identifiable", "non_identifiable", "non_identifiable"], "order: robust, then tol, inclusive at KL")
    s = Source(_setting(k_rob=1.5, k_o=0.2), {}, leak=False)
    ok([s.v_int(mu) for mu in (0.1, 0.2, 1.5)] == ["misfit_answer_changing", "absorbed", "non_identifiable"],
       "absorbed before misfit; the best world robust -> answer-changing")
    s = Source(_setting(k_rob=1.5, best_robust=False), {}, leak=False)
    ok(s.v_int(0.1) == "misfit_answer_preserving" and s.breakpoints() == [1.5], "best world not robust; breakpoints")
    ok(Source(_setting(), {}, leak=False).v_int(MU_MAX) == "misfit_answer_preserving", "no rows at all")
    ok(Source(dict(kl_overlapping=None), {}, leak=False).v_int(MU_MAX) == "misfit_answer_preserving" and
       Source(dict(kl_overlapping="inf"), {}, leak=False).k_o == INF, "KL_o absent or 'inf' is infinite")
    ok(Source(_setting(k_rob=0.0), {}, leak=False).breakpoints() == [], "a KL of 0 is no breakpoint in (0, ln 10]")

    # 3. the leak step, a kind-less survivor read as robust, and a missing survivor list
    st = _setting(k_rob=0.001, leak=True, survivors=[dict(kind="tol_dependent", kl=0.05), dict(kind="robust", kl=1.2)])
    s = Source(st, st, leak=True)
    ok([s.final(mu) for mu in (0.01, 0.05, 1.2)] == ["rescued_by_leak", "non_identifiable(tol_dependent)",
                                                     "non_identifiable"], "leak step by margin")
    old = _setting(k_rob=0.001, leak=True, survivors=[dict(kl=0.3)])
    ok(Source(old, old, leak=True).final(0.3) == "non_identifiable", "a survivor with no kind is robust (pre-review)")
    miss = _setting(k_rob=0.001, leak=True)
    ok(record_units(dict(settings=dict(wide=miss)))[0]["check"] != "ok", "leak present, no survivors: left out")

    # 4. checks against the record, constants, void, readings
    good = _setting(k_rob=0.03, k_tol=0.5)
    wrong = _setting(k_rob=0.03, vint={m: "absorbed" for m in MARGINS})
    early = dict(**{"class": {m: "no_gold" for m in MARGINS}})
    voided = _setting(k_rob=0.03, void=["ln3"], cls={m: "void" for m in MARGINS})
    pre_review = _setting(k_rob=0.03, void=["cert.json"])  # a failing certificate listed, classes unchanged (S7)
    rd = dict(best_disjoint=dict(H="R", kl=2.0), best_tol_dependent=None, best_any=dict(H="R", kl=2.0),
              kl_overlapping="inf",
              cls={"power_0.10": "misfit_answer_changing", "ln3": "misfit_answer_changing", "ln10": "non_identifiable"})
    # the classic path's reading: no best_tol_dependent key, so a tol-dependent world within mu would go unseen
    classic = {x: v for x, v in rd.items() if x != "best_tol_dependent"}
    good["readings"] = dict(mag_margin=rd, parsimony_order=dict(rd, cls={m: "parsimony_conflict" for m in MARGINS}),
                            generator_policy=classic)
    rec = dict(draw=dict(id="dev/k10022"), settings=dict(wide=good, narrow=wrong, documented=early, x=voided))
    us = record_units(rec)
    chk = {u["setting"]: u["check"] for u in us}
    ok(chk["wide"] == "ok" and chk["narrow"] != "ok" and chk["documented"] == "ok" and chk["x"] == "ok",
       f"checks {chk}")
    pu = record_units(dict(settings=dict(wide=pre_review)))[0]
    ok(pu["check"] == "ok" and not pu["void"] and pu["failed_certificates"] == 1, "a void list without void classes")
    ok([u["setting"] for u in record_units(rec, setting="wide")] == ["wide"], "--setting")
    ru = record_units(rec, setting="wide", reading="mag_margin")
    ok(len(ru) == 1 and ru[0]["check"] == "ok", "a reading checked against its cls")
    ok(record_units(rec, setting="wide", reading="parsimony_order")[0]["check"] != "ok", "parsimony conflict listed")
    nr = record_units(rec, setting="narrow", reading="mag_margin")
    ok(len(nr) == 1 and "records no reading" in nr[0]["check"], "a setting without the reading is listed, not dropped")
    cu = record_units(rec, setting="wide", reading="generator_policy")
    ok(len(cu) == 1 and "records no best_tol_dependent" in cu[0]["check"],
       "a reading without best_tol_dependent is left out, though its named margins agree")
    old_setting = {x: v for x, v in _setting(k_rob=0.03).items() if x != "best_tol_dependent"}
    ok("records no best_tol_dependent" in record_units(dict(settings=dict(wide=old_setting)))[0]["check"],
       "a setting without best_tol_dependent is left out")
    # best_any's grades decide misfit_answer_changing; the row comparison is only the fallback
    gr = {"lo": dict(analytic_disjoint=True, grader_disjoint=True)}
    rob = dict(H="R", kl=1.5, grades=dict(gr, hi=dict(analytic_disjoint=True, grader_disjoint=True)))
    other = dict(H="O", kl=0.9, grades=dict(gr, hi=dict(analytic_disjoint=True, grader_disjoint=True)))
    ok(Source(dict(best_disjoint=rob, best_any=other), {}, leak=False).v_int(0.1) == "misfit_answer_changing",
       "best_any graded robust at hi: answer-changing, though it is not best_disjoint's row")
    half = dict(rob, grades=dict(gr, hi=dict(analytic_disjoint=True, grader_disjoint=False)))
    ok(Source(dict(best_disjoint=dict(H="R", kl=1.5), best_any=half), {}, leak=False).v_int(0.1)
       == "misfit_answer_preserving", "best_any not robust by its grades: answer-preserving, though the rows match")

    # 5. curves: exact steps and named counts
    units = [u for u in us if u["setting"] in ("wide", "documented", "x", "narrow")]
    cv = curves(units)
    ok(cv["n_units"] == 4 and cv["n_used"] == 3 and len(cv["left_out"]) == 1, "the failing unit is left out")
    nm = cv["V_int"]["named"]
    ok(nm["power_0.10"]["counts"] == {"no_gold": 1, "non_identifiable": 2}, f"named V_int counts {nm['power_0.10']}")
    ok(cv["final"]["named"]["ln3"]["counts"] == {"no_gold": 1, "non_identifiable": 1, "void": 1}, "void unit")
    st0 = cv["V_int"]["steps"]
    ok(any(abs(x["mu_from"] - 0.03) < 1e-12 for x in st0) and all(a["counts"] != b["counts"]
                                                                  for a, b in zip(st0, st0[1:])), "steps at 0.03")
    ok(sum(st0[0]["counts"].values()) == 3, "every used unit counted at every step")
    hy = [dict(H="A", disjoint="robust", kl=0.01, member=True), dict(H="A", disjoint="robust", kl=0.02, member=True),
          dict(H="B", disjoint="robust", kl=0.5, member=True), dict(H="C", disjoint="robust", kl=0.001, member=False),
          dict(H="D", disjoint="tol_dependent", kl=0.03), dict(H="E", disjoint="no", kl=0.0)]
    w = witness_counts(dict(hypotheses=hy), MARGINS["power_0.10"])
    ok(w == dict(robust=1, tol_dependent=1), f"witness counts: distinct, members only {w}")
    ok(witness_counts(dict(hypotheses=hy), MARGINS["ln3"])["robust"] == 2, "witness count grows with mu")

    if fails:
        print(f"margin_curves selftest: FAIL ({len(fails)})")
        for f in fails:
            print("  -", f)
        return 1
    print(f"margin_curves selftest: OK (5 groups; primary {PRIMARY}; grid {len(GRID)} points to ln 10)")
    return 0


# ---------------------------------------------------------------------------------------------------------- CLI


def _plain(res: dict) -> dict:
    return json.loads(json.dumps(res, default=lambda o: None, allow_nan=True))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    a = sp.add_parser("curves")
    a.add_argument("records", nargs="+")
    a.add_argument("--setting", default=None)
    a.add_argument("--reading", default=None)
    a.add_argument("--out", default=None)
    a = sp.add_parser("selftest")
    a.add_argument("--tmp", default=None)
    a = ap.parse_args(argv)
    if a.cmd == "curves":
        units = [u for r in read_records(a.records) for u in record_units(r, a.setting, a.reading)]
        res = curves(units)
        res.update(inputs=[os.path.abspath(p) for p in a.records], setting=a.setting, reading=a.reading,
                   margins=MARGINS, primary=PRIMARY)
        print(text(res))
        if a.out:
            if os.path.exists(a.out):
                raise SystemExit(f"{a.out} exists: nothing is overwritten")
            with open(a.out, "w", encoding="utf-8", newline="\n") as fh:
                json.dump(_plain(res), fh, indent=1)
                fh.write("\n")
        return 0
    if a.cmd == "selftest":
        return selftest(a.tmp)
    return 2


if __name__ == "__main__":
    sys.exit(main())
