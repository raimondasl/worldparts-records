"""Tests of the cited labeller (research/cited/labeller.py): addendum 9 item 6's three tests, with the third's coverage
as addendum 14 sets it, addendum 14's two added tests on a synthetic world, and checks of the folder: the cited file's
loader, the copy's start at 1a6c72d, research/labeller.py untouched, the frozen options unchanged, the per-world list
and the record text.

Hard limits (addendum 9 items 6 and 8, addendum 14). No test runs a search, membership test, recheck, simulation or
certificate under cited_narrow or cited_wide on any of item 7's five draws or on their certificates. On those draws a
cited option only builds boxes (test_cited_boxes_equal_the_note). The synthetic world is a dev draw made in memory at
an attempt on no list, never written to disk. Real certificates are verified only under their own settings.

Tests that need D:/worldparts-data skip without it. With the data here, the note test fails, not skips, when no
research checkout or repository gives the mapping note's files (a skipped gate would read as a pass). The slow ones
(real draws and real certificates) carry the 'slow' mark: select them with -m slow, or leave them out with
-m "not slow". One process computes at a time: pytest waits for each subprocess.

    set OPENBLAS_NUM_THREADS=1, OMP_NUM_THREADS=1, MKL_NUM_THREADS=1, PYTHONDONTWRITEBYTECODE=1
    D:/worldparts-data/mutation/venv-branch/Scripts/python.exe -B -P -m pytest tests/test_cited_labeller.py -q \\
        -p no:cacheprovider --basetemp=<a scratch folder>
"""

from __future__ import annotations

import ast
import hashlib
import importlib.util
import json
import os
import subprocess
import sys
import types
from dataclasses import replace

import numpy as np
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CITED_DIR = os.path.join(ROOT, "research", "cited")
LAB = os.path.join(CITED_DIR, "labeller.py")
PROBE = os.path.join(ROOT, "tests", "cited_boxes_probe.py")
ITEM7 = os.path.join(ROOT, "tests", "data", "cited_item7_certs.json")

# the frozen package that stages DB, DC and DD ran (labeller.py at opsbench 1a6c72d), and stage DA's package
FROZEN_PKG = "D:/worldparts-data/labeller/pkg/e42b29f80a85"
FROZEN_SHA = "e42b29f80a851692c64fd88915aa03e43ad7a3fb0e98563cd810cf9c1851cc51"
DA_PKG = "D:/worldparts-data/labeller/pkg/16d354a4f326"
DA_SHA = "16d354a4f326549a15e995072fa217ac08ce355050a2bb1a3d19734dc9fd50c7"
DA_DOCUMENTED_SHA = "b46587ee4b76c86e0d2b0e8fcffd2890a1eae849151bcff4eda36af4f7c1bdf2"
# research/labeller.py on master (bd96ffa): H3b's labeller, package d014493748e7; addendum 12 leaves it untouched
RESEARCH_LAB_SHA = "d014493748e7419e8d9d841882897dfac945d182b3b981545a4ee9a1d4db7d98"
RULE_FILES = {"labeller_documented.json": "16c2f49f6ec0419ac41737c9fa1f7c773469f5016f937db8c111db5aa0896bab",
              "labeller_families.json": "5c0666fce37fc3319cf0cdc89812047fed94f8c5f4c087fb85b0238202ee0839",
              "labeller_submin.json": "1337f3465a80bce42a755108fefa6beae26ca89c45b391769dfd3efa9f7aa1f3",
              "labeller_allowlist.json": "8b000e4881318b82587d7a4a702e2a3d24d45999d7812c519d73ddf0b08663e6"}
# the approved mapping note (research repository) and its boxes
NOTE_COMMIT = "fcc6faebc3e722d8e857ada4ca987cbdef62b940"
NOTE_SHA = "702e25cda6f824752663e127e768d9ef6e2e3a557b0b5eee76b89004cb61bdd6"
NOTE_BOXES_SHA = "42c5c5d7f3ed95daa0836348f5cd38c2a6f5fe4a43918f914f70d48f3bf65840"
NOTE_BOXES_REL = "opsbench/pilots/doconly/cited-rows-2026-11-09/cited_boxes.json"
NOTE_MD_REL = "opsbench/pilots/CITED-ROWS-2026-11-09.md"
NOTE_BOXES_CANDIDATES = (os.environ.get("CITED_BOXES_JSON"),
                         "C:/Users/raimo/world-model/reports/" + NOTE_BOXES_REL,
                         "C:/Users/raimo/world-model/_work/doconly-cited-note/" + NOTE_BOXES_REL)
# research repositories whose objects hold the note's commit (git show reads them; nothing is written)
NOTE_REPOS = (os.environ.get("CITED_NOTE_REPO"), "C:/Users/raimo/world-model/reports",
              "C:/Users/raimo/world-model/_work/doconly-cited-note")
NARROW, WIDE = [0.5, 2.5], [0.5, 2.79]
READINGS = ((0.05, "print"), (0.5, "print"), (0.5, "iec"))
OPTIONS_FROZEN = (None, "exact", "widest")
CITED = ("cited_narrow", "cited_wide")
NOTE_DRAW = {"D1": "D1", "D3": "D3", "D3-H1": "D3-H1", "k10022-clean": "k10022-clean", "k13064": "k13064"}
# k13064 is a station: none of its sensor kinds has a drift box in opsim.sensors.KINDS, so it has no drift bound. The
# four trains have AT-001 (turbidity) and AIT-201 (uv), whose kinds do.
NO_DRIFT_DRAWS = {"k13064"}
# the synthetic world's draw: dev slot ops-f3-002 at an attempt on no list (item 7's draws are attempts 0, 3 and 60)
SYNTH_TASK, SYNTH_ATTEMPT = "ops-f3-002", 7
# the 2.13 list of the design: the definitions the cited copy adds, and those it changes
NEW_DEFS = {"CITED_PATH", "SCHEMA_CITED", "CITED_OPTIONS", "CITED_ELEMENTS", "load_cited", "CitedNarrowWorlds",
            "cited_check"}
CHANGED_DEFS = {"__doc__", "DOC_OVERRIDE_VALUES", "parse_doc_overrides", "documented_fam", "label_dependence",
                "documented_rows_used", "documented_bounded_by", "decide", "documented_cert_fields", "verify", "main",
                "main_documented_tools"}

C = None  # the cited labeller under test


@pytest.fixture(scope="module", autouse=True)
def _cited_module():
    """The cited labeller, loaded by path; its import guard is removed afterwards (as tests/test_labeller.py does)."""
    global C
    spec = importlib.util.spec_from_file_location("labeller_cited_under_test", LAB)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["labeller_cited_under_test"] = mod
    spec.loader.exec_module(mod)
    C = mod
    yield mod
    mod.uninstall_guard()
    for name in ("labeller_cited_under_test", "labeller_frozen_e42b29f80a85"):
        sys.modules.pop(name, None)


def _sha(path):
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def _frozen():
    """The frozen labeller of package e42b29f80a85, after a sha256 check, compiled and run in memory with __file__ at
    its own path: it reads its own rule files and writes no bytecode into the package."""
    name = "labeller_frozen_e42b29f80a85"
    if name in sys.modules:
        return sys.modules[name]
    p = os.path.join(FROZEN_PKG, "labeller.py")
    if not os.path.exists(p):
        pytest.skip("frozen package e42b29f80a85 not present")
    with open(p, "rb") as fh:
        raw = fh.read()
    assert hashlib.sha256(raw).hexdigest() == FROZEN_SHA
    mod = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader=None))
    mod.__file__ = p
    sys.modules[name] = mod
    exec(compile(raw, p, "exec"), mod.__dict__)
    return mod


