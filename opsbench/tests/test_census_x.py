"""Fast tests of research/census_x.py (run 2 census; CENSUS.md): the hand-written registry covers every driver,
condition and OperatingLog field at HEAD exactly once; no census check can read the planted-defect record; census
k outside the development block are refused before anything is drawn."""

from __future__ import annotations

import ast
import dataclasses
import importlib.util
import json
import os

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
RESEARCH = os.path.join(os.path.dirname(HERE), "research")
CENSUS = os.path.join(RESEARCH, "census_x.py")


@pytest.fixture(scope="module")
def cx():
    spec = importlib.util.spec_from_file_location("census_x", CENSUS)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture(scope="module")
def reg(cx):
    return cx.load_registry()


def _one(cx, reg, path, arch, fam):
    hits = cx.match_entries(reg, path, arch, fam)
    assert len(hits) == 1, f"{arch}/{fam} {path}: {[e['id'] for e in hits] or 'unregistered'}"
    return hits[0]


FAMILIES = {"train": ("F3",), "station": ("F1", "F3", "F4"), "filtration": ("F2", "F3")}


def test_registry_is_marked_hand_written(reg):
    assert "HAND-WRITTEN" in reg["header"]["hand_written"]
    ids = [e["id"] for e in reg["entries"]]
    assert len(ids) == len(set(ids))
    for e in reg["entries"]:
        for key in ("id", "archetypes", "paths", "role", "source", "check", "writer", "precision",
                    "differs_at_0bc65c2"):
            assert key in e, (e.get("id"), key)
        assert e["source"] in reg["header"]["sources"], e["id"]


def test_every_check_is_implemented(cx, reg):
    for e in reg["entries"]:
        assert hasattr(cx.Registry, "c_" + e["check"]), e["id"]


def test_registry_covers_every_driver_field(cx, reg):
    from opsim.filtration import FiltrationDrivers
    from opsim.station import StationDrivers
    from opsim.train import TrainDrivers

    for arch, cls in (("train", TrainDrivers), ("station", StationDrivers), ("filtration", FiltrationDrivers)):
        for fam in FAMILIES[arch]:
            for f in dataclasses.fields(cls):
                _one(cx, reg, f"drivers.{f.name}", arch, fam)
                _one(cx, reg, f"ref_drivers.{f.name}", arch, fam)


def test_registry_covers_every_condition_field(cx, reg):
    from opsim.filtration import FiltrationCondition
    from opsim.pumpunit import UnitCondition
    from opsim.station import StationCondition
    from opsim.train import TrainCondition

    unit = [f.name for f in dataclasses.fields(UnitCondition)]
    for fam in FAMILIES["train"]:
        for f in dataclasses.fields(TrainCondition):
            if f.name == "unit":
                for u in unit:
                    _one(cx, reg, f"cond.unit.{u}", "train", fam)
            else:
                _one(cx, reg, f"cond.{f.name}", "train", fam)
    for fam in FAMILIES["station"]:
        for f in dataclasses.fields(StationCondition):
            if f.name == "units":
                for u in unit:
                    _one(cx, reg, f"cond.units[0].{u}", "station", fam)
            _one(cx, reg, f"cond.{f.name}", "station", fam)
    for fam in FAMILIES["filtration"]:
        for f in dataclasses.fields(FiltrationCondition):
            if f.name == "unit":
                for u in unit:
                    _one(cx, reg, f"cond.unit.{u}", "filtration", fam)
            else:
                _one(cx, reg, f"cond.{f.name}", "filtration", fam)


def test_registry_covers_every_operating_log_field(cx, reg):
    from validation.realise import OperatingLog

    extra = {"train": ("x_cmd", "q_sp"), "station": (), "filtration": ("q_set",)}
    for arch, fams in FAMILIES.items():
        for fam in fams:
            for f in dataclasses.fields(OperatingLog):
                if f.name == "extra":
                    for k in extra[arch]:
                        _one(cx, reg, f"log.extra.{k}", arch, fam)
                else:
                    _one(cx, reg, f"log.{f.name}", arch, fam)


