"""Mutation hooks (generators.mutation; MUTATIONS.md section 7.1): the new streams leave the old ones unchanged, a
draw without a mutation is master's draw byte for byte, every operator at its neutral setting is the draw without
it, and an active operator changes what it should and nothing an agent reads names it."""

import copy
import hashlib
import importlib.util
import io
import json
import os
import pickle
import re
import subprocess

import numpy as np
import pandas as pd
import pytest

from generators.bundle import fnum, write_bundle
from generators.cells import CELLS, PUBLIC_SEED, STREAM, realisation_seed, seed_sequence
from generators.devset import datasheet_answers, ticket_options
from generators.draws import accept_slot, draw_task
from generators.mutation import (
    OPS,
    Mutation,
    MutationInfeasible,
    census_slot,
    documented_view,
    entry,
    filter_data,
    normalise,
    parse_op,
    record,
)
from generators.mutation import simulate as resimulate

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GOLDEN = os.path.join(ROOT, "tests", "data", "mutation_golden.json")

# fixed census draws (chosen once; attempt 0 of each is a draw, not a redraw)
TRAIN_DOL = (("F3", "G-ind"), 2)  # single fault, fixed control, direct on line, logs ZT-001
TRAIN_VF = (("F3", "G-ind"), 6)  # no fault, valve flow control, direct on line, logs FC-001
F2 = (("F2", "G-ind"), 0)
F4_CERT = (("F4", "G-ind"), 2)  # leak_wear with a works-test certificate
STATION = (("F3", "G-ind"), 0)  # single outside fault, two pumps
M5_LEAK = Mutation("M5", 0.1, {"fault": "leak", "target": 8.287, "bounds": (0.0, 20.0), "side": "centre"})


def _compare_tool():
    spec = importlib.util.spec_from_file_location("mutation_compare", os.path.join(ROOT, "research",
                                                                                   "mutation_compare.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


_TASKS = {}


def draw(case, mutation=None):
    key = (case, repr(mutation))
    if key not in _TASKS:
        (cell, k) = case
        _TASKS[key] = draw_task(census_slot(cell, k), PUBLIC_SEED, "census", 0, mutation=mutation)
    return _TASKS[key]


def write(task, slot, d):
    """task.pkl, draw.json, datasheet.json and r1/ of a draw (as research/mutation_compare.py writes them)."""
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, "task.pkl"), "wb") as fh:
        pickle.dump(task, fh, protocol=pickle.HIGHEST_PROTOCOL)
    faults = [dict(name=f.name, target=f.target, magnitude=f.magnitude, mode=f.mode, sign=f.sign, t_start=f.t_start,
                   beta=f.beta) for f in task.faults]
    with open(os.path.join(d, "draw.json"), "w", encoding="utf-8", newline="\n") as fh:
        json.dump({"status": "ok", "faults": faults}, fh, indent=1, default=float)
    with open(os.path.join(d, "datasheet.json"), "w", encoding="utf-8", newline="\n") as fh:
        json.dump(datasheet_answers(task), fh, indent=1, sort_keys=True, default=float)
    write_bundle(task, slot, slot.set, os.path.join(d, "r1"), 1,
                 options=ticket_options(task) if task.family == "F3" else None)
    out = {}
    for root, _, names in os.walk(d):
        for n in names:
            p = os.path.join(root, n)
            with open(p, "rb") as fh:
                out[os.path.relpath(p, d).replace(os.sep, "/")] = fh.read()
    return out


_BUNDLES = {}


def bundle(case, mutation, tmp_root):
    key = (case, repr(mutation))
    if key not in _BUNDLES:
        task = draw(case, mutation)
        d = os.path.join(tmp_root, hashlib.sha1(repr(key).encode()).hexdigest()[:12])
        _BUNDLES[key] = write(task, census_slot(*case), d)
    return _BUNDLES[key]


@pytest.fixture(scope="module")
def tmp_root(tmp_path_factory):
    return str(tmp_path_factory.mktemp("mutation"))


# -------------------------------------------------------------------------------------------------- streams


