"""Tests of research/avmin_reported.py (H3B-WORKPLAN A14, A16): AV-min's frozen decide on reported k only, at HEAD.

Development k only: fake k lists of dev-e2 k (14000-14999) in a temporary folder, read through the test switch
(``main(argv, _test=...)``, a function argument), which writes nowhere under D:/worldparts-data. One dev-e2 draw
(k14002, the census stream's first clean attempt, under a second of CPU) is drawn in memory and pickled with its r1/
into a temporary folder, so that the frozen harness's own render, gold and neutral copy run for real. The decide is
never run: ``call_decide`` is replaced by a stub that hands the harness's ``run_avmin`` a stand-in subprocess, which
writes a stand-in decision.json. Seconds of CPU.

    PY=D:/worldparts-data/mutation/venv-branch/Scripts/python.exe
    PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 PYTHONPATH=. $PY -B -P -m pytest tests/test_avmin_reported.py \\
        -q -p no:cacheprovider
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import pickle
import re
import shutil
import subprocess
import sys
import types

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUNNER = os.path.join(ROOT, "research", "avmin_reported.py")

spec = importlib.util.spec_from_file_location("avmin_reported_under_test", RUNNER)
AR = importlib.util.module_from_spec(spec)
spec.loader.exec_module(AR)
RK = AR.RK

K = 14002  # a dev-e2 k: F3/G-ind template j2 (a single fault on a fixed direct-on-line train)
E4_KS = [14002, 14011, 14000]
M1_KS = [14002, 14010]
SUB_KS = [14016, 14002]
LABELLER_DATA = "D:/worldparts-data/labeller"


def sha(path) -> str:
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


@pytest.fixture(scope="module", autouse=True)
def _cleanup_modules():
    yield
    for name in ("avmin_harness", "avmin_regrade_under_test"):
        sys.modules.pop(name, None)


# --------------------------------------------------------------------------------------------- the draw


@pytest.fixture(scope="module")
def dev_draw(tmp_path_factory):
    """k14002's first clean census attempt, pickled with its r1/ rendered by the generator's own writer (as a census
    draw folder holds them): <base>/src/F3_G-ind/k14002/a000/{task.pkl, r1/}."""
    if ROOT not in sys.path:
        sys.path.insert(0, ROOT)
    from generators.bundle import write_bundle
    from generators.cells import PUBLIC_SEED
    from generators.devset import ticket_options
    from generators.draws import Redraw, draw_task
    from generators.mutation import census_slot

    slot = census_slot(("F3", "G-ind"), K)
    for att in range(10):
        try:
            task = draw_task(slot, PUBLIC_SEED, "census", att)
            break
        except Redraw:
            continue
    base = tmp_path_factory.mktemp("draws")
    d = base / "src" / "F3_G-ind" / f"k{K:05d}" / f"a{att:03d}"
    d.mkdir(parents=True)
    with open(d / "task.pkl", "wb") as fh:
        pickle.dump(task, fh, protocol=pickle.HIGHEST_PROTOCOL)
    write_bundle(task, slot, slot.set, str(d / "r1"), 1, options=ticket_options(task))
    return d


def copy_draw(src, dst):
    shutil.copytree(src, dst)
    return dst


# ------------------------------------------------------------------------------------------- the stub decide


def stand_in_decision(gold):
    return dict(schema="avmin-decision/1", agentview_hash=AR.AGENTVIEW_HASH, decision="ACCEPT", reasons=[],
                readings={}, gold=gold, cost=dict(cpu_s=1.0, wall_s=1.0), fit_check=dict(T_fit=1.5, chi2_nu=1.0),
                t_fit=dict(applied=1.5, source="default"))


class StubDecide:
    """In place of call_decide: the harness's own run_avmin, with its subprocess replaced by a stand-in that records
    the command and writes a stand-in decision.json into the decide's --out folder."""

    def __init__(self, write=True, agentview_hash=None):
        self.cmds, self.write, self.hash = [], write, agentview_hash

    def __call__(self, H, item, out):
        stub = self

        def fake_run(cmd, cwd=None, env=None, capture_output=None, text=None, **kw):
            if "decide" not in cmd:  # the harness's git calls (git_head, code_provenance) run for real
                return subprocess.run(cmd, cwd=cwd, env=env, capture_output=capture_output, text=text, **kw)
            stub.cmds.append(dict(cmd=list(cmd), cwd=cwd, pythonpath=env.get("PYTHONPATH"), kw=kw))
            o = cmd[cmd.index("--out") + 1]
            with open(cmd[cmd.index("--gold") + 1], encoding="utf-8") as fh:
                gold = json.load(fh)
            if stub.write:
                os.makedirs(o, exist_ok=True)
                rec = stand_in_decision(gold)
                if stub.hash:
                    rec["agentview_hash"] = stub.hash
                rec["bundle"] = cmd[cmd.index("decide") + 1]
                with open(os.path.join(o, "decision.json"), "w", encoding="utf-8") as fh:
                    json.dump(rec, fh)
            return types.SimpleNamespace(returncode=0 if stub.write else 1, stdout="stand-in decide\n", stderr="")

        H.subprocess = types.SimpleNamespace(run=fake_run)
        return H.run_avmin(item, out, AR.DECIDE_EXTRA)