def _fam(M, opt=None, band=0.5, slip="print", **extra):
    ov = dict(dol_band=band, slip=slip, **extra)
    if opt is not None:
        ov["open_rows"] = opt
    return M.documented_fam(M.load_families(), M.load_documented(), ov, M.sha256_file(M.DOCUMENTED_PATH))


def _env(root):
    return dict(os.environ, PYTHONPATH=root, OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1", MKL_NUM_THREADS="1",
                PYTHONDONTWRITEBYTECODE="1")


def _run(args, root, timeout=600):
    """One subprocess, -B -P, BLAS on one thread, PYTHONPATH the source root; pytest waits for it."""
    return subprocess.run([sys.executable, "-B", "-P", *args], capture_output=True, text=True, env=_env(root),
                          timeout=timeout)


def _objects(text):
    """The JSON objects --verify prints, one after another."""
    dec, i, out = json.JSONDecoder(), 0, []
    while True:
        while i < len(text) and text[i].isspace():
            i += 1
        if i >= len(text):
            return out
        obj, i = dec.raw_decode(text, i)
        out.append(obj)


def _item7():
    with open(ITEM7, encoding="utf-8") as fh:
        return json.load(fh)


def _need_runs(lst):
    runs = lst["runs"]
    if not os.path.isdir(runs):
        pytest.skip(f"{runs} not present")
    return runs


def _note_boxes():
    """The mapping note's cited_boxes.json, taken only with the note's own bytes beside it: the sha256 of both must be
    the ones labeller_cited.json names. Tried in order: CITED_BOXES_JSON and the files in a research checkout (the note
    at its place in the checkout, or in the boxes file's folder), then git show of the note's commit in a research
    repository (CITED_NOTE_REPO, then the known ones). Its callers run after the box probe, so the study's data is
    here: a note that cannot be found then fails the test, and never skips it."""
    cited, _ = C.load_cited()
    mn = cited["mapping_note"]
    assert (mn["commit"], mn["sha256"], mn["boxes_sha256"]) == (NOTE_COMMIT, NOTE_SHA, NOTE_BOXES_SHA)
    assert (mn["file"], mn["boxes_file"]) == (NOTE_MD_REL, NOTE_BOXES_REL)
    md = os.path.basename(NOTE_MD_REL)
    tried = []

    def good(boxes, note):
        return (boxes is not None and note is not None and hashlib.sha256(boxes).hexdigest() == NOTE_BOXES_SHA
                and hashlib.sha256(note).hexdigest() == NOTE_SHA)

    for p in NOTE_BOXES_CANDIDATES:
        if not (p and os.path.exists(p)):
            continue
        d = os.path.dirname(p)
        beside = [x for x in (os.path.join(os.path.dirname(os.path.dirname(d)), md), os.path.join(d, md))
                  if os.path.exists(x)]
        with open(p, "rb") as fh:
            boxes = fh.read()
        note = None
        if beside:
            with open(beside[0], "rb") as fh:
                note = fh.read()
        if good(boxes, note):
            return json.loads(boxes.decode("utf-8"))
        tried.append(f"{p}: hash differs or no note beside it")
    for repo in NOTE_REPOS:
        if not (repo and os.path.isdir(repo)):
            continue
        got = []
        for rel in (NOTE_BOXES_REL, NOTE_MD_REL):
            r = subprocess.run(["git", "-C", repo, "show", f"{NOTE_COMMIT}:{rel}"], capture_output=True)
            got.append(r.stdout if r.returncode == 0 else None)
        if good(*got):
            return json.loads(got[0].decode("utf-8"))
        tried.append(f"git -C {repo} show {NOTE_COMMIT[:12]}: not found or hash differs")
    pytest.fail("the mapping note's files are in no research checkout or repository here (set CITED_BOXES_JSON or "
                f"CITED_NOTE_REPO); tried: {tried}")


# ------------------------------------------------------------------------------- item 6's three tests (real draws)


@pytest.fixture(scope="module")
def probe_out(tmp_path_factory):
    """tests/cited_boxes_probe.py once per source root (each draw loaded once): the boxes of both labellers under every
    option at the three readings. Boxes only: the probe runs no simulation, membership, projection or search."""
    lst = _item7()
    if not os.path.exists(os.path.join(FROZEN_PKG, "labeller.py")):
        pytest.skip("frozen package e42b29f80a85 not present")
    by_root = {}
    for name, d in lst["draws"].items():
        if not (os.path.exists(d["pickle"]) and os.path.isdir(d["source_root"])):
            pytest.skip(f"draw {name} or its source root not present")
        by_root.setdefault(d["source_root"], []).append(dict(name=name, pickle=d["pickle"], sha256=d["pickle_sha256"]))
    out = dict(frozen={}, cited={}, opsim={})
    tmp = tmp_path_factory.mktemp("cited-probe")
    for i, (root, draws) in enumerate(sorted(by_root.items())):
        spec = tmp / f"draws-{i}.json"
        spec.write_text(json.dumps(draws), encoding="utf-8")
        r = _run([PROBE, os.path.join(FROZEN_PKG, "labeller.py"), FROZEN_SHA, LAB, str(spec)], root)
        assert r.returncode == 0, r.stdout[-2000:] + r.stderr[-3000:]
        res = json.loads(r.stdout.strip().splitlines()[-1])
        # each draw's own opsim: the source root's, never this worktree's
        assert os.path.normcase(res["opsim"]).startswith(os.path.normcase(root.replace("\\", "/"))), res["opsim"]
        out["opsim"][root] = res["opsim"]
        for k in ("frozen", "cited"):
            out[k].update(res[k])
    return out


@pytest.mark.slow
def test_frozen_boxes_unchanged_on_item7_draws(probe_out):
    """Item 6, test 1: on every draw of item 7, under A(a), exact and widest, at the three readings, the cited labeller
    builds the frozen package's boxes value for value: the setting and its record fields, beta, every hidden leaf (every
    pipe's roughness, the main-pipe cap under widest, every K), every pump's as-built box (small-pump widening
    included), every slip box, every drift bound and bias half-width, the band, row 4 and the 2B reading."""
    lst = _item7()
    assert set(probe_out["frozen"]) == set(probe_out["cited"]) == set(lst["draws"])
    n = 0
    for draw in lst["draws"]:
        F, Cd = probe_out["frozen"][draw], probe_out["cited"][draw]
        assert set(F) == {"A(a)", "exact", "widest"}
        assert set(Cd) == {"A(a)", "exact", "widest", "cited_narrow", "cited_wide"}
        for opt in F:
            assert set(F[opt]) == {f"{b:g}/{s}" for b, s in READINGS}
            for rd in F[opt]:
                f, c = F[opt][rd], Cd[opt][rd]
                assert f["leaves"] and f["asbuilt"] and f["slip"] and f["bias"], (draw, opt, rd)
                # a drift bound is built wherever a sensor kind has a drift box (a probe that missed would give none)
                has_drift = any(v is not None for v in f["drift"].values())
                assert f["drift"] and has_drift is (draw not in NO_DRIFT_DRAWS), (draw, opt, rd)
                for key in f:
                    assert c[key] == f[key], (draw, opt, rd, key)
                assert c == f, (draw, opt, rd)
                assert "cited" not in c["setting"] and "cited_sha256" not in c["documented"]
                n += 1
    assert n == 5 * 3 * 3
    # the options differ where they should (the test would not see a box that never moves)
    d1 = probe_out["cited"]["D1"]
    assert d1["widest"]["0.5/print"]["leaves"] != d1["A(a)"]["0.5/print"]["leaves"]
    assert d1["exact"]["0.5/print"]["asbuilt"] != d1["A(a)"]["0.5/print"]["asbuilt"]
    for opt in ("exact", "widest"):  # the zero rule and 20 % over 30 d move the drift bounds
        assert d1[opt]["0.5/print"]["drift"] != d1["A(a)"]["0.5/print"]["drift"], opt


