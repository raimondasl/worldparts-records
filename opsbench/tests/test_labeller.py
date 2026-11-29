"""Tests of the witness labeller (research/labeller.py): isolation (import lint, hash pins, runtime tripwire), never
reading the planted-defect record, the families file, cross-grading on synthetic pairs, the ISO 9906 margin, the
metric against validation.realise, and the refusal of census k outside the labeller's development block.

Fixtures from D:/worldparts-data (the run 1 pilot draws) are used when present; those tests skip elsewhere.
"""

from __future__ import annotations

import ast
import importlib.util
import json
import os
import pickle
import re
import subprocess
import sys

import numpy as np
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LAB = os.path.join(ROOT, "research", "labeller.py")
ALLOW = os.path.join(ROOT, "research", "labeller_allowlist.json")
PILOT = "D:/worldparts-data/mutation/pilot-m1m1b-20261007/draws/k10022"
SRC_0BC = "D:/worldparts-data/census/src-0bc65c2"


def _load():
    spec = importlib.util.spec_from_file_location("labeller_under_test", LAB)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["labeller_under_test"] = mod
    spec.loader.exec_module(mod)
    return mod


# The labeller installs a process-wide import guard when it is loaded, which stubs functions of generators.screen and
# other modules. Load it only for this module's tests and remove the guard afterwards, so that tests collected or run
# in the same pytest process (test_generators and others) see the real functions.
L = None


@pytest.fixture(scope="module", autouse=True)
def _labeller_module():
    global L
    L = _load()
    yield L
    L.uninstall_guard()
    sys.modules.pop("labeller_under_test", None)


TREE = ast.parse(open(LAB, encoding="utf-8").read())
ALLOWED = json.load(open(ALLOW, encoding="utf-8"))


def _imports(tree):
    """[(module, [symbols], enclosing function or None)] of every import, at any level, including
    importlib.import_module / __import__ with constant strings."""
    out = []

    def visit(node, fn):
        for ch in ast.iter_child_nodes(node):
            f = ch.name if isinstance(ch, (ast.FunctionDef, ast.AsyncFunctionDef)) else fn
            if isinstance(ch, ast.Import):
                for a in ch.names:
                    out.append((a.name, [], fn))
            elif isinstance(ch, ast.ImportFrom):
                mod = ("." * ch.level) + (ch.module or "")
                out.append((mod, [a.name for a in ch.names], fn))
            elif isinstance(ch, ast.Call):
                name = ch.func.attr if isinstance(ch.func, ast.Attribute) else getattr(ch.func, "id", None)
                if name in ("import_module", "__import__") and ch.args and isinstance(ch.args[0], ast.Constant):
                    out.append((str(ch.args[0].value), [], fn))
            visit(ch, f)

    visit(tree, None)
    return out


PROJECT = ("validation", "generators", "research", "opsim")
STDLIB_OK = {"__future__", "os", "argparse", "functools", "inspect", "hashlib", "io", "json", "math", "pickle",
             "platform", "re", "sys", "time", "dataclasses", "subprocess", "ctypes", "numpy", "scipy",
             "scipy.optimize", "scipy.stats", "pandas"}


# ------------------------------------------------------------------------------------------------- isolation


def test_import_lint_allow_list():
    allowed = ALLOWED["allowed"]
    forbidden = ALLOWED["forbidden_modules"]
    bad = []
    for mod, syms, fn in _imports(TREE):
        if mod.startswith("."):
            bad.append((mod, "relative import"))
            continue
        top = mod.split(".")[0]
        if any(mod == f or mod.startswith(f + ".") for f in forbidden):
            bad.append((mod, "forbidden module"))
            continue
        if top not in PROJECT:
            if mod not in STDLIB_OK:
                bad.append((mod, "unexpected third-party or stdlib module"))
            continue
        if top == "opsim":
            continue
        if mod not in allowed:
            bad.append((mod, "not on the allow-list"))
            continue
        ok = allowed[mod]
        if ok != "*":
            for s in syms:
                if s not in ok:
                    bad.append((f"{mod}.{s}", "symbol not on the allow-list"))
        if mod == "validation.f4" and (fn is None or "f4" not in fn):
            bad.append((mod, f"validation.f4 imported outside an F4 function ({fn})"))
    assert not bad, bad


def test_no_forbidden_symbols_referenced():
    names = set()
    for node in ast.walk(TREE):
        if isinstance(node, ast.Name):
            names.add(node.id)
        elif isinstance(node, ast.Attribute):
            names.add(node.attr)
        elif isinstance(node, ast.alias):
            names.add(node.asname or node.name)
    hit = sorted(set(ALLOWED["forbidden_symbols"]) & names)
    assert not hit, hit


def test_harness_only_symbols():
    """write_bundle (renders with the full task) only in the harness renderer; draw_task only in load_draw."""
    for mod, syms, fn in _imports(TREE):
        if mod == "generators.bundle" and "write_bundle" in syms:
            assert fn == "_render_bundle", fn
        if mod == "generators.draws" and "draw_task" in syms:
            assert fn == "load_draw", fn


def test_source_pins_head():
    """The worktree's generators/, validation/ and opsim/ match the HEAD pin set exactly; a mismatch is refused."""
    got = L.check_pins(ROOT)
    assert got["pin_set"].startswith("HEAD-"), got["pin_set"]
    with pytest.raises(SystemExit):
        L.check_pins(ROOT, pins={"other": {"generators/x.py": "0" * 64}})


@pytest.mark.skipif(not os.path.isdir(SRC_0BC), reason="0bc65c2 export not present")
def test_source_pins_0bc65c2():
    assert L.check_pins(SRC_0BC)["pin_set"] == "0bc65c2"


# ------------------------------------------------------------------------------------- the planted-defect record


def test_record_key_only_in_strip_record():
    """The string constant naming the record appears only inside harness strip_record."""
    where = []

    def visit(node, fn):
        for ch in ast.iter_child_nodes(node):
            f = ch.name if isinstance(ch, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) else fn
            if isinstance(ch, ast.Constant) and ch.value == "mutation":
                where.append(fn)
            visit(ch, f)

    visit(TREE, None)
    assert where and set(where) == {"strip_record"}, where


def test_no_record_reader_names():
    names = set()
    for node in ast.walk(TREE):
        if isinstance(node, ast.Name):
            names.add(node.id)
        elif isinstance(node, ast.Attribute):
            names.add(node.attr)
        elif isinstance(node, (ast.FunctionDef, ast.ClassDef)):
            names.add(node.name)
        elif isinstance(node, ast.arg):
            names.add(node.arg)
        elif isinstance(node, ast.alias):
            names.add(node.asname or node.name)
    hit = sorted(set(ALLOWED["forbidden_names_record"]) & names)
    assert not hit, hit


def test_guarded_info_runtime():
    from dataclasses import dataclass, field

    @dataclass
    class T:
        info: dict = field(default_factory=dict)

    t = T(info={"mutation": {"ops": [{"op": "M1"}]}, "control": "fixed"})
    s = L.strip_record(t)
    assert "mutation" not in dict(s.info) and s.info["control"] == "fixed"
    # generator code (any other file) sees the key absent
    assert s.info.get("mutation") is None and "mutation" not in s.info
    # code of the labeller's own file raises
    ns = {}
    exec(compile("def probe(i):\n    return i.get('mutation')\n"
                 "def probe2(i):\n    return 'mutation' in i\n"
                 "def probe3(i):\n    return i['mutation']\n", L.__file__, "exec"), ns)
    for p in ("probe", "probe2", "probe3"):
        with pytest.raises(L.RecordAccessError):
            ns[p](s.info)
    # the original task is untouched
    assert "mutation" in t.info


def _pilot(name):
    p = os.path.join(PILOT, name)
    if not os.path.exists(p):
        pytest.skip(f"{p} not present")
    with open(p, "rb") as fh:
        return pickle.load(fh)


def test_record_blind_differential():
    """The labeller's state, gold, projection and hypotheses are the same whether or not the draw carried a record."""
    from dataclasses import replace

    t = _pilot("M1_2.pkl")
    assert "mutation" in t.info
    t2 = replace(t, info={k: v for k, v in t.info.items() if k != "mutation"})
    fam = L.load_families()
    outs = []
    for task in (t, t2):
        st = L.strip_record(task)
        setting = L.Setting("narrow", fam)
        g = L.gold_of(st, [f for f in st.faults if f.name not in L.SENSOR_FAULTS])
        b = L.Builder(st)
        d, ch = L.projection(st, b, setting)
        hyps, _, _ = L.enumerate_hypotheses(st, setting, g)
        outs.append(json.dumps(L.jsonable(dict(g=g, d=d.to_json(), ch=ch, h=[(h.hid, h.label(), h.mag_bounds,
                                                                               h.disjoint) for h in hyps])),
                               sort_keys=True))
    assert outs[0] == outs[1]


# -------------------------------------------------------------------------------------------------- families


def test_families_load_and_match_code():
    from generators.f4 import F4_BOUNDS_AB
    from opsim.design import ROUGH_PRIOR, U_MINOR
    from opsim.pump import ASBUILT_PRIOR

    fam = L.load_families()
    n, w = fam["settings"]["narrow"], fam["settings"]["wide"]
    assert {k: tuple(v) for k, v in n["asbuilt"]["box"].items()} == {k: tuple(v) for k, v in ASBUILT_PRIOR.items()}
    assert {k: tuple(v) for k, v in w["asbuilt"]["box"].items()} == {k: tuple(v) for k, v in F4_BOUNDS_AB.items()}
    assert tuple(n["roughness_ratio"]) == tuple(ROUGH_PRIOR) and tuple(n["u_minor"]) == tuple(U_MINOR)
    for k in ("f_q", "f_h", "s_h", "f_l", "s_l"):  # wide contains narrow
        assert w["asbuilt"]["box"][k][0] <= n["asbuilt"]["box"][k][0] and w["asbuilt"]["box"][k][1] >= \
            n["asbuilt"]["box"][k][1]
    th = fam["margins"]["thresholds"]
    assert abs(L.power_of(th["power_0.10"]) - 0.10) < 1e-5
    assert abs(th["ln3"] - np.log(3)) < 1e-6 and abs(th["ln10"] - np.log(10)) < 1e-6
    assert fam["margins"]["primary"] in th


def test_component_matches_gate():
    from validation.diagnosis import component

    for f in ("worn_pump", "wrong_impeller_or_trim", "reverse_rotation", "air_entrainment", "pump_running_slow",
              "blocked_suction_strainer", "check_valve_passing", "low_suction_level", "throttled_valve", "pipe_scaling",
              "leak", "clogged_filter", "uv_lamp_degraded", "pressure_sensor_fault", "flow_sensor_fault", "none"):
        for t in (None, "P1", "PT-101"):
            assert L.component(f, t) == component(f, t)


def test_iso_margin_sign_agrees(pump_model):
    from opsim.pump import AsBuilt, is_monotone, passes_iso9906

    rng = np.random.default_rng(7)
    ref = L.pump_reference(pump_model)
    n_bad = 0
    for _ in range(600):
        ab = AsBuilt(f_q=rng.uniform(0.9, 1.1), f_h=rng.uniform(0.92, 1.08), s_h=rng.uniform(-0.06, 0.06),
                     f_l=rng.uniform(0.8, 1.35), s_l=rng.uniform(-0.2, 0.2))
        m = pump_model.with_asbuilt(ab)
        q_g, h_g, eta_g, p2 = ref
        p = passes_iso9906(m, q_g, h_g, eta_g, "2B", p2)
        mm = L.iso_margin(m, ref)
        if abs(mm) > 1e-6 and (mm > 0) != p:
            n_bad += 1
        assert (L.mono_margin(m) > 0) == is_monotone(m)
    assert n_bad == 0


# ------------------------------------------------------------------------------------------------ cross-grading


def test_cross_grading_synthetic_pair():
    """D1's pattern on synthetic golds: the real grader both ways and the bridge."""
    from opsim.faults import Fault

    gs = L.gold_of(None, [Fault("throttled_valve", 37.116)])
    gw = L.gold_of(None, [Fault("throttled_valve", 37.1), Fault("wrong_impeller_or_trim", 4.5, "TP1")])
    cg = L.cross_grade(gs, gw)
    assert cg["robust"] and cg["consistent"]
    assert cg["hi"]["gold_star_in_w_prime"] == [False, "incomplete"]
    assert cg["hi"]["gold_prime_in_w_star"] == [False, "confident wrong"]
    # same name, far apart: disjoint at both brackets (|37 - 70| > 14 + 14)
    far = L.cross_grade(gs, L.gold_of(None, [Fault("throttled_valve", 70.0)]))
    assert far["robust"] and far["consistent"]
    # same name, between the brackets: disjoint only at the floor (|37 - 52| > 5 + 5 but < 28)
    mid = L.cross_grade(gs, L.gold_of(None, [Fault("throttled_valve", 52.0)]))
    assert not mid["robust"] and mid["tol_dependent"] and mid["consistent"]
    # overlapping
    near = L.cross_grade(gs, L.gold_of(None, [Fault("throttled_valve", 40.0)]))
    assert not near["robust"] and not near["tol_dependent"]
    assert near["hi"]["bridge"]["in_w_star"][0] and near["hi"]["bridge"]["in_w_prime"][0]
    # a sub-minimum fault does not count: trim 3 % is no fault, so the gold is w*'s and the answers overlap
    sub = L.cross_grade(gs, L.gold_of(None, [Fault("throttled_valve", 37.116), Fault("wrong_impeller_or_trim", 3.0)]))
    assert not sub["robust"] and not sub["tol_dependent"]
    # no fault against a fault
    nf = L.cross_grade(L.gold_of(None, []), L.gold_of(None, [Fault("wrong_impeller_or_trim", 4.2, "TP1")]))
    assert nf["robust"] and nf["hi"]["gold_star_in_w_prime"] == [False, "confident wrong"]


def test_overlap_interval_inverse():
    from opsim.faults import Fault

    lo, hi = L.overlap_interval(None, "pipe_scaling", 28.894, None, "lo")
    gs = L.gold_of(None, [Fault("pipe_scaling", 28.894)])
    for v, expect in ((lo - 0.01, True), (lo + 0.01, False), (hi - 0.01, False), (hi + 0.01, True)):
        cg = L.cross_grade(gs, L.gold_of(None, [Fault("pipe_scaling", v)]))
        assert cg["lo"]["analytic_disjoint"] == expect, (v, lo, hi)


# --------------------------------------------------------------------------------------------- seeds and paths


def test_refuses_census_k_outside_block():
    for k in (0, 9999, 10002, 11000, 11999, 12500, 12999, 13000, 14000, 14999, 15000):
        with pytest.raises(SystemExit):
            L.check_new_census_k(k)
    assert L.check_new_census_k(12000) == 12000 and L.check_new_census_k(12499) == 12499
    with pytest.raises(SystemExit):
        L.main(["--census", "F3/G-ind:11005", "--version-src", ROOT, "--out", "D:/worldparts-data/labeller/runs/t"])


def test_seed_guard_for_pickled_draws_and_slots():
    from types import SimpleNamespace

    for tid in ("ops-f3-c0005", "ops-f3-c9999"):
        with pytest.raises(SystemExit):
            L.slot_for(SimpleNamespace(task_id=tid, family="F3", generator="G-ind"))
    with pytest.raises(SystemExit):
        L.slot_for(SimpleNamespace(task_id="ops-f3-002", family="F3", generator="G-ind"), "census:F3/G-ind:42")
    assert L.check_existing_census_k(10022).startswith("earlier")
    assert L.check_existing_census_k(12006).startswith("labeller")
    with pytest.raises(SystemExit):
        L.check_existing_census_k(13500)


def test_narrowed_sub_blocks():
    """PREREG-H3A 3.3.6 (H3b item L2): new draws only from 12000-12499; the labeller-calibration sub-block
    12500-12999 is refused for new draws, for a pickle's own id and for --slot, also through ``main``; E2's
    development block 14000-14999 is accepted with its tag (by id and by --slot), never drawn; 15000 and above stays
    outside every block. A --slot override on a census draw may only repeat its own slot (review L2-1). The tag in
    the record, read-only use and the refusals of load_draw, --verify and main: test_pickle_k_guard_load_and_verify."""
    from types import SimpleNamespace

    out = ["--version-src", ROOT, "--out", "D:/worldparts-data/labeller/runs/t"]
    for k in (12000, 12003, 12499):
        assert L.check_new_census_k(k) == k
        assert L.check_existing_census_k(k) == "labeller development block"
    for k in (12500, 12750, 12999):
        with pytest.raises(SystemExit, match="labeller-calibration sub-block"):
            L.check_new_census_k(k)
        with pytest.raises(SystemExit, match="labeller-calibration sub-block"):
            L.check_existing_census_k(k)
        with pytest.raises(SystemExit, match="labeller-calibration sub-block"):
            L.slot_for(SimpleNamespace(task_id=f"ops-f3-c{k}", family="F3", generator="G-ind"))
        with pytest.raises(SystemExit, match="labeller-calibration sub-block"):
            L.main(["--census", f"F3/G-ind:{k}"] + out)
    for k in (14000, 14006, 14999):
        assert L.check_existing_census_k(k) == L.DEV_E2_TAG
        assert L.check_existing_census_k(k, "0" * 64) == L.DEV_E2_TAG
        with pytest.raises(SystemExit, match="new census draws only from census k 12000-12499"):
            L.check_new_census_k(k)
        with pytest.raises(SystemExit, match="new census draws only from census k 12000-12499"):
            L.main(["--census", f"F3/G-ind:{k}"] + out)
    slot, set_name = L.slot_for(SimpleNamespace(task_id="ops-f3-c14006", family="F3", generator="G-ind"))
    assert (slot.cell_slot, slot.task_id, set_name) == (14006, "ops-f3-c14006", "census")
    # a census draw's own k is checked first, and --slot may only repeat its own cell and k (review L2-1)
    cal, e2 = (SimpleNamespace(task_id=f"ops-f3-c{k}", family="F3", generator="G-ind") for k in (12500, 14006))
    for over in ("dev:ops-f3-002", "census:F3/G-ind:14006"):
        with pytest.raises(SystemExit, match="labeller-calibration sub-block"):
            L.slot_for(cal, over)
    slot, set_name = L.slot_for(e2, "census:F3/G-ind:14006")
    assert (slot.cell_slot, slot.task_id, set_name) == (14006, "ops-f3-c14006", "census")
    for over in ("dev:ops-f3-002", "census:F3/G-ind:14007", "census:F3/G-ind:12006", "census:F3/G-epa:14006"):
        with pytest.raises(SystemExit, match="differs from the census draw's own slot"):
            L.slot_for(e2, over)
    for over in ("census:F3/G-ind", "census:F3:14006", "dev:", "pool:F3/G-ind:14006"):
        with pytest.raises(SystemExit, match="--slot must be"):
            L.slot_for(e2, over)
    slot, set_name = L.slot_for(SimpleNamespace(task_id="ops-f3-002", family="F3", generator="G-ind"),
                                "census:F3/G-ind:14002")
    assert (slot.cell_slot, set_name) == (14002, "census")
    with pytest.raises(SystemExit, match="labeller-calibration sub-block"):
        L.slot_for(SimpleNamespace(task_id="ops-f3-002", family="F3", generator="G-ind"), "census:F3/G-ind:12500")
    for k in (15000, 19999):
        with pytest.raises(SystemExit, match="outside every development block"):
            L.check_existing_census_k(k)
    # the AV-min block is unchanged: a k13xxx pickle is still read only when the seed guard lists its sha256
    with pytest.raises(SystemExit, match="seed guard"):
        L.check_existing_census_k(13999, "0" * 64)


def test_pickle_k_guard_load_and_verify(tmp_path, monkeypatch, capsys):
    """H3b review L2-1 to L2-4: load_draw refuses a labeller-calibration pickle by its own id after unpickling, and by
    a k its path or --slot names before unpickling (a file that is no pickle is refused, not unpickled); --verify
    refuses it the same way; main refuses a k the --draw path names before run.json is written. A dev-e2 pickle is
    read with its tag in the record's locator, by id and by its own --slot, and nothing is written beside it."""
    import argparse
    from types import SimpleNamespace

    def pickled(folder, k):
        d = tmp_path / folder
        d.mkdir()
        with open(d / "task.pkl", "wb") as fh:
            pickle.dump(SimpleNamespace(task_id=f"ops-f3-c{k}", family="F3", generator="G-ind"), fh)
        return str(d / "task.pkl")

    def junk(folder):
        d = tmp_path / folder
        d.mkdir()
        (d / "task.pkl").write_bytes(b"not a pickle")
        return str(d / "task.pkl")

    def args(draw, slot=None):
        return argparse.Namespace(draw=draw, slot=slot, bundle=str(r1), draw_id="t/k-guard", dev=None, census=None)

    r1 = tmp_path / "r1"
    (r1 / "data").mkdir(parents=True)
    (r1 / "data" / "historian.csv").write_text("t\n")
    monkeypatch.setattr(L, "strip_record", lambda task: task)
    cal = pickled("a", 12500)
    for over in (None, "census:F3/G-ind:14006"):
        with pytest.raises(SystemExit, match="labeller-calibration sub-block"):
            L.load_draw(args(cal, over), {})
    for p, over in ((junk("k12500"), None), (os.path.dirname(junk("ops-f3-c12999-0")), None),
                    (junk("b"), "census:F3/G-ind:12750")):
        with pytest.raises(SystemExit, match="labeller-calibration sub-block"):
            L.load_draw(args(p, over), {})
    e2 = pickled("ops-f3-c14006-0", 14006)
    before = {rel: L.sha256_file(p) for rel, p in L.files_of(os.path.dirname(e2)).items()}
    for over in (None, "census:F3/G-ind:14006"):
        d = L.load_draw(args(e2, over), {})
        assert (d.locator["census_block"], d.set_name, d.slot.cell_slot) == (L.DEV_E2_TAG, "census", 14006)
        assert d.locator["sha256"] == before["task.pkl"] and d.bundle_dir == L._norm(str(r1))
    assert {rel: L.sha256_file(p) for rel, p in L.files_of(os.path.dirname(e2)).items()} == before
    with pytest.raises(SystemExit, match="differs from the census draw's own slot"):
        L.load_draw(args(e2, "dev:ops-f3-002"), {})
    # --verify: the pickle's own id after its hash is checked, a k its path names before it is read
    cert = dict(w_star=dict(locator=dict(kind="pickle", path=e2), sha256=before["task.pkl"], bundle_dir=str(r1)))
    state, _ = L._verify_inputs(cert, None, dict(ok=True, diffs={}))
    assert state.task_id == "ops-f3-c14006"
    for p in (cal, junk("k12999")):
        cert["w_star"].update(locator=dict(kind="pickle", path=p), sha256=L.sha256_file(cal))
        with pytest.raises(SystemExit, match="labeller-calibration sub-block"):
            L._verify_inputs(cert, None, dict(ok=True, diffs={}))
        cp = tmp_path / "cert.json"
        cp.write_text(json.dumps(cert), encoding="utf-8")
        assert L.main(["--verify", str(cp)]) == 1
        assert "labeller-calibration sub-block" in json.loads(capsys.readouterr().out)["error"]
    # main: before run.json (and before the process lowers its priority)
    monkeypatch.setattr(L, "SCRATCH", str(tmp_path))
    out = tmp_path / "run"
    for draw, over in ((junk("k12600"), None), (str(tmp_path / "c"), "census:F3/G-ind:12500")):
        with pytest.raises(SystemExit, match="labeller-calibration sub-block"):
            L.main(["--draw", draw, "--version-src", ROOT, "--out", str(out)] + (["--slot", over] if over else []))
        assert not out.exists()


def test_out_dir_guard():
    for bad in ("C:/tmp/x", os.path.join(ROOT, "work", "x"), "D:/worldparts-data/census/x"):
        with pytest.raises(SystemExit):
            L.check_out_dir(bad)
    L.check_out_dir("D:/worldparts-data/labeller/runs/ok")


# ---------------------------------------------------------------------------------------------------- metric


def test_metric_equals_truth_exports():
    from validation.realise import truth_exports

    t = _pilot("clean.pkl")
    st = L.strip_record(t)
    fam = L.load_families()
    m = L.Metric(st, L.Setting("narrow", fam), stride=1)
    ex = truth_exports(t)
    for s in st.sensors:
        a, b = m.star_mu[s.tag], ex["asimov"][s.tag]
        assert np.max(np.abs(a - b)) <= 1e-9 * max(1.0, float(np.max(np.abs(b)))), s.tag


def test_identity_rebuild_and_profiling():
    t = _pilot("clean.pkl")
    st = L.strip_record(t)
    fam = L.load_families()
    setting = L.Setting("narrow", fam)
    b = L.Builder(st)
    w = b.world(L.star_delta(st, b))
    assert L._max_sim_diff(st.sim, w.sim) == 0.0
    m = L.Metric(st, setting, stride=6)
    mw = m.means(w, keep_fault=True)
    kl, _, _ = m.kl(mw)
    assert kl == 0.0
    # a nearby world: profiled <= unprofiled
    from dataclasses import replace

    d = L.star_delta(st, b)
    ab = d.asbuilt[st.plant.unit.name]
    w2 = b.world(replace(d, asbuilt={st.plant.unit.name: replace(ab, f_h=ab.f_h * 1.002)}))
    mw2 = m.means(w2)
    k_p, _, _ = m.kl(mw2)
    k_u, _, _ = m.kl(mw2, profile=False)
    assert 0 < k_p <= k_u


def test_m1_projection_is_the_clean_twin():
    """p(w*) of an M1 draw reproduces the clean twin's simulation (frequency back at f_nom, reference recomputed)."""
    t = _pilot("M1_2.pkl")
    c = _pilot("clean.pkl")
    st = L.strip_record(t)
    fam = L.load_families()
    b = L.Builder(st)
    d, ch = L.projection(st, b, L.Setting("narrow", fam))
    assert ch and ch[0]["leaf"] == "drivers.f"
    w = b.world(d)
    assert L._max_sim_diff(c.sim, w.sim) == 0.0


# ------------------------------------------------------------------------------------------ decision rules


def _clean_state():
    t = _pilot("clean.pkl")
    return L.strip_record(t)


def _fake_search(st, setting, fits):
    fam = setting.fam
    b = L.Builder(st)
    ev = L.Evaluator(st, b, setting, None, None, fam)
    g = L.gold_of(st, [f for f in st.faults if f.name not in L.SENSOR_FAULTS])
    s = L.Search(st, setting, ev, g, 60.0)
    s.fits = list(fits)
    return s, g, b


def _violating_asbuilt(model, setting):
    """An as-built inside the setting's box that fails ISO 9906 2B (the wide box has them; the narrow one rarely)."""
    from opsim.pump import AsBuilt

    rng = np.random.default_rng(3)
    box = L.asbuilt_box(setting, model)
    ref = L.pump_reference(model)
    for _ in range(500):
        ab = AsBuilt(**{k: rng.uniform(*box[k]) for k in L.AB_KEYS})
        m = L.asbuilt_member(model, ab, setting, ref)
        if m["in_box"] and not m["iso9906_2B"]:
            return ab
    pytest.skip("no 2B-violating as-built found in the box")


