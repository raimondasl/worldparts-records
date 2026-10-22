"""Scorer of the documented-only predictions (LABELLER-DOCONLY-PREDICTIONS-2026-10-15.md, frozen c9cb216), stage DC.

Written before any stage-DC output existed (blind), from the frozen texts (predictions sections 1, 2, 3, 6, 7 and the
addenda of section 11; design sections 2.4, 3.5, 4.3 and Defaults 13, 26, 27) and the output formats of the labeller
that runs DC (the frozen package D:/worldparts-data/labeller/pkg/e42b29f80a85/labeller.py; LABELLER.md sections
7.14-7.16). It reads only the files named on the command line, the certificate files of the DC run folders, and the
import sources the records name (item 17's facts; CC-13's imported worlds).

    python -I score_doconly_dc.py --cells cells-DC.json
        --run k10022=<run folder> --run k13064=<run folder> --run d1=<run folder>
                                             one record folder per run (records.jsonl, run.json, certs/); a path to
                                             records.jsonl is accepted too
        --verify-json FILE [FILE ...]        stdout of `labeller.py --verify <every certificate a DC run wrote>` run in
                                             a separate process (concatenated JSON objects; CC-10)
        [--step0 DIR [DIR ...]]              stage DA's step-0 --recheck folders: item 17 (step-0 membership) and the
                                             expected import lists
        [--da-score FILE] [--db-score FILE]  stage DA's and DB's score JSON: the combined DA+DB+DC tally
        [--defects FILE]                     defects found by the checklist (section 3): "cell id, item, note" per line,
                                             or a JSON list of {cell, item, note}; each listed cell is void
        [--stage-not-run NAME [NAME ...]]    a run that was not run or was stopped (D1 runs last and may be cut): its
                                             cells are void, "stage not run"; when --run also names its folder, the
                                             certificates a stopped run wrote there are still checked (CC-10, and
                                             CC-13 on an A(c) run)
        [--json-out FILE]
    python -I score_doconly_dc.py --self-test [--self-test-record SMOKE_RECORDS.jsonl]

Scoring rule (predictions section 2): items 3 (interior cells: a hit when the named label is `interior`; another
label, or no label because the reading's class at that margin is not NI, is a miss), 4 ("not interior" cells: a hit
when no named label is `interior`, including no label), 5 (a label `undecided` for the budget voids the cells that
read it; any other `undecided` counts as not interior; verbatim: "A cell over several margins (PD-8 first cell, PD-9)
is a miss if any margin is interior. It is void only if no margin is interior and at least one is `undecided` for the
budget."), 6 (class cells: a hit when the run gives that class), 9 (void cells with their reason: with no margin
interior, a several-margin cell is also void when a margin's quantity was not computed or carries a defect, a `void`
class or label), 10 (construction checks pass or fail, never hits) and 11 (hits per confidence band, Brier score, per
stage and in total, each also without PD-11 and PD-12). PD-13 is counted apart from DC (section 8).
Setup: the record decides each setup quantity it carries (overrides, the switch, isolation, the bounded_by budget,
sub_minimum.stage1_also, the bands' faults); the command line (the last run.json launch, read as argparse reads it:
`--flag=value` and unambiguous prefixes) decides only what the record lacks, such as the band grids, and is otherwise
compared as a flag.
Under addendum 5's rule for lines the printed report states in or out only: no margins, no closeness.
SCORING-NOTES-DC.md gives every record path and judgment call.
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


DB = _load("score_doconly_db", "score_doconly_db.py")  # the stage-DB scorer, frozen; it loads the DA scorer itself
get, has, shown, num = DB.get, DB.has, DB.shown, DB.num
void, row_of, tally, fmt_tally, fmt_verify = DB.void, DB.row_of, DB.tally, DB.fmt_tally, DB.fmt_verify
_norm, load_json, read_jsonl_strict, sha256_file = DB._norm, DB.load_json, DB.read_jsonl_strict, DB.sha256_file
MISSING, NI, NIT, BANDS = DB.MISSING, DB.NI, DB.NIT, DB.BANDS
RUN_ORDER = ("k10022", "k13064", "d1")
CAT_ORDER = ("defect", "not computed", "budget")  # the category a multi-margin void takes when several apply


def _fmt_path(tmpl, m):
    return [p.replace("{m}", m) if isinstance(p, str) else p for p in tmpl]


def _new_inputs():
    return dict(missing=[], notes=[], verify_files=[])


# ------------------------------------------------------------------------------------------------------ the runs
def parse_runs(items, cells):
    out = {}
    for it in items or []:
        if "=" not in it:
            raise SystemExit(f"error: --run {it!r}: expected NAME=FOLDER")
        k, v = it.split("=", 1)
        k = k.strip()
        if k not in cells["runs"]:
            raise SystemExit(f"error: --run {k!r}: unknown run (runs: {sorted(cells['runs'])})")
        if k in out:
            raise SystemExit(f"error: --run {k} given twice")
        out[k] = v.strip()
    return out


def _draw_path_keys(spec):
    """The record's draw.locator.path for the frozen draw (labeller load_draw: the --draw pickle itself, or
    <folder>/task.pkl for a draw folder), normalised as the labeller does."""
    p = _norm(spec["draw_path"])
    return {p, p + "/task.pkl"}


def line_by_draw_path(rp, spec):
    """The last line of the record file whose draw.locator.path is the frozen draw's (B-P3: a run launched without
    --draw-id gets the labeller's own id, _draw_id, e.g. 'd877b26/k10022/clean'); (line, record) or None."""
    try:
        lines, _bad = read_jsonl_strict(rp)
    except OSError:
        return None
    keys = _draw_path_keys(spec)
    hits = [(n, r) for n, r in lines if isinstance(get(r, ["draw", "locator", "path"]), str)
            and _norm(get(r, ["draw", "locator", "path"])) in keys]
    return hits[-1] if hits else None


def load_run(name, spec, path, not_run, cells):
    """One DC run: its record line (draw id from the cells; failing that, the frozen draw path), run.json and
    certificate folder. A run declared not run keeps its cells void, but a folder given with --run is still listed
    for CC-10 (and CC-13): a stopped run may have written certificates (section 2 item 9: 'not run or was stopped')."""
    inp = _new_inputs()
    ctx = dict(name=name, spec=spec, path=path, rec=None, no_rec=None, rec_facts={}, folder=None, certs_dir=None,
               run_objs=[], hard=[], soft=[], setup={}, inputs=inp, declared_not_run=bool(not_run))
    rp = None
    if path:
        rp = path if path.lower().endswith(".jsonl") else path.rstrip("/\\") + "/records.jsonl"
    if not_run:
        ctx["no_rec"] = (f"stage not run (declared with --stage-not-run {name}"
                         + ("; the D1 run runs last and may be cut, section 1" if spec.get("may_be_cut") else "")
                         + ")", "stage not run")
        if rp:
            folder = os.path.dirname(rp)
            cd = os.path.join(folder, "certs")
            ctx["folder"] = folder
            ctx["certs_dir"] = cd if os.path.isdir(cd) else None
            scope = "CC-10" + (" and CC-13" if spec.get("open_rows") == "A(c)" else "")
            inp["notes"].append(
                f"declared not run, but --run {name} names {folder}: its cells stay void (stage not run); "
                + (f"the certificates under its certs folder are checked for {scope} (a stopped run may have written "
                   "some; CC-10: every certificate written)" if ctx["certs_dir"] else
                   "it has no certs folder, so it wrote no certificate")
                + ("; the folder holds records.jsonl, which is not read (the run is declared not run)"
                   if os.path.exists(rp) else "")
                + ("; records.partial.json is present (the run stopped before its record)"
                   if os.path.exists(os.path.join(folder, "records.partial.json")) else ""))
            rj = os.path.join(folder, "run.json")
            if os.path.exists(rj):
                ctx["run_objs"] = DB.read_run_json(rj, _new_inputs())
    elif not path:
        inp["missing"].append(f"--run {name}=<folder> not given")
        ctx["no_rec"] = (f"stage not run (no --run given for {name})", "stage not run")
    else:
        rec, no_rec, facts = DB.load_record(rp, spec["draw_id"], False, inp)
        matched_id = spec["draw_id"]
        if rec is None and os.path.exists(rp):
            alt = line_by_draw_path(rp, spec)
            if alt is not None:
                n, rec = alt
                no_rec = None
                matched_id = get(rec, ["draw", "id"])
                facts["line"] = n
                facts["matched_by"] = "draw path"
                facts["note"] = (f"no line has the frozen draw id {spec['draw_id']}; line {n} (the last whose "
                                 f"draw.locator.path is the frozen draw {spec['draw_path']}) is scored; its draw id is "
                                 f"{shown(matched_id)!r}")
        ctx.update(rec=rec, no_rec=no_rec, rec_facts=facts, folder=os.path.dirname(rp),
                   certs_dir=os.path.join(os.path.dirname(rp), "certs"))
        if rec is not None:
            ctx["run_objs"] = DB.read_run_json(os.path.join(ctx["folder"], "run.json"), inp)
            ctx["hard"], ctx["soft"], ctx["setup"] = setup_checks(rec, spec, ctx["run_objs"], cells["setting"],
                                                                  facts)
        others = sorted({str(i) for i in facts.get("draw_ids_found") or [] if i not in (spec["draw_id"], matched_id)})
        if others:
            ctx["soft"].append(f"the record file also holds lines of other draws {others}: each DC run is its own "
                               "record folder (section 1), so its certs folder may hold other runs' certificates "
                               "(CC-10, CC-13)")
    ctx["written"] = DB.written_certificates(ctx["rec"], ctx["certs_dir"], inp)
    return ctx


# the labeller's long options (frozen package e42b29f80a85, main()): argparse resolves an unambiguous prefix of one
LABELLER_LONG_OPTS = (
    "--draw", "--dev", "--census", "--verify", "--verify-root", "--sub-minimum", "--stage1-also", "--stage1-also-source",
    "--slot", "--bundle", "--version-src", "--out", "--setting", "--doc-override", "--import-certs", "--recheck",
    "--recheck-bands", "--trade-to", "--band-refit", "--beta-refit", "--beta-setting", "--budget", "--draw-id",
    "--label", "--min-ram-gb", "--band", "--generator-policy-refits", "--print-pins", "--help")


def norm_argv(argv):
    """A run.json command line as the labeller's argparse reads it: `--flag=value` split into flag and value (at the
    first '='), and an unambiguous prefix of a long option resolved to that option (allow_abbrev is on). argv[0] is
    the script; values are left as given."""
    out, rest = [], False
    for i, t in enumerate(argv or []):
        t = str(t)
        if i == 0 or rest or not t.startswith("--"):
            out.append(t)
            continue
        if t == "--":
            rest = True
            out.append(t)
            continue
        flag, eq, val = t.partition("=")
        if flag not in LABELLER_LONG_OPTS:
            cand = [o for o in LABELLER_LONG_OPTS if o.startswith(flag)]
            if len(cand) == 1:
                flag = cand[0]
        out.append(flag)
        if eq:
            out.append(val)
    return out


def _last(argv, flag):
    """The value argparse keeps for a single-valued option given (possibly) several times: the last; None if
    absent."""
    vals = DB.argv_values(argv, flag)
    return (vals[-1][0] if vals[-1] else "") if vals else None


def parse_band(s):
    """A --band spec as the labeller's parse_band_specs reads it: (prefix or None, fault, lo, hi, step) with floats;
    None when malformed (the labeller refuses it at start-up)."""
    parts = str(s).split(":")
    pre = None
    if len(parts) == 5:
        pre, parts = parts[0], parts[1:]
    if len(parts) != 4:
        return None
    try:
        return (pre, parts[0], float(parts[1]), float(parts[2]), float(parts[3]))
    except ValueError:
        return None


def _same_grid(a, b):
    return all(abs(x - y) <= 1e-12 for x, y in zip(a, b))


def argv_summary(argv, setting):
    """The setup quantities of one normalised command line, as the labeller would take them."""
    b = _last(argv, "--budget")
    s1 = _last(argv, "--stage1-also")
    bands = [(s, parse_band(s)) for vs in DB.argv_values(argv, "--band") for s in vs]
    ov = {}
    for vs in DB.argv_values(argv, "--doc-override"):
        for it in vs:
            k, eq, v = str(it).partition("=")
            k, v = k.strip(), v.strip()
            ov[k] = (num(v) if k == "dol_band" and num(v) is not None else v) if eq else None
    return dict(budget=30.0 if b is None else num(b), budget_raw=b, stage1_also=s1 or None,
                bands=sorted(p[1:] for _, p in bands if p and p[0] in (None, setting)),
                bands_other_setting=sorted(s for s, p in bands if p and p[0] not in (None, setting)),
                bands_malformed=sorted(s for s, p in bands if p is None),
                overrides=ov, setting=_last(argv, "--setting"), sub_minimum=_last(argv, "--sub-minimum"),
                draw=_last(argv, "--draw"), draw_id=_last(argv, "--draw-id"))


