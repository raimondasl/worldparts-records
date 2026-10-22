"""Scorer of the documented-only predictions (LABELLER-DOCONLY-PREDICTIONS-2026-10-15.md, frozen c9cb216), stage DD.

Written before any stage-DD output existed, from the frozen texts (predictions sections 1, 2, 3, 5, 6, 7, 8 and 9 and
the addenda of section 11; design sections 1, 4.4 and 5) and the output formats of the labeller that runs DD (the frozen
package D:/worldparts-data/labeller/pkg/e42b29f80a85/labeller.py: decide's leak step, v_full, leak_classes, void_record,
import_rows, label_dependence; LABELLER.md). PD-11 and PD-12 are not blind (predictions section 5: the predictions'
writer saw D3's and D3-H1's smoke runs); the scorer is still written before DD output exists. It reads only the files
named on the command line, the certificate files of the DD run folders, and the import sources the records name.

    python -I score_doconly_dd.py --cells cells-DD.json
        --run d3=<run folder> --run d3h1=<run folder>
                                             one record folder per run (records.jsonl, run.json, certs/); a path to
                                             records.jsonl is accepted too
        --verify-json FILE [FILE ...]        stdout of `labeller.py --verify <every certificate a DD run wrote>` run in
                                             a separate process (concatenated JSON objects; CC-10)
        [--step0 DIR [DIR ...]]              stage DA's step-0 --recheck folder(s) (doconly-20261015-DA-step0-0bc):
                                             item 17's step-0 membership and the expected import lists
        [--da-score FILE] [--db-score FILE] [--dc-score FILE]
                                             the earlier stages' score JSON: the whole-study tally DA+DB+DC+DD
        [--defects FILE]                     defects found by the checklist (section 3): "cell id, item, note" per line,
                                             or a JSON list of {cell, item, note}; each listed cell is void
        [--stage-not-run NAME [NAME ...]]    d3, d3h1, or DD for both: the run was not run or was stopped; its cells
                                             are void, "stage not run"; when --run also names its folder, the
                                             certificates a stopped run wrote there are still checked (CC-10)
        [--json-out FILE]
    python -I score_doconly_dd.py --self-test [--self-test-record SMOKE_RECORDS.jsonl]
                                              [--self-test-leak-record RECORDS.jsonl]

Scoring rule (predictions section 2): item 2 (the record's final class and labels), item 3 (PD-11, an interior label
cell: a hit when the label is `interior`; another label, or no label because primary's class at power 0.10 is not NI,
is a miss; item 3's departures), item 5 (a label `undecided` whose reason is `budget` voids the cell that reads it; a
class cell reads no label), item 6 (PD-12, a class cell: a hit when the run gives that class; one cell over the three
margins, section 9: a hit only when the record's `class` is `rescued_by_leak` at all three; a margin left NI because
the leak probe failed outright is not computed), item 9 (voids with their reason), item 10 (CC-7 and CC-10 pass or fail, never hits) and item 11 (hits per confidence band, Brier score, for DD
and for the whole study DA+DB+DC+DD, each also without PD-11 and PD-12; PD-13 void, not in the run set). D3's outcome is
also stated in design section 4.4's words. Under addendum 5's rule for lines the printed report states in or out only:
no margins, no closeness. SCORING-NOTES-DD.md gives every record path and judgment call.
"""

from __future__ import annotations

import argparse
import copy
import importlib.util
import json
import os
import re
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True  # the scorer writes nothing but --json-out (no __pycache__ beside the frozen scorers)


def _load(name, filename):
    """A sibling scorer loaded from its file (unchanged), so `python -I` (no script folder on sys.path) works."""
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, filename))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


DC = _load("score_doconly_dc", "score_doconly_dc.py")  # the stage-DC scorer, frozen; it loads the DB and DA scorers
DB = DC.DB
get, has, shown, num = DB.get, DB.has, DB.shown, DB.num
void, row_of, tally, fmt_tally, fmt_verify = DB.void, DB.row_of, DB.tally, DB.fmt_tally, DB.fmt_verify
_norm, load_json, read_jsonl_strict, sha256_file = DB._norm, DB.load_json, DB.read_jsonl_strict, DB.sha256_file
MISSING, NI, NIT = DB.MISSING, DB.NI, DB.NIT
_fmt_path = DC._fmt_path
RUN_ORDER = ("d3", "d3h1")
CAT_ORDER = DC.CAT_ORDER  # ("defect", "not computed", "budget"): the category a multi-margin void takes
CLASS_ROLES = ("best-disjoint", "best-tol-dependent", "w-hat", "best-overlapping")  # labeller CLASS_ROLES
RESCUED = "rescued_by_leak"
S_PATH = ["settings", "documented"]


def _dd_words(s):
    """The DC helpers' messages, reworded for stage DD (their logic is unchanged)."""
    return (s.replace("(the DC run-setup addendum names the package)", "(the package the DD task names)")
            .replace("each DC run is its own record folder (section 1), so its certs folder may hold other runs' "
                     "certificates (CC-10, CC-13)",
                     "each DD run is its own record folder (section 1), so its certs folder may hold other runs' "
                     "certificates (CC-10)"))


# ------------------------------------------------------------------------------------------------------ the runs
def _last_argv(run_objs):
    argvs = [[str(x) for x in o["argv"]] for o in run_objs
             if isinstance(o, dict) and isinstance(o.get("argv"), list) and o.get("argv")]
    return DC.norm_argv(argvs[-1]) if argvs else None


def dd_setup_checks(rec, spec, run_objs):
    """The DD rows' checks beyond DC's setup_checks (which this scorer runs unchanged on the DD row): the draw's
    pickle hash (hard: another file at the frozen path is another draw; imports are matched by it), the bundle against
    the 10-08 record's bundle of the draw (soft: the observations labelled), and --slot on the last command line
    (soft)."""
    hard, soft, facts = [], [], {}
    ts = get(rec, ["draw", "task_sha256"])
    facts["task_sha256"] = shown(ts)
    if ts != spec["task_sha256"]:
        hard.append(f"the record's draw.task_sha256 is {shown(ts)!r}, not the frozen draw's pickle hash "
                    f"{spec['task_sha256'][:12]}... (another draw at the frozen path; the labeller matches imports by "
                    "this hash)")
    bs = get(rec, ["draw", "bundle_sha256"])
    ref = spec["bundle_sha256_10_08"]
    same = isinstance(bs, dict) and bs == ref
    facts["bundle_equals_10_08"] = same
    if not same:
        diff = (sorted(k for k in set(bs) | set(ref) if bs.get(k) != ref.get(k)) if isinstance(bs, dict)
                else "not recorded")
        facts["bundle_files_differing"] = diff
        soft.append(f"the record's bundle (draw.bundle_sha256) is not the 10-08 record's bundle of this draw (files "
                    f"differing: {diff}): the run labelled other observations (checklist; list a defect in --defects "
                    "if confirmed)")
    argv = _last_argv(run_objs)
    slot = DC._last(argv, "--slot") if argv is not None else None
    facts["slot"] = slot
    want = spec.get("slot")
    if argv is not None:
        if slot is not None and slot != (want or "dev:ops-f3-002"):
            soft.append(f"--slot on the last command line is {slot!r}, not {want or 'dev:ops-f3-002'!r} (the bundle "
                        "check above settles which observations were labelled)")
        elif slot is None and want:
            soft.append(f"no --slot on the last command line (the 10-08 run gave --slot {want}): the labeller then "
                        "takes the slot from the pickle's task id (slot_for); the bundle check above settles it")
    return hard, soft, facts


def load_run(name, spec, path, not_run, cells):
    """One DD run, loaded as DC's load_run loads a run (record line by draw id, else by the frozen draw path; run.json;
    the certificate folder; DC's setup checks), with DD's own checks added."""
    ctx = DC.load_run(name, spec, path, not_run, cells)
    if ctx["rec"] is not None:
        h, s, f = dd_setup_checks(ctx["rec"], spec, ctx["run_objs"])
        ctx["hard"] += h
        ctx["soft"] += s
        ctx["setup"].update(f)
    ctx["soft"] = [_dd_words(x) for x in ctx["soft"]]
    ctx["hard"] = [_dd_words(x) for x in ctx["hard"]]
    return ctx


# ---------------------------------------------------------------------------------------------------------- cells
def voids_margin(cert, m, c):
    """The labeller's void_margins for one margin: would this certificate, failing its verification, turn class `c`
    at margin `m` 'void'? best-disjoint: NI and rescued_by_leak margins in its backs; best-tol-dependent: NIt and
    rescued_by_leak margins in its backs; w-hat: misfit classes, whatever its backs; best-overlapping: absorbed margins
    in its backs; an f4 certificate: NI."""
    roles = set(cert.get("roles") or ([cert["role"]] if cert.get("role") else []))
    if cert.get("kind") == "f4":
        roles = {"f4-witness"}
    backs = set(cert.get("backs") or [])
    c = c if isinstance(c, str) else ""
    return (("best-disjoint" in roles and m in backs and c in (NI, RESCUED))
            or ("best-tol-dependent" in roles and m in backs and c in (NIT, RESCUED))
            or ("w-hat" in roles and c.startswith("misfit"))
            or ("best-overlapping" in roles and m in backs and c == "absorbed")
            or ("f4-witness" in roles and c == NI))


def class_backers(m, cls, certs, ver):
    """The certificates behind the record's class `cls` at margin m: those whose failure void_margins turns into a void
    of that class (voids_margin), with their separate-process verify result. Apart ('also backs'): the other
    certificates with a class role whose `backs` names the margin; their failure leaves this class standing (CC-10
    still checks them)."""
    backers, also = [], []
    for p, c in certs.items():
        if not isinstance(c, dict):
            continue
        roles = set(c.get("roles") or ([c["role"]] if c.get("role") else []))
        vs = ver.get(p)
        row = dict(cert=p, roles=sorted(roles), verify=None if vs is None else all(v["ok"] for v in vs))
        if voids_margin(c, m, cls):
            backers.append(row)
        elif roles & set(CLASS_ROLES) and m in (c.get("backs") or []):
            also.append(row)
    return backers, also


def leak_error_flags(leak):
    """Failures inside the leak step that the record keeps (decide step 8; labeller leak_probe and v_full). A single
    probe that raised is kept in `changed` with an error and no file, and alone makes leak_present true, so V_full runs
    although nothing moved. A V_full candidate whose constrained refit raised is kept as {hyp, error} and skipped, so it
    can never survive: a rescued_by_leak class may then rest on a witness never tested on V_full. Flags for the
    checklist (item 6: the class scored is the final class); they void nothing (section 2 item 9 through --defects)."""
    if not isinstance(leak, dict):
        return []
    sfx = " (checklist item 6; section 2 item 9: list a defect in --defects if confirmed)"
    out = []
    ch = [c for c in leak.get("changed") or [] if isinstance(c, dict)]
    errs = [c for c in ch if "error" in c]
    moved = [c for c in ch if c.get("file")]
    for c in errs:
        out.append(f"leak probe {c.get('probe')!r} failed ({c.get('error')}): the labeller keeps it among the changed "
                   "entries with no file, and it counts toward leak_present" + sfx)
    if errs and not moved and not (leak.get("bundle_differs_from_documented") or {}) and leak.get("leak_present"):
        out.append("leak_present rests only on failed probes: no probe moved a file and the bundle's masked fields "
                   "equal the documented render's, yet leak_present is true and the V_full step "
                   + ("ran" if isinstance(leak.get("V_full"), dict) else "could run") + sfx)
    vf = leak.get("V_full")
    if isinstance(vf, dict):
        for c in vf.get("checks") or []:
            if isinstance(c, dict) and "error" in c:
                out.append(f"{c.get('hyp')}: the V_full refit failed ({c.get('error')}); the labeller skips that "
                           "candidate, so its rescue is untested" + sfx)
    return out


def probe_failed_flag(err):
    return (f"the leak probe failed ({err}): the labeller then sets leak_present false and runs no V_full step, so the "
            "class after the leak step is not computed at any margin whose V_int class is NI (section 2 item 9: a "
            "class cell reading such a margin is void, not computed)")


def eval_final_class(cell, ctx):
    """PD-12: the record's `class` (settings.documented.class, main's class after the leak step) at each margin.
    Item 6: a hit when the run gives that class; one cell over three margins (section 9), so a hit only when every
    margin is `rescued_by_leak`. A margin with another computed class makes the cell a miss whatever the others say
    (the conjunction is false). With no such margin, a margin whose class is missing, `out_of_scope` (the run gave no
    class), `void` (a certificate behind it failed its in-process verification), or NI while the leak probe failed
    outright (S.leak.error: the labeller then writes main's V_int class without a leak step, so the class after the
    leak step was not computed) voids the cell (item 9: not computed, defect). No budget void: a class cell reads no
    label (item 5). Failures inside the leak step (leak_error_flags) are flagged on the cell."""
    rec = ctx["rec"]
    if rec is None:
        why, cat = ctx["no_rec"]
        return void(why, cat)
    if ctx["hard"]:
        return void(f"defect: the run's setup differs from its frozen row ({len(ctx['hard'])} setup defect(s), listed "
                    "under the run's setup defects)", "defect")
    r = cell["record"]
    leak = get(rec, r["leak"])
    probe_err = leak.get("error") if isinstance(leak, dict) else None
    states, flags = [], []
    if probe_err:
        flags.append(probe_failed_flag(probe_err))
    flags += leak_error_flags(leak)
    for m in cell["margins"]:
        v = get(rec, _fmt_path(r["final_class"], m))
        s = dict(margin=m, final_class=shown(v), class_V_int=shown(get(rec, _fmt_path(r["class_V_int"], m))),
                 main_cls=shown(get(rec, _fmt_path(r["main_cls"], m))),
                 class_leak_within_1e9=shown(get(rec, _fmt_path(r["class_leak_within_1e9"], m))),
                 class_unverified=shown(get(rec, _fmt_path(r["class_unverified"], m))))
        basis = s["class_unverified"] if v == "void" else shown(v)  # void_margins reads the class before the void
        s["backers"], s["also_backs"] = class_backers(m, basis, ctx["certs"], ctx["ver"])
        bad = [os.path.basename(b["cert"]) for b in s["backers"] if b["verify"] is False]
        unv = [os.path.basename(b["cert"]) for b in s["backers"] if b["verify"] is None]
        if bad:
            flags.append(f"{m}: a certificate behind this class failed the separate verify: {bad} (checklist item 1; "
                         "CC-10; a defect under section 2 item 10)")
        if unv:
            flags.append(f"{m}: a certificate behind this class is not in the separate verify output: {unv} "
                         "(checklist item 1; CC-10)")
        if v == RESCUED and not s["backers"]:
            flags.append(f"{m}: no certificate written by the run backs this margin's class (checklist item 1)")
        if not has(v):
            s.update(state="not computed", why=f"the record's class at {m} is not in the record "
                                                f"({'/'.join(map(str, _fmt_path(r['final_class'], m)))})")
        elif v == "void":
            s.update(state="defect", why=f"the record's class at {m} is void (a certificate behind it failed its "
                                         f"in-process verification, or the isolation audit failed; class_unverified: "
                                         f"{s['class_unverified']!r}; void reason: "
                                         f"{shown(get(rec, r['void_reason']))!r})")
        elif v == "out_of_scope":
            s.update(state="not computed", why=f"the run gives no class at {m}: out_of_scope (reason: "
                                                f"{shown(get(rec, r['reason']))!r})")
        elif probe_err and str(v).startswith("non_identifiable"):
            s.update(state="not computed", why=f"the leak probe failed ({probe_err}), so the leak step and V_full did "
                                                f"not run: the class after the leak step at {m} was not computed (the "
                                                f"record keeps main's V_int class, {v})")
        elif v == cell["predicted"]:
            s.update(state="as predicted", why=f"the record's class at {m} is {RESCUED}")
        else:
            s.update(state="other", why=f"the record's class at {m} is {v}")
        states.append(s)
    detail = dict(margins=states)
    other = [s for s in states if s["state"] == "other"]
    undecided = [s for s in states if s["state"] in ("defect", "not computed")]
    if other:
        rest = [f"{s['margin']}: {s['state']}" for s in states if s["state"] != "other"]
        return dict(status="miss", why="", note="; ".join(s["why"] for s in other) + f", not {RESCUED}"
                    + (f" (the other margins: {', '.join(rest)})" if rest else ""),
                    observed={s["margin"]: s["final_class"] for s in states}, flags=flags, **detail)
    if undecided:
        cat = next(c for c in CAT_ORDER if any(s["state"] == c for s in undecided))
        return void(f"{cat}: no margin has another class, and " + "; ".join(s["why"] for s in undecided)
                    + " (section 2 item 9)", cat, observed={s["margin"]: s["final_class"] for s in states},
                    flags=flags, **detail)
    return dict(status="hit", why="", note=f"the record's class is {RESCUED} at power_0.10, ln3 and ln10",
                observed={s["margin"]: s["final_class"] for s in states}, flags=flags, **detail)


