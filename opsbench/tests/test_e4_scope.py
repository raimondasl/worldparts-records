"""Tests of research/e4_scope.py (H3B-WORKPLAN E4a): the E4 frame, its prefix rule and the pairing-only scope tool.

Development k only: fake k lists of dev-e2 k (14000-14999) in a temporary folder, read through the test switch
(``main(argv, _test=...)``, a function argument), which writes nowhere under D:/worldparts-data. The export is the
stand-in of tests/test_e2_reported.py (a temporary git repository's commit, exported). census_x.py is loaded from its
pinned bytes; ``draw_k`` and ``import_code`` are replaced by stubs that return plant records from a table, so nothing
is drawn. Seconds of CPU.

    PY=D:/worldparts-data/mutation/venv-branch/Scripts/python.exe
    PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 PYTHONPATH=. $PY -B -P -m pytest tests/test_e4_scope.py \\
        -q -p no:cacheprovider
    # H3B_PILOTS: the folder of the precondition reader (default the research checkout's; skipped if absent)
"""

from __future__ import annotations

import hashlib
import importlib.util
import io
import json
import os
import pickle
import tarfile
import types

import pytest
from test_e2_reported import _git, export_template, isolated_imports, lines, sha  # noqa: F401

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
spec = importlib.util.spec_from_file_location("e4_scope_under_test", os.path.join(ROOT, "research", "e4_scope.py"))
ES = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ES)
RK = ES.RK
PILOTS = os.environ.get("H3B_PILOTS", "C:/Users/raimo/world-model/reports/opsbench/pilots/"
                                      "predictions-avmin-h3b-calibration-2026-10-17")
PRECONDITION_SHA256 = "d0165a4f0bd245d5fdc728022324e5e021319283801eeed76ea28fb04dc6e6fe"

ALL_DRIVE = ("station", None, [True, True])
MIXED = ("station", None, [False, True])
ALL_DOL = ("station", None, [False, False])
FIXED = ("train", "fixed", [False])
VALVE = ("train", "valve_flow", [False])
VFD = ("train", "vfd_flow", [True])
# a fake E4 order (k mod 8 in {0, 2, 3, 6}) and each k's draw: (status, attempt, plant)
PLANT = {14003: ("ok", 0, ALL_DRIVE), 14000: ("no clean draw", None, None), 14010: ("ok", 1, VALVE),
         14006: ("ok", 0, FIXED), 14008: ("ok", 0, MIXED), 14011: ("ok", 0, ALL_DRIVE), 14016: ("ok", 2, VFD),
         14002: ("ok", 0, ALL_DOL), 14018: ("ok", 0, VALVE),
         # E2-M1 (k mod 8 in {2, 6})
         14026: ("ok", 0, VALVE), 14022: ("ok", 0, VFD), 14034: ("ok", 0, FIXED), 14030: ("no clean draw", None, None)}
E4_KS = [14003, 14000, 14010, 14006, 14008, 14011, 14016, 14002, 14018]
M1_KS = [14026, 14022, 14034, 14030]


class StubDraw:
    """In place of draw_k: the plant record of PLANT (or ``override``) and a picklable stand-in task."""

    def __init__(self, override=None):
        self.calls, self.override = [], dict(override or {})

    def __call__(self, cx, k):
        assert cx.__name__ == "census_x" and RK.sha256_file(cx.__file__) == ES.EC.CENSUS_X_SHA256
        self.calls.append(k)
        status, att, plant = self.override.get(k, PLANT[k])
        rec = dict(cell=ES.CELL, k=k, attempt=att, status=status, archetype=None, control=None, drive=None,
                   n_redraws=0 if att is None else att)
        task = None
        if status == "ok":
            rec.update(archetype=plant[0], control=plant[1], drive=list(plant[2]))
            task = types.SimpleNamespace(task_id=ES.task_id(k), k=k, attempt=att)
        return task, rec