@pytest.mark.slow
def test_cited_boxes_are_a_a_but_beta(probe_out):
    """Item 6, test 3, the part that needs no note (addendum 14's coverage): on every draw of item 7, under
    cited_narrow and cited_wide at the three readings, beta is labeller_cited.json's box, and every other element
    equals the frozen package's A(a) value at the same reading: every pipe and K as leaf_box returns them, every
    as-built box, every slip box, each drift bound and bias half-width, the band, row 4, the 2B reading, and the whole
    setting apart from beta, open_rows and the cited record. test_cited_boxes_equal_the_note checks beta against the
    note itself."""
    cited, csha = C.load_cited()
    lst = _item7()
    want = dict(cited_narrow=NARROW, cited_wide=WIDE)
    n = 0
    for draw in lst["draws"]:
        F, Cd = probe_out["frozen"][draw], probe_out["cited"][draw]
        for opt in CITED:
            assert cited["options"][opt]["leak_beta"] == want[opt]
            assert set(Cd[opt]) == {f"{b:g}/{s}" for b, s in READINGS}
            for rd in Cd[opt]:
                c, a = Cd[opt][rd], F["A(a)"][rd]
                assert c["leak_beta"] == want[opt] and c["setting"]["leak_beta"] == want[opt], (draw, opt, rd)
                assert any(v is not None for v in c["drift"].values()) is (draw not in NO_DRIFT_DRAWS), (draw, opt, rd)
                for key in ("leaves", "asbuilt", "slip", "drift", "bias", "dol_band", "monotone_required",
                            "iso_bars"):
                    assert c[key] == a[key], (draw, opt, rd, key)
                s = dict(c["setting"])
                assert s.pop("open_rows") == opt
                cr = s.pop("cited")
                assert cr["option"] == opt and cr["sha256"] == csha and cr["mapping_note"] == cited["mapping_note"]
                s.pop("leak_beta")
                sa = dict(a["setting"])
                sa.pop("leak_beta")
                assert s == sa, (draw, opt, rd)
                dc, da = dict(c["documented"]), dict(a["documented"])
                assert dc.pop("open_rows") == opt and da.pop("open_rows") == "A(a)"
                assert dc.pop("cited_sha256") == csha and dc.pop("mapping_note_commit") == NOTE_COMMIT
                dc["overrides"] = dict(dc["overrides"])  # a copy: probe_out is shared by the module's tests
                assert dc["overrides"].pop("open_rows") == opt
                assert dc == da, (draw, opt, rd)
                n += 1
    assert n == 5 * 2 * 3


@pytest.mark.slow
def test_cited_boxes_equal_the_note(probe_out):
    """Item 6, test 3, against the note: on every draw of item 7 the note boxes beta alone and gives rows 3, 4, 6, 7
    and 10 their G box (addendum 14). Under cited_narrow and cited_wide at the three readings, the beta built equals the
    note's box for that draw, value for value, and so does labeller_cited.json's. With test_cited_boxes_are_a_a_but_beta
    (every other element is A(a)'s, which is the G box) this is the whole third test."""
    note = _note_boxes()
    assert set(note["rows_keeping_G"]) == {"3", "4", "6", "7", "10"}
    cited, _ = C.load_cited()
    lst = _item7()
    assert set(note["draws"]) == {NOTE_DRAW[d] for d in lst["draws"]}
    n = 0
    for draw in lst["draws"]:
        el = note["draws"][NOTE_DRAW[draw]]["elements"]
        assert set(el) == {"row8.beta"}, el.keys()  # the note boxes beta alone (addendum 14)
        want = dict(cited_narrow=el["row8.beta"]["narrow"], cited_wide=el["row8.beta"]["wide"])
        assert want == dict(cited_narrow=NARROW, cited_wide=WIDE)
        for opt in CITED:
            assert cited["options"][opt]["leak_beta"] == want[opt]
            for rd, c in probe_out["cited"][draw][opt].items():
                assert c["leak_beta"] == want[opt] and c["setting"]["leak_beta"] == want[opt], (draw, opt, rd)
                n += 1
    assert n == 5 * 2 * 3


def _verify_ok(r, paths, n_failed=0):
    assert r.returncode == (0 if n_failed == 0 else 1), r.stdout[-3000:] + r.stderr[-3000:]
    objs = _objects(r.stdout)
    assert objs[-1] == dict(verified=len(paths), failed=n_failed), objs[-1]
    res = objs[:-1]
    assert sorted(x["cert"] for x in res) == sorted(C._norm(p) for p in paths)
    return res


@pytest.mark.slow
def test_item7_certificates_verify():
    """Item 6, test 2: every certificate that item 7 imports or rechecks (84, on the five draws) passes --verify under
    the cited package, each under its own setting (no cited box applies). Every stage-DA certificate (12 on item 7's
    draws and one outside them) passes under DA's package 16d354a4f326, and one DA certificate fails under the cited
    package on its documented file's hash alone."""
    lst = _item7()
    runs = _need_runs(lst)
    if not (os.path.exists(os.path.join(DA_PKG, "labeller.py"))):
        pytest.skip("stage DA's package not present")
    assert _sha(os.path.join(DA_PKG, "labeller.py")) == DA_SHA
    by_root = {}
    for d in lst["draws"].values():
        by_root.setdefault(d["source_root"], []).extend(f"{runs}/{x['path']}" for x in d["recheck"])
    assert sorted(len(v) for v in by_root.values()) == [31, 53]
    for root, paths in sorted(by_root.items()):
        r = _run([LAB, "--verify", *paths, "--verify-root", root], root)
        res = _verify_ok(r, paths)
        for x in res:
            assert x["ok"] and x["member"] and not x["diffs"].get("cited_sha256") and "cited_file" not in x["diffs"]
            assert x.get("labeller_changed_since", [None, ""])[1] in ("", C.code_hash()[:12])
    da_by_root = {}
    for c in lst["da"]["certs"]:
        root = "D:/worldparts-data/census/" + c["source_root"].rstrip("/").split("/")[-1]
        da_by_root.setdefault(root, []).append(f"{runs}/{c['path']}")
    assert sorted(len(v) for v in da_by_root.values()) == [3, 10]
    for root, paths in sorted(da_by_root.items()):
        r = _run([os.path.join(DA_PKG, "labeller.py"), "--verify", *paths, "--verify-root", root], root)
        for x in _verify_ok(r, paths):
            assert x["ok"] and x["member"], x
    # one DA certificate under the cited package: refused on its documented file's hash, and on nothing else
    one = f"{runs}/{lst['da']['certs'][8]['path']}"
    r = _run([LAB, "--verify", one, "--verify-root", "D:/worldparts-data/census/src-0bc65c2"],
             "D:/worldparts-data/census/src-0bc65c2")
    assert r.returncode == 1, r.stdout[-3000:] + r.stderr[-3000:]
    (x,) = _objects(r.stdout)
    assert x["ok"] is False and x["member"] is True
    assert set(x["diffs"]) == {"documented_sha256"}, x["diffs"]
    assert x["diffs"]["documented_sha256"] == [DA_DOCUMENTED_SHA, RULE_FILES["labeller_documented.json"]]


def _import_argv(runs, run):
    """The --import-certs paths of a stage run's command (its run.json line with argv), relative to runs, in order."""
    with open(f"{runs}/{run}/run.json", encoding="utf-8") as fh:
        argvs = [d["argv"] for d in (json.loads(x) for x in fh if x.strip()) if "argv" in d]
    assert len(argvs) == 1 and argvs[0].count("--import-certs") == 1, run
    a = argvs[0]
    out = []
    for x in a[a.index("--import-certs") + 1:]:
        if x.startswith("--"):
            break
        p = x.replace("\\", "/")
        assert os.path.normcase(p[:len(runs) + 1]) == os.path.normcase(runs + "/"), x
        out.append(p[len(runs) + 1:])
    return out