def eval_cell(cell, ctx):
    if cell["kind"] == "not_in_run_set":
        return void("not in the run set (the owner's answer, section 1: the slip refits are not run)",
                    "not in the run set")
    if cell["kind"] == "final_class_margins":
        return eval_final_class(cell, ctx)
    return DC.eval_cell(cell, ctx)  # PD-11: DC's label cell (section 2 items 3, 5 and 9)


# --------------------------------------------------------------------------------------------- the leak step facts
def recompute_final(S, thresholds):
    """leak_classes (labeller) applied to the record's own class_V_int and V_full survivors: what `class` must be
    before any void. None when class_V_int is not recorded. A checklist fact (item 6, run order), never a cell."""
    vint = S.get("class_V_int") if isinstance(S, dict) else None
    if not isinstance(vint, dict):
        return None, "class_V_int is not recorded"
    leak = S.get("leak") if isinstance(S.get("leak"), dict) else {}
    vint_ni = any(str(v).startswith("non_identifiable") for v in vint.values())
    if leak.get("leak_present") and vint_ni:
        vf = leak.get("V_full")
        if not isinstance(vf, dict):
            return None, "the leak is present and V_int has an NI margin, but no V_full block is recorded"
        surv = [s for s in vf.get("survivors") or [] if isinstance(s, dict)]
        exp = {}
        for m, mu in thresholds.items():
            c = vint.get(m)
            if c is None or not str(c).startswith("non_identifiable"):
                exp[m] = c
                continue
            rob = any(s.get("kind") == "robust" and num(s.get("kl")) is not None and num(s["kl"]) <= mu for s in surv)
            tol = any(s.get("kind") == "tol_dependent" and num(s.get("kl")) is not None and num(s["kl"]) <= mu
                      for s in surv)
            exp[m] = NI if rob else NIT if tol else RESCUED
        return exp, "the leak step ran (leak present, V_int NI at some margin): leak_classes over the V_full survivors"
    why = ("no leak step: leak_present is false" if not leak.get("leak_present")
           else "no leak step: the leak is present but V_int has no NI margin (leak_without_invalidity)")
    return dict(vint), why


def leak_facts(rec, cells):
    """The leak step and V_full as the record states them (decide step 8): facts beside PD-12 and CC-7."""
    S = get(rec, S_PATH) if rec is not None else MISSING
    if not isinstance(S, dict):
        return None
    leak = S.get("leak")
    out = dict(recorded=isinstance(leak, dict), class_=shown(S.get("class", MISSING)),
               class_V_int=shown(S.get("class_V_int", MISSING)),
               main_cls=shown(get(S, ["readings", "main", "cls"])),
               class_leak_within_1e9=shown(S.get("class_leak_within_1e9", MISSING)),
               class_unverified=shown(S.get("class_unverified", MISSING)),
               in_process_void=shown(S.get("void", MISSING)), void_reason=shown(S.get("void_reason", MISSING)))
    if not isinstance(leak, dict):
        out["note"] = "no leak block in the record"
        return out
    vf = leak.get("V_full")
    out.update(leak_present=leak.get("leak_present"), probe_error=leak.get("error"), note=leak.get("note"),
               leak_without_invalidity=leak.get("leak_without_invalidity"),
               files_changed_by_probes=leak.get("files"),
               fields_bundle_differs_from_documented=sorted((leak.get("bundle_differs_from_documented") or {}).keys()),
               probes_failed=[dict(probe=c.get("probe"), error=c.get("error")) for c in leak.get("changed") or []
                              if isinstance(c, dict) and "error" in c],
               error_flags=leak_error_flags(leak), v_full_ran=isinstance(vf, dict))
    if isinstance(vf, dict):
        rows = []
        for c in vf.get("checks") or []:
            if not isinstance(c, dict):
                continue
            if "error" in c:  # v_full keeps a failed refit as {hyp, error} and skips the candidate
                rows.append(dict(hyp=c.get("hyp"), error=c.get("error")))
                continue
            gap = c.get("gap") if isinstance(c.get("gap"), dict) else {}
            # an 'as found' row's gap holds only the fields whose bytes differ (v_full compares the strings); a refit
            # row's gap holds every numeric leaked field, so only those with a non-zero gap are named
            as_found = c.get("source") == "as found"
            fd = sorted(gap) if as_found else sorted(k for k, v in gap.items() if num(v) is None or num(v) != 0.0)
            rows.append(dict(hyp=c.get("hyp"), source=c.get("source"), kind=c.get("kind"),
                             wanted_kind=c.get("wanted_kind"), member=c.get("member"),
                             equal_bytes=c.get("equal_bytes", c.get("equal")),
                             equal_within_1e9=c.get("equal_within_1e9"),
                             fields_differing=fd, kl=c.get("kl")))
        surv = [s for s in vf.get("survivors") or [] if isinstance(s, dict)]
        out["v_full"] = dict(
            n_checks=len(rows), n_as_found=sum(1 for x in rows if x.get("source") == "as found"),
            candidates=[dict(hyp=c.get("hyp"), kind=c.get("kind"), stage=c.get("stage"), kl=c.get("kl"))
                        for c in vf.get("candidates") or [] if isinstance(c, dict)],
            survivors=[dict(hyp=s.get("hyp"), kind=s.get("kind"), source=s.get("source"), kl=s.get("kl"))
                       for s in surv],
            checks=rows, bundle_fields=sorted((vf.get("bundle_fields") or {}).keys()))
    exp, why = recompute_final(S, cells["margin_thresholds"])
    out["recomputed"] = dict(expected=exp, how=why)
    cls = S.get("class")
    unv = S.get("class_unverified") if isinstance(S.get("class_unverified"), dict) else {}
    diff = []
    if isinstance(exp, dict) and isinstance(cls, dict):
        for m in cells["margin_order"]:
            got = cls.get(m)
            if got == "void":
                got = unv.get(m, "void")
            if got != exp.get(m):
                diff.append(dict(margin=m, recorded=got, from_leak_classes=exp.get(m)))
    out["recomputed"]["differs"] = diff
    return out


def leak_flags(lf):
    """Checklist flags from the leak facts (item 6: the class scored is the final class); they void nothing."""
    if lf is None:
        return []
    out = []
    if not lf["recorded"]:
        out.append("the record has no leak block (decide step 8 writes one on every train)")
        return out
    if lf.get("probe_error"):
        out.append(probe_failed_flag(lf["probe_error"]))
    out += lf.get("error_flags") or []
    rc = lf.get("recomputed") or {}
    if rc.get("expected") is None:
        out.append(f"the class after the leak step cannot be recomputed from the record: {rc.get('how')}")
    for d in rc.get("differs") or []:
        out.append(f"{d['margin']}: the record's class ({d['recorded']}) is not what leak_classes gives from the "
                   f"record's class_V_int and V_full survivors ({d['from_leak_classes']}) (checklist item 6)")
    mc, vi = lf.get("main_cls"), lf.get("class_V_int")
    if isinstance(mc, dict) and isinstance(vi, dict):
        dm = sorted(m for m in vi if mc.get(m) != vi.get(m) and mc.get(m) != "void")
        if dm:
            out.append(f"readings.main.cls and class_V_int differ at {dm} (the labeller writes both from main's "
                       "class)")
    return out


# ------------------------------------------------------------------------------------------- construction checks
def cc7(ctx, cfg):
    """CC-7: D3 at the grid-code band, main class NI at all three margins (S.readings.main.cls, as CC-5 reads it),
    the isolation audit not failed and S.class not void at any margin. The parenthesis ('its 50 Hz narrow 10-08 witness
    is imported') names the expected cause, as CC-5's does: the witness's import status is printed and flagged when
    not imported, never failing the check."""
    rec = ctx["rec"]
    if rec is None:
        return dict(id="CC-7", run=ctx["name"], status="not evaluated", reasons=[ctx["no_rec"][0]], flags=[],
                    detail=None)
    ov = get(rec, S_PATH + ["documented", "overrides"])
    band = num(ov.get("dol_band")) if isinstance(ov, dict) else None
    if band is None or abs(band - cfg["scope_dol_band"]) > 1e-12:
        return dict(id="CC-7", run=ctx["name"], status="not evaluated", flags=[], detail=dict(overrides=shown(ov)),
                    reasons=[f"the D3 run is not at the grid-code band (overrides {shown(ov)!r}; a setup defect)"])
    rr = cfg["record"]
    cls = get(rec, rr["class"])
    per = {m: (shown(get(cls, [m])) if isinstance(cls, dict) else None) for m in ("power_0.10", "ln3", "ln10")}
    reasons, flags = [], []
    for m, v in per.items():
        if v != NI:
            reasons.append(f"main's class at {m} is {v!r}, not {NI}")
    iso = DB.isolation_failed(rec, "documented")
    final = get(rec, rr["final_class"])
    voided = [m for m in per if isinstance(final, dict) and final.get(m) == "void"]
    if iso:
        reasons.append(f"the isolation audit failed ({', '.join(iso)}): the record's class is void")
    elif voided:
        reasons.append(f"the record's class is void at {voided} (a certificate behind it failed its verification; "
                       f"void reason: {shown(get(rec, rr['void_reason']))!r})")
    if isinstance(final, dict) and not iso and not voided and any(final.get(m) != per[m] for m in per):
        flags.append(f"the record's class after the leak step {final} differs from main's class {per} (CC-7 reads "
                     "main's class)")
    imps = get(rec, rr["imports"])
    imps = imps if isinstance(imps, list) else []
    wit = [e for e in imps if isinstance(e, dict) and e.get("file") and _norm(e["file"]) == _norm(cfg["witness"])]
    w = wit[-1] if wit else None
    if w is None:
        flags.append(f"its 50 Hz narrow 10-08 witness ({os.path.basename(cfg['witness'])}) has no import entry: it was "
                     "not given to the run (checklist item 17)")
    elif w.get("status") != "imported":
        flags.append(f"its 50 Hz narrow 10-08 witness ({os.path.basename(cfg['witness'])}) is {w.get('status')!r} "
                     f"({w.get('reason')}), not imported (checklist item 17)")
    return dict(id="CC-7", run=ctx["name"], status="fail" if reasons else "pass", reasons=reasons, flags=flags,
                detail=dict(main_class=per, final_class=shown(final),
                            class_V_int=shown(get(rec, rr["class_V_int"])),
                            witness=dict(file=cfg["witness"], status=None if w is None else w.get("status"),
                                         reason=None if w is None else w.get("reason")),
                            imports=[dict(file=e.get("file"), status=e.get("status"), reason=e.get("reason"))
                                     for e in imps if isinstance(e, dict)]))


# ------------------------------------------------------------------------------------------------ item 17 facts
def import_facts_run(ctx, step0, step0_given):
    """Checklist item 17's facts for one run (DB's import_facts with the run's draw id, folders and step-0 band):
    each import's file and sha256 (equal to the file now), status and reason, source folder, step-0 membership at the
    run's band (and at 0.5 and 0.05 Hz), and forced/source/sides against the source certificate. Flags: a refusal of
    a step-0 member, an import of a step-0 non-member, a refusal the row does not expect, a source not allowed, a
    sha256 mismatch, forced/source/sides that differ, and the given list against the expected list (D3: either
    reading)."""
    rec, spec = ctx["rec"], ctx["spec"]
    if rec is None:
        return None
    imp = spec["imports"]
    band = imp["step0_band"]
    pseudo = dict(run=dict(draw_id=spec["draw_id"], imports=dict(source_folders=imp["source_folders"],
                                                                   step0_band=band)))
    out = DB.import_facts(rec, pseudo, step0, ctx["certs"], step0_given)
    s0 = {_norm(e["cert"]): e for e in step0}
    flags = []
    for e in out["imports"]:
        e["step0_band"] = band
        e["member_at_step0"] = e.pop("member_at_step0_0p05")  # DB's key; here membership at the run's step-0 band
        st = s0.get(_norm(e["file"])) if e.get("file") else None
        e["step0_membership"] = None if not step0_given else (
            "not in step 0" if st is None
            else {b: shown(get(st, ["membership", b, "member"])) for b in ("0.5", "0.05")})
        nm = os.path.basename(str(e.get("file")))
        mem = e["member_at_step0"]
        status, reason = e.get("status"), str(e.get("reason") or "")
        if status == "imported":
            if step0_given and mem is not True:
                flags.append(f"{nm}: imported, but " + ("step 0 does not hold it" if mem == "not in step 0" else
                                                        f"step 0 found it not a member at {band} Hz")
                             + " (item 17: every imported row was a member at step 0)")
        elif status == "refused":
            expected = bool(imp["refusal_expected"]) and reason.startswith(imp["refusal_expected"])
            if expected and mem is False:
                e["note"] = f"refused '{reason}': not a member at {band} Hz at step 0, as the row expects"
            elif expected and not step0_given:
                e["note"] = f"refused '{reason}' (step 0 not given: the step-0 membership is not checked)"
            else:
                flags.append(f"{nm}: refused ({reason or 'no reason'})"
                             + (f"; step 0 found it a member at {band} Hz" if mem is True else "")
                             + ("" if imp["refusal_expected"] else "; every own 10-08 certificate of this draw is a "
                                "step-0 member at 0.5 Hz and IEC slip only adds worlds, so none should be refused"))
        else:
            flags.append(f"{nm}: status {status!r}")
        if not e["allowed_source"]:
            flags.append(f"{nm}: not an allowed source ({e.get('run_folder')}; section 1: its own 10-08 certificates "
                         "only, no band-refit, trade or smoke certificate)")
        if status == "imported" and not e["names_file_and_sha256"]:
            flags.append(f"{nm}: the import entry does not name its file and sha256 (item 17)")
        if e["sha256_matches_file_now"] is False:
            flags.append(f"{nm}: the recorded sha256 is not the file's sha256 now")
        for k in ("forced", "source", "sides"):
            if e[k]["equal"] is False:
                flags.append(f"{nm}: {k} differs from its source certificate's (item 17)")
    transcribed = sorted(_norm(p) for p in imp["expected"])
    exp = out["expected_from_step0"] if out["expected_from_step0"] is not None else transcribed
    given = out["import_certs_given"]
    out.update(expected=exp, expected_from=("step 0" if out["expected_from_step0"] is not None else
                                            "the transcribed list (cells-DD.json; --step0 not given)"),
               missing_from_run=sorted(set(exp) - set(given)), not_expected=sorted(set(given) - set(exp)),
               transcribed=transcribed, expected_alternative=None, matches=None)
    if out["expected_from_step0"] is not None and out["expected_from_step0"] != transcribed:
        flags.append(f"step 0's expected list differs from the transcribed list: only in step 0 "
                     f"{sorted(set(exp) - set(transcribed))}; only transcribed {sorted(set(transcribed) - set(exp))}")
    alt = imp.get("expected_alternative")
    alt_exp = None
    if alt:
        alt_tr = sorted(_norm(p) for p in alt["expected"])
        alt_exp = alt_tr
        if step0_given:
            folders = {f.lower() for f in imp["source_folders"]}
            alt_exp = sorted(_norm(x["cert"]) for x in step0
                             if x.get("draw_id") == spec["draw_id"] and DB.allowed_import(x["cert"], folders)
                             and get(x, ["membership", alt["step0_band"], "member"]) is True)
            if alt_exp != alt_tr:
                flags.append(f"step 0's alternative expected list (members at {alt['step0_band']} Hz) differs from the "
                             f"transcribed one: only in step 0 {sorted(set(alt_exp) - set(alt_tr))}; only transcribed "
                             f"{sorted(set(alt_tr) - set(alt_exp))}")
        out["expected_alternative"] = dict(reading=alt["reading"], step0_band=alt["step0_band"], expected=alt_exp,
                                           missing_from_run=sorted(set(alt_exp) - set(given)),
                                           not_expected=sorted(set(given) - set(alt_exp)))
    if set(given) == set(exp):
        out["matches"] = "expected"
    elif alt_exp is not None and set(given) == set(alt_exp):
        out["matches"] = "expected_alternative"
        out["note"] = (f"the {len(given)} imports given are every own 10-08 certificate (the alternative reading), not "
                       f"only the {len(exp)} step-0 members at {band} Hz: accepted, as the frozen row reads either way "
                       "(SCORING-NOTES-DD.md judgment 9)")
    else:
        alt_txt = (f"; against the alternative reading ({len(alt_exp)} files): "
                   f"{len(out['expected_alternative']['missing_from_run'])} not given, "
                   f"{len(out['expected_alternative']['not_expected'])} not expected") if alt_exp is not None else ""
        if out["missing_from_run"]:
            flags.append(f"{len(out['missing_from_run'])} expected import(s) not given to the run: "
                         f"{[os.path.basename(p) for p in out['missing_from_run']]}" + alt_txt)
        if out["not_expected"]:
            flags.append(f"{len(out['not_expected'])} import(s) given that are not expected: "
                         f"{[os.path.basename(p) for p in out['not_expected']]}" + alt_txt)
    if out["given_but_no_import_entry"]:
        flags.append(f"{len(out['given_but_no_import_entry'])} --import-certs path(s) without an import entry")
    out["flags"] = flags
    return out