def test_registry_covers_plant_fields(cx, reg):
    """Every top-level plant field and every pump-set, pipe, filter and UV field (the leaf-level completeness of a
    real draw is enforced at run time: an unmatched leaf is a census error)."""
    from opsim.filtration import FiltrationPlant
    from opsim.hydraulics import Pipe, Valve
    from opsim.pump import AsBuilt, Drive, Motor, PumpModel, PumpShape
    from opsim.pumpunit import PumpUnit
    from opsim.station import PumpStation
    from opsim.train import TreatmentTrain
    from opsim.treatment import MediaFilter, UVReactor

    def fields(cls):
        return [f.name for f in dataclasses.fields(cls)]

    def unit_paths(pre):
        out = []
        for n in fields(PumpUnit):
            if n == "pump":
                for m in fields(PumpModel):
                    if m == "shape":
                        out += [f"{pre}.pump.shape.{s}" for s in fields(PumpShape)]
                    elif m == "asbuilt":
                        out += [f"{pre}.pump.asbuilt.{s}" for s in fields(AsBuilt)]
                    else:
                        out.append(f"{pre}.pump.{m}")
            elif n == "motor":
                out += [f"{pre}.motor.{m}" if m != "eff" else f"{pre}.motor.eff[0]" for m in fields(Motor)]
            elif n == "drive":
                out += [f"{pre}.drive"] + [f"{pre}.drive.{m}" if m != "eff" else f"{pre}.drive.eff[0]"
                                            for m in fields(Drive)]
            elif n in ("suction", "discharge"):
                out += [f"{pre}.{n}.{m}" for m in fields(Pipe)]
            else:
                out.append(f"{pre}.{n}")
        return out

    def filt_paths(pre):
        return [f"{pre}.{m}" if m != "media" else f"{pre}.media[0][0]" for m in fields(MediaFilter)]

    train = []
    for n in fields(TreatmentTrain):
        if n == "unit":
            train += unit_paths("plant.unit")
        elif n.startswith("pipe"):
            train += [f"plant.{n}.{m}" for m in fields(Pipe)]
        elif n == "filt":
            train += filt_paths("plant.filt")
        elif n == "uv":
            train += [f"plant.uv.{m}" for m in fields(UVReactor)]
        elif n == "valve":
            train += [f"plant.valve.{m}" for m in fields(Valve)]
        else:
            train.append(f"plant.{n}")
    station = []
    for n in fields(PumpStation):
        if n == "units":
            station += unit_paths("plant.units[1]")
        elif n in ("main1", "main2", "outlet"):
            station += [f"plant.{n}.{m}" for m in fields(Pipe)]
        elif n == "valve":
            station += [f"plant.valve.{m}" for m in fields(Valve)]
        elif n == "duty":
            station += ["plant.duty[0]"]
        else:
            station.append(f"plant.{n}")
    filtration = []
    for n in fields(FiltrationPlant):
        if n == "filters":
            filtration += filt_paths("plant.filters[2]")
        elif n in ("feed1", "feed2", "outlet"):
            filtration += [f"plant.{n}.{m}" for m in fields(Pipe)]
        else:
            filtration.append(f"plant.{n}")
    for arch, paths in (("train", train), ("station", station), ("filtration", filtration)):
        for fam in FAMILIES[arch]:
            for p in paths:
                _one(cx, reg, p, arch, fam)


def test_registry_covers_sensor_fields(cx, reg):
    from opsim.sensors import SensorFault, SensorRealisation, SensorSpec

    for arch, fams in FAMILIES.items():
        for fam in fams:
            for f in dataclasses.fields(SensorSpec):
                p = f"sensors[PT-101].{f.name}" + ("[0]" if f.name == "span" else "")
                _one(cx, reg, p, arch, fam)
            for f in dataclasses.fields(SensorRealisation):
                if f.name == "spec":
                    continue
                _one(cx, reg, f"sensor_reals[PT-101].{f.name}", arch, fam)
            for f in dataclasses.fields(SensorFault):
                _one(cx, reg, f"sensor_reals[PT-101].fault.{f.name}", arch, fam)


# ----------------------------------------------------------------------------- the record is never read

# functions that may name the planted-defect record or the hooks module: removing the record, the writers' own
# view (the generator under test re-rendering as it writes), and the controls (planting HEAD mutants; scoring,
# which runs after the census and reads mutation.json)
ALLOWED = {"strip_record", "_writer_view", "controls_head_mutants", "score_mutant", "_mutant_tool"}


def _enclosing(tree):
    out = {}

    def visit(node, fn):
        for ch in ast.iter_child_nodes(node):
            name = ch.name if isinstance(ch, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) else fn
            out[id(ch)] = name
            visit(ch, name if isinstance(ch, (ast.FunctionDef, ast.AsyncFunctionDef)) else fn)

    visit(tree, None)
    return out