def test_streams_keep_their_indices_and_draws():
    assert STREAM["dev"] == 0 and STREAM["test"] == 1 and STREAM["accept"] == 2
    assert STREAM["census"] == 3 and STREAM["mutation"] == 4
    assert len(set(STREAM.values())) == len(STREAM)
    # captured from master 9ee0110 (venv-master); the test stream is not evaluated
    assert seed_sequence(PUBLIC_SEED, "dev", ("F3", "G-ind"), 2, 3).generate_state(4).tolist() == [
        3136887543, 959179899, 692557508, 567882855]
    assert seed_sequence(PUBLIC_SEED, "accept", ("F1", "G-epa"), 17, 0).generate_state(4).tolist() == [
        3419862242, 4093639519, 706879607, 3336800781]
    assert realisation_seed(PUBLIC_SEED, "dev", ("F4", "G-epa"), 0, 1) == 1437259627775342292
    assert realisation_seed(PUBLIC_SEED, "accept", ("F2", "G-ind"), 5, 2) == 4091395657854083415


def test_census_slot_is_the_tool_template_and_never_the_slot_table(monkeypatch):
    tool = _compare_tool()
    import generators.cells as C

    def boom(*a, **k):
        raise AssertionError("census_slot must not build a slot table")

    monkeypatch.setattr(C, "slot_table", boom)
    for cell in CELLS:
        if cell == ("F2", "G-epa"):
            continue
        for k in range(51):
            s = census_slot(cell, k)
            assert s == tool.template_slot(cell, k)
            assert s.set == "census" and s.task_id == f"ops-{cell[0].lower()}-c{k:04d}" and s.cell_slot == k


def test_mutated_draws_use_the_census_stream_only():
    s = census_slot(*TRAIN_DOL)
    for stream in ("dev", "test", "accept", "mutation"):
        with pytest.raises(ValueError):
            draw_task(s, PUBLIC_SEED, stream, 0, mutation=Mutation("M3"))


def test_parse_op_and_normalise():
    assert parse_op("M1:2:ref=documented") == Mutation("M1", 2.0, {"ref": "documented"})
    assert parse_op("M2:1:tags=FC-001,ZT-001").opt("tags") == ("FC-001", "ZT-001")
    assert parse_op("M3") == Mutation("M3", 1.0)
    assert normalise(None) == () and normalise([Mutation("M1", 0.0), Mutation("M3", 0)]) == ()
    assert normalise([Mutation("M8", 0.1), Mutation("M1", 1)])[0].op == "M1"
    with pytest.raises(ValueError):
        normalise([Mutation("M3"), Mutation("M3")])
    with pytest.raises(ValueError):
        Mutation("M4", 0.5)
    assert Mutation("M5", 0.0).neutral and not Mutation("M5", 0.0, {"target": 3.0}).neutral


# ---------------------------------------------------------------------------------------- off is master


def _golden():
    with open(GOLDEN, encoding="utf-8") as fh:
        return json.load(fh)


def test_hook_off_is_master_byte_for_byte(tmp_path):
    from validation.seqval import library_versions

    g = _golden()
    # a library change fails (never skips) this guard: recapture the golden hashes from master with the new versions
    # (research/mutation_compare.py draw --sample golden, MUTATIONS.md 7.1)
    assert g["library_versions"] == library_versions(), (
        f"golden hashes were taken with {g['library_versions']}, not {library_versions()}: recapture them from master")
    tool = _compare_tool()
    for spec, want in g["draws"].items():
        parts = spec.split(":")
        stream = parts[0]
        if stream == "dev":
            from generators.cells import slot_table

            slot = next(s for s in slot_table("dev", PUBLIC_SEED) if s.task_id == parts[1])
            attempt = int(parts[2])
        else:
            cell, k, attempt = tuple(parts[1].split("/")), int(parts[2]), int(parts[3])
            slot = accept_slot(cell, k) if stream == "accept" else tool.template_slot(cell, k)
        task = draw_task(slot, PUBLIC_SEED, stream, attempt)
        assert "mutation" not in task.info
        got = write(task, slot, str(tmp_path / spec.replace(":", "_").replace("/", "_")))
        got = {rel: hashlib.sha256(b).hexdigest() for rel, b in got.items()}
        want = {rel: h for rel, h in want.items() if rel != "SHA256SUMS"}
        assert got == want, spec


