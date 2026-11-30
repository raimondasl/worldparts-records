"""Fixture tests of report_cited.py (addendum 9 item 8).

No cited output exists, and these tests make none. Each test loads frozen records and certificates (read only), adds
made-up cited fields in memory, and writes the fixture files under CITED_REPORT_FIXTURES (default: a new temporary
folder). No labeller code runs.

    set CITED_REPORT_FIXTURES=<folder>
    python -B -P -m pytest -p no:cacheprovider -q test_report_cited.py

The frozen inputs are read from D:/worldparts-data/labeller/runs, the cited package folder (CITED_PKG, default the
opsbench checkout's research/cited) and item 7's list (CITED_ITEM7, default that checkout's
tests/data/cited_item7_certs.json). The tests skip when they are missing.
"""

from __future__ import annotations

import copy
import hashlib
import importlib.util
import io
import json
import os
import sys
import tempfile
from types import SimpleNamespace

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
PILOTS = os.path.dirname(HERE)
NOTE = os.path.join(PILOTS, "CITED-ROWS-2026-11-09.md")
BOXES = os.path.join(HERE, "cited-rows-2026-11-09", "cited_boxes.json")
DD_RESULTS = os.path.join(PILOTS, "RESULTS-DOCONLY-STAGE-DD-2026-10-16.md")
RUNS = "D:/worldparts-data/labeller/runs"
PKG = os.environ.get("CITED_PKG") or "C:/Users/raimo/world-model/_work/opsbench-cited/research/cited"
ITEM7 = os.environ.get("CITED_ITEM7") or os.path.join(os.path.dirname(os.path.dirname(PKG)), "tests", "data",
                                                      "cited_item7_certs.json")
FIX = os.environ.get("CITED_REPORT_FIXTURES") or tempfile.mkdtemp(prefix="cited-report-")
FAKE_CODE = "c0de" * 16
FROZEN = dict(d1="doconly-20261015-DB", d3="doconly-20261016-DD-D3", d3h1="doconly-20261016-DD-D3H1",
              k10022="doconly-20261015-DC-k10022", k13064="doconly-20261015-DC-k13064")
D1_CERT = "dev-20261008-review/certs/0bc65c2_dev_ops-f3-002_a000/narrow-best-disjoint-H16-s1.json"

_spec = importlib.util.spec_from_file_location("report_cited", os.path.join(HERE, "report_cited.py"))
rc = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(rc)

pytestmark = pytest.mark.skipif(
    not (os.path.isdir(RUNS) and os.path.exists(os.path.join(PKG, "labeller_cited.json")) and os.path.exists(ITEM7)),
    reason="the frozen runs, the cited package or item 7's list are not on this machine")


def sha(path):
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def frozen_record(key):
    with open(os.path.join(RUNS, FROZEN[key], "records.jsonl"), encoding="utf-8") as fh:
        return [json.loads(ln) for ln in fh if ln.strip()][-1]


def newdir(name):
    os.makedirs(FIX, exist_ok=True)
    return tempfile.mkdtemp(prefix=name + "-", dir=FIX)


def dump(path, obj, lines=False):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        if lines:
            for o in obj:
                fh.write(json.dumps(o) + "\n")
        else:
            json.dump(obj, fh, indent=1)
    return path


CITED_FILE = os.path.join(PKG, "labeller_cited.json")
SUBMIN_FILE = os.path.join(PKG, "labeller_submin.json")
DOCUMENTED_FILE = os.path.join(PKG, "labeller_documented.json")
CITED_SHA = sha(CITED_FILE) if os.path.exists(CITED_FILE) else None
SUBMIN_SHA = sha(SUBMIN_FILE) if os.path.exists(SUBMIN_FILE) else None
COMMIT = json.load(open(CITED_FILE, encoding="utf-8"))["mapping_note"]["commit"] if CITED_SHA else None
ITEM7_DATA = json.load(open(ITEM7, encoding="utf-8")) if os.path.exists(ITEM7) else None


def expect(**over):
    base = dict(code=FAKE_CODE, families=sha(os.path.join(PKG, "labeller_families.json")),
                documented=sha(os.path.join(PKG, "labeller_documented.json")), cited=CITED_SHA, note=sha(NOTE),
                boxes=sha(BOXES), submin=SUBMIN_SHA, item7=sha(ITEM7), note_commit=COMMIT)
    base.update(over)
    return [f"{k}={v}" for k, v in base.items() if v is not None]


FIXTURE_LABEL = "cited reading (fixture)"
RECHECK_LABEL = "cited recheck (fixture)"


def labels(extra=None, **over):
    """--expect-label values: each draw's run label, plus ``extra`` (a recheck folder's name -> its label)."""
    base = {k: FIXTURE_LABEL for k in FROZEN}
    base.update(extra or {})
    base.update(over)
    return [f"{k}={v}" for k, v in base.items() if v is not None]


def args(runs=None, verify=None, frozen=None, recheck=None, step0=None, item7=ITEM7, runs_root=None, json_out=None,
         exp=None, boxes=BOXES, cited_file=CITED_FILE, submin_file=SUBMIN_FILE, exp_labels=None,
         documented_file=DOCUMENTED_FILE):
    return SimpleNamespace(note=NOTE, boxes=boxes, cited_file=cited_file, documented_file=documented_file,
                           families_file=os.path.join(PKG, "labeller_families.json"), submin_file=submin_file,
                           expect=exp if exp is not None else expect(),
                           expect_label=exp_labels if exp_labels is not None else labels(),
                           run=[f"{k}={v}" for k, vs in (runs or {}).items() for v in (vs if isinstance(vs, list)
                                                                                     else [vs])],
                           verify=[f"{k}={v}" for k, vs in (verify or {}).items() for v in vs],
                           frozen=[f"{k}={v}" for k, v in (frozen or {}).items()],
                           recheck=[f"{k}={v}" for k, vs in (recheck or {}).items() for v in vs],
                           frozen_step0=step0 or [], item7=item7, runs_root=runs_root, json_out=json_out, out=None)


def all_frozen():
    return {k: os.path.join(RUNS, v) for k, v in FROZEN.items()}


# ------------------------------------------------------------------------------------------ cited fixtures
def frozen_argv(key):
    objs = rc.read_concat_json(os.path.join(RUNS, FROZEN[key], "run.json"))[0]
    return [o["argv"] for o in objs if isinstance(o, dict) and "argv" in o][-1]


def item7_imports(key, root=RUNS):
    nk = rc.DRAW_BY_KEY[key]["note_key"]
    return [rc.pkey(os.path.join(root, p)) for p in ITEM7_DATA["draws"][nk]["imports"]]


def cited_argv(key, folder, edit=None, root=RUNS):
    """Item 7's command: the frozen stage's, with --doc-override open_rows=cited_wide added or in place of widest, and
    item 7's import list."""
    out, have = ["D:/worldparts-data/labeller/pkg/c0dec0dec0de/labeller.py"], False
    for k, v in rc.parse_argv(frozen_argv(key)):
        if k == "--out":
            v = [folder]
        elif k == "--label":
            v = [FIXTURE_LABEL]
        elif k == "--import-certs":
            v = item7_imports(key, root)
        elif k == "--doc-override" and v == ["open_rows=widest"]:
            v, have = ["open_rows=cited_wide"], True
        out += [k] + v
    if not have:
        out += ["--doc-override", "open_rows=cited_wide"]
    return edit(out) if edit else out


def make_cited(key, root=RUNS):
    """A frozen record turned into a cited record: the cited hashes and overrides, item 7's import list, and an empty
    cited_worlds."""
    spec = rc.DRAW_BY_KEY[key]
    rec = copy.deepcopy(frozen_record(key))
    S = rec["settings"]["documented"]
    rec["labeller"]["code_sha256"] = FAKE_CODE
    rec["label"] = FIXTURE_LABEL
    for d in (rec["documented"], S["documented"]):
        d["overrides"] = dict(dol_band=spec["dol_band"], open_rows="cited_wide", slip=spec["slip"])
        d["open_rows"] = "cited_wide"
        d["cited_sha256"] = CITED_SHA
        d["mapping_note_commit"] = COMMIT
    rec["documented"]["import_certs"] = item7_imports(key, root)
    S["documented"]["cited_worlds"] = dict(option="cited_narrow", dol_band=spec["dol_band"], slip=spec["slip"],
                                           iso_bars="either", cited_sha256=CITED_SHA, worlds=[])
    for ent in (S["documented"].get("label_dependence") or {}).values():
        ent["worlds"] = []
    S["certificates"] = []
    return rec


MARG = {"power_0.10": 0.0659942, "ln3": 1.0986123, "ln10": 2.3025851}


def add_world(rec, labels, passes=None, within=None, **f):
    """Add a world to cited_worlds and list it behind each label key (the record's flags computed as the labeller
    computes them unless given)."""
    S = rec["settings"]["documented"]
    ws = S["documented"]["cited_worlds"]["worlds"]
    w = dict(id=len(ws), hid="H19bufhi", H="throttled_valve+air_entrainment@TP1", start="s4+bufhi", source="stage1",
             forced=False, imported=None, kl=0.0041,
             theta=dict(faults=[["throttled_valve", None, 38.05, None], ["air_entrainment", "TP1", 4.05, None]],
                        asbuilt={"TP1": dict(f_q=1.0, f_h=1.0, s_h=0.0, f_l=1.0, s_l=0.0)}, f_dol=50.0025,
                        leaves={"pipe1.r": 1.0}, sensor=None),
             sensor=None, member_cited_narrow=True, failed_cited_narrow=[], kl_cited_narrow=0.0041, slip={},
             slip_away_from_1=False, iso_both_bars={"TP1": True}, both_bars=True, iso_claim={"TP1": True},
             meets_claim_2b=True, certificate=None)
    w.update(f)
    ws.append(w)
    for k in labels:
        mu = MARG[k.split("/")[1].split(":")[0]]
        kl = rc.num(w["kl_cited_narrow"])
        wi = (kl is not None and kl <= mu) if within is None else within
        pa = (w["member_cited_narrow"] and wi) if passes is None else passes
        S["documented"]["label_dependence"].setdefault(k, dict(n_worlds=1)).setdefault("worlds", []).append(
            dict(world=w["id"], within_margin_cited_narrow=wi, passes_cited_narrow=pa))
    return w["id"]


def make_cert(key, name, backs_labels=(), start="s4+bufhi", hyp="throttled_valve+air_entrainment@TP1", kl=0.0041,
              **over):
    spec = rc.DRAW_BY_KEY[key]
    c = dict(schema="labeller-cert/1", setting="documented", role="interior-hi", roles=["interior-hi"],
             backs=[], backs_labels=list(backs_labels), backs_readings={}, w_d="sub_minimum", submin_sha256=SUBMIN_SHA,
             hashes=dict(labeller_sha256=FAKE_CODE, families_sha256=sha(os.path.join(PKG, "labeller_families.json")),
                         documented_sha256=sha(os.path.join(PKG, "labeller_documented.json")), cited_sha256=CITED_SHA),
             documented=dict(on=True, overrides=dict(dol_band=spec["dol_band"], open_rows="cited_wide",
                                                     slip=spec["slip"]), open_rows="cited_wide",
                             cited=dict(option="cited_wide", mapping_note_commit=COMMIT)),
             search=dict(hypothesis_id="H19bufhi", hypothesis=hyp, stage=1, start=start),
             metric=dict(kl=kl), membership=dict(ok=True, failed=[]), world_delta={}, slip_leaves={}, _name=name)
    c.update(over)
    return c