def test_the_planted_defect_record_is_never_read():
    src = open(CENSUS, encoding="utf-8").read()
    tree = ast.parse(src)
    where = _enclosing(tree)
    docstrings = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.FunctionDef, ast.ClassDef)) and ast.get_docstring(node) is not None:
            docstrings.add(id(node.body[0].value))
    bad = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, str) and "mutation" in node.value.lower():
            if id(node) in docstrings:
                continue
            fn = where.get(id(node))
            if fn in ALLOWED:
                continue
            if fn is None and _is_record_key_assignment(tree, node):
                continue
            bad.append((node.lineno, fn, node.value[:60]))
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            mod = getattr(node, "module", None) or ""
            names = [a.name for a in node.names]
            if "mutation" in mod or any("mutation" in n for n in names):
                if where.get(id(node)) not in ALLOWED:
                    bad.append((node.lineno, where.get(id(node)), f"import {mod} {names}"))
        if isinstance(node, ast.Name) and node.id == "RECORD_KEY" and isinstance(node.ctx, ast.Load):
            if where.get(id(node)) != "strip_record":
                bad.append((node.lineno, where.get(id(node)), "RECORD_KEY read"))
    assert not bad, bad


def _is_record_key_assignment(tree, const):
    for node in tree.body:
        if isinstance(node, ast.Assign) and node.value is const:
            return [t.id for t in node.targets if isinstance(t, ast.Name)] == ["RECORD_KEY"]
    return False


def test_checks_receive_the_task_without_the_record(cx):
    @dataclasses.dataclass
    class T:
        info: dict
        plant: object = None

    t = T(info={"mutation": {"ops": [{"op": "M1"}]}, "catalogue": 1})
    s = cx.strip_record(t)
    assert "mutation" not in s.info and s.info["catalogue"] == 1
    assert "mutation" in t.info  # the generator's own task is untouched (its writers still read it)


def test_gut_hands_checks_the_stripped_state(cx):
    src = open(CENSUS, encoding="utf-8").read()
    assert "self.state = strip_record(task)" in src
    # every check entry point takes the GUT (state, files, render), never the raw task
    for fn in ("def check_plant_inp(gut, docs)", "def check_gold_rules(gut, docs)", "def check_d2(gut, docs)",
               "def check_f4_flip(gut, docs", "def check_leak(gut, seed)", "def check_draw(gut, reg"):
        assert fn in src, fn


# ------------------------------------------------------------------------------------------- seed blocks


@pytest.mark.parametrize("k", [0, 50, 9999, 10000, 10054, 10999, 12000, 20000])
def test_k_outside_the_development_block_is_refused(cx, k):
    with pytest.raises(SystemExit):
        cx.check_ks([k])


def test_k_inside_the_development_block_is_accepted(cx):
    assert cx.check_ks([11000, 11500, 11999]) == [11000, 11500, 11999]


@pytest.mark.parametrize("cmd", ["draw", "run"])
def test_cli_refuses_before_importing(cx, cmd, tmp_path):
    # a bogus code root: the refusal must come before any import or draw
    with pytest.raises(SystemExit) as ex:
        cx.main([cmd, "--version-src", str(tmp_path / "nowhere"), "--out", "D:/worldparts-data/census/x",
                 "--k", "10000-10002"])
    assert "development block" in str(ex.value)


def test_cli_refuses_scratch_outside_census(cx, tmp_path):
    with pytest.raises(SystemExit) as ex:
        cx.main(["run", "--version-src", str(tmp_path), "--out", "C:/Users/raimo/census-out", "--k", "11000"])
    assert "under" in str(ex.value)


# ------------------------------------------------------------------------------------------- helpers


def test_print_tolerance(cx):
    assert cx.num_tol("12.35") == (12.35, pytest.approx(0.005))
    assert cx.num_tol("1200") == (1200.0, 0.5)
    assert cx.num_tol("0.7") == (0.7, pytest.approx(0.05))
    v, t = cx.num_tol("1.5e-05")
    assert v == 1.5e-05 and t == pytest.approx(5e-7)
    # inclusive at half a unit (a station mid-level x.xx5 printed .2f)
    assert cx.within(1.855, "1.85")[0] and cx.within(1.845, "1.85")[0]
    assert not cx.within(1.8551, "1.85")[0]