# ------------------------------------------------------------------------------------- neutral is off

NEUTRAL_CASES = [(TRAIN_DOL, op) for op in ("M1", "M1b", "M2", "M3", "M4")] + [
    (TRAIN_VF, "M1"), (TRAIN_VF, "M2"), (F2, "M3"), (F4_CERT, "M5"), (F4_CERT, "M7"), (STATION, "M8")]


@pytest.mark.parametrize("case,op", NEUTRAL_CASES, ids=lambda x: str(x))
def test_neutral_setting_is_the_draw_without_it(case, op, tmp_root):
    m = Mutation(op, 0.0)
    assert m.neutral
    task = draw(case, (m,))
    assert "mutation" not in task.info
    hp = pickle.HIGHEST_PROTOCOL
    assert pickle.dumps(task, protocol=hp) == pickle.dumps(draw(case), protocol=hp)
    assert bundle(case, (m,), tmp_root) == bundle(case, None, tmp_root)


def test_every_neutral_operator_together_is_off_on_any_stream():
    neutral = tuple(Mutation(op, 0.0) for op in OPS)
    s = census_slot(*TRAIN_VF)
    for stream in ("census", "dev"):
        a = draw_task(s, PUBLIC_SEED, stream, 0, mutation=neutral)
        b = draw_task(s, PUBLIC_SEED, stream, 0)
        assert pickle.dumps(a) == pickle.dumps(b)


def test_without_a_record_the_views_are_the_task_itself():
    task = draw(TRAIN_VF)
    assert documented_view(task) is task and documented_view(task, drop_channels=False) is task
    df = pd.DataFrame({"timestamp": ["a"], "tag": ["FC-001"], "value": [1.0], "quality": ["good"]})
    assert filter_data(task, df) is df
    assert record(task) is None and entry(task, "M2") is None


def test_operator_not_applicable_leaves_no_record():
    for case, m in [((("F3", "G-ind"), 10), Mutation("M1", 1.0)), (F2, Mutation("M4")), (STATION, Mutation("M3")),
                    (F2, Mutation("M7")), (TRAIN_DOL, Mutation("M2", 1.0))]:  # TRAIN_DOL: fixed control
        task = draw(case, (m,))
        assert "mutation" not in task.info, (case, m)
        assert pickle.dumps(task) == pickle.dumps(draw(case))


# --------------------------------------------------------------------------- active operators, invisible

ACTIVE = [
    (TRAIN_DOL, Mutation("M1", 1.0)), (TRAIN_VF, Mutation("M1", 1.0)),
    (TRAIN_VF, Mutation("M1", 1.0, {"ref": "documented"})), (TRAIN_DOL, Mutation("M1b", 1.0)),
    (TRAIN_VF, Mutation("M2", 1.0)), (TRAIN_VF, Mutation("M2", 0.3)), (TRAIN_DOL, Mutation("M3")),
    (F2, Mutation("M3")), (TRAIN_DOL, Mutation("M4")), (F4_CERT, M5_LEAK), (F4_CERT, Mutation("M7")),
    (STATION, Mutation("M8", 0.05)), (F2, Mutation("M8", 0.05)),
]
WRITER_ONLY = {"M2", "M3", "M4", "M7"}
EXPECTED_FILES = {"M2": {"data/historian.csv", "plant.md", "tables/instruments.csv"}, "M3": {"plant.inp"},
                  "M4": {"task.md"}, "M7": {"task.md"}}
WORDS = ("mutat", "dose", "census", "planted", "simulat", "documented_value", "truth", "hidden")
TOKENS = re.compile(r"(?<![A-Za-z0-9-])M(?:1b|[1-8])(?![A-Za-z0-9])")