@pytest.fixture
def env(tmp_path, dev_draw, monkeypatch):
    h3b = tmp_path / "KLISTS-H3B.json"
    h3b.write_bytes(RK.fake_klists_bytes("klists-h3b", {"E4": E4_KS, "E2-M1": M1_KS}))
    sub = tmp_path / "SUBSAMPLE-H3A.json"
    sub.write_bytes(RK.fake_klists_bytes("subsample-h3a", {"E3-sub": SUB_KS}))
    e = types.SimpleNamespace(base=tmp_path, h3b=str(h3b), sub=str(sub), h3b_sha=sha(h3b), sub_sha=sha(sub),
                              draw=str(copy_draw(dev_draw, tmp_path / "src" / "F3_G-ind" / f"k{K:05d}" / "a000")),
                              data=str(tmp_path / "data"), fence=str(tmp_path / "labeller-dev"))
    e.test = dict(block=[14000, 14999], data_root=e.data, fence=[e.fence])
    e.stub = StubDecide()
    monkeypatch.setattr(AR, "call_decide", e.stub)
    return e


def argv(e, block="E4", k=K, draw=None, klists=None, digest=None, run="e4-test", extra=()):
    if klists is None:
        klists, digest_ = (e.sub, e.sub_sha) if block == "E3-sub" else (e.h3b, e.h3b_sha)
    else:
        digest_ = digest
    return ["--block", block, "--klists", klists, "--klists-sha256", digest or digest_, "--k", str(k),
            "--draw", draw or e.draw, "--run", run] + list(extra)


def written(e) -> list:
    return sorted(os.path.relpath(os.path.join(r, n), e.data).replace(os.sep, "/")
                  for r, ds, ns in os.walk(e.data) for n in ns + ds) if os.path.isdir(e.data) else []


@pytest.fixture
def no_harness(monkeypatch):
    """Refusal tests: the harness must never be loaded and no decide called."""

    def fail(*a, **k):
        raise AssertionError("the harness was loaded: a refusal did not happen")

    monkeypatch.setattr(AR, "prepare_harness", fail)
    monkeypatch.setattr(AR, "call_decide", fail)


def lines(path):
    with open(path, encoding="utf-8") as fh:
        return [json.loads(x) for x in fh if x.strip()]


# ------------------------------------------------------------------------------------------- the pins


def _git(*args):
    return subprocess.run(["git", "-C", ROOT, *args], capture_output=True, check=True).stdout


def test_the_pins_are_the_frozen_commits():
    """The harness's bytes, the code trees and agentview_hash are AV-min's frozen commit's (46a5e82)."""
    assert _git("rev-parse", "46a5e82").decode().strip() == AR.FROZEN_COMMIT
    assert hashlib.sha256(_git("show", f"{AR.FROZEN_COMMIT}:{AR.HARNESS_REL}")).hexdigest() == AR.HARNESS_SHA256
    for d, tree in AR.CODE_TREES.items():
        assert _git("rev-parse", f"{AR.FROZEN_COMMIT}:{d}").decode().strip() == tree
    assert AR.code_identity_errors(ROOT) == []
    assert AR.import_errors(ROOT) == []
    assert AR.agentview_hash_now() == AR.AGENTVIEW_HASH
    assert AR.DECIDE_EXTRA == ()  # every decide default: no --t-fit (R1 at 1.5), as the calibration
    assert set(AR.BLOCKS) == {"E3-sub", "E4", "E2-M1"} and set(AR.BLOCKS) < set(RK.REPORTED_BLOCKS)


