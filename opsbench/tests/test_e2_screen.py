"""Tests of research/e2_screen.py (H3B-WORKPLAN E2d): H3a's acceptance screen on E2's draws, from the HEAD export.

Development k only, through the test switch (``main(argv, _test=...)``): fake k lists of dev-e2 k and the stand-in
export of tests/test_e2_reported.py (its fixtures). The E2 draws are written by research/e2_reported.py with its
mutation_draw stub (fake pickles). e3_gate_run.py is loaded from its pinned bytes; ``import_code`` (census_x and
import_export), ``load_task`` (the unpickling) and ``call_screen`` (the screen itself) are replaced by stubs, and
``call_screen``'s own order of calls is tested on a stand-in of e3_gate_run. Nothing is screened: a screen costs
minutes (the pilot: 434 CPU-s). Seconds of CPU.

    PY=D:/worldparts-data/mutation/venv-branch/Scripts/python.exe
    PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 PYTHONPATH=. $PY -B -P -m pytest tests/test_e2_screen.py \\
        -q -p no:cacheprovider
"""

from __future__ import annotations

import collections
import importlib.util
import io
import json
import os
import re
import subprocess
import sys
import tarfile
import types

import pytest
from test_e2_reported import StubDraw, _git, export_template, isolated_imports, lines, sha  # noqa: F401

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
spec = importlib.util.spec_from_file_location("e2_screen_under_test", os.path.join(ROOT, "research", "e2_screen.py"))
ES = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ES)
E2 = ES.E2R
RK = ES.RK

K = 14002
M1_KS = [14002, 14010]
# paper/h3b/outcomes.py (research branch claude/h3b-analysis, 82ddde8): how e2_analysis.py reads a screen row's id
K_RE = re.compile(r"(?:^|[/\\_])k(\d+)(?=$|[/\\_.])")
OP_RE = re.compile(r"(?:^|[/\\])(clean|M1b|M1|M8)(?:_([0-9]+(?:\.[0-9]+)?))?(?:\.pkl)?$")
INFO = dict(src="SRC", commit="6613304b25cc7ddd1023aece932069157ad4f946", version="6613304", code="CODE",
            validation="VAL", opsim="OPSIM", seqval_code_hash_full="d8cb15a3", libraries=dict(numpy="x"))


def fake_task():
    f = types.SimpleNamespace(name="worn_pump", target="TP1", magnitude=0.1, mode="step", sign=1, t_start=0.0,
                              beta=None)
    return types.SimpleNamespace(task_id="F3-test-1", generator="G-ind", archetype="train", stratum="single",
                                 faults=[f])


class StubScreen:
    """In place of call_screen: what the screen gives back (a verdict, the proxy), printed noise for console.txt, and
    on request a write into the export, an identity mismatch or a crash."""

    def __init__(self, accepted=True, write_export=None, mismatch=False, crash=False):
        self.accepted, self.write_export, self.mismatch, self.crash, self.calls = (accepted, write_export, mismatch,
                                                                                  crash, [])

    def __call__(self, g, out, src, pk, dinfo, task, tag):
        self.calls.append(dict(out=out, src=src, pk=pk, dinfo=dinfo, tag=tag, cwd=os.getcwd()))
        print("the gate code prints this", flush=True)
        if self.write_export:
            with open(self.write_export, "w", encoding="utf-8") as fh:
                fh.write("{}")
        if self.mismatch:
            raise g.Mismatch("a checkpoint of another draw")
        if self.crash:
            raise RuntimeError("a crash in the screen")
        os.chdir(out)  # as redirect_writes does: the wrapper restores the working folder
        rej = [] if self.accepted else [["asimov", "oracle", "gray: air_entrainment@TP1 (2.25)"]]
        return dict(result=dict(stage="screen", verdict="accept" if self.accepted else "reject",
                                accepted=self.accepted, screen=dict(label="identified"), screen_rejections=rej,
                                screen_seconds=dict(cpu_s=1.0, wall_s=1.0)),
                    redirect=dict(cwd=out), cpu_s=2.5, cpu_parts_s=dict(screen=2.0), code_hash_checkpoint="c0de",
                    proxy=dict(fitcheck_proxy=1.0386, truth="worn_pump@TP1", truth_asimov_chi2=50.56, truth_dof=1311))


