"""Tests of research/e2_census.py (H3B-WORKPLAN E2e): census_x.py's check on E2's draws, from the HEAD export.

Development k only, through the test switch (``main(argv, _test=...)``): fake k lists of dev-e2 k and the stand-in
export of tests/test_e2_reported.py (its fixtures). The E2 draws are written by research/e2_reported.py with its
mutation_draw stub (fake pickles); census_x is loaded from its pinned bytes and its ``main`` is replaced by a stub that
calls its two replaced guards and writes a stand-in census.json. Nothing is drawn or checked. Seconds of CPU.

    PY=D:/worldparts-data/mutation/venv-branch/Scripts/python.exe
    PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 PYTHONPATH=. $PY -B -P -m pytest tests/test_e2_census.py \\
        -q -p no:cacheprovider
"""

from __future__ import annotations

import hashlib
import importlib.util
import io
import json
import os
import subprocess
import tarfile
import types

import pytest
from test_e2_reported import StubDraw, _git, export_template, isolated_imports, lines, sha  # noqa: F401

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
spec = importlib.util.spec_from_file_location("e2_census_under_test", os.path.join(ROOT, "research", "e2_census.py"))
EC = importlib.util.module_from_spec(spec)
spec.loader.exec_module(EC)
E2 = EC.E2R
RK = EC.RK

K = 14002
M1_KS = [14002, 14010]


class StubCensus:
    """In place of call_census_x: census_x's own guards on the argv (its check command calls them so), then a
    stand-in census.json in the draw folder it was given and its summary printed, as cmd_check prints it."""

    def __init__(self, draw=None, k=None, write_export=None):
        self.draw, self.k, self.write_export, self.calls = draw, k, write_export, []

    def __call__(self, cx, argv):
        self.calls.append(list(argv))
        draw = self.draw or argv[argv.index("--draw") + 1]
        if not cx.under_scratch(draw):
            raise SystemExit(f"--draw must be under {cx.SCRATCH}")
        cx.check_ks([int(self.k or argv[argv.index("--k") + 1])])
        if self.write_export:
            open(self.write_export, "w").close()
        summary = dict(X=1, X_channels=["registry"])
        with open(os.path.join(draw, "census.json"), "w", encoding="utf-8") as fh:
            json.dump(dict(summary=summary, findings=[]), fh)
        print(json.dumps(summary, indent=1))
        return 0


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
    e.stub = StubCensus()
    monkeypatch.setattr(EC, "call_census_x", e.stub)
    return e


def argv(e, k=K, draw=None, run="e2-diff-m1-2hz", digest=None, klists=None, extra=()):
    return ["--block", "E2-M1", "--klists", klists or e.h3b, "--klists-sha256", digest or e.h3b_sha, "--k", str(k),
            "--draw", draw or e.mut, "--run", run] + list(extra)


@pytest.fixture
def no_census(monkeypatch):
    def fail(*a, **k):
        raise AssertionError("census_x was loaded: a refusal did not happen")

    monkeypatch.setattr(EC, "prepare_census_x", fail)
    monkeypatch.setattr(EC, "call_census_x", fail)


def census_written(e) -> list:
    root = f"{e.data}/mutation/reported/e2-diff-m1-2hz"
    return sorted(os.listdir(root)) if os.path.isdir(root) else []


# ------------------------------------------------------------------------------------------------ the pins


def test_the_pins():
    out = subprocess.run(["git", "-C", ROOT, "show", f"6b0ec50:{'research/census_x.py'}"], capture_output=True,
                         check=True).stdout
    assert hashlib.sha256(out).hexdigest() == EC.CENSUS_X_SHA256 == sha(EC.CENSUS_X)
    out = subprocess.run(["git", "-C", ROOT, "show", "6b0ec50:research/census_registry.json"], capture_output=True,
                         check=True).stdout
    assert hashlib.sha256(out).hexdigest() == EC.REGISTRY_SHA256 == sha(EC.REGISTRY)
    cx = EC.load_census_x()
    assert cx.DEV_BLOCK == (11000, 11999) and cx.SCRATCH == "D:/worldparts-data/census"  # the names replaced
    assert EC.REPLACED == ("DEV_BLOCK", "SCRATCH")


# ---------------------------------------------------------------------------------------------- refusals


def test_refusals_before_anything_is_loaded(env, no_census, tmp_path, capsys):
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
        argv(env) + ["--development"],
        argv(env) + ["--k", str(K)],
    ]
    for a in cases:
        assert EC.main(a, _test=env.test) == RK.EXIT_REFUSED, a
    capsys.readouterr()
    assert EC.main(["--development", "--k", str(K), "--draw", env.mut, "--run", "dev"], _test=env.test) == \
        RK.EXIT_REFUSED  # a reported E2 run's draw is no development draw
    assert "differs in ['block', 'development', 'klist_sha256']" in capsys.readouterr().err
    assert EC.main(["--development", "--k", "13999", "--draw", env.mut, "--run", "dev"], _test=env.test) == \
        RK.EXIT_REFUSED
    os.remove(f"{env.e2}/e2_run.json")
    assert EC.main(argv(env), _test=env.test) == RK.EXIT_REFUSED  # no E2 run pin
    assert census_written(env) == []


def test_a_task_digest_that_differs_is_a_hash_mismatch(env, no_census):
    assert EC.main(argv(env, extra=["--task-sha256", "0" * 64]), _test=env.test) == RK.EXIT_HASH


# ------------------------------------------------------------------------------------------------- a run