def test_item7_lists():
    """The certificate lists of item 7 (tests/data/cited_item7_certs.json) against the folders: each draw's recheck
    set is every certificate of that draw in the five step-0 folders and its stage folders (30, 12, 11, 15, 16), every
    file exists with its listed sha256, each import list (the frozen stage's offered certificates, then the stage's own,
    each part sorted by path) lies inside the recheck set, its offered part is the stage command's --import-certs in
    order, the DA list holds 12 files on item 7's draws and one outside them, all written under DA's documented file,
    and the hand-built certificate is in no list. Every other run folder that holds certificates of the five draws is
    in the file's 'excluded' map with a reason, and every folder of that map holds some."""
    import glob

    lst = _item7()
    runs = _need_runs(lst)
    da_folders = {c["path"].split("/")[0] for c in lst["da"]["certs"]}
    excluded = lst["excluded"]
    assert excluded and all(isinstance(v, str) and v for v in excluded.values())
    assert not set(excluded) & (set(lst["step0_folders"]) | da_folders)
    seen = set()
    counts = {}
    for name, d in lst["draws"].items():
        listed = set(lst["step0_folders"]) | set(d["stage_runs"])
        assert not set(excluded) & listed, name
        on_draw = {}
        for p in glob.glob(f"{runs}/*/certs/{d['folder']}/*.json"):
            rel = p.replace("\\", "/")[len(runs) + 1:]
            on_draw.setdefault(rel.split("/")[0], []).append(rel)
        seen |= set(on_draw)
        stray = set(on_draw) - listed - da_folders - set(excluded)
        assert not stray, (name, sorted(stray))  # a folder left out without a reason
        # the DA folders' certificates of this draw are exactly the DA list's
        assert sorted(r for f in set(on_draw) & da_folders for r in on_draw[f]) == \
            sorted(c["path"] for c in lst["da"]["certs"] if c["draw"] == name), name
        got = sorted(p.replace("\\", "/")[len(runs) + 1:]
                     for f in lst["step0_folders"] + d["stage_runs"]
                     for p in glob.glob(f"{runs}/{f}/certs/{d['folder']}/*.json"))
        rel = [x["path"] for x in d["recheck"]]
        assert rel == got, name
        for x in d["recheck"]:
            assert _sha(f"{runs}/{x['path']}") == x["sha256"], x["path"]
        assert set(d["imports"]) <= set(rel), name
        own = [p for p in d["imports"] if p.startswith(d["import_run"] + "/")]
        offered = [p for p in d["imports"] if not p.startswith(d["import_run"] + "/")]
        assert offered == sorted(offered) and own == sorted(own) and d["imports"] == offered + own
        assert offered == _import_argv(runs, d["import_run"]), name  # what the frozen stage offered, in order
        assert own == sorted(p for p in rel if p.startswith(d["import_run"] + "/")), name
        assert not any("-DC-D1/" in p for p in d["imports"])  # DC-D1 (exact): rechecked, never imported
        assert _sha(d["pickle"]) == d["pickle_sha256"]
        counts[name] = (len(rel), len(d["imports"]))
    assert counts == {"D1": (30, 19), "D3": (12, 12), "D3-H1": (11, 11), "k10022-clean": (15, 15),
                      "k13064": (16, 16)}
    assert set(excluded) <= seen, sorted(set(excluded) - seen)  # no stale entry
    da = lst["da"]["certs"]
    assert len(da) == 13 and sum(1 for c in da if c["draw"] is not None) == 12
    assert [c["draw"] for c in da].count("D1") == 10 and [c["draw"] for c in da].count("k10022-clean") == 2
    for c in da:
        assert c["documented_sha256"] == DA_DOCUMENTED_SHA and c["labeller_sha256"] == DA_SHA
        assert _sha(f"{runs}/{c['path']}") == c["sha256"]
    every = {x["path"] for d in lst["draws"].values() for x in d["recheck"]} | {c["path"] for c in da}
    assert not {x["path"] for d in lst["draws"].values() for x in d["recheck"]} & {c["path"] for c in da}
    assert lst["handcert"] not in every and os.path.exists(f"{runs}/{lst['handcert']}")
    assert not any("smoke" in p or "debug" in p for p in every)


# ------------------------------------------------------------------------- addendum 14's added tests (synthetic world)


@pytest.fixture(scope="module")
def synth():
    """A synthetic world's setting: a dev draw of slot ops-f3-002 at attempt 7, made in memory from this branch's own
    sources (on no list: item 7's draws are attempts 0, 3 and 60), never written to disk. Under cited_wide and
    cited_narrow at the absence reading (0.5 Hz, IEC slip): the settings, the sub-minimum rules, one builder, and the
    leak world: w*'s projection under cited_wide with its faults replaced by one leak at mid-range magnitude (10, in the
    ticket's 0-20) with beta 2.6, and no sensor fault. So beta is the only thing that can fail."""
    from generators.cells import PUBLIC_SEED
    from generators.draws import draw_task
    from opsim.faults import Fault

    assert SYNTH_ATTEMPT not in (0, 3, 60)
    task = draw_task(C.dev_slot(SYNTH_TASK), PUBLIC_SEED, "dev", SYNTH_ATTEMPT)
    st = C.strip_record(task)
    del task
    assert st.archetype == "train" and st.family == "F3" and "leak" in st.candidates
    doc, dsha = C.load_documented(), C.sha256_file(C.DOCUMENTED_PATH)
    cfg, ssha = C.load_submin(), C.sha256_file(C.SUBMIN_PATH)
    ov = dict(dol_band=0.5, slip="iec")
    fw, fn = _fam(C, "cited_wide", ov["dol_band"], ov["slip"]), _fam(C, "cited_narrow", ov["dol_band"], ov["slip"])
    sw, sn = C.Setting("documented", fw), C.Setting("documented", fn)
    rw, rn = C.SubRule(cfg, st, sw, ssha), C.SubRule(cfg, st, sn, ssha)
    g = C.gold_of(st, [f for f in st.faults if f.name not in C.SENSOR_FAULTS])
    rw.set_star(g)
    b = C.Builder(st, rule=rw)
    # a stand-in for the printed guarantee rows (no bundle is rendered): the code's own guarantee point per pump
    b.printed_refs = {u: C.pump_reference(C._get(st.plant, p).pump) for u, p in b.units.items()}
    pd_, _ = C.projection(st, b, sw)
    leak = replace(pd_, faults=(Fault("leak", 10.0, None, beta=2.6),), sensor=None)
    return types.SimpleNamespace(st=st, doc=doc, dsha=dsha, cfg=cfg, ssha=ssha, ov=ov, fw=fw, fn=fn, sw=sw, sn=sn,
                                 rw=rw, rn=rn, b=b, pd_=pd_, leak=leak, Fault=Fault)