def setup_checks(rec, spec, run_objs, setting, rec_facts=None):
    """The run's setup against its frozen DC row (section 1; the task's run list). Hard failures void every cell of
    the run as a defect (section 2 item 9): no documented block, other overrides, the sub-minimum switch off, a failed
    isolation audit, another budget, another --stage1-also, other bands. Soft ones are flagged for the checklist
    (section 3) and void nothing.

    The record decides each quantity it carries, since the process that wrote the scored line wrote it: the budget
    (bounded_by 'budget <x> CPU-min'), sub_minimum.stage1_also, and the bands' faults (S.band, one entry per spec).
    The command line is run.json's LAST launch (the labeller appends one per launch; the last pairs with the last
    record line, the one scored), read as argparse reads it (norm_argv). It decides only what the record lacks: the
    band grids (lo, hi, step), and a quantity whose record field is missing. Elsewhere a difference is a flag."""
    hard, soft, facts = [], [], {}
    st = get(rec, ["settings", setting])
    if not isinstance(st, dict):
        hard.append(f"the record has no settings.{setting} block (settings found: "
                    f"{sorted((rec.get('settings') or {}).keys())})")
        return hard, soft, facts
    want = spec["overrides"]
    ov_top, ov_set = get(rec, ["documented", "overrides"]), get(st, ["documented", "overrides"])
    facts["overrides"] = dict(top=shown(ov_top), setting=shown(ov_set))
    for nm, ov in (("documented.overrides", ov_top), (f"settings.{setting}.documented.overrides", ov_set)):
        if DB.overrides_match(ov, want) is not True:
            hard.append(f"{nm} is {shown(ov)!r}, not the frozen row's {want}")
    on = get(rec, ["sub_minimum", "on"])
    if on is not True:
        hard.append(f"sub_minimum.on is {shown(on)!r}, not true")
    for where, iso in (("isolation", get(rec, ["isolation", "ok"])),
                       (f"settings.{setting}.isolation", get(st, ["isolation", "ok"]))):
        if iso is False:
            hard.append(f"{where}.ok is false (the isolation audit failed; the record's class is void)")
        elif iso is MISSING:
            soft.append(f"{where}.ok is not recorded")
    # the command line: run.json's last launch, read as argparse reads it; earlier launches are facts
    argvs = [[str(x) for x in o["argv"]] for o in run_objs
             if isinstance(o, dict) and isinstance(o.get("argv"), list) and o.get("argv")]
    raw = argvs[-1] if argvs else None
    argv = norm_argv(raw) if raw is not None else None
    sm = argv_summary(argv, setting) if argv is not None else None
    facts["argv"] = raw
    facts["argv_read_as"] = argv
    facts["argv_summary"] = sm
    facts["earlier_launches"] = []
    if len(argvs) > 1:
        for k, a in enumerate(argvs[:-1], 1):
            se = argv_summary(norm_argv(a), setting)
            facts["earlier_launches"].append(dict(launch=k, argv=a, differs_from_last={
                key: dict(earlier=se[key], last=sm[key]) for key in se if se[key] != sm[key]}))
        n_lines = (rec_facts or {}).get("n_lines")
        soft.append(f"run.json holds {len(argvs)} launches (a relaunch into the same folder): the last is read, as it "
                    "pairs with the last record line, the one scored"
                    + (f"; the record file has {n_lines} line(s), so a launch wrote no record and the pairing is by "
                       "order only (log.txt's 'record written' lines settle it)" if n_lines is not None
                       and n_lines != len(argvs) else "")
                    + "; earlier launches differ in "
                    + (", ".join(f"launch {e['launch']}: {sorted(e['differs_from_last'])}"
                                 for e in facts["earlier_launches"] if e["differs_from_last"]) or "nothing checked")
                    + " (facts)")
    # the budget: the record's bounded_by ("budget <x> CPU-min", decide()) decides; the command line when it lacks one
    bud_rec = None
    for b in get(st, ["bounded_by"]) if isinstance(get(st, ["bounded_by"]), list) else []:
        m = re.match(r"^budget ([0-9.eE+-]+) CPU-min$", str(b))
        if m:
            bud_rec = num(m.group(1))
    bud_arg = sm["budget"] if sm else None  # the labeller's default 30 CPU-min when --budget is absent
    want_b = float(spec["budget_min"])
    facts["budget"] = dict(argv=bud_arg, record=bud_rec, frozen=spec["budget_min"], cpu=shown(get(st, ["budget"])),
                           decided_by="record" if bud_rec is not None else ("command line" if sm else None))
    if bud_rec is not None:
        if bud_rec != want_b:
            hard.append(f"the record's bounded_by budget is {bud_rec:g} CPU-min, not the frozen {spec['budget_min']} "
                        "(checklist item 9)")
        if sm and bud_arg != bud_rec:
            soft.append(f"--budget on the last command line reads {shown(sm['budget_raw'])!r} "
                        f"({'default 30' if sm['budget_raw'] is None else bud_arg}), not the record's {bud_rec:g}: the "
                        "record decides (checklist item 9)")
    elif sm:
        if bud_arg is None:
            soft.append(f"--budget on the command line is unreadable ({sm['budget_raw']!r}) and the record has no budget "
                        "line: the budget is not checked")
        elif bud_arg != want_b:
            hard.append(f"--budget on the command line is {bud_arg:g} CPU-min, not the frozen {spec['budget_min']}, and "
                        "the record has no budget line (checklist item 9)")
    else:
        soft.append("the budget is not checked: no argv in run.json and no budget line in bounded_by")
    # --stage1-also: the record's sub_minimum.stage1_also decides; the command line when the field is missing
    s1_raw = get(rec, ["sub_minimum", "stage1_also"])
    s1 = None if s1_raw is MISSING or s1_raw in (None, "") else s1_raw
    s1_arg = sm["stage1_also"] if sm else None
    facts["stage1_also"] = dict(record=shown(s1_raw), argv=s1_arg,
                                source=shown(get(rec, ["sub_minimum", "stage1_also_source"])),
                                frozen=spec["stage1_also"], stage1f=shown(get(st, ["stage1f"])))
    if s1_raw is not MISSING:
        if s1 != spec["stage1_also"]:
            hard.append(f"sub_minimum.stage1_also is {s1!r}, not the frozen row's {spec['stage1_also']!r}")
        if sm and s1_arg != s1:
            soft.append(f"--stage1-also on the last command line is {s1_arg!r}, the record's {s1!r}: the record decides")
    elif sm:
        if s1_arg != spec["stage1_also"]:
            hard.append(f"--stage1-also on the command line is {s1_arg!r}, not the frozen row's "
                        f"{spec['stage1_also']!r}, and the record has no sub_minimum.stage1_also")
    else:
        soft.append("--stage1-also is not checked: the record has no sub_minimum.stage1_also and run.json no argv")
    s1f = get(st, ["stage1f"])
    if spec["stage1_also"] and isinstance(s1f, dict):
        bad = [f for f in s1f.get("fits") or [] if f.get("status") != "fitted"]
        if bad or not s1f.get("fits"):
            soft.append(f"stage 1f (--stage1-also {spec['stage1_also']}): {bad or 'no fit recorded'} (checklist)")
    elif spec["stage1_also"] and not isinstance(s1f, dict):
        soft.append(f"stage 1f is not recorded ({shown(s1f)!r}) although --stage1-also {spec['stage1_also']} is set")
    # the frozen bands (D1: the DB bands; the A(c) runs: none)
    bands = get(st, ["band"])
    bl = [] if not has(bands) else (bands if isinstance(bands, list) else [bands])
    facts["bands"] = [dict(fault=b.get("fault"), error=b.get("error")) for b in bl if isinstance(b, dict)]
    want_faults = sorted(s.split(":")[1] for s in spec["bands"])
    got_faults = sorted(b["fault"] for b in facts["bands"] if b["fault"])
    if got_faults != want_faults:
        hard.append(f"the record's bands are {got_faults}, not the frozen {want_faults} (checklist item 13)")
    for b in facts["bands"]:
        if b["error"]:
            soft.append(f"the band of {b['fault']} was not computed: {b['error']} (checklist item 13)")
    # the band grids are on the command line only: compared as the labeller parses them (parse_band_specs, bands_for:
    # a spec without a prefix applies to every setting run, so here to the documented one)
    want_specs = sorted(parse_band(s)[1:] for s in spec["bands"])
    facts["band_specs"] = dict(frozen=want_specs, argv=sm["bands"] if sm else None)
    if sm:
        got_specs = sm["bands"]
        for f in sorted({w[0] for w in want_specs}):
            wg = [w[1:] for w in want_specs if w[0] == f]
            gg = [g[1:] for g in got_specs if g[0] == f]
            if not gg:
                soft.append(f"the last command line has no --band for {f} that applies to the {setting} setting (the "
                            "record's bands decide which faults ran; checklist item 13)")
            elif any(not any(_same_grid(g, w) for w in wg) for g in gg):
                hard.append(f"the band grid of {f} on the command line is "
                            f"{[':'.join(f'{x:g}' for x in g) for g in gg]}, not the frozen "
                            f"{[':'.join(f'{x:g}' for x in w) for w in wg]} (lo:hi:step; the record does not carry the "
                            "grid; checklist item 13)")
        extra = sorted({g[0] for g in got_specs} - {w[0] for w in want_specs})
        if extra:
            soft.append(f"--band on the last command line names {extra}, which the frozen row does not (the record's "
                        "bands decide; checklist item 13)")
        if sm["bands_other_setting"]:
            soft.append(f"--band specs for another setting, inert in a {setting} run: {sm['bands_other_setting']}")
        if sm["bands_malformed"]:
            soft.append(f"--band specs the labeller would refuse at start-up: {sm['bands_malformed']} (so this launch "
                        "cannot have written the scored line)")
    elif spec["bands"]:
        soft.append("the band grids (lo:hi:step) are not checked: no argv in run.json")
    # soft checks
    label = rec.get("label")
    if not isinstance(label, str) or spec["label_must_contain"] not in label:
        soft.append(f"the record's label {label!r} does not name the freeze commit {spec['label_must_contain']}")
    for k, want_v in (("band_role", spec["band_role"]), ("open_rows", spec["record_open_rows"])):
        v = get(st, ["documented", k])
        facts[k] = shown(v)
        if v != want_v:
            soft.append(f"settings.{setting}.documented.{k} is {shown(v)!r}, not {want_v!r}")
    if sm:
        if sm["setting"] != setting:
            soft.append(f"--setting on the last command line is {sm['setting']!r}, not {setting}")
        if sm["sub_minimum"] != "on":
            soft.append(f"--sub-minimum on the last command line is {sm['sub_minimum']!r}, not on")
        if DB.overrides_match(sm["overrides"], want) is not True:
            soft.append(f"--doc-override on the last command line reads {sm['overrides']}, not {want} (the record's "
                        "overrides decide)")
    else:
        soft.append("no argv in run.json: --setting, --sub-minimum, --doc-override and the band grids are not checked "
                    "on the command line; the record decides the rest")
    loc = get(rec, ["draw", "locator", "path"])
    facts["draw_locator"] = shown(loc)
    if not (isinstance(loc, str) and _norm(loc) in _draw_path_keys(spec)):
        soft.append(f"the record's draw locator {shown(loc)!r} is not the frozen draw {spec['draw_path']}")
    did = get(rec, ["draw", "id"])
    facts["draw_id"] = shown(did)
    if did != spec["draw_id"]:
        soft.append(f"the record's draw id is {shown(did)!r}, not {spec['draw_id']!r} (the run was launched "
                    f"{'with --draw-id ' + repr(sm['draw_id']) if sm and sm['draw_id'] else 'without --draw-id'}): "
                    "the line is matched by the frozen draw path (section 1 names the draws by path). The id names "
                    "the certificate and bundle folders only; imports are matched by w*'s pickle hash (import_rows). "
                    "Checklist: compare the record's bundle_sha256 with the draw's earlier records")
    ver = get(rec, ["labeller", "source", "version"])
    facts["source_version"] = shown(ver)
    if ver != spec["source_version"]:
        soft.append(f"labeller.source.version is {shown(ver)!r}, not {spec['source_version']!r}")
    code = get(rec, ["labeller", "code_sha256"])
    facts["code_sha256"] = shown(code)
    if not (isinstance(code, str) and code.startswith(spec["package_sha12"])):
        soft.append(f"labeller.code_sha256 {shown(code)!r} is not the package {spec['package_sha12']} (the DC run-setup "
                    "addendum names the package)")
    facts["documented_sha256"] = shown(get(st, ["documented", "sha256"]))
    cls = get(st, ["class"])
    facts["class"] = shown(cls)
    if isinstance(cls, dict) and any(v in ("out_of_scope", "void") for v in cls.values()):
        soft.append(f"settings.{setting}.class is {cls} (reason: {shown(get(st, ['reason']))!r}; void reason: "
                    f"{shown(get(st, ['void_reason']))!r})")
    return hard, soft, facts


# ---------------------------------------------------------------------------------------------------------- cells
def margin_state(rec, cell, m, certs, ver):
    """The reading's label at one margin (section 2 items 3-5): state 'interior', 'not interior' (another label, an
    undecided for another reason, or no label because the class is not NI), 'budget', 'not computed' or 'defect'."""
    r = cell["record"]
    g = get(rec, _fmt_path(r["gate_class"], m))
    out = dict(margin=m, cls=shown(g), label=None, reason=None, flags=[])
    if not has(g):
        return dict(out, state="not computed", why=f"the reading's class at {m} is not in the record "
                                                    f"({'/'.join(map(str, _fmt_path(r['gate_class'], m)))})")
    if g == "void":
        return dict(out, state="defect", why=f"the reading's class at {m} is void in the record (a certificate behind "
                                             "it failed its verification)")
    ni = g == NI if cell["bracket"] == "hi" else g in (NI, NIT)
    v, alt, why = get(rec, _fmt_path(r["value"], m)), get(rec, _fmt_path(r["value_alt"], m)), \
        get(rec, _fmt_path(r["reason"], m))
    key = r["label_key"].replace("{m}", m)
    if not ni:
        if has(v) or has(alt):
            out["flags"].append(f"{m}: a label is recorded ({shown(v)!r} / {shown(alt)!r}) although the class is {g}")
        return dict(out, state="not interior", why=f"no label at {m}: the reading's class is {g}, not NI "
                                                   "(section 2 item 3)")
    if not has(v):
        v = alt
    elif has(alt) and alt != v:
        out["flags"].append(f"{m}: the flat labels map says {v!r}, the threshold label cell says {alt!r}")
    out.update(label=shown(v), reason=shown(why))
    out["backers"] = DB.backers(key, None, certs, ver)
    out["flags"] += [f"{m}: {x}" for x in DB.backer_flags(out["backers"], shown(v), False)]
    if not has(v):
        return dict(out, state="not computed", why=f"the class at {m} is NI but no label is recorded")
    if v == "void":
        unv = get(rec, ["settings", "documented", "labels_unverified", key])
        return dict(out, state="defect", why=f"the label at {m} is void in the record (a certificate behind it failed "
                                             f"its verification; labels_unverified: {shown(unv)!r})")
    if v == "undecided" and why == "budget":
        return dict(out, state="budget", why=f"the label at {m} is undecided for the budget (section 2 item 5)")
    if v == "undecided" and not has(why):
        return dict(out, state="not computed", why=f"the label at {m} is undecided but its reason is not recorded, so "
                                                   "the budget test of section 2 item 5 cannot be made")
    if v == "interior":
        return dict(out, state="interior", why=f"the label at {m} is interior")
    return dict(out, state="not interior", why=f"the label at {m} is {v}" + (f" ({why})" if has(why) else ""))