def test_classify_rejects_non_member_witness():
    """A world outside the stated 2B tolerance never counts, however small its KL (the fit's penalty is soft)."""
    from dataclasses import replace

    from opsim.faults import Fault

    st = _clean_state()
    fam = L.load_families()
    setting = L.Setting("wide", fam)
    b = L.Builder(st)
    d0 = L.star_delta(st, b)
    unit = st.plant.unit.name
    bad_ab = _violating_asbuilt(st.plant.unit.pump, setting)
    hyp = L.Hyp("T1", (("wrong_impeller_or_trim", unit),), None, ((4.0, 15.0),), "single", "robust")
    d_bad = replace(d0, faults=(Fault("wrong_impeller_or_trim", 6.0, unit),), asbuilt={unit: bad_ab})
    f_bad = L.Fit(hyp, 1, "s1", np.zeros(1), d_bad, 1e-6, 1, 0.0, report=dict(kl=1e-6))
    s, g, _ = _fake_search(st, setting, [f_bad])
    c = L.classify(st, s, True, g, setting, fam)
    assert len(c["non_members"]) == 1 and "TP1.iso9906_2B" in c["non_members"][0]["member"]["failed"] or \
        any(x.endswith("iso9906_2B") for x in c["non_members"][0]["member"]["failed"])
    assert not any(v.startswith("non_identifiable") for v in c["cls"].values()), c["cls"]
    # the same fault with w*'s own (member) as-built is a witness
    d_ok = replace(d_bad, asbuilt=d0.asbuilt)
    f_ok = L.Fit(hyp, 1, "s1", np.zeros(1), d_ok, 1e-6, 1, 0.0, report=dict(kl=1e-6))
    s2, g2, _ = _fake_search(st, setting, [f_ok])
    c2 = L.classify(st, s2, True, g2, setting, fam)
    assert all(v == "non_identifiable" for v in c2["cls"].values()), c2["cls"]


def test_leak_classes_keep_witness_kinds_apart():
    m = {"a": 0.066, "b": 1.0986, "c": 2.3026}
    vint = {"a": "non_identifiable(tol_dependent)", "b": "non_identifiable", "c": "non_identifiable"}
    # no survivor: every non-identifiable margin is rescued
    assert L.leak_classes(vint, m, []) == {k: "rescued_by_leak" for k in m}
    # a tol-dependent survivor keeps the tol-dependent class and demotes the robust ones, it does not rescue them
    out = L.leak_classes(vint, m, [dict(kind="tol_dependent", kl=0.01)])
    assert out == {k: "non_identifiable(tol_dependent)" for k in m}
    # a robust survivor within a margin only
    out = L.leak_classes(vint, m, [dict(kind="robust", kl=1.5)])
    assert out == {"a": "rescued_by_leak", "b": "rescued_by_leak", "c": "non_identifiable"}
    # classes that are not non-identifiable are untouched
    assert L.leak_classes({"a": "absorbed"}, {"a": 0.066}, []) == {"a": "absorbed"}


def test_readings_generator_policy_and_margin():
    from types import SimpleNamespace

    from opsim.faults import Fault

    st = _clean_state()
    unit = st.plant.unit.name

    def fit(*faults):
        return SimpleNamespace(delta=SimpleNamespace(faults=tuple(faults)))

    trim = Fault("wrong_impeller_or_trim", 6.0, unit)
    thr = Fault("throttled_valve", 30.0)
    # trains never draw a trim or a pair, and draw the throttle in [25, 60]
    assert not L.reading_ok(st, "generator_policy", fit(trim), None)
    assert not L.reading_ok(st, "generator_policy", fit(thr, Fault("pipe_scaling", 20.0)), None)
    assert L.reading_ok(st, "generator_policy", fit(thr), None)
    assert not L.reading_ok(st, "generator_policy", fit(Fault("throttled_valve", 20.0)), None)
    assert L.reading_ok(st, "generator_policy", fit(), None)
    # the margin reading: both bounds of MAG_PRIOR, names without a prior unconstrained
    assert not L.reading_ok(st, "mag_margin", fit(Fault("wrong_impeller_or_trim", 4.5, unit)), None)
    assert L.reading_ok(st, "mag_margin", fit(trim, thr), None)
    assert not L.reading_ok(st, "mag_margin", fit(Fault("throttled_valve", 70.0)), None)
    assert L.reading_ok(st, "mag_margin", fit(Fault("air_entrainment", 3.6, unit)), None)
    assert L.names_ok(st, "generator_policy", (("throttled_valve", None),), False)
    assert not L.names_ok(st, "generator_policy", (("air_entrainment", unit),), False)
    h = L.Hyp("X", (("throttled_valve", None), ("wrong_impeller_or_trim", unit)), None, ((4.0, 80.0), (4.0, 15.0)))
    assert L.reading_bounds(h, "mag_margin") == ((25.0, 60.0), (5.0, 12.0))


def test_void_margins():
    cls = {"a": "non_identifiable", "b": "non_identifiable", "c": "misfit_answer_changing"}
    assert L.void_margins(cls, dict(roles=["best-disjoint"], backs=["b"])) == ["b"]
    assert L.void_margins(cls, dict(roles=["w-hat"], backs=[])) == ["c"]
    assert L.void_margins(cls, dict(kind="f4")) == ["a", "b"]


def test_bias_shift_reported():
    from dataclasses import replace

    st = _clean_state()
    fam = L.load_families()
    setting = L.Setting("narrow", fam)
    b = L.Builder(st)
    d = L.star_delta(st, b)
    ab = d.asbuilt[st.plant.unit.name]
    w = b.world(replace(d, asbuilt={st.plant.unit.name: replace(ab, f_h=ab.f_h * 1.002)}))
    m = L.Metric(st, setting, stride=6)
    rep = m.full_report(m.means(w))
    assert rep["bias_shift"] and rep["bias_shift_max"]["shift_frac"] >= 0
    for v in rep["bias_shift"].values():
        assert v["total_frac"] <= 1.0 + 1e-9  # profiled biases stay inside the box


# ---------------------------------------------------------------------------------------------- runtime tripwire

_TRIP = """
import sys, json, importlib.util, argparse
spec = importlib.util.spec_from_file_location("lab", {lab!r})
L = importlib.util.module_from_spec(spec); sys.modules["lab"] = L; spec.loader.exec_module(L)
src = L.check_source_root({root!r})
a = argparse.Namespace(draw={draw!r}, dev=None, census=None, slot=None, bundle={bundle!r}, draw_id={did!r})
d = L.load_draw(a, src)
fam = L.load_families()
{body}
import generators.screen as S
try:
    S.screen_f3(None)
    stubbed = False
except L.IsolationError:
    stubbed = True
au = L.isolation_audit(d.state.family)
print(json.dumps(dict(audit=au, stubbed=stubbed, out=out, pin_set=src["pin_set"])))
"""

_DECIDE = """
r = L.decide(d, "narrow", fam, 0.05)
out = dict(cls=r.get("class"), iso=r.get("isolation"))
"""

_VFULL = """
cert = json.load(open({cert!r}, encoding="utf-8"))
st = d.state
setting = L.Setting("narrow", fam)
b = L.Builder(st)
observed, masks = L.historian_masks(d.files, st)
ev = L.Evaluator(st, b, setting, masks, observed, fam)
pd_, _ = L.projection(st, b, setting)
g_star = L.gold_of(st, [f for f in st.faults if f.name not in L.SENSOR_FAULTS])
search = L.Search(st, setting, ev, g_star, 60.0)
search.base = pd_
delta = L.delta_from_json(cert["world_delta"], st.plant, st.archetype)
faults = tuple((f.name, None if f.name in L.TARGETLESS else f.target) for f in delta.faults)
hyp = L.Hyp(cert["search"]["hypothesis_id"], faults, None, tuple(L.vocab_bounds(n) for n, _ in faults))
fit = L.Fit(hyp, cert["search"]["stage"], cert["search"]["start"], L.np.array(cert["search"]["x"]), delta,
            cert["metric"]["kl"], 1, 0.0, report=dict(kl=cert["metric"]["kl"]))
g = L.gold_of(st, delta.faults)
row = dict(fit=fit, gold=g, sensor=None, grades=L.cross_grade(g_star, g), kl=cert["metric"]["kl"],
           member=search.member(delta))
mask = fam["plant_inp_mask"]["train"]
leak = L.leak_probe(st, b, pd_, d.slot, d.set_name, mask, fam, d.files)
vf = L.v_full(st, search, [row], mask, d.files, setting, search_rows=[row])
out = dict(leak=leak["leak_present"], survivors=[(s["kind"], s["kl"]) for s in vf["survivors"]])
"""


def _tripwire(root, draw, body, bundle=None, did="tripwire"):
    code = _TRIP.format(lab=LAB, root=root, draw=draw, bundle=bundle, did=did, body=body)
    env = dict(os.environ, PYTHONPATH=root, OPENBLAS_NUM_THREADS="1")
    out = subprocess.run([sys.executable, "-P", "-c", code], capture_output=True, text=True, env=env, timeout=900)
    assert out.returncode == 0, out.stderr[-3000:]
    res = json.loads(out.stdout.strip().splitlines()[-1])
    au = res["audit"]
    assert au["ok"] and not au["violations"], au
    tol = ALLOWED["runtime_guard"]
    for mod, who in au["forbidden_loaded"].items():
        assert mod in tol and who in tol[mod]["via"], (mod, who)
    if "generators.screen" in au["forbidden_loaded"]:
        assert res["stubbed"]
    # the labeller itself never calls a forbidden module: every logged call comes from a generator module
    for k in au["calls"]:
        assert k.split(" <- ")[1].startswith("generators."), k
    return res


def test_runtime_tripwire_f3_train():
    """A light F3 train decision in a fresh python -P process (no import before the labeller's guard): the only
    forbidden modules loaded are the tolerated transitive ones, through their declared importers; the screen's
    callables are stubs."""
    p = os.path.join(PILOT, "M1_2.pkl")
    if not os.path.exists(p):
        pytest.skip("pilot draw not present")
    res = _tripwire(ROOT, p, _DECIDE)
    assert res["out"]["iso"]["ok"]
    assert "generators.screen" in res["audit"]["forbidden_loaded"]


def test_runtime_tripwire_f3_station():
    p = "D:/worldparts-data/labeller/fixtures/ops-f3-c12000-0/task.pkl"
    bdir = "D:/worldparts-data/labeller/bundles/head_census_F3-G-ind_k12000/r1"
    if not (os.path.exists(p) and os.path.isdir(bdir)):
        pytest.skip("station fixture not present")
    res = _tripwire(ROOT, p, _DECIDE, bundle=bdir, did="tripwire-station")
    assert res["out"]["iso"]["ok"]


def test_runtime_tripwire_vfull_0bc65c2():
    """The leak probe and V_full (the writers, the leaky .inp writer, the polish) on D3 at 0bc65c2, with D3's
    narrow witness: no forbidden module beyond the tolerated ones."""
    draw = "D:/worldparts-data/census/controls-final/0bc65c2/dev/ops-f3-002/a003"
    cert = ("D:/worldparts-data/labeller/runs/dev-20261007-0bc2/certs/0bc65c2_dev_ops-f3-002_a003/"
            "narrow-best-disjoint-H17-s1.json")
    if not (os.path.isdir(SRC_0BC) and os.path.isdir(draw) and os.path.exists(cert)):
        pytest.skip("0bc65c2 D3 fixture not present")
    res = _tripwire(SRC_0BC, draw, _VFULL.replace("{cert!r}", repr(cert)), did="tripwire-d3")
    assert res["pin_set"] == "0bc65c2"
    assert res["out"]["leak"] is True


# --------------------------------------------------------------------------- sub-minimum faults (design v3, section 10)

HEAD_BUNDLE = "D:/worldparts-data/labeller/bundles/head_pilot_k10022_clean/r1"
D3 = "D:/worldparts-data/census/controls-final/0bc65c2/dev/ops-f3-002/a003"
D3_CERT = ("D:/worldparts-data/labeller/runs/dev-20261008-review/certs/0bc65c2_dev_ops-f3-002_a003/"
           "narrow-best-disjoint-H17-s1.json")
TRIM, AIR, THR, WORN = "wrong_impeller_or_trim", "air_entrainment", "throttled_valve", "worn_pump"


def _rule(st=None, setting="wide"):
    fam = L.load_families()
    return L.SubRule(L.load_submin(), st, L.Setting(setting, fam), L.sha256_file(L.SUBMIN_PATH))


def _bundle(path):
    if not os.path.isdir(path):
        pytest.skip(f"{path} not present")
    return {rel: open(p, "rb").read() for rel, p in L.files_of(path).items()}


def _old_labeller():
    """The labeller at d877b26 (before the switch), loaded beside this one from git, in memory (the regression
    reference; no file is written: its __file__ names a path beside this one's, so that its data files resolve)."""
    name = "labeller_d877b26"
    if name in sys.modules:
        return sys.modules[name]
    r = subprocess.run(["git", "-C", ROOT, "show", "d877b26:research/labeller.py"], capture_output=True)
    if r.returncode != 0:
        pytest.skip("d877b26 not reachable")
    mod = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader=None))
    mod.__file__ = os.path.join(ROOT, "research", "labeller_d877b26.py")
    sys.modules[name] = mod
    exec(compile(r.stdout, mod.__file__, "exec"), mod.__dict__)
    return mod


def test_submin_off_is_classic():
    """Design v3 test 1: with the switch off, hypotheses (H, S and P ids, faults, bounds, kinds, disjoint labels),
    membership on 200 random deltas, rows and classes are those of d877b26 (class for class, number for number)."""
    from dataclasses import replace

    from opsim.faults import Fault

    O = _old_labeller()
    t = _pilot("M1_2.pkl")
    st = L.strip_record(t)
    fam = L.load_families()
    unit = st.plant.unit.name
    rng = np.random.default_rng(11)
    for sname in ("narrow", "wide"):
        sn, so = L.Setting(sname, fam), O.Setting(sname, fam)
        g = L.gold_of(st, [f for f in st.faults if f.name not in L.SENSOR_FAULTS])
        hn, _, _ = L.enumerate_hypotheses(st, sn, g)
        ho, _, _ = O.enumerate_hypotheses(st, so, g)
        assert [(h.hid, h.faults, h.sensor, h.mag_bounds, h.kind, h.disjoint, h.note, h.label()) for h in hn] == \
            [(h.hid, h.faults, h.sensor, h.mag_bounds, h.kind, h.disjoint, h.note, h.label()) for h in ho]
        bn, bo = L.Builder(st), O.Builder(st)
        d0 = L.star_delta(st, bn)
        for _ in range(100):
            ab = d0.asbuilt[unit]
            ab2 = replace(ab, f_h=ab.f_h * rng.uniform(0.95, 1.05), f_q=ab.f_q * rng.uniform(0.94, 1.06))
            faults = (Fault(TRIM, float(rng.uniform(3.0, 16.0)), unit), Fault(THR, float(rng.uniform(15.0, 85.0))))
            d = replace(d0, faults=faults[: int(rng.integers(0, 3))], asbuilt={unit: ab2},
                        f_dol=d0.f_dol + float(rng.uniform(-0.8, 0.8)) if d0.f_dol is not None else None)
            assert L.member_flags(st, bn, sn, d) == O.member_flags(st, bo, so, d)
        # stage-1 order (P ids are formed there) on a synthetic stage-0 ranking
        orders = []
        for M, s_, hs in ((L, sn, hn), (O, so, ho)):
            ev = M.Evaluator(st, M.Builder(st), s_, None, None, fam)
            se = M.Search(st, s_, ev, g, 60.0)
            fits = [M.Fit(h, 0, "s0", np.zeros(1), d0, float(k), 1, 0.0) for k, h in enumerate(hs)
                    if h.sensor is None]
            se.fits, se.stage0 = fits, {f.hyp.hid: f.kl_fit for f in fits}
            se._rank0()
            orders.append([(h.hid, h.faults, h.kind, h.disjoint) for h in se._stage1_order(False)])
        assert orders[0] == orders[1]
        # rows and classes on a fake search (w* only through kl_o_doc)
        fits_n, fits_o = [], []
        specs = [((Fault(TRIM, 4.5, unit),), 1e-6), ((Fault(TRIM, 3.0, unit),), 0.5), ((Fault(THR, 30.0),), 2.0)]
        for k, (fl, kl) in enumerate(specs):
            h = L.Hyp(f"T{k}", ((fl[0].name, unit if fl[0].name == TRIM else None),), None,
                      (L.vocab_bounds(fl[0].name),))
            fits_n.append(L.Fit(h, 1, "s1", np.zeros(1), replace(d0, faults=fl), kl, 1, 0.0, report=dict(kl=kl)))
            ho_ = O.Hyp(h.hid, h.faults, None, h.mag_bounds)
            fits_o.append(O.Fit(ho_, 1, "s1", np.zeros(1), replace(d0, faults=fl), kl, 1, 0.0, report=dict(kl=kl)))
        for star_in in (True, False):
            sn_, gn, _ = _fake_search(st, sn, fits_n)
            ev = O.Evaluator(st, O.Builder(st), so, None, None, fam)
            so_ = O.Search(st, so, ev, gn, 60.0)
            so_.fits = list(fits_o)
            cn, co = L.classify(st, sn_, star_in, gn, sn, fam), O.classify(st, so_, star_in, gn, so, fam)
            assert cn["cls"] == co["cls"] and cn["kl_o"] == co["kl_o"]
            assert {rd: v["cls"] for rd, v in cn["readings"].items()} == \
                {rd: v["cls"] for rd, v in co["readings"].items()}
            assert [(r["kl"], r["grades"]["robust"], r["member"]["ok"]) for r in cn["rows"]] == \
                [(r["kl"], r["grades"]["robust"], r["member"]["ok"]) for r in co["rows"]]
        # the early stop on the same fake fits: the same verdict and reason, with and without a stopping world
        for sub_n, sub_o in ((fits_n[1:], fits_o[1:]), (fits_n, fits_o)):
            sn_, _, _ = _fake_search(st, sn, sub_n)
            so_ = O.Search(st, so, O.Evaluator(st, O.Builder(st), so, None, None, fam), gn, 60.0)
            so_.fits = list(sub_o)
            assert (sn_._early(), sn_.stopped) == (so_._early(), so_.stopped)
    # --band with the switch off: the parsed spec is re-serialised for band_profile; it gives the old string's grid
    for old in ("wrong_impeller_or_trim:4:8:0.25", "air_entrainment:0:6:0.25", "throttled_valve:20:40.5:0.5"):
        (_, nm, lo, hi, step), = L.parse_band_specs([old])
        new = ":".join([nm, repr(lo), repr(hi), repr(step)])

        def grid(spec):
            _, a, b, s = spec.split(":")
            return np.round(np.arange(float(a), float(b) + 0.5 * float(s), float(s)), 6)

        assert np.array_equal(grid(new), grid(old))


def test_submin_ranges_from_ticket():
    """Test 2: every sub box is [L, m_min) of the ticket (task.json and MAGNITUDE_RANGE, at HEAD and 0bc65c2); both
    pressure-sensor texts pass; uv starts at a0; a mismatch and a G-epa draw give out_of_scope."""
    from types import SimpleNamespace

    from validation.spec import MAGNITUDE_RANGE

    cfg = L.load_submin()
    st = _clean_state()
    rule = _rule(st)
    for path in (HEAD_BUNDLE, os.path.join(D3, "r1")):
        files = _bundle(path)
        ok, why, used = L.submin_scope(SimpleNamespace(generator="G-ind"), files, cfg)
        assert ok, why
        vocab = json.loads(files["task.json"])["keys"]["diagnosis"]["vocabulary"]
        for name, (lo, hi, mmin) in rule.ranges.items():
            assert tuple(MAGNITUDE_RANGE[name]) == (lo, hi) and vocab[name]["range"] == [lo, hi]
            assert vocab[name]["m_min"] == mmin
            a, b = rule.sub_box(name)
            assert b == pytest.approx(mmin - 1e-6 * (hi - lo), rel=0, abs=1e-15)
            assert a == (rule.a0() if name == "uv_lamp_degraded" else lo)
        assert used["pressure_sensor_fault"]["task_md"] == ["2 x the transmitter's stated accuracy",
                                                            "-6 to 6 x the transmitter's stated accuracy"]
        bad = dict(files, **{"task.md": files["task.md"].replace(b"-6 to 6 x the transmitter", b"-5 to 5 x the "
                                                                 b"transmitter")})
        assert not L.submin_scope(SimpleNamespace(generator="G-ind"), bad, cfg)[0]
        bad = dict(files, **{"task.json": files["task.json"].replace(b'"m_min": 4.0', b'"m_min": 4.5')})
        assert not L.submin_scope(SimpleNamespace(generator="G-ind"), bad, cfg)[0]
        ok, why, _ = L.submin_scope(SimpleNamespace(generator="G-epa"), files, cfg)
        assert not ok and "G-epa" in why[0]
    assert rule.a0() > 0 and rule.member_low("uv_lamp_degraded") == rule.a0()


def test_submin_membership():
    """Test 3: W_D+ membership, the effect edges, and the readings on side variants (E9)."""
    from dataclasses import replace

    from opsim.faults import Fault

    st = _clean_state()
    fam = L.load_families()
    unit = st.plant.unit.name
    b = L.Builder(st)
    d0 = L.star_delta(st, b)
    for sname in ("narrow", "wide"):
        s = L.Setting(sname, fam)
        rule = _rule(st, sname)
        assert rule.member_flags(b, s, replace(d0, faults=(Fault(TRIM, 3.9, unit),)))["ok"]
        assert not L.member_flags(st, b, s, replace(d0, faults=(Fault(TRIM, 3.9, unit),)))["ok"]
        assert not rule.member_flags(b, s, replace(d0, faults=(Fault(TRIM, -0.1, unit),)))["ok"]
        assert not L.member_flags(st, b, s, replace(d0, faults=(Fault(TRIM, -0.1, unit),)))["ok"]
        # leak 0 and check valve 0 are absent; a low level at 0 is present (the minimum operating level)
        assert rule.member_flags(b, s, replace(d0, faults=(Fault("leak", 0.0),)))["ok"]
        assert not rule.has_effect("leak", None, 0.0) and not rule.has_effect("check_valve_passing", "P2", 0.0)
        assert rule.has_effect("low_suction_level", None, 0.0)
        # below r0 and below the realised roughness ratio: no effect
        assert not rule.has_effect("clogged_filter", None, rule.r0() - 0.01)
        assert rule.has_effect("clogged_filter", None, 1.29) == (1.29 > rule.r0())
        le = rule.l_eff("pipe_scaling", None, d0.leaves)
        assert not rule.has_effect("pipe_scaling", None, le - 0.01, d0.leaves)
        assert rule.has_effect("pipe_scaling", None, le + 0.01, d0.leaves)
    rule = _rule(st)

    def row(*faults):
        f = L.Fit(L.Hyp("X", ()), 1, "s1", np.zeros(0), replace(d0, faults=tuple(faults)), 0.0, 1, 0.0)
        wf = rule.views(faults)
        return dict(fit=f, sensor=None, n_sub=sum(v["side"] == "sub" for v in wf), forced=False, source="stage1")

    sub = row(Fault(THR, 30.0), Fault(TRIM, 3.9, unit))
    assert not L.admits("generator_policy", sub, st, L.Setting("wide", fam))
    assert not L.admits("generator_policy", row(Fault("pipe_scaling", 5.0)), st, L.Setting("wide", fam))
    assert L.admits("generator_policy", row(Fault(THR, 30.0)), st, L.Setting("wide", fam))
    assert L.admits("mag_margin", sub, st, L.Setting("wide", fam))
    h = L.Hyp("B01", ((THR, None), (TRIM, unit)), None, ((20.0, 80.0), rule.sub_box(TRIM)), "variant", "no",
              sides=("counted", "sub"))
    assert L.reading_bounds(h, "mag_margin") == ((25.0, 60.0), (0.0, 4.0 - 1.5e-5))
    h2 = L.Hyp("B02", ((TRIM, unit),), None, ((4.0, 15.0),), "variant", "robust", sides=("counted",))
    assert L.reading_bounds(h2, "mag_margin") == ((5.0, 12.0),)
    assert L.reading_bounds(h, "generator_policy") is None


def test_counting_at_threshold():
    """Test 4: c+ counts and c- does not (physical and sensor faults); m_min counts; gold_of drops sub-minimum
    faults."""
    from opsim.faults import Fault

    st = _clean_state()
    rule = _rule(st)
    for name, (lo, hi, mmin) in rule.ranges.items():
        assert L.counted(name, rule.c_plus(name)) and not L.counted(name, rule.c_minus(name))
        assert L.counted(name, mmin)
        assert rule.c_plus(name) - mmin == pytest.approx(1e-6 * (hi - lo))
    pt = next(s for s in st.sensors if s.kind == "pressure")
    acc = st.tag(pt.tag).accuracy_units()
    nm = "pressure_sensor_fault"
    assert rule.eps(nm, pt.tag) == pytest.approx(1.2e-5 * acc)
    for sg in (1.0, -1.0):
        assert L.counted(nm, sg * rule.c_plus(nm, pt.tag), st, pt.tag)
        assert not L.counted(nm, sg * rule.c_minus(nm, pt.tag), st, pt.tag)
    g = L.gold_of(st, [Fault(THR, 37.0), Fault(TRIM, 3.99, "TP1")])
    assert g["faults"] == [THR]
    assert L.gold_of(st, [Fault(TRIM, rule.c_minus(TRIM), "TP1")])["label"] == "no_fault"


def test_tau_table():
    """Test 5: tau_lo and tau_hi at m_min equal section 5.2's table, with the caps at L_eff; tau_lo <= tau_hi."""
    st = _clean_state()
    rule = _rule(st)
    hi = {WORN: 5.25, "pump_running_slow": 2.625, TRIM: 2.625, "blocked_suction_strainer": 0.525,
          "low_suction_level": 0.525, AIR: 1.05, THR: 14.0, "check_valve_passing": 3.5, "clogged_filter": 0.35,
          "pipe_scaling": 8.575, "leak": 3.5, "uv_lamp_degraded": 10.5}
    lo = {WORN: 1.0, "pump_running_slow": 1.0, TRIM: 1.0, "blocked_suction_strainer": 0.1, "low_suction_level": 0.1,
          AIR: 0.5, THR: 5.0, "check_valve_passing": 0.6, "pipe_scaling": 1.6, "leak": 0.4, "uv_lamp_degraded": 3.0}
    for name, (_, _, mmin) in rule.ranges.items():
        th, tl = rule.tau(name, None, "hi"), rule.tau(name, None, "lo")
        assert th == pytest.approx(hi[name]) and tl <= th
        if name in lo:
            assert tl == pytest.approx(lo[name])
        cap = mmin - rule.l_eff(name)
        assert rule.tau(name, None, "hi", "sub") == pytest.approx(min(hi[name], cap))
        assert rule.tau(name, None, "lo", "sub") <= rule.tau(name, None, "hi", "sub")
    assert rule.tau(WORN, None, "hi", "sub") == 5.0 and rule.tau("leak", None, "hi", "sub") == 2.0
    assert rule.tau("clogged_filter", None, "lo") == pytest.approx(max(0.039, 0.01 / L.rated_clean_drop_bar(st)))
    pt = next(s for s in st.sensors if s.kind == "pressure")
    acc = st.tag(pt.tag).accuracy_units()
    assert rule.tau("pressure_sensor_fault", pt.tag, "hi") == pytest.approx(2.1 * acc)
    assert rule.tau("pressure_sensor_fault", pt.tag, "lo") == pytest.approx(0.5 * acc)
    assert rule.tau("pressure_sensor_fault", pt.tag, "hi", "sub") == pytest.approx(2.0 * acc)


def _flip_case(rule, st, gold_faults, wit_faults, wit_bounds=None, sens=None):
    from opsim.faults import Fault

    gs = L.gold_of(st, [Fault(n, m, t) for n, m, t in gold_faults])
    vs = rule.views([Fault(n, m, t) for n, m, t in gold_faults])
    phys = [Fault(n, m, t) for n, m, t in wit_faults]
    hyp = None
    if wit_bounds is not None:
        hyp = L.Hyp("X", tuple((n, None if n in L.TARGETLESS else t) for n, _, t in wit_faults), None,
                    tuple(wit_bounds))
    gw = L.gold_of(st, phys, sens)
    w = rule.views(phys, sens, hyp)
    return {b: rule.flip_test(w, gw, b, vs, gs) for b in ("hi", "lo")}