def test_leak_beta_2_6_synthetic(synth):
    """Addendum 14's two tests: a world with a leak fault at beta 2.6 passes cited_wide and fails cited_narrow, on
    beta alone; its KL is the same under both. Edges by membership: 2.5 passes both, 2.79 only cited_wide, 2.8
    neither, 0.5 both. A(a) agrees with cited_wide (its box is the same). The search box (Space) holds beta in the
    option's box and is otherwise A(a)'s; it is only built, and no fit runs."""
    z = synth
    mw, mn = z.rw.member_flags(z.b, z.sw, z.leak), z.rn.member_flags(z.b, z.sn, z.leak)
    assert mw["ok"], mw["failed"]
    assert not mn["ok"] and mn["failed"] == ["magnitudes_in_ticket_range"], mn["failed"]
    fa = _fam(C, None, z.ov["dol_band"], z.ov["slip"])
    sa = C.Setting("documented", fa)
    assert C.SubRule(z.cfg, z.st, sa, z.ssha).member_flags(z.b, sa, z.leak)["ok"]
    h_leak = C.Hyp("H09", (("leak", None),), None, (C.vocab_bounds("leak"),))
    spaces = {}
    for name, s, f, want in (("narrow", z.sn, z.fn, NARROW), ("wide", z.sw, z.fw, WIDE), ("A(a)", sa, fa, WIDE)):
        sp = C.Space(C.Evaluator(z.st, z.b, s, None, None, f), h_leak, z.pd_, 1, s)
        i = sp.names.index("beta")
        assert [float(sp.lo[i]), float(sp.hi[i])] == want, name
        spaces[name] = (sp.names, np.delete(sp.lo, i).tolist(), np.delete(sp.hi, i).tolist())
    assert spaces["narrow"] == spaces["wide"] == spaces["A(a)"]
    kw = C.Evaluator(z.st, z.b, z.sw, None, None, z.fw).report(z.leak)[0]["kl"]
    kn = C.Evaluator(z.st, z.b, z.sn, None, None, z.fn).report(z.leak)[0]["kl"]
    assert np.isfinite(kw) and kw > 0.0 and kw == kn
    for beta, ok_w, ok_n in ((2.5, True, True), (2.79, True, False), (2.8, False, False), (0.5, True, True),
                             (2.6, True, False)):
        d = replace(z.leak, faults=(z.Fault("leak", 10.0, None, beta=beta),))
        assert z.rw.member_flags(z.b, z.sw, d)["ok"] is ok_w, beta
        m = z.rn.member_flags(z.b, z.sn, d)
        assert m["ok"] is ok_n and (ok_n or m["failed"] == ["magnitudes_in_ticket_range"]), (beta, m["failed"])


def test_cited_worlds_per_label(synth, monkeypatch, tmp_path):
    """Addendum 14 item 1: behind one interior label at two margins, two worlds (the beta 2.6 leak world, and a world
    without a fault whose slip leaf is 1.1), each computed once. The leak world fails cited_narrow on beta, with its KL
    recomputed under cited_narrow equal to its KL; the other has its slip away from 1. The 2B fields are the
    cited_narrow membership's. The margin test is per label. Without ``cited`` the dict is the frozen labeller's; a
    world whose KL cannot be recomputed gets inf and the error; link names a world's certificate."""
    z = synth
    F = _frozen()
    unit = z.st.plant.unit.name
    slip_d = replace(z.pd_, faults=(), sensor=None, slip={unit: 1.1})
    h_leak = C.Hyp("H09", (("leak", None),), None, (C.vocab_bounds("leak"),))
    f_leak = C.Fit(h_leak, 1, "s1", np.zeros(1), z.leak, 0.0, 1, 0.0)
    f_slip = C.Fit(C.Hyp("H01", ()), 1, "s1", np.zeros(0), slip_d, 0.0, 1, 0.0, imported="ab" * 32)
    rows = [dict(fit=f_leak, kl=0.0, member=z.rw.member_flags(z.b, z.sw, z.leak), source="stage1", forced=False,
                 sensor=None),
            dict(fit=f_slip, kl=0.0, member=z.rw.member_flags(z.b, z.sw, slip_d), source="import", forced=False,
                 sensor=None, imported="ab" * 32)]

    class Run:  # a stub run: both worlds behind every label, every world interior
        @staticmethod
        def rows_for(rd, m):
            return list(rows)

        @staticmethod
        def interior(r, b):
            return True

    labels = {"primary": {"tight:hi": dict(label="interior"), "loose:hi": dict(label="interior"),
                          "loose:lo": dict(label="overlapping")}}
    margins = {"tight": 0.0, "loose": 1e12}
    ov = dict(z.ov, open_rows="cited_wide")
    cnw = C.CitedNarrowWorlds(z.st, z.b, z.fw, z.doc, z.dsha, ov, dict(cfg=z.cfg, sha=z.ssha), None, None)
    dep = C.label_dependence(Run, labels, margins, cited=cnw)
    assert set(dep) == {"primary/tight:hi", "primary/loose:hi"}
    assert len(cnw.worlds) == 2 and [w["id"] for w in cnw.worlds] == [0, 1]
    for k in dep:
        assert [e["world"] for e in dep[k]["worlds"]] == [0, 1]
    wl, ws = cnw.worlds
    kl_leak = C.Evaluator(z.st, z.b, z.sw, None, None, z.fw).report(z.leak)[0]["kl"]
    kl_slip = C.Evaluator(z.st, z.b, z.sw, None, None, z.fw).report(slip_d)[0]["kl"]
    assert wl["member_cited_narrow"] is False and wl["failed_cited_narrow"] == ["magnitudes_in_ticket_range"]
    assert wl["kl_cited_narrow"] == kl_leak and kl_leak > 0.0 and "kl_error" not in wl
    assert wl["slip_away_from_1"] is False and wl["hid"] == "H09" and wl["imported"] is None
    assert wl["theta"] == z.leak.to_json() and wl["theta"]["faults"] == [["leak", None, 10.0, 2.6]]
    assert ws["slip_away_from_1"] is True and ws["slip"] == {unit: 1.1} and ws["member_cited_narrow"] is True
    assert ws["kl_cited_narrow"] == kl_slip and ws["imported"] == "ab" * 6 and ws["source"] == "import"
    for w, d in ((wl, z.leak), (ws, slip_d)):
        m = z.rn.member_flags(z.b, z.sn, d)
        assert w["iso_both_bars"] == m["iso_both_bars"] and w["both_bars"] == all(m["iso_both_bars"].values())
        assert w["iso_claim"] == m["iso_claim"] and None not in m["iso_claim"].values()
        assert w["meets_claim_2b"] == all(m["iso_claim"].values()) and w["certificate"] is None
    for k, mu in (("primary/tight:hi", 0.0), ("primary/loose:hi", 1e12)):
        for e, w in zip(dep[k]["worlds"], cnw.worlds, strict=True):
            assert e["within_margin_cited_narrow"] is bool(w["kl_cited_narrow"] <= mu)
            assert e["passes_cited_narrow"] is bool(w["member_cited_narrow"] and w["kl_cited_narrow"] <= mu)
    assert dep["primary/loose:hi"]["worlds"][0]["within_margin_cited_narrow"] is True
    assert dep["primary/tight:hi"]["worlds"][0]["within_margin_cited_narrow"] is False  # per label
    assert dep["primary/loose:hi"]["worlds"][1]["passes_cited_narrow"] is True
    rec = cnw.record()
    assert rec["option"] == "cited_narrow" and rec["dol_band"] == 0.5 and rec["slip"] == "iec"
    assert rec["iso_bars"] == "either" and rec["cited_sha256"] == C.load_cited()[1] and rec["worlds"] is cnw.worlds
    json.dumps(C.jsonable(rec))  # the record serialises
    # without cited: the frozen labeller's dict, and the cited dict less its world lists
    plain = C.label_dependence(Run, labels, margins)
    assert plain == F.label_dependence(Run, labels, margins)
    assert plain == {k: {kk: vv for kk, vv in v.items() if kk != "worlds"} for k, v in dep.items()}
    # link: the certificate written for a listed world, by its name on disk (case kept), though write_certificates
    # returns the path through _norm (lower-cased on Windows); a list of another length links nothing
    certs = tmp_path / "certs"
    certs.mkdir()
    real = certs / "documented-best-disjoint-H16Tband4-s1+T+band4.json"
    real.write_text("{}", encoding="utf-8")
    normed = C._norm(str(real))
    assert os.name != "nt" or os.path.basename(normed) != real.name  # the case _norm loses, on Windows
    cnw.link([("interior-hi", rows[0], ["interior-hi"])], [normed])
    assert wl["certificate"] == real.name and ws["certificate"] is None
    cnw.link([("w-hat", rows[1], ["w-hat"])], [])
    assert ws["certificate"] is None
    cnw.link([("w-hat", rows[1], ["w-hat"])], [C._norm(str(tmp_path / "gone" / "Documented-W-hat.json"))])
    assert ws["certificate"] == os.path.basename(C._norm("Documented-W-hat.json"))  # no folder: the name as given
    # a KL that cannot be recomputed (open question 13): inf and the error; the world does not pass
    f3 = C.Fit(C.Hyp("H02", ()), 1, "s1", np.zeros(0), replace(slip_d, slip={unit: 1.05}), 0.0, 1, 0.0)

    def fail(d, sensor=None):
        raise RuntimeError("simulation refused")

    monkeypatch.setattr(cnw.ev, "report", fail)
    e3 = cnw.entry(dict(fit=f3, kl=0.0, source="stage1"), 1e12)
    w3 = cnw.worlds[e3["world"]]
    assert w3["kl_cited_narrow"] == float("inf") and "simulation refused" in w3["kl_error"]
    assert e3["within_margin_cited_narrow"] is False and e3["passes_cited_narrow"] is False