def test_agentview_names_no_data_root():
    """A16 for the decide subprocess: AV-min itself names no data folder (it reads its bundle and gold arguments)."""
    for r, _, ns in os.walk(os.path.join(ROOT, "agentview")):
        for n in ns:
            if n.endswith(".py") or n.endswith(".json"):
                text = open(os.path.join(r, n), encoding="utf-8").read().lower()
                assert "worldparts-data" not in text and "labeller/" not in text and "labeller\\\\" not in text, n


# ------------------------------------------------------------------------------------------- refusals


def test_refusals_before_anything_is_loaded(env, no_harness, tmp_path, capsys):
    other = tmp_path / "other" / "F3_G-ind" / "k14011" / "a000"
    copy_draw(env.draw, other)
    bare = tmp_path / "bare" / f"k{K:05d}" / "a000"
    bare.mkdir(parents=True)
    shutil.copy(os.path.join(env.draw, "task.pkl"), bare / "task.pkl")
    old = tmp_path / "x" / "0bc65c2" / "F3_G-ind" / f"k{K:05d}" / "a000"
    copy_draw(env.draw, old)
    nopkl = tmp_path / "nopkl" / f"k{K:05d}" / "a000"
    nopkl.mkdir(parents=True)
    unnamed = tmp_path / "unnamed" / "a000"
    copy_draw(env.draw, unnamed)
    cases = [
        argv(env, digest="0" * 64),  # the k list's digest differs
        argv(env, k=14001),  # in the block, not in the E4 list
        argv(env, k=15000),  # outside every block
        argv(env, k=14011),  # in the list, but the draw path names 14002
        argv(env, k=14011, draw=str(other), extra=["--job", "k14002"]),  # the job names another k
        argv(env, draw=str(nopkl)),
        argv(env, draw=str(unnamed)),
        argv(env, block="E3-sub", draw=str(bare)),  # E3-sub without r1/
        argv(env, block="E3-sub", draw=str(old)),  # a 0bc65c2 draw
        argv(env, block="E2-M1"),  # not a mutation tree's clean/ or mut/
        argv(env, run="e4-k14002"),  # a run name naming a k
        argv(env, run="../e4"),
        argv(env) + ["--k", str(K)],  # an option twice
        argv(env)[:-2] + ["--run=e4-test"],
        argv(env) + ["--development"],  # the development switch with a block
        argv(env) + ["--expect-decision", env.h3b],  # development only
        argv(env, block="E2-M8"),  # stage 2
        argv(env, klists=env.sub, digest=env.sub_sha),  # a subsample file named as E4's list
    ]
    for a in cases:
        assert AR.main(a, _test=env.test) == RK.EXIT_REFUSED, a
    capsys.readouterr()
    for k in ("13122", "13500", "15000", "12000"):  # development k: 13000-13121 or 14000-14999 only
        dev = ["--development", "--k", k, "--draw", f"{env.draw}/k{k}.pkl", "--run", "dev"]
        assert AR.main(dev, _test=env.test) == RK.EXIT_REFUSED
        assert "a development k" in capsys.readouterr().err
    assert written(env) == []


def test_the_real_blocks_refuse_development_lists(env, no_harness):
    """Without the test switch the blocks are E3, E4 and E2: a list of dev-e2 k is refused as a whole."""
    assert AR.main(argv(env)) == RK.EXIT_REFUSED


def test_a_task_digest_that_differs_is_a_hash_mismatch(env, no_harness):
    assert AR.main(argv(env, extra=["--task-sha256", "0" * 64]), _test=env.test) == RK.EXIT_HASH
    assert written(env) == []


# --------------------------------------------------------------------------------------------- a run