def _fmt(v):
    return {f"{v:.4g}", f"{v:.5g}", f"{v:.6g}", f"{v * 100:.4g}"}


@pytest.mark.parametrize("case,m", ACTIVE, ids=lambda x: str(x))
def test_active_operator_is_recorded_and_named_nowhere_an_agent_reads(case, m, tmp_root):
    task = draw(case, (m,))
    rec = record(task)
    assert rec is not None and [e["op"] for e in rec["ops"]] == [m.op]
    assert rec["stream"] == "census" and rec["k"] == case[1] and rec["attempt"] == 0
    mut = bundle(case, (m,), tmp_root)
    clean = bundle(case, None, tmp_root)
    agent = sorted(r for r in mut if r.startswith("r1/"))
    assert agent == sorted(r for r in clean if r.startswith("r1/"))  # no extra file, none missing
    secrets = []
    e = rec["ops"][0]
    if m.op == "M8":
        secrets += [s for s in _fmt(e["simulated_value"]) if len(s.replace("-", "").replace(".", "").lstrip("0")) >= 4]
    if m.op == "M1":
        secrets.append(f"{fnum(e['f_sim'], 3)} Hz")
    for rel in agent:
        text = mut[rel].decode("utf-8", errors="replace")
        low = text.lower()
        for w in WORDS:
            if rel == "r1/task.json" and w == "census":
                continue  # its "set" is the set name, the same for both twins
            assert w not in low, (rel, w)
        # operator names: none beyond the clean twin's own (plant.inp names main 1 "M1")
        assert TOKENS.findall(text) == TOKENS.findall(clean[rel].decode("utf-8", errors="replace")), rel
        if not rel.endswith("historian.csv"):
            for s in secrets:
                assert not re.search(rf"(?<![\d.]){re.escape(s)}(?![\d])", text), (rel, s)
    # task.json is the clean twin's
    assert mut["r1/task.json"] == clean["r1/task.json"]


@pytest.mark.parametrize("case,m", [c for c in ACTIVE if c[1].op in WRITER_ONLY], ids=lambda x: str(x))
def test_writer_operators_leave_the_draw_untouched(case, m, tmp_root):
    task = draw(case, (m,))
    info = {k: v for k, v in task.info.items() if k != "mutation"}
    stripped = copy.copy(task)
    stripped.info = info
    assert pickle.dumps(stripped, protocol=pickle.HIGHEST_PROTOCOL) == pickle.dumps(draw(case),
                                                                                     protocol=pickle.HIGHEST_PROTOCOL)
    mut, clean = bundle(case, (m,), tmp_root), bundle(case, None, tmp_root)
    changed = {r[3:] for r in mut if r.startswith("r1/") and mut[r] != clean[r]}
    want = EXPECTED_FILES[m.op]
    if m.op == "M2" and m.dose < 1:
        want = {"data/historian.csv"}
    assert changed == want, (m, changed)


def test_m2_removes_the_channel_or_a_block_and_nothing_else(tmp_root):
    clean = bundle(TRAIN_VF, None, tmp_root)
    full = bundle(TRAIN_VF, (Mutation("M2", 1.0),), tmp_root)
    part = bundle(TRAIN_VF, (Mutation("M2", 0.3),), tmp_root)
    h = {n: pd.read_csv(io.BytesIO(b["r1/data/historian.csv"])) for n, b in
         (("clean", clean), ("full", full), ("part", part))}
    assert "FC-001" in set(h["clean"].tag) and "FC-001" not in set(h["full"].tag)
    others = h["clean"][h["clean"].tag != "FC-001"].reset_index(drop=True)
    pd.testing.assert_frame_equal(h["full"], others)
    pd.testing.assert_frame_equal(h["part"][h["part"].tag != "FC-001"].reset_index(drop=True), others)
    n_c, n_p = (h["clean"].tag == "FC-001").sum(), (h["part"].tag == "FC-001").sum()
    assert 0.65 * n_c <= n_p <= 0.75 * n_c
    fc_c = h["clean"][h["clean"].tag == "FC-001"].reset_index(drop=True)
    fc_p = h["part"][h["part"].tag == "FC-001"].reset_index(drop=True)
    i = int(np.argmax(fc_c.timestamp.iloc[:n_p].to_numpy() != fc_p.timestamp.to_numpy()))  # one contiguous gap
    pd.testing.assert_frame_equal(fc_p.iloc[i:].reset_index(drop=True),
                                  fc_c.iloc[i + n_c - n_p:].reset_index(drop=True))
    pd.testing.assert_frame_equal(fc_p.iloc[:i], fc_c.iloc[:i])
    md = full["r1/plant.md"].decode()
    assert "FC-001" not in md and "FC-001" not in full["r1/tables/instruments.csv"].decode()
    assert "by moving valve V-1; the pump" in md
    assert "FC-001" in part["r1/plant.md"].decode()
    # the gate's task is unchanged: the TaskSpec still lists the channel
    assert "FC-001" in {s.tag for s in draw(TRAIN_VF, (Mutation("M2", 1.0),)).sensors}


