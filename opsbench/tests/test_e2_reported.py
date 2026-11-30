"""Tests of research/e2_reported.py (H3B-WORKPLAN E2c): mutation_draw.py on reported k only, from the HEAD export.

Development k only: fake k lists of dev-e2 k (14000-14999) in a temporary folder, read through the test switch
(``main(argv, _test=...)``, a function argument), which writes nowhere under D:/worldparts-data. The export is a
stand-in: a temporary git repository whose commit holds the real research/mutation_draw.py (its pinned bytes) and
empty ``generators``, ``opsim`` and ``validation`` packages, exported to a folder with its ``.census-commit``.
mutation_draw's ``main`` is replaced by a stub that calls the two replaced names and writes a stand-in draw tree;
nothing is drawn. Seconds of CPU. The real draws are the development smoke (dev-e2 k, --development).

    PY=D:/worldparts-data/mutation/venv-branch/Scripts/python.exe
    PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 PYTHONPATH=. $PY -B -P -m pytest tests/test_e2_reported.py \\
        -q -p no:cacheprovider
"""

from __future__ import annotations

import hashlib
import importlib.util
import io
import json
import os
import shutil
import subprocess
import sys
import tarfile
import types

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUNNER = os.path.join(ROOT, "research", "e2_reported.py")

spec = importlib.util.spec_from_file_location("e2_reported_under_test", RUNNER)
E2 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(E2)
RK = E2.RK

K = 14002
E4_KS = [14003, 14011]
M1_KS = [14002, 14010, 14018]


def sha(path) -> str:
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def _git(repo, *args):
    return subprocess.run(["git", "-C", str(repo), "-c", "user.name=test", "-c", "user.email=test@invalid",
                           "-c", "commit.gpgsign=false", "-c", "core.autocrlf=false", *args], capture_output=True,
                          check=True).stdout


@pytest.fixture(scope="module")
def export_template(tmp_path_factory):
    """A stand-in export: a git commit of the real mutation_draw.py and three empty packages, archived to a folder."""
    base = tmp_path_factory.mktemp("export")
    repo = base / "repo"
    repo.mkdir()
    _git(repo, "init", "-q")
    (repo / "research").mkdir()
    shutil.copy(os.path.join(ROOT, E2.MUTATION_DRAW_REL), repo / "research" / "mutation_draw.py")
    for p in E2.CODE_PACKAGES:
        (repo / p).mkdir()
        (repo / p / "__init__.py").write_bytes(b'"""a stand-in package of the test export"""\n')
    (repo / "validation" / "bins.py").write_bytes(b"X = 1\n")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "stand-in export")
    commit = _git(repo, "rev-parse", "HEAD").decode().strip()
    tree = _git(repo, "rev-parse", "HEAD^{tree}").decode().strip()
    return dict(repo=str(repo), commit=commit, tree=tree)


@pytest.fixture
def isolated_imports(monkeypatch):
    """The packages the runner imports from the export, out of sys.modules for the test (restored after), and
    sys.path restored after."""
    for name in list(sys.modules):
        if name in ("mutation_draw",) or any(name == p or name.startswith(p + ".") for p in E2.CODE_PACKAGES):
            monkeypatch.delitem(sys.modules, name)
    monkeypatch.setattr(sys, "path", list(sys.path))
    yield
    for name in list(sys.modules):
        if name in ("mutation_draw",) or any(name == p or name.startswith(p + ".") for p in E2.CODE_PACKAGES):
            if "src-fake" in (getattr(sys.modules[name], "__file__", "") or ""):
                del sys.modules[name]