@pytest.fixture
def env(tmp_path, export_template, isolated_imports, monkeypatch):  # noqa: F811
    src = tmp_path / "src-fake"
    src.mkdir()
    with tarfile.open(fileobj=io.BytesIO(_git(export_template["repo"], "archive", "--format=tar", "HEAD"))) as tf:
        tf.extractall(src, filter="data")
    (src / ".census-commit").write_text(export_template["commit"] + "\n", encoding="ascii")
    h3b = tmp_path / "KLISTS-H3B.json"
    h3b.write_bytes(RK.fake_klists_bytes("klists-h3b", {"E4": E4_KS, "E2-M1": M1_KS}))
    e = types.SimpleNamespace(base=tmp_path, h3b=str(h3b), h3b_sha=sha(h3b), src=str(src), data=str(tmp_path / "data"),
                              commit=export_template["commit"])
    e.test = dict(block=[14000, 14999], data_root=e.data, export=dict(export_template, src=e.src))
    e.stub = StubDraw()
    monkeypatch.setattr(ES, "draw_k", e.stub)
    monkeypatch.setattr(ES, "import_code", lambda cx, src_: dict(commit=e.commit))
    return e


def scope(e, positions="1-9", block="E4", run="e4-scope", extra=(), digest=None):
    return ["scope", "--block", block, "--klists", e.h3b, "--klists-sha256", digest or e.h3b_sha, "--positions",
            positions, "--run", run] + list(extra)


def draw(e, k, run="e4-draws", scope_run="e4-scope", extra=()):
    return ["draw", "--block", "E4", "--klists", e.h3b, "--klists-sha256", e.h3b_sha, "--k", str(k), "--scope-run",
            scope_run, "--run", run] + list(extra)


def line(pos, k, status="ok", att=0, plant=VALVE, block="E4", digest="0" * 64):
    a, c, d = plant if plant else (None, None, None)
    return dict(schema=ES.SCHEMA, block=block, position=pos, klist_sha256=digest, cell=ES.CELL, k=k, attempt=att,
                status=status, archetype=a, control=c, drive=d, version="x", n_redraws=0)


# ---------------------------------------------------------------------------------------- the frame


def test_constants():
    assert ES.BLOCKS == ("E4", "E2-M1") and ES.RESIDUES == {"E4": (0, 2, 3, 6), "E2-M1": (2, 6)}
    assert ES.KEPT == ("station, every pump on a drive", "DOL train, valve_flow")
    assert ES.E4_V1 == 60 and ES.E4_ALL == 100 and ES.MAX_ATTEMPTS == 10
    assert ES.AREA == {"E4": "avmin", "E2-M1": "mutation"}
    assert ES.PAIRING_KEYS == ("cell", "k", "attempt", "status", "archetype", "control", "drive", "version",
                               "n_redraws")  # SCOPE-H3A's keys (census_reported.PAIRING_KEYS)
    assert ES.task_id(3016) == "ops-f3-c3016" and ES.task_id(14003) == "ops-f3-c14003"


def test_the_frame_residues_are_klists_h3b():
    h3b = os.environ.get("H3B_SCRIPTS", "C:/Users/raimo/world-model/reports/opsbench/paper/h3b")
    path = os.path.join(h3b, "klists_h3b.py")
    if not os.path.isfile(path):
        pytest.skip("klists_h3b.py not found (H3B_SCRIPTS)")
    with open(path, encoding="utf-8") as fh:
        src = fh.read()
    assert 'E4_STRATA = {"F3/G-ind": dict(cell="F3/G-ind", residues=(0, 2, 3, 6))}' in src
    assert '"M1": dict(cell="F3/G-ind", residues=(2, 6))' in src


def test_plant_type_is_the_precondition_readers():
    path = os.path.join(PILOTS, "precondition_read.py")
    if not os.path.isfile(path):
        pytest.skip("precondition_read.py not found (H3B_PILOTS)")
    raw = open(path, "rb").read()
    assert hashlib.sha256(raw).hexdigest() == PRECONDITION_SHA256
    mod = types.ModuleType("precondition_read_under_test")
    exec(compile(raw, path, "exec"), mod.__dict__)
    assert tuple(mod.TYPES) == ES.TYPES
    for arch in ("station", "train"):
        for ctl in (None, "fixed", "valve_flow", "vfd_flow", "other"):
            for drive in ([], [True], [False], [True, True], [False, True], [True, False], [False, False]):
                p = dict(archetype=arch, control=ctl, drive=drive)
                assert ES.plant_type(p) == mod.plant_type(p), p
    with pytest.raises(ValueError):
        ES.plant_type(dict(archetype="filtration", control=None, drive=[]))