# ---------------------------------------------------------------------------------------------------------- tally
def prior_cells(path, expected, stage, opt, inputs, apart=()):
    """A finished stage's cells from its score JSON, checked against the frozen ids and confidences; a missing one is
    listed as void ("not in the <stage> score file"), never dropped; an extra one is flagged and left out. Ids in
    ``apart`` (PD-13 in the DC file) are counted from cells-DD.json instead; their status there is checked."""
    if not path:
        inputs["missing"].append(f"{opt} not given: stage {stage} is left out of the whole-study tally")
        return None, []
    if not os.path.exists(path):
        inputs["missing"].append(f"{stage} score file {path}")
        return None, []
    rep = load_json(path)
    if not isinstance(rep, dict) or not isinstance(rep.get("cells"), list):
        inputs["missing"].append(f"{stage} score file {path} has no cells list")
        return None, []
    got = {c.get("id"): c for c in rep["cells"] if isinstance(c, dict)}
    out, flags = [], []
    for e in expected:
        c = got.get(e["id"])
        if c is None:
            out.append(dict(id=e["id"], stage=stage, conf=e["conf"], status="void",
                            why=f"not in the {stage} score file", category="not computed"))
            continue
        if num(c.get("conf")) is None or abs(num(c.get("conf")) - e["conf"]) > 1e-12:
            flags.append(f"{e['id']}: confidence {c.get('conf')} in the {stage} score, {e['conf']} frozen")
        st = c.get("status")
        ok = st in ("hit", "miss", "void")
        out.append(dict(id=e["id"], stage=stage, conf=e["conf"], status=st if ok else "void",
                        why=c.get("why", "") if ok else f"unknown status {st!r}"))
    for a in apart:
        c = got.get(a)
        if c is not None and c.get("status") != "void":
            flags.append(f"{a} is {c.get('status')!r} in the {stage} score file; it is void, not in the run set "
                         "(section 1), and is counted once, from cells-DD.json")
    extra = sorted(set(got) - {e["id"] for e in expected} - set(apart))
    if extra:
        flags.append(f"cells in the {stage} score file that the frozen {stage} list does not hold: {extra}")
    return out, flags


def tallies(res, da, db, dc, not_blind):
    """Section 2 item 11: DD (its 2 cells; section 8 'DD: 2'), PD-13 apart (section 8 'PD-13: 1, void'), each earlier
    stage from its score file, and the whole study DA+DB+DC+DD with PD-13 among its voids; each also without PD-11 and
    PD-12."""
    def wo(cs):
        return [c for c in cs if row_of(c["id"]) not in not_blind]

    dd = [c for c in res if c.get("stage") == "DD"]
    apart = [c for c in res if c.get("stage") != "DD"]
    out = dict(DD=tally(dd), DD_without_PD11_PD12=tally(wo(dd)), not_in_run_set=tally(apart))
    allc, names = [], []
    for nm, cs in (("DA", da), ("DB", db), ("DC", dc)):
        if cs is not None:
            out[nm] = tally(cs)
            out[f"{nm}_without_PD11_PD12"] = tally(wo(cs))
            allc += cs
            names.append(nm)
    allc += dd + apart
    names.append("DD")
    if len(names) > 1:
        key = "total_" + "_".join(names)
        out[key] = tally(allc)
        out[key + "_without_PD11_PD12"] = tally(wo(allc))
    return out


# ------------------------------------------------------------------------------------------------- D3's outcome
D3_READING = "primary at hi, power 0.10, the claim's margin"
D3_POSITIVE = "primary at hi is interior at power 0.10 at the grid-code band"


def claim_conditions(dep):
    """The claim rule's conditions (Default 24; addendum 5's 2B line beside the frozen 2B-reading condition), read from
    the label's label_dependence, one line each, as in/out facts. Reported apart; never applied to D3's line."""
    if not isinstance(dep, dict):
        return ["label_dependence: none recorded"]
    return [f"the claim's 2B line (addendum 5): fails_claim_2b {dep.get('fails_claim_2b')}",
            f"the claim rule as frozen, the 2B reading: iso_reading_dependent {dep.get('iso_reading_dependent')}",
            f"slip: slip_dependent {dep.get('slip_dependent')}"]


def d3_outcome(res, ctx, cells):
    """Design section 4.4: D3's result at the grid-code band, keyed to PD-11's label (primary at hi, power 0.10: D1's
    cautious reading, design section 4.2). Not interior (another label, no label because the class is not NI, or
    undecided, the budget included): the design's words, verbatim, naming the reading. Interior: the label as a fact
    (the design gives no words for a positive), with the claim rule's conditions beside it as facts; the claim rule is
    not applied to D3. Primary's interior hi labels at ln 3 and ln 10 are listed beside either line. Not reported when
    the run, its setup or the label is not usable."""
    neg = cells["design_4_4"]["frozen_text"]
    if ctx is None or ctx["rec"] is None:
        return dict(statement=None, why="not reported: " + (ctx["no_rec"][0] if ctx else "no D3 run"))
    if ctx["hard"]:
        return dict(statement=None, why="not reported: the run's setup differs from its frozen row (setup defects)")
    if res.get("underlying"):
        return dict(statement=None, why=f"not reported: {res['why']}")
    mg = (res.get("margins") or [{}])[0]
    st = mg.get("state")
    spec = next((c for c in cells["cells"] if c["id"] == cells["design_4_4"]["reads_cell"]), None)
    beside = []
    if spec is not None:
        for m in [x for x in cells["margin_order"] if x not in spec["margins"]]:
            if DC.margin_state(ctx["rec"], spec, m, ctx["certs"], ctx["ver"])["state"] == "interior":
                beside.append(m)
    out = dict(reading=D3_READING, interior_beside=beside)
    if st == "interior":
        return dict(out, statement=D3_POSITIVE, why="PD-11's label is interior",
                    claim_rule=claim_conditions(res.get("label_dependence")))
    if st == "not interior":
        return dict(out, statement=neg, why=mg.get("why"))
    if st == "budget":
        return dict(out, statement=neg, why=f"{mg.get('why')}; PD-11 is void (budget)")
    return dict(statement=None, why=f"not reported: {mg.get('why') or res.get('why')}")


# ----------------------------------------------------------------------------------------------------------- main
def score(cells, runs=None, verify_json=None, step0=None, da_score=None, db_score=None, dc_score=None, defects=None,
          stage_not_run=()):
    inputs = DC._new_inputs()
    runs = runs or {}
    snr = set()
    for nm in stage_not_run or ():
        if nm == "DD":
            snr |= set(cells["runs"])
        elif nm in cells["runs"]:
            snr.add(nm)
        else:
            raise SystemExit(f"error: --stage-not-run {nm!r}: unknown run (runs: {sorted(cells['runs'])}, or DD)")
    seen = {}
    for nm, p in runs.items():
        key = _norm(p if p.lower().endswith(".jsonl") else os.path.join(p, "records.jsonl"))
        if key in seen:
            inputs["notes"].append(f"--run {nm} and --run {seen[key]} name the same record file {key}: each DD run is "
                                   "its own record folder (section 1)")
        seen[key] = nm
    if not verify_json:
        inputs["missing"].append("--verify-json not given: CC-10 fails for every run that wrote a certificate")
    ver = DB.verify_index(verify_json, inputs)
    step0_list = DB.step0_entries(step0, inputs) if step0 else []
    if not step0:
        inputs["missing"].append("--step0 not given: item 17's step-0 membership is not checked; the expected import "
                                 "lists are the transcribed ones")
    ctxs = {}
    for nm in RUN_ORDER:
        if nm not in cells["runs"]:
            continue
        c = load_run(nm, cells["runs"][nm], runs.get(nm), nm in snr, cells)
        c["certs"] = DB.cert_index(c["written"]["union"])
        c["ver"] = ver
        for k in ("missing", "notes"):
            inputs[k] += [f"{nm}: {_dd_words(x)}" for x in c["inputs"][k]]
        ctxs[nm] = c
    dfx = DB.load_defects(defects, {c["id"] for c in cells["cells"]}, inputs)
    res = []
    for c in cells["cells"]:
        r = eval_cell(c, ctxs.get(c["run"]) if c["run"] else None)
        r.update(id=c["id"], stage=c["stage"], run=c["run"], conf=c["conf"], predicted=c["predicted"])
        res.append(r)
    DB.apply_defects(res, dfx)
    per_run = {}
    for nm, c in ctxs.items():
        imp = import_facts_run(c, step0_list, bool(step0))
        cc10 = (DB.cc10(c["rec"], c["written"], ver, bool(verify_json)) if (c["rec"] is not None or
                                                                           c["written"]["union"])
                else dict(id="CC-10", status="not evaluated", reasons=[c["no_rec"][0]], flags=[], detail=None))
        if c["rec"] is None and c["written"]["union"]:
            cc10["flags"] = [f for f in cc10["flags"] if not f.startswith("the record's list and the disk differ")] + [
                f"no record line ({c['no_rec'][0]}): the {len(c['written']['union'])} certificate(s) on disk are "
                "checked"]
        lf = leak_facts(c["rec"], cells)
        per_run[nm] = dict(name=nm, draw=c["spec"]["draw"], draw_id=c["spec"]["draw_id"],
                           overrides_frozen=c["spec"]["overrides"], frozen_text=c["spec"]["frozen_text"],
                           path=c["path"], record=c["rec_facts"],
                           not_run=c["no_rec"][0] if c["rec"] is None else None, setup=c["setup"],
                           setup_defects=c["hard"], setup_flags=c["soft"], item17_imports=imp,
                           cc10=dict(cc10, run=nm), written_certificates=c["written"], facts=run_facts(c),
                           leak=lf, leak_flags=leak_flags(lf))
    ccfg = cells["construction_checks"]
    cc7_res = cc7(ctxs[ccfg["CC-7"]["run"]], ccfg["CC-7"]) if ccfg["CC-7"]["run"] in ctxs else \
        dict(id="CC-7", run=ccfg["CC-7"]["run"], status="not evaluated", reasons=["no D3 run in the cells"], flags=[],
             detail=None)
    cc10_all = DC.combine("CC-10", [per_run[nm]["cc10"] for nm in ccfg["CC-10"]["runs"] if nm in per_run])
    da, da_flags = prior_cells(da_score, cells["da_cells"], "DA", "--da-score", inputs)
    db, db_flags = prior_cells(db_score, cells["db_cells"], "DB", "--db-score", inputs)
    dc, dc_flags = prior_cells(dc_score, cells["dc_cells"], "DC", "--dc-score", inputs, apart=cells["dc_apart"])
    pd11 = next((r for r in res if r["id"] == cells["design_4_4"]["reads_cell"]), None)
    outcome = d3_outcome(pd11 or {}, ctxs.get(cells["design_4_4"]["applies_to_run"]), cells)
    return dict(stage="DD", cells_file_note=cells["note"], runs=per_run, cells=res, d3_outcome=outcome,
                construction=[cc7_res, cc10_all],
                tally=tallies(res, da, db, dc, set(cells["not_blind_rows"])), da_cells=da, db_cells=db, dc_cells=dc,
                prior_flags=da_flags + db_flags + dc_flags, inputs=inputs)


def run_facts(c):
    """Facts printed beside a run's cells: main's, primary's and the record's classes; primary's hi labels with their
    reasons and label_dependence (checklist item 20); the budget (no margins, no closeness)."""
    rec = c["rec"]
    if rec is None:
        return None
    s = S_PATH
    out = dict(main_class=shown(get(rec, s + ["readings", "main", "cls"])),
               primary_class=shown(get(rec, s + ["readings", "primary", "cls"])),
               class_V_int=shown(get(rec, s + ["class_V_int"])),
               record_class=shown(get(rec, s + ["class"])),
               primary_hi={}, budget=shown(get(rec, s + ["budget"])),
               threshold={k: shown(get(rec, s + ["threshold", k])) for k in ("cpu_s", "cap_s", "second_pass")})
    for m in ("power_0.10", "ln3", "ln10"):
        out["primary_hi"][m] = dict(
            label=shown(get(rec, s + ["labels", f"primary/{m}:hi"])),
            reason=shown(get(rec, s + ["threshold", "readings", "primary", "labels", f"{m}:hi", "reason"])),
            label_dependence=shown(get(rec, s + ["documented", "label_dependence", f"primary/{m}:hi"])))
    return out


def fmt_cls(d):
    if not isinstance(d, dict):
        return str(d)
    return " / ".join(f"{d.get(m)}" for m in ("power_0.10", "ln3", "ln10"))


def fmt_dep(d):
    if not isinstance(d, dict):
        return "none recorded (the labeller records it for interior labels only)"
    return ", ".join(f"{k} {d.get(k)}" for k in ("n_worlds", "slip_dependent", "iso_reading_dependent",
                                                 "fails_claim_2b"))