def test_glob_patterns(cx):
    import re

    r = re.compile(cx._glob_to_regex("{plant.unit|plant.units[*]}.pump.shape.*") + r"\Z")
    assert r.match("plant.unit.pump.shape.theta0")
    assert r.match("plant.units[2].pump.shape.xi")
    assert not r.match("plant.unit.pump.shape")
    assert not r.match("plant.unit.pump.shape.theta0.x")


def test_registry_json_is_valid():
    reg = json.load(open(os.path.join(RESEARCH, "census_registry.json"), encoding="utf-8"))
    assert reg["entries"]


# ------------------------------------------------------------------------- review fixes (run 2, second pass)


def test_registry_covers_gate_info_and_historian_fields(cx, reg):
    """The documented-plant inputs the gate reads from task.info (catalogue, certificate points), the historian
    settings (task.hist) and the sensor realisation's record window each match exactly one entry."""
    from opsim.historian import HistorianConfig
    from opsim.pump import Catalogue

    for arch, fams in FAMILIES.items():
        for fam in fams:
            for f in dataclasses.fields(HistorianConfig):
                v = getattr(HistorianConfig(), f.name)
                _one(cx, reg, f"task.hist.{f.name}" + ("[0]" if isinstance(v, tuple) else ""), arch, fam)
            _one(cx, reg, "sensor_reals[PT-101].extra", arch, fam)
            if arch == "filtration":
                continue
            for f in dataclasses.fields(Catalogue):
                tup = f.name in ("q", "h", "eta", "npsh3", "p_kw")
                _one(cx, reg, f"task.info.catalogue.{f.name}" + ("[0]" if tup else ""), arch, fam)
            for k in ("q", "h", "eta", "rho"):
                _one(cx, reg, f"task.info.certificate_points[P1].{k}", arch, fam)
    e = _one(cx, reg, "ref_drivers.z_out", "filtration", "F2")
    assert e["check"] == "ref_clearwell"  # compared with plant.inp's CW head, not declared unconditionally


def _leak_stub(cx, monkeypatch):
    @dataclasses.dataclass
    class Drv:
        z_src: float = 1.0
        z_cw: float = 2.0
        t_c: float = 15.0

    class St:
        archetype, generator = "train", "G-ind"
        drivers, cond = Drv(), None
        sim = None

    class Gut:
        state = St()

        def render(self, **kw):
            return {}

    def boom(*a, **k):
        raise RuntimeError("forced")

    monkeypatch.setattr(cx, "perturbed_plant", lambda st, rng: (None, []))
    monkeypatch.setattr(cx, "perturbed_cond", lambda c: c)
    monkeypatch.setattr(cx, "simulate_state", boom)
    return Gut()


def test_a_failed_leak_resimulation_is_a_census_error(cx, monkeypatch):
    out, rep = cx.check_leak(_leak_stub(cx, monkeypatch), 1)
    errs = [f for f in out if f["cls"] == "error" and f["kind"] == "resimulation_failed"]
    assert {f["input"] for f in errs} == {"hidden inputs", "logged drivers"}
    assert cx.summarise(out)["errors"]


def test_check_refuses_draw_outside_census_scratch(cx, tmp_path):
    with pytest.raises(SystemExit) as ex:
        cx.main(["check", "--version-src", str(tmp_path), "--draw", "C:/Users/raimo/world-model/worldparts-opsbench/"
                 "work/x", "--cell", "F3/G-ind", "--k", "11000"])
    assert "under" in str(ex.value)
    with pytest.raises(SystemExit) as ex:
        cx.main(["check", "--version-src", str(tmp_path), "--draw", "D:/worldparts-data/census/x"])
    assert "--k" in str(ex.value)


# ------------------------------------------------------------- logged command tags: live rows and frozen runs
# CENSUS.md 1.2. An exact-kind command tag (SC drive frequency, FC valve travel command) is compared with the gate's
# interval value on the intervals where the unit runs throughout, at the tag's documented tolerance (half a unit of
# its printed decimals plus the historian's exception deadband, 0.1 % of span). Rows are classed with the reference
# cleaning's frozen-run rule (a value equal to its predecessor among the kept rows): a frozen run whose truth moves
# beyond the tolerance is X (frozen_tag_truth_moves); a live row beyond it is X (value_mismatch).