@pytest.fixture
def env(tmp_path, export_template, isolated_imports, monkeypatch):  # noqa: F811
    src = tmp_path / "src-fake"
    src.mkdir()
    with tarfile.open(fileobj=io.BytesIO(_git(export_template["repo"], "archive", "--format=tar", "HEAD"))) as tf:
        tf.extractall(src, filter="data")
    (src / ".census-commit").write_text(export_template["commit"] + "\n", encoding="ascii")
    h3b = tmp_path / "KLISTS-H3B.json"
    h3b.write_bytes(RK.fake_klists_bytes("klists-h3b", {"E2-M1": M1_KS}))
    e = types.SimpleNamespace(base=tmp_path, h3b=str(h3b), h3b_sha=sha(h3b), src=str(src), data=str(tmp_path / "data"))
    e.test = dict(block=[14000, 14999], data_root=e.data, export=dict(export_template, src=e.src))
    monkeypatch.setattr(E2, "call_mutation_draw", StubDraw())
    for k in M1_KS:  # the E2 run these tests read: M1 at 2 Hz on both listed k
        assert E2.main(["--block", "E2-M1", "--klists", e.h3b, "--klists-sha256", e.h3b_sha, "--k", str(k), "--op",
                        "M1:2", "--run", "e2-m1-2hz"], _test=e.test) == RK.EXIT_OK
    e.e2 = f"{e.data}/mutation/reported/e2-m1-2hz"
    e.mut = f"{e.e2}/k{K:05d}/draw/F3_G-ind/k{K}/a000/mut"
    e.clean = f"{e.e2}/k{K:05d}/draw/F3_G-ind/k{K}/a000/clean"
    e.stub = StubScreen()
    e.imports = []
    monkeypatch.setattr(ES, "call_screen", e.stub)
    monkeypatch.setattr(ES, "import_code", lambda g, s: e.imports.append(s) or dict(INFO, src=RK.norm(s)))
    monkeypatch.setattr(ES, "load_task", lambda data: fake_task())
    return e


def argv(e, k=K, draw=None, run="e2-screen-m1-2hz", digest=None, klists=None, extra=()):
    return ["--block", "E2-M1", "--klists", klists or e.h3b, "--klists-sha256", digest or e.h3b_sha, "--k", str(k),
            "--draw", draw or e.mut, "--run", run] + list(extra)


@pytest.fixture
def no_screen(monkeypatch):
    def fail(*a, **k):
        raise AssertionError("the screen's code was loaded: a refusal did not happen")

    for name in ("load_screen_code", "import_code", "call_screen"):
        monkeypatch.setattr(ES, name, fail)


def written(e, run="e2-screen-m1-2hz") -> list:
    root = f"{e.data}/mutation/reported/{run}"
    return sorted(os.listdir(root)) if os.path.isdir(root) else []


# ------------------------------------------------------------------------------------------------ the pins


def test_the_pins():
    for path, want in ((ES.E3_GATE_RUN, ES.E3_GATE_RUN_SHA256), (ES.CENSUS_REPORTED, ES.CENSUS_REPORTED_SHA256)):
        assert sha(path) == want
        rel = os.path.relpath(path, ROOT).replace(os.sep, "/")
        out = subprocess.run(["git", "-C", ROOT, "show", f"HEAD:{rel}"], capture_output=True, check=True).stdout
        assert RK.sha_bytes(out) == want  # the committed bytes, the ones H3a froze
    g = ES.load_screen_code()
    assert g.__name__ == "e3_gate_run" and RK.norm(g.CR.__file__) == RK.norm(ES.CENSUS_REPORTED)
    assert ES.HEAD in g.CODE_HASH and g.SCREEN_STAGE == "screen"
    for name in ES.CALLED:  # every function the wrapper calls is e3_gate_run's own
        obj = g
        for part in name.split("."):
            obj = getattr(obj, part)
        assert callable(obj), name
    assert g.CR.CENSUS_X_SHA256 == ES.EC.CENSUS_X_SHA256  # the census code of record, as E2e pins it