def test_flip_closure():
    """Test 6: the both-sided flip closure on synthetic golds (no simulation)."""
    st = _clean_state()
    rule = _rule(st)
    u = "TP1"
    pt = next(s for s in st.sensors if s.kind == "pressure")
    acc = st.tag(pt.tag).accuracy_units()

    def ps(k):
        return dict(name="pressure_sensor_fault", tag=pt.tag, sign=1.0, magnitude=k * acc)

    th = (THR, 37.0, None)
    cases = [
        ([th], [th, (TRIM, 4.09, u)], None, None, (False, False)),
        ([th], [th, (TRIM, 5.5, u)], None, None, (False, True)),
        ([th], [th, (TRIM, 7.0, u)], None, None, (True, True)),
        ([th], [th, (TRIM, 6.625, u)], [(20.0, 80.0), (6.625, 15.0)], None, (True, True)),
        ([th], [th, (AIR, 4.05, u)], [(20.0, 80.0), (4.05, 6.0)], None, (True, True)),
        ([th], [th, (AIR, 4.0499, u)], None, None, (False, True)),
        ([(TRIM, 5.388, u)], [(TRIM, 3.9, u)], None, None, (False, False)),
        ([(TRIM, 6.044, u)], [(TRIM, 3.99, u)], None, None, (False, True)),
        ([(TRIM, 7.0, u)], [(TRIM, 3.9, u)], None, None, (False, True)),
        ([(TRIM, 9.0, u)], [(TRIM, 5.5, u)], None, None, (False, True)),
        ([(TRIM, 5.388, u)], [(WORN, 5.5, u)], None, None, (False, True)),
        ([(TRIM, 5.229, u)], [(TRIM, 1.0, u)], None, None, (False, True)),
        ([(WORN, 11.9, u)], [(WORN, 10.19, u), (AIR, 4.39, u)], None, None, (True, True)),
        ([], [(TRIM, 4.1, u), (AIR, 3.1, u)], None, None, (False, False)),
        ([("pipe_scaling", 28.894, None)], [("pipe_scaling", 28.894, None), (TRIM, 4.07, u)], None, None,
         (False, False)),
        ([], [], None, ps(2.1), (False, False)),
        ([], [], None, ps(2.6), (False, True)),
    ]
    for gold, wit, bnds, sens, (want_hi, want_lo) in cases:
        res = _flip_case(rule, st, gold, wit, bnds, sens)
        assert (res["hi"]["interior"], res["lo"]["interior"]) == (want_hi, want_lo), (gold, wit, sens, res["hi"])
    # gold trim 5.229 against a sub-minimum trim 1.0: hi has no witness-side S, so gold near threshold
    res = _flip_case(rule, st, [(TRIM, 5.229, u)], [(TRIM, 1.0, u)])
    assert res["hi"]["gold_near"] and res["hi"]["S"] is None
    # D1's narrow witness: S is the trim; the witness on the sub side of the gold's trim: S is the witness's trim
    res = _flip_case(rule, st, [th], [th, (TRIM, 4.09, u)])
    assert res["hi"]["S_names"] == [TRIM] and not res["hi"]["gold_near"]
    res = _flip_case(rule, st, [(TRIM, 6.044, u)], [(TRIM, 3.99, u)])
    assert res["hi"]["S_names"] == [TRIM]
    # k13064's case: gold trim 5.388, witness worn 5.5: no witness-side flip alone overlaps
    res = _flip_case(rule, st, [(TRIM, 5.388, u)], [(WORN, 5.5, u)])
    assert res["hi"]["gold_near"]


def _fs(int_hi=float("inf"), int_lo=float("inf"), twin=None, gold_near=None, reason=None):
    return dict(int_kl={"hi": int_hi, "lo": int_lo}, twin=twin or {}, gold_near=gold_near or {}, reason=reason or {})


def _tw(member=True, overlaps=True, k=0.01, T=True, serves=("hi", "lo")):
    return dict(T={} if T else None, Tm={}, Tm_member=member, Tm_overlaps={"hi": overlaps, "lo": overlaps},
                K_twin=k, serves=serves, reason="")


def test_threshold_labels():
    """Test 7: the label function (section 6.3), the 5 x 5 summary words (6.4) with N3, the order across families
    (N2), candidates within the margin (R4), the candidate list (E2) and families (E5)."""
    inf = float("inf")
    mu = 0.066
    assert L.family_label(_fs(int_hi=0.01), mu, "hi")[0] == "interior"
    assert L.family_label(_fs(int_hi=0.01), mu, "lo")[0] == "interior"  # interior at hi is interior at lo (N3)
    assert L.family_label(_fs(twin={"hi": _tw(k=0.01)}), mu, "hi")[0] == "threshold_tie"
    assert L.family_label(_fs(twin={"hi": _tw(k=0.5)}), mu, "hi") == ("near_threshold", "twin_outside_margin")
    assert L.family_label(_fs(twin={"hi": _tw(member=False)}), mu, "hi") == ("undecided", "twin_not_member")
    assert L.family_label(_fs(twin={"hi": _tw(overlaps=False)}), mu, "hi") == ("undecided", "twin_disjoint")
    assert L.family_label(_fs(twin={"lo": _tw(serves=("hi",))}), mu, "lo")[0] == "undecided"
    assert L.family_label(_fs(gold_near={"hi": True}), mu, "hi")[0] == "gold_near_threshold"
    assert L.family_label(_fs(), mu, "hi") == ("undecided", "budget")
    assert L.family_label(None, mu, "hi") == ("undecided", "budget")
    labs = L.LABEL_ORDER
    # section 6.4's table, every cell (rows hi, columns lo); the first row is interior whatever lo says (N3)
    head = {"threshold_tie": "threshold tie", "near_threshold": "near-threshold",
            "gold_near_threshold": "gold near threshold", "undecided": "undecided"}
    tail = {"interior": "interior at the floor", "threshold_tie": "tie at the floor",
            "near_threshold": "separated at the floor", "gold_near_threshold": "gold near threshold at the floor",
            "undecided": "floor undecided"}
    for hi in labs:
        for lo in labs:
            h, lo2 = L.pair_labels(hi, lo)
            w = L.summary_words(h, lo2)
            if hi == "interior":
                assert lo2 == "interior" and w == "interior"
            elif hi == lo:
                assert w == head[hi], (hi, lo, w)
            else:
                assert w == f"{head[hi]}; {tail[lo]}", (hi, lo, w)
    assert L.summary_words("threshold_tie", "interior") == "threshold tie; interior at the floor"
    assert L.summary_words("threshold_tie", "near_threshold") == "threshold tie; separated at the floor"
    assert L.summary_words("undecided", "gold_near_threshold") == "undecided; gold near threshold at the floor"
    assert L.summary_words("near_threshold", "near_threshold") == "near-threshold"
    # a twin outside the reading at that margin (a parsimony reading drops it): undecided (section 6.3)
    assert L.family_label(_fs(twin={"hi": _tw(k=0.01)}), mu, "hi", lambda tm: False) == \
        ("undecided", "twin_not_in_reading")
    assert L.family_label(_fs(twin={"hi": _tw(k=0.01)}), mu, "hi", lambda tm: True)[0] == "threshold_tie"
    assert L.summary_words(None, "interior", tol_dependent=True) == "tol-dependent: interior at the floor"
    # order across families (N2)
    def rl(a, b):
        return L.reading_label({"A": (a, ""), "B": (b, "")}, {"A", "B"})[0]

    assert rl("near_threshold", "threshold_tie") == "threshold_tie"
    assert rl("undecided", "near_threshold") == "near_threshold"
    assert rl("gold_near_threshold", "undecided") == "gold_near_threshold"
    # a family without a candidate within the margin is recorded but does not enter
    assert L.reading_label({"A": ("near_threshold", ""), "B": ("threshold_tie", "")}, {"A"})[0] == "near_threshold"
    # candidates: five families whose best rows are worse than a sixth's four rows each keep their best row
    rows = {f"F{i}": [dict(fit=None, hid=f"H{i}", kl=1.0 + i)] for i in range(5)}
    rows["F9"] = [dict(fit=None, hid=f"H9{j}", kl=0.01 * (j + 1)) for j in range(4)]
    got = L.step_candidates(rows, 4)
    assert {r["hid"] for r in got} == {"H0", "H1", "H2", "H3", "H4", "H90"} and len(got) == 6
    got = L.step_candidates({"A": [dict(fit=None, hid="a", kl=0.5)], "B": rows["F9"]}, 4)
    assert [r["hid"] for r in got] == ["a", "H90", "H91", "H92"]
    # families: magnitude families and distractors (E5)
    from opsim.faults import Fault

    g9 = L.gold_of(None, [Fault(TRIM, 9.0, "TP1")])
    assert L.family_of(g9, L.gold_of(None, [Fault(TRIM, 5.5, "TP1")])) == f"{TRIM} (magnitude)"
    g37 = L.gold_of(None, [Fault(THR, 37.0)])
    fam_air = L.family_of(g37, L.gold_of(None, [Fault(THR, 37.4), Fault(AIR, 3.6, "TP1")]))
    assert fam_air == AIR and L.distractor_only(fam_air, ("air_entrainment", "reverse_rotation"))
    assert not L.distractor_only(TRIM, ("air_entrainment", "reverse_rotation"))
    assert inf > mu


def _sub_search(st, setting, fits, rule, files=None):
    fam = setting.fam
    b = L.Builder(st, rule=rule)
    observed, masks = L.historian_masks(files, st) if files else (None, None)
    ev = L.Evaluator(st, b, setting, masks, observed, fam)
    g = L.gold_of(st, [f for f in st.faults if f.name not in L.SENSOR_FAULTS])
    rule.set_star(g)
    s = L.Search(st, setting, ev, g, 60.0, rule=rule)
    s.fits = list(fits)
    s.base, _ = L.projection(st, b, setting)
    s.hyps, s.order, s.seeds, s.rank = [], [], {}, []
    return s, g, b


def test_twin_construction():
    """Test 8: on a light train state, T- differs from T only in S by exactly 2 eps (a counted-side and a sub-side
    witness, and a T at c+ + 0.05 eps); T's answer is disjoint and T-'s overlaps; the twin's KL is within the slope
    bound (minor 11)."""
    from dataclasses import replace

    from opsim.faults import Fault

    st = _clean_state()
    fam = L.load_families()
    setting = L.Setting("wide", fam)
    unit = st.plant.unit.name
    rule = _rule(st)
    s, g, b = _sub_search(st, setting, [], rule)
    run = L.SubRun(st, setting, fam, rule, s, s.base, True, g, False)
    e = rule.eps(TRIM)
    h = L.Hyp("H05", ((TRIM, unit),), None, ((4.0, 15.0),))
    for val, side in ((rule.c_plus(TRIM) + 0.05 * e, "counted"), (rule.c_minus(TRIM) - 0.05 * e, "sub")):
        if side == "sub":  # a sub-side witness needs a gold it overlaps once moved up: a synthetic trim 5 gold
            gs = L.gold_of(st, [Fault(TRIM, 5.0, unit)])
            run.g_star = rule.g_star = gs
            rule.wf_star = rule.views([Fault(TRIM, 5.0, unit)])
        d = replace(s.base, faults=(Fault(TRIM, val, unit),))
        f = L.Fit(h, 1, "s1", np.array([val]), d, 0.0, 1, 0.0)
        T = run.row(f)
        fl = rule.flip_test(T["wf"], T["gold"], "hi")
        assert fl["S_names"] == [TRIM]
        Tm, why = run.twin(T, T, fl["S"])
        assert Tm is not None, why
        mt = Tm["fit"].delta
        assert mt.asbuilt == d.asbuilt and mt.leaves == d.leaves and mt.f_dol == d.f_dol
        want = -2 * e if side == "counted" else 2 * e
        assert abs((mt.faults[0].magnitude - val) - want) <= 1e-6 * e
        assert Tm["fit"].x[0] == mt.faults[0].magnitude  # x follows the moved world (safety review, minor 6)
        an, gr = L.disjoint_at(run.g_star, T["gold"], "hi")
        assert an and gr
        assert run.overlaps(Tm, "hi")
        k3, _ = run.search.ev.report(replace(d, faults=(Fault(TRIM, val + 3 * e * (-1 if side == "counted"
                                                                                      else 1), unit),)))
        assert abs(Tm["kl"] - T["kl"]) <= 2 * abs(k3["kl"] - T["kl"]) + 1e-12


def test_side_variant_ids():
    """Test 9: classic ids and seeds are unchanged; variants carry B ids, a parent and sides; no sensor variant;
    duplicates of rules (a) and (b) are enumerated once (Default 29); a row's sides come from its fitted world
    (E10)."""
    from dataclasses import replace

    from opsim.faults import Fault

    t = _pilot("M1_2.pkl")
    st = L.strip_record(t)
    fam = L.load_families()
    for sname in ("narrow", "wide"):
        setting = L.Setting(sname, fam)
        rule = _rule(st, sname)
        g = L.gold_of(st, [f for f in st.faults if f.name not in L.SENSOR_FAULTS])
        hyps, star, star_sensor = L.enumerate_hypotheses(st, setting, g)
        rule.set_star(g)
        var = rule.side_variants(hyps, g, star, star_sensor)
        assert var and all(h.hid.startswith("B") and h.parent and h.sides and h.sensor is None for h in var)
        assert [h.hid for h in var] == [f"B{i + 1:02d}" for i in range(len(var))]
        keys = [frozenset((n, tg, sd) for (n, tg), sd in zip(h.faults, h.sides, strict=True)) for h in var]
        assert len(keys) == len(set(keys))
        for h in var:
            for (n, _tg), sd, (a, bb) in zip(h.faults, h.sides, h.mag_bounds, strict=True):
                assert (bb < rule.fault_range(n)[2]) == (sd == "sub")
                assert a >= 0.0
        # the classic ids and their Latin-hypercube seeds do not move (the variants come after every H and S id)
        hyps2, _, _ = L.enumerate_hypotheses(st, setting, g)
        assert [h.hid for h in hyps2] == [h.hid for h in hyps]
    # duplicates: (a) of H* + b and (b) give the same set of (fault, host, side)
    st2 = _clean_state()
    unit = st2.plant.unit.name
    gs = L.gold_of(st2, [Fault(THR, 37.0)])
    rule = _rule(st2)
    star = ((THR, None),)
    hyps = [L.Hyp("H01", (), None, (), "none"), L.Hyp("H02", star, None, ((20.0, 80.0),), "star", "no"),
            L.Hyp("H03", (star[0], (TRIM, unit)), None, ((20.0, 80.0), (4.0, 15.0)), "star_pair")]
    var = rule.side_variants(hyps, gs, star, None)
    assert any(dd["rule"] == "b" for dd in rule.variant_duplicates)
    labels = [h.label() for h in var]
    assert f"{THR}+{TRIM}@{unit}:sub" in labels and labels.count(f"{THR}+{TRIM}@{unit}:sub") == 1
    assert next(h for h in var if h.label() == f"{THR}+{TRIM}@{unit}:sub").disjoint == "no"
    # a counted-trim hypothesis whose fit lands at 3.9 % gives a row with the trim on its sub side
    b = L.Builder(st2)
    d = replace(L.star_delta(st2, b), faults=(Fault(TRIM, 3.9, unit),))
    v = rule.faults_of(d, None, L.Hyp("H05", ((TRIM, unit),), None, ((2.5, 5.5),)))
    assert [(x["name"], x["side"]) for x in v] == [(TRIM, "sub")]


def test_early_stop_submin():
    """Test 10: a tie-type witness at KL 1e-8 does not stop the search; an interior-at-hi witness does."""
    from dataclasses import replace

    from opsim.faults import Fault

    st = _clean_state()
    fam = L.load_families()
    setting = L.Setting("wide", fam)
    unit = st.plant.unit.name
    rule = _rule(st)
    s, g, b = _sub_search(st, setting, [], rule)
    h = L.Hyp("H05", ((TRIM, unit),), None, ((4.0, 15.0),))
    tie = L.Fit(h, 1, "s1", np.zeros(1), replace(s.base, faults=(Fault(TRIM, 4.1, unit),)), 1e-8, 1, 0.0,
                report=dict(kl=1e-8))
    s.fits = [tie]
    assert not s._early()
    far = L.Fit(h, 1, "s1", np.zeros(1), replace(s.base, faults=(Fault(TRIM, 7.0, unit),)), 1e-8, 1, 0.0,
                report=dict(kl=1e-8))
    s.fits = [tie, far]
    assert s._early() and s.stopped == "interior_witness_below_strictest_margin"


def _prow(hid, kl, nc, nf=None, disjoint=True, label="identified", faults=("x",)):
    from types import SimpleNamespace

    hyp = SimpleNamespace(label=lambda: hid, hid=hid)
    g = dict(label=label, faults=list(faults), magnitudes={}, targets={})
    fit = SimpleNamespace(hyp=hyp, delta=SimpleNamespace(faults=(), sensor=None))
    return dict(fit=fit, sensor=None, kl=kl, n_counted=nc, n_fitted=nc if nf is None else nf, gold=g,
                grades=dict(robust=disjoint, tol_dependent=False), member=dict(ok=True), forced=False,
                source="stage1", n_sub=0)


def test_parsimony():
    """Test 11: the sentence's detection, counted against fitted counts, parsimony_conflict ahead of NI with its
    boundary mark (E1), w*'s row dropping pair witnesses (Default 27), primary, and the counterfactual reading."""
    cfg = L.load_submin()
    head = _bundle(HEAD_BUNDLE)
    assert L.parsimony_sentence(head, cfg)
    assert not L.parsimony_sentence(_bundle(os.path.join(D3, "r1")), cfg)
    m = {"power_0.10": 0.066, "ln3": 1.0986}
    # counted against fitted: a uv + sub-minimum trim row is a single when counted, a pair when fitted
    rows = [_prow("W*", 0.0, 1, disjoint=False), _prow("uv+trim:sub", 0.01, 1, 2)]
    pc = L.parsimony_classes(rows, m, "pairs", "counted", 1, lambda r: False)
    pf = L.parsimony_classes(rows, m, "pairs", "fitted", 1, lambda r: False)
    assert pc["cls"]["power_0.10"] == "non_identifiable" and pf["cls"]["power_0.10"] == "absorbed"
    # a gold pair with a single within the margin: conflict, boundary unless a simpler row is interior at hi
    rows = [_prow("W*", 0.0, 2, disjoint=False), _prow("single", 0.02, 1)]
    c = L.parsimony_classes(rows, m, "pairs", "counted", 2, lambda r: False)
    assert c["cls"]["power_0.10"] == "parsimony_conflict (boundary)" and c["conflicts"]["power_0.10"]["boundary"]
    c = L.parsimony_classes(rows, m, "pairs", "counted", 2, lambda r: r["fit"].hyp.hid == "single")
    assert c["cls"]["power_0.10"] == "parsimony_conflict"
    # k12000's case: a gold single in 'order' with a disjoint no-fault row within the margin is a conflict, not NI
    rows = [_prow("W*", 0.0, 1, disjoint=False), _prow("none", 0.03, 0, label="no_fault", faults=())]
    c = L.parsimony_classes(rows, m, "order", "counted", 1, lambda r: False)
    assert c["cls"]["power_0.10"] == "parsimony_conflict (boundary)"
    assert L.parsimony_classes(rows, m, "pairs", "counted", 1, lambda r: False)["cls"]["power_0.10"] == \
        "non_identifiable"
    # w*'s row at KL 0 drops every pair witness of a single-fault gold
    rows = [_prow("W*", 0.0, 1, disjoint=False), _prow("pair", 1e-6, 2)]
    c = L.parsimony_classes(rows, m, "pairs", "counted", 1, lambda r: False)
    assert set(c["cls"].values()) == {"absorbed"}
    # primary: parsimony_pairs (counted) on the unforced rows on a HEAD ticket, the unforced classes otherwise
    run = _stub_classes_run(sentence=True)
    cc = run.classes()
    assert "parsimony_pairs" in cc and cc["primary"]["mode"] == "pairs" and "parsimony_counterfactual" not in cc
    run = _stub_classes_run(sentence=False)
    cc = run.classes()
    assert "parsimony_pairs" not in cc and cc["primary"]["cls"] == cc["unforced"]["cls"]
    cf = cc["parsimony_counterfactual"]
    assert cf["counterfactual"] and set(cf) == {"counterfactual", "counted", "fitted"}


def _stub_classes_run(sentence):
    """A SubRun whose rows are synthetic (for the readings' wiring)."""
    from types import SimpleNamespace

    fam = L.load_families()
    run = L.SubRun.__new__(L.SubRun)
    run.margins = L.Setting("wide", fam).margins()
    run.sentence = sentence
    run.state = SimpleNamespace(archetype="train", plant=SimpleNamespace(unit=SimpleNamespace(drive=None)))
    run.setting = L.Setting("wide", fam)
    run.g_star = dict(label="identified", faults=["x"], magnitudes={}, targets={})
    run.rule = SimpleNamespace(wf_star=[1])
    forced = _prow("forced", 0.001, 1)
    forced["forced"] = True
    rows = [_prow("W*", 0.0, 1, disjoint=False), _prow("pair", 0.01, 2), forced]
    for r in rows:
        r["grades"]["consistent"] = True
    run.rows = lambda: rows
    run.interior = lambda r, b: False
    return run


def test_band_outward():
    """Test 12: the outward walk from the profiled magnitude, its stop rule, the edge before the first failure on a
    non-monotone profile (P3), and the --band parsing (E4)."""
    grid = np.round(np.arange(0.0, 8.0 + 0.125, 0.25), 6)
    prof = {float(v): (1e-6 * (1 + abs(v - 4.25)), True) for v in grid}
    prof[5.5] = (0.5, True)   # fails power 0.10 only
    prof[5.75] = (30.0, True)  # fails the stop rule
    prof[6.0] = (0.01, True)   # non-monotone: passes again
    prof[6.25] = (40.0, True)
    prof[6.5] = (50.0, False)
    prof[1.0] = (0.01, False)  # a non-member counts toward the stop
    prof[0.75] = (30.0, True)
    calls = []

    def point(v, warm):
        calls.append(v)
        kl, mem = prof[float(v)]
        return kl, mem, dict(v=v)

    j0 = int(np.argmin(np.abs(grid - 4.09)))
    assert grid[j0] == 4.0
    pts = L.band_walk(grid, j0, point, 23.03, 2)
    assert calls[0] == 4.0 and pts[0]["direction"] == "start"
    up = [p["value"] for p in pts if p["direction"] == "up"]
    down = [p["value"] for p in pts if p["direction"] == "down"]
    assert up == [4.25, 4.5, 4.75, 5.0, 5.25, 5.5, 5.75, 6.0, 6.25, 6.5]
    assert down == [3.75, 3.5, 3.25, 3.0, 2.75, 2.5, 2.25, 2.0, 1.75, 1.5, 1.25, 1.0, 0.75]
    ed = L.band_edges(pts, {"power_0.10": 0.066, "ln3": 1.0986})
    assert ed["power_0.10"]["edge_up"] == 5.25 and ed["ln3"]["edge_up"] == 5.5
    assert ed["ln3"]["edge_down"] == 1.25 and ed["ln3"]["min_max"] == [1.25, 6.0]
    # parsing
    specs = L.parse_band_specs(["narrow:wrong_impeller_or_trim:0:8:0.25", "air_entrainment:0:6:0.25"])
    assert L.bands_for(specs, "narrow") == specs and L.bands_for(specs, "wide") == [specs[1]]
    for bad in ("trim:0:8:0.25", "middle:wrong_impeller_or_trim:0:8:0.25", "wrong_impeller_or_trim:0:8",
                "wrong_impeller_or_trim:8:0:0.25", "wrong_impeller_or_trim:a:8:0.25"):
        with pytest.raises(SystemExit):
            L.parse_band_specs([bad])


def _verify_subprocess(paths, root=SRC_0BC, extra=()):
    env = dict(os.environ, PYTHONPATH=root, OPENBLAS_NUM_THREADS="1")
    return subprocess.run([sys.executable, "-P", LAB, "--verify", *paths, *extra], capture_output=True, text=True,
                          env=env, timeout=900)


def test_verify_old_certificates():
    """Test 13: D3's narrow certificate of 10-08 verifies unchanged; --verify-root accepts a root with the
    certificate's pin digest and refuses one without it."""
    if not (os.path.isdir(SRC_0BC) and os.path.exists(D3_CERT)):
        pytest.skip("0bc65c2 D3 certificate not present")
    out = _verify_subprocess([D3_CERT])
    assert out.returncode == 0, out.stdout[-2000:] + out.stderr[-2000:]
    assert json.loads(out.stdout)["ok"]
    # --verify-root through main: a root with the certificate's pin digest is accepted (and named in the result); a
    # root with another digest (this worktree, HEAD's pins) is refused, exit code 1
    out = _verify_subprocess([D3_CERT], extra=("--verify-root", SRC_0BC))
    assert out.returncode == 0, out.stdout[-2000:] + out.stderr[-2000:]
    res = json.loads(out.stdout)
    assert res["ok"] and res["source_root_override"]["used"] == L._norm(SRC_0BC)
    out = _verify_subprocess([D3_CERT], root=ROOT, extra=("--verify-root", ROOT))
    assert out.returncode == 1, out.stdout[-2000:] + out.stderr[-2000:]
    assert '"source_pins_digest"' in out.stdout or '"error"' in out.stdout
    head = L.check_pins(ROOT)
    ok, src = L.check_verify_root(dict(hashes=dict(source_pins_digest=head["digest"])), ROOT)
    assert ok and src["pins_digest"] == head["digest"]
    ok, _ = L.check_verify_root(dict(hashes=dict(source_pins_digest="0" * 64)), ROOT)
    assert not ok


def _write_cert(tmp, draw, setting, rule, run, r, g_star, roles, **extra):
    fam_sha = L.sha256_file(L.FAMILIES_PATH)
    mem = L.member_flags(draw.state, run.search.ev.builder, setting, r["fit"].delta, rule=rule)
    p = L.cert_payload(draw, setting, r, g_star, mem, {}, fam_sha, L.code_hash())
    p.update(role=roles[0], roles=roles, backs=[], **L.submin_cert_fields(rule, r))
    p.update(extra)
    path = os.path.join(tmp, f"{roles[0]}.json")
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(L.jsonable(p), fh, indent=1)
    return path