TOL_SC = 0.005 + 0.06  # SC-5k0 / SC-101: 2 decimals, span 0-60 Hz


def _ramp(n=300, rate=0.1, f0=40.0):
    """A command that changes by more than the tolerance per interval: every exported row is live."""
    import numpy as np

    gate = f0 + rate * np.arange(n)
    return gate, np.round(gate, 2)


def test_frozen_runs_follow_the_reference_cleaning(cx):
    import numpy as np

    v = np.array([1.0, 1.0, 2.0, 3.0, 3.0, 3.0, 4.0, 5.0, 5.0])
    assert cx.frozen_runs(v) == [(0, 1), (3, 5), (7, 8)]
    # the rows the reference cleaning drops as frozen (validation/clean.py: equal to the previous kept row) are the
    # runs' later rows; a run's first row is the value they repeat
    rep = np.concatenate([[False], v[1:] == v[:-1]])
    later = sorted(j for a, b in cx.frozen_runs(v) for j in range(a + 1, b + 1))
    assert later == np.flatnonzero(rep).tolist()
    assert cx.frozen_runs(np.array([1.0, 2.0, 3.0])) == []
    assert cx.frozen_runs(np.array([])) == []


def test_tag_rule_live_record_agrees(cx):
    import numpy as np

    gate, vals = _ramp()
    r = cx.tag_agreement(np.arange(gate.size), vals, gate, np.ones(gate.size, bool), TOL_SC)
    assert r["ok"] and r["live"]["n"] == gate.size and r["live"]["n_out"] == 0 and not r["moving"]


@pytest.mark.parametrize("frac", [0.1, 0.4, 0.6])
def test_partial_record_offset_is_x(cx, frac):
    """A 2 Hz offset on part of the record: the loosened rule of e98f4de passed it on under half of the intervals
    (frac 0.1, 0.4); every live row beyond the tolerance now counts."""
    import numpy as np

    gate, vals = _ramp()
    n_off = int(round(frac * gate.size))
    vals = vals.copy()
    vals[50: 50 + n_off] += 2.0
    r = cx.tag_agreement(np.arange(gate.size), vals, gate, np.ones(gate.size, bool), TOL_SC)
    assert not r["ok"] and r["live"]["n_out"] == n_off and not r["moving"]


def test_frozen_run_with_moving_truth_is_x(cx):
    """The historian's artefact (opsim/historian.py step 6: the last value repeated, quality Good) during a ramp."""
    import numpy as np

    gate, vals = _ramp()
    vals = vals.copy()
    vals[100:160] = vals[99]
    r = cx.tag_agreement(np.arange(gate.size), vals, gate, np.ones(gate.size, bool), TOL_SC)
    assert not r["ok"] and r["live"]["n_out"] == 0
    (run,) = r["moving"]
    assert (run["i0"], run["i1"], run["rows"]) == (99, 159, 61)
    assert run["value"] == vals[99] and run["max_dev"] == pytest.approx(6.0, abs=0.01)


def test_frozen_run_within_tolerance_is_not_x(cx):
    """A held command (every repeated row equals its truth) and a frozen run during which the truth moves by less
    than the tolerance carry nothing the agent lacks."""
    import numpy as np

    gate = np.concatenate([np.full(100, 47.0), 47.0 + 0.0005 * np.arange(100), np.full(100, 47.05)])
    vals = np.round(gate, 2)
    vals[120:180] = vals[119]  # the truth moves 0.03 Hz during the run
    r = cx.tag_agreement(np.arange(gate.size), vals, gate, np.ones(gate.size, bool), TOL_SC)
    assert r["ok"] and not r["moving"] and r["runs"]["n"] >= 2


def test_a_ramping_commands_lag_is_not_x(cx):
    """The e98f4de case: a ramping drive command stored through the historian's own exception deadband (0.06 Hz on a
    0-60 Hz span) lags the command; 1-minute averages of the stored signal printed at 2 decimals stay within print
    plus deadband of the command's interval mean, so neither its live rows nor its deadband holds are X."""
    import numpy as np

    from opsim.historian import exception_deadband

    t = np.arange(360 * 60, dtype=float)
    for rate_per_min in (0.01, 0.03, -0.02):
        cmd = 46.0 + rate_per_min * t / 60.0 + 0.3 * np.sin(t / 1800.0)
        held, _ = exception_deadband(cmd, 0.06)
        vals = np.round(held.reshape(360, 60).mean(axis=1), 2)
        gate = cmd.reshape(360, 60).mean(axis=1)
        r = cx.tag_agreement(np.arange(360), vals, gate, np.ones(360, bool), TOL_SC)
        assert r["ok"], (rate_per_min, r["live"], r["moving"][:2])
        assert r["runs"]["n"] > 0 or rate_per_min != 0.01  # a slow ramp is held by the deadband


