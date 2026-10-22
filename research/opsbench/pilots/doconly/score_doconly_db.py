"""Scorer of the documented-only predictions (LABELLER-DOCONLY-PREDICTIONS-2026-10-15.md, frozen c9cb216), stage DB.

Written before any stage-DB output existed (blind), from the frozen texts (predictions sections 2, 3, 6, 7 and the
addenda of section 11; design sections 3.5 and 4.2 and Default 24) and the output formats of the labeller that runs DB
(opsbench PR #24: research/labeller.py, LABELLER.md sections 7.14-7.15). It reads only the files named on the command
line, the certificate files of the DB run folder, and the import sources the record names (item 17's facts).

    python -I score_doconly_db.py --cells cells-DB.json --record <DB run>/records.jsonl
        [--draw-id ID]                       the record line scored (default: the cells file's D1 id)
        --verify-json FILE [FILE ...]        stdout of `labeller.py --verify <every certificate the DB run wrote>` run
                                             in a separate process (concatenated JSON objects; CC-10)
        [--certs-dir DIR]                    the run's certificate folder (default: <record folder>/certs)
        [--run-json FILE]                    the run's run.json (default: <record folder>/run.json)
        [--step0 DIR [DIR ...]]              stage DA's step-0 --recheck folders: item 17 (imports were members at step
                                             0) and the expected import list
        [--da-score FILE]                    stage DA's score JSON (score_doconly.py --json-out): the combined tally
        [--defects FILE]                     defects found by the checklist (section 3): "cell id, item, note" per line,
                                             or a JSON list of {cell, item, note}; each listed cell is void
        [--stage-not-run]                    the stage was not run or was stopped: every cell void
        [--json-out FILE]
    python -I score_doconly_db.py --self-test [--self-test-record SMOKE_RECORDS.jsonl]

Scoring rule (predictions section 2): items 3 (interior cells: a hit when the named label is `interior`; another
label, no label because the reading's class at that margin is not NI, or no candidate of the family within the margin
are misses), 4 ("not interior" cells: a hit when the named label is not `interior`, including no label), 5 (a label
`undecided` whose reason is `budget` voids the cell that reads it; any other `undecided` counts as not interior), 9
(void cells with their reason), 10 (construction checks pass or fail, never hits) and 11 (hits per confidence band,
Brier score, per stage and in total, each also without PD-11 and PD-12). The claim rule (section 7, Default 24) is
reported in two lines, as frozen and with addendum 5's 2B line, never scored; a setup defect, a checklist defect of
PD-2.power_0.10, or a class or label that is void, missing or behind a certificate that failed the separate verify
makes a line unknown. Under addendum 5's rule for lines the report states in or out only: no margins, no closeness.
SCORING-NOTES-DB.md gives every record path and judgment call, and the checks made before the run.
"""

from __future__ import annotations

import argparse
import copy
import hashlib
import importlib.util
import json
import math
import os
import re
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))