def test_a_run_end_to_end(env):
    code = AR.main(argv(env, extra=["--task-sha256", sha(os.path.join(env.draw, "task.pkl"))]), _test=env.test)
    assert code == RK.EXIT_OK
    root = f"{env.data}/avmin/reported/e4-test"
    job = f"{root}/k{K:05d}"
    item = f"{job}/E4__k{K:05d}"
    for f in ("avmin_reported.jsonl", "results.jsonl", "bundle/r1/plant.md", "bundle/gold.json",
              "E4__k14002/decision.json", "E4__k14002/stdout.txt", "E4__k14002/run_provenance.json"):
        assert os.path.isfile(f"{job}/{f}"), f
    assert not os.path.exists(f"{root}/tmp") or not any(os.scandir(f"{root}/tmp"))  # the neutral copy is removed
    rec = lines(f"{job}/avmin_reported.jsonl")
    assert [x["event"] for x in rec] == ["start", "end"]
    s, e = rec
    assert s["block"] == "E4" and s["k"] == K and s["klist"]["sha256"] == env.h3b_sha and not s["development"]
    assert s["harness"]["replaced"] == list(AR.REPLACED) and s["harness"]["sha256"] == AR.HARNESS_SHA256
    assert s["frozen"]["agentview_hash_checked"] == AR.AGENTVIEW_HASH and s["decide"]["extra"] == []
    assert s["priority_class"] == (0x40 if os.name == "nt" else None)  # the runner at idle priority
    assert s["inputs"][RK.norm(os.path.join(env.draw, "task.pkl"))] == sha(os.path.join(env.draw, "task.pkl"))
    assert e["exit"] == 0 and e["results_written"] and e["render_check"]["match"] and e["task_unchanged"]
    assert e["fence_hits"] == [] and all(c["ok"] for c in e["guard_calls"]) and e["guard_calls"]
    assert "decision" not in json.dumps(e).lower().replace("decision.json", "")  # no finding in the run record
    # the decide: every default (no option after --out), the neutral copy under the run root, no k and no item name
    (c,) = env.stub.cmds
    cmd = c["cmd"]
    assert cmd[cmd.index("--out") + 2:] == [] and "--t-fit" not in cmd and cmd[cmd.index("--scope") + 1] == "F3/G-ind"
    b = RK.norm(cmd[cmd.index("decide") + 1])
    assert b.startswith(RK.norm(root) + "/tmp/") and not re.search(r"k\d", b[len(RK.norm(root)):])
    assert RK.norm(c["pythonpath"]) == RK.norm(ROOT) and c["kw"].get("creationflags") == 0x40  # idle priority
    row = lines(f"{job}/results.jsonl")[0]
    assert row["id"] == f"E4/k{K:05d}" and row["k"] == K and row["gold"]["tol_source"] == "harness_tol_floor"
    assert row["gate_lookup"]["mode"] == "off" and row["reported"]["klist_sha256"] == env.h3b_sha
    with open(f"{item}/decision.json", encoding="utf-8") as fh:
        gold = json.load(fh)["gold"]
    assert gold == {k: v for k, v in row["gold"].items() if k != "gate"}  # the gold AV-min was handed


def test_the_regrade_reads_a_job(env):
    """avmin_regrade.py --runs '<run>/k*' finds each job's row and decision.json (T_fit is applied there)."""
    assert AR.main(argv(env), _test=env.test) == RK.EXIT_OK
    saved = sys.modules.pop("avmin_harness", None)
    try:
        s = importlib.util.spec_from_file_location("avmin_regrade_under_test",
                                                   os.path.join(ROOT, "research", "avmin_regrade.py"))
        RG = importlib.util.module_from_spec(s)
        s.loader.exec_module(RG)
        found = RG.find_items([f"{env.data}/avmin/reported/e4-test/k*"])
    finally:
        sys.modules.pop("avmin_harness", None)
        if saved is not None:
            sys.modules["avmin_harness"] = saved
    assert [(i, k, run) for i, k, run, _ in found] == [(f"E4/k{K:05d}", K, f"k{K:05d}")]
    assert os.path.isfile(found[0][3])


def test_a_finished_job_is_not_rerun_and_an_unfinished_one_is_kept_aside(env):
    assert AR.main(argv(env), _test=env.test) == RK.EXIT_OK
    assert AR.main(argv(env), _test=env.test) == RK.EXIT_REFUSED  # results.jsonl: finished
    job = f"{env.data}/avmin/reported/e4-test/k{K:05d}"
    os.remove(f"{job}/results.jsonl")
    assert AR.main(argv(env), _test=env.test) == RK.EXIT_OK
    assert os.path.isfile(f"{env.data}/avmin/reported/e4-test/superseded/k{K:05d}/avmin_reported.jsonl")