@pytest.mark.parametrize("case,m", [c for c in ACTIVE if c[1].op not in WRITER_ONLY], ids=lambda x: str(x))
def test_physics_operators_change_the_data_and_keep_the_documents(case, m, tmp_root):
    mut, clean = bundle(case, (m,), tmp_root), bundle(case, None, tmp_root)
    assert mut["r1/data/historian.csv"] != clean["r1/data/historian.csv"]
    for rel in mut:
        if not rel.startswith("r1/") or rel.endswith("historian.csv") or mut[rel] == clean[rel]:
            continue
        # allowed: an instrument range sized from the simulation at draw time (PDT-001 of a train)
        a = clean[rel].decode().splitlines()
        b = mut[rel].decode().splitlines()
        assert len(a) == len(b), rel
        bad = [(x, y) for x, y in zip(a, b, strict=True) if x != y and "PDT-001" not in x]
        assert not bad, (m, rel, bad)
        assert m.op in ("M1", "M1b"), (m, rel)
    task = draw(case, (m,))
    if m.op == "M8":
        e = entry(task, "M8")
        from generators.mutation import get_leaf

        assert get_leaf(task, e["path"]) == e["simulated_value"]
        assert get_leaf(documented_view(task), e["path"]) == e["documented_value"]
        assert get_leaf(draw(case), e["path"]) == e["documented_value"]
        assert e["eligible_n"] > 3 and len(e["eligible_sha256"]) == 64


def test_m5_places_the_planned_magnitude_and_keeps_every_other_draw():
    clean, mut = draw(F4_CERT), draw(F4_CERT, (M5_LEAK,))
    assert [f.magnitude for f in mut.faults if f.name == "leak"] == [8.287]
    assert [(f.name, f.target, f.beta) for f in mut.faults] == [(f.name, f.target, f.beta) for f in clean.faults]
    assert [f.magnitude for f in mut.faults if f.name != "leak"] == [f.magnitude for f in clean.faults
                                                                    if f.name != "leak"]
    assert mut.seed == clean.seed and mut.hist == clean.hist
    e = entry(mut, "M5")
    assert e["m_original"] == [f.magnitude for f in clean.faults if f.name == "leak"][0] and e["m_target"] == 8.287
    with pytest.raises(MutationInfeasible):
        draw_task(census_slot(*F4_CERT), PUBLIC_SEED, "census", 0,
                  mutation=Mutation("M5", 0.1, {"fault": "leak", "target": 25.0, "bounds": (0.0, 20.0)}))