def _load_da_scorer():
    """The stage-DA scorer (frozen, unchanged), loaded from its file for its helpers: _norm, read_concat_json,
    load_json and band_of. Loaded by path, so `python -I` (no script folder on sys.path) works."""
    spec = importlib.util.spec_from_file_location("score_doconly_da", os.path.join(HERE, "score_doconly.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


DA = _load_da_scorer()
_norm, read_concat_json, load_json, band_of = DA._norm, DA.read_concat_json, DA.load_json, DA.band_of

MISSING = object()
NI, NIT = "non_identifiable", "non_identifiable(tol_dependent)"
BANDS = ("<=0.6", "0.65-0.75", ">=0.8")
D1_DEFAULT = "0bc65c2/dev/ops-f3-002/a000"


# ------------------------------------------------------------------------------------------------------- utilities
def get(obj, path):
    cur = obj
    for p in path:
        if isinstance(cur, dict):
            if p not in cur:
                return MISSING
            cur = cur[p]
        elif isinstance(cur, list) and isinstance(p, int):
            if not -len(cur) <= p < len(cur):
                return MISSING
            cur = cur[p]
        else:
            return MISSING
    return cur


def has(v):
    return v is not MISSING and v is not None


def shown(v):
    return None if v is MISSING else v


def num(v):
    """A recorded number: a float, or the labeller's "inf" / "nan" strings (jsonable); None when not a number."""
    if isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return float(v)
    if isinstance(v, str):
        try:
            return float(v)
        except ValueError:
            return None
    return None


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def read_jsonl_strict(path):
    """(objects, unreadable line numbers): a truncated line is listed, never dropped silently."""
    out, bad = [], []
    with open(path, encoding="utf-8-sig") as fh:
        for n, ln in enumerate(fh, 1):
            if ln.strip():
                try:
                    out.append((n, json.loads(ln)))
                except json.JSONDecodeError:
                    bad.append(n)
    return out, bad


def void(why, category, **kw):
    return dict(status="void", why=why, category=category, **kw)


def row_of(cell_id):
    return cell_id.split(".")[0]


# ----------------------------------------------------------------------------------------------- inputs and record
def load_record(path, draw_id, stage_not_run, inputs):
    """The DB record line. Returns (record or None, (void reason, category) or None, facts)."""
    facts = dict(file=path, draw_id=draw_id)
    if stage_not_run:
        return None, ("stage not run (declared with --stage-not-run)", "stage not run"), facts
    if not path:
        inputs["missing"].append("--record not given")
        return None, ("stage not run (no --record given)", "stage not run"), facts
    if not os.path.exists(path):
        partial = os.path.join(os.path.dirname(path), "records.partial.json")
        inputs["missing"].append(f"record file {path}")
        if os.path.exists(partial):
            facts["partial"] = partial
            return None, ("the run failed to finish (no records.jsonl; only records.partial.json, whose certificates "
                          "were not verified)", "run failed to finish"), facts
        return None, ("stage not run (no record file)", "stage not run"), facts
    lines, bad = read_jsonl_strict(path)
    facts["n_lines"] = len(lines)
    facts["unreadable_lines"] = bad
    ids = [get(r, ["draw", "id"]) for _, r in lines]
    facts["draw_ids_found"] = [shown(i) for i in ids]
    hits = [(n, r) for n, r in lines if get(r, ["draw", "id"]) == draw_id]
    if not hits:
        return None, (f"the run failed to finish: no record line of draw {draw_id} in {path} (draw ids found: "
                      f"{facts['draw_ids_found'] or 'none'}; unreadable lines: {bad or 'none'})",
                      "run failed to finish"), facts
    if len(hits) > 1:
        facts["note"] = f"{len(hits)} record lines of {draw_id}; the last (line {hits[-1][0]}) is scored"
    facts["line"] = hits[-1][0]
    return hits[-1][1], None, facts


def read_run_json(path, inputs):
    """run.json: JSON lines; the first carries argv. Returns the list of objects (empty when missing)."""
    if not path or not os.path.exists(path):
        inputs["missing"].append(f"run.json {path}")
        return []
    objs, bad = read_jsonl_strict(path)
    if bad:
        inputs["notes"].append(f"run.json {path}: unreadable lines {bad}")
    return [o for _, o in objs]


def argv_values(argv, flag):
    """Every value after `flag` up to the next option (a flag may repeat)."""
    out, i = [], 0
    while i < len(argv):
        if argv[i] == flag:
            j = i + 1
            vals = []
            while j < len(argv) and not str(argv[j]).startswith("--"):
                vals.append(argv[j])
                j += 1
            out.append(vals)
            i = j
        else:
            i += 1
    return out


def overrides_match(ov, want):
    if not isinstance(ov, dict):
        return None
    if set(ov) != set(want):
        return False
    for k, v in want.items():
        if isinstance(v, float):
            x = num(ov.get(k))
            if x is None or abs(x - v) > 1e-12:
                return False
        elif ov.get(k) != v:
            return False
    return True


def record_checks(rec, cells, run_objs):
    """The run's setup against the frozen DB row. Hard failures void every cell as a defect (section 2 item 9); soft
    ones are flagged for the checklist (section 3) and void nothing."""
    run = cells["run"]
    hard, soft, facts = [], [], {}
    st = get(rec, ["settings", run["setting"]])
    if not isinstance(st, dict):
        hard.append(f"the record has no settings.{run['setting']} block (settings found: "
                    f"{sorted((rec.get('settings') or {}).keys())})")
        return hard, soft, facts
    ov_top, ov_set = get(rec, ["documented", "overrides"]), get(st, ["documented", "overrides"])
    facts["overrides"] = dict(top=shown(ov_top), setting=shown(ov_set))
    for name, ov in (("documented.overrides", ov_top), (f"settings.{run['setting']}.documented.overrides", ov_set)):
        m = overrides_match(ov, run["overrides"])
        if m is not True:
            hard.append(f"{name} is {shown(ov)!r}, not the frozen DB row's {run['overrides']}")
    on = get(rec, ["sub_minimum", "on"])
    if on is not True:
        hard.append(f"sub_minimum.on is {shown(on)!r}, not true")
    for where, iso in (("isolation", get(rec, ["isolation", "ok"])),
                       (f"settings.{run['setting']}.isolation", get(st, ["isolation", "ok"]))):
        if iso is False:
            hard.append(f"{where}.ok is false (the isolation audit failed; the record's class is void)")
        elif iso is MISSING:
            soft.append(f"{where}.ok is not recorded")
    label = rec.get("label")
    if not isinstance(label, str) or run["label_must_contain"] not in label:
        soft.append(f"the record's label {label!r} does not name the freeze commit {run['label_must_contain']}")
    for k in ("band_role", "open_rows"):
        v = get(st, ["documented", k])
        facts[k] = shown(v)
        if v != run[k]:
            soft.append(f"settings.{run['setting']}.documented.{k} is {shown(v)!r}, not {run[k]!r}")
    facts["documented_sha256"] = shown(get(st, ["documented", "sha256"]))
    facts["code_sha256"] = shown(get(rec, ["labeller", "code_sha256"]))
    facts["class"] = shown(get(st, ["class"]))
    facts["reason"] = shown(get(st, ["reason"]))
    if isinstance(facts["class"], dict) and any(v in ("out_of_scope", "void") for v in facts["class"].values()):
        soft.append(f"settings.{run['setting']}.class is {facts['class']} (reason: {facts['reason']!r}; void reason: "
                    f"{shown(get(st, ['void_reason']))!r})")
    facts["budget"] = shown(get(st, ["budget"]))
    facts["threshold"] = {k: shown(get(st, ["threshold", k])) for k in ("cpu_s", "cap_s", "second_pass")}
    bands = get(st, ["band"])
    bl = [] if not has(bands) else (bands if isinstance(bands, list) else [bands])
    facts["bands"] = [dict(fault=b.get("fault"), error=b.get("error")) for b in bl if isinstance(b, dict)]
    for b in facts["bands"]:
        if b["error"]:
            soft.append(f"the band of {b['fault']} was not computed: {b['error']} (checklist item 13)")
    want_faults = sorted(s.split(":")[1] for s in run["bands"])
    got_faults = sorted(b["fault"] for b in facts["bands"] if b["fault"])
    if got_faults != want_faults:
        soft.append(f"the record's bands are {got_faults}, not the frozen {want_faults} (checklist item 13)")
    argv = next((o.get("argv") for o in run_objs if isinstance(o, dict) and o.get("argv")), None)
    facts["argv"] = argv
    if argv is None:
        soft.append("no argv in run.json: the budget, bands and setting are not checked against the command line")
    else:
        argv = [str(x) for x in argv]
        bud = argv_values(argv, "--budget")
        if not bud or num(bud[-1][0] if bud[-1] else None) != float(run["budget_min"]):
            soft.append(f"--budget is {bud!r}, not {run['budget_min']} (checklist item 9)")
        if [v for vs in argv_values(argv, "--setting") for v in vs] != [run["setting"]]:
            soft.append(f"--setting is {argv_values(argv, '--setting')!r}, not {run['setting']}")
        if [v for vs in argv_values(argv, "--sub-minimum") for v in vs] != ["on"]:
            soft.append(f"--sub-minimum is {argv_values(argv, '--sub-minimum')!r}, not on")
        got_b = sorted(v for vs in argv_values(argv, "--band") for v in vs)
        if got_b != sorted(run["bands"]):
            soft.append(f"--band is {got_b}, not {sorted(run['bands'])} (checklist item 13)")
        got_o = sorted(v for vs in argv_values(argv, "--doc-override") for v in vs)
        want_o = sorted(f"{k}={v}" for k, v in run["overrides"].items())
        if got_o != want_o:
            soft.append(f"--doc-override is {got_o}, not {want_o}")
    return hard, soft, facts


# ------------------------------------------------------------------------------------------------- certificates
def written_certificates(rec, certs_dir, inputs):
    """CC-10's list: the record's certificate paths and the certificate files on disk under the run's certs folder."""
    in_rec = []
    if rec is not None:
        for s, st in (rec.get("settings") or {}).items():
            for p in (st or {}).get("certificates") or []:
                in_rec.append(_norm(p))
    on_disk = []
    if certs_dir and os.path.isdir(certs_dir):
        for root, _dirs, files in os.walk(certs_dir):
            for f in files:
                if f.lower().endswith(".json"):
                    on_disk.append(_norm(os.path.join(root, f)))
    elif certs_dir:
        inputs["missing"].append(f"certificate folder {certs_dir}")
    in_rec, on_disk = sorted(set(in_rec)), sorted(set(on_disk))
    return dict(record=in_rec, disk=on_disk, only_in_record=sorted(set(in_rec) - set(on_disk)),
                only_on_disk=sorted(set(on_disk) - set(in_rec)), union=sorted(set(in_rec) | set(on_disk)))


def verify_index(paths, inputs):
    ver = {}
    for p in paths or []:
        if not os.path.exists(p):
            inputs["missing"].append(f"verify output {p}")
            continue
        objs = read_concat_json(p)
        inputs["verify_files"].append(dict(file=p, n_objects=len(objs)))
        for v in objs:
            ver.setdefault(_norm(v["cert"]), []).append(dict(ok=bool(v.get("ok")), error=v.get("error"), file=p))
    return ver


def cert_index(paths):
    out = {}
    for p in paths:
        c = load_json(p)
        out[p] = c
    return out


def backers(label_key, family, certs, ver):
    """Certificates whose backs_labels name the cell's label (or, for a family cell, whose backs_family_labels name
    the label and family), with their separate-process verify result: facts for checklist item 1."""
    out = []
    for p, c in certs.items():
        if not isinstance(c, dict):
            continue
        if family is None:
            ok = label_key in (c.get("backs_labels") or [])
        else:
            ok = [label_key, family] in [list(x) for x in c.get("backs_family_labels") or []]
        if ok:
            vs = ver.get(p)
            out.append(dict(cert=p, roles=c.get("roles"), verify=None if vs is None else all(v["ok"] for v in vs)))
    return out


# ---------------------------------------------------------------------------------------------------------- cells
def outcome(is_interior, predicted, **kw):
    hit = bool(is_interior) if predicted == "interior" else not is_interior
    return dict(status="hit" if hit else "miss", why="", **kw)


def eval_cell(cell, ctx):
    """One cell under section 2 items 3-5 and 9 (and the three departures of item 3)."""
    rec = ctx["rec"]
    if rec is None:
        why, cat = ctx["no_record"]
        return void(why, cat)
    if ctx["hard"]:
        return void(f"defect: the run's setup differs from the frozen DB row ({len(ctx['hard'])} setup defect(s), "
                    "listed under setup_defects)", "defect")
    r, pred, flags = cell["record"], cell["predicted"], []
    g = get(rec, r["gate_class"])
    if not has(g):
        return void(f"not computed: the reading's class at {cell['margin']} is not in the record "
                    f"({'/'.join(map(str, r['gate_class']))})", "not computed")
    if g == "void":
        return void("defect: the reading's class at this margin is void in the record (a certificate behind it failed "
                    "its verification)", "defect", observed_class=g)
    ni = g == NI if cell["bracket"] == "hi" else g in (NI, NIT)
    if cell["kind"] == "label":
        v, alt, why = get(rec, r["value"]), get(rec, r["value_alt"]), get(rec, r["reason"])
        if not ni:
            if has(v) or has(alt):
                flags.append(f"a label is recorded ({shown(v)!r} / {shown(alt)!r}) although the class is {g}")
            res = outcome(False, pred, observed=None, observed_class=g,
                          note=f"no label: the reading's class at this margin is {g}, not NI (section 2 item 3)")
        else:
            if not has(v):
                v = alt
            elif has(alt) and alt != v:
                flags.append(f"the flat labels map says {v!r}, the threshold label cell says {alt!r}")
            if not has(v):
                return void("not computed: the class is NI but no label is recorded", "not computed",
                            observed_class=g, flags=["label missing while the class is NI (checklist items 6, 10)"])
            if v == "void":
                return void("defect: the label is void in the record (a certificate behind it failed its "
                            "verification)", "defect", observed=v, observed_class=g,
                            unverified=shown(get(rec, ["settings", "documented", "labels_unverified",
                                                       r["label_key"]])))
            if v == "undecided" and why == "budget":
                return void("budget: the label is undecided for the budget (section 2 item 5)", "budget",
                            observed=v, observed_reason=why, observed_class=g)
            if v == "undecided" and not has(why):
                return void("not computed: the label is undecided but its reason is not recorded, so the budget "
                            "test of section 2 item 5 cannot be made", "not computed", observed=v, observed_class=g)
            res = outcome(v == "interior", pred, observed=v, observed_reason=shown(why), observed_class=g)
    elif cell["kind"] == "family_label":
        fam = cell["family"]
        cellrec = get(rec, r["label_cell"])
        alt = get(rec, r["value_alt"])
        if not ni:
            res = outcome(False, pred, observed=None, observed_class=g,
                          note=f"no label: the reading's class at this margin is {g}, not NI (section 2 item 3)")
            if has(alt):
                flags.append(f"the families map records {alt!r} for {fam} although the class is {g}")
        elif not isinstance(cellrec, dict):
            return void("not computed: the class is NI but the reading's label cell is not recorded", "not computed",
                        observed_class=g, flags=["label cell missing while the class is NI (checklist items 6, 10)"])
        else:
            within = cellrec.get("within")
            fams = cellrec.get("families") or {}
            fl = fams.get(fam)
            every = {k: (list(x) if isinstance(x, (list, tuple)) else x) for k, x in fams.items()}
            if within is None:
                return void("not computed: the label cell has no 'within' list", "not computed", observed_class=g,
                            families=every)
            if cellrec.get("label") == "undecided" and cellrec.get("reason") == "budget":
                flags.append("the reading's own label at this cell is undecided (budget): the threshold step did not "
                             "serve this cell, so the family's label was not produced by the step's work on it and the "
                             "run writes no certificate for this cell's labels; the family's label is scored "
                             "(judgment 6)")
            if cellrec.get("label") == "void":
                unv = get(rec, ["settings", ctx["setting"], "labels_unverified", r["label_key"]])
                flags.append("the reading's own label at this cell is void (a certificate behind it failed its "
                             f"verification; labels_unverified: {shown(unv)!r}); the family's own entry is scored")
            if fam not in within:
                recorded = list(fl) if isinstance(fl, (list, tuple)) and fl else [shown(alt)]
                if recorded[0] == "interior" or recorded[:2] == ["undecided", "budget"]:
                    flags.append(f"{fam} has no candidate within the margin, yet the step records {recorded!r} for "
                                 "it; not scored (the family has no label at this cell)")
                res = outcome(False, pred, observed=None, observed_class=g, observed_within=sorted(within),
                              families=every,
                              note=f"no candidate of {fam} within the margin at this bracket (section 2 item 3)")
            else:
                if isinstance(fl, (list, tuple)) and fl:
                    v, why = fl[0], (fl[1] if len(fl) > 1 else MISSING)
                    if has(alt) and alt != v:
                        flags.append(f"the label cell says {v!r}, the families map says {alt!r}")
                else:
                    v, why = alt, MISSING
                if not has(v):
                    return void("not computed: the family is within the margin but its label is not recorded",
                                "not computed", observed_class=g, observed_within=sorted(within), families=every)
                if v == "void":
                    return void("defect: the family label is void in the record (a certificate behind it failed its "
                                "verification)", "defect", observed=v, families=every)
                if v == "undecided" and why == "budget":
                    return void("budget: the family label is undecided for the budget (section 2 item 5)", "budget",
                                observed=v, observed_reason=why, families=every)
                if v == "undecided" and not has(why):
                    return void("not computed: the family label is undecided but its reason is not recorded, so the "
                                "budget test of section 2 item 5 cannot be made", "not computed", observed=v,
                                observed_class=g, observed_within=sorted(within), families=every)
                res = outcome(v == "interior", pred, observed=v, observed_reason=shown(why), observed_class=g,
                              observed_within=sorted(within), families=every)
    else:
        return void(f"unknown cell kind {cell['kind']}", "not computed")
    res["backers"] = backers(r["label_key"], cell.get("family"), ctx["certs"], ctx["ver"])
    res["flags"] = flags + res.get("flags", []) + backer_flags(res["backers"], res.get("observed"),
                                                               cell["kind"] == "family_label")
    return res


def backer_flags(bs, observed, family):
    """Checklist item 1 (and section 2 item 10) facts from a label's backing certificates: one failed or is missing
    from the separate-process verify, or the run wrote none for a recorded label. Flags only: a person applies the
    checklist and lists a defect in --defects."""
    what = "family label" if family else "label"
    out = []
    bad = [os.path.basename(b["cert"]) for b in bs if b["verify"] is False]
    unv = [os.path.basename(b["cert"]) for b in bs if b["verify"] is None]
    if bad:
        out.append(f"a certificate behind this {what} failed the separate verify: {bad} (checklist item 1; CC-10; a "
                   "defect under section 2 item 10)")
    if unv:
        out.append(f"a certificate behind this {what} is not in the separate verify output: {unv} (checklist item 1; "
                   "CC-10)")
    if not bs and observed is not None and observed != "undecided":
        out.append(f"no certificate written by the run backs this {what} ({observed!r}; checklist item 1"
                   + ("; the run certifies one family per reading and cell" if family else "") + ")")
    return out


def load_defects(path, ids, inputs):
    if not path:
        return {}
    if not os.path.exists(path):
        inputs["missing"].append(f"defects file {path}")
        return {}
    out = {}
    if path.lower().endswith(".json"):
        with open(path, encoding="utf-8") as fh:
            items = json.load(fh)
        rows = [(str(x.get("cell")), str(x.get("item")), str(x.get("note") or "")) for x in items]
    else:
        rows = []
        with open(path, encoding="utf-8-sig") as fh:
            for ln in fh:
                s = ln.strip()
                if not s or s.startswith("#") or s.lower().startswith("cell"):
                    continue
                parts = [p.strip() for p in s.replace("\t", ",").split(",", 2)]
                if len(parts) < 3 or not parts[2]:
                    raise SystemExit(f"error: defects line without a note: {s!r}")
                rows.append(tuple(parts))
    for cid, item, note in rows:
        if cid not in ids:
            raise SystemExit(f"error: defects file names an unknown cell {cid!r} (cells: {sorted(ids)})")
        out.setdefault(cid, []).append(dict(item=item, note=note))
    return out


def apply_defects(res, defects):
    for r in res:
        d = defects.get(r["id"])
        if d:
            under = {k: r[k] for k in ("status", "why") if k in r}
            r.update(status="void", category="defect",
                     why="defect found by the checklist (" + "; ".join(f"item {x['item']}: {x['note']}" for x in d) + ")",
                     underlying=under)


# ------------------------------------------------------------------------------------------- construction checks
def cc5(rec, cells, ctx):
    spec = cells["construction_checks"]["CC-5"]["record"]
    kmax = cells["construction_checks"]["CC-5"]["kl_o_max"]
    margins = cells["margin_order"]
    cls = get(rec, spec["class"])
    per = {m: shown(get(cls, [m])) if isinstance(cls, dict) else None for m in margins}
    final = get(rec, spec["final_class"])
    reasons = []
    for m in margins:
        if per[m] != NI:
            reasons.append(f"main's class at {m} is {per[m]!r}, not {NI}")
    ko, kt = get(rec, spec["kl_o"]), get(rec, spec["kl_o_top"])
    x = num(ko)
    if x is None or math.isnan(x):
        reasons.append(f"KL_o not computed ({shown(ko)!r})")
    elif not x <= kmax:
        reasons.append("KL_o is above 1e-05")
    iso = isolation_failed(rec, cells["run"]["setting"])
    voided = [m for m in margins if isinstance(final, dict) and final.get(m) == "void"]
    if iso:
        reasons.append(f"the isolation audit failed ({', '.join(iso)}): the record's class is void and its labels "
                       "are unverified")
    elif voided:
        reasons.append(f"the record's class is void at {voided} (a certificate behind it failed its verification; "
                       f"void reason: {shown(get(rec, spec['void_reason']))!r})")
    flags = []
    a, b = num(ko), num(kt)
    if has(kt) and has(ko) and not (a == b or (a is not None and b is not None and math.isnan(a) and math.isnan(b))):
        flags.append(f"readings.main.kl_overlapping {ko!r} and the setting's kl_overlapping {kt!r} differ")
    if isinstance(final, dict) and not iso and not voided and any(final.get(m) != per[m] for m in margins):
        flags.append(f"the record's class after the leak step {final} differs from main's class {per}")
    imp = get(rec, ["settings", "documented", "documented", "imports"])
    imp = imp if isinstance(imp, list) else []
    return dict(id="CC-5", status="fail" if reasons else "pass", reasons=reasons, flags=flags,
                detail=dict(main_class=per, final_class=shown(final), kl_o=shown(ko), kl_o_setting=shown(kt),
                            imports=[dict(file=i.get("file"), status=i.get("status"), roles=i.get("roles"))
                                     for i in imp],
                            fill_twin=shown(get(rec, spec["fill_twin"]))))


def cc6(rec, cells):
    spec = cells["construction_checks"]["CC-6"]["record"]
    labels = get(rec, spec["labels"])
    cls = get(rec, spec["class"])
    per, reasons = {}, []
    for m in cells["margin_order"]:
        key = spec["label_key"].format(m=m)
        v = get(labels, [key]) if isinstance(labels, dict) else MISSING
        why = get(rec, [p.format(m=m) for p in spec["reason"]])
        c = get(cls, [m]) if isinstance(cls, dict) else MISSING
        per[m] = dict(label=shown(v), reason=shown(why), primary_class=shown(c))
        if v != "interior":
            reasons.append(f"primary/{m}:lo is {shown(v)!r}" + (f" ({why})" if has(why) else "")
                           + ("" if has(v) else f"; primary's class at {m} is {shown(c)!r}"))
    iso = isolation_failed(rec, cells["run"]["setting"])
    if iso:
        reasons.append(f"the isolation audit failed ({', '.join(iso)}): the record's labels are unverified")
    return dict(id="CC-6", status="fail" if reasons else "pass", reasons=reasons, flags=[], detail=per)


def isolation_failed(rec, setting):
    """Where the record's isolation audit reads false (top level, the setting); empty when none does."""
    return [where for where, path in (("isolation", ["isolation", "ok"]),
                                      (f"settings.{setting}.isolation", ["settings", setting, "isolation", "ok"]))
            if get(rec, path) is False]


def cc10(rec, written, ver, verify_given):
    reasons, flags = [], []
    union = written["union"]
    notv = [p for p in union if p not in ver]
    badv = [p for p in union if p in ver and not all(v["ok"] for v in ver[p])]
    mixed = [p for p in union if p in ver and len({v["ok"] for v in ver[p]}) > 1]
    if not verify_given:
        reasons.append("no separate-process verify output given (--verify-json)")
    if notv:
        reasons.append(f"{len(notv)} written certificate(s) not in the separate verify output")
    if badv:
        reasons.append(f"{len(badv)} written certificate(s) failed the separate verify")
    if written["only_in_record"] or written["only_on_disk"]:
        flags.append(f"the record's list and the disk differ: {len(written['only_in_record'])} only in the record, "
                     f"{len(written['only_on_disk'])} only on disk (the union is checked)")
    if not union:
        flags.append("no certificate written")
    inproc = [] if rec is None else [dict(cert=v.get("cert"), ok=v.get("ok"), error=v.get("error"))
                                     for v in rec.get("verify") or [] if not v.get("ok")]
    void_list = [] if rec is None else shown(get(rec, ["settings", "documented", "void"]))
    extra = sorted(p for p in ver if p not in set(union))
    return dict(id="CC-10", status="fail" if reasons else "pass", reasons=reasons, flags=flags,
                detail=dict(n_written=len(union), n_record=len(written["record"]), n_disk=len(written["disk"]),
                            only_in_record=written["only_in_record"], only_on_disk=written["only_on_disk"],
                            not_verified=notv, failed=badv, mixed_results=mixed, in_process_failed=inproc,
                            record_void_list=void_list, verified_but_not_written=extra))


# ---------------------------------------------------------------------------------------------------- claim rule
def claim_lines(rec, cells, hard=(), label_backers=None, cell_defects=None):
    """Default 24 as frozen, and with addendum 5's 2B line. Each condition is True, False or None (unknown); a line
    is 'in' when all hold, 'out' when one fails, otherwise 'unknown'. A setup defect of the run (``hard``: the record
    does not answer the frozen DB row) or a checklist defect of the cell that reads the same label (``cell_defects``)
    makes both lines 'unknown', with the defect named. The label counts only behind primary's class at power 0.10 read
    as the cells read it (void or missing: unknown; not NI: out), and only when no certificate behind it failed or
    is missing from the separate verify (``label_backers``). No margins, no closeness (addendum 5)."""
    cr = cells["claim_rule"]
    lab, why = get(rec, cr["label"]), get(rec, cr["label_reason"])
    dep = get(rec, cr["dependence"])
    run = cells["run"]
    m1 = overrides_match(get(rec, cr["overrides"]), run["overrides"])
    m2 = overrides_match(get(rec, cr["overrides_setting"]), run["overrides"])
    band = True if (m1 is True and m2 is True) else None
    g = get(rec, cr["gate_class"])
    flags = []
    if not has(g):
        interior, itxt = None, "unknown: primary's class at power 0.10 is not in the record"
    elif g == "void":
        interior, itxt = None, ("unknown: primary's class at power 0.10 is void in the record (a certificate behind "
                                "it failed its verification)")
    elif g != NI:
        interior, itxt = False, f"not labelled: primary's class at power 0.10 is {g}, not NI"
        if has(lab):
            flags.append(f"a label is recorded ({lab!r}) although primary's class at power 0.10 is {g}")
    elif not has(lab):
        interior, itxt = None, "unknown: primary's class at power 0.10 is NI but no label is recorded"
    elif lab == "void":
        interior, itxt = None, ("unknown: the label is void in the record (a certificate behind it failed its "
                                "verification)")
    elif lab == "interior":
        interior, itxt = True, "interior"
    else:
        interior, itxt = False, f"{lab}" + (f" ({why})" if has(why) else "")
    lb = label_backers if label_backers is not None else []
    bad = [os.path.basename(b["cert"]) for b in lb if b["verify"] is False]
    unv = [os.path.basename(b["cert"]) for b in lb if b["verify"] is None]
    if interior is True and (bad or unv):
        parts = ([f"failed the separate verify {bad}"] if bad else []) + \
                ([f"is not in the separate verify output {unv}"] if unv else [])
        interior, itxt = None, ("interior in the record, but a certificate behind it " + " and ".join(parts)
                                + ", so unknown (CC-10; checklist item 1)")
    elif interior is True and label_backers is not None and not lb:
        flags.append("no certificate written by the run backs the label (checklist item 1)")
    conds = dict(interior=(interior, f"{cr['label_key']} is {itxt}"),
                 band=(band, "the run is at the grid-code band with print slip" if band else
                       "unknown: the run is not recorded at the claim's reading (grid-code band, print slip)"))

    def flag(name, want_false=True):
        if interior is not True:
            return None, "n/a (the label is not established as interior)"
        if not isinstance(dep, dict):
            return None, "unknown: label_dependence has no entry for the label"
        nw = dep.get("n_worlds", MISSING)
        if nw is MISSING or nw is None:
            return None, f"unknown: n_worlds is not recorded, so no world behind the label is shown ({name})"
        if num(nw) is None or num(nw) == 0:
            return None, f"unknown: n_worlds is {nw!r}, so no interior world behind the label was checked ({name})"
        v = dep.get(name, MISSING)
        if v is MISSING:
            return None, f"unknown: {name} is not recorded"
        if v is None:
            return None, f"unknown: {name} is None (a world's value was not computed)"
        if not isinstance(v, bool):
            return None, f"unknown: {name} is {v!r}"
        return (not v) if want_false else v, f"{name} {str(v).lower()}"

    conds["not_iso_reading_dependent"] = flag("iso_reading_dependent")
    conds["not_slip_dependent"] = flag("slip_dependent")
    conds["meets_claim_2b"] = flag("fails_claim_2b")
    overriding = [f"setup defect: {d}" for d in hard or ()]
    overriding += [f"the checklist found a defect in {cr['reads_cell']}, the cell that reads this label (item "
                   f"{x['item']}: {x['note']})" for x in cell_defects or ()]

    def line(keys, title):
        vals = [conds[k][0] for k in keys]
        applicable = [conds[k] for k in keys if not str(conds[k][1]).startswith("n/a")]
        if overriding:
            res = "unknown"
        elif any(v is False for v in vals):
            res = "out"
        elif any(v is None for v in vals):
            res = "unknown"
        else:
            res = "in"
        text = "; ".join(t for _, t in applicable) or conds["interior"][1]
        if overriding:
            text = "unknown: " + "; ".join(overriding) + " (the conditions are not read as an answer)"
        return dict(title=title, result=res, conditions={k: dict(value=conds[k][0], text=conds[k][1]) for k in keys},
                    text=text)

    out = dict(frozen=line(["interior", "band", "not_iso_reading_dependent", "not_slip_dependent"],
                           "(1) as frozen (Default 24)"),
               addendum5=line(["interior", "band", "not_slip_dependent", "meets_claim_2b"],
                              "(2) with addendum 5's 2B line"),
               overridden_by=overriding, flags=flags, label_backers=lb,
               printed_refs=printed_ref_facts(get(rec, cr["printed_refs"])),
               labeller_text=shown(get(rec, cr["labeller_text"])), dependence=shown(dep))
    return out


def printed_ref_facts(pr):
    """The point line (2) is read at (addendum 5: the printed BEP row, read from the documents exactly as printed;
    the labeller's documented.printed_refs): per unit flow m3/h, head m, efficiency % and P2 W (P2 is not printed:
    the code's p2_max, LABELLER.md 7.15), and the units with no printed row (None). Facts only; no margin."""
    if pr is MISSING or pr is None:
        return dict(points=None, units_without_printed_row=None,
                    note="printed_refs is not recorded (a record from before the guarantee-point change)")
    if not isinstance(pr, dict):
        return dict(points=pr, units_without_printed_row=None, note=f"printed_refs is not a map: {pr!r}")
    return dict(points=pr, units_without_printed_row=sorted(u for u, v in pr.items() if v is None),
                note="P2 is not printed in the documents; it is the code's p2_max (LABELLER.md 7.15)")


def fmt_printed_refs(p):
    if not isinstance(p.get("points"), dict):
        return p.get("note") or "not recorded"

    def f(v):
        x = num(v)
        return "?" if x is None else f"{x:.6g}"

    parts = []
    for u, v in sorted(p["points"].items()):
        if isinstance(v, dict):
            parts.append(f"{u} flow {f(v.get('q_m3h'))} m3/h, head {f(v.get('h_m'))} m, efficiency "
                         f"{f(v.get('eta_pct'))} %, P2 {f(v.get('p2_w'))} W (the code's p2_max, not printed)")
        elif v is None:
            parts.append(f"{u} None (no printed row)")
        else:
            parts.append(f"{u} {v!r}")
    none = p.get("units_without_printed_row") or []
    return "; ".join(parts) + f". Units with no printed row: {none if none else 'none'}"


# ------------------------------------------------------------------------------------------------ item 17 facts
def step0_entries(dirs, inputs):
    out = []
    for d in dirs or []:
        p = os.path.join(d, "recheck.jsonl")
        if not os.path.exists(p):
            inputs["missing"].append(f"step-0 recheck.jsonl in {d}")
            continue
        objs, bad = read_jsonl_strict(p)
        if bad:
            inputs["notes"].append(f"{p}: unreadable lines {bad}")
        out += [o for _, o in objs if isinstance(o, dict) and "cert" in o]
    return out


def run_folder_of(path):
    """The run folder a certificate was written in: the path component just before its last 'certs' component
    (`<runs>/<run folder>/certs/<draw>/<name>.json`); None when the path has no 'certs' component."""
    parts = _norm(path).split("/")
    idx = [i for i, p in enumerate(parts) if p == "certs"]
    return parts[idx[-1] - 1] if idx and idx[-1] > 0 else None


def allowed_import(path, folders):
    """Design 4.2 / the DB row: a D1 certificate from 10-08 or stage A; no band-refit, trade or smoke certificate."""
    return run_folder_of(path) in folders and not os.path.basename(_norm(path)).startswith("trade-")


def import_facts(rec, cells, step0, certs, step0_given):
    """Checklist item 17's facts: each import names its source certificate and sha256, was a member at step 0, and
    carries the source row's forced, source and sides. Facts only; a person judges the item."""
    run = cells["run"]
    folders = {f.lower() for f in run["imports"]["source_folders"]}
    band = run["imports"]["step0_band"]
    imports = get(rec, ["settings", "documented", "documented", "imports"])
    imports = imports if isinstance(imports, list) else []
    given = get(rec, ["documented", "import_certs"])
    given = [_norm(p) for p in given] if isinstance(given, list) else []
    hyps = get(rec, ["settings", "documented", "hypotheses"])
    hyps = hyps if isinstance(hyps, list) else []
    s0 = {_norm(e["cert"]): e for e in step0}
    rows = []
    for e in imports:
        f = e.get("file")
        sha = e.get("sha256")
        fn = _norm(f) if f else None
        src = load_json(f) if f and os.path.exists(f) else None
        disk_sha = sha256_file(f) if f and os.path.exists(f) else None
        src_forced = None if src is None else bool(src.get("forced"))
        src_source = None if src is None else (src.get("source") or "")
        src_sides = None if src is None else src.get("sides")
        # the import's own row and certificate: start 'imp<sha12>' (fit_from_cert). Rows and certificates derived from
        # it (projections, stage-2 '+leaf', refits, twins, the fill twin, band rows) carry the same sha but may have
        # other sides by construction: listed apart, never compared.
        own = "imp" + sha[:12] if sha else None
        tagged_rows = [h for h in hyps if isinstance(h, dict) and sha and h.get("imported") == sha[:12]]
        tagged_certs = [(p, c) for p, c in certs.items() if isinstance(c, dict) and sha
                        and (c.get("imported_from") or {}).get("sha256") == sha]
        own_rows = [h for h in hyps if isinstance(h, dict) and own and h.get("start") == own]
        own_certs = [(p, c) for p, c in certs.items() if isinstance(c, dict) and own
                     and get(c, ["search", "start"]) == own]
        row_sides = [h.get("sides") for h in own_rows]
        cert_sides = [c.get("sides") for _, c in own_certs]
        derived_rows = [dict(hid=h.get("hid"), start=h.get("start"), sides=h.get("sides"))
                        for h in tagged_rows if h.get("start") != own]
        derived_certs = [dict(cert=p, start=shown(get(c, ["search", "start"])), sides=c.get("sides"))
                         for p, c in tagged_certs if get(c, ["search", "start"]) != own]
        seen_sides = [s for s in row_sides + cert_sides if s is not None]
        absent = ("the import's own row (start " + str(own) + ") is not among the record's hypotheses (the list "
                  "keeps the lowest-KL rows, one per hypothesis, verdict, pilot and membership; a row derived from "
                  "the import can hide it)") if own and e.get("status") == "imported" and not own_rows else ""
        st = s0.get(fn) if fn else None
        mem = None if st is None else get(st, ["membership", band, "member"])
        rows.append(dict(
            file=f, status=e.get("status"), reason=e.get("reason"),
            names_file_and_sha256=bool(f) and bool(sha),
            sha256_matches_file_now=None if disk_sha is None or not sha else disk_sha == sha,
            member_at_step0_0p05=(None if not step0_given else (shown(mem) if st is not None else "not in step 0")),
            run_folder=run_folder_of(fn) if fn else None,
            allowed_source=bool(fn) and allowed_import(fn, folders),
            forced=dict(record=e.get("forced"), source_certificate=src_forced,
                        equal=None if src is None or "forced" not in e else bool(e.get("forced")) == src_forced),
            source=dict(record=e.get("source"), source_certificate=src_source,
                        equal=None if src is None or "source" not in e else (e.get("source") or "") == src_source),
            sides=dict(source_certificate=src_sides, import_rows=row_sides, import_certificates=cert_sides,
                       own_start=own, own_row_in_record=bool(own_rows),
                       derived_rows=derived_rows, derived_certificates=derived_certs,
                       equal=(None if src_sides is None or not seen_sides
                              else all(s == src_sides for s in seen_sides)),
                       note="; ".join(x for x in (
                           "the source certificate records no sides (a 10-08 certificate)" if src is not None
                           and src_sides is None else "",
                           absent,
                           "no own row or own certificate of this import is in the record" if not seen_sides
                           and e.get("status") == "imported" else "",
                           f"{len(derived_rows)} derived row(s) and {len(derived_certs)} derived certificate(s) "
                           "carry the import's sha (listed, not compared)" if derived_rows or derived_certs else "")
                           if x)),
            roles=e.get("roles"), source_setting=e.get("setting")))
    expected = None
    if step0_given:
        d1 = run["draw_id"]
        expected = sorted(_norm(x["cert"]) for x in step0
                          if x.get("draw_id") == d1 and allowed_import(x["cert"], folders)
                          and get(x, ["membership", band, "member"]) is True)
    listed = sorted({_norm(e["file"]) for e in imports if e.get("file")})
    return dict(imports=rows, import_certs_given=given,
                expected_from_step0=expected,
                missing_from_run=None if expected is None else sorted(set(expected) - set(given)),
                not_expected=None if expected is None else sorted(set(given) - set(expected)),
                given_but_no_import_entry=sorted(set(given) - set(listed)),
                n_imported=sum(1 for e in imports if e.get("status") == "imported"),
                n_refused=sum(1 for e in imports if e.get("status") == "refused"))


# ---------------------------------------------------------------------------------------------------------- tally
def tally(cells):
    scored = [c for c in cells if c["status"] in ("hit", "miss")]
    by = {b: [0, 0] for b in BANDS}
    for c in scored:
        b = band_of(c["conf"])
        by[b][0] += c["status"] == "hit"
        by[b][1] += 1
    brier = sum((c["conf"] - (c["status"] == "hit")) ** 2 for c in scored) / len(scored) if scored else None
    return dict(hits=sum(c["status"] == "hit" for c in scored), scored=len(scored), by_band=by, brier=brier,
                void=[[c["id"], c.get("why", "")] for c in cells if c["status"] == "void"])


def da_cells_from_score(path, cells, inputs):
    """Stage DA's cells from its score JSON, checked against the nine expected ids and confidences; a missing one is
    listed as void ("not in the DA score file"), never dropped."""
    if not path:
        inputs["missing"].append("--da-score not given: the combined DA+DB tally is not computed")
        return None, []
    if not os.path.exists(path):
        inputs["missing"].append(f"DA score file {path}")
        return None, []
    rep = load_json(path)
    if not isinstance(rep, dict) or not isinstance(rep.get("cells"), list):
        inputs["missing"].append(f"DA score file {path} has no cells list")
        return None, []
    got = {c.get("id"): c for c in rep["cells"] if isinstance(c, dict)}
    out, flags = [], []
    for e in cells["da_cells"]:
        c = got.get(e["id"])
        if c is None:
            out.append(dict(id=e["id"], stage="DA", conf=e["conf"], status="void",
                            why="not in the DA score file", category="not computed"))
            continue
        if abs(float(c.get("conf", -1)) - e["conf"]) > 1e-12:
            flags.append(f"{e['id']}: confidence {c.get('conf')} in the DA score, {e['conf']} frozen")
        st = c.get("status")
        out.append(dict(id=e["id"], stage="DA", conf=e["conf"], status=st if st in ("hit", "miss", "void") else "void",
                        why=c.get("why", "") if st in ("hit", "miss", "void") else f"unknown status {st!r}"))
    extra = sorted(set(got) - {e["id"] for e in cells["da_cells"]})
    if extra:
        flags.append(f"cells in the DA score file that the frozen DA list does not hold: {extra}")
    return out, flags


def tallies(db_cells, da_cells, not_blind):
    def wo(cs):
        return [c for c in cs if row_of(c["id"]) not in not_blind]

    out = dict(DB=tally(db_cells), DB_without_PD11_PD12=tally(wo(db_cells)))
    if da_cells is not None:
        out.update(DA=tally(da_cells), DA_without_PD11_PD12=tally(wo(da_cells)),
                   total_DA_DB=tally(da_cells + db_cells), total_DA_DB_without_PD11_PD12=tally(wo(da_cells + db_cells)))
    return out


# ----------------------------------------------------------------------------------------------------------- main
def score(cells, record=None, draw_id=None, verify_json=None, certs_dir=None, run_json=None, step0=None,
          da_score=None, defects=None, stage_not_run=False):
    inputs = dict(missing=[], notes=[], verify_files=[])
    draw_id = draw_id or cells["run"]["draw_id"]
    rec, no_rec, rec_facts = load_record(record, draw_id, stage_not_run, inputs)
    folder = os.path.dirname(record) if record else None
    if certs_dir is None and folder is not None and not stage_not_run:
        certs_dir = os.path.join(folder, "certs")
    if run_json is None and folder is not None and not stage_not_run:
        run_json = os.path.join(folder, "run.json")
    run_objs = read_run_json(run_json, inputs) if (rec is not None) else []
    hard, soft, setup = record_checks(rec, cells, run_objs) if rec is not None else ([], [], {})
    written = written_certificates(rec, certs_dir if not stage_not_run else None, inputs)
    if not verify_json and not stage_not_run:
        inputs["missing"].append("--verify-json not given: CC-10 fails")
    ver = verify_index(verify_json, inputs)
    certs = cert_index(written["union"])
    ctx = dict(rec=rec, no_record=no_rec, hard=hard, certs=certs, ver=ver, setting=cells["run"]["setting"])
    dfx = load_defects(defects, {c["id"] for c in cells["cells"]}, inputs)
    res = []
    for c in cells["cells"]:
        r = eval_cell(c, ctx)
        r.update(id=c["id"], stage=c["stage"], conf=c["conf"], predicted=c["predicted"])
        res.append(r)
    apply_defects(res, dfx)
    if rec is None:
        why = no_rec[0]
        ccs = [dict(id=i, status="not evaluated", reasons=[why], flags=[], detail=None)
               for i in ("CC-5", "CC-6")]
        ccs.append(cc10(None, written, ver, bool(verify_json)) if written["union"] else
                   dict(id="CC-10", status="not evaluated", reasons=[why], flags=[], detail=None))
        claim = dict(not_reported=why)
        imports = None
    else:
        ccs = [cc5(rec, cells, ctx), cc6(rec, cells), cc10(rec, written, ver, bool(verify_json))]
        cr = cells["claim_rule"]
        claim = claim_lines(rec, cells, hard, label_backers=backers(cr["label_key"], None, certs, ver),
                            cell_defects=dfx.get(cr["reads_cell"]))
        step0_list = step0_entries(step0, inputs) if step0 else []
        if not step0:
            inputs["missing"].append("--step0 not given: item 17's step-0 membership and the expected import list "
                                     "are not checked")
        imports = import_facts(rec, cells, step0_list, certs, bool(step0))
    da, da_flags = da_cells_from_score(da_score, cells, inputs)
    rep = dict(stage="DB", cells_file_note=cells["note"], record=rec_facts, setup=setup, setup_defects=hard,
               setup_flags=soft, cells=res, construction=ccs, claim_rule=claim, item17_imports=imports,
               tally=tallies(res, da, set(cells["not_blind_rows"])), da_cells=da, da_flags=da_flags, inputs=inputs,
               written_certificates=written)
    return rep


def fmt_tally(t):
    bb = ", ".join(f"{b}: {t['by_band'].get(b, [0, 0])[0]}/{t['by_band'].get(b, [0, 0])[1]}" for b in BANDS)
    br = "n/a" if t["brier"] is None else f"{t['brier']:.4f}"
    return f"{t['hits']}/{t['scored']} hits ({bb}); Brier {br}; void {len(t['void'])}"


def fmt_verify(v):
    return "passed" if v is True else ("FAILED" if v is False else "not in the separate verify output")


def print_report(rep, out=sys.stdout):
    w = out.write
    w(f"Stage DB, record {rep['record'].get('file')} (draw {rep['record'].get('draw_id')}"
      f"{', line ' + str(rep['record']['line']) if rep['record'].get('line') else ''})\n")
    if rep["record"].get("note"):
        w(f"  note: {rep['record']['note']}\n")
    if rep["record"].get("unreadable_lines"):
        w(f"  unreadable record lines (not parsed, listed): {rep['record']['unreadable_lines']}\n")
    for d in rep["setup_defects"]:
        w(f"  SETUP DEFECT: {d}\n")
    for f in rep["setup_flags"]:
        w(f"  setup flag: {f}\n")
    w("Cells:\n")
    for r in rep["cells"]:
        obs = r.get("observed")
        if r["status"] == "void":
            extra = r.get("why", "")
        elif obs is not None:
            extra = f"observed {obs}" + (f" ({r['observed_reason']})" if r.get("observed_reason") else "")
        else:
            extra = r.get("note") or ""
        w(f"  {r['id']:16s} conf {r['conf']:.2f}  {r['status']:5s}  {extra}\n")
        for fl in r.get("flags") or []:
            w(f"  {'':16s} flag: {fl}\n")
        if "backers" in r:
            if not r["backers"]:
                w(f"  {'':16s} backers: none\n")
            for b in r["backers"]:
                w(f"  {'':16s} backer: {run_folder_of(b['cert']) or '?'}/{os.path.basename(b['cert'])} "
                  f"(roles {b.get('roles')}): separate verify {fmt_verify(b['verify'])}\n")
    w("Construction checks (never hits):\n")
    for c in rep["construction"]:
        w(f"  {c['id']:6s} {c['status']}" + (f": {'; '.join(c['reasons'])}" if c["reasons"] else "") + "\n")
        for fl in c.get("flags") or []:
            w(f"         flag: {fl}\n")
    w("  a failure is a defect (section 2 item 10): the stage stops until the owner is asked; affected cells go to "
      "--defects\n")
    w("Claim rule (reported, never scored; in or out only):\n")
    cr = rep["claim_rule"]
    if "not_reported" in cr:
        w(f"  not reported: {cr['not_reported']}\n")
    else:
        for k in ("frozen", "addendum5"):
            w(f"  {cr[k]['title']}: {cr[k]['result']} ({cr[k]['text']})\n")
            if k == "addendum5":
                w(f"      the line's point, from the documents as printed: {fmt_printed_refs(cr['printed_refs'])}\n")
        for b in cr.get("label_backers") or []:
            w(f"  backer of the label: {run_folder_of(b['cert']) or '?'}/{os.path.basename(b['cert'])}: separate "
              f"verify {fmt_verify(b['verify'])}\n")
        for fl in cr.get("flags") or []:
            w(f"  claim flag: {fl}\n")
    imp = rep["item17_imports"]
    if imp is not None:
        w(f"Imports (item 17 facts): {imp['n_imported']} imported, {imp['n_refused']} refused, "
          f"{len(imp['import_certs_given'])} given\n")
        if imp["expected_from_step0"] is not None:
            w(f"  expected from step 0: {len(imp['expected_from_step0'])}; missing from the run: "
              f"{imp['missing_from_run']}; not expected: {imp['not_expected']}\n")
        for e in imp["imports"]:
            w(f"  {e.get('run_folder') or '?'}/{os.path.basename(e['file'] or '?')}: {e['status']}"
              f"{' (' + str(e['reason']) + ')' if e.get('reason') else ''}; sha256 named {e['names_file_and_sha256']}, "
              f"matches file {e['sha256_matches_file_now']}; step-0 member {e['member_at_step0_0p05']}; allowed source "
              f"{e['allowed_source']}; forced equal {e['forced']['equal']}; source equal {e['source']['equal']}; "
              f"sides equal {e['sides']['equal']}{' - ' + e['sides']['note'] if e['sides']['note'] else ''}\n")
    w("Tally (section 2 item 11; void cells listed once per stage):\n")
    for k, t in rep["tally"].items():
        w(f"  {k:32s} {fmt_tally(t)}\n")
        if k in ("DB", "DA"):
            for cid, why in t["void"]:
                w(f"  {'':32s} void {cid}: {why}\n")
    for f in rep["da_flags"]:
        w(f"  DA flag: {f}\n")
    if rep["inputs"]["missing"] or rep["inputs"]["notes"]:
        w("Inputs missing or noted:\n")
        for m in rep["inputs"]["missing"]:
            w(f"  missing: {m}\n")
        for m in rep["inputs"]["notes"]:
            w(f"  note: {m}\n")


def _default(o):
    if o is MISSING:
        return None
    raise TypeError(type(o).__name__)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--cells", default=os.path.join(HERE, "cells-DB.json"))
    ap.add_argument("--record", default=None)
    ap.add_argument("--draw-id", default=None)
    ap.add_argument("--verify-json", nargs="+", default=[])
    ap.add_argument("--certs-dir", default=None)
    ap.add_argument("--run-json", default=None)
    ap.add_argument("--step0", nargs="+", default=[])
    ap.add_argument("--da-score", default=None)
    ap.add_argument("--defects", default=None)
    ap.add_argument("--stage-not-run", action="store_true")
    ap.add_argument("--json-out", default=None)
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--self-test-record",
                    default="D:/worldparts-data/labeller/runs/doconly-smoke-20261015-c/records.jsonl")
    a = ap.parse_args(argv)
    with open(a.cells, encoding="utf-8") as fh:
        cells = json.load(fh)
    if a.self_test:
        return self_test(cells, a.self_test_record)
    rep = score(cells, a.record, a.draw_id, a.verify_json, a.certs_dir, a.run_json, a.step0, a.da_score, a.defects,
                a.stage_not_run)
    print_report(rep)
    if a.json_out:
        with open(a.json_out, "w", encoding="utf-8", newline="\n") as fh:
            json.dump(rep, fh, indent=1, default=_default)
    return 0


# ------------------------------------------------------------------------------------------------------ self-test
def _kl_keys(obj):
    """Keys that name a KL anywhere in a JSON tree (the claim lines carry none: addendum 5's rule for lines)."""
    if isinstance(obj, dict):
        return [k for k in obj if "kl" in str(k).lower()] + [x for v in obj.values() for x in _kl_keys(v)]
    if isinstance(obj, list):
        return [x for v in obj for x in _kl_keys(v)]
    return []


def _skeleton():
    return dict(schema="labeller-record/1", label="", draw=dict(id=""), sub_minimum=dict(on=True), documented={},
                settings=dict(documented=dict(setting="documented", documented={})), verify=[], isolation=dict(ok=True))


def _base(smoke):
    rec = None
    if smoke and os.path.exists(smoke):
        with open(smoke, encoding="utf-8-sig") as fh:
            for ln in fh:
                if ln.strip():
                    rec = json.loads(ln)
                    break
    src = "smoke record " + smoke if rec is not None else "built-in skeleton (no smoke record found)"
    rec = copy.deepcopy(rec if rec is not None else _skeleton())
    return rec, src


def _synth(base, margins):
    """A DB-shaped record from the smoke record's structure: D1's id, the frozen overrides, and clean slates for the
    fields the scorer reads (classes, labels, threshold cells, families, label_dependence, certificates)."""
    rec = copy.deepcopy(base)
    rec["draw"]["id"] = D1_DEFAULT
    rec["label"] = "synthetic self-test record (not a run); predictions frozen c9cb216"
    rec["sub_minimum"]["on"] = True
    ov = {"dol_band": 0.05, "slip": "print"}
    rec["documented"] = dict(on=True, sha256="0" * 64, overrides=dict(ov), band_role="second answers",
                             slip_reading="print", open_rows="A(a)", import_certs=[])
    rec["isolation"] = dict(ok=True)
    rec["verify"] = []
    s = rec["settings"]["documented"]
    s.setdefault("documented", {})
    s["documented"].update(overrides=dict(ov), band_role="second answers", slip_reading="print", open_rows="A(a)",
                           imports=[], label_dependence={})
    s["isolation"] = dict(ok=True)
    s["readings"] = {rd: dict(cls={m: NI for m in margins}, kl_overlapping=0.0)
                     for rd in ("main", "primary", "unforced", "own_search")}
    s["kl_overlapping"] = 0.0
    s["class"] = {m: NI for m in margins}
    s["labels"] = {}
    s["threshold"] = dict(readings={rd: dict(labels={}) for rd in ("main", "primary", "unforced", "own_search")},
                          cpu_s=1.0, cap_s=600.0, second_pass=False)
    s["families"] = {}
    s["certificates"] = []
    s["hypotheses"] = []
    s["band"] = [dict(fault="wrong_impeller_or_trim"), dict(fault="air_entrainment")]
    s["fill_twin"] = dict(built=True)
    s.pop("void", None)
    return rec


def _lab(rec, rd, m, b, label, reason="r", fams=None, within=None):
    s = rec["settings"]["documented"]
    s["labels"][f"{rd}/{m}:{b}"] = label
    fams = fams or {}
    s["threshold"]["readings"].setdefault(rd, dict(labels={}))["labels"][f"{m}:{b}"] = dict(
        label=label, reason=reason, families={k: list(v) for k, v in fams.items()},
        within=sorted(fams.keys() if within is None else within))
    for fk, v in fams.items():
        s["families"].setdefault(fk, dict(distractor_only=False, labels={}))["labels"][f"{rd}/{m}:{b}"] = v[0]


def _all_hit(base, margins):
    rec = _synth(base, margins)
    for m in margins:
        _lab(rec, "primary", m, "hi", "interior", "an interior world within the margin",
             fams={"wrong_impeller_or_trim": ["interior", "x"], "air_entrainment": ["threshold_tie", "y"]})
        _lab(rec, "primary", m, "lo", "interior", "an interior world within the margin",
             fams={"wrong_impeller_or_trim": ["interior", "x"]})
        _lab(rec, "own_search", m, "hi", "interior", "an interior world within the margin",
             fams={"wrong_impeller_or_trim": ["interior", "x"]})
    rec["settings"]["documented"]["documented"]["label_dependence"] = {
        "primary/power_0.10:hi": dict(n_worlds=1, slip_dependent=False, iso_reading_dependent=False,
                                      fails_claim_2b=False)}
    return rec


def _write_run(tmp, name, rec, certs=None, verify=None, run_argv=True, records=True, extra_lines=()):
    d = os.path.join(tmp, name)
    os.makedirs(os.path.join(d, "certs", "0bc65c2_dev_ops-f3-002_a000"), exist_ok=True)
    paths = []
    for fn, body in (certs or {}).items():
        p = os.path.join(d, "certs", "0bc65c2_dev_ops-f3-002_a000", fn)
        with open(p, "w", encoding="utf-8", newline="\n") as fh:
            json.dump(body, fh)
        paths.append(_norm(p))
    if rec is not None:
        rec = copy.deepcopy(rec)
        listed = rec["settings"]["documented"].get("certificates")
        if listed == "ALL":
            rec["settings"]["documented"]["certificates"] = list(paths)
    if records and rec is not None:
        with open(os.path.join(d, "records.jsonl"), "w", encoding="utf-8", newline="\n") as fh:
            for ln in extra_lines:
                fh.write(ln + "\n")
            fh.write(json.dumps(rec) + "\n")
    if run_argv:
        argv = ["labeller.py", "--draw", "x", "--setting", "documented", "--sub-minimum", "on", "--budget", "30",
                "--band", "documented:wrong_impeller_or_trim:0:9:0.25", "--band", "documented:air_entrainment:0:6:0.25",
                "--doc-override", "dol_band=0.05", "--doc-override", "slip=print"]
        with open(os.path.join(d, "run.json"), "w", encoding="utf-8", newline="\n") as fh:
            fh.write(json.dumps(dict(argv=argv)) + "\n")
    vp = None
    if verify is not None:
        vp = os.path.join(tmp, name + "-verify.json")
        with open(vp, "w", encoding="utf-8", newline="\n") as fh:
            for p in paths:
                ok = verify.get(os.path.basename(p), True)
                if ok is None:
                    continue
                fh.write(json.dumps(dict(cert=p, ok=ok, diffs={}), indent=1) + "\n")
            fh.write(json.dumps(dict(verified=len(paths), failed=0)) + "\n")
    return os.path.join(d, "records.jsonl"), vp


def self_test(cells, smoke):
    margins = cells["margin_order"]
    base, src = _base(smoke)
    checks = []

    def check(name, cond, info=""):
        checks.append((name, bool(cond)))
        print(f"  {'PASS' if cond else 'FAIL'}  {name}" + (f"  [{info}]" if (info and not cond) else ""))

    def st(rep):
        return {r["id"]: r["status"] for r in rep["cells"]}

    def cat(rep, cid):
        return next(r.get("category") for r in rep["cells"] if r["id"] == cid)

    def ccs(rep):
        return {c["id"]: c["status"] for c in rep["construction"]}

    print(f"self-test: synthetic records built from the {src}")
    cert_ok = dict(roles=["interior-hi"], backs_labels=["primary/power_0.10:hi"], backs_family_labels=[],
                   sides=[["throttled_valve", "counted"], ["wrong_impeller_or_trim", "counted"]])
    with tempfile.TemporaryDirectory(prefix="doconly-db-selftest-") as tmp:
        # 0. format: the smoke record's own structure (old code: no fails_claim_2b, no printed_refs), with only its
        #    draw id and overrides set to DB's, parses end to end. Not a score.
        fmt = copy.deepcopy(base)
        fmt.setdefault("draw", {})["id"] = D1_DEFAULT
        for blk in (fmt.setdefault("documented", {}),
                    fmt.setdefault("settings", {}).setdefault("documented", {}).setdefault("documented", {})):
            blk["overrides"] = {"dol_band": 0.05, "slip": "print"}
        rp, vp = _write_run(tmp, "format", fmt, verify={})
        try:
            rep = score(cells, rp, verify_json=[vp])
            ok = len(rep["cells"]) == 6 and all(r["status"] in ("hit", "miss", "void") for r in rep["cells"])
            check("format: the smoke structure scores without error (6 cells, no setup defect)",
                  ok and not rep["setup_defects"], (st(rep), rep["setup_defects"]))
            print(f"        format test (not a score): {st(rep)}; CC {ccs(rep)}; claim "
                  f"{rep['claim_rule']['frozen']['result']} / {rep['claim_rule']['addendum5']['result']}")
        except Exception as e:  # noqa: BLE001
            check("format: the smoke structure scores without error", False, f"{type(e).__name__}: {e}")

        # 1. every cell a hit; CC-5, CC-6, CC-10 pass; both claim lines in
        rec = _all_hit(base, margins)
        rec["settings"]["documented"]["certificates"] = "ALL"
        rp, vp = _write_run(tmp, "allhit", rec, certs={"documented-interior-hi-a.json": cert_ok,
                                                        "documented-w-hat-b.json": dict(roles=["w-hat"])},
                            verify={})
        rep = score(cells, rp, verify_json=[vp])
        check("hit: PD-2 x3, PD-3, PD-4.1 (trim interior), PD-4.2 (air a tie)",
              all(v == "hit" for v in st(rep).values()), st(rep))
        check("CC-5 pass (main NI x3, KL_o 0)", ccs(rep)["CC-5"] == "pass", rep["construction"][0])
        check("CC-6 pass (primary lo interior x3)", ccs(rep)["CC-6"] == "pass", rep["construction"][1])
        check("CC-10 pass (record = disk, all verified ok)", ccs(rep)["CC-10"] == "pass", rep["construction"][2])
        check("claim (1) frozen: in", rep["claim_rule"]["frozen"]["result"] == "in", rep["claim_rule"]["frozen"])
        check("claim (2) addendum 5: in", rep["claim_rule"]["addendum5"]["result"] == "in",
              rep["claim_rule"]["addendum5"])
        check("backers: the interior-hi certificate is listed for PD-2.power_0.10 with its verify result",
              any(b["verify"] is True for b in rep["cells"][0]["backers"]), rep["cells"][0]["backers"])
        check("no setup defect or flag on a clean synthetic run", not rep["setup_defects"] and not rep["setup_flags"],
              (rep["setup_defects"], rep["setup_flags"]))

        # 2. misses on every branch of section 2 item 3 (and item 4's not-interior cell)
        rec = _all_hit(base, margins)
        s = rec["settings"]["documented"]
        _lab(rec, "primary", "power_0.10", "hi", "threshold_tie", "the twin lies within the margin",
             fams={"wrong_impeller_or_trim": ["threshold_tie", "t"]})                    # another label
        _lab(rec, "primary", "ln3", "hi", "undecided", "twin_failed",
             fams={"air_entrainment": ["interior", "i"], "wrong_impeller_or_trim": ["near_threshold", "n"]},
             within=["air_entrainment"])                                                   # undecided, not budget
        s["readings"]["primary"]["cls"]["ln10"] = NIT                                      # class not NI: no hi label
        del s["labels"]["primary/ln10:hi"]
        s["readings"]["own_search"]["cls"]["ln3"] = "absorbed"                             # class not NI
        del s["labels"]["own_search/ln3:hi"]
        s["readings"]["main"]["cls"]["ln10"] = NIT
        s["readings"]["main"]["kl_overlapping"] = "inf"
        s["kl_overlapping"] = "inf"
        _lab(rec, "primary", "ln3", "lo", "near_threshold", "twin_outside_margin")
        rec["settings"]["documented"]["certificates"] = "ALL"
        rp, vp = _write_run(tmp, "miss", rec, certs={"documented-a.json": dict(roles=["w-hat"]),
                                                      "documented-b.json": dict(roles=["w-hat"])},
                            verify={"documented-b.json": False})
        rep = score(cells, rp, verify_json=[vp])
        S = st(rep)
        check("miss: PD-2.power_0.10 another label (threshold_tie)", S["PD-2.power_0.10"] == "miss", S)
        check("miss: PD-2.ln3 undecided for a reason other than the budget", S["PD-2.ln3"] == "miss", S)
        check("miss (departure): PD-2.ln10 class NI(tol), so no hi label", S["PD-2.ln10"] == "miss", S)
        check("miss (departure): PD-3 own_search class absorbed, so no label", S["PD-3"] == "miss", S)
        check("miss (departure): PD-4.1 trim has no candidate within the margin", S["PD-4.1"] == "miss", S)
        check("miss: PD-4.2 the air family is interior", S["PD-4.2"] == "miss", S)
        check("CC-5 fail (main NI(tol) at ln10; KL_o inf)", ccs(rep)["CC-5"] == "fail", rep["construction"][0])
        check("CC-6 fail (primary lo ln3 near_threshold)", ccs(rep)["CC-6"] == "fail", rep["construction"][1])
        check("CC-10 fail (a certificate failed the separate verify)", ccs(rep)["CC-10"] == "fail",
              rep["construction"][2])
        check("claim (1) and (2): out (the label is a threshold tie)",
              rep["claim_rule"]["frozen"]["result"] == "out" and rep["claim_rule"]["addendum5"]["result"] == "out",
              rep["claim_rule"])

        # 3. "not interior" cell hits through no label: class not NI; no candidate; undecided (not budget)
        for k, (nm, mut) in enumerate((("class not NI at ln3", lambda r: r["settings"]["documented"]["readings"]["primary"]["cls"]
                         .__setitem__("ln3", "misfit_answer_changing")),
                        ("air has no candidate within the margin",
                         lambda r: _lab(r, "primary", "ln3", "hi", "interior", "x",
                                        fams={"wrong_impeller_or_trim": ["interior", "x"],
                                              "air_entrainment": ["interior", "x"]},
                                        within=["wrong_impeller_or_trim"])),
                        ("air undecided (twin_not_member)",
                         lambda r: _lab(r, "primary", "ln3", "hi", "interior", "x",
                                        fams={"wrong_impeller_or_trim": ["interior", "x"],
                                              "air_entrainment": ["undecided", "twin_not_member"]})))):
            rec = _all_hit(base, margins)
            mut(rec)
            rp, vp = _write_run(tmp, f"air-{k}", rec, verify={})
            rep = score(cells, rp, verify_json=[vp])
            check(f"hit (item 4): PD-4.2 when {nm}", st(rep)["PD-4.2"] == "hit", st(rep))
        rec = _all_hit(base, margins)
        _lab(rec, "primary", "ln3", "hi", "interior", "x", fams={"wrong_impeller_or_trim": ["interior", "x"],
                                                                 "air_entrainment": ["interior", "x"]},
             within=["wrong_impeller_or_trim"])
        rp, vp = _write_run(tmp, "air-flag", rec, verify={})
        rep = score(cells, rp, verify_json=[vp])
        check("flag: an interior label of a family outside 'within' is flagged, not scored",
              any("no candidate within the margin" in f for f in rep["cells"][5]["flags"]), rep["cells"][5])

        # 4. voids: budget (label and family), not computed, label void (defect), checklist defect
        rec = _all_hit(base, margins)
        s = rec["settings"]["documented"]
        _lab(rec, "primary", "power_0.10", "hi", "undecided", "budget",
             fams={"wrong_impeller_or_trim": ["undecided", "budget"]})
        del s["readings"]["primary"]["cls"]["ln3"]                                         # class not computed
        s["labels"]["primary/ln10:hi"] = "void"
        s["threshold"]["readings"]["primary"]["labels"]["ln10:hi"]["label"] = "void"
        s["labels_unverified"] = {"primary/ln10:hi": "interior"}
        _lab(rec, "own_search", "ln3", "hi", "undecided", "budget")
        rp, vp = _write_run(tmp, "void", rec, verify={})
        rep = score(cells, rp, verify_json=[vp])
        S = st(rep)
        check("void (budget): PD-2.power_0.10 undecided for the budget",
              S["PD-2.power_0.10"] == "void" and cat(rep, "PD-2.power_0.10") == "budget", rep["cells"][0])
        check("void (not computed): PD-2.ln3 class missing", S["PD-2.ln3"] == "void"
              and cat(rep, "PD-2.ln3") == "not computed", rep["cells"][1])
        check("void (defect): PD-2.ln10 label void in the record", S["PD-2.ln10"] == "void"
              and cat(rep, "PD-2.ln10") == "defect", rep["cells"][2])
        check("void (budget): PD-3 own_search undecided for the budget", S["PD-3"] == "void"
              and cat(rep, "PD-3") == "budget", rep["cells"][3])
        check("void (not computed): PD-4.x when the class at ln3 is missing",
              S["PD-4.1"] == "void" and S["PD-4.2"] == "void", (S, rep["cells"][4]))
        check("claim: undecided (budget) label is out on both lines",
              rep["claim_rule"]["frozen"]["result"] == "out" and rep["claim_rule"]["addendum5"]["result"] == "out",
              rep["claim_rule"])
        rec = _all_hit(base, margins)
        _lab(rec, "primary", "ln3", "hi", "interior", "x", fams={"wrong_impeller_or_trim": ["undecided", "budget"],
                                                                 "air_entrainment": ["undecided", "budget"]})
        rp, vp = _write_run(tmp, "void-fam", rec, verify={})
        dfp = os.path.join(tmp, "defects.csv")
        with open(dfp, "w", encoding="utf-8") as fh:
            fh.write("cell, item, note\nPD-2.ln10, 16, synthetic defect for the self-test\n")
        rep = score(cells, rp, verify_json=[vp], defects=dfp)
        S = st(rep)
        check("void (budget) in either direction: PD-4.1 and PD-4.2 family labels undecided for the budget",
              S["PD-4.1"] == "void" and S["PD-4.2"] == "void" and cat(rep, "PD-4.1") == "budget"
              and cat(rep, "PD-4.2") == "budget", (S, rep["cells"][4], rep["cells"][5]))
        check("void (defect from --defects): PD-2.ln10", S["PD-2.ln10"] == "void"
              and cat(rep, "PD-2.ln10") == "defect" and rep["cells"][2]["underlying"]["status"] == "hit",
              rep["cells"][2])

        # 5. missing record: no file, partial only, no line of the draw, two lines; --stage-not-run; setup defect
        rep = score(cells, os.path.join(tmp, "nowhere", "records.jsonl"), verify_json=[])
        check("void (stage not run): no record file", all(r["status"] == "void" and r["category"] == "stage not run"
                                                          for r in rep["cells"]), st(rep))
        check("CC-5, CC-6, CC-10 not evaluated without a record",
              all(v == "not evaluated" for v in ccs(rep).values()), ccs(rep))
        check("claim rule not reported without a record", "not_reported" in rep["claim_rule"], rep["claim_rule"])
        os.makedirs(os.path.join(tmp, "partial"), exist_ok=True)
        with open(os.path.join(tmp, "partial", "records.partial.json"), "w", encoding="utf-8") as fh:
            fh.write("{}")
        rep = score(cells, os.path.join(tmp, "partial", "records.jsonl"), verify_json=[])
        check("void (run failed to finish): only records.partial.json",
              all(r["category"] == "run failed to finish" for r in rep["cells"]), rep["cells"][0])
        other = _all_hit(base, margins)
        other["draw"]["id"] = "head/somewhere/else"
        rp, vp = _write_run(tmp, "otherdraw", other, verify={}, extra_lines=['{"truncated": '])
        rep = score(cells, rp, verify_json=[vp])
        check("void (run failed to finish): no line of D1 (another draw, a truncated line listed)",
              all(r["category"] == "run failed to finish" for r in rep["cells"])
              and rep["record"]["unreadable_lines"] == [1], (rep["cells"][0], rep["record"]))
        rec = _all_hit(base, margins)
        rp, vp = _write_run(tmp, "twolines", rec, verify={},
                            extra_lines=[json.dumps(_synth(base, margins))])
        rep = score(cells, rp, verify_json=[vp])
        check("two lines of D1: the last is scored and noted", all(v == "hit" for v in st(rep).values())
              and "the last" in rep["record"].get("note", ""), rep["record"])
        rep = score(cells, rp, verify_json=[vp], stage_not_run=True)
        check("void (stage not run): --stage-not-run", all(r["category"] == "stage not run" for r in rep["cells"]),
              st(rep))
        rec = _all_hit(base, margins)
        rec["documented"]["overrides"] = {"dol_band": 0.5, "slip": "print"}
        rec["settings"]["documented"]["documented"]["overrides"] = {"dol_band": 0.5, "slip": "print"}
        rp, vp = _write_run(tmp, "wrongband", rec, verify={})
        rep = score(cells, rp, verify_json=[vp])
        check("void (defect): overrides not dol_band=0.05 slip=print",
              all(r["category"] == "defect" for r in rep["cells"]) and rep["setup_defects"], rep["setup_defects"])
        check("claim: unknown on both lines, the setup defect named, when the run is not at the grid-code band with "
              "print slip",
              rep["claim_rule"]["frozen"]["result"] == "unknown" and rep["claim_rule"]["addendum5"]["result"] ==
              "unknown" and "setup defect" in rep["claim_rule"]["frozen"]["text"], rep["claim_rule"])
        rec = _all_hit(base, margins)
        rec["label"] = "no freeze commit named"
        rp, _ = _write_run(tmp, "softflag", rec, verify=None, run_argv=False)
        rep = score(cells, rp, verify_json=[])
        check("soft setup flags (label, run.json) void nothing", all(v == "hit" for v in st(rep).values())
              and len(rep["setup_flags"]) >= 2, rep["setup_flags"])
        check("CC-10 fails without --verify-json", ccs(rep)["CC-10"] == "fail", rep["construction"][2])

        # 6. CC-10: disk and record differ; a certificate missing from the verify output
        rec = _all_hit(base, margins)
        rp, vp = _write_run(tmp, "cc10", rec, certs={"documented-a.json": dict(roles=["w-hat"]),
                                                      "documented-b.json": dict(roles=["w-hat"])},
                            verify={"documented-b.json": None})
        lines, _ = read_jsonl_strict(rp)
        r0 = lines[-1][1]
        r0["settings"]["documented"]["certificates"] = [
            _norm(os.path.join(tmp, "cc10", "certs", "0bc65c2_dev_ops-f3-002_a000", "documented-a.json")),
            _norm(os.path.join(tmp, "cc10", "certs", "0bc65c2_dev_ops-f3-002_a000", "documented-c.json"))]
        with open(rp, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(json.dumps(r0) + "\n")
        rep = score(cells, rp, verify_json=[vp])
        c10 = rep["construction"][2]
        check("CC-10 fail and the record/disk difference is listed both ways",
              c10["status"] == "fail" and len(c10["detail"]["only_in_record"]) == 1
              and len(c10["detail"]["only_on_disk"]) == 1 and len(c10["detail"]["not_verified"]) == 2, c10)

        # 7. claim-rule lines: the frozen and addendum-5 lines apart, and unknowns
        for k, (nm, dep, want) in enumerate((
                ("2B-reading-dependent only", dict(slip_dependent=False, iso_reading_dependent=True,
                                                   fails_claim_2b=False), ("out", "in")),
                ("fails the claim's 2B line only", dict(slip_dependent=False, iso_reading_dependent=False,
                                                        fails_claim_2b=True), ("in", "out")),
                ("slip-dependent", dict(slip_dependent=True, iso_reading_dependent=False, fails_claim_2b=False),
                 ("out", "out")),
                ("fails_claim_2b None", dict(slip_dependent=False, iso_reading_dependent=False, fails_claim_2b=None),
                 ("in", "unknown")),
                ("fails_claim_2b not recorded (old code)", dict(slip_dependent=False, iso_reading_dependent=False),
                 ("in", "unknown")),
                ("no label_dependence entry", None, ("unknown", "unknown")))):
            rec = _all_hit(base, margins)
            ld = rec["settings"]["documented"]["documented"]["label_dependence"]
            if dep is None:
                ld.clear()
            else:
                ld["primary/power_0.10:hi"] = dict(n_worlds=2, **dep)
            rp, vp = _write_run(tmp, f"claim-{k}", rec, verify={})
            rep = score(cells, rp, verify_json=[vp])
            got = (rep["claim_rule"]["frozen"]["result"], rep["claim_rule"]["addendum5"]["result"])
            check(f"claim lines when {nm}: {want}", got == want, (got, rep["claim_rule"]))
            check(f"cells score the label as recorded whatever its flags ({nm})",
                  st(rep)["PD-2.power_0.10"] == "hit", st(rep))
        rec = _all_hit(base, margins)
        rec["settings"]["documented"]["readings"]["primary"]["cls"]["power_0.10"] = "absorbed"
        del rec["settings"]["documented"]["labels"]["primary/power_0.10:hi"]
        rec["settings"]["documented"]["documented"]["label_dependence"].clear()
        rp, vp = _write_run(tmp, "claim-noNI", rec, verify={})
        rep = score(cells, rp, verify_json=[vp])
        got = (rep["claim_rule"]["frozen"]["result"], rep["claim_rule"]["addendum5"]["result"])
        check("claim lines when primary's class at power 0.10 is not NI (no label): out / out",
              got == ("out", "out"), (got, rep["claim_rule"]))
        txt = json.dumps(rep["claim_rule"])
        check("claim report holds no KL or margin number", not _kl_keys(rep["claim_rule"])
              and not re.search(r"\bKL\b|\bkl_|kl_overlapping|\bkl\b", txt, re.I), txt[:300])

        # 8. item 17 facts: imports against step 0
        src_dir = os.path.join(tmp, "runs", "submin-20261014-A", "certs", "0bc65c2_dev_ops-f3-002_a000")
        old_dir = os.path.join(tmp, "runs", "dev-20261008-review", "certs", "0bc65c2_dev_ops-f3-002_a000")
        smk_dir = os.path.join(tmp, "runs", "doconly-smoke-x", "certs", "0bc65c2_dev_ops-f3-002_a000")
        for d in (src_dir, old_dir, smk_dir):
            os.makedirs(d, exist_ok=True)
        srcs = {}
        for d, fn, body in ((src_dir, "narrow-a.json", dict(forced=False, source="stage1",
                                                             sides=[["throttled_valve", "counted"]])),
                            (old_dir, "narrow-b.json", dict(roles=["best-disjoint"])),
                            (src_dir, "narrow-c.json", dict(forced=False, source="stage1", sides=[["x", "sub"]])),
                            (smk_dir, "trade-abc-x.json", dict(source="trade"))):
            p = os.path.join(d, fn)
            with open(p, "w", encoding="utf-8", newline="\n") as fh:
                json.dump(body, fh)
            srcs[fn] = (p, sha256_file(p))
        s0 = os.path.join(tmp, "step0")
        os.makedirs(s0, exist_ok=True)
        with open(os.path.join(s0, "recheck.jsonl"), "w", encoding="utf-8", newline="\n") as fh:
            for fn, mem in (("narrow-a.json", True), ("narrow-b.json", True), ("narrow-c.json", True)):
                fh.write(json.dumps(dict(cert=_norm(srcs[fn][0]), draw_id=D1_DEFAULT,
                                         membership={"0.05": dict(member=mem)})) + "\n")
        rec = _all_hit(base, margins)
        given = [srcs["narrow-a.json"][0], srcs["narrow-b.json"][0], srcs["trade-abc-x.json"][0]]
        rec["documented"]["import_certs"] = [_norm(p) for p in given]
        rec["settings"]["documented"]["documented"]["imports"] = [
            dict(file=_norm(srcs["narrow-a.json"][0]), sha256=srcs["narrow-a.json"][1], status="imported",
                 hid="Ia", kl=1e-4, forced=False, source="stage1", member=True),
            dict(file=_norm(srcs["narrow-b.json"][0]), sha256=srcs["narrow-b.json"][1], status="imported",
                 hid="Ib", kl=2e-4, forced=False, source="", member=True),
            dict(file=_norm(srcs["trade-abc-x.json"][0]), sha256="f" * 64, status="refused",
                 reason="not a member: ['f_dol_in_band']")]
        sha_a = srcs["narrow-a.json"][1]
        rec["settings"]["documented"]["hypotheses"] = [
            dict(hid="Ia", start="imp" + sha_a[:12], imported=sha_a[:12], sides=[["throttled_valve", "counted"]]),
            dict(hid="Ia+T", start="imp" + sha_a[:12] + "-twin", imported=sha_a[:12],
                 sides=[["throttled_valve", "sub"]])]                                    # a derived twin: other sides
        rec["settings"]["documented"]["certificates"] = "ALL"
        rp, vp = _write_run(tmp, "imports", rec, verify={}, certs={
            "documented-threshold-twin-ia.json": dict(
                roles=["threshold-twin"], sides=[["throttled_valve", "sub"]],
                search=dict(start="imp" + sha_a[:12] + "-twin"),
                imported_from=dict(file=_norm(srcs["narrow-a.json"][0]), sha256=sha_a))})
        rep = score(cells, rp, verify_json=[vp], step0=[s0])
        im = rep["item17_imports"]
        ea, eb, et = im["imports"]
        check("item 17: an import names its file and sha256, matching the file now, member at step 0",
              ea["names_file_and_sha256"] and ea["sha256_matches_file_now"] is True
              and ea["member_at_step0_0p05"] is True, ea)
        check("item 17: forced, source and sides carried (stage-A source; the import's own row, start imp<sha12>)",
              ea["forced"]["equal"] is True and ea["source"]["equal"] is True and ea["sides"]["equal"] is True
              and ea["sides"]["own_row_in_record"] is True, ea)
        check("item 17 (F1/P1): a derived twin row and certificate with other sides are listed apart, not compared",
              len(ea["sides"]["derived_rows"]) == 1 and len(ea["sides"]["derived_certificates"]) == 1
              and ea["sides"]["import_rows"] == [[["throttled_valve", "counted"]]], ea["sides"])
        buf = []

        class W0:
            def write(self, s):
                buf.append(s)
        print_report(rep, W0())
        check("report (P7): each import line names its run folder", "submin-20261014-a/narrow-a.json" in "".join(buf)
              and "dev-20261008-review/narrow-b.json" in "".join(buf), "".join(buf)[-1500:])
        rec2 = copy.deepcopy(rec)
        rec2["settings"]["documented"]["hypotheses"] = [
            dict(hid="Ia", start="imp" + sha_a[:12] + "+leaf", imported=sha_a[:12], sides=[["throttled_valve", "sub"]])]
        rp, vp = _write_run(tmp, "imports-hidden", rec2, verify={})
        rep = score(cells, rp, verify_json=[vp], step0=[s0])
        ea2 = rep["item17_imports"]["imports"][0]
        check("item 17 (F1/P1): the import's own row hidden behind a '+leaf' refinement is said, not compared",
              ea2["sides"]["own_row_in_record"] is False and ea2["sides"]["equal"] is None
              and "is not among the record's hypotheses" in ea2["sides"]["note"], ea2["sides"])
        check("item 17: a 10-08 source has no sides (reported, not guessed)",
              eb["sides"]["equal"] is None and "records no sides" in eb["sides"]["note"], eb)
        check("item 17: a trade or smoke import is flagged as not an allowed source; a sha mismatch shows",
              et["allowed_source"] is False and et["sha256_matches_file_now"] is False, et)
        check("expected imports from step 0: one missing (narrow-c), one not expected (the trade)",
              im["missing_from_run"] == [_norm(srcs["narrow-c.json"][0])]
              and im["not_expected"] == [_norm(srcs["trade-abc-x.json"][0])], im)

        # 9. tallies: DB, DA from its score file, combined, and without PD-11/PD-12; a missing DA cell is listed
        rec = _all_hit(base, margins)
        _lab(rec, "primary", "power_0.10", "hi", "threshold_tie", "t")
        rp, vp = _write_run(tmp, "tally", rec, verify={})
        da_cells = [dict(id=e["id"], stage="DA", conf=e["conf"], status="hit", why="") for e in cells["da_cells"]]
        da_cells[1]["status"] = "miss"
        da_cells.append(dict(id="PD-11", stage="DD", conf=0.1, status="hit", why=""))
        dap = os.path.join(tmp, "da-score.json")
        with open(dap, "w", encoding="utf-8") as fh:
            json.dump(dict(cells=da_cells[:2] + da_cells[3:]), fh)
        rep = score(cells, rp, verify_json=[vp], da_score=dap)
        t = rep["tally"]
        check("tally DB: 5/6 hits, all at <=0.6", t["DB"]["hits"] == 5 and t["DB"]["scored"] == 6
              and t["DB"]["by_band"]["<=0.6"] == [5, 6], t["DB"])
        exp_brier = ((0.3 - 0) ** 2 + (0.45 - 1) ** 2 + (0.5 - 1) ** 2 + (0.4 - 1) ** 2 + (0.45 - 1) ** 2
                     + (0.6 - 1) ** 2) / 6
        check("Brier DB = mean (conf - hit)^2", abs(t["DB"]["brier"] - exp_brier) < 1e-12, t["DB"]["brier"])
        check("DA from its score: the missing PD-5.print.0.2 listed as void",
              ["PD-5.print.0.2", "not in the DA score file"] in t["DA"]["void"] and t["DA"]["scored"] == 8, t["DA"])
        check("DA flags the cell the frozen DA list does not hold (PD-11 injected)", any("PD-11" in f for f in
                                                                                        rep["da_flags"]),
              rep["da_flags"])
        check("combined DA+DB: 12/14", t["total_DA_DB"]["hits"] == 12 and t["total_DA_DB"]["scored"] == 14,
              t["total_DA_DB"])
        tw = tallies(rep["cells"], rep["da_cells"] + [dict(id="PD-12", stage="DD", conf=0.75, status="miss")],
                     set(cells["not_blind_rows"]))
        check("without PD-11/PD-12: an injected PD-12 counts in the total only",
              tw["total_DA_DB"]["scored"] == 15 and tw["total_DA_DB_without_PD11_PD12"]["scored"] == 14, tw)
        rep = score(cells, rp, verify_json=[vp])
        check("no --da-score: combined tally absent and listed as a missing input",
              "total_DA_DB" not in rep["tally"] and any("--da-score" in m for m in rep["inputs"]["missing"]),
              rep["inputs"])
        buf = []

        class W:
            def write(self, s):
                buf.append(s)
        print_report(rep, W())
        check("the printed report renders", "Claim rule" in "".join(buf))
        check("report (F7/P7): every confidence band is printed, 0/0 included",
              "<=0.6: 5/6, 0.65-0.75: 0/0, >=0.8: 0/0" in "".join(buf), "".join(buf)[-800:])
        check("report (F4): the construction checks carry the section 2 item 10 line",
              "a failure is a defect (section 2 item 10): the stage stops until the owner is asked" in "".join(buf))

        # 10. checks before the run (F1-F7, P1-P8 of the two checkers)
        def rep_text(r):
            b = []

            class WW:
                def write(self, s):
                    b.append(s)
            print_report(r, WW())
            return "".join(b)

        def lines(r):
            return (r["claim_rule"]["frozen"]["result"], r["claim_rule"]["addendum5"]["result"])

        # F2/P2 (a): a failed isolation audit (the labeller voids S.class): cells void, claim unknown, CC-5/CC-6 fail
        rec = _all_hit(base, margins)
        rec["isolation"] = dict(ok=False, violations=["x"])
        rec["settings"]["documented"]["isolation"] = dict(ok=False, violations=["x"])
        rec["settings"]["documented"]["class"] = {m: "void" for m in margins}
        rp, vp = _write_run(tmp, "iso", rec, verify={})
        rep = score(cells, rp, verify_json=[vp])
        check("F2/P2: isolation failed: every cell void (defect)",
              all(r["status"] == "void" and r["category"] == "defect" for r in rep["cells"]), st(rep))
        check("F2/P2: isolation failed: both claim lines unknown, the defect named",
              lines(rep) == ("unknown", "unknown") and "isolation" in rep["claim_rule"]["addendum5"]["text"],
              rep["claim_rule"])
        check("P2: isolation failed: CC-5 and CC-6 fail", ccs(rep)["CC-5"] == "fail" and ccs(rep)["CC-6"] == "fail",
              rep["construction"][:2])
        # P2: S.class void at one margin (a certificate behind it failed in process): CC-5 fails
        rec = _all_hit(base, margins)
        rec["settings"]["documented"]["class"]["ln3"] = "void"
        rp, vp = _write_run(tmp, "classvoid", rec, verify={})
        rep = score(cells, rp, verify_json=[vp])
        check("P2: S.class void at ln3: CC-5 fails", ccs(rep)["CC-5"] == "fail"
              and any("void at ['ln3']" in x for x in rep["construction"][0]["reasons"]), rep["construction"][0])
        # P2 (b): primary's class at power 0.10 void with the label still interior; (c) the class missing
        for k, (nm, mut, cat_want) in enumerate((
                ("primary's class at power 0.10 void, label interior",
                 lambda r: r["settings"]["documented"]["readings"]["primary"]["cls"].__setitem__("power_0.10", "void"),
                 "defect"),
                ("primary's class at power 0.10 missing, label interior",
                 lambda r: r["settings"]["documented"]["readings"]["primary"]["cls"].pop("power_0.10"),
                 "not computed"))):
            rec = _all_hit(base, margins)
            mut(rec)
            rp, vp = _write_run(tmp, f"gate-{k}", rec, verify={})
            rep = score(cells, rp, verify_json=[vp])
            check(f"P2: {nm}: PD-2.power_0.10 void ({cat_want}) and both claim lines unknown",
                  st(rep)["PD-2.power_0.10"] == "void" and cat(rep, "PD-2.power_0.10") == cat_want
                  and lines(rep) == ("unknown", "unknown"), (st(rep), rep["claim_rule"]))
        # F3: the printed point beside line (2), one unit None
        rec = _all_hit(base, margins)
        rec["settings"]["documented"]["documented"]["printed_refs"] = {
            "P1": dict(q_m3h=299.1, h_m=23.4, eta_pct=77.7, p2_w=55000.0), "P2": None}
        rp, vp = _write_run(tmp, "printed", rec, verify={})
        rep = score(cells, rp, verify_json=[vp])
        pr = rep["claim_rule"]["printed_refs"]
        txt = rep_text(rep)
        check("F3: printed_refs read: the values per unit and the unit with no printed row",
              pr["units_without_printed_row"] == ["P2"] and pr["points"]["P1"]["h_m"] == 23.4, pr)
        check("F3: the printed point is printed beside line (2), P2 named as the code's",
              "flow 299.1 m3/h, head 23.4 m, efficiency 77.7 %" in txt and "Units with no printed row: ['P2']" in txt
              and "the code's p2_max, not printed" in txt, txt[txt.find("Claim rule"):][:900])
        check("F3: an old record without printed_refs says so", "not recorded" in
              claim_lines(_all_hit(base, margins), cells)["printed_refs"]["note"])
        # F4/P4: a backer that failed the separate verify, one missing from it, and no backer at all
        cert_int = dict(roles=["interior-hi"], backs_labels=["primary/power_0.10:hi", "primary/ln3:hi"],
                        backs_family_labels=[["primary/ln3:hi", "wrong_impeller_or_trim"]],
                        sides=[["throttled_valve", "counted"]])
        for k, (nm, vmap, word) in enumerate((("failed the separate verify", {"documented-interior-hi-a.json": False},
                                               "FAILED"),
                                              ("is missing from the separate verify",
                                               {"documented-interior-hi-a.json": None},
                                               "not in the separate verify output"))):
            rec = _all_hit(base, margins)
            rec["settings"]["documented"]["certificates"] = "ALL"
            rp, vp = _write_run(tmp, f"backer-{k}", rec, certs={"documented-interior-hi-a.json": cert_int},
                                verify=vmap)
            rep = score(cells, rp, verify_json=[vp])
            c0 = rep["cells"][0]
            check(f"F4/P4: a backer that {nm}: PD-2.power_0.10 still a hit, flagged",
                  c0["status"] == "hit" and any("separate verify" in f for f in c0["flags"]), c0)
            check(f"F4/P4: a backer that {nm}: PD-4.1 (its family) flagged too",
                  any("separate verify" in f for f in rep["cells"][4]["flags"]), rep["cells"][4])
            check(f"F4/P4: a backer that {nm}: CC-10 fails and both claim lines are unknown",
                  ccs(rep)["CC-10"] == "fail" and lines(rep) == ("unknown", "unknown"), (ccs(rep), rep["claim_rule"]))
            txt = rep_text(rep)
            check(f"F4: the report prints each cell's backers with their verify result ({nm})",
                  f"separate verify {word}" in txt, txt[:1500])
        rec = _all_hit(base, margins)
        rp, vp = _write_run(tmp, "nobacker", rec, verify={})
        rep = score(cells, rp, verify_json=[vp])
        check("P4: no certificate backs an interior label: flagged on the cell and on the claim lines (result kept)",
              any("no certificate written by the run backs this label" in f for f in rep["cells"][0]["flags"])
              and any("no certificate" in f for f in rep["claim_rule"]["flags"]) and lines(rep) == ("in", "in"),
              (rep["cells"][0], rep["claim_rule"]["flags"]))
        check("P4: no certificate backs the trim family label: flagged (one family certified per reading and cell)",
              any("backs this family label" in f for f in rep["cells"][4]["flags"]), rep["cells"][4])
        # P4: a --defects entry on PD-2.power_0.10, the cell that reads the claim's label
        dfp2 = os.path.join(tmp, "defects-claim.csv")
        with open(dfp2, "w", encoding="utf-8") as fh:
            fh.write("PD-2.power_0.10, 16, synthetic defect for the self-test\n")
        rep = score(cells, rp, verify_json=[vp], defects=dfp2)
        check("P4: a checklist defect in PD-2.power_0.10 makes both claim lines unknown",
              lines(rep) == ("unknown", "unknown") and "PD-2.power_0.10" in rep["claim_rule"]["frozen"]["text"],
              rep["claim_rule"])
        # F5/P3: n_worlds 0 or not recorded
        for k, dep in enumerate((dict(n_worlds=0, slip_dependent=False, iso_reading_dependent=False,
                                      fails_claim_2b=False),
                                 dict(slip_dependent=False, iso_reading_dependent=False, fails_claim_2b=False))):
            rec = _all_hit(base, margins)
            rec["settings"]["documented"]["documented"]["label_dependence"]["primary/power_0.10:hi"] = dep
            rp, vp = _write_run(tmp, f"nworlds-{k}", rec, verify={})
            rep = score(cells, rp, verify_json=[vp])
            check(f"F5/P3: n_worlds {'0' if k == 0 else 'not recorded'}: both claim lines unknown",
                  lines(rep) == ("unknown", "unknown") and "n_worlds" in rep["claim_rule"]["frozen"]["text"],
                  rep["claim_rule"])
        # F6: the reading's own label at ln3:hi void (a certificate behind it failed through another family)
        rec = _all_hit(base, margins)
        s = rec["settings"]["documented"]
        s["labels"]["primary/ln3:hi"] = "void"
        s["threshold"]["readings"]["primary"]["labels"]["ln3:hi"]["label"] = "void"
        s["labels_unverified"] = {"primary/ln3:hi": "interior"}
        rp, vp = _write_run(tmp, "readvoid", rec, verify={})
        rep = score(cells, rp, verify_json=[vp])
        S = st(rep)
        check("F6: the reading's label void: PD-2.ln3 void (defect); PD-4.1 and PD-4.2 scored with a flag",
              S["PD-2.ln3"] == "void" and S["PD-4.1"] == "hit" and S["PD-4.2"] == "hit"
              and any("own label at this cell is void" in f for f in rep["cells"][4]["flags"])
              and any("own label at this cell is void" in f for f in rep["cells"][5]["flags"]), rep["cells"][4:])
        # P5: the reading's label undecided (budget), the families' labels scored with the flag
        rec = _all_hit(base, margins)
        _lab(rec, "primary", "ln3", "hi", "undecided", "budget",
             fams={"wrong_impeller_or_trim": ["interior", "an interior world within the margin"],
                   "air_entrainment": ["threshold_tie", "y"]})
        rp, vp = _write_run(tmp, "unserved", rec, verify={})
        rep = score(cells, rp, verify_json=[vp])
        S = st(rep)
        check("P5: reading undecided (budget): PD-2.ln3 void (budget); PD-4.1 hit and PD-4.2 hit, both flagged",
              S["PD-2.ln3"] == "void" and cat(rep, "PD-2.ln3") == "budget" and S["PD-4.1"] == "hit"
              and S["PD-4.2"] == "hit" and any("did not serve this cell" in f for f in rep["cells"][4]["flags"])
              and any("did not serve this cell" in f for f in rep["cells"][5]["flags"]), rep["cells"][4:])
        # P6: undecided with no recorded reason (label cell and family entry)
        rec = _all_hit(base, margins)
        s = rec["settings"]["documented"]
        s["labels"]["primary/ln10:hi"] = "undecided"
        del s["threshold"]["readings"]["primary"]["labels"]["ln10:hi"]
        _lab(rec, "primary", "ln3", "hi", "interior", "x", fams={"wrong_impeller_or_trim": ["interior", "x"],
                                                                 "air_entrainment": ["undecided"]})
        rp, vp = _write_run(tmp, "noreason", rec, verify={})
        rep = score(cells, rp, verify_json=[vp])
        check("P6: an undecided label without a recorded reason is void (not computed)",
              st(rep)["PD-2.ln10"] == "void" and cat(rep, "PD-2.ln10") == "not computed", rep["cells"][2])
        check("P6: a one-element family entry ['undecided'] is void (not computed)",
              st(rep)["PD-4.2"] == "void" and cat(rep, "PD-4.2") == "not computed", rep["cells"][5])
        # P7: an unreadable record line beside the D1 line is printed
        rec = _all_hit(base, margins)
        rp, vp = _write_run(tmp, "badline", rec, verify={}, extra_lines=['{"truncated": '])
        rep = score(cells, rp, verify_json=[vp])
        check("P7: an unreadable line beside the scored D1 line is listed in the report",
              rep["record"]["unreadable_lines"] == [1] and "unreadable record lines" in rep_text(rep), rep["record"])
        # P8: every frozen_text of the cells file is verbatim in the predictions file
        pf = os.path.join(HERE, "..", "LABELLER-DOCONLY-PREDICTIONS-2026-10-15.md")
        if os.path.exists(pf):
            with open(pf, encoding="utf-8") as fh:
                frozen = fh.read()
            texts = ([c["frozen_text"] for c in cells["cells"]] + [cells["run"]["frozen_text"]]
                     + [v["frozen_text"] for v in cells["construction_checks"].values()]
                     + [cells["claim_rule"]["frozen_text"], cells["claim_rule"]["addendum5_text"]])
            bad = [t[:60] for t in texts if t not in frozen]
            check("P8: every frozen_text in the cells file is a verbatim substring of the predictions file", not bad,
                  bad)
        else:
            print(f"        P8 check skipped: {pf} not found")

    n_fail = sum(1 for _, ok in checks if not ok)
    print(f"self-test: {len(checks) - n_fail}/{len(checks)} checks pass")
    return 0 if n_fail == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