def eval_cell(cell, ctx):
    """One cell under section 2 items 3-6 and 9."""
    if cell["kind"] == "not_in_run_set":
        return void("not in the run set (the owner's answer, section 1: the slip refits are not run)",
                    "not in the run set")
    rec = ctx["rec"]
    if rec is None:
        why, cat = ctx["no_rec"]
        return void(why, cat)
    if ctx["hard"]:
        return void(f"defect: the run's setup differs from its frozen row ({len(ctx['hard'])} setup defect(s), listed "
                    "under the run's setup defects)", "defect")
    if cell["kind"] == "class":
        r = cell["record"]
        g, fin = get(rec, r["class"]), get(rec, r["final_class"])
        flags = []
        if has(fin) and has(g) and fin != g and fin != "void":
            flags.append(f"the record's class after the leak step ({fin}) differs from {cell['reading']}'s class ({g})")
        if fin == "void" and g != "void":
            flags.append("the record's class at this margin is void (a certificate behind it failed its verification) "
                         f"while {cell['reading']}'s class is {g}")
        if not has(g):
            return void(f"not computed: {cell['reading']}'s class at {cell['margin']} is not in the record "
                        f"({'/'.join(map(str, r['class']))})", "not computed", observed_final=shown(fin), flags=flags)
        if g == "void":
            return void(f"defect: {cell['reading']}'s class at {cell['margin']} is void in the record (a certificate "
                        "behind it failed its verification)", "defect", observed=g, observed_final=shown(fin))
        if cell["predicted"] == NI and g == NIT:
            flags.append(f"{NIT} is not NI (NI means exactly {NI}, the sub-minimum abbreviations)")
        hit = g == cell["predicted"]
        return dict(status="hit" if hit else "miss", why="", observed=g, observed_final=shown(fin), flags=flags)
    states = [margin_state(rec, cell, m, ctx["certs"], ctx["ver"]) for m in cell["margins"]]
    flags = [f for s in states for f in s["flags"]]
    detail = dict(margins=states)
    interior = [s["margin"] for s in states if s["state"] == "interior"]
    undecided = [s for s in states if s["state"] in CAT_ORDER]
    if cell["kind"] == "not_interior_margins":
        if interior:
            others = [f"{s['margin']}: {s['state']}" for s in undecided]
            return dict(status="miss", why="", note=f"interior at {interior} (section 2 item 5: a miss if any margin is "
                                                    "interior)" + (f"; also {others}" if others else ""),
                        flags=flags, **detail)
        if undecided:
            cat = next(c for c in CAT_ORDER if any(s["state"] == c for s in undecided))
            return void(f"{cat}: no margin is interior, and " + "; ".join(s["why"] for s in undecided)
                        + " (section 2 items 5 and 9)", cat, flags=flags, **detail)
        return dict(status="hit", why="", note="no margin's label is interior: " +
                    "; ".join(s["why"] for s in states), flags=flags, **detail)
    if cell["kind"] == "label":
        s = states[0]
        if s["state"] in CAT_ORDER:
            return void(f"{s['state']}: {s['why']}", s["state"], flags=flags, **detail)
        dep = get(rec, _fmt_path(cell["record"]["dependence"], cell["margins"][0])) \
            if "dependence" in cell["record"] else MISSING
        hit = (s["state"] == "interior") == (cell["predicted"] == "interior")
        return dict(status="hit" if hit else "miss", why="", note=s["why"], observed=s["label"],
                    observed_reason=s["reason"], observed_class=s["cls"], label_dependence=shown(dep),
                    flags=flags, **detail)
    return void(f"unknown cell kind {cell['kind']}", "not computed")


# ------------------------------------------------------------------------------------------- construction checks
def cc9(ctx, cfg):
    """CC-9: D1 under A(b): w_star_outside lists the band (f_dol_in_band), the hidden leaves (hidden_in_box with its
    leaves) and the shape terms (an <unit>.in_box row whose as-built has s_h or s_l outside the exact box)."""
    rec, spec = ctx["rec"], ctx["spec"]
    if rec is None:
        return dict(id="CC-9", status="not evaluated", reasons=[ctx["no_rec"][0]], flags=[], detail=None)
    ov = get(rec, ["settings", "documented", "documented", "overrides"])
    if not (isinstance(ov, dict) and ov.get("open_rows") == "exact"):
        return dict(id="CC-9", status="not evaluated", flags=[], detail=dict(overrides=shown(ov)),
                    reasons=[f"the D1 run is not under open_rows=exact (overrides {shown(ov)!r}; a setup defect)"])
    wso = get(rec, cfg["record"]["w_star_outside"])
    if not isinstance(wso, dict) or not isinstance(wso.get("rows"), list):
        return dict(id="CC-9", status="fail", flags=[], detail=dict(w_star_outside=shown(wso)),
                    reasons=["w_star_outside is not recorded (a quantity not computed)"])
    rows = [x for x in wso["rows"] if isinstance(x, dict)]
    reasons, flags = [], []
    band = [x for x in rows if x.get("check") == cfg["band_check"]]
    leaves = [x for x in rows if x.get("check") == cfg["leaves_check"]]
    tol = cfg["box_tolerance"]
    shape = []
    for x in rows:
        if str(x.get("check", "")).endswith(cfg["shape_check_suffix"]):
            ab = x.get("asbuilt") or {}
            out = {}
            for k, (lo, hi) in cfg["shape_terms"].items():
                v = num(ab.get(k))
                if v is not None and not lo - tol <= v <= hi + tol:
                    out[k] = v
            shape.append(dict(unit=x.get("unit"), check=x.get("check"), shape_terms_outside=out,
                              other_keys={k: v for k, v in ab.items() if k not in cfg["shape_terms"]}))
    listed_leaves = [lv for x in leaves for lv in (x.get("leaves") or [])]
    if not band:
        reasons.append("the band (f_dol_in_band) is not listed")
    else:
        for x in band:
            if num(x.get("value")) != cfg["known_w_star_supply_hz"]:
                flags.append(f"the band row's value is {x.get('value')!r}, not w*'s known supply "
                             f"{cfg['known_w_star_supply_hz']} Hz (design section 5)")
    if not listed_leaves:
        reasons.append("the hidden leaves (hidden_in_box with its leaves) are not listed")
    bad_leaf = [lv for lv in listed_leaves if isinstance(lv, list) and len(lv) == 3 and isinstance(lv[2], list)
                and num(lv[1]) is not None and num(lv[2][0]) - tol <= num(lv[1]) <= num(lv[2][1]) + tol]
    if bad_leaf:
        flags.append(f"{len(bad_leaf)} listed leaf value(s) lie inside their listed box: {bad_leaf[:3]}")
    if not any(s["shape_terms_outside"] for s in shape):
        reasons.append("the shape terms are not listed (no in_box row whose as-built has s_h or s_l outside the "
                       "exact box)" + (f"; in_box rows: {[s['check'] for s in shape]}" if shape else ""))
    n_r = sum(1 for lv in listed_leaves if isinstance(lv, list) and str(lv[0]).endswith(".r"))
    n_u = len(listed_leaves) - n_r
    return dict(id="CC-9", status="fail" if reasons else "pass", reasons=reasons, flags=flags,
                detail=dict(member=wso.get("member"), failed=wso.get("failed"),
                            checks=[x.get("check") for x in rows], band_rows=band,
                            leaves=dict(n_listed=len(listed_leaves), n_roughness=n_r, n_minor_loss=n_u,
                                        rows=[x.get("row") for x in leaves]),
                            shape_rows=shape, slow_line_present=wso.get("slow_line_present")))


def main_ratios(leaves, rx):
    """{leaf: ratio} of the main-pipe roughness leaves (pipe1-4.r, main1-2.r); None when not readable."""
    if not isinstance(leaves, dict):
        return None
    out = {k: num(v) for k, v in leaves.items() if rx.match(str(k))}
    return out or None


def world_ratio_facts(kind, cert_path, cert, cfg, rx):
    wd = cert.get("world_delta") if isinstance(cert, dict) else None
    ratios = main_ratios(get(cert, cfg["record"]["cert_leaves"]) if isinstance(cert, dict) else None, rx)
    faults = get(cert, cfg["record"]["cert_faults"]) if isinstance(cert, dict) else MISSING
    ps = [num(f[2]) for f in (faults if isinstance(faults, list) else [])
          if isinstance(f, (list, tuple)) and len(f) >= 3 and f[0] == "pipe_scaling"]
    line = cfg["line"]
    unread = ratios is None or any(v is None for v in ratios.values())
    at_or_above = sorted(k for k, v in (ratios or {}).items() if v is not None and v >= line)
    eff = None
    if ratios and ps and all(p is not None for p in ps):
        eff = {k: max([v] + ps) for k, v in ratios.items() if v is not None}
    return dict(kind=kind, cert=cert_path, readable=not unread, ratios=ratios, at_or_above_line=at_or_above,
                pipe_scaling=ps or None, effective_with_pipe_scaling=eff,
                why=("" if not unread else ("no world_delta" if wd is None else "no readable main-pipe leaf")))


def cc13_part(ctx, cfg, imports):
    """CC-13 for one A(c) run: every certificate world written (record and disk) or imported (status imported, read
    from its source certificate) has every main-pipe roughness leaf below 8; facts on record rows apart."""
    rx = re.compile(cfg["main_pipe_leaf_regex"])
    name, rec = ctx["name"], ctx["rec"]
    if rec is None and not ctx["written"]["union"]:
        return dict(run=name, status="not evaluated", reasons=[ctx["no_rec"][0]], flags=[], worlds=[])
    pre = []
    if rec is not None:
        ov = get(rec, ["settings", "documented", "documented", "overrides"])
    else:
        # no record line, but certificates on disk (a stopped run): its overrides from run.json's documented line
        docs = [o.get("documented") for o in ctx.get("run_objs") or [] if isinstance(o, dict)
                and isinstance(o.get("documented"), dict)]
        ov = get(docs[-1], ["overrides"]) if docs else MISSING
        pre.append(f"no record line ({ctx['no_rec'][0]}): the certificates on disk are judged; its imports are not "
                   "known without a record"
                   + ("" if ov is not MISSING else "; its overrides are not recorded (no run.json documented line), "
                      "so it is judged as the frozen row's"))
    if (rec is not None or ov is not MISSING) and not (isinstance(ov, dict) and ov.get("open_rows") == "widest"):
        return dict(run=name, status="not evaluated", flags=pre, worlds=[],
                    reasons=[f"the run is not under open_rows=widest (overrides {shown(ov)!r}; a setup defect)"])
    worlds = []
    for p in ctx["written"]["union"]:
        worlds.append(world_ratio_facts("written", p, ctx["certs"].get(p), cfg, rx))
    for e in (imports or {}).get("imports") or []:
        if e.get("status") != "imported":
            continue
        f = e.get("file")
        c = load_json(f) if f and os.path.exists(f) else None
        w = world_ratio_facts("imported", f, c, cfg, rx)
        if c is None:
            w["why"] = "the source certificate is not readable"
        worlds.append(w)
    reasons, flags = [], list(pre)
    hi = [w for w in worlds if w["at_or_above_line"]]
    un = [w for w in worlds if not w["readable"]]
    if hi:
        reasons.append(f"{len(hi)} world(s) with a main-pipe roughness ratio of 8 or more: "
                       + "; ".join(f"{os.path.basename(str(w['cert']))} ({w['kind']}): {w['at_or_above_line']}"
                                   for w in hi))
    if un:
        reasons.append(f"{len(un)} world(s) whose main-pipe ratios could not be read (so the check cannot hold): "
                       + "; ".join(f"{os.path.basename(str(w['cert']))} ({w['kind']}): {w['why']}" for w in un))
    if not worlds:
        flags.append("no certificate world written or imported")
    # record rows (facts only): a member row at or above the line would point at the cap itself
    rows = get(rec, cfg["record"]["hypotheses"]) if rec is not None else MISSING
    rows = rows if isinstance(rows, list) else []
    row_hi = []
    for h in rows:
        rr = main_ratios(get(h, cfg["record"]["row_leaves"]), rx) if isinstance(h, dict) else None
        if rr and h.get("member") is True and any(v is not None and v >= cfg["line"] for v in rr.values()):
            row_hi.append(dict(hid=h.get("hid"), start=h.get("start")))
    if row_hi:
        flags.append(f"{len(row_hi)} member row(s) of the record have a main-pipe ratio of 8 or more (not "
                     f"certificate worlds; checklist): {row_hi[:5]}")
    by_ps = [w for w in worlds if w["pipe_scaling"]]
    if by_ps:
        flags.append(f"{len(by_ps)} world(s) carry a pipe_scaling fault; their effective ratio max(leaf, m) is a fault, "
                     "listed in the data, not judged by this check")
    return dict(run=name, status="fail" if reasons else "pass", reasons=reasons, flags=flags, worlds=worlds,
                n_written=sum(w["kind"] == "written" for w in worlds),
                n_imported=sum(w["kind"] == "imported" for w in worlds), n_record_rows=len(rows))


def combine(cid, parts):
    """A check over several runs: fail when an evaluated run fails, pass when every evaluated run passes, not
    evaluated when none is; the runs not evaluated are listed apart with their reason."""
    ev = [p for p in parts if p["status"] in ("pass", "fail")]
    if not ev:
        st = "not evaluated"
    else:
        st = "fail" if any(p["status"] == "fail" for p in ev) else "pass"
    return dict(id=cid, status=st, parts=parts,
                reasons=[f"{p['run']}: {r}" for p in parts if p["status"] == "fail" for r in p["reasons"]],
                not_evaluated=[f"{p['run']}: {'; '.join(p['reasons'])}" for p in parts
                               if p["status"] not in ("pass", "fail")],
                flags=[f"{p['run']}: {f}" for p in parts for f in p.get("flags") or []])