def test_no_record_leaves_the_job_rerunnable(env, monkeypatch):
    monkeypatch.setattr(AR, "call_decide", StubDecide(write=False))
    assert AR.main(argv(env), _test=env.test) == AR.EXIT_NO_RECORD
    job = f"{env.data}/avmin/reported/e4-test/k{K:05d}"
    assert not os.path.exists(f"{job}/results.jsonl") and lines(f"{job}/avmin_reported.jsonl")[-1]["exit"] == 4


def test_a_decision_of_another_agentview_is_a_hash_mismatch(env, monkeypatch):
    monkeypatch.setattr(AR, "call_decide", StubDecide(agentview_hash="1" * 64))
    assert AR.main(argv(env), _test=env.test) == RK.EXIT_HASH
    assert not os.path.exists(f"{env.data}/avmin/reported/e4-test/k{K:05d}/results.jsonl")


def test_the_render_must_equal_the_draw_r1(env):
    p = os.path.join(env.draw, "r1", "plant.md")
    with open(p, "ab") as fh:
        fh.write(b"\n")
    assert AR.main(argv(env), _test=env.test) == RK.EXIT_HASH
    assert env.stub.cmds == []  # no decide
    e = lines(f"{env.data}/avmin/reported/e4-test/k{K:05d}/avmin_reported.jsonl")[-1]
    assert e["exit"] == RK.EXIT_HASH and "plant.md" in e["outcome"]


def test_e3_sub_and_e2_m1(env, tmp_path):
    assert AR.main(argv(env, block="E3-sub", run="e3-test"), _test=env.test) == RK.EXIT_OK
    assert os.path.isfile(f"{env.data}/avmin/reported/e3-test/k{K:05d}/E3-sub__k{K:05d}/decision.json")
    tree = tmp_path / "mut" / "F3_G-ind" / f"k{K}" / "a000"
    copy_draw(env.draw, tree / "clean")
    copy_draw(env.draw, tree / "mut")
    for v in ("mut", "clean"):
        assert AR.main(argv(env, block="E2-M1", draw=str(tree / v), run="e2-test"), _test=env.test) == RK.EXIT_OK
    job = f"{env.data}/avmin/reported/e2-test/k{K:05d}.mut"
    s, e = lines(f"{job}/avmin_reported.jsonl")
    assert s["draw"]["variant"] == "mut" and s["draw"]["twin"] == RK.norm(tree / "clean" / "task.pkl")
    assert s["draw"]["twin_sha256"] == sha(tree / "clean" / "task.pkl") and e["gold_twin_equals_own"] is True
    assert lines(f"{job}/results.jsonl")[0]["id"] == f"E2-M1/k{K:05d}/mut"
    assert os.path.isfile(f"{env.data}/avmin/reported/e2-test/k{K:05d}.clean/E2-M1__k{K:05d}__clean/decision.json")
    os.remove(tree / "clean" / "task.pkl")
    assert AR.main(argv(env, block="E2-M1", draw=str(tree / "mut"), run="e2-test2"), _test=env.test) == \
        RK.EXIT_REFUSED  # a mutated draw without its twin


def test_the_development_switch(env, tmp_path):
    expect = tmp_path / "old" / "decision.json"
    expect.parent.mkdir()
    rec = stand_in_decision({"label": "x"})
    expect.write_text(json.dumps(rec), encoding="utf-8")
    dev = ["--development", "--k", str(K), "--draw", env.draw, "--run", "a14-dev", "--expect-decision", str(expect)]
    assert AR.main(dev, _test=env.test) == RK.EXIT_OK
    job = f"{env.data}/avmin/runs/a14-dev/k{K:05d}"
    assert os.path.isfile(f"{job}/dev__k{K:05d}/decision.json") and not os.path.exists(f"{env.data}/avmin/reported")
    rep = json.load(open(f"{job}/reproduction.json", encoding="utf-8"))
    assert {d["path"] for d in rep["paths"]} == {"/bundle"} and rep["expected_sha256"] == sha(expect)
    assert rep["new_sha256"] == sha(f"{job}/dev__k{K:05d}/decision.json")
    assert [d["path"] for d in rep["other"]] and not rep["reproduces"]  # the stand-in golds differ
    assert not any(d["path"].startswith("/harness_code") for d in rep["other"])  # the file as written is compared
    assert all(d["path"].startswith("/gold/") for d in rep["other"])  # only the stand-in gold differs
    s = lines(f"{job}/avmin_reported.jsonl")[0]
    assert s["development"] and s["block"] == "development" and s["klist"] is None