def test_verify_submin_roundtrip(tmp_path):
    """Test 14: a light twin pair and a best-overlapping certificate are written and verified; four tampered copies
    fail (the twin's trim at 4.0, the submin hash, the written sensor bounds, T- moved by 3 eps)."""
    from dataclasses import replace

    from opsim.faults import Fault

    files = _bundle(HEAD_BUNDLE)
    t = _pilot("clean.pkl")
    st = L.strip_record(t)
    fam = L.load_families()
    setting = L.Setting("wide", fam)
    unit = st.plant.unit.name
    rule = _rule(st)
    s, g, b = _sub_search(st, setting, [], rule, files)
    run = L.SubRun(st, setting, fam, rule, s, s.base, True, g, False)
    pk = os.path.join(PILOT, "clean.pkl")
    source = L.check_source_root(ROOT)
    draw = L.Draw("test/k10022-clean", st, files, None, "census",
                  dict(kind="pickle", path=L._norm(pk), sha256=L.sha256_file(pk)), L.sha256_file(pk),
                  L._norm(HEAD_BUNDLE), source)
    e = rule.eps(TRIM)
    val = rule.c_plus(TRIM) + 0.05 * e
    h = L.Hyp("H05", ((TRIM, unit),), None, ((rule.c_plus(TRIM), rule.c_plus(TRIM) + 0.1 * e),))
    T = run.row(L.Fit(h, 1, "s1", np.array([val]), replace(s.base, faults=(Fault(TRIM, val, unit),)), 0.0, 1, 0.0))
    fl = rule.flip_test(T["wf"], T["gold"], "hi")
    Tm, _ = run.twin(T, T, fl["S"])
    ov = run.row(L.Fit(L.Hyp("H01", ()), 1, "s1", np.zeros(0), s.base, 0.0, 1, 0.0))
    tdir = str(tmp_path)
    sv = [dict(name=TRIM, target=unit, side="counted")]
    pt = _write_cert(tdir, draw, setting, rule, run, T, g, ["threshold-world"], brackets=["hi", "lo"],
                     backs_labels=["main/ln3:hi"], S=sv)
    pm = _write_cert(tdir, draw, setting, rule, run, Tm, g, ["threshold-twin"], twin_of=os.path.basename(pt), S=sv,
                     overlaps_gold_at=["hi", "lo"], brackets=["hi", "lo"], backs_labels=["main/ln3:hi"])
    po = _write_cert(tdir, draw, setting, rule, run, ov, g, ["best-overlapping"])
    for p in (pt, pm, po):
        v = L.verify(p, fam)
        assert v["ok"], (p, v["diffs"])

    def tamper(path, fn, name):
        c = json.load(open(path, encoding="utf-8"))
        fn(c)
        q = os.path.join(tdir, name)
        json.dump(c, open(q, "w", encoding="utf-8"))
        return L.verify(q, fam)

    def at(c, v):
        c["world_delta"]["faults"][0][2] = v

    assert not tamper(pm, lambda c: at(c, 4.0), "t1.json")["ok"]
    assert not tamper(pm, lambda c: c.update(submin_sha256="0" * 64), "t2.json")["ok"]
    assert not tamper(pm, lambda c: c.update(sensor_bounds=[0.1, 0.2]), "t3.json")["ok"]
    v = tamper(pm, lambda c: at(c, val - 3 * e), "t4.json")
    assert not v["ok"] and any(k.startswith("twin_move") for k in v["diffs"])
    # claims taken from the certificate itself (safety review, major 3): T (trim just above 4 %) passed off as an
    # interior world by bounds that exclude the band; an interior world with no bracket to check; a twin that
    # names no bracket at which it overlaps the gold
    interior = dict(role="interior-hi", roles=["interior-hi"], backs_labels=["main/ln3:hi"], brackets=["hi"])
    v = tamper(pt, lambda c: c.update(interior, mag_bounds=[[6.625, 15.0]]), "t5.json")
    assert not v["ok"] and "mag_bounds_" + TRIM in v["diffs"], v["diffs"]
    v = tamper(pt, lambda c: c.update(interior, brackets=[], backs_labels=[]), "t6.json")
    assert not v["ok"] and "brackets" in v["diffs"], v["diffs"]
    v = tamper(pm, lambda c: c.update(overlaps_gold_at=[]), "t7.json")
    assert not v["ok"] and "overlaps_gold_at" in v["diffs"], v["diffs"]
    # a twin whose T names another S; a threshold world without S
    v = tamper(pm, lambda c: c.update(S=[dict(sv[0], side="sub")]), "t8.json")
    assert not v["ok"] and "twin_S" in v["diffs"], v["diffs"]
    v = tamper(pt, lambda c: c.pop("S"), "t9.json")
    assert not v["ok"] and "S" in v["diffs"], v["diffs"]


def test_cert_filename():
    """Certificate file names: the switch's w* row ('W*') and starred buffered refits give valid Windows names; the
    names of the switch-off build are unchanged."""
    assert L.cert_filename("wide-w-hat-W*-w_star.json") == "wide-w-hat-Wx-w_star.json"
    assert L.cert_filename("narrow-interior-hi-H17bufhi*-s1+bufhi*.json") == \
        "narrow-interior-hi-H17bufhix-s1+bufhix.json"
    assert L.cert_filename('a<b>c:d"e/f\\g|h?i.json') == "axbxcxdxexfxgxhxi.json"
    for name in ("narrow-best-disjoint-H17-s1.json", "wide-best-tol-dependent-H06-s1+proj.json",
                 "narrow-w-hat-S289-s0.json", "narrow-best-disjoint-H16-s1+band4.25.json"):
        assert L.cert_filename(name) == name


def test_void_threshold_labels():
    """Test 15: a failing twin certificate voids only the labels it backs."""
    labels = {"primary/ln3:hi": "threshold_tie", "primary/ln3:lo": "interior", "main/ln3:hi": "threshold_tie"}
    out = L.void_labels(labels, dict(roles=["threshold-twin"], backs_labels=["primary/ln3:hi", "main/ln3:hi"]))
    assert out == {"primary/ln3:hi": "void", "primary/ln3:lo": "interior", "main/ln3:hi": "void"}
    cls = {"ln3": "non_identifiable", "ln10": "absorbed"}
    assert L.void_margins(cls, dict(roles=["threshold-twin"], backs=[])) == []
    assert L.void_margins(cls, dict(roles=["best-overlapping"], backs=["ln10"])) == ["ln10"]


def test_seed_guard_listed_pickles():
    """Test 16: the five listed sha256 are accepted with their tag; another k13xxx pickle, --census F3/G-ind:13064 and
    census k 9999 are refused."""
    guard = L.load_submin()["seed_guard"]
    assert len(guard["pickles"]) == 5
    for name, sha in guard["pickles"].items():
        assert L.check_existing_census_k(int(name[1:6]), sha) == guard["tag"]
    with pytest.raises(SystemExit):
        L.check_existing_census_k(13006, guard["pickles"]["k13014.pkl"])
    with pytest.raises(SystemExit):
        L.check_existing_census_k(13002, "0" * 64)
    with pytest.raises(SystemExit):
        L.main(["--census", "F3/G-ind:13064", "--version-src", ROOT, "--out", "D:/worldparts-data/labeller/runs/t"])
    with pytest.raises(SystemExit):
        L.check_existing_census_k(9999, guard["pickles"]["k13064.pkl"])


def test_verify_several_paths(tmp_path):
    """Test 17: two certificates in one process: both are reported, and one failing gives exit code 1."""
    if not (os.path.isdir(SRC_0BC) and os.path.exists(D3_CERT)):
        pytest.skip("0bc65c2 D3 certificate not present")
    c = json.load(open(D3_CERT, encoding="utf-8"))
    c["metric"]["kl"] = float(c["metric"]["kl"]) * 2.0
    bad = str(tmp_path / "tampered.json")
    json.dump(c, open(bad, "w", encoding="utf-8"))
    out = _verify_subprocess([D3_CERT, bad])
    assert out.returncode == 1, out.stderr[-2000:]
    assert out.stdout.count('"cert"') == 2 and '"failed": 1' in out.stdout


def test_source_commit(tmp_path):
    """Test 18: with the switch on, a source root with no .git and no .census-commit is refused; with the file, the
    commit is its content."""
    root = tmp_path / "src"
    root.mkdir()
    assert L.source_commit(str(root)) is None
    with pytest.raises(SystemExit):
        L.check_submin_source(dict(root=str(root), commit=L.source_commit(str(root))))
    (root / ".census-commit").write_text("d877b269cb9370db38bf1ca58ae346ab14c02738\n", encoding="ascii")
    assert L.check_submin_source(dict(root=str(root), commit=L.source_commit(str(root)))) == \
        "d877b269cb9370db38bf1ca58ae346ab14c02738"
    # the run's own path: check_source_root reads the commit through source_commit (here the worktree's git HEAD)
    assert L.check_source_root(ROOT)["commit"] == L.source_commit(ROOT)


class _StubOps:
    """The threshold step's actions on synthetic rows (test 19): every refit costs CPU on a fake clock."""

    def __init__(self, rows, twin_cost=10.0, buffer_cost=200.0):
        self.t = 0.0
        self.rows = rows
        self.log = []
        self.twin_cost, self.buffer_cost = twin_cost, buffer_cost

    def clock(self):
        return self.t

    def rows_for(self, reading, margin=None):
        return [r for r in self.rows if L.admits(reading if reading != "primary" else "unforced", r)]

    @staticmethod
    def disjoint(r, b):
        return r["disjoint"][b]

    def interior(self, r, b):
        return r["interior"][b] or (b == "lo" and r["interior"]["hi"])

    @staticmethod
    def flip(r, b):
        S = r["S"].get(b)
        return dict(S=S, S_names=None if S is None else ["x"], gold_near=S is None and r.get("gold_near", True))

    @staticmethod
    def family(r):
        return r["fam"]

    @staticmethod
    def key(r):
        return r["hid"]

    @staticmethod
    def member(r):
        return True

    @staticmethod
    def overlaps(r, b):
        return True

    @staticmethod
    def interval(r):
        return "lo"

    @staticmethod
    def distractor_only(fk):
        return False

    @staticmethod
    def s_int(r, b):
        return None

    def threshold_world(self, c, S, interval, in_place=True):
        """T: a disjoint row of the candidate's family and root (it enters the rows, as the step's worlds do)."""
        self.t += self.twin_cost
        self.log.append(("T", c["fam"]))
        T = dict(c, hid=c["hid"] + "T", root=L.row_root(c), source="step")
        self.rows.append(T)
        return T, ""

    def twin(self, T, c, S):
        """T-: a row overlapping the gold (not disjoint), of T's root."""
        self.log.append(("twin", c["fam"]))
        Tm = dict(T, hid=T["hid"] + "-", kl=c["twin_kl"], disjoint={"hi": False, "lo": False})
        self.rows.append(Tm)
        return Tm, ""

    def buffered(self, c, b, deadline=None):
        self.t += self.buffer_cost
        self.log.append(("buffered", c["fam"], b))
        return [], "refit failed"

    def fillup(self, deadline):
        return 0


def _srow(hid, fam, kl, interior_lo=False, S=(0,), twin_kl=0.01, forced=False, source="stage1"):
    return dict(hid=hid, fit=None, fam=fam, kl=kl, disjoint={"hi": True, "lo": True},
                interior={"hi": False, "lo": interior_lo}, S={"hi": None if S is None else list(S),
                                                              "lo": None if S is None else list(S)},
                twin_kl=twin_kl, forced=forced, source=source, n_sub=0, member=dict(ok=True),
                wf=[dict(name="x", target=None, side="counted")])


def test_run_order():
    """Test 19: the step's order (primary first, every family's twin before any buffered refit, buffered refits in
    rounds), per-family work at lo when another family is interior there (R4), a family stopped before its twin, step
    rows in the readings, the extra pass and label_before_pass (E6), and band-only margins."""
    cfg = json.loads(json.dumps(L.load_submin()))
    margins = {"power_0.10": 0.066, "ln3": 1.0986}
    # family B (best KL) is near at lo; family A (air) is interior at lo at step 1, as D1 wide's air witness
    rows = [_srow("A1", "air_entrainment", 0.004, interior_lo=True), _srow("A2", "air_entrainment", 0.05),
            _srow("B1", TRIM, 0.002), _srow("B2", TRIM, 0.03)]
    ops = _StubOps(rows)
    cfg["caps"]["step_s"] = 600
    step = L.ThresholdStep(ops, margins, cfg)
    step.run_reading("primary", {"power_0.10": "non_identifiable", "ln3": "non_identifiable"})
    kinds = [e[0] for e in ops.log]
    assert kinds.index("buffered") > max(i for i, k in enumerate(kinds) if k == "twin")
    assert [e[1] for e in ops.log if e[0] == "T"][0] == TRIM  # served by best KL
    buf = [e[1] for e in ops.log if e[0] == "buffered"]
    assert buf[:2] == [TRIM, "air_entrainment"] and len(buf) == 3  # one each before either gets a second
    labs = step.labels("primary", {"power_0.10": "non_identifiable", "ln3": "non_identifiable"})
    assert labs["power_0.10:lo"]["label"] == "interior" and labs["power_0.10:lo"]["families"][TRIM][0] == \
        "threshold_tie"  # B's lo label is recorded beside A's interior row
    assert labs["power_0.10:hi"]["label"] == "threshold_tie"
    # candidates only for families with an open cell at the bracket: A is closed at lo everywhere (spec review, 6)
    fa = step.fam["primary"]["air_entrainment"]
    assert fa["cands"]["lo"] == [] and [r["hid"] for r in fa["cands"]["hi"]] == ["A1", "A2"]
    # the budget is spent: a later reading reuses the twins built for primary (a world serves every reading)
    n_log = len(ops.log)
    step.run_reading("unforced", {"power_0.10": "non_identifiable", "ln3": "non_identifiable"})
    assert len(ops.log) == n_log
    assert step.labels("unforced", {"power_0.10": "non_identifiable", "ln3": "non_identifiable"}) == labs
    # a family stopped before its twin is undecided (budget)
    ops2 = _StubOps([_srow("C1", "leak", 0.001), _srow("D1", "pipe_scaling", 0.002)], twin_cost=700.0)
    step2 = L.ThresholdStep(ops2, margins, cfg)
    step2.run_reading("main", {"power_0.10": "non_identifiable", "ln3": "non_identifiable"})
    labs2 = step2.labels("main", {"power_0.10": "non_identifiable", "ln3": "non_identifiable"})
    assert labs2["power_0.10:hi"]["families"]["pipe_scaling"] == ["undecided", "budget"]
    # step rows enter main, unforced and primary, not classic
    sr = _srow("S1", TRIM, 0.01, source="step")
    assert L.admits("main", sr) and L.admits("unforced", sr) and L.admits("primary", sr)
    assert not L.admits("classic", sr)
    assert not L.admits("unforced", _srow("F1", TRIM, 0.01, forced=True))
    # band-only margins: undecided unless an interior row lies within the margin
    lb = step.labels("primary", {"power_0.10": "non_identifiable", "ln3": "non_identifiable"},
                     band_only={("ln3", "hi")})
    assert lb["ln3:hi"] == dict(lb["ln3:hi"], label="undecided", reason="band_only")

    # the extra pass: the classes after the step differ, a newly NI margin gets the step, a margin no longer NI
    # loses its label, the classes are recomputed after the pass, and only one pass runs
    class Run:
        def __init__(self, seq):
            self.seq, self.n = seq, 0

        def classes(self):
            c = self.seq[min(self.n, len(self.seq) - 1)]
            self.n += 1
            return {rd: dict(cls=dict(c)) for rd in ("primary", "unforced", "main")}

    ni = {"power_0.10": "non_identifiable", "ln3": "non_identifiable"}
    after = {"power_0.10": "absorbed", "ln3": "non_identifiable"}
    run = Run([ni, after, after])
    ops3 = _StubOps([_srow("B1", TRIM, 0.002)])
    step3 = L.ThresholdStep(ops3, margins, cfg)
    c, labels, info = L.run_threshold(run, step3)
    assert run.n == 3 and info["second_pass"] and c["primary"]["cls"] == after
    assert info["label_before_pass"]["primary/power_0.10:hi"] == "threshold_tie"
    assert "power_0.10:hi" not in labels["primary"] and "ln3:hi" in labels["primary"]
    assert step3.events[0][1] == "primary"  # the step serves primary first (E3)
    run = Run([ni, ni])
    _, _, info = L.run_threshold(run, L.ThresholdStep(_StubOps([_srow("B1", TRIM, 0.002)]), margins, cfg))
    assert run.n == 2 and not info["second_pass"]


def test_step_review_points():
    """The step after the reviews of 2026-10-14, on stubs: gold near threshold only from a consistent flip test, with
    its candidate as the label's backer and certificate; inconsistent flips undecided; interior twins certified only
    when T_int and T_int- pass at their bracket; every round of a buffered refit noted; a twin outside the reading at a
    margin; margins NI only after the extra pass undecided (budget); the shared work's key."""
    cfg = json.loads(json.dumps(L.load_submin()))
    margins = {"power_0.10": 0.066, "ln3": 1.0986, "ln10": 2.3026}
    ni = {m: "non_identifiable" for m in margins}
    # gold near threshold: a candidate without S whose flip test says so backs the label; inconsistent flips do not
    g1 = _srow("G1", "none", 0.001, S=None)
    i1 = dict(_srow("I1", "leak", 0.002, S=None), gold_near=False)
    step = L.ThresholdStep(_StubOps([g1, i1]), margins, cfg)
    step.run_reading("main", ni)
    labs = step.labels("main", ni)
    cell = labs["power_0.10:hi"]
    assert cell["label"] == "gold_near_threshold" and cell["families"]["leak"] == ["undecided", "flips_inconsistent"]
    assert step.backers[("main", "power_0.10:hi")] == ("gold_near", g1, "none")
    flat = {f"main/{k}": v["label"] for k, v in labs.items()}
    todo, extra = L.submin_cert_todo([], step, flat)
    assert [t[0] for t in todo] == ["gold-near-candidate"] and todo[0][1] is g1
    ex = extra[id(g1)]
    assert "main/power_0.10:hi" in ex["backs_labels"] and ex["brackets"] == {"hi", "lo"}
    assert ("main/power_0.10:hi", "none") in ex["backs_family_labels"]

    # interior twins: certified only when T_int is a disjoint member and T_int- an overlapping member (spec review, 2)
    class IntOps(_StubOps):
        def __init__(self, rows, overlaps):
            super().__init__(rows)
            self.ov = overlaps

        def s_int(self, r, b):
            return [0]

        def overlaps(self, r, b):
            return self.ov

    for ov in (False, True):
        a1 = _srow("A1", AIR, 0.004, interior_lo=True)
        a1["interior"]["hi"] = True
        st_ = L.ThresholdStep(IntOps([a1], ov), margins, cfg)
        st_.run_reading("main", ni)
        it = st_.fam["main"][AIR]["int_twin"]
        assert it["ok"] is ov and (it["reason"] == "interior_twin_disjoint") is (not ov)
        todo, _ = L.submin_cert_todo([], st_, {f"main/{k}": v["label"] for k, v in st_.labels("main", ni).items()})
        roles = {r for t in todo for r in t[2]}
        assert ({"interior-twin-world", "interior-twin"} <= roles) is ov and "interior-hi" in roles

    # every round of a buffered refit is noted: the second round's world is interior (spec review, 7)
    class BufOps(_StubOps):
        def buffered(self, c, b, deadline=None):
            self.t += self.buffer_cost
            r1 = dict(_srow(c["hid"] + "b1", c["fam"], 0.002), root=c["hid"])
            r2 = dict(_srow(c["hid"] + "b2", c["fam"], 0.003, interior_lo=True), root=c["hid"])
            r2["interior"]["hi"] = True
            return [r1, r2], ""

    st_ = L.ThresholdStep(BufOps([_srow("B1", TRIM, 0.001)]), margins, cfg)
    st_.run_reading("main", ni)
    fs = st_.fam["main"][TRIM]
    assert fs["int_kl"]["hi"] == 0.003 and [r["hid"] for r in fs["buffered"][0]["rows"]] == ["B1b1", "B1b2"]

    # a twin that the reading drops at a margin: undecided there (spec review, 14)
    class DropOps(_StubOps):
        def rows_for(self, reading, margin=None):
            rows = super().rows_for(reading, margin)
            return [r for r in rows if not (margin == "ln3" and r["hid"].endswith("-"))]

    st_ = L.ThresholdStep(DropOps([_srow("B1", TRIM, 0.001)]), margins, cfg)
    st_.run_reading("main", ni)
    labs = st_.labels("main", ni)
    assert labs["power_0.10:hi"]["label"] == "threshold_tie"
    assert (labs["ln3:hi"]["label"], labs["ln3:hi"]["reason"]) == ("undecided", "twin_not_in_reading")

    # a margin NI only after the extra pass was never served: undecided (budget), whatever the rows (spec review, 11)
    st_ = L.ThresholdStep(_StubOps([_srow("B1", TRIM, 0.001)]), margins, cfg)
    st_.run_reading("main", dict(ni, ln10="absorbed"))
    labs = st_.labels("main", ni)
    assert labs["ln3:hi"]["label"] == "threshold_tie"
    assert (labs["ln10:hi"]["label"], labs["ln10:hi"]["reason"]) == ("undecided", "budget")

    # the shared work's key: root, side pattern and forced (spec review 8, safety review minor 1)
    base = dict(fit=None, hid="H07", sides=[[TRIM, "counted"]], forced=False)
    assert L.work_key(base) != L.work_key(dict(base, sides=[[TRIM, "sub"]]))
    assert L.work_key(base) != L.work_key(dict(base, forced=True))
    assert L.work_key(base) == L.work_key(dict(base, hid="H07T", root="H07"))


class _IntTwinOps(_StubOps):
    """Stub ops for step 5: S_int is the candidate's one fault; a buffered refit returns ``buf_rows`` (by candidate);
    ``tm_member`` and ``twin_error`` let T_int- fail its check or its simulation."""

    def __init__(self, rows, buf_rows=None, tm_member=True, twin_error=None, **kw):
        super().__init__(rows, **kw)
        self.buf_rows = buf_rows or {}
        self.tm_member, self.twin_error = tm_member, twin_error

    def s_int(self, r, b):
        return [0]

    def buffered(self, c, b, deadline=None):
        self.t += self.buffer_cost
        self.log.append(("buffered", c["fam"], b))
        return list(self.buf_rows.get(c["hid"], [])), ""

    def twin(self, T, c, S):
        if self.twin_error:
            self.log.append(("twin", c["fam"]))
            return None, self.twin_error
        return super().twin(T, c, S)

    def member(self, r):
        return self.tm_member or not r["hid"].endswith("-")


def test_interior_twin_within_margins():
    """Step 5 after the stage-A run (2026-10-14): the interior twin is built from the family's lowest-KL interior row
    within the largest margin at which its label is interior at that bracket (hi first, then lo), never from an
    interior row outside every margin. D1 narrow's case: the trim family's buffered refit is interior at hi only at
    KL 4.9e4 (a projection), and its interior world within the margins is the lo row at KL 0.0034; 919df2d took the
    hi row. The record says why the hi bracket was passed over; a reading that picks the same world reuses its twin."""
    cfg = json.loads(json.dumps(L.load_submin()))
    margins = {"power_0.10": 0.066, "ln3": 1.0986, "ln10": 2.3026}
    ni = {m: "non_identifiable" for m in margins}
    b1 = _srow("B1", TRIM, 0.0034, interior_lo=True)  # near at hi (a twin candidate there), interior at lo
    buf = dict(_srow("B1bufhi", TRIM, 4.9e4, interior_lo=True), root="B1", source="step")
    buf["interior"]["hi"] = True  # interior at hi, outside every margin
    ops = _IntTwinOps([b1], buf_rows={"B1": [buf]})
    step = L.ThresholdStep(ops, margins, cfg)
    step.run_reading("primary", ni)
    fs = step.fam["primary"][TRIM]
    assert fs["int_row"]["hi"] is buf and fs["int_row"]["lo"] is b1  # 919df2d's choice would have been buf
    it = fs["int_twin"]
    assert it["row"] is b1 and it["b"] == "lo" and it["ok"] and it["T"]["hid"] == "B1T"
    assert fs["int_twin_skipped"] == [dict(b="hi", reason="no_interior_world_within_margins")]
    assert ("interior_twin", "primary", TRIM, "lo") in step.events
    assert not [e for e in step.events if e[0] == "interior_twin_not_built"]  # a twin was built
    summ = step.summary("primary")[TRIM]
    assert summ["interior_twin"]["world"]["H"] == "B1" and summ["interior_twin"]["b"] == "lo"
    assert summ["interior_twin_skipped"] == [dict(b="hi", reason="no_interior_world_within_margins")]
    # its certificates are written for the within-margin world's pair
    todo, _ = L.submin_cert_todo([], step, {f"primary/{k}": v["label"] for k, v in step.labels("primary", ni).items()})
    assert {t[1]["hid"] for t in todo if "interior-twin-world" in t[2]} == {"B1T"}
    # a later reading picks the same world: the record is reused (no refit), keyed by the world and the bracket
    n_log = len(ops.log)
    step.run_reading("unforced", ni)
    assert step.fam["unforced"][TRIM]["int_twin"] is it and len([e for e in ops.log[n_log:] if e[0] == "T"]) == 0
    # the largest margin labelled at the bracket decides: a hi interior row at KL 1.71 (D1 wide's air) is within ln10,
    # so it is used at hi; when ln10 is not NI it is outside the hi margins and the lo interior row is used
    for cls, want_b, want in ((ni, "hi", "A1bufhi"), (dict(ni, ln10="non_identifiable(tol_dependent)"), "lo", "A1")):
        a1 = _srow("A1", AIR, 0.0038, interior_lo=True)
        ab = dict(_srow("A1bufhi", AIR, 1.71, interior_lo=True), root="A1", source="step")
        ab["interior"]["hi"] = True
        st_ = L.ThresholdStep(_IntTwinOps([a1], buf_rows={"A1": [ab]}), margins, cfg)
        st_.run_reading("primary", cls)
        it = st_.fam["primary"][AIR]["int_twin"]
        assert (it["b"], it["row"]["hid"]) == (want_b, want)
    # two readings of one step pick different worlds of one root (review, minor 3): primary takes A1bufhi at hi (KL
    # 1.71, within ln10); main, with ln10 tol-dependent, has hi up to ln3 only and takes A1 at lo. Keyed by work_key
    # (one root and side pattern), main would reuse primary's hi twin of A1bufhi; keyed by world and bracket, it gets
    # its own twin and refit
    a1 = _srow("A1", AIR, 0.0038, interior_lo=True)
    ab = dict(_srow("A1bufhi", AIR, 1.71, interior_lo=True), root="A1", source="step")
    ab["interior"]["hi"] = True
    assert L.work_key(a1) == L.work_key(ab)
    ops = _IntTwinOps([a1], buf_rows={"A1": [ab]})
    st_ = L.ThresholdStep(ops, margins, cfg)
    st_.run_reading("primary", ni)
    n_T = len([e for e in ops.log if e[0] == "T"])
    st_.run_reading("main", dict(ni, ln10="non_identifiable(tol_dependent)"))
    it_p, it_m = st_.fam["primary"][AIR]["int_twin"], st_.fam["main"][AIR]["int_twin"]
    assert (it_p["b"], it_p["row"]["hid"]) == ("hi", "A1bufhi")
    assert (it_m["b"], it_m["row"]["hid"]) == ("lo", "A1") and it_m is not it_p and it_m["ok"]
    assert len([e for e in ops.log if e[0] == "T"]) == n_T + 1  # main's own T_int refit
    assert st_.fam["main"][AIR]["int_twin_skipped"] == [dict(b="hi", reason="no_interior_world_within_margins")]
    assert ("interior_twin", "main", AIR, "lo") in st_.events