# ------------------------------------------------------------------------------------------------ item 17 facts
def import_facts_run(ctx, step0, step0_given):
    """Checklist item 17's facts for one run: each import's file, sha256, status and reason, source folder, step-0
    membership at 0.5 and 0.05 Hz, forced/source/sides against the source (the DB scorer's import_facts), and the
    expected list (from step 0 when given, otherwise the transcribed list) against the run's --import-certs. D1 has
    a second expected list (the alternative reading of its row); a given list equal to either is not flagged."""
    rec, spec = ctx["rec"], ctx["spec"]
    if rec is None:
        return None
    imp = spec["imports"]
    pseudo = dict(run=dict(draw_id=spec["draw_id"], imports=dict(source_folders=imp["source_folders"],
                                                                     step0_band=imp["step0_band"])))
    out = DB.import_facts(rec, pseudo, step0, ctx["certs"], step0_given)
    s0 = {_norm(e["cert"]): e for e in step0}
    flags = []
    for e in out["imports"]:
        e["step0_band"] = imp["step0_band"]
        e["member_at_step0"] = e.pop("member_at_step0_0p05")
        st = s0.get(_norm(e["file"])) if e.get("file") else None
        e["step0_membership"] = None if not step0_given else (
            "not in step 0" if st is None else {b: shown(get(st, ["membership", b, "member"])) for b in ("0.5", "0.05")})
        nm = os.path.basename(str(e.get("file")))
        if e.get("status") == "refused":
            r = str(e.get("reason") or "")
            if imp["refusal_expected"] and r.startswith(imp["refusal_expected"]):
                e["note"] = f"refused '{r}', as the row expects (the exact boxes)"
            else:
                flags.append(f"{nm}: refused ({r or 'no reason'})"
                             + ("; under A(c) every step-0 member at 0.5 Hz is a member" if not imp["refusal_expected"]
                                else ""))
        elif e.get("status") != "imported":
            flags.append(f"{nm}: status {e.get('status')!r}")
        if not e["allowed_source"]:
            flags.append(f"{nm}: not an allowed source ({e.get('run_folder')}; section 1: its own 10-08 or stage "
                         "certificates only, no band-refit, trade or smoke certificate)")
        if e["names_file_and_sha256"] and e["sha256_matches_file_now"] is False:
            flags.append(f"{nm}: the recorded sha256 is not the file's sha256 now")
    transcribed = sorted(_norm(p) for p in imp["expected"])
    exp = out["expected_from_step0"] if out["expected_from_step0"] is not None else transcribed
    given = out["import_certs_given"]
    out.update(expected=exp, expected_from=("step 0" if out["expected_from_step0"] is not None else
                                            "the transcribed list (cells-DC.json; --step0 not given)"),
               missing_from_run=sorted(set(exp) - set(given)), not_expected=sorted(set(given) - set(exp)),
               transcribed=transcribed, expected_alternative=None, matches=None)
    if out["expected_from_step0"] is not None and out["expected_from_step0"] != transcribed:
        flags.append(f"step 0's expected list differs from the transcribed list: only in step 0 "
                     f"{sorted(set(exp) - set(transcribed))}; only transcribed {sorted(set(transcribed) - set(exp))}")
    # D1: a second reading of 'imports as in DB but at the run's overrides' (DB's rule at the run's band, 0.5 Hz)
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
        out["note"] = (f"the {len(given)} imports given are the alternative reading's list (members at "
                       f"{alt['step0_band']} Hz at step 0), not DB's {len(exp)}: accepted, as the frozen row reads "
                       "either way (SCORING-NOTES-DC.md judgment 10)")
    else:
        alt_txt = (f"; against the alternative reading (members at {alt['step0_band']} Hz, {len(alt_exp)} files): "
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
def prior_cells(path, expected, stage, opt, inputs):
    """A finished stage's cells from its score JSON, checked against the frozen ids and confidences; a missing one is
    listed as void ("not in the <stage> score file"), never dropped; an extra one is flagged and left out."""
    if not path:
        inputs["missing"].append(f"{opt} not given: stage {stage} is left out of the combined tally")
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
        if abs(float(c.get("conf", -1)) - e["conf"]) > 1e-12:
            flags.append(f"{e['id']}: confidence {c.get('conf')} in the {stage} score, {e['conf']} frozen")
        st = c.get("status")
        ok = st in ("hit", "miss", "void")
        out.append(dict(id=e["id"], stage=stage, conf=e["conf"], status=st if ok else "void",
                        why=c.get("why", "") if ok else f"unknown status {st!r}"))
    extra = sorted(set(got) - {e["id"] for e in expected})
    if extra:
        flags.append(f"cells in the {stage} score file that the frozen {stage} list does not hold: {extra}")
    return out, flags


def tallies(res, da, db, not_blind):
    """Per stage and combined (section 2 item 11). The DC stage holds its 5 cells (section 8: 'DC: 5'); PD-13, which
    section 8 counts apart ('PD-13: 1, void'), is tallied on its own line and kept in the combined total."""
    def wo(cs):
        return [c for c in cs if row_of(c["id"]) not in not_blind]

    dc = [c for c in res if c.get("stage") == "DC"]
    apart = [c for c in res if c.get("stage") != "DC"]
    out = dict(DC=tally(dc), DC_without_PD11_PD12=tally(wo(dc)), not_in_run_set=tally(apart))
    allc, names = dc + apart, ["DC"]
    for nm, cs in (("DA", da), ("DB", db)):
        if cs is not None:
            out[nm] = tally(cs)
            out[f"{nm}_without_PD11_PD12"] = tally(wo(cs))
            allc = cs + allc
            names.insert(len(names) - 1, nm)
    if len(names) > 1:
        key = "total_" + "_".join(names)
        out[key] = tally(allc)
        out[key + "_without_PD11_PD12"] = tally(wo(allc))
    return out


# ----------------------------------------------------------------------------------------------------------- main
def score(cells, runs=None, verify_json=None, step0=None, da_score=None, db_score=None, defects=None,
          stage_not_run=()):
    inputs = _new_inputs()
    runs = runs or {}
    seen = {}
    for nm, p in runs.items():
        key = _norm(p if p.lower().endswith(".jsonl") else os.path.join(p, "records.jsonl"))
        if key in seen:
            inputs["notes"].append(f"--run {nm} and --run {seen[key]} name the same record file {key}: each DC run is "
                                   "its own record folder (section 1)")
        seen[key] = nm
    for nm in stage_not_run or ():
        if nm not in cells["runs"]:
            raise SystemExit(f"error: --stage-not-run {nm!r}: unknown run (runs: {sorted(cells['runs'])})")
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
        c = load_run(nm, cells["runs"][nm], runs.get(nm), nm in (stage_not_run or ()), cells)
        c["certs"] = DB.cert_index(c["written"]["union"])
        c["ver"] = ver
        for k in ("missing", "notes"):
            inputs[k] += [f"{nm}: {x}" for x in c["inputs"][k]]
        ctxs[nm] = c
    dfx = DB.load_defects(defects, {c["id"] for c in cells["cells"]}, inputs)
    res = []
    for c in cells["cells"]:
        r = eval_cell(c, ctxs.get(c["run"])) if c["run"] else eval_cell(c, None)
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
            # a run with no record line (declared not run, or failed to finish) that left certificates on disk:
            # CC-10 covers every certificate written, so the disk listing is checked
            cc10["flags"] = [f for f in cc10["flags"] if not f.startswith("the record's list and the disk differ")] + [
                f"no record line ({c['no_rec'][0]}): the {len(c['written']['union'])} certificate(s) on disk are "
                "checked"]
        cc10 = dict(cc10, run=nm)
        per_run[nm] = dict(name=nm, draw=c["spec"]["draw"], draw_id=c["spec"]["draw_id"],
                           open_rows=c["spec"]["open_rows"], overrides_frozen=c["spec"]["overrides"],
                           frozen_text=c["spec"]["frozen_text"], path=c["path"], record=c["rec_facts"],
                           not_run=c["no_rec"][0] if c["rec"] is None else None, setup=c["setup"],
                           setup_defects=c["hard"], setup_flags=c["soft"], item17_imports=imp, cc10=cc10,
                           written_certificates=c["written"], facts=run_facts(c))
        per_run[nm]["_imp_obj"] = imp
    ccfg = cells["construction_checks"]
    cc9_res = cc9(ctxs[ccfg["CC-9"]["run"]], ccfg["CC-9"]) if ccfg["CC-9"]["run"] in ctxs else \
        dict(id="CC-9", status="not evaluated", reasons=["no D1 run in the cells"], flags=[], detail=None)
    cc9_res["run"] = ccfg["CC-9"]["run"]
    cc10_all = combine("CC-10", [per_run[nm]["cc10"] for nm in ccfg["CC-10"]["runs"] if nm in per_run])
    cc13_all = combine("CC-13", [cc13_part(ctxs[nm], ccfg["CC-13"], per_run[nm]["_imp_obj"])
                                 for nm in ccfg["CC-13"]["runs"] if nm in ctxs])
    for v in per_run.values():
        v.pop("_imp_obj", None)
    da, da_flags = prior_cells(da_score, cells["da_cells"], "DA", "--da-score", inputs)
    db, db_flags = prior_cells(db_score, cells["db_cells"], "DB", "--db-score", inputs)
    return dict(stage="DC", cells_file_note=cells["note"], runs=per_run, cells=res,
                construction=[cc9_res, cc10_all, cc13_all],
                tally=tallies(res, da, db, set(cells["not_blind_rows"])), da_cells=da, db_cells=db,
                prior_flags=da_flags + db_flags, inputs=inputs)


def run_facts(c):
    """Facts printed beside a run's cells for the checklist: main's and primary's classes, the record's class, and
    primary's hi labels with their reasons (no margins, no closeness)."""
    rec = c["rec"]
    if rec is None:
        return None
    s = ["settings", "documented"]
    out = dict(main_class=shown(get(rec, s + ["readings", "main", "cls"])),
               primary_class=shown(get(rec, s + ["readings", "primary", "cls"])),
               record_class=shown(get(rec, s + ["class"])),
               primary_hi={}, budget=shown(get(rec, s + ["budget"])),
               threshold={k: shown(get(rec, s + ["threshold", k])) for k in ("cpu_s", "cap_s", "second_pass")},
               w_star_member=shown(get(rec, s + ["documented", "w_star_outside", "member"])))
    for m in ("power_0.10", "ln3", "ln10"):
        out["primary_hi"][m] = dict(label=shown(get(rec, s + ["labels", f"primary/{m}:hi"])),
                                    reason=shown(get(rec, s + ["threshold", "readings", "primary", "labels", f"{m}:hi",
                                                               "reason"])))
    return out


def fmt_cls(d):
    if not isinstance(d, dict):
        return str(d)
    return " / ".join(f"{d.get(m)}" for m in ("power_0.10", "ln3", "ln10"))


def print_report(rep, out=sys.stdout):
    w = out.write
    w("Stage DC (documented-only, predictions frozen c9cb216)\n")
    for nm, r in rep["runs"].items():
        w(f"\nRun {nm}: {r['draw']} ({r['draw_id']}), {r['open_rows']}, frozen overrides {r['overrides_frozen']}\n")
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
            w(f"  main class {fmt_cls(fx['main_class'])}; primary class {fmt_cls(fx['primary_class'])}; record class "
              f"{fmt_cls(fx['record_class'])} (power 0.10 / ln 3 / ln 10)\n")
            w("  primary at hi: " + "; ".join(f"{m} {v['label']}" + (f" ({v['reason']})" if v["reason"] else "")
                                             for m, v in fx["primary_hi"].items()) + "\n")
        for c in [c for c in rep["cells"] if c.get("run") == nm]:
            extra = c.get("why") if c["status"] == "void" else (c.get("note") or
                                                                (f"observed {c.get('observed')}" if c.get("observed")
                                                                 is not None else ""))
            w(f"  {c['id']:9s} conf {c['conf']:.2f}  {c['status']:5s}  {extra}\n")
            for fl in c.get("flags") or []:
                w(f"  {'':9s} flag: {fl}\n")
            if c.get("observed") == "interior" and c.get("label_dependence") is not None:
                w(f"  {'':9s} label_dependence (checklist item 20; the cell scores the label as recorded, section 2 "
                  f"item 5): {c['label_dependence']}\n")
            for mg in c.get("margins") or []:
                if isinstance(mg, dict) and "backers" in mg:
                    for b in mg["backers"]:
                        w(f"  {'':9s} {mg['margin']} backer: {DB.run_folder_of(b['cert']) or '?'}/"
                          f"{os.path.basename(b['cert'])}: separate verify {fmt_verify(b['verify'])}\n")
        imp = r["item17_imports"]
        if imp is not None:
            ea = imp.get("expected_alternative")
            w(f"  imports (item 17 facts): {imp['n_imported']} imported, {imp['n_refused']} refused, "
              f"{len(imp['import_certs_given'])} given; expected {len(imp['expected'])} ({imp['expected_from']})"
              + (f", or {len(ea['expected'])} under the alternative reading (members at {ea['step0_band']} Hz)"
                 if ea else "") + "\n")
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
                  f"sides equal {e['sides']['equal']}\n")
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
        if c["id"] == "CC-13":
            for p in c.get("parts") or []:
                if p["status"] in ("pass", "fail"):
                    w(f"         {p['run']}: {p['status']} over {p['n_written']} written and {p['n_imported']} "
                      "imported certificate world(s)\n")
    w("  a failure is a defect (section 2 item 10): the stage stops until the owner is asked; affected cells go to "
      "--defects\n")
    w("\nTally (section 2 item 11; void cells listed once per stage; PD-13 apart from DC, as section 8 counts it, "
      "and inside the combined total):\n")
    for k, t in rep["tally"].items():
        if k == "not_in_run_set":
            w(f"  {k:36s} " + (", ".join(f"{cid} void ({why})" for cid, why in t["void"]) or "none") + "\n")
            continue
        w(f"  {k:36s} {fmt_tally(t)}\n")
        if k in ("DC", "DA", "DB"):
            for cid, why in t["void"]:
                w(f"  {'':36s} void {cid}: {why}\n")
    for f in rep["prior_flags"]:
        w(f"  prior-stage flag: {f}\n")
    if rep["inputs"]["missing"] or rep["inputs"]["notes"]:
        w("\nInputs missing or noted:\n")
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
    ap.add_argument("--cells", default=os.path.join(HERE, "cells-DC.json"))
    ap.add_argument("--run", action="append", default=[], metavar="NAME=FOLDER")
    ap.add_argument("--verify-json", nargs="+", default=[])
    ap.add_argument("--step0", nargs="+", default=[])
    ap.add_argument("--da-score", default=None)
    ap.add_argument("--db-score", default=None)
    ap.add_argument("--defects", default=None)
    ap.add_argument("--stage-not-run", nargs="+", default=[], metavar="NAME")
    ap.add_argument("--json-out", default=None)
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--self-test-record",
                    default="D:/worldparts-data/labeller/runs/doconly-smoke-20261015-b-widest/records.jsonl")
    a = ap.parse_args(argv)
    with open(a.cells, encoding="utf-8") as fh:
        cells = json.load(fh)
    if a.self_test:
        return self_test(cells, a.self_test_record)
    rep = score(cells, parse_runs(a.run, cells), a.verify_json, a.step0, a.da_score, a.db_score, a.defects,
                a.stage_not_run)
    print_report(rep)
    if a.json_out:
        with open(a.json_out, "w", encoding="utf-8", newline="\n") as fh:
            json.dump(rep, fh, indent=1, default=_default)
    return 0