def print_leak(lf, w):
    if lf is None:
        return
    if not lf["recorded"]:
        w("  leak step: no leak block in the record\n")
        return
    w(f"  leak step (decide step 8): leak_present {lf.get('leak_present')}"
      + (f"; probe error {lf['probe_error']}" if lf.get("probe_error") else "")
      + (f"; files moved by the probes {lf['files_changed_by_probes']}" if lf.get("files_changed_by_probes")
         else "; no file moved by the probes" if isinstance(lf.get("files_changed_by_probes"), list) else "")
      + (f"; probes that failed {[p['probe'] for p in lf['probes_failed']]}" if lf.get("probes_failed") else "")
      + (f"; bundle's masked fields differing from the documented render {lf['fields_bundle_differs_from_documented']}"
         if lf.get("fields_bundle_differs_from_documented") else "")
      + f"; V_full ran: {'yes' if lf.get('v_full_ran') else 'no'}"
      + ("; leak without invalidity (V_int has no NI margin)" if lf.get("leak_without_invalidity") else "") + "\n")
    vf = lf.get("v_full")
    if vf:
        kinds = sorted({str(s.get("kind")) for s in vf["survivors"]})
        w(f"    V_full: {vf['n_as_found']} witness(es) checked as found, {len(vf['candidates'])} candidate(s) "
          f"refitted, {len(vf['checks'])} check row(s); survivors {len(vf['survivors'])}"
          + (f" (kinds {kinds})" if kinds else "") + "\n")
        for x in vf["checks"]:
            if "error" in x:
                w(f"    V_full check {x.get('hyp')}: error {x['error']}\n")
                continue
            none_named = ""
            if x.get("equal_bytes") is False and not x.get("fields_differing"):
                none_named = (", no field named (a leaked field is missing from the witness's fields)"
                              if x.get("source") == "as found" else
                              ", no field with a non-zero gap named (the bytes differ in formatting or in a "
                              "non-numeric field)")
            w(f"    V_full check {x.get('hyp')} ({x.get('source')}): kind {x.get('kind')}, member {x.get('member')}, "
              f"leaked fields byte-equal {x.get('equal_bytes')}"
              + (f", fields differing {x['fields_differing']}" if x.get("fields_differing") else none_named) + "\n")
    w(f"    class_leak_within_1e9 (fact): {fmt_cls(lf.get('class_leak_within_1e9'))}\n")
    rc = lf.get("recomputed") or {}
    if rc.get("expected") is not None:
        w(f"    leak_classes from the record's class_V_int and survivors: {fmt_cls(rc['expected'])} ({rc.get('how')}); "
          + ("agrees with the record's class" if not rc.get("differs") else
             f"differs at {[d['margin'] for d in rc['differs']]}") + "\n")
    if lf.get("class_unverified") is not None:
        w(f"    class_unverified (before a void): {fmt_cls(lf['class_unverified'])}; void list "
          f"{lf.get('in_process_void')}\n")


def print_report(rep, out=None):
    w = (out or sys.stdout).write  # sys.stdout read at call time (a redirected stdout is honoured)
    w("Stage DD (documented-only, predictions frozen c9cb216; PD-11 and PD-12 are not blind, predictions section 5)\n")
    for nm, r in rep["runs"].items():
        w(f"\nRun {nm}: {r['draw']} ({r['draw_id']}), frozen overrides {r['overrides_frozen']}\n")
        if r["not_run"]:
            w(f"  not scored: {r['not_run']}\n")
        else:
            rf = r["record"]
            w(f"  record {rf.get('file')}, line {rf.get('line')}\n")
            if rf.get("note"):
                w(f"  note: {rf['note']}\n")
            if rf.get("unreadable_lines"):
                w(f"  unreadable record lines (not parsed, listed): {rf['unreadable_lines']}\n")
        for d in r["setup_defects"]:
            w(f"  SETUP DEFECT: {d}\n")
        for f in r["setup_flags"]:
            w(f"  setup flag: {f}\n")
        fx = r["facts"]
        if fx:
            w(f"  main class {fmt_cls(fx['main_class'])}; primary class {fmt_cls(fx['primary_class'])}; class_V_int "
              f"{fmt_cls(fx['class_V_int'])}; the record's class (after the leak step) {fmt_cls(fx['record_class'])} "
              "(power 0.10 / ln 3 / ln 10)\n")
            w("  primary at hi: " + "; ".join(f"{m} {v['label']}" + (f" ({v['reason']})" if v["reason"] else "")
                                             for m, v in fx["primary_hi"].items()) + "\n")
            if nm == "d3":
                for m, v in fx["primary_hi"].items():
                    w(f"  label_dependence of primary/{m}:hi (checklist item 20): {fmt_dep(v['label_dependence'])}\n")
            bud = fx.get("budget")
            if isinstance(bud, dict):
                w(f"  budget: exhausted {bud.get('exhausted')}, stopped {bud.get('stopped')}\n")
        print_leak(r.get("leak"), w)
        for fl in r.get("leak_flags") or []:
            w(f"  leak-step flag: {fl}\n")
        run_lf = set(r.get("leak_flags") or [])
        for c in [c for c in rep["cells"] if c.get("run") == nm]:
            extra = c.get("why") if c["status"] == "void" else (c.get("note") or "")
            w(f"  {c['id']:9s} conf {c['conf']:.2f}  {c['status']:5s}  {extra}\n")
            shared = [fl for fl in c.get("flags") or [] if fl in run_lf]
            if shared:
                w(f"  {'':9s} flag: the {len(shared)} leak-step flag(s) above that name a failure bear on this cell\n")
            for fl in c.get("flags") or []:
                if fl not in run_lf:
                    w(f"  {'':9s} flag: {fl}\n")
            if c.get("observed") == "interior" and c.get("label_dependence") is not None:
                w(f"  {'':9s} label_dependence (checklist item 20; the cell scores the label as recorded, section 2 "
                  f"item 5): {fmt_dep(c['label_dependence'])}\n")
            for mg in c.get("margins") or []:
                if isinstance(mg, dict):
                    for b in mg.get("backers") or []:
                        w(f"  {'':9s} {mg['margin']} backer: {DB.run_folder_of(b['cert']) or '?'}/"
                          f"{os.path.basename(b['cert'])}: separate verify {fmt_verify(b['verify'])}\n")
                    for b in mg.get("also_backs") or []:
                        w(f"  {'':9s} {mg['margin']} also backs (its failure would not void this class; CC-10 "
                          f"checks it): {DB.run_folder_of(b['cert']) or '?'}/{os.path.basename(b['cert'])} "
                          f"{b['roles']}: separate verify {fmt_verify(b['verify'])}\n")
        if nm == "d3" and rep.get("d3_outcome"):
            o = rep["d3_outcome"]
            bes = o.get("interior_beside") or []
            w(f"  D3's outcome (design section 4.4): {o['statement'] or o['why']}"
              + (f" (read at {o['reading']})" if o["statement"] and o.get("reading") and o["statement"] != D3_POSITIVE
                 else "")
              + (f"; beside it, primary at hi is interior at {', '.join(bes)}" if o["statement"] and bes else "")
              + (f" [{o['why']}]" if o["statement"] and o.get("why") else "") + "\n")
            for ln in o.get("claim_rule") or []:
                w(f"    claim-rule condition (a fact; the claim rule is not applied to D3): {ln}\n")
        imp = r["item17_imports"]
        if imp is not None:
            ea = imp.get("expected_alternative")
            w(f"  imports (item 17 facts): {imp['n_imported']} imported, {imp['n_refused']} refused, "
              f"{len(imp['import_certs_given'])} given; expected {len(imp['expected'])} ({imp['expected_from']})"
              + (f", or {len(ea['expected'])} under the alternative reading" if ea else "") + "\n")
            if imp.get("note"):
                w(f"    note: {imp['note']}\n")
            for e in imp["imports"]:
                s0m = e.get("step0_membership")
                s0t = ("step 0 not given" if s0m is None else s0m if isinstance(s0m, str) else
                       f"step-0 member at 0.5 Hz {s0m.get('0.5')}, at 0.05 Hz {s0m.get('0.05')}")
                w(f"    {e.get('run_folder') or '?'}/{os.path.basename(str(e.get('file')))}: {e.get('status')}"
                  f"{' (' + str(e['reason']) + ')' if e.get('reason') else ''}; sha256 named "
                  f"{e['names_file_and_sha256']}, matches file {e['sha256_matches_file_now']}; {s0t}; allowed source "
                  f"{e['allowed_source']}; forced equal {e['forced']['equal']}; source equal {e['source']['equal']}; "
                  f"sides equal {e['sides']['equal']}" + (f"; {e['note']}" if e.get("note") else "") + "\n")
            for f in imp["flags"]:
                w(f"    import flag: {f}\n")
        c10 = r["cc10"]
        w(f"  CC-10 part: {c10['status']}" + (f": {'; '.join(c10['reasons'])}" if c10["reasons"] else "") + "\n")
    nr = [c for c in rep["cells"] if not c.get("run")]
    if nr:
        w("\nNot in the run set:\n")
        for c in nr:
            w(f"  {c['id']:9s} conf {c['conf']:.2f}  {c['status']:5s}  {c.get('why', '')}\n")
    w("\nConstruction checks (never hits; pass or fail, in or out by the line, no margins):\n")
    for c in rep["construction"]:
        w(f"  {c['id']:6s} {c['status']}" + (f": {'; '.join(c['reasons'])}" if c["reasons"] else "") + "\n")
        for ne in c.get("not_evaluated") or []:
            w(f"         not evaluated: {ne}\n")
        for fl in c.get("flags") or []:
            w(f"         flag: {fl}\n")
        if c["id"] == "CC-7" and isinstance(c.get("detail"), dict) and c["detail"].get("witness"):
            wt = c["detail"]["witness"]
            w(f"         its 50 Hz narrow 10-08 witness {os.path.basename(wt['file'])}: "
              f"{wt['status'] or 'no import entry'}\n")
    w("  a failure is a defect (section 2 item 10): the stage stops until the owner is asked; affected cells go to "
      "--defects\n")
    w("\nTally (section 2 item 11; void cells listed once per stage; PD-13 apart, as section 8 counts it, and inside "
      "the whole-study total):\n")
    for k, t in rep["tally"].items():
        if k == "not_in_run_set":
            w(f"  {k:40s} " + (", ".join(f"{cid} void ({why})" for cid, why in t["void"]) or "none") + "\n")
            continue
        w(f"  {k:40s} {fmt_tally(t)}\n")
        if k in ("DD", "DA", "DB", "DC"):
            for cid, why in t["void"]:
                w(f"  {'':40s} void {cid}: {why}\n")
    for f in rep["prior_flags"]:
        w(f"  prior-stage flag: {f}\n")
    if rep["inputs"]["missing"] or rep["inputs"]["notes"]:
        w("\nInputs missing or noted:\n")
        for m in rep["inputs"]["missing"]:
            w(f"  missing: {m}\n")
        for m in rep["inputs"]["notes"]:
            w(f"  note: {m}\n")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--cells", default=os.path.join(HERE, "cells-DD.json"))
    ap.add_argument("--run", action="append", default=[], metavar="NAME=FOLDER")
    ap.add_argument("--verify-json", nargs="+", default=[])
    ap.add_argument("--step0", nargs="+", default=[])
    ap.add_argument("--da-score", default=None)
    ap.add_argument("--db-score", default=None)
    ap.add_argument("--dc-score", default=None)
    ap.add_argument("--defects", default=None)
    ap.add_argument("--stage-not-run", nargs="+", default=[], metavar="NAME")
    ap.add_argument("--json-out", default=None)
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--self-test-record",
                    default="D:/worldparts-data/labeller/runs/doconly-smoke-20261015-c/records.jsonl")
    ap.add_argument("--self-test-leak-record",
                    default="D:/worldparts-data/labeller/runs/dev-20261008-review/records.jsonl")
    a = ap.parse_args(argv)
    with open(a.cells, encoding="utf-8") as fh:
        cells = json.load(fh)
    if a.self_test:
        return self_test(cells, a.self_test_record, a.self_test_leak_record)
    rep = score(cells, DC.parse_runs(a.run, cells), a.verify_json, a.step0, a.da_score, a.db_score, a.dc_score,
                a.defects, a.stage_not_run)
    print_report(rep)
    if a.json_out:
        with open(a.json_out, "w", encoding="utf-8", newline="\n") as fh:
            json.dump(rep, fh, indent=1, default=DC._default)
    return 0


# ------------------------------------------------------------------------------------------------------ self-test
M3 = ("power_0.10", "ln3", "ln10")


def _locator_path(spec):
    p = _norm(spec["draw_path"])
    return p if p.endswith(".pkl") else p + "/task.pkl"


def _synth(base, spec):
    """A DD-shaped record from the smoke record's structure (DC's _synth: the run's draw id, frozen overrides, budget
    line, no --stage1-also, no bands, every class absorbed), with the draw's locator, pickle hash and bundle, and a leak
    block with no leak."""
    rec = DC._synth(base, spec)
    rec["draw"]["locator"] = dict(kind="pickle", path=_locator_path(spec), sha256=spec["task_sha256"])
    rec["draw"]["task_sha256"] = spec["task_sha256"]
    rec["draw"]["bundle_sha256"] = dict(spec["bundle_sha256_10_08"])
    s = rec["settings"]["documented"]
    s.pop("band", None)  # a run without --band records no band key
    s["class_V_int"] = dict(s["readings"]["main"]["cls"])
    s["leak"] = dict(changed=[], leak_lines=[], bundle_differs_from_documented={}, leak_present=False, files=[])
    for k in ("class_leak_within_1e9", "class_unverified", "void_reason", "reason"):
        s.pop(k, None)
    s["budget"] = dict(cpu_s=1.0, exhausted=False, stopped=None)
    return rec


def _set_cls(rec, key, vals):
    s = rec["settings"]["documented"]
    s[key] = dict(zip(M3, vals)) if not isinstance(vals, dict) else dict(vals)


VF_FIELDS = {"RESERVOIRS.SRC.0": "4.30", "VALVES.V1.4": "66.37"}


def _vfull(survivors=(), checks=None):
    return dict(bundle_fields=dict(VF_FIELDS),
                checks=checks if checks is not None else [
                    dict(hyp="H02 throttled_valve@V1", kl=0.01, equal=False, gap={"VALVES.V1.4": -1.2},
                         kind="robust", member=True, source="as found"),
                    dict(hyp="H02 throttled_valve@V1", kl=0.02, power=0.1, equal_bytes=False, equal_within_1e9=False,
                         gap={"RESERVOIRS.SRC.0": 0.0, "VALVES.V1.4": -0.4}, kind="robust", wanted_kind="robust",
                         disjoint=True, member=True, member_failed=[], delta={}, cpu_s=1.0,
                         source="constrained search")],
                candidates=[dict(hyp="H02 throttled_valve@V1", kl=0.02, stage=1, kind="robust")],
                survivors=list(survivors))


def _rescued(rec):
    """D3-H1's predicted outcome: main NI at every margin on V_int, the leak present, V_full with no survivor, so the
    record's class is rescued_by_leak at every margin."""
    DC._ni(rec, "main")
    s = rec["settings"]["documented"]
    s["class_V_int"] = {m: NI for m in M3}
    s["leak"] = dict(changed=[dict(probe="hidden pipe1.r x1.05", file="plant.inp", lines=["x"])], leak_lines=[],
                     bundle_differs_from_documented={}, leak_present=True, files=["plant.inp"], V_full=_vfull())
    s["class"] = {m: RESCUED for m in M3}
    s["class_leak_within_1e9"] = {m: RESCUED for m in M3}