def test_interior_twin_late_family():
    """Step 5 also visits a family that only a buffered round noted (review, minor 4): a candidate's buffered refit
    lands in two other families; the one with an interior world within the margins gets its twin, the other its
    reason. Events are a trace written at each step-5 visit, and ``interior_twin_skipped`` holds the final state: a
    later visit that builds the twin leaves the earlier events in place (review, minor 5)."""
    cfg = json.loads(json.dumps(L.load_submin()))
    margins = {"power_0.10": 0.066, "ln3": 1.0986, "ln10": 2.3026}
    ni = {m: "non_identifiable" for m in margins}
    a1 = _srow("A1", AIR, 0.004)  # near at both brackets: the air family's candidate, no interior world
    tb = dict(_srow("A1bufhi", TRIM, 0.5), root="A1", source="step")  # the refit's answer moved to the trim family
    tb["interior"]["hi"] = True
    wb = dict(_srow("A1bufhi2", WORN, 2.0e5), root="A1", source="step")  # and to worn pump, outside every margin
    wb["interior"]["hi"] = True
    ops = _IntTwinOps([a1], buf_rows={"A1": [tb, wb]})
    step = L.ThresholdStep(ops, margins, cfg)
    step.run_reading("primary", ni)
    fams = step.fam["primary"]
    assert set(fams) == {AIR, TRIM, WORN}
    it = fams[TRIM]["int_twin"]
    assert it is not None and it["row"] is tb and it["b"] == "hi" and it["ok"] and it["T"]["hid"] == "A1bufhiT"
    assert fams[TRIM]["int_twin_skipped"] == []
    assert ("interior_twin", "primary", TRIM, "hi") in step.events
    assert fams[WORN]["int_twin"] is None
    assert fams[WORN]["int_twin_skipped"] == [dict(b="hi", reason="no_interior_world_within_margins"),
                                              dict(b="lo", reason="no_interior_world_within_margins")]
    not_built = [("interior_twin_not_built", "primary", AIR, "hi", "no_interior_world"),
                 ("interior_twin_not_built", "primary", AIR, "lo", "no_interior_world")]
    assert [e for e in step.events if e[0] == "interior_twin_not_built" and e[2] == AIR] == not_built
    # a later visit (here the extra pass, after an interior air row entered the rows) builds air's twin: the family's
    # state is final, the events written at the first visit stay
    a2 = _srow("A2", AIR, 0.02)
    a2["interior"]["hi"] = True
    ops.rows.append(a2)
    step.run_reading("primary", ni, fill=False)
    assert fams[AIR]["int_twin"]["row"] is a2 and fams[AIR]["int_twin"]["ok"]
    assert fams[AIR]["int_twin_skipped"] == []
    assert step.summary("primary")[AIR]["interior_twin_skipped"] == []
    assert [e for e in step.events if e[0] == "interior_twin_not_built" and e[2] == AIR] == not_built


def test_interior_twin_skipped_reasons():
    """When no interior twin is built the record says why, per family and bracket, in the family's
    ``interior_twin_skipped`` and as ``interior_twin_not_built`` events: no interior world, none within the margins,
    the budget (D1 wide), a twin that is not a member, a failed simulation; each event once per reading and family."""
    cfg = json.loads(json.dumps(L.load_submin()))
    margins = {"power_0.10": 0.066, "ln3": 1.0986, "ln10": 2.3026}
    ni = {m: "non_identifiable" for m in margins}

    def skipped(step, rd, fk):
        return [(e[3], e[4]) for e in step.events if e[0] == "interior_twin_not_built" and e[1:3] == (rd, fk)]

    cfg["caps"]["step_s"] = 600
    # the budget, as in D1 wide: the twins and the worn-pump family's buffered refit use the cap, so air's interior
    # world within the margins gets no twin; the worn-pump family's only interior world (its buffered refit) lies
    # outside every margin (KL 2e5); the trim family has no interior world
    a1 = _srow("A1", AIR, 0.004, interior_lo=True)
    a1["interior"]["hi"] = True
    w1 = _srow("W1", WORN, 0.0005)
    wb = dict(_srow("W1bufhi", WORN, 2.0e5, interior_lo=True), root="W1", source="step")
    wb["interior"]["hi"] = True
    ops = _IntTwinOps([_srow("B1", TRIM, 0.001), a1, w1], buf_rows={"W1": [wb]}, twin_cost=10.0, buffer_cost=590.0)
    step = L.ThresholdStep(ops, margins, cfg)
    step.run_reading("primary", ni)
    assert skipped(step, "primary", AIR) == [("hi", "budget")]
    assert skipped(step, "primary", TRIM) == [("hi", "no_interior_world"), ("lo", "no_interior_world")]
    assert skipped(step, "primary", WORN) == [("hi", "no_interior_world_within_margins"),
                                             ("lo", "no_interior_world_within_margins")]
    summ = step.summary("primary")
    assert summ[AIR]["interior_twin"] is None and summ[AIR]["interior_twin_skipped"] == [dict(b="hi", reason="budget")]
    n_ev = len(step.events)
    step.run_reading("primary", ni)  # the step again (the extra pass): no repeated events
    assert len(step.events) == n_ev
    # a twin that is not a member, and a twin whose simulation fails: built but not certified, with the reason
    for kw, why in ((dict(tm_member=False), "interior_twin_not_member"),
                    (dict(twin_error="twin failed: RuntimeError"), "twin failed: RuntimeError")):
        st_ = L.ThresholdStep(_IntTwinOps([dict(a1)], **kw), margins, cfg)
        st_.run_reading("main", ni)
        it = st_.fam["main"][AIR]["int_twin"]
        assert not it["ok"] and it["reason"] == why
        assert skipped(st_, "main", AIR) == [("hi", why)]
        assert st_.summary("main")[AIR]["interior_twin_skipped"] == [dict(b="hi", reason=why)]
        todo, _ = L.submin_cert_todo([], st_, {f"main/{k}": v["label"] for k, v in st_.labels("main", ni).items()})
        assert not any({"interior-twin-world", "interior-twin"} & set(t[2]) for t in todo)


class _KeptOps(_IntTwinOps):
    """Stub ops with a parsimony reading: ``primary`` keeps rows per margin as parsimony_classes does, dropping the
    pair rows (``pair``) at the margins in ``drop_at``; ``unforced`` keeps every row at every margin. ``rows_for`` is
    SubRun's own, run on these classes."""

    def __init__(self, rows, margins, drop_at, **kw):
        super().__init__(rows, **kw)
        self.margins, self.drop_at = dict(margins), set(drop_at)
        self.state = self.setting = None

    def classes(self):
        kept = {m: [r for r in self.rows if not (r.get("pair") and m in self.drop_at)] for m in self.margins}
        return dict(primary=dict(kept=kept), unforced={}, main=dict(usable=list(self.rows)))

    def rows_for(self, reading, margin=None):
        return L.SubRun.rows_for(self, reading, margin)


def test_parsimony_step_rows_open_margins():
    """A parsimony reading's step rows are the rows it keeps at the margins open in the call (LABELLER.md section
    7.10, departure 7; after stage B, 2026-10-14). Stage B's k10002 M1@2 case: ``primary`` is misfit at power 0.10
    and NI(tol) at ln3 and ln10, so the step labels lo at ln3 and ln10 only; a pair interior at lo (H18, the air
    family) is kept at power 0.10 and dropped at ln3 and ln10. Gathered from every margin, the pair gave the air
    family an interior label at ln3:lo and ln10:lo and spent the step's budget on its interior twin; gathered from the
    open margins it gives neither. A reading that keeps every row (``unforced``) still sees the pair, and a call that
    also labels power 0.10 takes the rows kept there, while each reading label uses the rows kept at its margin. What
    stays shared across a call's margins and a reading's calls (section 7.13, after the review): the step work and
    family labels of a pair kept at a smaller open margin, the fill-up's test, and the state in a later call."""
    cfg = json.loads(json.dumps(L.load_submin()))
    margins = {"power_0.10": 0.066, "ln3": 1.0986, "ln10": 2.3026}
    tol = "non_identifiable(tol_dependent)"
    cls = {"power_0.10": "misfit_answer_preserving", "ln3": tol, "ln10": tol}

    def rows():
        w1 = _srow("W1", WORN, 0.3)  # a single near the minimum at lo: the worn-pump family's twin candidate
        p1 = dict(_srow("H18", AIR, 0.4, interior_lo=True), pair=True)  # a pair (worn plus air), interior at lo
        for r in (w1, p1):
            r["disjoint"]["hi"] = False
        return [w1, p1]

    ops = _KeptOps(rows(), margins, drop_at=("ln3", "ln10"))
    step = L.ThresholdStep(ops, margins, cfg)
    assert step.cells(cls) == [("ln3", "lo"), ("ln10", "lo")]
    assert [r["hid"] for r in ops.rows_for("primary")] == ["W1", "H18"]  # every margin's rows hold the pair
    step.run_reading("primary", cls)
    assert set(step.fam["primary"]) == {WORN}
    assert not [e for e in ops.log if e[1] == AIR]  # no threshold twin, interior twin or buffered refit of the pair
    assert not [e for e in step.events if e[0] != "fillup" and e[2] == AIR]
    assert step.int_twins == {}
    labs = step.labels("primary", cls)
    for cell in ("ln3:lo", "ln10:lo"):
        assert set(labs[cell]["families"]) == {WORN}
        assert labs[cell]["label"] == "threshold_tie" and labs[cell]["families"][WORN][0] == "threshold_tie"
    assert set(step.summary("primary")) == {WORN}
    cells = step.cells(cls)
    assert [r["hid"] for r in step._rows("primary", cells)] == ["W1", "W1T", "W1T-"]  # the twin pair's rows too
    assert [r["hid"] for r in step._rows("unforced", cells)] == ["W1", "H18", "W1T", "W1T-"]  # each row once
    # a reading whose rows do not depend on the margin is unchanged: unforced keeps the pair at every margin
    ops = _KeptOps(rows(), margins, drop_at=("ln3", "ln10"))
    step = L.ThresholdStep(ops, margins, cfg)
    step.run_reading("unforced", cls)
    assert step.fam["unforced"][AIR]["int_row"]["lo"]["hid"] == "H18"
    assert step.labels("unforced", cls)["ln3:lo"]["families"][AIR][0] == "interior"
    # a call that also labels power 0.10 takes the rows primary keeps there, the pair among them; the reading's label
    # at ln3 still uses only the rows kept at ln3. What stays shared (section 7.13): the pair enters at KL 0.4, within
    # no margin that keeps it (step 1 filters by the largest open margin), its interior twin is built, and its family
    # label at ln3:lo is read off the call's state
    cls2 = dict(cls, **{"power_0.10": tol})
    ops = _KeptOps(rows(), margins, drop_at=("ln3", "ln10"))
    step = L.ThresholdStep(ops, margins, cfg)
    step.run_reading("primary", cls2)
    assert step.fam["primary"][AIR]["int_row"]["lo"]["hid"] == "H18"
    assert ("interior_twin", "primary", AIR, "lo") in step.events
    labs = step.labels("primary", cls2)
    assert labs["ln3:lo"]["within"] == [WORN] and labs["ln3:lo"]["label"] == "threshold_tie"
    assert labs["ln3:lo"]["families"][AIR][0] == "interior"
    # what stays shared, further (section 7.13): a pair interior at lo within power 0.10 (P1, KL 0.05) is kept there
    # and dropped at ln3. Its family closes ln3:lo for the fill-up's test too, so the fill-up does not run in a call
    # that labels both margins, while a call that labels ln3 alone runs it; and the family stays in the reading's
    # state in a later call (the extra pass) that no longer labels power 0.10
    def rows4():
        w1 = _srow("W1", WORN, 0.3)
        p1 = dict(_srow("P1", AIR, 0.05, interior_lo=True), pair=True)
        for r in (w1, p1):
            r["disjoint"]["hi"] = False
        return [w1, p1]

    mp = "misfit_answer_preserving"
    both, ln3_only = {"power_0.10": tol, "ln3": tol, "ln10": mp}, {"power_0.10": mp, "ln3": tol, "ln10": mp}
    step = L.ThresholdStep(_KeptOps(rows4(), margins, drop_at=("ln3", "ln10")), margins, cfg)
    step.run_reading("primary", both)
    assert step.labels("primary", both)["power_0.10:lo"]["label"] == "interior"  # P1 within the margin keeping it
    assert not [e for e in step.events if e[0] == "fillup"]
    alone = L.ThresholdStep(_KeptOps(rows4(), margins, drop_at=("ln3", "ln10")), margins, cfg)
    alone.run_reading("primary", ln3_only)
    assert set(alone.fam["primary"]) == {WORN} and [e for e in alone.events if e[0] == "fillup"]
    step.run_reading("primary", ln3_only, fill=False)
    labs = step.labels("primary", ln3_only)
    assert set(step.fam["primary"]) == {WORN, AIR} and labs["ln3:lo"]["families"][AIR][0] == "interior"
    assert labs["ln3:lo"]["within"] == [WORN] and labs["ln3:lo"]["label"] == "threshold_tie"


def test_fill_twin():
    """Test 20: a gold-class world with a sub-minimum trim at 3.99999 gives c+ and c- rows 2 eps apart, c+ a disjoint
    member in wide; in narrow, with a worn pump on the same pump, c+ is not a member and nothing is added; with two
    qualifying faults the nearer in tau_hi units moves; a filter with r0 >= 1.3 gives no_sub_side (E7)."""
    from dataclasses import replace

    from opsim.faults import Fault

    st = _clean_state()
    fam = L.load_families()
    unit = st.plant.unit.name
    for sname, extra in (("wide", ()), ("narrow", (Fault(WORN, 8.0, unit),))):
        setting = L.Setting(sname, fam)
        rule = _rule(st, sname)
        s, g, b = _sub_search(st, setting, [], rule)
        if extra:  # the gold-class world must overlap the gold: a synthetic gold holding the worn pump
            g = L.gold_of(st, list(extra))
            rule.g_star, rule.wf_star = g, rule.views(list(extra))
        h = L.Hyp("B01", ((TRIM, unit),) + tuple((f.name, f.target) for f in extra), None,
                  (rule.sub_box(TRIM),) + tuple(L.vocab_bounds(f.name) for f in extra), "variant", "no",
                  sides=("sub",) + ("counted",) * len(extra))
        d = replace(s.base, faults=(Fault(TRIM, 3.99999, unit),) + extra)
        f = L.Fit(h, 1, "s1", np.zeros(1 + len(extra)), d, 0.0, 1, 0.0, report=dict(kl=0.0))
        s.fits = [f]
        run = L.SubRun(st, setting, fam, rule, s, s.base, True, g, False)
        n0 = len(s.fits)
        out = run.fill_twin()
        assert out["built"] and out["fault"] == TRIM
        assert out["kl_plus"] >= 0 and out["kl_minus"] >= 0
        if sname == "wide":
            assert out["added"] and len(s.fits) == n0 + 2
            cp, cm = s.fits[-2], s.fits[-1]
            mp = {ft.name: ft.magnitude for ft in cp.delta.faults}[TRIM]
            mm = {ft.name: ft.magnitude for ft in cm.delta.faults}[TRIM]
            assert abs((mp - mm) - 2 * rule.eps(TRIM)) <= 1e-12
            rp = run.row(cp)
            assert rp["grades"]["robust"] and rp["member"]["ok"] and run.fill_pairs[id(cp)] == (cm, (TRIM, unit))
            T, _ = run.threshold_world(rp, [0], "lo")
            assert T is rp and run.twin(T, rp, [0])[0]["fit"] is cm
            # the ready pair serves only S = the moved fault (spec review, 15); x follows the moved world (safety 6)
            assert run._fill_ready(cp, {(TRIM, unit)}) and not run._fill_ready(cp, {(AIR, unit)})
            assert not run._fill_ready(cp, {(TRIM, unit), (AIR, unit)})
            assert cp.x[0] == mp and cm.x[0] == mm
        else:
            assert not out["added"] and "pair_rule" in out["member_plus_failed"] and len(s.fits) == n0
    rule = _rule(st)
    v = rule.views([Fault(TRIM, 3.9, unit), Fault(AIR, 2.9, unit)])
    assert L.fill_twin_choice(rule, v)[0]["name"] == TRIM  # 0.1/2.625 against air's 0.1/1.05
    rule._r0 = 1.31
    fl = [Fault("clogged_filter", 1.25, st.plant.filt.name)]
    assert L.fill_twin_choice(rule, rule.views(fl), fl) == (None, "no_sub_side")


def test_capped_buffer():
    """Test 21: a capped sub-side buffer removes a worn pump (L_eff 0 has no effect) but keeps low_suction_level at
    0 (I4); a counted near fault is kept beyond m_min + tau."""
    from opsim.faults import Fault

    rule = _rule(None)
    faults = [Fault(WORN, 1.0, "P1"), Fault("low_suction_level", 0.3), Fault(TRIM, 4.3, "P1")]
    hyp = L.Hyp("X", ((WORN, "P1"), ("low_suction_level", None), (TRIM, "P1")), None,
                (rule.sub_box(WORN), rule.sub_box("low_suction_level"), (4.0, 15.0)))
    views = rule.views(faults)
    near = {(v["name"], v["target"]) for v in views if v["near"]["hi"]}
    assert near == {(WORN, "P1"), ("low_suction_level", None), (TRIM, "P1")}
    bounds, drop = L.buffer_bounds(rule, hyp, views, "hi", near)
    assert drop == [0] and bounds[0] is None
    assert bounds[1] == (0.0, 1e-12)
    assert bounds[2] == (4.0 + 2.625, 15.0)
    # the refit's low level, wherever the optimizer leaves it inside its bounds, is far at hi: the flip test then
    # needs no gold-side or witness-side move of it (spec review, minor 4)
    for v in (0.0, 5e-13, 1e-12):
        w = rule.views([Fault("low_suction_level", v)], None,
                       L.Hyp("Y", (("low_suction_level", None),), None, (bounds[1],)))
        assert not w[0]["near"]["hi"]
        assert not rule.views([Fault("low_suction_level", v)])[0]["near"]["hi"]
    assert rule.views([Fault("low_suction_level", 1e-9)])[0]["near"]["hi"]  # the old upper bound was near


def test_reading_refit_cap(monkeypatch):
    """Test 22: the cap stops further reading refits and marks the reading bounded; a started refit finishes."""
    from types import SimpleNamespace

    st = _clean_state()
    unit = st.plant.unit.name
    clock = [0.0]
    calls = []

    def fake_refit(search, f, bounds, base, setting, tag, log=None, max_nfev=None):
        calls.append(f.hyp.hid)
        clock[0] += 10.0
        return None

    monkeypatch.setattr(L, "refit_bounded", fake_refit)
    monkeypatch.setattr(L, "cpu_s", lambda: clock[0])
    rows = []
    for i in range(3):
        h = L.Hyp(f"H{i}", ((TRIM, unit),), None, ((4.0, 15.0),))
        rows.append(dict(fit=SimpleNamespace(hyp=h), grades=dict(robust=True), kl=0.1 * i))
    bounded = []
    fam = L.load_families()
    out = L.reading_refits(st, SimpleNamespace(rule=object()), dict(usable=rows), "mag_margin", None,
                           L.Setting("wide", fam), dict(fam, search=dict(fam["search"], policy_refits=3)),
                           deadline=5.0, bounded=bounded)
    assert calls == ["H0"] and bounded == ["mag_margin"] and out == []


def test_generator_policy_refits_s8(monkeypatch):
    """Speed-up S8 (after the stage-A run, 2026-10-14): ``reading_refit_limits`` keeps the families file's
    policy_refits for both readings by default, and --generator-policy-refits 1 limits generator_policy alone;
    with 1 the reading refits only the first of the hypotheses it refits by default."""
    from types import SimpleNamespace

    st = _clean_state()
    fam = L.load_families()
    n_fam = int(fam["search"]["policy_refits"])
    assert n_fam == 2
    dflt = L.reading_refit_limits(fam)
    assert dflt == dict(mag_margin=n_fam, generator_policy=n_fam, policy_refits_families_file=n_fam,
                        generator_policy_refits_option=None, S8_in_force=False)
    s8 = L.reading_refit_limits(fam, 1)
    assert s8["generator_policy"] == 1 and s8["mag_margin"] == n_fam and s8["S8_in_force"]
    assert s8["generator_policy_refits_option"] == 1 and s8["policy_refits_families_file"] == n_fam
    # the bounded_by line (decide adds it to the record): only for a limit below the families file's
    assert L.refit_limits_note(dflt) is None and L.refit_limits_note(L.reading_refit_limits(fam, 3)) is None
    assert L.refit_limits_note(s8) == "generator_policy reading refits limited to 1 (families file 2; S8)"
    fam3 = dict(fam, search=dict(fam["search"], policy_refits=3))
    assert L.refit_limits_note(L.reading_refit_limits(fam3, 2)) == \
        "generator_policy reading refits limited to 2 (families file 3)"
    calls = []

    def fake_refit(search, f, bounds, base, setting, tag, log=None, max_nfev=None):
        calls.append(f.hyp.hid)
        return None

    monkeypatch.setattr(L, "refit_bounded", fake_refit)
    rows = []
    for i in range(3):  # three throttles, admitted by generator_policy on a train, with the prior's bounds
        h = L.Hyp(f"H{i}", ((THR, "V1"),), None, ((10.0, 80.0),))
        rows.append(dict(fit=SimpleNamespace(hyp=h), grades=dict(robust=True), kl=0.1 * i))
    setting = L.Setting("wide", fam)
    got = {}
    for lim in (dflt, s8):
        calls.clear()
        L.reading_refits(st, SimpleNamespace(rule=None), dict(usable=rows), "generator_policy", None, setting, fam,
                         n=lim["generator_policy"])
        got[lim["generator_policy"]] = list(calls)
    calls.clear()
    L.reading_refits(st, SimpleNamespace(rule=None), dict(usable=rows), "generator_policy", None, setting, fam)
    assert got[n_fam] == ["H0", "H1"] == calls  # the default: the families file's two, as at 919df2d
    assert got[1] == ["H0"]  # S8: the first of them only


def test_generator_policy_refits_recorded(tmp_path, monkeypatch):
    """--generator-policy-refits reaches decide and is recorded in run.json and in the record (label-independent);
    without it the families file's value is recorded and passed; 0 is refused. The setting's record is decide's own
    (the draw stubbed out of scope, so decide returns early): the limits are in every setting's record from its start
    (review, 2026-10-14)."""
    from types import SimpleNamespace

    seen = []
    real_decide = L.decide

    def spy_decide(*args, **kw):
        seen.append(kw.get("refit_limits"))
        return real_decide(*args, **kw)

    draw = SimpleNamespace(draw_id="stub/draw", state=SimpleNamespace(
        family="F3", generator="G-ind", archetype="train", stratum="single", plant=SimpleNamespace(control="fixed"),
        faults=[]), task_sha256="0" * 64, locator={}, bundle_dir="", files={})
    monkeypatch.setattr(L, "check_out_dir", lambda out: out)
    monkeypatch.setattr(L, "check_source_root", lambda src: dict(root=src, version="stub", pin_set="stub",
                                                                  pins_digest="0" * 64))
    monkeypatch.setattr(L, "load_draw", lambda a, source: draw)
    monkeypatch.setattr(L, "decide", spy_decide)
    monkeypatch.setattr(L, "scope_of", lambda state: (False, "stub: out of scope"))
    monkeypatch.setattr(L, "free_ram_gb", lambda: 32.0)
    monkeypatch.setattr(L, "idle_priority", lambda: "stub")
    monkeypatch.setattr(L, "isolation_audit", lambda family: dict(ok=True))
    n_fam = int(L.load_families()["search"]["policy_refits"])
    for opt, n in ((["--generator-policy-refits", "1"], 1), ([], n_fam)):
        out = tmp_path / f"run{n}"
        seen.clear()
        assert L.main(["--draw", "stub", "--out", str(out), "--version-src", str(tmp_path), "--setting", "narrow",
                       "--budget", "0.01"] + opt) == 0
        run = json.loads((out / "run.json").read_text(encoding="utf-8").splitlines()[0])
        rec = json.loads((out / "records.jsonl").read_text(encoding="utf-8").splitlines()[0])
        for lim in (run["reading_refit_limits"], rec["reading_refit_limits"], seen[0],
                    rec["settings"]["narrow"]["reading_refit_limits"]):
            assert lim["generator_policy"] == n and lim["mag_margin"] == n_fam
            assert lim["S8_in_force"] is (n == 1)
            assert lim["generator_policy_refits_option"] == (1 if opt else None)
        assert rec["settings"]["narrow"]["reason"] == "stub: out of scope"  # decide's own record, returned early
    with pytest.raises(SystemExit):
        L.main(["--draw", "stub", "--out", str(tmp_path / "run0"), "--version-src", str(tmp_path),
                "--generator-policy-refits", "0"])


def test_generator_policy_refits_reach_reading_refits(monkeypatch):
    """S8 where stage B uses it (review, 2026-10-14): with the switch on, submin_after_search passes each reading's
    limit to reading_refits (generator_policy 1 under --generator-policy-refits 1, else the families file's 2;
    mag_margin always 2). SubRun, the sentence and the threshold step are stubbed. decide passes the limits on, to
    submin_after_search and to the switch-off path's reading_refits (checked on decide's source: running decide that
    far needs a draw)."""
    from types import SimpleNamespace

    fam = L.load_families()
    n_fam = int(fam["search"]["policy_refits"])
    setting = L.Setting("wide", fam)
    margins = setting.margins()
    calls = []

    class StubRun:
        def __init__(self, state, setting, fam, rule, search, pd_, star_in_wd, g_star, sentence, log=L.NOLOG):
            self.records = {}

        def clock(self):
            return 0.0

        def add_w_star(self):
            raise AssertionError("w* is not documented here")

        def gold_fill(self, cap_s):
            self.records["fill"] = {}

        def fill_twin(self):
            self.records["fill_twin"] = dict(built=False, reason="stub")

        def classes(self):  # main NI at every margin; both readings lose every witness, so each refits
            out = dict(main=dict(cls={m: "non_identifiable" for m in margins}))
            out.update({rd: dict(cls={m: "identified" for m in margins}) for rd in L.READINGS})
            return out

    def stub_refits(state, search, c, rd, pd_, setting, fam, log=L.NOLOG, deadline=None, bounded=None, n=None):
        calls.append((rd, n))
        return []

    monkeypatch.setattr(L, "SubRun", StubRun)
    monkeypatch.setattr(L, "parsimony_sentence", lambda files, cfg: None)
    monkeypatch.setattr(L, "run_threshold", lambda run, step, log=L.NOLOG: (
        run.classes(), {}, dict(second_pass=False, label_before_pass={}, changed=[])))
    monkeypatch.setattr(L, "reading_refits", stub_refits)
    rule = SimpleNamespace(cfg=json.loads(json.dumps(L.load_submin())))
    for lim, want in ((L.reading_refit_limits(fam, 1), 1), (None, n_fam), (L.reading_refit_limits(fam), n_fam)):
        calls.clear()
        out = L.submin_after_search(None, setting, fam, rule, None, None, False, {}, SimpleNamespace(files={}),
                                    L.NOLOG, None, None, refit_limits=lim)
        assert calls == [("mag_margin", n_fam), ("generator_policy", want)]
        assert set(out[4]["reading_refits"]["refits"]) == set(L.READINGS)
    # decide: every reading_refits call takes n=limits[rd], and submin_after_search gets refit_limits=limits
    fn = next(n for n in ast.walk(TREE) if isinstance(n, ast.FunctionDef) and n.name == "decide")
    kw = {}
    for node in ast.walk(fn):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and \
                node.func.id in ("reading_refits", "submin_after_search"):
            kw.setdefault(node.func.id, []).append({k.arg: ast.unparse(k.value) for k in node.keywords})
    assert [k.get("n") for k in kw["reading_refits"]] == ["limits[rd]"]
    assert [k.get("refit_limits") for k in kw["submin_after_search"]] == ["limits"]