class StubDraw:
    """In place of call_mutation_draw: mutation_draw's own check_out and the replaced parse_ks are called as its main
    calls them, then a stand-in draw tree is written (no draw). ``k_text`` stands for the --k the tool reads;
    ``write_export`` writes into the export; ``out`` overrides the --out it checks."""

    def __init__(self, k_text=None, write_export=None, out=None):
        self.k_text, self.write_export, self.out, self.calls = k_text, write_export, out, []

    def __call__(self, mod, argv):
        self.calls.append(list(argv))
        out = self.out or argv[argv.index("--out") + 1]
        mod.check_out(out)
        ks = mod.parse_ks(self.k_text or argv[argv.index("--k") + 1])
        if self.write_export:
            with open(self.write_export, "w", encoding="utf-8") as fh:
                fh.write("{}")
        os.makedirs(out)
        with open(os.path.join(out, "run.json"), "w", encoding="utf-8") as fh:
            json.dump(dict(argv=sys.argv), fh)
        for k in ks:
            base = os.path.join(out, "F3_G-ind", f"k{k:04d}", "a000")
            for v in ("clean", "mut"):
                d = os.path.join(base, v)
                os.makedirs(os.path.join(d, "r1"))
                with open(os.path.join(d, "task.pkl"), "wb") as fh:
                    fh.write(f"a stand-in {v} pickle\n".encode())
                with open(os.path.join(d, "SHA256SUMS"), "w", encoding="ascii") as fh:
                    fh.write("stand-in\n")
            with open(os.path.join(base, "mut", "mutation.json"), "w", encoding="utf-8") as fh:
                json.dump(dict(record=dict(ops=[dict(op="M1")]), infeasible={}, not_applicable={}), fh)
        print("stand-in draw", flush=True)
        return 0


@pytest.fixture
def env(tmp_path, export_template, isolated_imports, monkeypatch):
    src = tmp_path / "src-fake"
    raw = _git(export_template["repo"], "archive", "--format=tar", "HEAD")  # as census_export.sh exports
    src.mkdir()
    with tarfile.open(fileobj=io.BytesIO(raw)) as tf:
        tf.extractall(src, filter="data")
    (src / ".census-commit").write_text(export_template["commit"] + "\n", encoding="ascii")
    h3b = tmp_path / "KLISTS-H3B.json"
    h3b.write_bytes(RK.fake_klists_bytes("klists-h3b", {"E4": E4_KS, "E2-M1": M1_KS}))
    e = types.SimpleNamespace(base=tmp_path, h3b=str(h3b), h3b_sha=sha(h3b), src=str(src), data=str(tmp_path / "data"))
    e.test = dict(block=[14000, 14999], data_root=e.data, export=dict(export_template, src=e.src))
    e.stub = StubDraw()
    monkeypatch.setattr(E2, "call_mutation_draw", e.stub)
    return e


def argv(e, k=K, op="M1:2", run="e2-m1-2hz", digest=None, extra=()):
    return ["--block", "E2-M1", "--klists", e.h3b, "--klists-sha256", digest or e.h3b_sha, "--k", str(k), "--op", op,
            "--run", run] + list(extra)


def written(e) -> list:
    return sorted(os.path.relpath(os.path.join(r, n), e.data).replace(os.sep, "/")
                  for r, ds, ns in os.walk(e.data) for n in ns + ds) if os.path.isdir(e.data) else []


def lines(path):
    with open(path, encoding="utf-8") as fh:
        return [json.loads(x) for x in fh if x.strip()]


@pytest.fixture
def no_draw(monkeypatch):
    def fail(*a, **k):
        raise AssertionError("mutation_draw was loaded: a refusal did not happen")

    monkeypatch.setattr(E2, "prepare_mutation_draw", fail)
    monkeypatch.setattr(E2, "call_mutation_draw", fail)


# ------------------------------------------------------------------------------------------------ the pins


def test_the_pins():
    git = lambda *a: subprocess.run(["git", "-C", ROOT, *a], capture_output=True, check=True).stdout  # noqa: E731
    assert git("rev-parse", "6613304").decode().strip() == E2.EXPORT_COMMIT
    assert git("rev-parse", f"{E2.EXPORT_COMMIT}^{{tree}}").decode().strip() == E2.EXPORT_TREE
    for rev in (E2.EXPORT_COMMIT, "HEAD"):  # the same bytes at the HEAD export and at this checkout
        assert hashlib.sha256(git("show", f"{rev}:{E2.MUTATION_DRAW_REL}")).hexdigest() == E2.MUTATION_DRAW_SHA256
    assert sha(os.path.join(ROOT, E2.MUTATION_DRAW_REL)) == E2.MUTATION_DRAW_SHA256
    assert E2.REPLACED == ("SCRATCH", "parse_ks") and E2.BLOCKS == ("E2-M1",) and E2.DEV_E2 == (14000, 14999)
    assert E2.EXPORT == "D:/worldparts-data/census/src-6613304"