# --------------------------------------------------------------------------------------- the file and its loader


def test_cited_loader_refuses(tmp_path):
    """labeller_cited.json holds beta's box under each cited option and nothing else (addendum 14): the shipped file
    loads, with the note's hashes and commit; any other element, option or key, a wrong schema, a box that is not finite
    or reversed, a narrow box outside the wide one, a malformed commit or hash, and an unreadable file are refused."""
    cited, sha = C.load_cited()
    assert sha == _sha(C.CITED_PATH) and os.path.dirname(C.CITED_PATH) == C.HERE == CITED_DIR
    assert cited["options"] == {"cited_narrow": {"leak_beta": NARROW}, "cited_wide": {"leak_beta": WIDE}}
    assert cited["mapping_note"] == dict(file="opsbench/pilots/CITED-ROWS-2026-11-09.md", commit=NOTE_COMMIT,
                                         sha256=NOTE_SHA, boxes_file=NOTE_BOXES_REL, boxes_sha256=NOTE_BOXES_SHA)
    assert cited["row_8"]["basis"] == "C" and "G" in cited["row_8"]["bounded_by"]
    assert C.CITED_ELEMENTS == ("leak_beta",) and set(C.CITED_OPTIONS) == set(CITED)
    with open(C.CITED_PATH, encoding="utf-8") as fh:
        base = json.load(fh)
    assert base == cited

    def variant(name, fn, raw=None):
        p = tmp_path / f"{name}.json"
        if raw is not None:
            p.write_bytes(raw)
        else:
            c = json.loads(json.dumps(base))
            fn(c)
            p.write_text(json.dumps(c), encoding="utf-8")
        return str(p)

    bad = {}
    for opt in CITED:  # a left-out part's element under either option
        for el, box in (("u_minor", [0.7, 1.3]), ("roughness_ratio", [0.25, 4.0]), ("drift", [0.0, 6.0]),
                        ("asbuilt", [0.9, 1.1]), ("envelope", [0.0, 0.1]), ("roughness_ratio_main", [0.1, 7.9])):
            bad[f"{opt}-{el}"] = lambda c, o=opt, e=el, v=box: c["options"][o].update({e: v})
        bad[f"{opt}-no-beta"] = lambda c, o=opt: c["options"][o].update(leak_beta=None) or c["options"][o].pop(
            "leak_beta")
        bad[f"{opt}-nan"] = lambda c, o=opt: c["options"][o].update(leak_beta=[float("nan"), 2.5])
        bad[f"{opt}-inf"] = lambda c, o=opt: c["options"][o].update(leak_beta=[0.5, float("inf")])
        bad[f"{opt}-reversed"] = lambda c, o=opt: c["options"][o].update(leak_beta=[2.5, 0.5])
        bad[f"{opt}-zero"] = lambda c, o=opt: c["options"][o].update(leak_beta=[0.0, 2.5])
        bad[f"{opt}-three"] = lambda c, o=opt: c["options"][o].update(leak_beta=[0.5, 1.0, 2.5])
        bad[f"{opt}-text"] = lambda c, o=opt: c["options"][o].update(leak_beta=["0.5", 2.5])
        bad[f"{opt}-bool"] = lambda c, o=opt: c["options"][o].update(leak_beta=[True, 2.5])
        bad[f"{opt}-missing"] = lambda c, o=opt: c["options"].pop(o)
    bad.update({
        "extra-option": lambda c: c["options"].update(cited_wider={"leak_beta": [0.5, 3.0]}),
        "extra-key": lambda c: c.update(drift_rule="two_sided"),
        "missing-key": lambda c: c.pop("row_8"),
        "schema": lambda c: c.update(schema="labeller-cited/2"),
        "narrow-outside-wide": lambda c: c["options"]["cited_narrow"].update(leak_beta=[0.4, 2.5]),
        "narrow-above-wide": lambda c: c["options"]["cited_narrow"].update(leak_beta=[0.5, 2.8]),
        "commit-short": lambda c: c["mapping_note"].update(commit=NOTE_COMMIT[:12]),
        "commit-upper": lambda c: c["mapping_note"].update(commit=NOTE_COMMIT.upper()),
        "sha-short": lambda c: c["mapping_note"].update(sha256=NOTE_SHA[:63]),
        "boxes-sha-bad": lambda c: c["mapping_note"].update(boxes_sha256="z" * 64),
        "mapping-extra": lambda c: c["mapping_note"].update(author="x"),
        "row8-extra": lambda c: c["row_8"].update(range="0.5-2.5"),
        "row8-not-text": lambda c: c["row_8"].update(basis=["C"]),
        "note-not-text": lambda c: c.update(note=1),
        "options-list": lambda c: c.update(options=[]),
        "not-object": lambda c: c.clear() or c.update(x=1),
    })
    for name, fn in bad.items():
        with pytest.raises(ValueError):
            C.load_cited(variant(name, fn))
    for name, raw in (("empty", b""), ("not-json", b"{schema"), ("not-utf8", b"\xff\xfe{}"), ("array", b"[]")):
        with pytest.raises(ValueError):
            C.load_cited(variant(name, None, raw))
    with pytest.raises(ValueError):
        C.load_cited(str(tmp_path / "missing.json"))
    # a variant that changes only text still loads, with another hash (which --verify then refuses)
    ok = variant("text-only", lambda c: c.update(note=c["note"] + " "))
    assert C.load_cited(ok)[0]["options"] == cited["options"] and C.load_cited(ok)[1] != sha


def test_research_labeller_untouched():
    """Addendum 12: research/labeller.py on this branch is master's (H3b's package d014493748e7), and the four rule
    files beside it keep their hashes; the cited labeller is a separate file in research/cited/."""
    assert _sha(os.path.join(ROOT, "research", "labeller.py")) == RESEARCH_LAB_SHA
    for name, want in RULE_FILES.items():
        assert _sha(os.path.join(ROOT, "research", name)) == want, name
    assert os.path.normcase(os.path.abspath(C.__file__)) == os.path.normcase(os.path.abspath(LAB))
    assert _sha(LAB) not in (RESEARCH_LAB_SHA, FROZEN_SHA)