def test_stage1_also_grammar():
    """Test 23: --stage1-also labels resolve by their set of (fault, host, side) (E8)."""
    H = L.Hyp
    hyps = [H("H01", (), None, (), "none"), H("H02", (("pipe_scaling", None),), None, ((8.0, 50.0),)),
            H("H03", (("low_suction_level", None), (THR, None)), None, ((0.5, 3.0), (20.0, 80.0)), "pair"),
            H("H04", ((TRIM, "P1"),), None, ((4.0, 15.0),)), H("H05", ((TRIM, "P2"),), None, ((4.0, 15.0),)),
            H("B01", ((TRIM, "P1"),), None, ((0.0, 4.0),), "variant", "no", sides=("sub",))]

    def hosts(n):
        return ["P1", "P2"]

    def ids(text):
        return [(h.hid if h else None, why) for _, h, why in L.resolve_forced(text, hyps, hosts)]

    assert ids("pipe_scaling") == [("H02", "")]
    assert ids("low_suction_level+throttled_valve") == ids("throttled_valve+low_suction_level") == [("H03", "")]
    assert ids("wrong_impeller_or_trim@P1:sub") == [("B01", "")]
    assert ids("wrong_impeller_or_trim") == [("H04", ""), ("H05", "")]
    assert ids("worn_pump@P1+wrong_impeller_or_trim@P1") == [(None, "no_hypothesis")]
    assert ids("pipe_scaling;wrong_impeller_or_trim@P2") == [("H02", ""), ("H05", "")]


def test_buffered_sensor():
    """A near counted sensor fault is buffered too (spec review, major 1): [2 x accuracy + tau_b, top] of the
    setting's box, kind buffer_counted_<b> (recomputed by --verify); an empty buffer and a sub-side sensor fault give
    no refit, with the reason. The membership cache keys a fixed sensor fault (safety review, minor 4)."""
    from dataclasses import replace

    st = _clean_state()
    fam = L.load_families()
    pt = next(s for s in st.sensors if s.kind == "pressure")
    acc = st.tag(pt.tag).accuracy_units()
    nm = "pressure_sensor_fault"
    for sname, top in (("wide", 6.0), ("narrow", 5.5)):
        setting = L.Setting(sname, fam)
        rule = _rule(st, sname)
        bb, why = L.buffer_sensor_bounds(rule, setting, nm, pt.tag, "hi")
        assert why == "" and bb == pytest.approx((4.1 * acc, top * acc))
        bl, _ = L.buffer_sensor_bounds(rule, setting, nm, pt.tag, "lo")
        assert bl == pytest.approx((2.5 * acc, top * acc))
        assert L.submin_sensor_bounds(rule, setting, nm, pt.tag, "buffer_counted_hi") == pytest.approx(list(bb))
    fam2 = dict(fam, settings=dict(fam["settings"], wide=dict(fam["settings"]["wide"],
                                                               sensor_fault_x_accuracy=[2.0, 4.0])))
    bb, why = L.buffer_sensor_bounds(_rule(st), L.Setting("wide", fam2), nm, pt.tag, "hi")
    assert bb is None and "empty" in why
    # the refit's sensor: the box when the sensor is far, the buffer when near, nothing on its sub side
    setting = L.Setting("wide", fam)
    rule = _rule(st)
    s, g, b = _sub_search(st, setting, [], rule)
    run = L.SubRun(st, setting, fam, rule, s, s.base, True, g, False)
    hs = dict(name=nm, tag=pt.tag, mode="offset", sign=1.0, t_start=0.0, bounds=(2.0 * acc, 6.0 * acc))
    f = L.Fit(L.Hyp("S01", (), hs, ()), 1, "s1", np.zeros(0), s.base, 0.0, 1, 0.0, sensor=L.sensor_for(L.Hyp(
        "S01", (), hs, ())))
    for k, (kind, side) in {2.5: ("buffer_counted_hi", "counted"), 5.0: ("setting", "counted"),
                            1.9: (None, "sub")}.items():
        wf = rule.views([], dict(name=nm, tag=pt.tag, sign=1.0, magnitude=k * acc))
        assert wf[0]["side"] == side
        near = {(v["name"], v["target"]) for v in wf if v["near"]["hi"]}
        sens, why = run._buffer_sensor(f, wf, "hi", near)
        if kind is None:
            assert sens is None and "Default 4" in why
        else:
            assert why == "" and sens["bounds_kind"] == kind and not sens["fixed"]
            assert list(sens["bounds"]) == pytest.approx(
                L.submin_sensor_bounds(rule, setting, nm, pt.tag, kind))
    # membership: the same delta with another fixed sensor magnitude is checked again, not read from the cache
    ok = replace(s.base, sensor=dict(name=nm, tag=pt.tag, sign=1.0, magnitude=3.0 * acc, fixed=True))
    bad = replace(s.base, sensor=dict(name=nm, tag=pt.tag, sign=1.0, magnitude=6.5 * acc, fixed=True))
    assert s.member(ok)["ok"] and not s.member(bad)["ok"] and s.member(ok)["ok"]
    # a sensor twin's move: on abs(v) by exactly 2 eps across 2 x accuracy, its sign kept, the sensor then fixed
    e = rule.eps(nm, pt.tag)
    sens = dict(name=nm, tag=pt.tag, sign=-1.0, magnitude=2.0 * acc + 0.05 * e)
    vs = rule.views([], sens)
    d2, s2 = rule.moved(s.base, sens, vs)
    assert s2["fixed"] and s2["sign"] == -1.0 and d2.sensor == s2
    assert abs(s2["magnitude"] - (sens["magnitude"] - 2.0 * e)) <= 1e-6 * e
    assert L.counted(nm, -sens["magnitude"], st, pt.tag) and not L.counted(nm, -s2["magnitude"], st, pt.tag)
    # narrow: a counted sensor threshold world at c+ lies outside the generator's box (2.5-5.5 x): not built (Def. 7)
    nset = L.Setting("narrow", fam)
    nrule = _rule(st, "narrow")
    sn, gn, _ = _sub_search(st, nset, [], nrule)
    nrun = L.SubRun(st, nset, fam, nrule, sn, sn.base, True, gn, False)
    hn = dict(hs, bounds=(2.5 * acc, 5.5 * acc))
    fn = L.Fit(L.Hyp("S01", (), hn, ()), 1, "s1", np.zeros(0), sn.base, 0.0, 1, 0.0,
               sensor=L.sensor_for(L.Hyp("S01", (), hn, ())))
    cn = dict(fit=fn, wf=nrule.views([], dict(name=nm, tag=pt.tag, sign=1.0, magnitude=2.6 * acc)))
    T, why = nrun.threshold_world(cn, [0], "lo")
    assert T is None and "Default 7" in why
    # a gold-named sensor fault of a threshold world stays in the gold's overlap interval (spec review, minor 16)
    rule.g_star = L.gold_of(st, [], dict(name=nm, tag=pt.tag, sign=1.0, magnitude=3.0 * acc))
    a, b2 = L.overlap_interval(st, nm, 3.0 * acc, pt.tag, "lo")
    want = (max(2.0 * acc, a), min(6.0 * acc, b2))
    assert L.sensor_overlap_bounds(rule, nm, pt.tag, 1.0, (2.0 * acc, 6.0 * acc), "lo") == pytest.approx(want)
    assert L.submin_sensor_bounds(rule, setting, nm, pt.tag, "overlap_lo", 1.0) == pytest.approx(list(want))
    assert L.sensor_overlap_bounds(rule, nm, pt.tag, -1.0, (2.0 * acc, 6.0 * acc), "lo") is None
    assert L.submin_sensor_bounds(rule, setting, nm, pt.tag, "made_up") is None


def test_band_submin(monkeypatch):
    """SubRun.band on the light state (safety review, major 2), with the optimizer and the metric stubbed (each band
    point a real stage-1 space, world delta and W_D+ membership): the profiled row, the outward walk, the rows (side,
    gold, source), the edges, stage 2's evaluation count (safety review, major 1), and the labels after the band: a
    margin NI through band rows alone is undecided (band_only) unless an interior band row lies within it."""
    from dataclasses import replace

    from opsim.faults import Fault

    st = _clean_state()
    fam = L.load_families()
    setting = L.Setting("wide", fam)
    unit = st.plant.unit.name
    rule = _rule(st)
    s, g, b = _sub_search(st, setting, [], rule)
    seen = []

    def fake_fit(sp, x0, max_nfev, sensor=None):
        seen.append(max_nfev)
        x = np.clip(np.asarray(x0, float), sp.lo, sp.hi)
        return x, 0.0, 1, 0.0

    def kl_of(d):
        v = next((f.magnitude for f in d.faults if f.name == TRIM), None)
        return 50.0 if v is None or abs(v - 4.9) < 1e-9 else (0.01 if v < 5.6 else 0.02 if v < 6.9 else 30.0)

    def fake_report(d, sensor=None):
        return dict(kl=kl_of(d), power=0.05, kl_unprofiled=kl_of(d), kl_pilot=kl_of(d), profiled={}), None

    monkeypatch.setattr(L, "fit_space", fake_fit)
    monkeypatch.setattr(s.ev, "report", fake_report)
    h = L.Hyp("H05", ((TRIM, unit),), None, ((4.0, 15.0),))
    f = L.Fit(h, 1, "s1", np.array([4.9]), replace(s.base, faults=(Fault(TRIM, 4.9, unit),)), 0.0, 1, 0.0)
    f.report = fake_report(f.delta)[0]
    s.fits = [f]
    run = L.SubRun(st, setting, fam, rule, s, s.base, True, g, False)
    c0 = run.classes()
    assert set(c0["main"]["cls"].values()) == {"misfit_answer_changing"}
    cells0 = set()
    out = run.band((None, TRIM, 4.25, 4.75, 0.25))  # within tau_lo (1 pp) of the minimum: near at both brackets
    assert out["profiled"]["hid"] == "H05" and out["start_value"] == 4.75
    assert [(r["value"], r["direction"]) for r in out["rows"]] == [(4.75, "start"), (4.5, "down"), (4.25, "down")]
    assert all(r["side"] == "counted" and r["gold"] == [TRIM] and r["source"] == "band" for r in out["rows"])
    assert out["edges"]["power_0.10"] == dict(edge_down=4.25, edge_up=4.75, min_max=[4.25, 4.75])
    assert set(seen) == {int(s.sfam["stage2_max_nfev"])}
    c = run.classes()
    assert set(c["main"]["cls"].values()) == {"non_identifiable"}
    step = L.ThresholdStep(run, run.margins, rule.cfg)
    cls = c["main"]["cls"]
    labs = step.labels("main", cls, band_only=set(step.cells(cls)) - cells0)
    assert {(v["label"], v["reason"]) for v in labs.values()} == {("undecided", "band_only")}
    # a band point beyond tau_hi that fits makes the label interior through the flip test (Default 28)
    run.band((None, TRIM, 6.75, 7.0, 0.25))
    c = run.classes()
    labs = step.labels("main", c["main"]["cls"], band_only=set(step.cells(c["main"]["cls"])) - cells0)
    assert labs["power_0.10:hi"]["label"] == "interior" and labs["power_0.10:lo"]["label"] == "interior"


def test_certificate_writer(tmp_path):
    """The certificate writer (decide's step 9; safety review, major 2): the w* row's certificate ('W*', a valid
    Windows name) is written and verifies; a second world with the same hypothesis and start gets its own file
    (spec review 9, safety review minor 5); reading backers are recorded."""
    files = _bundle(HEAD_BUNDLE)
    t = _pilot("clean.pkl")
    st = L.strip_record(t)
    fam = L.load_families()
    setting = L.Setting("wide", fam)
    rule = _rule(st)
    s, g, b = _sub_search(st, setting, [], rule, files)
    run = L.SubRun(st, setting, fam, rule, s, s.base, True, g, False)
    pk = os.path.join(PILOT, "clean.pkl")
    draw = L.Draw("test/k10022-clean", st, files, None, "census",
                  dict(kind="pickle", path=L._norm(pk), sha256=L.sha256_file(pk)), L.sha256_file(pk),
                  L._norm(HEAD_BUNDLE), L.check_source_root(ROOT))
    w1, w2 = run.row(run.add_w_star()), run.row(run.add_w_star())
    todo = [("w-hat", w1, ["w-hat"]), ("w-hat", w2, ["w-hat"])]
    extra = {id(w1): dict(backs_readings={"main": {"ln3"}})}
    mask = fam["plant_inp_mask"].get(st.archetype, {})
    paths = L.write_certificates(draw, setting, b, s.base, mask, str(tmp_path), todo, extra, g,
                                 L.sha256_file(L.FAMILIES_PATH), L.code_hash(), rule)
    assert [os.path.basename(p) for p in paths] == ["wide-w-hat-wx-w_star.json", "wide-w-hat-wx-w_star-2.json"]
    assert sorted(os.listdir(tmp_path)) == ["wide-w-hat-Wx-w_star-2.json", "wide-w-hat-Wx-w_star.json"]
    c = json.load(open(paths[0], encoding="utf-8"))
    assert c["backs_readings"] == {"main": ["ln3"]} and c["w_d"] == "sub_minimum"
    for p in paths:
        v = L.verify(p, fam)
        assert v["ok"], (p, v["diffs"])


def test_verify_gold_near_and_flips(monkeypatch):
    """The gold-near-candidate role (spec review, major 3), checked by --verify's role checks: disjoint at its
    brackets, no witness-side S, gold near threshold; at a bracket where the flip test says otherwise it fails. And a
    flip test whose analytic and grader verdicts disagree gives no S and no gold near threshold (departure 12)."""
    from dataclasses import replace

    from opsim.faults import Fault

    st = _clean_state()
    fam = L.load_families()
    setting = L.Setting("wide", fam)
    unit = st.plant.unit.name
    rule = _rule(st)
    gold = [Fault(TRIM, 5.229, unit)]
    rule.g_star, rule.wf_star = L.gold_of(st, gold), rule.views(gold)
    d = replace(L.star_delta(st, L.Builder(st)), faults=(Fault(TRIM, 1.0, unit),))
    gw = L.gold_of(st, d.faults)
    cert = dict(role="gold-near-candidate", roles=["gold-near-candidate"], backs_labels=["main/ln3:hi"],
                brackets=["hi"], hyp_faults=[[TRIM, unit]], mag_bounds=[list(rule.sub_box(TRIM))])

    def check(c):
        out = dict(ok=True, diffs={})
        L.verify_submin(c, "x.json", rule, st, None, setting, d, None, gw, out)
        return out

    assert check(cert)["ok"]
    assert "gold_near_lo" in check(dict(cert, backs_labels=["main/ln3:lo"]))["diffs"]  # far from the floor's band
    assert "brackets" in check(dict(cert, brackets=[], backs_labels=[]))["diffs"]
    assert "mag_bounds_" + TRIM in check(dict(cert, mag_bounds=[[2.0, 3.9]]))["diffs"]
    # inconsistent flips: no S, not gold near threshold, not interior
    calls = []
    real = L.disjoint_at

    def fake(g1, g2, b):
        calls.append(b)
        return (True, True) if len(calls) == 1 else (False, True)

    monkeypatch.setattr(L, "disjoint_at", fake)
    th = (THR, 37.0, None)
    res = _flip_case(_rule(st), st, [th], [th, (TRIM, 4.09, unit)])["hi"]
    assert not res["consistent"] and res["S"] is None and not res["gold_near"] and not res["interior"]
    # --verify applies N3: a world interior at hi passes interior-lo even when its lo flips disagree (spec review 10)
    rule = _rule(st)
    gold = [Fault(THR, 37.0)]
    rule.g_star, rule.wf_star = L.gold_of(st, gold), rule.views(gold)
    # throttle as the gold's, a far trim, and air 0.2 pp above its minimum: near at both brackets, but dropping it
    # keeps the answers disjoint, so the world is interior at hi
    d = replace(L.star_delta(st, L.Builder(st)), faults=(Fault(THR, 37.0), Fault(TRIM, 7.0, unit),
                                                         Fault(AIR, 3.2, unit)))
    gw = L.gold_of(st, d.faults)

    def fake_lo(g1, g2, b):
        an, gr = real(g1, g2, b)
        return (an, not gr) if b == "lo" and g2 is not gw else (an, gr)

    monkeypatch.setattr(L, "disjoint_at", fake_lo)
    cert = dict(role="interior-hi", roles=["interior-hi", "interior-lo"], brackets=["hi", "lo"],
                backs_labels=["main/ln3:hi", "main/ln3:lo"], hyp_faults=[[THR, None], [TRIM, unit], [AIR, unit]],
                mag_bounds=[[20.0, 80.0], [4.0, 15.0], [3.0, 6.0]])
    out = dict(ok=True, diffs={})
    L.verify_submin(cert, "x.json", rule, st, None, setting, d, None, gw, out)
    assert out["ok"], out["diffs"]
    assert rule.flip_test(rule.faults_of(d, None), gw, "hi")["interior"]
    assert not rule.flip_test(rule.faults_of(d, None), gw, "lo")["interior"]  # lo alone would have failed


def test_void_record():
    """A failing certificate voids every class and label it backs (spec review, minor 12): the final class, each
    reading's class at the margins it backs (primary included), the flat labels, the readings' label cells and words,
    and the families' labels; the others stay."""
    r = {"class": {"ln3": "non_identifiable", "ln10": "non_identifiable"},
         "labels": {"primary/ln3:hi": "threshold_tie", "primary/ln3:lo": "interior"}}
    r["readings"] = {"primary": dict(cls={"ln3": "non_identifiable", "ln10": "non_identifiable"}),
                     "main": dict(cls={"ln3": "non_identifiable", "ln10": "non_identifiable"})}
    r["threshold"] = dict(readings=dict(primary=dict(
        labels={"ln3:hi": dict(label="threshold_tie", families={TRIM: ["threshold_tie", ""]}),
                "ln3:lo": dict(label="interior", families={})},
        words={"ln3": "threshold tie; interior at the floor"})))
    r["families"] = {TRIM: dict(labels={"primary/ln3:hi": "threshold_tie"})}
    cert = dict(roles=["threshold-twin"], backs=[], backs_labels=["primary/ln3:hi"],
                backs_family_labels=[["primary/ln3:hi", TRIM]], backs_readings={"primary": ["ln10"]})
    L.void_record(r, cert)
    assert r["class"] == {"ln3": "non_identifiable", "ln10": "non_identifiable"}
    assert r["readings"]["primary"]["cls"] == {"ln3": "non_identifiable", "ln10": "void"}
    assert r["readings_unverified"]["primary"]["ln10"] == "non_identifiable" and "main" not in r["readings_unverified"]
    assert r["labels"] == {"primary/ln3:hi": "void", "primary/ln3:lo": "interior"}
    t = r["threshold"]["readings"]["primary"]
    assert t["labels"]["ln3:hi"]["label"] == "void" and t["labels"]["ln3:lo"]["label"] == "interior"
    assert t["words"]["ln3"] == "void" and t["labels"]["ln3:hi"]["families"][TRIM][0] == "void"
    assert r["families"][TRIM]["labels"]["primary/ln3:hi"] == "void"
    # the main class's best-disjoint certificate voids the class and every reading resting on the same world
    cert = dict(roles=["best-disjoint"], backs=["ln3"], backs_readings={"main": ["ln3"], "primary": ["ln3"]})
    L.void_record(r, cert)
    assert r["class"]["ln3"] == "void" and r["readings"]["main"]["cls"]["ln3"] == "void"


# ------------------------------------------------------------- the documented setting (design 2026-10-15, section 3.6)

D1_CLAIM = ("D:/worldparts-data/labeller/runs/submin-20261014-A/certs/0bc65c2_dev_ops-f3-002_a000/"
            "wide-interior-hi-B14band6.75-s1+band3+band3.25+band3.5+band3.75+band4+band4.25+band4.5+band4.75+band5"
            "+band5.25+band5.5+band5.75+band6+band6.25+band6.5+band6.75.json")
M1_CERT_DIR = "D:/worldparts-data/labeller/runs/dev-20261008-review-B/certs/head_pilot_k10022_M1_2"
SRC_HEAD = "D:/worldparts-data/census/src-d877b26"


def _doc_setting(**ov):
    fam = L.load_families()
    o = dict(dol_band=0.5, slip="print")
    o.update(ov)
    f = L.documented_fam(fam, L.load_documented(), o, L.sha256_file(L.DOCUMENTED_PATH))
    return L.Setting("documented", f)


def _doc_rule(st, setting):
    return L.SubRule(L.load_submin(), st, setting, L.sha256_file(L.SUBMIN_PATH))


def _old_labeller_4a7():
    """The labeller at 4a7bb0b (before the documented setting), in memory, as _old_labeller does for d877b26."""
    name = "labeller_4a7bb0b"
    if name in sys.modules:
        return sys.modules[name]
    r = subprocess.run(["git", "-C", ROOT, "show", "4a7bb0b:research/labeller.py"], capture_output=True)
    if r.returncode != 0:
        pytest.skip("4a7bb0b not reachable")
    mod = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader=None))
    mod.__file__ = os.path.join(ROOT, "research", "labeller_4a7bb0b.py")
    sys.modules[name] = mod
    exec(compile(r.stdout, mod.__file__, "exec"), mod.__dict__)
    return mod


def test_documented_off_is_unchanged():
    """Documented test 1: narrow and wide are as at 4a7bb0b: membership (with and without the sub-minimum rule) on 200
    random deltas, the stage-1 and stage-2 spaces, the projection, iso_margin, and a slip-less delta's JSON."""
    from dataclasses import replace

    from opsim.faults import Fault
    from opsim.pump import AsBuilt

    O = _old_labeller_4a7()
    st = _clean_state()
    fam = L.load_families()
    unit = st.plant.unit.name
    rng = np.random.default_rng(11)
    b, bo = L.Builder(st), O.Builder(st)
    d0 = L.star_delta(st, b)
    names = list(st.candidates)
    for sname in ("narrow", "wide"):
        s, so = L.Setting(sname, fam), O.Setting(sname, fam)
        rule, rule_o = _rule(st, sname), O.SubRule(L.load_submin(), st, so, L.sha256_file(L.SUBMIN_PATH))
        for _ in range(100):
            box = L.asbuilt_box(L.Setting("wide", fam), st.plant.unit.pump)
            ab = AsBuilt(**{k: rng.uniform(box[k][0] - 0.02, box[k][1] + 0.02) for k in L.AB_KEYS})
            lv = {p: v * float(np.exp(rng.uniform(-1.6, 1.6))) for p, v in d0.leaves.items()}
            nm = names[int(rng.integers(len(names)))]
            faults = () if nm in ("none", "reverse_rotation") or nm in L.SENSOR_FAULTS else \
                (Fault(nm, float(rng.uniform(0.0, 20.0)), unit if nm in L.PUMP_TARGETED else None,
                       beta=0.75 if nm == "leak" else None),)
            d = replace(d0, asbuilt={unit: ab}, leaves=lv, f_dol=50.0 + float(rng.uniform(-0.7, 0.7)), faults=faults)
            do = O.Delta(faults=d.faults, asbuilt=d.asbuilt, f_dol=d.f_dol, leaves=d.leaves, sensor=d.sensor)
            assert L.member_flags(st, b, s, d) == O.member_flags(st, bo, so, do)
            assert rule.member_flags(b, s, d) == rule_o.member_flags(bo, so, do)
            assert d.to_json() == do.to_json() and d.key() == do.key()
        pd_, ch = L.projection(st, b, s)
        pdo, cho = O.projection(st, bo, so)
        assert pd_.to_json() == pdo.to_json() and ch == cho
        ev = L.Evaluator(st, b, s, None, None, fam)
        evo = O.Evaluator(st, bo, so, None, None, fam)
        for faults in (((TRIM, unit),), ((THR, None), ("leak", None))):
            h = L.Hyp("X", faults, None, tuple(L.vocab_bounds(n) for n, _ in faults))
            ho = O.Hyp("X", faults, None, tuple(O.vocab_bounds(n) for n, _ in faults))
            for per_leaf in (False, True):
                sp = L.Space(ev, h, pd_, 1, s, per_leaf=per_leaf)
                spo = O.Space(evo, ho, pdo, 1, so, per_leaf=per_leaf)
                assert sp.names == spo.names and np.array_equal(sp.lo, spo.lo) and np.array_equal(sp.hi, spo.hi)
                assert np.array_equal(sp.x0, spo.x0)
                x = sp.lo + rng.random(sp.lo.size) * (sp.hi - sp.lo)
                assert sp.delta(x).to_json() == spo.delta(x).to_json()
    model = st.plant.unit.pump
    ref = L.pump_reference(model)
    for _ in range(20):
        ab = AsBuilt(**{k: rng.uniform(*L.asbuilt_box(L.Setting("wide", fam), model)[k]) for k in L.AB_KEYS})
        assert L.iso_margin(model.with_asbuilt(ab), ref) == O.iso_margin(model.with_asbuilt(ab), ref)


def test_documented_table():
    """Documented test 2: every row has a basis code and a bounded_by text; the setting's numbers are design 2.2's
    under Decision A (a); the bands per claim are Decision B (a)(i); the families and submin files are those every
    stage-C certificate names."""
    doc = L.load_documented()
    ids = [r["id"] for r in doc["rows"]]
    assert ids == ["1", "2", "3", "4", "5a", "5b", "6", "7", "8", "9", "10", "11", "12", "13", "14", "15"]
    for r in doc["rows"]:
        assert r["basis"] and set(r["basis"].replace("+", "")) <= set("DCXTGJ") and "bounded_by" in r
    s = doc["setting"]
    assert s["asbuilt"]["box"] == {"f_q": [0.92, 1.08], "f_h": [0.95, 1.05], "s_h": [-0.05, 0.05],
                                   "f_l": [0.85, 1.30], "s_l": [-0.15, 0.15]}
    assert s["roughness_ratio"] == [0.25, 4.0] and s["u_minor"] == [0.7, 1.3] and s["leak_beta"] == [0.5, 2.79]
    assert s["slip_factor"] == [0.8, 1.2] and s["slip_factor_small"] == [0.7, 1.3]
    assert s["bias_rule"] == "stated" and s["drift_rule"] == "double" and s["pair_rule"] == "any_distinct"
    assert s["dol_frequency_half_width_hz"] is None and s["slip_reading"] is None  # a run must name both
    assert doc["bands"]["second_answers"]["dol_band"] == 0.05 and doc["bands"]["second_answers"]["slip"] == "print"
    assert doc["bands"]["absence"]["dol_band"] == 0.5 and doc["bands"]["absence"]["slip"] == "iec"
    assert doc["requires_sub_minimum"] is True and doc["primary_margin"] == "power_0.10"
    assert doc["open_rows"]["widest"]["roughness_ratio_main"][1] == pytest.approx(8.0 * (1 - 1e-9), rel=1e-12)
    assert doc["open_rows"]["widest"]["roughness_ratio_main"][1] < 8.0
    wide = L.load_families()["settings"]["wide"]
    for k in ("bias_rule", "drift_rule", "pair_rule", "sensor_fault_x_accuracy", "sensor_onset", "roughness_ratio",
              "u_minor"):
        assert s[k] == wide[k], k
    cert = "D:/worldparts-data/labeller/runs/submin-20261014-C/certs/head_avmin-calib_k13064"
    if os.path.isdir(cert):
        c = json.load(open(os.path.join(cert, sorted(os.listdir(cert))[0]), encoding="utf-8"))
        assert c["hashes"]["families_sha256"] == L.sha256_file(L.FAMILIES_PATH)
        assert c["submin_sha256"] == L.sha256_file(L.SUBMIN_PATH)
    with pytest.raises(ValueError):
        L.documented_fam(L.load_families(), doc, dict(dol_band=0.05), "x")
    with pytest.raises(ValueError):
        L.parse_doc_overrides(["slip=maybe"])
    with pytest.raises(ValueError):
        L.parse_doc_overrides(["dol_band=0.05", "dol_band=0.5"])
    assert L.parse_doc_overrides(["dol_band=0.05", "slip=print", "open_rows=widest", "iso_bars=both"]) == \
        dict(dol_band=0.05, slip="print", open_rows="widest", iso_bars="both")
    assert L.band_role(doc, dict(dol_band=0.05, slip="print")) == "second answers"
    assert L.band_role(doc, dict(dol_band=0.5, slip="iec")) == "absence"
    assert L.band_role(doc, dict(dol_band=0.5, slip="print")) == "comparison"