def test_intervals_not_running_throughout_are_not_compared(cx):
    import numpy as np

    gate, vals = _ramp()
    vals = vals.copy()
    running = np.ones(gate.size, bool)
    vals[10:20] = 0.5 * vals[10:20]  # a start or stop inside the interval: the tag averages zeros in
    running[10:20] = False
    r = cx.tag_agreement(np.arange(gate.size), vals, gate, running, TOL_SC)
    assert r["ok"] and r["live"]["n"] == gate.size - 10
    # a frozen run is judged on its running rows only
    vals[200:240] = vals[199]
    running[200:240] = False
    assert cx.tag_agreement(np.arange(gate.size), vals, gate, running, TOL_SC)["ok"]


# ---- the rule on census draws (fresh draws at this worktree's code, whose generators, opsim and validation equal
# 6613304's, so they reproduce run 2's saved historian exports byte for byte; development k, census stream)


@pytest.fixture(scope="module")
def f4_epa(cx, tmp_path_factory):
    from generators.bundle import write_bundle
    from generators.cells import PUBLIC_SEED

    out = {}
    for k, att in ((11001, 1), (11002, 0), (11004, 0)):  # run 2's first clean attempts (CENSUS.md 2.2)
        slot = cx.template_slot(("F4", "G-epa"), k)
        task, _, why = cx.first_clean(slot, PUBLIC_SEED, "census", attempt=att)
        assert task is not None, why
        d = tmp_path_factory.mktemp(f"k{k}")
        write_bundle(task, slot, slot.set, str(d / "r1"), 1)
        out[k] = cx.GUT(task, slot, "census", str(d / "r1"))
    return out


def _tag_flags(cx, reg, gut, inp="log.f[P1]"):
    R = cx.Registry(gut, reg)
    R.run()
    errors = [f for f in R.out if f["cls"] == "error"]
    assert not errors, errors
    return [f for f in R.out if f["input"] == inp and f["cls"] == "X"]


def test_tag_tolerance_comes_from_the_documents(cx, reg, f4_epa):
    R = cx.Registry(f4_epa[11002], reg)
    tol, src = R._tag_tol("SC-510")
    assert tol == pytest.approx(TOL_SC, abs=1e-8)
    assert "instruments.csv" in src and "plant.md" in src


def test_k11004_frozen_run_is_x(cx, reg, f4_epa):
    """RUN2-CENSUS: SC-510 frozen at 46.85 Hz (marked Good) for 248 rows while the truth rises to 50 Hz."""
    (f,) = _tag_flags(cx, reg, f4_epa[11004])
    assert f["kind"] == cx.FROZEN_KIND and f["source"].startswith("historian SC-510")
    (run,) = f["detail"]["moving"]
    assert run["rows"] == 248 and run["value"] == 46.85
    assert run["gate_max"] == pytest.approx(50.0, abs=1e-3) and run["max_dev"] == pytest.approx(3.15, abs=0.01)
    assert f["detail"]["live"]["n_out"] == 0


def test_k11001_is_x_by_its_frozen_runs_not_by_lag(cx, reg, f4_epa):
    """The draw behind e98f4de. Its live rows agree at print plus deadband (the ramp's lag is not X); two frozen runs
    hold SC-510 while the truth moves by up to 2 Hz, which the 50 % rule hid (50.1 % of rows within)."""
    (f,) = _tag_flags(cx, reg, f4_epa[11001])
    assert f["kind"] == cx.FROZEN_KIND
    assert f["detail"]["live"]["n_out"] == 0 and f["detail"]["live"]["n"] > 80
    runs = {r["rows"]: r for r in f["detail"]["moving"]}
    assert set(runs) == {75, 153}
    assert runs[153]["value"] == 49.96 and runs[153]["gate_min"] == pytest.approx(47.94, abs=0.01)
    assert runs[153]["max_dev"] == pytest.approx(2.02, abs=0.01)