def _top_level(tree):
    """{name: ast.dump} of a module's top-level definitions (the docstring as '__doc__'), the set of its import
    statements, the other statements, and the order of the names."""
    defs, imports, other, order = {}, set(), [], []
    for i, node in enumerate(tree.body):
        if i == 0 and isinstance(node, ast.Expr) and isinstance(getattr(node, "value", None), ast.Constant):
            name = "__doc__"
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            name = node.name
        elif isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            name = node.targets[0].id
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
            name = node.target.id
        elif isinstance(node, (ast.Import, ast.ImportFrom)):
            imports.add(ast.dump(node))
            continue
        else:
            other.append(ast.dump(node))
            continue
        assert name not in defs, name
        defs[name] = ast.dump(node)
        order.append(name)
    return defs, imports, other, order


def test_cited_copy_starts_from_1a6c72d():
    """Addendum 12: the cited labeller is 1a6c72d's research/labeller.py plus the change of the design (section 2.13):
    every other top-level definition is AST-identical, none is removed, the new and changed names are exactly the
    listed ones, and the imports are the same. The four rule files in research/cited/ are the frozen package's bytes."""
    r = subprocess.run(["git", "-C", ROOT, "show", "1a6c72d:research/labeller.py"], capture_output=True)
    if r.returncode != 0:
        pytest.skip("1a6c72d not reachable")
    assert hashlib.sha256(r.stdout).hexdigest() == FROZEN_SHA
    old_defs, old_imp, old_other, old_order = _top_level(ast.parse(r.stdout.decode("utf-8")))
    with open(LAB, encoding="utf-8") as fh:
        new_defs, new_imp, new_other, new_order = _top_level(ast.parse(fh.read()))
    assert set(old_defs) - set(new_defs) == set()  # nothing removed
    assert set(new_defs) - set(old_defs) == NEW_DEFS
    assert {n for n in old_defs if old_defs[n] != new_defs[n]} == CHANGED_DEFS
    assert new_imp == old_imp and new_other == old_other
    assert [n for n in new_order if n in old_defs] == old_order  # the old definitions keep their order
    for name, want in RULE_FILES.items():
        p = os.path.join(CITED_DIR, name)
        assert _sha(p) == want, name
        fp = os.path.join(FROZEN_PKG, name)
        if os.path.exists(fp):
            with open(p, "rb") as a, open(fp, "rb") as b:
                assert a.read() == b.read(), name
        g = subprocess.run(["git", "-C", ROOT, "show", f"1a6c72d:research/{name}"], capture_output=True)
        assert g.returncode == 0 and hashlib.sha256(g.stdout).hexdigest() == want, name
    assert set(os.listdir(CITED_DIR)) - {"__pycache__"} == set(RULE_FILES) | {"labeller.py", "labeller_cited.json",
                                                                               "README.md"}


# ------------------------------------------------------------------------------ the frozen options stay frozen


def test_frozen_options_never_read_cited_file(monkeypatch, tmp_path):
    """A(a), exact and widest never open labeller_cited.json: with the file missing, documented_fam at the three
    readings equals the frozen labeller's, and cited_check leaves a frozen-style certificate alone; a cited option
    then raises ValueError."""
    F = _frozen()
    monkeypatch.setattr(C, "CITED_PATH", str(tmp_path / "no-such-file.json"))
    calls = []
    real = C.load_cited

    def spy(path=None):
        calls.append(path)
        return real(path)

    monkeypatch.setattr(C, "load_cited", spy)
    for opt in OPTIONS_FROZEN:
        for band, slip in READINGS:
            for extra in ({}, dict(iso_bars="both")):
                assert _fam(C, opt, band, slip, **extra) == _fam(F, opt, band, slip, **extra), (opt, band, slip)
    for ov in (None, {"dol_band": 0.05, "slip": "print"}, {"dol_band": 0.5, "slip": "iec", "open_rows": "widest"},
               {"dol_band": 0.5, "slip": "print", "open_rows": "exact"}):
        cert = dict(setting="documented", hashes=dict(documented_sha256="x"),
                    documented=None if ov is None else dict(overrides=ov))
        out = dict(ok=True, diffs={})
        C.cited_check(cert, out)
        assert out == dict(ok=True, diffs={})
    assert calls == []
    for opt in CITED:
        with pytest.raises(ValueError):
            _fam(C, opt)
    assert len(calls) == 2
    assert C.parse_doc_overrides(["dol_band=0.05", "slip=print", "open_rows=widest"]) == \
        F.parse_doc_overrides(["dol_band=0.05", "slip=print", "open_rows=widest"])


def test_cited_setting_is_a_a_but_beta(capsys):
    """Under each cited option the setting is A(a)'s except beta (and the option's name and the cited record); the
    record fields carry the cited file's hash and the note's commit; the band's role is unchanged. --doc-override
    accepts both cited values and refuses others, and a second open_rows (so on DC's commands cited_wide replaces
    widest). --help names the cited options."""
    with pytest.raises(SystemExit) as e:
        C.main(["--help"])
    assert e.value.code == 0
    out = capsys.readouterr().out
    assert "open_rows=exact|widest|cited_wide|cited_narrow" in out and "THE CITED LABELLER" in out
    cited, csha = C.load_cited()
    want = dict(cited_narrow=NARROW, cited_wide=WIDE)
    for opt in CITED:
        for band, slip in READINGS:
            fa, fc = _fam(C, None, band, slip), _fam(C, opt, band, slip)
            sa, sc = dict(fa["settings"]["documented"]), dict(fc["settings"]["documented"])
            assert sc.pop("leak_beta") == want[opt] and sa.pop("leak_beta") == WIDE
            assert sc.pop("open_rows") == opt
            assert sc.pop("cited") == dict(option=opt, sha256=csha, mapping_note=cited["mapping_note"],
                                           row_8=cited["row_8"])
            assert sc == sa
            for k in ("narrow", "wide"):
                assert fc["settings"][k] == fa["settings"][k] == C.load_families()["settings"][k]
            dc = dict(fc["documented"])
            assert dc.pop("cited_sha256") == csha and dc.pop("mapping_note_commit") == NOTE_COMMIT
            assert dc.pop("open_rows") == opt and dc["overrides"].pop("open_rows") == opt
            da = dict(fa["documented"])
            assert da.pop("open_rows") == "A(a)" and dc == da
            assert fc["documented"]["band_role"] == fa["documented"]["band_role"]
    assert C.parse_doc_overrides(["dol_band=0.5", "slip=iec", "open_rows=cited_wide"])["open_rows"] == "cited_wide"
    assert C.parse_doc_overrides(["open_rows=cited_narrow"]) == dict(open_rows="cited_narrow")
    for bad in (["open_rows=cited"], ["open_rows=cited_wider"], ["open_rows=CITED_WIDE"],
                ["open_rows=widest", "open_rows=cited_wide"]):
        with pytest.raises(ValueError):
            C.parse_doc_overrides(bad)
    assert C.DOC_OVERRIDE_VALUES["open_rows"] == ("exact", "widest", "cited_wide", "cited_narrow")