def test_eligibility():
    assert ES.eligible(line(1, 14003, plant=ALL_DRIVE), "E4") == (True, ES.TYPES[0], "")
    assert ES.eligible(line(1, 14003, plant=VALVE), "E4") == (True, ES.TYPES[4], "")
    assert ES.eligible(line(1, 14003, plant=FIXED), "E4")[2] == "excluded type: DOL train, fixed (OD29)"
    assert ES.eligible(line(1, 14003, plant=MIXED), "E4")[0] is False
    assert ES.eligible(line(1, 14003, plant=ALL_DOL), "E4")[0] is False
    assert ES.eligible(line(1, 14003, plant=VFD), "E4")[2] == "unsupported: a train on a drive"
    assert ES.eligible(line(1, 14003, plant=("train", "vfd_flow", [False])), "E4")[2] == \
        "unsupported: a vfd_flow train"
    assert ES.eligible(line(1, 14003, status="no clean draw", att=None, plant=None), "E4")[2] == "no clean draw"
    assert ES.eligible(line(1, 14003, plant=FIXED), "E2-M1") == (True, ES.TYPES[3], "")  # E2 keeps both controls
    assert ES.eligible(line(1, 14003, plant=VALVE), "E2-M1")[0] is True
    assert ES.eligible(line(1, 14003, plant=VFD), "E2-M1")[0] is False


def test_the_walk_numbers_kept_draws_in_order_and_stops_at_a_gap():
    order = E4_KS
    lns = [line(i + 1, k, *(PLANT[k][:2]), plant=PLANT[k][2]) for i, k in enumerate(order) if i + 1 != 6]
    w = ES.walk(lns, order, "E4")
    assert w["scoped"] == 5 and w["past_gap"] == [7, 8, 9]  # position 6 is not scoped: the walk stops there
    assert w["draws"] == [14003, 14010] and [r["draw"] for r in w["rows"]] == [1, None, 2, None, None]
    assert [r["why"] for r in w["rows"]][1:] == ["no clean draw", "", "excluded type: DOL train, fixed (OD29)",
                                                 "excluded type: station, mixed (OD29)"]
    full = ES.walk([line(i + 1, k, *(PLANT[k][:2]), plant=PLANT[k][2]) for i, k in enumerate(order)], order, "E4")
    assert full["draws"] == [14003, 14010, 14011, 14018] and full["scoped"] == 9 and full["past_gap"] == []
    with pytest.raises(RK.Refused):  # one position twice with other fields
        ES.walk(lns + [line(1, 14003, plant=VALVE)], order, "E4")
    with pytest.raises(RK.Refused):  # a line whose k is not the order's at its position
        ES.walk([line(1, 14010)], order, "E4")
    e2 = ES.walk([line(i + 1, k, *(PLANT[k][:2]), plant=PLANT[k][2], block="E2-M1") for i, k in enumerate(M1_KS)],
                 M1_KS, "E2-M1")
    assert e2["draws"] == [14026, 14034]  # DOL trains, both controls; the drive train and no clean draw skipped


# ---------------------------------------------------------------------------------------- scope