def test_m1_runs_the_dol_pump_below_its_documented_frequency():
    for case in (TRAIN_DOL, TRAIN_VF):
        clean, mut = draw(case), draw(case, (Mutation("M1", 1.0),))
        u = clean.plant.unit.name
        f_c, f_m = np.asarray(clean.sim.signals[f"{u}.f"]), np.asarray(mut.sim.signals[f"{u}.f"])
        run = f_c > 0  # 0 while the pump is stopped (backwash)
        assert run.mean() > 0.9 and np.all(f_c[run] == 50.0) and np.allclose(f_m[run], 49.0)
        assert np.all(f_m[~run] == 0.0)
        assert float(np.asarray(mut.ref_drivers.f)[0]) == 49.0  # ref=follows: D1 exactly
        assert np.all(np.asarray(documented_view(mut).drivers.f) == 50.0)
    doc = draw(TRAIN_VF, (Mutation("M1", 1.0, {"ref": "documented"}),))
    assert float(np.asarray(doc.ref_drivers.f)[0]) == 50.0


def test_m1b_lowers_the_as_built_curve_beyond_the_2b_tolerance():
    e = entry(draw(TRAIN_DOL, (Mutation("M1b", 1.0),)), "M1b")
    assert e["passes_iso9906_before"] and e["beyond_tolerance"]
    assert e["ab2"]["f_h"] == pytest.approx(e["ab"]["f_h"] * 0.98 ** 2)


def test_m1b_records_both_thresholds_of_its_dose_axis():
    from opsim.pump import ASBUILT_PRIOR

    for dose in (0.25, 1.0):
        e = entry(draw(TRAIN_DOL, (Mutation("M1b", dose),)), "M1b")
        inside = all(lo <= e["ab2"][k] <= hi for k, (lo, hi) in ASBUILT_PRIOR.items())
        assert e["in_gate_prior_before"] and e["in_gate_prior_after"] == inside
        lp, l2 = e["dose_leaves_gate_prior_hz"], e["dose_fails_2b_hz"]
        assert e["thresholds_monotone"] and lp is not None and l2 is not None
        assert e["in_gate_prior_after"] == (dose < lp) and e["beyond_tolerance"] == (dose >= l2)
        assert 0.0 < lp and 0.0 < l2


def test_m8_excludes_f_nom_only_where_m1_applies():
    from generators.mutation import excluded_by_name

    assert excluded_by_name(draw(TRAIN_DOL), "plant.unit.motor.f_nom") is not None
    assert excluded_by_name(draw(STATION), "plant.units[0].motor.f_nom") is None
    assert excluded_by_name(draw(TRAIN_DOL), "plant.unit.motor.eff[2]") is None


def test_m8_physical_ranges():
    from generators.mutation import in_range, leaf_range

    t = draw(TRAIN_VF)
    r = leaf_range(t, "plant.unit.motor.eff[2]", 0.933)
    assert in_range(r, 0.99) and not in_range(r, 1.0) and not in_range(r, 1.0263)
    assert not in_range(leaf_range(t, "plant.uv.uvt_ref", 95.0), 104.5)
    assert in_range(leaf_range(t, "plant.uv.uvt_ref", 95.0), 100.0)
    nfl = leaf_range(t, "plant.unit.motor.n_fl", 2900.0)
    assert nfl["hi"] == pytest.approx(120.0 * t.plant.unit.motor.f_nom / t.plant.unit.motor.poles)
    assert not in_range(leaf_range(t, "plant.pipe1.length", 10.0), -0.5)
    assert leaf_range(t, "sensors[PT-101].z_mount", -0.45) is None
    # the pre-registered rule: a pick that leaves the range is infeasible at that dose (the pick and sign stand)
    with pytest.raises(MutationInfeasible, match="physical range"):
        draw_task(census_slot(*TRAIN_VF), PUBLIC_SEED, "census", 0,
                  mutation=Mutation("M8", 0.1, {"path": "plant.unit.motor.eff[2]", "sign": 1}))


def test_m8_records_how_the_leaf_is_documented_and_its_range():
    e = entry(draw(STATION, (Mutation("M8", 0.05),)), "M8")
    docs = {"plant.md", "plant.inp", "events.csv", "task.md", "task.json"}
    assert e["documented_via"] and all(f in docs or f.startswith("tables/") for f in e["documented_via"])
    assert e["range_rule"] == "infeasible" and e["excluded_by_name"] == {}
    assert e["kind"] == "elevation" or e["range"] is not None