def test_parse_op():
    assert E2.parse_op("M1:2")["text"] == "M1:2" and E2.parse_op("M1:1.0")["dose"] == 1.0
    assert E2.parse_op("M1b:0.5")["text"] == "M1b:0.5"
    assert E2.parse_op("M1:2:ref=follows")["text"] == "M1:2:ref=follows"
    assert E2.parse_op("M1b:1:form=affinity")["opts"] == {"form": "affinity"}
    for bad in ("M8:0.05", "M1", "M1:3", "M1:x", "M1:2:ref=documented", "M1b:2:form=head_only", "M1:2:form=affinity",
                "M1:2:ref=follows:ref=follows", "M3", "M1:2:ref"):
        with pytest.raises(RK.Refused):
            E2.parse_op(bad)


def test_blob_id_is_gits(tmp_path):
    p = tmp_path / "f.txt"
    p.write_bytes(b"line one\r\nline two\n")
    got = subprocess.run(["git", "hash-object", "--no-filters", str(p)], capture_output=True, check=True,
                         text=True).stdout.strip()
    assert E2.blob_id(p.read_bytes()) == got


# ---------------------------------------------------------------------------------------------- refusals


def test_refusals_before_anything_is_loaded(env, no_draw, capsys):
    cases = [
        argv(env, digest="0" * 64),
        argv(env, k=14003),  # E4's, not in the M1 list
        argv(env, k=15000),
        argv(env, op="M8:0.05"),
        argv(env, op="M1:3"),
        argv(env, op="M1:2:ref=documented"),
        argv(env, run="k14010"),  # a run name naming a k
        argv(env, run="e2-ops-f3-c14010"),
        argv(env, run="../x"),
        argv(env, extra=["--job", "k14010"]),
        argv(env, extra=["--version-src", str(env.base)]),  # not the HEAD export
        argv(env) + ["--k", str(K)],
        argv(env)[:-2] + ["--run=e2-m1-2hz"],
        argv(env) + ["--development"],
        ["--block", "E2-M8", "--klists", env.h3b, "--klists-sha256", env.h3b_sha, "--k", str(K), "--op", "M1:2",
         "--run", "x"],
        ["--k", str(K), "--op", "M1:2", "--run", "x"],  # a real run names its block and k list
    ]
    for a in cases:
        assert E2.main(a, _test=env.test) == RK.EXIT_REFUSED, a
    capsys.readouterr()
    for k in ("13999", "15000", "12000"):
        assert E2.main(["--development", "--k", k, "--op", "M1:2", "--run", "dev"], _test=env.test) == \
            RK.EXIT_REFUSED
        assert "a dev-e2 k" in capsys.readouterr().err
    assert written(env) == []


def test_the_real_block_refuses_a_development_list(env, no_draw):
    assert E2.main(argv(env)) == RK.EXIT_REFUSED  # without the test switch E2 is 4000-4999


# ------------------------------------------------------------------------------------------------- a run