def test_scope_end_to_end(env, capsys):
    assert ES.main(scope(env, "1-5"), _test=env.test) == RK.EXIT_OK
    root = f"{env.data}/avmin/reported/e4-scope"
    job = f"{root}/p001-005"
    got = lines(f"{job}/scope.jsonl")
    assert [x["k"] for x in got] == E4_KS[:5] and [x["position"] for x in got] == [1, 2, 3, 4, 5]
    assert all(set(ES.PAIRING_KEYS) <= set(x) and x["klist_sha256"] == env.h3b_sha and x["version"] == env.commit
               for x in got)
    assert [x["eligible"] for x in got] == [True, False, True, False, False]
    assert env.stub.calls == E4_KS[:5]
    s, e = lines(f"{job}/e4_scope.jsonl")
    assert s["command"] == "scope" and s["positions"] == [1, 5] and s["ks"] == E4_KS[:5]
    assert s["census_x"]["sha256"] == ES.EC.CENSUS_X_SHA256 and s["export"]["commit"] == env.commit
    assert e["exit"] == 0 and e["lines_written"] == 5 and e["export_unchanged"] and e["export_writes"] == []
    pin = json.load(open(f"{root}/scope_run.json", encoding="utf-8"))
    assert pin["block"] == "E4" and pin["klist_sha256"] == env.h3b_sha
    assert not os.path.exists(f"{job}/task.pkl")  # pairing-only: no task kept
    assert sorted(os.listdir(job)) == ["e4_scope.jsonl", "scope.jsonl"]
    # the next batch, then the walk over both
    assert ES.main(scope(env, "6-9"), _test=env.test) == RK.EXIT_OK
    capsys.readouterr()
    out = env.base / "walk.json"
    assert ES.main(["walk", "--block", "E4", "--klists", env.h3b, "--klists-sha256", env.h3b_sha, "--scope-run",
                    "e4-scope", "--json", str(out)], _test=env.test) == RK.EXIT_OK
    w = json.load(open(out, encoding="utf-8"))
    assert w["draws"] == [14003, 14010, 14011, 14018] and w["scoped"] == 9
    assert "9 of 9 positions scoped" in capsys.readouterr().out


def test_scope_refusals(env, tmp_path, capsys):
    bad = tmp_path / "KLISTS-off.json"
    bad.write_bytes(RK.fake_klists_bytes("klists-h3b", {"E4": E4_KS + [14001]}))  # 14001 mod 8 = 1: off the frame
    cases = [
        scope(env, digest="0" * 64),
        scope(env, "0-3"), scope(env, "1-10"), scope(env, "5-4"), scope(env, "x"),
        scope(env, run="k14003"), scope(env, run="e4-ops-f3-c14003"), scope(env, extra=["--job", "k14003"]),
        scope(env, block="E3-sub"), scope(env, extra=["--k", "14003"]), scope(env, extra=["--json", "x"]),
        scope(env, extra=["--version-src", str(tmp_path)]),
        ["scope", "--block", "E4", "--klists", str(bad), "--klists-sha256", sha(bad), "--positions", "1-3", "--run",
         "r"],
        scope(env) + ["--run", "again"], scope(env)[:-2] + ["--run=r"],
    ]
    for a in cases:
        assert ES.main(a, _test=env.test) == RK.EXIT_REFUSED, a
    assert env.stub.calls == [] and not os.path.exists(f"{env.data}/avmin")
    monkey = ES.MAX_POSITIONS
    try:
        ES.MAX_POSITIONS = 3
        assert ES.main(scope(env, "1-4"), _test=env.test) == RK.EXIT_REFUSED
    finally:
        ES.MAX_POSITIONS = monkey
    with pytest.raises(ValueError):
        ES.main(scope(env), _test=dict(env.test, block=[13999, 14999]))
    with pytest.raises(ValueError):
        ES.main(scope(env), _test=dict(env.test, data_root="D:/worldparts-data/x"))


def test_each_position_is_scoped_once_and_a_finished_job_is_not_rerun(env):
    assert ES.main(scope(env, "1-5"), _test=env.test) == RK.EXIT_OK
    assert ES.main(scope(env, "5-9"), _test=env.test) == RK.EXIT_REFUSED  # overlaps 1-5
    assert ES.main(scope(env, "1-5"), _test=env.test) == RK.EXIT_REFUSED  # finished
    assert ES.main(scope(env, "1-2", extra=["--job", "p001-005"]), _test=env.test) == RK.EXIT_REFUSED
    assert ES.main(scope(env, "6-9", block="E2-M1", run="e4-scope"), _test=env.test) == RK.EXIT_REFUSED