def self_test(cells, smoke, leak_record):
    base, src = DC._base(smoke)
    checks = []

    def check(name, cond, info=""):
        checks.append((name, bool(cond)))
        print(f"  {'PASS' if cond else 'FAIL'}  {name}" + (f"  [{str(info)[:1500]}]" if (info and not cond) else ""))

    def st(rep):
        return {r["id"]: r["status"] for r in rep["cells"]}

    def cat(rep, cid):
        return next(r.get("category") for r in rep["cells"] if r["id"] == cid)

    def cell(rep, cid):
        return next(r for r in rep["cells"] if r["id"] == cid)

    def ccs(rep):
        return {c["id"]: c["status"] for c in rep["construction"]}

    def text(rep):
        b = []

        class W:
            def write(self, s):
                b.append(s)
        print_report(rep, W())
        return "".join(b)

    print(f"self-test: synthetic records built from the {src}")
    neg = cells["design_4_4"]["frozen_text"]

    with tempfile.TemporaryDirectory(prefix="doconly-dd-selftest-") as tmp:
        # the import sources: synthetic certificates in a folder named as the 10-08 run folder, and a step-0 file
        tc = copy.deepcopy(cells)
        R = tc["runs"]
        rdir = os.path.join(tmp, "runs")
        files = {}
        for nm in RUN_ORDER:
            imp = R[nm]["imports"]
            names = [os.path.basename(p) for p in (imp.get("expected_alternative") or {}).get("expected")
                     or imp["expected"]]
            sub = os.path.join(rdir, "dev-20261008-review", "certs", R[nm]["draw_id"].replace("/", "_"))
            os.makedirs(sub, exist_ok=True)
            for fn in names:
                p = os.path.join(sub, fn)
                with open(p, "w", encoding="utf-8", newline="\n") as fh:
                    json.dump(DC._cert(roles=["best-disjoint"], backs=list(M3)), fh)
                files[(nm, fn)] = (_norm(p), sha256_file(p))
            imp["expected"] = [files[(nm, os.path.basename(p))][0] for p in imp["expected"]]
            if imp.get("expected_alternative"):
                imp["expected_alternative"]["expected"] = [files[(nm, os.path.basename(p))][0]
                                                           for p in imp["expected_alternative"]["expected"]]
        wit_name = os.path.basename(cells["construction_checks"]["CC-7"]["witness"])
        tc["construction_checks"]["CC-7"]["witness"] = files[("d3", wit_name)][0]
        trd = os.path.join(rdir, "doconly-20261015-da-step0-0bc", "certs", R["d3"]["draw_id"].replace("/", "_"))
        os.makedirs(trd, exist_ok=True)
        ptr = os.path.join(trd, "trade-abc-band0.05-wide-best-disjoint-h17-s3.json")
        with open(ptr, "w", encoding="utf-8", newline="\n") as fh:
            json.dump(DC._cert(source="trade"), fh)
        files[("d3", "trade")] = (_norm(ptr), sha256_file(ptr))
        s0 = os.path.join(tmp, "step0")
        os.makedirs(s0, exist_ok=True)
        with open(os.path.join(s0, "recheck.jsonl"), "w", encoding="utf-8", newline="\n") as fh:
            for (nm, fn), (p, _sha) in files.items():
                if fn == "trade":
                    continue
                at005 = not (nm == "d3" and fn.startswith("wide-"))
                fh.write(json.dumps(dict(cert=p, draw_id=R[nm]["draw_id"], membership={
                    "0.5": dict(member=True), "0.05": dict(member=at005)})) + "\n")
        d3_members = [files[("d3", os.path.basename(p))] for p in cells["runs"]["d3"]["imports"]["expected"]]
        d3_wide = [v for (nm, fn), v in files.items() if nm == "d3" and fn.startswith("wide-")]
        h1_all = [v for (nm, fn), v in files.items() if nm == "d3h1"]

        def set_imports(rec, entries, given=None):
            rec["settings"]["documented"]["documented"]["imports"] = entries
            rec["documented"]["import_certs"] = given if given is not None else [e["file"] for e in entries]

        def ent(fs, status="imported", reason=None):
            p, sha = fs
            e = dict(file=p, sha256=sha, status=status, setting="narrow", roles=["best-disjoint"])
            if status == "imported":
                e.update(hid="I" + sha[:4], kl=1e-3, forced=False, source="", member=True)
            else:
                e["reason"] = reason
            return e

        def good():
            """Every cell a hit: D3 primary NI at power 0.10 with an interior label (label_dependence recorded), main
            NI x3, its witness and the other step-0 member imported; D3-H1 rescued_by_leak at every margin, its six
            certificates imported."""
            d3 = _synth(base, R["d3"])
            DC._ni(d3, "main")
            d3["settings"]["documented"]["class_V_int"] = {m: NI for m in M3}
            d3["settings"]["documented"]["class"] = {m: NI for m in M3}
            DC._ni(d3, "primary", ["power_0.10"])
            DC._lab(d3, "primary", "power_0.10", "interior", "an interior world within the margin")
            d3["settings"]["documented"]["documented"]["label_dependence"] = {
                "primary/power_0.10:hi": dict(n_worlds=1, slip_dependent=False, iso_reading_dependent=False,
                                              fails_claim_2b=False)}
            set_imports(d3, [ent(f) for f in d3_members])
            h1 = _synth(base, R["d3h1"])
            _rescued(h1)
            set_imports(h1, [ent(f) for f in h1_all])
            for r in (d3, h1):
                r["settings"]["documented"]["certificates"] = "ALL"
            return d3, h1

        cert_int = DC._cert(roles=["interior-hi"], backs=[], backs_labels=["primary/power_0.10:hi"])
        cert_bd = DC._cert(roles=["best-disjoint", "w-hat"], backs=list(M3))

        def add_slot(spec):
            return (lambda a: a + ["--slot", spec["slot"]]) if spec.get("slot") else None

        def write(folder, rec, spec, certs=None, verify=None, patch=None, **kw):
            sp = add_slot(spec)
            pt = (lambda a: patch(sp(a) if sp else a)) if patch else sp
            return DC._write_run(tmp, folder, rec, spec, certs=certs, verify={} if verify is None else verify,
                                 argv_patch=pt, **kw)

        def run2(name, d3, h1, c3=None, ch=None, v3=None, vh=None, **kw):
            p3, f3 = write(f"{name}-d3", d3, R["d3"], certs=c3 or {"documented-interior-hi.json": cert_int,
                                                                     "documented-best-disjoint.json": cert_bd},
                           verify=v3)
            ph, fh_ = write(f"{name}-h1", h1, R["d3h1"], certs=ch or {"documented-best-disjoint.json": cert_bd},
                            verify=vh)
            kw.setdefault("step0", [s0])
            return score(tc, dict(d3=p3, d3h1=ph), [f3, fh_], **kw)

        # 0. format: the smoke structure with only the id and overrides set, for each run; not a score
        for nm in RUN_ORDER:
            fmt = copy.deepcopy(base)
            fmt.setdefault("draw", {})["id"] = R[nm]["draw_id"]
            for blk in (fmt.setdefault("documented", {}),
                        fmt.setdefault("settings", {}).setdefault("documented", {}).setdefault("documented", {})):
                blk["overrides"] = dict(R[nm]["overrides"])
            p, v = write(f"format-{nm}", fmt, R[nm])
            try:
                rep = score(tc, {nm: p}, [v])
                ok = all(r["status"] in ("hit", "miss", "void") for r in rep["cells"])
                check(f"format ({nm}): the smoke structure scores end to end", ok, st(rep))
                print(f"        format test {nm} (not a score): "
                      f"{ {k: v for k, v in st(rep).items() if cell(rep, k)['run'] == nm} }; "
                      f"setup defects {len(rep['runs'][nm]['setup_defects'])}")
            except Exception as e:  # noqa: BLE001
                check(f"format ({nm}): the smoke structure scores end to end", False, f"{type(e).__name__}: {e}")
        # 0b. format: the V_full block of a real record (10-08 D3-H1 line, narrow) read by leak_facts; not a score
        real = None
        if leak_record and os.path.exists(leak_record):
            for _n, r in read_jsonl_strict(leak_record)[0]:
                if get(r, ["draw", "id"]) == R["d3h1"]["draw_id"]:
                    real = get(r, ["settings", "narrow", "leak"])
        if isinstance(real, dict):
            d3, h1 = good()
            h1["settings"]["documented"]["leak"] = copy.deepcopy(real)
            rep = run2("format-vfull", d3, h1)
            lf = rep["runs"]["d3h1"]["leak"]
            n_real = len((real.get("V_full") or {}).get("checks") or [])
            check("format (V_full block of the 10-08 D3-H1 record): read end to end, every check row listed",
                  lf["recorded"] and lf["v_full_ran"] == isinstance(real.get("V_full"), dict)
                  and (lf.get("v_full") or {}).get("n_checks", 0) == n_real and "V_full check" in text(rep),
                  lf)
            print(f"        format test V_full (not a score): {n_real} check rows read")
        else:
            print(f"        V_full format test skipped: no {R['d3h1']['draw_id']} line with a leak block in "
                  f"{leak_record}")

        # 1. every cell a hit; CC-7 and CC-10 pass; PD-13 void (not in the run set)
        d3, h1 = good()
        rep = run2("allhit", d3, h1)
        S = st(rep)
        check("hit: PD-11 (primary NI at power 0.10, label interior)", S["PD-11"] == "hit", cell(rep, "PD-11"))
        check("hit: PD-12 (the record's class rescued_by_leak at all three margins)", S["PD-12"] == "hit",
              cell(rep, "PD-12"))
        check("PD-13 void: not in the run set", S["PD-13"] == "void" and cat(rep, "PD-13") == "not in the run set",
              cell(rep, "PD-13"))
        check("CC-7 and CC-10 pass", ccs(rep) == {"CC-7": "pass", "CC-10": "pass"}, rep["construction"])
        check("no setup defect or flag on clean synthetic runs",
              all(not r["setup_defects"] and not r["setup_flags"] for r in rep["runs"].values()),
              {k: (r["setup_defects"], r["setup_flags"]) for k, r in rep["runs"].items()})
        check("no import flag on clean synthetic runs; D3 matches the expected list",
              all(not r["item17_imports"]["flags"] for r in rep["runs"].values())
              and rep["runs"]["d3"]["item17_imports"]["matches"] == "expected",
              {k: r["item17_imports"]["flags"] for k, r in rep["runs"].items()})
        check("no leak-step flag: the record's classes follow from leak_classes",
              all(not r["leak_flags"] for r in rep["runs"].values()),
              {k: r["leak_flags"] for k, r in rep["runs"].items()})
        t = text(rep)
        check("report: PD-11's backer and label_dependence printed; CC-7's witness imported; V_full lines",
              "backer: " in t and "separate verify passed" in t and "label_dependence (checklist item 20" in t
              and f"{wit_name}: imported" in t and "V_full check H02" in t and "survivors 0" in t, t[:3000])
        check("D3's outcome when PD-11 is interior: the label as a fact, the claim rule's conditions one line each "
              "(not 'a second answer found', not the design's negative words)",
              rep["d3_outcome"]["statement"] == D3_POSITIVE and "second answer found" not in t and neg not in t
              and "claim-rule condition (a fact; the claim rule is not applied to D3): the claim's 2B line "
                  "(addendum 5): fails_claim_2b False" in t
              and "iso_reading_dependent False" in t and "slip: slip_dependent False" in t, (rep["d3_outcome"], t))
        check("tally DD: 2/2 hits; without PD-11/PD-12 nothing scored; PD-13 apart, void",
              rep["tally"]["DD"]["hits"] == 2 and rep["tally"]["DD"]["scored"] == 2
              and rep["tally"]["DD_without_PD11_PD12"]["scored"] == 0
              and [x[0] for x in rep["tally"]["not_in_run_set"]["void"]] == ["PD-13"]
              and "Brier n/a" in t, (rep["tally"], t[-1500:]))
        check("report: no closeness words and no KL printed (addendum 5's rule for lines)",
              not re.search(r"close to|knife|distance to|margin to the line|near the line|\bKL\b", t, re.I), t[:800])
        check("CC-7 reads main's class; the record's class equals it here (no flag)",
              not rep["construction"][0]["flags"], rep["construction"][0])

        # 2. PD-11 misses, and D3's outcome in the design's words
        d3, h1 = good()
        DC._lab(d3, "primary", "power_0.10", "threshold_tie", "the twin lies within the margin")
        rep = run2("miss-tie", d3, h1)
        check("miss: PD-11 another label (threshold_tie); D3's outcome in design 4.4's words",
              st(rep)["PD-11"] == "miss" and rep["d3_outcome"]["statement"] == neg
              and f"D3's outcome (design section 4.4): {neg}" in text(rep), (cell(rep, "PD-11"), rep["d3_outcome"]))
        d3, h1 = good()
        d3["settings"]["documented"]["readings"]["primary"]["cls"]["power_0.10"] = "misfit_answer_preserving"
        del d3["settings"]["documented"]["labels"]["primary/power_0.10:hi"]
        rep = run2("miss-mp", d3, h1)
        check("miss (item 3 departure): PD-11 primary's class MP, no label; the design's negative words",
              st(rep)["PD-11"] == "miss" and rep["d3_outcome"]["statement"] == neg, cell(rep, "PD-11"))
        d3, h1 = good()
        d3["settings"]["documented"]["readings"]["primary"]["cls"]["power_0.10"] = NIT
        rep = run2("miss-nit", d3, h1)
        check("miss: PD-11 primary's class NI(tol) gives no hi label", st(rep)["PD-11"] == "miss", cell(rep, "PD-11"))
        d3, h1 = good()
        DC._lab(d3, "primary", "power_0.10", "undecided", "twin_not_member")
        rep = run2("miss-undec", d3, h1)
        check("miss: PD-11 undecided for another reason counts as not interior", st(rep)["PD-11"] == "miss",
              cell(rep, "PD-11"))
        d3, h1 = good()
        d3["settings"]["documented"]["documented"]["label_dependence"]["primary/power_0.10:hi"] = dict(
            n_worlds=1, slip_dependent=True, iso_reading_dependent=True, fails_claim_2b=True)
        rep = run2("outcome-claimdep", d3, h1)
        t = text(rep)
        check("D3's outcome, interior but every claim-rule condition out: the label stated as a fact, the conditions "
              "one line each beside it; PD-11 still a hit (item 5: scored as recorded)",
              st(rep)["PD-11"] == "hit" and rep["d3_outcome"]["statement"] == D3_POSITIVE
              and "second answer found" not in t and "fails_claim_2b True" in t
              and "the 2B reading: iso_reading_dependent True" in t and "slip: slip_dependent True" in t,
              (rep["d3_outcome"], t[:3000]))
        d3, h1 = good()
        DC._ni(d3, "primary")
        DC._lab(d3, "primary", "power_0.10", "threshold_tie", "the twin lies within the margin")
        DC._lab(d3, "primary", "ln3", "interior", "an interior world within the margin")
        DC._lab(d3, "primary", "ln10", "interior", "an interior world within the margin")
        rep = run2("outcome-beside", d3, h1)
        t = text(rep)
        check("D3's outcome, not interior at power 0.10 but interior at ln 3 and ln 10: the design's words verbatim, "
              "the reading named and the interior labels at ln 3 and ln 10 on the same line",
              st(rep)["PD-11"] == "miss" and rep["d3_outcome"]["statement"] == neg
              and rep["d3_outcome"]["interior_beside"] == ["ln3", "ln10"]
              and f"D3's outcome (design section 4.4): {neg} (read at {D3_READING}); beside it, primary at hi is "
                  "interior at ln3, ln10 [" in t, (rep["d3_outcome"], t[:3000]))
        d3, h1 = good()
        DC._lab(d3, "primary", "power_0.10", "threshold_tie", "the twin lies within the margin")
        rep = run2("outcome-neg-plain", d3, h1)
        t = text(rep)
        check("D3's outcome, not interior anywhere: no 'beside it' clause, no claim-rule lines",
              rep["d3_outcome"]["interior_beside"] == [] and "beside it, primary at hi" not in t
              and "claim-rule condition" not in t, (rep["d3_outcome"], t[:3000]))

        # 3. PD-11 voids
        d3, h1 = good()
        DC._lab(d3, "primary", "power_0.10", "undecided", "budget")
        rep = run2("void-budget", d3, h1)
        check("void (budget): PD-11 undecided for the budget; the outcome still in the design's words, the budget "
              "named",
              st(rep)["PD-11"] == "void" and cat(rep, "PD-11") == "budget"
              and rep["d3_outcome"]["statement"] == neg and "budget" in rep["d3_outcome"]["why"],
              (cell(rep, "PD-11"), rep["d3_outcome"]))
        d3, h1 = good()
        d3["settings"]["documented"]["labels"]["primary/power_0.10:hi"] = "void"
        d3["settings"]["documented"]["threshold"]["readings"]["primary"]["labels"]["power_0.10:hi"] = dict(
            label="void", reason="r", unverified="interior")
        rep = run2("void-defect", d3, h1)
        check("void (defect): PD-11 a void label; D3's outcome not reported",
              st(rep)["PD-11"] == "void" and cat(rep, "PD-11") == "defect" and rep["d3_outcome"]["statement"] is None,
              (cell(rep, "PD-11"), rep["d3_outcome"]))
        d3, h1 = good()
        del d3["settings"]["documented"]["readings"]["primary"]["cls"]["power_0.10"]
        rep = run2("void-nc", d3, h1)
        check("void (not computed): PD-11 primary's class missing", st(rep)["PD-11"] == "void"
              and cat(rep, "PD-11") == "not computed" and rep["d3_outcome"]["statement"] is None, cell(rep, "PD-11"))
        d3, h1 = good()
        d3["settings"]["documented"]["labels"]["primary/power_0.10:hi"] = "undecided"
        d3["settings"]["documented"]["threshold"]["readings"]["primary"]["labels"]["power_0.10:hi"].pop("reason")
        rep = run2("void-noreason", d3, h1)
        check("void (not computed): PD-11 undecided with no recorded reason", st(rep)["PD-11"] == "void"
              and cat(rep, "PD-11") == "not computed", cell(rep, "PD-11"))
        d3, h1 = good()
        dfp = os.path.join(tmp, "defects.csv")
        with open(dfp, "w", encoding="utf-8") as fh:
            fh.write("cell, item, note\nPD-11, 1, synthetic defect for the self-test\n")
        rep = run2("void-checklist", d3, h1, defects=dfp)
        check("void (defect from --defects): PD-11, the underlying hit kept; D3's outcome not reported",
              st(rep)["PD-11"] == "void" and cat(rep, "PD-11") == "defect"
              and cell(rep, "PD-11")["underlying"]["status"] == "hit" and rep["d3_outcome"]["statement"] is None,
              (cell(rep, "PD-11"), rep["d3_outcome"]))

        # 4. PD-12 misses
        d3, h1 = good()
        h1["settings"]["documented"]["leak"]["V_full"] = _vfull(survivors=[dict(
            hyp="H02 throttled_valve@V1", kl=0.02, kind="robust", source="constrained search")])
        h1["settings"]["documented"]["class"] = {m: NI for m in M3}
        h1["settings"]["documented"]["class_leak_within_1e9"] = {m: NI for m in M3}
        rep = run2("miss-ni", d3, h1)
        check("miss: PD-12 a robust witness survives V_full (class NI at every margin); no leak-step flag",
              st(rep)["PD-12"] == "miss" and not rep["runs"]["d3h1"]["leak_flags"], (cell(rep, "PD-12"),
                                                                                     rep["runs"]["d3h1"]["leak_flags"]))
        d3, h1 = good()
        h1["settings"]["documented"]["leak"]["V_full"] = _vfull(survivors=[dict(
            hyp="H04 x", kl=1.5, kind="tol_dependent", source="as found")])
        h1["settings"]["documented"]["class"] = {"power_0.10": RESCUED, "ln3": RESCUED, "ln10": NIT}
        rep = run2("miss-nit", d3, h1)
        check("miss: PD-12 NI(tol) at ln10 only (a tol-dependent survivor within ln10); leak_classes agrees",
              st(rep)["PD-12"] == "miss" and "ln10" in cell(rep, "PD-12")["note"]
              and not rep["runs"]["d3h1"]["leak_flags"], (cell(rep, "PD-12"), rep["runs"]["d3h1"]["leak_flags"]))
        d3, h1 = good()
        h1["settings"]["documented"]["leak"] = dict(changed=[], leak_lines=[], bundle_differs_from_documented={},
                                                    leak_present=False, files=[])
        h1["settings"]["documented"]["class"] = {m: NI for m in M3}
        h1["settings"]["documented"].pop("class_leak_within_1e9")
        rep = run2("miss-noleak", d3, h1)
        check("miss: PD-12 no leak (leak_present false), the class stays NI; the report says the leak step did not "
              "run", st(rep)["PD-12"] == "miss" and "no leak step: leak_present is false" in text(rep)
              and not rep["runs"]["d3h1"]["leak_flags"], (cell(rep, "PD-12"), rep["runs"]["d3h1"]))
        d3, h1 = good()
        for k in ("class", "class_V_int"):
            h1["settings"]["documented"][k] = {m: "absorbed" for m in M3}
        h1["settings"]["documented"]["readings"]["main"]["cls"] = {m: "absorbed" for m in M3}
        h1["settings"]["documented"]["leak"]["leak_without_invalidity"] = True
        h1["settings"]["documented"]["leak"].pop("V_full")
        rep = run2("miss-ab", d3, h1)
        check("miss: PD-12 main absorbed on V_int (leak without invalidity)", st(rep)["PD-12"] == "miss"
              and not rep["runs"]["d3h1"]["leak_flags"], (cell(rep, "PD-12"), rep["runs"]["d3h1"]["leak_flags"]))
        d3, h1 = good()
        h1["settings"]["documented"]["class"] = {"power_0.10": RESCUED, "ln3": "void", "ln10": NI}
        h1["settings"]["documented"]["class_unverified"] = {"power_0.10": RESCUED, "ln3": RESCUED, "ln10": NI}
        rep = run2("miss-mixed", d3, h1)
        check("miss: PD-12 another class at one margin beside a void one (the conjunction is false)",
              st(rep)["PD-12"] == "miss", cell(rep, "PD-12"))

        # 5. PD-12 voids
        d3, h1 = good()
        h1["settings"]["documented"]["class"]["ln3"] = "void"
        h1["settings"]["documented"]["class_unverified"] = {m: RESCUED for m in M3}
        h1["settings"]["documented"]["void"] = ["x.json"]
        rep = run2("void-h1", d3, h1)
        check("void (defect): PD-12 a void margin, the others rescued_by_leak", st(rep)["PD-12"] == "void"
              and cat(rep, "PD-12") == "defect" and not rep["runs"]["d3h1"]["leak_flags"],
              (cell(rep, "PD-12"), rep["runs"]["d3h1"]["leak_flags"]))
        d3, h1 = good()
        del h1["settings"]["documented"]["class"]["ln10"]
        rep = run2("void-h1-nc", d3, h1)
        check("void (not computed): PD-12 a margin missing from the record's class", st(rep)["PD-12"] == "void"
              and cat(rep, "PD-12") == "not computed", cell(rep, "PD-12"))
        d3, h1 = good()
        h1["settings"]["documented"]["class"] = {m: "out_of_scope" for m in M3}
        h1["settings"]["documented"]["reason"] = "synthetic out of scope"
        rep = run2("void-h1-oos", d3, h1)
        check("void (not computed): PD-12 out_of_scope (the run gives no class)", st(rep)["PD-12"] == "void"
              and cat(rep, "PD-12") == "not computed" and "out_of_scope" in cell(rep, "PD-12")["why"],
              cell(rep, "PD-12"))
        d3, h1 = good()
        h1["settings"]["documented"]["class"]["ln3"] = "void"
        del h1["settings"]["documented"]["class"]["ln10"]
        rep = run2("void-h1-both", d3, h1)
        check("void: PD-12 defect before not computed when both apply", cat(rep, "PD-12") == "defect",
              cell(rep, "PD-12"))
        d3, h1 = good()
        h1["settings"]["documented"]["budget"] = dict(cpu_s=1800.0, exhausted=True, stopped="budget")
        rep = run2("h1-budget", d3, h1)
        check("PD-12 has no budget void (a class cell reads no label): an exhausted budget is a fact",
              st(rep)["PD-12"] == "hit" and "exhausted True" in text(rep), cell(rep, "PD-12"))

        # 6. PD-12 leak-step consistency flags (checklist item 6) and backers
        d3, h1 = good()
        h1["settings"]["documented"]["leak"]["V_full"] = _vfull(survivors=[dict(
            hyp="H02 throttled_valve@V1", kl=0.01, kind="robust", source="as found")])
        rep = run2("flag-recompute", d3, h1)
        check("flag: rescued_by_leak recorded although a robust survivor lies within every margin; the cell still "
              "scored as recorded", st(rep)["PD-12"] == "hit"
              and sum("leak_classes gives" in f for f in rep["runs"]["d3h1"]["leak_flags"]) == 3,
              rep["runs"]["d3h1"]["leak_flags"])
        d3, h1 = good()
        h1["settings"]["documented"]["leak"].pop("V_full")
        rep = run2("flag-novfull", d3, h1)
        check("flag: rescued_by_leak with no V_full block (cannot be recomputed)", st(rep)["PD-12"] == "hit"
              and any("cannot be recomputed" in f for f in rep["runs"]["d3h1"]["leak_flags"]),
              rep["runs"]["d3h1"]["leak_flags"])
        d3, h1 = good()
        h1["settings"]["documented"]["leak"]["error"] = "synthetic probe error"
        rep = run2("flag-probe", d3, h1)
        check("flag: a leak probe error is named", any("probe failed" in f for f in rep["runs"]["d3h1"]["leak_flags"]),
              rep["runs"]["d3h1"]["leak_flags"])
        d3, h1 = good()
        s = h1["settings"]["documented"]
        s["leak"] = dict(error="synthetic render failure", leak_present=False)
        s["class"] = {m: NI for m in M3}
        s.pop("class_leak_within_1e9")
        rep = run2("void-probe", d3, h1)
        c12 = cell(rep, "PD-12")
        t = text(rep)
        check("void (not computed): the leak probe failed outright and V_int is NI at every margin, so the class after "
              "the leak step was not computed; the flag is on the cell and the run; the recomputation agrees",
              st(rep)["PD-12"] == "void" and cat(rep, "PD-12") == "not computed"
              and "the leak probe failed (synthetic render failure)" in c12["why"]
              and any("void, not computed" in f for f in c12["flags"])
              and any("probe failed" in f for f in rep["runs"]["d3h1"]["leak_flags"])
              and not any("leak_classes gives" in f for f in rep["runs"]["d3h1"]["leak_flags"])
              and "leak-step flag(s) above that name a failure bear on this cell" in t,
              (c12, rep["runs"]["d3h1"]["leak_flags"]))
        d3, h1 = good()
        s = h1["settings"]["documented"]
        s["leak"] = dict(error="synthetic render failure", leak_present=False)
        s["class_V_int"] = {"power_0.10": "absorbed", "ln3": NI, "ln10": NI}
        s["readings"]["main"]["cls"] = dict(s["class_V_int"])
        s["class"] = dict(s["class_V_int"])
        s.pop("class_leak_within_1e9")
        rep = run2("miss-probe-ab", d3, h1)
        check("miss: the leak probe failed but V_int is absorbed at power 0.10 (a class the leak step never changes): "
              "the conjunction is false",
              st(rep)["PD-12"] == "miss" and "power_0.10" in cell(rep, "PD-12")["note"]
              and "ln3: not computed" in cell(rep, "PD-12")["note"], cell(rep, "PD-12"))
        d3, h1 = good()
        h1["settings"]["documented"]["leak"]["V_full"] = _vfull(checks=[
            dict(hyp="H02 throttled_valve@V1", kl=0.01, equal=False, gap={"VALVES.V1.4": -1.2}, kind="robust",
                 member=True, source="as found"),
            dict(hyp="throttled_valve", error="synthetic least_squares failure")])
        rep = run2("flag-vfull-error", d3, h1)
        c12 = cell(rep, "PD-12")
        check("flag: a V_full refit that failed (kept as {hyp, error}, skipped): on the run and on PD-12, which is "
              "still scored as recorded (a hit)",
              st(rep)["PD-12"] == "hit"
              and any("throttled_valve: the V_full refit failed" in f and "untested" in f and "--defects" in f
                      for f in c12["flags"])
              and any("the V_full refit failed" in f for f in rep["runs"]["d3h1"]["leak_flags"])
              and "V_full check throttled_valve: error synthetic least_squares failure" in text(rep),
              (c12["flags"], rep["runs"]["d3h1"]["leak_flags"]))
        d3, h1 = good()
        h1["settings"]["documented"]["leak"].update(
            changed=[dict(probe="hidden pipe1.r x1.05", error="synthetic simulation failure")], files=[])
        rep = run2("flag-probe-only-errors", d3, h1)
        c12 = cell(rep, "PD-12")
        check("flag: a single probe that raised, and leak_present resting only on failed probes (no file moved, no "
              "masked field differs): on the run and on PD-12",
              st(rep)["PD-12"] == "hit"
              and any("leak probe 'hidden pipe1.r x1.05' failed" in f for f in c12["flags"])
              and any("rests only on failed probes" in f for f in c12["flags"])
              and "no file moved by the probes; probes that failed ['hidden pipe1.r x1.05']" in text(rep),
              (c12["flags"], text(rep)[:2500]))
        d3, h1 = good()
        h1["settings"]["documented"]["leak"]["changed"].append(dict(probe="F1 x1.05", error="synthetic failure"))
        rep = run2("flag-probe-error-moved", d3, h1)
        c12 = cell(rep, "PD-12")
        check("flag: a probe that raised beside one that moved a file: the probe flagged, leak_present not said to "
              "rest on failures",
              any("leak probe 'F1 x1.05' failed" in f for f in c12["flags"])
              and not any("rests only on failed probes" in f for f in c12["flags"]), c12["flags"])
        d3, h1 = good()
        h1["settings"]["documented"]["leak"]["V_full"] = _vfull(checks=[
            dict(hyp="H02 throttled_valve@V1", kl=0.01, equal=False, gap={"VALVES.V1.4": 0.0}, kind="robust",
                 member=True, source="as found"),
            dict(hyp="H02 throttled_valve@V1", kl=0.02, power=0.1, equal_bytes=False, equal_within_1e9=True,
                 gap={"RESERVOIRS.SRC.0": 0.0, "VALVES.V1.4": 0.0}, kind="robust", wanted_kind="robust",
                 disjoint=True, member=True, member_failed=[], delta={}, cpu_s=1.0, source="constrained search")])
        rep = run2("vfull-fields", d3, h1)
        rows = rep["runs"]["d3h1"]["leak"]["v_full"]["checks"]
        t = text(rep)
        check("V_full rows: an 'as found' row names every gap field (its bytes differ, whatever the float gap); a "
              "refit row with no non-zero gap says no field is named",
              rows[0]["fields_differing"] == ["VALVES.V1.4"] and rows[1]["fields_differing"] == []
              and "(as found): kind robust, member True, leaked fields byte-equal False, fields differing "
                  "['VALVES.V1.4']" in t
              and "no field with a non-zero gap named (the bytes differ in formatting or in a non-numeric field)" in t,
              (rows, t[:3000]))
        d3, h1 = good()
        h1["settings"]["documented"]["leak"]["V_full"] = _vfull(checks=[
            dict(hyp="H02 throttled_valve@V1", kl=0.01, equal=False, gap={}, kind="robust", member=True,
                 source="as found")])
        rep = run2("vfull-missing-field", d3, h1)
        check("V_full rows: an 'as found' row not byte-equal with an empty gap says a leaked field is missing",
              "no field named (a leaked field is missing from the witness's fields)" in text(rep), text(rep)[:3000])
        d3, h1 = good()
        h1["settings"]["documented"]["readings"]["main"]["cls"]["ln3"] = "absorbed"
        rep = run2("flag-mainvint", d3, h1)
        check("flag: readings.main.cls and class_V_int differ", any("class_V_int differ" in f
                                                                    for f in rep["runs"]["d3h1"]["leak_flags"]),
              rep["runs"]["d3h1"]["leak_flags"])
        d3, h1 = good()
        h1["settings"]["documented"].pop("leak")
        rep = run2("flag-noleak", d3, h1)
        check("flag: no leak block in the record (the cell scored as recorded)", st(rep)["PD-12"] == "hit"
              and any("no leak block" in f for f in rep["runs"]["d3h1"]["leak_flags"])
              and "leak step: no leak block in the record" in text(rep), rep["runs"]["d3h1"]["leak_flags"])
        d3, h1 = good()
        h1["settings"]["documented"].pop("class_V_int")
        rep = run2("flag-novint", d3, h1)
        check("flag: class_V_int not recorded (the class cannot be recomputed)",
              any("class_V_int is not recorded" in f for f in rep["runs"]["d3h1"]["leak_flags"]),
              rep["runs"]["d3h1"]["leak_flags"])
        d3, h1 = good()
        rep = run2("flag-backer", d3, h1, vh={"documented-best-disjoint.json": False})
        check("flag: PD-12's backing certificate failed the separate verify (CC-10 fails); the cell still a hit",
              st(rep)["PD-12"] == "hit" and ccs(rep)["CC-10"] == "fail"
              and any("failed the separate verify" in f for f in cell(rep, "PD-12")["flags"]), cell(rep, "PD-12"))
        d3, h1 = good()
        rep = run2("flag-nobacker", d3, h1, ch={"documented-w-hat.json": DC._cert(roles=["w-hat"], backs=[])})
        check("flag: no certificate backs a rescued_by_leak margin (checklist item 1)",
              sum("no certificate written by the run backs" in f for f in cell(rep, "PD-12")["flags"]) == 3,
              cell(rep, "PD-12")["flags"])
        roles_ch = {"documented-w-hat.json": DC._cert(roles=["w-hat"], backs=list(M3)),
                    "documented-best-tol-dependent.json": DC._cert(roles=["best-tol-dependent"], backs=list(M3))}
        d3, h1 = good()
        rep = run2("backer-what", d3, h1, ch=roles_ch, vh={"documented-w-hat.json": False})
        c12 = cell(rep, "PD-12")
        check("backers follow void_margins: a failing w-hat that backs every margin is listed as 'also backs', not "
              "flagged as behind rescued_by_leak (CC-10 fails); best-tol-dependent backs it",
              st(rep)["PD-12"] == "hit" and ccs(rep)["CC-10"] == "fail"
              and not any("failed the separate verify" in f for f in c12["flags"])
              and all([os.path.basename(b["cert"]) for b in mg["backers"]] == ["documented-best-tol-dependent.json"]
                      and [os.path.basename(b["cert"]) for b in mg["also_backs"]] == ["documented-w-hat.json"]
                      for mg in c12["margins"])
              and "also backs (its failure would not void this class; CC-10 checks it)" in text(rep),
              (c12["flags"], c12["margins"]))
        d3, h1 = good()
        rep = run2("backer-tol", d3, h1, ch=roles_ch, vh={"documented-best-tol-dependent.json": False})
        check("backers follow void_margins: a failing best-tol-dependent behind rescued_by_leak is flagged",
              sum("failed the separate verify" in f for f in cell(rep, "PD-12")["flags"]) == 3,
              cell(rep, "PD-12")["flags"])
        d3, h1 = good()
        h1["settings"]["documented"]["class"] = {"power_0.10": RESCUED, "ln3": "void", "ln10": RESCUED}
        h1["settings"]["documented"]["class_unverified"] = {m: RESCUED for m in M3}
        rep = run2("backer-void", d3, h1, ch=roles_ch, vh={"documented-best-tol-dependent.json": False})
        mg = next(x for x in cell(rep, "PD-12")["margins"] if x["margin"] == "ln3")
        check("backers of a void margin are read from class_unverified (the class void_margins voided)",
              st(rep)["PD-12"] == "void" and [os.path.basename(b["cert"]) for b in mg["backers"]]
              == ["documented-best-tol-dependent.json"], mg)

        # 7. setup defects (void the run's cells) and soft flags
        def ov(run, **kv):
            def f(r):
                for b in (r["documented"], r["settings"]["documented"]["documented"]):
                    b["overrides"] = dict(R[run]["overrides"], **kv)
            return f

        def without(flag):
            return lambda a: [x for i, x in enumerate(a) if x != flag and not (i > 0 and a[i - 1] == flag)]

        cases = [
            ("D3 at the EN 50160 band (dol_band 0.5)", "d3", ov("d3", dol_band=0.5), None),
            ("D3 at slip=iec", "d3", ov("d3", slip="iec"), None),
            ("D3-H1 at slip=print", "d3h1", ov("d3h1", slip="print"), None),
            ("D3-H1 with open_rows=widest added", "d3h1", ov("d3h1", open_rows="widest"), None),
            ("D3 with the sub-minimum switch off", "d3", lambda r: r["sub_minimum"].__setitem__("on", False), None),
            ("D3-H1 with a failed isolation audit", "d3h1",
             lambda r: r["isolation"].__setitem__("ok", False), None),
            ("D3 at budget 15 (record and command line)", "d3",
             lambda r: r["settings"]["documented"].__setitem__("bounded_by", ["budget 15.0 CPU-min"]),
             lambda a: [("15" if (i > 0 and a[i - 1] == "--budget") else x) for i, x in enumerate(a)]),
            ("D3 with a --band the row does not name", "d3",
             lambda r: r["settings"]["documented"].__setitem__("band", [dict(fault="wrong_impeller_or_trim")]),
             lambda a: a + ["--band", "documented:wrong_impeller_or_trim:0:9:0.25"]),
            ("D3-H1 with a --stage1-also the row does not name", "d3h1",
             lambda r: r["sub_minimum"].__setitem__("stage1_also", "throttled_valve"),
             lambda a: a + ["--stage1-also", "throttled_valve"]),
            ("D3-H1 whose pickle hash is not the frozen draw's", "d3h1",
             lambda r: r["draw"].__setitem__("task_sha256", "0" * 64), None),
        ]
        for k, (nm, run, mut, patch) in enumerate(cases):
            recs = dict(zip(RUN_ORDER, good()))
            mut(recs[run])
            p, f = write(f"setup-{k}", recs[run], R[run], certs={"documented-w-hat.json": cert_bd}, patch=patch)
            rep = score(tc, {run: p}, [f], step0=[s0])
            mine = [c for c in rep["cells"] if c["run"] == run]
            check(f"setup defect voids the run's cells: {nm}",
                  all(c["status"] == "void" and c["category"] == "defect" for c in mine)
                  and rep["runs"][run]["setup_defects"],
                  (rep["runs"][run]["setup_defects"], [c["status"] for c in mine]))
            if run == "d3" and k == 0:
                check("CC-7 not evaluated when D3 is not at the grid-code band (its setup defect reported)",
                      ccs(rep)["CC-7"] == "not evaluated", rep["construction"][0])
                check("D3's outcome not reported under a setup defect", rep["d3_outcome"]["statement"] is None,
                      rep["d3_outcome"])
        soft_cases = [
            ("D3-H1 launched without --draw-id (the labeller's own id): the line found by the frozen draw path",
             "d3h1", lambda r: r["draw"].__setitem__("id", "0bc65c2/data/task_a60"), without("--draw-id"),
             "draw id is '0bc65c2/data/task_a60'"),
            ("D3-H1 with another bundle", "d3h1",
             lambda r: r["draw"]["bundle_sha256"].__setitem__("plant.inp", "f" * 64), None, "files differing: "
                                                                                             "['plant.inp']"),
            ("D3 with no bundle recorded", "d3", lambda r: r["draw"].pop("bundle_sha256"), None,
             "files differing: not recorded"),
            ("D3-H1 with another --slot", "d3h1", None,
             lambda a: [("dev:ops-f3-009" if (i > 0 and a[i - 1] == "--slot") else x) for i, x in enumerate(a)],
             "--slot on the last command line is 'dev:ops-f3-009'"),
            ("D3-H1 with no --slot", "d3h1", None, without("--slot"), "no --slot on the last command line"),
            ("D3 whose label does not name the freeze commit", "d3", lambda r: r.__setitem__("label", "x"), None,
             "does not name the freeze commit"),
            ("D3 at another code sha", "d3",
             lambda r: r["labeller"].__setitem__("code_sha256", "a" * 64), None, "the package the DD task names"),
        ]
        for k, (nm, run, mut, patch, want) in enumerate(soft_cases):
            recs = dict(zip(RUN_ORDER, good()))
            if mut:
                mut(recs[run])
            p, f = write(f"soft-{k}", recs[run], R[run], certs={"documented-w-hat.json": cert_bd}, patch=patch)
            rep = score(tc, {run: p}, [f], step0=[s0])
            mine = [c for c in rep["cells"] if c["run"] == run]
            check(f"soft flag, the cells scored: {nm}",
                  all(c["status"] == "hit" for c in mine) and not rep["runs"][run]["setup_defects"]
                  and any(want in s for s in rep["runs"][run]["setup_flags"]),
                  (rep["runs"][run]["setup_defects"], rep["runs"][run]["setup_flags"], [c["status"] for c in mine]))
        recs = dict(zip(RUN_ORDER, good()))
        p, f = write("soft-norunjson", recs["d3"], R["d3"], certs={"documented-w-hat.json": cert_bd}, run_argv=False)
        rep = score(tc, {"d3": p}, [f], step0=[s0])
        check("no run.json: flagged, the record decides, the cells scored", st(rep)["PD-11"] == "hit"
              and any("no argv in run.json" in s for s in rep["runs"]["d3"]["setup_flags"]),
              rep["runs"]["d3"]["setup_flags"])

        # 8. runs not run, stopped, missing
        d3, h1 = good()
        ph, fh_ = write("snr-h1", h1, R["d3h1"], certs={"documented-best-disjoint.json": cert_bd})
        rep = score(tc, dict(d3h1=ph), [fh_], step0=[s0], stage_not_run=["d3"])
        check("--stage-not-run d3 (no folder): PD-11 void (stage not run); CC-7 not evaluated; CC-10 judged on D3-H1, "
              "D3 listed apart; D3's outcome not reported",
              st(rep)["PD-11"] == "void" and cat(rep, "PD-11") == "stage not run" and st(rep)["PD-12"] == "hit"
              and ccs(rep)["CC-7"] == "not evaluated" and ccs(rep)["CC-10"] == "pass"
              and any(x.startswith("d3: stage not run") for x in rep["construction"][1]["not_evaluated"])
              and rep["d3_outcome"]["statement"] is None, (rep["construction"], rep["d3_outcome"]))
        rep = score(tc, {}, [], stage_not_run=["DD"])
        check("--stage-not-run DD: both cells void (stage not run); the DD tally scores nothing; CC-7 and CC-10 not "
              "evaluated",
              cat(rep, "PD-11") == "stage not run" and cat(rep, "PD-12") == "stage not run"
              and rep["tally"]["DD"]["scored"] == 0 and len(rep["tally"]["DD"]["void"]) == 2
              and ccs(rep) == {"CC-7": "not evaluated", "CC-10": "not evaluated"}, (rep["tally"]["DD"], ccs(rep)))
        try:
            score(tc, {}, [], stage_not_run=["d4"])
            ok = False
        except SystemExit as e:
            ok = "unknown run" in str(e)
        check("--stage-not-run with an unknown name is refused", ok)
        rep = run2("stopped", d3, h1, stage_not_run=["d3h1"], vh={"documented-best-disjoint.json": None})
        check("stopped D3-H1 with its folder given: PD-12 void (stage not run); its certificates checked by CC-10 (a "
              "certificate missing from the verify output fails it)",
              cat(rep, "PD-12") == "stage not run" and rep["runs"]["d3h1"]["cc10"]["status"] == "fail"
              and ccs(rep)["CC-10"] == "fail" and any("on disk are checked" in f
                                                      for f in rep["runs"]["d3h1"]["cc10"]["flags"]),
              rep["runs"]["d3h1"]["cc10"])
        p3, f3 = write("only-d3", d3, R["d3"], certs={"documented-interior-hi.json": cert_int})
        rep = score(tc, dict(d3=p3), [f3], step0=[s0])
        check("a run not given: its cell void (stage not run), listed as a missing input",
              cat(rep, "PD-12") == "stage not run" and any("--run d3h1" in m for m in rep["inputs"]["missing"]),
              rep["inputs"])
        os.makedirs(os.path.join(tmp, "partial"), exist_ok=True)
        with open(os.path.join(tmp, "partial", "records.partial.json"), "w", encoding="utf-8") as fh:
            fh.write("{}")
        other = _synth(base, R["d3"])
        other["draw"]["id"] = "0bc65c2/dev/ops-f3-002/a000"
        other["draw"]["locator"]["path"] = ("d:/worldparts-data/census/controls-final/0bc65c2/dev/ops-f3-002/a000/"
                                            "task.pkl")
        po, fo = write("otherdraw", other, R["d3"], extra_lines=['{"truncated": '])
        rep = score(tc, dict(d3=po, d3h1=os.path.join(tmp, "partial")), [fo])
        check("only records.partial.json: void, run failed to finish (D3-H1)",
              cat(rep, "PD-12") == "run failed to finish", cell(rep, "PD-12"))
        check("no line of the draw (D1's line given as D3; a truncated line listed): void, run failed to finish",
              cat(rep, "PD-11") == "run failed to finish" and rep["runs"]["d3"]["record"]["unreadable_lines"] == [1],
              (cell(rep, "PD-11"), rep["runs"]["d3"]["record"]))
        d3, h1 = good()
        h1["settings"]["documented"]["certificates"] = []
        pm, fm = write("mixed", d3, R["d3"], extra_lines=[json.dumps(h1)])
        rep = score(tc, dict(d3=pm, d3h1=pm), [fm], step0=[s0])
        check("one folder for both runs: each scored on its own line, noted, the other draw's line flagged",
              st(rep)["PD-11"] == "hit" and st(rep)["PD-12"] == "hit"
              and any("name the same record file" in m and "each DD run" in m for m in rep["inputs"]["notes"])
              and any("other draws" in f and "each DD run" in f for f in rep["runs"]["d3"]["setup_flags"]),
              (rep["inputs"]["notes"], rep["runs"]["d3"]["setup_flags"]))

        # 9. imports (item 17)
        d3, h1 = good()
        set_imports(d3, [ent(f) for f in d3_members] + [ent(f, "refused", "not a member: ['f_dol_in_band']")
                                                        for f in d3_wide])
        rep = run2("imp-alt", d3, h1)
        im = rep["runs"]["d3"]["item17_imports"]
        check("item 17 (D3): all four offered, the two wide refused 'not a member' (step-0 non-members at 0.05 Hz): "
              "the alternative reading, accepted and noted, no flag",
              im["matches"] == "expected_alternative" and not im["flags"]
              and sum("as the row expects" in (e.get("note") or "") for e in im["imports"]) == 2
              and "or 4 under the alternative reading" in text(rep), im)
        d3, h1 = good()
        set_imports(d3, [ent(d3_members[0]), ent(d3_members[1], "refused", "not a member: ['x']")])
        rep = run2("imp-refmember", d3, h1)
        im = rep["runs"]["d3"]["item17_imports"]
        check("item 17 (D3): a step-0 member refused is flagged", any("refused" in f and "found it a member at 0.05"
                                                                      in f for f in im["flags"]), im["flags"])
        d3, h1 = good()
        set_imports(d3, [ent(f) for f in d3_members] + [ent(d3_wide[0])])
        rep = run2("imp-nonmember", d3, h1)
        im = rep["runs"]["d3"]["item17_imports"]
        check("item 17 (D3): a step-0 non-member imported is flagged; the list matches neither reading, flagged "
              "against both",
              any("imported, but step 0 found it not a member at 0.05" in f for f in im["flags"])
              and im["matches"] is None and any("not expected" in f and "alternative reading" in f
                                                for f in im["flags"]), im["flags"])
        d3, h1 = good()
        set_imports(h1, [ent(f) for f in h1_all[:-1]] + [ent(h1_all[-1], "refused", "not a member: ['x']")])
        rep = run2("imp-h1ref", d3, h1)
        im = rep["runs"]["d3h1"]["item17_imports"]
        check("item 17 (D3-H1): any refusal is flagged (all six are step-0 members; IEC only adds worlds)",
              any("refused" in f and "none should be refused" in f for f in im["flags"]), im["flags"])
        d3, h1 = good()
        set_imports(d3, [ent(f) for f in d3_members] + [ent(files[("d3", "trade")])])
        rep = run2("imp-trade", d3, h1)
        im = rep["runs"]["d3"]["item17_imports"]
        check("item 17 (D3): a trade certificate is not an allowed source",
              any("not an allowed source" in f for f in im["flags"]), im["flags"])
        d3, h1 = good()
        e0 = ent(d3_members[0])
        e0["sha256"] = "0" * 64
        e1 = ent(d3_members[1])
        e1["forced"] = True
        set_imports(d3, [e0, e1])
        rep = run2("imp-sha", d3, h1)
        im = rep["runs"]["d3"]["item17_imports"]
        check("item 17: a sha256 mismatch and a forced flag unlike the source certificate are flagged",
              any("sha256 is not the file's" in f for f in im["flags"])
              and any("forced differs" in f for f in im["flags"]), im["flags"])
        d3, h1 = good()
        e0 = ent(d3_members[0])
        e0.pop("sha256")
        e1 = ent(d3_members[1])
        e1["status"] = "skipped"
        set_imports(d3, [e0, e1])
        rep = run2("imp-nosha", d3, h1)
        im = rep["runs"]["d3"]["item17_imports"]
        check("item 17: an imported row without its sha256, and an entry of another status, are flagged",
              any("does not name its file and sha256" in f for f in im["flags"])
              and any("status 'skipped'" in f for f in im["flags"]), im["flags"])
        d3, h1 = good()
        set_imports(d3, [ent(f) for f in d3_members] + [ent(f, "refused", "not a member: ['f_dol_in_band']")
                                                        for f in d3_wide])
        rep = run2("imp-alt-nostep0", d3, h1, step0=None)
        im = rep["runs"]["d3"]["item17_imports"]
        check("item 17 (D3) without --step0: the 'not a member' refusals noted (membership not checked), the "
              "alternative list matched",
              im["matches"] == "expected_alternative" and not im["flags"]
              and sum("step 0 not given" in (e.get("note") or "") for e in im["imports"]) == 2, im)
        d3, h1 = good()
        set_imports(d3, [ent(d3_members[1])])
        rep = run2("imp-nowit", d3, h1)
        check("CC-7 pass, flagged, when its 50 Hz narrow 10-08 witness was not given; the missing import flagged",
              ccs(rep)["CC-7"] == "pass" and any("has no import entry" in f for f in rep["construction"][0]["flags"])
              and any("not given to the run" in f for f in rep["runs"]["d3"]["item17_imports"]["flags"]),
              (rep["construction"][0], rep["runs"]["d3"]["item17_imports"]["flags"]))
        d3, h1 = good()
        set_imports(d3, [ent(d3_members[0], "refused", "simulation failed: X"), ent(d3_members[1])])
        rep = run2("imp-witref", d3, h1)
        check("CC-7 flags its witness refused (status and reason printed)",
              any("is 'refused'" in f for f in rep["construction"][0]["flags"])
              and f"{wit_name}: refused" in text(rep), rep["construction"][0])
        d3, h1 = good()
        rep = run2("imp-nostep0", d3, h1, step0=None)
        im = rep["runs"]["d3h1"]["item17_imports"]
        check("item 17 without --step0: the transcribed lists, step-0 membership not checked, listed missing",
              im["expected_from"].startswith("the transcribed list") and len(im["expected"]) == 6
              and im["imports"][0]["member_at_step0"] is None and im["matches"] == "expected"
              and any("--step0 not given" in m for m in rep["inputs"]["missing"]), im)

        # 10. CC-7 and CC-10 failures
        d3, h1 = good()
        d3["settings"]["documented"]["readings"]["main"]["cls"]["ln3"] = NIT
        rep = run2("cc7-nit", d3, h1)
        check("CC-7 fail: main NI(tol) at ln3", ccs(rep)["CC-7"] == "fail", rep["construction"][0])
        d3, h1 = good()
        d3["settings"]["documented"]["class"]["ln10"] = "void"
        rep = run2("cc7-void", d3, h1)
        check("CC-7 fail: the record's class void at a margin", ccs(rep)["CC-7"] == "fail", rep["construction"][0])
        d3, h1 = good()
        d3["settings"]["documented"]["class"] = {m: RESCUED for m in M3}
        rep = run2("cc7-leak", d3, h1)
        check("CC-7 pass, flagged, when the leak step rewrites D3's record class (CC-7 reads main's class)",
              ccs(rep)["CC-7"] == "pass" and any("after the leak step" in f for f in rep["construction"][0]["flags"]),
              rep["construction"][0])
        d3, h1 = good()
        d3["settings"]["documented"]["isolation"] = dict(ok=False)
        rep = run2("cc7-iso", d3, h1)
        check("CC-7 fail under a failed isolation audit (the run's cells void as a setup defect)",
              ccs(rep)["CC-7"] == "fail" and cat(rep, "PD-11") == "defect", rep["construction"][0])
        d3, h1 = good()
        rep = run2("cc10-fail", d3, h1, v3={"documented-best-disjoint.json": False})
        check("CC-10 fail: a D3 certificate failed the separate verify", ccs(rep)["CC-10"] == "fail"
              and any(r.startswith("d3:") for r in rep["construction"][1]["reasons"]), rep["construction"][1])
        d3, h1 = good()
        rep = run2("cc10-backer", d3, h1, v3={"documented-interior-hi.json": None})
        check("CC-10 fail and PD-11 flagged when its backer is missing from the separate verify",
              ccs(rep)["CC-10"] == "fail" and st(rep)["PD-11"] == "hit"
              and any("not in the separate verify output" in f for f in cell(rep, "PD-11")["flags"]),
              (rep["construction"][1], cell(rep, "PD-11")))
        d3, h1 = good()
        d3["settings"]["documented"]["certificates"] = [_norm(os.path.join(tmp, "x", "documented-gone.json"))]
        rep = run2("cc10-diff", d3, h1)
        pdx = rep["runs"]["d3"]["cc10"]["detail"]
        check("CC-10 fail and the record/disk difference listed both ways",
              ccs(rep)["CC-10"] == "fail" and len(pdx["only_in_record"]) == 1 and len(pdx["only_on_disk"]) == 2, pdx)
        d3, h1 = good()
        p3, _ = write("cc10-nover-d3", d3, R["d3"], certs={"documented-interior-hi.json": cert_int})
        rep = score(tc, dict(d3=p3), [], step0=[s0])
        check("CC-10 fails without --verify-json (listed missing)", ccs(rep)["CC-10"] == "fail"
              and any("--verify-json" in m for m in rep["inputs"]["missing"]), rep["construction"][1])

        # 11. tallies: DD; DA, DB, DC from score files; the whole study; without PD-11/PD-12
        def score_file(name, ids, statuses, extra=(), tag=""):
            cs = [dict(id=e["id"], stage=name, conf=e["conf"], status=s, why="") for e, s in zip(ids, statuses)]
            p = os.path.join(tmp, f"{name}{tag}-score.json")
            with open(p, "w", encoding="utf-8") as fh:
                json.dump(dict(cells=cs + list(extra)), fh)
            return p
        dap = score_file("DA", cells["da_cells"], ["hit", "miss"] + ["hit"] * 7)
        dbp = score_file("DB", cells["db_cells"], ["hit"] * 5 + ["miss"])
        dcp = score_file("DC", cells["dc_cells"], ["hit", "hit", "hit", "miss", "miss"],
                         extra=[dict(id="PD-13", stage=None, conf=0.8, status="void", why="not in the run set")])
        d3, h1 = good()
        DC._lab(d3, "primary", "power_0.10", "threshold_tie", "t")                                # PD-11 miss
        rep = run2("tally", d3, h1, da_score=dap, db_score=dbp, dc_score=dcp)
        t = rep["tally"]
        check("tally DD: 1/2 hits; bands <=0.6 0/1, 0.65-0.75 1/1; Brier ((0.1-0)^2 + (0.75-1)^2)/2",
              t["DD"]["hits"] == 1 and t["DD"]["scored"] == 2 and t["DD"]["by_band"]["<=0.6"] == [0, 1]
              and t["DD"]["by_band"]["0.65-0.75"] == [1, 1]
              and abs(t["DD"]["brier"] - ((0.1 - 0) ** 2 + (0.75 - 1) ** 2) / 2) < 1e-12, t["DD"])
        tot = t["total_DA_DB_DC_DD"]
        check("whole study DA+DB+DC+DD: 22 scored of 23 cells, PD-13 the only void, 17 hits",
              tot["scored"] == 22 and [x[0] for x in tot["void"]] == ["PD-13"] and tot["hits"] == 17, tot)
        wo = t["total_DA_DB_DC_DD_without_PD11_PD12"]
        check("whole study without PD-11 and PD-12: 20 scored, 16 hits, PD-13 void",
              wo["scored"] == 20 and wo["hits"] == 16 and [x[0] for x in wo["void"]] == ["PD-13"], wo)
        allc = [c for c in rep["da_cells"] + rep["db_cells"] + rep["dc_cells"] + rep["cells"]
                if c["status"] in ("hit", "miss")]
        exp_b = sum((c["conf"] - (c["status"] == "hit")) ** 2 for c in allc) / len(allc)
        check("whole-study Brier = mean (conf - hit)^2 over the 22 scored cells", abs(tot["brier"] - exp_b) < 1e-12,
              (tot["brier"], exp_b))
        check("PD-13 from the DC score file is not counted twice and raises no flag",
              not rep["prior_flags"] and sum(1 for x in tot["void"] if x[0] == "PD-13") == 1, rep["prior_flags"])
        txt = text(rep)
        check("report: every band printed (0/0 included), the whole-study lines and the section 2 item 10 line",
              "<=0.6: 0/1, 0.65-0.75: 1/1, >=0.8: 0/0" in txt and "total_DA_DB_DC_DD_without_PD11_PD12" in txt
              and "a failure is a defect (section 2 item 10)" in txt, txt[-2000:])
        dcp2 = score_file("DC", cells["dc_cells"][:4], ["hit", "hit", "hit", "miss"],
                          extra=[dict(id="PD-13", stage=None, conf=0.8, status="miss"),
                                 dict(id="PD-99", stage="DC", conf=0.5, status="hit")], tag="-2")
        dap2 = score_file("DA", [dict(e, conf=0.7) if e["id"] == "PD-7" else e for e in cells["da_cells"]],
                          ["hit"] * 9, tag="-2")
        rep = run2("tally-flags", d3, h1, da_score=dap2, db_score=dbp, dc_score=dcp2)
        t = rep["tally"]
        check("prior files: a missing DC cell void ('not in the DC score file'); PD-13 not void flagged; an extra "
              "cell flagged; another confidence flagged",
              ["PD-10.2", "not in the DC score file"] in t["DC"]["void"]
              and any("PD-13 is 'miss'" in f for f in rep["prior_flags"])
              and any("PD-99" in f for f in rep["prior_flags"])
              and any("PD-7: confidence 0.7" in f for f in rep["prior_flags"]), (t["DC"], rep["prior_flags"]))
        badp = os.path.join(tmp, "bad-score.json")
        with open(badp, "w", encoding="utf-8") as fh:
            json.dump(dict(x=1), fh)
        rep = run2("tally-badprior", d3, h1, da_score=os.path.join(tmp, "nowhere.json"), db_score=badp,
                   dc_score=dcp)
        check("prior files: a missing file and a file without a cells list are listed missing, their stages left out",
              "DA" not in rep["tally"] and "DB" not in rep["tally"] and "total_DC_DD" in rep["tally"]
              and any("DA score file" in m for m in rep["inputs"]["missing"])
              and any("has no cells list" in m for m in rep["inputs"]["missing"]), (list(rep["tally"]),
                                                                                    rep["inputs"]["missing"]))
        rep = run2("tally-noprior", d3, h1)
        check("no prior score files: no whole-study tally, each listed missing",
              not any(k.startswith("total_") for k in rep["tally"])
              and all(any(o in m for m in rep["inputs"]["missing"]) for o in ("--da-score", "--db-score",
                                                                               "--dc-score")), rep["inputs"])
        rep = run2("tally-dconly", d3, h1, dc_score=dcp)
        check("only --dc-score: the total names DC and DD", "total_DC_DD" in rep["tally"]
              and rep["tally"]["total_DC_DD"]["scored"] == 7, list(rep["tally"]))

        # 12. JSON output and the command line
        jp = os.path.join(tmp, "out.json")
        d3, h1 = good()
        p3, f3 = write("cli-d3", d3, R["d3"], certs={"documented-interior-hi.json": cert_int})
        ph, fh_ = write("cli-h1", h1, R["d3h1"], certs={"documented-best-disjoint.json": cert_bd})
        cp = os.path.join(tmp, "cells-tc.json")
        with open(cp, "w", encoding="utf-8") as fh:
            json.dump(tc, fh)
        import contextlib
        import io
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = main(["--cells", cp, "--run", f"d3={p3}", "--run", f"d3h1={ph}", "--verify-json", f3, fh_,
                       "--step0", s0, "--json-out", jp])
        with open(jp, encoding="utf-8") as fh:
            js = json.load(fh)
        check("command line: exit 0, the report printed, --json-out written with both cells",
              rc == 0 and "Stage DD" in buf.getvalue() and {c["id"]: c["status"] for c in js["cells"]}
              == {"PD-11": "hit", "PD-12": "hit", "PD-13": "void"}, buf.getvalue()[:500])

    # 13. transcription: every frozen_text verbatim in the frozen files; the ids and confidences as frozen
    pf = os.path.join(HERE, "..", "LABELLER-DOCONLY-PREDICTIONS-2026-10-15.md")
    df = os.path.join(HERE, "..", "DOCONLY-DESIGN-2026-10-15.md")
    if os.path.exists(pf) and os.path.exists(df):
        with open(pf, encoding="utf-8") as fh:
            frozen = fh.read()
        with open(df, encoding="utf-8") as fh:
            design = fh.read()
        texts = ([c["frozen_text"] for c in cells["cells"]] + [r["frozen_text"] for r in cells["runs"].values()]
                 + [v["frozen_text"] for v in cells["construction_checks"].values()])
        bad = [x[:60] for x in texts if x not in frozen]
        check("every frozen_text in the cells file is a verbatim substring of the predictions file", not bad, bad)
        check("design 4.4's words are a verbatim substring of the design file",
              f'"{cells["design_4_4"]["frozen_text"]}"' in design, cells["design_4_4"])
        check("the DD cells and their confidences as frozen (section 7), PD-13 void apart",
              {c["id"]: c["conf"] for c in cells["cells"]} == {"PD-11": 0.1, "PD-12": 0.75, "PD-13": 0.8},
              [(c["id"], c["conf"]) for c in cells["cells"]])
        n = len(cells["da_cells"]) + len(cells["db_cells"]) + len(cells["dc_cells"]) + len(cells["cells"])
        check("23 cells in the whole study (section 8)", n == 23, n)
        for nm, sp in cells["runs"].items():
            a, b = sp["imports"]["expected"], (sp["imports"].get("expected_alternative") or {}).get("expected", [])
            check(f"{nm}: the transcribed expected list is a subset of the alternative one, all in the source folders",
                  set(a) <= set(b or a) and all(DB.run_folder_of(p) in sp["imports"]["source_folders"]
                                                for p in a + b), (a, b))
    else:
        print(f"        transcription check skipped: {pf} or {df} not found")

    n_fail = sum(1 for _, ok in checks if not ok)
    print(f"self-test: {len(checks) - n_fail}/{len(checks)} checks pass")
    return 0 if n_fail == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