def test_a_frozen_file_that_is_not_its_pin_is_a_hash_mismatch(env, monkeypatch, capsys):
    monkeypatch.setattr(ES, "E3_GATE_RUN_SHA256", "0" * 64)
    assert ES.main(argv(env), _test=env.test) == RK.EXIT_HASH
    assert "e3_gate_run.py: SHA-256" in capsys.readouterr().err and written(env) == []


# ---------------------------------------------------------------------------------------------- refusals


def test_refusals_before_anything_is_loaded(env, no_screen, tmp_path, capsys):
    other = tmp_path / "KLISTS-other.json"
    other.write_bytes(RK.fake_klists_bytes("klists-h3b", {"E2-M1": M1_KS + [14018]}))
    cases = [
        argv(env, digest="0" * 64),
        argv(env, k=14018),  # not in the list
        argv(env, k=14010),  # in the list; the draw names 14002
        argv(env, draw=f"{env.e2}/k{K:05d}/draw/F3_G-ind/k{K}/a000"),  # not a clean/ or mut/ folder
        argv(env, draw=f"{env.e2}/k{K:05d}/draw/F3_G-ind/k{K}/a000/other"),
        argv(env, klists=str(other), digest=sha(other)),  # the E2 run read another k list
        argv(env, run="k14002"),
        argv(env, run="e2-m1-2hz"),  # the E2 run itself
        argv(env, extra=["--job", "k14010.mut"]),
        argv(env, extra=["--job", "../x"]),
        argv(env) + ["--development"],
        argv(env) + ["--k", str(K)],
        [f"--k={K}"] + argv(env)[2:],
    ]
    for a in cases:
        assert ES.main(a, _test=env.test) == RK.EXIT_REFUSED, a
    capsys.readouterr()
    assert ES.main(["--development", "--k", str(K), "--draw", env.mut, "--run", "dev"], _test=env.test) == \
        RK.EXIT_REFUSED  # a reported E2 run's draw is no development draw
    assert "differs in ['block', 'development', 'klist_sha256']" in capsys.readouterr().err
    assert ES.main(["--development", "--k", "13999", "--draw", env.mut, "--run", "dev"], _test=env.test) == \
        RK.EXIT_REFUSED
    os.remove(f"{env.e2}/e2_run.json")
    assert ES.main(argv(env), _test=env.test) == RK.EXIT_REFUSED  # no E2 run pin
    assert written(env) == []


def test_a_task_digest_that_differs_is_a_hash_mismatch(env, no_screen):
    assert ES.main(argv(env, extra=["--task-sha256", "0" * 64]), _test=env.test) == RK.EXIT_HASH


# ------------------------------------------------------------------------------------------------- a run