def test_a_run_end_to_end(env):
    saved_argv = list(sys.argv)
    assert E2.main(argv(env), _test=env.test) == RK.EXIT_OK
    assert sys.argv == saved_argv
    root = f"{E2.settings(env.test)['data_root']}/mutation/reported/e2-m1-2hz"
    job = f"{root}/k{K:05d}"
    (call,) = env.stub.calls
    assert call == ["--out", f"{job}/draw", "--cell", "F3/G-ind", "--k", str(K), "--op", "M1:2", "--realisations", "1"]
    pin = json.load(open(f"{root}/e2_run.json", encoding="utf-8"))
    assert pin["op"] == "M1:2" and pin["block"] == "E2-M1" and pin["klist_sha256"] == env.h3b_sha
    assert pin["export_commit"] == env.test["export"]["commit"] and pin["first_job"] == f"k{K:05d}"
    s, e = lines(f"{job}/e2_reported.jsonl")
    assert s["event"] == "start" and s["k"] == K and s["op"]["text"] == "M1:2" and s["klist"]["sha256"] == env.h3b_sha
    assert s["export"]["blobs_checked"] == 5 and s["mutation_draw"]["sha256"] == E2.MUTATION_DRAW_SHA256
    assert s["mutation_draw"]["file"] == RK.norm(os.path.join(env.src, E2.MUTATION_DRAW_REL))
    assert s["mutation_draw"]["replaced"] == ["SCRATCH", "parse_ks"] and s["mutation_draw"]["scratch"] == job
    assert all(v.startswith(RK.norm(env.src) + "/") for v in s["imports"].values())
    assert e["exit"] == 0 and e["export_unchanged"] and e["export_writes"] == [] and e["guard_calls"] == [
        dict(text=str(K), ok=True)]
    assert [(d["variant"], set(d["ks_named"])) for d in e["draws"]] == [("clean", {K}), ("mut", {K})]
    mut = e["draws"][1]
    assert mut["applied"] == ["M1"] and mut["task.pkl"] == sha(f"{job}/draw/F3_G-ind/k{K}/a000/mut/task.pkl")
    assert "stand-in draw" in open(f"{job}/mutation_draw-output.txt", encoding="utf-8").read()
    assert not os.path.exists(f"{job}/tmp")  # removed when empty


def test_a_finished_job_the_run_pin_and_an_unfinished_job(env):
    assert E2.main(argv(env), _test=env.test) == RK.EXIT_OK
    assert E2.main(argv(env), _test=env.test) == RK.EXIT_REFUSED  # finished
    assert E2.main(argv(env, k=14010, op="M1:1"), _test=env.test) == RK.EXIT_REFUSED  # another dose in the run
    assert E2.main(argv(env, k=14010, op="M1b:2"), _test=env.test) == RK.EXIT_REFUSED  # another operator
    assert E2.main(argv(env, k=14010), _test=env.test) == RK.EXIT_OK  # the same operator and dose
    job = f"{env.data}/mutation/reported/e2-m1-2hz/k14018"
    os.makedirs(f"{job}/draw")  # an unfinished start
    assert E2.main(argv(env, k=14018), _test=env.test) == RK.EXIT_OK
    assert os.path.isdir(f"{env.data}/mutation/reported/e2-m1-2hz/superseded/k14018/draw")


def test_the_development_switch(env):
    dev = ["--development", "--k", str(K), "--op", "M1b:1", "--run", "e2c-smoke"]
    assert E2.main(dev, _test=env.test) == RK.EXIT_OK
    job = f"{env.data}/mutation/dev-e2/e2c-smoke/k{K:05d}"
    s, e = lines(f"{job}/e2_reported.jsonl")
    assert s["development"] and s["klist"] is None and e["exit"] == 0
    assert not os.path.exists(f"{env.data}/mutation/reported")


# --------------------------------------------------------------------------------------------- the export


def test_an_export_that_differs_is_refused(env, no_draw):
    with open(os.path.join(env.src, "validation", "bins.py"), "ab") as fh:
        fh.write(b"# edited\n")
    assert E2.main(argv(env), _test=env.test) == RK.EXIT_HASH
    assert written(env) == []


def test_an_export_of_another_commit_or_with_a_file_missing_is_refused(env, no_draw):
    p = os.path.join(env.src, ".census-commit")
    good = open(p, encoding="ascii").read()
    with open(p, "w", encoding="ascii") as fh:
        fh.write("0" * 40 + "\n")
    assert E2.main(argv(env), _test=env.test) == RK.EXIT_HASH
    with open(p, "w", encoding="ascii") as fh:
        fh.write(good)
    os.remove(os.path.join(env.src, "opsim", "__init__.py"))
    assert E2.main(argv(env), _test=env.test) == RK.EXIT_HASH
    assert written(env) == []