def test_a_run_end_to_end(env, capsys):
    before = {f: sha(os.path.join(env.mut, f)) for f in ("task.pkl", "SHA256SUMS", "mutation.json")}
    assert EC.main(argv(env, extra=["--task-sha256", before["task.pkl"]]), _test=env.test) == RK.EXIT_OK
    out = capsys.readouterr().out
    assert out.startswith("e2_census: E2-M1 k14002 mut") and "X_channels" not in out  # no finding on the console
    root = f"{EC.settings(env.test)['data_root']}/mutation/reported/e2-diff-m1-2hz"
    job = f"{root}/k{K:05d}.mut"
    copy = f"{job}/draw/F3_G-ind/k{K}/a000/mut"
    (call,) = env.stub.calls
    assert call == ["check", "--version-src", env.src, "--draw", copy, "--cell", "F3/G-ind", "--k", str(K),
                    "--checks", "all"]
    assert sha(f"{copy}/task.pkl") == before["task.pkl"] and os.path.isdir(f"{copy}/r1")
    assert not os.path.exists(f"{copy}/mutation.json")  # only task.pkl and r1/ are copied
    assert {f: sha(os.path.join(env.mut, f)) for f in before} == before and not os.path.exists(
        f"{env.mut}/census.json")  # the E2 draw is never written
    s, e = lines(f"{job}/e2_census.jsonl")
    assert s["census_x"]["dev_block"] == [K, K] and s["census_x"]["scratch"] == job
    assert s["census_x"]["sha256"] == EC.CENSUS_X_SHA256 and s["census_x"]["replaced"] == ["DEV_BLOCK", "SCRATCH"]
    assert s["draw"]["e2_pin"]["op"] == "M1:2" and s["draw"]["variant"] == "mut" and s["export"]["blobs_checked"] == 5
    assert e["exit"] == 0 and e["export_unchanged"] and e["task_unchanged"] and e["export_writes"] == []
    assert e["census_json"]["sha256"] == sha(f"{copy}/census.json") and "summary" not in json.dumps(e)
    assert "X_channels" in open(f"{job}/census_x-output.txt", encoding="utf-8").read()
    pin = json.load(open(f"{root}/e2_census_run.json", encoding="utf-8"))
    assert pin["e2_run"] == RK.norm(env.e2) and pin["e2_op"] == "M1:2" and pin["census_x_sha256"] == EC.CENSUS_X_SHA256
    clean = f"{env.e2}/k{K:05d}/draw/F3_G-ind/k{K}/a000/clean"
    assert EC.main(argv(env, draw=clean), _test=env.test) == RK.EXIT_OK  # the twin, as the control
    assert os.path.isfile(f"{root}/k{K:05d}.clean/draw/F3_G-ind/k{K}/a000/clean/census.json")
    assert EC.main(argv(env), _test=env.test) == RK.EXIT_REFUSED  # finished


def test_census_xs_own_guards(env, monkeypatch, tmp_path):
    monkeypatch.setattr(EC, "call_census_x", StubCensus(k=14010))  # census_x's check_ks on (k, k)
    assert EC.main(argv(env), _test=env.test) == RK.EXIT_REFUSED
    monkeypatch.setattr(EC, "call_census_x", StubCensus(draw=str(tmp_path)))  # census_x's under_scratch on the job
    assert EC.main(argv(env, run="e2-diff-b"), _test=env.test) == RK.EXIT_REFUSED
    e = lines(f"{env.data}/mutation/reported/e2-diff-b/k{K:05d}.mut/e2_census.jsonl")[-1]
    assert "census_x's own guard" in e["outcome"]


def test_the_export_is_read_only(env, monkeypatch):
    target = os.path.join(env.src, "validation", "written.json")
    monkeypatch.setattr(EC, "call_census_x", StubCensus(write_export=target))
    assert EC.main(argv(env), _test=env.test) == RK.EXIT_REFUSED and not os.path.exists(target)


def test_a_run_reads_one_e2_run(env, monkeypatch):
    assert EC.main(argv(env), _test=env.test) == RK.EXIT_OK
    assert E2.main(["--block", "E2-M1", "--klists", env.h3b, "--klists-sha256", env.h3b_sha, "--k", "14010", "--op",
                    "M1b:2", "--run", "e2-m1b-2hz"], _test=env.test) == RK.EXIT_OK
    other = f"{env.data}/mutation/reported/e2-m1b-2hz/k14010/draw/F3_G-ind/k14010/a000/mut"
    assert EC.main(argv(env, k=14010, draw=other), _test=env.test) == RK.EXIT_REFUSED  # pinned to e2-m1-2hz
    assert EC.main(argv(env, k=14010, draw=other, run="e2-diff-m1b-2hz"), _test=env.test) == RK.EXIT_OK


def test_the_development_switch(env, monkeypatch):
    assert E2.main(["--development", "--k", str(K), "--op", "M1:1", "--run", "e2c-dev"], _test=env.test) == RK.EXIT_OK
    draw = f"{env.data}/mutation/dev-e2/e2c-dev/k{K:05d}/draw/F3_G-ind/k{K}/a000/mut"
    assert EC.main(["--development", "--k", str(K), "--draw", draw, "--run", "e2e-dev"], _test=env.test) == RK.EXIT_OK
    assert os.path.isfile(f"{env.data}/mutation/dev-e2/e2e-dev/k{K:05d}.mut/draw/F3_G-ind/k{K}/a000/mut/census.json")
    assert EC.main(argv(env, draw=draw), _test=env.test) == RK.EXIT_REFUSED  # a development draw in a real run