def test_cited_record_text(monkeypatch, tmp_path):
    """Record text. Under A(a), exact and widest, rows_used, bounded_by and a certificate's documented fields are the
    frozen labeller's (defect 4 stays under exact and widest). Under a cited option row 8 takes its basis and numbers
    from the cited file, every other row is A(a)'s, bounded_by adds the cited line, and the certificate carries the
    cited file's hash and the cited rerun line. cited_check refuses a wrong hash and a refused file."""
    F = _frozen()
    doc_c, doc_f = C.load_documented(), F.load_documented()
    assert doc_c == doc_f
    mem = dict(iso_both_bars={"P1": True}, iso_claim={"P1": None})
    fit = types.SimpleNamespace(delta=types.SimpleNamespace(slip={"P1": 1.05}), imported="")

    def payload():
        return dict(hashes=dict(families_sha256="f"), rerun="python -P research/labeller.py --verify <this file> "
                                                            "(PYTHONPATH=D:/x)")

    for opt in OPTIONS_FROZEN:
        for band, slip in READINGS:
            sc = C.Setting("documented", _fam(C, opt, band, slip))
            sf = F.Setting("documented", _fam(F, opt, band, slip))
            assert C.documented_rows_used(sc, doc_c) == F.documented_rows_used(sf, doc_f)
            for imports, star in (([], True), ([dict(status="imported"), dict(status="refused")], False)):
                assert C.documented_bounded_by(sc, doc_c, imports, star) == F.documented_bounded_by(sf, doc_f,
                                                                                                    imports, star)
            pc, pf = payload(), payload()
            C.documented_cert_fields(pc, sc, fit, mem)
            F.documented_cert_fields(pf, sf, fit, mem)
            assert pc == pf and "cited_sha256" not in pc["hashes"] and "cited" not in pc["documented"]
            if opt is not None:  # defect 4 unfixed: the open rows keep A(a)'s basis codes and labels
                rows = {r["id"]: r for r in C.documented_rows_used(sc, doc_c)}
                assert [rows[i]["basis"] for i in ("3", "4", "6", "7", "10")] == ["G"] * 5
    cited, csha = C.load_cited()
    for opt in CITED:
        for band, slip in READINGS:
            sa = C.Setting("documented", _fam(C, None, band, slip))
            sc = C.Setting("documented", _fam(C, opt, band, slip))
            ra, rc = C.documented_rows_used(sa, doc_c), C.documented_rows_used(sc, doc_c)
            assert [r["id"] for r in rc] == [r["id"] for r in ra]
            for a, c in zip(ra, rc, strict=True):
                if c["id"] != "8":
                    assert c == a
                else:
                    assert c["basis"] == cited["row_8"]["basis"] and c["judgment"] is False
                    assert c["used"] == dict(leak_beta=NARROW if opt == "cited_narrow" else WIDE, option=opt,
                                             cited_sha256=csha, mapping_note_commit=NOTE_COMMIT,
                                             sources=cited["row_8"]["sources"])
            ba, bc = C.documented_bounded_by(sa, doc_c, [], True), C.documented_bounded_by(sc, doc_c, [], True)
            lo, hi = NARROW if opt == "cited_narrow" else WIDE
            assert bc[:-1] == ba
            assert bc[-1] == (f"row 8 under {opt}: beta {lo:g}-{hi:g} from labeller_cited.json {csha[:12]} (mapping "
                              f"note {NOTE_COMMIT[:12]}); " + cited["row_8"]["bounded_by"])
            pa, pc = payload(), payload()
            C.documented_cert_fields(pa, sa, fit, mem)
            C.documented_cert_fields(pc, sc, fit, mem)
            assert pc["hashes"].pop("cited_sha256") == csha
            assert pc["documented"].pop("cited") == dict(option=opt, mapping_note_commit=NOTE_COMMIT)
            assert pc["rerun"] == pa["rerun"].replace("research/labeller.py", "research/cited/labeller.py")
            assert "research/cited/labeller.py --verify" in pc.pop("rerun") and pa.pop("rerun")
            assert pc["documented"].pop("open_rows") == opt and pa["documented"].pop("open_rows") == "A(a)"
            assert pc["documented"]["overrides"].pop("open_rows") == opt
            assert pc == pa
    # cited_check: the right hash passes, a wrong one is refused, and so is a file the loader refuses
    cert = dict(documented=dict(overrides=dict(dol_band=0.5, slip="iec", open_rows="cited_wide")),
                hashes=dict(cited_sha256=csha))
    out = dict(ok=True, diffs={})
    C.cited_check(cert, out)
    assert out == dict(ok=True, diffs={})
    for c in (dict(cert, hashes=dict(cited_sha256="0" * 64)), dict(cert, hashes={}),
              dict(documented=None, hashes=dict(cited_sha256="0" * 64))):
        out = dict(ok=True, diffs={})
        C.cited_check(c, out)
        assert out["ok"] is False and out["diffs"]["cited_sha256"][1] == csha
    bad = tmp_path / "labeller_cited.json"
    bad.write_text(json.dumps(dict(cited, options=dict(cited["options"], cited_wide=dict(leak_beta=WIDE,
                                                                                         u_minor=[0.7, 1.3])))),
                   encoding="utf-8")
    monkeypatch.setattr(C, "CITED_PATH", str(bad))
    out = dict(ok=True, diffs={})
    C.cited_check(cert, out)
    assert out["ok"] is False and "addendum 14" in out["diffs"]["cited_file"]


def test_recheck_output_carries_cited_hash(monkeypatch, tmp_path):
    """--recheck's output under a cited option (main_documented_tools): run.json and every recheck.jsonl line carry
    the cited file's hash; under widest and with no override neither has the key; a cited file the loader refuses
    stops the run before run.json is written. The certificate named does not exist, so recheck stops at its own
    verification: no draw or certificate is read, and nothing is simulated. SCRATCH points at this test's folder, so
    every write stays in pytest's basetemp. main_documented_tools sets this process to idle priority."""
    monkeypatch.setattr(C, "SCRATCH", str(tmp_path))
    csha = C.load_cited()[1]
    missing = str(tmp_path / "none.json")

    def lines(path):
        with open(path, encoding="utf-8") as fh:
            return [json.loads(x) for x in fh if x.strip()]

    for name, opt in (("narrow", "cited_narrow"), ("wide", "cited_wide"), ("widest", "widest"), ("plain", None)):
        out = tmp_path / f"r-{name}"
        args = ["--recheck", missing, "--out", str(out), "--label", "t"]
        if opt is not None:
            args += ["--doc-override", f"open_rows={opt}"]
        assert C.main(args) == 1, name  # the one certificate fails its own verification
        (run,), (rl,) = lines(out / "run.json"), lines(out / "recheck.jsonl")
        assert run["overrides"] == (None if opt is None else dict(open_rows=opt)) and rl["label"] == "t"
        assert rl["own_verify"]["ok"] is False and "FileNotFoundError" in rl["own_verify"]["error"]
        assert "sha256" not in rl and "draw_id" not in rl  # stopped before the certificate or a draw was read
        if opt in CITED:
            assert run["cited_sha256"] == csha and rl["cited_sha256"] == csha, name
        else:
            assert "cited_sha256" not in run and "cited_sha256" not in rl, name
        assert sorted(os.listdir(out)) == ["log.txt", "recheck.jsonl", "run.json"], name
    bad = tmp_path / "labeller_cited.json"
    with open(C.CITED_PATH, encoding="utf-8") as fh:
        cited = json.load(fh)
    cited["options"]["cited_wide"]["drift"] = [0.0, 6.0]  # a left-out element: refused
    bad.write_text(json.dumps(cited), encoding="utf-8")
    monkeypatch.setattr(C, "CITED_PATH", str(bad))
    for opt in CITED:
        out = tmp_path / f"r-refused-{opt}"
        with pytest.raises(SystemExit) as e:
            C.main(["--recheck", missing, "--out", str(out), "--label", "t", "--doc-override", f"open_rows={opt}"])
        assert e.value.code == 2 and not (out / "run.json").exists() and not (out / "recheck.jsonl").exists()
    # the frozen options never open the refused file
    out = tmp_path / "r-widest-refused-file"
    assert C.main(["--recheck", missing, "--out", str(out), "--label", "t", "--doc-override", "open_rows=widest"]) == 1
    assert "cited_sha256" not in lines(out / "run.json")[0]