def test_untracked_files_in_the_export_are_allowed(env):
    """A deadband cache (validation/_cache) is untracked: the blob check covers tracked paths only, as
    census_export.sh's does."""
    os.makedirs(os.path.join(env.src, "validation", "_cache"))
    with open(os.path.join(env.src, "validation", "_cache", "deadband-x.json"), "w", encoding="utf-8") as fh:
        fh.write("{}")
    assert E2.main(argv(env), _test=env.test) == RK.EXIT_OK


def test_the_export_is_read_only(env, monkeypatch):
    target = os.path.join(env.src, "validation", "_cache-written.json")
    monkeypatch.setattr(E2, "call_mutation_draw", StubDraw(write_export=target))
    assert E2.main(argv(env), _test=env.test) == RK.EXIT_REFUSED
    assert not os.path.exists(target)  # refused before the file was created
    e = lines(f"{env.data}/mutation/reported/e2-m1-2hz/k{K:05d}/e2_reported.jsonl")[-1]
    assert e["export_writes"] == [dict(event="open", path=RK.norm(target))] and e["export_unchanged"]
    probe = os.path.join(env.src, "probe.txt")
    with E2.export_readonly(env.src):
        open(os.path.join(env.src, "validation", "bins.py"), "rb").close()  # reading is fine
        for act in (lambda: open(probe, "w"), lambda: open(probe, "ab"), lambda: os.mkdir(probe),
                    lambda: os.remove(os.path.join(env.src, "validation", "bins.py")),
                    lambda: os.rename(os.path.join(env.src, "validation", "bins.py"), probe),
                    lambda: os.open(probe, os.O_WRONLY | os.O_CREAT),
                    lambda: shutil.copyfile(os.path.join(env.src, "validation", "bins.py"), probe)):
            with pytest.raises(E2.ExportWrite):
                act()
    assert not os.path.exists(probe)
    with open(probe, "w", encoding="ascii") as fh:  # disarmed outside a call
        fh.write("x")
    os.remove(probe)


# --------------------------------------------------------------------------------------------- the guard


def test_the_replaced_guard(env, monkeypatch):
    monkeypatch.setattr(E2, "call_mutation_draw", StubDraw(k_text="14002,14010"))
    assert E2.main(argv(env), _test=env.test) == RK.EXIT_REFUSED
    e = lines(f"{env.data}/mutation/reported/e2-m1-2hz/k{K:05d}/e2_reported.jsonl")[-1]
    assert e["guard_calls"] == [dict(text="14002,14010", ok=False)] and "replaced k guard" in e["outcome"]
    calls = []
    g = E2.make_guard(K, calls)
    assert g(str(K)) == [K]
    for bad in ("14010", f"{K}-{K}", f"{K},{K}", f" {K}"):
        with pytest.raises(SystemExit):
            g(bad)


def test_mutation_draws_own_check_declines(env, monkeypatch):
    """mutation_draw's own check_out, on the job folder as SCRATCH: an --out elsewhere is its refusal (exit 4)."""
    monkeypatch.setattr(E2, "call_mutation_draw", StubDraw(out=os.path.join(env.base, "elsewhere")))
    assert E2.main(argv(env), _test=env.test) == E2.EXIT_DECLINED
    assert not os.path.exists(os.path.join(env.base, "elsewhere"))


def test_call_mutation_draw_restores_argv():
    seen = []
    mod = types.SimpleNamespace(main=lambda: seen.append(list(sys.argv)) or 0)
    saved = list(sys.argv)
    assert E2.call_mutation_draw(mod, ["--out", "x", "--k", "14002"]) == 0
    assert seen == [["mutation_draw.py", "--out", "x", "--k", "14002"]] and sys.argv == saved