def test_m8_sensor_elevation_dose_is_a_fraction_of_the_span():
    t = draw(STATION)
    lt = next(s for s in t.sensors if s.kind == "level")
    path = f"sensors[{lt.tag}].z_mount"
    e = entry(draw(STATION, (Mutation("M8", 0.05, {"path": path, "sign": 1}),)), "M8")
    assert e["path"] == path and e["h_scale_m"] == pytest.approx(lt.span_width)
    assert e["simulated_value"] - e["documented_value"] == pytest.approx(0.05 * lt.span_width)


def test_cli_refuses_the_shared_bundle_pool_from_a_linked_worktree(tmp_path, monkeypatch):
    import argparse

    import generators.__main__ as cli

    monkeypatch.delenv("WPBENCH_OPS_BUNDLES", raising=False)
    (tmp_path / ".git").write_text("gitdir: elsewhere")
    monkeypatch.setattr(cli, "HERE", str(tmp_path))
    with pytest.raises(SystemExit):
        cli.guard_worktree(argparse.Namespace(cmd="dev"))
    cli.guard_worktree(argparse.Namespace(cmd="status"))
    cli.guard_worktree(argparse.Namespace(cmd="rewrite-texts", dry_run=True))
    monkeypatch.setenv("WPBENCH_OPS_BUNDLES", str(tmp_path / "pool"))
    cli.guard_worktree(argparse.Namespace(cmd="dev"))
    monkeypatch.delenv("WPBENCH_OPS_BUNDLES")
    (tmp_path / ".git").unlink()
    (tmp_path / ".git").mkdir()  # the main checkout
    cli.guard_worktree(argparse.Namespace(cmd="dev"))


@pytest.mark.parametrize("case", [TRAIN_DOL, STATION, F2], ids=str)
def test_resimulation_with_the_same_condition_reproduces_the_draw(case):
    task = draw(case)
    sim = resimulate(task)
    for k, v in task.sim.signals.items():
        np.testing.assert_array_equal(np.asarray(sim.signals[k]), np.asarray(v), err_msg=k)


def test_mutated_draws_are_deterministic():
    for case, m in [(STATION, Mutation("M8", 0.05)), (TRAIN_DOL, Mutation("M1b", 1.0)),
                    (TRAIN_VF, Mutation("M2", 0.3))]:
        a = draw_task(census_slot(*case), PUBLIC_SEED, "census", 0, mutation=m)
        assert pickle.dumps(a) == pickle.dumps(draw(case, (m,)))


# ------------------------------------------------------------------------------------------- static checks


def test_validation_is_untouched_and_never_reads_the_record():
    for root, _, names in os.walk(os.path.join(ROOT, "validation")):
        for n in names:
            if n.endswith(".py"):
                with open(os.path.join(root, n), encoding="utf-8") as fh:
                    assert "mutation" not in fh.read().lower(), n
    try:
        out = subprocess.run(["git", "-C", ROOT, "diff", "--stat", "9ee0110", "--", "validation/"],
                             capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.TimeoutExpired):
        pytest.skip("git is not available")
    if out.returncode != 0:
        pytest.skip(f"git diff failed: {out.stderr.strip()}")
    assert out.stdout.strip() == ""


@pytest.mark.slow
def test_m5_plan_finds_an_edge_and_pass_two_lands_on_it():
    from generators.mutation import plan_m5

    m, info = plan_m5(census_slot(*F4_CERT), PUBLIC_SEED, 0, 0.1, side="centre")
    assert m.opt("target") is not None and info["edges"]
    g = info["gate"]
    assert m.opt("predicted_gate") == g["predicted"] and m.opt("predicted_reference_pass") == g["n_reference_pass"]
    assert set(g["reference_answers"]) == {"R-a", "R-b", "R2", "naive"}
    task = draw_task(census_slot(*F4_CERT), PUBLIC_SEED, "census", 0, mutation=m)
    assert entry(task, "M5")["m_target"] == m.opt("target")