def write_run(key, rec, certs=(), fail=(), skip=(), records=True, argv_edit=None, root=RUNS):
    """A run folder: records.jsonl, run.json (item 7's command), the certificates, and a separate --verify output
    beside it."""
    d = newdir(f"run-{key}")
    folder = os.path.join(d, f"cited-{key}")
    paths = []
    for c in certs:
        c = dict(c)
        name = c.pop("_name")
        p = os.path.join(folder, "certs", "draw", name)
        dump(p, c)
        paths.append(p)
    rec = copy.deepcopy(rec)
    rec["settings"]["documented"]["certificates"] = [rc.pkey(p) for p in paths]
    if records:
        dump(os.path.join(folder, "records.jsonl"), [rec], lines=True)
    else:
        dump(os.path.join(folder, "records.partial.json"), rec)
    with open(os.path.join(folder, "run.json"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(dict(argv=cited_argv(key, folder, argv_edit, root), code_sha256=FAKE_CODE)) + "\n")
        fh.write(json.dumps(dict(documented=rec.get("documented"))) + "\n")
    vobjs = [dict(cert=rc.pkey(p), ok=(os.path.basename(p) not in fail)) for p in paths
             if os.path.basename(p) not in skip]
    vpath = os.path.join(d, f"cited-{key}-verify.json")
    with open(vpath, "w", encoding="utf-8", newline="\n") as fh:
        for o in vobjs + [dict(verified=len(vobjs), failed=len(fail))]:
            fh.write(json.dumps(o, indent=1) + "\n")
    return folder, vpath


def run_report(key, rec, certs=(), fail=(), skip=(), argv_edit=None, **kw):
    folder, vpath = write_run(key, rec, certs, fail, skip, argv_edit=argv_edit)
    a = args(runs={key: folder}, verify={key: [vpath]}, frozen=all_frozen(), **kw)
    text, rep = rc.report(a)
    return text, rep


def R(rep, key, i=-1):
    """The report's facts of one cited run of a draw (the last by default)."""
    return rep["draws"][key]["runs"][i]


def block(text, name):
    """The report block of one draw."""
    start = text.index(f"== {name} (")
    nxt = text.find("\n== ", start + 1)
    return text[start: nxt if nxt != -1 else len(text)]


def line_of(text, prefix, after=None):
    """The first line (stripped) that starts with ``prefix``, after the line starting with ``after`` if given."""
    seen = after is None
    for ln in text.splitlines():
        if not seen:
            seen = ln.strip().startswith(after)
            continue
        if ln.strip().startswith(prefix):
            return ln.strip()
    raise AssertionError(f"no line starting {prefix!r}")


HI = [f"primary/{m}:hi" for m in rc.MARGINS]


# =========================================================================================================== tests
def test_frozen_summary_quotes_the_results_file():
    with open(DD_RESULTS, encoding="utf-8") as fh:
        text = fh.read()
    for k, s in list(rc.FROZEN_SUMMARY.items()) + list(rc.FROZEN_DEFECT5.items()):
        assert s in text, k
    # the table's two cells, the documented reading and the result, are quoted side by side
    for k, s in rc.FROZEN_SUMMARY.items():
        assert f"| {rc.FROZEN_READING[k]} | {s} |" in text, k
    with open(os.path.join(PILOTS, "RESULTS-DOCONLY-STAGE-DC-2026-10-16.md"), encoding="utf-8") as fh:
        dc = fh.read()
    # the DD file's Markdown bold is left out of the quotes
    files = {rc.FROZEN_DEFECTS12_DC: dc, rc.FROZEN_DEFECTS12_DD: text.replace("**", "")}
    for k, (src, quotes) in rc.FROZEN_DEFECTS12.items():
        for s in quotes:
            assert s in files[src], (k, s)
    assert set(rc.FROZEN_DEFECTS12) == {"k10022", "k13064", "d3", "d3h1"}


def test_inputs_failing_their_hash_compute_nothing():
    text, rep = rc.report(args(exp=expect(note="0" * 64), frozen=all_frozen()))
    assert "NO LINE IS COMPUTED" in text and "note file" in text
    assert "== D1" not in text and rep["inputs"]["problems"]
    text, _ = rc.report(args(exp=[e for e in expect() if not e.startswith("code=")]))
    assert "no expected sha256 for code" in text


@pytest.mark.parametrize("what", ["submin", "item7", "note_commit", "submin_file", "item7_file"])
def test_inputs_require_submin_item7_and_the_note_commit(what):
    if what in ("submin", "item7", "note_commit"):
        text, _ = rc.report(args(exp=[e for e in expect() if not e.startswith(what + "=")]))
        assert "NO LINE IS COMPUTED" in text and f"(--expect {what}=...)" in text
    elif what == "submin_file":
        text, _ = rc.report(args(submin_file=None))
        assert "NO LINE IS COMPUTED" in text and "no submin file given" in text
    else:
        text, _ = rc.report(args(item7=None))
        assert "NO LINE IS COMPUTED" in text and "no item7 file given" in text
    text, _ = rc.report(args(exp=expect(note_commit="0" * 40)))
    assert "NO LINE IS COMPUTED" in text and "the cited file names note commit" in text


def test_inputs_note_boxes_and_cited_file_must_agree():
    d = newdir("boxes")
    b = json.load(open(BOXES, encoding="utf-8"))
    b["draws"]["D1"]["elements"]["row8.beta"]["narrow"] = [0.5, 2.4]
    p = dump(os.path.join(d, "cited_boxes.json"), b)
    text, _ = rc.report(args(boxes=p, exp=expect(boxes=sha(p))))
    assert "NO LINE IS COMPUTED" in text
    assert "another boxes file" in text and "is not the note's narrow box" in text


def test_item7_counts():
    text, rep = rc.report(args(frozen=all_frozen()))
    assert rep["item7"] == dict(recheck=dict(d1=30, d3=12, d3h1=11, k10022=15, k13064=16), da=12)
    assert "item 7's list: 84 certificates to recheck (D1 30, D3 12, D3-H1 11, k10022 clean 15, k13064 16); stage " \
           "DA's certificates on these draws: 12" in text
    assert "no recheck folder under cited_narrow" in text
    b = block(text, "D1")
    assert "item 7's list: 30 certificates; recheck lines found: cited_narrow 0, cited_wide 0" in b
    assert "cited_narrow: not computed (no recheck line)" in b
    assert b.count(rc.NOT_RECHECKED_REASON) == 10
    assert block(text, "k10022 clean").count(rc.NOT_RECHECKED_REASON) == 2
    # the line numbers of both packages: item 7 cites e42b29f80a85's
    assert "L7308 in package e42b29f80a85, as addendum 9 item 7 cites it; L7534 in the cited package" in \
        rc.NOT_RECHECKED_REASON
    assert "Stage DA certificate on a draw outside item 7 (the list gives it no draw; its note on stage DA's " \
           "certificates: \"12 on item 7's draws" in text and "one on k10042 M1_2" in text
    assert "names no draw)" not in text
    # item 7's list: every other run folder of these draws, with its reason
    assert "Run folders item 7's list leaves out, with its reasons:" in text
    assert "  dev-20261008-head3A: a development run of 10-08" in text
    assert set(rep["item7_excluded"]) == set(ITEM7_DATA["excluded"])


def test_frozen_lines_from_the_frozen_records():
    text, _ = rc.report(args(frozen=all_frozen()))
    d1 = block(text, "D1")
    assert "[frozen: in]" in line_of(d1, "line 1") and "[frozen: in]" in line_of(d1, "line 2")
    assert "[frozen: interior (an interior world within the margin)]" in line_of(
        d1, "power_0.10: not computed (no cited run given)", after="5 primary's labels")
    d3 = block(text, "D3")
    for m in rc.MARGINS:
        ln = line_of(d3, f"{m}: not computed (no cited run given)", after="4 the record's")
        assert "[frozen: not computed (defect 5): the record's" in ln and "(DD results §4)]" in ln
        assert "not computed (defect 5)" in line_of(d3, f"[frozen record, re-read here from the record alone] {m}")
    assert "frozen checklist (RESULTS-DOCONLY-STAGE-DD-2026-10-16.md, section 4, defect 5)" in d3
    assert "[frozen: no second answer found (bounded by the search)]" in d3
    assert "[frozen] V_full candidate pipe_scaling+wrong_impeller_or_trim@TP1" in d3 and "H17T (s1+T" in d3
    h1 = block(text, "D3-H1")
    for m in rc.MARGINS:
        ln = line_of(h1, f"{m}: not computed (no cited run given)", after="4 the record's")
        assert ln.endswith("[frozen: rescued_by_leak (defect 5 did not act here: DD results §4)]"), ln
        # the record alone cannot place H02's stage-1 fit (hidden by the record's de-duplication)
        assert "cannot be decided from the record (throttled_valve)" in line_of(
            h1, f"[frozen record, re-read here from the record alone] {m}")
        ab = line_of(h1, f"{m}: not computed (no cited run given)", after="7 absence claims")
        assert "[frozen: the label is interior (not an absence claim); an absence claim: the record's class is " \
               "rescued_by_leak" in ab
    assert rc.FROZEN_DEFECT5["d3h1"] in h1
    k1 = block(text, "k10022 clean")
    assert "[frozen: no label (primary's class is absorbed)]" in k1
    assert "frozen summary" in k1 and rc.FROZEN_SUMMARY["k10022"] in k1
    # the frozen absence lines are printed beside a cited run that is not given (or fails its setup)
    assert "power_0.10: not computed (no cited run given)   [frozen: an absence claim: no interior primary label " \
           "at hi (no label (primary's class is absorbed))]" in k1


def test_d1_interior_in_the_cited_reading_and_both_claim_lines_in():
    rec = make_cited("d1")
    add_world(rec, HI, certificate="documented-interior-hi-H19bufhi-s4+bufhi.json")
    certs = [make_cert("d1", "documented-interior-hi-H19bufhi-s4+bufhi.json", backs_labels=HI)]
    text, rep = run_report("d1", rec, certs)
    b = block(text, "D1")
    assert "1 setup: ok" in b and "2 certificates written: 1; separate --verify: 1 passed" in b
    assert "note: imports: " in b and "certificate cited-d1/" not in b
    for m in rc.MARGINS:
        assert f"{m}: interior in the cited reading (world 0 passes the cited_narrow test)" in b
        assert R(rep, "d1")["labels"][m]["status"] == "interior (cited)"
    assert "line 1 (Default 24 as frozen, with the cited_narrow test): in (world 0)   [frozen: in]" in b
    assert "line 2 (with addendum 5's 2B line): in (world 0)   [frozen: in]" in b
    assert "a second answer (interior in the cited reading)   [frozen: a second answer (interior)]" in b
    assert "certificate documented-interior-hi-H19bufhi-s4+bufhi.json" in b


def test_d1_beta_outside_the_narrow_box_is_interior_under_cited_wide_only():
    rec = make_cited("d1")
    theta = dict(faults=[["throttled_valve", None, 37.1, None], ["leak", None, 10.0, 2.6]], asbuilt={}, leaves={})
    add_world(rec, HI, theta=theta, member_cited_narrow=False, failed_cited_narrow=["magnitudes_in_ticket_range"])
    text, rep = run_report("d1", rec)
    b = block(text, "D1")
    assert "power_0.10: interior under cited_wide only" in b
    assert "rests on values outside the published range: row 8 beta = 2.6, outside the cited_narrow box 0.5 to 2.5" \
        in b
    assert "row 13" not in b.split("5 primary's labels")[1].split("6 D1's")[0]  # beta alone (a cited_wide member)
    assert "line 1 (Default 24 as frozen, with the cited_narrow test): out" in b
    assert "line 2 (with addendum 5's 2B line): out" in b
    # at the second-answers band, a label interior under cited_wide only is no second answer in the cited reading
    assert "power_0.10: no second answer in the cited reading: the label is interior under cited_wide only (no world " \
           "behind it passes the cited_narrow test)   [frozen: a second answer (interior)]" in b


def test_cited_wide_only_with_a_failed_backer_is_out():
    rec = make_cited("d1")
    theta = dict(faults=[["throttled_valve", None, 37.1, None], ["leak", None, 10.0, 2.6]], asbuilt={}, leaves={})
    add_world(rec, HI, theta=theta, member_cited_narrow=False, failed_cited_narrow=["magnitudes_in_ticket_range"])
    certs = [make_cert("d1", "a.json", backs_labels=HI)]
    text, rep = run_report("d1", rec, certs, fail=("a.json",))
    assert R(rep, "d1")["labels"]["power_0.10"]["status"] == "cited_wide only"
    assert R(rep, "d1")["claim"]["line1"] == "out" and R(rep, "d1")["claim"]["line2"] == "out"
    # a world that passes, behind a failed backer: unknown, never in
    rec = make_cited("d1")
    add_world(rec, HI)
    rep = run_report("d1", rec, [make_cert("d1", "a.json", backs_labels=HI)], fail=("a.json",))[1]
    assert R(rep, "d1")["claim"]["line1"] == "unknown" and "no world can make a line 'in'" in R(rep, "d1")["claim"][
        "why"]


def test_d1_kl_under_cited_narrow_leaving_the_margin():
    rec = make_cited("d1")
    add_world(rec, HI, kl_cited_narrow=0.5)  # within ln 3 and ln 10, not power 0.10
    text, _ = run_report("d1", rec)
    b = block(text, "D1")
    assert "power_0.10: interior under cited_wide only" in b and "leaves the margin" in b
    assert "ln3: interior in the cited reading" in b and "ln10: interior in the cited reading" in b
    assert "line 1 (Default 24 as frozen, with the cited_narrow test): out" in b
    # addendum 14: the KL is the same under both options; a difference is flagged
    assert "its KL under cited_narrow (0.5) differs from its KL in the run (0.0041)" in b


def test_kl_equal_to_the_margin_is_within():
    rec = make_cited("d1")
    add_world(rec, HI, kl=MARG["power_0.10"], kl_cited_narrow=MARG["power_0.10"])
    rep = run_report("d1", rec)[1]
    assert R(rep, "d1")["labels"]["power_0.10"]["status"] == "interior (cited)"
    assert R(rep, "d1")["claim"]["line1"] == "in (world 0)"


def test_d1_claim_lines_split_on_the_2b_readings():
    rec = make_cited("d1")
    add_world(rec, HI, both_bars=False)
    b = block(run_report("d1", rec)[0], "D1")
    assert "line 1 (Default 24 as frozen, with the cited_narrow test): out" in b
    assert "line 2 (with addendum 5's 2B line): in (world 0)" in b
    rec = make_cited("d1")
    add_world(rec, HI, meets_claim_2b=None, iso_claim={"TP1": None})
    b = block(run_report("d1", rec)[0], "D1")
    assert "line 1 (Default 24 as frozen, with the cited_narrow test): in (world 0)" in b
    assert "line 2 (with addendum 5's 2B line): unknown" in b
    rec = make_cited("d1")  # one world meets line 1 only, another line 2 only: each line finds its own world
    add_world(rec, HI, meets_claim_2b=False)
    add_world(rec, HI, both_bars=False)
    b = block(run_report("d1", rec)[0], "D1")
    assert "line 1 (Default 24 as frozen, with the cited_narrow test): in (world 0)" in b
    assert "line 2 (with addendum 5's 2B line): in (world 1)" in b


def test_d1_slip_away_from_1_puts_both_lines_out():
    rec = make_cited("d1")
    add_world(rec, HI, slip={"TP1": 1.1}, slip_away_from_1=True)
    b = block(run_report("d1", rec)[0], "D1")
    assert "line 1 (Default 24 as frozen, with the cited_narrow test): out" in b
    assert "line 2 (with addendum 5's 2B line): out" in b
    assert "power_0.10: interior in the cited reading" in b  # the label test does not read the slip


def test_labels_the_record_cannot_decide():
    rec = make_cited("d1")
    add_world(rec, HI, kl_cited_narrow="inf", kl_error="RuntimeError: boom")
    b = block(run_report("d1", rec)[0], "D1")
    assert "power_0.10: interior under cited_wide; whether a world behind it passes the cited_narrow test cannot be " \
           "decided from the record" in b
    assert "its KL under cited_narrow was not computed (RuntimeError: boom)" in b
    assert "line 1 (Default 24 as frozen, with the cited_narrow test): unknown" in b
    # a member although its beta lies outside the note's box: the record and the note disagree
    rec = make_cited("d1")
    add_world(rec, HI, theta=dict(faults=[["leak", None, 10.0, 2.7]]))
    b = block(run_report("d1", rec)[0], "D1")
    assert "the record and the note disagree" in b and "cannot be decided" in b
    # not a member although cited_narrow and cited_wide differ in beta alone and beta is inside the box
    rec = make_cited("d1")
    add_world(rec, HI, member_cited_narrow=False, failed_cited_narrow=["hidden_in_box"])
    b = block(run_report("d1", rec)[0], "D1")
    assert "differs from the run's boxes in beta alone" in b and "cannot be decided" in b
    # not a member with beta outside the box, but failing another check too: the record is not consistent
    rec = make_cited("d1")
    add_world(rec, HI, theta=dict(faults=[["leak", None, 10.0, 2.6]]), member_cited_narrow=False,
              failed_cited_narrow=["magnitudes_in_ticket_range", "hidden_in_box"])
    b = block(run_report("d1", rec)[0], "D1")
    assert "so only magnitudes_in_ticket_range can fail (the record is not consistent)" in b
    assert "power_0.10: interior under cited_wide; whether a world behind it passes" in b
    # a member flag that disagrees with its failed checks
    rec = make_cited("d1")
    add_world(rec, HI, failed_cited_narrow=["magnitudes_in_ticket_range"])
    assert "(the record is not consistent)" in block(run_report("d1", rec)[0], "D1")
    # the record's flags differ from the margin test here
    rec = make_cited("d1")
    add_world(rec, HI, passes=False)
    b = block(run_report("d1", rec)[0], "D1")
    assert "flag: world 0: the record's within/passes" in b and "cannot be decided" in b
    # a world id the record does not list
    rec = make_cited("d1")
    rec["settings"]["documented"]["documented"]["label_dependence"][HI[0]]["worlds"] = [dict(world=7)]
    b = block(run_report("d1", rec)[0], "D1")
    assert "the world is not in cited_worlds" in b


def test_an_absent_leak_has_no_beta_to_check():
    # SubRule.member_flags skips a leak at or below the submin file's no_effect_abs (1e-6), and its beta with it
    rec = make_cited("d1")
    add_world(rec, HI, theta=dict(faults=[["throttled_valve", None, 37.1, None], ["leak", None, 1e-7, 2.6]],
                                  asbuilt={}, leaves={}))
    text, rep = run_report("d1", rec)
    assert R(rep, "d1")["labels"]["power_0.10"]["status"] == "interior (cited)"
    assert R(rep, "d1")["claim"]["line1"] == "in (world 0)"
    assert "1 absent leak(s) at or below 1e-06, whose beta membership does not check" in block(text, "D1")
    # just above the edge, the same beta is checked
    rec = make_cited("d1")
    add_world(rec, HI, theta=dict(faults=[["leak", None, 2e-6, 2.6]]))
    assert R(run_report("d1", rec)[1], "d1")["labels"]["power_0.10"]["status"] == "not decided"


def test_interior_label_without_cited_worlds_is_not_decided():
    rec = make_cited("d1")  # every interior label lists no world
    b = block(run_report("d1", rec)[0], "D1")
    assert "power_0.10: interior under cited_wide; not decided: the record lists no interior world behind this " \
           "interior label" in b
    assert "line 1 (Default 24 as frozen, with the cited_narrow test): unknown" in b
    rec = make_cited("d1")
    del rec["settings"]["documented"]["documented"]["label_dependence"][HI[1]]["worlds"]
    b = block(run_report("d1", rec)[0], "D1")
    assert "ln3: interior under cited_wide; not decided: the record holds no cited_narrow worlds" in b


def test_labels_other_than_interior_and_class_gates():
    rec = make_cited("d1")
    S = rec["settings"]["documented"]
    S["labels"][HI[0]] = "threshold_tie"
    S["threshold"]["readings"]["primary"]["labels"]["power_0.10:hi"]["reason"] = "the twin lies within the margin"
    S["labels"][HI[1]] = "undecided"
    S["threshold"]["readings"]["primary"]["labels"]["ln3:hi"]["reason"] = "budget"
    S["readings"]["primary"]["cls"]["ln10"] = "absorbed"
    b = block(run_report("d1", rec)[0], "D1")
    assert "power_0.10: threshold_tie (the twin lies within the margin)" in b
    assert "ln3: undecided (budget)" in b
    assert "ln10: no label (primary's class is absorbed)" in b
    assert "flag: a label 'interior' is recorded although primary's class is absorbed" in b
    assert "line 1 (Default 24 as frozen, with the cited_narrow test): out" in b
    assert "power_0.10: no second answer found (bounded by the search)" in b
    # the owner's ruling (predictions §2 item 5): undecided for the budget is not decided, also as a negative
    assert "ln3: not decided (the label is undecided for the budget: predictions §2 item 5)   [frozen" in b
    assert "ln3: no second answer found" not in b
    rec = make_cited("d1")
    rec["settings"]["documented"]["readings"]["primary"]["cls"]["power_0.10"] = "void"
    b = block(run_report("d1", rec)[0], "D1")
    assert "power_0.10: not computed (primary's class is void" in b
    assert "line 1 (Default 24 as frozen, with the cited_narrow test): unknown" in b


def test_undecided_labels_read_by_predictions_section_2_item_5():
    rec = make_cited("k13064")
    S = rec["settings"]["documented"]
    lab = S["threshold"]["readings"]["primary"]["labels"]
    for m, why in (("power_0.10", "the twin could not be built"), ("ln3", "budget"), ("ln10", None)):
        S["labels"][f"primary/{m}:hi"] = "undecided"
        lab[f"{m}:hi"]["reason"] = why
    text, rep = run_report("k13064", rec)
    b = block(text, "k13064")
    assert "power_0.10: an absence claim: no interior primary label at hi (undecided (the twin could not be built), " \
           "which counts as not interior: predictions §2 item 5" in b
    assert "ln3: the label: not decided (undecided for the budget" in b
    assert "ln10: the label: not decided (undecided with no recorded reason" in b
    assert "each claim is still censored by the elements that keep a G edge" in b
    assert "besides the claims: not decided at: ln3, ln10" in b
    # at the second-answers band, the same rule in the negative's words
    rec = make_cited("d3")
    S = rec["settings"]["documented"]
    S["labels"][HI[0]] = "undecided"
    S["threshold"]["readings"]["primary"]["labels"]["power_0.10:hi"]["reason"] = "twin_not_member"
    b = block(run_report("d3", rec)[0], "D3")
    assert "power_0.10: no second answer found (bounded by the search; the label is undecided (twin_not_member), " \
           "which counts as not interior" in b


SETUP_CASES = ["code", "families", "documented_top", "documented_setting", "cited_top", "cited_setting",
               "cited_worlds_sha", "submin", "open_rows", "extra_override", "cited_worlds", "band", "iso_bars",
               "commit", "task", "isolation", "submin_off", "budget", "band_spec", "imports_order", "imports_missing",
               "no_run_json_cmd", "label_record", "label_command", "label_missing", "out", "pins", "bundle",
               "import_sha"]


@pytest.mark.parametrize("what", SETUP_CASES)
def test_setup_failures_void_the_draw(what):
    rec = make_cited("d1")
    add_world(rec, HI)
    S = rec["settings"]["documented"]
    edit = None
    kw = {}
    if what == "code":
        rec["labeller"]["code_sha256"] = "1" * 64
    elif what == "families":
        rec["labeller"]["families_sha256"] = "1" * 64
    elif what == "documented_top":
        rec["documented"]["sha256"] = "1" * 64
    elif what == "documented_setting":
        S["documented"]["sha256"] = "1" * 64
    elif what == "cited_top":
        rec["documented"]["cited_sha256"] = "1" * 64
    elif what == "cited_setting":
        S["documented"]["cited_sha256"] = "1" * 64
    elif what == "cited_worlds_sha":
        S["documented"]["cited_worlds"]["cited_sha256"] = "1" * 64
    elif what == "submin":
        rec["sub_minimum"]["sha256"] = "1" * 64
    elif what == "open_rows":
        for d in (rec["documented"], S["documented"]):
            d["overrides"]["open_rows"] = "widest"
    elif what == "extra_override":
        rec["documented"]["overrides"]["iso_bars"] = "both"
    elif what == "cited_worlds":
        del S["documented"]["cited_worlds"]
    elif what == "band":
        S["documented"]["cited_worlds"]["dol_band"] = 0.5
    elif what == "iso_bars":
        S["documented"]["cited_worlds"]["iso_bars"] = "both"
    elif what == "commit":
        rec["documented"]["mapping_note_commit"] = "0" * 40
    elif what == "task":
        rec["draw"]["task_sha256"] = "f" * 64
    elif what == "isolation":
        rec["isolation"]["ok"] = False
    elif what == "submin_off":
        rec["sub_minimum"]["on"] = False
    elif what == "budget":
        def edit(a):
            return [("15" if a[i - 1] == "--budget" else x) for i, x in enumerate(a)]
    elif what == "band_spec":
        def edit(a):
            i = a.index("--band")
            return a[:i] + a[i + 2:]
    elif what == "imports_order":
        rec["documented"]["import_certs"] = list(reversed(rec["documented"]["import_certs"]))
    elif what == "imports_missing":
        del rec["documented"]["import_certs"]
    elif what == "label_record":
        rec["label"] = "some other label"
    elif what == "label_command":
        def edit(a):
            return [("another label" if a[i - 1] == "--label" else x) for i, x in enumerate(a)]
    elif what == "label_missing":
        kw["exp_labels"] = labels(d1=None)
    elif what == "out":
        def edit(a):
            return [("D:/elsewhere/cited-d1" if a[i - 1] == "--out" else x) for i, x in enumerate(a)]
    elif what == "pins":
        rec["source_pins"]["digest"] = "2" * 64
    elif what == "bundle":
        k = sorted(rec["draw"]["bundle_sha256"])[0]
        rec["draw"]["bundle_sha256"][k] = "3" * 64
    elif what == "import_sha":  # an import read with another sha256 than item 7's for that file
        ent = next(e for e in S["documented"]["imports"] if e.get("sha256"))
        ent["sha256"] = "6" * 64
    if what == "no_run_json_cmd":
        folder, vpath = write_run("d1", rec)
        with open(os.path.join(folder, "run.json"), "w", encoding="utf-8") as fh:
            fh.write("{}\n")
        b = block(rc.report(args(runs={"d1": folder}, verify={"d1": [vpath]}, frozen=all_frozen()))[0], "D1")
    else:
        b = block(run_report("d1", rec, argv_edit=edit, **kw)[0], "D1")
    assert "1 setup: FAILED" in b, what
    assert "power_0.10: not computed (setup check failed)" in b
    assert "line 1 (Default 24 as frozen, with the cited_narrow test): unknown   [frozen: in]" in b
    if what == "budget":
        assert "the command: --budget is [[15.0]], the frozen stage's (with open_rows=cited_wide) is [[30.0]]" in b
    if what == "imports_order":
        assert "the import list differs from item 7's (19 offered, item 7 lists 19; the first difference at entry 1" \
               in b
    want = dict(label_record="the record's label is 'some other label', not the expected 'cited reading (fixture)'",
                label_command="command 1's --label is ['another label'], not the expected",
                label_missing="no expected label for cited-d1 or d1 (--expect-label <the run folder's name or d1>=",
                out="the command: --out is ['D:/elsewhere/cited-d1'], not the run folder given",
                pins="source_pins.digest is not the frozen record's",
                bundle="draw.bundle_sha256 is not the frozen record's (files differ)",
                import_sha="was read with sha256 666666666666..., not item 7's")
    if what in want:
        assert want[what] in b, (what, b)


def test_command_paths_compare_as_paths_and_item6_identity():
    # a path option spelled with backslashes and in another case is the same path (the labeller's _norm)
    def bslash(a):
        return [(x.replace("/", "\\").upper() if a[i - 1] in ("--draw", "--version-src") else x)
                for i, x in enumerate(a)]
    b = block(run_report("d1", make_cited("d1"), argv_edit=bslash)[0], "D1")
    assert "1 setup: ok" in b, b
    # item 6: the documented file stays byte-identical to the frozen stage's
    d = newdir("doc")
    with open(os.path.join(PKG, "labeller_documented.json"), "rb") as fh:
        raw = fh.read()
    p = os.path.join(d, "labeller_documented.json")
    with open(p, "wb") as fh:
        fh.write(raw + b"\n")
    b = block(run_report("d1", make_cited("d1"), documented_file=p, exp=expect(documented=sha(p)))[0], "D1")
    assert "item 6: the expected documented sha256" in b and "1 setup: FAILED" in b
    # the isolation allowlist is not one of item 6's files: a note
    rec = make_cited("d1")
    rec["labeller"]["allowlist_sha256"] = "4" * 64
    b = block(run_report("d1", rec)[0], "D1")
    assert "1 setup: ok" in b and "note: labeller.allowlist_sha256 is 444444444444" in b


def test_command_against_the_frozen_stages():
    # k10022 clean: --stage1-also is part of the frozen command, and open_rows=widest is replaced
    rec = make_cited("k10022")
    b = block(run_report("k10022", rec)[0], "k10022 clean")
    assert "1 setup: ok" in b

    def drop_stage1(a):
        i = a.index("--stage1-also")
        return a[:i] + a[i + 2:]
    b = block(run_report("k10022", rec, argv_edit=drop_stage1)[0], "k10022 clean")
    assert "1 setup: FAILED" in b and "--stage1-also is 'not given'" in b

    def keep_widest(a):
        return a + ["--doc-override", "open_rows=widest"]
    b = block(run_report("k13064", make_cited("k13064"), argv_edit=keep_widest)[0], "k13064")
    assert "1 setup: FAILED" in b and "--doc-override" in b
    # a recorded-only option is a note, not a failure; the '--opt=value' form is read as argparse reads it

    def soft(a):
        out = [("--budget=30" if x == "--budget" else x) for x in a]
        i = out.index("--budget=30")
        return out[:i + 1] + out[i + 2:] + ["--min-ram-gb", "2"]
    b = block(run_report("d1", make_cited("d1"), argv_edit=soft)[0], "D1")
    assert "1 setup: ok" in b and "note: the command: --min-ram-gb is [['2']]" in b


def test_missing_partial_and_rerun_runs():
    rec = make_cited("d1")
    add_world(rec, HI)
    bad, _ = write_run("d1", rec, records=False)
    text, _ = rc.report(args(runs={"d1": bad}, frozen=all_frozen()))
    b = block(text, "D1")
    assert "1 setup: RUN FAILED (reported as a failed run, item 7): the run failed to finish (only " \
           "records.partial.json)" in b
    assert "power_0.10: not computed (the run failed to finish (only records.partial.json); reported as a failed " \
           "run, item 7)" in b
    text, _ = rc.report(args(frozen=all_frozen()))
    assert "1 setup: FAILED: not given" in block(text, "D3")
    # a run folder that does not exist: the run did not start (the labeller exits before it makes the folder, for
    # example below --min-ram-gb), so it is a failed run, not a setup failure
    gone = os.path.join(newdir("gone"), "cited-D1")
    text, rep = rc.report(args(runs={"d1": gone}, frozen=all_frozen()))
    b = block(text, "D1")
    assert f"1 setup: RUN FAILED (reported as a failed run, item 7): the run folder {gone} does not exist: the run " \
           "did not start" in b
    assert "power_0.10: not computed (the run folder" in b and "the run did not start; reported as a failed run, " \
           "item 7)" in b and "setup check failed" not in b
    assert R(rep, "d1")["setup"]["fail_kind"] == "run failed"
    # a failed run and its rerun after an ask: both are reported, in the order given
    good, vpath = write_run("d1", rec)
    text, rep = rc.report(args(runs={"d1": [bad, good]}, verify={"d1": [vpath]}, frozen=all_frozen()))
    b = block(text, "D1")
    assert "-- cited run 1 of 2, in the order given" in b and "-- cited run 2 of 2, in the order given" in b
    assert b.count("1 setup: ") == 2 and b.index("1 setup: RUN FAILED") < b.index("1 setup: ok")
    assert R(rep, "d1", 0)["setup"]["fail_kind"] == "run failed"
    assert R(rep, "d1", 1)["labels"]["power_0.10"]["status"] == "interior (cited)"
    assert b.count("8 rechecks") == 1
    # two lines of the draw: the last is read
    folder, vpath = write_run("d1", rec)
    rec2 = copy.deepcopy(rec)
    rec2["settings"]["documented"]["readings"]["main"]["cls"]["ln10"] = "absorbed"
    with open(os.path.join(folder, "records.jsonl"), "a", encoding="utf-8") as fh:
        fh.write("{not json\n" + json.dumps(rec2) + "\n")
    b = block(rc.report(args(runs={"d1": folder}, verify={"d1": [vpath]}, frozen=all_frozen()))[0], "D1")
    assert "the last (line 3) is read" in b and "unreadable record lines [2]" in b
    assert "ln10: main absorbed, primary non_identifiable" in b


def test_separate_verify_and_backers():
    rec = make_cited("d1")
    add_world(rec, HI)
    certs = [make_cert("d1", "a.json", backs_labels=HI), make_cert("d1", "b.json"), make_cert("d1", "c.json"),
             make_cert("d1", "d.json", submin_sha256="5" * 64)]
    certs[2]["hashes"]["cited_sha256"] = "9" * 64
    certs[2]["documented"]["cited"]["mapping_note_commit"] = "0" * 40
    text, rep = run_report("d1", rec, certs, fail=("a.json",), skip=("b.json",))
    b = block(text, "D1")
    assert "2 certificates written: 4; separate --verify: 2 passed, FAILED ['cited-d1/a.json'], NOT IN THE OUTPUT " \
           "['cited-d1/b.json']" in b
    assert "certificate cited-d1/c.json: cited, documented.cited.mapping_note_commit differ from the expected" in b
    assert "certificate cited-d1/d.json: submin differ from the expected" in b
    assert "flag: a certificate behind the label, cited-d1/a.json, failed the separate --verify" in b
    assert "line 1 (Default 24 as frozen, with the cited_narrow test): unknown" in b
    assert R(rep, "d1")["verify"]["failed"] == ["cited-d1/a.json"]


def test_d3_leak_step_is_not_computed_where_defect_5_acts():
    rec = make_cited("d3")
    text, rep = run_report("d3", rec)
    b = block(text, "D3")
    assert "1 setup: ok" in b
    for m in rc.MARGINS:
        st = R(rep, "d3")["leak"]["margins"][m]
        assert st["status"] == "defect 5" and st["text"].startswith("not computed (defect 5)")
    assert "ln10: before the leak step non_identifiable; after it: not computed (defect 5): the record's " \
           "non_identifiable rests on V_full candidates" in b
    assert "-> starts from another world (defect 5)" in b
    assert "power_0.10: no second answer found (bounded by the search)   [frozen: no second answer found (bounded " \
           "by the search)]" in b


def _d3h1_resolved(rec):
    """The H02/s1 fit behind D3-H1's first V_full candidate, listed in cited_worlds (start tag s1), with an s0 copy
    of the same label and KL that the stage check must pass over."""
    for k in HI:
        add_world(rec, [k], hid="H02", H="throttled_valve", start="s1", kl=5.739543115944086e-23,
                  kl_cited_narrow=5.739543115944086e-23,
                  theta=dict(faults=[["throttled_valve", None, 51.0, None]], asbuilt={}, leaves={}))
    add_world(rec, [], hid="H02", H="throttled_valve", start="s0", kl=5.739543115944086e-23)


def test_d3h1_rescue_stands_and_is_an_absence_claim_still_censored():
    rec = make_cited("d3h1")
    _d3h1_resolved(rec)
    text, rep = run_report("d3h1", rec)
    b = block(text, "D3-H1")
    lk = R(rep, "d3h1")["leak"]
    assert [c["start"] for c in lk["candidates"]] == ["own"] * 8
    assert "H02 (s1, cited_worlds)" in lk["candidates"][0]["why"] and "(s0, cited_worlds)" not in \
        lk["candidates"][0]["why"]
    for m in rc.MARGINS:
        assert lk["margins"][m]["status"] == "stands"
        assert f"{m}: the label is interior (not an absence claim); an absence claim: the record's class is " \
               "rescued_by_leak" in b
    c = line_of(b, "each claim is")
    for row in ("row 3 (", "row 4 (", "row 6 (", "row 7 (", "row 10 (", "row 8's lower edge 0.5"):
        assert row in c, row
    assert c.startswith("each claim is still censored by the elements that keep a G edge")
    assert "the T rows, which censor every absence claim as frozen: filter clean-bed and deposit law" in b
    assert "the cited boxes themselves: row8.beta cited_wide 0.5 to 2.79" in b
    assert "s_h's +-0.15 (not used: rows 3 and 4 keep their G boxes under the note)" in b
    assert "for a rescue, V_full's limits: the cap of 8 candidates (this run: 8)" in b
    assert "15 function evaluations" in b
    assert "the slip held at k_s = 1: no world the record lists moves it" in b


def test_d3h1_unmatched_candidate_leaves_the_rescue_not_decided():
    rec = make_cited("d3h1")
    for k in HI:
        add_world(rec, [k], hid="H02", H="throttled_valve", start="s0", kl=5.739543115944086e-23)
    text, rep = run_report("d3h1", rec)
    b = block(text, "D3-H1")
    for m in rc.MARGINS:
        assert R(rep, "d3h1")["leak"]["margins"][m]["status"] == "not decided"
        assert f"{m}: the label is interior (not an absence claim); a rescue not decided" in b
    assert "no absence claim decided on this run (not decided at: power_0.10, ln3, ln10)" in b
    assert "no absence claim on this run" not in b


def _import_cert(rec, start, setting="documented", band=0.5, stage=1, open_rows="A(a)", hid="H02", theta=None,
                 kl=5.739543115944086e-23, hyp="throttled_valve", kind="robust"):
    d = newdir("import")
    c = dict(setting=setting, w_star=dict(sha256=rec["draw"]["task_sha256"]),
             documented=dict(overrides=dict(dol_band=band, slip="iec"), open_rows=open_rows),
             search=dict(start=start, stage=stage, hypothesis=hyp))
    p = dump(os.path.join(d, f"documented-best-disjoint-{hid}T-{start}.json"), c)
    s = sha(p)
    S = rec["settings"]["documented"]
    S["documented"]["imports"].append(dict(file=rc.pkey(p), sha256=s, status="imported"))
    S["hypotheses"].append(dict(H=hyp, hid=f"I{s[:8]}{hid}", stage=stage, start=f"imp{s[:12]}",
                                disjoint=kind, member=True, kl=kl, theta=theta or {}))
    return s


def test_d3h1_import_resolved_from_its_source_certificate():
    rec = make_cited("d3h1")
    _import_cert(rec, "s1+T")  # a step row on a stage-1 parent: its x is relative to another world
    lk = R(run_report("d3h1", rec)[1], "d3h1")["leak"]
    assert lk["candidates"][0]["start"] == "other"
    assert all(lk["margins"][m]["status"] == "defect 5" for m in rc.MARGINS)
    rec = make_cited("d3h1")
    _import_cert(rec, "s1")  # the source's own stage-1 search fit: on the same base world
    lk = R(run_report("d3h1", rec)[1], "d3h1")["leak"]
    assert lk["candidates"][0]["start"] == "own"
    assert all(lk["margins"][m]["status"] == "stands" for m in rc.MARGINS)
    rec = make_cited("d3h1")
    _import_cert(rec, "s1", setting="narrow")  # another setting: its base world may differ
    lk = R(run_report("d3h1", rec)[1], "d3h1")["leak"]
    assert lk["candidates"][0]["start"] == "undecided" and "may differ" in lk["candidates"][0]["why"]


def test_import_resolver_on_widest_imports():
    # k13064's imports of stage DC were written under open_rows=widest: their base world may differ from cited_wide's
    rec = make_cited("k13064")
    s = _import_cert(rec, "s1", open_rows="widest")
    ctx = rc.load_run(rc.DRAW_BY_KEY["k13064"], write_run("k13064", rec)[0], rc.Inputs(args()), cited=False)
    st, why, stage = rc.import_resolver(ctx, rc.Inputs(args()))(s[:12])
    assert st is None and "'widest'" in why and "may differ" in why and stage == 1
    s2 = _import_cert(rec, "s1", open_rows="cited_wide")
    ctx = rc.load_run(rc.DRAW_BY_KEY["k13064"], write_run("k13064", rec)[0], rc.Inputs(args()), cited=False)
    st, why, stage = rc.import_resolver(ctx, rc.Inputs(args()))(s2[:12])
    assert st is not None and st["ref_base"] and st["consistent"]


def test_stage0_import_with_the_world_of_an_own_row_is_own():
    rows_theta = dict(faults=[["throttled_valve", None, 66.4, None]], asbuilt={}, leaves={})
    rows = [dict(H="throttled_valve", hid="H02", stage=0, start="s0", kind="robust", member=True, kl=1e-23,
                 theta=rows_theta, where="hypotheses"),
            dict(H="throttled_valve", hid="I5dc363b7H02", stage=0, start="imp5dc363b78a4a", kind="robust", member=True,
                 kl=1e-23, theta=copy.deepcopy(rows_theta), where="hypotheses")]
    no = lambda s: (None, "written under another setting", 0)  # noqa: E731
    s, why = rc.vfull_start(dict(hyp="throttled_valve", stage=0, kind="robust", kl=1e-23), rows, no)
    assert s == "own" and "an import whose world equals that of a row decided own" in why
    rows[1]["theta"] = dict(faults=[["throttled_valve", None, 60.0, None]], asbuilt={}, leaves={})
    s, why = rc.vfull_start(dict(hyp="throttled_valve", stage=0, kind="robust", kl=1e-23), rows, no)
    assert s == "undecided" and "the rows that match it differ" in why


def test_projection_and_disagreeing_rows():
    rec = make_cited("d3h1")
    _d3h1_resolved(rec)
    hy = rec["settings"]["documented"]["hypotheses"]
    next(h for h in hy if h["hid"] == "H01bufhi")["start"] = "s0+bufhi+proj"
    lk = R(run_report("d3h1", rec)[1], "d3h1")["leak"]
    none = next(c for c in lk["candidates"] if c["hyp"] == "none")
    assert none["start"] == "undecided" and "the rows that match it differ" in none["why"]
    next(h for h in hy if h["hid"] == "B02bufhi")["start"] = "s0+bufhi+proj"
    lk = R(run_report("d3h1", rec)[1], "d3h1")["leak"]
    assert next(c for c in lk["candidates"] if c["hyp"] == "none")["start"] == "other"
    assert all(lk["margins"][m]["status"] == "defect 5" for m in rc.MARGINS)


def test_tol_dependent_class_after_the_leak_step():
    rec = make_cited("d3h1")
    _d3h1_resolved(rec)
    S = rec["settings"]["documented"]
    S["class"]["ln10"] = "non_identifiable(tol_dependent)"
    S["leak"]["V_full"]["survivors"] = [dict(hyp="throttled_valve", kind="tol_dependent", wanted_kind="tol_dependent",
                                             kl=0.01, source="witness polished")]
    lk = R(run_report("d3h1", rec)[1], "d3h1")["leak"]
    assert lk["margins"]["ln10"]["status"] == "stands"
    flags = " ".join(lk["flags"])
    assert "power_0.10: the record's class rescued_by_leak is not what leak_classes gives" in flags
    # with one candidate on another world, the tol-dependent class rests on it
    next(h for h in S["hypotheses"] if h["hid"] == "B01T-")["start"] = "s1+T-twin"
    lk = R(run_report("d3h1", rec)[1], "d3h1")["leak"]
    assert lk["margins"]["ln10"]["status"] == "defect 5"
    # an NI whose robust survivor starts from its own world stands, whatever the other candidates
    S["class"]["ln10"] = "non_identifiable"
    S["leak"]["V_full"]["survivors"] = [dict(hyp="x", kind="robust", kl=0.01, source="as found")]
    lk = R(run_report("d3h1", rec)[1], "d3h1")["leak"]
    assert lk["margins"]["ln10"]["status"] == "stands"


def test_ni_whose_survivors_are_on_another_world_or_undecided():
    rec = make_cited("d3h1")
    _d3h1_resolved(rec)
    S = rec["settings"]["documented"]
    S["class"]["ln10"] = "non_identifiable"
    for h in S["hypotheses"]:
        if h["hid"] in ("H01bufhi", "B02bufhi"):
            h["start"] = "s0+bufhi+proj"  # the 'none' candidate on another world
    S["documented"]["cited_worlds"]["worlds"] = [w for w in S["documented"]["cited_worlds"]["worlds"]
                                                 if w["start"] != "s1"]  # the throttled_valve candidate undecided
    for k in HI:
        S["documented"]["label_dependence"][k]["worlds"] = []
    robust = dict(kind="robust", wanted_kind="robust", kl=0.01, source="witness polished")
    S["leak"]["V_full"]["survivors"] = [dict(robust, hyp="throttled_valve"), dict(robust, hyp="none")]
    lk = R(run_report("d3h1", rec)[1], "d3h1")["leak"]
    assert [c["start"] for c in lk["candidates"][:2]] == ["undecided", "other"]
    assert lk["margins"]["ln10"]["status"] == "not decided"
    assert "whether a robust survivor within the margin starts from its own world cannot be decided" in \
        lk["margins"]["ln10"]["text"]
    S["leak"]["V_full"]["survivors"] = [dict(robust, hyp="none")]
    lk = R(run_report("d3h1", rec)[1], "d3h1")["leak"]
    assert lk["margins"]["ln10"]["status"] == "defect 5"


def test_leak_probe_failure_and_no_leak_block():
    rec = make_cited("d3h1")
    _d3h1_resolved(rec)
    rec["settings"]["documented"]["leak"] = dict(error="boom", leak_present=False)
    b = block(run_report("d3h1", rec)[0], "D3-H1")
    assert "power_0.10: before the leak step non_identifiable; after it: not computed (the leak probe failed: boom)" \
        in b
    rec["settings"]["documented"].pop("leak")
    b = block(run_report("d3h1", rec)[0], "D3-H1")
    assert "power_0.10: before the leak step non_identifiable; after it: not computed (the record has no leak block)" \
        in b


def test_k10022_absence_claims_from_absorbed():
    rec = make_cited("k10022")
    text, rep = run_report("k10022", rec)
    b = block(text, "k10022 clean")
    assert "1 setup: ok" in b
    assert "4 the record's class after the leak step: no leak step: leak_present is false" in b
    for m in rc.MARGINS:
        assert f"{m}: an absence claim: no interior primary label at hi (no label (primary's class is absorbed))   " \
               "[frozen: an absence claim: no interior primary label at hi (no label (primary's class is " \
               "absorbed))]" in b
    assert "each claim is still censored by the elements that keep a G edge" in b
    assert "[frozen: censored, as frozen" in b
    assert "for a rescue" not in b


def test_k13064_threshold_ties_and_a_moved_slip():
    rec = make_cited("k13064")
    rec["settings"]["documented"]["hypotheses"][0]["theta"]["slip"] = {"P1": 1.1}
    b = block(run_report("k13064", rec)[0], "k13064")
    for m in rc.MARGINS:
        assert f"{m}: an absence claim: no interior primary label at hi (threshold_tie (the twin lies within the " \
               "margin))" in b
    assert "the slip moved from k_s = 1 in 1 of the" in b and "(so it was not held at k_s = 1 throughout)" in b


def test_interior_under_cited_wide_only_is_not_an_absence_claim():
    rec = make_cited("d3h1")
    _d3h1_resolved(rec)
    for w in rec["settings"]["documented"]["documented"]["cited_worlds"]["worlds"]:
        w.update(member_cited_narrow=False, failed_cited_narrow=["magnitudes_in_ticket_range"],
                 theta=dict(faults=[["leak", None, 3.0, 2.6]]))
    for k in HI:
        for e in rec["settings"]["documented"]["documented"]["label_dependence"][k]["worlds"]:
            e["passes_cited_narrow"] = False
    b = block(run_report("d3h1", rec)[0], "D3-H1")
    assert "power_0.10: the label is interior under cited_wide only (not an absence claim)" in b


def test_g_edges_free_and_undecided():
    inp = rc.Inputs(args())
    edges = inp.g_edges("D1")
    assert [e.split(" (")[0] for e in edges[:5]] == ["row 3", "row 4", "row 6", "row 7", "row 10"]
    assert edges[-1] == "row 8's lower edge 0.5 (tied to the generator, G)"
    # a note in which every in-scope row has a cited box with no G edge: free of the in-scope G rows
    inp.boxes = copy.deepcopy(inp.boxes)
    inp.boxes["rows_keeping_G"] = {}
    els = inp.boxes["draws"]["D1"]["elements"]
    els["row8.beta"]["wide_lower_edge_is_G"] = False
    for row in ("3", "4", "6", "7", "10"):
        els[f"row{row}.x"] = dict(status="cited", narrow=[0.9, 1.1], wide=[0.8, 1.2])
    assert inp.g_edges("D1") == []
    els["row6.x"] = dict(status="sources disagree", narrow=None, wide=None)
    assert inp.g_edges("D1") == ["row6.x: sources disagree (its G box)"]
    # a note that names no box for a row on this draw cannot decide it
    inp.boxes["draws"]["D1"]["elements"] = {}
    assert inp.g_edges("D1") == [f"row {r}: the note names no box for it on this draw (cannot be decided)"
                                 for r in rc.IN_SCOPE_ROWS]
    assert inp.g_edges("nowhere") is None
    inp.boxes["rows_keeping_G"] = {"3": "x"}
    assert "s_h's +-0.15;" in inp.j_edges_text() and "row 6's 0.1 floor;" in inp.j_edges_text()


def test_parse_start_and_chain_state():
    no = lambda s: (None, "no import", None)  # noqa: E731
    cases = {
        "s1": (True, True, 1), "s0": (True, True, 0), "s1+T": (False, True, 1), "s0+T": (True, True, 1),
        "s0+bufhi": (True, True, 1), "s0+T-twin": (True, True, 1), "s1+T-twin": (False, True, 1),
        "s1+bufhi*": (True, True, 1), "s1+bufhi*+proj": (True, False, 1), "s1+proj": (True, False, 1),
        "s1+T+band4": (False, True, 1), "s4+bufhi+T+band3+band2.75": (False, True, 1),
        "s1+F-+band4+band4.25": (False, True, 1), "s1+F+": (True, True, 1), "s0+F-": (True, True, 0),
        "s1+mag_margin": (True, True, 1), "s0+generator_policy+proj": (True, False, 1), "s1+leaf": (False, True, 2),
        "s0+leaf": (True, True, 2),
    }
    for start, (ref, cons, stage) in cases.items():
        parsed, why = rc.parse_start(start)
        assert parsed is not None, (start, why)
        st, why, implied = rc.chain_state(parsed[0], parsed[1], no)
        assert (st["ref_base"], st["consistent"], implied) == (ref, cons, stage), start
    assert rc.parse_start("s1+weird")[0] is None and rc.parse_start("")[0] is None
    parsed, _ = rc.parse_start("imp4b5752aaa18f+mag_margin+bufhi+proj")
    assert parsed == ("imp4b5752aaa18f", ["+mag_margin", "+bufhi", "+proj"])
    st, why, stage = rc.chain_state(*parsed, no)
    assert st is None and why == "no import" and stage == 1
    st, why, stage = rc.chain_state("pilot", [], no)
    assert st is None and "pilot" in why and stage == 0


def test_parse_argv_and_command_form():
    p = rc.parse_argv(["prog", "--a", "1", "2", "--b=x", "--c", "--recheck-bands", "0.5", "--recheck-bands=0.05"])
    assert p == [("--a", ["1", "2"]), ("--b", ["x"]), ("--c", []), ("--recheck-bands", ["0.5"]),
                 ("--recheck-bands", ["0.05"])]
    assert rc.argv_last(p, "--recheck-bands") == ["0.05"] and rc.argv_last(p, "--z", "d") == "d"
    f = rc.command_form(["p", "--out", "o", "--budget", "30", "--doc-override", "slip=print", "--doc-override",
                         "dol_band=0.050", "--label", "x", "--import-certs", "a", "b"])
    assert f == {"--budget": [[30.0]], "--doc-override": ["dol_band=0.05", "slip=print"]}
    e = rc.expected_command_form(["p", "--doc-override", "open_rows=widest", "--doc-override", "slip=iec"])
    assert e == {"--doc-override": ["open_rows=cited_wide", "slip=iec"]}


def test_vfull_start_rules():
    rows = [dict(H="a", hid="H1", stage=1, start="s1", kind="robust", member=True, kl=0.1, theta={}, where="h"),
            dict(H="b", hid="H2", stage=0, start="s0", kind="robust", member=True, kl=0.2,
                 theta=dict(faults=[["leak", None, 1.0, 0.75]]), where="h")]
    no = lambda s: (None, "no", None)  # noqa: E731
    assert rc.vfull_start(dict(hyp="a", stage=1, kind="robust", kl=0.1), rows, no)[0] == "own"
    assert rc.vfull_start(dict(hyp="a", stage=2, kind="robust", kl=9.9), rows, no)[0] == "own"
    assert rc.vfull_start(dict(hyp="a", stage=1, kind="robust", kl=0.3), rows, no)[0] == "undecided"
    s, why = rc.vfull_start(dict(hyp="b", stage=0, kind="robust", kl=0.2), rows, no)
    assert s == "undecided" and "leak" in why
    assert rc.vfull_start(dict(hyp="a", stage=7, kind="robust", kl=0.1), rows, no)[0] == "undecided"


def test_causes_from_the_world_and_the_note():
    inp = rc.Inputs(args())
    nb, wb = (0.5, 2.5), (0.5, 2.79)
    th = dict(faults=[["leak", None, 10.0, 2.6]], asbuilt={"TP1": dict(f_q=0.85, f_h=1.0, s_h=0.1, f_l=1.0, s_l=0.0)},
              leaves={"pipe1.r": 5.0, "uv.u_loss": 1.0, "unit.u_check": 1.4}, f_dol=49.0, slip={"TP1": 1.1})
    cs = rc.causes(["magnitudes_in_ticket_range"], th, "cited_narrow", nb, inp, {}, wide=([], wb))
    assert [c["kind"] for c in cs] == ["cited"]
    assert rc.causes_verdict(cs).startswith("rests on values outside the published range")
    cs = rc.causes(["magnitudes_in_ticket_range"], th, "cited_narrow", nb, inp, {},
                   wide=(["magnitudes_in_ticket_range"], wb))
    assert [c["kind"] for c in cs] == ["cited", "out of scope"]
    assert not rc.causes_verdict(cs).startswith("rests on")
    cs = rc.causes(["magnitudes_in_ticket_range"], dict(faults=[["leak", None, 1.0, 3.0]]), "cited_narrow", nb, inp,
                   {}, wide=(["magnitudes_in_ticket_range"], wb))
    assert [c["kind"] for c in cs] == ["cited", "undecided"]
    cs = rc.causes(["magnitudes_in_ticket_range"], dict(faults=[["leak", None, 1.0, 1.0]]), "cited_narrow", nb, inp,
                   {})
    assert [c["element"] for c in cs] == ["row 13"]
    # an absent leak's beta is not checked, so the failure is row 13's
    cs = rc.causes(["magnitudes_in_ticket_range"], dict(faults=[["leak", None, 1e-7, 2.6]]), "cited_narrow", nb, inp,
                   {})
    assert [c["element"] for c in cs] == ["row 13"]
    cs = rc.causes(["hidden_in_box", "TP1.in_box", "TP1.monotone", "TP1.iso9906_2B", "f_dol_in_band",
                    "slip_in_box", "pair_rule", "sensor_in_box", "odd_check"], th, "cited_narrow", nb, inp,
                   {"TP1": 26634.0})
    el = [c["element"] for c in cs]
    assert el == ["row 6 pipe1.r", "row 7 unit.u_check", "row 2 TP1.f_q", "row 3 TP1.s_h", "row 4 TP1", "row 1",
                  "row 5a", "row 5b", "row 14", "row 11", "odd_check"]
    assert [c["kind"] for c in cs] == ["G", "G", "out of scope", "G", "G", "out of scope", "out of scope",
                                       "out of scope", "out of scope", "out of scope", "undecided"]
    # a small pump's f_q box depends on its P2, which the record may not give
    th2 = dict(asbuilt={"TP1": dict(f_q=0.91, f_h=1.0, s_h=0.0, f_l=1.0, s_l=0.0)})
    assert rc.causes(["TP1.in_box"], th2, "cited_narrow", nb, inp, {})[0]["kind"] == "undecided"
    assert rc.causes(["TP1.in_box"], th2, "cited_narrow", nb, inp, {"TP1": 26634.0})[0]["element"] == "row 2 TP1.f_q"
    assert rc.causes(["TP1.in_box"], th2, "cited_narrow", nb, inp, {"TP1": 9000.0})[0]["kind"] == "undecided"
    assert rc.causes(["hidden_in_box"], dict(leaves={"pipe1.r": 1.0}), "cited_narrow", nb, inp, {})[0]["kind"] \
        == "undecided"


# ------------------------------------------------------------------------------------------------ the rechecks
DA_CODE = "16d354a4f326549a15e995072fa217ac08ce355050a2bb1a3d19734dc9fd50c7"  # stage DA's package (item 7's list)


def _recheck_fixture(variants, step0_lines=None, bad_folder=None, bands="0.5,0.05", argv_edit=None,
                     overrides_of=None, submin_of=None, runjson_over=None, step0_code=DA_CODE):
    """Recheck folders for D1: a copy of a frozen 10-08 certificate per variant (its world edited), and one line per
    option. variants: name -> dict(world=..., narrow={band: (member, failed)}, wide=..., kl_n, kl_w, own_ok, ...;
    folder: the run folder it is written in; item7_sha: the sha256 item 7's list gives it)."""
    root = newdir("runs")
    with open(os.path.join(RUNS, D1_CERT), encoding="utf-8") as fh:
        base = json.load(fh)
    item = dict(schema=rc.ITEM7_SCHEMA, runs=root, step0_folders=ITEM7_DATA["step0_folders"],
                draws={d["note_key"]: dict(recheck=[], imports=ITEM7_DATA["draws"][d["note_key"]]["imports"],
                                           pickle_sha256=ITEM7_DATA["draws"][d["note_key"]]["pickle_sha256"])
                       for d in rc.DRAWS},
                da=dict(package=ITEM7_DATA["da"]["package"], documented_sha256=ITEM7_DATA["da"]["documented_sha256"],
                        certs=[dict(path="DA-t02/certs/x/trade-x.json", draw="D1"),
                               dict(path="DA-t02/certs/y/trade-y.json", draw="k10042 M1_2")]))
    lines = {o: [] for o in rc.CITED_OPTIONS}
    named = {o: [] for o in rc.CITED_OPTIONS}  # the certificates each folder's command names
    for name, v in variants.items():
        c = copy.deepcopy(base)
        c["world_delta"] = copy.deepcopy(v.get("world", base["world_delta"]))
        for k in ("backs", "backs_labels", "backs_readings"):
            if k in v:
                c[k] = v[k]
        rel = f"{v.get('folder', 'dev-20261008-review')}/certs/0bc65c2_dev_ops-f3-002_a000/{name}.json"
        p = dump(os.path.join(root, rel), c)
        s = sha(p)
        if not v.get("not_in_item7"):
            item["draws"]["D1"]["recheck"].append(dict(path=rel, sha256=v.get("item7_sha", s)))
        for o, side in (("cited_narrow", "narrow"), ("cited_wide", "wide")):
            if v.get("skip") == o:
                continue
            named[o].append(p)
            if v.get("cut") == o:  # named by the command, but the recheck was cut off before its line
                continue
            mem = {b: dict(member=m, failed=f) for b, (m, f) in v.get(side, {"0.5": (True, []),
                                                                         "0.05": (True, [])}).items()}
            ln = dict(cert=rc.pkey(p), own_verify=dict(ok=v.get("own_ok", True), error=v.get("own_err")), sha256=s,
                      draw_id="0bc65c2/dev/ops-f3-002/a000", setting="narrow", membership=mem,
                      kl_documented=v.get("kl_n" if side == "narrow" else "kl_w", 1e-6),
                      bias_fractions=v.get("bias", {}), printed_refs={"TP1": dict(p2_w=26634.0)},
                      trades=v.get("trades", []) if side == "narrow" else [],
                      label=v.get("line_label", RECHECK_LABEL) if side == "narrow" else RECHECK_LABEL,
                      cited_sha256=v.get("line_sha", CITED_SHA) if side == "narrow" else CITED_SHA)
            if v.get("error") == o:
                ln = dict(cert=rc.pkey(p), error="RuntimeError: x", cited_sha256=CITED_SHA, label=RECHECK_LABEL)
            lines[o].append(ln)
    folders = {}
    for o in rc.CITED_OPTIONS:
        f = newdir(f"recheck-{o}")
        cs = CITED_SHA if bad_folder != o else "8" * 64
        argv = ["labeller.py", "--recheck", *named[o], "--recheck-bands", bands, "--trade-to", "none", "--doc-override",
                f"open_rows={o}", "--out", f, "--label", RECHECK_LABEL]
        rj = dict(argv=argv_edit(argv) if argv_edit else argv, label=RECHECK_LABEL, code_sha256=FAKE_CODE,
                  families_sha256=sha(os.path.join(PKG, "labeller_families.json")),
                  documented_sha256=sha(os.path.join(PKG, "labeller_documented.json")),
                  submin_sha256=(submin_of or {}).get(o, SUBMIN_SHA), cited_sha256=cs,
                  overrides=(overrides_of or {}).get(o, {"open_rows": o}))
        if o == "cited_narrow":
            rj.update(runjson_over or {})
        dump(os.path.join(f, "run.json"), rj)
        dump(os.path.join(f, "recheck.jsonl"), lines[o], lines=True)
        folders[o] = [f]
    ip = dump(os.path.join(root, "item7.json"), item)
    s0 = None
    if step0_lines is not None:
        s0 = newdir("step0")
        dump(os.path.join(s0, "run.json"), dict(argv=["labeller.py", "--recheck", "x"], code_sha256=step0_code,
                                                documented_sha256=ITEM7_DATA["da"]["documented_sha256"]))
        def s0_line(n, mm):
            # step 0's lines carry the sha256 of the file they read, as the real DA step-0 lines do
            p = os.path.join(root, f"dev-20261008-review/certs/0bc65c2_dev_ops-f3-002_a000/{n}.json")
            return dict(cert=rc.pkey(p), membership={b: dict(member=m) for b, m in mm.items()}, kl_documented=1e-6,
                        own_verify=dict(ok=True, diffs={}, error=None), sha256=sha(p) if os.path.exists(p) else None)
        dump(os.path.join(s0, "recheck.jsonl"), [s0_line(n, mm) for n, mm in step0_lines.items()], lines=True)
    return folders, ip, root, s0


def recheck_labels(folders, **over):
    """The --expect-label values of the runs and of each recheck folder (by its name)."""
    names = {os.path.basename(f): RECHECK_LABEL for fs in folders.values() for f in fs}
    names.update(over)
    return labels(names)


def _d1_rechecks(lab_over=None, **kw):
    folders, ip, root, s0 = _recheck_fixture(**kw)
    rec = make_cited("d1", root=root)
    add_world(rec, HI)
    folder, vpath = write_run("d1", rec, root=root)
    text, rep = rc.report(args(runs={"d1": folder}, verify={"d1": [vpath]}, frozen=all_frozen(), recheck=folders,
                               item7=ip, step0=[s0] if s0 else None, exp=expect(item7=sha(ip)),
                               exp_labels=recheck_labels(folders, **(lab_over or {}))))
    return block(text, "D1"), rep, text


LEAK_WORLD = dict(faults=[["throttled_valve", None, 37.1, None], ["leak", None, 10.0, 2.6]], asbuilt={}, leaves={},
                  f_dol=50.3, sensor=None)


def test_rechecks_membership_kl_and_causes():
    b, rep, text = _d1_rechecks(variants={
        "plain": dict(backs=["power_0.10", "ln3"], backs_labels=["primary/ln10:hi"]),
        "beta": dict(world=LEAK_WORLD, backs=["ln3"],
                     narrow={"0.5": (False, ["magnitudes_in_ticket_range"]),
                             "0.05": (False, ["magnitudes_in_ticket_range"])}),
        "band": dict(backs=["ln3"], narrow={"0.5": (True, []), "0.05": (False, ["f_dol_in_band"])},
                     wide={"0.5": (True, []), "0.05": (False, ["f_dol_in_band"])}),
        "klleft": dict(backs=["power_0.10"], kl_n=0.5, kl_w=0.5, bias={"FT-001": dict(total_frac=1.0)}),
        "dafail": dict(own_ok=False, own_err="AssertionError: diffs"),
        "nowide": dict(skip="cited_wide"),
        "boom": dict(error="cited_narrow"),
        "traded": dict(trades=[dict(target="band:0.05", certificate="d:/x/trade-1.json")]),
        "klmix": dict(kl_n=1e-6, kl_w=2e-6),
    }, step0_lines={"plain": {"0.5": True, "0.05": False}})
    assert "1 setup: ok" in b
    rows = rep["rechecks"]["d1"]
    by = {os.path.basename(r["cert"]).replace(".json", ""): r for r in rows}
    t = "\n".join(by["plain"]["text"])
    assert "backs ['power_0.10', 'ln3', 'ln10']" in t
    assert "within power_0.10; within ln3; within ln10" in t
    assert "under cited_narrow: a member at both bands and within every margin it backs" in t
    assert by["plain"]["frozen"].startswith("step 0 (A(a)): a member at 0.5 Hz, not a member at 0.05 Hz")
    assert any("cited_wide gives True at 0.05 Hz where step 0" in f for f in by["plain"]["flags"])
    t = "\n".join(by["beta"]["text"])
    for band in ("0.5", "0.05"):
        assert f"under cited_narrow at {band} Hz, the elements behind it: rests on values outside the published " \
               "range: row 8 beta = 2.6, outside the cited_narrow box 0.5 to 2.5 (a cited box)" in t
    assert "cited_wide: a member at 0.5 Hz; a member at 0.05 Hz" in t
    t = "\n".join(by["band"]["text"])
    assert "under cited_narrow at 0.5 Hz: a member" in t
    assert "under cited_narrow at 0.05 Hz, the elements behind it: row 5a: the supply frequency" in t
    assert "rests on" not in t
    t = "\n".join(by["klleft"]["text"])
    assert "under cited_narrow, its KL leaves ['power_0.10']" in t
    assert "row 9's bias half-widths (out of scope) and row 10's drift" in t
    assert "bias at its edge on ['FT-001']" in t and "rests on" not in t
    assert [(c["element"], c["kind"]) for c in by["klleft"]["narrow_causes"]["kl"]] == [("row 9", "out of scope"),
                                                                                       ("row 10", "G")]
    assert "not rechecked: its own verification failed (AssertionError: diffs)" in "\n".join(by["dafail"]["text"])
    assert by["dafail"]["status"] == "not computed"
    # one option without a good line: the other is still reported
    t = "\n".join(by["nowide"]["text"])
    assert "cited_wide: not computed (no recheck line)" in t and "cited_narrow: a member at 0.5 Hz" in t
    assert by["nowide"]["status"] == "partial"
    t = "\n".join(by["boom"]["text"])
    assert "cited_narrow: not computed (the recheck failed: RuntimeError: x)" in t
    assert "cited_wide: a member at 0.5 Hz" in t and by["boom"]["status"] == "partial"
    assert any("traded and wrote" in f for f in by["traded"]["flags"])
    assert any("its KL differs between cited_narrow" in f for f in by["klmix"]["flags"])
    assert "DA-t02/trade-x.json: not rechecked: --recheck stops at its failed own verification" in b
    assert "Stage DA certificate on a draw outside item 7 (k10042 M1_2)" in text
    assert "it stays a certificate of the setting and reading it was written under" in b
    assert "item 7's list: 9 certificates; recheck lines found: cited_narrow 9, cited_wide 8" in b


def test_recheck_verdict_is_given_band_by_band():
    # beta alone at 0.5 Hz; beta and the band at 0.05 Hz: the first rests on values outside the published range
    b, rep, text = _d1_rechecks(variants={
        "mixed": dict(world=LEAK_WORLD, backs=["ln3"],
                      narrow={"0.5": (False, ["magnitudes_in_ticket_range"]),
                              "0.05": (False, ["magnitudes_in_ticket_range", "f_dol_in_band"])},
                      wide={"0.5": (True, []), "0.05": (False, ["f_dol_in_band"])})})
    t = rep["rechecks"]["d1"][0]["text"]
    a05 = next(x for x in t if x.startswith("under cited_narrow at 0.5 Hz"))
    a005 = next(x for x in t if x.startswith("under cited_narrow at 0.05 Hz"))
    assert "rests on values outside the published range: row 8 beta = 2.6" in a05
    assert "rests on" not in a005 and "row 8 beta = 2.6" in a005 and "row 5a" in a005 and "out of scope" in a005
    assert "under cited_narrow, its KL: within every margin it backs" in t


def test_recheck_folder_failing_its_setup():
    b, rep, text = _d1_rechecks(variants={"plain": dict()}, bad_folder="cited_wide")
    assert "(cited_wide): 1 lines; SETUP FAILED: run.json cited_sha256 is 888888888888" in text
    t = "\n".join(rep["rechecks"]["d1"][0]["text"])
    assert "cited_wide: not computed (the recheck folder's setup check failed" in t
    assert "cited_narrow: not computed" not in t and "cited_narrow: a member at 0.5 Hz" in t
    b, rep, text = _d1_rechecks(variants={"plain": dict(line_sha="7" * 64)})
    assert "(cited_narrow): 1 lines; SETUP FAILED: line 1: cited_sha256 777777777777" in text
    b, rep, text = _d1_rechecks(variants={"plain": dict()}, bands="0.5,0")
    assert "--recheck-bands is '0.5,0': it lacks one of ['0.5', '0.05'] Hz" in text
    b, rep, text = _d1_rechecks(variants={"plain": dict()}, bands="0.5,0.05,0,0.2")
    assert "only ['0.5', '0.05'] Hz are reported" in text and "SETUP FAILED" not in text
    b, rep, text = _d1_rechecks(variants={"plain": dict()}, bands="0.5,x")
    assert "--recheck-bands is '0.5,x': not a list of numbers" in text


@pytest.mark.parametrize("case", ["no_bands", "eq_form", "no_trade", "two_trades", "overrides", "submin"])
def test_recheck_run_json_commands(case):
    kw = {}
    if case == "no_bands":  # the labeller's default 0.5,0.05,0,0.2 holds both bands
        kw["argv_edit"] = lambda a: [x for i, x in enumerate(a) if x != "--recheck-bands"
                                     and a[i - 1] != "--recheck-bands"]
    elif case == "eq_form":
        kw["argv_edit"] = lambda a: ["labeller.py", "--recheck", *a[2:a.index("--recheck-bands")],
                                     "--recheck-bands=0.5,0.05", "--trade-to=none",
                                     f"--out={a[a.index('--out') + 1]}", f"--label={RECHECK_LABEL}"]
    elif case == "no_trade":
        kw["argv_edit"] = lambda a: [x for i, x in enumerate(a) if x != "--trade-to" and a[i - 1] != "--trade-to"]
    elif case == "two_trades":
        kw["argv_edit"] = lambda a: a + ["--trade-to", "band:0.05"]
    elif case == "overrides":
        kw["overrides_of"] = {"cited_wide": {"open_rows": "cited_wide", "iso_bars": "both"}}
    elif case == "submin":
        kw["submin_of"] = {"cited_narrow": "6" * 64}
    b, rep, text = _d1_rechecks(variants={"plain": dict()}, **kw)
    if case == "submin":
        assert "(cited_narrow): 1 lines; SETUP FAILED: run.json submin_sha256 is 666666666666" in text
    elif case == "no_bands":
        assert "SETUP FAILED" not in text and "(the labeller's default): only ['0.5', '0.05'] Hz" in text
    elif case == "eq_form":
        assert "SETUP FAILED" not in text
    elif case == "no_trade":
        assert "--trade-to is [], not ['none']" in text
    elif case == "two_trades":
        assert "--trade-to is ['none', 'band:0.05'], not ['none']" in text
    elif case == "overrides":
        assert "(cited_wide): 1 lines; SETUP FAILED: run.json overrides are" in text


def test_recheck_lines_outside_item7_are_listed():
    b, rep, text = _d1_rechecks(variants={"plain": dict(), "extra": dict(not_in_item7=True)})
    assert "Recheck lines of no certificate in item 7's list: dev-20261008-review/extra.json" in text
    assert len(rep["rechecks"]["d1"]) == 1


def test_cli_writes_only_the_json_out_and_the_text_out(capsys):
    _cli_run(capsys)


def _cli_run(capsys):
    rec = make_cited("d1")
    add_world(rec, HI)
    folder, vpath = write_run("d1", rec)
    d = newdir("cli")
    out, txt = os.path.join(d, "report.json"), os.path.join(d, "report.txt")
    argv = ["--note", NOTE, "--boxes", BOXES, "--cited-file", CITED_FILE,
            "--documented-file", os.path.join(PKG, "labeller_documented.json"),
            "--families-file", os.path.join(PKG, "labeller_families.json"), "--submin-file", SUBMIN_FILE,
            "--item7", ITEM7, "--run", f"d1={folder}", "--verify", f"d1={vpath}", "--json-out", out, "--out", txt]
    for e in expect():
        argv += ["--expect", e]
    for e in labels():
        argv += ["--expect-label", e]
    for k, v in all_frozen().items():
        argv += ["--frozen", f"{k}={v}"]
    before = sorted(os.listdir(folder))
    assert rc.main(argv) == 0
    rep = json.load(open(out, encoding="utf-8"))
    assert rep["draws"]["d1"]["runs"][0]["labels"]["ln3"]["status"] == "interior (cited)"
    assert rep["draws"]["d1"]["runs"][0]["setup"]["hard"] == []
    assert sorted(os.listdir(folder)) == before
    with open(txt, "rb") as fh:
        raw = fh.read()
    assert b"\r\n" not in raw and "design §4.4".encode("utf-8") in raw
    assert raw.decode("utf-8") == capsys.readouterr().out
    return argv, raw


def test_cli_stdout_has_lf_line_ends_like_the_out_file(monkeypatch, capsys):
    # a stdout that would turn each line end into CRLF on Windows (newline=None) and that is not UTF-8
    argv, raw = _cli_run(capsys)
    buf = io.BytesIO()
    w = io.TextIOWrapper(buf, encoding="cp1252", newline="\r\n")
    monkeypatch.setattr(sys, "stdout", w)
    assert rc.main(argv) == 0
    w.flush()
    got = buf.getvalue()
    assert b"\r\n" not in got and got.decode("utf-8") == raw.decode("utf-8")


# ------------------------------------------------------------------------------- the second check's findings
def test_rests_on_needs_the_kl_within_every_backed_margin():
    # beta alone fails cited_narrow at both bands, but the KL leaves a margin the certificate backs: rows 9 and 10 are
    # behind it too, so it does not rest on values outside the published range (item 8)
    fail = (False, ["magnitudes_in_ticket_range"])
    beta = dict(world=LEAK_WORLD, backs=["power_0.10"], narrow={"0.5": fail, "0.05": fail})
    b, rep, text = _d1_rechecks(variants={"betakl": dict(beta, kl_n=0.5, kl_w=0.5),
                                          "betanokl": dict(beta, kl_n=None, kl_w=None),
                                          "betaok": dict(beta)})
    by = {os.path.basename(r["cert"]).replace(".json", ""): r for r in rep["rechecks"]["d1"]}
    t = by["betakl"]["text"]
    for band in ("0.5", "0.05"):
        ln = next(x for x in t if x.startswith(f"under cited_narrow at {band} Hz"))
        assert "rests on" not in ln and "row 8 beta = 2.6" in ln
        assert ln.endswith("not resting on values outside the published range as a whole: its KL leaves "
                           "['power_0.10'] (rows 9 and 10)"), ln
    assert any(x.startswith("under cited_narrow, its KL leaves ['power_0.10']") for x in t)
    # a KL that is not recorded may or may not leave the backed margin: the verdict is not decided, never a negative
    t = by["betanokl"]["text"]
    ln = next(x for x in t if x.startswith("under cited_narrow at 0.5 Hz"))
    assert ln.endswith("; whether it rests on values outside the published range as a whole is not decided: its KL "
                       "under cited_narrow is not recorded"), ln
    assert "not resting" not in "\n".join(t) and "rests on values outside the published range:" not in "\n".join(t)
    assert "under cited_narrow, its KL: not recorded, against the margins it backs (not decided)" in t
    ln = next(x for x in by["betaok"]["text"] if x.startswith("under cited_narrow at 0.5 Hz"))
    assert "rests on values outside the published range: row 8 beta = 2.6" in ln
    # a certificate that backs no margin: its KL cannot leave one, recorded or not
    none = dict(backs=[], backs_labels=[], backs_readings={})
    b, rep, text = _d1_rechecks(variants={"nobacks": dict(beta, **none, kl_n=None, kl_w=None),
                                          "plainnobacks": dict(none)})
    by = {os.path.basename(r["cert"]).replace(".json", ""): r for r in rep["rechecks"]["d1"]}
    t = by["nobacks"]["text"]
    assert "under cited_narrow, its KL: it backs no margin (its KL is not recorded)" in t
    assert "within every margin it backs" not in "\n".join(t)
    assert any(x.startswith("under cited_narrow at 0.5 Hz") and "rests on values outside the published range: row 8 "
               "beta = 2.6" in x for x in t)
    assert "under cited_narrow: a member at both bands and it backs no margin" in by["plainnobacks"]["text"]


def test_defect5_rescue_is_not_computed_not_a_non_claim():
    rec = make_cited("d3h1")
    _import_cert(rec, "s1+T")  # the first V_full candidate starts from another world: defect 5 at every margin
    text, rep = run_report("d3h1", rec)
    b = block(text, "D3-H1")
    for m in rc.MARGINS:
        assert R(rep, "d3h1")["leak"]["margins"][m]["status"] == "defect 5"
        ln = line_of(b, f"{m}: ", after="7 absence claims")
        assert "the label is interior under cited_wide (not an absence claim" in ln
        assert "the rescue: not computed (defect 5)" in ln
        assert [k for k, _ in R(rep, "d3h1")["absence"]["margins"][m]] == ["none", "defect 5"]
    assert "no absence claim decided on this run (not computed (defect 5) at: power_0.10, ln3, ln10)" in b
    assert "no absence claim on this run" not in b
    # a record class that is not rescued_by_leak but not computed (defect 5) may hide a rescue too
    S = rec["settings"]["documented"]
    S["class"]["ln10"] = "non_identifiable"
    S["leak"]["V_full"]["survivors"] = [dict(hyp="throttled_valve", kind="robust", wanted_kind="robust", kl=0.01,
                                             source="witness polished")]
    text, rep = run_report("d3h1", rec)
    assert R(rep, "d3h1")["leak"]["margins"]["ln10"]["status"] == "defect 5"
    assert ("defect 5", "whether the class after the leak step is rescued_by_leak: not computed (defect 5)") in \
        [tuple(x) for x in R(rep, "d3h1")["absence"]["margins"]["ln10"]]


def test_an_interior_label_is_not_an_absence_claim_whatever_its_cited_narrow_test():
    # item 8: an absence claim is a label the run does not label interior under cited_wide
    rec = make_cited("k13064")
    S = rec["settings"]["documented"]
    for k in HI:
        S["labels"][k] = "interior"
    add_world(rec, HI, kl_cited_narrow="inf", kl_error="RuntimeError: boom")
    text, rep = run_report("k13064", rec)
    b = block(text, "k13064")
    for m in rc.MARGINS:
        assert R(rep, "k13064")["labels"][m]["status"] == "not decided"
        assert f"{m}: the label is interior under cited_wide (not an absence claim; whether a world behind it passes " \
               "the cited_narrow test is not decided, and bears on second answers only)" in b
    assert "no absence claim on this run" in b and "no absence claim decided" not in b
    # a label the record cannot read stays not decided
    S["readings"]["primary"]["cls"]["ln3"] = "void"
    b = block(run_report("k13064", rec)[0], "k13064")
    assert "ln3: the label: not decided (not computed (primary's class is void" in b
    assert "no absence claim decided on this run (not decided at: ln3)" in b


def test_recheck_reference_band_must_be_0_5():
    b, rep, text = _d1_rechecks(variants={"plain": dict()}, bands="0.05,0.5")
    assert "SETUP FAILED: --recheck-bands is '0.05,0.5': the reference band is 0.05 Hz, not 0.5 Hz as at step 0" in text
    assert "cited_narrow: not computed (the recheck folder's setup check failed" in b


def test_no_cited_narrow_line_gives_no_causes_and_inconsistent_options_are_flagged():
    b, rep, text = _d1_rechecks(variants={
        "nonarrow": dict(skip="cited_narrow"),
        "odd": dict(narrow={"0.5": (True, []), "0.05": (True, [])},
                    wide={"0.5": (False, ["magnitudes_in_ticket_range"]), "0.05": (True, [])})})
    by = {os.path.basename(r["cert"]).replace(".json", ""): r for r in rep["rechecks"]["d1"]}
    assert by["nonarrow"]["status"] == "partial" and by["nonarrow"]["narrow_causes"] is None
    assert "cited_narrow: not computed (no recheck line)" in by["nonarrow"]["text"]
    assert any("a member under cited_narrow but not under cited_wide at 0.5 Hz" in f for f in by["odd"]["flags"])
    assert not any("at 0.05 Hz" in f and "not under cited_wide" in f for f in by["odd"]["flags"])


@pytest.mark.parametrize("name", ["code_sha256", "families_sha256", "documented_sha256"])
def test_recheck_run_json_hashes(name):
    b, rep, text = _d1_rechecks(variants={"plain": dict()}, runjson_over={name: "5" * 64})
    assert f"(cited_narrow): 1 lines; SETUP FAILED: run.json {name} is 555555555555" in text
    assert "cited_wide: a member at 0.5 Hz" in "\n".join(rep["rechecks"]["d1"][0]["text"])


def test_recheck_lines_that_are_not_item7s_file():
    b, rep, text = _d1_rechecks(variants={"plain": dict(item7_sha="ab" * 32)})
    e = rep["rechecks"]["d1"][0]
    assert e["status"] == "not computed" and e["narrow_causes"] is None
    for o in rc.CITED_OPTIONS:
        assert f"{o}: not computed (the certificate rechecked is not the file item 7 lists: sha256 " in \
            "\n".join(e["text"])
    assert "rests on" not in "\n".join(e["text"])
    assert e["frozen"].startswith("not given (no --frozen-step0 folder; step 0 rechecked every certificate of "
                                  "dev-20261008-review)")


def test_recheck_labels_and_out():
    folders, ip, root, s0 = _recheck_fixture(variants={"plain": dict(line_label="another")})
    rec = make_cited("d1", root=root)
    add_world(rec, HI)
    folder, vpath = write_run("d1", rec, root=root)
    nar = os.path.basename(folders["cited_narrow"][0])
    a = args(runs={"d1": folder}, verify={"d1": [vpath]}, frozen=all_frozen(), recheck=folders, item7=ip,
             exp=expect(item7=sha(ip)), exp_labels=recheck_labels(folders, **{nar: None}, stray="x"))
    text, rep = rc.report(a)
    assert f"(cited_narrow): 1 lines; SETUP FAILED: no expected label (--expect-label {nar}=" in text
    assert "note: an expected label is given for 'stray', which names no draw, no run folder and no recheck folder " \
           "given" in text
    text, rep = rc.report(args(runs={"d1": folder}, verify={"d1": [vpath]}, frozen=all_frozen(), recheck=folders,
                               item7=ip, exp=expect(item7=sha(ip)), exp_labels=recheck_labels(folders)))
    assert "(cited_narrow): 1 lines; SETUP FAILED: line 1: label 'another', not the expected one" in text
    assert "(cited_wide): 1 lines; setup ok" in text

    def move(a):
        return [("D:/elsewhere" if a[i - 1] == "--out" else x) for i, x in enumerate(a)]
    b, rep, text = _d1_rechecks(variants={"plain": dict()}, argv_edit=move)
    assert "SETUP FAILED: the command's --out is ['D:/elsewhere'], not the folder given" in text


def test_step0_folders_checked_and_frozen_lines_never_false():
    # the real step-0 folders of stage DA: both pass, with 28 and 113 lines (141 certificates)
    inp = rc.Inputs(args())
    s0, facts = rc.load_step0([os.path.join(RUNS, "doconly-20261015-DA-step0-0bc"),
                               os.path.join(RUNS, "doconly-20261015-DA-step0-head")], inp)
    assert [f["problems"] for f in facts] == [[], []] and [f["n"] for f in facts] == [28, 113]
    t, flags, line = rc.step0_text(D1_CERT, ITEM7_DATA["draws"]["D1"]["recheck"][0]["sha256"], s0, facts, inp)
    assert t.startswith("step 0 (A(a)): a member at 0.5 Hz") and line is not None and flags == []
    # a certificate written after step 0 (stage DD's), and one step 0 rechecked when no folder is given
    t, _, _ = rc.step0_text("doconly-20261016-DD-D3/certs/x/y.json", None, s0, facts, inp)
    assert t.startswith("not rechecked at step 0 (written in doconly-20261016-DD-D3, after step 0")
    t, _, _ = rc.step0_text(D1_CERT, None, {}, [], inp)
    assert t.startswith("not given (no --frozen-step0 folder")
    # a step-0 folder of another package gives no line
    b, rep, text = _d1_rechecks(variants={"plain": dict()}, step0_lines={"plain": {"0.5": True, "0.05": True}},
                                step0_code="9" * 64)
    assert "FAILED ITS CHECK (its lines are not used): run.json code_sha256 999999999999... is not stage DA's " \
           "package 16d354a4f326" in text
    assert rep["rechecks"]["d1"][0]["frozen"].startswith("not given (a step-0 folder failed its check")
    # a good folder without the certificate's line, and a certificate of a later stage
    b, rep, text = _d1_rechecks(variants={"plain": dict(), "late": dict(folder="doconly-20261015-DB")},
                                step0_lines={})
    by = {os.path.basename(r["cert"]).replace(".json", ""): r for r in rep["rechecks"]["d1"]}
    assert by["plain"]["frozen"].startswith("no step-0 line in the step-0 folders given")
    assert by["late"]["frozen"].startswith("not rechecked at step 0 (written in doconly-20261015-DB, after step 0; "
                                           "a certificate of narrow")


def test_frozen_step0_line_printed_when_nothing_is_rechecked_and_names_keep_their_case():
    text, rep = rc.report(args(frozen=all_frozen(), step0=[os.path.join(RUNS, "doconly-20261015-DA-step0-0bc"),
                                                            os.path.join(RUNS, "doconly-20261015-DA-step0-head")]))
    b = block(text, "D1")
    assert "dev-20261008-review/narrow-best-disjoint-H16-s1.json:" in b
    e = next(r for r in rep["rechecks"]["d1"] if r["cert"].endswith("narrow-best-disjoint-h16-s1.json"))
    assert e["status"] == "not computed" and e["frozen"].startswith("step 0 (A(a)): a member at 0.5 Hz")
    assert "[frozen: step 0 (A(a)): a member at 0.5 Hz" in b
    assert sum(1 for d in rep["rechecks"].values() for r in d if r["frozen"].startswith("step 0 (A(a))")) == 44


def test_frozen_reading_named_for_the_widest_draws():
    text, _ = rc.report(args(frozen=all_frozen()))
    k1 = block(text, "k10022 clean")
    assert "== k10022 clean (head/pilot/k10022/clean): stage DC's command with open_rows=cited_wide in place of " \
           "open_rows=widest" in k1
    assert "frozen reading: stage DC under open_rows=widest (A(c), the widest boxes)" in k1
    # lines 3 to 7 beside were read under widest; section 8's frozen lines are step 0's A(a) rechecks
    assert "So each frozen line of lines 3 to 7 beside a cited one was read under other boxes for those rows" in k1
    assert "Section 8's frozen lines are step 0's A(a) rechecks, under the same boxes as cited_wide (the beta boxes " \
           "are equal)" in k1
    assert f"documented reading \"the widest boxes\"; result \"{rc.FROZEN_SUMMARY['k10022']}\"" in k1
    d1 = block(text, "D1")
    assert "stage DB's command with open_rows=cited_wide added" in d1 and "frozen reading: stage DC" not in d1


def test_defects_1_and_2_are_reported():
    rec = make_cited("k10022")
    text, rep = run_report("k10022", rec)
    b = block(text, "k10022 clean")
    ln = line_of(b, "defect 1 (imports that never entered the rows)")
    assert "3 of the 9 imports recorded as imported have no hypothesis row: 3 are stage-0 sensor-fault fits, the " \
           "kind defect 1 drops (I4297f42bS042 KL 4825" in ln
    assert "defect 1 may have acted: whether they entered the rows cannot be told from the record" in ln
    assert "[frozen: 3 of the 9 imports" in ln
    # D1's two imports with no row are stage-0 throttled_valve fits: not the kind defect 1 drops
    ln = line_of(block(text, "D1"), "defect 1 (")
    assert "[frozen: 2 of the 10 imports recorded as imported have no hypothesis row: 2 are not stage-0 sensor-fault " \
           "fits, so defect 1 cannot drop them" in ln and "defect 1 did not act (whether they entered" in ln
    ln = line_of(block(text, "D3"), "defect 1 (")
    assert "[frozen: 1 of the 2 imports recorded as imported has no hypothesis row: 1 is not a stage-0 sensor-fault " \
           "fit, so defect 1 cannot drop it" in ln and "defect 1 did not act (whether it entered" in ln
    # k10022 clean's two twin blocks: the candidate H09 (s1) sat at 8.000011, not at pipe_scaling's c+ interval
    ln = line_of(b, "defect 2 (")
    assert "defect 2 (a threshold world refitted when the candidate was already in place): did not act: at each of " \
           "the 2 twin blocks, the candidate's fault in S was not at c+ or c-, so the refit was needed   [frozen: " \
           "did not act: at each of the 2 twin blocks" in ln
    src, quotes = rc.FROZEN_DEFECTS12["k10022"]
    assert f"frozen checklist ({src}): \"{quotes[0]}\"" in b
    # D3 and D3-H1 quote DD results §4 on both defects
    for name in ("D3", "D3-H1"):
        bb = block(text, name)
        for q in rc.FROZEN_DEFECTS12["d3"][1]:
            assert f"frozen checklist ({rc.FROZEN_DEFECTS12_DD}): \"{q}\"" in bb
    S = rec["settings"]["documented"]
    S["documented"]["imports"] = [e for e in S["documented"]["imports"] if not e["hid"].endswith("S042")]
    ln = line_of(block(run_report("k10022", rec)[0], "k10022 clean"), "defect 1 (")
    assert "each of the 6 imports recorded as imported has a hypothesis row (defect 1 did not act)" in ln
    S["documented"]["imports"] = []
    ln = line_of(block(run_report("k10022", rec)[0], "k10022 clean"), "defect 1 (")
    assert "no import is recorded as imported (defect 1 cannot act)" in ln


def test_an_unreadable_certificate_may_back_the_label():
    rec = make_cited("d1")
    add_world(rec, HI)
    folder, vpath = write_run("d1", rec, certs=[make_cert("d1", "a.json", backs_labels=HI)])
    with open(os.path.join(folder, "certs", "draw", "a.json"), "w", encoding="utf-8") as fh:
        fh.write("{ not json")
    text, rep = rc.report(args(runs={"d1": folder}, verify={"d1": [vpath]}, frozen=all_frozen()))
    b = block(text, "D1")
    assert "a written certificate, cited-d1/a.json, cannot be read, so whether it backs the label is not known" in b
    assert R(rep, "d1")["claim"]["line1"] == "unknown" and R(rep, "d1")["claim"]["line2"] == "unknown"
    # no certificate backs an interior label: flagged, as stage DB did
    rec = make_cited("d1")
    add_world(rec, HI)
    b = block(run_report("d1", rec)[0], "D1")
    assert "flag: no certificate written by the run backs the label" in b and "in (world 0)" in b


def test_vfull_constrained_search_error_is_a_bound_of_the_rescue():
    rec = make_cited("d3h1")
    _d3h1_resolved(rec)
    rec["settings"]["documented"]["leak"]["V_full"]["checks"].append(dict(hyp="worn_pump@TP1:sub",
                                                                          error="LinAlgError: x"))
    b = block(run_report("d3h1", rec)[0], "D3-H1")
    assert "flag: V_full's constrained search for worn_pump@TP1:sub failed (LinAlgError: x); only its polished " \
           "witness was tested" in b
    assert "never tested" not in b
    assert "- for a rescue, V_full's constrained search that failed, so that only the polished witness was tested: " \
           "worn_pump@TP1:sub" in b


def test_the_slip_bound_says_whether_stage_2_was_reached():
    rec = make_cited("d3h1")
    _d3h1_resolved(rec)
    b = block(run_report("d3h1", rec)[0], "D3-H1")
    assert "the slip leaves of drive-fed motors, and of more than one running direct-on-line motor, are freed in " \
           "stage 2 only: the run never freed those: the search stopped (interior_witness_below_strictest_margin) " \
           "before stage 2" in b
    # D3-H1's certificates and imports are all stage-0 fits: no space with the speed parameter
    assert "whether a lone running direct-on-line motor's k_s was free in stage 1, through its one speed parameter " \
           "(f_speed, Default 29), cannot be told from the record" in b
    rec = make_cited("k10022")
    b = block(run_report("k10022", rec)[0], "k10022 clean")
    assert "whether stage 2 ran cannot be told from the record (the search stopped: 'stages_done'" in b
    rec["settings"]["documented"]["hypotheses"][0]["stage"] = 2
    b = block(run_report("k10022", rec)[0], "k10022 clean")
    assert "stage 2 ran (1 rows or certificates at stage 2)" in b


def _frozen_certs(key):
    """The frozen run's own certificates of a draw, as write_run takes them."""
    d = os.path.join(RUNS, FROZEN[key], "certs")
    out = []
    for sub in sorted(os.listdir(d)):
        for fn in sorted(os.listdir(os.path.join(d, sub))):
            with open(os.path.join(d, sub, fn), encoding="utf-8") as fh:
                c = json.load(fh)
            c["_name"] = fn
            out.append(c)
    return out


@pytest.mark.parametrize("key", ["k10022", "k13064"])
def test_a_lone_dol_motor_frees_its_slip_in_stage_1(key):
    # on a lone running direct-on-line motor, stage 1 fits one speed parameter (f_speed) that moves k_s beyond the
    # band (labeller Space, split_speed; Default 29): a stop before stage 2 does not leave that k_s held at 1
    rec = make_cited(key)
    rec["settings"]["documented"]["budget"]["stopped"] = "budget"
    certs = _frozen_certs(key)
    n_fs = sum(1 for c in certs if "f_speed" in (c.get("search") or {}).get("space", []))
    assert n_fs >= 5
    b = block(run_report(key, rec, certs)[0], rc.DRAW_BY_KEY[key]["name"])
    ln = line_of(b, "- the slip")
    assert "a lone running direct-on-line motor's k_s was free in stage 1, through the motor's one speed parameter " \
           f"(f_speed), which moves k_s beyond the band (Default 29; f_speed is in {n_fs} of the" in ln, ln
    assert "the slip leaves of drive-fed motors, and of more than one running direct-on-line motor, are freed in " \
           "stage 2 only: the run never freed those: the search stopped (budget) before stage 2" in ln
    assert "the run never freed the slip leaves" not in b
    # the same draw's imports that hold the speed parameter prove it too, when the run writes no certificate
    rec = make_cited(key)
    p = os.path.join(RUNS, FROZEN[key], "certs", os.listdir(os.path.join(RUNS, FROZEN[key], "certs"))[0])
    fs = next(os.path.join(p, f) for f in sorted(os.listdir(p))
              if "f_speed" in (json.load(open(os.path.join(p, f), encoding="utf-8")).get("search") or {}).get(
                  "space", []))
    rec["settings"]["documented"]["documented"]["imports"].append(dict(file=rc.pkey(fs), sha256=sha(fs),
                                                                       status="imported"))
    b = block(run_report(key, rec)[0], rc.DRAW_BY_KEY[key]["name"])
    assert "a lone running direct-on-line motor's k_s was free in stage 1" in line_of(b, "- the slip")


# -------------------------------------------------------------------------------- the third check's findings
D2 = "defect 2 (a threshold world refitted when the candidate was already in place): "


def test_defect_2_is_read_per_twin_block():
    # frozen k13064: the record shows defect 2 acting at four twin blocks, two refits (DC results §4: "twice")
    text, rep = run_report("k13064", make_cited("k13064"))
    ln = line_of(block(text, "k13064"), "defect 2 (")
    assert ln.startswith(D2 + "acted at 4 of the 4 twin blocks (2 refits, each made though the candidate's fault in S "
                         "already sat at c+ or c-): I827dce9eB01T imp827dce9e2360 -> imp827dce9e2360+T "
                         "(primary/wrong_impeller_or_trim/hi: wrong_impeller_or_trim = 3.999983502, inside its c- "
                         "interval 3.9999835 to 3.999985); I41488d01B01bufloT imp41488d017510+T -> "
                         "imp41488d017510+T+T (unforced/wrong_impeller_or_trim/hi, main/wrong_impeller_or_trim/hi, "
                         "parsimony_pairs/wrong_impeller_or_trim/hi:"), ln
    assert ln.count("acted at 4 of the 4 twin blocks") == 2  # the cited line, and the frozen line beside it
    assert R(rep, "k13064")["defects12"]["defect2"].startswith("acted at 4 of the 4")
    # frozen D3-H1: the candidate B01 (s0) sat at 15.2, far from throttled_valve's c- interval: each refit was needed
    ln = line_of(block(run_report("d3h1", make_cited("d3h1"))[0], "D3-H1"), "defect 2 (")
    assert ln.startswith(D2 + "did not act: at each of the 4 twin blocks, the candidate's fault in S was not at c+ or "
                         "c-, so the refit was needed") and "acted at" not in ln
    # a candidate whose row the record does not keep, and a fill twin (T is the candidate itself: no refit)
    rec = make_cited("k13064")
    S = rec["settings"]["documented"]
    S["hypotheses"] = [h for h in S["hypotheses"] if (h["hid"], h["start"]) != ("I827dce9eB01T", "imp827dce9e2360")]
    tw = S["threshold"]["readings"]["unforced"]["families"]["wrong_impeller_or_trim"]["twin"]["hi"]
    tw["T"] = dict(tw["candidate"])
    ln = line_of(block(run_report("k13064", rec)[0], "k13064"), "defect 2 (")
    assert ln.startswith(D2 + "acted at 2 of the 4 twin blocks (1 refit, each made"), ln
    assert "no refit at 1 (a fill twin: T is the candidate itself): unforced/wrong_impeller_or_trim/hi" in ln
    assert "cannot be told at 1 (primary/wrong_impeller_or_trim/hi: the candidate's row I827dce9eB01T " \
           "(imp827dce9e2360) is not among the record's rows; the record keeps at most 40 hypothesis rows" in ln
    # a sensor fault's interval is in units of its tag's accuracy, which the record does not give
    tw["S"] = ["pressure_sensor_fault"]
    tw["candidate"] = dict(tw["candidate"], hid="Hsens", start="s9", sides=[["pressure_sensor_fault", "sub"]])
    tw["T"] = dict(tw["candidate"], start="s9+T")
    S["hypotheses"].append(dict(hid="Hsens", start="s9", theta=dict(faults=[["pressure_sensor_fault", "PT-1", 1.0,
                                                                               None]])))
    ln = line_of(block(run_report("k13064", rec)[0], "k13064"), "defect 2 (")
    assert "pressure_sensor_fault's pinned interval cannot be computed from the submin file" in ln
    # no twin block: defect 2 cannot act
    S["threshold"]["readings"] = {}
    assert D2 + "no twin block is recorded (defect 2 cannot act)" in block(run_report("k13064", rec)[0], "k13064")


def test_an_infinite_kl_on_one_side_is_flagged():
    rec = make_cited("d1")
    add_world(rec, HI, kl="inf", kl_cited_narrow=0.0041)
    b = block(run_report("d1", rec)[0], "D1")
    assert "its KL under cited_narrow (0.0041) differs from its KL in the run (inf)" in b
    rec = make_cited("d1")
    add_world(rec, HI, kl_cited_narrow="inf")
    b = block(run_report("d1", rec)[0], "D1")
    assert "its KL under cited_narrow (inf) differs from its KL in the run (0.0041)" in b
    assert "a member, but its KL under cited_narrow is infinite, against its KL in the run 0.0041 (the record is not " \
           "consistent)" in b
    assert "power_0.10: interior under cited_wide; whether a world behind it passes the cited_narrow test cannot be " \
           "decided" in b
    # a KL that raised an error was not computed, so it is not compared
    rec = make_cited("d1")
    add_world(rec, HI, kl_cited_narrow="inf", kl_error="RuntimeError: boom")
    assert "differs from its KL in the run" not in block(run_report("d1", rec)[0], "D1")


def test_no_vfull_block_leaves_the_rescue_not_decided():
    rec = make_cited("d3h1")
    _d3h1_resolved(rec)
    del rec["settings"]["documented"]["leak"]["V_full"]
    text, rep = run_report("d3h1", rec)
    b = block(text, "D3-H1")
    for m in rc.MARGINS:
        assert R(rep, "d3h1")["leak"]["margins"][m]["status"] == "not computed"
        assert f"{m}: before the leak step non_identifiable; after it: not computed (no V_full block is recorded; " \
               "the record's class is rescued_by_leak)" in b
        ln = line_of(b, f"{m}: ", after="7 absence claims")
        assert "whether the class after the leak step is rescued_by_leak: not decided (not computed (no V_full " \
               "block is recorded" in ln
    assert "no absence claim decided on this run (not decided at: power_0.10, ln3, ln10)" in b
    assert "no absence claim on this run" not in b


def test_step0_lines_that_give_no_reading_and_step0_folders_of_another_reading():
    inp = rc.Inputs(args())
    key = rc.pkey(os.path.join(inp.runs_root, D1_CERT))
    base = dict(own_verify=dict(ok=True), sha256="ab" * 32, kl_documented=1e-6,
                membership={"0.5": dict(member=True), "0.05": dict(member=False)})

    def text(line, want="ab" * 32):
        return rc.step0_text(D1_CERT, want, {key: line}, [dict(problems=[])], inp)
    t, flags, line = text(base)
    assert t == "step 0 (A(a)): a member at 0.5 Hz, not a member at 0.05 Hz; KL 1e-06" and line is not None
    t, _, line = text(dict(base, own_verify=dict(ok=False, error="AssertionError: x")))
    assert t == "step 0: not rechecked (its own verification failed: AssertionError: x)" and line is None
    t, _, line = text(dict(cert="x", error="RuntimeError: y"))
    assert t == "step 0: not rechecked (its recheck failed: RuntimeError: y)" and line is None
    t, flags, line = text(base, want="cd" * 32)
    assert t.startswith("step 0 rechecked another version of the file (sha256 abababababab..., item 7 cdcdcdcdcdcd") \
        and t.endswith("no step-0 reading of this certificate") and line is None and flags
    # a step-0 line with no sha256 cannot be shown to have read item 7's file, so it gives no reading either
    no_sha = {k: v for k, v in base.items() if k != "sha256"}
    t, flags, line = text(no_sha)
    assert t.startswith("step 0 rechecked another version of the file (sha256 None..., item 7 abababababab") \
        and line is None and flags
    t, _, _ = text(dict(base, membership={"0.5": dict(member=True)}, kl_documented=None))
    assert t == "step 0 (A(a)): a member at 0.5 Hz, membership at 0.05 Hz not recorded; KL not recorded"
    # a step-0 folder under another reading, or with another reference band, gives no line
    for over, bands, why in (({"open_rows": "exact"}, None, "overrides are {'open_rows': 'exact'}, not none (A(a))"),
                             (None, "0.05,0.5", "--recheck-bands is '0.05,0.5': not 0.5 Hz first with 0.05 Hz"),
                             (None, "0.5,0", "--recheck-bands is '0.5,0': not 0.5 Hz first with 0.05 Hz")):
        d = newdir("step0x")
        argv = ["labeller.py", "--recheck", "x"] + (["--recheck-bands", bands] if bands else [])
        dump(os.path.join(d, "run.json"), dict(argv=argv, code_sha256=DA_CODE, overrides=over,
                                               documented_sha256=ITEM7_DATA["da"]["documented_sha256"]))
        dump(os.path.join(d, "recheck.jsonl"), [dict(base, cert="x")], lines=True)
        idx, facts = rc.load_step0([d], inp)
        assert any(why in p for p in facts[0]["problems"]) and idx == {}, (over, bands, facts)


def test_a_runs_label_is_keyed_by_its_folder_first():
    rec = make_cited("d1")
    add_world(rec, HI)
    folder, vpath = write_run("d1", rec)  # the folder is named cited-d1
    # a rerun's label, given by its folder's name, wins over its draw's
    a = args(runs={"d1": folder}, verify={"d1": [vpath]}, frozen=all_frozen(),
             exp_labels=labels(d1="another label", **{"cited-d1": FIXTURE_LABEL}))
    text, _ = rc.report(a)
    assert "1 setup: ok" in block(text, "D1") and "'cited-d1', which names no draw" not in text
    a = args(runs={"d1": folder}, verify={"d1": [vpath]}, frozen=all_frozen(),
             exp_labels=labels(**{"cited-d1": "another label"}))
    b = block(rc.report(a)[0], "D1")
    assert "the record's label is 'cited reading (fixture)', not the expected 'another label'" in b


def test_a_recheck_that_did_not_start_or_finish_is_a_failed_run():
    folders, ip, root, s0 = _recheck_fixture(variants={"plain": dict()})
    gone = os.path.join(newdir("gone"), "cited-recheck-narrow-0bc")
    empty = newdir("empty")
    os.remove(os.path.join(folders["cited_wide"][0], "recheck.jsonl"))
    rec = make_cited("d1", root=root)
    add_world(rec, HI)
    folder, vpath = write_run("d1", rec, root=root)
    text, rep = rc.report(args(runs={"d1": folder}, verify={"d1": [vpath]}, frozen=all_frozen(),
                               recheck={"cited_narrow": [gone, empty], "cited_wide": folders["cited_wide"]},
                               item7=ip, exp=expect(item7=sha(ip)), exp_labels=recheck_labels(folders)))
    assert f"recheck folder {gone} (cited_narrow): 0 lines; THE RECHECK FAILED (reported as a failed run, item 7): " \
           "the recheck folder does not exist: the recheck did not start" in text
    assert f"recheck folder {empty} (cited_narrow): 0 lines; THE RECHECK FAILED (reported as a failed run, item 7): " \
           "the recheck did not start (no run.json and no recheck.jsonl)" in text
    assert "(cited_wide): 0 lines; THE RECHECK FAILED (reported as a failed run, item 7): the recheck did not finish " \
           "(run.json, but no recheck.jsonl)" in text
    assert "SETUP FAILED" not in text
    t = "\n".join(rep["rechecks"]["d1"][0]["text"])
    assert "cited_narrow: not computed (no recheck line)" in t and "cited_wide: not computed (no recheck line)" in t


def test_a_recheck_cut_off_part_way_is_a_failed_run():
    # the narrow folder's command names two certificates, but only one has a line (the recheck was cut off)
    b, rep, text = _d1_rechecks(variants={"plain": dict(), "cutn": dict(cut="cited_narrow")})
    assert "(cited_narrow): 1 lines; THE RECHECK FAILED (reported as a failed run, item 7): the recheck did not " \
           "finish (1 of 2 certificates its command names have a line)" in text
    assert "(cited_wide): 2 lines; setup ok" in text
    by = {os.path.basename(r["cert"]).replace(".json", ""): r for r in rep["rechecks"]["d1"]}
    t = "\n".join(by["cutn"]["text"])
    assert "cited_narrow: not computed (no recheck line)" in t
    # the line the cut-off folder did write is still reported
    assert "cited_narrow: not computed" not in "\n".join(by["plain"]["text"])
    # a folder whose every named certificate has a line is not a failed run
    b, rep, text = _d1_rechecks(variants={"plain": dict(), "other": dict()})
    assert "THE RECHECK FAILED" not in text and text.count("2 lines; setup ok") == 2


def test_an_empty_run_folder_is_a_run_that_did_not_start():
    empty = newdir("cited-D1")
    text, rep = rc.report(args(runs={"d1": empty}, frozen=all_frozen()))
    b = block(text, "D1")
    assert "1 setup: RUN FAILED (reported as a failed run, item 7): the run did not start (its folder is empty)" in b
    assert R(rep, "d1")["setup"]["fail_kind"] == "run failed" and "setup check failed" not in b


def test_no_certificate_written_and_no_verify_file():
    rec = make_cited("k10022")
    folder, vpath = write_run("k10022", rec)
    os.remove(vpath)  # the queue runs no verify when the run wrote no certificate
    b = block(rc.report(args(runs={"k10022": folder}, verify={"k10022": [vpath]}, frozen=all_frozen()))[0],
              "k10022 clean")
    assert "2 certificates written: 0; separate --verify: no verify output (no certificate written, so the queue " \
           "runs no verify)" in b and "unreadable verify output" not in b
    # with a certificate written, a missing verify file is still a fault
    folder, vpath = write_run("k10022", rec, certs=[make_cert("k10022", "a.json")])
    os.remove(vpath)
    b = block(rc.report(args(runs={"k10022": folder}, verify={"k10022": [vpath]}, frozen=all_frozen()))[0],
              "k10022 clean")
    assert "NOT IN THE OUTPUT ['cited-k10022/a.json']; unreadable verify output" in b and "FileNotFoundError" in b


def test_certificate_names_keep_their_case():
    name = "Documented-Interior-HI-H19bufhi.json"
    rec = make_cited("d1")
    add_world(rec, HI)
    certs = [make_cert("d1", name, backs_labels=HI)]
    certs[0]["hashes"]["cited_sha256"] = "9" * 64
    b = block(run_report("d1", rec, certs, skip=(name,))[0], "D1")
    assert f"note: certificate cited-d1/{name}: cited differ from the expected" in b
    assert f"NOT IN THE OUTPUT ['cited-d1/{name}']" in b
    assert f"a certificate behind the label, cited-d1/{name}, is not in the separate --verify output" in b
    assert name.lower() not in b