_D1_MEMBER = """
import sys, json, importlib.util, argparse
spec = importlib.util.spec_from_file_location("lab", {lab!r})
L = importlib.util.module_from_spec(spec); sys.modules["lab"] = L; spec.loader.exec_module(L)
src = L.check_source_root({root!r})
a = argparse.Namespace(draw={draw!r}, dev=None, census=None, slot=None, bundle=None, draw_id="doc-membership-d1")
d = L.load_draw(a, src)
fam = L.load_families()
cert = json.load(open({cert!r}, encoding="utf-8"))
doc = L.load_documented()
sha = L.sha256_file(L.DOCUMENTED_PATH)
st = d.state
d0 = L.delta_from_json(cert["world_delta"], st.plant, st.archetype)
out = {{}}
for band in (0.5, 0.05, 0.2):
    s = L.Setting("documented", L.documented_fam(fam, doc, dict(dol_band=band, slip="print"), sha))
    rule = L.SubRule(L.load_submin(), st, s, L.sha256_file(L.SUBMIN_PATH))
    m = L.member_flags(st, L.Builder(st, rule=rule), s, d0, rule=rule)
    out[str(band)] = [m["ok"], m["failed"], m["iso_both_bars"]]
print(json.dumps(out))
"""


def test_documented_membership():
    """Documented test 3: D1's stage-A claim world is a member at dol_band=0.5 and not at 0.05 (or 0.2); beta 2.5 is
    a member in documented and not in wide; k_s 1.15 with slip=iec only; under open_rows=widest a main-pipe ratio of
    7.9 is a member and 8.0 is not, while a suction ratio of 9.5 is."""
    from dataclasses import replace

    from opsim.faults import Fault

    if os.path.isdir(SRC_0BC) and os.path.exists(D1_CLAIM):
        draw = "D:/worldparts-data/census/controls-final/0bc65c2/dev/ops-f3-002/a000"
        code = _D1_MEMBER.format(lab=LAB, root=SRC_0BC, draw=draw, cert=D1_CLAIM)
        env = dict(os.environ, PYTHONPATH=SRC_0BC, OPENBLAS_NUM_THREADS="1")
        r = subprocess.run([sys.executable, "-P", "-c", code], capture_output=True, text=True, env=env, timeout=900)
        assert r.returncode == 0, r.stderr[-3000:]
        res = json.loads(r.stdout.strip().splitlines()[-1])
        assert res["0.5"][0] is True, res
        assert res["0.05"][0] is False and "f_dol_in_band" in res["0.05"][1]
        assert res["0.2"][0] is False
    st = _clean_state()
    unit = st.plant.unit.name
    b = L.Builder(st)
    d0 = L.star_delta(st, b)
    fam = L.load_families()
    leak = replace(d0, faults=(Fault("leak", 5.0, None, beta=2.5),))
    for sname, ok in (("wide", False), ("documented", True)):
        s = _doc_setting() if sname == "documented" else L.Setting("wide", fam)
        assert _doc_rule(st, s).member_flags(b, s, leak)["ok"] is ok
    d = replace(d0, slip={unit: 1.15})
    assert _doc_rule(st, _doc_setting(slip="iec")).member_flags(b, _doc_setting(slip="iec"), d)["ok"]
    for s in (_doc_setting(slip="print"), L.Setting("wide", fam)):
        m = _doc_rule(st, s).member_flags(b, s, d)
        assert not m["ok"] and "slip_in_box" in m["failed"]
    assert not _doc_rule(st, _doc_setting(slip="iec")).member_flags(
        b, _doc_setting(slip="iec"), replace(d0, slip={unit: 1.25}))["ok"]
    sw = _doc_setting(open_rows="widest")
    rw = _doc_rule(st, sw)
    main = next(p for p, k, _ in b.leaf_list if k == "r" and p[0] == "pipe1")
    suc = next(p for p, k, _ in b.leaf_list if k == "r" and p[0] == "unit")
    assert rw.member_flags(b, sw, replace(d0, leaves={**d0.leaves, main: 7.9}))["ok"]
    assert not rw.member_flags(b, sw, replace(d0, leaves={**d0.leaves, main: 8.0}))["ok"]
    assert rw.member_flags(b, sw, replace(d0, leaves={**d0.leaves, suc: 9.5}))["ok"]
    assert not _doc_rule(st, _doc_setting()).member_flags(b, _doc_setting(),
                                                          replace(d0, leaves={**d0.leaves, suc: 9.5}))["ok"]


def test_slip_leaf():
    """Documented test 4: k_s = 1 reproduces the simulation bit for bit; k_s = 1.2 lowers the speed at nearly the
    same load by about 0.2 x the slip at that load; on a lone DOL train stage 1 has as many free parameters as wide
    (one speed parameter, Default 29), split into f_dol in the band and k_s nearest 1; stage 2 frees both."""
    from dataclasses import replace

    st = _clean_state()
    unit = st.plant.unit.name
    b = L.Builder(st)
    d0 = L.star_delta(st, b)
    w0 = b.world(d0)
    assert L._max_sim_diff(w0.sim, b.world(replace(d0, slip={unit: 1.0})).sim) == 0.0
    w2 = b.world(replace(d0, slip={unit: 1.2}))
    n0, n2 = (np.asarray(w.sim.signals[f"{unit}.n"], float) for w in (w0, w2))
    run = (n0 > 1) & (n2 > 1)
    slip0 = L.slip_rpm_median(st, w0.sim, w0.drivers, unit, b.motor(unit))
    drop = float(np.median(n0[run] - n2[run]))
    assert 0.17 * slip0 < drop < 0.23 * slip0, (drop, slip0)
    fam = L.load_families()
    sw = L.Setting("wide", fam)
    sd = _doc_setting(dol_band=0.05, slip="iec")
    ev_w = L.Evaluator(st, b, sw, None, None, fam)
    ev_d = L.Evaluator(st, b, sd, None, None, sd.fam)
    h = L.Hyp("X", ((TRIM, unit),), None, ((4.0, 15.0),))
    pd_w, _ = L.projection(st, b, sw)
    pd_d, _ = L.projection(st, b, sd)
    sp_w, sp_d = L.Space(ev_w, h, pd_w, 1, sw), L.Space(ev_d, h, pd_d, 1, sd)
    assert len(sp_w.names) == len(sp_d.names) and "f_speed" in sp_d.names and "f_dol" not in sp_d.names
    i = sp_d.names.index("f_speed")
    hz = b.slip_rpm_star(unit) * float(b.motor(unit).poles) / 120.0
    assert sp_d.hi[i] == pytest.approx(50.05 + 0.2 * hz, rel=1e-12)
    assert sp_d.lo[i] == pytest.approx(49.95 - 0.2 * hz, rel=1e-12)
    x = sp_d.x0.copy()
    x[i] = 50.03
    dd = sp_d.delta(x)
    assert dd.f_dol == 50.03 and dd.slip == {}
    x[i] = 50.05 + 0.1 * hz
    dd = sp_d.delta(x)
    assert dd.f_dol == pytest.approx(50.05) and dd.slip[unit] == pytest.approx(0.9, rel=1e-9)
    s2 = L.Space(ev_d, h, dd, 1, sd, per_leaf=True)
    assert "f_dol" in s2.names and f"slip:{unit}" in s2.names
    assert s2.x0[s2.names.index(f"slip:{unit}")] == pytest.approx(0.9, rel=1e-9)
    sp_p = L.Space(ev_d, h, pd_d, 1, _doc_setting(dol_band=0.05, slip="print"))
    assert "f_dol" in sp_p.names and "f_speed" not in sp_p.names


def test_trade():
    """Documented test 4a: a DOL world off the band, traded to the band edge with the slip that keeps its speed at its
    own median load, keeps the median running speed; the per-sample residual (the load varies) is reported."""
    from dataclasses import replace

    t = _pilot("M1_2.pkl")
    st = L.strip_record(t)
    files = _bundle("D:/worldparts-data/labeller/bundles/head_pilot_k10022_M1_2/r1")
    pk = os.path.join(PILOT, "M1_2.pkl")
    draw = L.Draw("test/k10022-M1_2", st, files, None, "census",
                  dict(kind="pickle", path=L._norm(pk), sha256=L.sha256_file(pk)), L.sha256_file(pk),
                  "D:/worldparts-data/labeller/bundles/head_pilot_k10022_M1_2/r1", L.check_source_root(ROOT))
    ctx = L.DocContext(draw, L.load_families(), L.load_documented(), L.sha256_file(L.DOCUMENTED_PATH),
                       dict(dol_band=0.05, slip="iec"), L.load_submin(), L.sha256_file(L.SUBMIN_PATH))
    unit = st.plant.unit.name
    d = replace(ctx.pd_, f_dol=50.10)
    td, info = L.trade_world(ctx, d, "band:0.05")
    assert td.f_dol == pytest.approx(50.05) and 0.8 <= td.slip[unit] < 1.0
    w, wt = ctx.builder.world(d), ctx.builder.world(td)
    n, nt = (np.asarray(x.sim.signals[f"{unit}.n"], float) for x in (w, wt))
    run = (n > 1) & (nt > 1)
    assert abs(float(np.median(nt[run]) - np.median(n[run]))) < 0.05
    resid = float(np.max(np.abs(nt[run] - n[run])))
    assert resid < 0.05 * info["slip_rpm_median"], resid
    assert ctx.member(td)["ok"]
    k_t, info_k = L.trade_world(ctx, d, "k:0.8")
    assert k_t.slip[unit] == 0.8 and k_t.f_dol < 50.10
    assert L.trade_world(ctx, replace(d, f_dol=50.03), "band:0.05")[0] is None
    # a world that already has a slip leaf keeps its own speed: k_s = k0 - (f - f_t) / hz
    d9 = replace(d, slip={unit: 0.95})
    t9, i9 = L.trade_world(ctx, d9, "band:0.05")
    assert t9.slip[unit] == pytest.approx(0.95 - 0.05 / i9["slip_hz_median"], rel=1e-12)
    n9, nt9 = (np.asarray(ctx.builder.world(x).sim.signals[f"{unit}.n"], float) for x in (d9, t9))
    run9 = (n9 > 1) & (nt9 > 1)
    assert abs(float(np.median(nt9[run9]) - np.median(n9[run9]))) < 0.05


def test_slow_line():
    """Documented test 4b: w_star_outside lists the ticket's 3 % line on a 48 Hz DOL train (4 % slow) and not on a 50
    Hz one; without the line in task.md it is never listed."""
    doc = L.load_documented()
    line = ("- `pump_running_slow`: no pump on a variable-speed drive (" + doc["slow_line"]["text"] + ")\n").encode()
    st48 = L.strip_record(_pilot("M1_2.pkl"))
    st50 = _clean_state()
    r48 = L.slow_line(st48, {"task.md": b"# Task\n" + line}, doc)
    assert r48["present"] and len(r48["outside"]) == 1 and 3.9 < r48["outside"][0]["slow_pct"] < 4.2
    assert L.slow_line(st50, {"task.md": b"# Task\n" + line}, doc) == dict(present=True, outside=[])
    assert L.slow_line(st48, {"task.md": b"# Task\nno such line\n"}, doc) == dict(present=False, outside=[])
    b = L.Builder(st48)
    s = _doc_setting(dol_band=0.05, slip="print")
    wo = L.w_star_outside(st48, b, s, _doc_rule(st48, s), {"task.md": line}, doc)
    assert {x["check"] for x in wo["rows"]} == {"f_dol_in_band", "slow_line"} and not wo["member"]


def test_iso_both_bars():
    """Documented test 5: a curve that meets one bar of the 2B cross only passes membership under the code's
    either-bar test, is recorded iso_both_bars false, and fails under iso_bars=both."""
    from dataclasses import replace

    from opsim.pump import AsBuilt

    st = _clean_state()
    unit = st.plant.unit.name
    model = st.plant.unit.pump
    ref = L.pump_reference(model)
    s = _doc_setting()
    rng = np.random.default_rng(5)
    box = L.asbuilt_box(s, model)
    pick = None
    for _ in range(3000):
        ab = AsBuilt(**{k: rng.uniform(*box[k]) for k in L.AB_KEYS})
        m = L.asbuilt_member(model, ab, s, ref)
        if m["in_box"] and m["iso9906_2B"] and m["monotone"] and not m["iso9906_2B_both"]:
            pick = ab
            break
    if pick is None:
        pytest.skip("no one-bar as-built found in the box")
    b = L.Builder(st)
    d = replace(L.star_delta(st, b), asbuilt={unit: pick})
    m = _doc_rule(st, s).member_flags(b, s, d)
    assert m["ok"] and m["iso_both_bars"] == {unit: False}
    s2 = _doc_setting(iso_bars="both")
    m2 = _doc_rule(st, s2).member_flags(b, s2, d)
    assert not m2["ok"] and f"{unit}.iso9906_2B_both" in m2["failed"]


def test_printed_references():
    """Addendum 5: the printed guarantee point is the plant.md BEP flow and the pump-curve table's row at it, read as
    printed (head m, efficiency %), with the code's p2; a document without the row gives None."""
    files = _bundle(HEAD_BUNDLE)
    st = _clean_state()
    b = L.Builder(st)
    unit = st.plant.unit.name
    refs = L.printed_references(files, b)
    md = files["plant.md"].decode("utf-8")
    q_bep = float(re.search(r"catalogue best-efficiency flow ([0-9.]+) m³/h", md).group(1))
    rows = [ln.split(",") for ln in files[f"tables/pump_curve_{unit}.csv"].decode("utf-8").splitlines()[1:]]
    row = next(r for r in rows if float(r[0]) == q_bep)
    q, h, eta, p2 = refs[unit]
    assert q == pytest.approx(q_bep / 3600.0, rel=1e-15) and h == float(row[1]) and eta == float(row[2]) / 100.0
    code = L.pump_reference(st.plant.unit.pump)
    assert p2 == code[3] and q == pytest.approx(code[0], rel=1e-12)
    # the printed row is rounded (0.1 m, 0.1 %) and the code's point is the fitted curve: close, not the same
    assert abs(h - code[1]) <= 0.01 * h and abs(eta - code[2]) <= 0.005
    no_row = dict(files)
    no_row[f"tables/pump_curve_{unit}.csv"] = b"flow_m3h,head_m,efficiency_pct,npsh3_m\n0,30,,\n"
    assert L.printed_references(no_row, b) == {unit: None}
    assert L.printed_references({}, b) == {unit: None}
    rec = L.printed_ref_record(refs)[unit]
    assert rec["q_m3h"] == pytest.approx(q_bep) and rec["eta_pct"] == pytest.approx(float(row[2]))


def test_printed_references_station():
    """Addendum 5 on a three-pump station (census k12000): each pump set's section and table is read on its own; a
    table without its BEP row gives None for that unit only."""
    from types import SimpleNamespace

    files = _bundle("D:/worldparts-data/labeller/bundles/head_census_F3-G-ind_k12000/r1")
    model = _clean_state().plant.unit.pump  # p2 only; the station's own pumps need the HEAD pickle
    stub = SimpleNamespace(units={u: ("units", i) for i, u in enumerate(("P1", "P2", "P3"))},
                           state=SimpleNamespace(plant=SimpleNamespace(units=[SimpleNamespace(pump=model)] * 3)))
    sets = {ln.split(",")[0]: ln.split(",") for ln in files["tables/pump_sets.csv"].decode("utf-8").splitlines()[1:]}
    refs = L.printed_references(files, stub)
    for u in ("P1", "P2", "P3"):
        assert refs[u] is not None and refs[u][0] * 3600.0 == pytest.approx(float(sets[u][-1]), rel=1e-12)
    cut = dict(files)
    tab = files["tables/pump_curve_P2.csv"].decode("utf-8").splitlines()
    q2 = refs["P2"][0] * 3600.0
    cut["tables/pump_curve_P2.csv"] = "\n".join(ln for ln in tab if not ln.startswith(f"{q2:g},")).encode()
    r2 = L.printed_references(cut, stub)
    assert r2["P2"] is None and r2["P1"] == refs["P1"] and r2["P3"] == refs["P3"]


def test_claim_2b_line():
    """Addendum 5: the claim's 2B line (both bars and efficiency at the printed point) is recorded per running pump in
    the documented setting and never changes membership; without a printed point it is None; narrow and wide never
    record it."""
    from dataclasses import replace

    files = _bundle(HEAD_BUNDLE)
    st = _clean_state()
    unit = st.plant.unit.name
    s = _doc_setting()
    b = L.Builder(st)
    d = L.star_delta(st, b)
    rule = _doc_rule(st, s)
    m0 = rule.member_flags(b, s, d)
    assert m0["iso_claim"] == {unit: None}
    b.printed_refs = L.printed_references(files, b)
    m1 = rule.member_flags(b, s, d)
    pb = m1["asbuilt"][unit]["iso_bars_printed"]
    assert m1["iso_claim"] == {unit: bool(pb["both"] >= 0.0)} and set(pb) == {"vertical", "horizontal", "efficiency",
                                                                             "either", "both"}
    # an efficiency nobody's curve reaches: the line fails, membership is unchanged
    q, h, _, p2 = b.printed_refs[unit]
    b.printed_refs = {unit: (q, h, 0.99, p2)}
    m2 = rule.member_flags(b, s, d)
    assert m2["iso_claim"] == {unit: False} and m2["ok"] == m0["ok"] and m2["failed"] == m0["failed"]
    assert m2["asbuilt"][unit]["iso_bars_printed"]["efficiency"] < 0
    for name in ("narrow", "wide"):
        sw = L.Setting(name, L.load_families())
        mw = L.member_flags(st, b, sw, replace(d))
        assert "iso_claim" not in mw and "iso_bars_printed" not in mw["asbuilt"][unit]


def test_label_dependence_claim_line():
    """Addendum 5: fails_claim_2b is true only when every interior world behind a label fails the claim's 2B line,
    false when one meets it, and None when a world's line was not computed."""

    class _Run:
        def __init__(self, rows):
            self.rows = rows

        def rows_for(self, rd, m):
            return self.rows

        def interior(self, r, b):
            return True

    def row(claim, both=True):
        f = type("F", (), {"delta": L.Delta()})()
        return dict(kl=0.01, fit=f, member=dict(iso_claim=claim, iso_both_bars={"P1": both}))

    labels = {"primary": {"power_0.10:hi": dict(label="interior")}}
    margins = {"power_0.10": 0.066}
    get = lambda rows: L.label_dependence(_Run(rows), labels, margins)["primary/power_0.10:hi"]  # noqa: E731
    assert get([row({"P1": False}), row({"P1": False})])["fails_claim_2b"] is True
    assert get([row({"P1": False}), row({"P1": True})])["fails_claim_2b"] is False
    assert get([row({"P1": True}), row({"P1": None})])["fails_claim_2b"] is None
    assert get([row({"P1": True}, both=False)])["iso_reading_dependent"] is True


def test_traded_name():
    """Two trades of one certificate get different names (the target, without its colon, is in the name); the full
    path decides the short name, exactly at TRADED_PATH_MAX; a name under the limit in a long folder (stage DA's CC-11
    case) is shortened too."""
    sha = "a6abf6d5bbd6" + "0" * 52
    short = "wide-best-disjoint-H19-s5.json"
    d = os.path.abspath(os.path.join(os.sep, "t"))  # names only: nothing is created
    n1, n2 = (L.traded_name(d, sha, t, os.path.join("x", short)) for t in ("band0.2", "k0.8"))
    assert n1 != n2 and n1 == f"trade-a6abf6d5bbd6-band0.2-{short}"
    prefix = len(os.path.join(d, "trade-a6abf6d5bbd6-k0.8-"))
    at = "w" * (L.TRADED_PATH_MAX - prefix - 5) + ".json"  # the full path is exactly TRADED_PATH_MAX
    assert len(os.path.join(d, f"trade-a6abf6d5bbd6-k0.8-{at}")) == L.TRADED_PATH_MAX
    assert L.traded_name(d, sha, "k0.8", at) == f"trade-a6abf6d5bbd6-k0.8-{at}"
    over = "w" + at
    assert L.traded_name(d, sha, "k0.8", over) == "trade-a6abf6d5bbd6-k0.8.json"
    claim = "wide-interior-hi-B14band6.75-s1" + "".join(f"+band{x:g}" for x in np.arange(3, 6.8, 0.25)) + ".json"
    assert len(claim) < L.TRADED_PATH_MAX
    deep = os.path.join(d, "f" * max(1, L.TRADED_PATH_MAX - len(d) - len(claim) + 5))
    assert L.traded_name(deep, sha, "k0.8", claim) == "trade-a6abf6d5bbd6-k0.8.json"


def test_fit_cert_name():
    """A certificate name is kept while its full path is at most 259 characters (what Windows opens), so every name
    that could be written before is unchanged; over it, band runs in the start tag are compressed, and if that is not
    enough the stem is cut with a hash; the result fits 255 characters and is deterministic."""
    claim = "wide-interior-hi-B14band6.75-s1" + "".join(f"+band{x:g}" for x in np.arange(3, 6.8, 0.25)) + ".json"
    root = os.path.abspath(os.path.join(os.sep, "t"))
    assert L.fit_cert_name(root, claim) == claim
    pad = L.WIN_PATH_MAX - len(os.path.join(root, "")) - len(claim) - 1  # the folder, a separator, the name
    at = os.path.join(root, "d" * pad)  # the full path is exactly 259
    assert len(os.path.join(at, claim)) == L.WIN_PATH_MAX and L.fit_cert_name(at, claim) == claim
    over = os.path.join(root, "d" * (pad + 1))
    n = L.fit_cert_name(over, claim)
    assert n == "wide-interior-hi-B14band6.75-s1+band3..6.75(16).json" and n == L.fit_cert_name(over, claim)
    assert len(os.path.abspath(os.path.join(over, n))) <= L.CERT_PATH_MAX
    walk = "documented-interior-hi-B14band9-s1" + "".join(f"+band{x:g}" for x in np.arange(0, 9.1, 0.25))
    tw = walk + "+T-twin.json"
    n2 = L.fit_cert_name(over, tw)
    assert n2 == "documented-interior-hi-B14band9-s1+band0..9(37)+T-twin.json"
    long_hid = "documented-w-hat-" + "H" * 300 + "-s1.json"
    n3 = L.fit_cert_name(root, long_hid)
    assert len(os.path.abspath(os.path.join(root, n3))) <= L.CERT_PATH_MAX and n3.endswith(".json")
    assert n3[-14:-5] == "-" + L.hashlib.sha256(long_hid.encode()).hexdigest()[:8]


def test_trade_key_case():
    """A twin finds its T's trade whatever the case of T's path on the command line (records hold lower-cased
    paths on Windows); the key keeps the folder and the target."""
    folder = "D:/worldparts-data/labeller/runs/submin-20261014-B/certs/head_pilot_k10022_clean"
    t_real = folder + "/wide-best-disjoint-H09T-s4+T.json"
    twin_of = "wide-best-disjoint-H09T-s4+T.json"
    for t_path in (t_real, L._norm(t_real)):
        key_t = L.trade_key(t_path, os.path.basename(t_path), "band:0.05")
        assert key_t == L.trade_key(folder + "/x-twin.json", twin_of, "band:0.05")
    assert L.trade_key(t_real, twin_of, "band:0.05") != L.trade_key(t_real, twin_of, "k:0.8")


def _doc_draw(st, files):
    pk = os.path.join(PILOT, "clean.pkl")
    return L.Draw("test/k10022-clean", st, files, None, "census",
                  dict(kind="pickle", path=L._norm(pk), sha256=L.sha256_file(pk)), L.sha256_file(pk),
                  L._norm(HEAD_BUNDLE), L.check_source_root(ROOT))


def test_verify_documented_roundtrip(tmp_path):
    """Documented test 6: a documented certificate (a world at 50.2 Hz, dol_band 0.5) verifies; a changed documented
    hash, or its override changed to dol_band 0.05, fails."""
    from dataclasses import replace

    files = _bundle(HEAD_BUNDLE)
    st = _clean_state()
    s = _doc_setting(dol_band=0.5, slip="iec")
    rule = _doc_rule(st, s)
    srch, g, b = _sub_search(st, s, [], rule, files)
    run = L.SubRun(st, s, s.fam, rule, srch, srch.base, True, g, False)
    draw = _doc_draw(st, files)
    d = replace(srch.base, f_dol=50.2, slip={st.plant.unit.name: 0.95})
    r = run.row(L.Fit(L.Hyp("H01", ()), 1, "s1", np.zeros(0), d, 0.0, 1, 0.0))
    paths = L.write_certificates(draw, s, b, srch.base, {}, str(tmp_path), [("w-hat", r, ["w-hat"])], {}, g,
                                 L.sha256_file(L.FAMILIES_PATH), L.code_hash(), rule)
    c = json.load(open(paths[0], encoding="utf-8"))
    assert c["setting"] == "documented" and c["documented"]["overrides"] == dict(dol_band=0.5, slip="iec")
    assert c["hashes"]["documented_sha256"] == L.sha256_file(L.DOCUMENTED_PATH)
    assert c["slip_leaves"] == {st.plant.unit.name: 0.95} and c["band_role"] == "absence"
    fam = L.load_families()
    v = L.verify(paths[0], fam)
    assert v["ok"], v["diffs"]

    def tamper(fn, name):
        cc = json.load(open(paths[0], encoding="utf-8"))
        fn(cc)
        q = os.path.join(str(tmp_path), name)
        json.dump(cc, open(q, "w", encoding="utf-8"))
        return L.verify(q, fam)

    v = tamper(lambda cc: cc["hashes"].update(documented_sha256="0" * 64), "t1.json")
    assert not v["ok"] and "documented_sha256" in v["diffs"]
    v = tamper(lambda cc: cc["documented"]["overrides"].update(dol_band=0.05), "t2.json")
    assert not v["ok"] and "f_dol_in_band" in v["diffs"]["membership"]
    v = tamper(lambda cc: cc["documented"]["overrides"].update(slip="print"), "t3.json")
    assert not v["ok"] and "slip_in_box" in v["diffs"]["membership"]


def test_recheck(tmp_path):
    """Documented test 7: --recheck of a 10-08 wide certificate (k10022 M1@2, HEAD pins) passes under its own setting
    and reports documented membership at the four bands, the offset, both bar margins, the bias fractions and the
    critical box scale; no trade is asked for (--trade-to none); the draw's w_star_outside at the first two bands."""
    if not (os.path.isdir(SRC_HEAD) and os.path.isdir(M1_CERT_DIR)):
        pytest.skip("HEAD source root or the 10-08 certificates not present")
    cert = os.path.join(M1_CERT_DIR, sorted(x for x in os.listdir(M1_CERT_DIR) if x.startswith("wide-"))[0])
    out = os.path.join(L.SCRATCH, "runs", f"doconly-test-recheck-{os.getpid()}")
    env = dict(os.environ, PYTHONPATH=SRC_HEAD, OPENBLAS_NUM_THREADS="1")
    try:
        r = subprocess.run([sys.executable, "-P", LAB, "--recheck", cert, "--trade-to", "none", "--verify-root",
                            SRC_HEAD, "--out", out], capture_output=True, text=True, env=env, timeout=900)
        assert r.returncode == 0, r.stdout[-2000:] + r.stderr[-2000:]
        res = json.loads(open(os.path.join(out, "recheck.jsonl"), encoding="utf-8").readline())
        dr = json.loads(open(os.path.join(out, "recheck-draws.jsonl"), encoding="utf-8").readline())
    finally:
        import shutil

        shutil.rmtree(out, ignore_errors=True)
    assert res["own_verify"]["ok"] and res["trades"] == []
    assert set(res["membership"]) == {"0.5", "0.05", "0", "0.2"}
    assert "f_dol_offset" in res and res["iso_bars"] and res["critical_box_scale"]["scale"] is not None
    assert res["running_units"] and set(res["running_units"]) <= set(res["iso_both_bars"])
    assert all(set(v) == {"total_frac", "shift_frac"} for v in res["bias_fractions"].values())
    # the draw's w* (48 Hz, a HEAD train ticket with the 3 % line) at both bands: the band and the line
    for bnd in ("0.5", "0.05"):
        wo = dr["w_star_outside"][bnd]
        assert {x["check"] for x in wo["rows"]} == {"f_dol_in_band", "slow_line"} and wo["slow_line_present"]