# ---- the planted control (harness side: research/ only; no generator, simulator or gate file is touched)


def test_planted_tag_controls_on_a_clean_draw(cx, reg, f4_epa):
    import numpy as np

    gut = f4_epa[11002]
    assert _tag_flags(cx, reg, gut) == []  # the clean draw: no frozen run moves beyond the tolerance
    R = cx.Registry(gut, reg)
    idx, vals = R._tag_rows("SC-510")
    gate = np.asarray(R._oplog_expected()[0].f[0], float)
    running = R._running_throughout(0)
    tol, _ = R._tag_tol("SC-510")
    n, n_steady = cx.TAG_PLANT_ROWS, cx.TAG_PLANT_ROWS_STEADY
    pos = cx.pick_plant(idx, vals, gate, running, tol, n, moving=True)
    neg = cx.pick_plant(idx, vals, gate, running, tol, n_steady, moving=False)
    assert pos is not None and neg is not None
    # positive: a frozen run over a stretch where the truth moves
    (f,) = _tag_flags(cx, reg, cx.planted_gut(gut, cx.plant_tag(gut.files, gut.state, "SC-510", pos, n, "freeze")))
    assert f["kind"] == cx.FROZEN_KIND
    assert any(r["i0"] < pos <= r["i1"] for r in f["detail"]["moving"])
    # negative: a frozen run where the truth stays within the tolerance of the frozen value
    planted = cx.plant_tag(gut.files, gut.state, "SC-510", neg, n_steady, "freeze")
    assert planted != gut.files
    assert _tag_flags(cx, reg, cx.planted_gut(gut, planted)) == []
    # positive: a partial-record offset of 2 Hz on 40 % of the record (the old rule passed it)
    k = int(0.4 * gate.size)
    fs = _tag_flags(cx, reg, cx.planted_gut(gut, cx.plant_tag(gut.files, gut.state, "SC-510", 100, k, "offset",
                                                              delta=2.0)))
    assert "value_mismatch" in {f["kind"] for f in fs}


def test_plant_hook_changes_only_the_planted_rows(cx, f4_epa):
    import io

    import pandas as pd

    gut = f4_epa[11002]
    assert cx.plant_tag(gut.files, gut.state, "SC-510", 100, 0, "freeze") == gut.files
    out = cx.plant_tag(gut.files, gut.state, "SC-510", 100, 30, "offset", delta=1.0)
    assert {k for k in out if out[k] != gut.files[k]} == {"data/historian.csv"}
    a = pd.read_csv(io.BytesIO(gut.files["data/historian.csv"]))
    b = pd.read_csv(io.BytesIO(out["data/historian.csv"]))
    diff = a["value"] != b["value"]
    assert set(a.loc[diff, "tag"]) == {"SC-510"} and 25 <= int(diff.sum()) <= 30  # dropouts leave gaps
    assert (b.loc[diff, "value"] - a.loc[diff, "value"]).round(6).eq(1.0).all()
    assert (a[["timestamp", "tag", "quality"]] == b[["timestamp", "tag", "quality"]]).all().all()


def test_recheck_reads_slots_from_saved_folders(cx, tmp_path):
    s, name = cx.slot_of_dir("D:/worldparts-data/census/timing-final/6613304/F4_G-epa/k11001/a001")
    assert (name, s.family, s.generator, s.cell_slot, s.set) == ("census", "F4", "G-epa", 11001, "census")
    s, name = cx.slot_of_dir("D:/worldparts-data/census/controls-final/6613304/mutants/M3_F3_G-ind_k11006/F3_G-ind/"
                             "k11006/a000/clean")
    assert (name, s.family, s.generator, s.cell_slot) == ("census", "F3", "G-ind", 11006)
    s, name = cx.slot_of_dir("D:/worldparts-data/census/controls-final/6613304/dev/ops-f4-001/a001")
    assert name == "dev" and s.task_id == "ops-f4-001"
    with pytest.raises(SystemExit):
        cx.slot_of_dir("D:/worldparts-data/census/x/F4_G-epa/k10001/a000")  # outside the development block
    with pytest.raises(SystemExit) as ex:
        cx.main(["recheck", "--version-src", str(tmp_path), "--draws", str(tmp_path), "--out", "C:/x.jsonl"])
    assert "under" in str(ex.value)