def test_a_run_end_to_end(env, capsys):
    before = {f: sha(os.path.join(env.mut, f)) for f in ("task.pkl", "SHA256SUMS", "mutation.json")}
    cwd = os.getcwd()
    assert ES.main(argv(env, extra=["--task-sha256", before["task.pkl"]]), _test=env.test) == RK.EXIT_OK
    assert os.getcwd() == cwd  # the working folder is restored
    out = capsys.readouterr().out
    assert out.startswith("e2_screen: E2-M1 k14002 mut") and "accept" not in out and "gate code" not in out
    root = f"{env.data}/mutation/reported/e2-screen-m1-2hz"
    job = f"{root}/k{K:05d}.mut"
    (call,) = env.stub.calls
    assert RK.norm(call["out"]) == RK.norm(job) and call["src"] == env.src and env.imports == [env.src]
    assert RK.norm(call["pk"]) == RK.norm(f"{job}/draw/k{K}.pkl") and sha(call["pk"]) == before["task.pkl"]
    di = json.load(open(f"{job}/draw/draw.json", encoding="utf-8"))
    assert di == json.loads(json.dumps(call["dinfo"])) and di["pickle_sha256"] == before["task.pkl"]
    assert di["attempt"] == 0 and di["faults"][0]["name"] == "worn_pump" and di["e2"]["op"] == "M1:2"
    assert di["e2"]["variant"] == "mut" and di["e2"]["run"] == RK.norm(env.e2)
    assert {f: sha(os.path.join(env.mut, f)) for f in before} == before  # the E2 draw is never written
    assert "the gate code prints this" in open(f"{job}/console.txt", encoding="utf-8").read()
    s, e = lines(f"{job}/e2_screen.jsonl")
    assert s["screen"]["sha256"] == ES.E3_GATE_RUN_SHA256 and s["screen"]["replaced"] == []
    assert s["screen"]["called"] == list(ES.CALLED) and s["screen"]["import_export"]["version"] == "6613304"
    assert s["draw"]["e2_pin"]["op"] == "M1:2" and s["draw"]["variant"] == "mut" and s["export"]["blobs_checked"] == 5
    assert e["exit"] == 0 and e["export_unchanged"] and e["task_unchanged"] and e["export_writes"] == []
    assert e["screen_line"]["sha256"] == sha(f"{job}/screen.jsonl") and e["summary_json"]["sha256"] == sha(
        f"{job}/summary.json")
    assert "accept" not in json.dumps(e)  # the record holds no verdict
    (ln,) = lines(f"{job}/screen.jsonl")
    assert ln["schema"] == ES.LINE_SCHEMA and ln["id"] == "k14002/M1_2" and ln["k"] == K and ln["variant"] == "mut"
    assert ln["op"] == "M1" and ln["dose"] == 2.0 and ln["accepted"] is True and ln["rejections"] == []
    assert ln["fitcheck_proxy"] == 1.0386 and ln["task_sha256"] == before["task.pkl"] and ln["run"] == \
        "e2-screen-m1-2hz"
    assert int(K_RE.findall(ln["id"])[-1]) == K and OP_RE.search(ln["id"]).groups() == ("M1", "2")
    summ = json.load(open(f"{job}/summary.json", encoding="utf-8"))
    assert summ["stage"] == "screen" and summ["result"]["verdict"] == "accept" and summ["version"] == "6613304"
    pin = json.load(open(f"{root}/e2_screen_run.json", encoding="utf-8"))
    assert pin["e2_run"] == RK.norm(env.e2) and pin["e2_op"] == "M1:2"
    assert pin["e3_gate_run_sha256"] == ES.E3_GATE_RUN_SHA256
    # the clean twin, rejected this time, in a run of its own
    env.stub.accepted = False
    assert ES.main(argv(env, draw=env.clean, run="e2-screen-clean"), _test=env.test) == RK.EXIT_OK
    (ln,) = lines(f"{env.data}/mutation/reported/e2-screen-clean/k{K:05d}.clean/screen.jsonl")
    assert ln["id"] == "k14002/clean" and ln["op"] is None and ln["dose"] is None and ln["accepted"] is False
    assert ln["verdict"] == "reject" and ln["rejections"][0][0] == "asimov" and ln["e2_op"] == "M1:2"
    assert OP_RE.search(ln["id"]).groups() == ("clean", None)
    assert ES.main(argv(env), _test=env.test) == RK.EXIT_REFUSED  # finished


def test_an_unfinished_job_is_kept_aside(env):
    job = f"{env.data}/mutation/reported/e2-screen-m1-2hz/k{K:05d}.mut"
    env.stub.crash = True
    with pytest.raises(RuntimeError):
        ES.main(argv(env), _test=env.test)
    assert lines(f"{job}/e2_screen.jsonl")[-1]["exit"] == RK.EXIT_CRASH and not os.path.exists(f"{job}/screen.jsonl")
    env.stub.crash = False
    assert ES.main(argv(env), _test=env.test) == RK.EXIT_OK
    assert os.path.isdir(f"{env.data}/mutation/reported/e2-screen-m1-2hz/superseded/k{K:05d}.mut")


def test_the_export_is_read_only(env):
    target = os.path.join(env.src, "validation", "written.json")
    env.stub.write_export = target
    assert ES.main(argv(env), _test=env.test) == RK.EXIT_REFUSED and not os.path.exists(target)
    job = f"{env.data}/mutation/reported/e2-screen-m1-2hz/k{K:05d}.mut"
    e = lines(f"{job}/e2_screen.jsonl")[-1]
    assert e["exit"] == RK.EXIT_REFUSED and e["export_writes"] and not os.path.exists(f"{job}/screen.jsonl")