def test_an_unfinished_scope_job_is_kept_aside_and_its_lines_are_not_read(env, monkeypatch):
    def crash(cx, k):
        if k == 14010:
            raise RuntimeError("stand-in crash")
        return StubDraw()(cx, k)

    monkeypatch.setattr(ES, "draw_k", crash)
    with pytest.raises(RuntimeError):
        ES.main(scope(env, "1-5"), _test=env.test)
    root = f"{env.data}/avmin/reported/e4-scope"
    s, e = lines(f"{root}/p001-005/e4_scope.jsonl")
    assert e["exit"] == RK.EXIT_CRASH and len(lines(f"{root}/p001-005/scope.jsonl")) == 2
    kl = RK.load_klist(env.h3b, "E4", env.h3b_sha, ES.settings(env.test))
    assert ES.read_run(root, "E4", kl)["lines"] == []  # an unfinished job's lines are never walked
    monkeypatch.setattr(ES, "draw_k", env.stub)
    assert ES.main(scope(env, "1-5"), _test=env.test) == RK.EXIT_OK
    assert os.path.isdir(f"{root}/superseded/p001-005")  # kept aside, not deleted
    assert len(ES.read_run(root, "E4", kl)["lines"]) == 5


def test_a_scope_line_that_does_not_hold_stops_the_walk(env):
    assert ES.main(scope(env, "1-5"), _test=env.test) == RK.EXIT_OK
    p = f"{env.data}/avmin/reported/e4-scope/p001-005/scope.jsonl"
    rows = lines(p)
    rows[2]["k"] = 14011  # not the order's k at position 3
    with open(p, "w", encoding="utf-8") as fh:
        fh.write("".join(json.dumps(r) + "\n" for r in rows))
    assert ES.main(draw(env, 14003), _test=env.test) == RK.EXIT_REFUSED
    assert ES.main(scope(env, "6-9"), _test=env.test) == RK.EXIT_REFUSED


def test_the_export_must_be_its_commit(env):
    with open(os.path.join(env.src, ".census-commit"), "w", encoding="ascii") as fh:
        fh.write("0" * 40 + "\n")
    assert ES.main(scope(env, "1-3"), _test=env.test) == RK.EXIT_HASH
    assert env.stub.calls == []


def test_the_export_is_read_only_during_the_draws(env, monkeypatch):
    def writes(cx, k):
        open(os.path.join(env.src, "x.txt"), "w").close()

    monkeypatch.setattr(ES, "draw_k", writes)
    assert ES.main(scope(env, "1-2"), _test=env.test) == RK.EXIT_REFUSED
    assert not os.path.exists(os.path.join(env.src, "x.txt"))


# ---------------------------------------------------------------------------------------- draw


def test_draw_end_to_end(env):
    assert ES.main(scope(env, "1-9"), _test=env.test) == RK.EXIT_OK
    env.stub.calls.clear()
    assert ES.main(draw(env, 14011), _test=env.test) == RK.EXIT_OK  # E4 draw 3
    job = f"{env.data}/avmin/reported/e4-draws/k14011"
    with open(f"{job}/task.pkl", "rb") as fh:
        task = pickle.load(fh)
    assert task.task_id == "ops-f3-c14011" and env.stub.calls == [14011]
    d = json.load(open(f"{job}/draw.json", encoding="utf-8"))
    assert d["draw"] == 3 and d["position"] == 6 and d["type"] == ES.TYPES[0]
    assert d["task_sha256"] == sha(f"{job}/task.pkl") and d["scope_line"]["k"] == 14011
    s, e = lines(f"{job}/e4_scope.jsonl")
    assert s["command"] == "draw" and s["k"] == 14011 and s["draw"] == 3 and s["scope_line"]["position"] == 6
    assert e["exit"] == 0 and e["task_sha256"] == d["task_sha256"]
    assert RK.ks_named_by_path(job) == [14011]  # the folder AV-min and the labeller read names its k