def test_plant_hook_leaves_the_content_hash(cx, f4_epa):
    """The hook is harness code under research/: the benchmark's content hash (validation.seqval) covers none of it,
    and planting writes nothing, so the hash and the labeller's source pins stay as they are."""
    import inspect

    from validation.seqval import code_hash_full, content_files

    before = code_hash_full()
    gut = f4_epa[11002]
    cx.planted_gut(gut, cx.plant_tag(gut.files, gut.state, "SC-510", 100, 60, "freeze"))
    assert code_hash_full() == before
    assert not [p for p, _ in content_files() if p.startswith("research/")]
    for fn in (cx.plant_tag, cx.planted_gut, cx.pick_plant, cx.tag_agreement, cx.frozen_runs):
        assert os.path.normcase(inspect.getsourcefile(fn)) == os.path.normcase(CENSUS)


def _rec(findings):
    return dict(findings=findings, summary=dict(X_inputs=sorted({f"{f['channel']}:{f['kind']}:{f['input']}"
                                                                 for f in findings if f["cls"] == "X"}),
                                                declared=[], errors=[]))


def _f(channel, inp, kind, cls="X", detail=None):
    return dict(channel=channel, input=inp, kind=kind, cls=cls, detail=detail)


def test_valve_flow_control_needs_valve_specific_evidence(cx):
    # the flags the D1 draw (fixed control) carries at 0bc65c2: plant.inp heads and the exact-logged-value leak
    d1_like = [_f("input_boundary", "log.x_valve", "no_source"), _f("input_boundary", "log.extra.x_cmd", "no_source"),
               _f("plant_inp", "plant.inp SRC head", "not_documented_reference"),
               _f("leak", "plant.inp", "exact_logged_value_in_document", detail=dict(first=["- S1\t-46.2\t0"]))]
    assert not cx.score_dev(_rec(d1_like), "ops-f3-002", 3, "0bc65c2", "", 0)["pass"]
    full = d1_like + [_f("plant_inp", "plant.inp V1 setting (valve position)", "not_documented_reference"),
                      _f("leak", "plant.inp", "hidden_input_changes_document",
                         detail=dict(first=["- V1\tVIN\tVOUT\t300\tTCV\t153.4\t0",
                                            "+ V1\tVIN\tVOUT\t300\tTCV\t148.5\t0"]))]
    assert cx.score_dev(_rec(full), "ops-f3-002", 3, "0bc65c2", "", 0)["pass"]


def test_head_negative_control_is_scored_against_the_plans_classes(cx):
    plan_only = [_f("f4_flip", "F4 golds", "f4_flip_1d", cls="declared"), _f("leak", "x", "quantised_span", "declared")]
    r = cx.score_dev(_rec(plan_only), "ops-f4-001", 1, "6613304", "", 0)
    assert r["verdict"] == "pass" and r["pass"]
    standing = plan_only + [_f("gold_rule", "x", "grading_convention_unstated", cls="declared")]
    r = cx.score_dev(_rec(standing), "ops-f4-001", 1, "6613304", "", 0)
    assert r["verdict"] == "pass_modulo_standing" and not r["pass"]
    assert r["standing"] == ["gold_rule:grading_convention_unstated"]
    r = cx.score_dev(_rec(standing + [_f("input_boundary", "drivers.f", "value_mismatch")]), "ops-f4-001", 1,
                     "6613304", "", 0)
    assert r["verdict"] == "fail"


def test_m8_scoring_has_no_substring_fallback(cx, tmp_path):
    (tmp_path / "mut").mkdir()
    rec = {"record": {"ops": [{"op": "M8", "path": "plant.unit.motor.eff[2]", "documented_value": 0.95,
                               "simulated_value": 0.9}]}}
    (tmp_path / "mut" / "mutation.json").write_text(json.dumps(rec), encoding="utf-8")
    clean = _rec([])
    mut = _rec([_f("input_boundary", "plant.unit.drive.eff[2]", "value_mismatch")])
    r = cx.score_mutant("M8:0.05", "F3/G-ind", 11000, str(tmp_path), dict(clean=clean, mut=mut), 0)
    assert not r["pass"] and r["verdict"] == "fail"
    mut = _rec([_f("input_boundary", "plant.unit.motor.eff[2]", "value_mismatch")])
    r = cx.score_mutant("M8:0.05", "F3/G-ind", 11000, str(tmp_path), dict(clean=clean, mut=mut), 0)
    assert r["pass"] and r["verdict"] == "pass"