# ------------------------------------------------------------------------------------- A16: the labeller fence


_SEEN = dict(on=False, paths=[])


def _recorder(event, args):
    if _SEEN["on"] and event in ("open", "os.listdir", "os.scandir", "glob.glob", "glob.glob/2") and args:
        a = args[0]
        if a is not None and not isinstance(a, int):
            with_text = os.fsdecode(a)
            _SEEN["paths"].append(RK.norm(with_text))


sys.addaudithook(_recorder)


def labeller_paths(paths, extra=()):
    roots = [RK.norm(LABELLER_DATA)] + [RK.norm(x) for x in extra]
    return [p for p in paths if any(p == r or p.startswith(r + "/") for r in roots) or "/labeller/" in p]


def test_a16_no_reported_call_opens_a_labeller_path(env, tmp_path):
    """Every path a reported AV-min call opens, lists or globs in this process (render, gold, neutral copy, decide
    stub, results): none is labeller output. This test fails if the runner, or the harness code it runs, reads one."""
    tree = tmp_path / "mut" / "F3_G-ind" / f"k{K}" / "a000"
    copy_draw(env.draw, tree / "clean")
    copy_draw(env.draw, tree / "mut")
    calls = [(argv(env), env.test), (argv(env, block="E2-M1", draw=str(tree / "mut"), run="e2-test"), env.test),
             (["--development", "--k", str(K), "--draw", env.draw, "--run", "a14-dev"], env.test)]
    for a, t in calls:
        _SEEN.update(on=True, paths=[])
        try:
            assert AR.main(a, _test=t) == RK.EXIT_OK
        finally:
            _SEEN["on"] = False
        assert _SEEN["paths"], "the recorder saw nothing"
        assert labeller_paths(_SEEN["paths"], [env.fence]) == []


def test_a16_the_harness_paths_that_read_labeller_folders_are_replaced(env, tmp_path):
    H = AR.prepare_harness(str(tmp_path / "root"), K, os.path.join(env.draw, "task.pkl"), "0" * 64, [])
    assert H.LABELLER_RUNS == ()
    for fn, args in ((H.labeller_classes, ()), (H.compare, ({"id": "x"},)), (H.gate_root, ())):
        with pytest.raises(RK.Refused, match="A16"):
            fn(*args)
    assert "labeller_classes" in AR.REPLACED and "compare" in AR.REPLACED and "LABELLER_RUNS" in AR.REPLACED


def test_a16_the_fence_and_the_recorder_catch_a_labeller_read(env, monkeypatch, tmp_path):
    """The check above is not vacuous: a runner that called the harness's own labeller_classes (on a stand-in
    labeller folder inside the fence) is refused, exit 2, before the file is opened, and the recorder sees the path."""
    lab = tmp_path / "labeller-dev" / "runs" / "dev-review"
    lab.mkdir(parents=True)
    (lab / "records.jsonl").write_text('{"draw": {"id": "x"}, "settings": {}}\n', encoding="utf-8")
    original = importlib.util.spec_from_file_location("avmin_harness_original", os.path.join(ROOT, AR.HARNESS_REL))
    O = importlib.util.module_from_spec(original)
    original.loader.exec_module(O)
    O.LABELLER_RUNS = (str(lab),)
    stub = env.stub

    def leaky(H, item, out):
        O.labeller_classes()  # what the harness's compare() does for a run 1 row
        return stub(H, item, out)

    monkeypatch.setattr(AR, "call_decide", leaky)
    _SEEN.update(on=True, paths=[])
    try:
        code = AR.main(argv(env), _test=env.test)
    finally:
        _SEEN["on"] = False
    assert code == RK.EXIT_REFUSED and stub.cmds == []
    assert labeller_paths(_SEEN["paths"], [env.fence]) == [RK.norm(lab / "records.jsonl")]
    e = lines(f"{env.data}/avmin/reported/e4-test/k{K:05d}/avmin_reported.jsonl")[-1]
    assert e["fence_hits"] == [dict(event="open", path=RK.norm(lab / "records.jsonl"))] and "A16" in e["outcome"]
    assert not os.path.exists(f"{env.data}/avmin/reported/e4-test/k{K:05d}/results.jsonl")
    with AR.fenced([RK.norm(LABELLER_DATA)]):  # the real labeller root: refused before anything is opened
        with pytest.raises(AR.LabellerFenced):
            open(f"{LABELLER_DATA}/runs/no-such-run/records.jsonl", encoding="utf-8")
        with pytest.raises(AR.LabellerFenced):
            os.listdir(LABELLER_DATA)
    open(lab / "records.jsonl", encoding="utf-8").close()  # disarmed outside a call