def test_draw_refusals(env):
    assert ES.main(scope(env, "1-5"), _test=env.test) == RK.EXIT_OK
    env.stub.calls.clear()
    cases = [
        draw(env, 14000),  # no clean draw
        draw(env, 14006),  # an excluded type
        draw(env, 14008),  # an excluded type
        draw(env, 14011),  # not scoped yet (position 6)
        draw(env, 14999),  # not in the list
        draw(env, 14003, run="e4-scope"),  # the scope run itself
        draw(env, 14003, extra=["--job", "k14010"]),
        draw(env, 14003, extra=["--positions", "1-2"]),
        draw(env, 14003, scope_run="k14003"),
        ["draw", "--block", "E2-M1", "--klists", env.h3b, "--klists-sha256", env.h3b_sha, "--k", "14026",
         "--scope-run", "e2-scope", "--run", "e2-draws"],
    ]
    for a in cases:
        assert ES.main(a, _test=env.test) == RK.EXIT_REFUSED, a
    assert env.stub.calls == []
    old = ES.E4_ALL
    try:
        ES.E4_ALL = 1
        assert ES.main(draw(env, 14010), _test=env.test) == RK.EXIT_REFUSED  # draw 2 > the frame's last draw
    finally:
        ES.E4_ALL = old
    assert ES.main(draw(env, 14003), _test=env.test) == RK.EXIT_OK
    assert ES.main(draw(env, 14003), _test=env.test) == RK.EXIT_REFUSED  # finished: never rerun


def test_a_draw_that_is_not_the_scope_lines_keeps_nothing(env, monkeypatch):
    assert ES.main(scope(env, "1-5"), _test=env.test) == RK.EXIT_OK
    monkeypatch.setattr(ES, "draw_k", StubDraw({14010: ("ok", 2, VALVE)}))  # another attempt now
    assert ES.main(draw(env, 14010), _test=env.test) == RK.EXIT_HASH
    job = f"{env.data}/avmin/reported/e4-draws/k14010"
    assert not os.path.exists(f"{job}/task.pkl")
    assert lines(f"{job}/e4_scope.jsonl")[-1]["differs"]["now"]["attempt"] == 2
    monkeypatch.setattr(ES, "draw_k", StubDraw({14003: ("ok", 0, MIXED)}))  # other plant fields
    assert ES.main(draw(env, 14003), _test=env.test) == RK.EXIT_HASH

    def wrong_id(cx, k):
        task, rec = StubDraw()(cx, k)
        task.task_id = "ops-f3-c0"
        return task, rec

    monkeypatch.setattr(ES, "draw_k", wrong_id)
    assert ES.main(draw(env, 14003), _test=env.test) == RK.EXIT_HASH
    monkeypatch.setattr(ES, "draw_k", env.stub)
    assert ES.main(draw(env, 14003), _test=env.test) == RK.EXIT_OK  # the unfinished job is kept aside, then drawn
    assert os.path.isdir(f"{env.data}/avmin/reported/e4-draws/superseded/k14003")


def test_e2_scope_and_walk(env, capsys):
    assert ES.main(scope(env, "1-4", block="E2-M1", run="e2-scope"), _test=env.test) == RK.EXIT_OK
    root = f"{env.data}/mutation/reported/e2-scope"
    assert [x["eligible"] for x in lines(f"{root}/p001-004/scope.jsonl")] == [True, False, True, False]
    capsys.readouterr()
    assert ES.main(["walk", "--block", "E2-M1", "--klists", env.h3b, "--klists-sha256", env.h3b_sha, "--scope-run",
                    "e2-scope"], _test=env.test) == RK.EXIT_OK
    assert "2 E2 candidates (DOL trains)" in capsys.readouterr().out


def test_the_real_settings_refuse_the_development_lists(env):
    """Without the test switch the E4 block is 3000-3999: a list of dev-e2 k is refused before anything runs."""
    st = ES.settings(None)
    assert st["data_root"] == "D:/worldparts-data" and st["census"]["E4"] == (3000, 3999)
    with pytest.raises(RK.Refused):
        RK.load_klist(env.h3b, "E4", env.h3b_sha, st)