def test_import_rows(tmp_path):
    """Documented test 8: imported rows enter main and primary, never own_search; a forced import enters main only;
    a sub-minimum import never enters classic; a non-member is refused with a reason."""
    from dataclasses import replace

    from opsim.faults import Fault

    files = _bundle(HEAD_BUNDLE)
    st = _clean_state()
    unit = st.plant.unit.name
    s = _doc_setting(dol_band=0.05, slip="print")
    rule = _doc_rule(st, s)
    srch, g, b = _sub_search(st, s, [], rule, files)
    draw = _doc_draw(st, files)

    def cert(name, d, forced=False, source="stage1", hyp=((TRIM, unit),), bounds=((4.0, 15.0),)):
        c = dict(w_star=dict(sha256=draw.task_sha256), world_delta=d.to_json(), setting="wide", role="best-disjoint",
                 search=dict(hypothesis_id="H05", hypothesis="x", stage=1, x=[], space=[]), forced=forced,
                 source=source, hyp_faults=[list(x) for x in hyp], mag_bounds=[list(x) for x in bounds],
                 w_d="sub_minimum", metric=dict(kl=0.0))
        p = os.path.join(str(tmp_path), name)
        json.dump(L.jsonable(c), open(p, "w", encoding="utf-8"))
        return p

    base = srch.base
    pa = cert("a.json", replace(base, faults=(Fault(TRIM, 7.0, unit),)))
    pb = cert("b.json", replace(base, faults=(Fault(TRIM, 7.5, unit),)), forced=True, source="1f")
    pc = cert("c.json", replace(base, faults=(Fault(TRIM, 7.0, unit), Fault(THR, 10.0))),
              hyp=((TRIM, unit), (THR, None)), bounds=((4.0, 15.0), (0.0, 20.0 - 8e-5)))
    pd_ = cert("d.json", replace(base, f_dol=50.2, faults=(Fault(TRIM, 7.0, unit),)))
    res = L.import_rows([pa, pb, pc, pd_], draw, srch, s, rule)
    assert [x["status"] for x in res] == ["imported", "imported", "imported", "refused"]
    assert "f_dol_in_band" in res[3]["reason"]
    run = L.SubRun(st, s, s.fam, rule, srch, base, True, g, False)
    rows = {r["fit"].origin.rsplit("/", 1)[-1]: r for r in run.rows() if r["fit"].imported}
    ra, rb, rc = rows["a.json"], rows["b.json"], rows["c.json"]
    assert L.admits("main", ra) and L.admits("primary", ra) and not L.admits("own_search", ra)
    assert L.admits("main", rb) and not L.admits("primary", rb) and not L.admits("unforced", rb)
    assert not L.admits("own_search", rb) and not L.admits("classic", rb)
    assert rc["n_sub"] == 1 and not L.admits("classic", rc) and L.admits("main", rc)
    assert "own_search" in run.classes() and "own_search" in run.labelled_readings
    # import ids carry the source's sha (two sources with one hypothesis id never share a root); kl_fit is a number
    assert ra["fit"].hyp.hid.startswith("I") and ra["fit"].hyp.hid != rb["fit"].hyp.hid
    assert np.isfinite(ra["fit"].kl_fit)
    # a world derived from an imported row stays imported (own_search leaves it out): the projection of a non-member
    main = next(p for p, k, _ in b.leaf_list if k == "r" and p[0] == "pipe1")
    bad = replace(ra["fit"], delta=replace(ra["fit"].delta, leaves={**ra["fit"].delta.leaves, main: 9.0}))
    g = srch._project(bad)
    assert g is not None and g.imported == ra["fit"].imported and not L.admits("own_search", run.row(g))


def test_band_refit_bounds():
    """Documented test 9 (bounds only; no refit runs here, the smoke draw exercises one): every fault of the
    certificate's hypothesis is kept beyond its hi buffer, and the refit space holds the band and the slip reading."""
    from dataclasses import replace

    from opsim.faults import Fault

    files = _bundle(HEAD_BUNDLE)
    st = _clean_state()
    unit = st.plant.unit.name
    for slip in ("print", "iec"):
        s = _doc_setting(dol_band=0.05, slip=slip)
        rule = _doc_rule(st, s)
        srch, g, b = _sub_search(st, s, [], rule, files)
        run = L.SubRun(st, s, s.fam, rule, srch, srch.base, True, g, False)
        h = L.Hyp("H05", ((TRIM, unit), (THR, None)), None, ((4.0, 15.0), (20.0, 80.0)))
        f = L.Fit(h, 1, "s1", np.zeros(0), replace(srch.base, f_dol=50.2, faults=(Fault(TRIM, 6.75, unit),
                                                                                 Fault(THR, 37.35))), 0.0, 1, 0.0)
        c = run.row(f)
        near = {(v["name"], v["target"]) for v in c["wf"]}
        bounds, drop = L.buffer_bounds(rule, h, c["wf"], "hi", near, f.delta)
        assert not drop
        assert bounds[0][0] == pytest.approx(4.0 + rule.tau(TRIM, unit, "hi"))
        assert bounds[1][0] == pytest.approx(20.0 + rule.tau(THR, None, "hi"))
        h2 = L.Hyp("H05x", h.faults, None, tuple(bounds))
        sp = L.Space(srch.ev, h2, replace(f.delta, sensor=None), 1, s)
        if slip == "print":
            i = sp.names.index("f_dol")
            assert (sp.lo[i], sp.hi[i]) == (pytest.approx(49.95), pytest.approx(50.05))
        else:
            i = sp.names.index("f_speed")
            assert sp.hi[i] > 50.05 and sp.lo[i] < 49.95
    # band 0 (a curve point): the frequency is not searched and is held at f_nom; a print run drops a slip leaf
    s0 = _doc_setting(dol_band=0.0, slip="print")
    srch, g, b = _sub_search(st, s0, [], _doc_rule(st, s0), files)
    sp = L.Space(srch.ev, h2, replace(f.delta, sensor=None, slip={unit: 0.9}), 1, s0)
    assert "f_dol" not in sp.names and "f_speed" not in sp.names
    dd = sp.delta(sp.x0)
    assert dd.f_dol == 50.0 and dd.slip == {}


def test_documented_requires_submin():
    """Documented test 10: the documented setting refuses to run without the sub-minimum switch and without its band
    and slip reading."""
    st = _clean_state()
    s = _doc_setting()
    draw = L.Draw("test", st, {}, None, "census", {}, None, None, {})
    with pytest.raises(ValueError, match="sub-minimum"):
        L.decide(draw, "documented", s.fam, 0.01, submin=None, documented=dict(doc=L.load_documented()))
    with pytest.raises(ValueError, match="slip"):
        L.documented_fam(L.load_families(), L.load_documented(), dict(dol_band=0.05), "x")
    # main refuses at start-up, before any draw is loaded (after the review: --setting all used to run narrow and
    # wide first)
    out = os.path.join(L.SCRATCH, "runs", f"doconly-test-refuse-{os.getpid()}")
    for argv in (["--setting", "all", "--doc-override", "dol_band=0.05", "--doc-override", "slip=print"],
                 ["--setting", "documented", "--sub-minimum", "on", "--doc-override", "dol_band=0.05"]):
        with pytest.raises(SystemExit):
            L.main(["--draw", "no-such-draw.pkl", "--out", out, "--version-src", ROOT] + argv)
    assert not os.path.exists(out)


def test_documented_setting_names(capsys):
    """Documented test 11: --setting documented and all, and the documented: prefix of --band, are accepted."""
    assert L.parse_band_specs(["documented:wrong_impeller_or_trim:0:9:0.25"])[0][0] == "documented"
    with pytest.raises(SystemExit):
        L.parse_band_specs(["other:wrong_impeller_or_trim:0:9:0.25"])
    for sname in ("documented", "all"):
        assert L.main(["--setting", sname, "--print-pins", ROOT]) == 0
    capsys.readouterr()
    assert L.SETTING_NAMES == ("narrow", "wide", "documented")


def test_uninstall_guard_restores_stubbed_functions():
    """Regression: the guard must not outlive the labeller's tests (it once stubbed generators.screen for the whole
    pytest session, failing test_generators). Runs last in this file; the module fixture's teardown is idempotent."""
    import generators.screen as screen

    assert getattr(screen, "_labeller_armed", False), "the guard should have armed generators.screen on load"
    with pytest.raises(L.IsolationError):
        screen.full_validation_retry()
    L.uninstall_guard()
    assert not any(getattr(f, "labeller_guard", False) for f in sys.meta_path)
    assert not getattr(screen, "_labeller_armed", False)
    assert screen.full_validation_retry.__module__ == "generators.screen"
    assert screen.full_validation_retry.__code__.co_name == "full_validation_retry"


# ------------------------------------------------------------------------- the study's five defects (OD3 option B)


def test_candidate_worlds_keeps_imports():
    """DC defect 1: the cap on stage-0 sensor fits (``sensor_reports``) applies to the run's own fits only; every
    imported row enters, whether its fit objective is above or below the run's own, and the run's own selection is
    the one it makes without imports."""
    from types import SimpleNamespace

    sens = dict(name="sensor_bias", tag="PT1", mode="step", sign=1.0, t_start=0.0)

    def fit(hid, kl, imported=""):
        return L.Fit(L.Hyp(hid, (), dict(sens)), 0, "s0", np.array([]), None, kl, 1, 0.0, sensor=dict(sens),
                     report=dict(kl=kl), imported=imported)

    own = [fit(f"S{i:03d}", float(i)) for i in range(1, 11)]
    s1 = [L.Fit(L.Hyp("H01", ()), 1, "s1", np.array([]), None, 0.5, 1, 0.0, report=dict(kl=0.5))]

    def hids(fits):
        search = SimpleNamespace(fits=fits, sfam=dict(sensor_reports=8), ev=None)
        return [f.hyp.hid for f in L.candidate_worlds(search)]

    alone = hids(own + s1)
    assert alone == [f"S{i:03d}" for i in range(1, 9)] + ["H01"]
    for kls in ((100.0, 101.0, 102.0), (0.1, 0.2, 0.3)):
        imp = [fit(f"I{j}", kl, imported=f"{j:012x}") for j, kl in enumerate(kls)]
        got = hids(own + s1 + imp)
        assert [h for h in got if not h.startswith("I")] == alone
        assert [h for h in got if h.startswith("I")] == ["I0", "I1", "I2"]


def test_threshold_world_candidate_in_place(monkeypatch):
    """DC defect 2 (sub-minimum design section 6.1): a candidate that already sits at c+ (inside its pin [c+, c+ +
    0.1 eps]) is T itself under T's bounds, with no refit and one simulation; its twin is built from T's pinned bounds
    (2 eps below, on the sub side). A candidate 0.5 eps above c+ is refitted as before, and so is one at c+ whose world
    the stage-1 space cannot hold (a leaf above its box), and the interior twin's T_int (one refit, design section
    6.1). ``_inside`` reads every fault's T bound and the sensor fault's bounds."""
    from dataclasses import replace

    from opsim.faults import Fault

    st = _clean_state()
    fam = L.load_families()
    setting = L.Setting("wide", fam)
    unit = st.plant.unit.name
    rule = _rule(st)
    s, g, b = _sub_search(st, setting, [], rule)
    run = L.SubRun(st, setting, fam, rule, s, s.base, True, g, False)
    e = rule.eps(TRIM)
    h = L.Hyp("H05", ((TRIM, unit),), None, ((4.0, 15.0),))
    calls = []
    real = L.fit_space

    def spy(sp, x0, max_nfev, sensor=None):
        calls.append(max_nfev)
        return real(sp, x0, 1, sensor=sensor)  # one evaluation: the test checks the call, not the fit

    monkeypatch.setattr(L, "fit_space", spy)
    # a leaf above its box: the stage-1 space cannot hold the candidate's world, so its start is another world
    p_out, k_out, _ = next(x for x in s.ev.builder.leaf_list if x[1] == "r")
    off = dict(s.base.leaves)
    off[p_out] = 1.5 * L.leaf_box(setting, k_out, "f3", p_out)[1]
    cases = ((rule.c_plus(TRIM) + 0.05 * e, s.base.leaves, False), (rule.c_plus(TRIM) + 0.5 * e, s.base.leaves, True),
             (rule.c_plus(TRIM) + 0.05 * e, off, True))
    for val, leaves, refit in cases:
        calls.clear()
        d = replace(s.base, faults=(Fault(TRIM, val, unit),), leaves=dict(leaves))
        c = run.row(L.Fit(h, 1, "s1", np.array([val]), d, 0.0, 1, 0.0))
        fl = rule.flip_test(c["wf"], c["gold"], "hi")
        assert fl["S_names"] == [TRIM]
        T, why = run.threshold_world(c, fl["S"], run.interval(c))
        assert T is not None, why
        assert len(calls) == int(refit), (val, calls)
        assert T["fit"].hyp.mag_bounds[0] == run._pin(TRIM, unit, "counted")
        if refit:
            continue
        assert T["fit"] is not c["fit"] and T["fit"].nfev == 1 and T["fit"].start == "s1+T"
        assert T["fit"].delta.faults[0].magnitude == val
        assert T["kl"] == pytest.approx(c["kl"], rel=1e-9, abs=1e-12)
        Tm, why = run.twin(T, c, fl["S"])
        assert Tm is not None, why
        assert Tm["fit"].hyp.sides == ("sub",)
        assert abs((Tm["fit"].delta.faults[0].magnitude - val) + 2 * e) <= 1e-6 * e
        # the interior twin's T_int stays one refit (design section 6.1), also for a candidate in place
        calls.clear()
        Ti, why = run.threshold_world(c, fl["S"], run.interval(c), in_place=False)
        assert Ti is not None and len(calls) == 1, (why, calls)
    with open(LAB, encoding="utf-8") as fh:
        assert "threshold_world(r, S, self.ops.interval(r), in_place=False)" in fh.read()
    # _inside on its own (no simulation): another fault outside its T bound, and the sensor fault's bounds
    v1 = rule.c_plus(TRIM) + 0.05 * e
    h2 = L.Hyp("H07", ((TRIM, unit), (THR, None)), None, ((4.0, 15.0), L.vocab_bounds(THR)))
    pin = run._pin(TRIM, unit, "counted")
    for v2, (a2, b2), want in ((0.5, (0.4, 0.6), True), (0.7, (0.4, 0.6), False)):
        d2 = replace(s.base, faults=(Fault(TRIM, v1, unit), Fault(THR, v2, None)))
        f2 = L.Fit(h2, 1, "s1", np.array([v1, v2]), d2, 0.0, 1, 0.0)
        assert run._inside(dict(fit=f2, wf=[]), [pin, (a2, b2)], None) is want, v2
    f1 = L.Fit(h, 1, "s1", np.array([v1]), replace(s.base, faults=(Fault(TRIM, v1, unit),)), 0.0, 1, 0.0)
    sens = dict(bounds=(1.0, 2.0))
    for wf, want in (([dict(sensor=True, mag=1.5)], True), ([dict(sensor=True, mag=2.5)], False), ([], False)):
        assert run._inside(dict(fit=f1, wf=wf), [pin], sens) is want, wf


def test_rule_files_byte_identical():
    """H3b (OD3 option B; work plan L1): the four rule files stay byte-identical, so --verify keeps accepting the
    DB-DD certificates. DC defect 3 (A(b)'s f_l lower bound 0.70, a judgment value) lives in the documented file and
    is therefore not fixed; H3b runs A(a) only, where that box is not used."""
    want = {"labeller_families.json": "5c0666fce37fc3319cf0cdc89812047fed94f8c5f4c087fb85b0238202ee0839",
            "labeller_submin.json": "1337f3465a80bce42a755108fefa6beae26ca89c45b391769dfd3efa9f7aa1f3",
            "labeller_documented.json": "16c2f49f6ec0419ac41737c9fa1f7c773469f5016f937db8c111db5aa0896bab",
            "labeller_allowlist.json": "8b000e4881318b82587d7a4a702e2a3d24d45999d7812c519d73ddf0b08663e6"}
    for name, sha in want.items():
        assert L.sha256_file(os.path.join(os.path.dirname(LAB), name)) == sha, name
    assert L.load_documented()["open_rows"]["exact"]["asbuilt"]["box"]["f_l"] == [0.7, 1.6]


def test_documented_record_text_open_rows():
    """DC defect 4: under open_rows=widest or exact, rows_used names the option's column for the open rows (2, 3, 4,
    6, 7, 10) and drops their A(a) basis codes, except row 10 under widest, which stays G; bounded_by names only the
    G rows that still censor absence claims (design section 2.4). Without the option both fields are as before."""
    doc = L.load_documented()
    rows = L.documented_rows_used(_doc_setting(), doc)
    assert [r["basis"] for r in rows] == [r["basis"] for r in doc["rows"]]
    assert all("basis_option" not in r for r in rows)
    bb = L.documented_bounded_by(_doc_setting(), doc, [], True)
    assert bb[0] == doc["bounded_by"][0]
    assert any(x.startswith("absence claims censored by: the G rows (3, 4, 6, 7, 10; row 8's lower edge) and the T")
               for x in bb)
    for opt, g_rows in (("widest", "the G rows (10; row 8's lower edge)"),
                        ("exact", "the G rows (row 8's lower edge)")):
        st = _doc_setting(open_rows=opt)
        rows = {r["id"]: r for r in L.documented_rows_used(st, doc)}
        for i in ("2", "3", "4", "6", "7", "10"):  # the open rows (Decision A)
            assert rows[i]["basis_option"].startswith(f"{opt}: A("), (opt, i)
            if opt == "widest" and i == "10":  # row 10 stays G (the option's label; design section 2.4)
                assert "row 10 stays G" in rows[i]["basis_option"]
                assert rows[i]["basis"] == "G" and rows[i]["judgment"] is False
            else:
                assert rows[i]["basis"] is None and rows[i]["judgment"] is None, (opt, i)
        assert rows["1"]["basis"] == "D+C" and rows["8"]["basis"] == "C" and "basis_option" not in rows["8"]
        bb = L.documented_bounded_by(st, doc, [], True)
        assert not any(x.startswith("G rows 3, 4, 6, 7, 10") for x in bb)
        assert any(x.startswith(f"absence claims censored by: {g_rows} and the T rows") for x in bb), (opt, bb)


def test_vfull_starts_from_own_world(monkeypatch):
    """DD defect 5 (5a, 5b, 5c): V_full's polish starts from the candidate's own world. Where cb63d71's space and start
    already give it (an ordinary stage-0 or stage-1 row on the search's base world, here with every roughness leaf at
    its box edge), they are kept: the same bounds and start. Elsewhere the space is built on the row's own world, at
    its own magnitudes and leak exponent: a step row refitted on another world (5a), a stage-2 row (5b) and a stage-0
    leak row on a base world with beta 0.65 (5c), with a leak hypothesis also for the step and stage-2 rows. For each
    of these the test asserts that cb63d71's start is another world. End to end, v_full's first polish starts from
    the step row's world and the record says so."""
    from dataclasses import replace

    import scipy.optimize

    from opsim.faults import Fault

    st = _clean_state()
    fam = L.load_families()
    setting = L.Setting("wide", fam)
    unit = st.plant.unit.name
    rule = _rule(st)
    s, g, b = _sub_search(st, setting, [], rule)
    ev = s.ev
    h = L.Hyp("H05", ((TRIM, unit),), None, ((4.0, 15.0),))
    sp_b = L.Space(ev, h, s.base, 1, setting)
    x = sp_b.x0.copy()
    x[0] = 7.5
    for j, nm in enumerate(sp_b.names):
        if nm.startswith("ab:"):
            x[j] = sp_b.lo[j] + 0.55 * (sp_b.hi[j] - sp_b.lo[j])
        elif nm.startswith("g:") and nm.endswith(":r"):
            x[j] = 0.3 * sp_b.hi[j]
    parent = sp_b.delta(x)
    assert not L.same_world(parent, s.base)
    sp_p = L.Space(ev, h, replace(parent, sensor=None), 1, setting)  # as _refit builds a step row's space
    xs = sp_p.x0.copy()
    xs[0] = 6.0
    step = L.Fit(h, 1, "s1+T", xs, sp_p.delta(xs), 0.0, 1, 0.0, source="step")
    assert not L.same_world(L.Space(ev, h, s.base, 1, setting).delta(step.x), step.delta)
    d0 = L.Space(ev, h, s.base, 0, setting).delta(np.array([7.0]))
    stage0 = L.Fit(h, 0, "s0", np.array([7.0]), d0, 0.0, 1, 0.0)
    sp2 = L.Space(ev, h, parent, 1, setting, per_leaf=True)
    x2 = sp2.x0.copy()
    x2[0] = 9.0
    stage2 = L.Fit(h, 2, "s1+leaf", x2, sp2.delta(x2), 0.0, 1, 0.0)
    assert not L.same_world(sp2.delta(sp2.x0), stage2.delta)  # cb63d71: the middle of the magnitude bounds
    # the leak exponent (5c, and the start of every leak hypothesis): beta 0.65 on the base world, 0.6 in the rows
    hl = L.Hyp("H09", ((TRIM, unit), ("leak", None)), None, ((4.0, 15.0), L.vocab_bounds("leak")))
    m_l = 0.5 * sum(L.vocab_bounds("leak"))
    base_l = replace(s.base, faults=(Fault("leak", m_l, None, beta=0.65),))  # p_s(w*) with a leak fault
    x0l = np.array([7.0, m_l])
    stage0l = L.Fit(hl, 0, "s0", x0l, L.Space(ev, hl, base_l, 0, setting).delta(x0l), 0.0, 1, 0.0)
    assert [ft.beta for ft in stage0l.delta.faults if ft.name == "leak"] == [0.65]
    sp_o = L.Space(ev, hl, base_l, 1, setting)  # cb63d71's start of a stage-0 row: the base world, beta 0.75
    xo = sp_o.x0.copy()
    xo[:2] = stage0l.x
    assert not L.same_world(sp_o.delta(xo), stage0l.delta)
    sp_l = L.Space(ev, hl, replace(parent, sensor=None), 1, setting)
    xl = sp_l.x0.copy()
    xl[:2] = (6.0, m_l)
    xl[sp_l.names.index("beta")] = 0.6
    stepl = L.Fit(hl, 1, "s1+T", xl, sp_l.delta(xl), 0.0, 1, 0.0, source="step")
    assert not L.same_world(L.Space(ev, hl, s.base, 1, setting).delta(stepl.x), stepl.delta)
    sp2l = L.Space(ev, hl, parent, 1, setting, per_leaf=True)
    x2l = sp2l.x0.copy()
    x2l[:2] = (9.0, m_l)
    x2l[sp2l.names.index("beta")] = 0.6
    stage2l = L.Fit(hl, 2, "s1+leaf", x2l, sp2l.delta(x2l), 0.0, 1, 0.0)
    # a carried sensor fault (a stage-2 row on a world that carries w*'s) is part of the row's world
    sens = dict(name="pressure_sensor_fault", tag="PT1", mode="offset", sign=1.0, t_start=0.0, magnitude=0.5,
                fixed=True)
    sp2s = L.Space(ev, h, replace(parent, sensor=sens), 1, setting, per_leaf=True)
    stage2s = L.Fit(h, 2, "s1+leaf", x2, sp2s.delta(x2), 0.0, 1, 0.0)
    assert not L.same_world(replace(stage2s.delta, sensor=None), stage2s.delta)
    for f, base in ((step, s.base), (stage2, s.base), (stage0l, base_l), (stepl, s.base), (stage2l, s.base),
                    (stage2s, s.base)):
        sp, x0 = L.vfull_start(ev, f, setting, base)
        assert sp.base is f.delta and L.same_world(sp.delta(x0), f.delta), (f.hyp.hid, f.start)
    # an ordinary stage-1 row (all roughness leaves at their box edge) and a stage-0 row on the base world: cb63d71's
    # space and start are kept (a space rebuilt on the row's own world would rescale the hidden-factor groups)
    xr = sp_b.x0.copy()
    xr[0] = 7.5
    for j, nm in enumerate(sp_b.names):
        if nm.startswith("g:") and nm.endswith(":r"):
            xr[j] = sp_b.hi[j]
    ordinary = L.Fit(h, 1, "s1", xr, sp_b.delta(xr), 0.0, 1, 0.0)
    rebuilt = L.Space(ev, h, ordinary.delta, 1, setting)
    assert not (np.array_equal(rebuilt.lo, sp_b.lo) and np.array_equal(rebuilt.hi, sp_b.hi))
    for f, x_old in ((ordinary, xr), (stage0, np.concatenate([[7.0], sp_b.x0[1:]]))):
        sp, x0 = L.vfull_start(ev, f, setting, s.base)
        assert sp.base is s.base and np.array_equal(sp.lo, sp_b.lo) and np.array_equal(sp.hi, sp_b.hi), f.start
        assert np.array_equal(x0, x_old) and L.same_world(sp.delta(x0), f.delta), f.start
    # end to end: no leaked field to match (no plant.inp), the constrained search refused, the first polish observed
    run = L.SubRun(st, setting, fam, rule, s, s.base, True, g, False)
    r = run.row(step)
    assert r["member"]["ok"] and r["grades"]["robust"], r["member"]
    monkeypatch.setitem(s.sfam, "stage2_upper", float("inf"))
    seen = []
    real = L._polish

    def spy(sp, x, leak_res, keys, steps=30):
        seen.append(sp.delta(x))
        return real(sp, x, leak_res, keys, steps)

    def refuse(*a, **k):
        raise RuntimeError("not run in this test")

    monkeypatch.setattr(L, "_polish", spy)
    monkeypatch.setattr(scipy.optimize, "least_squares", refuse)
    out = L.v_full(st, s, [], fam["plant_inp_mask"]["train"], {}, setting, search_rows=[r])
    assert len(out["candidates"]) == 1 and out["candidates"][0]["start_is_own_world"]
    assert seen and L.same_world(seen[0], step.delta)


def test_vfull_limits_note():
    """Work plan L6: a record whose leak step ran V_full states its limits from the families file (8 candidates, one
    per label and kind, 15 evaluations; at most 5 witnesses checked as found, ``decide``'s cap ``VFULL_WITNESSES``),
    and ``decide`` appends the line right after ``v_full`` runs."""
    import inspect

    fam = L.load_families()
    note = L.vfull_limits_note(fam["search"], 3)
    assert note.startswith("V_full: the 3 lowest-KL V_int witnesses")
    assert fam["search"]["vfull_candidates"] == 8 and fam["search"]["vfull_max_nfev"] == 15
    assert L.VFULL_WITNESSES == 5
    assert "(at most 5)" in note and "at most 8 candidates" in note and "one per hypothesis label and kind" in note
    assert "sensor hypotheses excluded" in note and "at most 15 function evaluations" in note
    assert f"within KL {fam['search']['stage2_upper']:.4g}" in note and "within KL 23.03" in note
    src = inspect.getsource(L.decide)
    j = src.index('rec["bounded_by"].append(vfull_limits_note(search.sfam, len(wit)))')
    assert src.index('key=lambda r: r["kl"])[:VFULL_WITNESSES]') < src.index("vf = v_full(") \
        < src.index('leak["V_full"] = vf') < j