# ----------------------------------------------------------------------------------------------- the guards


def test_the_replaced_guards(env, tmp_path):
    pk = os.path.join(env.draw, "task.pkl")
    calls = []
    H = AR.prepare_harness(str(tmp_path / "root"), K, pk, sha(pk), calls)
    assert H.check_k(K) == K and H.check_pickle(pk, K) == K
    for bad in ((14011,), (K, True), (K, False, True), ("x",)):
        with pytest.raises(H.SeedRefused):
            H.check_k(*bad)
    other = tmp_path / "k14002.pkl"
    shutil.copy(pk, other)
    with pytest.raises(H.SeedRefused):
        H.check_pickle(str(other), K)  # the same bytes, another file
    with pytest.raises(H.SeedRefused):
        H.check_pickle(pk, K, calibration=True)
    # check_k; check_pickle and its check_k; four refused check_k; check_pickle (refused) after its check_k (ok);
    # check_pickle and its check_k, both refused (calibration)
    assert [c["ok"] for c in calls] == [True, True, True, False, False, False, False, False, True, False, False]
    H2 = AR.prepare_harness(str(tmp_path / "root"), K, pk, "0" * 64, [])
    with pytest.raises(H2.SeedRefused, match="changed since"):
        H2.check_pickle(pk, K)
    assert H.DATA == str(tmp_path / "root").replace(os.sep, "/")  # forward slashes, as the harness compares them
    H.render_pickle(pk, K, str(tmp_path / "root" / "bundle"))  # a backslash path under the root is accepted
    with pytest.raises(RuntimeError):
        H.check_out(str(tmp_path / "elsewhere"))  # the harness's own write guard, on the run root


# --------------------------------------------------------------------------------------------- the comparison


def test_decision_diff():
    old = dict(decision="ACCEPT", reasons=[], bundle="D:/a/b", gold_file="D:/a/g/gold.json", budget_cpu_s=2700,
               cost=dict(cpu_s=1.0, stage_cpu_s=dict(none=0.5), simulations=10, peak_rss_mb=260.0),
               steps=[dict(step=0, cpu_s=0.1)], best=dict(id="w", chi2=1.0))
    new = json.loads(json.dumps(old))
    new.update(bundle="D:/c/b", gold_file="D:/c/g/gold.json")
    new["cost"].update(cpu_s=2.0, stage_cpu_s=dict(none=0.7), peak_rss_mb=265.9)
    new["steps"][0]["cpu_s"] = 0.2
    d = AR.decision_diff(old, new)
    assert d["reproduces"] and {x["path"] for x in d["paths"]} == {"/bundle", "/gold_file"}
    assert {x["path"] for x in d["timing"]} == {"/cost/cpu_s", "/cost/stage_cpu_s/none", "/steps[0]/cpu_s",
                                                "/cost/peak_rss_mb"}
    for change in (dict(decision="REJECT"), dict(budget_cpu_s=900), dict(best=dict(id="w", chi2=1.0000001)),
                   dict(cost=dict(cpu_s=1.0, stage_cpu_s=dict(none=0.5), simulations=11)), dict(extra=1)):
        n2 = dict(json.loads(json.dumps(old)), **change)
        assert not AR.decision_diff(old, n2)["reproduces"], change