def test_a_checkpoint_mismatch_is_exit_3(env):
    env.stub.mismatch = True
    assert ES.main(argv(env), _test=env.test) == RK.EXIT_HASH
    job = f"{env.data}/mutation/reported/e2-screen-m1-2hz/k{K:05d}.mut"
    assert lines(f"{job}/e2_screen.jsonl")[-1]["exit"] == RK.EXIT_HASH and not os.path.exists(f"{job}/screen.jsonl")


def test_a_run_reads_one_e2_run(env):
    assert ES.main(argv(env), _test=env.test) == RK.EXIT_OK
    assert E2.main(["--block", "E2-M1", "--klists", env.h3b, "--klists-sha256", env.h3b_sha, "--k", "14010", "--op",
                    "M1b:2", "--run", "e2-m1b-2hz"], _test=env.test) == RK.EXIT_OK
    other = f"{env.data}/mutation/reported/e2-m1b-2hz/k14010/draw/F3_G-ind/k14010/a000/mut"
    assert ES.main(argv(env, k=14010, draw=other), _test=env.test) == RK.EXIT_REFUSED  # pinned to e2-m1-2hz
    assert ES.main(argv(env, k=14010, draw=other, run="e2-screen-m1b-2hz"), _test=env.test) == RK.EXIT_OK
    (ln,) = lines(f"{env.data}/mutation/reported/e2-screen-m1b-2hz/k14010.mut/screen.jsonl")
    assert ln["id"] == "k14010/M1b_2" and ln["op"] == "M1b"


def test_collect(env, capsys):
    for k in M1_KS:
        assert ES.main(argv(env, k=k, draw=f"{env.e2}/k{k:05d}/draw/F3_G-ind/k{k}/a000/mut"), _test=env.test) == 0
    capsys.readouterr()
    assert ES.main(["collect", "--run", "e2-screen-m1-2hz"], _test=env.test) == RK.EXIT_OK
    root = f"{env.data}/mutation/reported/e2-screen-m1-2hz"
    got = lines(f"{root}/screens.jsonl")
    assert [x["k"] for x in got] == M1_KS and "2 lines from 2 finished jobs" in capsys.readouterr().out
    with open(f"{root}/k14010.mut/screen.jsonl", "a", encoding="utf-8") as fh:
        fh.write("{}\n")
    assert ES.main(["collect", "--run", "e2-screen-m1-2hz"], _test=env.test) == RK.EXIT_HASH
    assert [x["k"] for x in lines(f"{root}/screens.jsonl")] == [K]
    for bad in (["collect", "--run", "k14002"], ["collect", "--run", "nothing-here"], ["collect"]):
        assert ES.main(bad, _test=env.test) == RK.EXIT_REFUSED


def test_the_development_switch(env):
    assert E2.main(["--development", "--k", str(K), "--op", "M1:1", "--run", "e2c-dev"], _test=env.test) == RK.EXIT_OK
    draw = f"{env.data}/mutation/dev-e2/e2c-dev/k{K:05d}/draw/F3_G-ind/k{K}/a000/mut"
    assert ES.main(["--development", "--k", str(K), "--draw", draw, "--run", "e2d-dev"], _test=env.test) == RK.EXIT_OK
    assert os.path.isfile(f"{env.data}/mutation/dev-e2/e2d-dev/k{K:05d}.mut/screen.jsonl")
    assert ES.main(["collect", "--development", "--run", "e2d-dev"], _test=env.test) == RK.EXIT_OK
    assert ES.main(argv(env, draw=draw), _test=env.test) == RK.EXIT_REFUSED  # a development draw in a real run


# ------------------------------------------------------------------------------------ the screen's own calls


class FakeCk:
    def __init__(self, files):
        self.files = files

    def has(self, name):
        return name in self.files

    def load(self, name):
        return self.files[name]