# ------------------------------------------------------------------------------------------------------ self-test
M3 = ("power_0.10", "ln3", "ln10")


def _skeleton():
    return dict(schema="labeller-record/1", label="", draw=dict(id="", locator={}),
                labeller=dict(code_sha256="", source=dict(version="")), sub_minimum=dict(on=True), documented={},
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
    return copy.deepcopy(rec if rec is not None else _skeleton()), src


def _synth(base, spec):
    """A DC-shaped record from the smoke record's structure: the run's draw id, frozen overrides, budget,
    --stage1-also and bands, and clean slates for the fields the scorer reads. Default outcome: every class absorbed
    (no labels)."""
    rec = copy.deepcopy(base)
    rec.setdefault("draw", {})["id"] = spec["draw_id"]
    rec["draw"]["locator"] = dict(kind="pickle", path=spec["draw_path"].lower() + "/task.pkl")
    rec["label"] = "synthetic self-test record (not a run); predictions frozen c9cb216"
    rec.setdefault("labeller", {}).setdefault("source", {})["version"] = spec["source_version"]
    rec["labeller"]["code_sha256"] = spec["package_sha12"] + "0" * 52
    rec["sub_minimum"] = dict(on=True, w_d="sub_minimum", sha256="0" * 64, stage1_also=spec["stage1_also"],
                              stage1_also_source="")
    ov = dict(spec["overrides"])
    doc = dict(on=True, sha256="0" * 64, overrides=dict(ov), band_role=spec["band_role"], slip_reading=ov["slip"],
               open_rows=spec["record_open_rows"])
    rec["documented"] = dict(doc, import_certs=[])
    rec["isolation"] = dict(ok=True)
    rec["verify"] = []
    rec.setdefault("settings", {})
    s = rec["settings"].setdefault("documented", {})
    s["documented"] = dict(doc, imports=[], label_dependence={},
                           w_star_outside=dict(member=True, failed=[], rows=[], slow_line_present=False))
    s["isolation"] = dict(ok=True)
    rds = ("main", "primary", "unforced", "own_search")
    s["readings"] = {rd: dict(cls={m: "absorbed" for m in M3}, kl_overlapping=1.0) for rd in rds}
    s["class"] = {m: "absorbed" for m in M3}
    s["labels"] = {}
    s["threshold"] = dict(readings={rd: dict(labels={}) for rd in rds}, cpu_s=1.0, cap_s=600.0, second_pass=False)
    s["families"] = {}
    s["certificates"] = []
    s["hypotheses"] = []
    s["band"] = [dict(fault=b.split(":")[1]) for b in spec["bands"]]
    s["bounded_by"] = [f"budget {float(spec['budget_min'])} CPU-min"]
    s["stage1f"] = (dict(source="", labels=spec["stage1_also"], fits=[dict(label=spec["stage1_also"], hid="H09",
                                                                          status="fitted")])
                    if spec["stage1_also"] else [])
    s.pop("void", None)
    s.pop("labels_unverified", None)
    return rec


def _ni(rec, rd, margins=M3):
    for m in margins:
        rec["settings"]["documented"]["readings"][rd]["cls"][m] = NI


def _lab(rec, rd, m, label, reason="r", b="hi"):
    s = rec["settings"]["documented"]
    s["labels"][f"{rd}/{m}:{b}"] = label
    s["threshold"]["readings"].setdefault(rd, dict(labels={}))["labels"][f"{m}:{b}"] = dict(
        label=label, reason=reason, families={}, within=[])


LEAVES_TRAIN = {"unit.suction.r": 0.9, "unit.suction.u": 1.0, "pipe1.r": 1.5, "pipe1.u": 1.0, "pipe2.r": 2.0,
                "pipe2.u": 1.0, "pipe3.r": 1.1, "pipe3.u": 1.0, "pipe4.r": 0.8, "pipe4.u": 1.0, "pipe5.r": 9.5,
                "pipe5.u": 1.0}


def _cert(leaves=None, faults=None, **kw):
    lv = dict(LEAVES_TRAIN)
    lv.update(leaves or {})
    c = dict(schema="labeller-cert/1", setting="documented", roles=["w-hat"],
             world_delta=dict(faults=faults or [], asbuilt={}, f_dol=50.0, leaves=lv, sensor=None))
    c.update(kw)
    return c


def _write_run(tmp, folder, rec, spec, certs=None, verify=None, run_argv=True, records=True, extra_lines=(),
               argv_patch=None, earlier_patches=()):
    d = os.path.join(tmp, folder)
    sub = os.path.join(d, "certs", spec["draw_id"].replace("/", "_"))
    os.makedirs(sub, exist_ok=True)
    paths = []
    for fn, body in (certs or {}).items():
        p = os.path.join(sub, fn)
        with open(p, "w", encoding="utf-8", newline="\n") as fh:
            json.dump(body, fh)
        paths.append(_norm(p))
    if rec is not None:
        rec = copy.deepcopy(rec)
        if rec["settings"]["documented"].get("certificates") == "ALL":
            rec["settings"]["documented"]["certificates"] = list(paths)
    if records and rec is not None:
        with open(os.path.join(d, "records.jsonl"), "w", encoding="utf-8", newline="\n") as fh:
            for ln in extra_lines:
                fh.write(ln + "\n")
            fh.write(json.dumps(rec) + "\n")
    if run_argv:
        argv = ["labeller.py", "--draw", spec["draw_path"], "--draw-id", spec["draw_id"], "--setting", "documented",
                "--sub-minimum", "on", "--budget", f"{spec['budget_min']:g}"]
        for k, v in spec["overrides"].items():
            argv += ["--doc-override", f"{k}={v:g}" if isinstance(v, float) else f"{k}={v}"]
        if spec["stage1_also"]:
            argv += ["--stage1-also", spec["stage1_also"]]
        for b in spec["bands"]:
            argv += ["--band", b]
        # the labeller appends per launch: the argv line, then the documented line; earlier launches come first
        launches = [p(list(argv)) for p in earlier_patches] + [argv_patch(list(argv)) if argv_patch else argv]
        with open(os.path.join(d, "run.json"), "w", encoding="utf-8", newline="\n") as fh:
            for a in launches:
                fh.write(json.dumps(dict(time="2026-10-16 00:00:00", argv=a)) + "\n")
                fh.write(json.dumps(dict(documented=dict(overrides=dict(spec["overrides"])))) + "\n")
    vp = None
    if verify is not None:
        vp = os.path.join(tmp, folder + "-verify.json")
        with open(vp, "w", encoding="utf-8", newline="\n") as fh:
            for p in paths:
                ok = verify.get(os.path.basename(p), True)
                if ok is None:
                    continue
                fh.write(json.dumps(dict(cert=p, ok=ok, diffs={}), indent=1) + "\n")
            fh.write(json.dumps(dict(verified=len(paths), failed=0)) + "\n")
    return d, vp


def _wso_d1(band=True, leaves=True, shape=True):
    rows = []
    if band:
        rows.append(dict(check="f_dol_in_band", row="5a", value=48.0, f_nom=50.0, band=0.5))
    rows.append(dict(check="TP1.in_box", row="1-4", unit="TP1", what="in_box",
                     asbuilt=dict(f_q=1.03, f_h=1.0, s_h=(-0.02 if shape else 0.0), f_l=1.1,
                                  s_l=(0.06 if shape else 0.0))))
    if leaves:
        rows.append(dict(check="hidden_in_box", row="6", leaves=[["pipe1.r", 1.4, [1.0, 1.000000001]],
                                                                 ["pipe1.u", 0.95, [1.0, 1.000000001]]]))
    rows.append(dict(check="slow_line", row="5a (D: task.md)", unit="TP1"))
    return dict(member=False, failed=[r["check"] for r in rows if r["check"] != "slow_line"], rows=rows,
                slow_line_present=True)


def self_test(cells, smoke):
    base, src = _base(smoke)
    R = cells["runs"]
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

    def good():
        """Every cell a hit: k10022 primary absorbed (no labels), main absorbed; k13064 primary NI with threshold ties;
        D1 main NI at ln10 and primary interior at power 0.10 with a backer; D1's w_star_outside lists all three."""
        k22 = _synth(base, R["k10022"])
        k64 = _synth(base, R["k13064"])
        _ni(k64, "primary")
        for m in M3:
            _lab(k64, "primary", m, "threshold_tie", "the twin lies within the margin")
        d1 = _synth(base, R["d1"])
        _ni(d1, "main")
        _ni(d1, "primary", ["power_0.10"])
        _lab(d1, "primary", "power_0.10", "interior", "an interior world within the margin")
        d1["settings"]["documented"]["documented"]["w_star_outside"] = _wso_d1()
        d1["settings"]["documented"]["documented"]["label_dependence"] = {
            "primary/power_0.10:hi": dict(n_worlds=1, slip_dependent=False, iso_reading_dependent=False,
                                          fails_claim_2b=False)}
        for r in (k22, k64, d1):
            r["settings"]["documented"]["certificates"] = "ALL"
        return k22, k64, d1

    cert_int = _cert(roles=["interior-hi"], backs_labels=["primary/power_0.10:hi"])

    with tempfile.TemporaryDirectory(prefix="doconly-dc-selftest-") as tmp:
        def run3(name, k22, k64, d1, c22=None, c64=None, cd1=None, v22=None, v64=None, vd1=None, **kw):
            p22, f22 = _write_run(tmp, f"{name}-k22", k22, R["k10022"], certs=c22 or {"documented-w-hat.json": _cert()},
                                  verify=v22 or {})
            p64, f64 = _write_run(tmp, f"{name}-k64", k64, R["k13064"], certs=c64 or {"documented-w-hat.json": _cert()},
                                  verify=v64 or {})
            pd1, fd1 = _write_run(tmp, f"{name}-d1", d1, R["d1"],
                                  certs=cd1 or {"documented-interior-hi.json": cert_int}, verify=vd1 or {})
            return score(cells, dict(k10022=p22, k13064=p64, d1=pd1), [f22, f64, fd1], **kw)

        # 0. format: the smoke record's structure with only the id and overrides set, for each run; not a score
        for nm in RUN_ORDER:
            fmt = copy.deepcopy(base)
            fmt.setdefault("draw", {})["id"] = R[nm]["draw_id"]
            for blk in (fmt.setdefault("documented", {}),
                        fmt.setdefault("settings", {}).setdefault("documented", {}).setdefault("documented", {})):
                blk["overrides"] = dict(R[nm]["overrides"])
            p, v = _write_run(tmp, f"format-{nm}", fmt, R[nm], verify={})
            try:
                rep = score(cells, {nm: p}, [v])
                ok = all(r["status"] in ("hit", "miss", "void") for r in rep["cells"])
                check(f"format ({nm}): the smoke structure scores end to end", ok, st(rep))
                print(f"        format test {nm} (not a score): "
                      f"{ {k: v for k, v in st(rep).items() if cell(rep, k)['run'] == nm} }; "
                      f"setup defects {len(rep['runs'][nm]['setup_defects'])}")
            except Exception as e:  # noqa: BLE001
                check(f"format ({nm}): the smoke structure scores end to end", False, f"{type(e).__name__}: {e}")

        # 1. every cell a hit; CC-9, CC-10 and CC-13 pass; PD-13 void (not in the run set)
        k22, k64, d1 = good()
        rep = run3("allhit", k22, k64, d1)
        S = st(rep)
        check("hit: PD-8.1 (primary absorbed at every margin: no label), PD-8.2 (main absorbed)",
              S["PD-8.1"] == "hit" and S["PD-8.2"] == "hit", (S, cell(rep, "PD-8.1")))
        check("hit: PD-9 (primary NI, threshold ties at every margin)", S["PD-9"] == "hit", cell(rep, "PD-9"))
        check("hit: PD-10.1 (main NI at ln10) and PD-10.2 (primary interior at power 0.10)",
              S["PD-10.1"] == "hit" and S["PD-10.2"] == "hit", (cell(rep, "PD-10.1"), cell(rep, "PD-10.2")))
        check("PD-13 void: not in the run set", S["PD-13"] == "void" and cat(rep, "PD-13") == "not in the run set",
              cell(rep, "PD-13"))
        check("CC-9, CC-10, CC-13 pass", ccs(rep) == {"CC-9": "pass", "CC-10": "pass", "CC-13": "pass"},
              rep["construction"])
        check("no setup defect or flag on clean synthetic runs",
              all(not r["setup_defects"] and not r["setup_flags"] for r in rep["runs"].values()),
              {k: (r["setup_defects"], r["setup_flags"]) for k, r in rep["runs"].items()})
        check("PD-10.2 prints its backer with the separate verify result, and its label_dependence (item 20)",
              "backer:" in text(rep) and "separate verify passed" in text(rep)
              and "label_dependence (checklist item 20" in text(rep), text(rep)[:2000])
        check("tally DC: 5/5 hits and no void; PD-13 apart (section 8), void, not in the run set",
              rep["tally"]["DC"]["hits"] == 5 and rep["tally"]["DC"]["scored"] == 5 and not rep["tally"]["DC"]["void"]
              and [x[0] for x in rep["tally"]["not_in_run_set"]["void"]] == ["PD-13"]
              and "not_in_run_set                       PD-13 void (not in the run set" in text(rep),
              (rep["tally"], text(rep)[-1500:]))
        t = text(rep)
        check("report: no closeness words (addendum 5's rule for lines)",
              not re.search(r"close to|knife|distance to|margin to the line|near the line", t, re.I), t[:500])

        # 2. misses
        k22, k64, d1 = good()
        _ni(k22, "primary", ["ln10"])
        _lab(k22, "primary", "ln10", "interior", "an interior world within the margin")       # interior at one margin
        k22["settings"]["documented"]["readings"]["main"]["cls"]["power_0.10"] = NI            # main NI, not Ab
        _ni(k64, "primary")
        _lab(k64, "primary", "power_0.10", "interior", "x")                                     # interior ...
        _lab(k64, "primary", "ln3", "undecided", "budget")                                      # ... beside a budget
        d1["settings"]["documented"]["readings"]["main"]["cls"]["ln10"] = "misfit_answer_changing"
        d1["settings"]["documented"]["readings"]["primary"]["cls"]["power_0.10"] = "misfit_answer_preserving"
        del d1["settings"]["documented"]["labels"]["primary/power_0.10:hi"]
        rep = run3("miss", k22, k64, d1)
        S = st(rep)
        check("miss: PD-8.1 interior at ln10 only", S["PD-8.1"] == "miss", cell(rep, "PD-8.1"))
        check("miss: PD-8.2 main NI, not Ab", S["PD-8.2"] == "miss", cell(rep, "PD-8.2"))
        check("miss: PD-9 interior at power 0.10 beside a budget label at ln3 (any interior margin is a miss)",
              S["PD-9"] == "miss", cell(rep, "PD-9"))
        check("miss: PD-10.1 main MC at ln10", S["PD-10.1"] == "miss", cell(rep, "PD-10.1"))
        check("miss (item 3 departure): PD-10.2 primary's class MP, so no label", S["PD-10.2"] == "miss",
              cell(rep, "PD-10.2"))
        k22, k64, d1 = good()
        d1["settings"]["documented"]["readings"]["main"]["cls"]["ln10"] = NIT
        _lab(d1, "primary", "power_0.10", "threshold_tie", "the twin lies within the margin")
        rep = run3("miss2", k22, k64, d1)
        S = st(rep)
        check("miss: PD-10.1 main NI(tol) is not NI, flagged", S["PD-10.1"] == "miss"
              and any("is not NI" in f for f in cell(rep, "PD-10.1")["flags"]), cell(rep, "PD-10.1"))
        check("miss: PD-10.2 another label (threshold_tie)", S["PD-10.2"] == "miss", cell(rep, "PD-10.2"))

        # 3. "not interior" hits through other labels and undecided for another reason
        k22, k64, d1 = good()
        _ni(k22, "primary")
        _lab(k22, "primary", "power_0.10", "undecided", "twin_not_member")
        _lab(k22, "primary", "ln3", "near_threshold", "twin_outside_margin")
        _lab(k22, "primary", "ln10", "gold_near_threshold", "g")
        rep = run3("hitlabels", k22, k64, d1)
        check("hit (item 4/5): PD-8.1 with undecided (not budget), near_threshold, gold_near_threshold",
              st(rep)["PD-8.1"] == "hit", cell(rep, "PD-8.1"))

        # 4. voids
        k22, k64, d1 = good()
        _ni(k22, "primary", ["ln3"])
        _lab(k22, "primary", "ln3", "undecided", "budget")                                     # budget, none interior
        del k22["settings"]["documented"]["readings"]["main"]["cls"]["power_0.10"]            # class missing
        _ni(k64, "primary")
        _lab(k64, "primary", "power_0.10", "threshold_tie", "t")
        _lab(k64, "primary", "ln3", "threshold_tie", "t")
        k64["settings"]["documented"]["labels"]["primary/ln10:hi"] = "void"                   # a void label
        k64["settings"]["documented"]["threshold"]["readings"]["primary"]["labels"]["ln10:hi"] = dict(
            label="void", reason="r", unverified="interior")
        k64["settings"]["documented"]["labels_unverified"] = {"primary/ln10:hi": "interior"}
        d1["settings"]["documented"]["readings"]["main"]["cls"]["ln10"] = "void"
        _lab(d1, "primary", "power_0.10", "undecided", "budget")
        rep = run3("void", k22, k64, d1)
        S = st(rep)
        check("void (budget): PD-8.1 none interior, ln3 undecided for the budget",
              S["PD-8.1"] == "void" and cat(rep, "PD-8.1") == "budget", cell(rep, "PD-8.1"))
        check("void (not computed): PD-8.2 main's class missing", S["PD-8.2"] == "void"
              and cat(rep, "PD-8.2") == "not computed", cell(rep, "PD-8.2"))
        check("void (defect): PD-9 a void label, none interior", S["PD-9"] == "void" and cat(rep, "PD-9") == "defect",
              cell(rep, "PD-9"))
        check("void (defect): PD-10.1 main's class void", S["PD-10.1"] == "void" and cat(rep, "PD-10.1") == "defect",
              cell(rep, "PD-10.1"))
        check("void (budget): PD-10.2 undecided for the budget", S["PD-10.2"] == "void"
              and cat(rep, "PD-10.2") == "budget", cell(rep, "PD-10.2"))
        k22, k64, d1 = good()
        del k64["settings"]["documented"]["readings"]["primary"]["cls"]["ln10"]
        k22["settings"]["documented"]["readings"]["primary"]["cls"]["ln3"] = NI
        k22["settings"]["documented"]["labels"]["primary/ln3:hi"] = "undecided"            # no reason recorded
        dfp = os.path.join(tmp, "defects.csv")
        with open(dfp, "w", encoding="utf-8") as fh:
            fh.write("cell, item, note\nPD-10.2, 16, synthetic defect for the self-test\n")
        rep = run3("void2", k22, k64, d1, defects=dfp)
        S = st(rep)
        check("void (not computed): PD-9 primary's class missing at ln10, none interior",
              S["PD-9"] == "void" and cat(rep, "PD-9") == "not computed", cell(rep, "PD-9"))
        check("void (not computed): PD-8.1 undecided with no recorded reason",
              S["PD-8.1"] == "void" and cat(rep, "PD-8.1") == "not computed", cell(rep, "PD-8.1"))
        check("void (defect from --defects): PD-10.2, the underlying hit kept",
              S["PD-10.2"] == "void" and cat(rep, "PD-10.2") == "defect"
              and cell(rep, "PD-10.2")["underlying"]["status"] == "hit", cell(rep, "PD-10.2"))

        # 5. the cut D1 run; a run not given; missing records
        k22, k64, d1 = good()
        p22, f22 = _write_run(tmp, "cut-k22", k22, R["k10022"], certs={"documented-w-hat.json": _cert()}, verify={})
        p64, f64 = _write_run(tmp, "cut-k64", k64, R["k13064"], certs={"documented-w-hat.json": _cert()}, verify={})
        rep = score(cells, dict(k10022=p22, k13064=p64), [f22, f64], stage_not_run=["d1"])
        S = st(rep)
        check("cut D1 (--stage-not-run d1): PD-10.1 and PD-10.2 void, stage not run",
              S["PD-10.1"] == "void" and S["PD-10.2"] == "void" and cat(rep, "PD-10.1") == "stage not run"
              and "may be cut" in cell(rep, "PD-10.1")["why"], cell(rep, "PD-10.1"))
        check("cut D1 with no folder: CC-9 not evaluated; CC-10 and CC-13 still evaluated on the other runs, D1 listed "
              "apart",
              ccs(rep)["CC-9"] == "not evaluated" and ccs(rep)["CC-10"] == "pass" and ccs(rep)["CC-13"] == "pass"
              and not rep["construction"][1]["reasons"]
              and any(x.startswith("d1: stage not run") for x in rep["construction"][1]["not_evaluated"])
              and "not evaluated: d1: stage not run" in text(rep), rep["construction"])
        check("cut D1: the DC tally has 3 scored cells and voids PD-10.1, PD-10.2 (PD-13 apart)",
              rep["tally"]["DC"]["scored"] == 3 and sorted(x[0] for x in rep["tally"]["DC"]["void"])
              == ["PD-10.1", "PD-10.2"], rep["tally"]["DC"])
        # A-P2: a stopped D1 run that left certificates: --stage-not-run d1 and --run d1=<folder> together
        rep = run3("cutcerts", k22, k64, d1, stage_not_run=["d1"])
        check("stopped D1 with its folder given: cells void (stage not run), its certificates checked by CC-10 "
              "(pass when verified)",
              cat(rep, "PD-10.2") == "stage not run" and rep["runs"]["d1"]["cc10"]["status"] == "pass"
              and ccs(rep)["CC-10"] == "pass" and not rep["construction"][1]["not_evaluated"]
              and any("on disk are checked" in f for f in rep["runs"]["d1"]["cc10"]["flags"])
              and any("declared not run, but --run d1" in m for m in rep["inputs"]["notes"]),
              (rep["runs"]["d1"]["cc10"], rep["inputs"]["notes"]))
        rep = run3("cutcerts-unv", k22, k64, d1, stage_not_run=["d1"], vd1={"documented-interior-hi.json": None})
        check("stopped D1 with its folder given: a certificate missing from the separate verify fails CC-10",
              ccs(rep)["CC-10"] == "fail" and any(r.startswith("d1:") for r in rep["construction"][1]["reasons"]),
              rep["construction"][1])
        rep = run3("cutcerts-k64", k22, k64, d1, c64={"documented-a.json": _cert(leaves={"main1.r": 8.0})},
                   stage_not_run=["k13064"])
        p13 = next(p for p in rep["construction"][2]["parts"] if p["run"] == "k13064")
        check("stopped A(c) run with its folder given: CC-13 judges the certificates it wrote (main1.r at 8 fails)",
              cat(rep, "PD-9") == "stage not run" and p13["status"] == "fail" and ccs(rep)["CC-13"] == "fail"
              and any("no record line" in f for f in p13["flags"]), p13)
        p22, f22 = _write_run(tmp, "only-k22", k22, R["k10022"], certs={"documented-w-hat.json": _cert()}, verify={})
        rep = score(cells, dict(k10022=p22), [f22])
        S = st(rep)
        check("runs not given: their cells void (stage not run) and listed as missing inputs",
              S["PD-9"] == "void" and cat(rep, "PD-9") == "stage not run" and S["PD-10.2"] == "void"
              and any("--run k13064" in m for m in rep["inputs"]["missing"])
              and any("--run d1" in m for m in rep["inputs"]["missing"]), (S, rep["inputs"]))
        os.makedirs(os.path.join(tmp, "norec"), exist_ok=True)
        os.makedirs(os.path.join(tmp, "partial"), exist_ok=True)
        with open(os.path.join(tmp, "partial", "records.partial.json"), "w", encoding="utf-8") as fh:
            fh.write("{}")
        other = _synth(base, R["d1"])
        other["draw"]["id"] = "head/somewhere/else"
        other["draw"]["locator"]["path"] = "d:/worldparts-data/somewhere/else/task.pkl"   # another draw's path too
        pod, fod = _write_run(tmp, "otherdraw", other, R["d1"], verify={}, extra_lines=['{"truncated": '])
        rep = score(cells, dict(k10022=os.path.join(tmp, "norec"), k13064=os.path.join(tmp, "partial"), d1=pod),
                    [fod])
        check("no records.jsonl: void, stage not run (record file listed missing)",
              cat(rep, "PD-8.1") == "stage not run" and any("k10022: record file" in m for m in rep["inputs"]["missing"]),
              (cell(rep, "PD-8.1"), rep["inputs"]))
        check("only records.partial.json: void, run failed to finish", cat(rep, "PD-9") == "run failed to finish",
              cell(rep, "PD-9"))
        check("no line of the draw (a truncated line listed): void, run failed to finish",
              cat(rep, "PD-10.1") == "run failed to finish" and rep["runs"]["d1"]["record"]["unreadable_lines"] == [1],
              (cell(rep, "PD-10.1"), rep["runs"]["d1"]["record"]))
        k22, k64, d1 = good()
        p2, f2 = _write_run(tmp, "twolines", k22, R["k10022"], verify={},
                            extra_lines=[json.dumps(_synth(base, R["k10022"]) | {"label": "first line"})])
        rep = score(cells, dict(k10022=p2), [f2])
        check("two lines of the draw: the last is scored and noted",
              st(rep)["PD-8.1"] == "hit" and "the last" in rep["runs"]["k10022"]["record"].get("note", ""),
              rep["runs"]["k10022"]["record"])
        pm, fm = _write_run(tmp, "mixed", k22, R["k10022"], verify={},
                            extra_lines=[json.dumps(_synth(base, R["k13064"]))])
        rep = score(cells, dict(k10022=pm, k13064=pm), [fm])
        check("one folder for two runs: noted, the record file holding other draws flagged; k13064 scored on its own "
              "record (stage1_also none), the shared run.json's --stage1-also of k10022 flagged (the record decides)",
              st(rep)["PD-8.1"] == "hit" and st(rep)["PD-9"] == "hit" and not rep["runs"]["k13064"]["setup_defects"]
              and any("--stage1-also on the last command line is 'pipe_scaling'" in f and "the record decides" in f
                      for f in rep["runs"]["k13064"]["setup_flags"])
              and any("name the same record file" in m for m in rep["inputs"]["notes"])
              and any("other draws" in f for f in rep["runs"]["k10022"]["setup_flags"]),
              (rep["inputs"]["notes"], rep["runs"]["k10022"]["setup_flags"], rep["runs"]["k13064"]["setup_flags"]))

        # 6. setup defects (void every cell of that run) and soft flags
        cases = [
            ("k10022 at open_rows=exact", "k10022", lambda r: [b.__setitem__("overrides", dict(
                R["k10022"]["overrides"], open_rows="exact")) for b in (r["documented"],
                                                                       r["settings"]["documented"]["documented"])],
             None),
            ("k13064 budget 30 (argv and bounded_by)", "k13064",
             lambda r: r["settings"]["documented"].__setitem__("bounded_by", ["budget 30.0 CPU-min"]),
             lambda a: [("30" if (i > 0 and a[i - 1] == "--budget") else x) for i, x in enumerate(a)]),
            ("k10022 without --stage1-also pipe_scaling", "k10022",
             lambda r: r["sub_minimum"].__setitem__("stage1_also", None),
             lambda a: [x for i, x in enumerate(a) if x != "--stage1-also" and not (i > 0 and a[i - 1] ==
                                                                                   "--stage1-also")]),
            ("k13064 with a --stage1-also the row does not name", "k13064",
             lambda r: r["sub_minimum"].__setitem__("stage1_also", "wrong_impeller_or_trim@P1:sub"),
             lambda a: a + ["--stage1-also", "wrong_impeller_or_trim@P1:sub"]),
            ("D1 without the DB air band", "d1",
             lambda r: r["settings"]["documented"].__setitem__("band", [dict(fault="wrong_impeller_or_trim")]),
             lambda a: [x for i, x in enumerate(a) if "air_entrainment" not in x
                        and not (x == "--band" and i + 1 < len(a) and "air_entrainment" in a[i + 1])]),
            ("D1 with the sub-minimum switch off", "d1", lambda r: r["sub_minimum"].__setitem__("on", False), None),
            ("k13064 with a failed isolation audit", "k13064",
             lambda r: r["settings"]["documented"].__setitem__("isolation", dict(ok=False, violations=["x"])), None),
            ("D1 at slip=iec", "d1", lambda r: [b.__setitem__("overrides", dict(R["d1"]["overrides"], slip="iec"))
                                                for b in (r["documented"], r["settings"]["documented"]["documented"])],
             None),
        ]
        for k, (nm, run, mut, patch) in enumerate(cases):
            recs = dict(zip(RUN_ORDER, good()))
            mut(recs[run])
            folder = f"setup-{k}"
            p, f = _write_run(tmp, folder, recs[run], R[run], certs={"documented-w-hat.json": _cert()}, verify={},
                              argv_patch=patch)
            rep = score(cells, {run: p}, [f])
            mine = [c for c in rep["cells"] if c["run"] == run]
            check(f"setup defect voids the run's cells: {nm}",
                  all(c["status"] == "void" and c["category"] == "defect" for c in mine)
                  and rep["runs"][run]["setup_defects"], (rep["runs"][run]["setup_defects"], [c["status"] for c in mine]))

        # 6b. command lines argparse reads the same as the frozen row (A-P1, B-P1, B-P2): no defect, the cells scored
        def eq_form(flag):
            def f(a):
                out, i = [], 0
                while i < len(a):
                    if a[i] == flag and i + 1 < len(a):
                        out.append(f"{flag}={a[i + 1]}")
                        i += 2
                    else:
                        out.append(a[i])
                        i += 1
                return out
            return f

        def sub(old, new):
            return lambda a: [new if x == old else x for x in a]

        def set_budget(v):
            return lambda a: [(v if (i > 0 and a[i - 1] == "--budget") else x) for i, x in enumerate(a)]

        ok_cases = [
            ("k10022 with --budget=15", "k10022", None, eq_form("--budget"), (), "argv"),
            ("k10022 with --stage1-also=pipe_scaling", "k10022", None, eq_form("--stage1-also"), (), "argv"),
            ("k10022 with the prefix --budg 15 (argparse's allow_abbrev)", "k10022", None, sub("--budget", "--budg"),
             (), "argv"),
            ("D1 with --band=documented:wrong_impeller_or_trim:0.0:9.0:0.25 and --band air_entrainment:0:6:0.25 (no "
             "prefix: every setting run, here the documented one)", "d1", None,
             lambda a: [x for i, x in enumerate(a) if x != "--band" and not (i > 0 and a[i - 1] == "--band")]
             + ["--band=documented:wrong_impeller_or_trim:0.0:9.0:0.25", "--band", "air_entrainment:0:6:0.25"],
             (), "argv"),
            ("k10022 relaunched into its folder: an earlier launch with --budget 30 and no --stage1-also, the last "
             "as frozen", "k10022", None, None,
             (lambda a: [x for i, x in enumerate(set_budget("30")(a)) if x != "--stage1-also"
                         and not (i > 0 and a[i - 1] == "--stage1-also")],), "holds 2 launches"),
            ("k13064 whose last command line says --budget 30 while the record's bounded_by says 15 (the record "
             "decides)", "k13064", None, set_budget("30"), (), "the record decides"),
        ]
        for k, (nm, run, mut, patch, earlier, want_flag) in enumerate(ok_cases):
            recs = dict(zip(RUN_ORDER, good()))
            if mut:
                mut(recs[run])
            p, f = _write_run(tmp, f"setup-ok-{k}", recs[run], R[run], certs={"documented-w-hat.json": _cert()},
                              verify={}, argv_patch=patch, earlier_patches=earlier)
            rep = score(cells, {run: p}, [f])
            mine = [c for c in rep["cells"] if c["run"] == run]
            ok = (all(c["status"] == "hit" for c in mine) and not rep["runs"][run]["setup_defects"]
                  and (not rep["runs"][run]["setup_flags"] if want_flag == "argv"
                       else any(want_flag in s for s in rep["runs"][run]["setup_flags"])))
            check(f"no setup defect, the cells scored: {nm}", ok,
                  (rep["runs"][run]["setup_defects"], rep["runs"][run]["setup_flags"], [c["status"] for c in mine]))
        # an argv-only quantity that really differs stays a hard defect (the band grids; the budget when the record
        # has no budget line)
        hard_cases = [
            ("D1 whose command line gives the trim band the grid 0:8:0.25 (the record carries faults only)", "d1",
             None, sub("documented:wrong_impeller_or_trim:0:9:0.25", "documented:wrong_impeller_or_trim:0:8:0.25"),
             (), "band grid of wrong_impeller_or_trim"),
            ("D1 relaunched: an earlier launch as frozen, the last with the air band at step 0.5", "d1", None,
             sub("documented:air_entrainment:0:6:0.25", "documented:air_entrainment:0:6:0.5"), (lambda a: a,),
             "band grid of air_entrainment"),
            ("k13064 whose record has no budget line and whose command line says --budget=30", "k13064",
             lambda r: r["settings"]["documented"].__setitem__("bounded_by", ["no budget line"]),
             lambda a: eq_form("--budget")(set_budget("30")(a)), (), "--budget on the command line is 30"),
        ]
        for k, (nm, run, mut, patch, earlier, want) in enumerate(hard_cases):
            recs = dict(zip(RUN_ORDER, good()))
            if mut:
                mut(recs[run])
            p, f = _write_run(tmp, f"setup-hard-{k}", recs[run], R[run], certs={"documented-w-hat.json": _cert()},
                              verify={}, argv_patch=patch, earlier_patches=earlier)
            rep = score(cells, {run: p}, [f])
            mine = [c for c in rep["cells"] if c["run"] == run]
            check(f"setup defect voids the run's cells: {nm}",
                  all(c["status"] == "void" and c["category"] == "defect" for c in mine)
                  and any(want in d for d in rep["runs"][run]["setup_defects"]),
                  (rep["runs"][run]["setup_defects"], [c["status"] for c in mine]))
        # B-P3: a run launched without --draw-id: the labeller's own id; the line matched by the frozen draw path
        k22, k64, d1 = good()
        k64["draw"]["id"] = "d877b26/draws/k13064"
        k64["draw"]["locator"]["path"] = _norm(R["k13064"]["draw_path"])
        k64["documented"]["import_certs"] = []
        p, f = _write_run(tmp, "noid", k64, R["k13064"], certs={"documented-w-hat.json": _cert()}, verify={},
                          argv_patch=lambda a: [x for i, x in enumerate(a) if x != "--draw-id"
                                                and not (i > 0 and a[i - 1] == "--draw-id")])
        rep = score(cells, dict(k13064=p), [f])
        rk = rep["runs"]["k13064"]
        check("a line with the labeller's own draw id but the frozen draw path is scored, the id flagged (checklist); "
              "item 17 facts collected",
              st(rep)["PD-9"] == "hit" and not rk["setup_defects"] and rk["record"].get("matched_by") == "draw path"
              and any("draw id is 'd877b26/draws/k13064'" in s and "without --draw-id" in s for s in rk["setup_flags"])
              and rk["item17_imports"] is not None
              and not any("other draws" in s for s in rk["setup_flags"]),
              (rk["record"], rk["setup_flags"], cell(rep, "PD-9")))

        k22, k64, d1 = good()
        k22["label"] = "no freeze commit named"
        k22["settings"]["documented"]["documented"]["band_role"] = "comparison"
        p, _ = _write_run(tmp, "softflag", k22, R["k10022"], verify=None, run_argv=False)
        rep = score(cells, dict(k10022=p), [])
        check("soft setup flags (label, band_role, no run.json) void nothing",
              st(rep)["PD-8.1"] == "hit" and len(rep["runs"]["k10022"]["setup_flags"]) >= 3,
              rep["runs"]["k10022"]["setup_flags"])
        check("CC-10 fails without --verify-json", ccs(rep)["CC-10"] == "fail", rep["construction"][1])

        # 7. imports (item 17): imported, refused with reasons, a trade import, expected lists
        rdir = os.path.join(tmp, "runs")
        src22 = os.path.join(rdir, "submin-20261014-b", "certs", "head_pilot_k10022_clean")
        old22 = os.path.join(rdir, "dev-20261008-review-b", "certs", "head_pilot_k10022_clean")
        trd22 = os.path.join(rdir, "doconly-20261015-da-step0-head", "certs", "head_pilot_k10022_clean")
        srcd1 = os.path.join(rdir, "submin-20261014-a", "certs", "0bc65c2_dev_ops-f3-002_a000")
        for dd in (src22, old22, trd22, srcd1):
            os.makedirs(dd, exist_ok=True)
        files = {}
        for dd, fn, body in ((src22, "wide-a.json", _cert(forced=True, source="1f", sides=[["pipe_scaling", "counted"]])),
                             (old22, "wide-b.json", _cert()),
                             (src22, "wide-c.json", _cert()),
                             (trd22, "trade-abc-band0.05-wide-a.json", _cert(source="trade")),
                             (src22, "wide-hi.json", _cert(leaves={"pipe2.r": 9.0})),
                             (srcd1, "narrow-x.json", _cert()),
                             (srcd1, "wide-y.json", _cert())):
            p = os.path.join(dd, fn)
            with open(p, "w", encoding="utf-8", newline="\n") as fh:
                json.dump(body, fh)
            files[fn] = (_norm(p), sha256_file(p))
        s0 = os.path.join(tmp, "step0")
        os.makedirs(s0, exist_ok=True)
        with open(os.path.join(s0, "recheck.jsonl"), "w", encoding="utf-8", newline="\n") as fh:
            for fn, did in (("wide-a.json", R["k10022"]["draw_id"]), ("wide-b.json", R["k10022"]["draw_id"]),
                            ("wide-c.json", R["k10022"]["draw_id"]), ("narrow-x.json", R["d1"]["draw_id"])):
                fh.write(json.dumps(dict(cert=files[fn][0], draw_id=did, membership={
                    "0.5": dict(member=True), "0.05": dict(member=True)})) + "\n")
            fh.write(json.dumps(dict(cert=files["wide-y.json"][0], draw_id=R["d1"]["draw_id"], membership={
                "0.5": dict(member=True), "0.05": dict(member=False)})) + "\n")       # a member at 0.5 Hz only
        k22, k64, d1 = good()
        sha_a = files["wide-a.json"][1]
        k22["documented"]["import_certs"] = [files[f][0] for f in ("wide-a.json", "wide-b.json",
                                                                    "trade-abc-band0.05-wide-a.json")]
        k22["settings"]["documented"]["documented"]["imports"] = [
            dict(file=files["wide-a.json"][0], sha256=sha_a, status="imported", hid="Ia", kl=1e-3, forced=True,
                 source="1f", member=True),
            dict(file=files["wide-b.json"][0], sha256=files["wide-b.json"][1], status="refused",
                 reason="not a member: ['hidden_in_box']"),
            dict(file=files["trade-abc-band0.05-wide-a.json"][0], sha256=files["trade-abc-band0.05-wide-a.json"][1],
                 status="imported", hid="It", kl=1e-3, forced=False, source="trade", member=True)]
        k22["settings"]["documented"]["hypotheses"] = [dict(hid="Ia", start="imp" + sha_a[:12], imported=sha_a[:12],
                                                            sides=[["pipe_scaling", "counted"]], member=True,
                                                            theta=dict(leaves=dict(LEAVES_TRAIN)))]
        d1["documented"]["import_certs"] = [files["narrow-x.json"][0]]
        d1["settings"]["documented"]["documented"]["imports"] = [
            dict(file=files["narrow-x.json"][0], sha256=files["narrow-x.json"][1], status="refused",
                 reason="not a member: ['hidden_in_box', 'TP1.in_box']")]
        rep = run3("imports", k22, k64, d1, step0=[s0])
        im = rep["runs"]["k10022"]["item17_imports"]
        ea, eb, et = im["imports"]
        check("item 17: an imported row names its file and sha256 (matching the file now), step-0 member at 0.5 Hz, "
              "forced/source/sides carried",
              ea["status"] == "imported" and ea["sha256_matches_file_now"] is True and ea["member_at_step0"] is True
              and ea["step0_membership"] == {"0.5": True, "0.05": True} and ea["forced"]["equal"] is True
              and ea["source"]["equal"] is True and ea["sides"]["equal"] is True, ea)
        check("item 17: a refusal under A(c) is reported with its reason and flagged",
              eb["status"] == "refused" and any("wide-b.json: refused (not a member" in f for f in im["flags"]),
              im["flags"])
        check("item 17: a trade certificate import is flagged as not an allowed source",
              et["allowed_source"] is False and any("not an allowed source" in f for f in im["flags"]), im["flags"])
        check("item 17: expected from step 0 (wide-c not given; the trade not expected)",
              im["expected_from"] == "step 0" and im["missing_from_run"] == [files["wide-c.json"][0]]
              and im["not_expected"] == [files["trade-abc-band0.05-wide-a.json"][0]], im)
        check("item 17: step 0's expected list differs from the transcribed list: flagged",
              any("differs from the transcribed list" in f for f in im["flags"]), im["flags"])
        imd = rep["runs"]["d1"]["item17_imports"]
        check("item 17 (D1, A(b)): a refusal 'not a member' is a fact, not flagged",
              imd["imports"][0]["status"] == "refused" and "as the row expects" in imd["imports"][0].get("note", "")
              and not any("narrow-x.json: refused" in f for f in imd["flags"]), imd)
        check("report: each import line is printed", "submin-20261014-b/wide-a.json: imported" in text(rep),
              text(rep)[-2500:])
        check("item 17 (D1): the given list is DB's reading (members at 0.05 Hz): no list flag; both step-0 "
              "memberships printed",
              imd["matches"] == "expected" and not any("not expected" in f or "not given" in f for f in imd["flags"])
              and "narrow-x.json: refused (not a member: ['hidden_in_box', 'TP1.in_box']); sha256 named True, matches "
                  "file True; step-0 member at 0.5 Hz True, at 0.05 Hz True" in text(rep), (imd, text(rep)[-2500:]))
        # A-P3: the alternative reading of D1's row (DB's rule at the run's band, 0.5 Hz)
        d1a = copy.deepcopy(d1)
        d1a["documented"]["import_certs"] = [files["narrow-x.json"][0], files["wide-y.json"][0]]
        d1a["settings"]["documented"]["documented"]["imports"] = [
            dict(file=files[f][0], sha256=files[f][1], status="refused", reason="not a member: ['hidden_in_box']")
            for f in ("narrow-x.json", "wide-y.json")]
        rep3 = run3("imports-alt", k22, k64, d1a, step0=[s0])
        ima = rep3["runs"]["d1"]["item17_imports"]
        check("item 17 (D1): the alternative reading's list (members at 0.5 Hz) is accepted, noted, not flagged",
              ima["matches"] == "expected_alternative" and "alternative reading" in ima.get("note", "")
              and not any("not expected" in f or "not given" in f for f in ima["flags"])
              and "or 2 under the alternative reading (members at 0.5 Hz)" in text(rep3)
              and "wide-y.json: refused (not a member: ['hidden_in_box']); sha256 named True, matches file True; "
                  "step-0 member at 0.5 Hz True, at 0.05 Hz False" in text(rep3), (ima, text(rep3)[-2500:]))
        d1b = copy.deepcopy(d1a)
        d1b["documented"]["import_certs"] = [files["wide-y.json"][0]]
        d1b["settings"]["documented"]["documented"]["imports"] = \
            d1a["settings"]["documented"]["documented"]["imports"][1:]
        rep3 = run3("imports-neither", k22, k64, d1b, step0=[s0])
        imb = rep3["runs"]["d1"]["item17_imports"]
        check("item 17 (D1): a list equal to neither reading is flagged against both",
              imb["matches"] is None and any("not expected" in f and "alternative reading" in f for f in imb["flags"])
              and any("not given" in f for f in imb["flags"]), imb["flags"])
        rep2 = run3("imports-nostep0", k22, k64, d1)
        im2 = rep2["runs"]["k10022"]["item17_imports"]
        check("item 17 without --step0: the transcribed list is the expected one, step-0 membership not checked",
              im2["expected_from"].startswith("the transcribed list") and len(im2["expected"]) == 9
              and im2["imports"][0]["member_at_step0"] is None
              and any("--step0 not given" in m for m in rep2["inputs"]["missing"]), im2)

        # 8. CC-13: written and imported worlds; pipe_scaling faults; unreadable; a run not under widest
        k22, k64, d1 = good()
        rep = run3("cc13-written", k22, k64, d1, c22={"documented-a.json": _cert(leaves={"pipe3.r": 8.0})})
        check("CC-13 fail: a written world with a main-pipe ratio of exactly 8 (8 or more is out)",
              ccs(rep)["CC-13"] == "fail" and "pipe3.r" in "; ".join(rep["construction"][2]["reasons"]),
              rep["construction"][2])
        rep = run3("cc13-pipe5", k22, k64, d1, c22={"documented-a.json": _cert(leaves={"pipe5.r": 9.9})})
        check("CC-13 pass: pipe5 is not a main pipe (MAIN_PIPES: pipe1-4, main1-2)", ccs(rep)["CC-13"] == "pass",
              rep["construction"][2])
        rep = run3("cc13-ps", k22, k64, d1, c22={"documented-ps.json": _cert(faults=[["pipe_scaling", None, 8.6,
                                                                                         None]])})
        part = rep["construction"][2]["parts"][0]
        check("CC-13 pass with a pipe_scaling fault at 8.6 (leaves below 8; effective ratio reported, not judged)",
              ccs(rep)["CC-13"] == "pass" and part["worlds"][0]["effective_with_pipe_scaling"]["pipe1.r"] == 8.6
              and any("pipe_scaling" in f for f in rep["construction"][2]["flags"]), part)
        k22i = copy.deepcopy(k22)
        k22i["settings"]["documented"]["documented"]["imports"] = [
            dict(file=files["wide-hi.json"][0], sha256=files["wide-hi.json"][1], status="imported", hid="Ih",
                 kl=1e-3, forced=False, source="", member=True)]
        k22i["documented"]["import_certs"] = [files["wide-hi.json"][0]]
        rep = run3("cc13-imported", k22i, k64, d1)
        check("CC-13 fail: an imported world with a main-pipe ratio of 9 (read from its source certificate)",
              ccs(rep)["CC-13"] == "fail" and "imported" in "; ".join(rep["construction"][2]["reasons"]),
              rep["construction"][2])
        rep = run3("cc13-unread", k22, k64, d1, c64={"documented-x.json": dict(schema="labeller-cert/1", roles=["x"])})
        check("CC-13 fail: a written certificate without a world_delta (the ratio cannot be read)",
              ccs(rep)["CC-13"] == "fail" and "could not be read" in "; ".join(rep["construction"][2]["reasons"]),
              rep["construction"][2])
        k64x = copy.deepcopy(k64)
        k64x["settings"]["documented"]["hypotheses"] = [dict(hid="H1", start="s1", member=True,
                                                             theta=dict(leaves={"main1.r": 8.5}))]
        rep = run3("cc13-rows", k22, k64x, d1)
        check("CC-13: a member record row at 8 or more is flagged, the check judged on certificate worlds",
              ccs(rep)["CC-13"] == "pass" and any("member row" in f for f in rep["construction"][2]["flags"]),
              rep["construction"][2])
        k22w = copy.deepcopy(k22)
        for b in (k22w["documented"], k22w["settings"]["documented"]["documented"]):
            b["overrides"] = dict(R["k10022"]["overrides"], open_rows="exact")
        rep = run3("cc13-notwidest", k22w, k64, d1)
        check("CC-13: a run not under widest is not evaluated (its setup defect voids its cells); the other run judged",
              rep["construction"][2]["parts"][0]["status"] == "not evaluated" and ccs(rep)["CC-13"] == "pass",
              rep["construction"][2])

        # 9. CC-9 and CC-10 failures
        for k, (nm, kw) in enumerate((("the band", dict(band=False)), ("the hidden leaves", dict(leaves=False)),
                                      ("the shape terms (s_h, s_l inside the exact box)", dict(shape=False)))):
            k22, k64, d1 = good()
            d1["settings"]["documented"]["documented"]["w_star_outside"] = _wso_d1(**kw)
            rep = run3(f"cc9-{k}", k22, k64, d1)
            check(f"CC-9 fail when w_star_outside does not list {nm}", ccs(rep)["CC-9"] == "fail",
                  rep["construction"][0])
        k22, k64, d1 = good()
        del d1["settings"]["documented"]["documented"]["w_star_outside"]
        rep = run3("cc9-missing", k22, k64, d1)
        check("CC-9 fail when w_star_outside is not recorded", ccs(rep)["CC-9"] == "fail", rep["construction"][0])
        k22, k64, d1 = good()
        rep = run3("cc10-fail", k22, k64, d1, v64={"documented-w-hat.json": False})
        check("CC-10 fail: a certificate failed the separate verify (k13064)", ccs(rep)["CC-10"] == "fail"
              and any(r.startswith("k13064") for r in rep["construction"][1]["reasons"]), rep["construction"][1])
        k22, k64, d1 = good()
        rep = run3("cc10-backer", k22, k64, d1, vd1={"documented-interior-hi.json": None})
        check("CC-10 fail and PD-10.2 flagged when its backer is missing from the separate verify",
              ccs(rep)["CC-10"] == "fail" and st(rep)["PD-10.2"] == "hit"
              and any("not in the separate verify output" in f for f in cell(rep, "PD-10.2")["flags"]),
              (rep["construction"][1], cell(rep, "PD-10.2")))
        k22, k64, d1 = good()
        d1["settings"]["documented"]["certificates"] = [_norm(os.path.join(tmp, "x", "documented-gone.json"))]
        rep = run3("cc10-diff", k22, k64, d1)
        pd = rep["runs"]["d1"]["cc10"]["detail"]
        check("CC-10 fail and the record/disk difference listed both ways",
              ccs(rep)["CC-10"] == "fail" and len(pd["only_in_record"]) == 1 and len(pd["only_on_disk"]) == 1, pd)

        # 10. tallies: DC, DA and DB from score files, combined, without PD-11/PD-12
        k22, k64, d1 = good()
        _ni(k22, "primary", ["ln3"])
        _lab(k22, "primary", "ln3", "interior", "x")                                            # PD-8.1 miss
        da = [dict(id=e["id"], stage="DA", conf=e["conf"], status="hit", why="") for e in cells["da_cells"]]
        da[1]["status"] = "miss"
        dap = os.path.join(tmp, "da-score.json")
        with open(dap, "w", encoding="utf-8") as fh:
            json.dump(dict(cells=da[:2] + da[3:] + [dict(id="PD-11", stage="DD", conf=0.1, status="hit")]), fh)
        db = [dict(id=e["id"], stage="DB", conf=e["conf"], status="hit", why="") for e in cells["db_cells"]]
        db[5]["status"] = "miss"
        dbp = os.path.join(tmp, "db-score.json")
        with open(dbp, "w", encoding="utf-8") as fh:
            json.dump(dict(cells=db), fh)
        rep = run3("tally", k22, k64, d1, da_score=dap, db_score=dbp)
        t = rep["tally"]
        check("tally DC: 4/5 hits; bands <=0.6 4/4, 0.65-0.75 0/1", t["DC"]["hits"] == 4 and t["DC"]["scored"] == 5
              and t["DC"]["by_band"]["<=0.6"] == [4, 4] and t["DC"]["by_band"]["0.65-0.75"] == [0, 1], t["DC"])
        exp = ((0.7 - 0) ** 2 + (0.6 - 1) ** 2 + (0.55 - 1) ** 2 + (0.5 - 1) ** 2 + (0.25 - 1) ** 2) / 5
        check("Brier DC = mean (conf - hit)^2", abs(t["DC"]["brier"] - exp) < 1e-12, t["DC"]["brier"])
        check("DA from its score file: the missing PD-5.print.0.2 is void; PD-11 flagged as extra",
              ["PD-5.print.0.2", "not in the DA score file"] in t["DA"]["void"] and t["DA"]["scored"] == 8
              and any("PD-11" in f for f in rep["prior_flags"]), (t["DA"], rep["prior_flags"]))
        check("combined DA+DB+DC: 16/19 hits, voids PD-5.print.0.2 and PD-13",
              t["total_DA_DB_DC"]["hits"] == 16 and t["total_DA_DB_DC"]["scored"] == 19
              and sorted(x[0] for x in t["total_DA_DB_DC"]["void"]) == ["PD-13", "PD-5.print.0.2"],
              t["total_DA_DB_DC"])
        tw = tallies(rep["cells"], rep["da_cells"], rep["db_cells"] + [dict(id="PD-12", stage="DD", conf=0.75,
                                                                             status="miss")],
                     set(cells["not_blind_rows"]))
        check("without PD-11/PD-12: an injected PD-12 counts in the total only",
              tw["total_DA_DB_DC"]["scored"] == 20 and tw["total_DA_DB_DC_without_PD11_PD12"]["scored"] == 19, tw)
        txt = text(rep)
        check("report: every band printed (0/0 included) and the section 2 item 10 line",
              "<=0.6: 4/4, 0.65-0.75: 0/1, >=0.8: 0/0" in txt
              and "a failure is a defect (section 2 item 10)" in txt, txt[-1500:])
        rep = run3("tally-noprior", k22, k64, d1)
        check("no --da-score/--db-score: no combined tally, both listed as missing inputs",
              not any(k.startswith("total_") for k in rep["tally"])
              and any("--da-score" in m for m in rep["inputs"]["missing"])
              and any("--db-score" in m for m in rep["inputs"]["missing"]), rep["inputs"])

        # 11. transcription: every frozen_text verbatim in the predictions file
        pf = os.path.join(HERE, "..", "LABELLER-DOCONLY-PREDICTIONS-2026-10-15.md")
        if os.path.exists(pf):
            with open(pf, encoding="utf-8") as fh:
                frozen = fh.read()
            texts = ([c["frozen_text"] for c in cells["cells"]] + [r["frozen_text"] for r in cells["runs"].values()]
                     + [v["frozen_text"] for v in cells["construction_checks"].values()])
            bad = [x[:60] for x in texts if x not in frozen]
            check("every frozen_text in the cells file is a verbatim substring of the predictions file", not bad, bad)
            confs = {"PD-8.1": 0.7, "PD-8.2": 0.6, "PD-9": 0.55, "PD-10.1": 0.5, "PD-10.2": 0.25, "PD-13": 0.8}
            check("the six DC cells and their confidences as frozen (section 7)",
                  {c["id"]: c["conf"] for c in cells["cells"]} == confs, [(c["id"], c["conf"]) for c in cells["cells"]])
        else:
            print(f"        transcription check skipped: {pf} not found")

    n_fail = sum(1 for _, ok in checks if not ok)
    print(f"self-test: {len(checks) - n_fail}/{len(checks)} checks pass")
    return 0 if n_fail == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