def test_call_screen_runs_h3as_screen_in_its_order(tmp_path, monkeypatch):
    calls = []
    Hyp = collections.namedtuple("Hyp", "label")  # hashable, as validation.engine's Hyp
    truth = Hyp("worn_pump@TP1")
    fit = types.SimpleNamespace(chi2=50.561513013438095, dof=1311)  # the pilot's k10002 clean twin
    ck = FakeCk({"f3_setup.pkl": dict(truth=truth), "f3_fits.pkl": {truth: (fit, None)}})

    class Account:
        def __init__(self, path, state):
            calls.append(("Account", os.path.basename(path)))
            self.parts = {}

        def save(self, **kw):
            calls.append(("save", kw.get("phase")))

        def begin(self, part):
            calls.append(("begin", part))

        def total(self):
            return 7.0

    g = types.SimpleNamespace(
        Log=lambda path: calls.append(("Log", os.path.basename(path))) or (lambda *a: None),
        redirect_writes=lambda out, src, log: calls.append(("redirect_writes", src)) or dict(cwd=out),
        Account=Account,
        prepare_checkpoint=lambda out, pk, info, seed, wait, log: calls.append(
            ("prepare_checkpoint", seed, wait, info["pickle_sha256"])) or (ck, None),
        make_runner=lambda acct: calls.append(("make_runner",)) or "RT",
        stage_screen=lambda rt, c, task, tag, log: calls.append(("stage_screen", rt, c is ck, tag)) or dict(
            verdict="accept", accepted=True, screen_rejections=[]),
        jload=lambda path, default=None: dict(code="c0de"))
    sched = types.ModuleType("generators.scheduler")
    sched.idle_priority = lambda: calls.append(("idle_priority",))
    monkeypatch.setitem(sys.modules, "generators.scheduler", sched)
    res = ES.call_screen(g, str(tmp_path), "SRC", "PK", dict(pickle_sha256="ab"), object(), "tag")
    assert [c[0] for c in calls] == ["Log", "redirect_writes", "idle_priority", "Account", "save",
                                     "prepare_checkpoint", "begin", "make_runner", "stage_screen", "begin", "save"]
    assert ("prepare_checkpoint", None, 0.0, "ab") in calls and ("stage_screen", "RT", True, "tag") in calls
    assert res["cpu_s"] == 7.0 and res["code_hash_checkpoint"] == "c0de"
    assert abs(res["proxy"]["fitcheck_proxy"] - 1.0385671342589153) < 1e-12  # the pilot's screens.jsonl value
    assert res["proxy"]["truth"] == "worn_pump@TP1" and res["proxy"]["truth_dof"] == 1311


def test_fit_proxy_without_fits():
    none = dict(fitcheck_proxy=None, truth=None, truth_asimov_chi2=None, truth_dof=None)
    assert ES.fit_proxy(FakeCk({})) == none  # a transmitter_range rejection: no fit made
    assert ES.fit_proxy(FakeCk({"f3_setup.pkl": dict(range=["x"]), "f3_fits.pkl": {}})) == none
    fit = types.SimpleNamespace(chi2=3.0, dof=0)
    got = ES.fit_proxy(FakeCk({"f3_setup.pkl": dict(truth="none"), "f3_fits.pkl": {"none": (fit, None)}}))
    assert got["fitcheck_proxy"] == 4.0 and got["truth"] == "none"  # max(dof, 1), as the pilot


def test_import_code_turns_h3as_mismatch_into_exit_3():
    class Mismatch(Exception):
        pass

    class HM(Exception):
        pass

    def bad_cx():
        raise HM("census_x.py: SHA-256 x")

    g = types.SimpleNamespace(Mismatch=Mismatch, CR=types.SimpleNamespace(HashMismatch=HM, load_census_x=bad_cx))
    with pytest.raises(RK.HashMismatch):
        ES.import_code(g, "SRC")

    def bad_import(cx, src, version):
        raise Mismatch(f"{version}: the export's content hash")

    g.CR.load_census_x = lambda: "CX"
    g.import_export = bad_import
    with pytest.raises(RK.HashMismatch, match="6613304"):
        ES.import_code(g, "SRC")
